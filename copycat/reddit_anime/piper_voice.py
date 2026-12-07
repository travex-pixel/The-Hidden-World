"""Offline fallback voices (``voice.py synth --piper``): Piper through the Naruto engine's ``copycat.voicecast._tts_raw``, using
only the commercially approved models in ``pipeline.voices.APPROVED`` (downloaded once to .cache/voices). Flatter than the Fish
cast; meant for drafts, timing work and offline rebuilds, not for the delivered pilot."""
from __future__ import annotations

import numpy as np
from scipy.signal import resample_poly

from copycat import voicecast as VC

from .episode import SR

ROLES = {   # model, length_scale (lower = faster)
    "narrator": {"model": "en_US-john-medium", "length_scale": 1.05},
    "boy": {"model": "en_US-libritts_r-medium", "speaker": 12, "length_scale": 0.95},
    "girl": {"model": "en_GB-cori-high", "length_scale": 0.95},
    "mum": {"model": "en_GB-alba-medium", "length_scale": 1.0},
    "dad": {"model": "en_US-norman-medium", "length_scale": 1.0},
}


def piper_line(speaker: str, text: str) -> np.ndarray:
    x, sr = VC._tts_raw(text, ROLES.get(speaker, ROLES["narrator"]))
    if sr != SR:
        g = np.gcd(int(sr), SR)
        x = resample_poly(x, SR // g, int(sr) // g)
    return x.astype(np.float32)
