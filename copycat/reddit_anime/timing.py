"""Derived render manifest: real clip lengths -> shot boundaries, word times, mouth cues, timing report.

    python -m copycat.reddit_anime.timing <episode>

Reads episode.json (never modified), production.json ("timing", "lipsync"), generated/audio/voice_report.json and the dry
clips. Writes generated/render_manifest.json, generated/mouth_cues.json, generated/timing_report.md.

Shots stay in script order; each shot = lead + its line + tail (production.json "timing"). Word times come from the Naruto
engine's NeMo-CTC forced aligner (``copycat.words.align_words``) on the line's own dry clip, else a syllable estimate.
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import soundfile as sf

from copycat import words as W

from . import mouth as MO
from .episode import FPS, Episode


def build(ep: Episode, log=print) -> dict:
    prod = ep.production
    rep = json.loads((ep.gen / "audio" / "voice_report.json").read_text())
    by = {r["shot"]: r for r in rep["lines"]}
    tdef = prod["timing"]["default"]
    al = W.aligner()
    t = 0.0
    shots, cues = [], {}
    for s in ep.shots:
        sid = s["id"]
        r = by[sid]
        x, sr = sf.read(ep.root / r["file"], dtype="float32")
        dur = len(x) / sr
        tm = {**tdef, **prod["timing"].get(sid, {})}
        # snap boundaries to frames so cuts and audio agree exactly
        a_start = round((t + tm["lead"]) * FPS) / FPS
        a_end = a_start + dur
        end = round((a_end + tm["tail"]) * FPS) / FPS
        method = "estimate"
        wds = None
        if al is not None:
            wds, conf = W.align_words(s["line"], al, x, a_start, a_end)
            method = f"align({conf:.2f})" if wds else method
        if not wds:
            wds = W.estimate_words(s["line"], a_start, a_end)
        shot = {"id": sid, "speaker": s["speaker"], "line": s["line"], "start": round(t, 4), "end": round(end, 4),
                "audio_start": round(a_start, 4), "audio_end": round(a_end, 4), "clip": r["file"],
                "manifest_slot": [s["start"], s["end"]], "words": wds, "word_timing": method,
                "lipsync": sid in prod.get("lipsync", {}), "asset": s["asset"], "sfx": s.get("sfx"), "performance": s.get("performance")}
        ls = prod.get("lipsync", {}).get(sid)
        if ls:
            st = MO.cues_from_audio(x, sr, FPS, shout=bool(ls.get("shout")), **ls.get("params", {}))
            if prod.get("mouth_method") == "v2":
                st = MO.articulate(st, x, sr, FPS, lead=int(prod.get("mouth_lead_frames", 1)))
            st = MO.apply_overrides(st, ls.get("overrides"))
            cues[sid] = {"speaker": s["speaker"], "pose": ls["pose"], "start_frame": int(round(a_start * FPS)), "states": MO.encode(st),
                         "provisional": False, "source": r["file"], "overrides": ls.get("overrides", [])}
        shots.append(shot)
        t = end
    total = round(t, 4)
    man = {"episode": ep.id, "fps": FPS, "duration": total, "shots": shots, "source_manifest_duration": ep.data["format"]["durationSeconds"],
           "voice_engine": rep.get("engine"), "voice_model": rep.get("model")}
    (ep.gen / "render_manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False))
    cue_doc = {"fps": FPS, "method": "rms-hysteresis-v2-articulated" if prod.get("mouth_method") == "v2" else "rms-hysteresis-v1", "params": {k: v for k, v in MO.DEFAULTS.items()}, "lines": cues}
    (ep.gen / "mouth_cues.json").write_text(json.dumps(cue_doc, indent=1))
    write_report(ep, man, cues, rep)
    log(f"timeline {total:.2f}s ({len(shots)} shots); lip-synced lines: {', '.join(cues)}")
    return man


def write_report(ep: Episode, man: dict, cues: dict, rep: dict):
    L = [f"# Timing report — {ep.id}", "",
         f"Voice engine: {rep.get('engine')} ({rep.get('model')}); account credit {rep.get('credit_before')} -> {rep.get('credit_after')}.",
         f"Derived duration: **{man['duration']:.2f} s** (episode.json plan: {man['source_manifest_duration']} s; target 40–47 s).", "",
         "| shot | speaker | planned slot | clip | derived shot | audio | words | mouth states (C/H/W frames) |",
         "|---|---|---|---|---|---|---|---|"]
    for s in man["shots"]:
        c = cues.get(s["id"])
        ms = "—" if not c else "/".join(str(c["states"].count(k)) for k in "012")
        L.append(f"| {s['id']} | {s['speaker']} | {s['manifest_slot'][0]:.1f}–{s['manifest_slot'][1]:.1f} | "
                 f"{s['audio_end'] - s['audio_start']:.2f}s | {s['start']:.2f}–{s['end']:.2f} | {s['audio_start']:.2f}–{s['audio_end']:.2f} | "
                 f"{s['word_timing']} | {ms} |")
    L += ["", "Pauses added on purpose: " + "; ".join(f"{k}: {v['why']}" for k, v in ep.production["timing"].items()
                                                     if isinstance(v, dict) and v.get("why"))]
    (ep.gen / "timing_report.md").write_text("\n".join(L) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    a = ap.parse_args(argv)
    build(Episode(a.episode))


if __name__ == "__main__":
    main()
