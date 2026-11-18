# The forearm that doesn't turn

**The hook.** Swing this robot's shoulder on its own, and its forearm doesn't
swing with it: it slides sideways, staying parallel to itself, like a drawing
square on a parallel rule. That isn't a trick of software. It falls out of one
belt, and it makes the shoulder motor's job less than half as hard.

## The mechanism

Both joint motors live in the shoulder pod. The elbow is driven from there by a
belt running inside link 1, over two 60-tooth pulleys: a **1:1** belt. The
pulley at the shoulder end sits on a shaft turned by motor 2; the one at the
elbow end is fixed to link 2.

With a 1:1 belt, the forearm's angle follows the pulley at the shoulder, measured
in the *world*, not relative to the upper arm. So when only motor 1 turns, the
shoulder pulley stays still, and link 2 keeps its world angle while the elbow
moves round: it translates without rotating.

## Why it matters: inertia

Motor 1 has to accelerate everything that swings. If link 2 swung rigidly with
link 1, it would be a long lever on the end of a long lever. Because it only
translates, motor 1 feels it as a point mass at the elbow:

| What motor 1 has to swing | Inertia |
|---|---|
| link 2 held parallel (this design) | 105 kg·cm² |
| the same arm swung rigid, stretched | 239 kg·cm² |

That's 44 % of the rigid figure, so the shoulder can accelerate more than twice as
hard on the same motor (budget: 90° in 0.37 s).

**A happy coincidence that isn't one:** the elbow belt is a standard closed
520 mm GT2 loop (260 teeth). With 60-tooth pulleys its centre distance is exactly
200.0 mm, which is why link 1 is 200 mm long: the link length was chosen to fit
a belt size, not the other way round. (Whether that loop is actually in stock is
still on the roadmap's bench-test list.)

## Seen in the technical film

The "parallel" shot of the second film shows it from above: only the shoulder
turns, and outlines of link 2, left behind every 0.85 s, line up parallel.

## Evidence

- `uv run cad/budget.py`, "Joints" and "Belts" sections (the numbers above are its
  output).
- `ELBOW_PULLEY_TEETH`, `ELBOW_BELT_TEETH` and `L1` in [`cad/config.py`](../../cad/config.py);
  `kinematics.motor_angles()` gives both pulley angles for a pose.
- The shot: "parallel" in [`video/films/derived.py`](../../video/films/derived.py).
