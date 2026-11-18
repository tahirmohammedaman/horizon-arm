"""Storage for captured pieces, and the human's edge of the deck.

- capture fans: two pads of pockets, one each side of the base, on arcs around
  joint 1. The arm puts the pieces it captures here; one pocket holds a spare
  queen for promotion.
- side rails: a row of slots along each side of the board, within the human's
  easy reach, for the pieces the human captures. The arm can reach them too,
  which is what lets it set the board up again by itself.
- horizon bar: a light bar along the human's board edge (whose turn, thinking,
  check) and the "your move" paddle next to it.

Local frame = world frame.
"""

import copy

from build123d import (
    Box,
    Circle,
    Compound,
    Cylinder,
    Plane,
    Pos,
    RectangleRounded,
    chamfer,
    extrude,
    fillet,
    make_hull,
    mirror,
)

import config as C
from details import BOTTOM
from hardware import tag
from kinematics import fan_targets, rail_targets

PAD = C.TRAY_POCKET_D / 2 + 4.5  # tray material around a pocket centre
BAR_Y = C.BASE_TO_BOARD + C.BOARD_W + C.BAR_GAP + C.BAR_D / 2
PADDLE_X = C.PADDLE_SIDE * (C.BOARD_W / 2 - C.PADDLE_D / 2)
BAR_LENGTH = C.BOARD_W - C.PADDLE_D - 8  # the bar fills the rest of the board's width
BAR_CX = -C.PADDLE_SIDE * (C.BOARD_W - BAR_LENGTH) / 2


def _pocketed(plate, centres):
    for x, y in centres:
        plate -= Pos(x, y, C.TRAY_T - C.TRAY_POCKET_DEPTH) * extrude(Circle(C.TRAY_POCKET_D / 2), 3)
    return plate


def fan(side: str = "L"):
    """One capture fan. The right one is the mirror image of the left."""
    centres = [xy for name, xy in fan_targets().items() if name.startswith("capL")]
    edges = []
    for x, y in centres:
        edges += (Pos(x, y) * Circle(PAD)).edges()
    plate = extrude(make_hull(edges), C.TRAY_T)
    plate = fillet(plate.edges().group_by()[-1], 1.5)
    plate = _pocketed(plate, centres)
    return plate if side == "L" else mirror(plate, Plane.YZ)


def rail_half():
    """Half of one side rail (4 slots), centred on the origin, slots along Y."""
    n = C.RAIL_SLOTS // 2
    length = n * C.RAIL_PITCH
    plate = extrude(RectangleRounded(2 * PAD, length, 5), C.TRAY_T)
    plate = fillet(plate.edges().group_by()[-1], 1.5)
    return _pocketed(plate, [(0, (i - (n - 1) / 2) * C.RAIL_PITCH) for i in range(n)])


def rails() -> list:
    slots = rail_targets()
    half, n = rail_half(), C.RAIL_SLOTS // 2
    placed = []
    for side in "LR":
        for first in (1, n + 1):
            x, y0 = slots[f"rail{side}{first}"]
            y1 = slots[f"rail{side}{first + n - 1}"][1]
            placed.append(Pos(x, (y0 + y1) / 2) * copy.copy(half))
    return placed


def bar_half():
    """Half of the light bar's channel, centred on the origin, running along X."""
    length = BAR_LENGTH / 2
    body = extrude(RectangleRounded(length, C.BAR_D, 4), C.BAR_H)
    body = fillet(body.edges().group_by()[-1], 2)
    return body - Pos(0, 0, C.BAR_H - 1.5) * Box(length + 2, 6, 3, align=BOTTOM)


def light_bar() -> list:
    """Channel in two printed halves, with a diffuser on top; an LED strip lies inside."""
    length, cx = BAR_LENGTH, BAR_CX
    halves = [Pos(cx + s * length / 4, BAR_Y) * bar_half() for s in (-1, 1)]
    glow = Pos(cx, BAR_Y, C.BAR_H - 1.5) * extrude(RectangleRounded(length - 8, 6, 2.5), 1.8)
    return [
        tag(Compound(halves), "horizon bar (2 halves)", C.GRAPHITE),
        tag(glow, "horizon bar light", C.ACCENT),
    ]


def paddle() -> list:
    """Big low button the human taps to hand the move to the arm."""
    r = C.PADDLE_D / 2
    base = Pos(PADDLE_X, BAR_Y) * Cylinder(r, 6, align=BOTTOM)
    base = chamfer(base.edges().group_by()[-1], 1)
    ring = Pos(PADDLE_X, BAR_Y, 6) * (
        Cylinder(r - 3, 1.2, align=BOTTOM) - Cylinder(r - 5, 1.2, align=BOTTOM)
    )
    cap = Pos(PADDLE_X, BAR_Y, 6) * Cylinder(r - 5.5, 5, align=BOTTOM)
    cap = fillet(cap.edges().group_by()[-1], 2.5)
    return [
        tag(base, "move paddle base", C.GRAPHITE),
        tag(ring, "move paddle ring", C.ACCENT),
        tag(cap, "move paddle cap", C.WHITE),
    ]


def printed() -> list:
    return [
        tag(fan("L"), "capture fan L", C.GRAPHITE),
        tag(fan("R"), "capture fan R", C.GRAPHITE),
        tag(rail_half(), "side rail half", C.GRAPHITE),
        tag(bar_half(), "horizon bar half", C.GRAPHITE),
        *paddle()[::2],
    ]


def hardware() -> list:
    return []


def build() -> Compound:
    return Compound(
        label="storage",
        children=[
            tag(fan("L"), "capture fan L", C.GRAPHITE),
            tag(fan("R"), "capture fan R", C.GRAPHITE),
            tag(Compound(rails()), "side rails (4 halves)", C.GRAPHITE),
            *light_bar(),
            *paddle(),
        ],
    )


if __name__ == "__main__":
    from viewer import show_model

    show_model(build())
