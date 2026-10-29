# horizon-arm: notes for Claude

A 3D-printed SCARA arm that plays chess: an engine (the user's own) picks moves,
an overhead camera watches the board, and an electromagnet moves the pieces.
**Current stage: concept CAD** in build123d. The user iterates on the design
with Claude.

Read before working:
- `README.md`: commands and file layout
- `docs/design.md`: every design decision and its reason (keep it updated)
- `docs/setup.md`: environment, viewers, build123d gotchas
- `docs/roadmap.md`: what's next

## Rules of the codebase

- **All dimensions live in `cad/config.py`** (mm, degrees), with a comment each.
  Derived values (Z travel, stack heights, tower height) are computed there; change
  the inputs, not the derived values. No magic numbers for main dimensions in part files.
  Small cosmetic details (fillets, inlay sizes) may stay local.
- The world frame and angle conventions are documented at the top of `config.py`.
  Every part builds in its own local frame (stated in its docstring), and
  `assembly.py` places it.
- Part module interface: `printed()`, `hardware()`, `build()`, plus
  `if __name__ == "__main__"` to show the part alone. `export.py` exports `printed()`.
- Every shape gets a label and colour via `hardware.tag()`. The colours are the
  palette in `config.py` (industrial white / graphite / horizon orange accent).
  Reuse `details.joint_cap` and `details.inlay` to keep the visual language consistent.
- Keep the code simple and readable; the user is iterating, not shipping.
- build123d is pinned (0.13.0). Check the installed source and docs before using
  an API you haven't seen in this repo; it changes between releases.

## Verifying changes

```sh
uv run ruff check cad && uv run ruff format --check cad
uv run cad/reach_check.py --no-show     # must report 0 unreachable; watch the margins
uv run cad/export.py                     # builds every printed body
```

To *look* at a change yourself without disturbing the user's VS Code viewer
(port 3939), run a standalone viewer on another port in the background and
open it with the Chrome tools:

```sh
uv run python -m ocp_viewer --port 3940          # background
OCP_PORT=3940 uv run cad/assembly.py --arm-only  # then open http://127.0.0.1:3940/viewer
```

Use the viewer's "fit" and "iso" buttons, since `viewer.py` keeps the camera between runs.

## Environment

- Fedora Silverblue host. Don't layer packages; use the default toolbox
  (`fedora-toolbox-43`) for any system packages.
- `uv` is in `~/.local/bin`. The Python 3.13 is uv-managed (pinned in `.python-version`).
- VS Code is the Flatpak; the OCP CAD Viewer extension listens on 3939.
- The shell is zsh: avoid bare `=====` in commands (zsh `=cmd` expansion), and
  `pkill -f <pattern>` can match its own shell.
- The network can be very slow at times. Large downloads (the OCP wheel is about
  66 MB) may need a retry later.
