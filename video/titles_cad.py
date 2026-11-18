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

import numpy as np

from titles import (
    DIM,
    HOT,
    ORANGE,
    SOFT,
    WHITE,
    aa,
    cameras,
    clamp,
    decode,
    dot,
    exit_,
    expo,
    panel,
    polyline,
    ramp,
    rect,
    ring,
    shade,
    smooth,
    text,
    width,
    words_rise,
)

NAVY = (10, 16, 28)
GHOST = (120, 128, 140)


# --- Helpers -------------------------------------------------------------------------------


def corners(out, box, s, color, alpha, arm=26, w=1.6):
    x0, y0, x1, y1 = box
    a = arm * s
    for cx, cy, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        polyline(out, [(cx + dx * a, cy), (cx, cy), (cx, cy + dy * a)], w * s, color, alpha)


def lines_layer(out, box, segments, alpha, ss=2):
    """Many polylines on one antialiased patch: [(pts, width px, colour, alpha), ...]."""

    def draw(d, f, k):
        for pts, w, color, a in segments:
            if len(pts) >= 2 and a > 0.01:
                d.line(
                    [f(*p) for p in pts],
                    fill=(*color, round(255 * clamp(a))),
                    width=max(1, round(w * k)),
                )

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
    them, then the claim underneath."""
    s, (_w, _h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.6)
    rows = ctx.scene.get("code", [])
    x0, y0 = 120 * s, 250 * s
    x1 = x0 + 1180 * s
    line_h = 52 * s
    y1 = y0 + 92 * s + line_h * len(rows) + 20 * s
    a = ramp(t, 0, 0.5, smooth) * (1 - e)
    shade(out, s, 700, 520, 900, 420, 0.55, a)
    panel(out, x0, y0, x1, y1, s, a)
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        dot(out, x0 + (28 + 22 * i) * s, y0 + 30 * s, 6 * s, c, a * 0.8)
    text(out, x0 + 110 * s, y0 + 37 * s, g["sub"], "mono", 18 * s, 500, SOFT, a, tracking=1 * s)
    rect(out, x0, y0 + 58 * s, x1, y0 + 59 * s, (255, 255, 255), a * 0.08)
    typed = (t - 0.4) * 46  # characters per second
    for i, (number, src, value) in enumerate(rows):
        y = y0 + 110 * s + i * line_h
        code, _, _comment = src.partition("  #")
        shown = code[: max(0, int(typed))]
        typed -= len(code) + 6
        if not shown:
            break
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
                typed_at = 0.4 + sum(len(r[1].partition("  #")[0]) + 6 for r in rows[: i + 1]) / 46
                p = ramp(t, typed_at, 0.5)  # a derived value, evaluated
                text(out, x1 - 40 * s, y, f"= {value}", "mono", 25 * s, 700, HOT, a * p, anchor="r")
        elif (t * 2.2) % 1 < 0.6:  # the caret
            rect(out, xx + 2 * s, y - 22 * s, xx + 14 * s, y + 4 * s, ORANGE, a)
    done = 0.4 + sum(len(r[1].partition("  #")[0]) + 6 for r in rows) / 46
    words_rise(
        out, x0, y1 + 92 * s, g["text"], "sans", 50 * s, 600, WHITE, t, done + 0.2, 0.06, s, leave=e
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
        p = smooth((t - p0) / (p1 - p0))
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


def style_sheet(out, g, t, dur, f, ctx):
    """A manufacturing drawing of one printed body, plotted from its hidden-line views."""
    s, (w, h) = ctx.s, ctx.size
    d = ctx.scene["drawings"][g["sheet"]]
    e = exit_(t, dur, 0.45)
    enter = ramp(t, 0, 0.6, expo)
    a = enter * (1 - e)
    if a <= 0:
        return
    grow = 0.96 + 0.04 * enter
    cx, cy = w / 2, h / 2 + (1 - enter) * 30 * s
    hw, hh = 800 * s * grow, 450 * s * grow
    x0, y0, x1, y1 = cx - hw, cy - hh, cx + hw, cy + hh
    shade(out, s, 960, 540, 1100, 650, 0.5, a)

    def sheet(dr, fp, k):
        dr.rectangle((*fp(x0, y0), *fp(x1, y1)), fill=(*NAVY, 238))
        step = 40 * s
        gx = x0 + step
        while gx < x1:
            dr.line((*fp(gx, y0), *fp(gx, y1)), fill=(255, 255, 255, 6), width=1)
            gx += step
        gy = y0 + step
        while gy < y1:
            dr.line((*fp(x0, gy), *fp(x1, gy)), fill=(255, 255, 255, 6), width=1)
            gy += step
        for inset, wd in ((14 * s, 1.0), (24 * s, 2.0)):
            dr.rectangle(
                (*fp(x0 + inset, y0 + inset), *fp(x1 - inset, y1 - inset)),
                outline=(*WHITE, 150 if wd > 1 else 70),
                width=max(1, round(wd * s * k)),
            )

    aa(out, (x0, y0, x1, y1), sheet, a, ss=1)
    # zone marks
    for i in range(8):
        zx = x0 + 24 * s + (x1 - x0 - 48 * s) * (i + 0.5) / 8
        text(out, zx, y0 + 21 * s, f"{i + 1}", "mono", 10 * s, 500, DIM, a, anchor="m")
        text(out, zx, y1 - 9 * s, f"{i + 1}", "mono", 10 * s, 500, DIM, a, anchor="m")
    for i, z in enumerate("ABCD"):
        zy = y0 + 24 * s + (y1 - y0 - 48 * s) * (i + 0.5) / 4 + 4 * s
        text(out, x0 + 19 * s, zy, z, "mono", 10 * s, 500, DIM, a, anchor="m")
        text(out, x1 - 19 * s, zy, z, "mono", 10 * s, 500, DIM, a, anchor="m")

    # Layout, third-angle: top above front, right side to the right of front.
    V = d["views"]
    fb, tb, sb = V["front"]["box"], V["top"]["box"], V["side"]["box"]
    fw, fh = fb[2] - fb[0], fb[3] - fb[1]
    th, sw = tb[3] - tb[1], sb[2] - sb[0]
    area = (x0 + 70 * s, y0 + 80 * s, x1 - 640 * s, y1 - 80 * s)
    gap = 110 * s
    k = min((area[2] - area[0] - gap) / (fw + sw), (area[3] - area[1] - gap) / (fh + th))
    k = min(k, 9.0 * s)
    total_w, total_h = (fw + sw) * k + gap, (fh + th) * k + gap
    ox = area[0] + (area[2] - area[0] - total_w) / 2
    oy = area[1] + (area[3] - area[1] - total_h) / 2
    places = {  # screen top-left of each view's box
        "top": (ox, oy),
        "front": (ox, oy + th * k + gap),
        "side": (ox + fw * k + gap, oy + th * k + gap),
    }

    # the isometric view, top right above the title block, at its own scale
    ib = V["iso"]["box"]
    iso_area = (x1 - 600 * s, y0 + 70 * s, x1 - 50 * s, y1 - 340 * s)
    ki = min(
        (iso_area[2] - iso_area[0]) / (ib[2] - ib[0]), (iso_area[3] - iso_area[1]) / (ib[3] - ib[1])
    )
    places["iso"] = (
        iso_area[0] + (iso_area[2] - iso_area[0] - (ib[2] - ib[0]) * ki) / 2,
        iso_area[1] + (iso_area[3] - iso_area[1] - (ib[3] - ib[1]) * ki) / 2,
    )

    def mapper(name):
        kk = ki if name == "iso" else k
        bx, by = V[name]["box"][0], V[name]["box"][3]
        px, py = places[name]
        return lambda x, y: (px + (x - bx) * kk, py + (by - y) * kk)

    vis, hid = [], []
    for name in ("front", "top", "side", "iso"):
        m = mapper(name)
        vis += [[m(ln[i], ln[i + 1]) for i in range(0, len(ln), 2)] for ln in V[name]["visible"]]
        if name != "iso":  # the pictorial view shows no hidden lines
            hid += [[m(ln[i], ln[i + 1]) for i in range(0, len(ln), 2)] for ln in V[name]["hidden"]]
    plot = ramp(t, 0.35, 2.2, smooth)
    drawn, pen = partial(vis, plot)
    segs = []
    hp = ramp(t, 1.7, 1.2)
    if hp > 0:
        for ln in partial(hid, hp)[0]:
            for dsh in dashes(ln, 5 * s, 4 * s):
                segs.append((dsh, 1.0 * s, GHOST, 0.75))
    # centre lines through each view
    cl = ramp(t, 0.2, 0.6)
    for name in ("front", "top", "side"):
        px, py = places[name]
        bw = (V[name]["box"][2] - V[name]["box"][0]) * k
        bh = (V[name]["box"][3] - V[name]["box"][1]) * k
        mx, my = px + bw / 2, py + bh / 2
        for ln in (
            [(px - 16 * s, my), (px + bw + 16 * s, my)],
            [(mx, py - 16 * s), (mx, py + bh + 16 * s)],
        ):
            for dsh in dashes(ln, 18 * s * cl + 0.1, 5 * s):
                segs.append((dsh, 1.0 * s, ORANGE, 0.35))
    segs += [(ln, 1.6 * s, WHITE, 0.95) for ln in drawn]
    lines_layer(out, (x0, y0, x1, y1), segs, a)
    if pen and plot < 1:
        dot(out, pen[0], pen[1], 7 * s, HOT, 0.35 * a)
        dot(out, pen[0], pen[1], 2.5 * s, (255, 255, 255), a)

    # overall dimensions: the front view's width and height, the side view's depth
    dims = ramp(t, 2.2, 0.8, smooth)
    size = d["size"]

    def dimension(p0, p1, label, normal):
        if dims <= 0:
            return
        n = np.asarray(normal, float)
        A, B = np.asarray(p0) + n * 26 * s, np.asarray(p1) + n * 26 * s
        mid = (A + B) / 2
        A2, B2 = mid + (A - mid) * dims, mid + (B - mid) * dims
        for P0, Q0 in ((p0, A), (p1, B)):
            polyline(
                out,
                [np.asarray(P0) + n * 5 * s, np.asarray(Q0) + n * 8 * s],
                1.0 * s,
                SOFT,
                0.7 * a,
            )
        polyline(out, [A2, B2], 1.4 * s, ORANGE, a)
        for tip, back in ((A2, mid), (B2, mid)):
            dvec = (tip - back) / (np.linalg.norm(tip - back) or 1)
            side = np.array([-dvec[1], dvec[0]])
            pts = [
                tuple(tip),
                tuple(tip - dvec * 11 * s + side * 3.5 * s),
                tuple(tip - dvec * 11 * s - side * 3.5 * s),
            ]
            polyline(out, pts, 1.4 * s, ORANGE, a * dims, closed=True)
        lbl = mid + n * 16 * s
        tw = width(label, "mono", round(16 * s), 700)
        rect(
            out,
            lbl[0] - tw / 2 - 5 * s,
            lbl[1] - 14 * s,
            lbl[0] + tw / 2 + 5 * s,
            lbl[1] + 8 * s,
            NAVY,
            a * dims,
        )
        text(out, lbl[0], lbl[1] + 5 * s, label, "mono", 16 * s, 700, HOT, a * dims, anchor="m")

    fx, fy = places["front"]
    dimension((fx, fy + fh * k), (fx + fw * k, fy + fh * k), f"{size[0]:.1f}", (0, 1))
    dimension((fx, fy), (fx, fy + fh * k), f"{size[2]:.1f}", (-1, 0))
    sx, sy = places["side"]
    dimension((sx, sy + fh * k), (sx + sw * k, sy + fh * k), f"{size[1]:.1f}", (0, 1))
    for name, label in (
        ("top", "TOP"),
        ("front", "FRONT"),
        ("side", "RIGHT"),
        ("iso", "ISOMETRIC"),
    ):
        px, py = places[name]
        text(out, px, py - 14 * s, label, "mono", 12 * s, 600, DIM, a * cl, tracking=3 * s)

    # title block, bottom right
    tb_x0, tb_y0 = x1 - 600 * s, y1 - 300 * s
    tb_x1, tb_y1 = x1 - 34 * s, y1 - 34 * s
    tp = ramp(t, 0.5, 0.6)
    rows = [
        ("PART", d["name"]),
        ("NO.", f"{d['no']}   ·   SHEET {g['sheet'] + 1} OF {g['of']}"),
        ("SOURCE", f"cad/{d['module']}.py  ·  printed()"),
        ("MATERIAL", f"PETG  ·  ≈{d['mass']:.0f} g"),
        ("ENVELOPE", "{:.1f} × {:.1f} × {:.1f} mm".format(*size)),
        ("PRINT BED", f"needs {d['bed']:.0f} mm  ·  fits {ctx.scene['facts']['bed']}"),
        ("B-REP", f"{d['faces']} faces  ·  {d['edges']} edges"),
        ("DRAWN", "build123d 0.13.0  ·  HLR"),
    ]
    rh = (tb_y1 - tb_y0) / len(rows)
    segs = [
        (
            [(tb_x0, tb_y0), (tb_x1, tb_y0), (tb_x1, tb_y1), (tb_x0, tb_y1), (tb_x0, tb_y0)],
            1.6 * s,
            WHITE,
            0.7,
        )
    ]
    segs += [([(tb_x0 + 150 * s, tb_y0), (tb_x0 + 150 * s, tb_y1)], 1.0 * s, WHITE, 0.35)]
    for i in range(1, len(rows)):
        yy = tb_y0 + i * rh
        segs.append(([(tb_x0, yy), (tb_x1, yy)], 1.0 * s, WHITE, 0.25))
    lines_layer(out, (tb_x0 - 4, tb_y0 - 4, tb_x1 + 4, tb_y1 + 4), segs, a * tp)
    for i, (key, val) in enumerate(rows):
        yy = tb_y0 + i * rh + rh * 0.66
        q = ramp(t, 0.6 + 0.08 * i, 0.5, smooth) * a
        text(out, tb_x0 + 14 * s, yy, key, "mono", 12 * s, 600, DIM, q, tracking=2 * s)
        big = i == 0
        text(
            out, tb_x0 + 166 * s, yy + (2 * s if big else 0), decode(val, ramp(t, 0.6 + 0.08 * i, 0.7, smooth), f + i),
            "mono", (19 if big else 15) * s, 700 if big else 500, ORANGE if big else WHITE, q,
        )  # fmt: skip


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
    if not done:
        done = []
    shown = done[-5:]
    x1, y0 = w - 104 * s, 104 * s
    x0 = x1 - 330 * s
    height = 70 * s + max(1, len(shown)) * 44 * s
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
    "specline": style_specline,
}
