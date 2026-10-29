"""Export every printed part to STL and STEP, plus a full assembly STEP.

    uv run cad/export.py

Writes to cad/out/ (gitignored):
  <part>/<body>.stl and .step   one file per printed body, in its part's local frame
  horizon-arm.step              the posed assembly with colours, for other CAD tools
"""

from pathlib import Path

from build123d import export_step, export_stl

import base
import board
import camera_mast
import config as C
import effector
import link1
import link2
import pieces
import z_carriage
from assembly import build_assembly

OUT = Path(__file__).parent / "out"
PARTS = {
    "base": base,
    "link1": link1,
    "link2": link2,
    "z_carriage": z_carriage,
    "effector": effector,
    "board": board,
    "pieces": pieces,
    "camera_mast": camera_mast,
}


def file_name(label: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in label.lower()).strip("_")


def main():
    count = 0
    for part_name, module in PARTS.items():
        folder = OUT / part_name
        folder.mkdir(parents=True, exist_ok=True)
        for body in module.printed():
            stem = folder / file_name(body.label)
            export_stl(body, stem.with_suffix(".stl"))
            export_step(body, stem.with_suffix(".step"))
            count += 1
            print(f"  {stem.relative_to(OUT)}.stl/.step")

    t1, t2, z = C.PARK
    export_step(build_assembly(t1, t2, z), OUT / "horizon-arm.step")
    print(f"{count} printed bodies + horizon-arm.step written to {OUT}")


if __name__ == "__main__":
    main()
