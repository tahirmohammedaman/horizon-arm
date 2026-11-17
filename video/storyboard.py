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
(see FACTS there), so a design change updates the titles too.
"""

FPS = 30
TITLE = "HORIZON ARM"

# The game. The film opens on this position; the arm then plays MOVES (from-to,
# a capture is detected automatically and the taken piece goes to the next free pocket).
# Exchange Ruy Lopez, before 4. Bxc6.
FEN = "r1bqkbnr/1ppp1ppp/p1n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 0 4"
MOVES = ["b5c6"]
MOVE_LABEL = "4. Bxc6"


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


def game(start):
    """Play the game; `start` = game time (s) at the start of this shot."""
    return {"kind": "game", "start": start}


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


def text(t0, t1, line, sub="", style="callout"):
    """A title over the shot from t0 to t1 (seconds into the shot).

    style: "title" (big, centred), "callout" (lower left), "end" (big, centred, last card).
    """
    return {"t0": t0, "t1": t1, "text": line, "sub": sub, "style": style}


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
    ),
    # Macro: the steel crown, and the nose coming down onto it.
    shot(
        "crown",
        4.5,
        cam(
            pos=((-5, 385, 72), (-22, 368, 68)),
            target=(at("b5", dz=50), at("b5", dz=60)),
            focus=(at("b5", dz=50), at("effector", dz=-4)),
            lens=70,
            fstop=2.8,
        ),
        glide(over("b5", 120), over("b5", 58)),
        titles=[
            text(0.8, 4.2, "Every piece wears a steel crown.", "The magnet finds it every time.")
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
        titles=[text(2.4, 6.0, TITLE, "A 3D-printed robot that plays chess.", "title")],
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
                0.5,
                3.8,
                "Both joint motors ride in the shoulder.",
                "{z_travel} mm of lift on one lead screw.",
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
        titles=[text(0.5, 3.8, "{reach} mm reach.", "All {targets} squares, pockets and slots.")],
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
            text(0.6, 3.4, "It watches the whole board.", "One camera, {camera_z} mm overhead.")
        ],
    ),
    # Exploded view, orbiting.
    shot(
        "explode",
        10.5,
        orbit((0, 20, 430), 1150, 520, az=(-50, 20), lens=50, fstop=8),
        hold(over("e3", 120)),
        titles=[
            text(4.0, 7.6, "{printed} printed parts.", "Three motors. One spine. A magnetic nose.")
        ],
        explode=[(0.0, 0.0), (1.0, 0.0), (3.8, 1.0), (7.4, 1.0), (9.9, 0.0)],
    ),
    # The move: the knight goes to the capture fan, the bishop takes c6. One take of the
    # real motion, cut between four cameras.
    shot(
        "game_wide",
        3.5,
        cam(
            pos=((-660, 840, 560), (-610, 770, 520)),
            target=((0, 150, 120), (-30, 170, 110)),
            lens=40,
            fstop=8,
        ),
        game(0.0),
        titles=[text(0.4, 3.3, "Horizon plays {move}.", "The engine thinks. The arm moves.")],
    ),
    shot(
        "game_take",
        3.5,
        cam(
            pos=((-390, 230, 140), (-370, 205, 135)),
            target=at("effector", dz=-35),
            lens=65,
            fstop=4,
            smooth=0.6,
        ),
        game(3.5),
    ),
    shot(
        "game_move",
        6.6,
        cam(
            pos=((-520, 430, 190), (-470, 370, 230)),
            target=at("effector", dz=-25),
            lens=50,
            fstop=5.6,
            smooth=0.5,
        ),
        game(7.0),
    ),
    shot(
        "game_eye",
        4.4,
        cam(
            pos=(at("lamp", dz=-30), at("lamp", dz=-30)),
            target=(at("lamp", dz=-700), at("lamp", dz=-700)),
            lens=34,
            fstop=11,
            focus=at("board"),
            up=(-1, 0, 0),
        ),
        game(13.6),
        titles=[text(0.4, 4.2, "Then it waits for you.", "", "callout")],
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
        titles=[text(0.8, 5.0, TITLE, "Your move.", "end")],
    ),
]

# Light levels over the film (absolute seconds). Each cue ramps its channels from
# their current value to the new one over `ramp` seconds (0 = a cut).
#   key   the big soft key and top light      rim    back strips
#   glow  the orange horizon on the backdrop   power  accent rings and light bar
#   ring  the camera lamp's ring light (and its light cone on the board)
LIGHTS = [
    (0.0, 0.0, {"key": 0, "rim": 0, "glow": 0, "power": 0, "ring": 0}),
    (0.3, 2.8, {"glow": 1, "rim": 0.6}),
    (1.0, 2.2, {"power": 1}),
    (4.5, 0.0, {"key": 0.5, "rim": 1}),
    (9.0, 0.0, {"key": 0, "rim": 1, "glow": 1}),
    (10.3, 2.2, {"key": 1}),
    (23.6, 0.6, {"ring": 1}),
    (55.0, 4.0, {"key": 0.3}),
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
