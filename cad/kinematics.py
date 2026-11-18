"""SCARA kinematics and target positions (plain math, no CAD).

Frames and angle conventions are described at the top of config.py.

The arm is underslung and both links are equal, so the tool can reach every
point inside a disc of radius L1 + L2 except a small core set by the fold limit.
What restricts a pose is the "spine group" behind the base (spine, rail, lead
screw, cable chain), which neither link may touch, and the plinth, which the
nose may not come down on.
"""

import math

import config as C

FILES = "abcdefgh"


# --- Targets -------------------------------------------------------------------


def square_xy(name: str) -> tuple[float, float]:
    """Centre of a board square, e.g. "e4", in world XY."""
    f = FILES.index(name[0])  # 0..7
    r = int(name[1])  # 1..8
    if C.ARM_PLAYS != "white":  # arm sits behind rank 8: board seen rotated 180 deg
        f, r = 7 - f, 9 - r
    x = (f - 3.5) * C.SQUARE
    y = C.BASE_TO_BOARD + C.BORDER + (r - 0.5) * C.SQUARE
    return x, y


def board_targets() -> dict[str, tuple[float, float]]:
    return {f + str(r): square_xy(f + str(r)) for r in range(1, 9) for f in FILES}


def fan_targets() -> dict[str, tuple[float, float]]:
    """The arm's capture pockets: "capL1".."capL8" left of the base, "capR1".."capR8" right.

    Pockets lie on arcs around joint 1, so every one is the same easy reach.
    Numbering runs along the inner arc first, starting next to the board.
    """
    targets = {}
    for side, sign in (("L", -1), ("R", 1)):
        n = 1
        for radius in C.FAN_RADII:
            step = math.degrees(C.FAN_PITCH / radius)
            for i in range(C.FAN_PER_ARC):
                a = math.radians(C.FAN_START + i * step)  # angle behind the X axis
                targets[f"cap{side}{n}"] = (sign * radius * math.cos(a), -radius * math.sin(a))
                n += 1
    return targets


def rail_targets() -> dict[str, tuple[float, float]]:
    """The human's capture slots beside the board: "railL1".."railL8", "railR1".."railR8"."""
    targets = {}
    for side, sign in (("L", -1), ("R", 1)):
        for i in range(C.RAIL_SLOTS):
            targets[f"rail{side}{i + 1}"] = (sign * C.RAIL_X, C.RAIL_Y0 + i * C.RAIL_PITCH)
    return targets


def all_targets() -> dict[str, tuple[float, float]]:
    return board_targets() | fan_targets() | rail_targets()


def target_xy(name: str) -> tuple[float, float]:
    """Board square ("e4"), capture pocket ("capL3"), rail slot ("railR2") or "dock"."""
    if name == "dock":
        return C.DOCK_XY
    others = fan_targets() | rail_targets()
    if name in others:
        return others[name]
    if len(name) != 2 or name[0] not in FILES or name[1] not in "12345678":
        raise ValueError(f"unknown square, pocket or slot: '{name}'")
    return square_xy(name)


# --- Forward / inverse kinematics -----------------------------------------------


def forward(theta1: float, theta2: float) -> tuple[tuple[float, float], tuple[float, float]]:
    """Plan-view (elbow, tool) positions for the given joint angles."""
    a1 = math.radians(theta1)
    a12 = math.radians(theta1 + theta2)
    elbow = (C.L1 * math.cos(a1), C.L1 * math.sin(a1))
    tool = (elbow[0] + C.L2 * math.cos(a12), elbow[1] + C.L2 * math.sin(a12))
    return elbow, tool


def motor_angles(theta1: float, theta2: float) -> tuple[float, float]:
    """Output angles of the two shoulder pulleys.

    The elbow belt is 1:1, so the second pulley sets link 2's *world* angle.
    """
    return theta1, theta1 + theta2


def reach_limits() -> tuple[float, float]:
    """Closest and farthest tool radius the links allow (elbow limit included)."""
    fold = math.radians(C.THETA2_MAX)
    r_min = math.sqrt(C.L1**2 + C.L2**2 + 2 * C.L1 * C.L2 * math.cos(fold))
    return r_min, C.L1 + C.L2


def ik_solutions(x: float, y: float) -> list[tuple[float, float]]:
    """Both elbow solutions (theta1, theta2) for a tool position, ignoring limits."""
    c2 = (x * x + y * y - C.L1**2 - C.L2**2) / (2 * C.L1 * C.L2)
    if abs(c2) > 1:
        return []
    solutions = []
    for sign in (1, -1):
        t2 = sign * math.acos(c2)
        t1 = math.atan2(y, x) - math.atan2(C.L2 * math.sin(t2), C.L1 + C.L2 * math.cos(t2))
        solutions.append((_wrap_theta1(math.degrees(t1)), math.degrees(t2)))
    return solutions


def keepout() -> tuple[float, float, float, float]:
    """Plan-view box (x0, y0, x1, y1) around the spine, rail, lead screw and cable chain."""
    x0 = -C.SPINE_W / 2 - 2
    x1 = C.Z_SCREW_X + 12
    y0 = C.SPINE_FRONT_Y - C.SPINE_D - C.CHAIN_T - 2  # the chain runs up the spine's back
    return x0, y0, x1, C.SPINE_FRONT_Y + C.RAIL_H  # the rail blocks ride above the links


def plinth_box() -> tuple[float, float, float, float]:
    return -C.PLINTH_HALF_W, C.PLINTH_BACK_Y, C.PLINTH_HALF_W, C.PLINTH_FRONT_Y


def problems(theta1: float, theta2: float, low: bool = True) -> list[str]:
    """Reasons a pose is not allowed (empty list = pose is fine).

    `low` = the nose is down near the deck, so it must also stay off the plinth.
    """
    issues = []
    if not C.THETA1_MIN <= theta1 <= C.THETA1_MAX:
        issues.append(f"theta1 {theta1:.0f} outside [{C.THETA1_MIN:.0f}, {C.THETA1_MAX:.0f}]")
    if abs(theta2) > C.THETA2_MAX:
        issues.append(f"elbow fold {abs(theta2):.0f} > {C.THETA2_MAX:.0f}")
    elbow, tool = forward(theta1, theta2)
    gap1, gap2 = _link_gaps(elbow, tool)
    if gap1 < C.KEEPOUT_CLEARANCE:
        issues.append("link 1 hits the spine")
    if gap2 < C.KEEPOUT_CLEARANCE:
        issues.append("link 2 hits the spine")
    if low and _point_box_gap(tool, plinth_box()) < C.NOSE_R + C.KEEPOUT_CLEARANCE:
        issues.append("nose over the plinth")
    return issues


def spine_gap(theta1: float, theta2: float) -> float:
    """Smallest plan-view gap between either link's outline and the spine group."""
    return min(_link_gaps(*forward(theta1, theta2)))


def ik(x: float, y: float) -> tuple[tuple[float, float] | None, str]:
    """Best allowed (theta1, theta2) for a tool position, or (None, reason).

    Of the allowed solutions, keep the one whose elbow sits furthest toward the
    board (+Y): the arm then works in front of itself, clear of the spine.
    """
    solutions = ik_solutions(x, y)
    if not solutions:
        r = math.hypot(x, y)
        return None, f"out of reach (r={r:.0f}, max {C.L1 + C.L2:.0f})"
    allowed = [s for s in solutions if not problems(*s)]
    if not allowed:
        return None, "; ".join(problems(*solutions[0]))
    best = max(allowed, key=lambda s: forward(*s)[0][1])
    return best, "ok"


# --- Helpers ------------------------------------------------------------------------


def _wrap_theta1(t1: float) -> float:
    """Put theta1 in the window starting at THETA1_MIN."""
    while t1 < C.THETA1_MIN:
        t1 += 360
    while t1 >= C.THETA1_MIN + 360:
        t1 -= 360
    return t1


def _point_box_gap(p, box) -> float:
    """Distance from point p to an axis-aligned box (0 if inside)."""
    x0, y0, x1, y1 = box
    dx = max(x0 - p[0], 0.0, p[0] - x1)
    dy = max(y0 - p[1], 0.0, p[1] - y1)
    return math.hypot(dx, dy)


def _link_gaps(elbow, tool) -> tuple[float, float]:
    """Gap from each link's tapered outline to the spine group (negative = overlap)."""
    box = keepout()
    gap1 = _taper_box_gap((0, 0), elbow, C.LINK1_R_SHOULDER, C.LINK1_R_ELBOW, box)
    gap2 = _taper_box_gap(elbow, tool, C.LINK2_R_ELBOW, C.LINK2_R_TIP, box)
    return gap1, gap2


def _taper_box_gap(a, b, ra, rb, box, steps: int = 80) -> float:
    """Gap between a tapered link (radius ra at a, rb at b) and a box. Sampled along the link."""
    gaps = []
    for i in range(steps + 1):
        t = i / steps
        p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        gaps.append(_point_box_gap(p, box) - (ra + (rb - ra) * t))
    return min(gaps)
