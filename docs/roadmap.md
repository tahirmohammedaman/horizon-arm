# Roadmap

## Done (2026-10-29)

- Concept CAD of the full scene: arm, board, pieces, trays, deck and camera
  mast, all parametric from `cad/config.py`.
- Reach check over all 80 targets, with joint limits and simple collision rules.
- STL/STEP export of every printed body.

## Next: CAD

1. Choose the real parts (motors, bearings, magnet, camera) and replace the
   placeholder dimensions.
2. Split the links and housings into printable shells: belt channels, bearing
   seats, a tensioner on each belt, screw bosses, cable routing through the joints.
3. Effector: steel-disc size, magnet force vs piece mass, a stop that keeps the
   piece from swinging.
4. An electronics bay (in the base or under the deck) and cable management.
5. Check stiffness and deflection of the 220 mm links with the tip load.
6. Print a test set of pieces and confirm the camera can tell them apart from above.

## Later: software

- Motion: joint-space moves with lift → travel → lower, a path that avoids the
  park pose, homing (endstops or sensorless).
- Vision: board calibration from the fixed camera, move detection.
- Glue: engine move → pick/place sequence (captures go to the tray, then
  promotions, castling, en passant).
