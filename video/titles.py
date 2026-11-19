"""The film's motion graphics: every title, callout and HUD, as transparent PNG frames.

    uv run video/titles.py [--quality preview|final] [--at F,F,...]

Reads the graphics from the film's scene.json (export_scene.py fills in the numbers
and resolves the points they pin to) and writes <build>/titles/<quality>/ (build is
video/build/ for the launch film, video/build/<name>/ for another; see film.py):
    <n>_<shot>/####.png   one graphic's frames (RGBA)
    index.json            where each one starts in the film, for edit.py
--at renders only those film frames, composited over the stills (make.py stills).

Graphics that point at the scene (pins, the board grid in the robot's view, the ring
round the king) project 3D points with the same cameras Blender renders (cameras.py).
The 3D render does not need redoing when only the graphics change.

The type: Unbounded (the wordmark and CHECKMATE), Manrope (headlines), JetBrains Mono
(tags, numbers, HUD), Playfair Display Italic (the 1858 chapter); the other films use
Geist, Geist Mono and Instrument Serif. All are in fonts/ under the SIL OFL. Sizes and positions below are in pixels of a 1920x1080 frame.
The styles of the other films (dimension lines, the reach map, path traces, ...) are
in titles_films.py.
"""

import argparse
import itertools
import json
import math
import os
import random
import shutil
import sys
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cameras
import film

FILM = film.current()
FONTS = {
    "display": "Unbounded.ttf",
    "sans": "Manrope.ttf",
    "mono": "JetBrainsMono.ttf",
    "serif": "PlayfairDisplay-Italic.ttf",
    # the other films (titles_films.py)
    "geist": "Geist.ttf",
    "gmono": "GeistMono.ttf",
    "iserif": "InstrumentSerif.ttf",
    "iserif-i": "InstrumentSerif-Italic.ttf",
}
WHITE = (247, 245, 240)
SOFT = (216, 219, 225)
DIM = (150, 156, 166)
ORANGE = (255, 106, 19)  # config.ACCENT
HOT = (255, 184, 110)
RED = (255, 64, 36)
GLYPHS = "ABCDEFGHJKLMNPQRSTUVWXYZ0123456789#/<>+="


# --- Timing ------------------------------------------------------------------------------


def clamp(u):
    return min(1.0, max(0.0, u))


def smooth(u):
    u = clamp(u)
    return u * u * u * (10 - 15 * u + 6 * u * u)


def expo(u):
    """Fast out, long settle: the house curve for things arriving."""
    u = clamp(u)
    return 1.0 if u >= 1 else 1 - 2 ** (-10 * u)


def back(u, k=1.6):
    """Overshoots a little, then settles."""
    u = clamp(u) - 1
    return 1 + (k + 1) * u**3 + k * u**2


def ramp(t, start, length, curve=expo):
    return curve((t - start) / length) if length > 0 else float(t >= start)


def exit_(t, dur, length=0.55):
    """0 until the last `length` seconds, then 0..1."""
    return smooth((t - (dur - length)) / length)


# --- Type --------------------------------------------------------------------------------


@lru_cache(maxsize=512)
def font(family, px, weight):
    f = ImageFont.truetype(str(HERE / "fonts" / FONTS[family]), max(6, px))
    try:
        f.set_variation_by_axes([weight])
    except (OSError, ValueError):
        pass
    return f


def width(text, family, px, weight, tracking=0.0):
    f = font(family, px, weight)
    if not tracking:
        return f.getlength(text)
    return sum(f.getlength(c) for c in text) + tracking * (len(text) - 1)


@lru_cache(maxsize=8192)
def sprite(text, family, px, weight, color, tracking=0.0):
    """Text on a transparent patch: (image, x of the start, y of the baseline).
    The patch has room round it for blur and glow."""
    f = font(family, px, weight)
    ascent, descent = f.getmetrics()
    pad = int(px * 0.45) + 6
    w = math.ceil(width(text, family, px, weight, tracking))
    img = Image.new("RGBA", (w + 2 * pad, ascent + descent + 2 * pad), (*color, 0))
    d = ImageDraw.Draw(img)
    if tracking:
        x = pad
        for c in text:
            d.text((x, pad + ascent), c, font=f, fill=(*color, 255), anchor="ls")
            x += f.getlength(c) + tracking
    else:
        d.text((pad, pad + ascent), text, font=f, fill=(*color, 255), anchor="ls")
    return img, pad, pad + ascent


def decode(text, p, seed):
    """Text that resolves left to right out of random glyphs (p 0..1)."""
    rng = random.Random(seed)
    n = len(text)
    done = int(p * n + 1e-6)
    out = []
    for i, c in enumerate(text):
        if i < done or c == " " or p >= 1:
            out.append(c)
        elif i < done + 6 and p > 0:
            out.append(rng.choice(GLYPHS))
        else:
            out.append(" ")
    return "".join(out)


# --- Drawing -----------------------------------------------------------------------------


def faded(img, a):
    if a >= 0.999:
        return img
    img = img.copy()
    img.putalpha(img.getchannel("A").point(lambda v: round(v * a)))
    return img


def put(out, img, x, y, alpha=1.0, clip=None):
    """Composite img with its top-left at (x, y), optionally clipped to a box."""
    if alpha <= 0.004:
        return
    img = faded(img, alpha)
    x, y = round(x), round(y)
    x0, y0, x1, y1 = 0, 0, out.width, out.height
    if clip:
        x0, y0 = max(x0, round(clip[0])), max(y0, round(clip[1]))
        x1, y1 = min(x1, round(clip[2])), min(y1, round(clip[3]))
    sx0, sy0 = max(0, x0 - x), max(0, y0 - y)
    sx1, sy1 = min(img.width, x1 - x), min(img.height, y1 - y)
    if sx1 > sx0 and sy1 > sy0:
        out.alpha_composite(img, dest=(x + sx0, y + sy0), source=(sx0, sy0, sx1, sy1))


def text(out, x, y, s, family, px, weight, color, alpha=1.0, tracking=0.0, anchor="l", **kw):
    """Draw text with its baseline at y; anchor l/m/r on x. Returns its width."""
    img, ox, oy = sprite(s, family, round(px), weight, color, tracking)
    w = img.width - 2 * ox
    x -= {"l": 0, "m": w / 2, "r": w}[anchor]
    blur = kw.get("blur", 0)
    if blur > 0.3:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    if kw.get("glow"):
        put(out, glow(img, kw["glow"][0], kw["glow"][1]), x - ox, y - oy, alpha * kw["glow"][2])
    put(out, img, x - ox, y - oy, alpha, kw.get("clip"))
    return w


def glow(img, radius, color):
    a = img.getchannel("A").filter(ImageFilter.GaussianBlur(radius))
    g = Image.new("RGBA", img.size, (*color, 0))
    g.putalpha(a.point(lambda v: min(255, round(v * 1.6))))
    return g


def rect(out, x0, y0, x1, y1, color, alpha=1.0):
    if x1 - x0 < 0.5 or y1 - y0 < 0.5 or alpha <= 0.004:
        return
    w, h = max(1, round(x1 - x0)), max(1, round(y1 - y0))
    put(out, Image.new("RGBA", (w, h), (*color, round(255 * clamp(alpha)))), x0, y0)


def hairline(out, x0, x1, y, h, color, alpha=1.0, glow_px=0):
    """A horizontal line with an optional soft glow (a filament)."""
    if x1 - x0 < 1:
        return
    if glow_px:
        pad = glow_px * 3
        patch = Image.new("RGBA", (round(x1 - x0) + 2 * pad, round(h) + 2 * pad), (*color, 0))
        ImageDraw.Draw(patch).rectangle(
            (pad, pad, pad + round(x1 - x0), pad + round(h)), fill=(*color, 255)
        )
        put(out, glow(patch, glow_px, color), x0 - pad, y - pad, alpha * 0.8)
    rect(out, x0, y, x1, y + h, color, alpha)


def aa(out, box, draw, alpha=1.0, ss=4):
    """Antialiased shapes: draw(d, f, ss) on a supersampled patch covering box; f maps
    frame px to patch px, ss is the supersampling (less for big shapes)."""
    x0, y0 = math.floor(box[0]) - 2, math.floor(box[1]) - 2
    x1, y1 = math.ceil(box[2]) + 2, math.ceil(box[3]) + 2
    x0, y0 = max(x0, -50), max(y0, -50)
    x1, y1 = min(x1, out.width + 50), min(y1, out.height + 50)
    if x1 <= x0 or y1 <= y0:
        return
    area = (x1 - x0) * (y1 - y0)
    ss = min(ss, 4 if area < 300_000 else 2 if area < 1_500_000 else 1)
    patch = Image.new("RGBA", ((x1 - x0) * ss, (y1 - y0) * ss), (0, 0, 0, 0))
    draw(ImageDraw.Draw(patch), lambda x, y: ((x - x0) * ss, (y - y0) * ss), ss)
    patch = patch.resize((x1 - x0, y1 - y0), Image.Resampling.BOX)
    put(out, patch, x0, y0, alpha)


def polyline(out, pts, w, color, alpha=1.0, closed=False):
    pts = [tuple(p) for p in pts]
    if len(pts) < 2:
        return
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]

    def draw(d, f, ss):
        q = [f(*p) for p in pts] + ([f(*pts[0])] if closed else [])
        d.line(q, fill=(*color, 255), width=max(1, round(w * ss)), joint="curve")

    aa(out, (min(xs) - w, min(ys) - w, max(xs) + w, max(ys) + w), draw, alpha)


def ring(out, cx, cy, r, w, color, alpha=1.0, fill=None):
    def draw(d, f, ss):
        a, b = f(cx - r, cy - r), f(cx + r, cy + r)
        d.ellipse((*a, *b), outline=(*color, 255), width=max(1, round(w * ss)), fill=fill)

    aa(out, (cx - r - w, cy - r - w, cx + r + w, cy + r + w), draw, alpha)


def dot(out, cx, cy, r, color, alpha=1.0):
    def draw(d, f, ss):
        d.ellipse((*f(cx - r, cy - r), *f(cx + r, cy + r)), fill=(*color, 255))

    aa(out, (cx - r, cy - r, cx + r, cy + r), draw, alpha)


@lru_cache(maxsize=8)
def scrim(w, h, cx, cy, rx, ry, strength):
    """A soft dark pool behind text, so it reads over bright frames."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = strength * np.exp(-(((x - cx) / rx) ** 2) - ((y - cy) / ry) ** 2)
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def shade(out, s, cx, cy, rx, ry, strength, alpha):
    img = scrim(out.width, out.height, round(cx * s), round(cy * s), rx * s, ry * s, strength)
    put(out, img, 0, 0, alpha)


def metal(img, top=(255, 255, 255), bottom=(214, 204, 194), y0=0, y1=None):
    """A vertical gradient over white text: brushed, slightly warm towards the base."""
    arr = np.asarray(img).astype(np.float32)
    h = arr.shape[0]
    y1 = h if y1 is None else y1
    u = np.clip((np.arange(h) - y0) / max(1, y1 - y0), 0, 1)[:, None, None]
    grad = np.asarray(top, np.float32) * (1 - u) + np.asarray(bottom, np.float32) * u
    arr[..., :3] = arr[..., :3] / 255.0 * grad
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")


def sweep(img, p, width_px, strength=1.0):
    """A diagonal light sweep across text (p 0..1 from left to right), plus its glow."""
    if not 0 < p < 1:
        return img, None
    arr = np.asarray(img).astype(np.float32)
    h, w = arr.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    centre = -width_px * 2 + p * (w + width_px * 4)
    band = np.exp(-(((x + (y - h / 2) * 0.45 - centre) / width_px) ** 2)) * strength
    a = arr[..., 3:4] / 255.0
    hi = band[..., None] * a
    arr[..., :3] = arr[..., :3] * (1 - hi) + np.array([255, 250, 242]) * hi
    shine = Image.fromarray((np.clip(hi[..., 0], 0, 1) * 255).astype(np.uint8), "L")
    g = Image.new("RGBA", img.size, (*HOT, 0))
    g.putalpha(shine.filter(ImageFilter.GaussianBlur(width_px * 0.35)))
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA"), g


# --- The scene, for graphics that point at it ----------------------------------------


class Context:
    def __init__(self, quality):
        self.scene = json.loads((FILM.scene / "scene.json").read_text())
        w, h = self.scene.get("resolution", (1920, 1080))
        self.size = (w, h) if quality == "final" else (w // 2, h // 2)
        self.s = min(self.size) / 1080  # 1 on a final frame, either way up
        self.fps = self.scene["fps"]
        self.paths = cameras.film_paths(self.scene)
        self.points = cameras.Points(self.scene)
        self.square = float(self.scene["facts"]["square"])

    def world(self, spec, frame):
        """A storyboard point, a target name ("e8", "railL6") or mm xyz -> metres."""
        if isinstance(spec, str):
            return np.asarray(self.scene["targets"][spec]) * cameras.M
        return self.points.at(spec, [frame])[0]

    def screen(self, pts_m, frame):
        """Frame pixels (N, 2) and depth of world points (N, 3) in metres."""
        uv, depth = cameras.project(self.paths, frame, pts_m, self.size[0] / self.size[1])
        return uv * np.asarray(self.size), depth


# --- The styles ----------------------------------------------------------------------------
# Each draws one graphic onto `out` at t seconds into its dur seconds, at film frame f.


def words_rise(out, x, y, line, family, px, weight, color, t, start, stagger, s, **kw):
    """Words that rise into place out of a slit at the baseline, one after another."""
    gap = width(" ", family, round(px), weight)
    rise, length = kw.get("rise", 1.15) * px, kw.get("length", 0.8)
    counts = kw.get("count", False)
    out_p = kw.get("leave", 0.0)
    for i, word in enumerate(line.split(" ")):
        p = ramp(t, start + i * stagger, length)
        shown = word
        if counts and word[:1].isdigit():
            digits = "".join(c for c in word if c.isdigit())
            shown = str(round(int(digits) * ramp(t, start, 1.3, smooth))) + word[len(digits) :]
        c = kw.get("colors", {}).get(i, color)
        w = width(word, family, round(px), weight)
        dy = (1 - p) * rise - out_p * px * 0.6
        clip = (0, y - px * 1.25, out.width, y + px * 0.32)
        text(out, x, y + dy, shown, family, px, weight, c, p * (1 - out_p), clip=clip)
        x += w + gap
    return x


def style_intro(out, g, t, dur, f, ctx):
    s, (w, h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.7)
    cx, cy = w / 2, h / 2
    shade(out, s, 960, 545, 760, 150, 0.42, ramp(t, 0, 1.0, smooth) * (1 - e))
    half = 600 * s * ramp(t, 0.1, 1.6) * (1 - smooth(e * 1.3))
    hairline(out, cx - half, cx + half, cy, max(1, 2 * s), ORANGE, 1 - e * 0.5, round(9 * s))
    hairline(out, cx - half * 0.7, cx + half * 0.7, cy, max(1, s), (255, 236, 214), 0.8 * (1 - e))
    spark = 1 - ramp(t, 0.4, 1.4, smooth)
    for side in (-1, 1):
        dot(out, cx + side * half, cy + s, 10 * s, HOT, 0.35 * spark)
        dot(out, cx + side * half, cy + s, 3.5 * s, (255, 255, 255), spark)
    kick = decode(g["sub"], ramp(t, 0.45, 1.1, smooth), f)
    text(
        out,
        cx,
        cy - 34 * s,
        kick,
        "mono",
        22 * s,
        500,
        WHITE,
        0.9 * ramp(t, 0.45, 0.3) * (1 - e),
        tracking=13 * s,
        anchor="m",
    )
    words = g["text"].split(" ")
    px, weight = 46 * s, 300
    gap = width(" ", "sans", round(px), weight)
    total = sum(width(wd, "sans", round(px), weight) for wd in words) + gap * (len(words) - 1)
    x = cx - total / 2
    for i, word in enumerate(words):
        p = ramp(t, 1.35 + (i // 2) * 0.42, 0.9)
        last = i >= len(words) - 2
        color, wgt = (HOT if last else WHITE), (500 if last else weight)
        text(
            out,
            x,
            cy + 74 * s + (1 - p) * 16 * s,
            word,
            "sans",
            px,
            wgt,
            color,
            p * (1 - e),
            blur=(1 - p) * 7 * s + e * 6 * s,
        )
        x += width(word, "sans", round(px), weight) + gap


def wordmark(out, x, y, word, px, t, s, leave=0.0, start=0.15, glow_on=True):
    """HORIZON ARM: letters rise out of a slit one by one, settle, and catch the light."""
    track = px * (0.16 + 0.10 * (1 - ramp(t, start, 2.4, smooth)))
    f = font("display", round(px), 520)
    ascent, descent = f.getmetrics()
    pad = round(px * 0.6)
    full = width(word, "display", round(px), 520, track)
    block = Image.new(
        "RGBA", (round(full) + 2 * pad, ascent + descent + 2 * pad), (255, 255, 255, 0)
    )
    base = pad + ascent
    lx = pad
    for i, c in enumerate(word):
        p = ramp(t, start + i * 0.05, 1.0)
        q = smooth((leave * 1.6) - (len(word) - i) * 0.05)
        img, ox, oy = sprite(c, "display", round(px), 520, (255, 255, 255))
        if (1 - p) * 9 * s > 0.3:
            img = img.filter(ImageFilter.GaussianBlur((1 - p) * 9 * s))
        dy = (1 - p) * px * 1.05 + q * px * 0.5
        put(
            block,
            img,
            lx - ox,
            base - oy + dy,
            p * (1 - q),
            clip=(0, 0, block.width, base + descent * 0.6),
        )
        lx += f.getlength(c) + track
    block = metal(block, y0=base - ascent * 0.75, y1=base + descent * 0.4)
    block, shine = sweep(block, ramp(t, start + 1.15, 1.1, smooth), 46 * s)
    if glow_on:
        put(out, glow(block, 18 * s, (255, 236, 220)), x - pad, y - base, 0.22)
    if shine:
        put(out, shine, x - pad, y - base, 0.9)
    put(out, block, x - pad, y - base)
    return full


def style_title(out, g, t, dur, f, ctx, end=False):
    s, (_w, h) = ctx.s, ctx.size
    e = 0.0 if end else exit_(t, dur, 0.6)
    x, y = 128 * s, h * 0.5 + 40 * s
    shade(out, s, 520, 560, 760, 260, 0.38, ramp(t, 0, 0.8, smooth) * (1 - e))
    kicker = "INTRODUCING" if not end else "A ROBOT THAT PLAYS CHESS"
    text(
        out,
        x + 2 * s,
        y - 104 * s,
        decode(kicker, ramp(t, 0.0, 0.8, smooth), f),
        "mono",
        19 * s,
        600,
        ORANGE,
        ramp(t, 0, 0.3) * (1 - e),
        tracking=9 * s,
    )
    full = wordmark(out, x, y, g["text"], 86 * s, t, s, leave=e)
    rule = full * ramp(t, 0.55, 1.2)
    hairline(out, x, x + rule * (1 - e), y + 30 * s, max(1, 3 * s), ORANGE, 1 - e, round(7 * s))
    if 0 < rule < full:
        dot(out, x + rule, y + 31.5 * s, 3 * s, (255, 255, 255), 1 - ramp(t, 1.4, 0.3))
    if end:
        p = ramp(t, 1.0, 1.4)
        text(
            out,
            x,
            y + 104 * s + (1 - p) * 20 * s,
            g["sub"],
            "serif",
            58 * s,
            500,
            WHITE,
            p,
            blur=(1 - p) * 8 * s,
            glow=(14 * s, HOT, 0.25 * p),
        )
    else:
        words_rise(
            out, x, y + 90 * s, g["sub"], "sans", 34 * s, 400, SOFT, t, 0.95, 0.06, s, leave=e
        )


def tag(out, x, y, g, t, s, e, f):
    number, label = g["tag"]
    a = ramp(t, 0, 0.35) * (1 - e)
    w = text(out, x, y, number, "mono", 20 * s, 700, ORANGE, a)
    line = 40 * s * ramp(t, 0.08, 0.6)
    x += w + 14 * s
    rect(out, x, y - 7 * s, x + line, y - 5 * s, ORANGE, a)
    x += 40 * s + 14 * s
    shown = decode(label, ramp(t, 0.15, 0.7, smooth), f + sum(map(ord, label)))
    w = text(out, x, y, shown, "mono", 20 * s, 500, WHITE, 0.85 * a, tracking=6 * s)
    return x + width(label, "mono", round(20 * s), 500, 6 * s)


def style_callout(out, g, t, dur, f, ctx):
    s, (_w, h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.5)
    x, y = 128 * s, h - 190 * s
    shade(out, s, 330, 930, 900, 280, 0.5, ramp(t, 0, 0.6, smooth) * (1 - e))
    end_x = tag(out, x + 2 * s, y - 80 * s, g, t, s, e, f) if g.get("tag") else x
    words_rise(
        out, x, y, g["text"], "sans", 56 * s, 600, WHITE, t, 0.18, 0.065, s, count=True, leave=e
    )
    if g["sub"]:
        words_rise(
            out,
            x + 1 * s,
            y + 50 * s,
            g["sub"],
            "sans",
            29 * s,
            500,
            SOFT,
            t,
            0.5,
            0.04,
            s,
            rise=0.8,
            leave=e,
        )
    if g.get("pin"):
        pin(out, ctx, g["pin"], f, (end_x + 18 * s, y - 86 * s), t, e, s)


def pin(out, ctx, spec, f, start, t, e, s):
    """A leader from the tag out to a point in the scene, with a pulsing ring on it."""
    xy, depth = ctx.screen(ctx.world(spec, f)[None], f)
    px, py = xy[0]
    if depth[0] <= 0:
        return
    sx, sy = start
    knee = (min(px - 40 * s, sx + 70 * s), sy) if px > sx + 110 * s else (sx + 40 * s, sy)
    path = [(sx, sy), knee, (px, py)]
    segs = [math.dist(a, b) for a, b in itertools.pairwise(path)]
    grow = ramp(t, 0.35, 0.8, smooth) * (1 - e) * sum(segs)
    pts, left = [path[0]], grow
    for (a, b), d in zip(itertools.pairwise(path), segs):
        if left <= 0:
            break
        u = min(1.0, left / max(d, 1e-6))
        pts.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
        left -= d
    polyline(out, pts, 1.6 * s, WHITE, 0.75)
    at_end = ramp(t, 1.05, 0.4) * (1 - e)
    if at_end > 0:
        dot(out, px, py, 4.5 * s, ORANGE, at_end)
        ring(out, px, py, 13 * s, 1.6 * s, WHITE, 0.85 * at_end)
        pulse = (t * 0.9) % 1.0
        ring(out, px, py, (13 + 34 * expo(pulse)) * s, 1.4 * s, ORANGE, at_end * (1 - pulse) * 0.8)


def style_chapter(out, g, t, dur, f, ctx):
    s, (_w, h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.6)
    x, y = 128 * s, h - 210 * s
    shade(out, s, 420, 880, 1000, 330, 0.62, ramp(t, 0, 0.7, smooth) * (1 - e))
    text(
        out,
        x + 3 * s,
        y - 112 * s,
        decode(g["kicker"], ramp(t, 0.05, 0.9, smooth), f),
        "mono",
        21 * s,
        600,
        ORANGE,
        ramp(t, 0, 0.3) * (1 - e),
        tracking=9 * s,
    )
    # the serif title, letter by letter out of a soft blur, then a light sweep
    px = 108 * s
    f_ = font("serif", round(px), 500)
    ascent, descent = f_.getmetrics()
    pad = round(px * 0.5)
    full = width(g["text"], "serif", round(px), 500)
    block = Image.new(
        "RGBA", (round(full) + 2 * pad, ascent + descent + 2 * pad), (255, 255, 255, 0)
    )
    lx = pad
    for i, c in enumerate(g["text"]):
        p = ramp(t, 0.25 + i * 0.04, 1.1)
        img, ox, oy = sprite(c, "serif", round(px), 500, (255, 255, 255))
        if (1 - p) * 10 * s > 0.3:
            img = img.filter(ImageFilter.GaussianBlur((1 - p) * 10 * s))
        put(block, img, lx - ox - (1 - p) * 18 * s, pad + ascent - oy, p)
        lx += f_.getlength(c)
    block = metal(block, top=(255, 252, 246), bottom=(236, 214, 190), y0=pad, y1=pad + ascent)
    block, shine = sweep(block, ramp(t, 1.3, 1.3, smooth), 60 * s, 0.8)
    if shine:
        put(out, shine, x - pad, y - pad - ascent, 0.7 * (1 - e))
    put(out, block, x - pad, y - pad - ascent, 1 - e)
    rule = 560 * s * ramp(t, 0.6, 1.3)
    hairline(out, x, x + rule, y + 28 * s, max(1, 2 * s), ORANGE, 1 - e, round(6 * s))
    words_rise(
        out, x + 2 * s, y + 82 * s, g["sub"], "sans", 31 * s, 500, SOFT, t, 0.9, 0.05, s, leave=e
    )
    text(
        out,
        x + 3 * s,
        y + 124 * s,
        g["detail"],
        "mono",
        15 * s,
        500,
        DIM,
        ramp(t, 1.4, 0.8) * (1 - e),
        tracking=3 * s,
    )


def panel(out, x0, y0, x1, y1, s, alpha):
    """Dark glass with a hairline edge."""
    if alpha <= 0.004 or y1 - y0 < 2:
        return
    r = 10 * s

    def draw(d, f, ss):
        d.rounded_rectangle(
            (*f(x0, y0), *f(x1, y1)),
            radius=r * ss,
            fill=(8, 9, 12, 170),
            outline=(255, 255, 255, 40),
            width=max(1, round(1.2 * s * ss)),
        )

    aa(out, (x0, y0, x1, y1), draw, alpha, ss=2)


def style_ticker(out, g, t, dur, f, ctx):
    """The move list, top right: each move slides in as it is played."""
    s, (w, _h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.4)
    enter = ramp(t, 0, 0.6)
    a = enter * (1 - e)
    x1, y0 = w - 104 * s + (1 - enter) * 40 * s, 104 * s
    x0 = x1 - 380 * s
    lines = [ln for ln in g["lines"] if t >= ln[0]]
    note = lines[-1][4] if lines else ""
    rows = len(lines)
    grow = ramp(t, lines[-1][0], 0.5) if lines and lines[-1][0] > 0 else 1.0
    height = 64 * s + (rows - 1 + grow) * 58 * s
    if note:
        height += 46 * s * (ramp(t, lines[-1][0] + 0.3, 0.5) if lines[-1][0] > 0 else 1.0)
    panel(out, x0, y0, x1, y0 + height + 14 * s, s, a)
    text(
        out,
        x0 + 26 * s,
        y0 + 40 * s,
        "THE OPERA GAME  ·  1858",
        "mono",
        14 * s,
        600,
        DIM,
        a,
        tracking=3 * s,
    )
    blink = 0.55 + 0.45 * math.cos(t * 5)
    dot(out, x1 - 30 * s, y0 + 35 * s, 4.5 * s, RED, a * blink)
    for i, (t_in, num, move, mark, _) in enumerate(lines):
        p = ramp(t, t_in, 0.7) if t_in > 0 else ramp(t, 0.2 + 0.12 * i, 0.6)
        current = i == rows - 1
        y = y0 + 100 * s + i * 58 * s
        clip = (x0, y - 44 * s, x1, y + 14 * s)
        dx = (1 - p) * 60 * s
        col = WHITE if current else SOFT
        la = a * p * (1.0 if current else 0.6)
        text(out, x0 + 28 * s + dx, y, num, "mono", 26 * s, 400, DIM, la, clip=clip)
        shown = decode(move, ramp(t, t_in if t_in > 0 else 0.2, 0.6, smooth), f + i)
        mw = text(out, x0 + 118 * s + dx, y, shown, "mono", 34 * s, 700, col, la, clip=clip)
        if mark:
            mp = ramp(t, (t_in if t_in > 0 else 0.2) + 0.45, 0.6, back)
            text(
                out,
                x0 + 126 * s + mw + dx,
                y + 2 * s,
                mark,
                "serif",
                40 * s * (0.6 + 0.4 * mp),
                700,
                ORANGE,
                la * clamp(mp),
                glow=(8 * s, ORANGE, 0.4),
            )
        if current:
            rect(out, x0, y - 34 * s, x0 + 3 * s, y + 8 * s, ORANGE, a * p)
    if note:
        t_in = lines[-1][0]
        y = y0 + 100 * s + rows * 58 * s - 12 * s
        np_ = ramp(t, t_in + 0.4, 0.8)
        text(out, x0 + 28 * s, y, note, "serif", 27 * s, 500, HOT, a * np_, blur=(1 - np_) * 5 * s)


def board_ring(ctx, f, centre_m, radius_mm, n=64):
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = radius_mm * cameras.M
    pts = centre_m + np.stack([np.cos(ang) * r, np.sin(ang) * r, np.zeros(n)], 1)
    xy, depth = ctx.screen(pts, f)
    return xy, depth


@lru_cache(1)
def piece_meshes():
    """Piece body and cap meshes (metres, piece frame) by kind, from the film's export."""
    m = np.load(FILM.scene / "meshes.npz")
    out = {}
    for key in m.files:
        if key.startswith("piece_") and key.endswith("/v"):
            kind = key.split("_")[1]
            faces = m[key[:-2] + "/f"]
            out.setdefault(kind, []).append((m[key], faces))
    return out


def piece_pose(ctx, p, f):
    track = ctx.scene["piece_tracks"].get(p["id"])
    return track[f] if track else p["pose"]


def occlude(layer, ctx, f, centre_m, reach_mm=140.0):
    """Hide the parts of a graphic lying on the board that the pieces stand in front of.

    Each nearby piece's real mesh is projected to a silhouette; a pixel inside it is
    hidden if the board behind that pixel is farther from the camera than the piece
    (so a ring round the king shows in front of it and disappears behind it)."""
    paths = ctx.paths
    if paths["ortho"][f] > 0:
        return layer
    w, h = layer.size
    pos, rot = paths["pos"][f], paths["rot"][f]
    k = paths["lens"][f] / cameras.SENSOR
    aspect = w / h
    # depth of the board plane under every pixel (camera looks along -z)
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    cx = (u[None, :] - 0.5) / k
    cy = -(v[:, None] - 0.5) / (k * aspect)
    dir_z = rot[2, 0] * cx + rot[2, 1] * cy - rot[2, 2]  # world z of the ray (camera z = -1)
    board_z = centre_m[2]
    with np.errstate(divide="ignore", invalid="ignore"):
        board_depth = np.where(dir_z < -1e-6, (board_z - pos[2]) / dir_z, np.inf)
    hidden = np.zeros((h, w), bool)
    meshes = piece_meshes()
    for p in ctx.scene["pieces"]:
        x, y, z, rz = piece_pose(ctx, p, f)
        if (
            math.hypot(x * cameras.M - centre_m[0], y * cameras.M - centre_m[1])
            > reach_mm * cameras.M
        ):
            continue
        c, sn = math.cos(math.radians(rz)), math.sin(math.radians(rz))
        sil = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(sil)
        for verts, faces in meshes[p["kind"]]:
            world = np.stack(
                [
                    c * verts[:, 0] - sn * verts[:, 1] + x * cameras.M,
                    sn * verts[:, 0] + c * verts[:, 1] + y * cameras.M,
                    verts[:, 2] + z * cameras.M,
                ],
                1,
            )
            xy, depth = ctx.screen(world, f)
            if (depth <= 0).any():
                continue
            for tri in xy[faces]:
                d.polygon([tuple(q) for q in tri], fill=255)
        _, base_depth = ctx.screen(np.array([[x, y, z]]) * cameras.M, f)
        hidden |= (np.asarray(sil) > 0) & (board_depth > base_depth[0])
    if not hidden.any():
        return layer
    mask = Image.fromarray((hidden * 255).astype(np.uint8), "L")
    mask = mask.filter(ImageFilter.GaussianBlur(max(0.6, 1.2 * ctx.s)))
    alpha = np.asarray(layer.getchannel("A"), np.float32) * (1 - np.asarray(mask) / 255.0)
    layer.putalpha(Image.fromarray(alpha.astype(np.uint8), "L"))
    return layer


def style_mark(out, g, t, dur, f, ctx, color=ORANGE, label=True):
    """A ring drawn round a square on the board, pulsing, with its label. The pieces
    in front of the ring hide it (occlude)."""
    s = ctx.s
    if t < 0:
        return
    e = exit_(t, dur, 0.4)
    c = ctx.world(g["pin"], f) + np.array([0, 0, 0.002])
    xy, depth = board_ring(ctx, f, c, g.get("radius", 26))
    if np.any(depth <= 0):
        return
    draw_n = max(2, round(len(xy) * ramp(t, 0, 0.55, smooth)))
    a = 1 - e
    pts = list(map(tuple, xy[:draw_n]))
    layer = Image.new("RGBA", out.size, (0, 0, 0, 0))
    polyline(layer, pts, 2.6 * s, color, a, closed=draw_n == len(xy))
    for k in range(2):
        pulse = (t * 1.1 + k * 0.5) % 1.0
        if t > 0.4:
            cxy = xy.mean(0)
            grown = cxy + (xy - cxy) * (1 + 0.9 * expo(pulse))
            polyline(
                layer, list(map(tuple, grown)), 1.5 * s, color, a * (1 - pulse) * 0.7, closed=True
            )
    out.alpha_composite(occlude(layer, ctx, f, c))
    if label and g["text"]:
        right = xy[np.argmax(xy[:, 0])]
        lp = ramp(t, 0.35, 0.5)
        lx, ly = right[0] + 22 * s, right[1] - 30 * s
        polyline(
            out, [tuple(right + [4 * s, -4 * s]), (lx - 4 * s, ly + 8 * s)], 1.5 * s, color, a * lp
        )
        text(
            out,
            lx,
            ly,
            decode(g["text"], lp, f),
            "mono",
            24 * s,
            800,
            color,
            a * lp,
            tracking=7 * s,
            glow=(10 * s, color, 0.5),
        )


def square_box(ctx, f, name, grow=1.0):
    """Screen corners (x0, y0, x1, y1) of a board square or slot, scaled by grow."""
    c = ctx.world(name, f)
    half = ctx.square / 2 * cameras.M * 0.92 * grow
    pts = c + np.array([[-half, -half, 0], [half, half, 0], [-half, half, 0], [half, -half, 0]])
    xy, _ = ctx.screen(pts, f)
    return xy[:, 0].min(), xy[:, 1].min(), xy[:, 0].max(), xy[:, 1].max()


def brackets(out, box, s, color, alpha, arm=0.28, w=2.4):
    x0, y0, x1, y1 = box
    L = min(x1 - x0, y1 - y0) * arm
    for cx, cy, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        polyline(out, [(cx + dx * L, cy), (cx, cy), (cx, cy + dy * L)], w * s, color, alpha)


def dashed(out, box, s, color, alpha, n=5):
    x0, y0, x1, y1 = box
    for a, b in (
        ((x0, y0), (x1, y0)),
        ((x1, y0), (x1, y1)),
        ((x1, y1), (x0, y1)),
        ((x0, y1), (x0, y0)),
    ):
        for k in range(n):
            u0, u1 = k / n, (k + 0.55) / n
            polyline(
                out,
                [
                    (a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0),
                    (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1),
                ],
                1.6 * s,
                color,
                alpha,
            )


def style_vision(out, g, t, dur, f, ctx):
    """The robot's own camera: a HUD on the overhead view that sees the human move."""
    s, (w, h) = ctx.s, ctx.size
    fps = ctx.fps
    ev = next(x for x in ctx.scene["events"] if x["kind"] == "human")
    t_snap = (ev["frame"] - (f - round(t * fps))) / fps
    after = t - t_snap
    a = ramp(t, 0, 0.35) * (1 - exit_(t, dur, 0.25))
    # the feed: graded down and cooler, scan lines, a frame of corner brackets
    put(out, Image.new("RGBA", (w, h), (10, 13, 20, 105)), 0, 0, a)
    put(out, scanlines(w, h, max(2, round(3 * s))), 0, 0, 0.6 * a)
    m, L = 44 * s, 60 * s
    for cx, cy, dx, dy in (
        (m, m, 1, 1),
        (w - m, m, -1, 1),
        (m, h - m, 1, -1),
        (w - m, h - m, -1, -1),
    ):
        polyline(out, [(cx + dx * L, cy), (cx, cy), (cx, cy + dy * L)], 2.2 * s, WHITE, 0.75 * a)
    rec = 0.5 + 0.5 * math.cos(t * 2 * math.pi)
    dot(out, m + 28 * s, m + 32 * s, 6 * s, RED, a * rec)
    text(
        out,
        m + 44 * s,
        m + 39 * s,
        "REC   CAM 01   OVERHEAD   1280x720",
        "mono",
        17 * s,
        500,
        WHITE,
        0.85 * a,
        tracking=1.5 * s,
    )
    secs = f / fps
    tc = f"T+{int(secs // 60):02d}:{int(secs % 60):02d}:{f % fps:02d}"
    text(out, w - m - 24 * s, m + 39 * s, tc, "mono", 17 * s, 500, WHITE, 0.85 * a, anchor="r")
    # the board grid, wiped on, with its file and rank names
    corners = {sq: ctx.screen(ctx.world(sq, f)[None], f)[0][0] for sq in ("a1", "h1", "a8")}
    a1, h1, a8 = (np.asarray(corners[k]) for k in ("a1", "h1", "a8"))
    df, dr = (h1 - a1) / 7, (a8 - a1) / 7  # one file / one rank on screen
    origin = a1 - df / 2 - dr / 2
    grid = ramp(t, 0.1, 0.9, smooth)
    for k in range(9):
        p0, p1 = origin + df * k, origin + df * k + dr * 8 * grid
        polyline(out, [tuple(p0), tuple(p1)], 1.6 * s, ORANGE, 0.7 * a)
        q0, q1 = origin + dr * k, origin + dr * k + df * 8 * grid
        polyline(out, [tuple(q0), tuple(q1)], 1.6 * s, ORANGE, 0.7 * a)
    for k in range(8):
        lp = ramp(t, 0.3 + k * 0.04, 0.4)
        fx = origin + df * (k + 0.5) - dr * 0.22
        text(
            out,
            fx[0],
            fx[1] + 6 * s,
            "abcdefgh"[k],
            "mono",
            15 * s,
            600,
            HOT,
            0.8 * a * lp,
            anchor="m",
        )
        rx = origin + dr * (k + 0.5) - df * 0.25
        text(
            out,
            rx[0],
            rx[1] + 6 * s,
            str(k + 1),
            "mono",
            15 * s,
            600,
            HOT,
            0.8 * a * lp,
            anchor="m",
        )
    lo, hi = origin, origin + df * 8 + dr * 8
    bx0, bx1 = min(lo[0], hi[0]), max(lo[0], hi[0])
    by0, by1 = min(lo[1], hi[1]), max(lo[1], hi[1])
    status_y = h - m - 26 * s
    if after < 0:  # scanning, waiting for the human
        u = (t * 0.8) % 1.0
        sx = bx0 + (bx1 - bx0) * u
        put(out, beam(round(bx1 - bx0), round(by1 - by0), round(sx - bx0), s), bx0, by0, a * 0.9)
        dots = "." * (1 + int(t * 3) % 3)
        text(
            out,
            m + 28 * s,
            status_y,
            f"WAITING FOR BLACK{dots}",
            "mono",
            22 * s,
            600,
            WHITE,
            a * (0.65 + 0.35 * rec),
            tracking=2 * s,
        )
        text(
            out,
            m + 28 * s,
            status_y - 34 * s,
            "Δ 0 SQUARES CHANGED",
            "mono",
            15 * s,
            500,
            DIM,
            a,
            tracking=2 * s,
        )
        return
    # the human moved: the frame grab flashes, the change is boxed and named
    flash = 1 - ramp(after, 0, 0.35, smooth)
    if flash > 0:
        put(out, Image.new("RGBA", (w, h), (255, 248, 236, round(215 * flash))), 0, 0)
    src, dst = g["move"]
    pop = ramp(after, 0.08, 0.5, back)
    b_src = square_box(ctx, f, src, 1 + (1 - clamp(pop)) * 0.6)
    b_dst = square_box(ctx, f, dst, 1 + (1 - clamp(pop)) * 0.6)
    fill = clamp(pop) * a
    rect(out, *square_box(ctx, f, src), (255, 255, 255), 0.16 * fill)
    rect(out, *square_box(ctx, f, dst), ORANGE, 0.32 * fill)
    dashed(out, b_src, s, WHITE, a * clamp(pop) * 0.9)
    pulse = 0.75 + 0.25 * math.cos(after * 6)
    brackets(out, b_dst, s, ORANGE, a * clamp(pop) * pulse, 0.32, 3.0)
    ring_t = ramp(after, 0.1, 0.7)
    cxy = ((b_dst[0] + b_dst[2]) / 2, (b_dst[1] + b_dst[3]) / 2)
    if ring_t < 1:
        ring(out, *cxy, (20 + 120 * ring_t) * s, 2 * s, ORANGE, a * (1 - ring_t))
    # the knight's path
    c0 = np.array([(b_src[0] + b_src[2]) / 2, (b_src[1] + b_src[3]) / 2])
    c1 = np.array(cxy)
    u = ramp(after, 0.3, 0.6, smooth)
    tip = c0 + (c1 - c0) * u
    if u > 0:
        polyline(out, [tuple(c0), tuple(tip)], 2.4 * s, WHITE, a * 0.9)
        d = (c1 - c0) / max(1e-6, np.linalg.norm(c1 - c0))
        nrm = np.array([-d[1], d[0]])
        head = [
            tuple(tip - d * 16 * s + nrm * 8 * s),
            tuple(tip),
            tuple(tip - d * 16 * s - nrm * 8 * s),
        ]
        polyline(out, head, 2.4 * s, WHITE, a * 0.9)
    lab = ramp(after, 0.35, 0.5)
    text(
        out,
        b_dst[2] + 14 * s,
        b_dst[1] + 4 * s,
        "N × Q",
        "mono",
        18 * s,
        700,
        ORANGE,
        a * lab,
        tracking=2 * s,
    )
    text(
        out,
        b_src[2] + 14 * s,
        b_src[3] - 2 * s,
        "FROM",
        "mono",
        14 * s,
        500,
        WHITE,
        0.8 * a * lab,
        tracking=2 * s,
    )
    if ev.get("taken"):  # the queen went to the rail: point there, even off screen
        q = ctx.screen(ctx.world(ev["taken"], f)[None], f)[0][0]
        qx, qy = (
            min(max(q[0], m + 70 * s), w - m - 70 * s),
            min(max(q[1], m + 70 * s), h - m - 70 * s),
        )
        qa = ramp(after, 0.6, 0.5) * a
        polyline(out, [(cxy[0], b_dst[1] - 6 * s), (qx, qy + 26 * s)], 1.5 * s, WHITE, 0.6 * qa)
        text(
            out,
            qx,
            qy + 16 * s,
            "QUEEN → RAIL",
            "mono",
            15 * s,
            600,
            WHITE,
            qa,
            tracking=2 * s,
            anchor="m",
        )
    # status: the move, as the robot read it
    text(
        out,
        m + 28 * s,
        status_y - 34 * s,
        "MOVE DETECTED",
        "mono",
        16 * s,
        700,
        ORANGE,
        a * ramp(after, 0.1, 0.3),
        tracking=4 * s,
    )
    text(
        out,
        m + 28 * s,
        status_y + 6 * s,
        decode(g["text"], ramp(after, 0.2, 0.5, smooth), f),
        "mono",
        40 * s,
        700,
        WHITE,
        a * ramp(after, 0.15, 0.3),
        glow=(10 * s, HOT, 0.25),
    )
    engine(out, g, after - 0.9, a, s, w, h, m, f)


def engine(out, g, t, a, s, w, h, m, f):
    """The engine's answer: a search readout that ends on mate in one."""
    if t <= 0:
        return
    p = ramp(t, 0, 0.5)
    x1, y1 = w - m - 24 * s, h - m - 24 * s
    x0, y0 = x1 - 430 * s, y1 - 250 * s
    panel(out, x0 + (1 - p) * 30 * s, y0, x1 + (1 - p) * 30 * s, y1, s, a * p)
    x = x0 + 26 * s + (1 - p) * 30 * s
    text(out, x, y0 + 42 * s, "HORIZON ENGINE", "mono", 16 * s, 800, ORANGE, a * p, tracking=4 * s)
    depth = min(22, 1 + int(22 * ramp(t, 0.2, 1.4, smooth)))
    nodes = 48.2 * ramp(t, 0.2, 1.4, smooth)
    rows = [
        ("DEPTH", f"{depth}"),
        ("NODES", f"{nodes:4.1f} M"),
        ("EVAL", "#1" if t > 1.0 else f"+{9.9 * ramp(t, 0.2, 0.8):.1f}"),
    ]
    for i, (k, v) in enumerate(rows):
        ra = ramp(t, 0.15 + i * 0.12, 0.3) * a
        y = y0 + 84 * s + i * 34 * s
        text(out, x, y, k, "mono", 17 * s, 500, DIM, ra, tracking=2 * s)
        text(out, x + 120 * s, y, v, "mono", 19 * s, 700, WHITE, ra)
    # the eval bar fills to white: a forced mate
    bar = ramp(t, 0.3, 1.2, smooth)
    by = y0 + 178 * s
    rect(out, x, by, x1 - 26 * s, by + 6 * s, (60, 62, 68), a * p)
    rect(out, x, by, x + (x1 - 26 * s - x) * (0.5 + 0.5 * bar), by + 6 * s, WHITE, a * p)
    best = ramp(t, 1.3, 0.5)
    shown = decode(g["sub"], best, f)
    text(out, x, y1 - 30 * s, "BEST", "mono", 17 * s, 500, DIM, a * best, tracking=2 * s)
    bw = text(
        out,
        x + 120 * s,
        y1 - 28 * s,
        shown,
        "mono",
        30 * s,
        800,
        ORANGE,
        a * best,
        glow=(10 * s, ORANGE, 0.45),
    )
    if best >= 1 and int(t * 3) % 2 == 0:
        rect(out, x + 128 * s + bw, y1 - 52 * s, x + 140 * s + bw, y1 - 26 * s, WHITE, a)


@lru_cache(maxsize=4)
def scanlines(w, h, step):
    arr = np.zeros((h, w, 4), np.uint8)
    arr[::step, :, 3] = 40
    return Image.fromarray(arr, "RGBA")


def beam(w, h, x, s):
    """A scanning beam at x across a w x h box, with a fading tail."""
    arr = np.zeros((max(1, h), max(1, w), 4), np.uint8)
    arr[..., :3] = ORANGE
    xs = np.arange(w)
    tail = np.clip(1 - (x - xs) / (110 * s), 0, 1) * (xs <= x) * 0.28
    core = np.exp(-(((xs - x) / (2.2 * s)) ** 2))
    a = np.clip(tail + core, 0, 1)
    arr[..., 3] = (a * 255).astype(np.uint8)[None, :]
    arr[..., :3] = np.where(core[None, :, None] > 0.3, 255, arr[..., :3])
    return Image.fromarray(arr, "RGBA")


def style_mate(out, g, t, dur, f, ctx):
    """CHECKMATE: an impact flash on the king, letters slamming in, the line under it."""
    s, (w, h) = ctx.s, ctx.size
    e = exit_(t, dur, 0.6)
    xy, _ = ctx.screen(ctx.world(g["pin"], f)[None], f)
    kx, ky = xy[0]
    hit = 1 - ramp(t, 0, 0.6, smooth)
    if hit > 0:
        put(out, burst(w, h, round(kx), round(ky), s), 0, 0, 0.75 * hit)
        sw = ramp(t, 0, 0.9)
        ring(out, kx, ky, (30 + 700 * sw) * s, (5 - 4 * sw) * s, HOT, 1 - sw)
    style_mark(out, {**g, "text": "", "radius": 27}, t - 0.15, dur - 0.15, f, ctx, RED, False)
    shade(out, s, 960, 230, 980, 210, 0.5, ramp(t, 0.1, 0.6, smooth) * (1 - e))
    # the word
    px = 124 * s
    word = g["text"]
    track = 22 * s
    total = width(word, "display", round(px), 720, track)
    x = w / 2 - total / 2
    y = 268 * s
    f_ = font("display", round(px), 720)
    ascent, descent = f_.getmetrics()
    pad = round(px * 0.7)
    block = Image.new(
        "RGBA", (round(total) + 2 * pad, ascent + descent + 2 * pad), (255, 255, 255, 0)
    )
    ghosts = Image.new("RGBA", block.size, (255, 255, 255, 0))
    lx = pad
    for i, c in enumerate(word):
        p = ramp(t, 0.1 + i * 0.035, 0.45)
        k = 1 + (1 - p) * 0.45
        img, ox, oy = sprite(c, "display", round(px), 720, (255, 255, 255))
        cw = f_.getlength(c)
        if k > 1.002:
            img = img.resize(
                (round(img.width * k), round(img.height * k)), Image.Resampling.BICUBIC
            )
        if (1 - p) * 12 * s > 0.3:
            img = img.filter(ImageFilter.GaussianBlur((1 - p) * 12 * s))
        cx_, cy_ = lx + cw / 2, pad + ascent - px * 0.36
        ix, iy = cx_ - (ox + cw / 2) * k, cy_ - (oy - px * 0.36) * k
        put(block, img, ix, iy, clamp(p * 1.4))
        split = (1 - ramp(t, 0.1 + i * 0.035, 0.6)) * 16 * s
        if split > 0.4:
            for col, dx in ((RED, -split), ((60, 200, 255), split)):
                tint = Image.new("RGBA", img.size, (*col, 0))
                tint.putalpha(img.getchannel("A"))
                put(ghosts, tint, ix + dx, iy, 0.55 * clamp(p * 1.4))
        lx += cw + track
    block = metal(block, top=(255, 255, 255), bottom=(255, 222, 196), y0=pad, y1=pad + ascent)
    block, shine = sweep(block, ramp(t, 0.85, 1.0, smooth), 50 * s)
    a = 1 - e
    put(out, glow(block, 26 * s, ORANGE), x - pad, y - pad - ascent, 0.5 * a * ramp(t, 0.4, 0.6))
    put(out, ghosts, x - pad, y - pad - ascent, a)
    if shine:
        put(out, shine, x - pad, y - pad - ascent, a)
    put(out, block, x - pad, y - pad - ascent, a)
    # rules either side, and the move and the game under the word
    mid = y - px * 0.36
    reach = 230 * s * ramp(t, 0.55, 1.0)
    hairline(out, x - 30 * s - reach, x - 30 * s, mid, max(1, 2 * s), ORANGE, a, round(6 * s))
    hairline(
        out,
        x + total + 30 * s,
        x + total + 30 * s + reach,
        mid,
        max(1, 2 * s),
        ORANGE,
        a,
        round(6 * s),
    )
    text(
        out,
        w / 2,
        y + 74 * s,
        decode(g["sub"], ramp(t, 0.7, 0.6, smooth), f),
        "mono",
        34 * s,
        800,
        ORANGE,
        a * ramp(t, 0.6, 0.3),
        tracking=6 * s,
        anchor="m",
        glow=(10 * s, ORANGE, 0.4),
    )
    p = ramp(t, 1.3, 1.0)
    text(
        out,
        w / 2,
        y + 124 * s + (1 - p) * 12 * s,
        "Paul Morphy  ·  Paris Opera  ·  1858",
        "serif",
        30 * s,
        500,
        SOFT,
        a * p,
        anchor="m",
        blur=(1 - p) * 6 * s,
    )


@lru_cache(maxsize=2)
def burst(w, h, cx, cy, s):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(x - cx, y - cy) / (420 * s)
    a = np.exp(-(d**2)) * 0.9 + np.exp(-((d / 3) ** 2)) * 0.25
    arr = np.zeros((h, w, 4), np.uint8)
    core = np.exp(-((d / 0.35) ** 2))
    for i, (c0, c1) in enumerate(zip(ORANGE, (255, 245, 228), strict=True)):
        arr[..., i] = (c0 + (c1 - c0) * core).astype(np.uint8)
    arr[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def style_leak(out, g, t, dur, f, ctx):
    """A warm light leak washing across a cut."""
    w, h = ctx.size
    u = clamp(t / dur)
    peak = math.sin(math.pi * u) ** 1.5
    put(out, leak_img(w, h, round(w * (-0.2 + 1.4 * u)), ctx.s), 0, 0, 0.85 * peak)


@lru_cache(maxsize=2)
def leak_img(w, h, cx, s):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot((x - cx) / (700 * s), (y - h * 0.45) / (520 * s))
    a = np.exp(-(d**2)) + 0.25 * np.exp(-(((x - cx) / (1400 * s)) ** 2))
    core = np.exp(-((d / 0.4) ** 2))
    arr = np.zeros((h, w, 4), np.uint8)
    for i, (c0, c1) in enumerate(zip(ORANGE, (255, 238, 210), strict=True)):
        arr[..., i] = (c0 + (c1 - c0) * core).astype(np.uint8)
    arr[..., 3] = np.clip(a * 235, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


STYLES = {
    "intro": style_intro,
    "title": style_title,
    "end": lambda *a: style_title(*a, end=True),
    "callout": style_callout,
    "chapter": style_chapter,
    "ticker": style_ticker,
    "mark": style_mark,
    "vision": style_vision,
    "mate": style_mate,
    "leak": style_leak,
}


@lru_cache(1)
def styles():
    """The launch film's styles plus the other films' (imported late: they use the helpers here)."""
    import titles_cad
    import titles_films

    return {**STYLES, **titles_films.STYLES, **titles_cad.STYLES}


# --- Frames ----------------------------------------------------------------------------------


def graphics(scene):
    """Every graphic with its first film frame (0-based) and length in frames."""
    fps, n = scene["fps"], scene["frames"]
    out, start = [], 0.0
    for shot in scene["shots"]:
        for g in shot["titles"]:
            first = max(0, round((start + g["t0"]) * fps))
            last = n if g["style"] == "end" else min(n, round((start + g["t1"]) * fps))
            name = f"{len(out):02d}_{shot['name']}_{g['style']}"
            out.append({"name": name, "first": first, "length": last - first, "g": g})
        start += shot["duration"]
    return out


CTX = None


def init(quality):
    global CTX
    CTX = Context(quality)


def draw(item, i):
    """Frame i of one graphic."""
    out = Image.new("RGBA", CTX.size, (0, 0, 0, 0))
    g = item["g"]
    styles()[g["style"]](out, g, i / CTX.fps, item["length"] / CTX.fps, item["first"] + i, CTX)
    return out


def job(args):
    item, i, folder = args
    draw(item, i).save(Path(folder) / f"{i + 1:04d}.png", compress_level=1)


def compose(frame):
    """All graphics on screen at a film frame (0-based), on one transparent layer."""
    out = Image.new("RGBA", CTX.size, (0, 0, 0, 0))
    for item in graphics(CTX.scene):
        if item["first"] <= frame < item["first"] + item["length"]:
            out.alpha_composite(draw(item, frame - item["first"]))
    return out


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--quality", choices=("preview", "final"), default="preview")
    p.add_argument("--at", help="composite the graphics over build/stills/still_####.png")
    a = p.parse_args()
    init(a.quality)
    if a.at:
        for f in (int(x) for x in a.at.split(",")):
            still = FILM.build / "stills" / f"still_{f:04d}.png"
            img = Image.open(still).convert("RGBA")
            layer = compose(f - 1)
            if layer.size != img.size:
                layer = layer.resize(img.size, Image.Resampling.LANCZOS)
            Image.alpha_composite(img, layer).convert("RGB").save(still)
        return
    out = FILM.build / "titles" / a.quality
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    items = graphics(CTX.scene)
    jobs = []
    for item in items:
        folder = out / item["name"]
        folder.mkdir()
        jobs += [(item, i, str(folder)) for i in range(item["length"])]
        print(f"  {item['name']:28s} {item['length']:4d} frames  {item['g']['text']}")
    with Pool(min(8, os.cpu_count() or 4), initializer=init, initargs=(a.quality,)) as pool:
        for _ in pool.imap_unordered(job, jobs, chunksize=4):
            pass
    index = [{"dir": it["name"], "start": it["first"] + 1, "length": it["length"]} for it in items]
    (out / "index.json").write_text(json.dumps(index, indent=1))
    print(f"{len(items)} graphics, {len(jobs)} frames, written to {out.relative_to(HERE.parent)}")


if __name__ == "__main__":
    main()
