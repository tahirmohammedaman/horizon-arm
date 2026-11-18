"""Which film the pipeline is making, and where its files go.

The launch film (v1) is the default and keeps the paths it always had: its
storyboard is video/storyboard.py, it builds in video/build/ and cuts to
video/out/horizon-arm.mp4. Every other film is a storyboard in video/films/<name>.py;
it builds in video/build/<name>/ and cuts to video/out/horizon-arm-<name>.mp4.

`make.py --film NAME` sets HORIZON_FILM for every script it runs (the export,
Blender, titles, sound), and they all ask `current()` here. Plain Python, so the
Blender scripts can import it too.
"""

import importlib
import os
from pathlib import Path

VIDEO = Path(__file__).resolve().parent
LAUNCH = "launch"
ENV = "HORIZON_FILM"
RESERVED = {"frames", "scene", "sound", "stills", "titles"}  # v1's folders in build/


def names() -> list[str]:
    films = sorted(p.stem for p in (VIDEO / "films").glob("*.py") if not p.stem.startswith("_"))
    return [LAUNCH, *(n for n in films if n not in RESERVED)]


class Film:
    def __init__(self, name: str):
        if name not in names():
            raise SystemExit(f"no film '{name}': choose from {', '.join(names())}")
        self.name = name
        launch = name == LAUNCH
        self.build = VIDEO / "build" if launch else VIDEO / "build" / name
        self.out = VIDEO / "out" / ("horizon-arm.mp4" if launch else f"horizon-arm-{name}.mp4")
        self.scene = self.build / "scene"
        self.score = self.build / "sound" / f"{self.out.stem}-score.wav"
        self.preview = self.build / "preview.mp4"
        self.blend = self.build / f"{self.out.stem}.blend"

    def storyboard(self):
        return importlib.import_module(
            "storyboard" if self.name == LAUNCH else f"films.{self.name}"
        )


def current() -> Film:
    return Film(os.environ.get(ENV, LAUNCH))
