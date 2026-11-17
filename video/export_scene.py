"""Export everything the film needs from the CAD into video/build/scene/.

    uv run video/export_scene.py

Writes
  meshes.npz   every printed and bought part, tessellated with true surface normals,
               in metres, each in its group's own frame (see assembly.py)
  scene.json   the objects (group, colour, exploded-view offset), the film's frame-by-
               frame motion (arm groups, moving pieces, lift, magnet, explode), the
               storyboard with its points resolved, and the facts the titles quote

The arm's motion comes from the real kinematics: poses from kinematics.ik(), group
placements from assembly.arm_locations(), the move sequence from animate.plan_transfers().
"""

import hashlib
import itertools
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "cad"), str(HERE)]

from build123d import Location
from OCP.BRep import BRep_Tool
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

import animate
import board
import config as C
import effector
import export
import lamp
import link1
import link2
import pieces
import shoulder
import spine
import storage
import storyboard as SB
from assembly import arm_locations
from kinematics import all_targets, ik, problems, target_xy

OUT = HERE / "build" / "scene"
MM = 0.001  # mesh vertices are written in metres
TOLERANCE = 0.03  # mm, tessellation chord error
ANGULAR = 0.2  # rad; true normals keep curved faces smooth at this coarseness
MOVING = ("pod", "link1", "link2", "effector")  # the arm groups, as in assembly.py
SPIN_PER_MM = 360.0 / C.LEADSCREW_LEAD  # lead screw turn per mm of lift


# --- Geometry --------------------------------------------------------------------------


def tessellate(shape):
    """(vertices m, normals, triangles) of a shape, one vertex set per B-rep face, so
    face edges stay crisp and each face is smooth."""
    BRepMesh_IncrementalMesh(shape.wrapped, TOLERANCE, False, ANGULAR, True)
    verts, norms, tris, offset = [], [], [], 0
    explorer = TopExp_Explorer(shape.wrapped, TopAbs_FACE)
    while explorer.More():
        face = TopoDS.Face(explorer.Current())
        explorer.Next()
        loc = TopLoc_Location()
        poly = BRep_Tool.Triangulation_s(face, loc)
        if poly is None:
            continue
        if not poly.HasNormals():
            BRepLib_ToolTriangulatedShape.ComputeNormals_s(face, poly)
        trsf = loc.Transformation()
        flip = face.Orientation() == TopAbs_REVERSED
        for i in range(1, poly.NbNodes() + 1):
            p = poly.Node(i).Transformed(trsf)
            n = poly.Normal(i).Transformed(trsf)
            verts.append((p.X(), p.Y(), p.Z()))
            norms.append((-n.X(), -n.Y(), -n.Z()) if flip else (n.X(), n.Y(), n.Z()))
        for t in poly.Triangles():
            a, b, c = t.Value(1), t.Value(2), t.Value(3)
            tris.append(
                (a + offset - 1, c + offset - 1, b + offset - 1)
                if flip
                else (a + offset - 1, b + offset - 1, c + offset - 1)
            )
        offset += poly.NbNodes()
    return (
        np.asarray(verts, np.float32).reshape(-1, 3) * MM,
        np.asarray(norms, np.float32).reshape(-1, 3),
        np.asarray(tris, np.int32).reshape(-1, 3),
    )


def leaves(shape, acc=None, color=None):
    """(label, shape in the group frame, colour) for every leaf under a compound.

    A moved compound keeps its children unmoved and its move in .location, so the
    ancestors' locations are composed down to each leaf.
    """
    acc = acc or Location()
    color = shape.color if getattr(shape, "color", None) is not None else color
    kids = getattr(shape, "children", ())
    if not kids:
        yield shape.label, shape.moved(acc), color
        return
    for kid in kids:
        yield from leaves(kid, acc * shape.location, color)


def hex_color(color) -> str:
    r, g, b, _ = tuple(color)
    return "#{:02X}{:02X}{:02X}".format(*(round(c * 255) for c in (r, g, b)))


PALETTE = {
    v: k for k, v in vars(C).items() if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v)
}


class Meshes:
    def __init__(self):
        self.arrays, self.count = {}, 0

    def add(self, key, shape, pivot=(0.0, 0.0, 0.0)):
        v, n, f = tessellate(shape)
        self.arrays[f"{key}/v"] = v - np.asarray(pivot, np.float32) * MM
        self.arrays[f"{key}/n"] = n
        self.arrays[f"{key}/f"] = f
        self.count += len(f)
        return key


def group_objects(meshes, group, compound):
    """Objects of one CAD group. Each top-level child is a 'part' for the exploded view."""
    objects = []
    for part in compound.children:
        for i, (label, shape, color) in enumerate(leaves(part)):
            name = part.label if label == part.label else f"{part.label} / {label}"
            if i and label == part.label:
                name += f" {i}"
            key = re.sub(r"\W+", "_", f"{group}_{name}").strip("_").lower()
            obj = {"name": name, "group": group, "part": part.label, "color": hex_color(color)}
            obj["role"] = PALETTE.get(obj["color"])
            bb = shape.bounding_box()
            pivot = (0.0, 0.0, 0.0)
            if group == "spine" and part.label == "cable chain":  # grows with the lift
                pivot = ((bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2, bb.min.Z)
                obj["stretch"] = bb.max.Z - bb.min.Z
            if group == "spine" and part.label in ("Z lead screw (T8)", "Z coupler"):
                pivot = (C.Z_SCREW_X, C.Z_SCREW_Y, 0.0)
                obj["spin"] = SPIN_PER_MM
            obj["pivot"] = list(pivot)
            obj["mesh"] = meshes.add(key, shape, pivot)
            obj["bbox"] = [list(bb.min), list(bb.max)]
            objects.append(obj)
    return objects


def explode_offsets(objects):
    """Exploded-view offset (mm, group frame) and start delay (0..1) per object."""
    for group, spec in SB.EXPLODE.items():
        objs = [o for o in objects if o["group"] == group]
        if not objs:
            continue
        lo = np.min([o["bbox"][0] for o in objs], axis=0)
        hi = np.max([o["bbox"][1] for o in objs], axis=0)
        centre = (lo + hi) / 2
        parts = {}
        for o in objs:
            box = parts.setdefault(o["part"], [np.array(o["bbox"][0]), np.array(o["bbox"][1])])
            box[0], box[1] = np.minimum(box[0], o["bbox"][0]), np.maximum(box[1], o["bbox"][1])
        sxy, sz = spec["stretch"]
        offsets = {}
        for part, (plo, phi) in parts.items():
            d = (plo + phi) / 2 - centre
            off = [sxy * d[0], sxy * d[1], sz * d[2]]
            for pattern, fixed in spec["parts"].items():
                if re.search(pattern, part):
                    off = list(fixed)
                    break
            offsets[part] = [off[0], off[1], off[2] + spec["lift"]]
        heights = sorted({round(v[2], 3) for v in offsets.values()}, reverse=True)
        for o in objs:
            o["explode"] = offsets[o["part"]]
            # the highest flyers leave first; the groups follow each other down the arm
            rank = heights.index(round(o["explode"][2], 3)) / max(1, len(heights) - 1)
            o["delay"] = 0.25 * list(SB.EXPLODE).index(group) / len(SB.EXPLODE) + 0.15 * rank
    return objects


# --- The game ----------------------------------------------------------------------------


def parse_fen(fen):
    """square -> (colour, kind) from the board field of a FEN string."""
    squares = {}
    for i, row in enumerate(fen.split()[0].split("/")):
        f = 0
        for ch in row:
            if ch.isdigit():
                f += int(ch)
                continue
            squares["abcdefgh"[f] + str(8 - i)] = ("white" if ch.isupper() else "black", ch.upper())
            f += 1
    return squares


def game_transfers(squares):
    """(src, dst, kind, piece id) per pick-and-place for SB.MOVES; captures go to free pockets."""
    occupied = dict(squares)
    pockets = [n for n in (f"cap{s}{i}" for s in "LR" for i in range(1, 9)) if n not in occupied]
    ids = {sq: sq for sq in occupied}  # piece id = the square it starts the film on
    transfers = []
    for move in SB.MOVES:
        src, dst = animate.split_move(move)
        if dst in occupied:  # capture: the taken piece goes first
            pocket = pockets.pop(0)
            transfers.append((dst, pocket, occupied[dst][1], ids[dst]))
            occupied[pocket], ids[pocket] = occupied.pop(dst), ids.pop(dst)
        transfers.append((src, dst, occupied[src][1], ids[src]))
        occupied[dst], ids[dst] = occupied.pop(src), ids.pop(src)
    return transfers


def piece_tracks(keyframes, transfers, start):
    """Pose (x, y, z, rz) of every moving piece at every plan keyframe."""
    poses = {}
    for sq, (color, kind) in start.items():
        poses[sq] = list(pieces.placement(sq, color))
    tracks = {pid: [] for *_, pid in transfers}
    held, grip, step = None, None, 0
    for _, t1, t2, z, holding in keyframes:
        loc = arm_locations(t1, t2, z)["effector"]
        ex, ey, ez = loc.position
        ea = group_angles(t1, t2)["effector"]
        if holding and held is None:  # magnet on: remember the piece relative to the nose
            held = transfers[step][3]
            px, py, pz, pr = poses[held]
            c, s = math.cos(math.radians(-ea)), math.sin(math.radians(-ea))
            grip = (c * (px - ex) - s * (py - ey), s * (px - ex) + c * (py - ey), pz - ez, pr - ea)
        elif not holding and held is not None:  # magnet off: it stays where it is
            held, grip, step = None, None, step + 1
        if held:
            c, s = math.cos(math.radians(ea)), math.sin(math.radians(ea))
            gx, gy, gz, gr = grip
            poses[held] = [ex + c * gx - s * gy, ey + s * gx + c * gy, ez + gz, ea + gr]
        for pid, track in tracks.items():
            track.append(list(poses[pid]))
    return tracks


# --- The film's timeline -----------------------------------------------------------------


def group_angles(t1, t2):
    """World turn of each arm group (deg), straight from the joints so it never wraps."""
    return {"pod": 0.0, "link1": t1, "link2": t1 + t2, "effector": t1 + t2}


def ease(u):
    return animate.ease(min(1.0, max(0.0, u)))


def pose_joints(pose):
    if pose.get("park"):
        return C.PARK
    z = C.Z_TRAVEL if pose.get("z") is None else pose["z"]
    if "joints" in pose:
        return (*pose["joints"], z)
    (t1, t2), reason = ik(*target_xy(pose["square"]))
    if reason != "ok":
        raise SystemExit(f"storyboard pose over {pose['square']}: {reason}")
    return t1, t2, z


def sample(keyframes, t):
    """Joint state (t1, t2, z, holding) of the plan at time t (linear between keyframes)."""
    times = [k[0] for k in keyframes]
    t = min(max(t, 0.0), times[-1])
    i = max(0, min(len(times) - 2, int(np.searchsorted(times, t, side="right")) - 1))
    a, b = keyframes[i], keyframes[i + 1]
    u = 0.0 if b[0] == a[0] else (t - a[0]) / (b[0] - a[0])
    return tuple(a[j] + (b[j] - a[j]) * u for j in (1, 2, 3)) + (a[4],), i, u


def keyed(keys, t):
    """Smoothly interpolated value from [(t, v), ...] keys."""
    if not keys:
        return 0.0
    if t <= keys[0][0]:
        return keys[0][1]
    for (ta, va), (tb, vb) in itertools.pairwise(keys):
        if t <= tb:
            return va + (vb - va) * ease((t - ta) / (tb - ta))
    return keys[-1][1]


def timeline(keyframes, ptracks):
    n = round(sum(s["duration"] for s in SB.SHOTS) * SB.FPS)
    starts = np.cumsum([0] + [s["duration"] for s in SB.SHOTS])
    frames = {g: [] for g in MOVING}
    frames.update({"lift": [], "magnet": [], "explode": [], "shot": []})
    piece_frames = {pid: [] for pid in ptracks}
    game_time = 0.0  # the board shows the game as far as the film has played it
    for f in range(n):
        t = f / SB.FPS
        k = min(len(SB.SHOTS) - 1, int(np.searchsorted(starts, t, side="right")) - 1)
        shot, u = SB.SHOTS[k], t - starts[k]
        arm = shot["arm"]
        holding = False
        if arm["kind"] == "hold":
            t1, t2, z = pose_joints(arm["a"])
        elif arm["kind"] == "glide":
            a, b = pose_joints(arm["a"]), pose_joints(arm["b"])
            w = ease(u / shot["duration"]) if arm["ease"] == "inout" else u / shot["duration"]
            t1, t2, z = (a[i] + (b[i] - a[i]) * w for i in range(3))
            for check in (a, b):
                if problems(check[0], check[1], low=False):
                    raise SystemExit(f"shot {shot['name']}: {problems(check[0], check[1])}")
        else:
            game_time = arm["start"] + u
            (t1, t2, z, holding), _, _ = sample(keyframes, game_time)
        locs, turns = arm_locations(t1, t2, z), group_angles(t1, t2)
        for g in MOVING:
            p = locs[g].position
            frames[g].append([p.X, p.Y, p.Z, turns[g]])
        frames["lift"].append(z)
        frames["magnet"].append(1.0 if holding else 0.0)
        frames["explode"].append(keyed(shot["explode"], u))
        frames["shot"].append(k)
        _, i, w = sample(keyframes, game_time)
        for pid, track in ptracks.items():
            a, b = track[i], track[min(i + 1, len(track) - 1)]
            piece_frames[pid].append([a[j] + (b[j] - a[j]) * w for j in range(4)])
    return n, frames, piece_frames


# --- Points and facts --------------------------------------------------------------------


def anchors():
    return {
        "origin": (0.0, 0.0, 0.0),
        "board": (0.0, C.BASE_TO_BOARD + C.BOARD_W / 2, C.BOARD_T),
        "dock": (*C.DOCK_XY, C.PLINTH_H + C.DOCK_H),
        "lamp": (0.0, C.CAMERA_Y, C.CAMERA_Z),
        "spine_top": (0.0, C.SPINE_Y, C.SPINE_H),
    }


def resolve(point, start_squares):
    """Storyboard point -> [x, y, z] (mm), or {"track": name, "off": [...]} if it moves."""
    if isinstance(point, (list, tuple)):
        return [float(v) for v in point]
    name, off = point["at"], point["off"]
    if name in MOVING:
        return {"track": name, "off": off}
    if name.startswith("piece:"):
        return {
            "track": name,
            "off": off,
            "static": list(pieces.placement(name[6:], start_squares[name[6:]][0])),
        }
    named = anchors()
    if name in named:
        base = named[name]
    else:
        x, y = target_xy(name)
        base = (x, y, animate.stand_z(name))
    return [base[i] + off[i] for i in range(3)]


def facts(n_printed):
    reachable = sum(1 for xy in all_targets().values() if ik(*xy)[0] is not None)
    return {
        "reach": f"{C.L1 + C.L2:.0f}",
        "z_travel": f"{C.Z_TRAVEL:.0f}",
        "camera_z": f"{C.CAMERA_Z:.0f}",
        "targets": f"{reachable}",
        "printed": f"{n_printed}",
        "square": f"{C.SQUARE:.0f}",
        "move": SB.MOVE_LABEL,
    }


# --- Main --------------------------------------------------------------------------------


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    meshes = Meshes()
    objects = []
    groups = {
        "spine": spine.build(),
        "lamp": lamp.build(),
        "board": board.build(),
        "storage": storage.build(),
        "pod": shoulder.build(),
        "link1": link1.build(),
        "link2": link2.build(),
        "effector": effector.build(),
    }
    for group, compound in groups.items():
        objects += group_objects(meshes, group, compound)
        print(f"  {group:9s} {sum(o['group'] == group for o in objects):3d} objects")
    explode_offsets(objects)

    # Pieces: one mesh per kind (body and cap), instanced on every square.
    for kind in C.PIECE_H:
        meshes.add(f"piece_{kind}_body", pieces.body(kind))
        meshes.add(f"piece_{kind}_cap", pieces.cap(kind))
    start = pieces.with_spare_queen(parse_fen(SB.FEN))
    piece_list = [
        {"id": sq, "color": color, "kind": kind, "pose": list(pieces.placement(sq, color))}
        for sq, (color, kind) in start.items()
    ]

    transfers = game_transfers(start)
    keyframes = animate.plan_transfers([(s, d, k) for s, d, k, _ in transfers])
    ptracks = piece_tracks(keyframes, transfers, start)
    n, frames, piece_frames = timeline(keyframes, ptracks)

    n_printed = sum(len(m.printed()) for m in export.PARTS.values())
    numbers = facts(n_printed)
    shots = []
    for s in SB.SHOTS:
        cam = dict(s["camera"])
        for key in ("pos", "target", "focus"):
            if key in cam:
                cam[key] = [resolve(p, start) for p in cam[key]]
        if "orbit" in cam:
            cam["orbit"] = {**cam["orbit"], "center": resolve(cam["orbit"]["center"], start)}
        titles = [
            {**t, "text": t["text"].format(**numbers), "sub": t["sub"].format(**numbers)}
            for t in s["titles"]
        ]
        shots.append({**s, "camera": cam, "titles": titles})

    digest = hashlib.sha1()
    for key in sorted(meshes.arrays):
        digest.update(key.encode() + meshes.arrays[key].tobytes())
    scene = {
        "mesh_hash": digest.hexdigest(),  # lets make.py notice a geometry change
        "fps": SB.FPS,
        "frames": n,
        "title": SB.TITLE,
        "facts": numbers,
        "palette": {name: value for value, name in PALETTE.items()},
        "objects": objects,
        "pieces": piece_list,
        "transfers": [list(t) for t in transfers],
        "game_length": keyframes[-1][0],
        "shots": shots,
        "lights": SB.LIGHTS,
        "anchors": anchors(),
        "camera_fov": list(C.CAMERA_FOV),
        "tracks": frames,
        "piece_tracks": piece_frames,
    }
    np.savez_compressed(OUT / "meshes.npz", **meshes.arrays)
    (OUT / "scene.json").write_text(json.dumps(scene))
    print(
        f"{len(objects)} objects + {len(piece_list)} pieces, {meshes.count / 1e6:.2f} M triangles, "
        f"{n} frames ({n / SB.FPS:.1f} s), game {keyframes[-1][0]:.1f} s, "
        f"written to {OUT.relative_to(HERE.parent)} in {time.time() - t0:.0f} s"
    )


if __name__ == "__main__":
    main()
