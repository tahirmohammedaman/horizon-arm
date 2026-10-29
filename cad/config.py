"""horizon-arm design parameters. Lengths in mm, angles in degrees.

World frame (used by every script):
  origin  on the joint-1 (shoulder) axis, at the top surface of the deck plate
  +Y      from the arm toward the board (and the human opponent)
  +X      to the arm's right, seen from behind the arm
  +Z      up
  theta1  angle of link 1, measured from +X, counter-clockwise seen from above
  theta2  angle of link 2 relative to link 1 (0 = arm straight)
  z       lift of the magnet above its lowest position (0 .. Z_TRAVEL)

Values marked "derived" are computed from the others - change the inputs, not them.
"""

import math

# --- Board ---------------------------------------------------------------
SQUARE = 40.0  # playing square edge
BORDER = 15.0  # frame around the 8x8 field
BOARD_T = 6.0  # board thickness; the playing surface is at z = BOARD_T
BASE_TO_BOARD = 90.0  # joint-1 axis to the near board edge, along +Y
ARM_PLAYS = "white"  # which side the arm sits on; sets the square names (a1 = arm's left)
LABEL_FONT = "Liberation Sans"
BOARD_W = 8 * SQUARE + 2 * BORDER  # derived: outer board size (square board)

# --- Capture trays: one 2x4 tray on each side of the base ---------------------
TRAY_COLS = 2
TRAY_ROWS = 4
TRAY_INNER_X = 105.0  # joint-1 axis to the inner long edge of each tray
TRAY_FRONT_GAP = 10.0  # tray front edge to the near board edge
TRAY_T = 5.0  # tray plate thickness
TRAY_POCKET_D = 30.0  # round pocket per slot

# --- Pieces: custom low-profile printed set, steel disc under each flat top ---
PIECE_H = {"P": 26, "R": 32, "N": 36, "B": 38, "Q": 42, "K": 45}  # heights
PIECE_D = {"P": 22, "R": 26, "N": 26, "B": 26, "Q": 28, "K": 28}  # base diameters
LIFT_CLEARANCE = 10.0  # carried piece's bottom stays this far above the tallest standing piece

# --- Effector: electromagnet head on the end of the quill -------------------
MAGNET_D = 20.0  # holding electromagnet (e.g. 20x15, 12 V)
MAGNET_H = 16.0
EFFECTOR_H = 28.0  # magnet + printed collar, magnet face to top of collar
EFFECTOR_R = 14.0  # widest radius of the effector (collar / status ring)

# --- Z travel (derived from the piece set, not a free choice) ---------------
# Lowest magnet face: resting on the shortest piece (pawn).
# Highest: carrying the tallest piece over another tallest piece.
MAG_Z_MIN = BOARD_T + min(PIECE_H.values())
MAG_Z_MAX = BOARD_T + 2 * max(PIECE_H.values()) + LIFT_CLEARANCE
Z_TRAVEL = MAG_Z_MAX - MAG_Z_MIN

# --- Arm links -------------------------------------------------------------
L1 = 220.0  # link 1, shoulder axis to elbow axis
L2 = 220.0  # link 2, elbow axis to tool (quill) axis
LINK1_T = 30.0  # link 1 height; hollow beam carrying the joint-2 belt
LINK2_T = 20.0  # link 2 height
LINK1_R_SHOULDER = 46.0  # plan-view end radii (links taper toward the tip)
LINK1_R_ELBOW = 36.0
LINK2_R_ELBOW = 34.0
LINK2_R_TIP = 30.0
LINK_FILLET = 6.0  # rounding of the link top/bottom edges
JOINT_GAP = 2.0  # vertical gap between link 1 and link 2 at the elbow
UNDER_LINK2_CLEARANCE = 8.0  # effector top to link 2 underside at full lift

# --- Vertical stack (derived). Link 2 rides on top of link 1 -----------------
LINK2_Z = MAG_Z_MAX + EFFECTOR_H + UNDER_LINK2_CLEARANCE  # link 2 underside
LINK1_Z = LINK2_Z - JOINT_GAP - LINK1_T  # link 1 underside
TURNTABLE_H = 6.0  # rotating collar between base top and link 1
BASE_H = LINK1_Z - TURNTABLE_H  # base housing top

# --- Base: teardrop column, joint-1 motor in the rear lobe -------------------
BASE_R = 62.0  # column radius around joint 1
BASE_LOBE_R = 36.0  # rear lobe radius around the joint-1 motor
J1_BELT_C = 72.0  # joint-1 belt centre distance (motor sits at -Y)
BASE_FOOT = 8.0  # foot flange overhang
BASE_FOOT_H = 6.0
BASE_TAPER = 2.0  # draft angle of the housing walls
J1_BEARING = (90.0, 70.0, 10.0)  # turntable bearing OD, ID, width (61814 class)

# --- Belt reductions (GT2, 2 mm pitch) -------------------------------------
GT2_PITCH = 2.0
MOTOR_PULLEY_TEETH = 20
J1_PULLEY_TEETH = 80  # 4:1
J2_PULLEY_TEETH = 80  # 4:1, belt runs inside link 1
BELT_W = 6.0
J2_BEARING = (42.0, 30.0, 7.0)  # elbow bearing OD, ID, width (6806)


def pitch_d(teeth):
    """GT2 pulley pitch diameter."""
    return teeth * GT2_PITCH / math.pi


# --- Motors (placeholders) -----------------------------------------------------
NEMA17 = 42.3  # body square
NEMA17_L = 48.0  # joint 1 and joint 2 motors
NEMA17_PANCAKE_L = 23.0  # Z motor, with integrated T8 lead screw
NEMA17_SHAFT_D = 5.0
NEMA17_SHAFT_L = 22.0
NEMA17_HOLE_SPACING = 31.0

# --- Z tower on the tip of link 2 ------------------------------------------------
TOWER_R_FRONT = 25.0  # tower footprint: hull of a circle around the quill ...
TOWER_R_BACK = 30.0  # ... and one around the lead screw (big enough for the Z motor)
TOWER_WALL = 3.0
TOWER_PLATE = 6.0  # top and bottom plate thickness
CARRIAGE_H = 18.0
TOWER_H = Z_TRAVEL + CARRIAGE_H + 2 * TOWER_PLATE  # derived
Z_ROD_D = 8.0
Z_ROD_SPACING = 32.0  # guide rods either side of the quill
LEADSCREW_D = 8.0
LEADSCREW_X = -17.0  # lead screw behind the quill (toward the elbow)
QUILL_D = 10.0  # carbon tube carrying the effector

# --- Joint limits ----------------------------------------------------------------
THETA1_MIN = -45.0  # the rear sector (camera mast) is never used
THETA1_MAX = 225.0
THETA2_MAX = 150.0  # +/- elbow fold; near 160 the quill hits link 1 (kept with margin)
BASE_CLEARANCE = 5.0  # min gap, effector to base housing (plan view)

# Park pose: arm folded out of the camera's view of the board.
PARK = (0.0, -120.0, Z_TRAVEL)  # theta1, theta2, z: link 1 points right, link 2 folds behind

# --- Overhead camera mast (optional) ---------------------------------------------
SHOW_CAMERA = True
MAST_Y = -165.0  # behind the base, in the joint-1 dead zone
MAST_D = 20.0
CAMERA_Z = 600.0  # camera lens height above the deck

# --- Deck plate: arm, board and camera share one rigid plate ----------------------
DECK_T = 12.0
DECK_MARGIN = 20.0

# --- Colours ---------------------------------------------------------------------
WHITE = "#F2F2EE"  # printed housings
GRAPHITE = "#2E3136"  # joint caps, trims, trays
ACCENT = "#FF6A13"  # horizon orange: joint rings, carriage, status ring
STEEL = "#AEB4BC"
ALUMINIUM = "#C9CDD2"
MOTOR_BLACK = "#1E1F22"
BELT = "#151515"
BRASS = "#C9A24A"
CARBON = "#202124"
DECK = "#3A3E44"
BOARD_FRAME = "#5A3A22"
BOARD_LIGHT = "#E9D3AC"
BOARD_DARK = "#8A5A34"
PIECE_WHITE = "#F4EFE4"
PIECE_BLACK = "#26272A"
XRAY_ALPHA = 0.25  # housing opacity with --xray
