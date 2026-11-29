# horizon-arm

A 3D-printed robot arm that plays chess against a human. A separate chess engine
(Horizon) picks the moves, an overhead camera watches the board, and the arm moves
the pieces with an electromagnet.

> **Status: in progress.** The concept design is done as parametric CAD and checked in code
> (reach, masses, torque, fit). Nothing is print-ready yet, and firmware and vision are not
> started. See the [roadmap](docs/roadmap.md).

[![Anatomy, the horizon-arm film](docs/images/film-poster.jpg)](https://media.tahiraman.me/horizon-arm/horizon-arm-anatomy.mp4)

**[Watch *Anatomy*](https://media.tahiraman.me/horizon-arm/horizon-arm-anatomy.mp4)** (2:19), rendered
in Blender from this repo's CAD and kinematics. It shows the design, not a built robot.

The chess engine is [Horizon](https://github.com/tahirmohammedaman/horizon). This repo holds the
arm: parametric [build123d](https://github.com/gumyr/build123d) code, shown in the
[OCP CAD Viewer](https://github.com/bernhard-42/vscode-ocp-cad-viewer).

![The arm carrying the g1 knight to f3](docs/images/hero.jpg)

## The design in brief

- **Spine SCARA.** One aluminium extrusion behind the board carries a linear rail
  for the Z axis, and the camera with its ring light on a lamp-style boom.
- **A featherweight arm.** The whole arm rides up and down the spine, and both
  joint motors sit in the shoulder pod. The tip carries only a magnetic nose.
- **Underslung links.** The forearm hangs below the upper arm and folds flat under
  it, so there is no dead zone in front of the base.
- **The crowned set.** Custom pieces that all end in the same steel-capped crown.
  The nose centres itself on the crown; the camera reads each piece's collar.
- **Storage both sides can reach.** The arm keeps its captures in two fans beside
  its base; the human's go in rails beside the board. The arm can reset the board.

The reasons for all of it are in [docs/design.md](docs/design.md).

## Quick start

```sh
uv sync                              # once: creates .venv with build123d + ocp_vscode
uv run cad/assembly.py               # full scene, arm over e4 -> OCP CAD Viewer
uv run cad/animate.py                # play a move in the viewer (e2 to e4)
uv run cad/reach_check.py            # IK report for all 96 targets, shows the arm over h8
uv run cad/budget.py                 # masses, torque, speed, stiffness, camera, fit checks
uv run cad/export.py                 # STL + STEP of every printed body -> cad/out/
```

The film, *Anatomy*, is rendered from the same CAD in Blender: `uv run video/make.py preview`
(see [video/README.md](video/README.md); the first, shorter launch film is `--film launch`). To explore the design in Blender yourself (every
assembly in its own collection, named cameras, an explode slider, a demo move on the
timeline), run `uv run video/make.py studio` and open
`video/build/studio/horizon-arm-studio.blend`.

Before running a script that shows something, open a viewer, either:

- **VS Code:** open this folder, then `Ctrl+Shift+P` → **OCP CAD Viewer: Open viewer**
  (it listens on port 3939), or
- **Browser:** `uv run python -m ocp_viewer`, then go to <http://127.0.0.1:3939/viewer>.

More poses:

```sh
uv run cad/assembly.py --square h8 --z 0          # nose down on the board at h8
uv run cad/assembly.py --square g1 --carry N      # lifting the g1 knight
uv run cad/assembly.py --square capR3             # over a capture pocket
uv run cad/assembly.py --square railL5            # over one of the human's rail slots
uv run cad/assembly.py --theta1 60 --theta2 -90 --z 40
uv run cad/assembly.py --park --xray              # parked, see-through housings
uv run cad/assembly.py --arm-only                 # no board, storage or pieces
uv run cad/animate.py --move g1f3 --speed 0.5     # another move, half speed
uv run cad/shoulder.py                            # a single part on its own
```

## Layout

- `cad/`: the design. Every dimension is in `config.py`; `assembly.py` poses the machine.
- `video/`: the films, rendered from the CAD ([video/README.md](video/README.md)).
- `docs/`: [design decisions](docs/design.md), [roadmap](docs/roadmap.md), [setup](docs/setup.md),
  [stories from building it](docs/showcase/README.md).

<details>
<summary>Every file</summary>

```
cad/
  config.py        every dimension, limit and colour (mm, degrees), plus the frame conventions
  kinematics.py    targets, forward + inverse kinematics, collision rules
  spine.py         2040 spine, Z rail and lead screw, plinth, dock
  shoulder.py      shoulder pod: the Z carriage, both joint motors, the coaxial drive
  link1.py         upper arm, with the shoulder hub and the 1:1 elbow belt
  link2.py         forearm, with the elbow pulley boss and the fiducial marker
  effector.py      floating electromagnet nose with its centring skirt
  lamp.py          overhead camera and ring light on a boom from the spine top
  board.py         deck plate and the board (four printed quadrants)
  storage.py       capture fans, side rails, horizon light bar, move paddle
  pieces.py        the crowned set, in the start position
  hardware.py      placeholders for bought parts (motors, pulleys, belts, bearings, rail, extrusion)
  details.py       shared styling (joint caps, cable-cover inlays, horizon lines)
  assembly.py      the posed full assembly (CLI)
  animate.py       a move played in the viewer (CLI)
  reach_check.py   IK report (CLI)
  budget.py        engineering budget and fit checks (CLI)
  export.py        STL/STEP export with a print-bed check (CLI)
  render.py        regenerates the pictures in docs/images
  viewer.py        show() wrapper with a helpful message when no viewer is open
video/
  films/           the films' storyboards; anatomy.py is the main film (the default)
  storyboard.py    the launch film (v1), shot by shot (cameras, titles, lights, the game)
  export_scene.py  CAD -> meshes + frame-by-frame motion for Blender
  cameras.py       the camera paths, shared by Blender and the graphics
  titles.py        motion graphics as PNG frames (titles, callouts, HUD)
  sound.py         the soundtrack, synthesised from the timeline
  make.py          one command: export, render, titles, cut to MP4
  blender/         scene.py (build + render), look.py (materials, lights), edit.py (the cut)
  music/           drop the soundtrack here (not committed)
docs/
  design.md        design decisions and the reasons for them
  setup.md         dev environment (Windows 11 + uv; formerly Fedora Silverblue)
  roadmap.md       what comes next
```

</details>

Each part module has `printed()` (3D-printed bodies), `hardware()` (bought parts)
and `build()` (both, as a labelled `Compound` in the part's own frame).
`assembly.py` places the parts by joint angle and lift.

## Key numbers (from `config.py` and the scripts)

| | |
|---|---|
| Squares / board | 40 mm / 350 mm |
| Links | 200 + 200 mm, reach 52–400 mm (all 96 targets reachable, ≥18 mm margin) |
| Z travel | 120 mm, derived from the piece heights |
| Drives | NEMA 17 + GT2 5:1 belts on both joints, both in the pod; NEMA 17 + T8 lead screw on Z |
| Moving mass | arm 375 g, of which 57 g at the tip |
| Pieces | 32–56 mm tall, 18 mm steel-capped crown on every one |
| Camera | 680 mm above the deck, 6 mm lens, about 4 px/mm |
| Deck | 475 × 646 mm |
| Largest printed part | 195 mm (fits a 220 mm bed) |

## License

[MIT](LICENSE). The fonts in `cad/fonts` and `video/fonts` keep their own licences.
