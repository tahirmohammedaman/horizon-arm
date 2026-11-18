"""Spine: the one fixed structure of the arm.

A 2040 aluminium extrusion stands on the deck behind the board. It carries
- the linear rail the shoulder pod rides on (Z axis),
- the Z lead screw beside it, with its motor on the deck,
- the cable chain up its back,
- and, on top, the camera lamp (lamp.py).

A low plinth wraps the spine's foot and hides the Z motor, the controller and
the USB hub. The dock on its rear is where the nose rests when the arm is parked.

Local frame = world frame. `lift` only moves the top of the cable chain.
"""

from build123d import (
    Box,
    Compound,
    Cylinder,
    Pos,
    RectangleRounded,
    Rot,
    Text,
    extrude,
    fillet,
    offset,
)

import config as C
from details import BOTTOM, band
from hardware import bearing, coupler, extrusion, linear_rail, nema17, rod, tag

FOOT_H = 5.0
WALL = 3.0
SPINE_BACK_Y = C.SPINE_FRONT_Y - C.SPINE_D
Z_MOTOR_TOP = C.NEMA17_L  # the Z motor stands on the deck, shaft up
SCREW_Z0 = Z_MOTOR_TOP + 16  # screw starts inside the coupler
SCREW_TOP = SCREW_Z0 + C.LEADSCREW_L


def plinth_outline():
    depth = C.PLINTH_FRONT_Y - C.PLINTH_BACK_Y
    cy = (C.PLINTH_FRONT_Y + C.PLINTH_BACK_Y) / 2
    return Pos(0, cy) * RectangleRounded(2 * C.PLINTH_HALF_W, depth, 24)


def printed(alpha: float = 1.0) -> list:
    outline = plinth_outline()
    foot = extrude(offset(outline, 4), FOOT_H)
    foot = fillet(foot.edges().group_by()[-1], 2)

    wall_h = C.PLINTH_H - FOOT_H
    shell = Pos(0, 0, FOOT_H) * extrude(outline, wall_h)
    shell = fillet(shell.edges().group_by()[-1], 7)
    shell -= Pos(0, 0, FOOT_H) * extrude(offset(outline, -WALL), wall_h - WALL)
    # Openings in the top: spine + rail, lead screw, cable chain.
    slot_d = C.SPINE_D + C.RAIL_H + C.CHAIN_T + 3
    slot_y = (C.SPINE_FRONT_Y + C.RAIL_H + SPINE_BACK_Y - C.CHAIN_T) / 2
    shell -= Pos(0, slot_y, C.PLINTH_H - 10) * Box(C.SPINE_W + 1.5, slot_d, 30)
    shell -= Pos(C.Z_SCREW_X, C.Z_SCREW_Y, C.PLINTH_H - 10) * Cylinder(11, 30)

    logo = Pos(0, C.PLINTH_FRONT_Y - 22, C.PLINTH_H) * extrude(
        Text("HORIZON", font_size=9, font=C.LABEL_FONT, font_path=C.LABEL_FONT_PATH), 0.4
    )

    # Dock: a dummy crown. The nose seats on it exactly as on a piece.
    dx, dy = C.DOCK_XY
    post_h = C.DOCK_H - C.CROWN_H
    dock = Pos(dx, dy, C.PLINTH_H - 1) * Cylinder(14, post_h + 1, align=BOTTOM)
    dock += Pos(dx, dy, C.PLINTH_H + post_h) * Cylinder(
        C.CROWN_D / 2, C.CROWN_H - C.CAP_T, align=BOTTOM
    )

    # Inside the plinth: the block that bolts the spine to the deck.
    foot_block = Pos(0, C.SPINE_Y, 0) * Box(C.SPINE_W + 16, C.SPINE_D + 24, 30, align=BOTTOM)
    foot_block -= Pos(0, C.SPINE_Y, 0) * Box(C.SPINE_W, C.SPINE_D, 80)

    # Top of the lead screw: bearing block bolted to the spine's side slots.
    x0, x1 = C.SPINE_W / 2, C.Z_SCREW_X + 14
    screw_top = Pos((x0 + x1) / 2, C.Z_SCREW_Y, SCREW_TOP - 9) * Box(x1 - x0, 32, 12, align=BOTTOM)
    screw_top = fillet(screw_top.edges().filter_by(lambda e: abs(e.tangent_at(0).Z) > 0.9), 4)

    return [
        tag(foot, "plinth foot", C.GRAPHITE),
        tag(shell, "plinth", C.WHITE, alpha),
        band(outline, C.PLINTH_H * 0.6, "plinth horizon line"),
        tag(logo, "plinth logo", C.GRAPHITE),
        tag(dock, "dock", C.GRAPHITE),
        tag(foot_block, "spine foot block", C.GRAPHITE),
        tag(screw_top, "Z screw top block", C.GRAPHITE),
    ]


def hardware(lift: float = 0.0) -> list:
    dx, dy = C.DOCK_XY
    dock_cap = Pos(dx, dy, C.PLINTH_H + C.DOCK_H - C.CAP_T) * Cylinder(
        C.CROWN_D / 2, C.CAP_T, align=BOTTOM
    )
    chain_top = C.MAG_Z_MIN + lift + C.POD_UP + 4
    chain = Pos(0, SPINE_BACK_Y - C.CHAIN_T / 2, C.PLINTH_H - 6) * Box(
        C.CHAIN_W, C.CHAIN_T, chain_top - C.PLINTH_H + 6, align=BOTTOM
    )
    board = Pos(-52, -112, 10) * Box(56, 85, 1.6, align=BOTTOM)
    drivers = [Pos(-52, -138 + 17 * i, 11.6) * Box(20, 15, 9, align=BOTTOM) for i in range(4)]
    hub = Pos(40, -160, FOOT_H) * Box(70, 26, 14, align=BOTTOM)
    return [
        Pos(0, C.SPINE_Y) * extrusion(C.SPINE_W, C.SPINE_D, C.SPINE_H, "spine (2040 extrusion)"),
        Pos(0, C.SPINE_FRONT_Y, C.RAIL_Z0) * linear_rail(C.RAIL_L, "Z rail (MGN12)"),
        Pos(C.Z_SCREW_X, C.Z_SCREW_Y, Z_MOTOR_TOP) * nema17(label="Z motor"),
        Pos(C.Z_SCREW_X, C.Z_SCREW_Y, Z_MOTOR_TOP + 3) * coupler("Z coupler"),
        Pos(C.Z_SCREW_X, C.Z_SCREW_Y, SCREW_Z0)
        * rod(C.LEADSCREW_D, C.LEADSCREW_L, "Z lead screw (T8)", C.ALUMINIUM),
        Pos(C.Z_SCREW_X, C.Z_SCREW_Y, SCREW_TOP - 3) * bearing(C.ELBOW_BEARING, "Z screw bearing"),
        tag(chain, "cable chain", C.CARBON),
        tag(dock_cap, "dock steel cap", C.STEEL),
        tag(board, "controller board", C.PCB),
        tag(Compound(drivers), "stepper drivers", C.MOTOR_BLACK),
        tag(hub, "USB hub", C.MOTOR_BLACK),
        Pos(0, 0, 0) * Rot(Z=0) * tag(Cylinder(0.01, 0.01), "origin", C.STEEL),
    ][:-1]


def build(lift: float = 0.0, xray: bool = False) -> Compound:
    alpha = C.XRAY_ALPHA if xray else 1.0
    return Compound(label="spine", children=printed(alpha) + hardware(lift))


if __name__ == "__main__":
    from viewer import show_model

    show_model(build(xray=True))
