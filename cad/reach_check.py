"""Inverse kinematics for every target the arm must reach.

Checks the centre of all 64 squares, the arm's 16 capture pockets and the
human's 16 rail slots. Prints the reach needed vs available, any unreachable
targets, joint angles for a few key squares, and the park pose. Then shows the
arm posed over h8.

    uv run cad/reach_check.py            # report + viewer
    uv run cad/reach_check.py --no-show  # report only

Exits with status 1 if anything is unreachable or the park pose is not allowed.
"""

import argparse
import math

import config as C
from kinematics import (
    all_targets,
    forward,
    ik,
    motor_angles,
    problems,
    reach_limits,
    spine_gap,
)

KEY_SQUARES = ["a1", "h1", "a8", "h8", "e4", "d1", "e1", "capL8", "capR1", "railL8", "railR8"]


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--no-show", action="store_true", help="skip the viewer")
    args = parser.parse_args()

    targets = all_targets()
    results = {name: ik(*xy) for name, xy in targets.items()}
    radii = {name: math.hypot(*xy) for name, xy in targets.items()}
    r_min, r_max = reach_limits()

    print("horizon-arm reach check")
    print(
        f"  links L1={C.L1:.0f}  L2={C.L2:.0f}   board {C.BOARD_W:.0f} mm, squares {C.SQUARE:.0f} mm"
    )
    print(f"  shoulder axis {C.BASE_TO_BOARD:.0f} mm behind the near board edge")
    print(
        f"  Z travel {C.Z_TRAVEL:.0f} mm (magnet face {C.MAG_Z_MIN:.0f}..{C.MAG_Z_MAX:.0f} above the deck)"
    )
    print()

    near = min(radii, key=radii.get)
    far = max(radii, key=radii.get)
    print("Reach (distance from joint-1 axis)")
    print(f"  needed     {radii[near]:6.1f} ({near}) .. {radii[far]:6.1f} ({far})")
    print(f"  available  {r_min:6.1f} (elbow fold {C.THETA2_MAX:.0f} deg) .. {r_max:6.1f}")
    print(f"  margin     {radii[near] - r_min:6.1f} near, {r_max - radii[far]:6.1f} far")
    print()

    failed = {name: reason for name, (angles, reason) in results.items() if angles is None}
    print(f"Unreachable targets: {len(failed)} of {len(targets)}")
    for name, reason in failed.items():
        print(f"  {name:7s} {reason}")
    print()

    used = [a for a, _ in results.values() if a is not None]
    if used:
        t1 = [a[0] for a in used]
        t2 = [a[1] for a in used]
        gap = min(spine_gap(*a) for a in used)
        print("Joint range used")
        print(
            f"  theta1 {min(t1):7.1f} .. {max(t1):7.1f}   (limit {C.THETA1_MIN:.0f} .. {C.THETA1_MAX:.0f})"
        )
        print(f"  theta2 {min(t2):7.1f} .. {max(t2):7.1f}   (limit +/-{C.THETA2_MAX:.0f})")
        print(f"  closest a link comes to the spine group: {gap:.0f} mm")
        print()

    print("Key targets            x       y       r   theta1  theta2   pulley1 pulley2")
    for name in KEY_SQUARES:
        (x, y), (angles, reason) = targets[name], results[name]
        if angles:
            m1, m2 = motor_angles(*angles)
            pose = f"{angles[0]:7.1f} {angles[1]:7.1f}   {m1:7.1f} {m2:7.1f}"
        else:
            pose = f"  {reason}"
        print(f"  {name:7s}      {x:8.1f} {y:7.1f} {radii[name]:7.1f} {pose}")
    print()

    t1, t2, z = C.PARK
    elbow, tool = forward(t1, t2)
    issues = problems(t1, t2, low=False)
    dock_miss = math.hypot(tool[0] - C.DOCK_XY[0], tool[1] - C.DOCK_XY[1])
    if dock_miss > 1.0:
        issues.append(f"nose misses the dock by {dock_miss:.1f} mm")
    print(f"Park pose theta1={t1:.0f} theta2={t2:.0f} z={z:.0f}")
    print(
        f"  elbow ({elbow[0]:.0f}, {elbow[1]:.0f})  tool ({tool[0]:.0f}, {tool[1]:.0f})  "
        f"spine gap {spine_gap(t1, t2):.0f} mm  {'ok' if not issues else '; '.join(issues)}"
    )

    if not args.no_show:
        show_over("h8", results["h8"][0])
    if failed or issues:
        raise SystemExit(1)


def show_over(square: str, angles):
    """Pose the arm over a square, magnet down on the piece that starts there."""
    if angles is None:
        print(f"{square} is unreachable, nothing to show")
        return
    from assembly import build_assembly
    from viewer import show_model

    z = C.BOARD_T + C.PIECE_H["R"] - C.MAG_Z_MIN  # h8 starts with a rook
    show_model(build_assembly(angles[0], angles[1], z))


if __name__ == "__main__":
    main()
