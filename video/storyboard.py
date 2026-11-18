"""The launch film, shot by shot. Plain Python (no CAD, no Blender), read by
export_scene.py (what the arm and pieces do) and, through scene.json, by the
Blender scripts (cameras, lights) and titles.py (text).

Units are the CAD's: mm, degrees, world frame from cad/config.py
(+Y from the arm toward the board, +Z up). Times are seconds.

Points (camera positions, targets, focus) are given as:
    (x, y, z)                    a fixed world point
    at("c6", dz=40)              a square, pocket ("capL1") or slot centre on the board
    at("board"|"dock"|"lamp"|"spine_top"|"origin", ...)   named spots from config.py
    at("effector"|"pod"|"link1"|"link2", ...)              follows a moving part
    at("piece:b5", ...)          follows the piece that starts the film on b5
`smooth` (seconds) on a camera eases a followed point, like a camera operator.

Text may use the numbers in {braces}; export_scene.py computes them from the CAD
(see FACTS there), so a design change updates the titles too. How each title style
looks and moves is in titles.py.
"""

FPS = 30
TITLE = "HORIZON ARM"

# The game: the finale of Morphy's Opera Game (Paris, 1858), the most famous
# back-rank mate. The film opens on the position before 16. Qb8+; the pieces taken
# earlier in the game wait in the fans (the arm's) and the rails (the human's).
# GAME is played in order: "arm" moves are planned with the real kinematics, "human"
# moves happen while the arm waits on its dock. A capture is detected from the board,
# and the taken piece goes to the capturer's storage.
FEN = "4kb1r/p2n1ppp/4q3/4p1B1/4P3/1Q6/PPP2PPP/2KR4 w k - 0 16"
GAME = [
    ("arm", "b3b8"),  # 16. Qb8+!!  the queen sacrifice
    ("human", "d7b8"),  # 16... Nxb8  forced
    ("arm", "d1d8"),  # 17. Rd8#   mate on the back rank
]
HUMAN_THINKS = 2.4  # s the arm waits on its dock for the human's reply
MATE_SQUARE = "e8"  # the mated king, lit by the "mate" light


# --- helpers (keep the shot list readable) ---------------------------------------


def at(name, dx=0.0, dy=0.0, dz=0.0):
    return {"at": name, "off": [dx, dy, dz]}


def over(square, z=None):
    """Arm pose: nose over a square at lift z (None = carry height)."""
    return {"square": square, "z": z}


def joints(theta1, theta2, z=None):
    return {"joints": [theta1, theta2], "z": z}


PARK = {"park": True}


def hold(pose):
    return {"kind": "hold", "a": pose}


def glide(a, b, ease="inout"):
    """Joint-space move from pose a to pose b over the whole shot."""
    return {"kind": "glide", "a": a, "b": b, "ease": ease}


def game(start, speed=((0.0, 1.0),)):
    """Play the game; `start` = game time (s) at the start of this shot.

    speed: [(t, rate), ...] keys over the shot (linear between them), for a speed
    ramp: rate 0.3 is a third of real time.
    """
    return {"kind": "game", "start": start, "speed": [list(k) for k in speed]}


def cam(pos, target, lens=50.0, fstop=5.6, focus=None, ease="inout", smooth=0.0, up=None):
    """Camera move over the shot. pos/target/lens/focus: one value, or (start, end).

    focus defaults to the target. fstop is a real f-number (the scene is life-size).
    """
    return {
        "pos": _pair(pos),
        "target": _pair(target),
        "lens": _pair(lens),
        "fstop": fstop,
        "focus": _pair(focus if focus is not None else target),
        "ease": ease,
        "smooth": smooth,
        "up": up,
    }


def orbit(center, radius, height, az, lens=50.0, fstop=5.6, ease="inout"):
    """Circle round `center`; az (start, end) in degrees, 0 = from +Y (the human's seat)."""
    return {
        "orbit": {"center": center, "radius": radius, "height": height, "az": list(az)},
        "target": [center, center],
        "lens": _pair(lens),
        "fstop": fstop,
        "focus": [center, center],
        "ease": ease,
        "smooth": 0.0,
        "up": None,
    }


def text(t0, t1, line, sub="", style="callout", pin=None, **extra):
    """A graphic over the film from t0 to t1 (seconds from the start of this shot;
    t1 may run on into the next shots, t0 may start before the cut).

    style (see titles.py):
      "intro"    the opening line on the horizon      "title"   the wordmark
      "callout"  lower-left headline, with a tag ("01", "THE CROWN") and maybe a pin
      "chapter"  the Opera Game card                  "ticker"  the move list
      "mark"     a ring on the board round `pin`      "vision"  the robot's camera feed
      "mate"     CHECKMATE                             "end"     the last card
      "leak"     a light leak over a cut
    pin: a point (as for cameras) the graphic points at; extra: style options.
    """
    return {"t0": t0, "t1": t1, "text": line, "sub": sub, "style": style, "pin": pin, **extra}


def leak(at_cut=0.0, length=0.7):
    """A warm light leak across the cut at the start of this shot."""
    return text(at_cut - length / 2, at_cut + length / 2, "", style="leak")


def shot(name, duration, camera, arm, titles=(), explode=None):
    """explode: [(t, amount 0..1), ...] keys within the shot (exploded view)."""
    return {
        "name": name,
        "duration": duration,
        "camera": camera,
        "arm": arm,
        "titles": list(titles),
        "explode": explode or [],
    }


def _pair(v):
    """(start, end) from one value or a pair. Points have 3 values, so 2 = a pair."""
    if isinstance(v, (list, tuple)) and len(v) == 2:
        return list(v)
    return [v, v]


# --- The shots -------------------------------------------------------------------------

SHOTS = [
    # Cold open: low along the horizon light bar as it comes on. The arm far behind.
    shot(
        "open",
        4.5,
        cam(
            pos=((330, 640, 24), (170, 650, 28)),
            target=((120, 400, 14), (-40, 400, 16)),
            lens=85,
            fstop=1.8,
            ease="linear",
        ),
        hold(PARK),
        titles=[text(0.15, 4.45, "An engine. An eye. An arm.", "PROJECT HORIZON", "intro")],
    ),
    # Macro: the steel crown, and the nose coming down onto it.
    shot(
        "crown",
        4.5,
        cam(
            pos=((155, 385, 72), (138, 368, 68)),
            target=(at("g5", dz=50), at("g5", dz=60)),
            focus=(at("g5", dz=50), at("effector", dz=-4)),
            lens=70,
            fstop=2.8,
        ),
        glide(over("g5", 120), over("g5", 58)),
        titles=[
            text(
                0.7,
                4.3,
                "Every piece wears a steel crown.",
                "The magnet finds it, every time.",
                tag=("01", "THE CROWN"),
            )
        ],
    ),
    # Reveal: silhouette against the horizon, then the key light comes up.
    shot(
        "reveal",
        6.0,
        cam(
            pos=((640, 1450, 470), (540, 1260, 520)),
            target=((170, 40, 400), (160, 40, 410)),
            lens=40,
            fstop=8,
            focus=at("pod"),
        ),
        glide(over("e5", 120), over("d4", 100)),
        titles=[
            leak(),
            text(1.9, 6.0, TITLE, "A 3D-printed robot that plays chess.", "title"),
        ],
    ),
    # The shoulder pod rides the spine.
    shot(
        "pod",
        4.0,
        cam(
            pos=((-340, 290, 330), (-270, 240, 420)),
            target=at("pod", dz=60),
            lens=55,
            fstop=4,
            smooth=0.3,
        ),
        glide(over("e6", 10), over("e6", 120)),
        titles=[
            text(
                0.4,
                3.85,
                "Both joint motors ride in the shoulder.",
                "{z_travel} mm of lift on one lead screw.",
                tag=("02", "THE SHOULDER"),
            )
        ],
    ),
    # The links sweep across the board.
    shot(
        "links",
        4.0,
        cam(
            pos=((520, 40, 75), (430, 150, 90)),
            target=(at("link2", dz=-20), at("link2", dz=-20)),
            lens=24,
            fstop=5.6,
            smooth=0.4,
        ),
        glide(over("a5", 110), over("h6", 110)),
        titles=[
            text(
                0.4,
                3.85,
                "{reach} mm reach.",
                "All {targets} squares, pockets and slots.",
                tag=("03", "THE REACH"),
            )
        ],
    ),
    # The eye: the camera lamp switches on its ring light.
    shot(
        "eye",
        3.5,
        cam(
            pos=((170, 340, 250), (130, 300, 320)),
            target=(at("lamp", dz=-40), at("lamp", dz=-20)),
            lens=35,
            fstop=5.6,
        ),
        hold(over("d5", 120)),
        titles=[
            text(
                0.5,
                3.4,
                "It watches the whole board.",
                "One camera, {camera_z} mm overhead.",
                tag=("04", "THE EYE"),
                pin=at("lamp", dz=-12),
            )
        ],
    ),
    # Exploded view, orbiting.
    shot(
        "explode",
        10.5,
        orbit((0, 20, 430), 1150, 520, az=(-50, 20), lens=50, fstop=8),
        hold(over("e3", 120)),
        titles=[
            text(
                4.0,
                7.6,
                "{printed} printed parts.",
                "Three motors. One spine. A magnetic nose.",
                tag=("05", "THE BUILD"),
            )
        ],
        explode=[(0.0, 0.0), (1.0, 0.0), (3.8, 1.0), (7.4, 1.0), (9.9, 0.0)],
    ),
    # The Opera Game. Game time: the arm plays 16. Qb8+ (0-9.9 s, the queen lands at
    # 6.5), the human answers 16...Nxb8 at 11.1, the arm plays 17. Rd8# (12.3-22.2 s,
    # the rook lands at 18.8). The shots cut through it, with a speed ramp at the mate.
    shot(
        "game_wide",
        4.0,
        cam(
            pos=((-660, 840, 560), (-610, 770, 520)),
            target=((0, 150, 120), (-30, 170, 110)),
            lens=40,
            fstop=8,
        ),
        game(0.0),
        titles=[
            leak(),
            text(
                0.35,
                3.85,
                "The Opera Game",
                "Morphy's finale, played by Horizon.",
                "chapter",
                kicker="PARIS  ·  1858",
                detail="PAUL MORPHY  vs  DUKE KARL & COUNT ISOUARD",
            ),
        ],
    ),
    shot(
        "game_queen",
        4.6,
        cam(
            pos=((-400, 560, 190), (-360, 520, 165)),
            target=((-40, 330, 40), (-30, 340, 38)),
            lens=36,
            fstop=4,
        ),
        game(4.0),
        titles=[
            text(
                2.2,
                4.45,
                "",
                style="ticker",
                lines=[[0.35, "16.", "Qb8+", "!!", "The queen sacrifice."]],
            ),
            text(2.85, 4.4, "CHECK", style="mark", pin=at("e8"), radius=26),
        ],
    ),
    shot(
        "game_eye",
        6.4,
        cam(
            pos=(at("lamp", dz=-30), at("lamp", dz=-30)),
            target=(at("lamp", dz=-700), at("lamp", dz=-700)),
            lens=34,
            fstop=11,
            focus=at("board"),
            up=(-1, 0, 0),
        ),
        game(8.6),
        titles=[
            text(
                0.0,
                6.4,
                "16... Nxb8",
                "17. Rd8#",
                "vision",
                move=["d7", "b8"],
            )
        ],
    ),
    shot(
        "game_rook",
        3.0,
        cam(
            pos=((-380, 190, 170), (-350, 160, 160)),
            target=at("effector", dz=-35),
            lens=45,
            fstop=4,
            smooth=0.6,
        ),
        game(14.9),
        titles=[
            text(
                0.3,
                2.95,
                "",
                style="ticker",
                lines=[[0, "16.", "Qb8+", "!!", ""], [0, "16...", "Nxb8", "", "Forced."]],
            ),
        ],
    ),
    shot(
        "game_mate",
        5.0,
        cam(
            pos=((120, 600, 52), (75, 545, 46)),
            target=((-10, 355, 42), (-5, 355, 40)),
            lens=50,
            fstop=2.8,
            focus=(at("d8", dz=20), at("e8", dz=30)),
        ),
        game(17.6, speed=[(0, 1.0), (0.6, 0.3), (3.4, 0.3), (4.4, 1.0)]),
        titles=[
            text(
                0.0,
                3.3,
                "",
                style="ticker",
                lines=[
                    [0, "16.", "Qb8+", "!!", ""],
                    [0, "16...", "Nxb8", "", ""],
                    [0.8, "17.", "Rd8", "#", "Mate on the back rank."],
                ],
            ),
            text(3.55, 9.2, "CHECKMATE", "17. Rd8#", "mate", pin=at("e8")),
        ],
    ),
    # The mated king, lit.
    shot(
        "mate",
        4.5,
        orbit((20, 355, 30), 300, 70, az=(28, 52), lens=58, fstop=3.5),
        game(19.9),
    ),
    # End card.
    shot(
        "end",
        5.0,
        cam(
            pos=((540, 1260, 520), (700, 1620, 600)),
            target=((160, 40, 410), (230, 40, 430)),
            lens=40,
            fstop=8,
            focus=at("pod"),
            ease="out",
        ),
        hold(PARK),
        titles=[leak(), text(0.6, 5.0, TITLE, "Your move.", "end")],
    ),
]

# Light levels over the film (absolute seconds). Each cue ramps its channels from
# their current value to the new one over `ramp` seconds (0 = a cut).
#   key   the big soft key and top light      rim    back strips
#   glow  the orange horizon on the backdrop   power  accent rings and light bar
#   ring  the camera lamp's ring light (and its light cone on the board)
#   mate  a hot spot on the mated king
LIGHTS = [
    (0.0, 0.0, {"key": 0, "rim": 0, "glow": 0, "power": 0, "ring": 0}),
    (0.3, 2.8, {"glow": 1, "rim": 0.6}),
    (1.0, 2.2, {"power": 1}),
    (4.5, 0.0, {"key": 0.5, "rim": 1}),
    (9.0, 0.0, {"key": 0, "rim": 1, "glow": 1}),
    (10.3, 2.2, {"key": 1}),
    (23.6, 0.6, {"ring": 1}),
    (58.2, 0.5, {"key": 0.3, "ring": 0.4, "mate": 1}),
    (64.5, 1.2, {"key": 0.6, "ring": 1, "mate": 0}),
    (65.5, 4.0, {"key": 0.3}),
]

# Exploded view: how far each part flies, in its group's own frame (mm).
# "lift" moves the whole group up; "stretch" spreads its parts away from the
# group centre (xy, z); "parts" overrides by label (regex) with a fixed offset.
EXPLODE = {
    "pod": {
        "lift": 250,
        "stretch": (0.9, 1.6),
        "parts": {"pod shell": (0, 0, 190), "shoulder cap|shoulder ring": (0, 0, 290)},
    },
    "link1": {
        "lift": 120,
        "stretch": (0.0, 1.8),
        "parts": {
            "upper shell|logo|cable cover": (0, 0, 75),
            "belly pan": (0, 0, -45),
            "elbow cap|elbow ring": (0, 0, 110),
        },
    },
    "link2": {
        "lift": 30,
        "stretch": (0.0, 1.5),
        "parts": {"cable cover|fiducial": (0, 0, 45), "wrist cap|wrist ring": (0, 0, 70)},
    },
    "effector": {"lift": -10, "stretch": (0.0, 2.2), "parts": {}},
}
