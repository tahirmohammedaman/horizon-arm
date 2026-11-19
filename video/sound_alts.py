"""Alternative scores for Anatomy, the main film. The film's own score stays in
sound_films.anatomy; these are other soundtracks for the same picture, picked with
`sound.py --score NAME` and laid on the final cut by `rescore.py`.

  hype   loud and bright: a dramatic opening (braams, taiko, a string ostinato), then
         a dance-floor drop on the reveal. Four on the floor, claps, a rolling bass,
         pumped supersaw chords and a lead hook through the product shots; a battle
         groove for the game, silence before the mate, and the hook again in D major
         on CHECKMATE. Each drawing ends on a rubber stamp on the backbeat.
  phase  minimal, after the phase music of the 1960s and 70s: two marimbas play one
         twelve-pulse figure; on the build the second one drifts a pulse ahead, and
         it moves one more pulse on every cut. Chords breathe once a shot. In the game
         the figure is clapped, White on the left and Black on the right, on game
         time (it races in the time-lapse, slows in the slow motion), and Black's
         clapping shifts one pulse with every move. At the mate both players are back
         in phase. Each drawing ends on a quiet wooden tap.

Every sound effect of the film's own score is kept (the typing, the plotter pen, the
camera, the stepper whine, the magnet clicks, the chess clock); only the music and
the end of each drawing change.
"""

import math

import numpy as np

from sound import (
    BEAT,
    SR,
    arm,
    blip,
    boom,
    click,
    envelope,
    hz,
    impact,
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
from sound_films import chord, typing

# --- Instruments ---------------------------------------------------------------------


def norm(y):
    return y / max(1e-9, np.abs(y).max())


def layer(*parts):
    """Sum signals of different lengths (each from its start)."""
    out = np.zeros(max(len(p) for p in parts))
    for p in parts:
        out[: len(p)] += p
    return out


def kick():
    return norm(layer(boom(0.42, 160, 46, 32, 9), noise(0.012, 1500, 9000, 250) * 0.35))


def snare(dur=0.22):
    return norm(noise(dur, 1200, 10000, 22) * 0.8 + sine(190, dur, 30) * 0.5)


def clap(dur=0.3, lo=900, hi=5500):
    """Three quick slaps and a short tail, like a few hands at once."""
    t = times(dur)
    env = sum(np.where(t >= d, np.exp(-(t - d) * 140), 0) * 0.55 for d in (0, 0.010, 0.021))
    env = env + np.where(t >= 0.03, np.exp(-(t - 0.03) * 16), 0)
    return norm(noise(dur, lo, hi) * env)


def hat(open_=False):
    return noise(0.3, 6500, 16000, 12) if open_ else noise(0.045, 7000, 16000, 110)


def crash(dur=2.2):
    return noise(dur, 3000, 16000, 2.0) * np.clip(times(dur) / 0.003, 0, 1)


def taiko():
    return norm(layer(boom(1.4, 130, 52, 14, 3.2), noise(0.3, 60, 700, 14) * 0.6))


def saw(m, dur, bright=6.0, decay=0.0, detune=0.0, attack=0.003, release=0.03):
    """A band-limited saw (additive), optionally three detuned voices."""
    t = times(dur)
    y = np.zeros(len(t))
    f0 = hz(m)
    for d in (-detune, 0.0, detune) if detune else (0.0,):
        f = f0 * (1 + d)
        for k in range(1, min(40, int(9000 / f)) + 1):
            y += np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6.3)) * np.exp(-k / bright) / k
    return norm(y) * np.exp(-t * decay) * envelope(len(t), attack, release, 1.0)


def braam(notes, dur, peak=12.0):
    """A low brass-like blast: detuned saws whose filter opens fast and closes slowly."""
    t = times(dur)
    bright = 1.2 + peak * np.clip(t / 0.35, 0, 1) * np.exp(-t / 1.6)
    out = np.zeros((len(t), 2))
    for i, m in enumerate(notes):
        for side in (-1, 0, 1):
            f = hz(m) * (1 + 0.007 * side)
            v = np.zeros(len(t))
            for k in range(1, min(32, int(6000 / f)) + 1):
                v += np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6.3)) * np.exp(-k / bright) / k
            pan = 0.5 + 0.35 * side * (1 if i % 2 else -1)
            out[:, 0] += v * (1 - pan)
            out[:, 1] += v * pan
    return out / max(1e-9, np.abs(out).max()) * envelope(len(t), 0.04, dur * 0.7, 1.5)[:, None]


def pump(n, at, t0, depth=0.6, recover=0.24):
    """Sidechain: the gain ducks on every beat of a grid that starts at t0 (s)."""
    t = at + np.arange(n) / SR
    ph = np.mod(t - t0, BEAT)
    return 1 - depth * (1 - np.clip(ph / recover, 0, 1)) ** 2


def marimba(m, dur=0.9):
    """A wooden bar: the fundamental and its tuned fourth and tenth partials."""
    t = times(dur)
    f = hz(m)
    y = np.sin(2 * np.pi * f * t) * np.exp(-t * 4.5)
    if 4 * f < 12000:
        y += 0.22 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 22)
    if 10 * f < 14000:
        y += 0.05 * np.sin(2 * np.pi * 10 * f * t) * np.exp(-t * 60)
    return y * np.clip(t / 0.002, 0, 1)


def vibe(m, dur=2.8):
    """A vibraphone: a soft bar ringing long, with the motor's tremolo."""
    t = times(dur)
    f = hz(m)
    y = np.sin(2 * np.pi * f * t) + 0.12 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 6)
    trem = 1 - 0.3 * (0.5 + 0.5 * np.sin(2 * np.pi * 5.2 * t))
    return y * trem * np.exp(-t * 1.3) * np.clip(t / 0.003, 0, 1)


def gong(dur=5.0, f=55.0):
    """A soft low bowl: inharmonic partials that ring and beat."""
    t = times(dur)
    y = sum(
        np.sin(2 * np.pi * f * r * t) * np.exp(-t * (0.7 + 0.5 * r)) / r
        for r in (1.0, 1.51, 2.02, 2.71, 3.33)
    )
    return norm(y) * np.clip(t / 0.01, 0, 1)


# --- The sound effects both scores keep -----------------------------------------------


def effects(mix, film, stamp):
    """The film's own sound effects, unchanged, except the end of each drawing:
    stamp(mix, t0) plays it (the film's score rang a bell there)."""
    typing(mix, film)
    for t0, t1, g in film.titles:
        style = g["style"]
        if style == "bom":
            for i, _ in enumerate(film.s.get("bom", [])):
                mix.add(t0 + 0.4 + 0.16 * i, click(3400, 0.03), -27, pan=0.6)
        if style == "sheet":  # the pen: scratchy noise while it plots
            dur = 2.2
            scratch = noise(dur, 1500, 7000) * (
                0.5 + 0.5 * np.abs(np.sin(np.arange(int(dur * SR)) / SR * 2 * np.pi * 7))
            )
            mix.add(t0 + 0.35, scratch * envelope(len(scratch), 0.1, 0.3), -34, pan=-0.2, verb=0.15)
            mix.add(
                t0 + 0.05,
                swept(0.5, 3000, 300, shape=lambda n: np.exp(-np.arange(n) / SR * 9)),
                -26,
            )
            stamp(mix, t0)
        if style in ("callout", "chapter", "intro", "title", "end", "viewport", "status"):
            for k in range(6):
                mix.add(
                    t0 + 0.12 + k * 0.08,
                    blip(rng.uniform(1900, 3400)),
                    -34,
                    pan=rng.uniform(-0.5, 0.5),
                )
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
        if style == "vision":
            sound_vision(mix, film, t0, t1)
    arm(mix, film, gentle=True)


def grid(a, b, step, t0=0.0):
    """The times of a pulse every `step` s (counted from t0) in [a, b)."""
    k = math.ceil((a - t0) / step - 1e-9)
    while t0 + k * step < b - 1e-9:
        yield t0 + k * step
        k += 1


def titles(film, style):
    return [(t0, t1, g) for t0, t1, g in film.titles if g["style"] == style]


# --- hype --------------------------------------------------------------------------------

# D minor: bass root, then a supersaw voicing
CHORDS = {
    "Dm": (38, [57, 62, 65, 69]),
    "Bb": (34, [58, 62, 65, 70]),
    "F": (41, [57, 60, 65, 69]),
    "C": (36, [55, 60, 64, 67]),
    "Gm": (43, [55, 58, 62, 67]),
    "A": (45, [57, 61, 64, 69]),
    "D": (38, [57, 62, 66, 69]),
}
BAR = 4 * BEAT
# the hook, an eighth note a slot, a bar a row, over Dm Bb F C (and D Bb C D in major)
HOOK = [
    [74, None, 74, 77, None, 76, 74, None],
    [70, None, 70, 74, None, 72, 70, None],
    [72, None, 72, 77, None, 76, 72, None],
    [76, None, 74, 72, None, 67, 72, None],
]
HOOK_MAJOR = [
    [74, None, 74, 78, None, 76, 74, None],
    [70, None, 70, 74, None, 72, 70, None],
    [72, None, 72, 76, None, 79, 76, None],
    [78, None, 76, 74, None, None, None, None],
]


LOUD = 3.5  # dB: how far the hype's grooves sit above the levels written below


def groove(mix, a, b, prog, gain=0.0, clap_=True, chords=True, arp=True, bass=True, kick_=True):
    """The drop, from a to b: four on the floor, claps on 2 and 4, sixteenth hats, a
    rolling bass, supersaw chords ducking under the kick, a sixteenth arpeggio; one
    chord of `prog` a bar."""
    gain += LOUD
    for j in range(math.ceil((b - a) / BAR - 1e-9)):
        root, notes = CHORDS[prog[j % len(prog)]]
        ba, bb = a + j * BAR, min(b, a + (j + 1) * BAR)
        if chords:
            sig = pad(notes, bb - ba + 0.2, 0.02, 0.2, 9.0, 0.012)
            sig *= pump(len(sig), ba, a)[:, None]
            mix.add(ba, sig, -20 + gain, verb=0.3)
        for k, at in enumerate(grid(ba, bb, BEAT, ba)):
            if kick_:
                mix.add(at, kick(), -11 + gain, verb=0.03)
            if clap_ and k % 2:
                mix.add(at, clap(), -19 + gain, pan=0.05, verb=0.25)
            for h in range(4):
                s = at + h * BEAT / 4
                if h == 2:
                    mix.add(s, hat(True), -30 + gain, pan=0.25, verb=0.1)
                else:
                    mix.add(s, hat(), -33 + gain + (h == 0) * 2, pan=-0.2, verb=0.05)
                if bass and h:  # rolling: three sixteenths after every kick
                    m = root + 12 * (h == 3)
                    mix.add(s, saw(m, 0.11, 3.0, 9.0), -17 + gain, verb=0.02)
                if arp:
                    m = notes[(k * 4 + h) % len(notes)] + 12
                    mix.add(s, pluck(m, 0.35, 2.5), -30 + gain, pan=0.45 * (-1) ** h, verb=0.3)


def hook(mix, a, b, rows, gain=0.0, sound="lead"):
    """The lead line from a (a bar a row, cycling) until b."""
    gain += LOUD
    for j in range(math.ceil((b - a) / BAR - 1e-9)):
        row = rows[j % len(rows)]
        for i, m in enumerate(row):
            at = a + j * BAR + i * BEAT / 2
            if m is None or at >= b:
                continue
            n = 1  # hold through the rests after it
            while i + n < len(row) and row[i + n] is None and n < 4:
                n += 1
            dur = n * BEAT / 2
            if sound == "lead":
                y = layer(
                    saw(m, dur + 0.05, 7.0, 1.2, 0.009, 0.006, 0.06), 0.3 * pluck(m + 12, dur, 2.0)
                )
                mix.add(at, y, -21 + gain, pan=0.1 * (-1) ** i, verb=0.35)
            else:
                mix.add(at, pluck(m, 1.2, 1.6), -22 + gain, pan=0.3 * (-1) ** i, verb=0.6)


def roll(mix, a, b, g0=-32, g1=-15):
    """A snare roll that speeds up (eighths, sixteenths, thirty-seconds) and swells."""
    at = a
    while at < b - 1e-6:
        u = (at - a) / (b - a)
        mix.add(at, snare(), g0 + (g1 - g0) * u, pan=rng.uniform(-0.1, 0.1), verb=0.2)
        at += BEAT / 2 if u < 0.5 else BEAT / 4 if u < 0.8 else BEAT / 8


def riser(mix, a, b, gain=-19):
    mix.add(a, swept(b - a, 250, 9000, shape=lambda n: np.linspace(0, 1, n) ** 2.5), gain)


def hit(mix, at, notes, gain=-4):
    """A drop: the impact, a braam and a crash."""
    impact(mix, at, gain)
    mix.add(at, braam(notes, 3.0), gain - 5, verb=0.5)
    mix.add(at, crash(), gain - 14, verb=0.3)


def battle(mix, a, b, prog, gain=0.0, double=False):
    """The game: half-time drums (kick, snare on three), a sixteenth bass ostinato,
    toms at the end of each bar, dark chords. double: the time-lapse, twice as busy."""
    gain += LOUD
    for j in range(math.ceil((b - a) / BAR - 1e-9)):
        root, notes = CHORDS[prog[j % len(prog)]]
        ba, bb = a + j * BAR, min(b, a + (j + 1) * BAR)
        mix.add(ba, pad(notes, bb - ba + 0.4, 0.05, 0.4, 3.5, 0.009), -22 + gain, verb=0.4)
        for k, s in enumerate(grid(ba, bb, BEAT / 4, ba)):
            beat, sub = divmod(k, 4)
            if (sub == 0 and beat in (0, 1) and double) or (k in (0, 6) and not double):
                mix.add(s, kick(), -11 + gain, verb=0.03)
            if (k in (4, 12) and double) or (k == 8 and not double):
                mix.add(s, snare(0.3), -15 + gain, verb=0.3)
                mix.add(s, clap(), -21 + gain, verb=0.3)
            if k in (13, 14, 15) and j % 2:
                mix.add(s, taiko(), -17 + gain - (15 - k), pan=0.3 * (k - 14), verb=0.3)
            m = root + 12 * (k % 8 in (2, 5)) + 7 * (k % 8 == 7)
            mix.add(s, saw(m, 0.1, 3.5, 12.0), -18 + gain, verb=0.02)
            mix.add(s, hat(), -33 + gain + 2 * (sub == 0), pan=-0.2, verb=0.05)


def hype(mix, film):
    """Up-beat and dramatic: see the module docstring."""
    S = film
    # The source: dramatic. Braams on Dm, Bb and A, taiko, a string ostinato; the caret's
    # breath (a quarter-second of silence) before the build hits.
    chord(mix, 0.0, S["build"] - 0.2, [38, 45], -20, attack=2.0, release=0.6, bright=2.0)
    for at, notes, gain in (
        (0.0, [26, 38, 45], -8),
        (4.0, [22, 34, 41], -9),
        (6.0, [21, 33, 45], -10),
    ):
        mix.add(at, braam(notes, 2.4 if at else 4.0), gain, verb=0.5)
        mix.add(at, taiko(), gain - 1, verb=0.4)
    for bar in (2.0, 4.0):
        for i in (3, 6) if bar == 4.0 else (0, 3, 6):
            mix.add(bar + i * BEAT / 2, taiko(), -14, pan=0.2 * (i - 3) / 3, verb=0.4)
    for at in grid(2.0, S["build"] - 0.25, BEAT / 4):
        root = 50 if at < 4.0 else 46 if at < 6.0 else 45
        step = round((at - 2.0) / (BEAT / 4))
        m = root + (0, 0, 12, 0, 7, 0, 12, 3)[step % 8]
        u = (at - 2.0) / (S["build"] - 2.25)
        mix.add(at, saw(m, 0.1, 2.5 + 4 * u, 14.0), -30 + 9 * u, pan=0.3 * (-1) ** step, verb=0.3)
    roll(mix, 6.0, S["build"] - 0.25)
    riser(mix, 5.5, S["build"] - 0.2, -18)

    # The build: the hit, then a climb to the reveal: kick and bass, the printer's
    # sixteenths rising with the build plane, the roll and the riser, a breath.
    b0, rv = S["build"], S["reveal"]
    hit(mix, b0, [26, 38, 45], -5)
    groove(mix, b0, rv - 2.0, ["Dm", "Bb", "F", "C"], gain=-4, clap_=False, arp=False)
    for k, at in enumerate(grid(b0, rv - 0.25, BEAT / 4, b0)):
        u = (at - b0) / (rv - b0)
        _, notes = CHORDS[["Dm", "Bb", "F", "C"][int((at - b0) // BAR) % 4]]
        m = notes[k % 4] + 12 * (u > 0.5)
        mix.add(at, saw(m, 0.09, 2 + 8 * u, 16.0), -30 + 9 * u, pan=0.35 * (-1) ** k, verb=0.25)
    roll(mix, rv - 2.0, rv - 0.25, -30, -12)
    riser(mix, rv - 3.0, rv - 0.1, -16)

    # The reveal: the drop. Then the groove through the product shots with the hook,
    # a crash on every cut.
    hit(mix, rv, [26, 38, 45, 50], -2)
    prog = ["Dm", "Bb", "F", "C"]
    groove(mix, rv, S["explode"], prog)
    hook(mix, rv + 3 * BAR, S["explode"] - BEAT, HOOK)  # from the crown's first full bar
    for name in ("crown", "pod", "drive", "links"):
        mix.add(S[name], crash(), -20, verb=0.3)
    t0 = film.title("title")[0]  # the wordmark: a sparkle as it rises
    for i, m in enumerate((81, 86, 89, 93)):
        mix.add(t0 + 0.15 + i * 0.09, pluck(m, 1.6, 2.0), -24, pan=-0.4 + i * 0.27, verb=0.7)

    # The exploded view: a breakdown (pads and the hook on a mallet), a roll, a second drop.
    ex = S["explode"]
    for j, name in enumerate(["Bb", "F"]):
        chord(mix, ex + j * BAR, ex + (j + 1) * BAR, CHORDS[name][1], -18, 0.3, 0.8, 4.0)
        mix.add(ex + j * BAR, pad([CHORDS[name][0]], BAR + 0.3, 0.05, 0.4, 1.2), -16, verb=0.1)
    mix.add(ex, crash(3.0), -16, verb=0.4)
    hook(mix, ex, ex + 2 * BAR, HOOK[1:3], gain=-3, sound="mallet")
    for at in grid(ex, ex + 2 * BAR, BEAT / 2, ex):
        mix.add(at, hat(), -34, pan=0.3, verb=0.2)
    roll(mix, ex + 2 * BAR, ex + 3 * BAR - 0.2, -30, -13)
    riser(mix, ex + 2 * BAR - 0.5, ex + 3 * BAR - 0.1, -17)
    d2 = ex + 3 * BAR
    hit(mix, d2, [26, 38, 45], -4)
    groove(mix, d2, S["drawings"], prog)
    hook(mix, d2, S["drawings"], HOOK, gain=1)
    t0 = film.title("balloons")[0]
    for i, _ in enumerate(film.s.get("balloons", [])):
        m = (86, 89, 91, 93)[i % 4]
        mix.add(t0 + 0.12 * i + 0.4, pluck(m, 0.9, 3.0), -30, pan=rng.uniform(-0.6, 0.6), verb=0.5)

    # The drawings: the groove pared back so the pen reads; a chord a sheet.
    dr = S["drawings"]
    sheets = ["Dm", "Bb", "F", "C", "Gm", "A"]
    groove(mix, dr, S["assemble"], [c for c in sheets for _ in (0, 1)], gain=-2, arp=False)
    for i in range(len(sheets)):
        mix.add(dr + i * 2 * BAR, crash(1.4), -26, verb=0.3)

    # Assemble: a roll and a riser to the snap; the eye: suspense, a heartbeat.
    asm = S["assemble"]
    snap = asm + 2.7
    roll(mix, asm, snap - 0.15, -32, -14)
    riser(mix, asm, snap - 0.05, -17)
    chord(mix, asm, snap, [45, 52, 57, 61], -21, attack=1.5, release=0.3, bright=3.0)
    hit(mix, snap, [26, 38, 45], -5)
    eye, gw = S["eye"], S["game_wide"]
    chord(mix, snap, gw, [38, 45, 50, 53], -19, attack=0.8, release=0.5, bright=2.0)
    for at in grid(eye, gw - 1.0, BEAT, eye):
        mix.add(at, kick(), -16, verb=0.05)
        mix.add(at + 0.18, kick(), -21, verb=0.05)
    riser(mix, gw - 1.5, gw - 0.05, -17)

    # The game: the battle groove, stabs on captures and checks.
    hit(mix, gw, [26, 38, 45], -5)
    battle(mix, gw, S["timelapse"], ["Dm", "Bb", "Gm", "A"])
    battle(mix, S["timelapse"], S["take_rook"], ["Dm", "Bb", "Gm", "A"], double=True)
    battle(mix, S["take_rook"], S["detect"], ["Gm", "Bb", "A", "A"], gain=1)
    for t0, _, _ in titles(film, "capture"):
        mix.add(t0, braam([26, 38, 45], 1.6), -10, verb=0.5)
        mix.add(t0, taiko(), -9, verb=0.4)
        mix.add(t0, crash(), -18, verb=0.3)
        mix.add(t0 + 0.05, pluck(86, 1.0, 3.0), -24, verb=0.5)
    for t0, _, _ in titles(film, "mark"):  # CHECK
        mix.add(t0, braam([33, 45, 52], 1.6), -9, verb=0.5)
        mix.add(t0, crash(), -17, verb=0.3)
        mix.add(t0, pluck(88, 1.5, 3.0), -22, verb=0.6)
    # the human thinks: only the ostinato and a tremolo; then the queen, then the eye
    de, gq = S["detect"], S["game_queen"]
    for k, at in enumerate(grid(de, gq, BEAT / 4, de)):
        mix.add(at, saw(38 + 12 * (k % 8 in (2, 5)), 0.1, 3.0, 12.0), -22, verb=0.02)
        mix.add(at, saw(81 + (k % 2), 0.12, 4.0, 6.0), -36, pan=0.4 * (-1) ** k, verb=0.5)
    riser(mix, gq - 1.5, gq - 0.05, -18)
    hit(mix, gq, [22, 34, 41], -6)
    battle(mix, gq, S["game_eye"], ["Bb", "Gm", "A", "A"], gain=1)
    ge, gr = S["game_eye"], S["game_rook"]
    chord(mix, ge, gr, [34, 46, 50, 53], -21, attack=1.0, release=0.6, bright=2.0)
    for at in grid(ge + 0.5, gr - 1.5, 1.0, ge):
        mix.add(at, kick(), -15, verb=0.05)
        mix.add(at + 0.22, kick(), -20, verb=0.05)
    riser(mix, gr - 1.5, gr - 0.05, -17)
    hit(mix, gr, [21, 33, 45], -5)
    battle(mix, gr, S["game_mate"] - 1.0, ["A"], gain=2, double=True)
    roll(mix, S["game_mate"] - 1.5, S["game_mate"] - 0.05, -28, -12)

    # The slow motion: a drone that sinks, a slow heart, a breath of silence, CHECKMATE.
    gm = S["game_mate"]
    mate_at = film.title("mate")[0]
    sink = mate_at - gm
    t = times(sink)
    f = hz(33) * 2 ** (-(t / sink) * 5 / 12)
    drone = sine(f, sink, 0.0, 0.5) + 0.4 * sine(2 * f, sink, 0.0, 0.5)
    mix.add(gm, drone * envelope(len(t), 0.3, 0.3, 1.0), -12, verb=0.4)
    mix.add(gm, crash(3.0), -16, verb=0.5)
    for at in (0.3, 1.5, 2.6):
        mix.add(gm + at, boom(0.9, 70, 32, 18, 5), -9, verb=0.1)
    riser(mix, mate_at - 1.5, mate_at - 0.25, -15)

    # CHECKMATE: D major at last, the hook over D Bb C D, and the end's final hit.
    hit(mix, mate_at, [26, 38, 45, 50, 54], -1)
    end = S["end"]
    groove(mix, mate_at, end, ["D", "Bb", "C", "D"], gain=1)
    hook(mix, mate_at, end, HOOK_MAJOR, gain=2)
    for i, m in enumerate((74, 78, 81, 86)):
        mix.add(mate_at + 0.9 + i * 0.12, pluck(m, 2.5, 2.0), -24, pan=-0.3 + i * 0.2, verb=0.8)
    hit(mix, end, [26, 38, 45, 50, 54], -3)
    chord(mix, end, film.length + 1, [38, 50, 57, 62, 66, 69], -14, 0.1, 2.5, 6.0)
    chord(mix, end, film.length + 1, [26, 38], -16, 0.05, 2.5, 1.5)
    for i, at in enumerate([0.5, 0.95, 1.5, 2.2, 3.1]):  # the arpeggio winds down
        m = (74, 78, 81, 86, 90)[i]
        mix.add(end + at, pluck(m, 2.5, 1.8), -24 - i, pan=-0.4 + i * 0.2, verb=0.8)
    sub_at = film.title("end")[0] + 1.0  # "Your move."
    mix.add(sub_at, pluck(69, 3.0, 0.9), -20, pan=-0.15, verb=0.7)
    mix.add(sub_at + 0.45, pluck(74, 4.0, 0.9), -19, pan=0.15, verb=0.8)

    def stamp(mix, t0):  # a rubber stamp, on the backbeat, as the drawing completes
        at = t0 + 2.5
        mix.add(at, norm(layer(boom(0.3, 190, 70, 30, 14), noise(0.08, 300, 3000, 45) * 0.7)), -17)
        mix.add(at, noise(0.12, 2000, 8000, 40), -30, verb=0.2)

    effects(mix, film, stamp)


# --- phase -------------------------------------------------------------------------------

PULSE = BEAT / 2  # an eighth note
# the figure, twelve pulses on the A major pentatonic (None = a rest), and its clapping
FIGURE = [69, None, 76, 71, None, 73, 69, None, 78, None, 76, 71]
CLAPS = [1, 1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 0]
# a chord a shot: (bass, voicing)
HARMONY = {
    "A": (45, [57, 64, 69, 71, 73]),
    "F#m": (42, [54, 61, 64, 69, 71]),
    "D": (38, [50, 57, 61, 64, 66]),
    "E": (40, [52, 59, 64, 66, 69]),
    "Bm": (47, [54, 61, 62, 66, 69]),
    "C#m": (49, [56, 61, 64, 68, 71]),
    "C#7": (49, [56, 59, 65, 68, 71]),
}


def player(mix, a, b, shift, gain, pan, octave=0, inst=marimba, fade=(0.0, 0.0)):
    """One player: the figure on the film's pulse grid, `shift` pulses ahead.
    fade: dB added at a and at b (a crescendo or a diminuendo across the span)."""
    for at in grid(a, b, PULSE):
        k = round(at / PULSE)
        m = FIGURE[(k + shift) % 12]
        if m is None:
            continue
        u = (at - a) / max(1e-6, b - a)
        g = gain + fade[0] + (fade[1] - fade[0]) * u
        mix.add(at, inst(m + 12 * octave), g, pan=pan, verb=0.35)


def breath(mix, a, b, name, gain=-23, pulses=True):
    """One breath of a chord: a held pad that swells and fades, the bass under it, and
    (pulses) the chord repeated on every pulse, rising and falling with the breath."""
    bass, notes = HARMONY[name]
    dur = b - a
    chord(mix, a, b, notes, gain + 2, attack=dur * 0.4, release=dur * 0.45, bright=2.2, verb=0.6)
    mix.add(a, marimba(bass - 12, 2.0), gain + 4, verb=0.3)
    mix.add(a, pad([bass - 12, bass - 5], dur + 0.5, dur * 0.3, dur * 0.5, 1.3), gain + 1, verb=0.2)
    if not pulses:
        return
    for at in grid(a, b, PULSE):
        u = (at - a) / dur
        swell = math.sin(math.pi * u) ** 1.5
        if swell < 0.05:
            continue
        for i, m in enumerate(notes[1:]):
            mix.add(
                at,
                pluck(m + 12, 0.45, 1.3),
                gain - 9 + 20 * math.log10(swell),
                pan=(-0.5, -0.15, 0.15, 0.5)[i],
                verb=0.4,
            )


def game_pulses(film, step=PULSE, until=None):
    """Film times where the game clock crosses a multiple of `step` (game seconds),
    with the clock's speed there (game s per film s), as the chess clock in sound.arm."""
    tr, fps = film.s["tracks"], film.fps
    game, shot = np.asarray(tr["game"]), np.asarray(tr["shot"])
    out = []
    for i in range(1, len(game)):
        a, b = game[i - 1], game[i]
        if a < 0 or b <= a or shot[i] != shot[i - 1]:
            continue
        for n in range(int(np.floor(a / step)) + 1, int(np.floor(b / step)) + 1):
            at = (i - 1 + (n * step - a) / (b - a)) / fps
            if until is None or at < until:
                out.append((at, n, (b - a) * fps))
    return out


def phase(mix, film):
    """Minimal phase music: see the module docstring."""
    S = film
    # The source: one marimba, alone with the keys, and a low A.
    chord(mix, 0.0, S["build"] + 0.5, [45, 52], -22, attack=3.0, release=1.0, bright=1.6)
    player(mix, 0.75, S["build"], 0, -28, -0.35, fade=(-8, 0))
    mix.add(
        S["build"] - 1.2,
        swept(1.2, 200, 3500, shape=lambda n: np.linspace(0, 1, n) ** 2),
        -29,
    )
    # The build: the second marimba starts in unison and drifts: a little fast, so it
    # gains one pulse in the eight seconds the machine takes to print.
    b0, rv = S["build"], S["reveal"]
    player(mix, b0, rv, 0, -28, -0.35)
    n = round((rv - b0) / PULSE)
    step = (rv - b0) / (n + 1)
    k0 = round(b0 / PULSE)
    for j in range(n + 1):
        m = FIGURE[(k0 + j) % 12]
        if m is not None:
            mix.add(b0 + j * step, marimba(m), -28, pan=0.35, verb=0.35)
    breath(mix, b0, rv, "A", gain=-27, pulses=False)
    for i, at in enumerate(grid(b0 + 4.0, rv, PULSE)):  # the pulse gathers to the reveal
        u = (at - b0 - 4.0) / (rv - b0 - 4.0)
        for j, m in enumerate((64, 69, 71, 73)):
            mix.add(at, pluck(m + 12, 0.4, 1.3), -40 + 12 * u, pan=(-0.5, -0.15, 0.15, 0.5)[j])

    # The reveal and the product shots: a chord a shot, one breath each; the second
    # marimba one pulse further ahead on every cut; a high voice joins on the drive.
    mix.add(rv, gong(6.0, 55.0), -12, verb=0.6)
    mix.add(rv, marimba(33, 3.0), -14, verb=0.4)
    t0 = film.title("title")[0]  # the wordmark: the vibes climb as it rises
    for i, m in enumerate((69, 73, 76, 81, 85)):
        mix.add(t0 + 0.15 + i * 0.12, vibe(m, 3.0), -24, pan=-0.4 + i * 0.2, verb=0.7)
    shots = [
        ("reveal", "crown", "A", 1),
        ("crown", "pod", "F#m", 2),
        ("pod", "drive", "D", 3),
        ("drive", "links", "E", 4),
        ("links", "explode", "Bm", 5),
    ]
    for a_name, b_name, name, shift in shots:
        a, b = S[a_name], S[b_name]
        breath(mix, a, b, name, gain=-23)
        player(mix, a, b, 0, -27, -0.4)
        player(mix, a, b, shift, -27, 0.4)
        if shift >= 4:
            player(mix, a, b, shift + 6, -32, 0.0, octave=1, inst=vibe)
    # The exploded view: two breaths, everyone, and the second marimba at the far side
    # of the figure: six pulses ahead, the most out of phase it gets.
    ex, dr = S["explode"], S["drawings"]
    mid = ex + 6.5
    breath(mix, ex, mid, "C#m", gain=-22)
    breath(mix, mid, dr, "D", gain=-22)
    player(mix, ex, dr, 0, -26, -0.4)
    player(mix, ex, dr, 6, -26, 0.4)
    player(mix, ex, dr, 9, -32, 0.0, octave=1, inst=vibe)
    for at in grid(ex, dr, BEAT):
        mix.add(at, marimba(HARMONY["C#m" if at < mid else "D"][0] - 12, 0.8), -22, verb=0.2)
    t0 = film.title("balloons")[0]
    for i, _ in enumerate(film.s.get("balloons", [])):
        m = (81, 83, 85, 88, 90)[i % 5]
        mix.add(t0 + 0.12 * i + 0.4, vibe(m, 1.6), -31, pan=rng.uniform(-0.6, 0.6), verb=0.6)

    # The drawings: one marimba, quiet, and a soft chord a sheet.
    for i, name in enumerate(["A", "F#m", "D", "Bm", "E", "A"]):
        a = dr + i * 4.0
        bass, notes = HARMONY[name]
        for j, m in enumerate(notes[1:]):
            mix.add(a + 0.3 + j * 0.07, vibe(m + 12, 3.5), -31, pan=-0.3 + j * 0.2, verb=0.7)
        mix.add(a, marimba(bass - 12, 2.0), -24, verb=0.3)
    chord(mix, dr, S["assemble"], [45, 52], -27, attack=2.0, release=1.5, bright=1.6)
    player(mix, dr, S["assemble"], 0, -30, -0.2)

    # Assemble: the second marimba comes back in unison, and the snap lands on it.
    asm, eye, gw = S["assemble"], S["eye"], S["game_wide"]
    snap = asm + 2.7
    player(mix, asm, eye, 0, -27, -0.4, fade=(-6, 0))
    player(mix, asm, eye, 0, -27, 0.4, fade=(-6, 0))
    breath(mix, asm, eye + 0.5, "A", gain=-23, pulses=False)
    for m in (33, 45, 57):
        mix.add(snap, marimba(m, 2.5), -15, verb=0.4)
    mix.add(snap, gong(4.0, 110.0), -20, verb=0.6)
    # The eye: the pulse stops; a held chord and a few bars of the vibes.
    chord(mix, eye, gw + 0.5, [40, 47, 52, 59, 66], -23, attack=0.6, release=1.0, bright=2.0)
    for i, m in enumerate((76, 81, 83)):
        mix.add(eye + 0.4 + i * 0.9, vibe(m, 2.5), -26, pan=0.3 * (i - 1), verb=0.7)

    # The game: the figure clapped, on game time. White claps on the left; Black on the
    # right, one pulse further ahead with every move. A low marimba keeps the figure.
    mate_at = film.title("mate")[0]
    moves, seen = [], set()
    for e in sorted(film.s["events"], key=lambda e: e["frame"] if e["frame"] is not None else 1e9):
        if e["frame"] is not None and e["move"] not in seen:
            seen.add(e["move"])
            moves.append(e["frame"] / film.fps)
    for at, n, speed in game_pulses(film, until=mate_at - 0.3):
        quiet = 6 * math.log2(max(1.0, speed))  # the time-lapse races: softer as it does
        shift = sum(1 for m in moves if m <= at)
        if CLAPS[n % 12]:
            mix.add(at, clap(0.2, 700, 4500), -24 - quiet, pan=-0.55, verb=0.25)
        if CLAPS[(n + shift) % 12]:
            mix.add(at, clap(0.2, 800, 5200), -24 - quiet, pan=0.55, verb=0.25)
        m = FIGURE[n % 12]
        if m is not None and speed < 2:
            mix.add(at, marimba(m - 12, 0.7), -30, pan=-0.2, verb=0.3)
        m = FIGURE[(n + shift) % 12]
        if m is not None and speed < 2:
            mix.add(at, marimba(m - 12, 0.7), -30, pan=0.2, verb=0.3)
    game = [
        ("game_wide", "take_knight", "F#m"),
        ("take_knight", "timelapse", "Bm"),
        ("timelapse", "take_rook", "D"),
        ("take_rook", "check", "E"),
        ("check", "detect", "C#7"),
        ("detect", "game_queen", "F#m"),
        ("game_queen", "game_eye", "D"),
        ("game_eye", "game_rook", "Bm"),
        ("game_rook", "game_mate", "C#7"),
    ]
    for a_name, b_name, name in game:
        breath(mix, S[a_name], S[b_name], name, gain=-26, pulses=False)
    for t0, _, _ in titles(film, "capture"):
        mix.add(t0 + 0.05, marimba(88, 1.2), -24, verb=0.5)
        mix.add(t0 + 0.17, marimba(93, 1.2), -26, verb=0.5)
    for t0, _, _ in titles(film, "mark"):  # CHECK
        mix.add(t0, vibe(85, 2.5), -22, verb=0.6)
        mix.add(t0, marimba(37, 1.5), -20, verb=0.3)
    # The slow motion: only a held breath and the slowing claps; then the mate puts both
    # players back in phase: the figure in unison, everyone, A major.
    gm = S["game_mate"]
    chord(mix, gm, mate_at + 0.3, [40, 52, 59, 64, 68], -21, attack=1.5, release=0.4, bright=2.0)
    mix.add(mate_at - 1.3, swept(1.15, 600, 9000, shape=lambda n: np.linspace(0, 1, n) ** 4), -21)
    mix.add(mate_at, gong(6.0, 55.0), -9, verb=0.6)
    for m in (33, 45, 57, 61, 64, 69):
        mix.add(mate_at, marimba(m, 3.0), -15, verb=0.5)
    mix.add(mate_at, clap(0.4), -14, verb=0.5)
    end = S["end"]
    breath(mix, mate_at, end, "A", gain=-20)
    player(mix, mate_at + PULSE, end, 0, -25, -0.4)
    player(mix, mate_at + PULSE, end, 0, -25, 0.4)
    player(mix, mate_at + PULSE, end, 0, -31, 0.0, octave=1, inst=vibe)
    for at in grid(mate_at + PULSE, end, PULSE):
        if CLAPS[round(at / PULSE) % 12]:
            mix.add(at, clap(0.2, 750, 5000), -27, pan=0.0, verb=0.3)
    for i, m in enumerate((81, 85, 88, 93)):
        mix.add(mate_at + 0.9 + i * 0.12, vibe(m, 3.0), -25, pan=-0.3 + i * 0.2, verb=0.8)
    # The end: Dmaj9 then A; one marimba plays the figure to a stop.
    chord(mix, end, end + 3.0, [38, 50, 57, 61, 64, 66], -18, attack=0.6, release=1.4, bright=2.5)
    chord(mix, end + 2.6, film.length + 1, [45, 57, 64, 69, 71, 73], -18, 1.2, 2.5, 2.2)
    player(mix, end, end + 4.5, 0, -27, -0.2, fade=(0, -10))
    sub_at = film.title("end")[0] + 1.0  # "Your move."
    mix.add(sub_at, marimba(69, 2.5), -21, pan=-0.15, verb=0.7)
    mix.add(sub_at + 0.45, vibe(76, 4.0), -21, pan=0.15, verb=0.8)

    def stamp(mix, t0):  # a quiet wooden tap as the drawing completes
        mix.add(t0 + 2.6, marimba(57, 0.5) * np.exp(-times(0.5) * 6), -38, verb=0.3)

    effects(mix, film, stamp)


SCORES = {"anatomy": {"hype": hype, "phase": phase}}
