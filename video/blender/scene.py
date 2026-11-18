"""Build the film's Blender scene from its build folder's scene/ and render it
(video/build/scene/ for the launch film; HORIZON_FILM picks another, see film.py).

    blender -b --factory-startup --python video/blender/scene.py -- [options]

Options (after the --):
    --quality preview|final   preview = half resolution, fewer samples
    --frames A-B              render these frames (1-based, inclusive); default all
    --stills F,F,...          render single frames to <out>/still_####.png instead
    --out DIR                 where frames go (default <build>/frames/<quality>)
    --save                    also save <build>/horizon-arm[-name].blend (open it to inspect)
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
sys.path[:0] = [str(HERE), str(HERE.parent)]
import look

import cameras
import film

FILM = film.current()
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


WIRE_R = 0.00032  # m, radius of the CAD wireframe's edge tubes


def make_wire(name, meshes, key):
    """The B-rep edges of a part (export_scene.edge_lines) as a thin tube curve, or None."""
    if f"{key}/ep" not in meshes:
        return None
    pts, counts = meshes[f"{key}/ep"], meshes[f"{key}/ec"]
    cu = bpy.data.curves.new(f"{name} edges", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = WIRE_R
    cu.bevel_resolution = 0
    cu.use_fill_caps = False
    start = 0
    for c in counts:
        sp = cu.splines.new("POLY")
        sp.points.add(int(c) - 1)
        seg = np.c_[pts[start : start + c], np.ones(c)]
        sp.points.foreach_set("co", seg.ravel())
        start += c
    return cu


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


def shot_camera(shot, first, count, paths):
    """A camera object keyed over its shot's frames [first, first+count), from the
    path cameras.py computed (the same one titles.py projects with)."""
    spec = shot["camera"]
    data = bpy.data.cameras.new(shot["name"])
    data.sensor_width = cameras.SENSOR
    data.sensor_fit = "HORIZONTAL"
    data.clip_start, data.clip_end = 0.01, 40.0
    ortho = paths["ortho"][first : first + count]
    if ortho.max() > 0:
        data.type = "ORTHO"
    data.dof.use_dof = bool(ortho.max() == 0)
    data.dof.aperture_fstop = spec["fstop"]
    data.dof.aperture_blades = 7
    cam = link(bpy.data.objects.new(f"cam {shot['name']}", data))
    span = slice(first, first + count)
    rots, prev = [], None
    for m in paths["rot"][span]:
        rot = (
            Matrix(m.tolist()).to_euler("XYZ", prev) if prev else Matrix(m.tolist()).to_euler("XYZ")
        )
        rots.append(rot)
        prev = rot
    f0 = first + 1  # Blender frames are 1-based
    pos = paths["pos"][span]
    for i in range(3):
        bake(cam, "location", pos[:, i], i, f0)
        bake(cam, "rotation_euler", [r[i] for r in rots], i, f0)
    if data.type == "ORTHO":
        bake(data, "ortho_scale", ortho, 0, f0)
    else:
        bake(data, "lens", paths["lens"][span], 0, f0)
        bake(data, "dof.focus_distance", paths["focus"][span], 0, f0)
    return cam


# --- Build -------------------------------------------------------------------------------

MOVING = cameras.MOVING


def light_levels(cues, n, fps):
    """Per channel, its level on every frame from the LIGHTS cues: (time, ramp, values),
    eased in and out, or (time, ramp, values, "linear") at a constant speed."""
    levels, current = {}, {}
    t = np.arange(n) / fps
    for time, ramp, values, *how in cues:
        for ch, v in values.items():
            arr = levels.setdefault(ch, np.zeros(n))
            start = current.get(ch, 0.0)
            if ramp <= 0:
                arr[t >= time] = v
            else:
                u = np.clip((t - time) / ramp, 0, 1)
                s = u if how == ["linear"] else u * u * (3 - 2 * u)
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
    colors = s.get("colors", {})
    mats = look.Materials(
        {v: k for k, v in s["palette"].items()}, colors.get("accent"), build=s.get("wire", False)
    )

    def wire(name, key, parent, data=None):
        """The part's glowing edges, riding with it (the CAD film only)."""
        cu = data or (make_wire(name, meshes, key) if s.get("wire") else None)
        if cu is None:
            return None
        if not cu.materials:
            cu.materials.append(mats.wire())
        link(bpy.data.objects.new(f"{name} edges", cu), parent)
        return cu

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
        me.materials.append(look.object_material(mats, o, s["look"]))
        wire(o["name"], o["mesh"], obj)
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
    body_mesh, cap_mesh, piece_wire = {}, {}, {}
    for p in s["pieces"]:
        k = p["kind"]
        if k not in body_mesh:
            body_mesh[k] = make_mesh(f"piece {k}", meshes, f"piece_{k}_body")
            if s.get("wire"):
                piece_wire[k] = make_wire(f"piece {k}", meshes, f"piece_{k}_body")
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
        if piece_wire.get(k):
            wire(f"piece {p['id']}", None, body, piece_wire[k])
        x, y, z, rz = p["pose"]
        body.location = (x * M, y * M, z * M)
        body.rotation_euler = (0, 0, math.radians(rz))
        if p["id"] in s["piece_tracks"]:
            arr = np.asarray(s["piece_tracks"][p["id"]])
            bake_transform(body, arr[:, :3], arr[:, 3])

    # Studio, lights, and the light channels over time.
    lamp = Vector(s["anchors"]["lamp"]) * M
    look.setup(s["look"], mats, scene, lamp, Vector(s["anchors"]["mate"]) * M, colors)
    levels = light_levels(s["lights"], n, fps)
    magnet = np.convolve(np.asarray(tr["magnet"]), np.ones(5) / 5, mode="same")
    levels["nose"] = levels.get("power", np.zeros(n)) * (1 + 3 * magnet)
    for channel, targets in mats.channels.items():
        level = levels.get(channel, np.zeros(n))
        for id_data, path, scale in targets:
            bake(id_data, path, level * scale)

    # Cameras: one per shot, switched by timeline markers.
    paths = cameras.film_paths(s)
    first = 0
    for shot in s["shots"]:
        count = round(shot["duration"] * fps)
        cam = shot_camera(shot, first, count, paths)
        marker = scene.timeline_markers.new(shot["name"], frame=first + 1)
        marker.camera = cam
        if first == 0:
            scene.camera = cam
        first += count
    hide(s, groups)
    return scene


def hide(s, groups):
    """Groups a shot leaves out (its "hide" option), as a drawing omits a part: the
    lamp over a plan view, say."""
    fps, first, keys = s["fps"], 0, {}
    for shot in s["shots"]:
        count = round(shot["duration"] * fps)
        for g in shot.get("hide", ()):
            keys.setdefault(g, []).append((first + 1, first + count + 1))
        first += count
    for g, spans in keys.items():
        for obj in groups[g].children_recursive:
            obj.hide_render = False
            obj.keyframe_insert("hide_render", frame=1)
            for a, b in spans:
                for frame, hidden in ((a, True), (b, False)):
                    obj.hide_render = hidden
                    obj.keyframe_insert("hide_render", frame=frame)


def sharp_cuts(scene, s):
    """No motion blur on the frames either side of a cut. Blender blurs between a frame
    and its neighbour, and across a cut the arm jumps to the next shot's pose, which
    smeared it over the last frame of one shot and the first of the next."""
    shutter = scene.render.motion_blur_shutter
    path = "render.motion_blur_shutter"
    first = 0
    for shot in s["shots"][:-1]:
        first += round(shot["duration"] * s["fps"])
        cut = first + 1  # 1-based first frame of the next shot
        for frame, value in ((cut - 2, shutter), (cut - 1, 0.0), (cut, 0.0), (cut + 1, shutter)):
            scene.render.motion_blur_shutter = value
            scene.keyframe_insert(path, frame=frame)
    scene.render.motion_blur_shutter = shutter
    ad = scene.animation_data
    if ad and ad.action:
        bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        for fc in bag.fcurves:
            if fc.data_path == path:
                for k in fc.keyframe_points:
                    k.interpolation = "CONSTANT"


def main():
    a = args()
    s = json.loads((FILM.scene / "scene.json").read_text())
    meshes = np.load(FILM.scene / "meshes.npz")
    scene = build(s, meshes)
    w, h = s["resolution"]
    res = (w, h) if a.quality == "final" else (w // 2, h // 2)
    look.render_settings(scene, a.quality, res, s["look"])
    sharp_cuts(scene, s)
    if a.save or a.no_render:
        bpy.ops.wm.save_as_mainfile(filepath=str(FILM.blend))
    if a.no_render:
        return
    out = Path(a.out) if a.out else FILM.build / "frames" / a.quality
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
