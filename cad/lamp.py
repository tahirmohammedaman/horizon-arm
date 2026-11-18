"""Camera lamp: the overhead camera and its ring light, on a boom from the spine top.

It looks and works like a desk lamp over the board. The head carries a bare USB
camera module (38 mm board, M12 lens) looking straight down, inside a ring of
LEDs behind a diffuser, so the board is lit the same way every game. One tube
runs from a socket on the spine top up to the head; the USB cable runs inside it.

Optional: SHOW_CAMERA in config.py.
Local frame = world frame.
"""

import math

from build123d import Box, Compound, Cylinder, Pos, Rot, fillet

import config as C
from details import BOTTOM
from hardware import tag

HEAD_H = 20.0
HEAD_Z = C.CAMERA_Z + 8  # underside of the head; the lens pokes out below it
KNUCKLE_Y = C.CAMERA_Y - 14  # boom meets the head a little behind the lens
BOOM_START = (C.SPINE_Y, C.SPINE_H + 8.0)  # (y, z) of the boom's lower end
BOOM_END = (KNUCKLE_Y, HEAD_Z + HEAD_H + 12.0)
SOCKET_L = 38.0


def boom_angle() -> float:
    """Elevation of the boom above horizontal, degrees."""
    return math.degrees(math.atan2(BOOM_END[1] - BOOM_START[1], BOOM_END[0] - BOOM_START[0]))


def boom_length() -> float:
    return math.hypot(BOOM_END[1] - BOOM_START[1], BOOM_END[0] - BOOM_START[0])


def _along_boom(distance: float, shape):
    """Place a Z-axis shape with its centre `distance` along the boom from its lower end."""
    e = math.radians(boom_angle())
    y = BOOM_START[0] + distance * math.cos(e)
    z = BOOM_START[1] + distance * math.sin(e)
    return Pos(0, y, z) * Rot(X=-(90 - boom_angle())) * shape


def printed() -> list:
    # Spine-top bracket: clamps the last 30 mm of the extrusion, socket for the boom.
    clamp = Pos(0, C.SPINE_Y, C.SPINE_H - 30) * Box(
        C.SPINE_W + 12, C.SPINE_D + 12, 46, align=BOTTOM
    )
    clamp = fillet(clamp.edges(), 5)
    clamp += _along_boom(SOCKET_L / 2 - 6, Cylinder(C.BOOM_D / 2 + 4.5, SOCKET_L))
    clamp -= Pos(0, C.SPINE_Y, C.SPINE_H - 31) * Box(C.SPINE_W, C.SPINE_D, 31, align=BOTTOM)

    head = Pos(0, C.CAMERA_Y, HEAD_Z) * Cylinder(C.LAMP_R, HEAD_H, align=BOTTOM)
    head = fillet(head.edges().group_by()[-1], 9)
    head -= Pos(0, C.CAMERA_Y, HEAD_Z - 1) * Cylinder(
        C.LAMP_R - 4, 3, align=BOTTOM
    )  # diffuser seat

    knuckle = Pos(0, KNUCKLE_Y, HEAD_Z + HEAD_H - 2) * Cylinder(15, 10, align=BOTTOM)
    knuckle += _along_boom(boom_length() - SOCKET_L / 2 + 4, Cylinder(C.BOOM_D / 2 + 4.5, SOCKET_L))

    diffuser = Pos(0, C.CAMERA_Y, HEAD_Z - 0.6) * (
        Cylinder(C.LAMP_R - 4.2, 2.6, align=BOTTOM) - Cylinder(17, 2.6, align=BOTTOM)
    )
    lens_ring = Pos(0, C.CAMERA_Y, HEAD_Z - 1.6) * (
        Cylinder(17, 3.6, align=BOTTOM) - Cylinder(9.5, 3.6, align=BOTTOM)
    )
    return [
        tag(clamp, "boom bracket", C.GRAPHITE),
        tag(head, "lamp head", C.WHITE),
        tag(knuckle, "lamp knuckle", C.GRAPHITE),
        tag(diffuser, "ring light diffuser", C.DIFFUSER),
        tag(lens_ring, "lens ring", C.ACCENT),
    ]


def hardware() -> list:
    boom = _along_boom(boom_length() / 2, Cylinder(C.BOOM_D / 2, boom_length()))
    lens = Pos(0, C.CAMERA_Y, C.CAMERA_Z) * Cylinder(7, 14, align=BOTTOM)
    pcb = Pos(0, C.CAMERA_Y, HEAD_Z + 6) * Box(C.CAMERA_PCB, C.CAMERA_PCB, 1.6, align=BOTTOM)
    return [
        tag(boom, "boom tube", C.CARBON),
        tag(lens, "camera lens (M12)", C.LENS),
        tag(pcb, "USB camera module", C.PCB),
    ]


def build() -> Compound:
    return Compound(label="camera lamp", children=printed() + hardware())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build())
