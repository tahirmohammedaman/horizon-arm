"""Full horizon-arm assembly, posed by joint angles, shown in the OCP CAD Viewer.

uv run cad/assembly.py                      # hovering over e4, piece lifted
uv run cad/assembly.py --square h8 --z 0    # magnet down on h8
uv run cad/assembly.py --theta1 60 --theta2 -90 --z 40
uv run cad/assembly.py --park --xray        # parked, see-through housings
"""

import argparse

from build123d import Compound, Location, Pos, Rot

import base
import board
import camera_mast
import config as C
import effector
import link1
import link2
import pieces
import z_carriage
from kinematics import ik, square_xy, tray_targets


def build_assembly(
    theta1: float = 90.0,
    theta2: float = 0.0,
    z: float = 0.0,
    xray: bool = False,
    scene: bool = True,
) -> Compound:
    """Arm at the given joint angles (degrees) and lift z (mm, 0..Z_TRAVEL)."""
    z = max(0.0, min(C.Z_TRAVEL, z))
    link1_loc = Location((0, 0, C.LINK1_Z)) * Rot(Z=theta1)
    link2_loc = link1_loc * Pos(C.L1, 0, C.LINK2_Z - C.LINK1_Z) * Rot(Z=theta2)
    tower_loc = link2_loc * Pos(C.L2, 0, C.LINK2_T)
    magnet_loc = link2_loc * Pos(C.L2, 0, C.MAG_Z_MIN + z - C.LINK2_Z)

    parts = [
        base.build(xray),
        link1_loc * link1.build(xray),
        link2_loc * link2.build(xray),
        tower_loc * z_carriage.build(z, xray),
        magnet_loc * effector.build(),
    ]
    if scene:
        parts += [board.build(), pieces.build()]
        if C.SHOW_CAMERA:
            parts.append(camera_mast.build())
    return Compound(label="horizon-arm", children=parts)


def target_xy(name: str) -> tuple[float, float]:
    """Board square ("e4") or capture slot ("capL3") to world XY."""
    trays = tray_targets()
    return trays[name] if name in trays else square_xy(name)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--square", help="pose over a square or capture slot, e.g. e4, capR2")
    parser.add_argument("--theta1", type=float, help="joint 1 angle, degrees")
    parser.add_argument("--theta2", type=float, help="joint 2 angle, degrees")
    parser.add_argument("--z", type=float, help=f"magnet lift, 0..{C.Z_TRAVEL:.0f} mm")
    parser.add_argument("--park", action="store_true", help="park pose (out of the camera's view)")
    parser.add_argument("--xray", action="store_true", help="see-through housings")
    parser.add_argument("--arm-only", action="store_true", help="hide board, pieces and camera")
    args = parser.parse_args()

    z = C.Z_TRAVEL if args.z is None else args.z
    if args.park:
        theta1, theta2, z = C.PARK
    elif args.theta1 is not None or args.theta2 is not None:
        theta1, theta2 = args.theta1 or 0.0, args.theta2 or 0.0
    else:
        square = args.square or "e4"
        angles, reason = ik(*target_xy(square))
        if angles is None:
            raise SystemExit(f"{square}: {reason}")
        theta1, theta2 = angles
        print(f"{square}: theta1={theta1:.1f}  theta2={theta2:.1f}  z={z:.0f}")

    from viewer import show_model

    show_model(build_assembly(theta1, theta2, z, args.xray, scene=not args.arm_only))


if __name__ == "__main__":
    main()
