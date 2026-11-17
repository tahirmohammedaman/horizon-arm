"""Build the film's Blender scene from video/build/scene/ and render it.

    blender -b --factory-startup --python video/blender/scene.py -- [options]

Options (after the --):
    --quality preview|final   preview = half resolution, fewer samples
    --frames A-B              render these frames (1-based, inclusive); default all
    --stills F,F,...          render single frames to <out>/still_####.png instead
    --out DIR                 where frames go (default video/build/frames/<quality>)
    --save                    also save video/build/horizon-arm.blend (open it to inspect)
    --no-render               only build (and save)

make.py runs this for you. Everything is keyed frame by frame from scene.json:
the arm groups and pieces from the CAD kinematics, the cameras from the storyboard.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import look

VIDEO = HERE.parent
BUILD = VIDEO / "build"
M = 0.001  # the CAD's mm -> Blender metres
LINEAR = 1  # keyframe interpolation enum index


def args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="scene.py")
    p.add_argument("--quality", choices=("preview", "final"), default="preview")
    p.add_argument("--frames")
    p.add_argument("--stills")
    p.add_argument("--out")
    p.add_argument("--save", action="store_true")
    p.add_argument("--no-render", action="store_true")
    return p.parse_args(argv)


# --- Keyframes ---------------------------------------------------------------------------


def bake(id_data, path, values, index=0, frame0=1):
    """Key one property on every frame (linear), fast. values: one per film frame."""
    prop = id_data.path_resolve(path, False) if "." not in path else None
    is_array = prop is not None and hasattr(prop, "__len__") and not isinstance(prop, str)

    def curves():
        ad = id_data.animation_data
        if not ad or not ad.action:
            return None, []
        bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        return bag, list(bag.fcurves) if bag else []

    _, before = curves()
    id_data.keyframe_insert(path, index=index if is_array else -1, frame=frame0)
    bag, after = curves()
    # Blender may rewrite the path (node sockets by index), so take the curve it made.
    new = [fc for fc in after if fc not in before]
    fc = new[0] if new else bag.fcurves.find(path, index=index if is_array else 0)
    values = np.asarray(values, np.float64)
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(values))
    co = np.empty(2 * len(values))
    co[0::2] = np.arange(frame0, frame0 + len(values))
    co[1::2] = values
    fc.keyframe_points.foreach_set("co", co)
    fc.keyframe_points.foreach_set("interpolation", [LINEAR] * len(values))
    fc.update()


def bake_transform(obj, xyz_mm, rz_deg, base=(0, 0, 0)):
    """Key location (from mm) and Z turn per frame."""
    xyz = np.asarray(xyz_mm) * M + np.asarray(base)
    for i in range(3):
        bake(obj, "location", xyz[:, i], i)
    bake(obj, "rotation_euler", np.radians(rz_deg), 2)


# --- Geometry ----------------------------------------------------------------------------


def make_mesh(name, meshes, key):
    v, n, f = meshes[f"{key}/v"], meshes[f"{key}/n"], meshes[f"{key}/f"]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.ravel())
    me.loops.add(len(f) * 3)
    me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(f), 3))
    me.update()
    me.shade_smooth()
    me.normals_split_custom_set_from_vertices(n)
    return me


def link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def empty(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = 0.05
    return link(obj, parent)


# --- Cameras -----------------------------------------------------------------------------


def ease(u, kind):
    u = min(1.0, max(0.0, u))
    if kind == "linear":
        return u
    if kind == "out":
        return 1 - (1 - u) ** 3
    return u * u * u * (10 - 15 * u + 6 * u * u)


class Points:
    """Resolves storyboard points (already resolved to mm or a track by export)."""

    def __init__(self, scene):
        self.tracks = {k: np.asarray(v) for k, v in scene["tracks"].items() if k in MOVING}
        self.pieces = {k: np.asarray(v) for k, v in scene["piece_tracks"].items()}

    def at(self, spec, frames):
        """(len(frames), 3) array in metres."""
        if isinstance(spec, list):
            return np.tile(np.asarray(spec) * M, (len(frames), 1))
        name, off = spec["track"], np.asarray(spec["off"])
        if name in self.tracks:
            base = self.tracks[name][frames, :3]
        elif name[6:] in self.pieces:
            base = self.pieces[name[6:]][frames, :3]
        else:
            base = np.tile(spec["static"][:3], (len(frames), 1))
        return (base + off) * M


def smooth(path, seconds, fps):
    """Centred moving average (a camera operator lagging a little)."""
    k = int(seconds * fps)
    if k < 1:
        return path
    pad = np.pad(path, ((k, k), (0, 0)), mode="edge")
    kernel = np.hanning(2 * k + 3)[1:-1]
    kernel /= kernel.sum()
    return np.stack([np.convolve(pad[:, i], kernel, mode="valid") for i in range(3)], 1)


def look_at(pos, target, up):
    fwd = (target - pos).normalized()
    up = Vector(up)
    if abs(fwd.dot(up)) > 0.999:
        up = Vector((0, 1, 0))
    x = fwd.cross(up).normalized()
    y = x.cross(fwd)
    return Matrix((x, y, -fwd)).transposed().to_4x4()


def shot_camera(shot, first, count, points, fps):
    """A camera object keyed over its shot's frames [first, first+count)."""
    spec = shot["camera"]
    data = bpy.data.cameras.new(shot["name"])
    data.sensor_width = 36.0
    data.clip_start, data.clip_end = 0.01, 40.0
    data.dof.use_dof = True
    data.dof.aperture_fstop = spec["fstop"]
    data.dof.aperture_blades = 7
    cam = link(bpy.data.objects.new(f"cam {shot['name']}", data))
    frames = np.arange(first, first + count)
    w = np.array([ease(i / max(1, count - 1), spec["ease"]) for i in range(count)])[:, None]

    def track(pair, lag=0.0):
        a, b = points.at(pair[0], frames), points.at(pair[1], frames)
        return smooth(a + (b - a) * w, lag, fps)

    target = track(spec["target"], spec["smooth"])
    if "orbit" in spec:
        o = spec["orbit"]
        centre = np.asarray(o["center"]) * M
        az = np.radians(o["az"][0] + (o["az"][1] - o["az"][0]) * w[:, 0])
        r = o["radius"] * M
        pos = np.stack(
            [
                centre[0] + r * np.sin(az),
                centre[1] + r * np.cos(az),
                np.full(count, centre[2] + o["height"] * M),
            ],
            1,
        )
    else:
        pos = track(spec["pos"], spec["smooth"])
    focus = track(spec["focus"], spec["smooth"] * 0.5)
    lens = spec["lens"][0] + (spec["lens"][1] - spec["lens"][0]) * w[:, 0]
    up = spec["up"] or (0, 0, 1)

    locs, rots, dists, prev = [], [], [], None
    for i in range(count):
        p, t = Vector(pos[i]), Vector(target[i])
        rot = look_at(p, t, up).to_euler("XYZ", prev) if prev else look_at(p, t, up).to_euler("XYZ")
        prev = rot
        locs.append(p)
        rots.append(rot)
        fwd = (t - p).normalized()
        dists.append(max(0.02, (Vector(focus[i]) - p).dot(fwd)))
    f0 = first + 1  # Blender frames are 1-based
    for i in range(3):
        bake(cam, "location", [v[i] for v in locs], i, f0)
        bake(cam, "rotation_euler", [r[i] for r in rots], i, f0)
    bake(data, "lens", lens, 0, f0)
    bake(data, "dof.focus_distance", dists, 0, f0)
    return cam


# --- Build -------------------------------------------------------------------------------

MOVING = ("pod", "link1", "link2", "effector")


def light_levels(cues, n, fps):
    """Per channel, its level on every frame from the LIGHTS cues."""
    levels, current = {}, {}
    t = np.arange(n) / fps
    for time, ramp, values in cues:
        for ch, v in values.items():
            arr = levels.setdefault(ch, np.zeros(n))
            start = current.get(ch, 0.0)
            if ramp <= 0:
                arr[t >= time] = v
            else:
                u = np.clip((t - time) / ramp, 0, 1)
                s = u * u * (3 - 2 * u)
                mask = t >= time
                arr[mask] = start + (v - start) * s[mask]
            current[ch] = v
    return levels


def build(scene_json, meshes):
    s = scene_json
    n, fps = s["frames"], s["fps"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = fps
    scene.frame_start, scene.frame_end = 1, n
    mats = look.Materials({v: k for k, v in s["palette"].items()})

    # CAD groups: an empty per group, the parts parented to it in its own frame.
    groups = {}
    for name in ("spine", "lamp", "board", "storage", *MOVING):
        groups[name] = empty(f"group {name}")
    tr = s["tracks"]
    for g in MOVING:
        arr = np.asarray(tr[g])
        bake_transform(groups[g], arr[:, :3], arr[:, 3])

    explode = np.asarray(tr["explode"])
    lift = np.asarray(tr["lift"])
    exploders = [o for o in s["objects"] if "explode" in o]
    max_delay = max((o["delay"] for o in exploders), default=0.0)
    for o in s["objects"]:
        me = make_mesh(o["name"], meshes, o["mesh"])
        obj = link(bpy.data.objects.new(f"{o['group']}: {o['name']}", me), groups[o["group"]])
        me.materials.append(look.object_material(mats, o))
        pivot = np.asarray(o["pivot"]) * M
        obj.location = pivot
        if "explode" in o:  # staggered: each part leaves at its own delay
            u = np.clip((explode * (1 + max_delay) - o["delay"]), 0, 1)
            e = u * u * u * (10 - 15 * u + 6 * u * u)
            off = np.asarray(o["explode"]) * M
            if np.any(e > 0):
                for i in range(3):
                    bake(obj, "location", pivot[i] + e * off[i], i)
        if "stretch" in o:
            bake(obj, "scale", (o["stretch"] + lift) / o["stretch"], 2)
        if "spin" in o:
            bake(obj, "rotation_euler", np.radians(o["spin"] * lift), 2)

    # Pieces: one mesh per kind, shared; each piece is a body with its cap as a child.
    body_mesh, cap_mesh = {}, {}
    for p in s["pieces"]:
        k = p["kind"]
        if k not in body_mesh:
            body_mesh[k] = make_mesh(f"piece {k}", meshes, f"piece_{k}_body")
            cap_mesh[k] = make_mesh(f"cap {k}", meshes, f"piece_{k}_cap")
            cap_mesh[k].materials.append(mats.get(s["palette"]["STEEL"], "STEEL"))
        role = "PIECE_WHITE" if p["color"] == "white" else "PIECE_BLACK"
        body = link(bpy.data.objects.new(f"piece {p['id']} {p['color']} {k}", body_mesh[k]))
        mat = mats.get(s["palette"][role], role)
        if not body.data.materials:  # shared mesh: the colour is set per object
            body.data.materials.append(mat)
        body.material_slots[0].link = "OBJECT"
        body.material_slots[0].material = mat
        link(bpy.data.objects.new(f"cap {p['id']}", cap_mesh[k]), body)
        x, y, z, rz = p["pose"]
        body.location = (x * M, y * M, z * M)
        body.rotation_euler = (0, 0, math.radians(rz))
        if p["id"] in s["piece_tracks"]:
            arr = np.asarray(s["piece_tracks"][p["id"]])
            bake_transform(body, arr[:, :3], arr[:, 3])

    # Studio, lights, and the light channels over time.
    look.world(haze=0.003)
    look.cyclorama(mats)
    lamp = Vector(s["anchors"]["lamp"]) * M
    look.rig(mats, lamp)
    levels = light_levels(s["lights"], n, fps)
    magnet = np.convolve(np.asarray(tr["magnet"]), np.ones(5) / 5, mode="same")
    levels["nose"] = levels.get("power", np.zeros(n)) * (1 + 3 * magnet)
    for channel, targets in mats.channels.items():
        level = levels.get(channel, np.zeros(n))
        for id_data, path, scale in targets:
            bake(id_data, path, level * scale)

    # Cameras: one per shot, switched by timeline markers.
    points = Points(s)
    first = 0
    for shot in s["shots"]:
        count = round(shot["duration"] * fps)
        cam = shot_camera(shot, first, count, points, fps)
        marker = scene.timeline_markers.new(shot["name"], frame=first + 1)
        marker.camera = cam
        if first == 0:
            scene.camera = cam
        first += count
    look.compositor(scene)
    return scene


def main():
    a = args()
    s = json.loads((BUILD / "scene" / "scene.json").read_text())
    meshes = np.load(BUILD / "scene" / "meshes.npz")
    scene = build(s, meshes)
    res = (1920, 1080) if a.quality == "final" else (960, 540)
    look.render_settings(scene, a.quality, res)
    if a.save or a.no_render:
        bpy.ops.wm.save_as_mainfile(filepath=str(BUILD / "horizon-arm.blend"))
    if a.no_render:
        return
    out = Path(a.out) if a.out else BUILD / "frames" / a.quality
    out.mkdir(parents=True, exist_ok=True)
    if a.stills:
        for f in (int(x) for x in a.stills.split(",")):
            scene.frame_set(f)
            scene.render.filepath = str(out / f"still_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        return
    if a.frames:
        lo, hi = (int(x) for x in a.frames.split("-"))
        scene.frame_start, scene.frame_end = lo, hi
    for stub in out.glob("[0-9][0-9][0-9][0-9].png"):
        if stub.stat().st_size == 0:  # placeholder of a frame cut short by a stop
            stub.unlink()
    scene.render.filepath = str(out / "####")
    scene.render.use_overwrite = False  # re-running resumes where it stopped
    scene.render.use_placeholder = True
    bpy.ops.render.render(animation=True)


main()
