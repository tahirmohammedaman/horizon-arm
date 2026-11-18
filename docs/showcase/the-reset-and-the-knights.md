# The tidy-up that leaves the knights facing the wrong way

**The hook.** After the Opera Game's mate, the arm puts every piece back on its
starting square by itself: the captured ones out of its fans and the human's
rails, the rest from wherever the game left them. It takes 18 moves and about two
minutes, and the board ends up exactly right. Except that every piece it touched
comes home turned. The white king ends up turned 151.5° from where it should face, and
a black knight 140.9°.

## How the reset is planned

The second film "Reset" asks the export for one arm move called `reset`, and
`reset_moves()` in `video/export_scene.py` plans it:

1. Each starting square goes to the nearest piece of the right kind and colour that
   isn't home yet (the spare promotion queen stays in her pocket).
2. A piece can only be set down on an empty square, so the moves are ordered:
   of the moves that can be made now, the one whose piece is nearest the nose goes
   next. White's rook on d8 has to leave before Black's queen can get home to d8;
   White's king leaves c1 before the bishop from the rail can land there.
3. If pieces ever sat on each other's squares in a ring, one would be parked in a
   free pocket first. (This position doesn't need it.)

The 18 moves are then flown in one trip off the dock by the same planner as every
other move (`animate.plan_transfers`), with the real inverse kinematics.

This is the payoff of a design decision: the arm can reach all 16 capture pockets
and all 16 rail slots ("Storage both sides can reach" in `docs/design.md`).

## Why the pieces turn

The grip is rigid and there's no wrist. A carried piece turns by however much the
forearm's angle changes between pickup and set-down, a known trade-off in
`docs/design.md`. Measured over the whole reset:

| Piece | From | Ends up turned by |
|---|---|---|
| white pawn | rail slot L6 | 161.3° |
| white rook | d8 | 158.9° |
| white king | c1 | 151.5° |
| white knight | rail slot L5 | 146.2° |
| black knight | pocket L3 | 140.9° |
| white bishop | rail slot L3 | 5.0° (the smallest) |

Round pieces don't care, and the camera reads collars at any angle, so play is
unaffected. But a knight or a king's cross facing sideways looks wrong to a
person. The design already names the two fixes (regrasp in software with the
other elbow pose, or a micro-servo wrist); this measurement is the first that
shows how big the effect is over a whole reset, and a test case for whichever fix
is chosen.

## Evidence

- All 18 turns: [`data/reset-piece-turns.csv`](data/reset-piece-turns.csv), from the
  exported piece tracks (`video/build/reset/scene/scene.json`, rebuilt by
  `uv run video/make.py --film reset export`).
- The planner: `reset_moves()` in [`video/export_scene.py`](../../video/export_scene.py);
  the film: [`video/films/reset.py`](../../video/films/reset.py).
- The trade-off: "Known trade-off: pieces turn with the forearm" in
  [`docs/design.md`](../design.md).
