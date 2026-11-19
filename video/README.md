# The films

The main film is ***Anatomy*** (`films/anatomy.py`, 138.9 s, 16:9), rendered in Blender
from the CAD in `cad/`. It has the launch film's look, told as what the machine is
underneath, a parametric CAD model. The source types itself, the machine prints itself
out of its own B-rep wireframe, it explodes into a long exploded view with balloons and
the bill of materials, six manufacturing drawings plot themselves from the real
hidden-line projections, and the arm plays the Opera Game (Morphy, Paris 1858) from move
13 to the back-rank mate, 17. Rd8#. Every number, edge and move comes from the CAD and
the real kinematics, so re-running the pipeline after a design change films the new design.

`make.py` makes it by default (it builds in `video/build/anatomy/`):

```sh
uv run video/make.py stills     # one frame per shot -> video/build/anatomy/stills.jpg (~30 s)
uv run video/make.py preview    # 960x540 film -> video/build/anatomy/preview.mp4 (~25 min)
uv run video/make.py final      # 1920x1080 film -> video/out/horizon-arm.mp4 (hours)
uv run video/make.py edit --quality final   # re-cut only (text or music changed)
```

The first film, the 70-second **launch film** (v1, `storyboard.py`, below), is
`--film launch`: `uv run video/make.py --film launch final` cuts
`video/out/horizon-arm-launch.mp4`, and `--film launch pack` zips it to render on
another machine with only Blender.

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

## The launch film (v1)

A 70-second product film, `--film launch`. The arm plays the finale of the Opera Game,
the most famous back-rank mate: 16. Qb8+!! Nxb8 17. Rd8#.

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

## More films

The pipeline makes more than one film, picked with `--film`. The main film,
anatomy, is the default: it builds in `build/anatomy/` and cuts to `out/horizon-arm.mp4`.
The launch film keeps its storyboard (`storyboard.py`) and its build folder (`build/`)
and cuts to `out/horizon-arm-launch.mp4`. Every other film is a storyboard in
`films/<name>.py`, built in `build/<name>/` and cut to `out/horizon-arm-<name>.mp4`
(`film.py` holds the rule).

```sh
uv run video/make.py --film derived stills       # the technical film, 16:9
uv run video/make.py --film reset preview        # the reset film, 9:16
uv run video/make.py --film derived --palette cobalt stills   # try another palette
```

| Film | Storyboard | Length | What it is |
|---|---|---|---|
| **anatomy** (main) | `films/anatomy.py` | 138.9 s, 16:9 | *Anatomy*: the launch film's look, told as a CAD model. The source types itself, the machine prints itself out of its own B-rep wireframe, a long exploded view with balloons and the bill of materials, six detail drawings plotted from hidden-line projections, and the Opera Game from move 13 with all five captures shown |
| launch | `storyboard.py` | 69.5 s, 16:9 | The product launch (v1): dark studio, orange horizon, the Opera Game mate |
| derived | `films/derived.py` | 68.5 s, 16:9 | *Derived, not chosen*: the engineering, one decision and one computed number per shot, drawn like a blueprint |
| reset | `films/reset.py` | 34.8 s, 9:16 | *Reset*: after the mate, the arm puts all the pieces back (18 moves), seen from its own camera in daylight |

The pitches behind the two new films are in [`pitches.md`](pitches.md).

What a storyboard can set, beyond the launch film's `SHOTS`, `LIGHTS`, `FEN` and `GAME`:

- `LOOK`: `night` (the launch film), `drafting` (paper studio with a millimetre grid,
  overcast light) or `daylight` (white seamless, a window light). In `blender/look.py`.
- `RESOLUTION`: the final size, `(1080, 1920)` for vertical; previews are half.
- `PALETTES` and `PALETTE`: accent, ink, soft, plate, paper and grid colours for the
  graphics and the studio; `machine: True` also gives the machine's accent parts the
  film's accent (a colourway). `--palette NAME` tries another without editing.
- `XRAY`: a regex of part names that the `xray` light channel fades to glass; the
  `belts` channel lights the belts in the accent.
- `BUDGET = True`: quote `cad/budget.py`'s report. Titles may then use the
  engineering facts (`{farthest}`, `{drive_c}`, `{inertia_parallel}`, ... see
  `engineering_facts()` in `export_scene.py`); the `readout` style prints the report.
- Per shot (`shot(..., hide=["lamp"])`): groups to leave out, as a drawing omits a part.
- Cameras: `cam(..., ortho=WIDTH_MM)` is an orthographic camera (plan and elevation
  views). Arm: `tour(pose, pose, ...)` moves through poses; `game(start, speed,
  end=...)` can end at a given game time, and negative times count back from the
  end of the game. `GAME = [("arm", "reset")]` puts every piece home
  (`reset_moves()`).

The new films' title styles (dimension lines, the reach map, the camera frustum,
link outlines, the budget readout, the title block, cards, tally, path traces) are in
`titles_films.py`, set in Geist, Geist Mono and Instrument Serif (SIL OFL, in
`fonts/`). Their scores are in `sound_films.py`.

The CAD film ("anatomy") adds, all gated by `EDGES = True` in its storyboard:

- **The wireframe.** `export_scene.edge_lines()` writes every part's B-rep edges as
  polylines next to its mesh; `blender/scene.py` turns them into thin tubes that ride
  with the part (and explode with it), glowing in the accent on the `wire` channel.
- **The build plane.** Every material is cut off above the height the `build` channel
  sets (metres, world Z), with a hot line where the cut crosses a surface, so the
  machine appears to be printed bottom-up. `build` = 9 shows everything.
- **Drawings.** `DRAWINGS` names printed bodies; the export projects each with
  build123d's hidden-line removal (top, front, right side, isometric) and finds which
  views are symmetric and which parts are turned. The `sheet` style lays each out as
  a detail drawing on an A3 blueprint (deep blue, white ink, a faint 5/25 mm grid,
  sliding up opaque over the last one): ISO frame and zones, a standard scale (ISO 5455),
  third-angle views plotted by a pen with ISO 128 line weights, chain centre lines
  only on the real symmetry axes, ISO 129 dimensions (Ø on turned parts), notes, a
  revision table and an ISO 7200-style title block (PETG mass from `budget.py`, bed
  fit, face and edge counts).
- **Captures.** Each capture is shown: the arm's in close-up, the human's with a
  camera flash and a tag on the rail slot the piece went to (`detect` for a move seen
  from the robot's camera); the move list keeps a tally of what each side took.
- **Occlusion.** The CHECK and CHECKMATE rings on the board (`titles.style_mark`, both
  films) are hidden behind the pieces standing in front of them: each nearby piece's
  real mesh is projected to a silhouette and compared with the board's depth.
- `CODE` quotes lines of `cad/config.py` (with derived values evaluated), `BALLOONS`
  labels exploded parts, `MOVES` gives the game in notation for the move list.
- Title styles in `titles_cad.py` (code, viewport, axes, balloons, bom, sheet, status,
  capture, timelapse, movelog, detect, specline); the score is `anatomy` in `sound_films.py`.

## Alternative scores

The main film has two more soundtracks to choose from, in `sound_alts.py`: *hype* (a
dramatic opening, then a dance-floor drop on the reveal) and *phase* (two marimbas
phasing on one figure, clapped on game time in the game). They keep every sound
effect of the film's score. `rescore.py` lays one on the finished cut without
rendering anything: the picture is copied as it is, the new track is cut and faded as
`blender/edit.py` does.

```sh
uv run video/rescore.py hype      # -> video/out/horizon-arm-alt-hype.mp4 (under a minute)
uv run video/rescore.py phase --from video/build/anatomy/preview.mp4   # on the preview
uv run video/sound.py --score phase   # the track alone -> build/anatomy/sound/
```

## The studio: explore the design in Blender

Not a film: a .blend to look around the design in, for anyone new to Blender.

```sh
uv run video/make.py studio      # ~1 min -> video/build/studio/horizon-arm-studio.blend
blender video/build/studio/horizon-arm-studio.blend
```

`studio_export.py` exports the CAD (the pieces in the starting position) and a short
demo, and `blender/studio.py` builds the file:

- one collection per assembly (1 Spine & base, 2 Shoulder pod, 3 Upper arm, 4 Forearm,
  5 Magnet nose, 6 Camera & ring light, 7 Board, 8 Storage, 9 Chess pieces), to hide,
  show or isolate in the Outliner
- on the timeline, the arm plays 1. e4 and 2. Nf3 and docks again, with real
  kinematics; markers show each pick-up and set-down. The file opens on the knight
  in flight
- nine named cameras (hero, front, side, plan, robot's eye, close-ups); the
  shoulder pod and nose cameras ride with the arm
- CONTROLS has an `explode` slider (0 to 1, N panel > Item) that pulls the arm apart,
  the launch film's exploded view, at any frame
- the "Reset" film's daylight studio, so F12 renders cleanly; units in millimetres
- a START HERE guide (mouse, keys, cameras, rendering) in the Scripting tab's Text Editor

A beginner's guide to the file: [`docs/blender-studio.md`](../docs/blender-studio.md).

It also renders every camera and an exploded view to `video/build/studio/renders/`.
The file is regenerated by each run, so Save As elsewhere to keep your own changes.

## Rendering on another machine

`uv run video/make.py --film launch pack` writes `video/out/horizon-arm-film.zip` (the
launch film only, for now): the exported
scene and motion, the final titles, the Blender scripts, the music (if any) and
two launchers. The other machine needs **only Blender 5.x**: unzip, then run
`render.bat` (Windows) or `./render.sh` (Linux). It renders the 2085 final
frames (resumable) and cuts `horizon-arm.mp4` next to the launchers. The pack's
`README.txt` covers picking the NVIDIA GPU on a hybrid-graphics laptop.

Re-make the pack after any CAD or storyboard change; it is a snapshot. The
full repo also works there (`uv sync`, then `make.py final`, for any film), since `make.py`
finds Blender on PATH, in `BLENDER`, or under Program Files on Windows, and the
title font ships in `video/fonts/` (SIL OFL, see `OFL.txt`).

## Running it here

- On the Windows / RTX 4060 laptop (the dev machine since 2026-11-18), `make.py`
  finds Blender 5.3 under Program Files. A final frame takes about 2.95 s for
  anatomy (4167 frames, 3.4 h) and 2.1 s for the launch film; see
  `docs/showcase/it-wasnt-the-gpu.md` for why it varies by shot, and when the GPU
  itself slowed down.
- If the cut is stopped (the anatomy final's was, once, when memory ran low), the
  frames are kept: `make.py edit --quality final` re-cuts in about 4 minutes.
- On the old Fedora Silverblue laptop, Blender was the Flatpak (set
  `BLENDER="flatpak run org.blender.Blender"`), whose sandbox does not see the
  host's /tmp, so all intermediate files live in `video/build/` (gitignored).
- Blender runs with `--python-exit-code 1`, so a script error stops the pipeline.
- `ffmpeg` is not needed: Blender's own encoder writes the MP4.

## Status and next steps

See "Launch film" in `docs/roadmap.md`.
