"""Effector: electromagnet head on the end of the quill.

A 20 mm holding electromagnet in a graphite collar, with an orange status LED
ring (arm state: idle / moving / holding a piece).

Local frame: origin at the centre of the magnet face, +Z up the quill.
"""

from build123d import Compound, Cone, Cylinder, Pos, chamfer

import config as C
from details import BOTTOM
from hardware import tag

RING_H = 2.5


def printed() -> list:
    collar_h = C.EFFECTOR_H - C.MAGNET_H - RING_H
    collar = Pos(0, 0, C.MAGNET_H + RING_H) * Cone(
        C.EFFECTOR_R - 1, C.QUILL_D / 2 + 3, collar_h, align=BOTTOM
    )
    collar -= Cylinder(C.QUILL_D / 2, 200)  # quill bore
    return [tag(collar, "effector collar", C.GRAPHITE)]


def hardware() -> list:
    magnet = Cylinder(C.MAGNET_D / 2, C.MAGNET_H, align=BOTTOM)
    magnet = chamfer(magnet.edges().group_by()[0], 0.8)
    ring = Pos(0, 0, C.MAGNET_H) * (
        Cylinder(C.EFFECTOR_R, RING_H, align=BOTTOM)
        - Cylinder(C.MAGNET_D / 2 - 1, RING_H, align=BOTTOM)
    )
    return [
        tag(magnet, "electromagnet", "#5B6066"),
        tag(ring, "status LED ring", C.ACCENT),
    ]


def build() -> Compound:
    return Compound(label="effector", children=printed() + hardware())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build())
