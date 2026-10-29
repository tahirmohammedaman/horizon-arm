"""Overhead camera mast (optional, SHOW_CAMERA in config.py).

A tube stands behind the base, in the sector joint 1 never enters, and a boom
carries the camera to above the board centre, looking straight down.

Local frame = world frame.
"""

from build123d import Box, Compound, Cylinder, Pos, RectangleRounded, Rot, extrude, fillet

import config as C
from details import BOTTOM
from hardware import rod, tag

BOOM_Z = C.CAMERA_Z + 45  # boom axis height
BOOM_D = 16.0
CAMERA_Y = C.BASE_TO_BOARD + C.BOARD_W / 2  # above the board centre


def printed() -> list:
    foot = Pos(0, C.MAST_Y) * extrude(RectangleRounded(56, 56, 10), 12)
    foot = fillet(foot.edges().group_by()[-1], 3)
    foot += Pos(0, C.MAST_Y, 12) * Cylinder(C.MAST_D / 2 + 5, 24, align=BOTTOM)

    corner = Pos(0, C.MAST_Y, BOOM_Z) * Box(32, 32, 32)
    corner = fillet(corner.edges(), 4)

    head = Pos(0, CAMERA_Y, C.CAMERA_Z + 10) * Box(48, 36, 26, align=BOTTOM)
    head = fillet(head.edges(), 5)
    lens_ring = Pos(0, CAMERA_Y, C.CAMERA_Z + 4) * (
        Cylinder(11, 6, align=BOTTOM) - Cylinder(8, 6, align=BOTTOM)
    )
    return [
        tag(foot, "mast foot", C.GRAPHITE),
        tag(corner, "mast corner", C.GRAPHITE),
        tag(head, "camera housing", C.WHITE),
        tag(lens_ring, "camera ring", C.ACCENT),
    ]


def hardware() -> list:
    boom_len = CAMERA_Y - C.MAST_Y
    boom = Pos(0, C.MAST_Y + boom_len / 2, BOOM_Z) * Rot(X=-90) * Cylinder(BOOM_D / 2, boom_len)
    lens = Pos(0, CAMERA_Y, C.CAMERA_Z + 2) * Cylinder(8, 10, align=BOTTOM)
    return [
        Pos(0, C.MAST_Y) * rod(C.MAST_D, BOOM_Z + 16, "mast tube", C.ALUMINIUM),
        tag(boom, "boom tube", C.ALUMINIUM),
        tag(lens, "camera lens", C.CARBON),
    ]


def build() -> Compound:
    return Compound(label="camera mast", children=printed() + hardware())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build())
