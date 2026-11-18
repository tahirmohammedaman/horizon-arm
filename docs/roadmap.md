# Roadmap

## Where it stands (2026-11-17)

The design was redone from scratch as a spine SCARA. The reasons are in
`design.md`; the first design is still on `main` at commit `4d3cb3b`.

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
