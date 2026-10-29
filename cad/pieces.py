"""Low-profile chess pieces, sized for 40 mm squares and magnet pickup.

Every piece has a flat top: a steel disc sits just under it, and the effector's
magnet lifts the piece from above. Heights and base diameters are in config.py.

Local frame of a piece: origin at the centre of its base.
"""

import copy

from build123d import Axis, Box, Compound, Plane, Polyline, Pos, Rot, extrude, make_face, revolve

import config as C
from details import BOTTOM
from hardware import tag
from kinematics import square_xy

# Silhouettes as (radius / base radius, height / piece height) points.
LOWER = [(0, 0), (1, 0), (1, 0.08), (0.88, 0.14), (0.52, 0.5), (0.74, 0.56), (0.74, 0.6)]
HEADS = {
    "P": [(0.55, 0.65), (0.72, 0.78), (0.68, 0.9), (0.52, 1.0)],
    "R": [(0.6, 0.64), (0.62, 0.86), (0.8, 0.88), (0.8, 1.0)],
    "B": [(0.5, 0.64), (0.64, 0.8), (0.52, 0.93), (0.36, 1.0)],
    "Q": [(0.48, 0.64), (0.52, 0.84), (0.74, 0.92), (0.74, 0.96), (0.56, 1.0)],
    "K": [(0.5, 0.64), (0.55, 0.86), (0.72, 0.9), (0.72, 0.96), (0.62, 1.0)],
    "N": [(0.0, 0.6)],  # knight: collar only, the head is added below
}
BACK_RANK = "RNBQKBNR"


def piece(kind: str):
    """One piece, standing on z=0. Knights face +X."""
    r, h = C.PIECE_D[kind] / 2, C.PIECE_H[kind]
    points = [(u * r, v * h) for u, v in LOWER + HEADS[kind]]
    if points[-1][0] != 0:
        points.append((0, h))
    solid = revolve(Plane.XZ * make_face(Polyline(*points, close=True)), Axis.Z)
    if kind == "N":  # side silhouette of the head, snout toward +X, flat on top
        profile = [(-0.6, 0.58), (0.3, 0.58), (1.05, 0.76), (1.05, 0.9), (0.6, 1.0), (-0.6, 1.0)]
        side = Polyline(*[(u * r, v * h) for u, v in profile], close=True)
        solid += extrude(Plane.XZ * make_face(side), 0.42 * r, both=True)
    if kind == "K":  # engraved cross on the flat top
        for angle in (0, 90):
            solid -= Pos(0, 0, h - 0.6) * Rot(Z=angle) * Box(0.9 * r, 1.6, 1, align=BOTTOM)
    return solid


def start_position() -> list:
    """All 32 pieces on their starting squares, one compound per colour."""
    shapes = {k: piece(k) for k in C.PIECE_H}
    toward_black = 90 if square_xy("a8")[1] > square_xy("a1")[1] else -90
    groups = {"white": [], "black": []}
    for color, back, pawns, facing in (
        ("white", "1", "2", toward_black),
        ("black", "8", "7", toward_black + 180),
    ):
        for f, kind in zip("abcdefgh", BACK_RANK):
            groups[color].append(_place(shapes[kind], f + back, facing))
            groups[color].append(_place(shapes["P"], f + pawns, facing))
    return [
        tag(Compound(groups["white"]), "white pieces", C.PIECE_WHITE),
        tag(Compound(groups["black"]), "black pieces", C.PIECE_BLACK),
    ]


def _place(shape, square: str, facing: float):
    x, y = square_xy(square)
    return Pos(x, y, C.BOARD_T) * Rot(Z=facing) * copy.copy(shape)


def printed() -> list:
    """One of each piece, for export."""
    return [tag(piece(k), f"piece {k}", C.PIECE_WHITE) for k in C.PIECE_H]


def build() -> Compound:
    return Compound(label="pieces", children=start_position())


if __name__ == "__main__":
    from viewer import show_model

    show_model(Compound(children=[Pos(i * 40, 0) * p for i, p in enumerate(printed())]))
