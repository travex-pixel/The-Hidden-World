"""Part 3 sound design: opt-in for scripts with top-level `"beast": true` (CONTRACT section 24). Without the flag nothing changes.

audio_drama calls, for beast scripts only:
    plan(tl_beats, sfx_events, card_starts, hits)        -> (events, music_gates)
    render(events, total, speech_peak, seed, speech)      -> stereo sfx bus (added to the existing sfx bus)
    music_gain(gates, total)                              -> per-sample music multiplier (drops, the hush before the moment)
    spectral_duck(music, tl_beats, regs)                  -> music with the speech band and the sub cleared under dialogue
    duck_dips(tl_beats, regs)                             -> deeper broadband ducks under whisper / low lines (replaces registers')
    strip(sfx_events)                                     -> the Part 1-2 events the beast design replaces (odometer roll, card boom)

Counter events (the same rows timing.json exports as "counters", kind tick | flip | moment):
    tick    a RISER_S riser that ends on the landing, then a tuned taiko hit + bell shimmer on the landing
    flip    the same plus a hyoshigi clack (the kabuki reveal cue) and a cloth/blade swish
    moment  a riser that ends HUSH_S before the landing, HUSH_S of near-silence (music down HUSH_DB, no riser), then the big
            hit: odaiko + three nagado in unison + temple bell + sub drop + a long shimmer, in the hall.  The moment lands
            MOMENT_AFTER_S after its line ends (sfx.plan_events `odo["moment_after"]`) so the hush is speech-free.
Beat field `"music_hit"`: "drop" = the music is cut (40 ms) for that beat and returns over DROP_RETURN_S after it;
                          "slam" = an odaiko hit lands on the beat's start.
Chapter cards: a whoosh that peaks on the card + a soft odaiko (replaces card_boom).
Risers and shimmers duck SPEECH_DUCK_DB under dialogue; hits keep their attack.
"""
from __future__ import annotations
import math
import numpy as np
from scipy import signal as sg
from copycat import sfx as D, score_jp as J
from copycat.sfx import SR

RISER_S = 1.0
MOMENT_RISER_S = 1.2
HUSH_S, HUSH_DB = 0.5, 32.0
MOMENT_AFTER_S = 0.6
DROP_FADE_S, DROP_RETURN_S = 0.04, 0.35
SPEECH_DUCK_DB = -9.0
# peak level relative to the loudest speech peak (dB)
REL_DB = {"riser": -13.0, "tick": -5.0, "flip": -4.5, "moment": -2.5, "slam": -5.0, "card_whoosh": -12.0, "card_hit": -9.0}
DUCK_EXTRA_DB = {"whisper": 9.0, "low": 5.0}          # registers.py: 6 / 3
DUCK_LEAD_S, DUCK_TAIL_S = 0.15, 0.25
# spectral duck under speech: (low < 120 Hz, presence 1.5-4.5 kHz) extra cut in dB, by register
SPEC_DUCK = {"default": (4.0, 4.0), "whisper": (6.0, 7.0), "low": (5.0, 5.5)}
LOW_HZ, PRES_HZ = 120.0, (1500.0, 4500.0)
DRUM_KEY = "festival_triumph"      # tuning of the sound-design drums (G): neutral against every cue


def enabled(script: dict) -> bool:
    return script.get("beast") is True


# ============================================================================ sounds (stereo, peak 1.0)

def _hall(x: np.ndarray, rt: float, wet: float) -> np.ndarray:
    x = D.to_stereo(x).astype(np.float64)
    y = x + J.reverb(np.concatenate([x, np.zeros((int(rt * SR), 2))]), rt)[: len(x)] * wet
    k = int(0.6 * SR)                                     # the buffer ends inside the tail: fade it, never a click
    y[-k:] *= (np.cos(np.linspace(0, np.pi / 2, k)) ** 2)[:, None]
    return y


def _norm(x):
    return (x / (np.max(np.abs(x)) + 1e-12)).astype(np.float32)


def riser(dur: float = RISER_S, seed: int = 0) -> np.ndarray:
    """Shime-daiko roll accelerating into the hit + a rising air sweep + a reversed bell swell; ends at full level."""
    rng = np.random.default_rng([seed, 41])
    n = int(dur * SR); t = np.arange(n) / SR; x = t / dur
    out = np.zeros((n, 2))
    tm, k = 0.0, 0
    while tm < dur - 0.02:                                   # rate 7 -> 30 hits/s, crescendo
        r = 7 + 23 * (tm / dur) ** 1.6
        h = J.drum("shime", 0.25 + 0.7 * (tm / dur) ** 1.3, rng, J.drum_pitch(DRUM_KEY, "shime"))
        J._place(out, J._pan(h, -0.3 if k % 2 else 0.3), tm)
        tm += 1.0 / r; k += 1
    nz = rng.standard_normal((n, 2))
    bands = [J._filt(nz, "bp", [f0 / 1.5, f0 * 1.5]) for f0 in (500, 1100, 2400, 5000)]
    sweep = np.zeros((n, 2))
    for i, b in enumerate(bands):
        c = (i + 0.5) / 4
        sweep += b * np.exp(-((x - c) ** 2) / (2 * 0.16 ** 2))[:, None]
    sweep *= (x ** 2.2)[:, None]
    bl = J.bell(76, dur + 1.5, 1.0, rng, "rin")[::-1][-n:]                # reversed singing bowl (E5)
    rev = J._pan(bl * x ** 1.5, 0.0)
    y = _norm(out) * 0.8 + _norm(sweep) * 0.45 + _norm(rev) * 0.35
    y[-int(0.004 * SR):] *= np.linspace(1, 0.3, int(0.004 * SR))[:, None]
    return _norm(y)


def _shimmer(dur: float, rng, size: float = 1.0) -> np.ndarray:
    """Small bells and a sparkle that bloom after the hit (rin cluster on G-D-A + high band noise)."""
    n = int(dur * SR); t = np.arange(n) / SR
    y = np.zeros((n, 2))
    for i, m in enumerate((79, 86, 93, 98)[: 3 + (size > 1)]):
        b = J.bell(m, dur, 0.6 if i else 0.8, rng, "rin") * np.exp(-t / (0.9 * size))
        J._place(y, J._pan(b, (-0.6, 0.6, -0.2, 0.3)[i]), 0.03 * i)
    sp = J._filt(rng.standard_normal((n, 2)), "bp", [5500, 11000]) * (np.exp(-((t - 0.35 * size) ** 2) / (2 * (0.3 * size) ** 2)))[:, None]
    return y + _norm(sp) * 0.18 * np.max(np.abs(y))


def hit(kind: str = "tick", seed: int = 0) -> np.ndarray:
    """tick: nagado ff + soft odaiko + shimmer.  flip: + hyoshigi clack + swish.  moment: the big one."""
    rng = np.random.default_rng([seed, 43, len(kind)])
    big = kind == "moment"
    ln = 4.5 if big else 2.2
    n = int(ln * SR)
    y = np.zeros((n, 2))
    pit = lambda k: J.drum_pitch(DRUM_KEY, k)
    if big:
        J._place(y, J._pan(J.drum("odaiko", 1.0, rng, pit("odaiko")), 0.0) * 1.0, 0.0)
        for p in (-0.5, 0.0, 0.5):
            J._place(y, J._pan(J.drum("nagado", 1.0, rng, pit("nagado")), p) * 0.6, abs(rng.normal(0, 0.004)))
        J._place(y, J._pan(J.bell(55, ln, 1.0, rng, "bonsho"), 0.0) * 0.5, 0.0)
        tt = np.arange(int(1.6 * SR)) / SR
        sub = np.sin(2 * np.pi * np.cumsum(30 + 26 * np.exp(-tt / 0.35)) / SR) * np.exp(-tt / 0.6)
        J._place(y, J._pan(sub, 0.0) * 0.7, 0.0)
        J._place(y, _shimmer(3.4, rng, 1.6) * 0.45, 0.05)
        y = _hall(y, 3.6, 0.55)
    else:
        J._place(y, J._pan(J.drum("nagado", 1.0, rng, pit("nagado")), 0.0), 0.0)
        J._place(y, J._pan(J.drum("odaiko", 0.6, rng, pit("odaiko")), 0.0) * 0.5, 0.0)
        J._place(y, _shimmer(1.8, rng) * 0.35, 0.04)
        if kind == "flip":
            J._place(y, J._pan(J.wood("hyoshigi", 1.0, rng), 0.15) * 0.55, 0.0)
            J._place(y, D.whoosh(0.7, seed + 5)[: int(0.7 * SR)].astype(np.float64) * 0.3, 0.0)
        y = _hall(y, 2.2, 0.4)
    return _norm(y)


def slam(seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng([seed, 47])
    y = np.zeros((int(2.8 * SR), 2))
    J._place(y, J._pan(J.drum("odaiko", 1.0, rng, J.drum_pitch(DRUM_KEY, "odaiko")), 0.0), 0.0)
    J._place(y, J._pan(J.drum("nagado", 0.8, rng, J.drum_pitch(DRUM_KEY, "nagado")), 0.0) * 0.4, 0.0)
    return _norm(_hall(y, 2.8, 0.45))


def card_hit(seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng([seed, 53])
    y = np.zeros((int(2.4 * SR), 2))
    J._place(y, J._pan(J.drum("odaiko", 0.8, rng, J.drum_pitch(DRUM_KEY, "odaiko")), 0.0), 0.0)
    return _norm(_hall(y, 2.6, 0.5))


SOUNDS = {"riser": lambda e, s: riser(e["dur"], s), "tick": lambda e, s: hit("tick", s), "flip": lambda e, s: hit("flip", s),
          "moment": lambda e, s: hit("moment", s), "slam": lambda e, s: slam(s), "card_hit": lambda e, s: card_hit(s),
          "card_whoosh": lambda e, s: D.render("whoosh", seed=s)}


# ============================================================================ planning

def strip(events: list[dict]) -> list[dict]:
    """The Part 1-2 sfx events minus those the beast design replaces (the odometer roll and the card boom)."""
    return [e for e in events if e["name"] not in ("odometer_roll", "card_boom")]


def counter_kind(e: dict, beats_by_id: dict) -> str:
    c = (beats_by_id.get(e.get("beat")) or {}).get("counter") or {}
    return "flip" if c.get("flip") else ("moment" if e.get("big") else "tick")


def plan(tl_beats: list[dict], sfx_events: list[dict], card_starts: list[float], hits: dict[str, str]) -> tuple[list[dict], list[tuple]]:
    """Sound-design events [{name, start, dur, rel_db, duck}] and music gates [(kind, a, b)] (kind drop | hush)."""
    by_id = {b["id"]: b for b in tl_beats}
    ev, gates = [], []
    for e in sfx_events:
        if e["name"] != "odometer_roll":
            continue
        land = e["landing"]; kind = counter_kind(e, by_id)
        if kind == "moment":
            r0 = land - HUSH_S - MOMENT_RISER_S
            ev.append({"name": "riser", "start": r0, "dur": MOMENT_RISER_S, "rel_db": REL_DB["riser"] + 1.5, "duck": True})
            gates.append(("hush", land - HUSH_S, land))
        else:
            ev.append({"name": "riser", "start": land - RISER_S, "dur": RISER_S, "rel_db": REL_DB["riser"], "duck": True})
        ev.append({"name": kind, "start": land, "dur": None, "rel_db": REL_DB[kind], "duck": "tail", "beat": e.get("beat")})
    for b in tl_beats:
        h = hits.get(b["id"])
        if h == "slam":
            ev.append({"name": "slam", "start": b["start"], "dur": None, "rel_db": REL_DB["slam"], "duck": False, "beat": b["id"]})
        elif h == "drop":
            gates.append(("drop", b["start"], b["end"]))
    for c in card_starts:
        ev.append({"name": "card_whoosh", "start": c - D.WHOOSH_LEAD, "dur": None, "rel_db": REL_DB["card_whoosh"], "duck": False})
        ev.append({"name": "card_hit", "start": c, "dur": None, "rel_db": REL_DB["card_hit"], "duck": False})
    return sorted(ev, key=lambda e: e["start"]), gates


# ============================================================================ rendering / music processing

def _speech_gain(n: int, st: float, speech: list, after: float = 0.0) -> np.ndarray:
    g = np.ones(n, np.float32)
    for a, b in speech or []:
        a0, b0 = int((a - st) * SR), int((b - st) * SR)
        a0 = max(a0, int(after * SR))
        if b0 > 0 and a0 < n and b0 > a0:
            g[max(a0, 0):b0] = D.db(SPEECH_DUCK_DB)
    return D.ndimage_smooth(g, 25)


def render(events: list[dict], total: float, speech_peak: float, seed: int = 0, speech: list | None = None) -> np.ndarray:
    bus = np.zeros((int(total * SR) + 1, 2), np.float32)
    for i, e in enumerate(events):
        x = SOUNDS[e["name"]](e, seed + 11 * i).astype(np.float32)
        st = e["start"]
        if e.get("duck"):
            x = x * _speech_gain(len(x), st, speech, 0.15 if e["duck"] == "tail" else 0.0)[:, None]
        if st < 0:
            x = x[int(-st * SR):]; st = 0.0
        x = x * (speech_peak * D.db(e["rel_db"]))
        s = int(round(st * SR))
        if s >= len(bus):
            continue
        seg = x[: len(bus) - s]
        bus[s:s + len(seg)] += seg
    return bus


def music_gain(gates: list[tuple], total: float) -> np.ndarray:
    """Per-sample multiplier: 0 under a drop beat (40 ms out, DROP_RETURN_S back), -HUSH_DB for the hush (60 ms out, back
    with the hit in 0.25 s)."""
    n = int(total * SR) + 1
    t = np.arange(n) / SR
    g = np.ones(n, np.float32)
    for kind, a, b in gates:
        floor = 0.0 if kind == "drop" else D.db(-HUSH_DB)
        fo, back = (DROP_FADE_S, DROP_RETURN_S) if kind == "drop" else (0.06, 0.25)
        i0, i1 = max(0, int((a - fo) * SR)), min(n, int((b + back) * SR) + 1)
        if i1 > i0:
            g[i0:i1] = np.minimum(g[i0:i1], np.interp(t[i0:i1], [a - fo, a, b, b + back], [1.0, floor, floor, 1.0]))
    return g


def duck_dips(tl_beats: list[dict], regs: dict[str, str]) -> list[tuple[float, float, float]]:
    out = []
    for b in tl_beats:
        d = DUCK_EXTRA_DB.get(regs.get(b["id"], ""))
        if d:
            out.append((max(0.0, b["start"] - DUCK_LEAD_S), b["end"] + DUCK_TAIL_S, d))
    return out


def spectral_duck(mus: np.ndarray, tl_beats: list[dict], regs: dict[str, str], rate: int = 200) -> np.ndarray:
    """Under each line: the band below LOW_HZ and the 1.5-4.5 kHz speech-presence band step down (deeper for whisper / low),
    the rest of the music is untouched (bands split by subtraction, so with no speech the music is bit-for-bit the same)."""
    n = len(mus)
    m = int(n / SR * rate) + 2
    gl, gp = np.zeros(m), np.zeros(m)
    for b in tl_beats:
        dl, dp = SPEC_DUCK.get(regs.get(b["id"], ""), SPEC_DUCK["default"])
        a, e = int(max(0, b["start"] - 0.08) * rate), int((b["end"] + 0.15) * rate) + 1
        gl[a:e] = np.maximum(gl[a:e], dl); gp[a:e] = np.maximum(gp[a:e], dp)
    if not gl.any():
        return mus
    k = np.hanning(max(3, int(0.12 * rate))); k /= k.sum()
    gl, gp = np.convolve(gl, k, "same"), np.convolve(gp, k, "same")
    tt = np.arange(n) / SR; tc = np.arange(m) / rate
    gl = (10 ** (-np.interp(tt, tc, gl) / 20)).astype(np.float32)[:, None]
    gp = (10 ** (-np.interp(tt, tc, gp) / 20)).astype(np.float32)[:, None]
    x = mus.astype(np.float32)
    low = sg.sosfiltfilt(sg.butter(2, LOW_HZ, "lp", fs=SR, output="sos"), x, axis=0).astype(np.float32)   # zero-phase: the
    rest = x - low                                                                                          # splits add back
    pres = sg.sosfiltfilt(sg.butter(2, PRES_HZ, "bp", fs=SR, output="sos"), rest, axis=0).astype(np.float32)
    return (low * gl + pres * gp + (rest - pres)).astype(np.float32)
