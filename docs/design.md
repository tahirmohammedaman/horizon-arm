# Design decisions

Concept stage, second design (2026-11-17). Proportions, layout and mechanisms are
settled enough to look at and to check with numbers; nothing is print-ready yet.
All dimensions live in `cad/config.py`; this file records *why*.

After changing geometry, run `uv run cad/reach_check.py --no-show` and
`uv run cad/budget.py`. Both exit with an error if something no longer fits.

![The arm carrying the g1 knight to f3](images/hero.jpg)

## The idea in one paragraph

One aluminium spine stands behind the board. A shoulder pod rides up and down it
and holds both joint motors. The arm hangs under the pod and carries nothing but
a magnetic nose, so it is light and fast. The same spine holds the camera and a
ring light over the board, like a desk lamp. The pieces are a custom set whose
tops all share one steel-capped crown: the nose centres itself on it, and the
camera finds it.

## What was given

Answers from the owner before this redesign:

| | |
|---|---|
| Printer | 220–256 mm bed. `PRINT_BED = 220`; `export.py` checks every body against it. |
| Pieces | A custom printed set designed with the robot. |
| Bought parts | Maker-standard hardware is fine (extrusion, linear rail, lead screw, tube). |
| Camera | A bare USB camera module (38 mm board, M12 lens), hidden in a printed head. |

Kept from the first design: 40 mm squares (350 mm board), SCARA kinematics, an
electromagnet, the white / graphite / orange look, one deck plate under everything.

## What changed from the first design, and why

| First design | Now | Why |
|---|---|---|
| Z tower with a motor and lead screw on the tip of link 2 | Z is on the spine; the whole arm rides up and down | The tower was roughly 350 g at the end of the arm (estimate). The tip now weighs 57 g with a piece on it. |
| Joint-2 motor riding on link 1 | Both joint motors in the pod, driving coaxial shafts | Nothing heavy swings. The only wiring along the arm is thin leads for the magnet, the touch switch and the nose light. |
| Link 2 on top of link 1; elbow stops at 150° | Underslung: link 2 hangs below link 1 and folds flat under it | No dead zone in front of the base, and either elbow pose works anywhere. |
| Base column on the deck, 90 mm behind the board | No column. The shoulder axis is 40 mm behind the board | Reach needed drops from 428 to 382 mm, so links shrink from 220 to 200 mm. |
| Z travel 74 mm, low-profile pieces (king 45 mm) | Z travel 120 mm, taller classic pieces (king 56 mm) | Travel is cheap on a spine, so the pieces no longer have to be squat. |
| Flat-topped pieces, bare magnet | Crown on every piece, centring skirt on the nose | Each pickup re-centres the piece, and a carried piece cannot swing. |
| Separate camera mast behind the base | Camera lamp on the spine top, with a ring light | One structure instead of two, and the lighting is the same every game. |
| 16 tray slots for all captures | 16 pockets for the arm's captures, 16 rail slots for the human's | Each side keeps its captures. The arm reaches all 32, so it can reset the board. |
| Park pose over the right tray | Park wrapped round the spine, nose on a dock | Nothing the camera needs is covered, and the arm is supported with power off. |

## Coordinate frame

The origin is on the joint-1 (shoulder) axis at the deck top. +Y points from the
arm toward the board and the human, +X is the arm's right, +Z is up. `theta1` is
measured from +X, counter-clockwise; `theta2` is relative to link 1 (0 = straight).
`z` is the lift of the magnet face above the board surface, and the whole arm
moves by it. With `ARM_PLAYS = "white"`, a1 is on the arm's near-left.

## The arm

### Z on the spine

The spine is a 500 mm length of 2040 extrusion, with its 40 mm side front to
back, where the arm's overhang bends it. An MGN12 rail on its front face carries
the pod on two blocks 60 mm apart. A T8 lead screw beside the spine lifts the pod;
its motor stands on the deck inside the plinth. This is the Z axis of most 3D
printers, so the parts are cheap and familiar.

The screw has an 8 mm lead: 67 mm/s at 500 rpm, so a typical lift takes about a
second. It lifts 1.5 kg (pod, both motors, arm) with 0.05 N·m, an eighth of the
motor's torque. An 8 mm lead is not self-locking, which is why the park pose rests
the nose on a dock (see below).

### Both joint motors in the pod

![The arm with see-through housings](images/arm_xray.jpg)

The pod has two levels. On each, a NEMA 17 drives an 80-tooth pulley on the
shoulder axis through a 16:80 (5:1) GT2 belt:

- **Lower level, joint 1.** The pulley sits on a hollow printed hub that is bolted
  to link 1. The hub turns in two 6806 bearings, one in the pod floor and one in
  the mid deck, 28 mm apart, and they carry the whole arm.
- **Upper level, joint 2.** The pulley sits on an 8 mm shaft that runs down through
  the hub into link 1. There a 60-tooth pulley drives a 1:1 belt to the elbow.

Belt lengths are real: the drive belts are closed 220 mm loops, which puts each
motor 58.4 mm from the axis (`belt_centre()` in `config.py` derives it). The elbow
belt is a closed 520 mm loop; with 60-tooth pulleys its centre distance is exactly
200 mm, which is why `L1 = 200`.

**The 1:1 elbow belt has a useful side effect.** Motor 2 sets link 2's angle in
the *world*, not relative to link 1. When only joint 1 turns, link 2 slides
sideways without rotating. So motor 1 feels link 2 as a point mass at the elbow
(105 kg·cm²) rather than as a long lever (239 kg·cm² for the same arm swung
rigid). `kinematics.motor_angles()` gives the two pulley angles for a pose.

### Underslung, so it folds flat

Top to bottom: pod, link 1, link 2, nose. Nothing hangs below link 1 except link
2, and nothing below link 2 except the stalk. So link 2 folds under link 1 and
its tip passes beneath the shoulder. The elbow limit is ±165° and the tool
reaches from 52 mm to 400 mm from the axis. In the first design the limit was
150° and the nearest squares had 13 mm of margin; now they have 25 mm.

With no column in the way, the shoulder axis sits 40 mm behind the board edge.
The farthest target (a8, h8) is 381.6 mm away, 18.4 mm inside the reach.

### Links

Both links are hollow printed beams with 2.4 mm walls. Link 1 is an upper shell
(roof and walls, printed roof-down) closed by a flat belly pan, so the belt can be
fitted. Link 2's pulley boss rises through the pan into the belt: the boss is the
elbow's bearing housing and its driven pulley in one part. The elbow axle is an
M8 bolt through two 608 bearings.

Each link is 254 mm or less end to end. That fits a 256 mm bed straight and a
220 mm bed turned 45° (it needs 195 mm).

The graphite strip on top of each link is the cable cover: the leads to the nose
run under it.

## Vertical stack and Z travel

Heights are derived, not chosen:

- **Stalk length** (`DROP`, 64 mm) = tallest piece + 8 mm. With the nose on the
  bare board, link 2 still clears every standing king. The nose can therefore
  touch the board anywhere, among any pieces.
- **Z travel** (120 mm) = 2 × king + 8 mm: from the board surface up to carrying a
  king over a standing king.
- Above the magnet face: link 2 underside at 64, link 1 underside at 84, pod
  underside at 112. The pod travels from 118 to 238 mm above the deck.

## Effector: a floating nose

The nose is a printed shell around a 20 × 15 mm electromagnet, ending in a conical
skirt 4 mm below the magnet face. Coming down on a piece, the skirt meets the
piece's crown and slides the piece to centre, from up to 3 mm off. Then the magnet
face lands on the steel cap. Three things follow:

- Placement errors do not add up. Every pickup re-centres the piece on the nose.
- A carried piece is seated in the skirt and cannot swing.
- The arm needs no wrist, because the grip is round.

The quill slides in a sleeve at the tip of link 2. On contact the nose floats up
by as much as 6 mm and trips a switch. So the arm feels the touch, does not need
to know a piece's exact height, and cannot press hard on anything. The same
touch-off on the bare board gives a Z reference anywhere.

Hold force is assumed to be a fifth of the magnet's 25 N rating, because the cap
is thin and smaller than the magnet face. That is still 44 times the heaviest
piece's weight. It is the least certain number in the design: see the roadmap.

### Known trade-off: pieces turn with the forearm

The grip is rigid and there is no wrist, so a carried piece turns by however much
link 2's world angle changes between pickup and set-down. For most pieces this
cannot be seen. A knight ends up facing a new direction (run
`uv run cad/animate.py --move g1f3` to see it), and a king's cross turns.

It does not affect play or the camera, which reads collars at any angle. Two ways
to fix it, neither built yet:

1. **Software.** Set the piece down and pick it up again with the other elbow
   pose. That turns the nose relative to the piece by a known angle, so one or two
   regrasps can cancel the turn. Slower, no hardware.
2. **A wrist.** A micro servo at the tip turning the quill. The quill sleeve is a
   separate part for this reason. It adds about 15 g and three wires to the tip.

## Pieces: the crowned set

![The six pieces](images/pieces.jpg)

Classic turned bodies, 32 mm (pawn) to 56 mm (king), on 24–29 mm bases. Every
piece ends in the same three things:

- **Collar.** Its outline differs per piece and is what the camera sees from above:
  small disc = pawn, disc with four battlements = rook, teardrop = knight, slotted
  disc = bishop, eight-point coronet = queen, cross = king. So the camera can read
  a position it has not been following, such as a puzzle set up by hand.
- **Crown.** An 18 mm cylinder, 5 mm tall, identical on all 32 pieces.
- **Steel cap.** An 18 × 1.5 mm self-adhesive steel disc. 18 mm bridges both poles
  of the 20 mm magnet, and the bright disc is an easy target for the camera.

Pieces weigh about 12 g at most. They print without supports, base down.

## Storage

**Capture fans** hold what the arm captures: 8 pockets each side of the base, on
two arcs around joint 1 (142 and 182 mm). On an arc, every pocket is the same
easy reach. Sixteen pockets hold 15 captures and a spare queen for promotion.

**Side rails** hold what the human captures: 8 slots along each side of the board,
next to where the human's hand already is. Each rail prints as two halves.

The arm reaches all 32 places and the camera sees them, so after a game the arm
can put every piece back on its starting square by itself.

## Camera lamp

![Plan view, arm parked](images/plan.jpg)

A 16 mm tube, 324 mm long, rises at 41° from a socket on the spine top to a round head, 680 mm
above the deck. The head holds the camera module looking straight down, inside a
ring of LEDs behind a diffuser. The USB cable runs through the tube.

The head hangs over y = 150 mm, the middle of everything the camera must see
(fans, board, rails, light bar), not over the board centre. That keeps it 65 mm
further from the human's head. The scene needs 43° × 36°; a 6 mm M12 lens on a
1/2.7" 4:3 sensor gives 48° × 37°. At 5 MP that is 4.3 px/mm, 173 px per square.

Seen at an angle, a tall piece's top appears shifted outward: 25 mm for a king in
the far corner. The crowns make this harmless. Each piece is located by its crown,
whose height is known from its collar, and the budget checks that the pawn
standing behind that king still shows its whole crown (8 mm to spare).

A fiducial marker on top of link 2 lets the camera measure where the arm really
is, so arm-to-board calibration can be automatic and build tolerances matter less.

## Park pose and dock

![Parked: the arm wraps round the spine](images/park.jpg)

Park is `(theta1, theta2) = (236°, 121°)`: link 1 points back-left and link 2
crosses behind the spine, so the arm wraps around it. The nose rests on the dock,
a dummy crown on the plinth's rear corner.

- Nothing the camera needs is covered (see the plan view above).
- With power off, the dock holds the arm up, so the non-locking lead screw does
  not matter.
- The dock is a known point in X, Y and Z for homing checks.

The tighter fold, with link 2 tucked in front of the spine, is not possible: link
2 would cut through the spine's corner. At park the links pass 7 mm from the
spine group, with 5 mm required; this is the tightest clearance in the design.

## The human's edge

- **Horizon bar.** A light bar along the human's board edge: whose turn it is,
  thinking, check, game over. It could also show the engine's evaluation.
- **Move paddle.** A big low button at the human's right hand (`PADDLE_SIDE`),
  tapped to hand the move over, like a chess clock. The camera could detect the
  move alone, but a paddle is unambiguous and is how people already play.

## Plinth and electronics

A low housing (52 mm, so link 2 passes over it) wraps the spine's foot. It holds
the Z motor, the controller and a USB hub, so one USB cable goes to the laptop
and carries both the controller and the camera.

Proposed, not yet chosen: a four-driver board with TMC2209 drivers (three axes
plus a spare for a wrist), a MOSFET output for the magnet, an LED output for the
ring and bar, and inputs for the touch-off switch and the paddle. The laptop does
the inverse kinematics and sends joint-space moves.

The cable chain runs up the *back* of the spine. On its side it would have cost
the park pose 12 mm that it does not have.

## Joint limits and collision rules

`kinematics.problems()` rejects a pose if:

- `theta1` is outside −70…250°, or the elbow fold exceeds 165°;
- either link's tapered outline comes within 5 mm of the spine group (spine, rail,
  lead screw, cable chain), in plan view;
- the nose is low and over the plinth.

Each target has two elbow solutions. `kinematics.ik` keeps the allowed one whose
elbow is furthest toward the board (+Y), so the arm works in front of itself.
Across all 96 targets the links stay at least 53 mm from the spine.

Both links are always above the tallest piece, so nothing else on the deck can be
hit by them; only the stalk goes down among the pieces.

## Numbers from the budget

From `uv run cad/budget.py` (first-order estimates; its assumptions are listed at
the top of the file):

| | |
|---|---|
| Tip mass with a piece | 57 g |
| Arm mass | 375 g |
| Lifted by Z | 1.5 kg |
| 90° swing, joint 1 / joint 2 | 0.37 s / 0.23 s at half the motor's torque |
| Tip motion per microstep, arm stretched | 0.16 mm |
| Motor pulley teeth in mesh | 6.2 (6 is the usual minimum) |
| Belt-spring resonance | 19 Hz for both joints |
| Droop at the nose, arm stretched | 0.44 mm, plus 0.09 mm when a piece is picked up |
| Magnet margin | 44 × the heaviest piece |

## Visual style: "industrial white"

| Element | Colour |
|---|---|
| Housings | warm white |
| Joint caps, trims, trays, chassis | graphite |
| Horizon lines, joint rings, light bar, nose ring | orange `#FF6A13` |
| Spine | black anodised aluminium, left bare |

Every joint axis gets the same graphite cap with an orange ring
(`details.joint_cap`), and each housing gets one thin orange line round it
(`details.band`). Use `--xray` to see the mechanics.

## Open questions / known simplifications

- **Piece rotation** (above): choose regrasp, wrist, or accept it.
- **Magnet hold** on an 18 mm cap is an estimate. Light steel can also stick to an
  electromagnet after it is switched off; a thin non-magnetic film on the nose may
  be needed.
- **Microstep accuracy.** 0.16 mm per microstep assumes ideal microstepping. A
  loaded stepper can be off by a quarter step, about 0.6 mm at full stretch. That
  is inside the skirt's 3 mm capture, but 0.9° motors would halve it.
- **The pod chassis** is modelled as one body. It has to be split into floor, mid
  deck and top plate to be printed and assembled.
- **Fasteners, belt tensioners and cable routing** are shown in outline only. The
  drive belts need a way to tension (slotted motor mounts); link 1 has an idler.
- **Belt lengths** (220 and 520 mm closed GT2) should be confirmed in stock before
  anything is printed. A different elbow belt means a different `L1`.
- **Droop** counts only the links bending. Play in the rail blocks and bearings
  will add to it; it is constant, so calibration absorbs it.
- **Camera module and lens** are not chosen; the field of view is an assumption.
- The board squares are shown inlaid. How to make them (two-colour print, inlays,
  or paint) is open.
