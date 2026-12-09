"""Word-level timing for kinetic captions.

    python -m copycat.words <project> [--estimate] [--force]

Writes ``build/copycat/<project>/audio/words.json``: for every beat of ``timing.json`` the caption words (the beat's
``text`` split on spaces, punctuation kept) with their start / end in seconds on the master timeline.

How a beat is timed (``method`` per beat):

* ``align``: the beat's own clip, exactly as the audio engine placed it (the ``*_48k_*.npz`` beside the Fish MP3 named
  in ``copycat/projects/<id>/episode1_beats.json``, picked by its ``dry`` length == beat end - start), is force-aligned
  to the caption text: NeMo Conformer-CTC medium (int8 ONNX, 40 ms frames, onnxruntime), Viterbi over the caption's BPE
  pieces (numbers spelled out).  CTC fires late, so word starts are moved CTC_DELAY earlier (fitted on hand-labelled
  onsets); a word after a pause snaps to where the level rises out of the gap.
* ``estimate``: no clip, no aligner, or audio that does not fit the text (forced path scores far below free decoding):
  syllable-weighted split of [start, end] with pauses after punctuation.  Pure function of the text and beat times.

The aligner lives outside git: ``build/asr/sherpa-onnx-nemo-ctc-en-conformer-medium/`` (``model.int8.onnx`` +
``tokens.txt`` from the GitHub release ``k2-fsa/sherpa-onnx`` ``asr-models``) and ``build/asr/pylib``
(``pip install --target build/asr/pylib kaldi-native-fbank``); override with ``COPYCAT_ASR_DIR``.  Without them every
beat is estimated.  Cached per beat (key = text, clip length, version; not the beat's place in the programme: a row is
re-timed from its offsets to the beat start, so after a one-line dialogue edit only that beat is aligned again).  A cached
row is the timing of ONE take: it carries the take's file name (``clip``) and the content digest of that file
(``clip_sha``) and is reused only for that take (``same_take``); a row whose take cannot be told (written before the
digest existed, or no beats export for this audio build) is aligned again as soon as its clip is there to align.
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
VERSION = "f4"
MODEL = "sherpa-onnx-nemo-ctc-en-conformer-medium"
FRAME = 0.04            # CTC frame (10 ms features, 4x subsampling)
CTC_DELAY = 0.11        # CTC emits a word's first piece ~110 ms after its acoustic onset (median over 14 hand-labelled words)
MIN_WORD = 0.08
MIN_CONF = -1.2         # forced-path log-prob per frame below free decoding: under this the audio is not the caption text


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


# --------------------------------------------------------------------------- aligner (CTC forced alignment)
def asr_dir() -> Path:
    return Path(os.environ.get("COPYCAT_ASR_DIR") or ROOT / "build/asr")


_AL = {}


class Aligner:
    """NeMo Conformer-CTC medium (int8 ONNX, 40 ms frames) run with onnxruntime; Kaldi fbank features as sherpa-onnx computes
    them; Viterbi forced alignment of the caption's BPE pieces (greedy longest match over the model's vocabulary)."""

    def __init__(self, m: Path):
        import onnxruntime as ort
        import kaldi_native_fbank as knf
        self.knf = knf
        self.voc = {}
        for line in (m / "tokens.txt").read_text(encoding="utf-8").splitlines():
            sym, idx = line.rsplit(" ", 1)
            self.voc[sym] = int(idx)
        self.blank = self.voc.get("<blk>", len(self.voc) - 1)
        so = ort.SessionOptions()
        so.intra_op_num_threads = 4
        self.sess = ort.InferenceSession(str(m / "model.int8.onnx"), so, providers=["CPUExecutionProvider"])

    def logprobs(self, x48):
        import numpy as np
        from scipy.signal import resample_poly
        y = resample_poly(x48, 1, 3).astype(np.float32)
        o = self.knf.FbankOptions()
        o.frame_opts.dither = 0
        o.frame_opts.snip_edges = False
        o.frame_opts.samp_freq = 16000
        o.mel_opts.num_bins = 80
        fb = self.knf.OnlineFbank(o)
        fb.accept_waveform(16000, (y * 32768).tolist())
        fb.input_finished()
        F = np.stack([fb.get_frame(i) for i in range(fb.num_frames_ready)])
        F = ((F - F.mean(0, keepdims=True)) / (F.std(0, keepdims=True) + 1e-5)).T[None].astype(np.float32)
        ins = self.sess.get_inputs()
        return self.sess.run(None, {ins[0].name: F, ins[1].name: np.array([F.shape[2]], np.int64)})[0][0]

    def pieces(self, word: str) -> list[int]:
        """BPE ids of one caption word (lower case, digits spelled out, other symbols dropped)."""
        out = []
        n = re.sub(r"[^a-z0-9' ]", " ", word.lower().replace("\u2019", "'"))
        parts = []
        for p in n.split():
            parts += spell_number(int(p)).split() if p.isdigit() and len(p) < 10 else [p]
        for p in parts:
            s = "\u2581" + p
            while s:
                for k in range(len(s), 0, -1):
                    if s[:k] in self.voc:
                        out.append(self.voc[s[:k]])
                        s = s[k:]
                        break
                else:
                    s = s[1:]
        return out

    def force(self, lp, toks: list[list[int]]):
        """Viterbi CTC alignment -> ({word: first frame}, {word: last frame}, score per frame vs free decoding)."""
        import numpy as np
        seq = [t for ts in toks for t in ts]
        owner = [i for i, ts in enumerate(toks) for _ in ts]
        S = [self.blank]
        for t in seq:
            S += [t, self.blank]
        T, N = lp.shape[0], len(S)
        if T < len(seq) + 1:
            return None
        NEG = -1e9
        em = lp[:, S]
        skip = np.array([s % 2 == 1 and s >= 2 and S[s] != S[s - 2] for s in range(N)])
        D = np.full(N, NEG)
        D[0] = em[0, 0]
        D[1] = em[0, 1]
        back = np.zeros((T, N), np.int8)
        for t in range(1, T):
            p1 = np.concatenate([[NEG], D[:-1]])
            p2 = np.where(skip, np.concatenate([[NEG, NEG], D[:-2]]), NEG)
            st = np.stack([D, p1, p2])
            k = st.argmax(0)
            back[t] = k
            D = st[k, np.arange(N)] + em[t]
        s = N - 1 if D[N - 1] >= D[N - 2] else N - 2
        score = float(D[s])
        path = [0] * T
        for t in range(T - 1, -1, -1):
            path[t] = s
            s -= int(back[t, s])
        first, last = {}, {}
        for t, s in enumerate(path):
            if s % 2 == 1:
                o = owner[s // 2]
                first.setdefault(o, t)
                last[o] = t
        return first, last, (score - float(lp.max(1).sum())) / T


def aligner():
    """The forced aligner, or None when the model / feature library is not installed (words are then estimated)."""
    if "a" in _AL:
        return _AL["a"]
    d = asr_dir()
    m = d / MODEL
    al = None
    if (m / "model.int8.onnx").exists():
        if (d / "pylib").exists() and str(d / "pylib") not in sys.path:
            sys.path.append(str(d / "pylib"))
        try:
            al = Aligner(m)
        except Exception as e:                            # noqa: BLE001 - any failure means "estimate"
            print(f"[words] aligner unavailable ({e.__class__.__name__}: {e}): estimating", file=sys.stderr)
    _AL["a"] = al
    return al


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


def onset_env(x, hop=0.005):
    import numpy as np
    h = int(hop * SR)
    n = len(x) // h
    if n == 0:
        return np.zeros(1), hop
    e = np.sqrt(np.mean(x[: n * h].reshape(n, h) ** 2, axis=1) + 1e-12)
    return 20 * np.log10(e), hop


def snap_onset(t: float, env, hop: float, back: float = 0.25, fwd: float = 0.12) -> float:
    """A word that starts after a pause: move its start to where the level rises out of the deepest gap in [t-back, t+fwd]."""
    import numpy as np
    i0, i1 = max(0, int((t - back) / hop)), min(len(env), int((t + fwd) / hop) + 1)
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


FRIC = ("f", "s", "sh", "th", "z", "v", "ce", "ci", "cy", "ps", "ph", "x")


def hf_ratio(x, hop=0.005):
    """Per 5 ms frame: share of the energy above 2.5 kHz (fricative noise is high; vowels, nasals and silence are low)."""
    import numpy as np
    h = int(hop * SR)
    n = len(x) // h
    if n < 2:
        return np.zeros(max(n, 1))
    fr = x[: n * h].reshape(n, h) * np.hanning(h).astype(np.float32)
    P = np.abs(np.fft.rfft(fr, axis=1)) ** 2
    k = int(2500 / (SR / h))
    lvl = 10 * np.log10(P.sum(1) + 1e-12)
    r = P[:, k:].sum(1) / (P.sum(1) + 1e-12)
    return np.where(lvl > lvl.max() - 50, r, 0.0)


def fricative_start(t: float, hf, hop: float, lo: float, thr: float = 0.45, back: float = 0.25) -> float:
    """A word spelled with a fricative onset: CTC fires on the vowel, so walk back over the noise run that ends at t."""
    i = int(round(t / hop))
    i = min(i, len(hf) - 1)
    j = i
    while j > i - 6 and j > 0 and hf[j] < thr:          # the run must reach to within 30 ms of t
        j -= 1
    if hf[j] < thr:
        return t
    floor = max(int(lo / hop), int((t - back) / hop), 0)
    while j - 1 >= floor and hf[j - 1] >= thr:
        j -= 1
    return min(t, j * hop)


def align_words(text: str, al: "Aligner", x, start: float, end: float) -> tuple[list[dict] | None, float]:
    """Caption words of one beat timed on its clip -> absolute times; (None, conf) when the audio does not fit the text."""
    ws = split_words(text)
    if not ws:
        return None, 0.0
    toks = [al.pieces(w) for w in ws]
    lp = al.logprobs(x)
    r = al.force(lp, toks)
    if r is None:
        return None, -99.0
    first, last, conf = r
    if conf < MIN_CONF:
        return None, conf
    dur = end - start
    st, en = [None] * len(ws), [None] * len(ws)
    for i in range(len(ws)):
        if i in first:
            st[i] = max(0.0, first[i] * FRAME - CTC_DELAY)
            en[i] = (last[i] + 1) * FRAME - CTC_DELAY + 0.06
    i = 0
    while i < len(ws):                                   # words without letters ("--"): placed by syllable weight between neighbours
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
        t = a
        for k, s_ in zip(range(i, j), sy):
            st[k] = t
            t += (b - a) * s_ / sum(sy)
            en[k] = t
        i = j
    env, hop = onset_env(x)
    hf = hf_ratio(x, hop)
    out = []
    for i, w in enumerate(ws):
        s = max(0.0, min(st[i], dur - MIN_WORD))
        if i == 0 or pause_after(ws[i - 1]) >= 0.9:
            s = snap_onset(s, env, hop)                  # after a pause the level rise is the true onset
        if i and norm(w).startswith(FRIC):
            s = fricative_start(s, hf, hop, out[-1]["s"] + MIN_WORD)
        out.append({"w": w, "s": s, "e": en[i]})
    for i, o in enumerate(out):                         # monotonic, no overlap, minimum length
        if i:
            o["s"] = max(o["s"], out[i - 1]["s"] + MIN_WORD)
        nxt = out[i + 1]["s"] if i + 1 < len(out) else dur
        o["e"] = min(max(o["e"], o["s"] + MIN_WORD), max(nxt, o["s"] + MIN_WORD))
    return [{"w": o["w"], "start": round(start + min(o["s"], dur), 3), "end": round(start + min(o["e"], dur), 3)} for o in out], conf


# --------------------------------------------------------------------------- driver
def out_path(pid: str) -> Path:
    return ROOT / "build/copycat" / pid / "audio/words.json"


def _ms(b: dict) -> int:
    return round((b["end"] - b["start"]) * 1000)


def beat_key(b: dict) -> str:
    """Cache key of a beat: its text and the length of its clip in ms (a re-voiced clip has another length).  Not WHERE the
    beat sits: a dialogue edit earlier in the programme moves a beat without changing its words, and its cached row is
    re-timed from the offsets to the beat start (``_reuse``).  Not the clip file, so an aligned beat stays aligned after the
    Fish cache is cleaned to save disk."""
    return hashlib.sha1(json.dumps([VERSION, b["text"], _ms(b)], ensure_ascii=False).encode()).hexdigest()[:12]


def _legacy_key(b: dict) -> str:
    """The key rows carried before it stopped depending on the placement (text + start + end)."""
    return hashlib.sha1(json.dumps([VERSION, b["text"], b["start"], b["end"]], ensure_ascii=False).encode()).hexdigest()[:12]


def _same_beat(o: dict, b: dict) -> bool:
    return (o.get("start") == b["start"] and o.get("end") == b["end"] and o.get("v", VERSION) == VERSION
            and [w["w"] for w in o.get("words", [])] == split_words(b["text"]))


def clip_name(beat: dict, row: dict | None) -> str | None:
    """Name of the take the timeline placed at this beat (the Fish cache file of the beats export; the name alone, the file
    may be gone), or None when the export is missing or from another audio build."""
    if not row or not row.get("cache_file"):
        return None
    if abs(float(row.get("start", -1)) - beat["start"]) > 0.002 or abs(float(row.get("end", -1)) - beat["end"]) > 0.002:
        return None
    return Path(row["cache_file"]).name


def clip_sha(beat: dict, row: dict | None) -> str | None:
    """Content digest of the take the timeline placed at this beat (the Fish file of the beats export), or None when it
    cannot be told: no export, an export from another audio build, or the file is gone (a cleaned cache)."""
    if clip_name(beat, row) is None:
        return None
    try:
        return hashlib.sha1((ROOT / row["cache_file"]).read_bytes()).hexdigest()[:16]
    except OSError:
        return None


def same_take(o: dict, clip: str | None, sha: str | None):
    """Is cached row ``o`` the timing of the take (file name ``clip``, content digest ``sha``)?  True, False or None = unknown.

    The content decides when both sides have a digest.  Else the file name does, in the two cases it can: another name is
    another take; the same name with the file gone is the cleaned-cache case the name is kept for (the take cannot have
    been replaced without its file being there).  Everything else is unknown: a row without ``clip`` / ``clip_sha``
    (written before they existed), a take whose file is here while the row has no digest of it, or no identity for the
    beat at all.  Unknown is never read as "the same": build() aligns such a beat again when it can."""
    if sha and o.get("clip_sha"):
        return sha == o["clip_sha"]
    if clip and o.get("clip"):
        if clip != o["clip"]:
            return False
        if not sha:
            return True
    return None


def _reuse(o: dict | None, b: dict, clip: str | None, sha: str | None = None) -> dict | None:
    """The cached row ``o`` as the row of beat ``b`` (words re-timed to where the beat sits now), or None when it was not
    made from this text and clip.  Offsets are whole ms from the beat start, so a moved beat keeps exactly its word timing.
    A row whose take is unknown (same_take None) is returned too, unchanged in what it says about its take: whether that is
    good enough is build()'s decision (it is not, when the beat can be aligned again)."""
    if not o or "start" not in o or "end" not in o:
        return None
    own = dict(b, start=o["start"], end=o["end"])                      # the beat as the row saw it: same text, the row's placement
    if o.get("key") not in (beat_key(own), _legacy_key(own)) and not (o.get("method") == "align" and _same_beat(o, b)):
        return None                                                    # other text / aligner version
    if abs(_ms(o) - _ms(b)) > 1:                                       # another take (1 ms: start and end are rounded separately)
        return None
    same = same_take(o, clip, sha)
    if same is False:                                                  # a re-voiced take that happens to have the same length
        return None
    at = lambda x: round(min(b["start"] + round((x - o["start"]) * 1000) / 1000, b["end"]), 3)
    row = dict(o, start=b["start"], end=b["end"], key=beat_key(b), words=[dict(w, start=at(w["start"]), end=at(w["end"])) for w in o.get("words", [])])
    if same:                                                           # verified: the row keeps / learns both names of its take
        if clip or o.get("clip"):
            row["clip"] = clip or o["clip"]
        if sha or o.get("clip_sha"):
            row["clip_sha"] = sha or o["clip_sha"]
    return row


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
    beats, n_al, n_est, n_cached, n_again, n_blind = [], 0, 0, 0, 0, 0
    for b in timing["beats"]:
        clip = None if estimate_only else find_clip(b, rows.get(b["id"]))
        name, sha = clip_name(b, rows.get(b["id"])), clip_sha(b, rows.get(b["id"]))
        key = beat_key(b)
        o = _reuse(old.get(b["id"]), b, name, sha)       # the same text and take, wherever the beat sat when it was aligned
        can_align = clip is not None and aligner() is not None
        known = o is not None and same_take(old[b["id"]], name, sha) is True
        # A cached row stands when it is the timing of THIS take (and alignment was done or tried on it), or when nothing can
        # be aligned anyway.  A row whose take is unknown is not trusted while the clip is here: a re-voiced take can have
        # the same length to the ms, and its words do not start where the old take's did.
        if o and ((known and (o["method"] == "align" or "conf" in o)) or not can_align):
            beats.append(o)
            n_cached += 1
            n_blind += o["method"] == "align" and not known and not estimate_only
            n_al += o["method"] == "align"
            n_est += o["method"] != "align"
            continue
        n_again += bool(o) and not known
        words, method, conf = None, "estimate", None
        if clip is not None and aligner() is not None:
            words, conf = align_words(b["text"], aligner(), load_clip(clip), b["start"], b["end"])
            if words:
                method = "align"
        if not words:
            words = estimate_words(b["text"], b["start"], b["end"])
        row = {"id": b["id"], "speaker": b["speaker"], "start": b["start"], "end": b["end"], "method": method, "key": key, "words": words}
        if name:
            row["clip"] = name
        if sha and clip is not None:                      # the digest of the take this row was aligned (or tried) on
            row["clip_sha"] = sha
        if conf is not None:
            row["conf"] = round(conf, 3)
        beats.append(row)
        n_al += method == "align"
        n_est += method != "align"
        if (len(beats) % 25) == 0:
            log(f"[words] {pid}: {len(beats)}/{len(timing['beats'])}")
    res = {"project": pid, "version": VERSION, "aligner": MODEL, "duration": timing["duration"],
           "methods": {"align": n_al, "estimate": n_est}, "beats": beats}
    op.parent.mkdir(parents=True, exist_ok=True)
    op.write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")))
    log(f"[words] {pid}: {len(beats)} beats, aligned {n_al}, estimated {n_est} ({n_cached} cached) -> {op.relative_to(ROOT)}")
    if n_again:
        log(f"[words] {pid}: {n_again} cached rows did not say which take they were made from: aligned again on the clip that is there now")
    if n_blind:
        log(f"[words] {pid}: WARNING {n_blind} aligned rows reused without knowing their take (no clip to align again: cleaned Fish "
            "cache or no beats export for this audio build); they are checked as soon as the clips are back")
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
