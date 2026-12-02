"""Optional Fish Audio Text-to-Speech provider (docs/TTS_PROVIDERS.md).

Off by default: nothing here runs unless a build or the voice test asks for Fish Audio. It is a paid API, billed per
UTF-8 byte of text sent. The key never appears in this repo, a log, a manifest or a cache file:
  - locally and in GitHub Actions it is read from the FISH_API_KEY environment variable only;
  - in a Claude cloud environment it is a network secret saved for api.fish.audio, which the environment's proxy puts
    on the request itself, so this process never holds it (the header below is then a placeholder the proxy replaces).

API (checked against the live service on 2026-12-02 with one short line per endpoint):
  POST https://api.fish.audio/v1/tts/with-timestamp
  headers: Authorization: Bearer <key>, content-type: application/json, model: s2.1-pro | s2-pro
  body:    {"text", "reference_id": <voice id>, "format": "wav" | "mp3" | "pcm" | "opus", "sample_rate",
            "prosody": {"speed": 0.5-2.0, "volume"}, ...}
  200:     {"audio_base64": <str>, "text": <str>, "alignment": [{"text": <word>, "start": <s>, "end": <s>}, ...]}
  GET  /model?author_id=&language=&sort_by=task_count      the voice library (public voices and your own)
  GET  /wallet/self/api-credit                             {"credit": "<usd>"}: the pay-as-you-go balance
`alignment` is per WORD, in seconds from the start of the clip, so captions can be word-anchored without an aligner.
Output is not seeded: the same text can come back with a slightly different read, so clips are cached by content hash
and a cached clip is what makes a render repeatable.
"""
from __future__ import annotations
import base64, hashlib, io, json, os, time, urllib.error, urllib.request, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
API_BASE = "https://api.fish.audio"
KEY_ENV = "FISH_API_KEY"
DEFAULT_MODEL = "s2.1-pro"
SR = 44100
USD_PER_M_BYTES = 15.0   # the listed pay-as-you-go price for the S2 family and S1; check docs.fish.audio before budgeting
CACHE = ROOT / ".cache" / "narration"


class TTSProviderError(RuntimeError):
    """A clearly reported provider failure. `kind`: auth, quota, rate_limit, validation, network, api."""

    def __init__(self, kind: str, message: str):
        super().__init__(message); self.kind = kind


def _headers(model: str | None = None) -> dict:
    key = os.environ.get(KEY_ENV, "").strip()
    h = {"Authorization": "Bearer " + (key or "set-by-the-environment-proxy"), "Content-Type": "application/json",
         "User-Agent": "hidden-world-pipeline"}
    if model: h["model"] = model
    return h


def _call(path: str, body: dict | None = None, model: str | None = None, timeout: float = 120.0, tries: int = 3) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    last = None
    for attempt in range(tries):
        req = urllib.request.Request(API_BASE + path, data=data, headers=_headers(model), method="POST" if data else "GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            detail = e.read()[:300].decode("utf-8", "replace")
            if e.code in (401, 403):
                raise TTSProviderError("auth", f"Fish Audio refused the key ({e.code}). Set {KEY_ENV} in the environment, or "
                                               "save a network secret for api.fish.audio; never put the key in a file here.") from None
            if e.code == 402:
                raise TTSProviderError("quota", "Fish Audio: no API credit left on this account (402).") from None
            if e.code == 422 or e.code == 400:
                raise TTSProviderError("validation", f"Fish Audio rejected the request ({e.code}): {detail}") from None
            last = TTSProviderError("rate_limit" if e.code == 429 else "api", f"Fish Audio HTTP {e.code}: {detail}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = TTSProviderError("network", f"Fish Audio unreachable: {e}")
        time.sleep(2 * (attempt + 1))
    raise last


def credit_usd() -> float:
    return float(_call("/wallet/self/api-credit").get("credit", 0.0))


def cost_usd(text: str) -> float:
    return len(text.encode("utf-8")) * USD_PER_M_BYTES / 1e6


def voices(author_id: str | None = None, language: str = "en", page_size: int = 100, pages: int = 1) -> list[dict]:
    out = []
    for p in range(1, pages + 1):
        q = f"/model?page_size={page_size}&page_number={p}&sort_by=task_count" + (f"&language={language}" if language else "") + (f"&author_id={author_id}" if author_id else "")
        out += _call(q).get("items", [])
    return out


def synth(text: str, voice_id: str, speed: float = 1.0, model: str = DEFAULT_MODEL) -> tuple[np.ndarray, int, list[dict]]:
    """One line of speech: (mono float32 samples, sample rate, [{"text", "start", "end"}] per word). Cached by content."""
    speed = round(max(0.5, min(2.0, speed)), 3)
    h = hashlib.sha1(f"fish|{model}|{voice_id}|{speed}|{SR}|{text}".encode()).hexdigest()[:16]
    wav, wj = CACHE / f"fish_{h}.wav", CACHE / f"fish_{h}.words.json"
    if not (wav.exists() and wj.exists()):
        r = _call("/v1/tts/with-timestamp", {"text": text, "reference_id": voice_id, "format": "wav", "sample_rate": SR,
                                             "prosody": {"speed": speed}}, model=model)
        CACHE.mkdir(parents=True, exist_ok=True)
        wav.write_bytes(base64.b64decode(r["audio_base64"])); wj.write_text(json.dumps(r.get("alignment") or []))
    with wave.open(io.BytesIO(wav.read_bytes())) as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1: x = x.reshape(-1, ch).mean(axis=1)
    return x, sr, json.loads(wj.read_text())
