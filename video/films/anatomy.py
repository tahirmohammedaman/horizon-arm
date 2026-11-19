"""Anatomy: the launch film, cut for the CAD. A preview, being refined.

The same night studio, orange horizon and type as the launch film (storyboard.py),
told as what it is underneath: a parametric CAD model in build123d. The machine
boots as its own B-rep wireframe and is printed into being by a rising build plane;
the exploded view takes the middle of the film, with numbered balloons, assembly
axes and the bill of materials; three manufacturing drawings plot themselves from
the real hidden-line projections; then the arm plays the Opera Game from move 13,
with every capture going to its pocket or rail.

    uv run video/make.py --film anatomy stills|preview|final

Every number and line is from the CAD at export time: the edges (export_scene.edge_lines),
the drawings (DRAWINGS, by HLR), the source quoted (CODE, from cad/config.py), the BOM
(budget.py's masses). Title styles: titles.py (the launch film's) and titles_cad.py.
"""

import config as C
from shots import PARK, at, cam, game, glide, hold, leak, orbit, over, shot, text

FPS = 30
TITLE = "HORIZON ARM"
LOOK = "night"
RESOLUTION = (1920, 1080)
BUDGET = True  # the engineering facts ({drive_c}, {ratio}, ...)
EDGES = True  # the CAD wireframe, drawings, BOM and source

# The Opera Game from move 13 (Morphy vs the Duke and the Count, Paris 1858). The arm
# plays White: two captures of its own (13. Rxd7, 15. Bxd7+) go to its fans; the
# human's three (13...Rxd7, 15...Nxd7, 16...Nxb8) to the rails.
FEN = "3rkb1r/p2nqppp/5n2/1B2p1B1/4P3/1Q6/PPP2PPP/2KR3R w k - 3 13"
GAME = [
    ("arm", "d1d7"),  # 13. Rxd7!
    ("human", "d8d7"),  # 13... Rxd7
    ("arm", "h1d1"),  # 14. Rd1
    ("human", "e7e6"),  # 14... Qe6
    ("arm", "b5d7"),  # 15. Bxd7+
    ("human", "f6d7"),  # 15... Nxd7
    ("arm", "b3b8"),  # 16. Qb8+!!
    ("human", "d7b8"),  # 16... Nxb8
    ("arm", "d1d8"),  # 17. Rd8#
]
HUMAN_THINKS = 2.4
MATE_SQUARE = "e8"
SAN = ["13.", "Rxd7", "13...", "Rxd7", "14.", "Rd1", "14...", "Qe6", "15.", "Bxd7+",
       "15...", "Nxd7", "16.", "Qb8+", "16...", "Nxb8", "17.", "Rd8#"]  # fmt: skip
MOVES = [(who, uci, SAN[2 * i], SAN[2 * i + 1]) for i, (who, uci) in enumerate(GAME)]

# The night palette, for the styles shared with the technical film (dimension lines).
PALETTES = {
    "night": {
        "accent": "#FF6A13", "ink": "#F7F5F0", "soft": "#9AA0AA", "plate": "#0D0F12",
        "paper": "#0D0F12", "grid": "#2A2E35",
    },
}  # fmt: skip
PALETTE = "night"

# The lines of cad/config.py the film quotes: the height chain and the arm.
CODE = ["PIECE_H", "LIFT_CLEARANCE", "Z_TRAVEL", "DROP", "L1", "JOINT_PULLEY_TEETH"]

# The intro's timing. The score is 120 bpm; the build shot is four bars.
BEAT = 0.5  # s
TYPE_DELAY = 0.4  # s after the code title starts, the first key (sound_films types with it)
TYPE_CPS = 46  # characters a second
CODE_SHOT = 7.5  # s: the typing ends at 5.45 s, then a pause with the caret, and the cut
FIRST_LINE = 37  # the editor numbers the quoted lines from here, one after another
BUILD_SHOT = 8 * 2 * BEAT  # s
BUILD_TOP = 0.745  # m, the build plane's last height: just over the lamp
SNAP_REACH = 20  # mm: in the crown shot the bishop jumps to the nose this close (film licence)

# Manufacturing drawings: a printed body each, its hidden-line views straight from the B-rep.
# The core parts, shoulder to nose, then the piece the nose picks up.
DRAWINGS = [
    {"module": "shoulder", "part": "pod chassis", "no": "HA-202", "name": "SHOULDER POD · CHASSIS"},
    {"module": "shoulder", "part": "pod shell", "no": "HA-201", "name": "SHOULDER POD · SHELL"},
    {"module": "link1", "part": "link1 upper shell", "no": "HA-301", "name": "LINK 1 · UPPER SHELL"},
    {"module": "link2", "part": "link2 beam", "no": "HA-401", "name": "LINK 2 · BEAM"},
    {"module": "effector", "part": "nose", "no": "HA-501", "name": "MAGNETIC NOSE"},
    {"module": "pieces", "part": "piece K", "no": "HA-906", "name": "CROWNED KING"},
]  # fmt: skip
SHEET = 4.0  # s on screen per drawing

# The exploded view's balloons: (number, part label regex, name on the balloon).
BALLOONS = [
    (1, "^pod shell$", "POD SHELL"),
    (2, "^shoulder cap$", "SHOULDER CAP"),
    (3, "^J1 motor$", "NEMA 17 · JOINT 1"),
    (4, "^J2 motor$", "NEMA 17 · JOINT 2"),
    (5, "^pod chassis$", "POD CHASSIS"),
    (6, "^shoulder bearing upper", "BEARING 6806"),
    (7, "^link1 upper shell$", "LINK 1 SHELL"),
    (8, "^elbow belt", "ELBOW BELT 1:1"),
    (9, "^link2 beam$", "LINK 2 BEAM"),
    (10, "^nose$", "MAGNETIC NOSE"),
    (11, "^electromagnet", "ELECTROMAGNET"),
]

# Housings the "xray" light channel fades to glass, so the belts show (the drive shot).
XRAY = (
    "pod shell|pod chassis|pod horizon line|shoulder cap|shoulder ring|"
    "link1 upper shell|link1 belly pan|link1 cable cover|link1 logo|elbow cap|elbow ring"
)
EXPLODE = {
    "pod": {
        "lift": 260,
        "stretch": (1.0, 1.8),
        "parts": {"pod shell": (0, 0, 210), "shoulder cap|shoulder ring": (0, 0, 320)},
    },
    "link1": {
        "lift": 130,
        "stretch": (0.0, 2.0),
        "parts": {
            "upper shell|logo|cable cover": (0, 0, 85),
            "belly pan": (0, 0, -50),
            "elbow cap|elbow ring": (0, 0, 120),
        },
    },
    "link2": {
        "lift": 35,
        "stretch": (0.0, 1.6),
        "parts": {"cable cover|fiducial": (0, 0, 50), "wrist cap|wrist ring": (0, 0, 80)},
    },
    "effector": {"lift": -15, "stretch": (0.0, 2.6), "parts": {}},
}

HOME = over("e3", 120)
POD_LOW = (
    C.MAG_Z_MIN + C.POD_UP
)  # pod underside with the nose on the board (mm)  # the arm's pose for the product shots


def start(name):
    """Film time (s) at which a shot starts."""
    t = 0.0
    for s in SHOTS:
        if s["name"] == name:
            return t
        t += s["duration"]
    raise KeyError(name)


SHOTS = [
    # Black. The source types itself; behind it the wireframe glows up. After the last
    # line, a pause with the caret blinking on a new line, then the cut.
    shot(
        "code",
        CODE_SHOT,
        cam(
            pos=((760, 900, 520), (700, 820, 500)),
            target=((170, -110, 300), (160, -110, 300)),
            lens=45,
            fstop=4.0,
            focus=(-20, 60, 300),
        ),
        hold(HOME),
        titles=[
            text(
                0.2,
                CODE_SHOT,
                "",
                "cad/config.py",
                "code",
                delay=TYPE_DELAY,
                cps=TYPE_CPS,
                first_line=FIRST_LINE,
            ),
        ],
    ),
    # The build plane rises through the wireframe: the machine prints itself, one layer
    # per sixteenth note of the score, from the first beat to one beat before the reveal.
    shot(
        "build",
        BUILD_SHOT,
        orbit((-20, 40, 260), 1150, 330, az=(32, 58), lens=42, fstop=8),
        hold(HOME),
        titles=[
            text(
                0.0,
                6.0,
                "assembly.py",
                "build123d 0.13.0",
                "viewport",
                mode="REGENERATING",
                progress=(BEAT, BUILD_SHOT - BEAT),
            ),
            text(1.0, BUILD_SHOT - 0.2, "Designed in code.", "PROJECT HORIZON", "intro"),
        ],
    ),
    # Reveal, as the launch film: silhouette against the horizon, then the key light.
    shot(
        "reveal",
        5.5,
        cam(
            pos=((640, 1450, 470), (540, 1260, 520)),
            target=((170, 40, 400), (160, 40, 410)),
            lens=40,
            fstop=8,
            focus=at("pod"),
        ),
        glide(over("e5", 120), over("d4", 100)),
        titles=[leak(), text(1.6, 5.5, TITLE, "A 3D-printed robot that plays chess.", "title")],
    ),
    # Macro: the crown. The nose comes down and the bishop jumps up to the magnet.
    shot(
        "crown",
        4.0,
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
                0.5,
                3.9,
                "Every piece wears a steel crown.",
                "The magnet finds it, every time.",
                tag=("01", "THE CROWN"),
            )
        ],
        snap=("g5", SNAP_REACH),
    ),
    # The pod rides the spine, with its travel dimensioned.
    shot(
        "pod",
        4.5,
        cam(
            pos=((-760, 520, 300), (-700, 470, 340)),
            target=((0, -60, 230), (0, -60, 250)),
            lens=40,
            fstop=5.6,
        ),
        glide(over("e6", 0), over("e6", 120)),
        titles=[
            text(
                0.3,
                4.4,
                "{z_travel} mm of lift.",
                "Two kings and {lift_clearance} mm, derived, not chosen.",
                tag=("02", "THE SPINE"),
            ),
            text(
                0.9,
                4.4,
                "{z_travel} mm",
                "Z travel",
                "dim",
                a=(-80, -30, POD_LOW),
                b=(-80, -30, POD_LOW + C.Z_TRAVEL),
                offset=(0, 0, 0),
                points=["a", "b"],
                accent=True,
                label_at=(-80, 0),
            ),
        ],
    ),
    # X-ray: the housings go to glass and the belts light up.
    shot(
        "drive",
        6.0,
        orbit((0, -20, 330), 520, 260, az=(20, 70), lens=40, fstop=8),
        glide(over("c5", 120), over("f5", 120)),
        titles=[
            text(
                0.4,
                5.9,
                "Two motors. One axis.",
                "{motor_teeth}:{joint_teeth} belts, {ratio}:1 on both joints.",
                tag=("03", "THE DRIVE"),
            ),
            text(0.0, 6.0, "drive.step", "", "viewport", mode="X-RAY", corner=True),
        ],
    ),
    # The links sweep the board.
    shot(
        "links",
        3.5,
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
                0.3,
                3.4,
                "{reach} mm reach.",
                "All {targets} squares, pockets and slots.",
                tag=("04", "THE REACH"),
            )
        ],
    ),
    # The exploded view: balloons, assembly axes, the bill of materials.
    shot(
        "explode",
        13.0,
        orbit((0, -10, 470), 1250, 360, az=(-62, -14), lens=46, fstop=11),
        hold(HOME),
        titles=[
            text(0.0, 13.0, "horizon-arm.step", "", "viewport", mode="EXPLODED VIEW", corner=True),
            text(2.2, 13.0, "", style="axes"),
            text(3.0, 13.0, "", style="balloons"),
            text(4.6, 13.0, "BILL OF MATERIALS", "", "bom"),
            text(
                8.6,
                13.0,
                "{printed} printed parts.",
                "Three motors. One spine. A magnetic nose.",
                tag=("05", "THE BUILD"),
            ),
        ],
        explode=[(0.0, 0.0), (0.8, 0.0), (4.0, 1.0), (13.0, 1.0)],
    ),
    # Manufacturing drawings, plotted from the B-rep, over the exploded arm.
    shot(
        "drawings",
        SHEET * len(DRAWINGS),
        orbit((0, -10, 470), 1250, 360, az=(-14, 40), lens=46, fstop=2.2),
        hold(HOME),
        titles=[
            text(i * SHEET, end, "", style="sheet", sheet=i, of=len(DRAWINGS))
            for i in range(len(DRAWINGS))
            # each stays until the next has slid over it
            for end in [(i + 1) * SHEET + (0.7 if i < len(DRAWINGS) - 1 else 0.0)]
        ],
        explode=[(0.0, 1.0), (SHEET * len(DRAWINGS), 1.0)],
    ),
    # Back together.
    shot(
        "assemble",
        4.0,
        orbit((0, 20, 430), 1150, 520, az=(22, 34), lens=50, fstop=8),
        hold(HOME),
        titles=[text(0.6, 3.9, "ASSEMBLED  ·  {printed} PRINTED PARTS", "", "status")],
        explode=[(0.0, 1.0), (0.2, 1.0), (2.8, 0.0)],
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
                0.4,
                3.4,
                "It watches the whole board.",
                "{fov}° from {camera_z} mm: {px_mm} px per mm.",
                tag=("06", "THE EYE"),
                pin=at("lamp", dz=-12),
            )
        ],
    ),
    # --- The Opera Game. Game times are set from the planner's events below. ---
    shot(
        "game_wide",
        4.5,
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
                4.4,
                "The Opera Game",
                "Morphy's finale, played by Horizon.",
                "chapter",
                kicker="PARIS  ·  1858",
                detail="PAUL MORPHY  vs  DUKE KARL & COUNT ISOUARD",
            ),
            text(1.2, 4.5, "", style="movelog", upto=0),
        ],
    ),
    # 13. Rxd7: the black knight on d7 is taken first, to the arm's fan.
    shot(
        "take_knight",
        3.5,
        cam(
            pos=((-430, 360, 170), (-450, 170, 135)),
            target=(at("effector", dz=-40), at("effector", dz=-40)),
            lens=35,
            fstop=4,
            smooth=0.5,
        ),
        game(4.5),
        titles=[text(0.2, 3.5, "", style="capture", piece="d7", move="d1d7")],
    ),
    # Time-lapse: the rook lands, the human recaptures, 14. Rd1, 14... Qe6.
    shot(
        "timelapse",
        5.5,
        cam(
            pos=((520, 760, 820), (420, 820, 860)),
            target=((-20, 190, 0), (-30, 200, 0)),
            lens=30,
            fstop=8,
        ),
        game(8.0, end=35.5),
        titles=[
            text(0.0, 5.5, "", style="timelapse"),
            text(0.0, 5.5, "", style="movelog", upto=4),
        ],
    ),
    # 15. Bxd7+: the black rook on d7 goes to the fan first.
    shot(
        "take_rook",
        4.5,
        cam(
            pos=((-470, -230, 210), (-490, -150, 190)),
            target=(at("effector", dz=-70), at("effector", dz=-70)),
            lens=32,
            fstop=4,
            smooth=0.5,
        ),
        game(35.5),
        titles=[text(0.2, 4.5, "", style="capture", piece="d8", move="b5d7")],
    ),
    # ...and the bishop lands on d7 with check.
    shot(
        "check",
        4.2,
        cam(
            pos=((-170, 590, 120), (-140, 560, 105)),
            target=((-20, 330, 40), (-10, 335, 38)),
            lens=40,
            fstop=3.5,
        ),
        game(42.0),
        titles=[
            text(0.2, 4.2, "", style="movelog", upto=5),
            text(3.0, 4.2, "CHECK", style="mark", pin=at("e8"), radius=26),
        ],
    ),
    # The robot's camera sees 15... Nxd7: the knight takes the bishop, which goes to a rail.
    shot(
        "detect",
        3.2,
        cam(
            pos=(at("lamp", dz=-30), at("lamp", dz=-30)),
            target=(at("lamp", dz=-700), at("lamp", dz=-700)),
            lens=25,
            fstop=11,
            focus=at("board"),
            up=(-1, 0, 0),
        ),
        game(48.4),
        titles=[text(0.0, 3.2, "15... Nxd7", "", "detect", move="f6d7")],
    ),
    # The launch film's finale, 50.5 s later in the game: 16. Qb8+!! Nxb8 17. Rd8#.
    shot(
        "game_queen",
        4.6,
        cam(
            pos=((-400, 560, 190), (-360, 520, 165)),
            target=((-40, 330, 40), (-30, 340, 38)),
            lens=36,
            fstop=4,
        ),
        game(54.5),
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
        game(59.1),
        titles=[text(0.0, 6.4, "16... Nxb8", "17. Rd8#", "vision", move=["d7", "b8"])],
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
        game(65.4),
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
        game(68.1, speed=[(0, 1.0), (0.6, 0.3), (3.4, 0.3), (4.4, 1.0)]),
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
    shot("mate", 4.5, orbit((20, 355, 30), 300, 70, az=(28, 52), lens=58, fstop=3.5), game(70.4)),
    # End: the pull-back, and the arm goes back to being a drawing.
    shot(
        "end",
        6.5,
        cam(
            pos=((540, 1260, 520), (700, 1620, 600)),
            target=((160, 40, 410), (230, 40, 430)),
            lens=40,
            fstop=8,
            focus=at("pod"),
            ease="out",
        ),
        hold(PARK),
        titles=[
            leak(),
            text(0.6, 6.5, TITLE, "Your move.", "end"),
            text(2.6, 6.5, "", style="specline"),
        ],
    ),
]

# Light levels (absolute seconds; see LIGHTS in storyboard.py). Beyond the launch film's
# channels: "wire" (the B-rep edges glow), "build" (the height, in metres, below which
# the parts exist: the build plane), "xray" (housings to glass) and "belts".
LIGHTS = [
    (0.0, 0.0, {"key": 0, "rim": 0, "glow": 0, "power": 0, "ring": 0, "wire": 0, "build": -0.03}),
    (0.0, 0.0, {"xray": 0, "belts": 0}),
    (0.6, 2.4, {"wire": 1, "glow": 0.35, "rim": 0.25}),
    # the plane climbs at a constant speed to just over the lamp (the top, 732 mm)
    (start("build") + BEAT, BUILD_SHOT - 2 * BEAT, {"build": BUILD_TOP}, "linear"),
    (start("build") + 1.0, 4.0, {"glow": 1, "rim": 0.7}),
    (start("build") + 3.5, 1.0, {"power": 1}),  # as the plane reaches the pod
    (start("reveal"), 0.0, {"build": 9, "key": 0, "rim": 1}),
    (start("reveal") + 0.3, 1.4, {"wire": 0}),
    (start("reveal") + 1.3, 2.2, {"key": 1}),
    (start("drive") + 0.4, 0.9, {"xray": 1, "belts": 1}),
    (start("links") - 0.3, 0.4, {"xray": 0, "belts": 0}),
    (start("explode") + 0.8, 1.6, {"wire": 0.4, "key": 0.75}),
    (start("drawings") + 0.2, 1.2, {"key": 0.3, "wire": 0.7, "glow": 0.6}),
    (start("assemble"), 0.8, {"key": 1, "glow": 1}),
    (start("assemble") + 2.6, 1.0, {"wire": 0}),
    (start("eye") + 0.6, 0.6, {"ring": 1}),
    (start("game_mate") + 3.2, 0.5, {"key": 0.3, "ring": 0.4, "mate": 1}),
    (start("end") + 0.5, 1.2, {"key": 0.6, "ring": 1, "mate": 0}),
    (start("end") + 1.6, 1.4, {"wire": 1, "key": 0.3}),
    (start("end") + 1.7, 0.0, {"build": 0.95}),
    (start("end") + 1.75, 3.6, {"build": 0.2}),
]
