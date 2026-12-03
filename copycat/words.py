"""Word-level timing for kinetic captions.

    python -m copycat.words <project> [--estimate] [--force]

Writes ``build/copycat/<project>/audio/words.json``: for every beat of ``timing.json`` the caption words (the beat's
``text`` split on spaces, punctuation kept) with their start / end in seconds on the master timeline.

How a beat is timed (``method`` per beat):

* ``asr``: the beat's own clip, exactly as the audio engine placed it (the ``*_48k_*.npz`` beside the Fish MP3 named
  in ``copycat/projects/<id>/episode1_beats.json``, picked by its ``dry`` length == beat end - start), is transcribed
  offline by NVIDIA Parakeet-TDT 0.6B v2 (int8, sherpa-onnx; token timestamps on an 80 ms grid).  The transcript is
  aligned to the caption text letter by letter (difflib), so respellings, split / merged words and numbers still
  anchor; caption words with no matched letter are placed between their anchored neighbours by syllable weight.
* ``estimate``: no clip or no aligner (model missing, ASR text too far from the caption): syllable-weighted split of
  [start, end] with pauses after punctuation.  Pure function of the text and the beat times (deterministic).

The aligner lives outside git: ``build/asr/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/`` (GitHub release
``k2-fsa/sherpa-onnx`` ``asr-models``) and ``build/asr/pylib`` (``pip install --target build/asr/pylib sherpa-onnx``);
override with ``COPYCAT_ASR_DIR``.  Cached per beat (key = text, times, clip, aligner version): a rerun is instant.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
VERSION = "w4"
MODEL = "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
ASR_LEAD = 0.0          # measured bias of Parakeet token times vs hand-checked onsets is absorbed by the onset snap below
MIN_WORD = 0.08
MIN_MATCH = 0.55        # letters of the caption that must be found in the transcript, else the beat falls back to the estimate


# --------------------------------------------------------------------------- text helpers
def split_words(text: str) -> list[str]:
    return [w for w in str(text or "").split() if norm(w)] or []


def norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()


def syllables(w: str) -> float:
    """Rough spoken length of a caption word in syllables (numbers read out)."""
    n = norm(w)
    if not n:
        return 0.5
    if n.isdigit():
        v = int(n) if len(n) < 9 else 0
        if v < 20:
            return float(max(1, len(re.findall(r"[aeiouy]+", _ONES[v]))))
        return 1.5 + 1.2 * len(n.rstrip("0")) + (1.5 if n.endswith("000") else 0) + (1.0 if n.endswith("00") else 0)
    groups = re.findall(r"[aeiouy]+", n)
    s = len(groups)
    if n.endswith("e") and s > 1 and not n.endswith(("le", "ee")):
        s -= 1
    return float(max(1, s))


def pause_after(w: str) -> float:
    """Pause after a word, in syllable units (sentence ends longer than commas)."""
    t = w.rstrip("\"')]”’")
    if t.endswith(("...", "…")):
        return 2.0
    if t.endswith((".", "!", "?")):
        return 1.6
    if t.endswith((",", ";", ":", "—", "–", "-")):
        return 0.9
    return 0.0


def estimate_words(text: str, start: float, end: float) -> list[dict]:
    """Syllable-weighted word times inside [start, end] (deterministic)."""
    ws = split_words(text)
    if not ws:
        return []
    syl = [syllables(w) for w in ws]
    pau = [pause_after(w) if i < len(ws) - 1 else 0.0 for i, w in enumerate(ws)]
    tot = sum(syl) + sum(pau)
    unit = (end - start) / tot if tot > 0 else 0.0
    out, t = [], start
    for w, s, p in zip(ws, syl, pau):
        out.append({"w": w, "start": round(t, 3), "end": round(t + s * unit, 3)})
        t += (s + p) * unit
    out[-1]["end"] = round(end, 3)
    return out


# --------------------------------------------------------------------------- clip lookup
def beat_rows(pid: str) -> dict:
    p = ROOT / "copycat/projects" / pid / "episode1_beats.json"
    try:
        return {r["id"]: r for r in json.loads(p.read_text())["beats"]}
    except Exception:
        return {}


def find_clip(beat: dict, row: dict | None) -> Path | None:
    """The processed clip (npz written by audio_drama.fish_line_48k) the timeline placed at this beat, or None."""
    if not row or not row.get("cache_file"):
        return None
    if abs(float(row.get("start", -1)) - beat["start"]) > 0.002 or abs(float(row.get("end", -1)) - beat["end"]) > 0.002:
        return None                                       # the beats export is from another audio build
    mp3 = ROOT / row["cache_file"]
    want = round((beat["end"] - beat["start"]) * SR)
    import numpy as np
    for f in sorted(mp3.parent.glob(mp3.stem + "_48k_*.npz")):
        try:
            if abs(int(np.load(f)["dry"]) - want) <= 48:
                return f
        except Exception:
            continue
    return None


def load_clip(f: Path):
    import numpy as np
    z = np.load(f)
    return z["x"][: int(z["dry"])].astype(np.float32)


# --------------------------------------------------------------------------- aligner
def asr_dir() -> Path:
    return Path(os.environ.get("COPYCAT_ASR_DIR") or ROOT / "build/asr")


_REC = {}


def recognizer():
    """sherpa-onnx Parakeet-TDT recognizer, or None when the model / library is not installed."""
    if "r" in _REC:
        return _REC["r"]
    d = asr_dir()
    m = d / MODEL
    rec = None
    if (m / "encoder.int8.onnx").exists():
        if str(d / "pylib") not in sys.path and (d / "pylib").exists():
            sys.path.append(str(d / "pylib"))
        try:
            import sherpa_onnx as so
            rec = so.OfflineRecognizer.from_transducer(encoder=str(m / "encoder.int8.onnx"), decoder=str(m / "decoder.int8.onnx"),
                                                       joiner=str(m / "joiner.int8.onnx"), tokens=str(m / "tokens.txt"),
                                                       num_threads=4, model_type="nemo_transducer")
        except Exception as e:                            # noqa: BLE001 - any failure means "estimate"
            print(f"[words] aligner unavailable ({e.__class__.__name__}): estimating", file=sys.stderr)
            rec = None
    _REC["r"] = rec
    return rec


def transcribe(rec, x) -> list[tuple[str, float, float]]:
    """-> [(token, t, dur)] for a 48 kHz mono clip."""
    from scipy.signal import resample_poly
    import numpy as np
    y = resample_poly(x, 1, 3).astype(np.float32)
    y = np.concatenate([np.zeros(1600, np.float32), y, np.zeros(4800, np.float32)])   # 0.1 s lead pad: first word is not clipped
    s = rec.create_stream()
    s.accept_waveform(16000, y)
    rec.decode_stream(s)
    r = s.result
    durs = list(getattr(r, "durations", None) or [])
    ts = list(r.timestamps)
    out = []
    for k, tok in enumerate(r.tokens):
        d = durs[k] if k < len(durs) else ((ts[k + 1] - ts[k]) if k + 1 < len(ts) else 0.08)
        out.append((tok, float(ts[k]) - 0.1, float(d)))
    return out


_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def spell_number(n: int) -> str:
    """3600 -> 'three thousand six hundred' (what the caption usually says where the transcript has digits)."""
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + ("" if n % 10 == 0 else " " + _ONES[n % 10])
    for div, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand"), (100, "hundred")):
        if n >= div:
            return spell_number(n // div) + " " + name + ("" if n % div == 0 else " " + spell_number(n % div))
    return str(n)


def letter_times(tokens) -> tuple[str, list[float]]:
    """Normalised transcript letters and one time per letter (spread over the token's duration); a number the
    recogniser wrote in digits is spelled out over the span of its tokens."""
    s, t = [], []
    k = 0
    while k < len(tokens):
        tok, ts, d = tokens[k]
        if norm(tok).isdigit():                           # gather the whole number (digits may span tokens, "3,600")
            j, digits, te = k, "", ts + d
            while j < len(tokens) and (norm(tokens[j][0]).isdigit() or tokens[j][0] == ",") and (j == k or not tokens[j][0].startswith(" ")):
                digits += norm(tokens[j][0])
                te = tokens[j][1] + tokens[j][2]
                j += 1
            ls = norm(spell_number(int(digits))) if len(digits) < 10 else digits
            for i, c in enumerate(ls):
                s.append(c)
                t.append(ts + (te - ts) * i / max(1, len(ls)))
            k = j
            continue
        ls = norm(tok)
        for i, c in enumerate(ls):
            s.append(c)
            t.append(ts + d * i / max(1, len(ls)))
        k += 1
    return "".join(s), t


def onset_env(x, hop=0.005):
    import numpy as np
    h = int(hop * SR)
    n = len(x) // h
    if n == 0:
        return np.zeros(1), hop
    e = np.sqrt(np.mean(x[: n * h].reshape(n, h) ** 2, axis=1) + 1e-12)
    return 20 * np.log10(e), hop


def snap_onset(t: float, env, hop: float, win: float = 0.12) -> float:
    """A word that starts after a pause: move its start to where the level rises out of the gap (within +/- win)."""
    import numpy as np
    i0, i1 = max(0, int((t - win) / hop)), min(len(env), int((t + win) / hop) + 1)
    if i1 - i0 < 4:
        return t
    seg = env[i0:i1]
    floor = float(np.min(seg))
    peak = float(np.max(env[i0:min(len(env), i1 + int(0.15 / hop))]))
    if peak - floor < 18:                                 # no real gap here (connected speech): keep the aligner's time
        return t
    thr = floor + 0.35 * (peak - floor)
    lo = int(np.argmin(seg))
    above = np.where(seg[lo:] > thr)[0]
    if not len(above):
        return t
    return (i0 + lo + int(above[0])) * hop


def align_words(text: str, tokens, start: float, end: float, x=None) -> tuple[list[dict] | None, float]:
    """Caption words timed from ASR tokens (clip-relative) -> absolute times; None when the transcript does not match."""
    ws = split_words(text)
    if not ws or not tokens:
        return None, 0.0
    cap = "".join(norm(w) for w in ws)
    owner = [i for i, w in enumerate(ws) for _ in norm(w)]
    hyp, ht = letter_times(tokens)
    sm = difflib.SequenceMatcher(None, cap, hyp, autojunk=False)
    got = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            got[a + k] = ht[b + k]
    ratio = len(got) / max(1, len(cap))
    if ratio < MIN_MATCH:
        return None, ratio
    dur = end - start
    st, en = [None] * len(ws), [None] * len(ws)
    first = 0
    for i, w in enumerate(ws):
        n = len(norm(w))
        idx = [first + k for k in range(n) if first + k in got]
        if idx and idx[0] - first <= 2:                  # the word's first letters were heard: anchored
            st[i] = got[idx[0]] - 0.06 * (idx[0] - first)
            en[i] = got[idx[-1]] + 0.08
        first += n
    env = hop = None
    if x is not None:
        env, hop = onset_env(x)
    # fill unanchored words by syllable weight between anchors
    i = 0
    while i < len(ws):
        if st[i] is not None:
            i += 1
            continue
        j = i
        while j < len(ws) and st[j] is None:
            j += 1
        a = en[i - 1] if i > 0 else 0.0
        b = st[j] if j < len(ws) else dur
        a = min(a, b)
        sy = [syllables(ws[k]) for k in range(i, j)]
        tot = sum(sy)
        t = a
        for k, s in zip(range(i, j), sy):
            st[k] = t
            t += (b - a) * s / tot
            en[k] = t
        i = j
    out = []
    for i, w in enumerate(ws):
        s = max(0.0, min(st[i], dur - MIN_WORD))
        if env is not None and (i == 0 or (out and s - (out[-1]["e"]) > 0.06) or pause_after(ws[i - 1]) >= 0.9):
            s = snap_onset(s, env, hop)
        out.append({"w": w, "s": s, "e": en[i]})
    for i, o in enumerate(out):                         # monotonic, no overlap, minimum length
        if i:
            o["s"] = max(o["s"], out[i - 1]["s"] + MIN_WORD)
        nxt = out[i + 1]["s"] if i + 1 < len(out) else dur
        o["e"] = min(max(o["e"], o["s"] + MIN_WORD), max(nxt, o["s"] + MIN_WORD))
    out[-1]["e"] = max(out[-1]["e"], min(dur, out[-1]["s"] + MIN_WORD))
    return [{"w": o["w"], "start": round(start + o["s"], 3), "end": round(start + min(o["e"], dur), 3)} for o in out], ratio


# --------------------------------------------------------------------------- driver
def out_path(pid: str) -> Path:
    return ROOT / "build/copycat" / pid / "audio/words.json"


def beat_key(b: dict, clip: Path | None) -> str:
    return hashlib.sha1(json.dumps([VERSION, b["text"], b["start"], b["end"], clip.name if clip else None], ensure_ascii=False).encode()).hexdigest()[:12]


def build(pid: str, estimate_only: bool = False, force: bool = False, log=print) -> dict:
    tp = ROOT / "build/copycat" / pid / "audio/timing.json"
    timing = json.loads(tp.read_text())
    op = out_path(pid)
    old = {}
    if op.exists() and not force:
        try:
            old = {b["id"]: b for b in json.loads(op.read_text())["beats"]}
        except Exception:
            old = {}
    rows = beat_rows(pid)
    beats, n_asr, n_est, n_cached = [], 0, 0, 0
    rec = None
    for b in timing["beats"]:
        clip = None if estimate_only else find_clip(b, rows.get(b["id"]))
        key = beat_key(b, clip)
        o = old.get(b["id"])
        if o and o.get("key") == key and (o["method"] == "asr" or "match" in o or clip is None or estimate_only or recognizer() is None):
            beats.append(o)
            n_cached += 1
            n_asr += o["method"] == "asr"
            n_est += o["method"] != "asr"
            continue
        words, method, ratio = None, "estimate", None
        if clip is not None:
            rec = recognizer()
            if rec is not None:
                x = load_clip(clip)
                words, ratio = align_words(b["text"], transcribe(rec, x), b["start"], b["end"], x)
                if words:
                    method = "asr"
        if not words:
            words = estimate_words(b["text"], b["start"], b["end"])
        row = {"id": b["id"], "speaker": b["speaker"], "start": b["start"], "end": b["end"], "method": method, "key": key, "words": words}
        if ratio is not None:
            row["match"] = round(ratio, 3)
        beats.append(row)
        n_asr += method == "asr"
        n_est += method != "asr"
        if (len(beats) % 25) == 0:
            log(f"[words] {pid}: {len(beats)}/{len(timing['beats'])}")
    res = {"project": pid, "version": VERSION, "aligner": MODEL, "duration": timing["duration"],
           "methods": {"asr": n_asr, "estimate": n_est}, "beats": beats}
    op.parent.mkdir(parents=True, exist_ok=True)
    op.write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")))
    log(f"[words] {pid}: {len(beats)} beats, asr {n_asr}, estimate {n_est} ({n_cached} cached) -> {op.relative_to(ROOT)}")
    return res


def load(pid: str) -> dict | None:
    p = out_path(pid)
    return json.loads(p.read_text()) if p.exists() else None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.words")
    ap.add_argument("project")
    ap.add_argument("--estimate", action="store_true", help="syllable estimate only (no aligner)")
    ap.add_argument("--force", action="store_true", help="ignore the per-beat cache")
    a = ap.parse_args(argv)
    build(a.project, a.estimate, a.force)


if __name__ == "__main__":
    main()
