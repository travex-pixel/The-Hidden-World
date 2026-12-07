"""Mouth cues: per-line dry speaker audio -> one discrete mouth state per video frame (CLOSED / HALF / WIDE).

Cue format (``generated/mouth_cues.json``)::

    {"fps": 30, "method": "rms-hysteresis-v1", "params": {...},
     "lines": {"s03": {"speaker": "boy", "pose": "boy_nervous", "start_frame": 312, "states": "0011221100...",
                       "provisional": false, "overrides": [...]}}}

``states`` is a string with one digit per frame of the line's clip (0 closed, 1 half, 2 wide), starting at ``start_frame`` on
the episode timeline. Anything outside a line's span, any line that is not lip-synced (narrator, off-screen mum, inner monologue)
and any missing cue resolves to CLOSED. Everything is a pure function of the audio samples: no randomness.

Algorithm: RMS in a 40 ms window centred on each frame -> normalised by the clip's 95th percentile -> silence gate (absolute
-46 dBFS or < 0.06 normalised) -> hysteresis (up at ``thr``, down at ``thr * down``) -> minimum dwell of ``dwell`` frames per
state (a change is accepted only after the new state held that long, or the old one already did) -> ``shout`` lines promote HALF
to WIDE on strong frames -> last frame of the clip forced CLOSED. Manual overrides ``{"from": f, "to": f, "state": "wide"}``
(frames relative to the line start) are applied last, for comedic beats or failure cases.
"""
from __future__ import annotations

import numpy as np

CLOSED, HALF, WIDE = 0, 1, 2
NAMES = {CLOSED: "closed", HALF: "half", WIDE: "wide"}
BY_NAME = {v: k for k, v in NAMES.items()}
DEFAULTS = {"win": 0.040, "thr": (0.12, 0.48), "down": 0.72, "dwell": 2, "gate_db": -46.0, "gate_norm": 0.06,
            "shout_wide": 0.30, "ref_pct": 95}


def frame_rms(x: np.ndarray, sr: int, fps: int, win: float) -> np.ndarray:
    n = int(np.ceil(len(x) / sr * fps))
    h = int(win * sr / 2)
    out = np.zeros(n, np.float64)
    for i in range(n):
        c = int((i + 0.5) / fps * sr)
        seg = x[max(0, c - h): c + h]
        out[i] = np.sqrt(np.mean(seg.astype(np.float64) ** 2)) if len(seg) else 0.0
    return out


def levels(x: np.ndarray, sr: int, fps: int = 30, **kw) -> tuple[np.ndarray, np.ndarray]:
    p = {**DEFAULTS, **kw}
    r = frame_rms(x, sr, fps, p["win"])
    ref = np.percentile(r, p["ref_pct"]) if len(r) else 0.0
    norm = r / ref if ref > 0 else np.zeros_like(r)
    gate = (20 * np.log10(r + 1e-12) < p["gate_db"]) | (norm < p["gate_norm"])
    norm = np.where(gate, 0.0, norm)
    return norm, gate


def cues_from_audio(x: np.ndarray, sr: int, fps: int = 30, shout: bool = False, **kw) -> list[int]:
    p = {**DEFAULTS, **kw}
    norm, gate = levels(x, sr, fps, **kw)
    lo, hi = p["thr"]
    up = [lo, hi]
    dn = [lo * p["down"], hi * p["down"]]
    out, state, held, pend, pend_n = [], CLOSED, 10 ** 6, None, 0
    for v, g in zip(norm, gate):
        # hysteresis target
        tgt = state
        if g:
            tgt = CLOSED
        elif state == CLOSED:
            tgt = WIDE if v >= up[1] else HALF if v >= up[0] else CLOSED
        elif state == HALF:
            tgt = WIDE if v >= up[1] else CLOSED if v < dn[0] else HALF
        else:
            tgt = WIDE if v >= dn[1] else HALF if v >= dn[0] else CLOSED
        if shout and tgt == HALF and v >= p["shout_wide"]:
            tgt = WIDE
        # dwell: the current state must have lasted `dwell` frames before it may change
        if tgt != state and held >= p["dwell"]:
            state, held = tgt, 0
        out.append(state)
        held += 1
    # a lone frame of any state between two equal neighbours is a flicker: fold it
    for i in range(1, len(out) - 1):
        if out[i - 1] == out[i + 1] != out[i]:
            out[i] = out[i - 1]
    if out:
        out[-1] = CLOSED
        if len(out) > 1 and out[-2] == WIDE:          # never snap WIDE -> CLOSED in one frame at the end
            out[-2] = HALF
    return out


def articulate(states: list[int], x: np.ndarray, sr: int, fps: int = 30, lead: int = 1, dip: float = 0.62, win: float = 0.025) -> list[int]:
    """v2 refinement (limited-animation lip flap): (1) open ``lead`` frame(s) BEFORE the sound, as hand-timed anime does, so the
    mouth never lags the voice; (2) at syllable boundaries inside a held-open run (a short-window RMS minimum that drops below
    ``dip`` x the neighbouring peaks) step down one state for a single frame, so long vowels chatter per syllable instead of
    freezing open. Deterministic; dwell is kept (a dip frame is always followed by >= 2 open frames)."""
    s = list(states)
    n = len(s)
    if n < 4:
        return s
    r = frame_rms(x, sr, fps, win)[:n]
    for i in range(2, n - 2):
        if s[i] == CLOSED or s[i - 1] == CLOSED or s[i + 1] == CLOSED:
            continue
        lo = r[i]
        pk = min(r[max(0, i - 3):i].max(), r[i + 1:i + 4].max())
        if lo < r[i - 1] and lo <= r[i + 1] and pk > 0 and lo < dip * pk and s[i - 2] != CLOSED and i + 2 < n and s[i + 2] != CLOSED:
            if not (i >= 1 and s[i - 1] != states[i - 1]):           # no two dips in a row
                s[i] = s[i] - 1
    if lead > 0:                                                         # shift earlier, keep the clip length
        s = s[lead:] + [CLOSED] * lead
        s[-1] = CLOSED
    return s


def apply_overrides(states: list[int], overrides: list[dict]) -> list[int]:
    s = list(states)
    for o in overrides or []:
        st = BY_NAME[o["state"].lower()] if isinstance(o["state"], str) else int(o["state"])
        for f in range(max(0, int(o["from"])), min(len(s), int(o["to"]) + 1)):
            s[f] = st
    return s


def encode(states: list[int]) -> str:
    return "".join(str(int(v)) for v in states)


class CueTrack:
    """Resolve the mouth state of one speaker at an episode frame. Missing / other speaker / outside a line -> CLOSED."""

    def __init__(self, data: dict | None):
        self.lines = []
        for sid, ln in ((data or {}).get("lines") or {}).items():
            self.lines.append((ln["speaker"], int(ln["start_frame"]), ln["states"], ln.get("pose")))

    def state(self, speaker: str, frame: int, pose: str | None = None) -> int:
        for spk, f0, st, ps in self.lines:
            if spk != speaker or (pose is not None and ps is not None and ps != pose):
                continue
            i = frame - f0
            if 0 <= i < len(st):
                return int(st[i])
        return CLOSED

    def speaking(self, speaker: str, frame: int) -> bool:
        return self.state(speaker, frame) != CLOSED
