"""Feudal-Japan / shinobi score for Part 3 ("beast" scripts). numpy + scipy only, seeded and deterministic.

    render_cue(cue, dur, seed) -> (n + tail, 2) float32 stereo @ 48 kHz (music.render_score slices, levels and crossfades it)
    plan_cue(cue, dur, seed)   -> {part: [events]}   the written notes (tests check every pitch is in the cue's mode)

Cues (chapter `music` keys; the old cues in music.py are untouched):
  shakuhachi_mist   D in-sen      lonely shakuhachi over wind, a low drone and a breathing sho; sparse low koto
  koto_grief        A miyako-bushi koto arpeggios + a koto melody with oshide bends over soft strings and a cello line
  shamisen_chase    E in-sen      152 bpm tsugaru-style shamisen ostinato, shime-daiko 16ths, nagado taiko, hyoshigi, fue line
  taiko_war         D miyako-bushi massed taiko ensemble (three nagado players), odaiko, low string ostinato, brass and choir
                                  swells, a fue cry on top
  temple_dread      D miyako-bushi temple bell (bonsho), deep drone with a beating minor second, mokugyo, distant chant,
                                  breathy shakuhachi fragments, taiko heartbeat
  festival_triumph  G yo          big taiko, shamisen strumming, atarigane, heroic shinobue melody answered by shakuhachi,
                                  brass/strings and choir
  silence           nothing (crossfades out / in like any other cue)

Instruments are physical-model-ish: Karplus-Strong strings (5-tap Lagrange-tuned loop, pluck position, body-resonance IR,
oshide / suri bends by time warping, shamisen sawari buzz), noise-excited flutes (breath band, pitch-synchronous air,
chiff, meri scoops, delayed yuri vibrato, muraiki bursts), membrane drums (Bessel-ish modes, tension pitch drop, stick
and shell), inharmonic bells with beating doublets, formant chant, PolyBLEP strings/brass/choir, and a convolution
"temple hall" (early reflections from a wooden hall + band-dependent decay).  Every melodic note is drawn from the cue's
pentatonic mode (MODES); bends travel between neighbouring mode tones.
"""
from __future__ import annotations
import math
from functools import lru_cache
import numpy as np
from scipy import signal as sg
from copycat import sfx as D
from copycat.sfx import SR

MODES = {"in": (0, 1, 5, 7, 10), "miyako": (0, 1, 5, 7, 8), "yo": (0, 2, 5, 7, 9)}
PC = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}
# tonic, mode, tempo, hall RT60, level trim (dB, K-weighted, relative to the old cues' bed level)
CUES = {
    "shakuhachi_mist":  {"tonic": "D", "mode": "in",     "bpm": 60,  "rt": 4.8, "trim_db": -1.0},
    "koto_grief":       {"tonic": "A", "mode": "miyako", "bpm": 66,  "rt": 3.4, "trim_db": -0.5},
    "shamisen_chase":   {"tonic": "E", "mode": "in",     "bpm": 152, "rt": 1.9, "trim_db": 0.5},
    "taiko_war":        {"tonic": "D", "mode": "miyako", "bpm": 84,  "rt": 3.0, "trim_db": 1.0},
    "temple_dread":     {"tonic": "D", "mode": "miyako", "bpm": 48,  "rt": 6.0, "trim_db": -1.0},
    "festival_triumph": {"tonic": "G", "mode": "yo",     "bpm": 126, "rt": 2.6, "trim_db": 1.0},
    "silence":          {"tonic": "D", "mode": "in",     "bpm": 60,  "rt": 1.0, "trim_db": 0.0},
}
TAIL_S = 3.5


def hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def scale(cue: str, lo: int, hi: int) -> list[int]:
    c = CUES[cue]
    t, md = PC[c["tonic"]], MODES[c["mode"]]
    return [m for m in range(lo, hi + 1) if (m - t) % 12 in md]


def pitch_classes(cue: str) -> set[int]:
    c = CUES[cue]
    return {(PC[c["tonic"]] + d) % 12 for d in MODES[c["mode"]]}


def _seed(cue: str, seed: int, salt: int = 0) -> np.random.Generator:
    return np.random.default_rng([int(seed) & 0xFFFFFFFF, sum((i + 1) * ord(ch) for i, ch in enumerate(cue)), salt])


# ============================================================================ DSP helpers

def _t(n: int) -> np.ndarray:
    return np.arange(n, dtype=np.float64) / SR


def _env(n: int, a: float, r: float, shape: float = 2.0) -> np.ndarray:
    e = np.ones(n)
    na, nr = min(int(a * SR), n), min(int(r * SR), n)
    if na: e[:na] = np.sin(np.linspace(0, np.pi / 2, na)) ** shape
    if nr: e[n - nr:] *= np.cos(np.linspace(0, np.pi / 2, nr)) ** shape
    return e


def _blep_saw(f, n: int, phase0: float = 0.0) -> np.ndarray:
    """Band-limited (PolyBLEP) sawtooth; f scalar or per-sample array."""
    dt = np.full(n, float(f)) / SR if np.isscalar(f) else np.asarray(f, np.float64) / SR
    ph = (phase0 + np.cumsum(dt)) % 1.0
    y = 2 * ph - 1
    m = ph < dt
    x = ph[m] / dt[m]; y[m] -= 2 * x - x * x - 1
    m = ph > 1 - dt
    x = (ph[m] - 1) / dt[m]; y[m] -= x * x + 2 * x + 1
    return y


def _pan(x: np.ndarray, p: float) -> np.ndarray:
    a = (p + 1) * np.pi / 4
    return np.stack([x * math.cos(a), x * math.sin(a)], axis=1)


def _place(buf: np.ndarray, x: np.ndarray, at: float, gain: float = 1.0):
    s = int(round(at * SR))
    if s >= len(buf) or s + len(x) <= 0:
        return
    if s < 0:
        x = x[-s:]; s = 0
    e = min(len(buf), s + len(x))
    buf[s:e] += x[: e - s] * gain


def _sos(kind: str, f, order: int = 2):
    return sg.butter(order, f, kind, fs=SR, output="sos")


def _filt(x, kind, f, order=2):
    return sg.sosfilt(_sos(kind, f, order), x, axis=0)


def _peak(x, f, g_db, q=0.9):
    return D.biquad(x, "peak", f, g_db, q).astype(np.float64)


# ============================================================================ plucked strings (Karplus-Strong)

def _ks(f: float, n: int, exc: np.ndarray, t60: float, bright: float) -> np.ndarray:
    """Karplus-Strong with a 5-tap loop filter = 3-tap Lagrange fractional delay * [b, 1-2b, b] damping.
    Loop delay N + d + 1 = SR/f exactly; loop gain set so the fundamental decays by 60 dB in t60 s."""
    P = SR / f
    N = int(math.floor(P - 1.5)); d = P - 1.0 - N
    lag = np.array([(d - 1) * (d - 2) / 2, -d * (d - 2), d * (d - 1) / 2])
    h = np.convolve(lag, [bright, 1 - 2 * bright, bright])
    w = 2 * np.pi * f / SR
    mag = abs(np.sum(h * np.exp(-1j * w * (N + np.arange(5)))))
    h = h * min(10 ** (-3.0 / (f * t60)) / mag, 0.9993)
    o = N + 4
    buf = np.zeros(n + o)
    x = np.zeros(n); x[: min(n, len(exc))] = exc[:n]
    for s in range(0, n, N):
        e = min(s + N, n)
        acc = x[s:e] + h[0] * buf[s + 4:e + 4] + h[1] * buf[s + 3:e + 3] + h[2] * buf[s + 2:e + 2] \
            + h[3] * buf[s + 1:e + 1] + h[4] * buf[s:e]
        buf[s + o:e + o] = acc
    return buf[o:]


def _bend(y: np.ndarray, cents: np.ndarray) -> np.ndarray:
    """Pitch-bend a rendered note by time-warping (cents per output sample)."""
    rate = 2 ** (cents / 1200.0)
    pos = np.concatenate([[0.0], np.cumsum(rate)[:-1]])
    return np.interp(pos, np.arange(len(y)), y, right=0.0)


def _bend_curve(n: int, at: float, glide: float, cents: float, back: float | None = None) -> np.ndarray:
    t = _t(n)
    c = np.clip((t - at) / max(glide, 1e-3), 0, 1)
    c = c * c * (3 - 2 * c) * cents
    if back is not None:
        r = np.clip((t - back) / max(glide, 1e-3), 0, 1)
        c -= (r * r * (3 - 2 * r)) * cents
    return c


@lru_cache(maxsize=600)
def _string_note(kind: str, m: int, vlayer: int, var: int, dur: float, bend: tuple | None) -> np.ndarray:
    """Cached mono string note. vlayer 0..7 (velocity brightness), var 0..3 (excitation variant)."""
    rng = np.random.default_rng([m, vlayer, var, len(kind), int(dur * 100)])
    f = hz(m); n = int(dur * SR); vel = (vlayer + 1) / 8.0
    P = int(SR / f)

    def pluck(beta: float, bright: float) -> np.ndarray:
        """Triangular displacement plucked at `beta` of the string (harmonics ~1/n^2, notches at multiples of 1/beta)
        plus a little noise lowpassed at `bright` x f0 (harder pluck = brighter)."""
        tri = np.interp(np.arange(P), [0, beta * P, P], [0.0, 1.0, 0.0])
        tri = np.diff(np.concatenate([[0.0], tri])) * P * 0.5            # force (velocity) injection of that shape
        nz = _filt(rng.uniform(-1, 1, 4 * P), "lp", min(f * bright, 14000), 2)[2 * P:3 * P]
        e = tri / (np.abs(tri).max() + 1e-9) + 0.35 * nz / (np.abs(nz).max() + 1e-9)
        return e - e.mean()

    noise = rng.uniform(-1, 1, P)
    if kind == "koto":            # silk/tetron string, ivory tsume near the bridge: bright attack, warm sustain
        exc = pluck(0.13, 6 + 22 * vel)
        t60 = float(np.clip(4.2 * (196.0 / f) ** 0.45, 1.6, 6.0))
        y = _ks(f, n, exc, t60, 0.085)
        k = int(0.004 * SR); tm = _t(k)
        y[:k] += D.hp(rng.standard_normal(k), 2500) * np.exp(-tm / 0.0009) * 0.12 * vel   # nail click
        y[: int(0.05 * SR)] += np.sin(2 * np.pi * f * 2 * _t(int(0.05 * SR))) * np.exp(-_t(int(0.05 * SR)) / 0.012) * 0.15 * vel
    elif kind == "shamisen":      # three-string lute, skin body, big bachi: snap + buzz (sawari), short sustain
        exc = pluck(0.09, 8 + 26 * vel)
        t60 = float(np.clip(1.5 * (165.0 / f) ** 0.35, 0.55, 1.9))
        y = _ks(f, n, exc, t60, 0.075)
        pk = np.max(np.abs(y[: int(0.1 * SR)])) + 1e-9
        c = 0.42 * pk
        buzz = y - np.clip(y, -c, c)                               # sawari: the string grazes the neck on its peaks
        buzz = _filt(_filt(buzz, "hp", 900), "lp", 4500) * np.exp(-_t(n) / 0.45)
        y = y + 0.5 * buzz
        k = int(0.06 * SR); tm = _t(k)
        slap = _filt(rng.standard_normal(k), "bp", [300, 3000]) * np.exp(-tm / 0.005)    # bachi on the skin
        thump = np.sin(2 * np.pi * np.cumsum(170 + 120 * np.exp(-tm / 0.01)) / SR) * np.exp(-tm / 0.018)
        y[:k] += (0.35 * slap + 0.45 * thump) * vel * pk
    else:                         # low "cello" pizz / generic
        exc = _filt(noise, "lp", 1500)
        y = _ks(f, n, exc, 2.0, 0.2)
    if bend:
        y = _bend(y, _bend_curve(n, *bend))
    y[: 24] *= np.linspace(0, 1, 24)
    y *= _env(n, 0.0, min(0.12, dur * 0.3))
    return (y / (np.max(np.abs(y)) + 1e-9) * vel).astype(np.float32)


def string_note(kind, m, vel, rng, dur, bend=None):
    vlayer = int(np.clip(round(vel * 8 - 1), 0, 7))
    return _string_note(kind, int(m), vlayer, int(rng.integers(4)), round(float(dur), 2), bend) * (vel / ((vlayer + 1) / 8.0))


@lru_cache(maxsize=8)
def _body_ir(kind: str) -> np.ndarray:
    """Short resonant body impulse response (koto: long paulownia box; shamisen: skin-covered drum)."""
    modes = {"koto": [(98, .07, 1.0), (196, .05, .8), (282, .05, .7), (415, .04, .55), (603, .03, .45), (860, .02, .35),
                      (1240, .014, .25), (1900, .01, .15)],
             "shamisen": [(240, .02, .5), (455, .025, 1.0), (880, .02, .8), (1320, .014, .55), (2150, .008, .3), (3300, .005, .15)]}[kind]
    n = int(0.25 * SR); t = _t(n)
    rng = np.random.default_rng(len(kind))
    ir = np.zeros(n); ir[0] = 1.0
    for f, d, a in modes:
        ir += a * 0.03 * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / d)
    return ir / np.sqrt((ir ** 2).sum())


def body(x: np.ndarray, kind: str, wet: float = 0.6) -> np.ndarray:
    ir = _body_ir(kind)
    y = sg.oaconvolve(x, ir)[: len(x)] if x.ndim == 1 else sg.oaconvolve(x, ir[:, None], axes=0)[: len(x)]
    return (1 - wet) * x + wet * y * (np.sqrt((x ** 2).sum() / ((y ** 2).sum() + 1e-12)))


# ============================================================================ flutes (shakuhachi, shinobue / ryuteki)

FLUTES = {   # harmonic amplitudes, breath level, breath band, vibrato (rate Hz, cents), attack s
    "shakuhachi": {"harm": [1.0, 0.42, 0.20, 0.11, 0.06, 0.035, 0.02], "breath": 0.20, "band": (900, 6500), "vib": (4.6, 22), "att": 0.11},
    "fue":        {"harm": [1.0, 0.55, 0.28, 0.16, 0.09, 0.05], "breath": 0.10, "band": (1800, 9000), "vib": (5.8, 14), "att": 0.05},
}


def flute(m: float, dur: float, vel: float, rng, kind: str = "shakuhachi", scoop: float = 0.0, fall: float = 0.0,
          vib: float = 1.0, breathy: float = 1.0, muraiki: bool = False, slide_from: float | None = None) -> np.ndarray:
    """One breathy flute note (mono). scoop: start this many cents below (meri); fall: cents dropped over the last 0.35 s;
    slide_from: midi of the previous note (legato portamento); muraiki: explosive breath accent."""
    p = FLUTES[kind]
    rel = 0.16 if kind == "shakuhachi" else 0.09
    n = int((dur + rel) * SR); t = _t(n)
    cents = np.zeros(n)
    if scoop:
        cents -= scoop * np.exp(-t / 0.11)
    if slide_from is not None:
        cents += (slide_from - m) * 100 * np.exp(-t / 0.045)
    if fall:
        c = np.clip((t - (dur - 0.35)) / 0.45, 0, 1)
        cents -= fall * c * c
    rate, depth = p["vib"]
    vr = rate * (0.93 + 0.14 * rng.random())
    onset = np.clip((t - min(0.45, 0.35 * dur)) / max(0.3, 0.4 * dur), 0, 1)
    cents += vib * depth * onset * np.sin(2 * np.pi * vr * t + rng.uniform(0, 6.28)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.7 * t))
    drift = _filt(rng.standard_normal(n), "lp", 3.0, 1) * 300
    cents += drift
    f = hz(m) * 2 ** (cents / 1200)
    ph = 2 * np.pi * np.cumsum(f) / SR
    # amplitude: attack, gentle swell, release
    a_s = p["att"] * (1.6 if muraiki else 1.0)
    env = _env(n, a_s, rel + 0.02, 1.5)
    env *= 0.82 + 0.18 * np.sin(np.pi * np.clip(t / max(dur, 0.2), 0, 1)) ** 0.8
    env *= vel
    tone = np.zeros(n)
    for h, a in enumerate(p["harm"], start=1):
        if hz(m) * h > 15000:
            break
        bright = np.clip(env / max(vel, 1e-3), 0, 1) ** (0.6 * (h - 1)) * (0.6 + 0.6 * vel) ** (h - 1)
        tone += a * bright * np.sin(h * ph + rng.uniform(0, 6.28))
    tone *= env
    # breath: band noise, partly pitch-synchronous (air through the edge)
    nz = rng.standard_normal(n)
    br = _filt(nz, "bp", list(p["band"]))
    sync = 0.55 + 0.45 * (0.5 + 0.5 * np.cos(ph))
    air = _filt(nz, "bp", [hz(m) * 0.9, hz(m) * 1.12], 1) * 5.0         # airy, pitched noise around the fundamental
    breath = (br * sync * 0.7 + air) * p["breath"] * breathy * (0.35 + 0.65 * env / max(vel, 1e-3)) * vel
    # chiff: tongue/lip transient
    k = int(0.05 * SR)
    chiff = np.zeros(n)
    chiff[:k] = _filt(rng.standard_normal(k), "bp", [2000, 7000]) * np.exp(-_t(k) / 0.014) * 0.35 * vel
    if muraiki:                                                          # explosive breath at the onset
        k2 = int(0.35 * SR)
        chiff[:k2] += _filt(rng.standard_normal(k2), "bp", [500, 5000]) * np.exp(-_t(k2) / 0.09) * 0.9 * vel * breathy
    y = tone + breath + chiff
    return y.astype(np.float32)


# ============================================================================ sustained voices: strings, brass, choir, sho, drone

def strings(ms: list[int], dur: float, vel: float, rng, bright: float = 2200, attack: float = 1.0, release: float = 1.4,
            voices: int = 3, spread: float = 0.8) -> np.ndarray:
    """Soft string section chord (stereo)."""
    n = int((dur + release) * SR); t = _t(n)
    y = np.zeros((n, 2))
    for i, m in enumerate(ms):
        for v in range(voices):
            det = rng.uniform(-7, 7)
            vib = (6 + 4 * rng.random()) * np.sin(2 * np.pi * (5.0 + 0.8 * rng.random()) * t + rng.uniform(0, 6.28)) \
                * np.clip(t / 0.8, 0, 1)
            f = hz(m) * 2 ** ((det + vib) / 1200)
            s = _blep_saw(f, n, rng.random())
            p = spread * ((v / max(1, voices - 1)) * 2 - 1) * (0.6 + 0.4 * rng.random()) if voices > 1 else 0.0
            y += _pan(s, float(np.clip(p + rng.uniform(-0.15, 0.15), -1, 1))) * (1.0 if m >= 48 else 1.25)
    y = _filt(y, "lp", bright, 2)
    y = _peak(y, 380, 2.5, 0.8)
    y = _peak(y, 2900, -3.0, 1.0)
    y = _filt(y, "hp", 60)
    e = _env(n, attack, release, 2.0)
    return (y * e[:, None] * vel / (len(ms) * voices) ** 0.5 * 0.5).astype(np.float32)


def brass(ms: list[int], dur: float, vel: float, rng, swell: float = 0.8) -> np.ndarray:
    """Low horns/trombones: a crescendo swell whose brightness follows loudness (blend of three filtered versions)."""
    rel = 0.5
    n = int((dur + rel) * SR); t = _t(n)
    src = np.zeros((n, 2))
    for i, m in enumerate(ms):
        for v in range(3):
            f = hz(m) * 2 ** ((rng.uniform(-6, 6) + 4 * np.sin(2 * np.pi * 4.8 * t + rng.uniform(0, 6))) / 1200)
            src += _pan(_blep_saw(f, n, rng.random()), rng.uniform(-0.5, 0.5))
    x = np.clip(t / max(0.2, swell * dur), 0, 1)
    env = (0.08 + 0.92 * x ** 2.2) * _env(n, 0.06, rel)
    lo, mid, hi = _filt(src, "lp", 380, 2), _filt(src, "lp", 950, 2), _filt(src, "lp", 2300, 2)
    w = env[:, None]
    y = lo * np.clip(1 - 2 * w, 0, 1) + mid * (1 - np.abs(2 * w - 1)) + hi * np.clip(2 * w - 1, 0, 1)
    y = _filt(y, "hp", 45)
    return (y * env[:, None] * vel / (len(ms) * 3) ** 0.5 * 0.55).astype(np.float32)


VOWELS = {"a": [(730, 1.0), (1090, 0.5), (2440, 0.18)], "o": [(570, 1.0), (840, 0.45), (2410, 0.12)],
          "u": [(320, 1.0), (870, 0.3), (2240, 0.08)], "e": [(530, 1.0), (1840, 0.35), (2480, 0.15)]}


def _formant(x: np.ndarray, vowel: str) -> np.ndarray:
    out = np.zeros_like(x)
    for fc, g in VOWELS[vowel]:
        out += _filt(x, "bp", [fc * 0.9, fc * 1.1], 2) * g
    return out


def choir(ms: list[int], dur: float, vel: float, rng, vowel: str = "o", attack: float = 1.6) -> np.ndarray:
    rel = 1.6
    n = int((dur + rel) * SR); t = _t(n)
    src = np.zeros((n, 2))
    for m in ms:
        for v in range(4):
            vib = 18 * np.sin(2 * np.pi * (4.8 + 0.6 * rng.random()) * t + rng.uniform(0, 6)) * np.clip(t / 1.2, 0, 1)
            f = hz(m) * 2 ** ((rng.uniform(-12, 12) + vib) / 1200)
            src += _pan(_blep_saw(f, n, rng.random()), rng.uniform(-0.7, 0.7))
    y = _formant(src, vowel) * 3.0
    y += _filt(rng.standard_normal((n, 2)), "bp", [3000, 7000]) * 0.015          # breath
    y = _filt(y, "lp", 3800)
    return (y * _env(n, attack, rel)[:, None] * vel / (len(ms) * 4) ** 0.5 * 0.6).astype(np.float32)


def sho(ms: list[int], dur: float, vel: float, rng) -> np.ndarray:
    """Gagaku mouth organ cluster: reedy, slowly breathing in and out."""
    n = int(dur * SR); t = _t(n)
    y = np.zeros((n, 2))
    for m in ms:
        f = hz(m) * 2 ** (rng.uniform(-4, 4) / 1200)
        p0 = rng.random()
        s = _blep_saw(f, n, p0) - _blep_saw(f, n, (p0 + 0.3) % 1.0)      # pulse-like reed
        y += _pan(s, rng.uniform(-0.5, 0.5))
    y = _filt(y, "lp", 2600)
    y = _filt(y, "hp", 200)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    return (y * e[:, None] * vel / len(ms) ** 0.5 * 0.35).astype(np.float32)


def drone(ms: list[int], dur: float, vel: float, rng, cutoff: float = 420) -> np.ndarray:
    n = int(dur * SR); t = _t(n)
    y = np.zeros((n, 2))
    for m in ms:
        for side, c in ((0, -5), (1, 5)):
            f = hz(m) * 2 ** (c / 1200)
            s = 0.6 * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) + 0.35 * _blep_saw(f, n, rng.random())
            y[:, side] += s
    y = _filt(y, "lp", cutoff, 2)
    br = 0.78 + 0.22 * np.sin(2 * np.pi * (0.05 + 0.04 * rng.random()) * t + rng.uniform(0, 6))
    return (y * (br * _env(n, 3.0, 3.0))[:, None] * vel / len(ms) ** 0.5 * 0.5).astype(np.float32)


def wind(dur: float, vel: float, rng) -> np.ndarray:
    n = int(dur * SR); t = _t(n)
    nz = rng.standard_normal((n, 2))
    lo = _filt(nz, "bp", [180, 700]); hi = _filt(nz, "bp", [700, 2600])
    g1 = 0.5 + 0.5 * np.sin(2 * np.pi * 0.06 * t + rng.uniform(0, 6))
    g2 = 0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t + rng.uniform(0, 6))
    gust = 0.45 + 0.55 * np.clip(_filt(rng.standard_normal(n), "lp", 0.25, 1) * 18 + 0.5, 0, 1)
    y = lo * (0.6 + 0.4 * g1)[:, None] + hi * (0.25 * g2)[:, None]
    return (y * (gust * _env(n, 2.5, 2.5))[:, None] * vel * 0.5).astype(np.float32)


# ============================================================================ percussion

DRUMS = {   # f0, tension pitch drop (fraction, time const), modes (ratio, decay s, amp), stick lowpass, stick level, length
    "odaiko": (44.0, 0.5, 0.07, [(1, 1.9, 1.0), (1.47, 0.9, .45), (1.98, 0.55, .32), (2.42, 0.38, .2), (2.93, 0.28, .12), (3.51, 0.2, .07)], 900, 0.30, 3.2),
    "nagado": (86.0, 0.32, 0.05, [(1, 0.72, 1.0), (1.52, 0.34, .5), (2.0, 0.24, .34), (2.45, 0.17, .24), (2.92, 0.12, .14), (3.4, 0.08, .09)], 2400, 0.45, 1.7),
    "shime":  (360.0, 0.10, 0.012, [(1, 0.12, 1.0), (1.59, 0.07, .55), (2.14, 0.05, .4), (2.65, 0.035, .25)], 4200, 0.6, 0.4),
}


def drum_pitch(cue: str, kind: str) -> float:
    """Taiko are tuned: the head's fundamental goes to the cue's tonic or fifth nearest the drum's natural pitch."""
    nat = DRUMS[kind][0] * 1.1            # lean upward: a low drum still has to read on a phone speaker
    t = PC[CUES[cue]["tonic"]]
    cands = [m for m in range(12, 84) if (m - t) % 12 in (0, 7)]
    return hz(min(cands, key=lambda m: abs(math.log(hz(m) / nat))))


@lru_cache(maxsize=512)
def _drum(kind: str, vlayer: int, var: int, f0: float) -> np.ndarray:
    _f, drop, tdrop, modes, slp, stick, ln = DRUMS[kind]
    rng = np.random.default_rng([vlayer, var, len(kind), 77])
    vel = (vlayer + 1) / 6.0
    n = int(ln * SR); t = _t(n)
    f0 = f0 * (1 + rng.uniform(-0.006, 0.006))
    y = np.zeros(n)
    for i, (r, dec, a) in enumerate(modes):
        f = f0 * r * (1 + drop * vel * np.exp(-t / tdrop))
        ph = 2 * np.pi * np.cumsum(f) / SR + rng.uniform(0, 6.28) * (i > 0)
        y += a * vel ** (0.45 * i) * np.sin(ph) * np.exp(-t / (dec * (0.85 + 0.3 * vel)))
    k = int(0.03 * SR)
    st = _filt(rng.standard_normal(k), "lp", slp * (0.5 + 0.7 * vel)) * np.exp(-_t(k) / (0.0035 if kind != "odaiko" else 0.008))
    y[:k] += st * stick * (0.5 + 0.5 * vel)
    if kind != "shime":                                                # shell: the wooden barrel rings briefly
        k2 = int(0.12 * SR)
        y[:k2] += _filt(rng.standard_normal(k2), "bp", [350, 1100]) * np.exp(-_t(k2) / 0.03) * 0.12 * vel
    y[:32] *= np.linspace(0, 1, 32)
    y *= _env(n, 0, 0.2)
    return (y / np.max(np.abs(y))).astype(np.float32)


def drum(kind: str, vel: float, rng, f0: float | None = None) -> np.ndarray:
    vl = int(np.clip(round(vel * 6 - 1), 0, 5))
    return _drum(kind, vl, int(rng.integers(6)), round(f0 or DRUMS[kind][0], 2)) * vel


@lru_cache(maxsize=64)
def _wood(kind: str, var: int) -> np.ndarray:
    """kara (taiko rim), hyoshigi (wooden clappers), mokugyo (temple woodblock)."""
    rng = np.random.default_rng([var, len(kind), 5])
    spec = {"kara": ([(1180, .018, 1.0), (2350, .01, .4)], 0.05),
            "hyoshigi": ([(1350, .045, 1.0), (2180, .03, .45), (3900, .012, .12)], 0.18),
            "mokugyo": ([(520, .055, 1.0), (1240, .025, .35)], 0.25)}[kind]
    modes, ln = spec
    n = int(ln * SR); t = _t(n)
    y = np.zeros(n)
    for f, d, a in modes:
        y += a * np.sin(2 * np.pi * f * (1 + rng.uniform(-0.02, 0.02)) * t) * np.exp(-t / d)
    k = int(0.004 * SR)
    y[:k] += _filt(rng.standard_normal(k), "bp", [800, 6000]) * 0.4
    y[:8] *= np.linspace(0, 1, 8)
    return (y / np.max(np.abs(y))).astype(np.float32)


def wood(kind, vel, rng):
    return _wood(kind, int(rng.integers(4))) * vel


@lru_cache(maxsize=16)
def _kane(var: int) -> np.ndarray:
    """Atarigane (festival hand gong), struck with a deer-horn beater, partly damped."""
    rng = np.random.default_rng([var, 91])
    n = int(0.45 * SR); t = _t(n)
    y = np.zeros(n)
    for r, d, a in ((1.0, 0.16, 1.0), (1.41, 0.12, .5), (2.13, 0.08, .35), (2.92, 0.05, .2)):
        y += a * np.sin(2 * np.pi * 1180 * r * t + rng.uniform(0, 6)) * np.exp(-t / d)
    y[: int(0.003 * SR)] += _filt(rng.standard_normal(int(0.003 * SR)), "hp", 2000) * 0.5
    y = _filt(y, "lp", 5200)
    return (y / np.max(np.abs(y))).astype(np.float32)


def bell(m: float, dur: float, vel: float, rng, kind: str = "bonsho") -> np.ndarray:
    """bonsho: great temple bell struck by a log (hum an octave under the strike note, beating doublets, very long);
    rin: small singing bowl."""
    n = int(dur * SR); t = _t(n)
    f = hz(m)
    if kind == "bonsho":
        parts = [(0.5, 1.0, 16.0), (1.0, 0.7, 10.0), (1.19, 0.35, 7.0), (1.51, 0.3, 6.0), (2.02, 0.22, 4.0), (2.47, 0.16, 3.0),
                 (2.98, 0.12, 2.2), (3.55, 0.08, 1.5), (4.21, 0.05, 1.0), (5.06, 0.03, 0.7)]
    else:
        parts = [(1.0, 1.0, 7.0), (2.71, 0.35, 3.5), (5.15, 0.12, 1.6), (8.2, 0.04, 0.8)]
    y = np.zeros(n)
    for r, a, d in parts:
        beat = rng.uniform(0.35, 1.6) * (1 if kind == "bonsho" else 0.6)
        for k, ff in enumerate((f * r, f * r + beat)):
            y += a * (0.6 if k else 1.0) * np.sin(2 * np.pi * ff * t + rng.uniform(0, 6)) * np.exp(-t / d)
    if kind == "bonsho":
        k = int(0.25 * SR); tk = _t(k)
        y[:k] += (_filt(rng.standard_normal(k), "lp", 420) * 1.4 + np.sin(2 * np.pi * 62 * tk) * 0.9) * np.exp(-tk / 0.05)
    y[:64] *= np.linspace(0, 1, 64)
    y *= _env(n, 0, min(1.5, dur * 0.2))
    return (y / np.max(np.abs(y)) * vel).astype(np.float32)


def chant(m: int, dur: float, vel: float, rng, syll_s: float = 0.42) -> np.ndarray:
    """Distant monks reciting on one tone (shomyo-ish): formant voices, syllables, breath gaps."""
    n = int(dur * SR); t = _t(n)
    src = np.zeros(n)
    for v in range(5):
        vib = 10 * np.sin(2 * np.pi * (4.2 + rng.random()) * t + rng.uniform(0, 6))
        mm = m + (12 if v == 4 else 0)
        f = hz(mm) * 2 ** ((rng.uniform(-14, 14) + vib) / 1200)
        src += _blep_saw(f, n, rng.random()) * (0.5 if v == 4 else 1.0)
    vows = ["o", "u", "a", "o", "e", "u"]
    ns = max(1, int(dur / syll_s))
    weights = {k: np.zeros(n) for k in VOWELS}
    amp = np.zeros(n)
    for i in range(ns):
        a, b = int(i * syll_s * SR), int(min(n, (i + 1) * syll_s * SR))
        v = vows[int(rng.integers(len(vows)))]
        weights[v][a:b] = 1.0
        seg = np.ones(b - a)
        g = min(int(0.06 * SR), (b - a) // 3)
        seg[:g] = np.linspace(0.25, 1, g); seg[-g:] = np.linspace(1, 0.35, g)
        amp[a:b] = seg * (0.75 + 0.25 * rng.random())
    sm = int(0.04 * SR)
    ker = np.hanning(sm) / np.hanning(sm).sum()
    y = np.zeros(n)
    for k, w in weights.items():
        if w.any():
            y += _formant(src, k) * sg.oaconvolve(w, ker, "same")
    y *= sg.oaconvolve(amp, ker, "same") * _env(n, 0.5, 0.8)
    y = _filt(y, "lp", 2200)
    return (y / (np.max(np.abs(y)) + 1e-9) * vel).astype(np.float32)


# ============================================================================ space: the temple hall

@lru_cache(maxsize=16)
def hall_ir(rt: float, pre_ms: float = 20.0, seed: int = 7) -> np.ndarray:
    """Stereo IR: early reflections of a wooden hall (lowpassed taps) + diffuse tail with band-dependent RT60."""
    rng = np.random.default_rng(seed)
    n = int(rt * 1.2 * SR); t = _t(n)
    nz = rng.standard_normal((n, 2))
    late = np.zeros((n, 2))
    for kind, f, rtb in (("lp", 250, rt * 1.25), ("bp", [250, 1200], rt), ("bp", [1200, 4000], rt * 0.72), ("hp", 4000, rt * 0.42)):
        late += _filt(nz, kind, f, 2) * (10 ** (-3 * t / rtb))[:, None]
    late *= (1 - np.exp(-t / 0.035))[:, None]
    er = np.zeros((int(0.12 * SR), 2))
    for k in range(16):
        d = rng.uniform(0.007, 0.095)
        i = int(d * SR)
        er[i, k % 2] += rng.uniform(0.3, 0.75) * (1 - d * 5)
        er[min(len(er) - 1, i + int(rng.uniform(0.0003, 0.0011) * SR)), 1 - k % 2] += rng.uniform(0.1, 0.3) * (1 - d * 5)
    er = _filt(er, "lp", 5500)
    late_e = np.sqrt((late ** 2).sum())
    er_e = np.sqrt((er ** 2).sum()) + 1e-9
    ir = late / late_e
    ir[: len(er)] += er / er_e * 0.55
    ir = np.concatenate([np.zeros((int(pre_ms * SR / 1000), 2)), ir])
    return (ir / np.sqrt((ir ** 2).sum() / 2)).astype(np.float32)


def reverb(x: np.ndarray, rt: float, seed: int = 7) -> np.ndarray:
    ir = hall_ir(round(rt, 2), 20.0, seed)
    x = _filt(x, "hp", 140)
    y = np.stack([sg.oaconvolve(x[:, 0], ir[:, 0]), sg.oaconvolve(x[:, 1], ir[:, 1])], axis=1)
    return y[: len(x)]


# ============================================================================ composition helpers

def _motif(rng, sc: list[int], start: int, n: int, lo: int = 0, hi: int | None = None, leap: float = 0.08) -> list[int]:
    """Scale-index melody: mostly steps, a few leaps, kept in [lo, hi]."""
    hi = len(sc) - 1 if hi is None else min(hi, len(sc) - 1)
    idx = [int(np.clip(start, lo, hi))]
    for _ in range(n - 1):
        r = rng.random()
        if r < leap:
            st = int(rng.choice([-3, 3, 4, -4]))
        else:
            st = int(rng.choice([-2, -1, 1, 2, 0], p=[0.14, 0.34, 0.32, 0.12, 0.08]))
        nx = idx[-1] + st
        if nx < lo or nx > hi:
            nx = idx[-1] - st
        idx.append(int(np.clip(nx, lo, hi)))
    return idx


def _nearest(sc: list[int], idx: int, targets: set[int], tonic_pc: int) -> int:
    """Nearest scale index whose degree (pitch class offset from tonic) is in `targets`."""
    best = None
    for d in range(0, len(sc)):
        for j in (idx - d, idx + d):
            if 0 <= j < len(sc) and (sc[j] - tonic_pc) % 12 in targets:
                return j
    return idx if best is None else best


def _bars(dur: float, bar: float) -> int:
    return int(math.ceil(dur / bar)) + 1


# ============================================================================ the cues (plans)

def _plan_shakuhachi_mist(dur, rng):
    cue = "shakuhachi_mist"; tp = PC["D"]
    sc = scale(cue, 62, 86)                       # shakuhachi: D4..D6
    ev = {"drone": [], "sho": [], "wind": [{"t": 0.0, "dur": dur + 3.0, "vel": 0.55}], "shaku": [], "koto": [], "rin": []}
    chords = [([38, 45], 16.0), ([36, 43], 8.0), ([38, 45], 16.0), ([31, 38], 8.0)]     # D-A, C-G, D-A, G-D (in-sen)
    t, k = 0.0, 0
    while t < dur + 2:
        ms, ln = chords[k % len(chords)]
        ev["drone"].append({"t": t, "dur": ln + 4.0, "ms": ms, "vel": 0.9})
        if k % 2 == 1:
            ev["sho"].append({"t": t + 1.0, "dur": ln + 2.0, "ms": [62, 67, 69, 72] if ms[0] == 38 else [63, 67, 69, 74], "vel": 0.5})
        t += ln; k += 1
    motifs = [_motif(rng, sc, int(rng.integers(3, 7)), 4, 0, 9) for _ in range(2)]
    t = 2.2; ph = 0
    while t < dur - 2.0:
        base = motifs[ph % 2] if ph % 3 != 2 else _motif(rng, sc, int(rng.integers(4, 10)), int(rng.integers(3, 6)), 0, 10)
        idx = list(base)
        if ph >= 2 and ph % 2 == 0:                               # answer: same contour a step higher
            idx = [min(len(sc) - 1, i + 1) for i in idx]
        idx[-1] = _nearest(sc, idx[-1], {0, 7}, tp)               # cadence on D or A
        durs = [float(rng.choice([0.7, 1.0, 1.4, 2.0])) for _ in idx[:-1]] + [float(rng.uniform(3.0, 4.8))]
        prev = None
        for j, (i, d) in enumerate(zip(idx, durs)):
            if t + d > dur + 1.0:
                break
            ev["shaku"].append({"t": t, "dur": d, "m": sc[i], "vel": float(rng.uniform(0.55, 0.8)) * (1.12 if j == len(idx) - 1 else 1),
                                "scoop": 70.0 if j == 0 else (30.0 if rng.random() < 0.3 else 0.0),
                                "fall": 90.0 if (j == len(idx) - 1 and rng.random() < 0.45) else 0.0,
                                "muraiki": bool(j == 0 and rng.random() < 0.35), "slide": prev if (prev and rng.random() < 0.35) else None})
            prev = sc[i]
            t += d + (0.05 if j < len(idx) - 1 else 0)
        if t < dur:
            ev["koto"].append({"t": t - float(rng.uniform(1.5, 2.5)), "m": int(rng.choice([50, 57, 45])), "vel": 0.45, "dur": 5.0})
        t += float(rng.uniform(2.6, 4.8)); ph += 1                # ma: the silence between phrases
    return ev


def _plan_koto_grief(dur, rng):
    cue = "koto_grief"; tp = PC["A"]
    spb = 60 / CUES[cue]["bpm"]; bar = 4 * spb
    prog = [("A", [45, 52], [57, 64, 69]), ("Dm", [38, 50], [57, 62, 65]), ("Bb", [46, 53], [58, 62, 65]), ("Asus", [45, 52], [57, 62, 64])]
    sc_hi = scale(cue, 64, 89)
    ev = {"strings": [], "cello": [], "koto": [], "koto_mel": [], "rin": []}
    nb = _bars(dur, bar)
    mot = _motif(rng, sc_hi, int(rng.integers(3, 6)), 5, 0, 9)
    for b in range(0, nb, 2):
        t0 = b * bar
        if t0 > dur + 1: break
        name, bass, up = prog[(b // 2) % len(prog)]
        cyc = b // 8
        ev["strings"].append({"t": t0, "dur": 2 * bar + 0.3, "ms": up if cyc % 2 == 0 else [m + (12 if i == 2 else 0) for i, m in enumerate(up)],
                              "vel": 0.55 + 0.1 * (cyc % 3 == 2)})
        ev["cello"].append({"t": t0, "dur": 2 * bar + 0.2, "ms": [bass[0]], "vel": 0.6})
        tones = sorted(set([bass[1]] + up + [up[0] + 12, up[1] + 12]))
        order = [0, 1, 2, 3, 4, 3, 2, 1]
        for bb in range(2):
            for k in range(8):
                if rng.random() < (0.12 if k else 0.0):
                    continue
                at = t0 + bb * bar + k * spb / 2 + rng.normal(0, 0.006)
                v = (0.6 if k % 4 == 0 else 0.42) * float(rng.uniform(0.85, 1.05))
                ev["koto"].append({"t": at, "m": tones[order[k] % len(tones)], "vel": v, "dur": 2.4})
        if b % 8 == 0 and b > 0 and rng.random() < 0.6:
            ev["rin"].append({"t": t0, "m": 81, "vel": 0.35})
        # melody: from the second 8-bar cycle, a 2-bar phrase per chord pair
        if cyc >= 1:
            idx = list(mot) if (b // 2) % 2 == 0 else _motif(rng, sc_hi, mot[-1], 4, 0, 10)
            idx[-1] = _nearest(sc_hi, idx[-1], {0, 7, 5}, tp)
            rhythm = [1.5, 0.5, 1.0, 1.0, 4.0][: len(idx)] if len(idx) == 5 else [1.0, 1.0, 2.0, 4.0][: len(idx)]
            tt = t0 + spb * 0.0
            for j, (i, r) in enumerate(zip(idx, rhythm)):
                m = sc_hi[i]
                bend = None
                if j == len(idx) - 1 and i > 0 and rng.random() < 0.6:
                    # oshide: pluck the mode tone below and press up to the target (both mode tones)
                    lower = sc_hi[i - 1]
                    if m - lower <= 2:
                        bend = (0.12, 0.16, float(100 * (m - lower)), None)
                        m = lower
                ev["koto_mel"].append({"t": tt, "m": m, "vel": 0.72, "dur": max(2.0, r * spb + 1.0), "bend": bend})
                if r >= 4.0 and rng.random() < 0.5:                       # koto tremolo on the long note
                    for q in range(1, 7):
                        ev["koto_mel"].append({"t": tt + q * 0.09 + 0.25 * spb, "m": m if bend is None else sc_hi[i], "vel": 0.3 * (1 - q / 9), "dur": 1.2, "bend": None})
                tt += r * spb
    return ev


def _plan_shamisen_chase(dur, rng):
    cue = "shamisen_chase"; tp = PC["E"]
    spb = 60 / CUES[cue]["bpm"]; s16 = spb / 4; bar = 4 * spb
    sc = scale(cue, 52, 88)                       # E3..E6
    i_e3, i_e4 = sc.index(52), sc.index(64)
    ev = {"sham": [], "sham2": [], "shime": [], "nagado": [], "odaiko": [], "kara": [], "hyoshigi": [], "fue": [], "strings": []}
    nb = _bars(dur, bar)
    mel_a = _motif(rng, sc, i_e4, 8, i_e3 + 1, i_e4 + 5)
    mel_b = _motif(rng, sc, i_e4 + 2, 8, i_e3 + 2, i_e4 + 6)
    acc = [1.0, 0.45, 0.6, 0.85, 0.5, 0.45, 0.9, 0.5, 1.0, 0.45, 0.6, 0.85, 0.5, 0.8, 0.55, 0.6]       # 3-3-2 lilt
    fue_mot = _motif(rng, scale(cue, 76, 93), 3, 6, 0, 8)
    fue_sc = scale(cue, 76, 93)
    for b in range(nb):
        t0 = b * bar
        if t0 > dur + 1: break
        ph, pos = b // 8, b % 8
        shift = 1 if pos in (4, 5) else 0            # bars 5-6: the riff a mode step up (pedal moves to F/A)
        mel = mel_a if pos % 2 == 0 else mel_b
        if pos == 7:
            mel = mel_b[:6] + [i_e4 + 1, i_e4]
        pedal = sc[i_e3 + (2 if shift else 0)]      # E3 or A3
        for k in range(16):
            at = t0 + k * s16
            if k % 2 == 0:
                i = int(np.clip(mel[k // 2] + shift, 0, len(sc) - 1))
                if k // 2 == 7 and pos == 7:
                    i = i_e4
                m = sc[i]
                v = acc[k] * 0.9
            else:
                if rng.random() < 0.12:
                    continue
                m = pedal if (k % 4 == 1) else sc[i_e3 + 3 + (2 if shift else 0)]          # pedal / open B
                v = acc[k] * 0.55
            bend = None
            if k == 0 and pos in (0, 4) and rng.random() < 0.4:
                idx = sc.index(m)
                if idx > 0 and m - sc[idx - 1] <= 2:                       # suri: slide up into the downbeat
                    bend = (0.0, 0.05, float(100 * (m - sc[idx - 1])), None); m = sc[idx - 1]
            ev["sham"].append({"t": at + rng.normal(0, 0.003), "m": m, "vel": v * float(rng.uniform(0.9, 1.05)), "dur": 0.9, "bend": bend})
            if ph % 2 == 1 and k % 2 == 0:
                ev["sham2"].append({"t": at + rng.normal(0, 0.004), "m": m + 12 if m + 12 <= 93 else m, "vel": v * 0.6, "dur": 0.7, "bend": None})
        # shime-daiko 16ths (from bar 1), accented 3-3-2
        for k in range(16):
            if b == 0 and k < 8: continue
            ev["shime"].append({"t": t0 + k * s16 + rng.normal(0, 0.003), "vel": (0.85 if acc[k] >= 0.85 else 0.35) * float(rng.uniform(0.85, 1.05))})
        if b >= 2 or ph > 0:                         # nagado enters on bar 3
            for bt, v in ((0, 0.95), (1.5, 0.6), (2, 0.85), (3.5, 0.55)):
                ev["nagado"].append({"t": t0 + bt * spb, "vel": v})
            for bt in (1, 3):
                ev["kara"].append({"t": t0 + bt * spb + s16 * 2, "vel": 0.45})
        if pos == 0:
            ev["odaiko"].append({"t": t0, "vel": 0.9 if b > 0 else 0.7})
            ev["hyoshigi"].append({"t": t0, "vel": 0.55})
        if pos == 7:                                  # fill: 16th taiko run into the next phrase
            for k in range(8, 16):
                ev["nagado"].append({"t": t0 + k * s16, "vel": 0.45 + 0.04 * (k - 8)})
        if pos in (0, 4):
            root = 40 if not shift else 45
            ev["strings"].append({"t": t0, "dur": 4 * bar + 0.2, "ms": [root, root + 7 if root == 40 else root + 7], "vel": 0.45})
        # fue line from the third phrase on: long notes over the chase
        if ph >= 2 and pos in (0, 2, 4, 6):
            j = (pos // 2) + (ph % 2) * 2
            i = int(np.clip(fue_mot[j % len(fue_mot)] + (1 if pos == 4 else 0), 0, len(fue_sc) - 1))
            if pos == 6:
                i = _nearest(fue_sc, i, {0, 7}, tp)
            ev["fue"].append({"t": t0, "dur": 2 * bar - 0.15, "m": fue_sc[i], "vel": 0.6, "scoop": 40.0, "fall": 0.0})
    # nothing scored for e in [0..] above has string 'ms' outside the mode: E2+B2 / A2+E3
    return ev


def _plan_taiko_war(dur, rng):
    cue = "taiko_war"; tp = PC["D"]
    spb = 60 / CUES[cue]["bpm"]; e8 = spb / 2; bar = 4 * spb
    prog = [("D5", 38, [50, 57, 62]), ("Eb", 39, [51, 55, 58]), ("Gm", 43, [55, 58, 62]), ("Dsus", 38, [50, 55, 57])]
    ev = {"nagado1": [], "nagado2": [], "nagado3": [], "odaiko": [], "shime": [], "kara": [], "low_str": [], "brass": [],
          "choir": [], "fue": []}
    p1 = [1, 0, 0, 1, 0, 1, 0, 0]
    p2 = [0, 0, 1, 0, 1, 0, 1, 1]
    nb = _bars(dur, bar)
    fue_sc = scale(cue, 74, 93)
    fmot = _motif(rng, fue_sc, 4, 5, 1, 9, leap=0.15)
    for b in range(nb):
        t0 = b * bar
        if t0 > dur + 1: break
        cyc, pos = b // 8, b % 8
        name, root, up = prog[(pos // 2) % 4]
        build = min(1.0, 0.55 + 0.15 * b) if cyc == 0 else 1.0
        for k in range(8):
            at = t0 + k * e8
            if p1[k]: ev["nagado1"].append({"t": at + rng.normal(0, 0.006), "vel": (1.0 if k == 0 else 0.75) * build})
            if p2[k] and (b > 0 or cyc > 0): ev["nagado2"].append({"t": at + rng.normal(0, 0.008), "vel": 0.7 * build})
            ev["shime"].append({"t": at + rng.normal(0, 0.003), "vel": (0.7 if k % 2 == 0 else 0.4) * build})
            if k in (2, 6) and b > 1: ev["kara"].append({"t": at + e8 / 2, "vel": 0.4})
        if pos % 2 == 1:                               # player 3: 16th roll answering at the end of every second bar
            for k in range(4):
                ev["nagado3"].append({"t": t0 + 3 * spb + k * e8 / 2, "vel": (0.45 + 0.12 * k) * build})
        if pos % 2 == 0:
            ev["odaiko"].append({"t": t0, "vel": 1.0 if pos == 0 else 0.8})
        if pos == 7:
            for k in range(8):
                ev["nagado1"].append({"t": t0 + 2 * spb + k * e8 / 4 * 2, "vel": 0.5 + 0.06 * k})
        # low strings: driving 8ths on the root
        if b >= 1 or cyc > 0:
            for k in range(8):
                ev["low_str"].append({"t": t0 + k * e8, "m": root if k not in (3, 6) else root + 12, "vel": 0.75 if k in (0, 3, 6) else 0.5})
        if pos % 2 == 0 and (b >= 2 or cyc > 0):
            ev["brass"].append({"t": t0, "dur": 2 * bar - 0.1, "ms": [root, root + 7, root + 12] if name in ("D5", "Dsus") else [root, root + 12, up[1]], "vel": 0.8})
        if cyc >= 1 and pos in (2, 4):
            ev["choir"].append({"t": t0, "dur": 2 * bar, "ms": up, "vel": 0.7, "vowel": "o"})
        if cyc >= 1 and pos in (0, 4):
            idx = list(fmot) if pos == 0 else _motif(rng, fue_sc, fmot[-1], 4, 1, 10)
            idx[-1] = _nearest(fue_sc, idx[-1], {0, 7}, tp)
            rh = [1.0, 1.0, 2.0, 4.0, 8.0][-len(idx):]
            tt = t0
            for j, (i, r) in enumerate(zip(idx, rh)):
                ev["fue"].append({"t": tt, "dur": r * spb * 0.95, "m": fue_sc[i], "vel": 0.75, "scoop": 60.0 if j in (0, len(idx) - 1) else 0.0,
                                  "fall": 120.0 if j == len(idx) - 1 else 0.0})
                tt += r * spb
    return ev


def _plan_temple_dread(dur, rng):
    cue = "temple_dread"; tp = PC["D"]
    spb = 60 / CUES[cue]["bpm"]; bar = 4 * spb
    sc = scale(cue, 62, 81)
    ev = {"drone": [{"t": 0.0, "dur": dur + 4, "ms": [26, 38], "vel": 1.0}], "cluster": [], "bell": [], "moku": [], "chant": [],
          "shaku": [], "heart": [], "odaiko": [], "sho": []}
    nb = _bars(dur, bar)
    for b in range(nb):
        t0 = b * bar
        if t0 > dur + 1: break
        if b % 3 == 0:
            ev["bell"].append({"t": t0 + 0.3, "m": 50, "vel": 1.0})
        if b % 4 in (0, 1):
            for k in range(4):
                if rng.random() < 0.85:
                    ev["moku"].append({"t": t0 + k * spb, "vel": 0.5 if k == 0 else 0.35})
        if b % 4 == 2:
            ev["chant"].append({"t": t0, "dur": 2 * bar - 0.6, "m": int(rng.choice([38, 45, 38])), "vel": 0.7})
        if b % 2 == 1:
            ev["cluster"].append({"t": t0, "dur": 2 * bar + 1, "ms": [39, 50, 51], "vel": 0.6})     # Eb against D: the beating b2
        if b >= 2:
            ev["heart"].append({"t": t0, "vel": 0.6}); ev["heart"].append({"t": t0 + 0.42, "vel": 0.4})
        if b % 4 == 3:
            ev["odaiko"].append({"t": t0 + 2 * spb, "vel": 0.6})
        if b % 4 == 1:
            ev["sho"].append({"t": t0, "dur": 3 * bar, "ms": [63, 67, 69, 74], "vel": 0.5})
        if b % 2 == 0 and b > 0:                           # shakuhachi fragment: 2-3 notes, breathy, falling
            idx = _motif(rng, sc, int(rng.integers(2, 7)), int(rng.integers(2, 4)), 0, 8)
            idx[-1] = _nearest(sc, idx[-1], {0, 1, 7}, tp)
            tt = t0 + float(rng.uniform(0.5, 2.0))
            for j, i in enumerate(idx):
                d = float(rng.uniform(1.2, 2.4)) if j < len(idx) - 1 else float(rng.uniform(2.5, 4.0))
                ev["shaku"].append({"t": tt, "dur": d, "m": sc[i], "vel": 0.5, "scoop": 80.0 if j == 0 else 0.0,
                                    "fall": 140.0 if j == len(idx) - 1 else 0.0, "muraiki": j == 0})
                tt += d
    return ev


def _plan_festival_triumph(dur, rng):
    cue = "festival_triumph"; tp = PC["G"]
    spb = 60 / CUES[cue]["bpm"]; e8 = spb / 2; s16 = spb / 4; bar = 4 * spb
    prog = [("G", 43, [55, 62, 67, 69]), ("C", 48, [55, 60, 64, 67]), ("Am", 45, [57, 60, 64, 69]), ("Dsus", 38, [57, 62, 67, 69])]
    fue_sc = scale(cue, 72, 93)                   # shinobue: C5..A6
    ev = {"nagado": [], "nagado2": [], "odaiko": [], "shime": [], "kane": [], "sham": [], "fue": [], "shaku": [], "brass": [],
          "strings": [], "choir": []}
    nb = _bars(dur, bar)
    motA = _motif(rng, fue_sc, 4, 6, 2, 9)
    motB = _motif(rng, fue_sc, 6, 6, 3, 11)
    for b in range(nb):
        t0 = b * bar
        if t0 > dur + 1: break
        intro = b < 2
        name, root, up = prog[b % 4]
        cyc, pos = (b - 2) // 8 if b >= 2 else -1, (b - 2) % 8 if b >= 2 else b
        # drums: matsuri "don don doko don"
        for bt, v in ((0, 1.0), (1, 0.7), (2, 0.85), (2.5, 0.55), (3, 0.8)):
            ev["nagado"].append({"t": t0 + bt * spb + rng.normal(0, 0.005), "vel": v * (0.75 if intro else 1)})
        if not intro:
            for bt in (0.5, 1.5, 3.5):
                ev["nagado2"].append({"t": t0 + bt * spb + rng.normal(0, 0.007), "vel": 0.55})
        if b % 2 == 0:
            ev["odaiko"].append({"t": t0, "vel": 0.9})
        for k in range(16):
            ev["shime"].append({"t": t0 + k * s16 + rng.normal(0, 0.003), "vel": 0.75 if k % 4 == 0 else (0.5 if k % 2 == 0 else 0.3)})
        if not intro:
            for k, v in ((0, 0.6), (3, 0.35), (4, 0.5), (6, 0.35)):        # chan-chiki
                ev["kane"].append({"t": t0 + k * e8, "vel": v})
        # shamisen strum: chord tones in 8ths
        pat = [0, 2, 1, 2, 3, 2, 1, 2]
        tones = up
        for k in range(8):
            ev["sham"].append({"t": t0 + k * e8 + rng.normal(0, 0.003), "m": tones[pat[k]], "vel": 0.8 if k in (0, 4) else 0.55, "dur": 0.8, "bend": None})
            if k in (2, 6):
                ev["sham"].append({"t": t0 + k * e8 + 0.012, "m": tones[(pat[k] + 2) % 4], "vel": 0.45, "dur": 0.7, "bend": None})
        if b % 2 == 0:
            ev["brass"].append({"t": t0, "dur": 2 * bar - 0.1, "ms": [root, root + 7, root + 12], "vel": 0.6 if intro else 0.8})
            ev["strings"].append({"t": t0, "dur": 2 * bar + 0.2, "ms": up[:3], "vel": 0.5})
        # the hero melody (8-bar periods): fue, answered by shakuhachi an octave down on the second period
        if not intro and pos % 2 == 0:
            idx = list(motA if pos in (0, 4) else motB)
            if pos == 4:
                idx = [min(len(fue_sc) - 1, i + 1) for i in idx]
            if pos == 6:
                idx[-1] = _nearest(fue_sc, idx[-1], {0}, tp)
            else:
                idx[-1] = _nearest(fue_sc, idx[-1], {0, 7, 2}, tp)
            rh = [1.0, 0.5, 0.5, 1.0, 1.0, 4.0]
            tt = t0
            inst = "fue" if cyc % 2 == 0 else "shaku"
            for j, (i, r) in enumerate(zip(idx, rh)):
                m = fue_sc[i] - (12 if inst == "shaku" else 0)
                ev[inst].append({"t": tt, "dur": r * spb * 0.97, "m": m, "vel": 0.85 if j == len(idx) - 1 else 0.72,
                                 "scoop": 50.0 if j in (0, len(idx) - 1) else 0.0, "fall": 0.0})
                tt += r * spb
        if not intro and pos in (4, 6) and cyc >= 0:
            ev["choir"].append({"t": t0, "dur": 2 * bar, "ms": [up[0], up[2] - 12 if up[2] - 12 > 50 else up[2]], "vel": 0.6, "vowel": "a"})
    return ev


PLANS = {"shakuhachi_mist": _plan_shakuhachi_mist, "koto_grief": _plan_koto_grief, "shamisen_chase": _plan_shamisen_chase,
         "taiko_war": _plan_taiko_war, "temple_dread": _plan_temple_dread, "festival_triumph": _plan_festival_triumph}

MIX = {   # part -> (gain dB, pan, reverb send dB relative to the part, None = dry); gains balanced by measured active level
    "shakuhachi_mist": {"drone": (1.0, 0, None), "sho": (-0.2, 0, -6), "wind": (9.2, 0, -12), "shaku": (-1.0, 0.08, -5), "koto": (10.5, -0.3, -8), "rin": (-12, 0.3, -6)},
    "koto_grief": {"strings": (-15.9, 0, -7), "cello": (-20.9, 0.1, -10), "koto": (-7.1, -0.25, -10), "koto_mel": (-2.5, 0.15, -8), "rin": (-19.3, 0.35, -5)},
    "shamisen_chase": {"sham": (-3.0, -0.1, -14), "sham2": (-4.4, 0.35, -12), "shime": (-16.4, 0.3, -14), "nagado": (-19.4, -0.05, -12), "odaiko": (-7.4, 0, -12), "kara": (-8.9, -0.35, -14), "hyoshigi": (-10.7, 0.2, -9), "fue": (-21.5, 0.15, -8), "strings": (-22.8, 0, -12)},
    "taiko_war": {"nagado1": (-4.0, -0.35, -11), "nagado2": (-6.9, 0.4, -11), "nagado3": (-8.9, 0.05, -10), "odaiko": (1.4, 0, -11), "shime": (-7.2, -0.55, -14), "kara": (-1.7, 0.55, -12), "low_str": (-4.5, 0, -14), "brass": (-4.4, 0, -9), "choir": (-8.5, 0, -6), "fue": (-15.8, 0.1, -7)},
    "temple_dread": {"drone": (-2.9, 0, None), "cluster": (-6.6, 0, -9), "bell": (0.7, -0.15, -4), "moku": (1.1, 0.3, -6), "chant": (-6.9, -0.2, -2), "shaku": (-5.0, 0.1, -4), "heart": (-4.4, 0, -12), "odaiko": (2.2, 0, -8), "sho": (-6.6, 0, -5)},
    "festival_triumph": {"nagado": (0.8, -0.25, -12), "nagado2": (1.8, 0.4, -12), "odaiko": (6.1, 0, -12), "shime": (-0.4, 0.4, -14), "kane": (-1.7, -0.45, -12), "sham": (9.2, -0.3, -14), "fue": (-5.0, 0.1, -9), "shaku": (-2.9, 0.1, -8), "brass": (2.9, 0, -10), "strings": (0.1, 0, -10), "choir": (3.7, 0, -7)},
}


def plan_cue(cue: str, dur: float, seed: int = 0) -> dict:
    if cue == "silence":
        return {}
    return PLANS[cue](float(dur), _seed(cue, seed))


def melodic_notes(plan: dict) -> list[int]:
    """Every written pitch in a plan (melody, chords, bells), for the pitch-set tests."""
    out = []
    for part, evs in plan.items():
        for e in evs:
            if "m" in e: out.append(int(e["m"]))
            out += [int(m) for m in e.get("ms", [])]
    return out


# ============================================================================ rendering

def _render_part(cue: str, part: str, evs: list[dict], n: int, rng) -> np.ndarray:
    buf = np.zeros((n, 2), np.float32)
    if not evs:
        return buf
    pan = MIX[cue][part][1]
    p = part.rstrip("0123456789")
    if p in ("sham", "koto", "koto_mel"):
        kind = "koto" if p.startswith("koto") else "shamisen"
        mono = np.zeros(n)
        for e in evs:
            x = string_note(kind, e["m"], e["vel"], rng, e.get("dur", 1.5), e.get("bend"))
            _place(mono, x, e["t"])
        mono = body(mono, kind, 0.55 if kind == "koto" else 0.5)
        st = _pan(mono, pan)
        far = 1 if pan < 0 else 0                                          # a little width: the far side 0.7 ms late
        d = int(0.0007 * SR)
        st[d:, far] = st[:-d, far].copy(); st[:d, far] = 0
        return st
    if p in ("shaku", "fue"):
        mono = np.zeros(n)
        for e in evs:
            x = flute(e["m"], e["dur"], e["vel"], rng, "shakuhachi" if p == "shaku" else "fue", e.get("scoop", 0.0), e.get("fall", 0.0),
                      muraiki=bool(e.get("muraiki")), slide_from=e.get("slide"), breathy=1.25 if cue == "temple_dread" else 1.0)
            _place(mono, x, e["t"])
        return _pan(mono, pan)
    if p in ("drone", "cluster"):
        for e in evs:
            _place(buf, drone(e["ms"], e["dur"], e["vel"], rng, 380 if p == "drone" else 650), e["t"])
        return buf
    if p == "sho":
        for e in evs:
            _place(buf, sho(e["ms"], e["dur"], e["vel"], rng), e["t"])
        return buf
    if p == "wind":
        for e in evs:
            _place(buf, wind(e["dur"], e["vel"], rng), e["t"])
        return buf
    if p in ("strings", "cello"):
        for e in evs:
            x = strings(e["ms"], e["dur"], e["vel"], rng, bright=1100 if p == "cello" else 2300, voices=2 if p == "cello" else 3,
                        spread=0.2 if p == "cello" else 0.85)
            _place(buf, x, e["t"])
        return buf
    if p == "brass":
        for e in evs:
            _place(buf, brass(e["ms"], e["dur"], e["vel"], rng), e["t"])
        return buf
    if p == "choir":
        for e in evs:
            _place(buf, choir(e["ms"], e["dur"], e["vel"], rng, e.get("vowel", "o")), e["t"])
        return buf
    if p == "low_str":                                                  # short bowed 8ths (spiccato-ish)
        mono = np.zeros(n)
        for e in evs:
            ln = int(0.26 * SR); t = _t(ln)
            s = _blep_saw(hz(e["m"]) * 2 ** (rng.uniform(-5, 5) / 1200), ln, rng.random()) + 0.7 * _blep_saw(hz(e["m"]) * 1.003, ln, rng.random())
            env = np.minimum(1, t / 0.012) * np.exp(-t / 0.09)
            _place(mono, s * env * e["vel"], e["t"])
        mono = _filt(_filt(mono, "lp", 1300), "hp", 50)
        return _pan(mono, pan) + 0.0
    if p in ("nagado", "odaiko", "shime", "heart"):
        kind = {"heart": "nagado"}.get(p, p)
        mono = np.zeros(n)
        for e in evs:
            x = drum(kind, e["vel"], rng, drum_pitch(cue, kind))
            if p == "heart":
                x = _filt(x, "lp", 500)
            _place(mono, x, e["t"])
        return _pan(mono, pan)
    if p in ("kara", "hyoshigi", "moku"):
        kind = {"moku": "mokugyo"}.get(p, p)
        mono = np.zeros(n)
        for e in evs:
            _place(mono, wood(kind, e["vel"], rng), e["t"])
        return _pan(mono, pan)
    if p == "kane":
        mono = np.zeros(n)
        for e in evs:
            _place(mono, _kane(int(rng.integers(4))) * e["vel"], e["t"])
        return _pan(mono, pan)
    if p in ("bell", "rin"):
        for e in evs:
            x = bell(e["m"], 18.0 if p == "bell" else 8.0, e["vel"], rng, "bonsho" if p == "bell" else "rin")
            _place(buf, _pan(x, pan), e["t"])
        return buf
    if p == "chant":
        for e in evs:
            _place(buf, _pan(chant(e["m"], e["dur"], e["vel"], rng), pan), e["t"])
        return buf
    raise KeyError(part)


def render_cue(cue: str, dur: float, seed: int = 0) -> np.ndarray:
    """Stereo bed of `dur` seconds plus TAIL_S of tail (like music.render_cue)."""
    n = int(dur * SR) + int(TAIL_S * SR)
    if cue == "silence":
        return np.zeros((n, 2), np.float32)
    plan = plan_cue(cue, dur, seed)
    rng = _seed(cue, seed, 1)
    dry = np.zeros((n, 2), np.float32); send = np.zeros((n, 2), np.float32)
    for part in MIX[cue]:
        x = _render_part(cue, part, plan.get(part, []), n, rng)
        g, _p, s = MIX[cue][part]
        dry += x * D.db(g)
        if s is not None:
            send += x * D.db(g + s)
    wet = reverb(send, CUES[cue]["rt"], seed=7 + len(cue))
    y = dry + wet * 2.2
    y = _filt(y, "hp", 30, 2)
    y = D.biquad(y, "lowshelf", 100, -3.0, 0.7).astype(np.float64)    # sub weight that K-weighting does not see
    y = _peak(y, 3200, -1.5, 0.7)                                    # keep the 2-4 kHz region clear for the voices
    _string_note.cache_clear()
    return y.astype(np.float32)


# ============================================================================ level: K-weighted (BS.1770) so cues sit at equal loudness

_K1 = ([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585])
_K2 = ([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621])


def kweighted_db(x: np.ndarray) -> float:
    """Ungated mean-square K-weighted level (dB, ~LUFS for steady material), stereo."""
    y = sg.lfilter(*_K2, sg.lfilter(*_K1, np.asarray(x, np.float64), axis=0), axis=0)
    ms = float((y ** 2).mean(axis=0).sum()) if y.ndim == 2 else float((y ** 2).mean())
    return 10 * math.log10(ms + 1e-20) - 0.691


REF_K_DB = -25.0    # K-weighted level of the new cues at target_rms_db -26 (old cues measure -25.5 .. -23.8 there; the new score is denser)


def normalise(bed: np.ndarray, cue: str, target_rms_db: float = -26.0) -> np.ndarray:
    """Level a rendered section: equal K-weighted loudness across the new cues (+ each cue's trim), anchored so the new cues
    sit where the old ones sat for the duck curve (target_rms_db -26 -> about -24 K-weighted)."""
    if cue == "silence" or len(bed) == 0:
        return bed * 0.0
    k = kweighted_db(bed)
    if k < -90:
        return bed
    goal = REF_K_DB + (target_rms_db + 26.0) + CUES[cue]["trim_db"]
    return (bed * D.db(goal - k)).astype(np.float32)
