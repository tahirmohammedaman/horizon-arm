"""Title styles of the CAD film ("anatomy", video/films/anatomy.py): the launch film's
night look, told as a CAD model.

  code       a code editor typing the real lines of cad/config.py, with their values
  viewport   CAD viewport chrome: corner marks, the file and mode, live camera readout,
             an axis triad that turns with the real camera, a regeneration progress bar
  axes       the exploded view's assembly axes: a dashed line from each part's home
  balloons   numbered balloons on the exploded parts, as an assembly drawing has them
  bom        the bill of materials (printed bodies per module, PETG mass, from budget.py)
  sheet      a manufacturing drawing: the part's hidden-line views plotted by a pen,
             overall dimensions, centre lines and a title block, all from the B-rep
  status     a one-line status pill
  capture    the capture of a piece: brackets on it, where it goes, STORED when it lands
  timelapse  the time-lapse speed and game clock; a camera flash on each human move
  movelog    the game's move list, filled in as the moves are played
  specline   the end card's spec line

Same conventions as titles.py (whose helpers and colours these use). Everything drawn
is from scene.json: the objects and their exploded offsets, the drawings export_scene.py
projected, the bill of materials, the quoted source, the game's events.
"""

import itertools
import math
import re
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from titles import (
    DIM,
    HOT,
    ORANGE,
    SOFT,
    WHITE,
    aa,
    brackets,
    cameras,
    clamp,
    dashed,
    decode,
    dot,
    exit_,
    expo,
    panel,
    polyline,
    put,
    ramp,
    rect,
    ring,
    shade,
    smooth,
    sprite,
    square_box,
    text,
    width,
    words_rise,
)

NAVY = (12, 20, 34)
RED_DOT = (255, 64, 36)
GRID = (34, 46, 66, 255)  # the sheet's grid, opaque
GRID_MAJOR = (48, 64, 90, 255)
GHOST = (120, 128, 140)


# --- Helpers -------------------------------------------------------------------------------


def corners(out, box, s, color, alpha, arm=26, w=1.6):
    x0, y0, x1, y1 = box
    a = arm * s
    for cx, cy, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        polyline(out, [(cx + dx * a, cy), (cx, cy), (cx, cy + dy * a)], w * s, color, alpha)


def crisp(out, box, draw, alpha=1.0, ss=3):
    """Like titles.aa, but always supersampled `ss` times however big the patch (aa
    lowers it on big areas, which left the drawing sheets soft)."""
    x0, y0 = max(math.floor(box[0]) - 2, 0), max(math.floor(box[1]) - 2, 0)
    x1, y1 = min(math.ceil(box[2]) + 2, out.width), min(math.ceil(box[3]) + 2, out.height)
    if x1 <= x0 or y1 <= y0 or alpha <= 0.004:
        return
    patch = Image.new("RGBA", ((x1 - x0) * ss, (y1 - y0) * ss), (0, 0, 0, 0))
    draw(ImageDraw.Draw(patch), lambda x, y: ((x - x0) * ss, (y - y0) * ss), ss)
    patch = patch.reduce(ss)
    if alpha < 0.999:
        patch.putalpha(patch.getchannel("A").point(lambda v: round(v * alpha)))
    out.alpha_composite(patch, dest=(x0, y0))


def lines_layer(out, box, segments, alpha, ss=2, sharp=False):
    """Many polylines on one antialiased patch: [(pts, width px, colour, alpha), ...]."""

    def draw(d, f, k):
        for pts, w, color, a in segments:
            if len(pts) >= 2 and a > 0.01:
                d.line(
                    [f(*p) for p in pts],
                    fill=(*color, round(255 * clamp(a))),
                    width=max(k, round(w * k)) if sharp else max(1, round(w * k)),
                )

    if sharp:
        crisp(out, box, draw, alpha, ss=3)
    else:
        aa(out, box, draw, alpha, ss)


def dashes(pts, on, off):
    """Split a polyline into dashes (lengths in px)."""
    out, cur, left, drawing = [], [pts[0]], on, True
    for a, b in itertools.pairwise(pts):
        a, b = np.asarray(a, float), np.asarray(b, float)
        seg = np.linalg.norm(b - a)
        pos = 0.0
        while seg - pos > left:
            pos += left
            p = tuple(a + (b - a) * pos / seg)
            if drawing:
                cur.append(p)
                out.append(cur)
            cur = [p]
            drawing = not drawing
            left = on if drawing else off
        left -= seg - pos
        if drawing:
            cur.append(tuple(b))
    if drawing and len(cur) > 1:
        out.append(cur)
    return out


def partial(lines, p):
    """The polylines as far as a pen has drawn them (p 0..1 of the total length), and
    the pen's position."""
    lengths = [sum(math.dist(a, b) for a, b in itertools.pairwise(ln)) for ln in lines]
    total = sum(lengths) or 1.0
    left = p * total
    out, pen = [], None
    for ln, n in zip(lines, lengths, strict=True):
        if left <= 0:
            break
        if left >= n:
            out.append(ln)
            left -= n
            pen = ln[-1]
            continue
        cut = [ln[0]]
        for a, b in itertools.pairwise(ln):
            d = math.dist(a, b)
            if left >= d:
                cut.append(b)
                left -= d
            else:
                u = left / max(d, 1e-6)
                pen = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
                cut.append(pen)
                left = 0
                break
        out.append(cut)
    return out, pen


# --- The machine, part by part -----------------------------------------------------------


class Parts:
    """Where every part of the arm is, frame by frame: its group's track, plus its
    exploded-view offset (blender/scene.py moves it the same way)."""

    def __init__(self, scene):
        self.tracks = {g: np.asarray(scene["tracks"][g]) for g in cameras.MOVING}
        self.explode = np.asarray(scene["tracks"]["explode"])
        self.objects = scene["objects"]
        delays = [o["delay"] for o in self.objects if "explode" in o]
        self.max_delay = max(delays, default=0.0)

    def amount(self, obj, f):
        if "explode" not in obj:
            return 0.0
        u = clamp(self.explode[f] * (1 + self.max_delay) - obj["delay"])
        return u * u * u * (10 - 15 * u + 6 * u * u)

    def world(self, obj, local_mm, f):
        """A point (mm, the part's group frame) -> metres in the world, exploded."""
        local = np.asarray(local_mm, float)
        if "explode" in obj:
            local = local + self.amount(obj, f) * np.asarray(obj["explode"])
        g = obj["group"]
        if g not in self.tracks:
            return local * cameras.M
        x, y, z, rz = self.tracks[g][f]
        c, s = math.cos(math.radians(rz)), math.sin(math.radians(rz))
        p = np.array(
            [c * local[0] - s * local[1] + x, s * local[0] + c * local[1] + y, local[2] + z]
        )
        return p * cameras.M

    @staticmethod
    def centre(objs):
        lo = np.min([o["bbox"][0] for o in objs], axis=0)
        hi = np.max([o["bbox"][1] for o in objs], axis=0)
        return (lo + hi) / 2


def parts(ctx):
    if not hasattr(ctx, "_parts"):
        ctx._parts = Parts(ctx.scene)
    return ctx._parts


# --- The styles ------------------------------------------------------------------------------


def style_code(out, g, t, dur, f, ctx):
    """An editor typing the quoted lines of cad/config.py; derived values appear beside
    them. After the last line the caret blinks on a new one; a claim (the title's text),
    if any, rises underneath. Lines are numbered from `first_line` if given, else with
    their line in the file. The typing starts `delay` s in at `cps` keys a second (sound_films.py
    clicks one key per character on the same clock)."""
    s, (_w, _h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.6)
    rows = ctx.scene.get("code", [])
    x0, y0 = 120 * s, 250 * s
    x1 = x0 + 1180 * s
    line_h = 52 * s
    y1 = y0 + 92 * s + line_h * (len(rows) + 1) + 20 * s  # one more line: the caret's
    a = ramp(t, 0, 0.5, smooth) * (1 - e)
    shade(out, s, 700, 520, 900, 420, 0.55, a)
    panel(out, x0, y0, x1, y1, s, a)
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        dot(out, x0 + (28 + 22 * i) * s, y0 + 30 * s, 6 * s, c, a * 0.8)
    text(out, x0 + 110 * s, y0 + 37 * s, g["sub"], "mono", 18 * s, 500, SOFT, a, tracking=1 * s)
    rect(out, x0, y0 + 58 * s, x1, y0 + 59 * s, (255, 255, 255), a * 0.08)
    delay, cps = g.get("delay", 0.4), g.get("cps", 46)
    typed = (t - delay) * cps
    for i, (number, src, value) in enumerate(rows):
        y = y0 + 110 * s + i * line_h
        code, _, _comment = src.partition("  #")
        shown = code[: max(0, int(typed))]
        typed -= len(code) + 6
        if not shown:
            break
        number = g["first_line"] + i if g.get("first_line") else number
        text(out, x0 + 66 * s, y, f"{number}", "mono", 20 * s, 400, GHOST, a * 0.7, anchor="r")
        name, _, rhs = shown.partition(" = ")
        xx = x0 + 92 * s
        xx += text(out, xx, y, name, "mono", 25 * s, 600, WHITE, a)
        if _:
            xx += text(out, xx, y, " = ", "mono", 25 * s, 400, GHOST, a)
            for tok in re.split(r"(\d+\.?\d*)", rhs):
                color = ORANGE if re.fullmatch(r"\d+\.?\d*", tok) else SOFT
                xx += text(out, xx, y, tok, "mono", 25 * s, 500, color, a)
        if len(shown) == len(code):
            if value and not re.fullmatch(r"[\d.]+", code.partition(" = ")[2].strip()):
                typed_at = (
                    delay + sum(len(r[1].partition("  #")[0]) + 6 for r in rows[: i + 1]) / cps
                )
                p = ramp(t, typed_at, 0.5)  # a derived value, evaluated
                text(out, x1 - 40 * s, y, f"= {value}", "mono", 25 * s, 700, HOT, a * p, anchor="r")
        elif (t * 2.2) % 1 < 0.6:  # the caret
            rect(out, xx + 2 * s, y - 22 * s, xx + 14 * s, y + 4 * s, ORANGE, a)
    done = delay + sum(len(r[1].partition("  #")[0]) + 6 for r in rows) / cps
    if t >= done - 3 / cps:  # return: the caret waits on a new line
        y = y0 + 110 * s + len(rows) * line_h
        number = g["first_line"] + len(rows) if g.get("first_line") else rows[-1][0] + 1
        text(out, x0 + 66 * s, y, f"{number}", "mono", 20 * s, 400, GHOST, a * 0.7, anchor="r")
        if (t * 2.2) % 1 < 0.6:
            rect(out, x0 + 94 * s, y - 22 * s, x0 + 106 * s, y + 4 * s, ORANGE, a)
    if g["text"]:
        words_rise(
            out,
            x0,
            y1 + 92 * s,
            g["text"],
            "sans",
            50 * s,
            600,
            WHITE,
            t,
            done + 0.2,
            0.06,
            s,
            leave=e,
        )


def style_viewport(out, g, t, dur, f, ctx):
    """CAD viewport chrome round the frame. corner=True keeps to the top and the triad."""
    s, (w, h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.5)
    a = ramp(t, 0, 0.6, smooth) * (1 - e)
    m = 44 * s
    corners(out, (m, m, w - m, h - m), s, WHITE, 0.55 * a)
    # file and mode, top left
    x, y = m + 22 * s, m + 44 * s
    tw = text(
        out, x, y, decode(g["text"], ramp(t, 0.1, 0.8, smooth), f), "mono", 20 * s, 600, WHITE, a
    )
    if g["sub"]:
        text(out, x + tw + 16 * s, y, g["sub"], "mono", 16 * s, 400, DIM, a)
    mode = g.get("mode", "")
    if mode:
        mw = width(mode, "mono", round(15 * s), 700, 3 * s)
        rect(out, x - 6 * s, y + 18 * s, x + mw + 10 * s, y + 46 * s, ORANGE, 0.9 * a)
        text(out, x + 2 * s, y + 38 * s, mode, "mono", 15 * s, 700, (20, 12, 6), a, tracking=3 * s)
    # live camera, top right
    paths = ctx.paths
    pos = paths["pos"][f] * 1000
    lens = paths["lens"][f]
    rows = [
        "PERSPECTIVE  ·  mm",
        f"CAM  {pos[0]:7.1f} {pos[1]:7.1f} {pos[2]:7.1f}",
        f"LENS {lens:4.0f} mm   F {f + 1:04d}",
    ]
    for i, row in enumerate(rows):
        text(
            out,
            w - m - 22 * s,
            m + 44 * s + i * 24 * s,
            row,
            "mono",
            15 * s,
            500,
            DIM if i else SOFT,
            a,
            anchor="r",
        )
    # the axis triad, bottom right, turning with the camera
    cx, cy, r = w - m - 80 * s, h - m - 80 * s, 46 * s
    rot = paths["rot"][f]
    for axis, name, color in (
        ((1, 0, 0), "X", ORANGE),
        ((0, 1, 0), "Y", WHITE),
        ((0, 0, 1), "Z", SOFT),
    ):
        v = np.asarray(axis, float) @ rot  # world axis in camera coordinates
        end = (cx + v[0] * r, cy - v[1] * r)
        polyline(out, [(cx, cy), end], 2.2 * s, color, a * (0.55 + 0.45 * (v[2] < 0.5)))
        text(
            out,
            end[0] + v[0] * 14 * s,
            end[1] - v[1] * 14 * s + 6 * s,
            name,
            "mono",
            15 * s,
            700,
            color,
            a,
            anchor="m",
        )
    dot(out, cx, cy, 3.5 * s, WHITE, a)
    if g.get("corner"):
        return
    # regeneration progress, under the file name
    if g.get("progress"):
        p0, p1 = g["progress"]
        p = min(1.0, max(0.0, (t - p0) / (p1 - p0)))  # the build plane's constant speed
        total = ctx.scene.get("edge_count", 0)
        bx, by = x, h - m - 60 * s
        bw = 420 * s
        rect(out, bx, by, bx + bw, by + 3 * s, (255, 255, 255), 0.15 * a)
        rect(out, bx, by, bx + bw * p, by + 3 * s, ORANGE, a)
        label = "REGENERATING" if p < 1 else "REGENERATED"
        text(
            out,
            bx,
            by - 14 * s,
            f"{label}   {round(total * p):,} / {total:,} B-REP EDGES",
            "mono",
            15 * s,
            600,
            SOFT,
            a,
            tracking=1 * s,
        )
        text(
            out,
            bx + bw,
            by + 30 * s,
            f"{round(100 * p):3d} %",
            "mono",
            15 * s,
            600,
            ORANGE,
            a,
            anchor="r",
        )


def style_axes(out, g, t, dur, f, ctx):
    """Assembly axes: a dashed line from each exploded part's home to where it is."""
    s = ctx.s
    e = exit_(t, dur, 0.5)
    a = ramp(t, 0, 0.8, smooth) * (1 - e)
    P = parts(ctx)
    seen, segs = set(), []
    for o in P.objects:
        if "explode" not in o or o["group"] not in cameras.MOVING:
            continue
        key = (o["group"], o["part"])
        if key in seen or P.amount(o, f) < 0.05:
            continue
        seen.add(key)
        mine = [q for q in P.objects if (q["group"], q["part"]) == key]
        c = Parts.centre(mine)
        home = P.world({**o, "explode": [0, 0, 0]}, c, f)
        now = P.world(o, c, f)
        xy, depth = ctx.screen(np.stack([home, now]), f)
        if (depth <= 0).any() or math.dist(xy[0], xy[1]) < 24 * s:
            continue
        for d in dashes([tuple(xy[0]), tuple(xy[1])], 7 * s, 6 * s):
            segs.append((d, 1.3 * s, SOFT, 0.45))
        segs.append(([tuple(xy[1] - 3 * s), tuple(xy[1] + 3 * s)], 1.3 * s, ORANGE, 0.0))
    if segs:
        lines_layer(out, (0, 0, ctx.size[0], ctx.size[1]), segs, a, ss=1)


def style_balloons(out, g, t, dur, f, ctx):
    """Numbered balloons with leaders, on the parts the storyboard names (BALLOONS)."""
    s, (_w, _h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.5)
    P = parts(ctx)
    items = []
    for number, pattern, name in ctx.scene.get("balloons", []):
        mine = [o for o in P.objects if re.search(pattern, o["part"])]
        if not mine:
            continue
        c = Parts.centre(mine)
        xy, depth = ctx.screen(P.world(mine[0], c, f)[None], f)
        if depth[0] > 0:
            items.append((number, name, xy[0]))
    if not items:
        return
    mid = np.mean([p for _, _, p in items], axis=0)
    for k, (number, name, p) in enumerate(items):
        a = ramp(t, 0.12 * k, 0.6, smooth) * (1 - e)
        if a <= 0:
            continue
        d = p - mid
        d = d / (np.linalg.norm(d) or 1.0)
        side = 1 if d[0] >= 0 else -1
        knee = p + d * 70 * s
        tip = (knee[0] + side * 60 * s, knee[1])
        grow = ramp(t, 0.12 * k, 0.5, smooth)
        path = [tuple(p), tuple(p + (knee - p) * grow)]
        if grow >= 1:
            path.append(tip)
        dot(out, p[0], p[1], 3.5 * s, ORANGE, a)
        polyline(out, path, 1.4 * s, WHITE, 0.8 * a)
        q = ramp(t, 0.12 * k + 0.4, 0.4, expo) * (1 - e)
        if q <= 0:
            continue
        bx = tip[0] + side * 18 * s
        ring(out, bx, tip[1], 18 * s, 1.8 * s, WHITE, q, fill=(12, 13, 16, 200))
        text(out, bx, tip[1] + 6 * s, f"{number}", "mono", 17 * s, 700, ORANGE, q, anchor="m")
        lx = bx + side * 28 * s
        text(
            out, lx, tip[1] + 6 * s, decode(name, q, f + number), "mono", 15 * s, 600, WHITE, q,
            tracking=2 * s, anchor="l" if side > 0 else "r",
        )  # fmt: skip


def style_bom(out, g, t, dur, f, ctx):
    """The bill of materials: printed bodies per module and their PETG mass."""
    s, (w, _h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.5)
    rows = ctx.scene.get("bom", [])
    x1 = w - 96 * s
    x0 = x1 - 440 * s
    y0 = 150 * s
    row_h = 36 * s
    y1 = y0 + 92 * s + row_h * len(rows) + 70 * s
    a = ramp(t, 0, 0.5, smooth) * (1 - e)
    panel(out, x0, y0, x1, y1, s, a)
    text(out, x0 + 24 * s, y0 + 40 * s, g["text"], "mono", 15 * s, 700, ORANGE, a, tracking=3 * s)
    for i, label in enumerate(("MODULE", "QTY", "PETG")):
        xx = (x0 + 24 * s, x1 - 150 * s, x1 - 24 * s)[i]
        text(
            out,
            xx,
            y0 + 74 * s,
            label,
            "mono",
            12 * s,
            600,
            DIM,
            a,
            tracking=2 * s,
            anchor="r" if i else "l",
        )
    rect(out, x0 + 20 * s, y0 + 84 * s, x1 - 20 * s, y0 + 85 * s, (255, 255, 255), 0.15 * a)
    total_n = total_g = 0
    for i, (name, n, grams) in enumerate(rows):
        p = ramp(t, 0.4 + 0.16 * i, 0.4)
        if p <= 0:
            break
        total_n += n
        total_g += grams
        y = y0 + 116 * s + i * row_h
        dx = (1 - p) * 30 * s
        text(out, x0 + 24 * s + dx, y, f"cad/{name}.py", "mono", 17 * s, 500, WHITE, a * p)
        text(out, x1 - 150 * s, y, f"{n}", "mono", 17 * s, 700, WHITE, a * p, anchor="r")
        text(out, x1 - 24 * s, y, f"{grams} g", "mono", 17 * s, 500, SOFT, a * p, anchor="r")
    yt = y1 - 30 * s
    rect(out, x0 + 20 * s, yt - 32 * s, x1 - 20 * s, yt - 31 * s, (255, 255, 255), 0.15 * a)
    text(out, x0 + 24 * s, yt, "PRINTED BODIES", "mono", 15 * s, 700, SOFT, a, tracking=2 * s)
    text(out, x1 - 150 * s, yt, f"{total_n}", "mono", 20 * s, 700, ORANGE, a, anchor="r")
    text(out, x1 - 24 * s, yt, f"≈{total_g:,} g", "mono", 17 * s, 700, ORANGE, a, anchor="r")


# --- The manufacturing drawing -----------------------------------------------------------
# Laid out like a real detail drawing on an A3 sheet (ISO 5457 frame and zones, an
# ISO 7200-style title block, ISO 128 line weights, ISO 129 dimensions, a standard
# scale per part, third-angle projection), all in sheet millimetres.

A3 = (420.0, 297.0)
FRAME = (20.0, 10.0, 410.0, 287.0)  # drawing frame: 20 mm filing margin on the left
PAPER = (18, 44, 92)  # blueprint: deep blue paper, white ink
INK = (238, 243, 250)
THIN = (156, 182, 222)


def tint(c, amount, base=PAPER):
    """An opaque colour `amount` of the way from the paper to c. (Lines with alpha drawn
    in one patch would replace the paper's pixels, not blend: see-through holes.)"""
    return tuple(round(b + (x - b) * amount) for b, x in zip(base, c, strict=True))


GRID_MINOR = tint((255, 255, 255), 0.07)  # 5 mm squares, as on engineering paper
GRID_MAJOR = tint((255, 255, 255), 0.14)  # every 25 mm
TABLES = ((230.0, 223.0, 410.0, 287.0), (300.0, 12.0, 408.0, 30.0))  # title block, revisions
SCALES = (10, 5, 2, 1, 0.5, 0.2, 0.1)  # ISO 5455
THICK_MM, THIN_MM = 0.5, 0.25


def scale_label(sc):
    return f"{sc:g}:1" if sc >= 1 else f"1:{1 / sc:g}"


def fit_scale(w_mm, h_mm, room_w, room_h):
    return next((sc for sc in SCALES if w_mm * sc <= room_w and h_mm * sc <= room_h), SCALES[-1])


def chain(pts, P):
    """ISO 128 chain line (long dash, gap, dot, gap) along a straight segment."""
    a, b = np.asarray(pts[0], float), np.asarray(pts[1], float)
    n = np.linalg.norm(b - a)
    if n < 1:
        return []
    d = (b - a) / n
    out, pos, pattern, i = [], 0.0, (9 * P, 1.5 * P, 1.0 * P, 1.5 * P), 0
    while pos < n:
        step = pattern[i % 4]
        if i % 2 == 0:
            out.append([tuple(a + d * pos), tuple(a + d * min(n, pos + step))])
        pos += step
        i += 1
    return out


@lru_cache(maxsize=16)
def sheet_shadow(w, h, sw, sh, blur):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).rectangle(
        ((w - sw) // 2, (h - sh) // 2, (w + sw) // 2, (h + sh) // 2), fill=(0, 0, 0, 200)
    )
    return img.filter(ImageFilter.GaussianBlur(blur))


def rotated_text(out, x, y, s, family, px, weight, color, alpha):
    """Text turned 90 degrees (reading up), centred on (x, y): a vertical dimension."""
    img, _, _ = sprite(s, family, round(px), weight, color)
    img = img.rotate(90, expand=True, resample=Image.Resampling.BICUBIC)
    put(out, img, x - img.width / 2, y - img.height / 2, alpha)


def style_sheet(out, g, t, dur, f, ctx):
    """A detail drawing of one printed body: its hidden-line views plotted by a pen
    on an A3 sheet, with centre lines where it is symmetric, dimensions, notes, a
    revision table and the title block. Everything on it is measured from the B-rep."""
    s, (w, h) = ctx.s, ctx.size
    d = ctx.scene["drawings"][g["sheet"]]
    facts = ctx.scene["facts"]
    # each sheet slides up over the last one, opaque all the way; only the last fades out
    enter = ramp(t, 0, 0.6, expo)
    last = g["sheet"] == g["of"] - 1
    leave = ramp(t, dur - 0.25, 0.25) if last else 0.0
    a = 1 - leave
    rise = (1 - enter) * h
    if a <= 0:
        return
    sheet_h = 960 * s
    P = sheet_h / A3[1]  # px per sheet mm
    sheet_w = A3[0] * P
    X0 = w / 2 - sheet_w / 2
    Y0 = h / 2 - sheet_h / 2 + rise

    def m(x, y):  # sheet mm (from the top left) -> px
        return (X0 + x * P, Y0 + y * P)

    full = (*m(0, 0), *m(*A3))
    shadow = sheet_shadow(w, h, round(sheet_w), round(sheet_h), round(26 * s))
    put(out, shadow, 0, 14 * s + rise, 0.85 * a)

    def wpx(mm, k):
        return max(k, round(mm * P * k))

    # --- the pre-printed sheet: paper, frame, zones, centring marks
    def paper(dr, fp, k):
        dr.rectangle((*fp(*m(0, 0)), *fp(*m(*A3))), fill=(*PAPER, 255))
        x0, y0, x1, y1 = FRAME
        for major in (False, True):  # a faint grid inside the frame, majors on top
            color = (*(GRID_MAJOR if major else GRID_MINOR), 255)
            step = 25.0 if major else 5.0
            for i in range(1, int((x1 - x0) / step) + 1):
                x = x0 + i * step
                if major or round(x - x0) % 25:
                    dr.line((*fp(*m(x, y0)), *fp(*m(x, y1))), fill=color, width=k)
            for i in range(1, int((y1 - y0) / step) + 1):
                y = y0 + i * step
                if major or round(y - y0) % 25:
                    dr.line((*fp(*m(x0, y)), *fp(*m(x1, y))), fill=color, width=k)
        for bx0, by0, bx1, by1 in TABLES:  # tables and notes sit on clean paper
            dr.rectangle((*fp(*m(bx0, by0)), *fp(*m(bx1, by1))), fill=(*PAPER, 255))
        dr.rectangle((*fp(*m(x0, y0)), *fp(*m(x1, y1))), outline=(*INK, 255), width=wpx(0.7, k))
        for i in range(1, 8):
            x = x0 + (x1 - x0) * i / 8
            for ya, yb in ((y0 - 5, y0), (y1, y1 + 5)):
                dr.line((*fp(*m(x, ya)), *fp(*m(x, yb))), fill=(*INK, 255), width=wpx(THIN_MM, k))
        for i in range(1, 6):
            y = y0 + (y1 - y0) * i / 6
            for xa, xb in ((x0 - 5, x0), (x1, x1 + 5)):
                dr.line((*fp(*m(xa, y)), *fp(*m(xb, y))), fill=(*INK, 255), width=wpx(THIN_MM, k))
        for (xa, ya), (xb, yb) in (  # centring marks
            ((A3[0] / 2, 0), (A3[0] / 2, y0 + 5)),
            ((A3[0] / 2, A3[1]), (A3[0] / 2, y1 - 5)),
            ((0, A3[1] / 2), (x0 + 5, A3[1] / 2)),
            ((A3[0], A3[1] / 2), (x1 - 5, A3[1] / 2)),
        ):
            dr.line((*fp(*m(xa, ya)), *fp(*m(xb, yb))), fill=(*INK, 255), width=wpx(0.7, k))

    crisp(out, full, paper, a)
    x0, y0, x1, y1 = FRAME
    for i in range(8):
        x = x0 + (x1 - x0) * (i + 0.5) / 8
        for y in (y0 - 1.3, y1 + 3.9):
            text(out, *m(x, y), f"{i + 1}", "geist", 3.0 * P, 500, INK, a, anchor="m")
    for i, z in enumerate("ABCDEF"):
        y = y0 + (y1 - y0) * (i + 0.5) / 6 + 1.1
        for x in (x0 - 2.5, x1 + 2.5):
            text(out, *m(x, y), z, "geist", 3.0 * P, 500, INK, a, anchor="m")

    # --- the views at one standard scale (third angle: top above front, right side to its right)
    V = d["views"]
    fb, tb_, sb = V["front"]["box"], V["top"]["box"], V["side"]["box"]
    fw, fh = fb[2] - fb[0], fb[3] - fb[1]
    th, sw = tb_[3] - tb_[1], sb[2] - sb[0]
    gap = 24.0  # sheet mm between views: room for a dimension
    area = (30.0, 22.0, 292.0, 238.0)  # left of the isometric view, above the notes
    sc = fit_scale(fw + sw, fh + th, area[2] - area[0] - gap - 14, area[3] - area[1] - gap - 14)
    tot_w, tot_h = (fw + sw) * sc + gap, (fh + th) * sc + gap
    ox = area[0] + 14 + (area[2] - area[0] - 14 - tot_w) / 2
    oy = area[1] + (area[3] - area[1] - 14 - tot_h) / 2
    place = {
        "top": (ox, oy),
        "front": (ox, oy + th * sc + gap),
        "side": (ox + fw * sc + gap, oy + th * sc + gap),
    }
    ib = V["iso"]["box"]
    iso_area = (300.0, 46.0, 404.0, 150.0)
    sci = fit_scale(
        ib[2] - ib[0], ib[3] - ib[1], iso_area[2] - iso_area[0], iso_area[3] - iso_area[1]
    )
    place["iso"] = (
        iso_area[0] + (iso_area[2] - iso_area[0] - (ib[2] - ib[0]) * sci) / 2,
        iso_area[1] + (iso_area[3] - iso_area[1] - (ib[3] - ib[1]) * sci) / 2,
    )

    def view_map(name):
        k = sci if name == "iso" else sc
        bx, by = V[name]["box"][0], V[name]["box"][3]
        px, py = place[name]
        return lambda x, y: m(px + (x - bx) * k, py + (by - y) * k)

    def view_box(name):
        k = sci if name == "iso" else sc
        b = V[name]["box"]
        px, py = place[name]
        return (*m(px, py), *m(px + (b[2] - b[0]) * k, py + (b[3] - b[1]) * k))

    vis, hid = [], []
    for name in ("front", "top", "side", "iso"):
        mp = view_map(name)
        vis += [[mp(ln[i], ln[i + 1]) for i in range(0, len(ln), 2)] for ln in V[name]["visible"]]
        if name != "iso":  # a pictorial view shows no hidden edges
            hid += [
                [mp(ln[i], ln[i + 1]) for i in range(0, len(ln), 2)] for ln in V[name]["hidden"]
            ]
    plot = ramp(t, 0.3, 2.0, smooth)
    drawn, pen = partial(vis, plot)
    segs = []
    hp = ramp(t, 1.6, 1.0)
    for ln in partial(hid, hp)[0] if hp > 0 else []:
        for dsh in dashes(ln, 3.0 * P, 1.5 * P):
            segs.append((dsh, THIN_MM * P, THIN, 1.0))
    cl = ramp(t, 0.1, 0.5)
    if cl > 0:  # chain centre lines, only where the view really is symmetric
        for name in ("front", "top", "side"):
            bx0, by0, bx1, by1 = view_box(name)
            sym_v, sym_h = V[name]["symmetric"]
            ext = 3 * P
            if sym_v:
                mx = (bx0 + bx1) / 2
                for c in chain([(mx, by0 - ext), (mx, by1 + ext)], P):
                    segs.append((c, THIN_MM * P, THIN, cl))
            if sym_h:
                my = (by0 + by1) / 2
                for c in chain([(bx0 - ext, my), (bx1 + ext, my)], P):
                    segs.append((c, THIN_MM * P, THIN, cl))
    segs += [(ln, THICK_MM * P, INK, 1.0) for ln in drawn]
    lines_layer(out, full, segs, a, sharp=True)
    if pen and plot < 1:
        dot(out, pen[0], pen[1], 1.6 * P, ORANGE, a)

    # --- dimensions (ISO 129: a gap at the outline, arrowheads, the value above the line)
    dp = ramp(t, 2.1, 0.6, smooth) * a
    size = d["size"]
    fbx, sbx = view_box("front"), view_box("side")
    off, gap_px, over = 10 * P, 1.0 * P, 2.0 * P
    dims = [
        ("h", fbx[0], fbx[2], fbx[3], ("Ø" if d["round"] else "") + f"{size[0]:.1f}"),
        ("v", fbx[1], fbx[3], fbx[0], f"{size[2]:.1f}"),
    ]
    if not d["round"]:
        dims.append(("h", sbx[0], sbx[2], sbx[3], f"{size[1]:.1f}"))
    dsegs, heads = [], []
    for kind, p0, p1, edge, _label in dims:
        if kind == "h":
            yl = edge + off
            for x in (p0, p1):
                dsegs.append(([(x, edge + gap_px), (x, yl + over)], THIN_MM * P, INK, 1.0))
            dsegs.append(([(p0, yl), (p1, yl)], THIN_MM * P, INK, 1.0))
            heads += [((p0, yl), (1, 0)), ((p1, yl), (-1, 0))]
        else:
            xl = edge - off
            for y in (p0, p1):
                dsegs.append(([(edge - gap_px, y), (xl - over, y)], THIN_MM * P, INK, 1.0))
            dsegs.append(([(xl, p0), (xl, p1)], THIN_MM * P, INK, 1.0))
            heads += [((xl, p0), (0, 1)), ((xl, p1), (0, -1))]
    tris = []
    for (hx, hy), (dx, dy) in heads:
        L, W = 3.0 * P, 0.5 * P
        tris.append(
            [
                (hx, hy),
                (hx + dx * L - dy * W, hy + dy * L + dx * W),
                (hx + dx * L + dy * W, hy + dy * L - dx * W),
            ]
        )

    def arrowheads(dr, fp, k):
        for tri in tris:
            dr.polygon([fp(*q) for q in tri], fill=(*INK, 255))

    if dp > 0:
        lines_layer(out, full, dsegs, dp, sharp=True)
        crisp(out, full, arrowheads, dp)
        for kind, p0, p1, edge, label in dims:
            if kind == "h":
                text(out, (p0 + p1) / 2, edge + off - 1.2 * P, label, "geist", 4.4 * P, 500, INK, dp, anchor="m")  # fmt: skip
            else:
                rotated_text(out, edge - off - 2.8 * P, (p0 + p1) / 2, label, "geist", 4.4 * P, 500, INK, dp)  # fmt: skip

    # --- captions, notes, revision table, title block (pre-printed: there from the start)
    ix0, _, ix1, iy1 = view_box("iso")
    cap = f"ISOMETRIC VIEW  ({scale_label(sci)})"
    text(out, (ix0 + ix1) / 2, iy1 + 7 * P, cap, "geist", 3.0 * P, 600, INK, a, anchor="m")
    notes = [
        "NOTES",
        "1.  DIMENSIONS IN MILLIMETRES.",
        f"2.  MATERIAL PETG, MASS ≈ {d['mass']:.0f} g (budget.py ESTIMATE).",
        f"3.  FITS A {facts['bed']} mm PRINT BED (NEEDS {d['bed']:.0f} mm).",
        f"4.  B-REP: {d['faces']} FACES, {d['edges']} EDGES. HIDDEN EDGES BY HLR.",
    ]
    for i, line in enumerate(notes):
        size_mm, weight = (3.6, 700) if i == 0 else (3.3, 500)
        text(out, *m(26, 251 + i * 6.6), line, "geist", size_mm * P, weight, INK, a)

    rv = (300.0, 12.0, 408.0, 30.0)  # revision table, top right
    frame_segs = [
        (
            [m(rv[0], rv[1]), m(rv[2], rv[1]), m(rv[2], rv[3]), m(rv[0], rv[3]), m(rv[0], rv[1])],
            THICK_MM * P,
            INK,
            1.0,
        ),
        ([m(rv[0], rv[1] + 7), m(rv[2], rv[1] + 7)], THIN_MM * P, INK, 1.0),
    ]
    for x in (312.0, 376.0):
        frame_segs.append(([m(x, rv[1]), m(x, rv[3])], THIN_MM * P, INK, 1.0))
    for xc, label in ((rv[0], "REV"), (312.0, "DESCRIPTION"), (376.0, "DATE")):
        text(out, *m(xc + 1.5, rv[1] + 5), label, "geist", 2.5 * P, 600, THIN, a)
    for xc, value in ((rv[0], "A"), (312.0, "FIRST ISSUE, FROM CAD"), (376.0, d["date"])):
        text(out, *m(xc + 1.5, rv[3] - 3.2), value, "geist", 2.9 * P, 500, INK, a)

    tb = (230.0, 223.0, 410.0, 287.0)  # title block (ISO 7200 style), bottom right
    rows = [223.0, 236.0, 252.0, 263.0, 275.0, 287.0]
    cells = [  # (x0, x1, row, label, value, value size mm, bold)
        (230, 290, 0, "OWNER", "HORIZON ARM", 4.2, True),
        (290, 350, 0, "DOCUMENT TYPE", "DETAIL DRAWING", 3.2, False),
        (350, 410, 0, "DOCUMENT STATUS", "GENERATED FROM CAD", 3.0, False),
        (230, 410, 1, "TITLE", d["name"], 6.0, True),
        (230, 300, 2, "DRAWING NO.", d["no"], 3.6, True),
        (300, 322, 2, "REV", "A", 3.6, True),
        (322, 366, 2, "DATE OF ISSUE", d["date"], 3.2, False),
        (366, 410, 2, "SHEET", f"{g['sheet'] + 1} / {g['of']}", 3.6, False),
        (230, 270, 3, "MATERIAL", "PETG", 3.4, True),
        (270, 306, 3, "MASS", f"≈ {d['mass']:.0f} g", 3.4, False),
        (306, 336, 3, "SCALE", scale_label(sc), 3.4, True),
        (336, 358, 3, "SIZE", "A3", 3.4, False),
        (358, 410, 3, "PROJECTION", "", 3.0, False),
        (230, 330, 4, "SOURCE", f"cad/{d['module']}.py · printed()", 3.0, False),
        (330, 410, 4, "CREATED WITH", "build123d 0.13.0", 3.0, False),
    ]
    frame_segs.append(
        (
            [m(tb[0], tb[1]), m(tb[2], tb[1]), m(tb[2], tb[3]), m(tb[0], tb[3]), m(tb[0], tb[1])],
            0.7 * P,
            INK,
            1.0,
        )
    )
    for r in rows[1:-1]:
        frame_segs.append(([m(tb[0], r), m(tb[2], r)], THIN_MM * P, INK, 1.0))
    for c0, _c1, r, *_ in cells:
        if c0 > tb[0]:
            frame_segs.append(([m(c0, rows[r]), m(c0, rows[r + 1])], THIN_MM * P, INK, 1.0))
    # the third-angle projection symbol: a truncated cone, its end view on the right
    c0, r = 358, 3
    cy = (rows[r] + rows[r + 1]) / 2 + 1.0
    cx = c0 + 18
    cone = [m(cx - 9, cy - 3.2), m(cx - 1, cy - 1.8), m(cx - 1, cy + 1.8), m(cx - 9, cy + 3.2)]
    frame_segs.append((cone + [cone[0]], THIN_MM * P * 1.6, INK, 1.0))
    for rr in (1.8, 3.2):
        ring_pts = [
            m(cx + 7 + rr * math.cos(u), cy + rr * math.sin(u))
            for u in np.linspace(0, 2 * math.pi, 48)
        ]
        frame_segs.append((ring_pts, THIN_MM * P * 1.6, INK, 1.0))
    for c in chain([m(cx - 11, cy), m(cx + 12, cy)], P * 0.45):
        frame_segs.append((c, THIN_MM * P, THIN, 1.0))
    lines_layer(out, full, frame_segs, a, sharp=True)
    for c0, _c1, r, label, value, size_mm, bold in cells:
        text(out, *m(c0 + 1.5, rows[r] + 3.2), label, "geist", 2.3 * P, 600, THIN, a)
        base = rows[r + 1] - (3.0 if size_mm > 4 else 2.3)
        if label == "OWNER":
            rect(out, *m(c0 + 1.5, base - 2.2), *m(c0 + 5.5, base - 1.5), ORANGE, a)
            text(out, *m(c0 + 7, base), value, "display", size_mm * 0.8 * P, 600, INK, a)
        elif value:
            color = ORANGE if label == "TITLE" else INK
            text(
                out, *m(c0 + 1.5, base), value, "geist", size_mm * P, 700 if bold else 500, color, a
            )


def style_status(out, g, t, dur, f, ctx):
    s, (w, h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.4)
    a = ramp(t, 0, 0.4) * (1 - e)
    label = decode(g["text"], ramp(t, 0.1, 0.8, smooth), f)
    tw = width(g["text"], "mono", round(17 * s), 600, 3 * s)
    cx, y = w / 2, h - 120 * s
    panel(out, cx - tw / 2 - 44 * s, y - 30 * s, cx + tw / 2 + 24 * s, y + 16 * s, s, a)
    blink = 0.6 + 0.4 * math.cos(t * 6)
    dot(out, cx - tw / 2 - 22 * s, y - 7 * s, 5 * s, ORANGE, a * blink)
    text(out, cx - tw / 2, y, label, "mono", 17 * s, 600, WHITE, a, tracking=3 * s)


def piece_info(ctx, pid):
    p = next(p for p in ctx.scene["pieces"] if p["id"] == pid)
    names = {"K": "KING", "Q": "QUEEN", "R": "ROOK", "B": "BISHOP", "N": "KNIGHT", "P": "PAWN"}
    return f"{p['color'].upper()} {names[p['kind']]}"


def slot_name(slot):
    m = re.fullmatch(r"cap([LR])(\d+)", slot)
    if m:
        return f"FAN POCKET {m.group(1)}{m.group(2)}"
    m = re.fullmatch(r"rail([LR])(\d+)", slot)
    return f"RAIL SLOT {m.group(1)}{m.group(2)}" if m else slot.upper()


def style_capture(out, g, t, dur, f, ctx):
    """Brackets on the captured piece as the arm carries it off, where it is going, and
    STORED once the magnet lets go in the pocket."""
    s = ctx.s
    e = exit_(t, dur, 0.4)
    a = ramp(t, 0, 0.4) * (1 - e)
    event = next(
        ev
        for ev in ctx.scene["events"]
        if ev["move"] == g["move"] and ev["kind"] == "drop" and ev["taken"]
    )
    game_t = ctx.scene["tracks"]["game"][f]
    spec = {"track": f"piece:{g['piece']}", "off": [0, 0, 0]}
    base = ctx.points.at(spec, [f])[0]
    pts, depth = ctx.screen(np.stack([base, base + np.array([0, 0, 0.05])]), f)
    if (depth <= 0).any():
        return
    bot, top = pts
    half = max(26 * s, abs(bot[1] - top[1]) * 0.7)
    cx, cy = (bot + top) / 2
    box = (cx - half, cy - half, cx + half, cy + half)
    stored = game_t >= event["t"]
    color = ORANGE if not stored else WHITE
    lock = ramp(t, 0, 0.5, expo)
    pad = (1 - lock) * 40 * s
    corners(
        out, (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad), s, color, a, arm=14, w=2.2
    )
    lx, ly = box[2] + 26 * s, max(box[1] + 6 * s, 110 * s)
    lx = min(lx, ctx.size[0] - 380 * s)
    polyline(out, [(box[2], box[1] + 10 * s), (lx - 18 * s, ly + 30 * s)], 1.4 * s, WHITE, 0.7 * a)
    panel(out, lx - 18 * s, ly - 34 * s, lx + 330 * s, ly + 112 * s, s, a)
    text(out, lx, ly, "CAPTURE", "mono", 17 * s, 700, ORANGE, a, tracking=4 * s)
    text(
        out,
        lx,
        ly + 36 * s,
        decode(piece_info(ctx, g["piece"]), ramp(t, 0.1, 0.6, smooth), f),
        "mono",
        26 * s,
        700,
        WHITE,
        a,
    )
    text(out, lx, ly + 68 * s, f"→ {slot_name(event['taken'])}", "mono", 20 * s, 500, SOFT, a)
    if stored:
        q = clamp((game_t - event["t"]) / 0.4)
        tw = width("STORED", "mono", round(15 * s), 700, 3 * s)
        rect(out, lx + 230 * s, ly - 18 * s, lx + 242 * s + tw, ly + 8 * s, ORANGE, a * q)
        text(
            out,
            lx + 236 * s,
            ly + 1 * s,
            "STORED",
            "mono",
            15 * s,
            700,
            (20, 12, 6),
            a * q,
            tracking=3 * s,
        )


def human_events(ctx, f0, f1):
    return [
        ev
        for ev in ctx.scene["events"]
        if ev["kind"] == "human" and ev["frame"] is not None and f0 <= ev["frame"] < f1
    ]


def style_timelapse(out, g, t, dur, f, ctx):
    """TIME-LAPSE ×N and the game clock; the robot camera's flash on each human move."""
    s, (w, h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.3)
    a = ramp(t, 0, 0.3) * (1 - e)
    game = ctx.scene["tracks"]["game"]
    rate = (game[min(f + 1, len(game) - 1)] - game[max(f - 1, 0)]) / 2 * ctx.fps
    m = 70 * s
    x, y = m, m + 30 * s
    blink = 0.5 + 0.5 * math.cos(t * 7)
    dot(out, x + 8 * s, y - 8 * s, 6 * s, ORANGE, a * blink)
    text(out, x + 26 * s, y, "TIME-LAPSE", "mono", 18 * s, 700, WHITE, a, tracking=4 * s)
    text(out, x + 26 * s, y + 42 * s, f"×{rate:.1f}", "mono", 34 * s, 700, ORANGE, a)
    clock = game[f]
    text(
        out,
        x + 26 * s,
        y + 74 * s,
        f"GAME  {int(clock // 60):02d}:{clock % 60:04.1f}",
        "mono",
        16 * s,
        500,
        SOFT,
        a,
        tracking=2 * s,
    )
    first = f - round(t * ctx.fps)
    for ev in human_events(ctx, first - 2, first + round(dur * ctx.fps)):
        u = (f - ev["frame"]) / ctx.fps
        if -0.05 <= u < 0.18:  # the flash
            rect(out, 0, 0, w, h, (255, 255, 255), 0.55 * (1 - clamp(u / 0.18)))
        if 0 <= u < 1.4:
            q = ramp(u, 0, 0.2) * (1 - ramp(u, 1.1, 0.3))
            text(
                out,
                w / 2,
                h - 130 * s,
                "MOVE DETECTED",
                "mono",
                15 * s,
                700,
                ORANGE,
                q,
                tracking=4 * s,
                anchor="m",
            )
            text(
                out,
                w / 2,
                h - 92 * s,
                ev["move"][:2] + " → " + ev["move"][2:],
                "mono",
                30 * s,
                700,
                WHITE,
                q,
                anchor="m",
            )
        if ev.get("victim") and 0 <= u < 1.9:  # a capture: where the taken piece went
            q = ramp(u, 0.1, 0.25) * (1 - ramp(u, 1.5, 0.4))
            slot_callout(out, ctx, f, ev, q, (w / 2, h - 52 * s))


KINDS = {"K": "KING", "Q": "QUEEN", "R": "ROOK", "B": "BISHOP", "N": "KNIGHT", "P": "PAWN"}


def victim_name(ev):
    v = ev["victim"]
    return f"{v['color'].upper()} {KINDS[v['kind']]}"


def slot_callout(out, ctx, f, ev, q, line_at=None):
    """Brackets on the storage slot a captured piece went to, a leader, and (at
    line_at, centred) the line CAPTURED · WHITE ROOK → RAIL SLOT L1."""
    if q <= 0:
        return
    s = ctx.s
    box = square_box(ctx, f, ev["taken"], grow=1.15)
    pad = (1 - clamp(q * 1.5)) * 30 * s
    brackets(out, (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad), s, ORANGE, q, w=2.6)
    pulse = (q * 2) % 1
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    ring(out, cx, cy, (box[2] - box[0]) * (0.6 + 0.5 * pulse), 1.4 * s, ORANGE, q * (1 - pulse))
    label = f"CAPTURED  ·  {victim_name(ev)}  →  {slot_name(ev['taken'])}"
    if line_at:
        x, y = line_at
        tw = width(label, "mono", round(19 * s), 700, 2 * s)
        rect(out, x - tw / 2 - 14 * s, y - 24 * s, x + tw / 2 + 14 * s, y + 10 * s, ORANGE, q)
        text(out, x, y, label, "mono", 19 * s, 700, (20, 12, 6), q, tracking=2 * s, anchor="m")
    else:
        lx, ly = box[2] + 22 * s, cy
        tw = width(label, "mono", round(17 * s), 700, 2 * s)
        panel(out, lx - 12 * s, ly - 18 * s, lx + tw + 12 * s, ly + 16 * s, s, q)
        text(out, lx, ly + 6 * s, label, "mono", 17 * s, 700, ORANGE, q, tracking=2 * s)


def style_detect(out, g, t, dur, f, ctx):
    """The robot's camera sees the human move (g["move"]): it waits, the frame flashes,
    the move is boxed, and a capture is followed to its rail slot."""
    s, (w, h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.3)
    a = ramp(t, 0, 0.3) * (1 - e)
    ev = next(x for x in ctx.scene["events"] if x["kind"] == "human" and x["move"] == g["move"])
    first = f - round(t * ctx.fps)
    t_snap = (ev["frame"] - first) / ctx.fps if ev["frame"] is not None else dur
    after = t - t_snap
    m = 44 * s
    corners(out, (m, m, w - m, h - m), s, WHITE, 0.6 * a)
    blink = 0.5 + 0.5 * math.cos(t * 7)
    dot(out, m + 26 * s, m + 36 * s, 6 * s, RED_DOT, a * blink)
    text(
        out,
        m + 42 * s,
        m + 42 * s,
        "REC   CAM 01   OVERHEAD",
        "mono",
        16 * s,
        600,
        WHITE,
        a,
        tracking=3 * s,
    )
    text(out, w - m - 22 * s, m + 42 * s, f"F {f + 1:04d}", "mono", 16 * s, 500, DIM, a, anchor="r")
    if after < 0:
        p = 0.5 + 0.5 * math.cos(t * 5)
        text(
            out,
            m + 26 * s,
            h - m - 34 * s,
            "WAITING FOR THE HUMAN",
            "mono",
            18 * s,
            700,
            SOFT,
            a * p,
            tracking=3 * s,
        )
        return
    if after < 0.2:  # the shutter
        rect(out, 0, 0, w, h, (255, 255, 255), 0.6 * (1 - after / 0.2))
    q = ramp(after, 0.1, 0.35) * (1 - e)
    src, dst = ev["move"][:2], ev["move"][2:]
    b0, b1 = square_box(ctx, f, src), square_box(ctx, f, dst)
    dashed(out, b0, s, WHITE, 0.8 * q)
    brackets(out, b1, s, ORANGE, q)
    c0 = ((b0[0] + b0[2]) / 2, (b0[1] + b0[3]) / 2)
    c1 = ((b1[0] + b1[2]) / 2, (b1[1] + b1[3]) / 2)
    grow = ramp(after, 0.2, 0.5, smooth)
    polyline(
        out, [c0, (c0[0] + (c1[0] - c0[0]) * grow, c0[1] + (c1[1] - c0[1]) * grow)], 2 * s, WHITE, q
    )
    text(
        out,
        m + 26 * s,
        h - m - 74 * s,
        "MOVE DETECTED",
        "mono",
        16 * s,
        700,
        ORANGE,
        q,
        tracking=4 * s,
    )
    text(
        out,
        m + 26 * s,
        h - m - 30 * s,
        decode(g["text"], ramp(after, 0.2, 0.5, smooth), f),
        "mono",
        38 * s,
        700,
        WHITE,
        q,
    )
    if ev.get("victim"):
        slot_callout(out, ctx, f, ev, ramp(after, 0.5, 0.4) * (1 - e))


def style_movelog(out, g, t, dur, f, ctx):
    """The move list since move 13, top right; moves appear as they are played."""
    s, (w, _h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.4)
    a = ramp(t, 0, 0.5) * (1 - e)
    sans = ctx.scene.get("moves", [])
    game_t = ctx.scene["tracks"]["game"][f]
    done = []
    for i, (who, uci, num, san) in enumerate(sans):
        evs = [ev for ev in ctx.scene["events"] if ev["move"] == uci and ev["who"] == who]
        if evs and game_t >= evs[-1]["t"]:
            done.append((num, san, evs[-1]["t"]))
    shown = done[-5:]
    taken = {"arm": [], "human": []}  # the captured pieces so far, by who took them
    for ev in ctx.scene["events"]:
        if (
            ev.get("victim")
            and game_t >= ev["t"]
            and ev["taken"] not in [x[0] for x in taken[ev["who"]]]
        ):
            taken[ev["who"]].append((ev["taken"], ev["victim"]["kind"]))
    x1, y0 = w - 104 * s, 104 * s
    x0 = x1 - 330 * s
    height = 70 * s + max(1, len(shown)) * 44 * s + 92 * s
    panel(out, x0, y0, x1, y0 + height, s, a)
    text(
        out,
        x0 + 24 * s,
        y0 + 38 * s,
        "THE OPERA GAME  ·  1858",
        "mono",
        13 * s,
        600,
        DIM,
        a,
        tracking=3 * s,
    )
    for i, (num, san, t_ev) in enumerate(shown):
        y = y0 + 84 * s + i * 44 * s
        p = clamp((game_t - t_ev) / 0.5 + 0.0) if i == len(shown) - 1 else 1.0
        current = i == len(shown) - 1
        la = a * (0.4 + 0.6 * p) * (1.0 if current else 0.6)
        text(out, x0 + 26 * s, y, num, "mono", 20 * s, 400, DIM, la)
        mw = text(
            out,
            x0 + 110 * s,
            y,
            decode(san, p, f + i),
            "mono",
            26 * s,
            700,
            WHITE if current else SOFT,
            la,
        )
        if "x" in san:
            text(
                out,
                x0 + 122 * s + mw,
                y,
                "CAPTURE",
                "mono",
                12 * s,
                700,
                ORANGE,
                la,
                tracking=2 * s,
            )
        if current:
            rect(out, x0, y - 26 * s, x0 + 3 * s, y + 6 * s, ORANGE, a)
    yt = y0 + 70 * s + max(1, len(shown)) * 44 * s + 10 * s
    rect(out, x0 + 20 * s, yt, x1 - 20 * s, yt + 1 * s, (255, 255, 255), 0.15 * a)
    for i, (who, label) in enumerate((("arm", "HORIZON TOOK"), ("human", "HUMAN TOOK"))):
        y = yt + 34 * s + i * 32 * s
        text(out, x0 + 26 * s, y, label, "mono", 13 * s, 700, DIM, a, tracking=2 * s)
        pieces = "  ".join(KINDS[k] for _, k in taken[who]) or "–"
        text(
            out,
            x0 + 156 * s,
            y,
            pieces,
            "mono",
            13 * s,
            700,
            ORANGE if taken[who] else DIM,
            a,
            tracking=1 * s,
        )


def style_specline(out, g, t, dur, f, ctx):
    s, (_w, h) = ctx.s, ctx.size
    facts = ctx.scene["facts"]
    a = ramp(t, 0, 0.8, smooth)
    line = (
        f"build123d  ·  {facts['printed']} printed parts  ·  {facts['edges']} B-rep edges  ·  "
        f"{facts['targets']}/{facts['targets']} targets in reach"
    )
    shown = decode(line, ramp(t, 0, 1.4, smooth), f)
    text(out, 128 * s, h - 110 * s, shown, "mono", 16 * s, 500, SOFT, a, tracking=2 * s)


STYLES = {
    "code": style_code,
    "viewport": style_viewport,
    "axes": style_axes,
    "balloons": style_balloons,
    "bom": style_bom,
    "sheet": style_sheet,
    "status": style_status,
    "capture": style_capture,
    "timelapse": style_timelapse,
    "movelog": style_movelog,
    "detect": style_detect,
    "specline": style_specline,
}
