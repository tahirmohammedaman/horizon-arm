"""horizon-arm design parameters. Lengths in mm, angles in degrees.

World frame (used by every script):
  origin  on the joint-1 (shoulder) axis, at the top surface of the deck plate
  +Y      from the arm toward the board (and the human opponent)
  +X      to the arm's right, seen from behind the arm
  +Z      up
  theta1  angle of link 1, measured from +X, counter-clockwise seen from above
  theta2  angle of link 2 relative to link 1 (0 = arm straight)
  z       lift of the magnet face above its lowest position (0 .. Z_TRAVEL);
          the whole arm rides up and down the spine by this amount

Values marked "derived" are computed from the others - change the inputs, not them.
"""

import math
from pathlib import Path

# --- Printer ---------------------------------------------------------------
PRINT_BED = 220.0  # smallest bed the parts must fit (220-256 mm class), parts may lie diagonally

# --- Board -----------------------------------------------------------------
SQUARE = 40.0  # playing square edge
BORDER = 15.0  # frame around the 8x8 field
BOARD_T = 6.0  # board thickness; the playing surface is at z = BOARD_T
BASE_TO_BOARD = 40.0  # joint-1 axis to the near board edge, along +Y
ARM_PLAYS = "white"  # which side the arm sits on; sets the square names (a1 = arm's left)
LABEL_FONT = "Liberation Sans"  # board coordinates and the HORIZON inlays
# The font file is bundled (SIL OFL), so the label shapes are the same on every OS.
LABEL_FONT_PATH = str(Path(__file__).parent / "fonts" / "LiberationSans-Regular.ttf")
BOARD_W = 8 * SQUARE + 2 * BORDER  # derived: outer board size (square board)

# --- Pieces: the "crowned" set ------------------------------------------------
# Classic turned silhouettes; every piece ends in the same steel-capped crown.
PIECE_H = {"P": 32, "R": 36, "N": 42, "B": 46, "Q": 52, "K": 56}  # heights
PIECE_D = {"P": 24, "R": 27, "N": 27, "B": 27, "Q": 29, "K": 29}  # base diameters
CROWN_D = 18.0  # crown diameter = steel cap diameter (bridges both poles of the magnet)
CROWN_H = 5.0  # crown height above the collar
CAP_T = 1.5  # steel cap thickness (self-adhesive steel disc)
COLLAR_T = 4.0  # collar under the crown; its outline tells the camera which piece it is
LIFT_CLEARANCE = 8.0  # carried piece's bottom stays this far above the tallest standing piece

# --- Effector: floating electromagnet nose on a fixed stalk ---------------------
MAGNET_D = 20.0  # holding electromagnet 20x15 (5 V or 12 V, about 25 N on thick steel)
MAGNET_H = 15.0
NOSE_R = 14.5  # outer radius of the printed nose around the magnet
SKIRT_H = 4.0  # centring skirt below the magnet face; it funnels the crown in
SKIRT_PLAY = 0.3  # radial play between crown and skirt when seated
CAPTURE_R = 3.0  # the skirt's lead-in catches a piece this far off-centre
NOSE_FLOAT = 6.0  # the nose slides up this far on contact (touch-off, no crushing)
QUILL_D = 10.0  # tube between nose and link 2
ARM_CLEARANCE = 8.0  # link 2 underside above the tallest piece, with the nose on the board

# --- Z travel (derived from the piece set, not a free choice) ------------------
# Lowest magnet face: on the bare board, so the nose can touch off anywhere.
# Highest: carrying the tallest piece over another tallest piece.
MAG_Z_MIN = BOARD_T
MAG_Z_MAX = BOARD_T + 2 * max(PIECE_H.values()) + LIFT_CLEARANCE
Z_TRAVEL = MAG_Z_MAX - MAG_Z_MIN

# --- Arm links ----------------------------------------------------------------
L1 = 200.0  # link 1 (upper arm), shoulder axis to elbow axis
L2 = 200.0  # link 2 (forearm), elbow axis to tool axis
LINK1_T = 26.0  # link 1 height; hollow, the joint-2 belt runs inside
LINK2_T = 18.0  # link 2 height
LINK1_R_SHOULDER = 28.0  # plan-view end radii
LINK1_R_ELBOW = 26.0
LINK2_R_ELBOW = 26.0
LINK2_R_TIP = 15.0
LINK_FILLET = 5.0  # rounding of the link top/bottom edges
LINK_WALL = 2.4  # shell thickness of the hollow links
JOINT_GAP = 2.0  # vertical gap at the shoulder and at the elbow

# --- Vertical stack (derived). Underslung: pod on top, link 1 below it, link 2 lowest.
# Heights are measured up from the magnet face, so they hold at any lift.
DROP = max(PIECE_H.values()) + ARM_CLEARANCE  # magnet face to link 2 underside
LINK2_UP = DROP  # link 2 underside
LINK1_UP = LINK2_UP + LINK2_T + JOINT_GAP  # link 1 underside
POD_UP = LINK1_UP + LINK1_T + JOINT_GAP  # shoulder pod underside

# --- Belt drives (GT2, 2 mm pitch) ----------------------------------------------
GT2_PITCH = 2.0
BELT_W = 6.0
MOTOR_PULLEY_TEETH = 16
JOINT_PULLEY_TEETH = 80  # 5:1 on both joints, both big pulleys sit on the shoulder axis
DRIVE_BELT_TEETH = 110  # closed 220 mm belt, motor to shoulder axis (x2)
ELBOW_PULLEY_TEETH = 60  # 1:1 inside link 1: link 2 keeps its world angle when only joint 1 turns
ELBOW_BELT_TEETH = 260  # closed 520 mm belt; with 60T pulleys its centre distance is exactly L1


def pitch_d(teeth):
    """GT2 pulley pitch diameter."""
    return teeth * GT2_PITCH / math.pi


def belt_centre(belt_teeth, teeth_a, teeth_b):
    """Centre distance of two pulleys joined by a closed belt of the given tooth count."""
    big, small = pitch_d(max(teeth_a, teeth_b)), pitch_d(min(teeth_a, teeth_b))
    b = belt_teeth * GT2_PITCH - math.pi * (big + small) / 2
    return (b + math.sqrt(b * b - 2 * (big - small) ** 2)) / 4


DRIVE_C = belt_centre(DRIVE_BELT_TEETH, MOTOR_PULLEY_TEETH, JOINT_PULLEY_TEETH)  # derived

# --- Motors ------------------------------------------------------------------
NEMA17 = 42.3  # body square
NEMA17_L = 40.0  # all three motors (17HS4401 class, 0.4 N.m)
NEMA17_SHAFT_D = 5.0
NEMA17_SHAFT_L = 24.0
NEMA17_HOLE_SPACING = 31.0
MOTOR_TORQUE = 0.40  # N.m holding
MICROSTEPS = 16
MOTOR_STEPS = 200  # full steps per turn

# --- Shoulder pod: the Z carriage. Holds both joint motors and the coaxial drive.
# Pod frame: origin on the joint-1 axis at the pod underside, +Y toward the board.
POD_R = 40.0  # front radius around joint 1
POD_FLOOR_T = 10.0  # floor, seats the lower shoulder bearing
POD_J1_BELT_Z = 19.0  # joint-1 belt plane (lower level)
POD_DECK_Z = 29.0  # mid deck underside; seats the upper shoulder bearing, carries motor 1
POD_DECK_T = 8.0
POD_J2_BELT_Z = 52.0  # joint-2 belt plane (upper level)
POD_TOP_Z = 62.0  # top plate underside; carries motor 2
POD_TOP_T = 4.0
POD_H = POD_TOP_Z + POD_TOP_T + NEMA17_L + 4  # derived: shell height, covers motor 2
DRIVE_SPLAY = 35.0  # each motor sits this far off the -Y axis, seen from joint 1
MOTOR_X = DRIVE_C * math.sin(math.radians(DRIVE_SPLAY))  # derived: motors at (+-X, -Y)
MOTOR_Y = DRIVE_C * math.cos(math.radians(DRIVE_SPLAY))
POD_BACK_T = 6.0  # back plate, bolts to the rail blocks
POD_BACK_Y = MOTOR_Y + NEMA17 / 2 + 1  # derived: front face of the back plate (at -Y)
POD_HALF_W = MOTOR_X + NEMA17 / 2 + 3  # derived: half width of the pod's rear
SHOULDER_BEARING = (42.0, 30.0, 7.0)  # 6806: OD, ID, width; two of them carry the arm
HUB_D = 30.0  # hollow shoulder shaft (printed), bolted to link 1
INNER_SHAFT_D = 8.0  # joint-2 shaft, runs through the hub
INNER_BEARING = (16.0, 8.0, 5.0)  # 688
ELBOW_BEARING = (22.0, 8.0, 7.0)  # 608; the elbow axle is an M8 bolt

# --- Spine: 2040 extrusion standing on the deck behind the arm -------------------
SPINE_W = 20.0  # across (X); the rail sits on this face's single slot
SPINE_D = 40.0  # front to back (Y): the stiff direction faces the arm's overhang
SPINE_H = 500.0  # a standard cut length
RAIL_W, RAIL_H = 12.0, 8.0  # MGN12 rail section
RAIL_STACK = 13.0  # rail base to block top (MGN12H)
RAIL_BLOCK = (27.0, 45.4, 10.0)  # MGN12H block: width, length, body height
RAIL_L = 250.0
SPINE_FRONT_Y = -(POD_BACK_Y + POD_BACK_T + RAIL_STACK)  # derived
SPINE_Y = SPINE_FRONT_Y - SPINE_D / 2  # derived: spine centre
RAIL_Z0 = MAG_Z_MIN + POD_UP - 8  # derived: rail bottom, just under the lowest pod

# --- Z drive: T8 lead screw beside the spine, motor on the deck inside the plinth ---
LEADSCREW_D = 8.0
LEADSCREW_LEAD = 8.0  # mm per turn (4-start)
LEADSCREW_L = 300.0
Z_SCREW_X = SPINE_W / 2 + NEMA17 / 2 + 1  # derived: the motor just clears the spine
Z_SCREW_Y = SPINE_Y
Z_COUPLER_H = 25.0
CHAIN_W = 16.0  # cable chain on the spine's other side
CHAIN_T = 12.0

# --- Plinth: low housing around the spine foot (Z motor, controller, USB hub) ------
PLINTH_HALF_W = 92.0
PLINTH_FRONT_Y = -58.0
PLINTH_BACK_Y = -198.0  # deep enough to hold the power brick behind the spine
PLINTH_H = 52.0  # stays under link 2 even with the nose on the board
DOCK_H = 6.0  # dock boss on the plinth top: a dummy crown the nose rests on when parked

# --- Camera lamp: boom from the spine top, camera and ring light looking straight down
CAMERA_Y = 150.0  # over the middle of everything the camera must see
CAMERA_Z = 680.0  # lens height above the deck
CAMERA_FOV = (48.0, 37.0)  # lens field of view, long side along Y (6 mm M12 lens, 1/2.7" 4:3)
CAMERA_PX = (2592, 1944)  # 5 MP module
CAMERA_PCB = 38.0  # square USB camera board
BOOM_D = 16.0  # carbon or aluminium tube
LAMP_R = 46.0  # camera head radius
SHOW_CAMERA = True

# --- Capture fans: the arm's own captures, two arcs of pockets each side of the base ---
FAN_RADII = (142.0, 182.0)  # pocket circles around joint 1
FAN_PER_ARC = 4
FAN_PITCH = 34.0  # pocket spacing along an arc
FAN_START = -6.0  # first pocket, degrees behind the X axis (negative = toward the board)
TRAY_T = 5.0
TRAY_POCKET_D = 31.0
TRAY_POCKET_DEPTH = 2.0

# --- Side rails: where the human puts the pieces they capture ----------------------
RAIL_SLOTS = 8  # per side
RAIL_PITCH = 36.0
RAIL_X = BOARD_W / 2 + 26.0  # slot centres, each side of the board
RAIL_Y0 = BASE_TO_BOARD + 20.0  # first slot

# --- Front edge: horizon light bar and the "your move" paddle ----------------------
BAR_GAP = 8.0  # board edge to light bar
BAR_D = 16.0  # bar depth (Y)
BAR_H = 9.0
PADDLE_D = 44.0  # "your move" paddle at one end of the bar
PADDLE_SIDE = -1  # -1 = the human's right hand (the human faces the arm, so that is -X), +1 = left

# --- Deck plate: one 12 mm sheet; arm, board and camera stay registered ------------
DECK_T = 12.0
DECK_MARGIN = 16.0

# --- Joint limits -------------------------------------------------------------------
THETA1_MIN = -70.0  # the rear sector belongs to the spine
THETA1_MAX = 250.0
THETA2_MAX = 165.0  # +/- elbow fold; link 2 passes under link 1, hard stop at 168
KEEPOUT_CLEARANCE = 5.0  # min gap between the links and the spine group, plan view

# Park pose: the arm wraps around its own spine. Link 1 points back-left, link 2
# crosses behind the spine, and the nose rests on the dock at the plinth's rear.
# Nothing the camera needs (board, rails, fans) is covered.
PARK = (236.0, 121.0, PLINTH_H + DOCK_H - MAG_Z_MIN)  # theta1, theta2, z
DOCK_XY = (  # derived: where the park pose puts the nose
    L1 * math.cos(math.radians(PARK[0])) + L2 * math.cos(math.radians(PARK[0] + PARK[1])),
    L1 * math.sin(math.radians(PARK[0])) + L2 * math.sin(math.radians(PARK[0] + PARK[1])),
)

# --- Colours --------------------------------------------------------------------------
WHITE = "#F2F2EE"  # printed housings
GRAPHITE = "#2E3136"  # joint caps, trims, trays
ACCENT = "#FF6A13"  # horizon orange: joint rings, light bar, status ring
STEEL = "#AEB4BC"
ALUMINIUM = "#C9CDD2"
ANODISED = "#3B3F45"  # black-anodised extrusion
MOTOR_BLACK = "#1E1F22"
BELT = "#151515"
BRASS = "#C9A24A"
CARBON = "#202124"
PCB = "#1F6B45"
LENS = "#101114"
DIFFUSER = "#FFE9D6"  # light ring / bar when off
DECK = "#3A3E44"
BOARD_FRAME = "#5A3A22"
BOARD_LIGHT = "#E9D3AC"
BOARD_DARK = "#8A5A34"
PIECE_WHITE = "#F4EFE4"
PIECE_BLACK = "#26272A"
XRAY_ALPHA = 0.22  # housing opacity with --xray
