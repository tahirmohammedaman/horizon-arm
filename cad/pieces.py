"""The crowned set: chess pieces designed with the arm and the camera.

Every piece is a classic turned body that ends in the same three things:

- a collar, whose outline differs per piece. Seen from straight above, the
  camera reads it: small disc = pawn, disc with four battlements = rook, teardrop
  = knight, slotted disc = bishop, eight-point coronet = queen, cross = king.
- a crown: a short 18 mm cylinder, identical on all 32 pieces. The nose's
  skirt funnels onto it and centres the piece every time it is picked up.
- a steel cap on the crown, which the electromagnet holds.

Heights and base diameters are in config.py.
Local frame of a piece: origin at the centre of its base. Knights face +X.
"""

import copy

from build123d import (
    Axis,
    Box,
    Circle,
    Compound,
    Cylinder,
    Plane,
    Polyline,
    Pos,
    Rectangle,
    RectangleRounded,
    Rot,
    chamfer,
    extrude,
    make_face,
    make_hull,
    revolve,
)

import config as C
from details import BOTTOM
from hardware import tag
from kinematics import fan_targets, square_xy, target_xy

CROWN_R = C.CROWN_D / 2
BACK_RANK = "RNBQKBNR"

# Body silhouette as (radius / base radius, height / body height). The body runs
# from the board up to the underside of the collar.
BODY = {
    "P": [(1, 0), (1, 0.12), (0.84, 0.2), (0.6, 0.3), (0.44, 0.62), (0.5, 0.8), (0.74, 0.92)],
    "R": [(1, 0), (1, 0.1), (0.86, 0.17), (0.66, 0.26), (0.56, 0.7), (0.62, 0.84), (0.8, 0.94)],
    "N": [(1, 0), (1, 0.09), (0.86, 0.15), (0.66, 0.24), (0.6, 0.36), (0.7, 0.42)],
    "B": [(1, 0), (1, 0.08), (0.86, 0.14), (0.6, 0.22), (0.4, 0.6), (0.44, 0.78), (0.7, 0.86)],
    "Q": [(1, 0), (1, 0.07), (0.86, 0.12), (0.6, 0.2), (0.36, 0.6), (0.42, 0.8), (0.72, 0.9)],
    "K": [(1, 0), (1, 0.07), (0.86, 0.12), (0.62, 0.2), (0.4, 0.6), (0.46, 0.8), (0.74, 0.9)],
}


def collar_outline(kind: str):
    """Plan outline of a piece's collar: what the camera tells the pieces apart by."""
    if kind == "P":
        return Circle(10.5)
    if kind == "R":
        tower = Circle(12.5)
        for a in (0, 90, 180, 270):
            tower -= Rot(Z=a) * Pos(12.5, 0) * Rectangle(6, 6)
        return tower
    if kind == "N":
        return make_hull(Circle(11).edges() + (Pos(13.5, 0) * Circle(4.5)).edges())
    if kind == "B":
        return Circle(12.5) - Rot(Z=45) * Pos(11, 0) * Rectangle(7, 3.2)
    if kind == "Q":
        coronet = Circle(14)
        for i in range(8):
            coronet -= Rot(Z=45 * i + 22.5) * Pos(14.6, 0) * Circle(3.4)
        return coronet
    arm = RectangleRounded(28, 10.5, 2)  # king: a cross
    return Circle(10.8) + arm + Rot(Z=90) * arm


def body(kind: str):
    """Printed part of one piece, standing on z=0, without its steel cap."""
    r = C.PIECE_D[kind] / 2
    crown_z = C.PIECE_H[kind] - C.CROWN_H  # underside of the crown
    collar_z = crown_z - C.COLLAR_T
    points = [(0, 0)] + [(u * r, v * collar_z) for u, v in BODY[kind]]
    top_r = points[-1][0]
    points += [(top_r, collar_z), (0, collar_z)] if kind != "N" else [(0, points[-1][1])]
    solid = revolve(Plane.XZ * make_face(Polyline(*points, close=True)), Axis.Z)

    if kind == "N":  # horse head: side silhouette as (forward, up), snout toward +X
        head = [
            (-0.72, 0.38),  # back of the neck, at the base
            (-0.9, 0.72),
            (-0.72, 1.0),  # poll
            (0.5, 1.0),  # forehead, under the collar
            (0.95, 0.86),
            (1.3, 0.66),  # nose
            (1.24, 0.55),  # mouth
            (0.78, 0.54),  # jaw
            (0.5, 0.64),  # throat
            (0.62, 0.38),  # chest
        ]
        side = Polyline(*[(x * r, z * collar_z) for x, z in head], close=True)
        horse = extrude(Plane.XZ * make_face(side), 0.4 * r, both=True)
        eye = Pos(0.72 * r, 0, 0.8 * collar_z) * Rot(X=90) * Cylinder(0.1 * r, 3 * r)
        solid += horse - eye

    collar = Pos(0, 0, collar_z) * extrude(collar_outline(kind), C.COLLAR_T)
    crown = Pos(0, 0, crown_z) * Cylinder(CROWN_R, C.CROWN_H - C.CAP_T, align=BOTTOM)
    solid += collar + crown
    if kind == "K":  # the king's cross is also cut into the collar's top face
        for a in (0, 90):
            solid -= (
                Pos(0, 0, crown_z - 0.8)
                * Rot(Z=a)
                * (Box(27, 2, 2, align=BOTTOM) - Cylinder(CROWN_R + 0.5, 2, align=BOTTOM))
            )
    return solid


def cap(kind: str):
    """Steel disc on top of the crown."""
    disc = Pos(0, 0, C.PIECE_H[kind] - C.CAP_T) * Cylinder(CROWN_R, C.CAP_T, align=BOTTOM)
    return chamfer(disc.edges().group_by()[-1], 0.5)


def piece(kind: str, color: str = C.PIECE_WHITE) -> Compound:
    return Compound(
        label=f"piece {kind}",
        children=[tag(body(kind), "body", color), tag(cap(kind), "steel cap", C.STEEL)],
    )


def start_squares() -> dict[str, tuple[str, str]]:
    """square -> (colour, kind) for the starting position."""
    squares = {}
    for color, back, pawns in (("white", "1", "2"), ("black", "8", "7")):
        for f, kind in zip("abcdefgh", BACK_RANK):
            squares[f + back] = (color, kind)
            squares[f + pawns] = (color, "P")
    return squares


def placement(name: str, color: str) -> tuple[float, float, float, float]:
    """(x, y, z, facing) of a piece standing on a square, capture pocket or rail slot.

    z is the surface it stands on; facing is its turn about Z in degrees.
    """
    if name in fan_targets():
        (x, y), z = fan_targets()[name], C.TRAY_T - C.TRAY_POCKET_DEPTH
    else:
        (x, y), z = target_xy(name), C.BOARD_T
    toward_black = 90 if square_xy("a8")[1] > square_xy("a1")[1] else -90
    return x, y, z, toward_black + (180 if color == "black" else 0)


def with_spare_queen(squares: dict[str, tuple[str, str]]) -> dict[str, tuple[str, str]]:
    """The squares plus the promotion spare, parked in the last capture pocket."""
    arm_color = "white" if C.ARM_PLAYS == "white" else "black"
    return {**squares, "capR8": (arm_color, "Q")}


def position(squares: dict[str, tuple[str, str]], spare_queen: bool = True) -> list:
    """Pieces standing on the given squares (or fan/rail slots), grouped by colour."""
    bodies = {k: body(k) for k in C.PIECE_H}
    caps = {k: cap(k) for k in C.PIECE_H}
    groups = {"white": [], "black": [], "caps": []}
    placed = with_spare_queen(squares) if spare_queen else squares
    for name, (color, kind) in placed.items():
        x, y, z, facing = placement(name, color)
        loc = Pos(x, y, z) * Rot(Z=facing)
        groups[color].append(loc * copy.copy(bodies[kind]))
        groups["caps"].append(loc * copy.copy(caps[kind]))
    return [
        tag(Compound(groups["white"]), "white pieces", C.PIECE_WHITE),
        tag(Compound(groups["black"]), "black pieces", C.PIECE_BLACK),
        tag(Compound(groups["caps"]), "steel caps", C.STEEL),
    ]


def printed() -> list:
    """One of each piece, for export."""
    return [tag(body(k), f"piece {k}", C.PIECE_WHITE) for k in C.PIECE_H]


def hardware() -> list:
    return [tag(cap("P"), "steel cap", C.STEEL)]


def build(squares: dict | None = None) -> Compound:
    return Compound(label="pieces", children=position(squares or start_squares()))


if __name__ == "__main__":
    from viewer import show_model

    row = [Pos(i * 40, 0) * piece(k) for i, k in enumerate(C.PIECE_H)]
    show_model(Compound(label="crowned set", children=row))
