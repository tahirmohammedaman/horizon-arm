"""Base: teardrop column on a graphite foot.

The front of the teardrop is centred on joint 1 and carries the turntable
bearing; the rear lobe houses the joint-1 motor, which drives joint 1 through a
4:1 GT2 belt just under the top deck.

Local frame = world frame (the base does not move).
"""

import math

from build123d import Circle, Compound, Pos, Rot, Sketch, extrude, fillet, loft, make_hull

import config as C
from hardware import bearing, belt, nema17, pulley, tag

BELT_Z = C.BASE_H - 16  # joint-1 belt band height


def footprint(grow: float = 0.0) -> Sketch:
    """Teardrop outline: column circle at the origin, motor lobe behind it (-Y)."""
    column = Circle(C.BASE_R + grow).edges()
    lobe = (Pos(0, -C.J1_BELT_C) * Circle(C.BASE_LOBE_R + grow)).edges()
    return make_hull(column + lobe)


def printed(alpha: float = 1.0) -> list:
    foot = extrude(footprint(C.BASE_FOOT), C.BASE_FOOT_H)
    foot = fillet(foot.edges().group_by()[-1], 2.5)

    # Housing walls lean in by BASE_TAPER (a loft, so the top edge can be filleted).
    wall_h = C.BASE_H - C.BASE_FOOT_H
    draft = math.tan(math.radians(C.BASE_TAPER))
    top = Pos(0, 0, wall_h) * footprint(-wall_h * draft)
    housing = Pos(0, 0, C.BASE_FOOT_H) * loft([footprint().faces()[0], top.faces()[0]])
    housing = fillet(housing.edges().group_by()[-1], 8)

    # Accent band two thirds up the wall, following the draft.
    band_h = wall_h * 0.68
    ring = footprint(0.8 - band_h * draft) - footprint(-2 - band_h * draft)
    band = Pos(0, 0, C.BASE_FOOT_H + band_h) * extrude(ring, 3)

    # Graphite badge over the motor lobe.
    badge = Pos(0, -C.J1_BELT_C, C.BASE_H - 0.6) * extrude(Circle(C.BASE_LOBE_R - 12), 1.2)

    return [
        tag(foot, "base foot", C.GRAPHITE),
        tag(housing, "base housing", C.WHITE, alpha),
        tag(band, "base accent band", C.ACCENT),
        tag(badge, "base motor badge", C.GRAPHITE),
    ]


def hardware() -> list:
    od, id_, w = C.J1_BEARING
    motor_face_z = BELT_Z - 12  # motor stands shaft-up in the rear lobe
    return [
        Pos(0, -C.J1_BELT_C, motor_face_z) * nema17(label="J1 motor"),
        Pos(0, -C.J1_BELT_C, BELT_Z) * pulley(C.MOTOR_PULLEY_TEETH, "J1 motor pulley"),
        Pos(0, 0, BELT_Z) * pulley(C.J1_PULLEY_TEETH, "J1 pulley"),
        Pos(0, 0, BELT_Z)
        * Rot(Z=-90)
        * belt(C.J1_BELT_C, C.J1_PULLEY_TEETH, C.MOTOR_PULLEY_TEETH, "J1 belt"),
        Pos(0, 0, C.BASE_H - w / 2) * bearing(od, id_, w, "J1 turntable bearing"),
    ]


def build(xray: bool = False) -> Compound:
    alpha = C.XRAY_ALPHA if xray else 1.0
    return Compound(label="base", children=printed(alpha) + hardware())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build(xray=True))
