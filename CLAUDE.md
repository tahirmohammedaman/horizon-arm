# horizon-arm: notes for Claude

A 3D-printed spine SCARA arm that plays chess: an engine (the user's own, Horizon)
picks moves, an overhead camera watches the board, and an electromagnet nose moves
the pieces. The whole arm rides up and down a spine (Z), both joint motors sit in
the shoulder pod, and the pieces are a custom "crowned" set.
**Current stage: concept CAD** in build123d. The user iterates on the design
with Claude.

Read before working:
- `README.md`: commands and file layout
- `docs/design.md`: every design decision and its reason (keep it updated)
- `docs/setup.md`: environment, viewers, build123d gotchas
- `docs/roadmap.md`: what's next

## Rules of the codebase

- **All dimensions live in `cad/config.py`** (mm, degrees), with a comment each.
  Derived values (Z travel, stack heights, motor positions from belt lengths, the
  dock position) are computed there; change the inputs, not the derived values.
  No magic numbers for main dimensions in part files.
  Small cosmetic details (fillets, inlay sizes) may stay local.
- The world frame and angle conventions are documented at the top of `config.py`.
  Every part builds in its own local frame (stated in its docstring), and
  `assembly.py` places it.
- Part module interface: `printed()`, `hardware()`, `build()`, plus
  `if __name__ == "__main__"` to show the part alone. `export.py` exports `printed()`.
  Things that turn with a link are modelled in that link's module (the shoulder
  hub and joint-1 pulley are in `link1.py`), so poses and the animation stay right.
- The top-level group labels in `assembly.py` are used by `animate.py` as viewer
  paths. Rename them in both places.
- Every shape gets a label and colour via `hardware.tag()`. The colours are the
  palette in `config.py` (industrial white / graphite / horizon orange accent).
  Reuse `details.joint_cap`, `details.inlay` and `details.band` to keep the visual
  language consistent.
- Keep the code simple and readable; the user is iterating, not shipping.
- build123d is pinned (0.13.0). Check the installed source and docs before using
  an API you haven't seen in this repo; it changes between releases.

## Verifying changes

```sh
uv run ruff check cad && uv run ruff format --check cad
uv run cad/reach_check.py --no-show     # must report 0 unreachable and a park pose that is ok
uv run cad/budget.py                     # no FAIL; look at anything marked CHECK
uv run cad/export.py                     # builds every printed body, checks it fits the bed
```

All three scripts exit non-zero when something is wrong. If numbers quoted in
`README.md` or `docs/design.md` change, update them.

To *look* at a change yourself without disturbing the user's VS Code viewer
(port 3939), run a standalone viewer on another port in the background and
open it with the Chrome tools:

```sh
uv run python -m ocp_viewer --port 3940          # background
OCP_PORT=3940 uv run cad/assembly.py --arm-only  # then open http://127.0.0.1:3940/viewer
OCP_PORT=3940 uv run cad/render.py hero plan     # or write pictures to docs/images and read them
```

The films: `uv run video/make.py stills` (the main film, anatomy) or `--film
launch|derived|reset stills` (the launch film v1, the second films) renders one frame per
shot to a contact sheet in about 30 s; read it to check a film change. See
`video/README.md`, "More films".

Use the viewer's "fit" and "iso" buttons, since `viewer.py` keeps the camera between
runs. `render.py` sets its own camera, and is the quickest way to check how a
change looks: read the JPGs it writes. A big scene takes a few seconds to arrive.

## Environment

- **The project moved on 2026-11-18** from a Fedora Silverblue laptop to a
  Windows 11 laptop with an RTX 4060 (the machine that rendered the final film).
  Work on the Windows host. WSL (`FedoraLinux-43`) is there if something really
  needs Linux, but nothing has so far. Details: `docs/setup.md`.
- `uv` is installed with winget. The Python 3.13 is uv-managed (pinned in
  `.python-version`); the venv's interpreter is `.venv\Scripts\python.exe`.
- Shells: Git Bash and Windows PowerShell 5.1. The commands in this file work in
  Git Bash (`OCP_PORT=3940 uv run ...`); in PowerShell set `$env:OCP_PORT` first.
- Blender 5.3 is in `C:\Program Files\Blender Foundation\Blender 5.3`, and
  `video/make.py` finds it. ffmpeg/ffprobe are on PATH.
- VS Code is the normal Windows install; the OCP CAD Viewer extension listens on 3939.
- Line endings: `.gitattributes` keeps the repo LF (`.bat` files CRLF), and
  `core.filemode` is false so the Linux exec bits don't show as changes.
- The network can be slow at times. Large downloads (the OCP wheel is about
  66 MB) may need a retry later.
