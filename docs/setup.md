# Dev environment

## Machine

**Since 2026-11-18 the project lives on a Windows 11 laptop** (RTX 4060 Laptop
GPU), the machine that rendered the final film. It was developed on a Fedora
Silverblue 43 laptop until then; the repo was copied over with its history.

- Work on the Windows host. WSL has a `FedoraLinux-43` distro if something ever
  really needs Linux, but the CAD, the checks and the film all run natively.
- `uv` is installed with winget (`astral-sh.uv`). uv manages the Python (3.13,
  pinned in `.python-version`). The venv was rebuilt here with `uv sync`; a venv
  copied from Linux doesn't work on Windows, so never copy `.venv` between machines.
- The venv's interpreter is `.venv\Scripts\python.exe` (not `.venv/bin/python`).
- A shell started before uv was installed (or one that didn't get winget's PATH
  update) won't find `uv`. Open a new terminal, or call it by path:
  `%LOCALAPPDATA%\Microsoft\WinGet\Packages\astral-sh.uv_Microsoft.Winget.Source_8wekyb3d8bbwe\uv.exe`.
- Shells: Git Bash and Windows PowerShell 5.1. `VAR=value uv run ...` works in
  Git Bash; in PowerShell set `$env:VAR = "value"` first.
- Git: `.gitattributes` stores every text file as LF (`.bat` launchers are CRLF
  on checkout), and the repo has `core.filemode = false`, so the exec bits that
  came from Linux don't show up as changes.
- VS Code is the normal Windows install.

On the old Fedora machine (for reference): uv was in `~/.local/bin`, system
packages went in the default toolbox rather than layered on the host, VS Code
and Blender were Flatpaks.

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
  Select `.venv\Scripts\python.exe` as the interpreter, then open the viewer from the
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
- `Text(...)` silently falls back to another font if the named one is missing
  (on Windows, Liberation Sans became Arial: a different outline). So the label
  font is bundled in `cad/fonts/` and passed by file: `Text(..., font=C.LABEL_FONT,
  font_path=C.LABEL_FONT_PATH)`.
- `Location * Compound` keeps the children, labels and colours, so parts can be
  built in local frames and moved as a whole.
- `Compound.children` is a tuple: build a new list (`[*a.children, extra]`) to add to it.
- `make_hull(edges)` of two circles is the standard tapered-link outline. Of many
  circles it gives a rounded pad (the capture fans).
- To pick edges by direction, `edges().filter_by(lambda e: abs(e.tangent_at(0).Z) > 0.9)`
  works where `group_by()` does not separate them.
- `mirror(shape, Plane.YZ)` gives the other-handed copy of a part.

## Blender (the launch film)

- Blender 5.3 is installed in `C:\Program Files\Blender Foundation\Blender 5.3`.
  `video/make.py` uses the `BLENDER` environment variable, else `blender` on
  PATH, else the newest install under Program Files, so it finds it as is.
- EEVEE renders on the GPU Blender runs on. `blender.exe` is set to "High
  performance" in Windows Settings > System > Display > Graphics, so it uses the
  RTX 4060, not the iGPU (check with `nvidia-smi` while it renders).
- The final film (2085 frames, 1920x1080) rendered here from the render pack at
  about 2.1 s a frame (1.4 s at the start, up to 2.6 s mid-film), about 74 min in
  all, plus 2 min for the cut. The rendered pack and its MP4 are in
  `horizon-arm-film/` (git-ignored).
- On the old Fedora machine Blender was the Flatpak and rendered on the Intel
  iGPU (about 4 s a final frame); keep files Blender touches under the project,
  since the Flatpak's `/tmp` was private.
- Blender exits 0 after a `--python` script raises, unless it runs with
  `--python-exit-code 1` (make.py passes it). Without it, a crashed render looked
  like a success (see `docs/showcase/film-that-finished-early.md`).
- Strip `frame_final_end` is deprecated in 5.x (gone in 6.0); `right_handle` is the
  same frame ("the first frame where the strip no longer contributes").
- Blender 5.x API notes, found while writing `video/blender/`:
  - Actions are layered: find an F-curve through
    `bpy_extras.anim_utils.action_get_channelbag_for_slot(action, slot)`.
    Node-socket F-curves get index-based paths (`inputs[27]`), so take the curve
    `keyframe_insert()` just made instead of `fcurves.find()` by name.
  - Compositing is a node group: `scene.compositing_node_group` with a
    `NodeGroupOutput`. MixRGB is gone; use `ShaderNodeMix` (`data_type="RGBA"`),
    and pick its sockets by identifier (`A_Color`), since names repeat.
  - Glare, Lens Distortion etc. take their settings as input sockets
    (`glare.inputs["Type"].default_value = "Bloom"`).
  - The sequencer is `scene.sequence_editor.strips` (not `.sequences`); set
    `image_settings.media_type = "VIDEO"` before `file_format = "FFMPEG"`.
- build123d: a moved `Compound` keeps its children unmoved and stores the move in
  `.location`. To get each leaf where the viewer shows it, compose the ancestors'
  locations (`video/export_scene.py: leaves()`).
