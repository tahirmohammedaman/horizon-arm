# The launch film

A 60-second product film of horizon-arm, rendered in Blender from the CAD in
`cad/`. The arm plays a real move (Exchange Ruy Lopez, 4. Bxc6) with the real
kinematics, so re-running the pipeline after a design change films the new design.

```sh
uv run video/make.py stills     # one frame per shot -> video/build/stills.jpg   (~30 s)
uv run video/make.py preview    # 960x540 film      -> video/build/preview.mp4 (~20 min)
uv run video/make.py final      # 1920x1080 film    -> video/out/horizon-arm.mp4 (hours)
uv run video/make.py edit --quality final   # re-cut only (text or music changed)
uv run video/make.py pack       # zip to render on another machine with only Blender
```

Options: `--frames A-B` renders part of the film, `--at 400,1200` picks still
frames, `--music FILE` / `--no-music`, `--skip-export` reuses the last CAD export.

## The pipeline

```
cad/*.py ──► export_scene.py ──► build/scene/meshes.npz   every part, tessellated with
   │              ▲                         scene.json    true normals; per-frame motion
   │              │                                       of the arm and pieces; shots
   │        storyboard.py  (shots, cameras, titles, lights, game, exploded view)
   │                                   │
   │                                   ▼
   │                        blender/scene.py + look.py ──► build/frames/<quality>/####.png
   │                                   │
   │                        titles.py ─┴────────────────► build/titles/<quality>/
   │                                                      │
   └── numbers in the titles             blender/edit.py ◄┘ + video/music/ ──► MP4
```

- **`export_scene.py`** (uv): builds every CAD group in its own frame (as
  `assembly.py` places it), tessellates each part with surface normals from the
  B-rep, and computes the film frame by frame. Arm poses come from
  `kinematics.ik()`, placements from `assembly.arm_locations()`, and the game from
  `animate.plan_transfers()`, the same planner as `cad/animate.py`. A carried
  piece hangs from the nose and turns with it, as it really would. Titles quote
  numbers computed from `config.py` (reach, lift, printed part count, ...).
- **`storyboard.py`** (plain Python): the creative source. Twelve shots with their
  camera moves, what the arm does, the titles, the light cues and the
  exploded-view rules. Camera points can follow moving parts (`at("effector")`).
- **`blender/scene.py`** (Blender): builds the scene from `scene.json`, keys every
  frame, puts one camera per shot on timeline markers, and renders with EEVEE.
  `blender/look.py` holds the look: materials by palette colour (with faint
  print layer lines in close-ups), the dark cyclorama with its orange horizon,
  the light rig, and the compositor (bloom, lens dispersion, vignette).
- **`titles.py`** (uv, Pillow): the text as transparent PNG frames, in Adwaita Sans
  (an Inter derivative, bundled in `fonts/` under the SIL OFL).
- **`blender/edit.py`** (Blender sequencer): frames + titles + music, a fade to
  black, H.264 MP4.

Rendered frames are cached per quality and cleared automatically when the scene
or the Blender scripts change. An interrupted render resumes. To look around the
scene, open `video/build/horizon-arm.blend` in Blender (written by every render).

## The film

| Time | Shot | What it shows |
|---|---|---|
| 0:00 | open | Black. The horizon glows up; macro along the board's light bar, the arm far behind |
| 0:04.5 | crown | Macro: a steel crown, the nose comes down, rack focus. *Every piece wears a steel crown.* |
| 0:09 | reveal | Silhouette against the horizon, key light up. **HORIZON ARM** |
| 0:15 | pod | The shoulder pod rides the spine (lead screw turns, cable chain grows) |
| 0:19 | links | Low angle as the links sweep the board. *400 mm reach* |
| 0:23 | eye | The camera lamp's ring light switches on |
| 0:26.5 | explode | Orbit; the arm flies apart into its parts and back. *48 printed parts* |
| 0:37 | game_wide | *Horizon plays 4. Bxc6*: the arm leaves its dock |
| 0:40.5 | game_take | The knight goes to the capture fan |
| 0:44 | game_move | The bishop takes c6 |
| 0:50.6 | game_eye | The board from the robot's own camera as it parks |
| 0:55 | end | Hero pull-back. **HORIZON ARM** / *Your move.* Fade out |

## Changing things

- **Shots, text, timing, the move:** `storyboard.py`. Shot durations set the cut
  points; `FEN` and `MOVES` set the game (a capture is detected and the taken
  piece goes to the next free pocket). Check with `make.py stills`.
- **Look:** `blender/look.py`. Light energies are the level at cue value 1;
  `LIGHTS` in the storyboard fades them over time.
- **Exploded view:** `EXPLODE` in `storyboard.py`: a lift per group, a stretch
  of each part away from its group's centre, and fixed offsets by label.
- New CAD parts appear automatically. A part's material comes from its palette
  colour (`SURFACES` in `look.py`); accent parts glow, and the ones named
  "light ..." glow brighter.

## Rendering on another machine

`uv run video/make.py pack` writes `video/out/horizon-arm-film.zip`: the exported
scene and motion, the final titles, the Blender scripts, the music (if any) and
two launchers. The other machine needs **only Blender 5.x**: unzip, then run
`render.bat` (Windows) or `./render.sh` (Linux). It renders the 1800 final
frames (resumable) and cuts `horizon-arm.mp4` next to the launchers. The pack's
`README.txt` covers picking the NVIDIA GPU on a hybrid-graphics laptop.

Re-make the pack after any CAD or storyboard change; it is a snapshot. The
full repo also works there (`uv sync`, then `make.py final`), since `make.py`
finds Blender on PATH, in `BLENDER`, or under Program Files on Windows, and the
title font ships in `video/fonts/` (SIL OFL, see `OFL.txt`).

## Running it here (Fedora Silverblue)

- Blender is the Flatpak (`org.blender.Blender`, tested with 5.3), started with
  the `blender` wrapper in `~/.local/bin`. Elsewhere, set
  `BLENDER="flatpak run org.blender.Blender"` (or a path to a Blender binary).
- The Flatpak sandbox sees the home folder but **not the host's /tmp**, so all
  intermediate files live in `video/build/` (gitignored).
- EEVEE renders headless on the Intel iGPU. A preview frame takes about 0.6 s; a
  final frame several seconds (64 samples, finer volumes, two motion-blur steps).
- `ffmpeg` is not needed: Blender's own encoder writes the MP4.

## Status and next steps

See "Launch film" in `docs/roadmap.md`.
