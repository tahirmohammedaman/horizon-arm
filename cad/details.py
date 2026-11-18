"""Shared styling details, so every joint and link uses the same visual language.

- joint cap: graphite disc with an orange accent ring, on top of every joint axis
- inlay: graphite strip set into the top of a link (it doubles as the cable cover)
- band: thin orange line around a housing, the "horizon line"
"""

from build123d import (
    Align,
    Cylinder,
    Part,
    Pos,
    Sketch,
    SlotCenterToCenter,
    chamfer,
    extrude,
    offset,
)

import config as C
from hardware import tag

BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def joint_cap(r: float, z: float, label: str) -> list:
    """Cap of radius r sitting on a flat surface at height z (plus its accent ring)."""
    cap = Pos(0, 0, z - 1) * Cylinder(r, 3, align=BOTTOM)
    cap = chamfer(cap.edges().group_by()[-1], 0.8)
    ring = Pos(0, 0, z) * (Cylinder(r + 3, 1.0, align=BOTTOM) - Cylinder(r + 1, 1.0, align=BOTTOM))
    return [tag(cap, f"{label} cap", C.GRAPHITE), tag(ring, f"{label} ring", C.ACCENT)]


def inlay(x0: float, x1: float, width: float, z_top: float) -> tuple[Part, Part]:
    """Return (recess cutter, inlay strip) for a slot along X from x0 to x1."""
    slot = SlotCenterToCenter(x1 - x0, width)
    mid = (x0 + x1) / 2
    cutter = Pos(mid, 0, z_top - 1.0) * extrude(slot, 2.0)
    strip = Pos(mid, 0, z_top - 1.0) * extrude(slot, 1.2)  # stands 0.2 proud
    return cutter, strip


def band(outline: Sketch, z: float, label: str, height: float = 2.4):
    """Orange line around a housing whose plan outline is `outline`, at height z."""
    ring = offset(outline, 0.7) - offset(outline, -1.5)
    return tag(Pos(0, 0, z) * extrude(ring, height), label, C.ACCENT)
