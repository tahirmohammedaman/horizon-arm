"""Export every printed part to STL and STEP, plus a full assembly STEP.

    uv run cad/export.py

Writes to cad/out/ (gitignored):
  <part>/<body>.stl and .step   one file per printed body, in its part's local frame
  horizon-arm.step              the parked assembly with colours, for other CAD tools

Also checks every body against the print bed (PRINT_BED in config.py), turning
it about Z to find the best fit. Exits with status 1 if a body does not fit.
"""

from pathlib import Path

from build123d import Rot, export_step, export_stl

import board
import config as C
import effector
import lamp
import link1
import link2
import pieces
import shoulder
import spine
import storage
from assembly import build_assembly

OUT = Path(__file__).parent / "out"
PARTS = {
    "spine": spine,
    "shoulder": shoulder,
    "link1": link1,
    "link2": link2,
    "effector": effector,
    "lamp": lamp,
    "board": board,
    "storage": storage,
    "pieces": pieces,
}


def file_name(label: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in label.lower()).strip("_")


def bed_footprint(body) -> tuple[float, float]:
    """Smallest square bed the body fits on (turned about Z), and the angle used."""
    best = (float("inf"), 0.0)
    for angle in range(0, 180, 5):
        size = (Rot(Z=angle) * body).bounding_box().size
        best = min(best, (max(size.X, size.Y), float(angle)))
    return best


def main():
    count, too_big = 0, []
    for part_name, module in PARTS.items():
        folder = OUT / part_name
        folder.mkdir(parents=True, exist_ok=True)
        for body in module.printed():
            stem = folder / file_name(body.label)
            export_stl(body, stem.with_suffix(".stl"))
            export_step(body, stem.with_suffix(".step"))
            count += 1
            need, angle = bed_footprint(body)
            note = "" if angle == 0 else f" (turned {angle:.0f} deg)"
            if need > C.PRINT_BED:
                too_big.append(body.label)
                note += "   TOO BIG"
            print(f"  {stem.relative_to(OUT)!s:42s} needs {need:5.0f} mm bed{note}")

    t1, t2, z = C.PARK
    export_step(build_assembly(t1, t2, z), OUT / "horizon-arm.step")
    print(f"{count} printed bodies + horizon-arm.step written to {OUT}")
    if too_big:
        raise SystemExit(f"do not fit a {C.PRINT_BED:.0f} mm bed: {', '.join(too_big)}")
    print(f"all fit a {C.PRINT_BED:.0f} mm bed")


if __name__ == "__main__":
    main()
