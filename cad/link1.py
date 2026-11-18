"""Link 1 (upper arm): shoulder to elbow, hanging under the pod.

A hollow printed beam in two parts: an upper shell (roof and walls, printed
roof-down) and a flat belly pan that closes it. Inside runs the 1:1 elbow belt,
from the pulley on the pod's inner shaft to the pulley on link 2.

The hollow shoulder hub is bolted to the roof and rises into the pod, where it
turns in the two shoulder bearings and carries the joint-1 pulley. Hub and
pulley are modelled here because they turn with the link.

Local frame: origin on the shoulder axis at the link's underside, elbow at (L1, 0).
"""

from build123d import (
    Circle,
    Compound,
    Cylinder,
    Pos,
    Sketch,
    Text,
    chamfer,
    extrude,
    fillet,
    make_hull,
)

import config as C
from details import BOTTOM, inlay, joint_cap
from hardware import belt, pulley, rod, tag

BELT_Z = C.LINK1_T / 2
POD_Z = C.LINK1_T + C.JOINT_GAP  # pod underside, in this frame
HUB_TOP = POD_Z + C.POD_DECK_Z + C.POD_DECK_T + 6
INLAY_X = (C.LINK1_R_SHOULDER + 12, C.L1 - C.LINK1_R_ELBOW - 12)


def outline(grow: float = 0.0) -> Sketch:
    return make_hull(
        Circle(C.LINK1_R_SHOULDER + grow).edges()
        + (Pos(C.L1, 0) * Circle(C.LINK1_R_ELBOW + grow)).edges()
    )


def printed(alpha: float = 1.0) -> list:
    w = C.LINK_WALL
    upper = Pos(0, 0, w) * extrude(outline(), C.LINK1_T - w)
    upper = fillet(upper.edges().group_by()[-1], C.LINK_FILLET)
    upper -= Pos(0, 0, w - 1) * extrude(outline(-w), C.LINK1_T - 2 * w + 1)
    upper -= Cylinder(C.HUB_D / 2, 100)  # the hub passes through the roof
    upper -= Pos(C.L1, 0) * Cylinder(C.ELBOW_BEARING[1] / 2 + 0.2, 100)  # elbow axle
    cutter, strip = inlay(*INLAY_X, 14, C.LINK1_T)
    upper -= cutter

    pan = extrude(outline(), w)
    pan = chamfer(pan.edges().group_by()[0], 1.2)
    boss_hole = C.pitch_d(C.ELBOW_PULLEY_TEETH) / 2 + 3
    pan -= Pos(C.L1, 0) * Cylinder(boss_hole, 20)  # link 2's pulley boss comes up through here

    flange_z = C.LINK1_T - w - 4
    hub = Pos(0, 0, flange_z) * Cylinder(C.LINK1_R_SHOULDER - w - 1, 4, align=BOTTOM)
    hub += Pos(0, 0, flange_z) * Cylinder(C.HUB_D / 2, HUB_TOP - flange_z, align=BOTTOM)
    hub += Pos(0, 0, HUB_TOP - 6) * Cylinder(C.HUB_D / 2 + 4, 6, align=BOTTOM)  # clamp collar
    hub -= Cylinder(C.INNER_BEARING[0] / 2, 300)

    logo = Pos(sum(INLAY_X) / 2, 0, C.LINK1_T + 0.2) * extrude(
        Text("HORIZON", font_size=7.5, font=C.LABEL_FONT, font_path=C.LABEL_FONT_PATH), 0.4
    )
    j1_pulley = Pos(0, 0, POD_Z + C.POD_J1_BELT_Z) * (
        pulley(C.JOINT_PULLEY_TEETH, "") - Cylinder(C.HUB_D / 2, 50)
    )
    return [
        tag(upper, "link1 upper shell", C.WHITE, alpha),
        tag(pan, "link1 belly pan", C.GRAPHITE, alpha),
        tag(strip, "link1 cable cover", C.GRAPHITE),
        tag(logo, "link1 logo", C.WHITE),
        tag(hub, "shoulder hub", C.GRAPHITE),
        tag(j1_pulley, "J1 pulley (printed, on the hub)", C.ACCENT),
        *[Pos(C.L1, 0) * s for s in joint_cap(C.LINK1_R_ELBOW - 12, C.LINK1_T, "elbow")],
    ]


def hardware() -> list:
    teeth = C.ELBOW_PULLEY_TEETH
    axle_len = C.LINK1_T + C.JOINT_GAP + C.LINK2_T + 6
    span_y = C.pitch_d(teeth) / 2  # the belt's straight runs lie at +-this
    idler = Pos(C.L1 / 2, -span_y + 2, BELT_Z - 5) * rod(12, 10, "belt tensioner idler")
    return [
        Pos(0, 0, BELT_Z) * pulley(teeth, "elbow drive pulley (on inner shaft)"),
        Pos(0, 0, BELT_Z) * belt(C.L1, teeth, teeth, "elbow belt (1:1)"),
        idler,
        Pos(C.L1, 0, C.LINK1_T - axle_len) * rod(C.ELBOW_BEARING[1], axle_len, "elbow axle (M8)"),
    ]


def build(xray: bool = False) -> Compound:
    alpha = C.XRAY_ALPHA if xray else 1.0
    return Compound(label="link1", children=printed(alpha) + hardware())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build(xray=True))
