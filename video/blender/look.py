"""The look: materials, the dark studio, the light rig and the compositor.

Runs inside Blender (imported by scene.py). Sizes are in metres, as in the scene.
Every light level that changes during the film is a "channel" (see LIGHTS in
storyboard.py); `channels` maps each channel to the (datablock, data path, scale)
triples that scene.py keys over time.
"""

import math

import bpy
from mathutils import Vector

ORANGE = (1.0, 0.25, 0.03)  # glow colour of the horizon accents (linear)


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgb(h: str) -> tuple[float, float, float, float]:
    r, g, b = (srgb_to_linear(int(h[i : i + 2], 16) / 255) for i in (1, 3, 5))
    return (r, g, b, 1.0)


# --- Materials -----------------------------------------------------------------------

# Palette name (config.py) -> surface. "print" adds faint layer lines in close-ups.
SURFACES = {
    "WHITE": {"rough": 0.42, "print": True, "sss": 0.08},
    "GRAPHITE": {"rough": 0.5, "print": True},
    "ACCENT": {"rough": 0.35, "print": True, "glow": 1.5},
    "STEEL": {"metal": 1.0, "rough": 0.2},
    "ALUMINIUM": {"metal": 1.0, "rough": 0.3},
    "ANODISED": {"metal": 1.0, "rough": 0.32},
    "MOTOR_BLACK": {"rough": 0.45},
    "BELT": {"rough": 0.8},
    "BRASS": {"metal": 1.0, "rough": 0.25},
    "CARBON": {"rough": 0.3, "coat": 0.6},
    "PCB": {"rough": 0.35},
    "LENS": {"rough": 0.03, "coat": 1.0},
    "DIFFUSER": {"rough": 0.6, "sss": 0.3},
    "DECK": {"rough": 0.55},
    "BOARD_FRAME": {"rough": 0.45, "print": True},
    "BOARD_LIGHT": {"rough": 0.45, "print": True},
    "BOARD_DARK": {"rough": 0.45, "print": True},
    "PIECE_WHITE": {"rough": 0.3, "print": True, "sss": 0.1},
    "PIECE_BLACK": {"rough": 0.32, "print": True},
}


class Materials:
    """Builds one material per colour (plus the lit variants) and records the
    emission sockets that light channels drive."""

    def __init__(self, palette: dict[str, str]):
        self.palette = palette  # name -> hex
        self.cache = {}
        self.channels = {}  # channel -> [(id_data, data_path, scale)]

    def get(self, hex_color: str, role: str | None, lit: str | None = None, strength=0.0):
        """Material for a colour. `lit` = the channel that drives its emission."""
        key = (hex_color, lit, strength)
        if key in self.cache:
            return self.cache[key]
        spec = SURFACES.get(role or "", {"rough": 0.45})
        name = f"{role or hex_color}{'_' + lit if lit else ''}{'_' + str(strength) if lit else ''}"
        mat = bpy.data.materials.new(name)
        nt = mat.node_tree if mat.node_tree else None
        if nt is None:
            mat.use_nodes = True
            nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        color = hex_rgb(hex_color)
        inp = bsdf.inputs
        inp["Base Color"].default_value = color
        inp["Metallic"].default_value = spec.get("metal", 0.0)
        inp["Roughness"].default_value = spec["rough"]
        inp["Coat Weight"].default_value = spec.get("coat", 0.0)
        if spec.get("sss"):
            inp["Subsurface Weight"].default_value = spec["sss"]
            inp["Subsurface Radius"].default_value = (0.002, 0.0015, 0.001)
        if spec.get("print"):
            self._layer_lines(nt, bsdf)
        if lit:
            glow = ORANGE if role == "ACCENT" else (1.0, 0.82, 0.62)
            inp["Emission Color"].default_value = (*glow, 1.0)
            inp["Emission Strength"].default_value = 0.0
            path = f'nodes["{bsdf.name}"].inputs["Emission Strength"].default_value'
            self.channels.setdefault(lit, []).append((nt, path, strength))
        self.cache[key] = mat
        return mat

    @staticmethod
    def _layer_lines(nt, bsdf):
        """0.2 mm print layers along the part's Z, faded out with camera distance so
        wide shots do not shimmer."""
        n, links = nt.nodes, nt.links
        coord = n.new("ShaderNodeTexCoord")
        xyz = n.new("ShaderNodeSeparateXYZ")
        wave = n.new("ShaderNodeMath")
        wave.operation = "SINE"
        scale = n.new("ShaderNodeMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = 2 * math.pi / 0.0002
        camera = n.new("ShaderNodeCameraData")
        fade = n.new("ShaderNodeMapRange")
        fade.inputs["From Min"].default_value = 0.15
        fade.inputs["From Max"].default_value = 0.6
        fade.inputs["To Min"].default_value = 0.12
        fade.inputs["To Max"].default_value = 0.0
        bump = n.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.00002
        links.new(coord.outputs["Object"], xyz.inputs[0])
        links.new(xyz.outputs["Z"], scale.inputs[0])
        links.new(scale.outputs[0], wave.inputs[0])
        links.new(wave.outputs[0], bump.inputs["Height"])
        links.new(camera.outputs["View Distance"], fade.inputs["Value"])
        links.new(fade.outputs["Result"], bump.inputs["Strength"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def object_material(mats: Materials, obj: dict):
    """Pick the material of a CAD object; the lit parts get an emission channel."""
    role, name = obj["role"], obj["name"].lower()
    if role == "ACCENT":
        if "nose light" in name:
            return mats.get(obj["color"], role, "nose", 8.0)
        bright = any(k in name for k in ("light", "horizon line", "lens ring", "paddle ring"))
        return mats.get(obj["color"], role, "power", 6.0 if bright else 1.5)
    if role == "DIFFUSER":
        return mats.get(obj["color"], role, "ring", 12.0)
    return mats.get(obj["color"], role)


# --- Studio --------------------------------------------------------------------------


def cyclorama(mats: Materials):
    """Dark sweep behind and under the machine, with the orange horizon glowing on
    the back wall. Floor at the deck plate's underside."""
    floor_z, wall_y, radius, width = -0.012, -2.6, 1.4, 16.0
    profile = [(6.0, floor_z)]
    for i in range(17):  # quarter circle from the floor up into the wall
        a = math.radians(90 * i / 16)
        profile.append(
            (wall_y + radius - radius * math.sin(a), floor_z + radius - radius * math.cos(a))
        )
    profile.append((wall_y, 5.0))
    verts, faces = [], []
    for x in (-width / 2, width / 2):
        verts += [(x, y, z) for y, z in profile]
    n = len(profile)
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    me = bpy.data.meshes.new("cyclorama")
    me.from_pydata(verts, [], faces)
    me.shade_smooth()
    obj = bpy.data.objects.new("cyclorama", me)
    bpy.context.scene.collection.objects.link(obj)

    mat = bpy.data.materials.new("studio")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.012, 0.013, 0.015, 1)
    bsdf.inputs["Roughness"].default_value = 0.55  # satin: soft reflections, no hot spots
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    bsdf.inputs["Emission Color"].default_value = (*ORANGE, 1)
    # emission = glow * band(z on the wall) * falloff(x)
    n, links = nt.nodes, nt.links
    coord = n.new("ShaderNodeTexCoord")
    xyz = n.new("ShaderNodeSeparateXYZ")
    links.new(coord.outputs["Object"], xyz.inputs[0])

    def gauss(socket, centre, width):
        d = n.new("ShaderNodeMath")
        d.operation = "SUBTRACT"
        d.inputs[1].default_value = centre
        links.new(socket, d.inputs[0])
        q = n.new("ShaderNodeMath")
        q.operation = "DIVIDE"
        q.inputs[1].default_value = width
        links.new(d.outputs[0], q.inputs[0])
        sq = n.new("ShaderNodeMath")
        sq.operation = "MULTIPLY"
        links.new(q.outputs[0], sq.inputs[0])
        links.new(q.outputs[0], sq.inputs[1])
        neg = n.new("ShaderNodeMath")
        neg.operation = "MULTIPLY"
        neg.inputs[1].default_value = -1.0
        links.new(sq.outputs[0], neg.inputs[0])
        e = n.new("ShaderNodeMath")
        e.operation = "EXPONENT"
        links.new(neg.outputs[0], e.inputs[0])
        return e.outputs[0]

    line = gauss(xyz.outputs["Z"], 0.62, 0.035)  # the bright horizon line
    haze = gauss(xyz.outputs["Z"], 0.6, 0.3)  # its soft halo
    mix = n.new("ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = 0.03
    links.new(haze, mix.inputs[0])
    links.new(line, mix.inputs[2])
    across = gauss(xyz.outputs["X"], 0.0, 2.6)
    total = n.new("ShaderNodeMath")
    total.operation = "MULTIPLY"
    links.new(mix.outputs[0], total.inputs[0])
    links.new(across, total.inputs[1])
    level = n.new("ShaderNodeMath")
    level.operation = "MULTIPLY"
    level.inputs[1].default_value = 0.0  # keyed by the glow channel
    links.new(total.outputs[0], level.inputs[0])
    links.new(level.outputs[0], bsdf.inputs["Emission Strength"])
    path = f'nodes["{level.name}"].inputs[1].default_value'
    mats.channels.setdefault("glow", []).append((nt, path, 6.0))
    obj.data.materials.append(mat)
    return obj


def world(haze: float):
    w = bpy.data.worlds.new("studio")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    bg.inputs["Color"].default_value = (0.0015, 0.0016, 0.002, 1)
    bg.inputs["Strength"].default_value = 1.0
    if haze > 0:
        vol = nt.nodes.new("ShaderNodeVolumePrincipled")
        vol.inputs["Density"].default_value = haze
        vol.inputs["Anisotropy"].default_value = 0.3
        nt.links.new(vol.outputs[0], nt.nodes["World Output"].inputs["Volume"])


def light(name, kind, location, target, energy, color=(1, 1, 1), size=(1.0, 1.0), volume=0.2):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = color
    data.volume_factor = volume
    if kind == "AREA":
        data.shape = "RECTANGLE"
        data.size, data.size_y = size
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(obj)
    return obj


def rig(mats: Materials, lamp_xyz: Vector, mate_xyz: Vector):
    """Key, top, two rim strips, a low orange kicker, the camera lamp's ring light,
    and a hot spot on the mated king. Their energies are the level at channel value 1."""
    cool, warm = (0.86, 0.93, 1.0), (1.0, 0.9, 0.8)
    rigs = {
        "key": [
            light("key", "AREA", (1.5, 1.7, 1.5), (0, 0.1, 0.2), 110, warm, (1.8, 1.2), 0.05),
            light("top", "AREA", (0.0, 0.25, 2.0), (0, 0.2, 0), 45, (1, 1, 1), (1.4, 1.4), 0.05),
            light("fill", "AREA", (-1.8, 0.9, 0.6), (0, 0.1, 0.25), 18, cool, (1.5, 1.0), 0.05),
        ],
        "rim": [
            light("rim L", "AREA", (-1.1, -1.0, 1.0), (0, -0.05, 0.3), 90, cool, (0.12, 1.8), 0.3),
            light("rim R", "AREA", (1.1, -1.0, 1.0), (0, -0.05, 0.3), 90, cool, (0.12, 1.8), 0.3),
        ],
        "glow": [
            light("kicker", "AREA", (0, -1.2, 0.15), (0, 0.3, 0.1), 20, ORANGE, (2.4, 0.15), 0.5),
        ],
        "ring": [
            light(
                "ring light",
                "SPOT",
                lamp_xyz - Vector((0, 0, 0.03)),
                lamp_xyz - Vector((0, 0, 1)),
                25,
                (1.0, 0.93, 0.85),
                volume=1.0,
            )
        ],
        "mate": [
            light(
                "mate spot",
                "SPOT",
                mate_xyz + Vector((0.18, 0.32, 0.55)),
                mate_xyz,
                30,
                ORANGE,
                volume=1.6,
            )
        ],
    }
    mate = rigs["mate"][0].data
    mate.spot_size = math.radians(16)
    mate.spot_blend = 0.6
    mate.shadow_soft_size = 0.01
    spot = rigs["ring"][0].data
    spot.spot_size = math.radians(64)
    spot.spot_blend = 0.35
    spot.shadow_soft_size = 0.045
    for channel, objs in rigs.items():
        for obj in objs:
            mats.channels.setdefault(channel, []).append((obj.data, "energy", obj.data.energy))
            obj.data.energy = 0.0
    return rigs


# --- Render and compositor -----------------------------------------------------------


def render_settings(scene, quality: str, resolution: tuple[int, int]):
    final = quality == "final"
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    ee = scene.eevee
    ee.taa_render_samples = 64 if final else 12
    ee.use_raytracing = True
    ee.ray_tracing_method = "SCREEN"
    ee.use_shadows = True
    ee.use_volumetric_shadows = True
    ee.volumetric_tile_size = "4" if final else "8"
    ee.volumetric_samples = 64 if final else 32
    ee.volumetric_end = 6.0
    ee.use_fast_gi = True
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.5
    ee.motion_blur_steps = 2 if final else 1
    scene.render.film_transparent = False
    vs = scene.view_settings
    try:
        vs.view_transform = "AgX"
        vs.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    vs.exposure = 0.0
    ims = scene.render.image_settings
    ims.file_format = "PNG"
    ims.color_mode = "RGB"
    ims.color_depth = "8"
    ims.compression = 15


def by_id(sockets, identifier):
    return next(s for s in sockets if s.identifier == identifier)


def compositor(scene):
    """Bloom on the glowing accents, a touch of lens dispersion, and a vignette."""
    ng = bpy.data.node_groups.new("finish", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    n, links = ng.nodes, ng.links
    rl = n.new("CompositorNodeRLayers")
    rl.scene = scene
    glare = n.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 1.4
    glare.inputs["Strength"].default_value = 0.35
    glare.inputs["Size"].default_value = 0.6
    lens = n.new("CompositorNodeLensdist")
    lens.inputs["Dispersion"].default_value = 0.012
    mask = n.new("CompositorNodeEllipseMask")
    mask.inputs["Size"].default_value = (1.25, 1.1)
    blur = n.new("CompositorNodeBlur")
    blur.inputs["Size"].default_value = (300, 300)
    vignette = n.new("ShaderNodeMix")
    vignette.data_type = "RGBA"
    vignette.blend_type = "MULTIPLY"
    vignette.inputs["Factor"].default_value = 0.45
    out = n.new("NodeGroupOutput")
    links.new(rl.outputs["Image"], glare.inputs["Image"])
    links.new(glare.outputs["Image"], lens.inputs["Image"])
    links.new(mask.outputs["Mask"], blur.inputs["Image"])
    links.new(lens.outputs["Image"], by_id(vignette.inputs, "A_Color"))
    links.new(blur.outputs["Image"], by_id(vignette.inputs, "B_Color"))
    links.new(by_id(vignette.outputs, "Result_Color"), out.inputs[0])
    scene.compositing_node_group = ng
    scene.render.use_compositing = True
