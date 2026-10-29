# Design decisions

Concept stage: proportions and layout are settled enough to look at; nothing is
print-ready yet. All numbers live in `cad/config.py`; this file records *why*.
Re-run `uv run cad/reach_check.py --no-show` after changing any geometry.

## Coordinate frame

The origin is on the joint-1 axis at the deck top. +Y points from the arm toward
the board and the human, +X is the arm's right, and +Z is up. `theta1` is measured
from +X, counter-clockwise; `theta2` is relative to link 1. `z` is the magnet lift
above its lowest position. With `ARM_PLAYS = "white"`, a1 is on the arm's
near-left.

## Board: 40 mm squares (decided 2026-10-29)

The first spec had 55 mm squares (a 480 mm board) and 260 + 260 mm links. With
that, h8 sat at 519 mm, right at the 520 mm reach limit, and a capture strip
beside the board was out of reach (586 mm). 40 mm squares give a 350 mm board.
The farthest square is then 428 mm away, so the links can be 220 mm each:
shorter, stiffer and lighter.

## Pieces: custom low-profile set, picked up from the top

Standard pieces are too tall for a short Z axis and have no steel in them.
`pieces.py` defines a printed set with flat tops and a steel disc under each top.
Heights run from 26 mm (pawn) to 45 mm (king); base diameters are 22–28 mm.

## Z travel is derived, not chosen

- Lowest magnet face = board + pawn height.
- Highest magnet face = board + king + clearance + carried king. A carried king
  has to pass over a standing king.
- Travel = 2·45 + 10 − 26 = **74 mm**. To change it, change the piece heights or
  `LIFT_CLEARANCE`.

## Vertical stack: link 2 rides on top of link 1

This is the Epson-style arrangement. Link 2's underside height is set by the
effector at full lift (142 mm). Link 1 sits under link 2, and the base is shorter
still (104 mm). As a result:

- Link 2 and the Z tower clear the base column at any angle.
- The elbow fold limit comes from the quill hitting link 1, at about 160°.
  `THETA2_MAX = 150` keeps a margin.

## Drives

- **Joint 1:** a NEMA 17 stands in the base's rear lobe and drives a 20T→80T GT2
  belt (4:1) to the J1 pulley. A 61814-class thin bearing (90/70/10) serves as
  the turntable.
- **Joint 2:** a NEMA 17 stands *coaxially on the shoulder*, on top of link 1,
  under a white housing. A 20T→80T belt runs inside link 1 to the elbow. The
  motor rides on link 1, so joint 2 is driven relative to link 1 and its mass
  stays near the shoulder (low inertia). The elbow uses 6806 bearings.
- **Z:** a pancake NEMA 17 with an integrated T8 lead screw, under a graphite
  cover on top of the tower. Two 8 mm rods guide an orange carriage. A carbon
  quill (10 mm) runs from the carriage down through link 2 to the effector. A
  tab on the carriage shows through a slot in the tower, so the lift is visible.
- **Effector:** a 20×16 mm holding electromagnet with a status LED ring (placeholder).

## Capture trays beside the base

There are two 2×4 trays (16 slots), one on each side of the base, by the arm's
edge of the board. Sixteen slots cover the up to 15 captured pieces plus a spare
queen for promotion. They are close to the arm (127–176 mm), out of the human's
way, and not where the camera mainly looks.

## Base position and margins

The base axis is 90 mm behind the near board edge. The trays start 105 mm from
the axis. These were tuned so the nearest target (d1/e1) has 12.7 mm of margin
inside the elbow-fold limit, and the farthest (a8/h8) has 11.5 mm before full
extension.

## Deck plate

The arm, board, trays and camera mast all mount on one 12 mm deck. This stops
the arm tipping when it reaches over a8/h8, which the base alone couldn't. It
also keeps the camera, arm and board registered to each other, so calibration
stays valid.

## IK solution choice

Each target has two elbow solutions. Of the allowed ones, `kinematics.ik` keeps
the one whose elbow is furthest toward the board (+Y). That keeps the arm away
from the base and the camera mast. Joint 1 is limited to −45…225°; the rear
sector belongs to the mast.

## Park pose

The park pose is `(theta1, theta2, z) = (0, −120, max)`. Link 1 points right and
link 2 folds back behind the right tray, so the board is clear for the camera.

## Visual style: "industrial white"

| Element | Colour |
|---|---|
| Housings | warm white |
| Joint caps, trims, trays | graphite |
| Accent rings, carriage, status ring ("horizon orange") | `#FF6A13` |

Every joint axis gets the same graphite cap with an orange ring (`details.joint_cap`).
Links are tapered hulls with filleted edges and a graphite inlay. Use `--xray` to
see the mechanics.

## Open questions / known simplifications

- Links are solid in CAD. Real parts need to be split into printable shells
  around the belts and bearings.
- There are no fasteners, belt tensioners, cable routing or electronics bay yet.
- The magnet's holding force vs piece mass is unchecked, as is the steel-disc size.
- The camera's height and field of view (600 mm, straight down) are a guess,
  pending a choice of camera.
- Tipping and stiffness: the deck solves tipping. Link deflection under the tip
  load is not analysed.
