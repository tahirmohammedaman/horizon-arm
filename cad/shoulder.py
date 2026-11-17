"""Shoulder pod: the Z carriage, and the home of both joint motors.

The pod rides the spine's rail on two blocks and is lifted by the lead nut on
its right ear. Inside, on two levels, each motor drives an 80-tooth pulley on
the shoulder axis through a 5:1 belt:

- lower level: motor 1 -> the pulley on the hollow shoulder hub = joint 1
  (the hub and its pulley turn with link 1, so they live in link1.py)
- upper level: motor 2 -> the pulley on the inner shaft, which runs down
  through the hub into link 1 and drives the elbow belt = joint 2

So neither motor rides on the arm, and the arm itself hangs under the pod.

Local frame: origin on the joint-1 axis at the pod's underside, +Y toward the board.
"""

import math

from build123d import (
    Box,
    Circle,
    Compound,
    Cylinder,
    Pos,
    RectangleRounded,
    Rot,
    Sketch,
    extrude,
    fillet,
    make_hull,
)

import config as C
from details import BOTTOM, band, joint_cap
from hardware import bearing, belt, lead_nut, nema17, pulley, rail_block, rod, tag

WALL = 2.6
REAR_FROM = 14.0  # the rear box starts this far behind joint 1
EAR_Z, EAR_T = 4.0, 10.0  # nut ear and chain ear, low on the back plate
BLOCK_Z = (26.0, 86.0)  # rail block centres up the back plate
DECK_TOP = C.POD_DECK_Z + C.POD_DECK_T  # motor 1 mounts here, shaft down
TOP_TOP = C.POD_TOP_Z + C.POD_TOP_T  # motor 2 mounts here, shaft down


def footprint(grow: float = 0.0) -> Sketch:
    """Plan outline: round nose around joint 1, squarer rear around the two motors."""
    depth = C.POD_BACK_Y - REAR_FROM
    rear = Pos(0, -(REAR_FROM + depth / 2)) * RectangleRounded(
        2 * (C.POD_HALF_W + grow), depth + 2 * grow, 14 + grow
    )
    return make_hull(Circle(C.POD_R + grow).edges() + rear.edges())


def printed(alpha: float = 1.0) -> list:
    shell = extrude(footprint(), C.POD_H)
    shell = fillet(shell.edges().group_by()[-1], 9)
    shell -= Pos(0, 0, -1) * extrude(footprint(-WALL), C.POD_H - WALL + 1)

    seat = C.SHOULDER_BEARING[0] / 2
    inner = footprint(-WALL - 0.3)
    floor = extrude(inner, C.POD_FLOOR_T) - Cylinder(seat - 3, 60)
    deck = Pos(0, 0, C.POD_DECK_Z) * extrude(inner, C.POD_DECK_T) - Cylinder(seat - 3, 200)
    deck -= Pos(-C.MOTOR_X, -C.MOTOR_Y, C.POD_DECK_Z) * Cylinder(12, 30)  # motor 1 shaft
    deck -= Pos(C.MOTOR_X, -C.MOTOR_Y, C.POD_DECK_Z) * Cylinder(12, 30)  # motor 2 pulley access
    top = Pos(C.MOTOR_X, -C.MOTOR_Y, C.POD_TOP_Z) * Box(
        C.NEMA17 + 6, C.NEMA17 + 2, C.POD_TOP_T, align=BOTTOM
    )
    top -= Pos(C.MOTOR_X, -C.MOTOR_Y, C.POD_TOP_Z) * Cylinder(12, 30)
    posts = [
        Pos(C.MOTOR_X + sx * (C.NEMA17 / 2 + 1), -C.MOTOR_Y + sy * (C.NEMA17 / 2 - 2), DECK_TOP)
        * Box(4, 6, C.POD_TOP_Z - DECK_TOP, align=BOTTOM)
        for sx in (-1, 1)
        for sy in (-1, 1)
    ]
    back_w = 2 * C.POD_HALF_W - 8
    back = Pos(0, -(C.POD_BACK_Y + C.POD_BACK_T / 2), 0) * Box(
        back_w, C.POD_BACK_T, C.POD_H - 10, align=BOTTOM
    )
    back = fillet(back.edges().filter_by(lambda e: abs(e.tangent_at(0).Y) > 0.9), 4)

    # Right ear reaches the lead nut; left ear wraps round the spine to the cable chain.
    back_y = -(C.POD_BACK_Y + C.POD_BACK_T)
    spine_back = C.SPINE_FRONT_Y - C.SPINE_D
    nut_ear = _plate(C.SPINE_W / 2 + 5, C.Z_SCREW_X + 14, C.Z_SCREW_Y - 14, back_y + 1)
    nut_ear -= Pos(C.Z_SCREW_X, C.Z_SCREW_Y, EAR_Z) * Cylinder(5.4, 30)
    chain_ear = _plate(
        -C.SPINE_W / 2 - 17, -C.SPINE_W / 2 - 4, spine_back - C.CHAIN_T - 3, back_y + 1
    )
    chain_ear += _plate(
        -C.SPINE_W / 2 - 17, C.CHAIN_W / 2, spine_back - C.CHAIN_T - 3, spine_back - 2
    )

    chassis = floor + deck + top + posts + back + nut_ear + chain_ear
    return [
        tag(shell, "pod shell", C.WHITE, alpha),
        tag(chassis, "pod chassis", C.GRAPHITE),
        band(footprint(), 20, "pod horizon line"),
        *joint_cap(17, C.POD_H, "shoulder"),
    ]


def _plate(x0, x1, y0, y1):
    """Horizontal ear plate between the given X and Y limits."""
    plate = Pos((x0 + x1) / 2, (y0 + y1) / 2, EAR_Z) * Box(x1 - x0, y1 - y0, EAR_T, align=BOTTOM)
    return fillet(plate.edges().filter_by(lambda e: abs(e.tangent_at(0).Z) > 0.9), 3)


def hardware() -> list:
    m1 = (-C.MOTOR_X, -C.MOTOR_Y)
    m2 = (C.MOTOR_X, -C.MOTOR_Y)
    parts = []
    for (mx, my), face_z, belt_z, name in (
        (m1, DECK_TOP, C.POD_J1_BELT_Z, "J1"),
        (m2, TOP_TOP, C.POD_J2_BELT_Z, "J2"),
    ):
        angle = math.degrees(math.atan2(my, mx))
        parts += [
            Pos(mx, my, face_z) * Rot(X=180) * nema17(label=f"{name} motor"),
            Pos(mx, my, belt_z) * pulley(C.MOTOR_PULLEY_TEETH, f"{name} motor pulley"),
            Pos(0, 0, belt_z)
            * Rot(Z=angle)
            * belt(C.DRIVE_C, C.JOINT_PULLEY_TEETH, C.MOTOR_PULLEY_TEETH, f"{name} drive belt"),
        ]
    shaft_z0 = -(C.JOINT_GAP + C.LINK1_T - C.LINK_WALL - 2)
    w = C.SHOULDER_BEARING[2]
    parts += [
        Pos(0, 0, C.POD_J2_BELT_Z) * pulley(C.JOINT_PULLEY_TEETH, "J2 pulley (on inner shaft)"),
        Pos(0, 0, shaft_z0)
        * rod(C.INNER_SHAFT_D, C.POD_J2_BELT_Z + 8 - shaft_z0, "J2 inner shaft"),
        Pos(0, 0, 2 + w / 2) * bearing(C.SHOULDER_BEARING, "shoulder bearing lower (6806)"),
        Pos(0, 0, C.POD_DECK_Z + 1 + w / 2)
        * bearing(C.SHOULDER_BEARING, "shoulder bearing upper (6806)"),
        Pos(C.Z_SCREW_X, C.Z_SCREW_Y, EAR_Z + EAR_T) * lead_nut("Z lead nut"),
    ]
    parts += [
        Pos(0, C.SPINE_FRONT_Y, z) * rail_block(f"rail block {i + 1} (MGN12H)")
        for i, z in enumerate(BLOCK_Z)
    ]
    return parts


def build(xray: bool = False) -> Compound:
    alpha = C.XRAY_ALPHA if xray else 1.0
    return Compound(label="shoulder pod", children=printed(alpha) + hardware())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build(xray=True))
