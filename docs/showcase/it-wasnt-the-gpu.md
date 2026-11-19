# It wasn't the GPU getting tired

**The hook.** The final launch film rendered on a laptop RTX 4060 over two
sittings. The first frames took 1.4 seconds each; by the middle of the film they
took nearly 3. The obvious suspect is a laptop GPU heating up and slowing down.
The render logs say otherwise: the frames got slower because the *lights came
on*.

## What the logs show

Blender logs a timestamp for every saved frame. Taking the gap between frames
gives 2083 frame times (mean 2.07 s), and grouping them by shot:

| Shot | What's in it | Mean s/frame |
|---|---|---|
| eye | close on the camera lamp | 1.05 |
| open | dark, only the horizon glow | 1.39 |
| pod | close on the shoulder | 1.71 |
| reveal | silhouette, then the key light comes up | 2.31 |
| explode | the whole machine, flying apart, fully lit | 2.85 |
| game_wide | wide, fully lit | 2.64 |

Within each shot the times are tight (explode: 2.69 to 3.14 s), and they jump at
the cuts. A GPU slowing down from heat would drift across the cuts.

The clincher is inside a single shot. In the reveal the camera hardly moves, but
the key light goes from off to full:

| Reveal frames | Key light | Mean s/frame |
|---|---|---|
| 271 to 309 | off | 1.29 |
| 310 to 375 | ramping up | 2.26 |
| 376 to 450 | fully on | 2.89 |

And the two sittings (day 1: frames 1 to 1481, day 2: 1482 to 2085) average 2.10
and 2.00 s: no slowdown over time at all.

**Why lights cost so much here:** the film's studio is filled with a thin
volumetric haze (that's what makes the light beams visible). EEVEE has to march
every lit volume and soft-shadow every big area light; with the key, top and fill
lights off, most of that work disappears.

**Why it matters:** the second films are lit very differently (a bright paper
studio, no haze), so this predicts they will render faster per frame than v1,
which is a testable claim for their final renders.

## Evidence

- Per-frame times: [`data/final-render-frame-times.csv`](data/final-render-frame-times.csv)
  and per shot: [`data/final-render-by-shot.csv`](data/final-render-by-shot.csv),
  parsed from the render logs (`horizon-arm-film/render-day1.log` and
  `render-day2.log`, kept with the render, not in git).
- The light cues (when the key comes up) are `LIGHTS` in
  [`video/storyboard.py`](../../video/storyboard.py); the haze is `world(haze=...)` in
  [`video/blender/look.py`](../../video/blender/look.py).

## Postscript: the anatomy final, watched live (2026-11-19)

The anatomy film's final render (4167 frames at 1920x1080, same laptop) was watched
with the GPU's own readings, sampled every 5 minutes with `nvidia-smi`: clock,
temperature, power and the driver's throttle flags. This time the GPU *did* slow
down, in two different ways:

- **Heat, mildly.** For the first two-thirds the clock sat flat at 2490 MHz with no
  throttle flags. From about 72 % on, at 87-89 °C, the driver flagged thermal and
  power limits, and the average clock fell 2-7 % (2323-2482 MHz).
- **Power, more.** Near 94 % the GPU cooled to 63-66 °C, but its power fell from
  about 100 W to 52-57 W and the clock to 1785-1916 MHz (the flag: power cap). The
  laptop was on mains power (79 % battery, charging), so the laptop's own power
  management had cut the GPU's budget.

So the frame time alone can't tell a slow shot from a slowing GPU; the clock and
the flags can. The scenes still mattered more: per shot, the means run from 1.6 s
(the code intro) to 3.9 s (the exploded view) and 4.0 s (assemble), all at full
clock. The last two shots (mate 3.17 s, end 3.63 s) ran under the power cap, and
this render can't separate how much of that was the cap. The whole render took 3.4 h
(2.95 s a frame). It's the same night studio as v1, so it doesn't test the
prediction above about the lighter looks.

Evidence: [`data/anatomy-final-by-shot.csv`](data/anatomy-final-by-shot.csv), from
the saved frames' timestamps (`video/build/anatomy/frames/final/`, not in git).
