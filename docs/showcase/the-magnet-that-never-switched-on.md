# The magnet that never switched on

**What happened.** The film's first feature shot is a macro of a bishop's steel crown,
with the words "The magnet finds it, every time." The nose comes slowly down over the
piece... and stops 12 mm short. The magnet never switched on. The shot claimed the
magnet worked and never showed it working. In the anatomy film's preview 6, the
bishop now jumps up and clicks onto the nose. The nose's ring glows hotter, and for the last
second of the shot the piece hangs from the magnet.

The jump is film licence. The real arm can't do it, and isn't meant to: it lowers the
nose until it touches the crown, and only then turns the magnet on. A magnet's pull
on steel falls off steeply with the gap, so a 20 mm leap is for the camera only.

**The mechanism.**

- In the real pick (`cad/animate.py`, `plan_transfers`) the nose goes down to the
  lift value `stand_z + PIECE_H[kind] - MAG_Z_MIN` (46 mm for a bishop on the
  board), which puts its face on the crown. The magnet then switches on for 0.3 s
  before the lift.
- The crown shot (`video/films/anatomy.py`) is a joint-space glide from lift 120 to
  lift 58 mm over g5, which leaves the nose face 12 mm above the bishop's crown. It
  now has `snap=("g5", SNAP_REACH)`, with `SNAP_REACH = 20` mm.
- `export_scene.snap_lift` watches the gap between the nose face and the crown. The
  first frame it is 20 mm or less, the `magnet` track goes to 1. The piece then rises
  to the nose in `SNAP_PULL` = 0.12 s, accelerating (`p = u²`), and rides with the
  nose for the rest of the shot. The bishop doesn't move in the game, so it had no
  track; the export gives it a static one so the jump can be baked.
- Everything else follows from the `magnet` track, as in a real pick. The nose's
  glow is `power × (1 + 3 × magnet)` (`blender/scene.py`), and `sound.arm` puts the
  magnet's click on the frame it switches on.

**Evidence.** In the export, the magnet switches on at film frame 718 (0-based), 2.93 s
into the 4 s shot, with the nose at lift 65.6 mm. The bishop's base height over the
next frames is 6.0, 7.5, 11.7, 18.4, 23.4 mm (it starts on the 6 mm board). At the cut
it hangs at 18.0 mm, 12 mm off the board, and on the first frame of the next shot it is
back on g5. Tag `anatomy-preview-6`.
