"""The storyboard vocabulary: the helpers every film's shot list is written with
(video/storyboard.py for the launch film, video/films/*.py for the others).
Plain Python (no CAD, no Blender).

Units are the CAD's: mm, degrees, world frame from cad/config.py
(+Y from the arm toward the board, +Z up). Times are seconds.

Points (camera positions, targets, focus) are given as:
    (x, y, z)                    a fixed world point
    at("c6", dz=40)              a square, pocket ("capL1") or slot centre on the board
    at("board"|"dock"|"lamp"|"spine_top"|"origin", ...)   named spots from config.py
    at("effector"|"pod"|"link1"|"link2", ...)              follows a moving part
    at("piece:b5", ...)          follows the piece that starts the film on b5
`smooth` (seconds) on a camera eases a followed point, like a camera operator.
"""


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


def tour(*poses):
    """Joint-space moves through the poses, an equal share of the shot each."""
    return {"kind": "tour", "poses": list(poses)}


def game(start, speed=((0.0, 1.0),), end=None):
    """Play the game; `start` = game time (s) at the start of this shot.

    speed: [(t, rate), ...] keys over the shot (linear between them), for a speed
    ramp: rate 0.3 is a third of real time. end: the game time the shot should reach;
    the ramp's rates are then scaled to get there. A negative start or end counts
    back from the end of the game (whose length the planner decides).
    """
    spec = {"kind": "game", "start": start, "speed": [list(k) for k in speed]}
    if end is not None:
        spec["end"] = end
    return spec


def cam(
    pos, target, lens=50.0, fstop=5.6, focus=None, ease="inout", smooth=0.0, up=None, ortho=None
):
    """Camera move over the shot. pos/target/lens/focus: one value, or (start, end).

    focus defaults to the target. fstop is a real f-number (the scene is life-size).
    ortho: an orthographic camera (an engineering drawing's view) that shows this
    many mm across the frame, one value or (start, end); lens and fstop are then unused.
    """
    spec = {
        "pos": _pair(pos),
        "target": _pair(target),
        "lens": _pair(lens),
        "fstop": fstop,
        "focus": _pair(focus if focus is not None else target),
        "ease": ease,
        "smooth": smooth,
        "up": up,
    }
    if ortho is not None:
        spec["ortho"] = _pair(ortho)
    return spec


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

    style: one of the STYLES in titles.py (each film uses its own set).
    pin: a point (as for cameras) the graphic points at; extra: style options.
    Points inside `extra` (a dimension line's ends, say) are written as at(...) or
    (x, y, z) too, and listed in `points` so the export resolves them.
    """
    return {"t0": t0, "t1": t1, "text": line, "sub": sub, "style": style, "pin": pin, **extra}


def leak(at_cut=0.0, length=0.7):
    """A warm light leak across the cut at the start of this shot."""
    return text(at_cut - length / 2, at_cut + length / 2, "", style="leak")


def shot(name, duration, camera, arm, titles=(), explode=None, **extra):
    """explode: [(t, amount 0..1), ...] keys within the shot (exploded view).
    extra: per-shot options a film's look reads (x-ray, ghosts, ...)."""
    return {
        "name": name,
        "duration": duration,
        "camera": camera,
        "arm": arm,
        "titles": list(titles),
        "explode": explode or [],
        **extra,
    }


def _pair(v):
    """(start, end) from one value or a pair. Points have 3 values, so 2 = a pair."""
    if isinstance(v, (list, tuple)) and len(v) == 2:
        return list(v)
    return [v, v]
