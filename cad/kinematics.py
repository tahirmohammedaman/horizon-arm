"""SCARA kinematics and target positions (plain math, no CAD).

Frames and angle conventions are described at the top of config.py.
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


def tray_targets() -> dict[str, tuple[float, float]]:
    """Capture slots: "capL1".."capL8" left of the base, "capR1".."capR8" right."""
    targets = {}
    front = C.BASE_TO_BOARD - C.TRAY_FRONT_GAP  # tray edge nearest the board
    for side, sign in (("L", -1), ("R", 1)):
        n = 1
        for row in range(C.TRAY_ROWS):
            for col in range(C.TRAY_COLS):
                x = sign * (C.TRAY_INNER_X + (col + 0.5) * C.SQUARE)
                y = front - (row + 0.5) * C.SQUARE
                targets[f"cap{side}{n}"] = (x, y)
                n += 1
    return targets


# --- Forward / inverse kinematics -----------------------------------------------


def forward(theta1: float, theta2: float) -> tuple[tuple[float, float], tuple[float, float]]:
    """Plan-view (elbow, tool) positions for the given joint angles."""
    a1 = math.radians(theta1)
    a12 = math.radians(theta1 + theta2)
    elbow = (C.L1 * math.cos(a1), C.L1 * math.sin(a1))
    tool = (elbow[0] + C.L2 * math.cos(a12), elbow[1] + C.L2 * math.sin(a12))
    return elbow, tool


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


def problems(theta1: float, theta2: float) -> list[str]:
    """Reasons a pose is not allowed (empty list = pose is fine)."""
    issues = []
    if not C.THETA1_MIN <= theta1 <= C.THETA1_MAX:
        issues.append(f"theta1 {theta1:.0f} outside [{C.THETA1_MIN:.0f}, {C.THETA1_MAX:.0f}]")
    if abs(theta2) > C.THETA2_MAX:
        issues.append(f"elbow fold {abs(theta2):.0f} > {C.THETA2_MAX:.0f}")
    elbow, tool = forward(theta1, theta2)
    if _base_gap(tool) < C.EFFECTOR_R + C.BASE_CLEARANCE:
        issues.append("effector hits base")
    if C.SHOW_CAMERA:
        mast = (0.0, C.MAST_Y)
        if _segment_gap(mast, (0, 0), elbow) < C.MAST_D / 2 + C.LINK1_R_SHOULDER:
            issues.append("link 1 hits camera mast")
        if _segment_gap(mast, elbow, tool) < C.MAST_D / 2 + C.TOWER_R_BACK + 5:
            issues.append("link 2 hits camera mast")
    return issues


def ik(x: float, y: float) -> tuple[tuple[float, float] | None, str]:
    """Best allowed (theta1, theta2) for a tool position, or (None, reason).

    Of the allowed solutions, keep the one whose elbow sits furthest toward the
    board (+Y): it stays clear of the base and the camera mast.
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


def _base_gap(p: tuple[float, float]) -> float:
    """Plan-view distance from p to the teardrop base outline (negative = inside).

    The outline is the hull of the column circle and the rear-lobe circle,
    approximated by circles interpolated between the two.
    """
    gaps = []
    for i in range(41):
        t = i / 40
        cy = -t * C.J1_BELT_C
        r = C.BASE_R + t * (C.BASE_LOBE_R - C.BASE_R) + C.BASE_FOOT
        gaps.append(math.hypot(p[0], p[1] - cy) - r)
    return min(gaps)


def _segment_gap(p, a, b) -> float:
    """Distance from point p to segment a-b."""
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)
