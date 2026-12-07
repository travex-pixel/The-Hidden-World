"""Reddit Anime soundtrack: dialogue lanes + original synthesized SFX + a sparse, ducked score, mastered to about -15 LUFS / <= -1 dBTP.

Everything here is generated (numpy/scipy DSP from ``copycat.sfx`` and the taiko/koto/brass models in ``copycat.score_jp``):
there are no samples and no third-party music. Every cue is placed from the SAME word times and cut points the picture uses
(``scenes.<episode>.Context``), so sound and picture cannot drift apart.

    python -m copycat.reddit_anime.audio <episode>      -> generated/audio/{dialogue,sfx,music}.wav + mix.wav + mix_report.json
"""
from __future__ import annotations

import argparse
import importlib
import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import ndimage

from copycat import audio_drama as AD
from copycat import score_jp as J
from copycat import sfx as D
from copycat.sfx import SR

from .episode import FPS, Episode

MIX_TARGET_LUFS = -15.0          # middle of the requested -14..-16 band
MUSIC_UNDER_SPEECH_DB = -11.0    # extra duck while anyone is talking
ROOM_DB = -44.0


# ------------------------------------------------------------------------------------------------ small helpers

def place(buf: np.ndarray, x: np.ndarray, at: float, gain_db: float = 0.0, p: float = 0.0):
    """Add mono or stereo x into stereo buf at time `at` (s)."""
    if x.ndim == 1:
        x = D.pan(x.astype(np.float32), p)
    s = int(round(at * SR))
    if s < 0:
        x, s = x[-s:], 0
    e = min(len(buf), s + len(x))
    if e > s:
        buf[s:e] += x[: e - s] * D.db(gain_db)


def norm(x: np.ndarray, peak=0.9) -> np.ndarray:
    return D.normalise_peak(x, peak)


def env_follow(x: np.ndarray, att=0.03, rel=0.25) -> np.ndarray:
    """Peak-ish envelope of a mono signal (for ducking)."""
    a = np.abs(x)
    a = ndimage.maximum_filter1d(a, int(0.02 * SR))
    a = ndimage.uniform_filter1d(a, int(att * SR))
    # release: running max with exponential decay, approximated by a long one-sided max + smoothing
    a = ndimage.maximum_filter1d(a, int(rel * SR), origin=-(int(rel * SR) // 2) + 1)
    return ndimage.uniform_filter1d(a, int(0.06 * SR))


# ------------------------------------------------------------------------------------------------ original SFX

def crunch(seed=41) -> np.ndarray:
    """A bite into a crisp baked-potato skin: a cluster of tiny dry fractures + a soft low 'chomp' body."""
    rg = np.random.default_rng(seed)
    dur = 0.42
    y = np.zeros(int(dur * SR), np.float32)
    t = 0.0
    while t < 0.26:
        ln = int(rg.uniform(0.004, 0.018) * SR)
        b = D.bp(rg.standard_normal(ln).astype(np.float32), rg.uniform(900, 2200), rg.uniform(4000, 9000))
        b *= np.exp(-np.arange(ln) / (ln * 0.25)).astype(np.float32)
        s = int(t * SR)
        y[s:s + ln] += b[: len(y[s:s + ln])] * rg.uniform(0.4, 1.0) * (1 - t / 0.32)
        t += rg.uniform(0.006, 0.03)
    tt = D.tt(dur)
    chomp = D.lp(D.mono_noise(dur, seed + 1), 420) * np.exp(-tt / 0.06) * 2.2
    thump = np.sin(2 * np.pi * (120 + 60 * np.exp(-tt / 0.02)) * tt) * np.exp(-tt / 0.05) * 0.5
    return D.haas(norm((y + chomp + thump).astype(np.float32)), 4)


def pop(f0=880.0, seed=0) -> np.ndarray:
    """Message bubble 'pop': a short upward blip."""
    dur = 0.13
    t = D.tt(dur)
    f = f0 * (1 + 0.6 * (1 - np.exp(-t / 0.02)))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035)
    y[:24] *= np.linspace(0, 1, 24)
    return norm(y.astype(np.float32), 0.7)


def ding(f0=1760.0) -> np.ndarray:
    """Sparkle 'ting' (inharmonic, bright)."""
    y = D._metal([f0, f0 * 2.76, f0 * 5.4], [0.5, 0.25, 0.1], 0.9, [1, 0.35, 0.12], 3)
    y[:24] *= np.linspace(0, 1, 24)
    return D.add_reverb(norm(y, 0.6), 1.2, -10, 0, 12, 9000, 5, tail=False)


def scratch(seed=51) -> np.ndarray:
    """Record-scratch freeze: a fast back-and-forth band-passed noise sweep."""
    dur = 0.34
    t = D.tt(dur)
    n = D.mono_noise(dur, seed)
    fc = 900 + 2600 * np.abs(np.sin(2 * np.pi * 4.2 * t))
    lo = D.bp(n, 600, 1800)
    hi = D.bp(n, 1800, 5200)
    w = ((fc - 900) / 2600).astype(np.float32)
    y = (lo * (1 - w) + hi * w) * np.exp(-t / 0.18)
    return D.haas(norm(D.fade(y.astype(np.float32), 0.004, 0.05)), 5)


def gliss_down(dur=0.95) -> np.ndarray:
    """Sad trombone-ish descending gliss (original): a buzzy saw falling a fifth, with wah."""
    t = D.tt(dur)
    f = 233.0 * 2 ** (-(t / dur) * 7 / 12)
    ph = np.cumsum(f) / SR
    saw = 2 * (ph % 1.0) - 1
    y = D.lp(saw.astype(np.float32), 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 5.5 * t))
    y = y * np.minimum(1, t / 0.04) * np.exp(-np.maximum(t - dur * 0.7, 0) / 0.12)
    return D.add_reverb(norm(y.astype(np.float32), 0.7), 1.0, -14, 0, 10, 4000, 6, tail=False)


def tiny_drip() -> np.ndarray:
    """Sweat-drop 'plip'."""
    dur = 0.12
    t = D.tt(dur)
    f = 1300 * np.exp(-t / 0.05) + 500
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.03)
    return norm(y.astype(np.float32), 0.5)


def room_tone(dur: float, seed=61) -> np.ndarray:
    """Quiet dining-room air: pink-ish noise, low-passed, with a slow fridge-hum floor."""
    n = D.mono_noise(dur, seed)
    pink = D.lp(n, 600) * 0.6 + D.lp(n, 2500) * 0.15
    t = D.tt(dur)
    hum = 0.05 * np.sin(2 * np.pi * 60 * t) + 0.02 * np.sin(2 * np.pi * 120 * t)
    return D.haas(norm((pink + hum).astype(np.float32), 0.5), 13)


def taiko(kind: str, vel: float, seed: int = 0) -> np.ndarray:
    return J.drum(kind, vel, np.random.default_rng(seed))


def victory_sting(seed=71) -> np.ndarray:
    """Original 'result screen' sting: odaiko + nagado roll-off, a bright brass+strings G major-pentatonic chord, a gong."""
    rg = np.random.default_rng(seed)
    dur = 4.2
    out = np.zeros((int(dur * SR) + SR, 2), np.float32)
    for i, (k, at, v) in enumerate([("nagado", 0.0, 0.7), ("nagado", 0.12, 0.8), ("odaiko", 0.25, 1.0)]):
        place(out, taiko(k, v, seed + i), at, 0, (-0.25, 0.25, 0.0)[i])
    ch = [55, 62, 67, 71, 74]                      # G major (yo pentatonic colour), voiced wide
    br = J.brass(ch[:3], 2.2, 0.9, rg, swell=0.15)
    st = J.strings(ch[1:], 2.6, 0.8, rg, bright=3600, attack=0.05, release=1.2)
    place(out, br.astype(np.float32), 0.25, -2)
    place(out, st.astype(np.float32), 0.25, -4)
    place(out, J._kane(1), 0.25, -8)
    out = J.reverb(out, 2.4)
    return norm(out[: int(dur * SR)].astype(np.float32), 0.9)


def pluck_bed(dur: float, seed=81) -> np.ndarray:
    """Comic 'sneaky confidence' bed (original): staccato koto plucks in G yo, 112 bpm, root-fifth bounce + a little run."""
    rg = np.random.default_rng(seed)
    bpm = 112
    beat = 60 / bpm
    out = np.zeros((int((dur + 2) * SR), 2), np.float32)
    bass = [43, 50, 43, 50, 45, 52, 47, 50]            # G D G D A E B D (low)
    top = [67, 69, 71, 74, 76, 74, 71, 69]
    i = 0
    t = 0.0
    while t < dur:
        m = bass[i % len(bass)]
        place(out, J.string_note("koto", m, 0.75, rg, 0.35), t, -3, -0.2)
        if i % 2 == 1:
            place(out, J.string_note("koto", top[(i // 2) % len(top)], 0.55, rg, 0.25), t + beat / 2, -9, 0.3)
        if i % 8 == 7:
            for k, mm in enumerate([74, 76, 79]):
                place(out, J.string_note("koto", mm, 0.5, rg, 0.2), t + beat * (0.25 + 0.25 * k), -11, 0.35)
        i += 1
        t += beat
    out = out * 0.8 + J.reverb(out, 1.4) * 0.35
    return out[: int(dur * SR)].astype(np.float32)


def cue(name: str, dur: float, seed=0) -> np.ndarray:
    x = J.render_cue(name, dur, seed)
    return x


def clink() -> np.ndarray:
    """Cutlery on china."""
    return (D._metal([2900, 4400, 6900], [0.18, 0.12, 0.06], 0.4, [1, .5, .3], 9) * 0.6).astype(np.float32)


def wobble() -> np.ndarray:
    """Tiny embarrassed 'wobble' (comic vibrato blip)."""
    t = D.tt(0.35)
    f = 520 * (1 + 0.06 * np.sin(2 * np.pi * 14 * t))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.15)
    y[:48] *= np.linspace(0, 1, 48)
    return norm(y.astype(np.float32), 0.5)


def sting(seed=91) -> np.ndarray:
    """Dramatic 'dun!' sting: low brass stab + taiko + a dissonant high string hit."""
    rg = np.random.default_rng(seed)
    out = np.zeros((int(1.6 * SR), 2), np.float32)
    place(out, taiko("odaiko", 0.8, seed), 0.0, -2)
    place(out, J.brass([38, 45, 49], 0.6, 0.9, rg, swell=0.02).astype(np.float32), 0.0, -4)
    place(out, J.strings([73, 74, 80], 0.5, 0.7, rg, bright=5000, attack=0.01, release=0.6).astype(np.float32), 0.0, -9)
    return norm(J.reverb(out, 1.6)[: len(out)].astype(np.float32), 0.9)


def rumble(dur: float, seed=93) -> np.ndarray:
    """Sub-heavy menace rumble that swells (villain presence)."""
    t = D.tt(dur)
    n = D.lp(D.mono_noise(dur, seed), 140) * 1.6 + D.lp(D.mono_noise(dur, seed + 1), 400) * 0.3
    sub = np.sin(2 * np.pi * 41 * t) * 0.4
    env = np.minimum(1, t / (dur * 0.6)) * np.minimum(1, (dur - t) / 0.3)
    return D.haas(norm(((n + sub) * env).astype(np.float32), 0.8), 9)


def power_charge(dur: float, seed=95) -> np.ndarray:
    """Anime power-up charge: rising riser + rumble + a crackling energy layer that densifies."""
    rs = D.riser(dur, seed)
    ru = rumble(dur, seed + 1)
    rg = np.random.default_rng(seed + 2)
    cr = np.zeros(int(dur * SR), np.float32)
    t = 0.0
    while t < dur - 0.02:
        ln = int(rg.uniform(0.002, 0.008) * SR)
        b = D.bp(rg.standard_normal(ln).astype(np.float32), 2000, 9000) * np.exp(-np.arange(ln) / (ln * 0.3)).astype(np.float32)
        s0 = int(t * SR)
        cr[s0:s0 + ln] += b[: len(cr[s0:s0 + ln])] * (t / dur)
        t += rg.uniform(0.004, 0.05) * (1.2 - t / dur)
    x = rs[: len(ru)] * 0.8 + ru[: len(rs)] * 0.9
    x[: len(cr)] += D.pan(cr, 0.0)[: len(x)] * 0.5
    return norm(x.astype(np.float32), 0.9)


def _v1_plan(ctx, scene, cut) -> dict:
    """The V1 (potato-001) sound plan, kept verbatim so V1 re-renders identically."""
    S, w = ctx.S, ctx.w
    sfx = []
    P = lambda x, at, g=0.0, p=0.0: sfx.append((x, at, g, p))
    P(taiko("odaiko", 0.9, 1), 0.0, -6)
    P(D.whoosh(0.5, 3), cut["vs"] - 0.32, -10)
    P(taiko("nagado", 0.8, 2), cut["vs"], -8)
    P(taiko("odaiko", 1.0, 3), cut["reveal"], -7)
    P(D.bass_drop(2.0, 5), cut["reveal"], -11)
    P(ding(), w("s02", "love"), -16, 0.3)
    P(D.whoosh(0.55, 7), ctx.we("s03", "this") - 0.12, -9)
    P(clink(), cut["pot_table"] + 0.18, -20, 0.2)
    s0, s1 = w("s05", 1), ctx.we("s05", 1)
    for i in range(3):
        P(taiko("shime", 0.6 + 0.15 * i, 10 + i), s0 + (s1 - s0) * i / 3, -12)
    P(D.bass_drop(1.4, 13), s1 + 0.05, -16)
    P(scratch(), cut["freeze"] - 0.04, -8)
    P(gliss_down(), w("s07", 3), -13)
    P(taiko("odaiko", 0.7, 20), cut["dad_close"], -9)
    P(taiko("nagado", 0.9, 21), w("s08", "potato"), -8)
    P(D.whoosh(0.4, 22), cut["panic"] - 0.25, -8)
    P(taiko("nagado", 0.9, 23), cut["panic"], -7)
    P(crunch(), w("s10", "bite"), -5)
    P(D.bass_drop(1.6, 24), w("s10", "bite"), -12)
    P(tiny_drip(), S["s11"]["audio_end"] + 0.1, -18, -0.3)
    for i, ww in enumerate(S["s12"]["words"][:4]):
        P(taiko("odaiko" if i % 2 == 0 else "nagado", 0.75 + 0.08 * i, 30 + i), ww["start"], -14 + i)
    P(D.card_boom(3.0, 34), S["s12"]["words"][3]["start"] + 0.05, -13)
    for i, (sid, word, mine, _t) in enumerate(scene.CHAT):
        P(pop(1050 if mine else 820, i), w(sid, word), -14, 0.2 if mine else -0.2)
    P(D.stamp_thunk(), w("s14", "failed"), -4)
    P(victory_sting(), cut["boss_card"], -9)
    music = [
        ("taiko_war", 0.0, cut["boy_think"], -1.0, 0.05),
        ("pluck", cut["boy_think"], cut["girl_close"], -4.0, 0.03),
        ("temple_dread", cut["freeze"] + 0.3, cut["panic"], -2.0, 0.25),
        ("shamisen_chase", cut["panic"], cut["dad_listen"], -5.0, 0.02),
        ("koto_grief", cut["phone"], cut["failed"], -6.0, 0.2),
    ]
    rooms = [(cut["boy_think"], cut["panic"]), (cut["dad_listen"], cut["phone"])]
    dead = [(S["s12"]["start"] + 0.04, S["s12"]["words"][0]["start"] - 0.03)]
    return {"sfx": sfx, "music": music, "rooms": rooms, "dead_air": dead}


# ------------------------------------------------------------------------------------------------ build

def build(ep: Episode, verbose=True) -> dict:
    man = json.loads((ep.gen / "render_manifest.json").read_text())
    scene = importlib.import_module(f"copycat.reddit_anime.scenes.{ep.id.replace('-', '_')}")
    ctx = scene.Context(ep, man, None)
    S, w = ctx.S, ctx.w
    total = man["duration"]
    N = int(round(total * SR))
    cut = {name: f0 / FPS for f0, name in ctx.cuts}

    # ---------------------------------------------------------------- dialogue lane (+ a touch of room on on-screen voices)
    dlg = np.zeros((N, 2), np.float32)
    dmono = np.zeros(N, np.float32)
    for s in man["shots"]:
        x, sr = sf.read(str(ep.root / s["clip"]), dtype="float32")
        assert sr == SR
        if x.ndim > 1:
            x = x.mean(1)
        a = int(round(s["audio_start"] * SR))
        e = min(N, a + len(x))
        dmono[a:e] += x[: e - a]
        p = {"boy": -0.06, "girl": 0.06, "dad": 0.0, "mum": 0.18, "narrator": 0.0}.get(s["speaker"], 0.0)
        y = D.pan(x, p)
        if s["speaker"] in ("boy", "girl", "dad", "mum"):
            y = y + D.add_reverb(y, 0.45, -24, -200, 6, 5000, 9, tail=False)[: len(y)] * 1.0
        if s["speaker"] == "mum":
            y = D.lp(y, 5200)                          # off-screen: a little duller
        place(dlg, y, s["audio_start"])

    # ---------------------------------------------------------------- plan: the episode's own sound_plan, else the V1 plan
    import sys
    plan_d = scene.sound_plan(ctx, sys.modules[__name__]) if hasattr(scene, "sound_plan") else _v1_plan(ctx, scene, cut)

    # ---------------------------------------------------------------- SFX lane
    fxb = np.zeros((N + SR * 5, 2), np.float32)
    for x, at, g, p in plan_d["sfx"]:
        place(fxb, x, at, g, p)
    fxb = fxb[:N]

    # ---------------------------------------------------------------- room tone under the dinner scenes (not the boss arena)
    room = np.zeros((N, 2), np.float32)
    rt = room_tone(total)
    for a, b in plan_d["rooms"]:
        seg = rt[int(a * SR):int(b * SR)].copy()
        seg = D.fade(seg, 0.05, 0.05)
        place(room, seg, a, ROOM_DB + 20)
    room *= D.db(-20)

    # ---------------------------------------------------------------- music: sparse, sectioned, hard comic drops
    mus = np.zeros((N + SR * 6, 2), np.float32)
    plan = plan_d["music"]
    for name, a, b, g, fin in plan:
        dur = b - a
        x = pluck_bed(dur) if name == "pluck" else cue(name, dur, 3)[: int(dur * SR)]
        x = D.fade(x.astype(np.float32), fin, 0.03 if name in ("pluck", "shamisen_chase") else 0.35)
        lv = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)          # RMS level of the section
        place(mus, x * D.db(-23 - lv + g), a)
    mus = mus[:N]

    # ---------------------------------------------------------------- duck music + room under speech
    env = env_follow(dmono)
    env = env / (env.max() + 1e-9)
    duck = D.db(MUSIC_UNDER_SPEECH_DB * np.clip(env * 4, 0, 1)).astype(np.float32)[:, None]
    mus *= duck
    room *= np.sqrt(duck)

    # ---------------------------------------------------------------- mix + master
    stems = {"dialogue": dlg, "sfx": fxb, "music": mus, "room": room}
    gains = {"dialogue": 0.0, "sfx": -1.5, "music": 1.0, "room": 6.0}
    mix = sum(stems[k] * D.db(gains[k]) for k in stems)
    # dead air (e.g. before the shout): guarantee real silence, no tails, with a 40 ms ramp into it
    dead = 0
    for ta, tb in plan_d["dead_air"]:
        a, b = int(ta * SR), int(tb * SR)
        ramp = np.linspace(1, 0, int(0.04 * SR))[:, None]
        mix[a - len(ramp):a] *= ramp
        mix[a:b] = 0.0
        dead += b - a
    gen = ep.gen / "audio"
    gen.mkdir(parents=True, exist_ok=True)
    for k, x in stems.items():
        AD.write_wav(gen / f"{k}.wav", x.astype(np.float32))
    pre = AD.true_peak_limit(mix.astype(np.float32), -3.0)
    AD.write_wav(gen / "premaster.wav", pre)
    m = AD.loudnorm_two_pass(gen / "premaster.wav", gen / "mix.wav", offset_db=MIX_TARGET_LUFS - AD.LOUD_I)
    rep = {"target_lufs": MIX_TARGET_LUFS, "loudnorm": m, "verify": verify(gen / "mix.wav"), "gains_db": gains,
           "music_plan": [(n, round(a, 3), round(b, 3)) for n, a, b, *_ in plan],
           "dead_air_s": round(dead / SR, 3)}
    (gen / "mix_report.json").write_text(json.dumps(rep, indent=2))
    if verbose:
        print(json.dumps(rep["verify"], indent=2))
    return rep


def verify(path: Path) -> dict:
    """Integrated loudness + true peak with ffmpeg's ebur128 (independent of the loudnorm measurement)."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    err = p.stderr
    tail = err[err.rindex("Summary:"):]
    import re
    I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1))
    LRA = float(re.search(r"LRA:\s+(-?[\d.]+) LU", tail).group(1))
    TP = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))
    return {"integrated_lufs": I, "lra_lu": LRA, "true_peak_dbtp": TP}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    a = ap.parse_args(argv)
    build(Episode(a.episode))


if __name__ == "__main__":
    main()
