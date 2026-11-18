"""Make the launch film: CAD -> Blender -> MP4, in one command.

    uv run video/make.py stills             # one frame per shot -> video/build/stills.jpg (~1 min)
    uv run video/make.py preview            # 960x540 film -> video/build/preview.mp4
    uv run video/make.py final              # 1920x1080 film -> video/out/horizon-arm.mp4
    uv run video/make.py edit [--quality final]   # re-cut only: titles or music changed
    uv run video/make.py pack               # zip for rendering elsewhere with only Blender

Options:
    --frames A-B     render only these frames (1-based); the cut needs them all
    --at F,F,...     stills at these frames instead of one per shot
    --music FILE     soundtrack (default: the first audio file in video/music/, else
                     the score sound.py generates from the timeline)
    --no-music       silent cut
    --skip-export    reuse video/build/scene/ (CAD unchanged since the last run)

Every run re-exports the CAD first, so design changes show up. Rendered frames are
kept between runs and only redone when the scene, the Blender scripts or the
quality change; an interrupted render resumes where it stopped.
Set BLENDER to the command that starts Blender if `blender` is not on PATH
(e.g. BLENDER="flatpak run org.blender.Blender").
"""

import argparse
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
MUSIC = HERE / "music"
AUDIO = (".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac")
FINAL = HERE / "out" / "horizon-arm.mp4"
SCORE = BUILD / "sound" / "horizon-arm-score.wav"  # written by sound.py
PREVIEW = BUILD / "preview.mp4"


def run(cmd, what):
    print(f"--- {what}", flush=True)
    t = time.time()
    result = subprocess.run(cmd, check=False)
    if result.returncode:
        raise SystemExit(f"{what} failed (exit {result.returncode})")
    print(f"--- {what}: {time.time() - t:.0f} s", flush=True)


def blender_command() -> list[str]:
    """BLENDER if set (a path, or a command such as "flatpak run org.blender.Blender"),
    else `blender` on PATH, else the newest standard Windows install."""
    env = os.environ.get("BLENDER")
    if env:
        return [env] if Path(env).exists() else shlex.split(env)
    if shutil.which("blender"):
        return ["blender"]
    found = sorted(
        Path(os.environ.get("ProgramFiles", "C:/Program Files")).glob(
            "Blender Foundation/Blender*/blender.exe"
        )
    )
    if found:
        return [str(found[-1])]
    raise SystemExit("Blender not found: put it on PATH or set BLENDER to its path")


def blender(script, *options):
    exe = blender_command()
    return [
        *exe,
        "-b",
        "--factory-startup",
        "--python",
        str(HERE / "blender" / script),
        "--",
        *options,
    ]


def scene():
    return json.loads((BUILD / "scene" / "scene.json").read_text())


def stamp(quality):
    h = hashlib.sha1(quality.encode())
    scripts = (HERE / "cameras.py", *sorted((HERE / "blender").glob("*.py")))
    for f in (BUILD / "scene" / "scene.json", *scripts):
        h.update(f.read_bytes())
    return h.hexdigest()


def frames_dir(quality):
    """The frame folder for this quality; emptied if what it was rendered from changed."""
    folder = BUILD / "frames" / quality
    mark = folder / ".stamp"
    now = stamp(quality)
    if folder.exists() and (not mark.exists() or mark.read_text() != now):
        print(f"--- scene changed: clearing {folder.relative_to(HERE.parent)}")
        shutil.rmtree(folder)
    folder.mkdir(parents=True, exist_ok=True)
    mark.write_text(now)
    return folder


def music(a):
    """--music, else the first track in video/music/, else the generated score."""
    if a.no_music:
        return None
    if a.music:
        return str(Path(a.music).resolve())
    found = sorted(p for p in MUSIC.glob("*") if p.suffix.lower() in AUDIO)
    if found:
        return str(found[0])
    run([sys.executable, str(HERE / "sound.py")], "soundtrack")
    return str(SCORE)


def contact_sheet(files, names, out):
    w, h, cols = 640, 360, 3
    sheet = Image.new("RGB", (cols * w, -(-len(files) // cols) * h), "black")
    for i, (f, name) in enumerate(zip(files, names, strict=True)):
        im = Image.open(f).convert("RGB").resize((w, h))
        ImageDraw.Draw(im).text((8, 6), name, fill=(255, 200, 0))
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(out, quality=90)


def cut(quality, a):
    s = scene()
    folder = BUILD / "frames" / quality
    have = len(list(folder.glob("[0-9][0-9][0-9][0-9].png")))
    if have < s["frames"]:
        print(f"--- {have}/{s['frames']} frames rendered: render them all before cutting")
        return
    out = FINAL if quality == "final" else PREVIEW
    track = music(a)
    print(f"--- music: {track or 'none'}")
    options = ["--frames", str(folder), "--titles", str(BUILD / "titles" / quality)]
    options += ["--out", str(out), "--fps", str(s["fps"])] + (["--music", track] if track else [])
    run(blender("edit.py", *options), "cut")
    print(f"film: {out.relative_to(HERE.parent)}")


def pack(a):
    """video/out/horizon-arm-film.zip: scene, final titles, Blender scripts, launchers.
    The layout mirrors the repo, so the scripts run unchanged."""
    out = HERE / "out" / "horizon-arm-film.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    root = "horizon-arm-film"
    files = {f"{root}/{f.name}": f for f in (HERE / "pack").iterdir()}
    for f in (HERE / "blender").glob("*.py"):
        files[f"{root}/video/blender/{f.name}"] = f
    files[f"{root}/video/cameras.py"] = HERE / "cameras.py"
    for f in (BUILD / "scene").iterdir():
        files[f"{root}/video/build/scene/{f.name}"] = f
    for f in (BUILD / "titles" / "final").rglob("*"):
        if f.is_file():
            files[
                f"{root}/video/build/titles/final/{f.relative_to(BUILD / 'titles' / 'final').as_posix()}"
            ] = f
    track = music(a)
    if track:
        files[f"{root}/video/music/{Path(track).name}"] = Path(track)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, f in sorted(files.items()):
            info = zipfile.ZipInfo.from_file(f, name)
            if f.suffix == ".sh":
                info.external_attr = 0o755 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes())
        z.writestr(
            f"{root}/video/music/README.txt",
            "The soundtrack. horizon-arm-score.wav is the generated score; to use your own\n"
            "track instead, delete it and put yours here (mp3, wav, flac, ogg, m4a, aac).\n",
        )
    print(
        f"pack: {out.relative_to(HERE.parent)} ({out.stat().st_size / 1e6:.0f} MB, music: {track or 'none'})"
    )


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("command", choices=("stills", "preview", "final", "edit", "export", "pack"))
    p.add_argument("--quality", choices=("preview", "final"), default="preview")
    p.add_argument("--frames")
    p.add_argument("--at")
    p.add_argument("--music")
    p.add_argument("--no-music", action="store_true")
    p.add_argument("--skip-export", action="store_true")
    a = p.parse_args()
    py = [sys.executable]

    if a.command == "edit":
        run([*py, str(HERE / "titles.py"), "--quality", a.quality], "titles")
        cut(a.quality, a)
        return
    if not a.skip_export or not (BUILD / "scene" / "scene.json").exists():
        run([*py, str(HERE / "export_scene.py")], "export CAD")
    if a.command == "export":
        return

    if a.command == "pack":
        run([*py, str(HERE / "titles.py"), "--quality", "final"], "titles")
        pack(a)
        return

    if a.command == "stills":
        s = scene()
        starts, t = [], 0.0
        for shot in s["shots"]:
            starts.append((shot["name"], round((t + shot["duration"] * 0.6) * s["fps"]) + 1))
            t += shot["duration"]
        picks = [(f"frame {f}", int(f)) for f in a.at.split(",")] if a.at else starts
        out = BUILD / "stills"
        shutil.rmtree(out, ignore_errors=True)
        run(
            blender(
                "scene.py",
                "--quality",
                a.quality,
                "--out",
                str(out),
                "--stills",
                ",".join(str(f) for _, f in picks),
            ),
            "stills",
        )
        at = ",".join(str(f) for _, f in picks)
        run([*py, str(HERE / "titles.py"), "--quality", a.quality, "--at", at], "graphics")
        files = [out / f"still_{f:04d}.png" for _, f in picks]
        contact_sheet(files, [f"{name}  ({f})" for name, f in picks], BUILD / "stills.jpg")
        print(f"stills: {out.relative_to(HERE.parent)}, contact sheet: build/stills.jpg")
        return

    quality = a.command
    folder = frames_dir(quality)
    options = ["--quality", quality, "--out", str(folder), "--save"]
    if a.frames:
        options += ["--frames", a.frames]
    run(blender("scene.py", *options), f"render {quality} frames")
    run([*py, str(HERE / "titles.py"), "--quality", quality], "titles")
    cut(quality, a)


if __name__ == "__main__":
    main()
