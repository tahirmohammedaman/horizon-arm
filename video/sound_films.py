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

import math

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
from sound import (
    vision as sound_vision,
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


def typing(mix, film):
    """One key per character of the code title, on the frame the character appears
    (titles_cad.style_code types `cps` keys a second from `delay`), a heavier key for a
    space, a return at the end of each line. Returns when the last return lands."""
    t0, _, g = film.title("code")
    first = round(t0 * film.fps)  # the title's first frame
    delay, cps = g.get("delay", 0.4), g.get("cps", 46)
    typed, last, at = 0, -1, t0
    for row in film.s.get("code", []):
        code = row[1].partition("  #")[0]
        for ch in code:
            typed += 1  # this character shows once (t - delay) * cps reaches `typed`
            frame = first + math.ceil((delay + typed / cps) * film.fps - 1e-6)
            at = frame / film.fps + (0.011 if frame == last else 0.0)  # two keys in a frame
            last = frame
            if ch == " ":
                mix.add(at, click(rng.uniform(1300, 1500), 0.045, 0.9), -30, pan=0.05)
            else:
                pan = rng.uniform(-0.3, 0.3)
                gain = -30 + rng.uniform(-1.5, 1.5)
                mix.add(at, click(rng.uniform(1900, 2700), 0.03, 0.4), gain, pan=pan)
        at += 3 / cps  # the return, in the gap before the next line
        mix.add(at, click(1250, 0.07, 1.1), -27, pan=0.2, verb=0.15)
        typed += 6
    return at


def anatomy(mix, film):
    """The CAD film: the launch film's D minor at 120 bpm, built from the machine's own
    sounds: typing under the source, a printer's pulse under the build plane, a plotter
    pen under the drawings, a ping on every balloon and capture."""
    S = film
    beat = 0.5
    # the source: a low drone and the keys
    chord(mix, 0.0, S["build"] + 0.8, [38, 45], -15, attack=3.0, release=1.2, bright=2.0)
    end = typing(mix, film)
    # the pause: the caret waits, the claim lands, a breath in before the cut
    claim = end + 0.35
    mix.add(claim, pluck(69, 2.5, 0.9), -24, pan=-0.1, verb=0.7)
    mix.add(claim + 0.25, pluck(74, 3.0, 0.9), -25, pan=0.1, verb=0.8)
    mix.add(
        S["build"] - 1.2,
        swept(1.2, 200, 3500, shape=lambda n: np.linspace(0, 1, n) ** 2),
        -27,
    )
    mix.add(S["build"], boom(1.5, 80, 35, 10, 3), -17, verb=0.2)
    # the build: sixteenth-note printer steps from the first beat to the reveal, climbing
    # with the plane (which rises at a constant speed over the same span), a riser to it
    a, b = S["build"] + beat, S["reveal"]
    chord(mix, a, b, [50, 53, 57, 62], -20, attack=2.5, release=0.6)
    k, at = 0, a
    while at < b - 0.1:
        u = (at - a) / (b - a)
        mix.add(
            at,
            sine(hz(74 + 12 * u + (k % 4 == 0) * 7), 0.08, 30),
            -29 + 6 * u,
            pan=0.3 * (-1) ** k,
            verb=0.25,
        )
        at += beat / 4
        k += 1
    mix.add(b - 1.6, swept(1.6, 400, 9000, shape=lambda n: np.linspace(0, 1, n) ** 3), -21)
    mix.add(b, boom(4.0, 110, 30, 6, 1.1), -6, verb=0.2)
    mix.add(b, noise(3.0, 200, 9000, 1.6), -15, verb=0.7)
    chord(mix, b, S["crown"], [34, 46, 53, 57, 62], -13, attack=0.15, release=2.0, bright=5.0)
    # the product shots: chords and a pulse
    sections = [
        ("crown", "pod", [50, 53, 57, 64], [62, 69, 64, 65]),
        ("pod", "drive", [50, 53, 57], [62, 65, 69, 74]),
        ("drive", "links", [46, 50, 53], [58, 62, 65, 70]),
        ("links", "explode", [41, 48, 57], [60, 65, 69, 72]),
        ("explode", "drawings", [43, 46, 50, 55], [55, 58, 62, 67]),
        ("drawings", "assemble", [45, 49, 52, 57], [57, 61, 64, 69]),
        ("assemble", "eye", [38, 45, 50, 53], [62, 65, 69, 74]),
        ("eye", "game_wide", [41, 48, 57], [60, 65, 69, 72]),
    ]
    for a_name, b_name, notes, arp in sections:
        a, b = S[a_name], S[b_name]
        chord(mix, a, b, notes, -20, attack=0.5, release=1.4)
        mix.add(a, pad([notes[0] - 12], b - a + 0.4, 0.05, 0.4, 1.2), -19, verb=0.1)
        k, at = 0, a
        while at < b - 0.05:
            if k % 2 == 0:
                mix.add(at, boom(0.45, 100, 45, 28, 10), -14, verb=0.04)
            else:
                mix.add(at, noise(0.035, 7000, 16000, 120), -32, pan=0.35, verb=0.08)
            mix.add(
                at, pluck(arp[k % len(arp)] + 12, 0.6, 1.6), -31, pan=0.4 * (-1) ** k, verb=0.35
            )
            k += 1
            at += beat / 2
    mix.add(
        S["explode"] + 0.6,
        swept(2.5, 6000, 300, shape=lambda n: np.exp(-np.arange(n) / 48000 * 2)),
        -20,
    )
    mix.add(
        S["assemble"] + 0.4, swept(2.2, 300, 5000, shape=lambda n: np.linspace(0, 1, n) ** 2), -22
    )
    mix.add(S["assemble"] + 2.7, boom(1.6, 120, 40, 12, 3), -10, verb=0.2)
    mix.add(S["assemble"] + 2.7, click(2400, 0.06, 0.6), -14, verb=0.3)
    # graphics
    for t0, t1, g in film.titles:
        style = g["style"]
        if style == "balloons":
            for i, _ in enumerate(film.s.get("balloons", [])):
                mix.add(
                    t0 + 0.12 * i + 0.4,
                    pluck(86 + (i % 4) * 2, 0.9, 3.0),
                    -30,
                    pan=rng.uniform(-0.6, 0.6),
                    verb=0.5,
                )
        if style == "bom":
            for i, _ in enumerate(film.s.get("bom", [])):
                mix.add(t0 + 0.4 + 0.16 * i, click(3400, 0.03), -27, pan=0.6)
        if style == "sheet":  # the pen: scratchy noise while it plots, a stamp at the end
            dur = 2.2
            scratch = noise(dur, 1500, 7000) * (
                0.5 + 0.5 * np.abs(np.sin(np.arange(int(dur * 48000)) / 48000 * 2 * np.pi * 7))
            )
            mix.add(t0 + 0.35, scratch * envelope(len(scratch), 0.1, 0.3), -34, pan=-0.2, verb=0.15)
            mix.add(
                t0 + 0.05,
                swept(0.5, 3000, 300, shape=lambda n: np.exp(-np.arange(n) / 48000 * 9)),
                -26,
            )
            mix.add(t0 + 2.6, pluck(81, 1.2, 3.0), -25, verb=0.5)
        if style in ("callout", "chapter", "intro", "title", "end", "viewport", "status"):
            for k in range(6):
                mix.add(
                    t0 + 0.12 + k * 0.08,
                    blip(rng.uniform(1900, 3400)),
                    -34,
                    pan=rng.uniform(-0.5, 0.5),
                )
        if style == "capture":
            mix.add(t0 + 0.05, pluck(88, 1.0, 3.0), -24, verb=0.5)
            mix.add(t0 + 0.12, pluck(93, 1.0, 3.0), -27, verb=0.5)
        if style == "timelapse":
            at = t0
            while at < t1:
                mix.add(at, click(rng.uniform(2800, 4000), 0.02), -33, pan=rng.uniform(-0.4, 0.4))
                at += 0.09
        if style == "leak":
            mid = (t0 + t1) / 2
            mix.add(
                mid - 0.6, swept(0.6, 400, 7000, shape=lambda n: np.linspace(0, 1, n) ** 2), -17
            )
        if style == "mark":
            mix.add(t0, pluck(88, 1.5, 3.0), -22, verb=0.6)
        if style == "vision":
            sound_vision(mix, film, t0, t1)
    # the game: a tense pulse, the mate drone, the CHECKMATE hit, the end chord
    chord(
        mix, S["game_wide"], S["game_eye"], [38, 45, 50], -21, attack=0.6, release=1.5, bright=2.5
    )
    chord(
        mix,
        S["game_eye"],
        S["game_mate"],
        [34, 46, 50, 53],
        -22,
        attack=1.0,
        release=1.2,
        bright=2.0,
    )
    for k in range(int((S["game_mate"] - S["game_wide"]) / 1.0)):  # a heartbeat
        for dt, gain in ((0.0, -15), (0.22, -19)):
            mix.add(S["game_wide"] + k * 1.0 + dt, boom(0.6, 90, 40, 25, 8), gain, verb=0.05)
    mate_at = film.title("mate")[0]
    t = times(mate_at - S["game_mate"] + 0.3)
    drone = sine(hz(38), len(t) / 48000, 0, 0.5) * envelope(len(t), 0.5, 0.25, 1.0)
    mix.add(S["game_mate"], drone, -14, verb=0.4)
    mix.add(mate_at, boom(4.0, 110, 30, 6, 1.1), -4, verb=0.2)
    mix.add(mate_at, noise(3.0, 200, 9000, 1.6), -13, verb=0.7)
    chord(mix, mate_at, S["end"] + 0.5, [38, 50, 54, 57, 62, 66], -14, attack=0.3, release=2.5)
    chord(
        mix,
        S["end"],
        film.length + 1,
        [34, 46, 53, 57, 60, 62],
        -15,
        attack=0.6,
        release=1.4,
        bright=3.5,
    )
    sub_at = film.title("end")[0] + 1.0
    mix.add(sub_at, pluck(69, 3.0, 0.9), -20, pan=-0.15, verb=0.7)
    mix.add(sub_at + 0.45, pluck(74, 4.0, 0.9), -19, pan=0.15, verb=0.8)
    arm(mix, film)


SCORES = {"derived": derived, "reset": reset, "anatomy": anatomy}
