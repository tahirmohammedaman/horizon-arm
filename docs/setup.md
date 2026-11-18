# Dev environment

## Machine

The host runs Fedora Silverblue 43 (immutable). Don't layer packages onto it.

- `uv` is installed as a user binary in `~/.local/bin` with the official
  installer, so it works on the host and in toolboxes.
- uv manages the Python (3.13, pinned in `.python-version`), so an OS upgrade
  that changes `/usr/bin/python3` won't break the venv. The host has Python 3.14.
- If a system package is ever needed, install it in the default toolbox
  (`toolbox enter`, then `sudo dnf install …`), not on the host.
- VS Code is the **Flatpak** (`com.visualstudio.code`). It can reach the project
  and the viewer's port normally.

## Python project

```sh
uv sync            # creates .venv: build123d 0.13.0, ocp_vscode 4.2.0 (+ dev: ocp_viewer, ruff)
uv run ruff check cad && uv run ruff format cad
```

Scripts are run as files (`uv run cad/assembly.py`), and the modules in `cad/`
import each other by bare name (`import config as C`).

build123d is pinned exactly: its API changes between releases. Before upgrading,
check the release notes and run every script.

## Viewers

- **VS Code extension:** install "OCP CAD Viewer" (`bernhard-42.ocp-cad-viewer`).
  Select `.venv/bin/python` as the interpreter, then open the viewer from the
  command palette. It listens on **3939**.
- **Standalone (browser):** since ocp_vscode 4.2, the standalone viewer is a
  separate package, `ocp_viewer` (installed as a dev dependency).
  `uv run python -m ocp_viewer [--port N]`, then open `http://127.0.0.1:N/viewer`.
- `ocp_vscode.show()` finds the port from the `OCP_PORT` environment variable,
  then the viewer's state file, then 3939. To send to a second viewer, set
  `OCP_PORT=3940`.
- `cad/viewer.py` defaults to `reset_camera=Camera.KEEP`, so the view survives
  re-runs while iterating. Use the viewer's "fit" and "iso" buttons after big
  changes.

## Animation and pictures

- `cad/animate.py` uses the viewer's `Animation` (import it from `ocp_vscode`,
  not from `ocp_viewer_core`). Tracks are added per tree path, such as
  `/horizon-arm/link2`. Each top-level group in `assembly.py` keeps the frame it
  was placed in, and the viewer turns a group about that frame's origin and then
  shifts it. So a track is "how far this group's origin moved, and how far it
  turned", not a transform about the world origin.
- The paths are only valid for the `show()` call just before, and the labels in
  `animate.MOVING` must match the group labels in `assembly.py`.
- `cad/render.py` regenerates `docs/images/`. `save_screenshot()` is drawn by the
  browser, so the viewer tab must be open and visible, and the picture takes the
  tab's size. A big scene needs a few seconds after `show()` before the
  screenshot is right. It uses Pillow, which the viewer packages already install.

## build123d gotchas found so far (0.13.0)

- Filleting the top edge of an `extrude(..., taper=…)` fails at any radius.
  Make tapered walls with `loft([bottom_face, top_face])` instead.
- Chamfers next to fillets on small boxes fail easily. Prefer extruding a 2D
  silhouette (see the knight in `pieces.py`). Filleting an extruded polygon with
  concave corners (the knight's head) fails too.
- `Text(...)` falls back to a random font if the named one is missing. Use
  `"Liberation Sans"` (installed on Fedora), set as `LABEL_FONT`.
- `Location * Compound` keeps the children, labels and colours, so parts can be
  built in local frames and moved as a whole.
- `Compound.children` is a tuple: build a new list (`[*a.children, extra]`) to add to it.
- `make_hull(edges)` of two circles is the standard tapered-link outline. Of many
  circles it gives a rounded pad (the capture fans).
- To pick edges by direction, `edges().filter_by(lambda e: abs(e.tangent_at(0).Z) > 0.9)`
  works where `group_by()` does not separate them.
- `mirror(shape, Plane.YZ)` gives the other-handed copy of a part.
