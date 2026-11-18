# Second film: pitches

**Status (2026-11-18):** both chosen and built as `video/films/derived.py` and
`video/films/reset.py`, with stills and low-res previews (see `video/README.md`,
"More films"). Changes from the pitches below, made while building: film A is drawn
as a blueprint (deep-blue paper, white lines, amber; the palettes tried are in its
`PALETTES`), its ghosts are link outlines rather than 3D copies, and the park shot
dimensions the 7 mm gap directly. Film B is seen from the robot's own camera, in
sage green, and plans 18 moves. Type: Geist, Geist Mono and Instrument Serif.

Two ideas for a second launch film, each with a different look from v1 (the dark
cyclorama, orange horizon glow, product-launch tone, the Opera Game mate). Both
are rendered by the existing pipeline, extended; neither replaces v1.

All numbers below are from `cad/budget.py` and `cad/reach_check.py` as of
2026-11-18. In the films they would be computed at export time (like v1's
`{reach}`), so a design change updates them.

---

## A. "Derived, not chosen" (the technical film)

**Hook.** *Every number in this film was computed by the CAD that drew it.* A
60-second walk through why the arm is shaped the way it is: each shot takes one
decision from `docs/design.md`, shows the mechanism moving, and lands one number
with a dimension line. The title comes from `design.md`: "Heights are derived,
not chosen."

**Audience.** Engineers, makers and the ML/systems crowd: people who pause the
video to read the numbers.

**Look: the drafting table.** The opposite of v1's night.

- Light: a pale, cool-grey studio, soft overcast light from above, a faint
  millimetre grid on the floor. No glow, no bloom, little depth of field.
- Cameras: **orthographic** for the elevation and plan shots (like an
  engineering drawing), cutting to slow perspective moves between them.
- Materials: the CAD palette as it is (white, graphite, black spine), with
  **x-ray** housings in the mechanism shots so the belts and pulleys show. Belts
  and the part being explained are lit in the orange accent.
- Graphics: dimension lines pinned to real 3D points (arrowheads, extension
  lines, the number in the middle), counters, and a plan-view reach map. Graphite
  ink, orange numbers. Type: JetBrains Mono for all numbers, Manrope for the
  headlines (both already bundled).
- Music: a minimal 100 bpm pulse (clicks, marimba-like plucks, low sine bass),
  with a tick each time a dimension lands and the real stepper whine under the
  moves. Synthesised by `sound.py` from the timeline, as in v1.

**Shot list (about 62 s, 16:9).**

| Time | Shot | What it shows | The data |
|---|---|---|---|
| 0:00 | open | Black. One orange dimension line draws itself: **381.6 mm**. *Every number in this film was computed by the CAD that drew it.* | farthest target, `reach_check.py` |
| 0:04 | stack | Ortho side elevation. The height chain builds up next to a king: king 56, stalk 64 = king + 8, Z travel 120 = 2 x king + 8. The pod rides from 118 to 238 mm. | `config.py` derived heights |
| 0:12 | coaxial | X-ray pod, slow orbit. Motor 1 turns five times for one turn of the hub; motor 2's shaft runs down through it. Counters: 16:80 = 5:1, a closed 220 mm belt puts each motor 58.4 mm from the axis. | `belt_centre()`, budget "Belts" |
| 0:21 | parallel | Ortho plan from above. Joint 1 sweeps alone and link 2 slides sideways **without turning** (ghosts every few frames show the parallel copies). Then: inertia 105 vs 239 kg·cm². | the 1:1 elbow belt, budget "Joints" |
| 0:29 | reach | Plan view. The 52-400 mm annulus draws, then the 96 targets light up (64 squares, 16 pockets, 16 rail slots) as the arm visits a few. h8 at 381.6 mm: 18.4 mm to spare. | `reach_check.py` |
| 0:38 | fold | Low side view: link 2 folds flat under link 1 to reach d1 (157.6° of the 165° limit). No dead zone in front of the base. | underslung links |
| 0:43 | bed | Exploded assembly. Each printed body flashes inside a 220 mm print-bed square; a counter runs to 48 bodies, the largest 195 mm. | `export.py` bed check |
| 0:51 | park | The arm wraps round the spine onto its dock. Dimension: **7 mm** to the spine, 5 required. The tightest gap in the design. | park pose check |
| 0:55 | eye | The lamp's view frustum over the board: 48 x 37° lens for a 43 x 36° scene, 4.3 px/mm. | budget "Camera" |
| 0:59 | end | The budget readout types itself down the screen, every line `ok`. **0 unreachable. 0 FAIL.** HORIZON ARM. | `budget.py` output |

**Pipeline additions.** Per-film storyboard, look and resolution (below);
orthographic cameras in `cam()`; a light "drafting" look in `look.py` with x-ray
materials switched per shot; ghost copies of a group at chosen times; new title
styles in `titles.py` (dimension line between two 3D points, counter, reach map,
frustum, the budget readout); budget numbers added to the export's facts.

---

## B. "Reset" (the satisfying one, vertical)

**Hook.** *After the game, it tidies up.* The film starts on the last frame of
v1, the Opera Game mate, and the arm puts every piece back on its starting
square: the captured ones out of its fans and the human's rails, the rest from
where the game left them. 30-odd seconds, one continuous overhead view, speeding
up as it goes, ending on a perfect start position. It shows a real design
decision: the arm can reach all 32 storage places, so it can reset the board by
itself.

**Audience.** Social (Shorts / Reels / TikTok): chess fans and the
"oddly satisfying" crowd. A natural sequel to v1.

**Look: morning daylight, top-down.**

- Light: high-key, a big soft window light from one side, a white seamless
  floor with soft contact shadows. Calm, airy, the opposite of v1's drama.
- Camera: mostly the overhead view, framed **9:16**. The deck is 475 x 646 mm,
  taller than wide, so it fills a vertical frame. Two short close-ups (a
  pickup from a fan, the last piece set down).
- Graphics: almost none. Each move leaves a thin orange trace of the nose's
  path that fades slowly, so the paths pile up into a drawing of the whole
  reset. A small counter. Type: Unbounded for the wordmark, Manrope otherwise.
- Music: each set-down plays one pluck note; the notes climb through a scale
  and the last piece completes the chord. Soft room tone, magnet clicks, the
  stepper whine. Synthesised by `sound.py`.

**Shot list (about 34 s, 9:16).**

| Time | Shot | What it shows |
|---|---|---|
| 0:00 | mate | Overhead on the final position of v1: 17. Rd8#. *Game over.* |
| 0:03 | first | Close-up: the nose comes down on a captured piece in a fan and lifts it. Real speed. |
| 0:06 | reset | Overhead. The pieces go home one by one, speed ramping from 1x to about 8x. The traces pile up; the counter runs. |
| 0:26 | last | Slow motion close-up of the last piece set down. Click. |
| 0:29 | end | Overhead: the start position, all paths drawn faint over it. **HORIZON ARM** *Ready when you are.* |

**The data.** The real planner (`animate.plan_transfers`, already used by v1)
and IK for every move; the storage positions from `config.py`. A small reset
planner orders the moves so that a piece sitting on another's home square moves
first.

**Pipeline additions.** Per-film storyboard, look and resolution; a `reset`
arm action (a list of transfers instead of a game); a "daylight" look; a
path-trace title style; a pluck-per-set-down layer in `sound.py`.

---

## Shared pipeline change (both ideas need it)

Today the pipeline assumes one film. Proposal, keeping v1 byte-for-byte where it
is:

- v1 stays `video/storyboard.py`, built in `video/build/`, cut to
  `video/out/horizon-arm.mp4`. `make.py final` keeps doing exactly that.
- A new film is `video/films/<name>.py`, chosen with `make.py --film <name>
  stills|preview|final|edit|pack`, built in `video/build/<name>/` and cut to
  `video/out/<name>.mp4`.
- A storyboard can set `LOOK` (`"night"` for v1, the default) and `RESOLUTION`
  (1920 x 1080 default, 1080 x 1920 for vertical).

Render cost on this laptop: at v1's ~2.1 s per final frame, A (~1900 frames)
is about 65 min and B (~1000 frames) about 35 min. Previews are a few minutes.
