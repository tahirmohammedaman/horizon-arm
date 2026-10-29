# horizon-arm

A 3D-printed SCARA robot arm that plays chess against a human. A separate chess
engine picks the moves, an overhead camera watches the board, and the arm moves
the pieces with an electromagnet.

This repo holds the **concept CAD** for now: parametric
[build123d](https://github.com/gumyr/build123d) code, shown in the
[OCP CAD Viewer](https://github.com/bernhard-42/vscode-ocp-cad-viewer).

![Arm posed over h8](docs/images/scene_h8.jpg)

## Quick start

```sh
uv sync                                  # once: creates .venv with build123d + ocp_vscode
uv run cad/assembly.py                   # full scene, arm over e4 -> OCP CAD Viewer
uv run cad/reach_check.py                # IK report for all 64 squares + 16 capture slots, shows arm over h8
uv run cad/export.py                     # STL + STEP of every printed body -> cad/out/
```

Before running the scripts, open a viewer, either:

- **VS Code:** open this folder, then `Ctrl+Shift+P` → **OCP CAD Viewer: Open viewer**
  (it listens on port 3939), or
- **Browser:** `uv run python -m ocp_viewer`, then go to <http://127.0.0.1:3939/viewer>.

More poses:

```sh
uv run cad/assembly.py --square h8 --z 0          # magnet down on h8
uv run cad/assembly.py --square capR3             # over a capture-tray slot
uv run cad/assembly.py --theta1 60 --theta2 -90 --z 40
uv run cad/assembly.py --park --xray              # parked, see-through housings
uv run cad/assembly.py --arm-only                 # no board, pieces or camera
uv run cad/link1.py                               # a single part on its own
```

## Layout

```
cad/
  config.py        every dimension, limit and colour (mm, degrees), plus the frame conventions
  kinematics.py    square/tray coordinates, forward + inverse kinematics, collision rules
  base.py          teardrop column, joint-1 motor + 4:1 belt, turntable bearing
  link1.py         shoulder -> elbow beam, coaxial joint-2 motor, 4:1 belt inside the beam
  link2.py         elbow -> tool beam
  z_carriage.py    Z tower on the link-2 tip: pancake motor + lead screw, rods, carriage, quill
  effector.py      20 mm electromagnet head with status LED ring
  board.py         deck plate, 8x8 board with coordinates, capture trays
  pieces.py        low-profile, magnet-friendly chess pieces in the start position
  camera_mast.py   overhead camera on a mast + boom
  hardware.py      placeholders for bought parts (NEMA 17, GT2 pulleys/belts, bearings, rods)
  details.py       shared styling (joint caps with accent ring, link inlays)
  assembly.py      the posed full assembly (CLI)
  reach_check.py   IK report (CLI)
  export.py        STL/STEP export (CLI)
  viewer.py        show() wrapper with a helpful message when no viewer is open
docs/
  design.md        design decisions and the reasons for them
  setup.md         dev environment (Fedora Silverblue, uv, VS Code Flatpak)
  roadmap.md       what comes next
```

Each part module has `printed()` (3D-printed bodies), `hardware()` (bought parts)
and `build()` (both, as a labelled `Compound` in the part's own frame).
`assembly.py` places the parts by joint angle.

## Key numbers (from `config.py`)

| | |
|---|---|
| Squares / board | 40 mm / 350 mm |
| Links | 220 + 220 mm, reach 114–440 mm (all 80 targets reachable, ≥11 mm margin) |
| Z travel | 74 mm, derived from piece heights |
| Drives | NEMA 17 + GT2 4:1 belts on joints 1 and 2; pancake NEMA 17 + T8 lead screw on Z |
