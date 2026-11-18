"""Title styles of the films after the launch film (video/films/*.py).

The technical film ("derived") draws like an engineering drawing on paper: ink type,
dimension lines pinned to real 3D points, the reach map, the camera's view, the
budget readout and a title block. The reset film ("reset") stays quiet: a card, a
tally of pieces home, and the trace of every move the nose makes.

Same conventions as titles.py (whose helpers these use): each style draws one graphic
onto `out` at t seconds into its dur seconds, at film frame f. Sizes are pixels of a
final frame, scaled by ctx.s (1 at full size, either way up). Every number drawn is
from scene.json: the facts export_scene.py computed, the budget report, the targets.
"""

import math
import re

import numpy as np

from titles import (
    ORANGE,
    aa,
    cameras,
    decode,
    dot,
    exit_,
    font,
    polyline,
    ramp,
    rect,
    ring,
    smooth,
    text,
    width,
    words_rise,
)

# The default colours; a film's palette (PALETTES in its storyboard, in scene.json as
# "colors") replaces them: accent, ink (type and lines), soft (second lines), plate.
INK = (34, 40, 50)
INK_SOFT = (96, 104, 116)
PAPER = (238, 240, 242)
RED = (210, 48, 30)
DEFAULTS = {"ORANGE": ORANGE, "INK": INK, "INK_SOFT": INK_SOFT, "PAPER": PAPER}
KEYS = {"accent": "ORANGE", "ink": "INK", "soft": "INK_SOFT", "plate": "PAPER"}


def rgb(h):
    return tuple(int(h[i : i + 2], 16) for i in (1, 3, 5))


def themed(style):
    """Run a style in the film's colours (the module's colour names are set from the
    palette before each frame; the styles read them as globals)."""

    def run(out, g, t, dur, f, ctx):
        colors = ctx.scene.get("colors", {})
        for key, name in KEYS.items():
            globals()[name] = rgb(colors[key]) if key in colors else DEFAULTS[name]
        style(out, g, t, dur, f, ctx)

    return run


def counted(label, p):
    """The first number in a label counting up from zero (p 0..1), keeping its decimals."""
    m = re.search(r"\d+(\.\d+)?", label)
    if not m or p >= 1:
        return label
    decimals = len(m.group(1)) - 1 if m.group(1) else 0
    shown = f"{float(m.group()) * p:.{decimals}f}"
    return label[: m.start()] + shown + label[m.end() :]


def numbers_orange(line):
    """Word index -> accent colour for the words that carry a number."""
    return {i: ORANGE for i, word in enumerate(line.split(" ")) if re.search(r"\d", word)}


def paper_box(out, x0, y0, x1, y1, alpha):
    rect(out, x0, y0, x1, y1, PAPER, 0.9 * alpha)


def arrow(out, tip, back, size, color, alpha):
    """A filled arrowhead at `tip`, pointing away from `back`."""
    d = np.asarray(tip, float) - np.asarray(back, float)
    n = np.linalg.norm(d)
    if n < 1e-6 or alpha <= 0:
        return
    d /= n
    side = np.array([-d[1], d[0]])
    base = np.asarray(tip) - d * size
    pts = [tuple(tip), tuple(base + side * size * 0.32), tuple(base - side * size * 0.32)]

    def draw(dr, f, ss):
        dr.polygon([f(*p) for p in pts], fill=(*color, 255))

    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    aa(out, (min(xs), min(ys), max(xs), max(ys)), draw, alpha)


# --- The technical film -----------------------------------------------------------------


def letters(out, x, y, line, family, px, weight, color, t, start, s, **kw):
    """Letters that rise out of a soft blur one after another, then settle; on the way
    out they drift up and fade in the same order. Returns the line's width."""
    track = kw.get("tracking", 0.0)
    stagger, length = kw.get("stagger", 0.022), kw.get("length", 0.75)
    leave = kw.get("leave", 0.0)
    anchor = kw.get("anchor", "l")
    full = width(line, family, round(px), weight, track)
    x -= {"l": 0, "m": full / 2, "r": full}[anchor]
    f = font(family, round(px), weight)
    colors = kw.get("colors", {})
    n = max(1, len(line))
    for i, c in enumerate(line):
        p = ramp(t, start + i * stagger, length)
        q = smooth(leave * 1.8 - (1 - i / n) * 0.8)
        a = p * (1 - q)
        if c != " " and a > 0.004:
            dy = (1 - p) * px * 0.42 - q * px * 0.3
            blur = (1 - p) * px * 0.12 + q * px * 0.08
            text(out, x, y + dy, c, family, px, weight, colors.get(i, color), a, blur=blur)
        x += f.getlength(c) + track
    return full


def style_spec(out, g, t, dur, f, ctx):
    """A section headline, ink on paper: a tag ("03", "THE ELBOW BELT") on an orange
    rule, the claim in Geist (numbers in orange, counting up), and a line or two of how.
    serif=True sets the claim in Instrument Serif Italic, letter by letter (the hook)."""
    s, h = ctx.s, ctx.size[1]
    e = exit_(t, dur, 0.55)
    x = 96 * s
    y = 172 * s if g.get("at", "top") == "top" else h - 200 * s
    if g.get("tag"):
        number, label = g["tag"]
        a = ramp(t, 0, 0.35) * (1 - e)
        rule = 46 * s * ramp(t, 0.0, 0.7, smooth) * (1 - e)
        rect(out, x, y - 98 * s, x + rule, y - 95 * s, ORANGE, a)
        tw = text(out, x + 58 * s, y - 88 * s, number, "gmono", 19 * s, 600, ORANGE, a)
        shown = decode(label, ramp(t, 0.12, 0.7, smooth), f + sum(map(ord, label)))
        text(
            out,
            x + 70 * s + tw,
            y - 88 * s,
            shown,
            "gmono",
            19 * s,
            500,
            INK,
            0.85 * a,
            tracking=5 * s,
        )
    line = g["text"]
    subs = g["sub"].splitlines() if g["sub"] else []
    plate = ramp(t, 0.0, 0.5, smooth) * (1 - e)
    if g.get("serif"):
        wide = max(width(x_, "iserif-i", round(76 * s), 400) for x_ in [line, *subs])
        paper_box(
            out,
            x - 28 * s,
            y - 80 * s,
            x + wide + 28 * s,
            y + (36 + 80 * len(subs)) * s,
            plate * 0.8,
        )
    else:
        wide = max(
            [width(line, "geist", round(54 * s), 600)]
            + [width(x_, "geist", round(26 * s), 420) for x_ in subs]
        )
        paper_box(
            out,
            x - 28 * s,
            y - 124 * s,
            x + wide + 28 * s,
            y + (36 + 36 * len(subs)) * s,
            plate * 0.8,
        )
    if g.get("serif"):
        letters(
            out, x, y + 6 * s, line, "iserif-i", 76 * s, 400, INK, t, 0.15, s,
            leave=e, colors={i: ORANGE for i, c in enumerate(line) if c.isdigit()},
        )  # fmt: skip
        sub_y, sub_px, sub_family = y + 82 * s, 76 * s, "iserif-i"
        for i, sub in enumerate(subs):
            letters(
                out,
                x,
                sub_y + i * 80 * s,
                sub,
                sub_family,
                sub_px,
                400,
                INK_SOFT,
                t,
                0.75,
                s,
                leave=e,
            )
        return
    words_rise(
        out, x, y, line, "geist", 54 * s, 600, INK, t, 0.18, 0.055, s,
        leave=e, colors=numbers_orange(line), length=0.9,
    )  # fmt: skip
    for i, sub in enumerate(subs):
        words_rise(
            out, x + 2 * s, y + (50 + 36 * i) * s, sub, "geist", 26 * s, 420, INK_SOFT, t,
            0.48 + 0.12 * i, 0.025, s, rise=0.8, leave=e,
        )  # fmt: skip


def style_dim(out, g, t, dur, f, ctx):
    """A dimension line between two 3D points a and b (which may ride on moving parts),
    drawn `offset` mm away from them with extension lines, arrowheads, and the number in
    a gap in the middle; `sub` goes under it (the formula, say)."""
    s = ctx.s
    e = exit_(t, dur, 0.45)
    a3, b3 = ctx.world(g["a"], f), ctx.world(g["b"], f)
    off = np.asarray(g.get("offset", (0, 0, 0)), float) * cameras.M
    pts, depth = ctx.screen(np.stack([a3, b3, a3 + off, b3 + off]), f)
    if (depth <= 0).any():
        return
    A, B, A2, B2 = pts
    color = ORANGE if g.get("accent") else INK
    ext = ramp(t, 0.0, 0.45, smooth) * (1 - e)
    if np.linalg.norm(off) > 0 and ext > 0:
        for P, Q in ((A, A2), (B, B2)):
            d = Q - P
            n = np.linalg.norm(d)
            if n > 2:
                end = P + d * ext + d / n * 10 * s * ext
                polyline(out, [P + d / n * 5 * s, end], 1.2 * s, INK_SOFT, 0.9)
    grow = ramp(t, 0.25, 0.8, smooth)
    mid = (A2 + B2) / 2
    P0, P1 = mid + (A2 - mid) * grow, mid + (B2 - mid) * grow
    if grow > 0.02:
        polyline(out, [P0, P1], 1.8 * s, color, 1 - e)
        if np.linalg.norm(P1 - P0) > 30 * s:
            arrow(out, P0, mid, 15 * s, color, 1 - e)
            arrow(out, P1, mid, 15 * s, color, 1 - e)
    p = ramp(t, 0.5, 0.5) * (1 - e)
    if p <= 0:
        return
    cx, cy = mid + np.asarray(g.get("label_at", (0, 0)), float) * s
    shown = counted(g["text"], ramp(t, 0.5, 0.9, smooth))
    tw = width(g["text"], "gmono", round(25 * s), 650)
    paper_box(out, cx - tw / 2 - 9 * s, cy - 19 * s, cx + tw / 2 + 9 * s, cy + 13 * s, p)
    text(out, cx, cy + 6 * s, shown, "gmono", 25 * s, 650, ORANGE, p, anchor="m")
    if g["sub"]:
        q = ramp(t, 0.9, 0.5) * (1 - e)
        sw = width(g["sub"], "gmono", round(17 * s), 500)
        paper_box(out, cx - sw / 2 - 7 * s, cy + 17 * s, cx + sw / 2 + 7 * s, cy + 41 * s, q)
        text(out, cx, cy + 35 * s, g["sub"], "gmono", 17 * s, 500, INK, q, anchor="m")


def circle(ctx, f, r_mm, z_mm=0.0, n=128):
    pts = [
        (r_mm * math.cos(a), r_mm * math.sin(a), z_mm)
        for a in np.linspace(0, 2 * math.pi, n, endpoint=False)
    ]
    xy, _ = ctx.screen(np.asarray(pts) * cameras.M, f)
    return [tuple(p) for p in xy]


def style_reachmap(out, g, t, dur, f, ctx):
    """Plan view: the ring the nose can reach (from the elbow folded to the arm
    stretched), then every target lighting up, nearest first."""
    s = ctx.s
    e = exit_(t, dur, 0.5)
    facts = ctx.scene["facts"]
    near, full = float(facts["reach_near"]), float(facts["reach_full"])
    grow = ramp(t, 0.0, 1.1, smooth)
    if grow > 0:
        outer = circle(ctx, f, near + (full - near) * grow)
        inner = circle(ctx, f, near)
        xs = [p[0] for p in outer]
        ys = [p[1] for p in outer]

        def draw(d, fm, ss):
            d.polygon([fm(*p) for p in outer], fill=(*ORANGE, 16))
            d.polygon([fm(*p) for p in inner], fill=(0, 0, 0, 0))

        aa(out, (min(xs), min(ys), max(xs), max(ys)), draw, 1 - e)
        polyline(out, outer, 2.0 * s, ORANGE, 0.9 * (1 - e), closed=True)
        polyline(out, inner, 1.4 * s, ORANGE, 0.7 * (1 - e), closed=True)
    targets = sorted(ctx.scene["targets"].items(), key=lambda kv: math.hypot(*kv[1][:2]))
    for i, (name, xyz) in enumerate(targets):
        p = ramp(t, 1.0 + 1.6 * i / len(targets), 0.35)
        if p <= 0:
            continue
        ((px, py),) = ctx.screen(np.asarray([xyz]) * cameras.M, f)[0]
        storage = not name[0].islower() or name.startswith(("cap", "rail"))
        dot(out, px, py, 4.2 * s, ORANGE if storage else INK, p * (1 - e))
        if p < 1:
            ring(out, px, py, (5 + 14 * p) * s, 1.2 * s, ORANGE, (1 - p) * (1 - e))


def style_frustum(out, g, t, dur, f, ctx):
    """The overhead camera's view: rays from the lens to the corners of what it sees on
    the deck (the lens's field), and dashed inside it, the field the scene needs."""
    s = ctx.s
    e = exit_(t, dur, 0.5)
    lamp = np.asarray(ctx.scene["anchors"]["lamp"], float)
    fov_y, fov_x = ctx.scene["camera_fov"]  # long side along Y
    need_y, need_x = (float(v) for v in ctx.scene["facts"]["fov_need"].split(" x "))

    def field(ay, ax):
        hx, hy = lamp[2] * math.tan(math.radians(ax / 2)), lamp[2] * math.tan(math.radians(ay / 2))
        pts = [
            (lamp[0] + sx * hx, lamp[1] + sy * hy, 0.0)
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        xy, depth = ctx.screen(np.asarray(pts) * cameras.M, f)
        return [tuple(p) for p in xy], depth

    lens, _ = ctx.screen(lamp[None] * cameras.M, f)
    lx, ly = lens[0]
    corners, depth = field(fov_y, fov_x)
    if (depth <= 0).any():
        return
    down = ramp(t, 0.0, 1.0, smooth)
    for cx, cy in corners:
        polyline(
            out,
            [(lx, ly), (lx + (cx - lx) * down, ly + (cy - ly) * down)],
            1.6 * s,
            ORANGE,
            0.85 * (1 - e),
        )
    p = ramp(t, 0.9, 0.6) * (1 - e)
    if p > 0:

        def draw(d, fm, ss):
            d.polygon([fm(*c) for c in corners], fill=(*ORANGE, 30))

        xs, ys = [c[0] for c in corners], [c[1] for c in corners]
        aa(out, (min(xs), min(ys), max(xs), max(ys)), draw, p)
        polyline(out, corners, 2.0 * s, ORANGE, p, closed=True)
    q = ramp(t, 1.4, 0.6) * (1 - e)
    if q > 0:
        need, _ = field(need_y, need_x)
        for a, b in zip(need, need[1:] + need[:1]):
            for k in range(0, 12, 2):  # dashed
                u0, u1 = k / 12, (k + 1) / 12
                polyline(
                    out,
                    [(a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0), (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)],
                    1.6 * s, INK, q,
                )  # fmt: skip
    dot(out, lx, ly, 5 * s, ORANGE, ramp(t, 0, 0.3) * (1 - e))


def style_readout(out, g, t, dur, f, ctx):
    """budget.py's report, line by line as the script prints it, scrolling in a panel;
    then the verdict, counted from the same report and the reach check's targets."""
    s, w = ctx.s, ctx.size[0]
    e = exit_(t, dur, 0.6)
    rows, section = [], None
    for sec, label, value, flag in ctx.scene["budget"]:
        if sec != section:
            rows.append((sec, "", "", "head"))
            section = sec
        rows.append((label, value, flag, ""))
    x0, x1, top, line_h, keep = w - 800 * s, w - 90 * s, 120 * s, 27 * s, 22
    shown = int(clamp_n(ramp(t, 0.2, 2.4, lambda u: u) * len(rows), 0, len(rows)))
    alpha = ramp(t, 0, 0.4) * (1 - e)
    paper_box(out, x0 - 24 * s, top - 40 * s, x1 + 24 * s, top + keep * line_h + 20 * s, alpha)
    rect(out, x0 - 24 * s, top - 40 * s, x1 + 24 * s, top - 38 * s, INK, alpha)
    text(out, x0, top - 12 * s, "$ uv run cad/budget.py", "gmono", 18 * s, 600, INK_SOFT, alpha)
    first = max(0, shown - (keep - 1))
    for i, row in enumerate(rows[first:shown]):
        y = top + (i + 1) * line_h
        if row[3] == "head":
            text(out, x0, y, row[0], "gmono", 17 * s, 700, INK, alpha)
            continue
        label, value, flag, _ = row
        text(out, x0 + 18 * s, y, label[:40], "gmono", 16 * s, 450, INK_SOFT, alpha)
        text(out, x1 - 54 * s, y, value[:22], "gmono", 16 * s, 600, INK, alpha, anchor="r")
        if flag:
            color = ORANGE if flag == "ok" else RED
            text(out, x1, y, flag, "gmono", 16 * s, 700, color, alpha, anchor="r")
    if shown >= len(rows):
        fails = sum(1 for r in ctx.scene["budget"] if r[3] == "FAIL")
        unreachable = len(ctx.scene["targets"]) - int(ctx.scene["facts"]["targets"])
        verdict = f"{unreachable} unreachable  ·  {fails} FAIL"
        p = ramp(t, 2.7, 0.5) * (1 - e)
        y = top + keep * line_h + 90 * s
        text(out, x1, y, verdict, "gmono", 34 * s, 700, ORANGE, p, anchor="r")


def clamp_n(v, lo, hi):
    return max(lo, min(hi, v))


def style_block(out, g, t, dur, f, ctx):
    """The drawing's title block, bottom left: what this is, its units, where every
    number came from."""
    s, (_w, h) = ctx.s, ctx.size
    p = ramp(t, 0.0, 0.8, smooth)
    row_h, wide = 46 * s, 640 * s
    x0, y1 = (_w - 96 * s - wide if g.get("side") == "right" else 96 * s), h - 96 * s
    cells = [
        ("TITLE", g["text"]),
        ("WHAT", g["sub"]),
        ("UNITS", "mm, degrees"),
        ("SOURCE", "cad/config.py"),
        ("CHECKED", "reach_check.py  ·  budget.py"),
    ]
    y0 = y1 - row_h * (len(cells) + 1)
    paper_box(out, x0, y0, x0 + wide, y1, p)
    rules = [y0] + [y0 + row_h * k for k in range(2, len(cells) + 2)]  # the title is 2 rows
    for k, yy in enumerate(rules):
        rect(out, x0, yy - 1 * s, x0 + wide * ramp(t, 0.1 + 0.06 * k, 0.6), yy + 1 * s, INK, p)
    rect(out, x0 + 150 * s, y0 + 2 * row_h, x0 + 152 * s, y1, INK, p)
    for k, (key, value) in enumerate(cells):
        q = ramp(t, 0.35 + 0.12 * k, 0.5)
        if k == 0:
            letters(
                out,
                x0 + 24 * s,
                y0 + 1.35 * row_h,
                value,
                "geist",
                54 * s,
                640,
                INK,
                t,
                0.35,
                s,
                tracking=9 * s,
                stagger=0.04,
            )
            continue
        y = y0 + (k + 1) * row_h + 30 * s
        text(out, x0 + 22 * s, y, key, "gmono", 15 * s, 600, INK_SOFT, q, tracking=3 * s)
        text(
            out,
            x0 + 172 * s,
            y,
            decode(value, q, k),
            "gmono",
            18 * s,
            600,
            ORANGE if k == 1 else INK,
            q,
        )


def link_outline(a, b, ra, rb, n=24):
    """Plan outline of a tapered link (mm): radius ra round a, rb round b, hulled, the
    shape kinematics.problems() tests against the spine."""
    (ax, ay), (bx, by) = a, b
    d = math.hypot(bx - ax, by - ay)
    th = math.atan2(by - ay, bx - ax)
    phi = math.asin(max(-1.0, min(1.0, (ra - rb) / max(d, 1e-6))))
    side = math.pi / 2 + phi
    pts = [
        (bx + rb * math.cos(th + u), by + rb * math.sin(th + u))
        for u in np.linspace(-side, side, n)
    ]
    pts += [
        (ax + ra * math.cos(th + u), ay + ra * math.sin(th + u))
        for u in np.linspace(side, 2 * math.pi - side, n)
    ]
    return pts


def links_at(ctx, frame):
    """{"link1": (a, b, z), "link2": (a, b, z)} in mm at a film frame, from the tracks."""
    tr = ctx.points.tracks
    elbow, tool = tr["link2"][frame], tr["effector"][frame]
    return {
        "link1": ((0.0, 0.0), tuple(elbow[:2]), tr["link1"][frame][2]),
        "link2": (tuple(elbow[:2]), tuple(tool[:2]), elbow[2]),
    }


def draw_outline(out, ctx, f, name, a, b, z, color, alpha, w=1.6, fill=0):
    ra, rb = ctx.scene["outlines"][name]
    pts = np.asarray([(x, y, z) for x, y in link_outline(a, b, ra, rb)]) * cameras.M
    xy, _ = ctx.screen(pts, f)
    poly = [tuple(q) for q in xy]
    if fill:

        def draw(d, fm, ss):
            d.polygon([fm(*q) for q in poly], fill=(*color, fill))

        xs, ys = [q[0] for q in poly], [q[1] for q in poly]
        aa(out, (min(xs), min(ys), max(xs), max(ys)), draw, alpha)
    polyline(out, poly, w * ctx.s, color, alpha, closed=True)


def style_outline(out, g, t, dur, f, ctx):
    """Ghosts: the outlines of the named links left behind every `every` seconds, so a
    link that slides without turning leaves a row of parallel copies."""
    e = exit_(t, dur, 0.5)
    start = f - round(t * ctx.fps)
    k = 1
    while k * g["every"] <= t:
        frame = start + round(k * g["every"] * ctx.fps)
        born = ramp(t, k * g["every"], 0.35)
        for name in g["links"]:
            a, b, z = links_at(ctx, frame)[name]
            draw_outline(out, ctx, f, name, a, b, z, ORANGE, 0.8 * born * (1 - e), 1.8, fill=22)
        k += 1


def style_gap(out, g, t, dur, f, ctx):
    """The spine's keep-out box (hatched), both links' outlines, and a dimension line
    across the smallest gap between them, found the way kinematics.spine_gap() finds it."""
    s = ctx.s
    e = exit_(t, dur, 0.4)
    p = ramp(t, 0.0, 0.5, smooth) * (1 - e)
    x0, y0, x1, y1 = ctx.scene["outlines"]["keepout"]
    links = links_at(ctx, f)
    z = links["link2"][2]
    box = np.asarray([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]) * cameras.M
    bxy, _ = ctx.screen(box, f)
    corners = [tuple(q) for q in bxy]
    paper_box(
        out,
        min(q[0] for q in corners),
        min(q[1] for q in corners),
        max(q[0] for q in corners),
        max(q[1] for q in corners),
        0.5 * p,
    )
    polyline(out, corners, 1.6 * s, INK, p, closed=True)
    for k in range(1, 12):  # hatching
        u = k / 12
        a3 = np.asarray([[x0 + (x1 - x0) * u, y0, z], [x0, y0 + (y1 - y0) * u, z]]) * cameras.M
        b3 = np.asarray([[x1, y1 - (y1 - y0) * u, z], [x1 - (x1 - x0) * u, y1, z]]) * cameras.M
        for i in range(2):
            ends, _ = ctx.screen(np.stack([a3[i], b3[i]]), f)
            polyline(out, [tuple(q) for q in ends], 1.0 * s, INK_SOFT, 0.5 * p)
    best = None
    for name, (a, b, zl) in links.items():
        draw_outline(out, ctx, f, name, a, b, zl, ORANGE, p, 1.8)
        ra, rb = ctx.scene["outlines"][name]
        for u in np.linspace(0, 1, 161):
            q = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
            r = ra + (rb - ra) * u
            c = (min(max(q[0], x0), x1), min(max(q[1], y0), y1))
            gap = math.dist(q, c) - r
            if best is None or gap < best[0]:
                best = (gap, q, c, r)
    gap, q, c, r = best
    d = np.subtract(q, c) / max(1e-6, math.dist(q, c))
    edge = np.asarray(q) - d * r
    ends, _ = ctx.screen(np.asarray([[*c, z], [*edge, z]]) * cameras.M, f)
    A, B = ends
    q2 = ramp(t, 0.4, 0.5) * (1 - e)
    if q2 > 0:
        far = 46 * s  # arrows from outside, as for a small dimension
        u2 = (B - A) / max(1e-6, np.linalg.norm(B - A))
        polyline(out, [A - u2 * far, B + u2 * far], 1.8 * s, ORANGE, q2)
        arrow(out, A, A - u2 * far, 13 * s, ORANGE, q2)
        arrow(out, B, B + u2 * far, 13 * s, ORANGE, q2)
        lx, ly = B + u2 * (far + 12 * s) + np.asarray([8, 8]) * s
        tw = width(g["text"], "gmono", round(25 * s), 650)
        paper_box(out, lx - 8 * s, ly - 24 * s, lx + tw + 8 * s, ly + 10 * s, q2)
        text(out, lx, ly, g["text"], "gmono", 25 * s, 650, ORANGE, q2)


# --- The reset film ------------------------------------------------------------------------


def style_card(out, g, t, dur, f, ctx):
    """Centred words for a vertical frame: a mono kicker, a big Instrument Serif line
    (or the Geist wordmark, tracked wide), and a sub, each arriving letter by letter."""
    s, (w, h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.6) if not g.get("hold") else 0.0
    cy = h * g.get("y", 0.16)
    if g.get("kicker"):
        kick = decode(g["kicker"], ramp(t, 0.0, 0.8, smooth), f)
        a = ramp(t, 0, 0.3) * (1 - e)
        text(
            out,
            w / 2,
            cy - 96 * s,
            kick,
            "gmono",
            21 * s,
            500,
            ORANGE,
            a,
            tracking=8 * s,
            anchor="m",
        )
    if g.get("wordmark"):
        letters(
            out, w / 2, cy, g["text"], "geist", 84 * s, 640, INK, t, 0.15, s,
            tracking=14 * s, stagger=0.05, length=1.0, leave=e, anchor="m",
        )  # fmt: skip
        rule = 120 * s * ramp(t, 0.8, 0.9, smooth) * (1 - e)
        rect(out, w / 2 - rule, cy + 30 * s, w / 2 + rule, cy + 33 * s, ORANGE, 1 - e)
    else:
        letters(
            out, w / 2, cy, g["text"], "iserif", 104 * s, 400, INK, t, 0.15, s, leave=e, anchor="m"
        )
    if g["sub"]:
        letters(
            out, w / 2, cy + 92 * s, g["sub"], "iserif-i", 50 * s, 400, INK_SOFT, t, 0.7, s,
            leave=e, anchor="m", stagger=0.015,
        )  # fmt: skip


def drops(ctx):
    return sorted(
        ev["frame"]
        for ev in ctx.scene["events"]
        if ev["kind"] == "drop" and ev["frame"] is not None
    )


def style_tally(out, g, t, dur, f, ctx):
    """How many pieces are home: counts the set-downs up to this frame."""
    s, (w, _h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.4)
    frames = drops(ctx)
    n = sum(1 for d in frames if d <= f)
    a = ramp(t, 0, 0.4) * (1 - e)
    x, y = w - 70 * s, 120 * s
    text(out, x, y, f"{n:02d} / {len(frames):02d}", "gmono", 44 * s, 650, INK, a, anchor="r")
    text(
        out,
        x,
        y + 34 * s,
        g["text"] or "PIECES HOME",
        "gmono",
        17 * s,
        600,
        ORANGE,
        a,
        tracking=5 * s,
        anchor="r",
    )
    last = max((d for d in frames if d <= f), default=None)
    if last is not None and f - last < 8:
        bump = 1 - (f - last) / 8
        rect(out, x - 150 * s, y + 46 * s, x, y + 49 * s, ORANGE, a * bump)


def style_trace(out, g, t, dur, f, ctx):
    """The nose's path since the graphic began: carried stretches in orange, empty ones
    faint, drawn on the board under the nose; older strokes fade to a floor, so the
    whole reset piles up into one drawing.
    A ring opens where each piece is set down. shots: the shots it shows in (the ones
    whose camera it is drawn for)."""
    s = ctx.s
    e = exit_(t, dur, 0.6) if not g.get("hold") else 0.0
    start = max(0, f - round(t * ctx.fps))
    shot = ctx.scene["shots"][ctx.scene["tracks"]["shot"][f]]["name"]
    if f - start < 2 or (g.get("shots") and shot not in g["shots"]):
        return  # drawn through the overhead camera only
    track = ctx.points.tracks["effector"]
    magnet = np.asarray(ctx.scene["tracks"]["magnet"])
    frames = np.arange(start, f + 1)
    board_z = ctx.scene["anchors"]["board"][2]  # drawn on the board: the path's shadow
    xyz = np.column_stack([track[frames, :2], np.full(len(frames), board_z)]) * cameras.M
    xy, _ = ctx.screen(xyz, f)
    floor, life = g.get("floor", 0.3), g.get("life", 2.5) * ctx.fps
    step = 6
    for i in range(0, len(frames) - 1, step):
        j = min(len(frames) - 1, i + step)
        age = f - frames[j]
        fade = floor + (1 - floor) * math.exp(-age / life)
        carried = magnet[frames[i]] > 0.5
        color, w_px = (ORANGE, 5.0) if carried else (INK_SOFT, 1.8)
        a = fade * (1.0 if carried else 0.35) * (1 - e)
        polyline(out, [tuple(p) for p in xy[i : j + 1]], w_px * s, color, a)
    for d in drops(ctx):
        if start <= d <= f and f - d < 20:
            ((px, py),) = ctx.screen(np.asarray([[*track[d, :2], board_z]]) * cameras.M, f)[0]
            u = (f - d) / 20
            ring(out, px, py, (8 + 40 * u) * s, 2 * s, ORANGE, (1 - u) * (1 - e))
    ((nx, ny),) = xy[-1:]
    dot(out, nx, ny, 5 * s, ORANGE, (1 - e))


STYLES = {
    name: themed(style)
    for name, style in {
        "spec": style_spec,
        "dim": style_dim,
        "reachmap": style_reachmap,
        "frustum": style_frustum,
        "readout": style_readout,
        "outline": style_outline,
        "gap": style_gap,
        "block": style_block,
        "card": style_card,
        "tally": style_tally,
        "trace": style_trace,
    }.items()
}
