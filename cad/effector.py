"""Effector: a floating electromagnet nose on a fixed stalk.

There is no motor at the tip: the whole arm does the lifting. The nose holds a
20 mm electromagnet and ends in a conical skirt. As the nose comes down on a
piece, the skirt funnels over the piece's crown and slides the piece to centre
(up to CAPTURE_R off), then the magnet face lands on the steel cap. Seated in
the skirt, the piece cannot swing while it is carried.

The quill slides in link 2's sleeve: on contact the nose floats up by
NOSE_FLOAT and trips a switch, so the arm feels the touch and never presses hard.

Local frame: origin at the centre of the magnet face, +Z up the quill.
Link 2's underside is at z = DROP.
"""

from build123d import Compound, Cone, Cylinder, Pos, chamfer, fillet

import config as C
from details import BOTTOM
from hardware import rod, tag

NOSE_TOP = C.MAGNET_H + 5.0  # printed nose closes over the magnet
RING_Z = C.MAGNET_H - 4.0


def printed() -> list:
    nose = Pos(0, 0, -C.SKIRT_H) * Cylinder(C.NOSE_R, NOSE_TOP + C.SKIRT_H, align=BOTTOM)
    nose = fillet(nose.edges().group_by()[-1], 4)
    nose = chamfer(nose.edges().group_by()[0], 0.8)
    nose -= Cylinder(C.MAGNET_D / 2 + 0.15, C.MAGNET_H, align=BOTTOM)  # magnet pocket
    seat_r = C.CROWN_D / 2 + C.SKIRT_PLAY
    nose -= Pos(0, 0, -C.SKIRT_H) * Cone(seat_r + C.CAPTURE_R, seat_r, C.SKIRT_H, align=BOTTOM)
    nose -= Cylinder(C.QUILL_D / 2, 200)  # quill socket and cable path

    ring = Pos(0, 0, RING_Z) * (
        Cylinder(C.NOSE_R + 0.5, 2.4, align=BOTTOM) - Cylinder(C.NOSE_R - 1.2, 2.4, align=BOTTOM)
    )
    return [tag(nose, "nose", C.GRAPHITE), tag(ring, "nose light ring", C.ACCENT)]


def hardware() -> list:
    magnet = Cylinder(C.MAGNET_D / 2, C.MAGNET_H, align=BOTTOM)
    quill_top = C.DROP + C.LINK2_T + 1
    stop_z = C.DROP - 22 - C.NOSE_FLOAT - 5  # collar that limits the float
    stop = Pos(0, 0, stop_z) * (
        Cylinder(8, 5, align=BOTTOM) - Cylinder(C.QUILL_D / 2, 5, align=BOTTOM)
    )
    return [
        tag(magnet, "electromagnet (20x15)", "#5B6066"),
        Pos(0, 0, NOSE_TOP - 6) * rod(C.QUILL_D, quill_top - NOSE_TOP + 6, "quill", C.CARBON),
        tag(stop, "float stop collar", C.ALUMINIUM),
    ]


def build() -> Compound:
    return Compound(label="effector", children=printed() + hardware())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build())
