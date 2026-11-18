# Ghosts that looked like smoke

**The hook.** To show the forearm sliding without turning, the technical film
leaves "ghosts" behind: copies of the forearm frozen every second, like a
stroboscope photo. The first version rendered them as see-through 3D copies, and
they came out as a pink smudge, like smoke over the board. The fix was to stop
rendering them and *draw* them, using the outline the collision checker already
knew.

## What happened

**Attempt 1: 3D ghosts.** `blender/scene.py` made linked copies of link 2's parts
every 0.9 s, posed where the arm was at that moment, with a translucent material,
shown from that frame on. In the stills they overlapped into a soft, blurry
streak: alpha-blended copies on top of each other, rendered at preview quality.
You could just make out four parallel copies, but it read as smoke, not as a
drawing, and the drafting look is all crisp lines.

(The smudged frame itself wasn't kept: the stills folder is rebuilt on every
run. Lesson noted: save the "before" picture when a story starts.)

**Attempt 2: outlines.** `kinematics.problems()` already describes each link in
plan view as a tapered outline: a 26 mm circle round the elbow, a 15 mm circle round
the tip, hulled together. That's the shape it keeps 5 mm from the spine. The
export now writes those radii (and the spine's keep-out box) into `scene.json`,
and a title style draws the outline at each ghost moment as a thin accent line
with a faint fill. Crisp, parallel, and true to the geometry the robot is checked
against.

The same outlines then gave the park shot something better than a callout: the
hatched keep-out box, both links' outlines, and a dimension line across the
smallest gap, found the same way `spine_gap()` finds it (7 mm, against 5 required).

## Evidence

- The outline styles `outline` and `gap` in [`video/titles_films.py`](../../video/titles_films.py);
  the outlines in `kinematics._link_gaps()` ([`cad/kinematics.py`](../../cad/kinematics.py)).
- The shots "parallel" and "park" in [`video/films/derived.py`](../../video/films/derived.py).
