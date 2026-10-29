"""Link 2: elbow to tool axis.

Rides on top of link 1 at the elbow. The Z tower stands on its tip and the
quill passes down through it.

Local frame: origin on the elbow axis at the link's underside, tool axis at (L2, 0).
"""

from build123d import Circle, Compound, Cylinder, Pos, extrude, fillet, make_hull

import config as C
from details import inlay, joint_cap
from hardware import tag

QUILL_HOLE_D = 20.0  # room for the quill's linear bushing


def printed(alpha: float = 1.0) -> list:
    outline = make_hull(
        Circle(C.LINK2_R_ELBOW).edges() + (Pos(C.L2, 0) * Circle(C.LINK2_R_TIP)).edges()
    )
    body = extrude(outline, C.LINK2_T)
    body = fillet(body.edges().group_by()[-1] + body.edges().group_by()[0], C.LINK_FILLET - 1)
    body -= Pos(C.L2, 0, C.LINK2_T / 2) * Cylinder(QUILL_HOLE_D / 2, C.LINK2_T + 2)

    tower_back = C.L2 + C.LEADSCREW_X - C.TOWER_R_BACK
    cutter, strip = inlay(C.LINK2_R_ELBOW + 18, tower_back - 22, 14, C.LINK2_T)
    body -= cutter

    return [
        tag(body, "link2 beam", C.WHITE, alpha),
        tag(strip, "link2 inlay", C.GRAPHITE),
        *joint_cap(C.LINK2_R_ELBOW - 14, C.LINK2_T, "elbow"),
    ]


def hardware() -> list:
    return []  # joint-2 bearing and shaft belong to link 1; tool hardware to z_carriage


def build(xray: bool = False) -> Compound:
    alpha = C.XRAY_ALPHA if xray else 1.0
    return Compound(label="link2", children=printed(alpha) + hardware())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build())
