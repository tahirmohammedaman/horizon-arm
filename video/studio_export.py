"""Export the CAD for the Blender studio file (video/build/studio/).

    uv run video/studio_export.py         # make.py studio runs this for you

The studio is a .blend to explore the design in, not a film: every part in a
collection per assembly, the pieces in the starting position, and a short demo on
the timeline where the arm plays its first two moves (1. e4 and 2. Nf3, as white)
and docks again. The motion is the real kinematics, as in the films.

Writes
  meshes.npz    every part, tessellated (the same as the films' export)
  studio.json   the objects, the pieces, the demo's motion per frame, and the points
                the cameras look at
"""

import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "cad"), str(HERE)]

import animate
import board
import config as C
import effector
import export_scene as X
import lamp
import link1
import link2
import pieces
import shoulder
import spine
import storage
from assembly import arm_locations

OUT = HERE / "build" / "studio"
FPS = 30
DEMO = ("e2e4", "g1f3")  # the arm's moves in the demo, one trip off the dock


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    meshes = X.Meshes()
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
        objects += X.group_objects(meshes, group, compound)
        print(f"  {group:9s} {sum(o['group'] == group for o in objects):3d} objects")
    X.explode_offsets(objects)  # the launch film's exploded view

    for kind in C.PIECE_H:
        meshes.add(f"piece_{kind}_body", pieces.body(kind))
        meshes.add(f"piece_{kind}_cap", pieces.cap(kind))
    start = pieces.with_spare_queen(pieces.start_squares())
    piece_list = [
        {"id": sq, "color": color, "kind": kind, "pose": list(pieces.placement(sq, color))}
        for sq, (color, kind) in start.items()
    ]

    # The demo: dock -> e2e4 -> g1f3 -> dock, sampled on every frame.
    steps = [animate.split_move(m) for m in DEMO]
    transfers = [(src, dst, start[src][1], src) for src, dst in steps]
    keyframes = animate.plan_transfers([t[:3] for t in transfers])
    ptracks = X.piece_tracks(keyframes, transfers, [], start)
    n = round(keyframes[-1][0] * FPS) + 1
    tracks = {g: [] for g in X.MOVING} | {"magnet": []}
    piece_frames = {pid: [] for pid in ptracks}
    for f in range(n):
        (t1, t2, z, holding), i, w = X.sample(keyframes, f / FPS)
        locs, turns = arm_locations(t1, t2, z), X.group_angles(t1, t2)
        for g in X.MOVING:
            p = locs[g].position
            tracks[g].append([p.X, p.Y, p.Z, turns[g]])
        tracks["magnet"].append(1.0 if holding else 0.0)
        for pid, track in ptracks.items():
            a, b = track[i], track[min(i + 1, len(track) - 1)]
            piece_frames[pid].append([a[j] + (b[j] - a[j]) * w for j in range(4)])

    # Moments worth a marker on the timeline: each pick-up and set-down.
    markers, k = [], 0
    for a, b in itertools.pairwise(keyframes):
        if a[4] != b[4]:
            src, dst = steps[k]
            markers.append([round(b[0] * FPS) + 1, f"pick up {src}" if b[4] else f"set down {dst}"])
            k += 0 if b[4] else 1
    carry = [m[0] for m in markers if m[1].startswith("set down")][-1] - round(1.5 * FPS)

    lo = np.min([o["bbox"][0] for o in objects], axis=0)
    hi = np.max([o["bbox"][1] for o in objects], axis=0)
    scene = {
        "fps": FPS,
        "frames": n,
        "hero_frame": carry,  # the frame the file opens on: the knight in flight
        "objects": objects,
        "pieces": piece_list,
        "tracks": tracks,
        "piece_tracks": piece_frames,
        "markers": markers,
        "palette": {k: v for v, k in X.PALETTE.items()},
        "anchors": X.anchors() | {"elbow_reach": C.L1 + C.L2},
        "bounds": [lo.tolist(), hi.tolist()],
    }
    np.savez_compressed(OUT / "meshes.npz", **meshes.arrays)
    (OUT / "studio.json").write_text(json.dumps(scene))
    print(
        f"studio export: {len(objects)} objects, {len(piece_list)} pieces, "
        f"{meshes.count:,} triangles, {n} frames, {time.time() - t0:.0f} s"
    )


if __name__ == "__main__":
    main()
