"""Render the pictures used in the docs into docs/images/.

    uv run python -m ocp_viewer --port 3940      # in another terminal, then open
                                                 # http://127.0.0.1:3940/viewer in a browser
    OCP_PORT=3940 uv run cad/render.py           # all pictures
    OCP_PORT=3940 uv run cad/render.py hero top  # only these

The viewer draws the picture, so its browser tab must be open and visible, and
the picture takes the tab's size. This resets the viewer's camera, so use a
separate viewer rather than the one you are working in.
"""

import sys
import time
from pathlib import Path

from build123d import Compound, Pos
from ocp_vscode import Camera, save_screenshot, show
from PIL import Image, ImageChops

import config as C
import effector
import link1
import link2
import pieces
import shoulder
import spine
from assembly import arm_locations, build_assembly
from kinematics import ik, target_xy

OUT = Path(__file__).parent.parent / "docs" / "images"
WIDTH = 1400  # pixels, after cropping to the model


def scene(square: str, z: float, carry: str | None = None, **options) -> Compound:
    (t1, t2), _ = ik(*target_xy(square))
    squares = {k: v for k, v in pieces.start_squares().items() if k != options.pop("lifted", None)}
    return build_assembly(t1, t2, z, squares=squares, carry=carry, **options)


def arm_closeup() -> Compound:
    """The arm alone with see-through housings."""
    lift = 40.0
    loc = arm_locations(60, 75, lift)
    return Compound(
        label="arm",
        children=[
            spine.build(lift, xray=True),
            loc["pod"] * shoulder.build(xray=True),
            loc["link1"] * link1.build(xray=True),
            loc["link2"] * link2.build(xray=True),
            loc["effector"] * effector.build(),
        ],
    )


def plan_view() -> Compound:
    """Parked, seen from straight above, without the lamp that would hide the board."""
    parts = [p for p in build_assembly(*C.PARK).children if p.label != "camera lamp"]
    return Compound(label="plan", children=parts)


def piece_row() -> Compound:
    row = [
        Pos(i * 42, 0) * pieces.piece(kind, C.PIECE_WHITE if i % 2 == 0 else C.PIECE_BLACK)
        for i, kind in enumerate(C.PIECE_H)
    ]
    return Compound(label="crowned set", children=row)


# name -> (model builder, camera position, camera target, zoom, orthographic)
SHOTS = {
    "hero": (
        lambda: scene("f3", C.Z_TRAVEL - 30, carry="N", lifted="g1"),
        (-620, 900, 640),
        (0, 110, 250),
        1.0,
        False,
    ),
    "park": (lambda: build_assembly(*C.PARK), (-640, -700, 560), (0, 60, 200), 1.0, False),
    "plan": (plan_view, (0, 150, 1500), (0, 150, 0), 1.0, True),
    "arm_xray": (arm_closeup, (330, 420, 420), (40, 60, 190), 1.6, False),
    "pieces": (piece_row, (105, -260, 170), (105, 0, 22), 1.0, False),
}


def render(name: str):
    build, position, target, zoom, ortho = SHOTS[name]
    show(
        build(),
        reset_camera=Camera.RESET,
        position=position,
        target=target,
        zoom=zoom,
        up="Z",
        ortho=ortho,
        axes=False,
        axes0=False,
        grid=(False, False, False),
        glass=True,
        tools=False,
    )
    time.sleep(4)  # let the browser finish drawing
    png = OUT / f"{name}.png"
    save_screenshot(str(png), timeout_s=30)

    # The screenshot is transparent and mostly empty: put it on white, crop, shrink.
    shot = Image.open(png).convert("RGBA")
    page = Image.new("RGBA", shot.size, "white")
    page.alpha_composite(shot)
    page = page.convert("RGB")
    box = ImageChops.difference(page, Image.new("RGB", page.size, "white")).getbbox()
    page = page.crop(box)
    page.thumbnail((WIDTH, WIDTH))
    page.save(OUT / f"{name}.jpg", quality=88)
    png.unlink()
    print(f"  {name}.jpg  {page.size[0]}x{page.size[1]}")


def main():
    names = sys.argv[1:] or list(SHOTS)
    unknown = [n for n in names if n not in SHOTS]
    if unknown:
        raise SystemExit(f"unknown picture: {', '.join(unknown)}. Choose from {', '.join(SHOTS)}")
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        render(name)


if __name__ == "__main__":
    main()
