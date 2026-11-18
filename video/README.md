# The launch film

A 70-second product film of horizon-arm, rendered in Blender from the CAD in
`cad/`. The arm plays the finale of Morphy's Opera Game (Paris, 1858), the most
famous back-rank mate: 16. Qb8+!! Nxb8 17. Rd8#. Its moves use the real kinematics,
so re-running the pipeline after a design change films the new design.

```sh
uv run video/make.py stills     # one frame per shot -> video/build/stills.jpg   (~30 s)
uv run video/make.py preview    # 960x540 film      -> video/build/preview.mp4 (~20 min)
uv run video/make.py final      # 1920x1080 film    -> video/out/horizon-arm.mp4 (hours)
uv run video/make.py edit --quality final   # re-cut only (text or music changed)
uv run video/make.py pack       # zip to render on another machine with only Blender
```

Options: `--frames A-B` renders part of the film, `--at 400,1200` picks still
frames, `--music FILE` / `--no-music`, `--skip-export` reuses the last CAD export.
Without a track in `video/music/` the film gets the generated score (`sound.py`).

## The pipeline

```
cad/*.py ──► export_scene.py ──► build/scene/meshes.npz   every part, tessellated with
   │              ▲                         scene.json    true normals; per-frame motion
   │              │                                       of the arm and pieces; shots
   │        storyboard.py  (shots, cameras, titles, lights, game, exploded view)
   │                                   │
   │                                   ▼
   │              cameras.py ──► blender/scene.py + look.py ──► build/frames/<quality>/####.png
   │                   │                   │
   │                   └──────► titles.py ─┴────────────────► build/titles/<quality>/
   │                                                      │
   └── numbers in the titles             blender/edit.py ◄┘ + video/music/ ──► MP4
```

- **`export_scene.py`** (uv): builds every CAD group in its own frame (as
  `assembly.py` places it), tessellates each part with surface normals from the
  B-rep, and computes the film frame by frame. Arm poses come from
  `kinematics.ik()`, placements from `assembly.arm_locations()`, and the arm's
  moves from `animate.plan_transfers()`, the same planner as `cad/animate.py`. A
  carried piece hangs from the nose and turns with it, as it really would. The
  human's moves happen while the arm waits on its dock; captures go to the
  capturer's storage (the arm's fans, the human's rails), and the pieces taken
  earlier in the game already sit there. Titles quote numbers computed from
  `config.py` (reach, lift, printed part count, ...).
- **`storyboard.py`** (plain Python): the creative source. Twelve shots with their
  camera moves, what the arm does, the titles, the light cues and the
  exploded-view rules. Camera points can follow moving parts (`at("effector")`).
  A shot can play the game at a keyed speed (a speed ramp: the mate is in slow
  motion).
- **`cameras.py`** (plain numpy): every shot's camera path, frame by frame. Blender
  keys its cameras from it and `titles.py` projects 3D points with it, so the
  graphics stick to the scene (the ring round the king, the robot's-eye grid).
- **`blender/scene.py`** (Blender): builds the scene from `scene.json`, keys every
  frame, puts one camera per shot on timeline markers, and renders with EEVEE.
  `blender/look.py` holds the look: materials by palette colour (with faint
  print layer lines in close-ups), the dark cyclorama with its orange horizon,
  the light rig, and the compositor (bloom, lens dispersion, vignette).
- **`titles.py`** (uv, Pillow): the motion graphics as transparent PNG frames,
  rendered in parallel. One function per style (intro, wordmark, callout, chapter,
  move ticker, board ring, robot's-eye HUD, CHECKMATE, light leak). The type:
  Unbounded for the wordmark, Manrope for headlines, JetBrains Mono for tags,
  numbers and the HUD, Playfair Display Italic for the 1858 chapter, all bundled
  in `fonts/` under the SIL OFL. `make.py stills` composites them over the stills.
- **`sound.py`** (uv, numpy): the soundtrack, synthesised from the timeline. A
  score in D minor at 120 bpm that follows the cuts and resolves to D major on
  the mate, stepper whine from the real joint and lift speeds, magnet clicks, a
  chess clock that ticks on game time (it slows in the slow motion), the camera
  shutter when the robot sees the human's move, engine chatter, whooshes on the
  light leaks, and the CHECKMATE hit. Used when `video/music/` has no track.
- **`blender/edit.py`** (Blender sequencer): frames + titles + music, a fade to
  black, H.264 + AAC MP4.

Rendered frames are cached per quality and cleared automatically when the scene
or the Blender scripts change. An interrupted render resumes. To look around the
scene, open `video/build/horizon-arm.blend` in Blender (written by every render).

## The film

| Time | Shot | What it shows |
|---|---|---|
| 0:00 | open | Black. The horizon glows up; *PROJECT HORIZON / An engine. An eye. An arm.* on a growing filament |
| 0:04.5 | crown | Macro: a steel crown, the nose comes down, rack focus. *01 The crown* |
| 0:09 | reveal | Light leak; silhouette against the horizon, key light up. **HORIZON ARM** rises letter by letter |
| 0:15 | pod | The shoulder pod rides the spine. *02 The shoulder* |
| 0:19 | links | Low angle as the links sweep the board. *03 The reach*, the number counts up |
| 0:23 | eye | The ring light switches on. *04 The eye*, with a leader pinned to the camera |
| 0:26.5 | explode | Orbit; the arm flies apart and back. *05 The build* |
| 0:37 | game_wide | Light leak. *The Opera Game, Paris 1858*: the arm leaves its dock |
| 0:41 | game_queen | 16. Qb8+!! The queen lands beside the king; the move ticker, a CHECK ring |
| 0:45.6 | game_eye | The robot's own camera: it waits, the frame flashes, 16...Nxb8 detected, the engine finds mate in one |
| 0:52 | game_rook | The arm picks up the rook |
| 0:55 | game_mate | Slow motion along the back rank: 17. Rd8#. **CHECKMATE**; the spot on the king |
| 1:00 | mate | Orbit round the mated king |
| 1:04.5 | end | Light leak, hero pull-back. **HORIZON ARM** / *Your move.* Fade out |

## Changing things

- **Shots, text, timing, the game:** `storyboard.py`. Shot durations set the cut
  points; `FEN` and `GAME` set the game (who plays each move; a capture is
  detected). `export_scene.py` prints the game time and film frame of every move,
  for lining up shots and graphics. Check with `make.py stills --at F,F,...`.
- **Graphics:** the style functions in `titles.py`; the text and timing are in the
  storyboard (`text(...)`). Re-cut without re-rendering: `make.py edit`.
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
