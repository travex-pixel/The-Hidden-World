"""Voices for Reddit Anime episodes: audition, cast, per-line dry clips.

    python -m copycat.reddit_anime.voice audition <episode>      # one line per candidate voice, measured + ASR-checked
    python -m copycat.reddit_anime.voice cast <episode> role=<voice_id> ...   # pin picks into production.json
    python -m copycat.reddit_anime.voice synth <episode> [--piper]           # dry clips s01_narrator.wav ... + timing report

Reuses the Naruto engine's voice stack unchanged:
  * ``copycat.fish_audio.FishClient``  cached, validated Fish Audio TTS (proxy-injected key). This module REFUSES any model that
    is not a ``-free`` model, so it can never spend paid credit; the account credit is logged before and after.
  * ``copycat.cast_director.is_original_voice``  only original archetype voices (no character / actor / celebrity clones).
  * ``copycat.registers.VERIFIED_CUES``          bracket cues measured not to be read aloud; anything else is stripped.
  * ``copycat.audition.analyze``                 pitch / pace / dynamics measurements.
  * ``copycat.words`` NeMo-CTC aligner           every take is force-aligned to its caption; takes that do not say the line lose.
  * ``copycat.voicecast`` trim / level helpers   same edge trimming and speech-RMS levelling as the audio drama.
Offline fallback: Piper via ``pipeline.voices`` (approved, commercially usable voices only), flagged as placeholder.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from copycat import fish_audio as FA
from copycat import voicecast as VC
from copycat import words as W
from copycat.audition import analyze, M_SR, resample
from copycat.cast_director import is_original_voice
from copycat.registers import VERIFIED_CUES

from .episode import Episode, SR

CUE_RX = re.compile(r"\[([^\]]*)\]")


def clean_cues(text: str) -> tuple[str, list[str]]:
    """Keep only verified bracket cues; return (text, dropped cues)."""
    dropped = []

    def rep(m):
        c = m.group(1).strip().lower()
        if c in VERIFIED_CUES:
            return f"[{c}]"
        dropped.append(c)
        return ""
    return re.sub(r"\s+", " ", CUE_RX.sub(rep, text)).strip(), dropped


def free_client() -> FA.FishClient:
    if not FA.available():
        raise RuntimeError("Fish Audio key not available (proxy-injected key missing)")
    model = FA.model_name()
    if not FA.is_free(model):
        raise RuntimeError(f"refusing non-free Fish model {model!r}: this mode never spends paid credit")
    c = FA.FishClient(model=model, cache_dir=FA.CACHE_DIR / "reddit-anime")
    return c


def voice_meta(voice_id: str) -> dict:
    import requests
    r = requests.get(f"{FA.API}/model/{voice_id}", headers={"Authorization": f"Bearer {FA.api_key()}"}, timeout=40)
    r.raise_for_status()
    return r.json()


def decode48(path: Path, post_fx: str = "", max_pause_ms: int = 520) -> np.ndarray:
    """Decode to 48 kHz mono; internal pauses longer than max(700, max_pause_ms) are shortened to max_pause_ms (comedy edits
    want tighter pauses than drama: production.json lines.<sid>.max_pause_ms)."""
    x = FA.decode_pcm(path, SR)
    x = VC.compress_silences(x, SR, long_ms=min(700, max_pause_ms + 120), to_ms=max_pause_ms)
    x = VC.trim_edges(x, SR, keep=0.03)
    if post_fx:
        from copycat.audio_drama import _fx_pipe
        y = _fx_pipe(np.concatenate([x, np.zeros(int(0.6 * SR), np.float32)]), post_fx)
        r = VC._frame_rms(y, int(0.01 * SR))
        keep = np.where(r > 10 ** (-55 / 20))[0]
        x = y[: (keep[-1] + 1) * int(0.01 * SR)] if len(keep) else y
    return x.astype(np.float32)


def level(x: np.ndarray, gain_db: float = 0.0) -> np.ndarray:
    """Speech-RMS level to -20 dBFS (+ role gain), soft-saturate any peak above -1 dBFS."""
    x = x * VC.D.db(VC.TARGET_RMS_DB - VC.speech_rms_db(x, SR) + gain_db)
    pk = float(np.abs(x).max()) if len(x) else 0.0
    lim = 10 ** (-1.0 / 20)
    if pk > lim:
        x = np.tanh(x / pk * 1.5) / np.tanh(1.5) * lim
    return x.astype(np.float32)


def measure(x48: np.ndarray, caption: str) -> dict:
    """Pitch / pace / dynamics + ASR fit of one clip."""
    m = analyze(resample(x48, SR, M_SR), caption)
    f0 = m["f0"]
    words = len(W.split_words(caption))
    al = W.aligner()
    conf = None
    if al is not None:
        toks = [al.pieces(w) for w in W.split_words(caption)]
        r = al.force(al.logprobs(x48), toks)
        conf = round(r[2], 3) if r else -99.0
    return {"dur": round(m["dur"], 3), "f0_med": round(float(np.median(f0)), 1) if len(f0) else None,
            "f0_range_st": round(float(12 * np.log2(np.percentile(f0, 95) / np.percentile(f0, 5))), 2) if len(f0) > 10 else None,
            "wpm": round(words / max(m["act_dur"], 0.3) * 60, 1), "dyn_db": round(m["rms_db"][1] - m["rms_db"][0], 1),
            "peak": round(m["peak"], 3), "asr_conf": conf}


def fit_score(m: dict, target: dict) -> float:
    """Lower is better: distance from the role's pitch / pace window + intelligibility penalty."""
    s = 0.0
    lo, hi = target["f0"]
    if m["f0_med"]:
        f = m["f0_med"]
        s += 0 if lo <= f <= hi else min(abs(12 * np.log2(f / lo)), abs(12 * np.log2(f / hi))) / 3
    lo, hi = target["wpm"]
    s += 0 if lo <= m["wpm"] <= hi else min(abs(m["wpm"] - lo), abs(m["wpm"] - hi)) / 40
    if m["asr_conf"] is not None:
        s += max(0.0, -m["asr_conf"] - 0.35) * 2.5       # forced path far below free decoding = mumbled / wrong words
    s -= 0.04 * (m["f0_range_st"] or 0)                   # expressive delivery preferred
    return round(s, 3)


# ------------------------------------------------------------------------------------------------ audition

def audition(ep: Episode, log=print) -> dict:
    client = free_client()
    credit0 = FA.credit_balance()
    out_dir = ep.build / "auditions"
    out_dir.mkdir(parents=True, exist_ok=True)
    res = {"model": client.model, "credit_before": credit0, "roles": {}}
    for role, spec in ep.production["roles"].items():
        rows = []
        for vid in spec["candidates"]:
            meta = voice_meta(vid)
            ok, why = is_original_voice(meta)
            row = {"id": vid, "title": meta.get("title"), "original": ok, "why": why}
            if not ok:
                log(f"  {role}: SKIP {meta.get('title')!r} ({why})")
                rows.append(row)
                continue
            text, dropped = clean_cues(spec["audition_line"])
            mp3 = client.synth(f"aud_{role}", text, vid, speed=1.0, temperature=spec.get("temperature", 0.75), voice_label=meta.get("title"))
            x = decode48(mp3)
            m = measure(x, FA.strip_cues(text))
            row.update(m, score=fit_score(m, spec["target"]), file=str(mp3))
            sf.write(out_dir / f"{role}_{vid[:8]}.wav", level(x), SR)
            log(f"  {role}: {meta.get('title')!r:28s} f0={m['f0_med']} range={m['f0_range_st']}st wpm={m['wpm']} asr={m['asr_conf']} score={row['score']}")
            rows.append(row)
        rows.sort(key=lambda r: r.get("score", 99))
        res["roles"][role] = rows
    res["credit_after"] = FA.credit_balance()
    res["api"] = FA.STATS.as_dict()
    (out_dir / "audition.json").write_text(json.dumps(res, indent=1))
    log(f"credit {credit0} -> {res['credit_after']} (model {client.model})")
    return res


# ------------------------------------------------------------------------------------------------ synth

def synth(ep: Episode, use_piper: bool = False, log=print) -> dict:
    """Every dialogue line -> generated/audio/dry/<shot>_<speaker>.wav (48 kHz mono, levelled, post-FX), best take by fit."""
    dry = ep.gen / "audio" / "dry"
    dry.mkdir(parents=True, exist_ok=True)
    report = {"engine": "piper" if use_piper else "fish", "lines": [], "notes": []}
    client = None if use_piper else free_client()
    if client:
        report["model"] = client.model
        report["credit_before"] = FA.credit_balance()
    cast = ep.production.get("cast", {})
    for shot in ep.shots:
        sid, spk = shot["id"], shot["speaker"]
        ln = ep.production["lines"][sid]
        text, dropped = clean_cues(ln["spoken"])
        if dropped:
            report["notes"].append(f"{sid}: dropped unverified cues {dropped}")
        caption = shot["line"]
        role = ep.production["roles"][spk]
        takes = []
        if use_piper:
            from .piper_voice import piper_line
            x = piper_line(spk, FA.strip_cues(text))
            takes.append({"x": x, "m": measure(x, caption), "take": 0, "src": "piper"})
        else:
            vid = cast[spk]["id"]
            base_t = float(ln.get("temperature", role.get("temperature", 0.75)))
            temps = [base_t, round(base_t + 0.07, 2), round(base_t - 0.07, 2), round(base_t + 0.12, 2)][: int(ln.get("takes", 2))]
            for k, t in enumerate(temps):
                mp3 = client.synth(f"{ep.id}_{sid}_t{k}", text, vid, speed=float(ln.get("speed", 1.0)), temperature=t,
                                   voice_label=cast[spk].get("title"))
                x = decode48(mp3, ln.get("post_fx", ""), int(ln.get("max_pause_ms", 520)))
                m = measure(x, caption)
                takes.append({"x": x, "m": m, "take": k, "src": str(mp3), "temperature": t})
        pick = choose_take(takes, ln, role)
        x = level(pick["x"], float(ln.get("gain_db", 0.0)))
        f = dry / f"{sid}_{spk}.wav"
        sf.write(f, x, SR, subtype="PCM_24")
        row = {"shot": sid, "speaker": spk, "file": str(f.relative_to(ep.root)), "dur": round(len(x) / SR, 3),
               "manifest_dur": round(shot["end"] - shot["start"], 3), "take": pick["take"], "measure": pick["m"],
               "takes": [{"take": t["take"], **t["m"]} for t in takes], "spoken": text, "caption": caption}
        report["lines"].append(row)
        log(f"  {sid} {spk:8s} {row['dur']:5.2f}s (slot {row['manifest_dur']:.2f}s) take {pick['take']} asr={pick['m']['asr_conf']} f0={pick['m']['f0_med']}")
    if client:
        report["credit_after"] = FA.credit_balance()
        report["api"] = FA.STATS.as_dict()
    (ep.gen / "audio" / "voice_report.json").write_text(json.dumps(report, indent=1))
    return report


def choose_take(takes: list[dict], ln: dict, role: dict) -> dict:
    """Intelligible first (ASR fit), then the register: shouts want energy and range, whispers want low level."""
    def score(t):
        m = t["m"]
        s = fit_score(m, role["target"])
        if "shouting" in ln["spoken"]:
            s -= 0.05 * (m["f0_range_st"] or 0) + 0.02 * (m["f0_med"] or 0) / 10
        return s
    return min(takes, key=score)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["audition", "cast", "synth"])
    ap.add_argument("episode")
    ap.add_argument("picks", nargs="*")
    ap.add_argument("--piper", action="store_true")
    a = ap.parse_args(argv)
    ep = Episode(a.episode)
    if a.cmd == "audition":
        audition(ep)
    elif a.cmd == "cast":
        prod = json.loads(ep.production_path.read_text())
        prod.setdefault("cast", {})
        for p in a.picks:
            role, vid = p.split("=", 1)
            meta = voice_meta(vid)
            ok, why = is_original_voice(meta)
            if not ok:
                sys.exit(f"{role}: voice {vid} rejected ({why})")
            prod["cast"][role] = {"id": vid, "title": meta.get("title"), "tags": meta.get("tags"), "checked": time.strftime("%Y-%m-%d")}
        ep.production_path.write_text(json.dumps(prod, indent=2, ensure_ascii=False) + "\n")
        print(json.dumps(prod["cast"], indent=1))
    else:
        synth(ep, use_piper=a.piper)


if __name__ == "__main__":
    main()
