"""Z carriage: the vertical lift on the tip of link 2.

A pancake NEMA 17 with an integrated T8 lead screw sits on top of a closed
tower, under a graphite cover. The tower's outline follows the links' rounded
style. Inside, an orange carriage runs on two 8 mm rods and carries the carbon
quill, which passes down through link 2 to the effector. A tab on the carriage
shows through a slot in the tower's front face, so the lift is visible.

Local frame: origin on the tool axis at the top face of link 2.
`lift` = magnet height above its lowest position (0 .. Z_TRAVEL).
"""

from build123d import Box, Circle, Compound, Cylinder, Pos, Rot, Sketch, extrude, fillet, make_hull

import config as C
from details import BOTTOM
from hardware import nema17, rod, tag

FRONT_X = C.TOWER_R_FRONT  # front of the tower, where the lift window is
COVER_H = C.NEMA17_PANCAKE_L + 5  # graphite cover over the Z motor


def footprint(grow: float = 0.0) -> Sketch:
    """Stadium outline: circle around the quill, larger one around the lead screw."""
    front = Circle(C.TOWER_R_FRONT + grow).edges()
    back = (Pos(C.LEADSCREW_X, 0) * Circle(C.TOWER_R_BACK + grow)).edges()
    return make_hull(front + back)


def carriage_z(lift: float) -> float:
    return C.TOWER_PLATE + lift


def printed(lift: float = 0.0, alpha: float = 1.0) -> list:
    shell = extrude(footprint(), C.TOWER_H)
    inner_h = C.TOWER_H - 2 * C.TOWER_PLATE
    shell -= Pos(0, 0, C.TOWER_PLATE) * extrude(footprint(-C.TOWER_WALL), inner_h)
    shell -= Pos(FRONT_X, 0, C.TOWER_H / 2) * Box(3 * C.TOWER_WALL, 10, inner_h)  # lift window
    shell -= Pos(0, 0, -1) * Cylinder(C.QUILL_D / 2 + 1.5, C.TOWER_PLATE + 2, align=BOTTOM)

    cover = Pos(0, 0, C.TOWER_H) * extrude(footprint(), COVER_H)
    cover = fillet(cover.edges().group_by()[-1], 6)

    block = extrude(footprint(-C.TOWER_WALL - 1), C.CARRIAGE_H)
    tab_x0 = FRONT_X - C.TOWER_WALL - 2
    tab = Pos((tab_x0 + FRONT_X) / 2, 0, (C.CARRIAGE_H - 8) / 2) * Box(
        FRONT_X - tab_x0, 7, 8, align=BOTTOM
    )
    carriage = Pos(0, 0, carriage_z(lift)) * (block + tab)

    return [
        tag(shell, "Z tower", C.WHITE, alpha),
        tag(cover, "Z motor cover", C.GRAPHITE, alpha),
        *[Pos(0, 0, C.TOWER_H) * s for s in _accent_ring()],
        tag(carriage, "Z carriage", C.ACCENT),
    ]


def _accent_ring() -> list:
    """Thin orange line where the tower meets its motor cover."""
    ring = footprint(0.6) - footprint(-1)
    return [tag(Pos(0, 0, -0.6) * extrude(ring, 1.2), "Z tower ring", C.ACCENT)]


def hardware(lift: float = 0.0) -> list:
    cz = carriage_z(lift)
    # Quill: from the effector's top up to the carriage's top. Its length is
    # constant; both ends move with `lift`.
    effector_top = (C.MAG_Z_MIN + lift + C.EFFECTOR_H) - (C.LINK2_Z + C.LINK2_T)
    quill_top = cz + C.CARRIAGE_H
    half = C.Z_ROD_SPACING / 2
    return [
        Pos(0, -half) * rod(C.Z_ROD_D, C.TOWER_H, "Z rod left"),
        Pos(0, half) * rod(C.Z_ROD_D, C.TOWER_H, "Z rod right"),
        Pos(C.LEADSCREW_X, 0, 2) * rod(C.LEADSCREW_D, C.TOWER_H - 2, "Z lead screw", C.ALUMINIUM),
        Pos(C.LEADSCREW_X, 0, cz - 3.5) * rod(22, 3.5, "Z lead nut", C.BRASS),
        Pos(C.LEADSCREW_X, 0, C.TOWER_H)
        * Rot(X=180)
        * nema17(C.NEMA17_PANCAKE_L, label="Z motor (pancake, T8 lead screw)"),
        Pos(0, 0, effector_top) * rod(C.QUILL_D, quill_top - effector_top, "quill", C.CARBON),
        Pos(0, 0, -C.LINK2_T + 1) * rod(19, 24, "quill bushing"),
    ]


def build(lift: float = 0.0, xray: bool = False) -> Compound:
    alpha = C.XRAY_ALPHA if xray else 1.0
    return Compound(label="z_carriage", children=printed(lift, alpha) + hardware(lift))


if __name__ == "__main__":
    from viewer import show_model

    show_model(build(C.Z_TRAVEL / 2, xray=True))
