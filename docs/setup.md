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

## build123d gotchas found so far (0.13.0)

- Filleting the top edge of an `extrude(..., taper=…)` fails at any radius.
  Make tapered walls with `loft([bottom_face, top_face])` instead (see `base.py`).
- Chamfers next to fillets on small boxes fail easily. Prefer extruding a 2D
  silhouette (see the knight in `pieces.py`).
- `Text(...)` falls back to a random font if the named one is missing. Use
  `"Liberation Sans"` (installed on Fedora), set as `LABEL_FONT`.
- `Location * Compound` keeps the children, labels and colours, so parts can be
  built in local frames and moved as a whole.
- `make_hull(edges)` of two circles is the standard tapered-link outline.
