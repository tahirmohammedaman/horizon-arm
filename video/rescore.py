"""Lay an alternative score on a film's finished cut, without re-rendering anything.

    uv run video/rescore.py hype            # -> video/out/horizon-arm-alt-hype.mp4
    uv run video/rescore.py phase --from video/build/anatomy/preview.mp4

Generates the score (sound.py --score NAME, see sound_alts.py), then copies the
picture of the cut (the film's final MP4 by default) untouched and adds the new
track as edit.py would: cut to the film's length, faded over the last two seconds,
AAC 256 kb/s. The cut is never changed; an older MP4 of the same name is kept.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import film as films
from make import keep

FILM = films.current()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("score", help="the score's name in sound_alts.SCORES")
    p.add_argument("--from", dest="cut", help="the cut to rescore (default: the film's MP4)")
    a = p.parse_args()
    cut = Path(a.cut).resolve() if a.cut else FILM.out
    if not cut.exists():
        raise SystemExit(f"no cut at {cut}: render the film first")
    env = dict(os.environ, **{films.ENV: FILM.name})
    subprocess.run(
        [sys.executable, str(HERE / "sound.py"), "--score", a.score], check=True, env=env
    )
    track = FILM.score.with_name(f"{FILM.score.stem}-{a.score}.wav")
    length = json.loads((FILM.scene / "scene.json").read_text())
    length = length["frames"] / length["fps"]
    suffix = "" if cut == FILM.out else f"-{cut.stem}"
    out = FILM.out.with_name(f"{FILM.out.stem}-alt-{a.score}{suffix}.mp4")
    keep(out)
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(cut), "-i", str(track),
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
        "-af", f"atrim=0:{length},afade=t=out:st={length - 2}:d=2",
        "-c:a", "aac", "-b:a", "256k", "-t", f"{length}", "-movflags", "+faststart", str(out),
    ]  # fmt: skip
    subprocess.run(cmd, check=True)
    print(f"rescored: {out.relative_to(HERE.parent)} (picture from {cut.name}, score {a.score})")


if __name__ == "__main__":
    main()
