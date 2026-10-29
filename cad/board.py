"""Board, capture trays and the deck plate everything is mounted on.

The deck ties the arm, the board and the camera mast together, so the arm
cannot tip over and the three stay registered to each other.

Local frame = world frame.
"""

from build123d import Box, Circle, Compound, Pos, RectangleRounded, Text, chamfer, extrude, fillet

import config as C
from details import BOTTOM
from hardware import tag
from kinematics import FILES, square_xy, tray_targets

INLAY_T = 1.2  # squares are inlaid this deep into the board frame
BOARD_CY = C.BASE_TO_BOARD + C.BOARD_W / 2  # board centre (Y)


def deck_extent() -> tuple[float, float, float]:
    """Half-width, back edge (Y) and front edge (Y) of the deck."""
    tray_outer = C.TRAY_INNER_X + C.TRAY_COLS * C.SQUARE + 4
    half_w = max(C.BOARD_W / 2, tray_outer) + C.DECK_MARGIN
    back = -(C.J1_BELT_C + C.BASE_LOBE_R + C.BASE_FOOT)
    if C.SHOW_CAMERA:
        back = min(back, C.MAST_Y - 25)
    return half_w, back - C.DECK_MARGIN, C.BASE_TO_BOARD + C.BOARD_W + C.DECK_MARGIN


def deck():
    half_w, y0, y1 = deck_extent()
    plate = Pos(0, (y0 + y1) / 2, -C.DECK_T) * extrude(
        RectangleRounded(2 * half_w, y1 - y0, 20), C.DECK_T
    )
    plate = fillet(plate.edges().group_by()[-1], 3)
    return tag(plate, "deck", C.DECK)


def board() -> list:
    frame = Pos(0, BOARD_CY) * Box(C.BOARD_W, C.BOARD_W, C.BOARD_T, align=BOTTOM)
    frame = chamfer(frame.edges().group_by()[-1], 1.5)
    field = 8 * C.SQUARE
    frame -= Pos(0, BOARD_CY, C.BOARD_T - INLAY_T) * Box(field, field, INLAY_T + 1, align=BOTTOM)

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
        labels.append(Pos(x, y, C.BOARD_T) * extrude(Text(f, 7, font=C.LABEL_FONT), 0.4))
    for r in range(1, 9):
        y = square_xy(f"a{r}")[1]
        x = left_x if C.ARM_PLAYS == "white" else -left_x
        labels.append(Pos(x, y, C.BOARD_T) * extrude(Text(str(r), 7, font=C.LABEL_FONT), 0.4))

    return [
        tag(frame, "board frame", C.BOARD_FRAME),
        tag(Compound(light), "light squares", C.BOARD_LIGHT),
        tag(Compound(dark), "dark squares", C.BOARD_DARK),
        tag(Compound(labels), "coordinates", C.BOARD_LIGHT),
    ]


def trays() -> list:
    slots = tray_targets()
    result = []
    for side, sign in (("L", -1), ("R", 1)):
        cx = sign * (C.TRAY_INNER_X + C.TRAY_COLS * C.SQUARE / 2)
        cy = C.BASE_TO_BOARD - C.TRAY_FRONT_GAP - C.TRAY_ROWS * C.SQUARE / 2
        size_x, size_y = C.TRAY_COLS * C.SQUARE + 8, C.TRAY_ROWS * C.SQUARE + 8
        tray = Pos(cx, cy) * extrude(RectangleRounded(size_x, size_y, 6), C.TRAY_T)
        tray = fillet(tray.edges().group_by()[-1], 1.5)
        for name, (x, y) in slots.items():
            if name.startswith(f"cap{side}"):
                tray -= Pos(x, y, C.TRAY_T - 2) * extrude(Circle(C.TRAY_POCKET_D / 2), 3)
        result.append(tag(tray, f"capture tray {side}", C.GRAPHITE))
    return result


def printed() -> list:
    return trays()


def build() -> Compound:
    return Compound(label="board", children=[deck()] + board() + trays())


if __name__ == "__main__":
    from viewer import show_model

    show_model(build())
