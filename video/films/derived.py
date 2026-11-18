"""Derived, not chosen: the technical film, shot by shot.

Each shot takes one decision from docs/design.md, shows the mechanism doing it, and
lands one number. Every number is computed at export time from the CAD
(cad/config.py, the kinematics, budget.py's own report; see engineering_facts() in
export_scene.py), so a design change re-measures the film. The look is a drafting
table: pale paper, a millimetre grid, orthographic plan and elevation views, ink
type and dimension lines (titles_films.py).

    uv run video/make.py --film derived stills|preview|final

Helpers and point syntax: shots.py. The graphics' extra points (a dimension line's
ends a and b) are listed in `points` so the export resolves them.
"""

import config as C
from shots import at, cam, glide, hold, joints, orbit, over, shot, text, tour

FPS = 30
TITLE = "HORIZON ARM"
LOOK = "drafting"
RESOLUTION = (1920, 1080)
BUDGET = True  # quote budget.py's report
FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"  # the start position
GAME = []  # no game: the arm only shows how it moves

# Colours (make.py --palette NAME tries another). accent: graphics, belts, x-ray and,
# with machine=True, the machine's own accent parts (a colourway); ink/soft: type and
# lines; plate: behind type; paper/grid: the studio sweep and its millimetre grid.
PALETTES = {
    "cobalt": {
        "accent": "#2B54E8", "ink": "#151C2C", "soft": "#5A6478", "plate": "#EEF0F4",
        "paper": "#D9DEE6", "grid": "#3A4A70", "machine": True,
    },
    "blueprint": {
        "accent": "#FFC23D", "ink": "#F2F5FA", "soft": "#B8C6E0", "plate": "#1D3B73",
        "paper": "#1D3B73", "grid": "#9DB7E6", "machine": True,
    },
    "signal": {
        "accent": "#E5342A", "ink": "#141414", "soft": "#5E5E5E", "plate": "#F1EEE8",
        "paper": "#E6E1D8", "grid": "#6A5E50", "machine": True,
    },
}  # fmt: skip
PALETTE = "blueprint"

# Housings the "xray" light channel fades to glass, so the belts show.
XRAY = (
    "pod shell|pod chassis|pod horizon line|shoulder cap|shoulder ring|"
    "link1 upper shell|link1 belly pan|link1 cable cover|link1 logo|elbow cap|elbow ring"
)

# Heights of things that do not move (mm above the deck), from config.py.
FACE_LOW = C.MAG_Z_MIN  # magnet face with the nose on the board
POD_LOW = FACE_LOW + C.POD_UP  # pod underside, arm all the way down
POD_HIGH = POD_LOW + C.Z_TRAVEL
CARRY_POD = POD_HIGH  # the arm at carry height (z = Z_TRAVEL)


def plan(cx, cy, width):
    """An orthographic plan view (from above, the board at the top of the frame),
    `width` mm across."""
    return cam(pos=(cx, cy, 2500), target=(cx, cy, 0), up=(0, 1, 0), ortho=width)


def dim(t0, t1, a, b, label, sub="", offset=(0, 0, 0), **extra):
    """A dimension line from point a to point b."""
    return text(t0, t1, label, sub, "dim", a=a, b=b, offset=offset, points=["a", "b"], **extra)


def spec(t0, t1, line, sub, tag=None, **extra):
    return text(t0, t1, line, sub, "spec", tag=tag, **extra)


SHOTS = [
    # Plan view: the arm reaches for h8, and the first number draws itself.
    shot(
        "open",
        5.0,
        plan(-230, 135, 1010),
        tour(over("e4", 110), over("h8", 110), over("h8", 110)),
        titles=[
            spec(
                0.3,
                5.0,
                "Every number in this film",
                "was computed by the CAD that drew it.",
                serif=True,
            ),
            dim(
                2.4,
                5.0,
                (0, 0, 0),
                at("effector"),
                "{farthest} mm",
                "shoulder axis to h8",
                accent=True,
            ),
        ],
        hide=["lamp"],
    ),
    # Side elevation: the height chain, from the king up.
    shot(
        "stack",
        8.0,
        cam(pos=(2500, 60, 190), target=(0, 60, 190), up=(0, 0, 1), ortho=950),
        tour(over("e3", 0), over("e3", 0), over("e3", C.Z_TRAVEL)),
        titles=[
            spec(
                0.3,
                7.9,
                "Heights are derived, not chosen.",
                "Every one starts from the tallest piece, the king.",
                tag=("01", "HEIGHTS"),
            ),
            dim(
                0.9,
                7.9,
                (20, 75, C.BOARD_T),
                (20, 75, C.BOARD_T + C.PIECE_H["K"]),
                "{king} mm",
                "king",
                offset=(0, -26, 0),
                label_at=(-70, 0),
            ),
            dim(
                1.9,
                4.6,
                at("effector"),
                at("effector", dz=C.DROP),
                "{drop} mm",
                "king + {arm_clearance}",
                offset=(0, 30, 0),
                label_at=(80, 0),
            ),
            dim(
                4.2,
                7.9,
                (0, C.SPINE_Y - 45, POD_LOW),
                (0, C.SPINE_Y - 45, POD_HIGH),
                "{z_travel} mm",
                "2 × king + {lift_clearance}",
                label_at=(-95, 0),
            ),
        ],
    ),
    # X-ray orbit round the shoulder pod: two motors, two belts, one axis.
    shot(
        "coaxial",
        8.0,
        orbit((0, -10, CARRY_POD + 30), 560, 330, az=(18, 62), lens=40, fstop=11),
        tour(joints(70, 100), joints(110, 100), joints(110, 40)),
        titles=[
            spec(
                0.4,
                7.9,
                "Two motors, one axis.",
                "{motor_teeth}:{joint_teeth} belts, {ratio}:1 on both joints. A closed {drive_belt} mm\n"
                "belt puts each motor {drive_c} mm from the shoulder axis.",
                tag=("02", "THE SHOULDER"),
            ),
            dim(
                1.6,
                7.9,
                (0, 0, CARRY_POD + C.POD_J1_BELT_Z),
                (C.MOTOR_X, -C.MOTOR_Y, CARRY_POD + C.POD_J1_BELT_Z),
                "{drive_c} mm",
                accent=True,
                label_at=(0, -36),
            ),
        ],
    ),
    # Plan view: only the shoulder turns, and the forearm slides without turning.
    shot(
        "parallel",
        8.5,
        plan(-230, 135, 1010),
        glide(joints(40, 100), joints(140, 0)),
        titles=[
            text(0.0, 8.5, "", style="outline", links=["link2"], every=0.85),
            spec(
                0.3,
                4.3,
                "The forearm keeps its angle.",
                "A 1:1 belt in link 1: when only the shoulder turns,\n"
                "link 2 slides sideways without turning.",
                tag=("03", "THE ELBOW BELT"),
            ),
            spec(
                4.5,
                8.4,
                "Motor 1 feels {inertia_parallel} kg·cm², not {inertia_rigid}.",
                "Link 2 acts as a point mass at the elbow,\nnot as a long lever.",
                tag=("03", "THE ELBOW BELT"),
            ),
        ],
        hide=["lamp"],
    ),
    # Plan view, wider: the ring the nose can reach, and every target in it.
    shot(
        "reach",
        8.5,
        plan(-170, 140, 1150),
        tour(over("e4"), over("a8"), over("capL1"), over("railR8"), over("h8")),
        titles=[
            text(0.0, 8.5, "", style="reachmap"),
            spec(
                0.4,
                8.4,
                "{targets} of {targets} targets in reach.",
                "{squares} squares, {pockets} capture pockets, {slots} rail slots.\n"
                "The farthest is {far_margin} mm inside the {reach_full} mm reach.",
                tag=("04", "REACH"),
            ),
        ],
        hide=["lamp"],
    ),
    # Low, in front: link 2 folds flat under link 1 to reach d1.
    shot(
        "fold",
        5.5,
        cam(pos=((210, 470, 120), (170, 430, 110)), target=(-10, 40, 150), lens=30, fstop=8),
        tour(over("d4", 60), over("d1", 60), over("d1", 60)),
        titles=[
            spec(
                0.4,
                5.4,
                "It folds flat under itself.",
                "Link 2 hangs below link 1, so d1, in front of the shoulder,\n"
                "takes {fold}° of a {fold_limit}° fold. No dead zone.",
                tag=("05", "UNDERSLUNG"),
            ),
        ],
    ),
    # Exploded orbit: every printed part, and the bed it has to fit.
    shot(
        "bed",
        7.5,
        orbit((0, 20, 400), 1550, 560, az=(-40, 15), lens=50, fstop=11),
        hold(over("e3", 120)),
        titles=[
            spec(
                1.6,
                7.4,
                "{printed} printed parts.",
                "Each fits a {bed} mm print bed. The largest needs {largest} mm.",
                tag=("06", "PRINTABLE"),
            )
        ],
        explode=[(0.0, 0.0), (0.5, 0.0), (2.6, 1.0), (5.8, 1.0), (7.4, 0.0)],
    ),
    # Plan view of the base: the arm wraps round the spine onto its dock.
    shot(
        "park",
        5.0,
        plan(-120, -40, 760),
        glide(over("e2"), {"park": True}),
        titles=[
            text(2.6, 5.0, "{park_gap} mm", style="gap"),
            spec(
                0.4,
                4.9,
                "{park_gap} mm from the spine, parked.",
                "The tightest gap in the design ({keepout} mm required).\n"
                "The nose rests on a dock, so the lead screw needn't hold the arm.",
                tag=("07", "PARK"),
            ),
        ],
        hide=["lamp"],
    ),
    # The camera lamp switches on; its view drawn onto the deck.
    shot(
        "eye",
        5.5,
        cam(pos=((1150, 1020, 560), (1080, 960, 600)), target=(0, 170, 280), lens=30, fstop=11),
        hold(over("e4", 120)),
        titles=[
            text(0.4, 5.5, "", style="frustum"),
            spec(
                0.4,
                5.4,
                "A {fov}° lens for a {fov_need}° scene.",
                "One camera {camera_z} mm above the deck: {px_mm} px per mm.",
                tag=("08", "THE EYE"),
            ),
        ],
    ),
    # The budget, as the script prints it, and the title block.
    shot(
        "end",
        7.0,
        cam(
            pos=((900, 1150, 520), (1150, 1500, 640)),
            target=((-120, 60, 260), (-160, 60, 280)),
            lens=40,
            fstop=11,
            ease="out",
        ),
        hold({"park": True}),
        titles=[
            text(0.2, 4.6, "", style="readout"),
            text(4.2, 7.0, TITLE, "A 3D-printed robot that plays chess", "block", side="right"),
        ],
    ),
]


def start(name):
    """Film time (s) at which a shot starts."""
    t = 0.0
    for s in SHOTS:
        if s["name"] == name:
            return t
        t += s["duration"]
    raise KeyError(name)


# Light levels (see LIGHTS in storyboard.py). The drafting look has the "power"
# (accents), "ring" (camera lamp), "xray" (housings to glass) and "belts" channels.
LIGHTS = [
    (0.0, 0.0, {"power": 1, "ring": 0, "xray": 0, "belts": 0}),
    (start("coaxial") + 0.2, 0.9, {"xray": 1, "belts": 1}),
    (start("parallel") - 0.4, 0.4, {"xray": 0, "belts": 0}),
    (start("eye") + 0.3, 0.6, {"ring": 1}),
]
