"""Link 2 (forearm): elbow to tool axis, the lowest part of the arm.

It hangs from link 1 on the elbow axle. Its pulley boss rises through link 1's
belly pan into the elbow belt, so the boss is both the joint's bearing housing
and its driven pulley. Because nothing hangs below link 1 except this link,
link 2 can fold flat underneath it and pass under the shoulder.

The tip is deliberately bare: a sleeve for the nose's quill, a status ring, and
a fiducial marker on top that the camera uses to calibrate arm against board.

Local frame: origin on the elbow axis at the link's underside, tool axis at (L2, 0).
"""

from build123d import Box, Circle, Compound, Cylinder, Pos, Sketch, extrude, fillet, make_hull

import config as C
from details import BOTTOM, inlay, joint_cap
from hardware import bearing, pulley, tag

BELT_Z = C.LINK2_T + C.JOINT_GAP + C.LINK1_T / 2  # link 1's belt plane, in this frame
BOSS_R = 15.0
SLEEVE_L = 22.0  # quill guide below the tip
MARKER = 22.0  # fiducial edge
MARKER_X = C.L2 - 46.0


def outline(grow: float = 0.0) -> Sketch:
    return make_hull(
        Circle(C.LINK2_R_ELBOW + grow).edges()
        + (Pos(C.L2, 0) * Circle(C.LINK2_R_TIP + grow)).edges()
    )


def printed(alpha: float = 1.0) -> list:
    w = C.LINK_WALL
    beam = extrude(outline(), C.LINK2_T)
    beam = fillet(beam.edges().group_by()[-1] + beam.edges().group_by()[0], C.LINK_FILLET - 1)
    cavity = extrude(outline(-w), C.LINK2_T - 2 * w)
    cavity -= Cylinder(C.ELBOW_BEARING[0] / 2 + 3, 100)  # solid around the elbow bearing
    cavity -= Pos(C.L2, 0) * Cylinder(C.QUILL_D / 2 + 3, 100)  # and around the quill
    beam -= Pos(0, 0, w) * cavity
    beam -= Cylinder(C.ELBOW_BEARING[1] / 2 + 0.2, 100)
    beam -= Pos(C.L2, 0) * Cylinder(C.QUILL_D / 2 + 0.2, 100)
    cutter, strip = inlay(C.LINK2_R_ELBOW + 14, MARKER_X - MARKER / 2 - 8, 9, C.LINK2_T)
    beam -= cutter

    boss = Pos(0, 0, C.LINK2_T - 1) * Cylinder(BOSS_R, BELT_Z + 8 - C.LINK2_T, align=BOTTOM)
    boss += Pos(0, 0, BELT_Z) * pulley(C.ELBOW_PULLEY_TEETH, "")
    boss -= Cylinder(C.ELBOW_BEARING[1] / 2 + 0.3, 200)

    sleeve = Pos(C.L2, 0, -SLEEVE_L) * Cylinder(C.QUILL_D / 2 + 3.5, SLEEVE_L + 1, align=BOTTOM)
    sleeve = fillet(sleeve.edges().group_by()[0], 1.5)
    sleeve -= Pos(C.L2, 0) * Cylinder(C.QUILL_D / 2 + 0.2, 100)

    # Fiducial: dark square with a few light cells (stands in for an ArUco marker).
    pad = Pos(MARKER_X, 0, C.LINK2_T - 0.4) * Box(MARKER, MARKER, 0.8, align=BOTTOM)
    cell = MARKER / 5
    cells = [
        Pos(MARKER_X + (i - 1.5) * cell, (j - 1.5) * cell, C.LINK2_T + 0.4)
        * Box(cell, cell, 0.3, align=BOTTOM)
        for i, j in ((0, 0), (1, 2), (2, 1), (3, 3), (0, 3), (2, 0), (3, 1))
    ]
    return [
        tag(beam, "link2 beam", C.WHITE, alpha),
        tag(strip, "link2 cable cover", C.GRAPHITE),
        tag(boss, "elbow pulley boss", C.GRAPHITE),
        tag(sleeve, "quill sleeve", C.GRAPHITE),
        tag(pad, "fiducial pad", C.GRAPHITE),
        tag(Compound(cells), "fiducial cells", C.WHITE),
        *[Pos(C.L2, 0) * s for s in joint_cap(7, C.LINK2_T, "wrist")],
    ]


def hardware() -> list:
    w = C.ELBOW_BEARING[2]
    return [
        Pos(0, 0, 2 + w / 2) * bearing(C.ELBOW_BEARING, "elbow bearing lower (608)"),
        Pos(0, 0, BELT_Z + 8 - w / 2) * bearing(C.ELBOW_BEARING, "elbow bearing upper (608)"),
    ]


def build(xray: bool = False) -> Compound:
    alpha = C.XRAY_ALPHA if xray else 1.0
    return Compound(label="link2", children=printed(alpha) + hardware())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build(xray=True))
