"""Link 1: shoulder to elbow.

A tapered hollow beam. The joint-2 motor stands coaxially on top of the
shoulder (inside the white housing) and drives the elbow through a 4:1 GT2 belt
that runs inside the beam. A graphite collar turns on the base's turntable bearing.

Local frame: origin on the shoulder axis at the link's underside, elbow at (L1, 0).
"""

from build123d import Circle, Compound, Cylinder, Pos, Rot, Text, extrude, fillet, make_hull

import config as C
from details import BOTTOM, inlay, joint_cap
from hardware import bearing, belt, nema17, pulley, rod, tag

HOUSING_R = 34.0  # around the joint-2 motor
HOUSING_H = C.NEMA17_L + 8
BELT_Z = C.LINK1_T / 2
COLLAR_R = 50.0


def printed(alpha: float = 1.0) -> list:
    outline = make_hull(
        Circle(C.LINK1_R_SHOULDER).edges() + (Pos(C.L1, 0) * Circle(C.LINK1_R_ELBOW)).edges()
    )
    body = extrude(outline, C.LINK1_T)
    body = fillet(body.edges().group_by()[-1] + body.edges().group_by()[0], C.LINK_FILLET)
    cutter, strip = inlay(HOUSING_R + 26, C.L1 - C.LINK1_R_ELBOW - 18, 18, C.LINK1_T)
    body -= cutter

    collar = Pos(0, 0, -C.TURNTABLE_H) * Cylinder(COLLAR_R, C.TURNTABLE_H, align=BOTTOM)
    collar = fillet(collar.edges().group_by()[0], 1.5)

    housing = Pos(0, 0, C.LINK1_T - 1) * Cylinder(HOUSING_R, HOUSING_H, align=BOTTOM)
    housing = fillet(housing.edges().group_by()[-1], 6)
    housing_top = C.LINK1_T - 1 + HOUSING_H

    text_x = (HOUSING_R + 26 + C.L1 - C.LINK1_R_ELBOW - 18) / 2
    logo = Pos(text_x, 0, C.LINK1_T + 0.2) * extrude(
        Text("HORIZON", font_size=8, font=C.LABEL_FONT), 0.4
    )

    return [
        tag(body, "link1 beam", C.WHITE, alpha),
        tag(strip, "link1 inlay", C.GRAPHITE),
        tag(logo, "link1 logo", C.WHITE),
        tag(collar, "link1 turntable collar", C.GRAPHITE),
        tag(housing, "J2 motor housing", C.WHITE, alpha),
        *joint_cap(HOUSING_R - 12, housing_top, "shoulder"),
    ]


def hardware() -> list:
    od, id_, w = C.J2_BEARING
    return [
        Pos(0, 0, C.LINK1_T + 1) * Rot(X=180) * nema17(label="J2 motor"),
        Pos(0, 0, BELT_Z) * pulley(C.MOTOR_PULLEY_TEETH, "J2 motor pulley"),
        Pos(C.L1, 0, BELT_Z) * pulley(C.J2_PULLEY_TEETH, "J2 pulley"),
        Pos(0, 0, BELT_Z) * belt(C.L1, C.MOTOR_PULLEY_TEETH, C.J2_PULLEY_TEETH, "J2 belt"),
        Pos(C.L1, 0, C.LINK1_T + C.JOINT_GAP - w / 2) * bearing(od, id_, w, "J2 bearing"),
        Pos(C.L1, 0, 4) * rod(12, C.LINK1_T + C.JOINT_GAP + 8, "J2 shaft"),
    ]


def build(xray: bool = False) -> Compound:
    alpha = C.XRAY_ALPHA if xray else 1.0
    return Compound(label="link1", children=printed(alpha) + hardware())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build(xray=True))
