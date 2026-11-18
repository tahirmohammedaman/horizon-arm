"""The scores of the films after the launch film, synthesised from their timelines with
the instruments and mixer in sound.py (which calls SCORES[name] for a film other than
the launch film).

  derived  a precise pulse at 100 bpm in E: soft kick, ticks, a marimba arpeggio, the
           chords moving with the shots; a ping as each dimension line lands, blips as
           the tags decode, typing as the budget scrolls, and the real stepper whine
  reset    calm: a warm pad and room tone; every piece set down plays the next note of
           a rising scale, and the last one completes the chord. Magnet clicks and the
           steppers (sped up with the film, so they sing higher in the time-lapse)
"""

import numpy as np

from sound import (
    arm,
    blip,
    boom,
    click,
    envelope,
    hz,
    noise,
    pad,
    pluck,
    rng,
    sine,
    swept,
    times,
)

BEAT = 0.6  # s (100 bpm), the technical film


def chord(mix, at, end, notes, gain, attack=1.0, release=1.6, bright=3.0, verb=0.45):
    mix.add(at, pad(notes, end - at + release * 0.6, attack, release, bright), gain, verb=verb)


def derived(mix, film):
    S = film
    # chords per shot (E Lydian colours): root notes as MIDI
    harmony = {
        "open": [40, 52, 56, 59, 66],
        "stack": [37, 49, 52, 56, 63],
        "coaxial": [45, 52, 57, 61, 63],
        "parallel": [40, 52, 56, 59, 63],
        "reach": [47, 54, 59, 63, 66],
        "fold": [37, 49, 52, 56, 59],
        "bed": [45, 52, 57, 61, 64],
        "park": [42, 54, 57, 61, 64],
        "eye": [47, 54, 59, 61, 66],
        "end": [40, 52, 56, 59, 63, 66],
    }
    names = [s["name"] for s in film.s["shots"]]
    starts = [S[n] for n in names] + [film.length]
    pulse_from = S["open"] + 2.4  # the beat starts when the first number lands
    for i, name in enumerate(names):
        a, b = starts[i], starts[i + 1]
        notes = harmony.get(name, harmony["open"])
        chord(mix, a, b, notes[1:], -21, attack=0.5 if i else 2.0, release=1.2)
        mix.add(a, pad([notes[0]], b - a + 0.5, 0.05, 0.5, 1.2), -18, verb=0.1)
        k = 0
        at = max(a, pulse_from)
        at = pulse_from + np.ceil((at - pulse_from) / (BEAT / 2)) * (BEAT / 2)
        while at < b - 0.05 and at < film.length - 1.5:
            on_beat = round((at - pulse_from) / (BEAT / 2)) % 2 == 0
            if on_beat:
                mix.add(at, boom(0.45, 110, 48, 28, 10), -13, verb=0.04)
            else:
                mix.add(at, noise(0.035, 7000, 16000, 120), -32, pan=0.35, verb=0.08)
            arp = notes[2:] + [notes[2] + 12]
            mix.add(
                at, pluck(arp[k % len(arp)] + 12, 0.7, 1.8), -30, pan=0.45 * (-1) ** k, verb=0.3
            )
            k += 1
            at += BEAT / 2
    # graphics: pings when dimensions land, blips as tags decode, typing for the readout
    for t0, t1, g in film.titles:
        style = g["style"]
        if style == "dim":
            mix.add(t0 + 0.5, pluck(83, 1.4, 3.0), -22, pan=0.3, verb=0.6)
            mix.add(t0 + 0.58, pluck(90, 1.4, 3.0), -27, pan=0.3, verb=0.6)
        if style == "spec":
            for k in range(6):
                mix.add(
                    t0 + 0.12 + k * 0.07,
                    blip(rng.uniform(2200, 3600)),
                    -34,
                    pan=rng.uniform(-0.5, 0.5),
                )
        if style in ("reachmap", "outline", "frustum", "gap"):
            mix.add(t0 + 0.1, swept(0.9, 400, 5000, shape=lambda n: np.linspace(0, 1, n) ** 2), -30)
        if style == "readout":
            for k in range(int(2.4 / 0.05)):
                mix.add(t0 + 0.2 + k * 0.05, click(rng.uniform(3000, 4200), 0.03), -33, pan=0.4)
            mix.add(t0 + 2.7, pluck(76, 2.0, 2.0), -20, verb=0.6)
            mix.add(t0 + 2.75, pluck(83, 2.0, 2.0), -22, verb=0.6)
        if style == "block":
            chord(
                mix,
                t0,
                film.length + 1,
                [40, 52, 59, 63, 66, 71],
                -15,
                attack=0.3,
                release=2.5,
                bright=4.0,
            )
            mix.add(t0, boom(2.5, 90, 34, 6, 1.4), -10, verb=0.3)
    arm(mix, film, clock=False)


def reset(mix, film):
    S = film
    end = film.length
    # room tone and a warm pad under everything (D major, airy)
    t = times(end)
    room = noise(end, 80, 1200) * envelope(len(t), 1.5, 1.5)
    mix.add(0, room, -40, verb=0.2)
    chord(
        mix, 0.0, S["first"] + 0.5, [50, 57, 62, 66, 69], -20, attack=0.4, release=2.0, bright=2.5
    )
    chord(
        mix,
        S["first"],
        S["reset"] + 6,
        [43, 55, 62, 66, 71],
        -23,
        attack=1.5,
        release=2.0,
        bright=2.0,
    )
    chord(
        mix,
        S["reset"] + 6,
        S["last"],
        [47, 54, 62, 66, 69],
        -23,
        attack=2.0,
        release=2.0,
        bright=2.0,
    )
    chord(
        mix,
        S["last"],
        S["end"] + 0.3,
        [45, 52, 61, 64, 69],
        -22,
        attack=0.8,
        release=1.5,
        bright=2.0,
    )
    # one note per piece home, climbing D major pentatonic; the last completes the chord
    scale = [62, 64, 66, 69, 71]
    drops = sorted(
        e["frame"] / film.fps
        for e in film.s["events"]
        if e["kind"] == "drop" and e["frame"] is not None
    )
    for i, at in enumerate(drops):
        last = i == len(drops) - 1
        m = scale[i % 5] + 12 * (i // 5) - (12 if i >= 10 else 0)
        if last:
            for j, n in enumerate((50, 57, 62, 66, 69, 74, 78)):
                mix.add(at + j * 0.06, pluck(n, 4.0, 1.4), -18, pan=-0.4 + j * 0.13, verb=0.7)
            mix.add(at, boom(2.5, 80, 36, 6, 1.6), -12, verb=0.3)
        else:
            mix.add(at, pluck(m, 2.4, 1.2), -17, pan=0.25 * (-1) ** i, verb=0.55)
            mix.add(at + 0.01, sine(hz(m + 12), 0.8, 6), -30, verb=0.6)
    # the end: D major, and "Ready when you are." on two notes
    chord(
        mix, S["end"], end + 1.0, [38, 50, 57, 62, 66, 69], -16, attack=1.0, release=2.5, bright=3.0
    )
    sub_at = film.title("card", 2)[0] + 0.8
    mix.add(sub_at, pluck(74, 3.0, 0.9), -21, pan=-0.15, verb=0.7)
    mix.add(sub_at + 0.4, pluck(78, 3.5, 0.9), -21, pan=0.15, verb=0.8)
    arm(mix, film, clock=False)


SCORES = {"derived": derived, "reset": reset}
