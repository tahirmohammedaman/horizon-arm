"""Play a move in the OCP CAD Viewer: the arm leaves its dock, moves a piece, and parks.

    uv run cad/animate.py                  # e2 to e4
    uv run cad/animate.py --move g1f3      # the knight; note how it turns with the forearm
    uv run cad/animate.py --move d1capL1   # any square, capture pocket or rail slot
    uv run cad/animate.py --speed 0.5      # half speed

The viewer's play/pause/scrub controls appear under the model. Joint motion is
planned in joint space with smooth starts and stops, and the arm always lifts to
carry height before it travels, which is how the real controller should move it.
"""

import argparse

import config as C
import pieces
from assembly import build_assembly
from kinematics import fan_targets, forward, ik, target_xy

STEP = 0.04  # seconds between keyframes
MOVING = ("shoulder pod", "link1", "link2", "effector", "carried piece")


def ease(u: float) -> float:
    """Smooth 0..1 ramp: zero velocity and acceleration at both ends."""
    return u * u * u * (10 - 15 * u + 6 * u * u)


def split_move(move: str) -> tuple[str, str]:
    """ "e2e4" -> ("e2", "e4"); also takes pocket and slot names, e.g. "d1capL1"."""
    for cut in range(2, len(move) - 1):
        try:
            target_xy(move[:cut]), target_xy(move[cut:])
            return move[:cut], move[cut:]
        except ValueError:
            continue
    raise SystemExit(f"cannot read the move '{move}'")


def stand_z(name: str) -> float:
    """Height of the surface a piece stands on at this target."""
    return C.TRAY_T - C.TRAY_POCKET_DEPTH if name in fan_targets() else C.BOARD_T


def plan(src: str, dst: str, kind: str) -> list[tuple[float, float, float, float, bool]]:
    """Keyframes (time, theta1, theta2, z, holding) for: dock -> src -> dst -> dock."""
    return plan_transfers([(src, dst, kind)])


def plan_transfers(
    transfers: list[tuple[str, str, str]],
) -> list[tuple[float, float, float, float, bool]]:
    """Keyframes (time, theta1, theta2, z, holding) for: dock -> each (src, dst, kind) -> dock.

    A capture is two transfers: the taken piece to a pocket, then the mover.
    """
    p1, p2, park_z = C.PARK
    top = C.Z_TRAVEL  # carry height
    # (duration, theta1, theta2, z, holding at the end of the segment)
    segments = [(0.9, p1, p2, top, False)]  # lift off the dock
    for src, dst, kind in transfers:
        (a1, a2), _ = ik(*target_xy(src))
        (b1, b2), _ = ik(*target_xy(dst))
        grab = stand_z(src) + C.PIECE_H[kind] - C.MAG_Z_MIN  # lift value with the nose on it
        drop = stand_z(dst) + C.PIECE_H[kind] - C.MAG_Z_MIN
        segments += [
            (1.3, a1, a2, top, False),  # swing over the piece
            (1.0, a1, a2, grab, False),  # down onto its crown
            (0.3, a1, a2, grab, True),  # magnet on
            (1.0, a1, a2, top, True),  # lift
            (1.0, b1, b2, top, True),  # carry
            (1.0, b1, b2, drop, True),  # set down
            (0.3, b1, b2, drop, False),  # magnet off
            (0.9, b1, b2, top, False),  # lift
        ]
    segments += [
        (1.3, p1, p2, top, False),  # swing home
        (0.9, p1, p2, park_z, False),  # down onto the dock
    ]
    frames = [(0.0, p1, p2, park_z, False)]
    t, pose = 0.0, (p1, p2, park_z)
    for duration, t1, t2, z, holding in segments:
        n = max(1, round(duration / STEP))
        for i in range(1, n + 1):
            u = ease(i / n)
            frames.append(
                (
                    t + duration * i / n,
                    pose[0] + (t1 - pose[0]) * u,
                    pose[1] + (t2 - pose[1]) * u,
                    pose[2] + (z - pose[2]) * u,
                    holding if i == n else frames[-1][4],
                )
            )
        t, pose = t + duration, (t1, t2, z)
    return frames


def rigid(angle: float, origin_from, origin_to, dz: float):
    """Track values for a group that turned by `angle` about Z and whose local
    origin moved from `origin_from` to `origin_to`. The viewer turns each group
    about its own origin (the frame assembly.py placed it in) and then shifts it.
    """
    return angle, (origin_to[0] - origin_from[0], origin_to[1] - origin_from[1], dz)


def tracks(frames, src: str) -> dict[str, tuple[list, list, list]]:
    """Per moving group: (times, rz angles, translations) relative to the first frame."""
    _, t1_0, t2_0, z_0, _ = frames[0]
    elbow_0, tool_0 = forward(t1_0, t2_0)
    src_xy = target_xy(src)
    out = {name: ([], [], []) for name in MOVING}
    piece_xy, piece_turn, piece_dz, grip = src_xy, 0.0, 0.0, None
    for t, t1, t2, z, holding in frames:
        elbow, tool = forward(t1, t2)
        dz = z - z_0
        world2 = t1 + t2  # link 2's world angle
        if holding:
            if grip is None:  # just picked up: remember the piece's pose relative to the nose
                grip = (world2 - piece_turn, z - piece_dz)
            piece_xy, piece_turn, piece_dz = tool, world2 - grip[0], z - grip[1]
        else:
            grip = None
        poses = {
            "shoulder pod": rigid(0.0, (0, 0), (0, 0), dz),
            "link1": rigid(t1 - t1_0, (0, 0), (0, 0), dz),
            "link2": rigid(world2 - t1_0 - t2_0, elbow_0, elbow, dz),
            "effector": rigid(world2 - t1_0 - t2_0, tool_0, tool, dz),
            "carried piece": rigid(piece_turn, src_xy, piece_xy, piece_dz),
        }
        for name, (angle, shift) in poses.items():
            out[name][0].append(t)
            out[name][1].append(angle)
            out[name][2].append(shift)
    return out


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--move", default="e2e4", help="from-to, e.g. e2e4, g1f3, d1capL1")
    parser.add_argument("--speed", type=float, default=1.0, help="playback speed factor")
    args = parser.parse_args()

    src, dst = split_move(args.move)
    start = pieces.start_squares()
    if src not in start:
        raise SystemExit(f"no piece starts on {src}")
    color, kind = start[src]
    others = {k: v for k, v in start.items() if k not in (src, dst)}

    from build123d import Compound, Pos, Rot
    from ocp_vscode import Animation

    from viewer import show_model

    # The moving piece is its own group, so it can get its own track.
    x, y = target_xy(src)
    facing = 90 if color == "white" else -90
    shade = C.PIECE_WHITE if color == "white" else C.PIECE_BLACK
    mover = Pos(x, y, stand_z(src)) * Rot(Z=facing) * pieces.piece(kind, shade)
    mover.label = "carried piece"

    frames = plan(src, dst, kind)
    assembly = build_assembly(*C.PARK, squares=others)
    assembly = Compound(label="horizon-arm", children=[*assembly.children, mover])
    if not show_model(assembly):
        return

    animation = Animation()
    for name, (times, angles, shifts) in tracks(frames, src).items():
        path = f"/horizon-arm/{name}"
        animation.add_track(path, "t", times, shifts)
        animation.add_track(path, "rz", times, angles)
    animation.animate(args.speed)
    print(f"{src} -> {dst}: {frames[-1][0]:.1f} s. Use the viewer's play controls.")
    return animation


if __name__ == "__main__":
    main()
