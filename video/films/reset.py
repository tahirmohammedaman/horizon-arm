"""Reset: the vertical film. After the Opera Game's mate (the last frame of the launch
film), the arm puts every piece back on its starting square, by itself.

It shows a design decision from docs/design.md ("Storage both sides can reach"): the
arm reaches all 16 capture pockets and all 16 rail slots, so it can reset the board.
The moves are planned by export_scene.reset_moves() and flown by the same planner
as every other move (animate.plan_transfers), in one trip off the dock. The look is
morning daylight, mostly seen from the robot's own camera, framed 9:16.

    uv run video/make.py --film reset stills|preview|final

Helpers and point syntax: shots.py.
"""

import config as C
from shots import at, cam, game, shot, text

FPS = 30
TITLE = "HORIZON ARM"
LOOK = "daylight"
RESOLUTION = (1080, 1920)
# The position after 17. Rd8#: the launch film's last frame. The pieces taken during
# the game wait in the arm's fans and the human's rails (export_scene.with_captured).
FEN = "1n1Rkb1r/p4ppp/4q3/4p1B1/4P3/8/PPP2PPP/2K5 b k - 1 17"
GAME = [("arm", "reset")]  # every piece home, in one trip
MATE_SQUARE = "e8"

# Colours (make.py --palette NAME tries another); keys as in films/derived.py.
PALETTES = {
    "sage": {
        "accent": "#1F7A55", "ink": "#1A2620", "soft": "#4F6157", "plate": "#E8EFE5",
        "paper": "#DCE7D8", "machine": True,
    },
    "lilac": {
        "accent": "#5B3DF0", "ink": "#1D1A2C", "soft": "#5E5878", "plate": "#ECE8F8",
        "paper": "#E1DAF5", "machine": True,
    },
    "sky": {
        "accent": "#E0436B", "ink": "#16222E", "soft": "#4E5E6E", "plate": "#E6EFF6",
        "paper": "#D3E4F1", "machine": True,
    },
}  # fmt: skip
PALETTE = "sage"

LAST = -4.5  # game time (s back from the end): the last piece is about to come down


def eye(lens=38):
    """The robot's own view: from the camera lamp, straight down, the arm at the bottom
    of the frame and the human's side at the top."""
    lamp = (0, C.CAMERA_Y, C.CAMERA_Z - 25)
    return cam(
        pos=lamp,
        target=(0, C.CAMERA_Y, 0),
        lens=lens,
        fstop=16,
        focus=(0, C.CAMERA_Y, 20),
        up=(0, 1, 0),
    )


SHOTS = [
    # The mate, as the robot's camera sees it. The arm waits on its dock.
    shot(
        "mate",
        3.2,
        eye(),
        game(0.0, speed=[(0.0, 0.0)]),
        titles=[
            text(
                0.2,
                3.1,
                "Game over.",
                "17. Rd8#",
                "card",
                kicker="THE OPERA GAME  ·  1858",
                y=0.115,
            )
        ],
        hide=["lamp"],
    ),
    # Close: the first pickup, at real speed.
    shot(
        "first",
        4.6,
        cam(
            pos=(at("effector", dx=170, dy=190, dz=10), at("effector", dx=140, dy=160, dz=40)),
            target=at("effector", dz=-40),
            lens=55,
            fstop=2.8,
            smooth=0.6,
        ),
        game(0.0),
    ),
    # Back up to the robot's view: everything goes home, faster and faster.
    shot(
        "reset",
        17.0,
        eye(),
        game(4.6, speed=[(0.0, 1.0), (2.5, 4.0), (14.0, 7.0), (17.0, 2.0)], end=LAST),
        titles=[text(0.2, 3.6, "After the game,", "it tidies up.", "card", y=0.115)],
        hide=["lamp"],
    ),
    # Close, slow motion: the last piece set down.
    shot(
        "last",
        4.6,
        cam(
            pos=(at("effector", dx=250, dy=260, dz=20), at("effector", dx=215, dy=225, dz=5)),
            target=at("effector", dz=-55),
            lens=60,
            fstop=4,
            smooth=0.8,
        ),
        game(LAST, speed=[(0.0, 1.0), (1.2, 0.3), (3.8, 0.3), (4.6, 1.0)]),
    ),
    # The start position, every path drawn over it.
    shot(
        "end",
        5.4,
        eye(),
        game(-3.0, speed=[(0.0, 0.6)]),
        titles=[
            text(0.4, 5.4, TITLE, "Ready when you are.", "card", wordmark=True, hold=True, y=0.11),
        ],
        hide=["lamp"],
    ),
]

_until_end = sum(s["duration"] for s in SHOTS[2:])
SHOTS[2]["titles"] += [
    text(
        0.0, _until_end, "", style="trace", shots=["reset", "end"], hold=True, life=1.6, floor=0.4
    ),
    text(0.4, _until_end, "PIECES HOME", style="tally", hold=True),
]

# Light levels. The daylight look has "power" (accents), "ring" (camera lamp), "xray"
# and "belts" channels; the ring light is on while the robot watches.
LIGHTS = [
    (0.0, 0.0, {"power": 1, "ring": 0.6, "xray": 0, "belts": 0}),
]
