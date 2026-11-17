"""Full horizon-arm assembly, posed by joint angles, shown in the OCP CAD Viewer.

uv run cad/assembly.py                      # hovering over e4, carry height
uv run cad/assembly.py --square h8 --z 0    # nose down on the board at h8
uv run cad/assembly.py --square g1 --carry N  # lifting the g1 knight
uv run cad/assembly.py --theta1 60 --theta2 -90 --z 40
uv run cad/assembly.py --park --xray        # parked, see-through housings
"""

import argparse

from build123d import Compound, Location, Pos, Rot

import board
import config as C
import effector
import lamp
import link1
import link2
import pieces
import shoulder
import spine
import storage
from kinematics import ik, target_xy


def arm_locations(theta1: float, theta2: float, z: float) -> dict[str, Location]:
    """World placement of each moving part's local frame."""
    face_z = C.MAG_Z_MIN + z  # magnet face height
    link1_loc = Location((0, 0, face_z + C.LINK1_UP)) * Rot(Z=theta1)
    link2_loc = link1_loc * Pos(C.L1, 0, C.LINK2_UP - C.LINK1_UP) * Rot(Z=theta2)
    return {
        "pod": Location((0, 0, face_z + C.POD_UP)),
        "link1": link1_loc,
        "link2": link2_loc,
        "effector": link2_loc * Pos(C.L2, 0, -C.DROP),
    }


def build_assembly(
    theta1: float = 90.0,
    theta2: float = 0.0,
    z: float = 0.0,
    xray: bool = False,
    scene: bool = True,
    squares: dict | None = None,
    carry: str | None = None,
) -> Compound:
    """Arm at the given joint angles (degrees) and lift z (mm, 0..Z_TRAVEL).

    `squares` overrides the starting position (see pieces.start_squares).
    `carry` hangs a piece of that kind ("N", "Q", ...) on the magnet.
    """
    z = max(0.0, min(C.Z_TRAVEL, z))
    loc = arm_locations(theta1, theta2, z)
    held = []
    if carry:
        held = [Pos(0, 0, -C.PIECE_H[carry]) * pieces.piece(carry)]
    parts = [
        spine.build(z, xray),
        loc["pod"] * shoulder.build(xray),
        loc["link1"] * link1.build(xray),
        loc["link2"] * link2.build(xray),
        loc["effector"] * Compound(label="effector", children=[*effector.build().children, *held]),
    ]
    if C.SHOW_CAMERA:
        parts.append(lamp.build())
    if scene:
        parts += [board.build(), storage.build(), pieces.build(squares)]
    return Compound(label="horizon-arm", children=parts)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--square", help="pose over a square, pocket or slot: e4, capR2, railL5")
    parser.add_argument("--theta1", type=float, help="joint 1 angle, degrees")
    parser.add_argument("--theta2", type=float, help="joint 2 angle, degrees")
    parser.add_argument("--z", type=float, help=f"magnet lift, 0..{C.Z_TRAVEL:.0f} mm")
    parser.add_argument("--carry", choices=list(C.PIECE_H), help="hang this piece on the magnet")
    parser.add_argument("--park", action="store_true", help="park pose: wrapped round the spine")
    parser.add_argument("--xray", action="store_true", help="see-through housings")
    parser.add_argument("--arm-only", action="store_true", help="hide board, storage and pieces")
    args = parser.parse_args()

    z = C.Z_TRAVEL if args.z is None else args.z
    squares = None
    if args.park:
        theta1, theta2, z = C.PARK
    elif args.theta1 is not None or args.theta2 is not None:
        theta1, theta2 = args.theta1 or 0.0, args.theta2 or 0.0
    else:
        square = args.square or "e4"
        try:
            angles, reason = ik(*target_xy(square))
        except ValueError as error:
            raise SystemExit(str(error)) from None
        if angles is None:
            raise SystemExit(f"{square}: {reason}")
        theta1, theta2 = angles
        print(f"{square}: theta1={theta1:.1f}  theta2={theta2:.1f}  z={z:.0f}")
        if args.carry:  # the carried piece has left its square
            squares = {k: v for k, v in pieces.start_squares().items() if k != square}

    from viewer import show_model

    show_model(
        build_assembly(
            theta1, theta2, z, args.xray, scene=not args.arm_only, squares=squares, carry=args.carry
        )
    )


if __name__ == "__main__":
    main()
