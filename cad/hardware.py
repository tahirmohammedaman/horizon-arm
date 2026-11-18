"""Placeholders for bought parts: motors, pulleys, belts, bearings, rods, extrusion, rail.

Each function returns shapes in a local frame described in its docstring.
Every shape gets a label and colour so the viewer tree stays readable.
"""

from build123d import (
    Box,
    Circle,
    Color,
    Compound,
    Cylinder,
    Pos,
    Rectangle,
    RectangleRounded,
    Shape,
    chamfer,
    extrude,
    make_hull,
    offset,
)

import config as C


def tag(shape: Shape, label: str, color: str, alpha: float = 1.0) -> Shape:
    """Set the viewer label and colour of a shape and return it."""
    shape.label = label
    shape.color = Color(color, alpha)
    return shape


def nema17(length: float = C.NEMA17_L, label: str = "nema17") -> Compound:
    """NEMA 17 stepper. Mounting face on z=0, body below (-Z), shaft up (+Z)."""
    s = C.NEMA17
    cap = min(8.0, length / 4)  # aluminium end caps, black stator stack between
    outline = chamfer(Rectangle(s, s).vertices(), 4)
    front_cap = Pos(0, 0, -cap) * extrude(outline, cap)
    half = C.NEMA17_HOLE_SPACING / 2
    for x, y in ((-half, -half), (-half, half), (half, -half), (half, half)):
        front_cap -= Pos(x, y, -2) * Cylinder(1.5, 4)  # M3 mounting holes
    stack = Pos(0, 0, -(length - cap)) * extrude(offset(outline, -0.6), length - 2 * cap)
    rear_cap = Pos(0, 0, -length) * extrude(outline, cap)
    boss = Pos(0, 0, 1) * Cylinder(11, 2)
    shaft = Pos(0, 0, C.NEMA17_SHAFT_L / 2) * Cylinder(C.NEMA17_SHAFT_D / 2, C.NEMA17_SHAFT_L)
    return Compound(
        label=label,
        children=[
            tag(front_cap, "front cap", C.ALUMINIUM),
            tag(stack, "stator", C.MOTOR_BLACK),
            tag(rear_cap, "rear cap", C.ALUMINIUM),
            tag(boss, "boss", C.ALUMINIUM),
            tag(shaft, "shaft", C.STEEL),
        ],
    )


def pulley(teeth: int, label: str, width: float = C.BELT_W, color: str = C.ALUMINIUM) -> Shape:
    """GT2 pulley with flanges. Centred on the origin, axis along Z, belt band at z=0."""
    r = C.pitch_d(teeth) / 2
    hub = Cylinder(r - 0.4, width + 1)
    flanges = [Pos(0, 0, z) * Cylinder(r + 1.5, 1) for z in (-(width + 2) / 2, (width + 2) / 2)]
    return tag(hub + flanges, label, color)


def belt(center_distance: float, teeth_a: int, teeth_b: int, label: str) -> Shape:
    """Closed GT2 belt loop: pulley A at the origin, pulley B at +X, band centred on z=0."""
    ra, rb = C.pitch_d(teeth_a) / 2, C.pitch_d(teeth_b) / 2
    t = 1.4  # belt thickness

    def loop(grow):
        return make_hull(
            Circle(ra + grow).edges() + (Pos(center_distance, 0) * Circle(rb + grow)).edges()
        )

    band = loop(t / 2) - loop(-t / 2)
    return tag(Pos(0, 0, -C.BELT_W / 2) * extrude(band, C.BELT_W), label, C.BELT)


def bearing(size: tuple[float, float, float], label: str) -> Shape:
    """Ball bearing ring (OD, ID, width), centred on the origin, axis along Z."""
    od, id_, width = size
    return tag(Cylinder(od / 2, width) - Cylinder(id_ / 2, width), label, C.STEEL)


def rod(d: float, length: float, label: str, color: str = C.STEEL) -> Shape:
    """Round rod or tube standing on z=0, axis along Z."""
    return tag(Pos(0, 0, length / 2) * Cylinder(d / 2, length), label, color)


def extrusion(width: float, depth: float, length: float, label: str) -> Shape:
    """Slotted aluminium extrusion (2020 / 2040 style) standing on z=0, axis along Z.

    `width` along X, `depth` along Y; one T-slot per 20 mm of each face.
    """
    profile = RectangleRounded(width, depth, 1.5)
    slot = 6.2
    for i in range(round(width / 20)):
        x = -width / 2 + 10 + 20 * i
        for y in (-depth / 2 + 3, depth / 2 - 3):
            profile -= Pos(x, y) * Rectangle(slot, 6.2)
    for i in range(round(depth / 20)):
        y = -depth / 2 + 10 + 20 * i
        for x in (-width / 2 + 3, width / 2 - 3):
            profile -= Pos(x, y) * Rectangle(6.2, slot)
    return tag(extrude(profile, length), label, C.ANODISED)


def linear_rail(length: float, label: str) -> Shape:
    """MGN12 rail standing on z=0: base on the y=0 plane, running surface toward +Y."""
    rail = Pos(0, C.RAIL_H / 2, length / 2) * Box(C.RAIL_W, C.RAIL_H, length)
    return tag(rail, label, C.STEEL)


def rail_block(label: str) -> Shape:
    """MGN12H block, centred on z=0, on a rail whose base is the y=0 plane."""
    width, length, body = C.RAIL_BLOCK
    block = Pos(0, C.RAIL_STACK - body / 2, 0) * Box(width, body, length)
    return tag(block, label, C.ALUMINIUM)


def coupler(label: str) -> Shape:
    """5-to-8 mm shaft coupler standing on z=0."""
    return tag(Pos(0, 0, C.Z_COUPLER_H / 2) * Cylinder(9.5, C.Z_COUPLER_H), label, C.ALUMINIUM)


def lead_nut(label: str) -> Shape:
    """T8 flanged brass nut: flange on z=0, barrel below it."""
    nut = Pos(0, 0, 1.75) * Cylinder(11, 3.5) + Pos(0, 0, -5) * Cylinder(5.1, 10)
    return tag(nut - Cylinder(C.LEADSCREW_D / 2, 40), label, C.BRASS)
