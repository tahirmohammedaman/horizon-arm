"""Deck plate and the chess board.

The deck is one bought sheet (plywood or MDF). The arm's spine, the board and
the storage trays all screw to it, so the arm cannot tip and the camera, arm and
board stay registered to each other.

The board is four identical printed quadrants (175 mm), so it fits a 220 mm bed.

Local frame = world frame.
"""

from build123d import Box, Compound, Pos, RectangleRounded, Text, chamfer, extrude, fillet

import config as C
from details import BOTTOM
from hardware import tag
from kinematics import FILES, fan_targets, rail_targets, square_xy

INLAY_T = 1.2  # squares are inlaid this deep into the board frame
BOARD_CY = C.BASE_TO_BOARD + C.BOARD_W / 2  # board centre (Y)


def deck_extent() -> tuple[float, float, float]:
    """Half-width, back edge (Y) and front edge (Y) of the deck."""
    xs = [abs(x) for x, _ in (fan_targets() | rail_targets()).values()]
    half_w = max(xs) + C.TRAY_POCKET_D / 2 + 5 + C.DECK_MARGIN
    back = min(C.PLINTH_BACK_Y, C.L1 * -1.0) - C.DECK_MARGIN
    front = C.BASE_TO_BOARD + C.BOARD_W + C.BAR_GAP + C.BAR_D + C.DECK_MARGIN
    return half_w, back, front


def deck():
    half_w, y0, y1 = deck_extent()
    plate = Pos(0, (y0 + y1) / 2, -C.DECK_T) * extrude(
        RectangleRounded(2 * half_w, y1 - y0, 24), C.DECK_T
    )
    plate = fillet(plate.edges().group_by()[-1], 3)
    return tag(plate, "deck", C.DECK)


def quadrant():
    """One printed board quadrant: a 4x4 field with its share of the border.

    Local frame: the board centre is at the origin, this quadrant fills +X, +Y.
    """
    half = C.BOARD_W / 2
    tile = Pos(half / 2, half / 2) * Box(half, half, C.BOARD_T, align=BOTTOM)
    outer = (
        tile.edges().group_by()[-1].filter_by(lambda e: max(e.center().X, e.center().Y) > half - 1)
    )
    tile = chamfer(outer, 1.5)
    field = 4 * C.SQUARE
    tile -= Pos(field / 2, field / 2, C.BOARD_T - INLAY_T) * Box(
        field, field, INLAY_T + 1, align=BOTTOM
    )
    return tile


def board() -> list:
    quads = [Pos(0, BOARD_CY) * q for q in _four(quadrant())]

    light, dark = [], []
    for f in range(8):
        for r in range(1, 9):
            x, y = square_xy(FILES[f] + str(r))
            tile = Pos(x, y, C.BOARD_T - INLAY_T) * Box(C.SQUARE, C.SQUARE, INLAY_T, align=BOTTOM)
            (dark if (f + r) % 2 == 1 else light).append(tile)  # a1 is dark

    # Coordinates on the arm-side and left borders (they follow ARM_PLAYS).
    labels = []
    near_y = C.BASE_TO_BOARD + C.BORDER / 2
    left_x = -C.BOARD_W / 2 + C.BORDER / 2
    for f in FILES:
        x = square_xy(f + "1")[0]
        y = near_y if C.ARM_PLAYS == "white" else C.BASE_TO_BOARD + C.BOARD_W - C.BORDER / 2
        labels.append(
            Pos(x, y, C.BOARD_T)
            * extrude(Text(f, 7, font=C.LABEL_FONT, font_path=C.LABEL_FONT_PATH), 0.4)
        )
    for r in range(1, 9):
        y = square_xy(f"a{r}")[1]
        x = left_x if C.ARM_PLAYS == "white" else -left_x
        labels.append(
            Pos(x, y, C.BOARD_T)
            * extrude(Text(str(r), 7, font=C.LABEL_FONT, font_path=C.LABEL_FONT_PATH), 0.4)
        )

    return [
        tag(Compound(quads), "board frame (4 quadrants)", C.BOARD_FRAME),
        tag(Compound(light), "light squares", C.BOARD_LIGHT),
        tag(Compound(dark), "dark squares", C.BOARD_DARK),
        tag(Compound(labels), "coordinates", C.BOARD_LIGHT),
    ]


def _four(shape) -> list:
    """The shape and its three 90-degree copies about Z."""
    from build123d import Rot

    return [Rot(Z=a) * shape for a in (0, 90, 180, 270)]


def printed() -> list:
    return [tag(quadrant(), "board quadrant", C.BOARD_FRAME)]


def hardware() -> list:
    return [deck()]


def build() -> Compound:
    return Compound(label="board", children=[deck()] + board())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build())
