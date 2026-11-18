"""Build the studio: a .blend to explore the design in (video/build/studio/).

    blender -b --factory-startup --python video/blender/studio.py -- [--render]

`uv run video/make.py studio` runs the export and this for you. The file has:
  - one collection per assembly (spine, shoulder pod, upper arm, ...), to show,
    hide or isolate in the Outliner
  - the pieces in the starting position, and on the timeline a short demo where
    the arm plays 1. e4 and 2. Nf3 and docks (Space plays it)
  - named cameras for the main views; two of them ride with the arm
  - CONTROLS, an object with an "explode" slider that pulls the arm apart
  - the daylight studio of the "Reset" film, so F12 gives a clean render
  - a START HERE guide in the Text Editor (the Scripting tab)
With --render it also renders every camera, plus an exploded view, to
video/build/studio/renders/.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import look
import scene as film_scene  # the film's helpers: meshes, baking

BUILD = HERE.parent / "build" / "studio"
BLEND = BUILD / "horizon-arm-studio.blend"
M = 0.001
LOOK = "daylight"

# CAD group -> collection, in the order they appear in the Outliner.
COLLECTIONS = {
    "spine": "1 Spine & base",
    "pod": "2 Shoulder pod",
    "link1": "3 Upper arm (link 1)",
    "link2": "4 Forearm (link 2)",
    "effector": "5 Magnet nose",
    "lamp": "6 Camera & ring light",
    "board": "7 Board",
    "storage": "8 Storage",
    "pieces": "9 Chess pieces",
    "cameras": "Cameras",
    "studio": "Studio (floor & lights)",
}

GUIDE = """\
HORIZON ARM - START HERE
========================

This file is generated from the CAD (cad/*.py). Re-running
`uv run video/make.py studio` overwrites it, so use File > Save As
to keep your own experiments somewhere else.

LOOKING AROUND (mouse over the 3D view)
  Middle mouse drag ........ orbit
  Shift + middle drag ...... pan
  Scroll wheel ............. zoom
  Numpad . (or View > Frame Selected) ... zoom to what is selected
  Home ..................... fit everything
  Numpad 1 / 3 / 7 ......... front / side / top view (Ctrl for the opposite)
  Numpad 5 ................. toggle perspective / orthographic
  ` (backtick) ............. pie menu of views, if you have no numpad
  Alt + Z .................. x-ray: see through the housings

SELECTING AND HIDING PARTS (the Outliner, top right)
  Every assembly is a collection: 1 Spine & base, 2 Shoulder pod, ...
  Click the eye icon to hide one. Ctrl + click an eye to show ONLY that one.
  Click a part in the Outliner or the 3D view to select it.
  Numpad /  ................ isolate the selection (press again to come back)
  H / Alt + H .............. hide the selection / unhide everything

THE CAMERAS
  In the Outliner, "Cameras" holds the named views (1 Hero, 2 Front, ...).
  Click the little green camera icon next to one to make it the active
  camera, then Numpad 0 to look through it.
  "5 Shoulder pod" and "6 Nose" ride with the arm during the demo.

THE DEMO MOVE
  Space ................... play / pause the timeline (bottom)
  The arm leaves its dock, plays e2-e4, then g1-f3, and docks again.
  The markers on the timeline show each pick-up and set-down.
  Drag in the timeline to scrub.

EXPLODED VIEW
  Click CONTROLS in the Outliner, press N in the 3D view, open the Item
  tab and drag "explode" (Properties panel) from 0 to 1.
  It works at any frame, even while the demo plays.

RENDERING
  F12 ...................... render a picture through the active camera
  (Image > Save As in the render window to keep it)
  Ctrl + F12 ............... render the whole demo as frames (slow)
  The renders made for you are in video/build/studio/renders/.
  Z (pie menu) > Rendered .. a live render in the viewport

MEASURING
  Units are millimetres. With a part selected, N > Item shows its
  location and size. The Measure tool (left toolbar, the ruler) measures
  between two points; hold Ctrl to snap to the geometry.

Nothing here changes the CAD: the real dimensions live in cad/config.py.
"""


def collection(key):
    coll = bpy.data.collections.new(COLLECTIONS[key])
    bpy.context.scene.collection.children.link(coll)
    return coll


def put(obj, coll, parent=None):
    coll.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def camera(name, coll, pos, target, lens=50.0, ortho=None):
    data = bpy.data.cameras.new(name)
    data.sensor_width = 36.0
    data.clip_start, data.clip_end = 0.005, 40.0
    data.display_size = 0.12  # the outline in the viewport (default 1 m crowds the model)
    if ortho:
        data.type = "ORTHO"
        data.ortho_scale = ortho
    else:
        data.lens = lens
    obj = put(bpy.data.objects.new(name, data), coll)
    obj.location = pos
    look_at(obj, target)
    return obj


def explode_driver(obj, pivot, offset, control):
    """location = pivot + offset * CONTROLS["explode"], as a simple expression (no
    Python, so it works without trusting the file's scripts)."""
    for i in range(3):
        if abs(offset[i]) < 1e-9:
            continue
        fc = obj.driver_add("location", i)
        drv = fc.driver
        drv.type = "SCRIPTED"
        var = drv.variables.new()
        var.name = "e"
        var.targets[0].id = control
        var.targets[0].data_path = '["explode"]'
        drv.expression = f"{pivot[i]:.6f} + {offset[i]:.6f} * e"


def paper_backdrop(world):
    """Past the edge of the paper sweep the camera saw the blue sky; show it paper
    white to the camera only, so the light on the model stays the same."""
    nt = world.node_tree
    bg, out = nt.nodes["Background"], nt.nodes["World Output"]
    white = nt.nodes.new("ShaderNodeBackground")
    white.inputs["Color"].default_value = (0.86, 0.86, 0.85, 1.0)
    white.inputs["Strength"].default_value = 1.0
    path = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg.outputs[0], mix.inputs[1])
    nt.links.new(white.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def set_channel(target, path, value):
    """Set a light channel's property (look.Materials records them as paths)."""
    head, _, attr = path.rpartition(".")
    owner = target.path_resolve(head) if head else target
    setattr(owner, attr, value)


def build(s, meshes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = "horizon-arm"
    sc.render.fps = s["fps"]
    sc.frame_start, sc.frame_end = 1, s["frames"]
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.length_unit = "MILLIMETERS"
    mats = look.Materials({v: k for k, v in s["palette"].items()})
    colls = {k: collection(k) for k in COLLECTIONS}

    control = bpy.data.objects.new("CONTROLS", None)
    control.empty_display_type = "SPHERE"
    control.empty_display_size = 0.02
    control.location = (0.0, -0.25, 0.0)
    sc.collection.objects.link(control)
    control["explode"] = 0.0
    control.id_properties_ui("explode").update(
        min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description="Pull the arm apart"
    )

    # Each CAD group: an empty (animated for the arm), its parts parented to it.
    groups = {}
    for g in ("spine", "pod", "link1", "link2", "effector", "lamp", "board", "storage"):
        e = bpy.data.objects.new(f"{COLLECTIONS[g]} (group)", None)
        e.empty_display_size = 0.04
        groups[g] = put(e, colls[g])
    tr = s["tracks"]
    for g in film_scene.MOVING:
        arr = np.asarray(tr[g])
        film_scene.bake_transform(groups[g], arr[:, :3], arr[:, 3])
    for o in s["objects"]:
        me = film_scene.make_mesh(o["name"], meshes, o["mesh"])
        me.materials.append(look.object_material(mats, o, LOOK))
        obj = put(bpy.data.objects.new(o["name"], me), colls[o["group"]], groups[o["group"]])
        obj.location = np.asarray(o["pivot"]) * M
        if "explode" in o:
            explode_driver(obj, obj.location, np.asarray(o["explode"]) * M, control)

    # Pieces: shared meshes per kind; the e2 pawn and g1 knight move in the demo.
    body_mesh, cap_mesh = {}, {}
    for p in s["pieces"]:
        k = p["kind"]
        if k not in body_mesh:
            body_mesh[k] = film_scene.make_mesh(f"piece {k}", meshes, f"piece_{k}_body")
            cap_mesh[k] = film_scene.make_mesh(f"cap {k}", meshes, f"piece_{k}_cap")
            cap_mesh[k].materials.append(mats.get(s["palette"]["STEEL"], "STEEL"))
        role = "PIECE_WHITE" if p["color"] == "white" else "PIECE_BLACK"
        name = {"K": "king", "Q": "queen", "R": "rook", "B": "bishop", "N": "knight", "P": "pawn"}
        body = put(
            bpy.data.objects.new(f"{p['color']} {name[k]} {p['id']}", body_mesh[k]),
            colls["pieces"],
        )
        mat = mats.get(s["palette"][role], role)
        if not body.data.materials:
            body.data.materials.append(mat)
        body.material_slots[0].link = "OBJECT"
        body.material_slots[0].material = mat
        put(bpy.data.objects.new(f"cap {p['id']}", cap_mesh[k]), colls["pieces"], body)
        x, y, z, rz = p["pose"]
        body.location = (x * M, y * M, z * M)
        body.rotation_euler = (0, 0, np.radians(rz))
        if p["id"] in s["piece_tracks"]:
            arr = np.asarray(s["piece_tracks"][p["id"]])
            film_scene.bake_transform(body, arr[:, :3], arr[:, 3])

    # Studio and lights; the lit parts glow steadily, the nose while the magnet holds.
    a = s["anchors"]
    before = set(sc.collection.objects)
    look.setup(LOOK, mats, sc, Vector(a["lamp"]) * M, Vector(a["mate"]) * M)
    for obj in set(sc.collection.objects) - before:
        sc.collection.objects.unlink(obj)
        colls["studio"].objects.link(obj)
    paper_backdrop(sc.world)
    magnet = np.convolve(np.asarray(tr["magnet"]), np.ones(5) / 5, mode="same")
    for channel, targets in mats.channels.items():
        for id_data, path, scale in targets:
            if channel == "nose":
                film_scene.bake(id_data, path, scale * (1 + 3 * magnet))
            else:
                set_channel(id_data, path, scale * (1.0 if channel in ("power", "ring") else 0.0))

    # Cameras. The close-ups are placed at the opening frame; two ride with the arm.
    sc.frame_set(s["hero_frame"])
    bpy.context.view_layer.update()
    board = Vector(a["board"]) * M
    lo, hi = (Vector(v) * M for v in s["bounds"])
    mid = (lo + hi) / 2
    pod = groups["pod"].matrix_world.translation
    nose = groups["effector"].matrix_world.translation
    elbow = groups["link2"].matrix_world.translation
    cams = colls["cameras"]
    hero = camera("1 Hero", cams, (1.1, 1.3, 0.8), (0.03, 0.1, 0.3), lens=48)
    camera("2 Front (human's seat)", cams, (0.0, 1.55, 0.5), (0.0, 0.1, 0.3), lens=38)
    camera("3 Side", cams, (1.6, 0.1, 0.36), (0.0, 0.1, 0.33), lens=40)
    plan = max(hi.x - lo.x, hi.y - lo.y) * 1.1
    camera("4 Top (plan)", cams, (mid.x, mid.y, 2.0), (mid.x, mid.y, 0.0), ortho=plan)
    pod_cam = camera(
        "5 Shoulder pod (follows)", cams, pod + Vector((0.32, 0.28, 0.12)), pod, lens=60
    )
    nose_cam = camera(
        "6 Nose (follows)", cams, nose + Vector((0.16, 0.14, 0.02)), nose - Vector((0, 0, 0.03))
    )
    camera("7 Elbow and belts", cams, elbow + Vector((0.18, 0.3, 0.2)), elbow, lens=55)
    camera("8 Robot's eye", cams, Vector(a["lamp"]) * M - Vector((0, 0, 0.03)), board, lens=18)
    camera("9 From behind", cams, (-0.7, -1.05, 0.85), (0.0, 0.1, 0.27), lens=40)
    bpy.context.view_layer.update()  # so the new cameras' matrix_world is current
    for cam, group in ((pod_cam, "pod"), (nose_cam, "effector")):
        world = cam.matrix_world.copy()
        cam.parent = groups[group]
        cam.matrix_world = world
    sc.camera = hero

    for frame, label in s["markers"]:
        sc.timeline_markers.new(label, frame=frame)
    sc.timeline_markers.new("docked", frame=1)

    # Render: the film's daylight look, at full HD, no motion blur on stills.
    look.render_settings(sc, "final", (1920, 1080), LOOK)
    sc.render.use_motion_blur = False
    sc.view_settings.exposure = 0.0  # the film's daylight is brighter than a still wants
    sc.eevee.taa_render_samples = 48

    guide = bpy.data.texts.new("START HERE")
    guide.write(GUIDE)
    view(sc, hero, guide)
    return sc, control


def view(sc, hero, guide):
    """Open on a nice view: Material Preview in the 3D views from the hero camera's
    side, and the guide in the Scripting tab's Text Editor."""
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "VIEW_3D":
                    space.shading.type = "MATERIAL"
                    space.clip_start, space.clip_end = 0.002, 50.0
                    r3d = space.region_3d
                    r3d.view_location = (0.0, 0.12, 0.2)
                    r3d.view_rotation = hero.matrix_world.to_quaternion()
                    r3d.view_distance = 1.6
                    r3d.view_perspective = "PERSP"
                elif space.type == "TEXT_EDITOR":
                    space.text = guide
                    space.show_word_wrap = True
                    space.top = 0


def render_all(sc, control, out):
    out.mkdir(parents=True, exist_ok=True)
    hero = sc.frame_current
    cams = [o for o in bpy.data.collections[COLLECTIONS["cameras"]].objects if o.type == "CAMERA"]
    shots = [(c, hero, 0.0) for c in sorted(cams, key=lambda c: c.name)]
    shots.append((bpy.data.objects["1 Hero"], hero, 1.0))  # the exploded view
    for cam, frame, explode in shots:
        control["explode"] = explode
        sc.camera = cam
        sc.frame_set(frame)
        name = cam.name.split(" (")[0].replace("'", "").replace(" ", "-").lower()
        if explode:
            name = "10-exploded"
        sc.render.filepath = str(out / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print(f"rendered {name}.png", flush=True)
    control["explode"] = 0.0
    sc.camera = bpy.data.objects["1 Hero"]
    sc.frame_set(hero)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    s = json.loads((BUILD / "studio.json").read_text())
    meshes = np.load(BUILD / "meshes.npz")
    sc, control = build(s, meshes)
    sc.frame_set(s["hero_frame"])
    if "--render" in argv:
        render_all(sc, control, BUILD / "renders")
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    print(f"studio: {BLEND}")


main()
