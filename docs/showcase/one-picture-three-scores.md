# One picture, three soundtracks

**What happened.** The main film had just finished its 3.4-hour final render when its
first review came back about the sound, not the picture: every time one of the six
manufacturing drawings finished plotting, a bell rang. Six bells in 24 seconds. The
request was two new soundtracks to compare with the first: one *hype* (loud, bright,
a dramatic opening), and one that is "something different". Each should end its
drawings on something other than the bell: one quiet, one a new sound.

None of the picture had to be rendered again. The soundtrack isn't a recording. It's
a program that reads the film's timeline (every cut, every title, every move of the
arm) and synthesises the music and the sound effects to fit it. So a new score is a
new function, written in about 40 seconds of compute, and laid on the finished cut
next to a picture that is copied byte for byte. The three MP4s have the same
video stream, MD5 and all.

The "something different" is *phase*, after the phase music of the 1960s and 70s.
Two marimbas play the same twelve-pulse figure. While the machine prints itself, the
second marimba runs a little fast and drifts exactly one pulse ahead, and it moves one
more on every cut. In the game the figure is clapped: White on the left, Black on the
right, on the game's own clock. So the clapping races in the time-lapse and slows in
the slow motion, and Black's part shifts one pulse with every move. At the mate the
two players come back into phase.

**The mechanism.**

- The bell was one line in `video/sound_films.py` (`anatomy`): `pluck(81, 1.2, 3.0)`
  at −25 dB, 2.6 s into each sheet, where the plotted dimensions finish. That's a bright
  mallet on A5 (880 Hz) with a long reverb send. In the
  film's score the 0.3 s after each sheet completes peaks at −7.9 to −9.7 dBFS, up to
  3 dB over the moment before
  ([data](data/anatomy-scores-loudness.csv)).
- *phase* replaces it with a low wooden tap (A3 at −38 dB, damped): its peak is level
  with the bar before it. *hype* puts a rubber stamp (a falling thud and a slap of
  paper) on the backbeat at 2.5 s, so it lands with the clap.
- The scores live in `video/sound_alts.py`. They reuse the film's instruments and
  mixer (`video/sound.py`) and keep all its sound effects through one shared
  `effects()`: the typing timed to each character, the plotter pen, the robot's camera,
  the stepper whine, the magnet clicks and the chess clock. `sound.py --score NAME` writes
  `build/anatomy/sound/horizon-arm-score-NAME.wav`.
- `video/rescore.py NAME` then runs `ffmpeg -c:v copy` with the new track, cut and
  faded over the last two seconds as the Blender edit does. Laying one score on the
  1920×1080 cut takes under a minute. Rendering the picture took 3.4 hours.
- *hype* had a mixing surprise. Its first version was *quieter* than the film's score
  through the product shots (−20.6 vs −18.3 dB RMS), although it has a kick on every
  beat. The mixer normalises to the 99.95th percentile of the level, and *hype*'s big
  drop hits set that ceiling, which pulled everything else down. Raising the grooves
  by 3.5 dB (`LOUD`) put them at −17.5 dB, with the quiet moments (the human
  thinking: −29 dB) kept as contrast.
- Phasing, in numbers: on the build the second marimba plays 33 notes in the time the
  first plays 32 (8 s). So it gains one twelfth of the figure, a pulse of 0.25 s, and
  arrives one pulse ahead exactly on the reveal's cut.
- In the game, `game_pulses` puts a pulse wherever the game clock crosses a multiple of
  0.25 s, the same rule the chess clock already used. In the time-lapse the clock runs
  at up to 5×, so each clap there is softened by 6 dB per doubling of speed.

The three spectrograms, top to bottom: the film's score, *hype*, *phase*. In *hype* the
dark notches are the breaths before each drop: before the build, before the reveal,
before the second drop, during the human's think, and the quarter-second before
CHECKMATE.

![Spectrograms of the three scores](../images/anatomy-three-scores.jpg)

Evidence: `video/archive/anatomy/edition-7-alt-scores/` (both MP4s, the WAVs, full-size
spectrograms, the sources), tag `anatomy-alt-scores-1`.
