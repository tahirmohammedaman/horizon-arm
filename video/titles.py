"""Render the film's titles as transparent PNG frames, one folder per title.

    uv run video/titles.py [--quality preview|final]

Reads the titles from video/build/scene/scene.json (written by export_scene.py,
with the numbers already filled in) and writes video/build/titles/<quality>/:
    <n>_<shot>/####.png   the title's frames (RGBA)
    index.json            where each one starts in the film, for edit.py

The 3D render does not need redoing when only the text changes.
"""

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
FONT = HERE / "fonts" / "AdwaitaSans-Regular.ttf"  # Inter-based, OFL (fonts/OFL.txt)
FONT_NAME = "Adwaita Sans"  # used if FONT is missing; any sans works
FALLBACKS = ("/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf", "C:/Windows/Fonts/segoeui.ttf")
WHITE = (245, 245, 242)
GREY = (222, 224, 228)
ORANGE = (255, 106, 19)  # config.ACCENT


def font_file() -> str:
    """The bundled font (same titles on every machine), else the system's FONT_NAME."""
    if FONT.exists():
        return str(FONT)
    try:
        path = subprocess.run(
            ["fc-match", "-f", "%{file}", FONT_NAME], capture_output=True, text=True, check=True
        ).stdout.strip()
        if path:
            return path
    except (OSError, subprocess.CalledProcessError):
        pass
    for path in FALLBACKS:
        if Path(path).exists():
            return path
    raise SystemExit(f"no font found: install '{FONT_NAME}' or edit FALLBACKS in titles.py")


class Fonts:
    def __init__(self, scale: float):
        self.path, self.scale, self.cache = font_file(), scale, {}

    def get(self, size: float, weight: int):
        key = (size, weight)
        if key not in self.cache:
            f = ImageFont.truetype(self.path, max(8, round(size * self.scale)))
            try:
                axes = f.get_variation_axes()
                f.set_variation_by_axes(
                    [
                        weight
                        if b"eight" in a["name"]
                        else min(a["maximum"], max(a["minimum"], 24))
                        for a in axes
                    ]
                )
            except OSError:
                pass  # not a variable font
            self.cache[key] = f
        return self.cache[key]


def smooth(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * u * (10 - 15 * u + 6 * u * u)


def tracked(draw, xy, text, font, fill, tracking, anchor="ls"):
    """Text with extra letter spacing (px); anchor 'ms' centres it on x."""
    widths = [font.getlength(ch) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x, y = xy
    if anchor[0] == "m":
        x -= total / 2
    for ch, w in zip(text, widths, strict=True):
        draw.text((x, y), ch, font=font, fill=fill, anchor="l" + anchor[1])
        x += w + tracking
    return total


def frame(size, fonts, title, t, duration):
    """One RGBA frame of a title, t seconds after it starts."""
    h = size[1]
    s = fonts.scale
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    fade_out = 1 - smooth((t - (duration - 0.5)) / 0.5) if title["style"] != "end" else 1.0
    if title["style"] in ("title", "end"):  # big, left half (the hero shots keep it empty)
        a = smooth(t / 1.1) * fade_out
        a_sub = smooth((t - 0.7) / 0.8) * fade_out
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        big = fonts.get(88, 250)
        track = (0.5 - 0.22 * smooth(t / 2.2)) * 88 * s  # letters settle together
        x, y = 128 * s, h * 0.5
        tracked(d, (x, y), title["text"], big, (*WHITE, round(255 * a)), track, "ls")
        line = 220 * s * smooth((t - 0.3) / 1.2)
        d.rectangle((x, y + 30 * s, x + line, y + 33 * s), fill=(*ORANGE, round(255 * a)))
        if title["sub"]:
            sub = fonts.get(36, 380)
            d.text(
                (x, y + 90 * s),
                title["sub"],
                font=sub,
                fill=(*GREY, round(255 * a_sub)),
                anchor="ls",
            )
        blur = 10 * s * (1 - smooth(t / 0.9))
        if blur > 0.3:
            layer = layer.filter(ImageFilter.GaussianBlur(blur))
        out = shadowed(layer, s)
    else:  # callout, lower left
        a = smooth(t / 0.6) * fade_out
        a_sub = smooth((t - 0.35) / 0.6) * fade_out
        rise = 18 * s * (1 - smooth(t / 0.8))
        layer = Image.new("RGBA", size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        x, y = 128 * s, h - 190 * s + rise
        bar = 56 * s * smooth(t / 0.7)
        d.rectangle((x, y - 64 * s, x + bar, y - 60 * s), fill=(*ORANGE, round(255 * a)))
        d.text(
            (x, y),
            title["text"],
            font=fonts.get(50, 520),
            fill=(*WHITE, round(255 * a)),
            anchor="ls",
        )
        if title["sub"]:
            d.text(
                (x, y + 50 * s),
                title["sub"],
                font=fonts.get(30, 400),
                fill=(*GREY, round(255 * a_sub)),
                anchor="ls",
            )
        out = shadowed(layer, s)
    return out


def shadowed(layer, s):
    """A soft dark halo under the text keeps it readable on bright frames."""
    alpha = layer.getchannel("A").filter(ImageFilter.GaussianBlur(14 * s))
    shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    shadow.putalpha(alpha.point(lambda v: v * 0.7))
    return Image.alpha_composite(shadow, layer)


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--quality", choices=("preview", "final"), default="preview")
    a = p.parse_args()
    scene = json.loads((BUILD / "scene" / "scene.json").read_text())
    fps, n = scene["fps"], scene["frames"]
    size = (1920, 1080) if a.quality == "final" else (960, 540)
    fonts = Fonts(size[0] / 1920)
    out = BUILD / "titles" / a.quality
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    index, start = [], 0.0
    for shot in scene["shots"]:
        for title in shot["titles"]:
            first = round((start + title["t0"]) * fps)
            last = min(n, round((start + title["t1"]) * fps))
            if title["style"] == "end":
                last = n  # the end card stays to the last frame
            folder = out / f"{len(index):02d}_{shot['name']}"
            folder.mkdir()
            for i in range(last - first):
                img = frame(size, fonts, title, i / fps, (last - first) / fps)
                img.save(folder / f"{i + 1:04d}.png", compress_level=1)
            index.append({"dir": folder.name, "start": first + 1, "length": last - first})
            print(f"  {folder.name:18s} {title['text']}")
        start += shot["duration"]
    (out / "index.json").write_text(json.dumps(index, indent=1))
    print(f"{len(index)} titles written to {out.relative_to(HERE.parent)}")


if __name__ == "__main__":
    main()
