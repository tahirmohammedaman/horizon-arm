# Roadmap

## Where it stands (2026-11-18)

The project moved from the Fedora laptop to the Windows 11 / RTX 4060 laptop on
2026-11-18 (see `setup.md`); work continues there.

The design was redone from scratch as a spine SCARA. The reasons are in
`design.md`; the first design is still on `main` at commit `15c982c`.

Done:

- Concept CAD of the whole machine, parametric from `cad/config.py`: spine, plinth
  and dock, shoulder pod with the coaxial drive, both links, floating nose, camera
  lamp, board, capture fans, side rails, light bar, paddle, and the crowned set.
- Reach check over 96 targets (64 squares, 16 capture pockets, 16 rail slots) and
  the park pose, with joint limits and plan-view collision rules.
- Engineering budget: masses, inertia and speed, resolution, belts, droop, Z drive,
  magnet margin, camera view, and fit checks that fail the script if violated.
- STL/STEP export of all 48 printed bodies, each checked against a 220 mm bed.
- A move animation in the viewer, and a script that regenerates the doc pictures.

Not done: nothing is print-ready. Housings are shapes, not shells with screw
bosses. See "Open questions" in `design.md` for every known simplification.

## Decisions waiting for you

1. **Piece rotation.** Carried pieces turn with the forearm (`design.md`,
   "Known trade-off"). Accept it, fix it by regrasping in software, or add a wrist
   servo. Watch `uv run cad/animate.py --move g1f3` before deciding.
2. **Controller.** A 3D-printer board running printer firmware, or a
   microcontroller with your own firmware. It sets what the plinth must hold.
3. **Camera module and lens.** The lamp is sized for a 38 mm board with an M12
   lens of about 48° × 37°.
4. **Square size.** Still 40 mm. Larger squares need longer links and a longer
   elbow belt; `reach_check.py` and `budget.py` will show what breaks.

## Next: bench tests before more CAD

These decide numbers the CAD currently assumes. Each needs only a few parts.

1. **Magnet and crown.** Print one crown with a steel cap and the nose. Measure
   the hold force, check that the piece releases cleanly when the magnet switches
   off, and check that the skirt centres a piece from 3 mm off.
2. **Pieces under a camera.** Print one of each piece. Photograph them from 680 mm
   and confirm the collars can be told apart, in both colours, on both square colours.
3. **Belts.** Confirm closed GT2 loops of 220 mm and 520 mm are in stock. If the
   520 mm is not, pick the nearest and change `ELBOW_BELT_TEETH` and `L1` together.

## Next: CAD

1. Replace the placeholder dimensions with the real parts once they are chosen.
2. Shoulder pod: split the chassis into floor, mid deck and top plate; add slotted
   motor mounts for belt tension, bearing seats with real fits, and screw bosses.
3. Shoulder hub: check that a printed hub is strong enough, or use an aluminium tube.
4. Links: screw bosses for the belly pan, the idler's adjuster, bearing fits.
5. Nose: the float spring, the touch-off switch, and how the magnet is retained.
6. Cable path from the plinth through the chain, pod and links to the nose, with
   a service loop at each joint.
7. Homing: hard stops and where the sensors go (or sensorless homing).
8. Spine foot and deck fixings; how the lamp bracket clamps the extrusion.
9. A printable tolerance test piece for the bearing and belt fits.

## Launch film (`video/`)

Phase 1 is done (2026-11-17): the whole pipeline from CAD to MP4. Phase 1b
(same day): the Opera Game finale (16. Qb8+!! Nxb8 17. Rd8#, the human's reply
seen by the robot's camera), a speed ramp into the mate, and a motion-graphics
package in `titles.py` (new type, animated titles, HUD), and a generated
soundtrack (`sound.py`: score and effects synced to the timeline). How it works
and how to change it: `video/README.md`.

- Preview: `uv run video/make.py preview` renders 960x540 (it took about 20
  minutes on the old Fedora laptop's iGPU, 0.6 s a frame); the cut takes ~25 s.
- Final: rendered on the RTX 4060 on 2026-11-17/18 from the render pack (`make.py
  pack`, unzipped, `render.bat`): 2085 frames at about 2.1 s each, 74 min plus a
  2-minute cut. The MP4 (1920x1080, 30 fps, 69.5 s, AAC stereo) is in
  `horizon-arm-film/horizon-arm.mp4`. Now that this is the dev machine,
  `uv run video/make.py final` can render here directly.

Phase 2:

1. Watch the final at full size. Look for: the orange glow level, the explode
   shot (busy mid-flight; tune EXPLODE and the stagger), and game_eye (the pod
   blurs past at the left, and the overhead board is bright under the ring light).
2. Music: the generated score is a placeholder that is in sync. For a real track,
   drop it in `video/music/` (or replace the pack's), then re-cut (`make.py edit
   --quality final`, or re-run the launcher). Nudge shot durations onto the beat
   in `storyboard.py`.
3. Optional: a 9:16 social cut, a few Cycles hero stills.

## The main film: Anatomy (`video/films/anatomy.py`)

Since 2026-11-19 the main film, and `make.py`'s default: 138.9 s, 16:9, the launch
film's look told as a CAD model (see `video/README.md`). Six previews (tags
`anatomy-preview-1` to `-6`), then the full-resolution render of preview 6 to
`video/out/horizon-arm.mp4`. The launch film (v1) is `--film launch` and cuts to
`video/out/horizon-arm-launch.mp4`.

## Second films (`video/films/`)

Started 2026-11-18 (branch `film-two`). Two new films from the same pipeline, which
now takes `--film NAME` (the launch film keeps its paths and output; see
`video/README.md`, "More films"). Pitches: `video/pitches.md`.

- **derived** ("Derived, not chosen", 68.5 s, 16:9): the technical film. One
  decision from `design.md` per shot, every number computed at export from
  `config.py`, the kinematics and `budget.py`'s report. Blueprint palette.
- **reset** (34.8 s, 9:16): after the Opera Game's mate the arm puts all the pieces
  back (18 moves, planned by `reset_moves()`), seen from its own camera. Sage palette.

Both have stills and a low-res preview. Next:

1. Watch the previews; tune timings, the type sizes on a phone (reset), and the
   x-ray orbit (derived, "coaxial").
2. Pick palettes for good (`--palette` tries the others: cobalt, signal; lilac, sky).
3. Final renders: `uv run video/make.py --film derived final` and `--film reset final`
   (`--film derived` and `--film reset` stay needed: the default is now anatomy).
4. The reset shows every moved piece turned (up to 161°): see
   `docs/showcase/the-reset-and-the-knights.md`. A test case for the piece-rotation
   decision above.

## Later: software

- Motion: joint-space moves, lift → travel → lower, smooth acceleration, a path
  planner that respects `kinematics.problems()`. `animate.plan()` is a starting
  sketch of the move sequence.
- Vision: board calibration from the fixed camera, crown detection, collar
  classification, move detection, pausing when a hand is over the board.
- Arm calibration from the fiducial on link 2.
- Glue: engine move → pick/place sequence (captures to the fans, promotion from
  the spare queen, castling, en passant), and resetting the board after a game.
- The light bar and the paddle.
