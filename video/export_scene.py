"""Export everything the film needs from the CAD into its build folder's scene/
(video/build/scene/ for the launch film; see film.py).

    uv run video/export_scene.py          # HORIZON_FILM=<name> for another film

Writes
  meshes.npz   every printed and bought part, tessellated with true surface normals,
               in metres, each in its group's own frame (see assembly.py)
  scene.json   the objects (group, colour, exploded-view offset), the film's frame-by-
               frame motion (arm groups, moving pieces, lift, magnet, explode), the
               storyboard with its points resolved, and the facts the titles quote

The arm's motion comes from the real kinematics: poses from kinematics.ik(), group
placements from assembly.arm_locations(), the move sequence from animate.plan_transfers().
"""

import contextlib
import hashlib
import io
import itertools
import json
import math
import os
import re
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "cad"), str(HERE)]

from build123d import Location, Vector
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.GCPnts import GCPnts_TangentialDeflection
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

import animate
import board
import budget
import config as C
import effector
import export
import film
import lamp
import link1
import link2
import pieces
import shoulder
import spine
import storage
from assembly import arm_locations
from kinematics import (
    all_targets,
    ik,
    keepout,
    problems,
    reach_limits,
    spine_gap,
    target_xy,
)

FILM = film.current()
SB = FILM.storyboard()
OUT = FILM.scene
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


def edge_lines(shape, angular=0.25, chord=0.4):
    """The B-rep edges of a shape as polylines (mm): the lines a CAD viewport draws.
    Returns (points (N, 3), point count of each polyline)."""
    pts, counts = [], []
    for e in shape.edges():  # each edge once, though two faces share it
        edge = e.wrapped
        if BRep_Tool.Degenerated_s(edge):
            continue
        sampler = GCPnts_TangentialDeflection(BRepAdaptor_Curve(edge), angular, chord)
        n = sampler.NbPoints()
        if n < 2:
            continue
        for i in range(1, n + 1):
            p = sampler.Value(i)
            pts.append((p.X(), p.Y(), p.Z()))
        counts.append(n)
    return np.asarray(pts, np.float32).reshape(-1, 3), np.asarray(counts, np.int32)


def drawing_lines(edges, step=0.6):
    """2D edges from a hidden-line projection -> polylines [[x, y, x, y, ...], ...] (mm)."""
    lines = []
    for e in edges:
        n = max(2, min(80, int(e.length / step) + 2))
        pts = [e.position_at(i / (n - 1)) for i in range(n)]
        lines.append([round(v, 2) for p in pts for v in (p.X, p.Y)])
    return lines


class Meshes:
    def __init__(self):
        self.arrays, self.count, self.edges = {}, 0, 0

    def add(self, key, shape, pivot=(0.0, 0.0, 0.0)):
        v, n, f = tessellate(shape)
        self.arrays[f"{key}/v"] = v - np.asarray(pivot, np.float32) * MM
        self.arrays[f"{key}/n"] = n
        self.arrays[f"{key}/f"] = f
        self.count += len(f)
        if getattr(SB, "EDGES", False):  # the CAD wireframe (blender/scene.py draws it)
            e, c = edge_lines(shape)
            if len(c):
                self.arrays[f"{key}/ep"] = (e - np.asarray(pivot, np.float32)) * MM
                self.arrays[f"{key}/ec"] = c
                self.edges += len(c)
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
    explode = getattr(SB, "EXPLODE", {})
    for group, spec in explode.items():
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
            o["delay"] = 0.25 * list(explode).index(group) / len(explode) + 0.15 * rank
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


FULL_SET = {"K": 1, "Q": 1, "R": 2, "B": 2, "N": 2, "P": 8}


def with_captured(squares):
    """The board plus the pieces already taken before the film's position: the arm's
    captures (the human's colour) in its fans, the human's in the rails."""
    arm = C.ARM_PLAYS
    out = dict(squares)
    fans = [n for n in fan_names() if n not in out]
    rails = [n for n in rail_names() if n not in out]
    for color in ("white", "black"):
        store = rails if color == arm else fans
        have = [k for c, k in squares.values() if c == color]
        for kind, count in FULL_SET.items():
            for _ in range(count - have.count(kind)):
                out[store.pop(0)] = (color, kind)
    return out


def fan_names():
    return [f"cap{s}{i}" for s in "LR" for i in range(1, 9)]


def rail_names():
    return [f"rail{s}{i}" for s in "LR" for i in range(1, C.RAIL_SLOTS + 1)]


HOME_RANKS = {"white": ("1", "2"), "black": ("8", "7")}
BACK_RANK = {"a": "R", "b": "N", "c": "B", "d": "Q", "e": "K", "f": "B", "g": "N", "h": "R"}
SPARE = "capR8"  # the promotion queen's pocket (pieces.with_spare_queen); it stays there


def home_squares(color, kind):
    back, front = HOME_RANKS[color]
    if kind == "P":
        return [f + front for f in "abcdefgh"]
    return [f + back for f in "abcdefgh" if BACK_RANK[f] == kind]


def reset_moves(occupied, start_at):
    """(src, dst) moves that put every piece back on its starting square, from wherever
    it is (board, fans, rails), in an order that never sets a piece down on another.

    Each home square goes to the nearest piece of its kind that is not home yet; the
    spare queen stays in its pocket. Of the moves that can be made, the one whose piece
    is nearest the nose goes next (the nose starts at `start_at`, the dock).
    """
    todo = {}
    for color in HOME_RANKS:
        for kind in FULL_SET:
            homes = home_squares(color, kind)
            mine = [s for s, ck in occupied.items() if ck == (color, kind) and s != SPARE]
            free = [h for h in homes if h not in mine]
            movers = [s for s in mine if s not in homes]
            for h in free:
                if not movers:
                    break
                src = min(movers, key=lambda s: math.dist(target_xy(s), target_xy(h)))
                movers.remove(src)
                todo[src] = h
    where, moves = set(occupied), []
    nose = start_at
    while todo:
        ready = [s for s, d in todo.items() if d not in where]
        if not ready:  # a ring of pieces on each other's squares: park one in a free pocket
            src = next(iter(todo))
            pocket = next(n for n in fan_names() if n not in where)
            moves.append((src, pocket))
            where.remove(src)
            where.add(pocket)
            todo[pocket] = todo.pop(src)
            continue
        src = min(ready, key=lambda s: math.dist(nose, target_xy(s)))
        dst = todo.pop(src)
        moves.append((src, dst))
        where.remove(src)
        where.add(dst)
        nose = target_xy(dst)
    return moves


def game_plan(squares):
    """Play SB.GAME from the start position.

    Returns (keyframes, arm transfers, snaps, events):
      keyframes  (time, theta1, theta2, z, holding), the arm's moves end to end; between
                 them it waits on its dock while the human thinks (SB.HUMAN_THINKS)
      arm transfers  (src, dst, kind, piece id) per pick-and-place, in magnet order
      snaps      (time, [(piece id, dst, colour)]): the human's moves, which happen at
                 once (the film only ever sees them through a cut or the robot's camera)
      events     {"t", "who", "kind" ("drop" | "human"), "move", "square", "taken" (the
                 storage slot of a captured piece), "victim" (that piece)} for the titles
    A capture takes the victim off first: the arm's go to its fans, the human's to the rails.
    Arm moves in a row are one trip off the dock. The arm move "reset" puts every
    piece back on its starting square (reset_moves).
    """
    occupied = dict(squares)
    fans = [n for n in fan_names() if n not in occupied]
    rails = [n for n in rail_names() if n not in occupied]
    ids = {sq: sq for sq in occupied}  # piece id = the square it starts the film on
    p1, p2, park_z = C.PARK
    keyframes, arm_steps, snaps, events, t0 = [], [], [], [], 0.0
    trip = []  # the arm's steps not yet flown: (src, dst, kind, piece id, move, slot)
    victims = {}  # storage slot -> the piece taken to it: {"color", "kind", "id"}

    def go(src, dst):
        occupied[dst], ids[dst] = occupied.pop(src), ids.pop(src)

    def fly():
        nonlocal t0
        if not trip:
            return
        plan = animate.plan_transfers([step[:3] for step in trip])
        drops = [f[0] for f, g in itertools.pairwise(plan) if f[4] and not g[4]]
        for (_, d, _, _, move, slot), t in zip(trip, drops, strict=True):
            events.append(
                {
                    "t": t0 + t,
                    "who": "arm",
                    "kind": "drop",
                    "move": move,
                    "square": d,
                    "taken": slot,
                    "victim": victims.get(slot),
                }
            )
        keyframes.extend((t0 + f[0], *f[1:]) for f in plan)
        arm_steps.extend(step[:4] for step in trip)
        t0 += plan[-1][0]
        trip.clear()

    for who, move in SB.GAME:
        if move == "reset":
            pairs = reset_moves(occupied, C.DOCK_XY)
        else:
            pairs = [animate.split_move(move)]
        for src, dst in pairs:
            label = move if move != "reset" else src + dst
            steps, slot = [], None
            if dst in occupied:  # capture: the taken piece goes first
                slot = (fans if who == "arm" else rails).pop(0)
                victims[slot] = {
                    "color": occupied[dst][0],
                    "kind": occupied[dst][1],
                    "id": ids[dst],
                }
                steps.append((dst, slot, occupied[dst][1], ids[dst], label, slot))
                go(dst, slot)
            steps.append((src, dst, occupied[src][1], ids[src], label, slot))
            go(src, dst)
            if who == "arm":
                trip.extend(steps)
                continue
            fly()
            t = t0 + SB.HUMAN_THINKS / 2
            if not keyframes:
                keyframes.append((0.0, p1, p2, park_z, False))
            keyframes += [(t, p1, p2, park_z, False), (t + 1e-3, p1, p2, park_z, False)]
            snaps.append((t, [(pid, d, occupied[d][0]) for _, d, _, pid, _, _ in steps]))
            events.append(
                {
                    "t": t,
                    "who": who,
                    "kind": "human",
                    "move": move,
                    "square": dst,
                    "taken": slot,
                    "victim": victims.get(slot),
                }
            )
            t0 += SB.HUMAN_THINKS
            keyframes.append((t0, p1, p2, park_z, False))
    fly()
    if not keyframes:  # no game in this film: the arm stays on its dock
        keyframes = [(0.0, p1, p2, park_z, False), (1.0, p1, p2, park_z, False)]
    return keyframes, arm_steps, snaps, events


def piece_tracks(keyframes, transfers, snaps, start):
    """Pose (x, y, z, rz) of every moving piece at every plan keyframe."""
    poses = {}
    for sq, (color, kind) in start.items():
        poses[sq] = list(pieces.placement(sq, color))
    tracks = {pid: [] for *_, pid in transfers}
    tracks.update({pid: [] for _, moved in snaps for pid, _, _ in moved})
    pending = list(snaps)
    held, grip, step = None, None, 0
    for tk, t1, t2, z, holding in keyframes:
        while pending and tk > pending[0][0]:  # the human's move has happened
            for pid, dst, color in pending.pop(0)[1]:
                poses[pid] = list(pieces.placement(dst, color))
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


def game_clock(speed, u):
    """Game seconds played u seconds into a shot, at a rate keyed [(t, rate), ...]
    (linear between keys, held after the last): a speed ramp."""
    played = 0.0
    for (ta, ra), (tb, rb) in itertools.pairwise(
        [*speed, (max(u, speed[-1][0]) + 1, speed[-1][1])]
    ):
        if u <= ta:
            break
        t = min(u, tb)
        r_t = ra + (rb - ra) * (t - ta) / (tb - ta)
        played += (ra + r_t) / 2 * (t - ta)
    return played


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


SNAP_PULL = 0.12  # s: the crown's jump up to the magnet


def snap_lift(shot, u, z, rest, height, at):
    """A shot's snap=(piece, reach): once the nose comes within `reach` mm of the
    piece's crown, the magnet switches on and the piece jumps up to it (in SNAP_PULL s,
    accelerating), then rides with the nose. Returns (piece z, magnet on, snap time)."""
    tip = z + C.MAG_Z_MIN  # the nose's face, world z
    if at is None and tip - (rest + height) <= shot["snap"][1]:
        at = u
    if at is None:
        return rest, False, None
    p = min(1.0, (u - at) / SNAP_PULL) ** 2
    return rest + p * (tip - height - rest), True, at


def timeline(keyframes, ptracks, start):
    n = round(sum(s["duration"] for s in SB.SHOTS) * SB.FPS)
    starts = np.cumsum([0] + [s["duration"] for s in SB.SHOTS])
    frames = {g: [] for g in MOVING}
    frames.update({"lift": [], "magnet": [], "explode": [], "shot": [], "game": []})
    piece_frames = {pid: [] for pid in ptracks}
    game_time = 0.0  # the board shows the game as far as the film has played it
    snapped = {}  # shot index -> when its piece jumped to the magnet (s into the shot)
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
        elif arm["kind"] == "tour":  # pose to pose, an equal share of the shot each
            poses = [pose_joints(p) for p in arm["poses"]]
            legs = len(poses) - 1
            leg = min(legs - 1, int(u / shot["duration"] * legs))
            a, b = poses[leg], poses[leg + 1]
            w = ease(u / shot["duration"] * legs - leg)
            t1, t2, z = (a[i] + (b[i] - a[i]) * w for i in range(3))
        else:
            length = keyframes[-1][0]
            begin = arm["start"] + (length if arm["start"] < 0 else 0)
            scale = 1.0
            if "end" in arm:  # scale the ramp so the shot ends where asked
                end = arm["end"] + (length if arm["end"] < 0 else 0)
                scale = (end - begin) / game_clock(arm["speed"], shot["duration"])
            game_time = begin + scale * game_clock(arm["speed"], u)
            (t1, t2, z, holding), _, _ = sample(keyframes, game_time)
        locs, turns = arm_locations(t1, t2, z), group_angles(t1, t2)
        for g in MOVING:
            p = locs[g].position
            frames[g].append([p.X, p.Y, p.Z, turns[g]])
        lifted = None
        if shot.get("snap"):
            pid = shot["snap"][0]
            rest = ptracks[pid][0][2]
            lifted, held, snapped[k] = snap_lift(
                shot, u, z, rest, C.PIECE_H[start[pid][1]], snapped.get(k)
            )
            holding = holding or held
        frames["lift"].append(z)
        frames["magnet"].append(1.0 if holding else 0.0)
        frames["explode"].append(keyed(shot["explode"], u))
        frames["shot"].append(k)
        frames["game"].append(game_time if arm["kind"] == "game" else -1.0)
        _, i, w = sample(keyframes, game_time)
        for pid, track in ptracks.items():
            a, b = track[i], track[min(i + 1, len(track) - 1)]
            piece_frames[pid].append([a[j] + (b[j] - a[j]) * w for j in range(4)])
        if lifted is not None:
            piece_frames[shot["snap"][0]][-1][2] = lifted
    return n, frames, piece_frames


# --- Points and facts --------------------------------------------------------------------


def anchors():
    return {
        "origin": (0.0, 0.0, 0.0),
        "board": (0.0, C.BASE_TO_BOARD + C.BOARD_W / 2, C.BOARD_T),
        "dock": (*C.DOCK_XY, C.PLINTH_H + C.DOCK_H),
        "lamp": (0.0, C.CAMERA_Y, C.CAMERA_Z),
        "spine_top": (0.0, C.SPINE_Y, C.SPINE_H),
        "mate": (
            *target_xy(getattr(SB, "MATE_SQUARE", "e8")),
            C.BOARD_T + C.PIECE_H["K"] * 0.6,
        ),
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
    }


def film_colors():
    """The film's palette: PALETTES[PALETTE] in its storyboard, or the one named by
    HORIZON_PALETTE (make.py --palette, for trying them side by side). {} = v1's look."""
    palettes = getattr(SB, "PALETTES", {})
    name = os.environ.get("HORIZON_PALETTE") or getattr(SB, "PALETTE", None)
    if name and name not in palettes:
        raise SystemExit(f"no palette '{name}': {', '.join(palettes)}")
    return {"name": name, **palettes[name]} if name else {}


def budget_report():
    """budget.py's report as rows [section, label, value, flag], read from its own
    output, so the film quotes exactly what the script prints."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.suppress(SystemExit):
        budget.main()
    rows, section = [], ""
    for line in buf.getvalue().splitlines():
        if not line.strip():
            continue
        if not line.startswith("  "):
            section = line.strip()
            continue
        label, *rest = re.split(r"\s{2,}", line.strip())
        value = " ".join(rest)
        flag = value.split()[-1] if value.split()[-1] in ("ok", "CHECK", "FAIL") else ""
        rows.append([section, label, value[: len(value) - len(flag)].strip(), flag])
    return rows


def first_number(rows, label):
    """The first number on the budget row whose label starts with `label`."""
    row = next(r for r in rows if r[1].startswith(label))
    return float(re.search(r"-?\d+(\.\d+)?", row[2]).group())


def engineering_facts(rows, largest_body):
    """The numbers the technical film quotes, from config.py, the kinematics and the
    budget report (the same ones reach_check.py and budget.py print)."""
    targets = all_targets()
    far = max(math.hypot(*xy) for xy in targets.values())
    near, full = reach_limits()
    (_, d1_fold), _ = ik(*target_xy("d1"))
    kinds = {"squares": 0, "pockets": 0, "slots": 0}
    for name in targets:
        kinds[
            "pockets"
            if name.startswith("cap")
            else "slots"
            if name.startswith("rail")
            else "squares"
        ] += 1
    return {
        "king": f"{max(C.PIECE_H.values()):.0f}",
        "drop": f"{C.DROP:.0f}",
        "arm_clearance": f"{C.ARM_CLEARANCE:.0f}",
        "lift_clearance": f"{C.LIFT_CLEARANCE:.0f}",
        "pod_low": f"{C.MAG_Z_MIN + C.POD_UP:.0f}",
        "pod_high": f"{C.MAG_Z_MIN + C.POD_UP + C.Z_TRAVEL:.0f}",
        "ratio": f"{C.JOINT_PULLEY_TEETH / C.MOTOR_PULLEY_TEETH:.0f}",
        "motor_teeth": f"{C.MOTOR_PULLEY_TEETH}",
        "joint_teeth": f"{C.JOINT_PULLEY_TEETH}",
        "drive_belt": f"{2 * C.DRIVE_BELT_TEETH:.0f}",
        "drive_c": f"{C.DRIVE_C:.1f}",
        "elbow_belt": f"{2 * C.ELBOW_BELT_TEETH:.0f}",
        "elbow_teeth": f"{C.ELBOW_PULLEY_TEETH}",
        "l1": f"{C.L1:.0f}",
        "inertia_parallel": f"{first_number(rows, 'joint 1 (link 2 held parallel)'):.0f}",
        "inertia_rigid": f"{first_number(rows, 'for comparison: arm swung rigid'):.0f}",
        "reach_near": f"{near:.1f}",
        "reach_full": f"{full:.0f}",
        "farthest": f"{far:.1f}",
        "far_margin": f"{full - far:.1f}",
        **{k: f"{v}" for k, v in kinds.items()},
        "fold": f"{abs(d1_fold):.1f}",
        "fold_limit": f"{C.THETA2_MAX:.0f}",
        "bed": f"{C.PRINT_BED:.0f}",
        "largest": f"{largest_body:.0f}",
        "park_gap": f"{spine_gap(*C.PARK[:2]):.0f}",
        "keepout": f"{C.KEEPOUT_CLEARANCE:.0f}",
        "fov": "{:.0f} x {:.0f}".format(*C.CAMERA_FOV),
        "fov_need": re.sub(
            r"\s*/.*", "", next(r for r in rows if r[1].startswith("field of view"))[2]
        ).replace(" deg", ""),
        "px_mm": f"{first_number(rows, 'resolution on the board'):.1f}",
        "tip_mass": f"{first_number(rows, 'tip:'):.0f}",
        "arm_mass": f"{first_number(rows, 'whole arm'):.0f}",
    }


VIEWS = {  # a drawing's views: direction toward the viewer, and its up
    "top": ((0, 0, 1), (0, 1, 0)),
    "front": ((0, -1, 0), (0, 0, 1)),
    "side": ((1, 0, 0), (0, 0, 1)),
    "iso": ((1, -1, 0.8), (0, 0, 1)),
}


def drawings():
    """The manufacturing drawings a storyboard asks for (DRAWINGS): each part's
    hidden-line views, straight from the B-rep, with its real size, mass and bed fit."""
    sheets = []
    for spec in getattr(SB, "DRAWINGS", []):
        module = export.PARTS[spec["module"]]
        body = next(b for b in module.printed() if b.label == spec["part"])
        bb = body.bounding_box()
        centre = bb.center()
        views = {}
        for name, (toward, up) in VIEWS.items():
            eye = centre + Vector(toward) * 2000
            visible, hidden = body.project_to_viewport(eye, up, centre)
            lines_v, lines_h = drawing_lines(visible), drawing_lines(hidden)
            xs = [v for ln in lines_v for v in ln[0::2]]
            ys = [v for ln in lines_v for v in ln[1::2]]
            box = [min(xs), min(ys), max(xs), max(ys)]
            views[name] = {
                "visible": lines_v,
                "hidden": lines_h,
                "box": box,
                "symmetric": symmetry(lines_v, box),  # [about the vertical, the horizontal]
            }
        need, _ = export.bed_footprint(body)
        sheets.append(
            {
                **spec,
                "views": views,
                "size": [bb.size.X, bb.size.Y, bb.size.Z],
                "mass": budget.printed_mass([body]),
                "volume": body.volume,
                "bed": need,
                "faces": len(body.faces()),
                "edges": len(body.edges()),
                "round": bool(  # turned about Z: the top view is a circle
                    abs(bb.size.X - bb.size.Y) < 0.05 and all(views["top"]["symmetric"])
                ),
                "date": time.strftime("%Y-%m-%d"),
            }
        )
        print(f"  drawing   {spec['part']}: {sum(len(v['visible']) for v in views.values())} lines")
    return sheets


def symmetry(lines, box, grid=0.5, share=0.97):
    """Is a view's drawing symmetric about its box's vertical / horizontal centre line?
    (Then the drawing gets a chain centre line there, as a draughtsman would draw it.)
    True when nearly every line point has a mirror image within about a grid step."""
    pts = np.array([(ln[i], ln[i + 1]) for ln in lines for i in range(0, len(ln), 2)])
    cells = {(round(x / grid), round(y / grid)) for x, y in pts}
    near = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    out = []
    for axis in (0, 1):
        mid = (box[axis] + box[axis + 2]) / 2
        mirrored = pts.copy()
        mirrored[:, axis] = 2 * mid - mirrored[:, axis]
        hits = sum(
            any((round(x / grid) + dx, round(y / grid) + dy) in cells for dx, dy in near)
            for x, y in mirrored
        )
        out.append(bool(hits >= share * len(pts)))
    return out


def bill_of_materials(bodies):
    """Printed bodies per module (count and PETG mass), as budget.py weighs them."""
    rows = []
    for name, module in export.PARTS.items():
        mine = module.printed()
        rows.append([name, len(mine), round(budget.printed_mass(mine))])
    return rows


def code_lines(names):
    """The lines of cad/config.py that define these names, as written (the film quotes
    the source, so a design change shows up)."""
    src = (HERE.parent / "cad" / "config.py").read_text(encoding="utf-8").splitlines()
    out = []
    for name in names:
        i = next(i for i, ln in enumerate(src) if ln.startswith(f"{name} = "))
        value = getattr(C, name)
        out.append([i + 1, src[i], f"{value:g}" if isinstance(value, (int, float)) else ""])
    return out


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
    colors = film_colors()
    for o in objects:  # a colourway: the machine's accent parts in the film's accent
        if colors.get("machine") and o["role"] == "ACCENT":
            o["color"] = colors["accent"]
    xray = getattr(SB, "XRAY", None)  # housings the "xray" light channel fades to glass
    for o in objects:
        if xray and re.fullmatch(xray, o["name"]):
            o["xray"] = True

    # Pieces: one mesh per kind (body and cap), instanced on every square.
    for kind in C.PIECE_H:
        meshes.add(f"piece_{kind}_body", pieces.body(kind))
        meshes.add(f"piece_{kind}_cap", pieces.cap(kind))
    start = pieces.with_spare_queen(with_captured(parse_fen(SB.FEN)))
    piece_list = [
        {"id": sq, "color": color, "kind": kind, "pose": list(pieces.placement(sq, color))}
        for sq, (color, kind) in start.items()
    ]

    keyframes, transfers, snaps, events = game_plan(start)
    ptracks = piece_tracks(keyframes, transfers, snaps, start)
    for sh in SB.SHOTS:  # a piece the magnet snaps up outside the game moves too
        if sh.get("snap") and sh["snap"][0] not in ptracks:
            sq = sh["snap"][0]
            ptracks[sq] = [list(pieces.placement(sq, start[sq][0])) for _ in keyframes]
    n, frames, piece_frames = timeline(keyframes, ptracks, start)
    for e in events:  # the first film frame that shows each event (None: never on screen)
        e["frame"] = next(
            (
                f
                for f, g in enumerate(frames["game"])
                if g >= e["t"] and f and frames["game"][f - 1] < e["t"]
            ),
            None,
        )

    bodies = [b for m in export.PARTS.values() for b in m.printed()]
    numbers = facts(len(bodies))
    report = []
    if getattr(SB, "BUDGET", False):  # the technical film quotes the budget
        report = budget_report()
        largest = max(export.bed_footprint(b)[0] for b in bodies)
        numbers.update(engineering_facts(report, largest))
    cad_extras = {}
    if getattr(SB, "EDGES", False):  # the CAD film: wireframe, drawings, BOM, source
        bom = bill_of_materials(bodies)
        numbers["edges"] = f"{meshes.edges:,}"
        numbers["mass"] = f"{sum(r[2] for r in bom):,}"
        numbers["bodies_arm"] = (
            f"{sum(r[1] for r in bom if r[0] in ('shoulder', 'link1', 'link2', 'effector'))}"
        )
        cad_extras = {
            "drawings": drawings(),
            "bom": bom,
            "code": code_lines(getattr(SB, "CODE", [])),
            "edge_count": meshes.edges,
            "balloons": getattr(SB, "BALLOONS", []),  # exploded-view balloons
            "moves": getattr(SB, "MOVES", []),  # the game in notation, for the move list
        }

    def resolved(t):
        """A graphic with its text filled in and its points resolved."""
        out = {
            **t,
            "text": t["text"].format(**numbers),
            "sub": t["sub"].format(**numbers),
            "pin": resolve(t["pin"], start) if t.get("pin") else None,
        }
        for key in t.get("points", ()):
            out[key] = resolve(t[key], start)
        for key in ("label", "note"):
            if isinstance(t.get(key), str):
                out[key] = t[key].format(**numbers)
        return out

    shots = []
    for s in SB.SHOTS:
        cam = dict(s["camera"])
        for key in ("pos", "target", "focus"):
            if key in cam:
                cam[key] = [resolve(p, start) for p in cam[key]]
        if "orbit" in cam:
            cam["orbit"] = {**cam["orbit"], "center": resolve(cam["orbit"]["center"], start)}
        shots.append({**s, "camera": cam, "titles": [resolved(t) for t in s["titles"]]})

    digest = hashlib.sha1()
    for key in sorted(meshes.arrays):
        digest.update(key.encode() + meshes.arrays[key].tobytes())
    scene = {
        "mesh_hash": digest.hexdigest(),  # lets make.py notice a geometry change
        "film": FILM.name,
        "look": getattr(SB, "LOOK", "night"),  # the studio and light rig (blender/look.py)
        "resolution": list(getattr(SB, "RESOLUTION", (1920, 1080))),  # final; preview is half
        "fps": SB.FPS,
        "frames": n,
        "title": SB.TITLE,
        "facts": numbers,
        "budget": report,
        "colors": film_colors(),
        "palette": {name: value for value, name in PALETTE.items()},
        "objects": objects,
        "pieces": piece_list,
        "transfers": [list(t) for t in transfers],
        "game_length": keyframes[-1][0],
        "events": events,
        "targets": {name: [*xy, animate.stand_z(name)] for name, xy in all_targets().items()},
        "shots": shots,
        "lights": SB.LIGHTS,
        "anchors": anchors(),
        "camera_fov": list(C.CAMERA_FOV),
        "outlines": {  # plan-view link ends (radius at each end) and the spine's keep-out box,
            "link1": [C.LINK1_R_SHOULDER, C.LINK1_R_ELBOW],  # as kinematics.problems() tests them
            "link2": [C.LINK2_R_ELBOW, C.LINK2_R_TIP],
            "keepout": list(keepout()),
        },
        "tracks": frames,
        "piece_tracks": piece_frames,
        "wire": bool(getattr(SB, "EDGES", False)),  # wireframe and build channels
        **cad_extras,
    }
    np.savez_compressed(OUT / "meshes.npz", **meshes.arrays)
    (OUT / "scene.json").write_text(json.dumps(scene))
    print(
        f"{len(objects)} objects + {len(piece_list)} pieces, {meshes.count / 1e6:.2f} M triangles, "
        f"{n} frames ({n / SB.FPS:.1f} s), game {keyframes[-1][0]:.1f} s, "
        f"written to {OUT.relative_to(HERE.parent)} in {time.time() - t0:.0f} s"
    )
    for e in events:
        print(
            f"  game {e['t']:5.2f} s  {e['who']:5s} {e['kind']:5s} {e['move']}  frame {e['frame']}"
        )


if __name__ == "__main__":
    main()
