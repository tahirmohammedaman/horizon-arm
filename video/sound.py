"""The film's soundtrack, synthesised from its own timeline (numpy only).

    uv run video/sound.py            # -> video/build/sound/horizon-arm-score.wav
    uv run video/sound.py --score hype   # an alternative score (sound_alts.py)

(HORIZON_FILM picks another film, see film.py; its score is in sound_films.py.)
Everything is placed from the film's scene.json, so it stays in sync when the
storyboard changes. The launch film's:
  score     a pad-and-pulse score in D minor that follows the cuts (120 bpm, so the
            product shots land on the beat), resolving to D major on the mate
  the arm   stepper whine from the real joint and lift speeds, magnet clicks when
            the magnet switches (so the slow motion slows the motors down too)
  the game  a chess clock ticking on game time (it slows with the speed ramp, and
            stops for the mate), the camera shutter when the robot sees the human's
            move, engine chatter, and the CHECKMATE hit
  graphics  light-leak whooshes, decode blips on the tags, pings on pins and rings

make.py uses this track when video/music/ has no track of its own.
"""

import argparse
import json
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import film as films

FILM = films.current()
SR = 48000
BEAT = 0.5  # s (120 bpm)
rng = np.random.default_rng(1858)


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def db(x):
    return 10 ** (x / 20)


def times(dur):
    return np.arange(int(dur * SR)) / SR


def envelope(n, attack, release, curve=2.0):
    """Rise over `attack` s, fall over the last `release` s (smooth both ends)."""
    t = np.arange(n) / SR
    up = np.clip(t / max(attack, 1e-4), 0, 1)
    down = np.clip((n / SR - t) / max(release, 1e-4), 0, 1)
    return (up * up * (3 - 2 * up)) * down**curve


# --- Instruments ---------------------------------------------------------------------


def pad(notes, dur, attack=1.5, release=2.0, bright=4.0, detune=0.006):
    """Detuned saw voices, softly filtered (additive), wide stereo."""
    t = times(dur)
    out = np.zeros((len(t), 2))
    for i, m in enumerate(notes):
        f0 = hz(m)
        for v, side in enumerate((-1, 0, 1)):
            f = f0 * (1 + detune * side)
            voice = np.zeros(len(t))
            for k in range(1, min(28, int(7000 / f)) + 1):
                voice += (
                    np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6.3)) * np.exp(-k / bright) / k
                )
            pan = 0.5 + 0.35 * side * (1 if (i + v) % 2 else -1)
            out[:, 0] += voice * (1 - pan)
            out[:, 1] += voice * pan
    out /= max(1e-9, np.abs(out).max())
    return out * envelope(len(t), attack, release)[:, None]


def pluck(m, dur=2.2, bright=1.0, inharm=0.0004):
    """A soft mallet: harmonics that die away faster the higher they are."""
    t = times(dur)
    f = hz(m)
    y = np.zeros(len(t))
    for k in range(1, 12):
        fk = f * k * np.sqrt(1 + inharm * k * k)
        if fk > 12000:
            break
        y += np.sin(2 * np.pi * fk * t) * np.exp(-t * (1.8 + k * 1.6 / bright)) / k**1.3
    return y * np.clip(t / 0.004, 0, 1) / max(1e-9, np.abs(y).max())


def sine(f, dur, decay=8.0, attack=0.002):
    t = times(dur)
    f = np.broadcast_to(np.asarray(f, float), t.shape) if np.ndim(f) else np.full(len(t), f)
    phase = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(phase) * np.exp(-t * decay) * np.clip(t / attack, 0, 1)


def boom(dur=3.0, f_hi=90, f_lo=32, drop=7.0, decay=1.6):
    """A sub hit that falls in pitch."""
    t = times(dur)
    f = f_lo + (f_hi - f_lo) * np.exp(-t * drop)
    return sine(f, dur, decay, 0.003)


def band(x, lo, hi, soft=0.25):
    """Band-pass by FFT, with soft edges (octaves)."""
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1.0
    lo_g = 1 / (1 + (lo / f) ** (4 / soft)) if lo > 0 else 1.0
    hi_g = 1 / (1 + (f / hi) ** (4 / soft)) if hi < SR / 2 else 1.0
    return np.fft.irfft(spec * lo_g * hi_g, len(x))


def noise(dur, lo=20, hi=20000, decay=0.0):
    t = times(dur)
    y = band(rng.standard_normal(len(t)), lo, hi)
    return y / max(1e-9, np.abs(y).max()) * np.exp(-t * decay)


def swept(dur, f0, f1, width=0.6, shape=None):
    """Noise through a band-pass that sweeps from f0 to f1 Hz (a whoosh or riser)."""
    n, hop = 2048, 512
    count = int(dur * SR / hop) + 1
    x = rng.standard_normal(count * hop + n)
    win = np.hanning(n)
    idx = np.arange(count)[:, None] * hop + np.arange(n)[None, :]
    spec = np.fft.rfft(x[idx] * win, axis=1)
    freqs = np.fft.rfftfreq(n, 1 / SR) + 1.0
    u = np.linspace(0, 1, count)[:, None]
    fc = f0 * (f1 / f0) ** u
    spec *= np.exp(-((np.log2(freqs[None, :] / fc) / width) ** 2))
    frames = np.fft.irfft(spec, n, axis=1) * win
    y = np.zeros(count * hop + n)
    for i in range(count):
        y[i * hop : i * hop + n] += frames[i]
    y = y[: int(dur * SR)]
    y /= max(1e-9, np.abs(y).max())
    env = envelope(len(y), dur * 0.5, dur * 0.5, 1.0) if shape is None else shape(len(y))
    return y * env


def click(tone=2600, dur=0.06, body=0.0):
    """A small metallic click (inharmonic partials and a noise tick)."""
    t = times(dur)
    y = sum(np.sin(2 * np.pi * tone * r * t) * np.exp(-t * (60 + 30 * r)) for r in (1, 1.47, 2.09))
    y = y / 3 + noise(dur, 2000, 12000, 120) * 0.6
    if body:
        y += sine(140, dur, 40) * body
    return y


def tick(pitch=1.0):
    """A chess clock: a woody knock."""
    y = noise(0.05, 900 * pitch, 3200 * pitch, 140) * 0.7 + sine(820 * pitch, 0.05, 90) * 0.6
    return y


def blip(f, dur=0.035):
    return sine(f, dur, 60, 0.001)


# --- The mix ---------------------------------------------------------------------------


class Mix:
    def __init__(self, seconds):
        self.n = int(seconds * SR)
        self.dry = np.zeros((self.n, 2))
        self.send = np.zeros((self.n, 2))

    def add(self, at, sig, gain_db=0.0, pan=0.0, verb=0.25):
        """Place a mono or stereo signal at `at` seconds; pan -1..1; verb = reverb send."""
        if at >= self.n / SR:
            return
        sig = np.asarray(sig, float)
        if sig.ndim == 1:
            left, right = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
            sig = np.stack([sig * left, sig * right], 1) * np.sqrt(2)
        i = round(at * SR)
        if i < 0:
            sig, i = sig[-i:], 0
        sig = sig[: self.n - i] * db(gain_db)
        self.dry[i : i + len(sig)] += sig
        self.send[i : i + len(sig)] += sig * verb

    def render(self):
        """Dry + a long dark hall, gently limited and normalised to -1 dBFS."""
        length = int(3.2 * SR)
        t = np.arange(length) / SR
        ir = np.zeros((length, 2))
        for ch in range(2):
            low = band(rng.standard_normal(length), 0, 2500) * 10 ** (-3 * t / 3.2)
            high = band(rng.standard_normal(length), 2500, 20000) * 10 ** (-3 * t / 1.2)
            ir[:, ch] = (low + 0.5 * high) * np.clip(t / 0.02, 0, 1)
        ir /= np.sqrt((ir**2).sum(0))
        size = 1 << int(np.ceil(np.log2(self.n + length)))
        wet = np.stack(
            [
                np.fft.irfft(
                    np.fft.rfft(self.send[:, c], size) * np.fft.rfft(ir[:, c], size), size
                )[: self.n]
                for c in range(2)
            ],
            1,
        )
        mix = self.dry + wet * 0.9
        mix /= max(1e-9, np.percentile(np.abs(mix), 99.95))
        mix = np.tanh(mix * 1.1) / np.tanh(1.1)
        return mix / np.abs(mix).max() * db(-1)


# --- The film ----------------------------------------------------------------------------


class Film:
    """Times of things in the film, read from scene.json."""

    def __init__(self, scene):
        self.s = scene
        self.fps = scene["fps"]
        self.length = scene["frames"] / self.fps
        self.shot, t = {}, 0.0
        for shot in scene["shots"]:
            self.shot[shot["name"]] = t
            t += shot["duration"]
        self.titles = []
        for shot in scene["shots"]:
            for g in shot["titles"]:
                self.titles.append(
                    (self.shot[shot["name"]] + g["t0"], self.shot[shot["name"]] + g["t1"], g)
                )
        self.events = {
            e["kind"] + ":" + e["move"]: e["frame"] / self.fps
            for e in scene["events"]
            if e["frame"] is not None  # an event the film never shows
        }

    def title(self, style, n=0):
        return [t for t in self.titles if t[2]["style"] == style][n]

    def __getitem__(self, name):
        return self.shot[name]


def score(mix, film):
    """The music: chords per section, a pulse through the product shots."""
    S = film

    def chord(at, end, notes, gain, attack=1.2, release=1.8, bright=4.0, verb=0.45):
        mix.add(at, pad(notes, end - at + release * 0.6, attack, release, bright), gain, verb=verb)

    # open: a dark drone, a shimmer as the horizon line grows, a riser into the crown
    chord(0.0, S["crown"] + 0.6, [38, 45], -14, attack=3.5, release=1.2, bright=2.0)
    shimmer = sum(sine(hz(m), S["crown"] - 1.0, 0.0, 1.5) for m in (81, 86, 88))
    t = times(S["crown"] - 1.0)
    mix.add(
        1.0,
        shimmer * (0.6 + 0.4 * np.sin(2 * np.pi * 5.5 * t)) * envelope(len(t), 2.0, 1.0),
        -34,
        verb=0.8,
    )
    mix.add(
        S["crown"] - 2.0,
        swept(2.0, 300, 6000, shape=lambda n: np.linspace(0, 1, n) ** 2),
        -28,
        verb=0.3,
    )

    # crown: the theme, plucked over Dm(add9)
    chord(S["crown"], S["reveal"], [50, 53, 57, 64], -19, attack=0.8)
    theme = [62, 69, 64, 65, 69, 72, 69, 64, 62]
    for i, m in enumerate(theme):
        mix.add(
            S["crown"] + 0.4 + i * BEAT,
            pluck(m),
            -23 + (i == 0) * 2,
            pan=0.35 * (-1) ** i,
            verb=0.55,
        )
    # into the reveal: a reverse swell, then the hit on the cut
    mix.add(
        S["reveal"] - 1.4, swept(1.4, 500, 9000, shape=lambda n: np.linspace(0, 1, n) ** 3), -22
    )
    impact(mix, S["reveal"], -6)
    chord(S["reveal"], S["pod"], [34, 46, 53, 57, 62], -13, attack=0.15, release=2.0, bright=5.0)
    t0 = S.title("title")[0]  # the wordmark: a sparkle as it rises
    for i, m in enumerate((81, 86, 88, 93)):
        mix.add(t0 + 0.15 + i * 0.09, pluck(m, 1.6, 2.0), -27, pan=-0.4 + i * 0.27, verb=0.7)

    # the product shots: 120 bpm, a soft kick, offbeat ticks, an arpeggio over the chords
    sections = [
        (S["pod"], S["links"], [50, 53, 57], [62, 65, 69, 74]),
        (S["links"], S["eye"], [46, 50, 53], [58, 62, 65, 70]),
        (S["eye"], S["explode"], [41, 48, 57], [60, 65, 69, 72]),
        (S["explode"], S["explode"] + 5.0, [43, 46, 50], [55, 58, 62, 67]),
        (S["explode"] + 5.0, S["game_wide"], [45, 49, 52], [57, 61, 64, 69]),
    ]
    for a, b, notes, arp in sections:
        chord(a, b, notes, -18, attack=0.4, release=1.0)
        mix.add(a, pad([notes[0] - 12], b - a + 0.6, 0.05, 0.6, 1.5), -17, verb=0.1)
        beats = round((b - a) / BEAT)
        for k in range(beats):
            at = a + k * BEAT
            if at > S["game_wide"] - 2.6:  # drop out for the riser
                break
            mix.add(at, boom(0.5, 120, 45, 30, 9), -9, verb=0.05)
            mix.add(at + BEAT / 2, noise(0.05, 6000, 16000, 90), -31, pan=0.3, verb=0.1)
            for h in range(2):
                m = arp[(k * 2 + h) % len(arp)]
                mix.add(
                    at + h * BEAT / 2, pluck(m, 0.9, 1.5), -28, pan=0.5 * (-1) ** (k + h), verb=0.35
                )
    mix.add(
        S["game_wide"] - 2.6,
        swept(2.6, 200, 8000, shape=lambda n: np.linspace(0, 1, n) ** 2.5),
        -20,
    )

    # the game: low and sparse; the Opera theme on a mallet, slower
    chord(S["game_wide"], S["game_eye"], [38, 45, 50], -21, attack=0.6, release=1.5, bright=2.5)
    for i, m in enumerate((62, 65, 69, 67, 65, 64, 62)):
        mix.add(
            S["game_wide"] + 0.5 + i * 2 * BEAT,
            pluck(m, 2.8, 0.8),
            -24,
            pan=0.2 * (-1) ** i,
            verb=0.6,
        )
    chord(S["game_eye"], S["game_rook"], [34, 46, 50, 53], -23, attack=1.0, release=1.2, bright=2.0)
    chord(
        S["game_rook"],
        S["game_mate"] + 0.8,
        [33, 45, 52, 57, 61],
        -19,
        attack=0.6,
        release=1.0,
        bright=3.5,
    )
    for k in range(int((S["game_mate"] - S["game_rook"]) / 1.0)):  # a heartbeat
        for dt, g in ((0.0, -10), (0.22, -15)):
            mix.add(S["game_rook"] + k * 1.0 + dt, boom(0.6, 90, 40, 25, 8), g, verb=0.05)

    # the slow motion: a drone that sinks, the heart slowing, a swell, a breath of silence
    mate_at = S.title("mate")[0]
    sink = mate_at - S["game_mate"]
    t = times(sink)
    f = hz(33) * 2 ** (-(t / sink) * 5 / 12)
    drone = sine(f, sink, 0.0, 0.5) + 0.4 * sine(2 * f, sink, 0.0, 0.5)
    mix.add(S["game_mate"], drone * envelope(len(t), 0.5, 0.25, 1.0), -14, verb=0.4)
    for at in (0.3, 1.5, 2.9):
        mix.add(S["game_mate"] + at, boom(0.9, 70, 32, 18, 5), -10, verb=0.1)
    mix.add(mate_at - 1.3, swept(1.15, 600, 10000, shape=lambda n: np.linspace(0, 1, n) ** 4), -18)

    # checkmate: the hit, and D major at last
    impact(mix, mate_at, -3)
    chord(
        mate_at,
        S["end"] + 0.5,
        [26, 38, 50, 54, 57, 62, 66],
        -11,
        attack=0.05,
        release=2.5,
        bright=6.0,
        verb=0.6,
    )
    for i, m in enumerate((74, 78, 81, 86)):
        mix.add(mate_at + 0.9 + i * 0.12, pluck(m, 2.5, 2.0), -24, pan=-0.3 + i * 0.2, verb=0.8)

    # the end: Bbmaj9, then D, and "Your move." on two notes
    chord(
        S["end"], S["end"] + 2.6, [34, 46, 53, 57, 60, 62], -15, attack=0.6, release=1.4, bright=3.5
    )
    chord(
        S["end"] + 2.2,
        film.length + 1.0,
        [38, 50, 57, 62, 64],
        -15,
        attack=1.2,
        release=2.5,
        bright=3.0,
    )
    sub_at = S.title("end")[0] + 1.0
    mix.add(sub_at, pluck(69, 3.0, 0.9), -20, pan=-0.15, verb=0.7)
    mix.add(sub_at + 0.45, pluck(74, 4.0, 0.9), -19, pan=0.15, verb=0.8)


def impact(mix, at, gain):
    mix.add(at, boom(4.0, 110, 30, 6, 1.1), gain, verb=0.2)
    mix.add(at, noise(3.0, 200, 9000, 1.6), gain - 9, verb=0.7)
    mix.add(at, click(1800, 0.08, 0.5), gain - 4, verb=0.3)


def graphics(mix, film):
    """Whooshes on light leaks, blips on decoding tags, pings on pins and rings."""
    for t0, t1, g in film.titles:
        style = g["style"]
        if style == "leak":
            mid = (t0 + t1) / 2
            mix.add(
                mid - 0.6, swept(0.6, 400, 7000, shape=lambda n: np.linspace(0, 1, n) ** 2), -16
            )
            mix.add(mid, swept(1.4, 7000, 300, shape=lambda n: np.exp(-np.arange(n) / SR * 3)), -18)
        if style in ("callout", "chapter", "intro", "title", "end"):
            for k in range(7):
                mix.add(
                    t0 + 0.12 + k * 0.08,
                    blip(rng.uniform(1900, 3400)),
                    -33,
                    pan=rng.uniform(-0.5, 0.5),
                )
        if style == "callout" and g.get("pin"):
            mix.add(t0 + 1.05, pluck(93, 1.2, 3.0), -26, pan=0.4, verb=0.6)
        if style == "mark":
            mix.add(t0, pluck(88, 1.5, 3.0), -22, verb=0.6)
            mix.add(t0 + 0.08, pluck(95, 1.5, 3.0), -26, verb=0.6)
        if style == "ticker":
            for line in g["lines"]:
                if line[0] > 0:  # a move arrives on the list
                    mix.add(t0 + line[0], click(3400, 0.04), -24, pan=0.6)
        if style == "vision":
            vision(mix, film, t0, t1)


def vision(mix, film, t0, t1):
    """The robot's camera: a hum, scanner pings, the shutter, detection and the engine."""
    snap = film.events["human:d7b8"]
    t = times(t1 - t0)
    hum = (sine(60, t1 - t0, 0, 0.3) + 0.3 * sine(120, t1 - t0, 0, 0.3)) * envelope(
        len(t), 0.3, 0.3
    )
    mix.add(t0, hum, -30, verb=0.0)
    at = t0
    while at < snap - 0.2:  # the scan beam (one pass every 1.25 s)
        mix.add(
            at, sine(np.linspace(1500, 2300, int(0.12 * SR)), 0.12, 12), -30, pan=-0.3, verb=0.4
        )
        at += 1.25
    mix.add(snap - 0.03, click(4200, 0.05), -12, verb=0.2)  # the shutter: two blades
    mix.add(snap + 0.05, click(3100, 0.07, 0.3), -14, verb=0.2)
    mix.add(snap, noise(0.35, 1000, 14000, 14), -20, verb=0.2)
    for i, f in enumerate((1320, 1760)):  # MOVE DETECTED
        mix.add(snap + 0.15 + i * 0.09, sine(f, 0.12, 25), -20, verb=0.3)
    for k in range(26):  # the engine searching
        mix.add(
            snap + 1.0 + k * 0.05 + rng.uniform(0, 0.02),
            blip(rng.uniform(2200, 5200), 0.02),
            -32,
            pan=rng.uniform(-0.6, 0.6),
            verb=0.2,
        )
    for i, f in enumerate((hz(86), hz(93))):  # best move found
        mix.add(snap + 2.2 + i * 0.1, sine(f, 0.9, 5), -21, verb=0.6)


def arm(mix, film, clock=True, gentle=False):
    """Stepper whine from the joint and lift speeds, magnet clicks, and the chess clock.
    gentle: a quieter, lower, rounder whine (a narrower pitch rise, no edgy overtones,
    nothing above 1.1 kHz), for a film that would rather hum than screech."""
    tr, fps = film.s["tracks"], film.fps
    shot = np.asarray(tr["shot"])
    t1, t2 = np.asarray(tr["link1"])[:, 3], np.asarray(tr["link2"])[:, 3]
    lift = np.asarray(tr["lift"])
    same = np.r_[False, shot[1:] == shot[:-1]]  # no speed across a cut
    joint = np.r_[0, np.abs(np.diff(t1)) + np.abs(np.diff(t2 - t1))] * fps * same
    zed = np.r_[0, np.abs(np.diff(lift))] * fps * same
    joint, zed = np.minimum(joint, 260), np.minimum(zed, 300)
    k = np.hanning(7)
    joint, zed = np.convolve(joint, k / k.sum(), "same"), np.convolve(zed, k / k.sum(), "same")
    frame_t = np.arange(len(joint)) / fps
    loud = np.where(np.asarray(tr["game"]) >= 0, 1.0, 0.45)  # the motors lead only in the game
    st = np.arange(mix.n) / SR
    voices = ((joint, 210, 3.2, -27), (zed, 150, 2.4, -30))
    if gentle:
        voices = ((joint, 170, 1.4, -34), (zed, 120, 1.0, -36))
    for speed, base, per, gain in voices:
        sp = np.interp(st, frame_t, speed)
        f = base + per * sp
        phase = 2 * np.pi * np.cumsum(f) / SR
        amp = np.clip(sp / 40, 0, 1) ** 0.7 * np.interp(st, frame_t, loud)
        if gentle:
            tone = band((np.sin(phase) + 0.1 * np.sin(2 * phase)) * amp, 60, 1100)
        else:
            tone = np.sin(phase) + 0.08 * np.tanh(3 * np.sin(2 * phase)) + 0.18 * np.sin(3 * phase)
            tone = tone * amp
        mix.add(0, tone, gain, verb=0.1)
    magnet = np.asarray(tr["magnet"])
    for i in np.nonzero(np.diff(magnet) * same[1:])[0]:
        on = magnet[i + 1] > magnet[i]
        mix.add(
            (i + 1) / fps,
            click(2200 if on else 3000, 0.08, 0.8 if on else 0.2),
            -15 if on else -19,
            verb=0.2,
        )
    if not clock:
        return
    # the chess clock runs on game time: it slows in the slow motion, stops for the mate
    game = np.asarray(tr["game"])
    mate_at = film.title("mate")[0]
    for i in range(1, len(game)):
        a, b = game[i - 1], game[i]
        if a < 0 or b <= a or not same[i] or i / fps > mate_at - 0.3:
            continue
        for n in range(int(np.floor(a / BEAT)) + 1, int(np.floor(b / BEAT)) + 1):
            frac = (n * BEAT - a) / (b - a)
            at = (i - 1 + frac) / fps
            mix.add(at, tick(1.0 if n % 2 else 0.8), -24 if n % 2 else -26, pan=0.25, verb=0.15)


def write(path, audio):
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def alt_score(name):
    """Where an alternative score (sound_alts.py) of this film is written."""
    return FILM.score.with_name(f"{FILM.score.stem}-{name}.wav")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--score", help="an alternative score of this film (sound_alts.py)")
    a = p.parse_args()
    scene = json.loads((FILM.scene / "scene.json").read_text())
    film = Film(scene)
    mix = Mix(film.length + 0.5)
    out = FILM.score
    if a.score:
        import sound_alts

        alts = sound_alts.SCORES.get(FILM.name, {})
        if a.score not in alts:
            raise SystemExit(f"no score '{a.score}' for {FILM.name}: {', '.join(alts) or 'none'}")
        alts[a.score](mix, film)
        out = alt_score(a.score)
    elif FILM.name == films.LAUNCH:
        score(mix, film)
        graphics(mix, film)
        arm(mix, film)
    else:
        import sound_films

        sound_films.SCORES[FILM.name](mix, film)
    audio = mix.render()[: int(film.length * SR)]
    write(out, audio)
    print(f"soundtrack: {out.relative_to(HERE.parent)} ({film.length:.1f} s, {SR} Hz stereo)")


if __name__ == "__main__":
    main()
