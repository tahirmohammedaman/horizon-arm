"""Engineering budget: does the design hold together on paper?

Estimates masses from the CAD, then works out inertia, torque and speed
margins, tip resolution, belt mesh, stiffness, droop, the Z drive, the magnet
margin, the camera's view, and a list of fit checks.

    uv run cad/budget.py

These are first-order numbers for a concept. Assumptions are listed at the top
of this file; anything marked CHECK is outside its target. Exits with status 1
if a fit check fails.
"""

import math

import config as C
import effector
import link1
import link2
import pieces
import shoulder
import spine
from kinematics import all_targets, fan_targets, rail_targets

# --- Assumptions -------------------------------------------------------------------
DENSITY = 1.27e-3  # g/mm3, PETG
SOLID_FRACTION = 0.45  # mass of a body modelled solid, printed with walls + sparse infill
SHELLS = ("shell", "pan", "beam", "plinth")  # bodies already modelled hollow: count in full
E_PRINT = 2000.0  # N/mm2, bending modulus of printed PETG
BELT_EA = 15000.0  # N, tensile stiffness of a 6 mm GT2 belt (force per unit strain)
TORQUE_AT_SPEED = 0.5  # share of holding torque usable while moving
ACCEL_SHARE = 0.5  # share of that torque spent on acceleration
ROTOR_INERTIA = 5.4e-6  # kg.m2, 40 mm NEMA 17
SCREW_EFFICIENCY = 0.4  # T8 steel screw in a brass nut
Z_RPM = 500.0
MAGNET_FORCE = 25.0  # N, rated on thick steel covering the whole face
MAGNET_DERATE = 0.2  # thin 18 mm cap on a 20 mm magnet
G = 9.81

HARDWARE_G = {  # bought parts, grams each
    "nema17": 280,
    "magnet": 28,
    "608": 12,
    "6806": 26,
    "pulley80": 55,
    "pulley60": 32,
    "pulley16": 7,
    "belt_per_m": 9,
    "rail_block": 54,
    "lead_nut": 20,
    "quill": 6,
    "axle": 28,
    "inner_shaft": 38,
    "steel_cap": 3,
}

failures = []


def printed_mass(bodies) -> float:
    """Mass in grams of a list of printed bodies."""
    total = 0.0
    for body in bodies:
        fraction = 1.0 if any(word in body.label for word in SHELLS) else SOLID_FRACTION
        total += body.volume * DENSITY * fraction
    return total


def line(text: str, value: str, ok: bool | None = None):
    flag = "" if ok is None else ("  ok" if ok else "  CHECK")
    print(f"  {text:46s} {value}{flag}")


def fit(text: str, margin: float, need: float = 0.0):
    ok = margin >= need
    if not ok:
        failures.append(text)
    print(f"  {text:46s} {margin:7.1f} mm  {'ok' if ok else 'FAIL'}")


def box_inertia(b: float, h: float, w: float) -> float:
    """Second moment of area of a hollow box section about its horizontal axis, mm4."""
    return (b * h**3 - (b - 2 * w) * (h - 2 * w) ** 3) / 12


def main():
    h = HARDWARE_G
    ratio = C.JOINT_PULLEY_TEETH / C.MOTOR_PULLEY_TEETH
    l1, l2 = C.L1 / 1000, C.L2 / 1000

    # --- Masses ---------------------------------------------------------------------
    piece_g = max(printed_mass([pieces.body(k)]) for k in C.PIECE_H) + h["steel_cap"]
    m_l1 = printed_mass(link1.printed()) + h["pulley60"] + h["axle"] + 0.52 * h["belt_per_m"]
    m_l1_beam = printed_mass(link1.printed()[:3]) + 0.52 * h["belt_per_m"]
    m_l2_beam = printed_mass(link2.printed()) + 2 * h["608"]
    m_tip = printed_mass(effector.printed()) + h["magnet"] + h["quill"] + 6 + piece_g
    m_arm = m_l1 + m_l2_beam + m_tip
    m_pod = (
        printed_mass(shoulder.printed())
        + 2 * h["nema17"]
        + 2 * h["pulley16"]
        + h["pulley80"]
        + 2 * h["6806"]
        + 2 * h["rail_block"]
        + h["lead_nut"]
        + h["inner_shaft"]
    )
    m_z = m_pod + m_arm
    print("Masses (estimated from the CAD)")
    line("heaviest piece, with steel cap", f"{piece_g:6.0f} g")
    line("tip: nose, magnet, quill, piece", f"{m_tip:6.0f} g")
    line("link 2 without the tip", f"{m_l2_beam:6.0f} g")
    line("link 1 with hub, pulley, belt, axle", f"{m_l1:6.0f} g")
    line("whole arm (what the joints swing)", f"{m_arm:6.0f} g")
    line("pod with both motors", f"{m_pod:6.0f} g")
    line("everything the Z screw lifts", f"{m_z:6.0f} g")
    print()

    # --- Joints: inertia, torque, speed -----------------------------------------------
    # The elbow belt is 1:1, so motor 2 sets link 2's world angle. When only joint 1
    # turns, link 2 translates without rotating: motor 1 feels link 2 as a point mass
    # at the elbow, not as a long lever.
    kg = 1e-3
    i_l1 = kg * (m_l1_beam * l1**2 / 3 + (h["axle"] + 20) * l1**2)
    i1 = i_l1 + kg * (m_l2_beam + m_tip) * l1**2
    i2 = kg * (m_l2_beam * l2**2 / 3 + m_tip * l2**2)
    i_stretch = i_l1 + kg * (m_l2_beam * (l1**2 + l1 * l2 + l2**2 / 3) + m_tip * (l1 + l2) ** 2)
    torque = C.MOTOR_TORQUE * TORQUE_AT_SPEED * ACCEL_SHARE * ratio
    print(f"Joints ({C.MOTOR_PULLEY_TEETH}:{C.JOINT_PULLEY_TEETH} belts, {ratio:.0f}:1)")
    for name, inertia in (("joint 1 (link 2 held parallel)", i1), ("joint 2", i2)):
        total = inertia + ROTOR_INERTIA * ratio**2
        accel = torque / total
        t90 = 2 * math.sqrt(math.radians(90) / accel)
        line(
            name,
            f"{inertia * 1e4:6.1f} kg.cm2   {accel:5.0f} rad/s2   90 deg in {t90:.2f} s",
            t90 < 0.8,
        )
    line("for comparison: arm swung rigid, stretched", f"{i_stretch * 1e4:6.1f} kg.cm2")
    step = 360 / (C.MOTOR_STEPS * C.MICROSTEPS * ratio)
    full_step_mm = math.radians(360 / (C.MOTOR_STEPS * ratio)) * (C.L1 + C.L2)
    line("microstep at the joint", f"{step:.4f} deg")
    line(
        "tip motion per microstep, arm stretched",
        f"{math.radians(step) * (C.L1 + C.L2):6.2f} mm",
        math.radians(step) * (C.L1 + C.L2) < 0.25,
    )
    line("tip motion per full step, arm stretched", f"{full_step_mm:6.2f} mm")
    print()

    # --- Belts ---------------------------------------------------------------------
    big, small = C.pitch_d(C.JOINT_PULLEY_TEETH), C.pitch_d(C.MOTOR_PULLEY_TEETH)
    wrap = math.pi - 2 * math.asin((big - small) / (2 * C.DRIVE_C))
    mesh = C.MOTOR_PULLEY_TEETH * wrap / (2 * math.pi)
    elbow_c = C.belt_centre(C.ELBOW_BELT_TEETH, C.ELBOW_PULLEY_TEETH, C.ELBOW_PULLEY_TEETH)
    print("Belts")
    line(f"drive belt {C.DRIVE_BELT_TEETH}T: centre distance", f"{C.DRIVE_C:6.1f} mm")
    line("teeth in mesh on the motor pulley", f"{mesh:6.1f}", mesh >= 6)
    line(
        f"elbow belt {C.ELBOW_BELT_TEETH}T: centre distance vs L1",
        f"{elbow_c:6.1f} mm vs {C.L1:.0f}",
        abs(elbow_c - C.L1) < 1.0,
    )
    r_elbow = C.pitch_d(C.ELBOW_PULLEY_TEETH) / 2000
    k2 = 2 * BELT_EA / l1 * r_elbow**2
    k1 = 2 * BELT_EA / (C.DRIVE_C / 1000) * (big / 2000) ** 2
    f2 = math.sqrt(k2 / i2) / (2 * math.pi)
    f1 = math.sqrt(k1 / i_stretch) / (2 * math.pi)
    line("elbow belt as a spring: link 2 resonance", f"{f2:6.0f} Hz", f2 > 15)
    line("drive belt as a spring: whole-arm resonance", f"{f1:6.0f} Hz", f1 > 15)
    print()

    # --- Droop under gravity (printed box beams, joints taken as rigid) -----------------
    ei1 = E_PRINT * box_inertia(C.LINK1_R_SHOULDER + C.LINK1_R_ELBOW, C.LINK1_T, C.LINK_WALL)
    ei2 = E_PRINT * box_inertia(C.LINK2_R_ELBOW + C.LINK2_R_TIP, C.LINK2_T, C.LINK_WALL)
    w_tip, w_b2, w_b1 = (m * kg * G for m in (m_tip, m_l2_beam, m_l1_beam))
    d2 = w_tip * C.L2**3 / (3 * ei2) + w_b2 * C.L2**3 / (8 * ei2)
    force, moment = w_tip + w_b2, w_tip * C.L2 + w_b2 * C.L2 / 2
    d1 = force * C.L1**3 / (3 * ei1) + moment * C.L1**2 / (2 * ei1) + w_b1 * C.L1**3 / (8 * ei1)
    slope = force * C.L1**2 / (2 * ei1) + moment * C.L1 / ei1
    droop = d1 + slope * C.L2 + d2
    piece_only = (piece_g * kg * G) * (C.L1 + C.L2) ** 3 / (3 * min(ei1, ei2))
    print("Droop at the nose, arm stretched")
    line("from the arm's own weight (constant)", f"{droop:6.2f} mm", droop < 1.5)
    line("extra when it picks up a piece", f"{piece_only:6.2f} mm", piece_only < 0.3)
    line("the nose's float absorbs", f"{C.NOSE_FLOAT:6.1f} mm")
    print()

    # --- Z drive ------------------------------------------------------------------------
    lift_torque = m_z * kg * G * (C.LEADSCREW_LEAD / 1000) / (2 * math.pi * SCREW_EFFICIENCY)
    speed = Z_RPM / 60 * C.LEADSCREW_LEAD
    hop = C.PIECE_H["K"] + C.LIFT_CLEARANCE  # typical lift: a piece's height plus clearance
    print("Z drive (T8 lead screw)")
    line("torque to lift", f"{lift_torque:6.3f} N.m of {C.MOTOR_TORQUE:.2f}", lift_torque < 0.2)
    line(f"speed at {Z_RPM:.0f} rpm", f"{speed:6.0f} mm/s")
    line(f"a {hop:.0f} mm lift takes about", f"{hop / speed + 0.2:6.1f} s")
    line(f"full travel ({C.Z_TRAVEL:.0f} mm) takes about", f"{C.Z_TRAVEL / speed + 0.2:6.1f} s")
    print()

    # --- Magnet --------------------------------------------------------------------------
    hold = MAGNET_FORCE * MAGNET_DERATE
    margin = hold / (piece_g * kg * G)
    print("Magnet")
    line("assumed hold on the 18 mm cap", f"{hold:6.1f} N")
    line("heaviest piece weighs", f"{piece_g * kg * G:6.2f} N")
    line("margin (survives this many g)", f"{margin:6.0f} x", margin > 10)
    print()

    # --- Camera ---------------------------------------------------------------------------
    pts = list((fan_targets() | rail_targets()).values())
    pad = C.TRAY_POCKET_D / 2 + 5
    y_lo = min(y for _, y in pts) - pad
    y_hi = C.BASE_TO_BOARD + C.BOARD_W + C.BAR_GAP + C.BAR_D
    x_hi = max(abs(x) for x, _ in pts) + pad
    height = C.CAMERA_Z - C.BOARD_T
    half_y = max(C.CAMERA_Y - y_lo, y_hi - C.CAMERA_Y)
    need = (
        2 * math.degrees(math.atan(half_y / height)),
        2 * math.degrees(math.atan(x_hi / height)),
    )
    seen_y = 2 * height * math.tan(math.radians(C.CAMERA_FOV[0] / 2))
    px_mm = C.CAMERA_PX[0] / seen_y
    # Worst case for hiding: a king at the far corner, with a pawn right behind it.
    far = math.hypot(4 * C.SQUARE, C.BASE_TO_BOARD + C.BOARD_W - C.BORDER - C.CAMERA_Y)
    king, pawn = C.PIECE_H["K"], C.PIECE_H["P"]
    shift = king * far / (height - king)  # where the king's top appears, on the board plane
    collar_r, collar_z = 14.5, king - C.CROWN_H  # the king's widest part, and its height
    shadow = collar_r + (collar_z - pawn) * far / (height - collar_z)  # at pawn-top height
    crown_seen = C.SQUARE - C.CROWN_D / 2 - shadow
    print("Camera")
    line(
        "field of view needed / lens",
        f"{need[0]:.0f} x {need[1]:.0f} deg / {C.CAMERA_FOV[0]:.0f} x {C.CAMERA_FOV[1]:.0f}",
        need[0] <= C.CAMERA_FOV[0] and need[1] <= C.CAMERA_FOV[1],
    )
    line("resolution on the board", f"{px_mm:6.1f} px/mm  ({px_mm * C.SQUARE:.0f} px per square)")
    line("a king's top appears shifted, far corner", f"{shift:6.1f} mm (known height corrects it)")
    line("pawn crown behind that king stays in view by", f"{crown_seen:6.1f} mm", crown_seen > 3)
    print()

    # --- Fit checks --------------------------------------------------------------------------
    print("Fit checks (margin, must not be negative)")
    pod_lo = C.MAG_Z_MIN + C.POD_UP
    pod_hi = pod_lo + C.Z_TRAVEL
    block_half = C.RAIL_BLOCK[1] / 2
    fit(
        "lowest rail block stays on the rail", pod_lo + shoulder.BLOCK_Z[0] - block_half - C.RAIL_Z0
    )
    fit(
        "highest rail block stays on the rail",
        C.RAIL_Z0 + C.RAIL_L - (pod_hi + shoulder.BLOCK_Z[1] + block_half),
    )
    nut_z = shoulder.EAR_Z + shoulder.EAR_T
    fit("lead nut clears the coupler at the bottom", pod_lo + shoulder.EAR_Z - 12 - spine.SCREW_Z0)
    fit("lead nut stays on the screw at the top", spine.SCREW_TOP - 12 - (pod_hi + nut_z))
    fit("pod stays below the boom bracket", C.SPINE_H - 30 - (pod_hi + C.POD_H))
    motor_corner = math.hypot(C.MOTOR_X - C.NEMA17 / 2, C.MOTOR_Y - C.NEMA17 / 2)
    fit("motor 1 body clears the joint-2 pulley", motor_corner - big / 2 - 1.5, 1.0)
    fit("motors clear each other", 2 * C.MOTOR_X - C.NEMA17, 2.0)
    fit("plinth stays under link 2", C.MAG_Z_MIN + C.LINK2_UP - C.PLINTH_H, 5.0)
    fit("link 2 clears kings with the nose on the board", C.DROP - C.PIECE_H["K"], 5.0)
    collar = 14.5  # widest collar radius (queen, king)
    fit("nose clears the neighbouring piece", C.SQUARE - collar - C.NOSE_R, 5.0)
    fit("piece base fits its square", C.SQUARE - max(C.PIECE_D.values()), 8.0)
    slot = min(
        math.dist(a, b) for i, a in enumerate(pts) for b in pts[i + 1 :] if math.dist(a, b) > 0
    )
    fit("storage pockets do not overlap", slot - C.TRAY_POCKET_D, 1.0)
    reach = C.L1 + C.L2 - max(math.hypot(*p) for p in all_targets().values())
    fit("farthest target inside the reach", reach, 10.0)

    if failures:
        raise SystemExit("FAILED: " + "; ".join(failures))


if __name__ == "__main__":
    main()
