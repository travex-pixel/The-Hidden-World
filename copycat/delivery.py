"""Delivery / energy layer for the Naruto series (Black Clover never calls this: its profile has no `delivery` flag).

What the experiments (build/copycat/naruto-auditions/energy/) showed about the nine pinned Fish voices:
  * one-to-nine word `[bracket]` cues are NEVER read aloud (a 9-word cue added 0.0-0.3 s, a spoken one would add ~3 s), in the
    English voices and in the Portuguese (HIRUZEN, KURAMA) and Spanish (IRUKA) ones alike. They do nudge pitch/pace a little.
  * `[laughing]` / `[laugh]` / `[sigh]` / `[pause]` add ~1 s of non-speech sound: use them deliberately, not as a default.
  * the dependable levers are pace (prosody speed 1.06, never 1.12: that flattens pitch and phrase dynamics), sampling temperature
    1.0 on the expressive roles, line-to-line loudness contrast, a gentle high-shelf "presence", and how the line is WRITTEN.

Everything here is data-driven from the role's `delivery` block in config/naruto-cast.json; a role without one is untouched.
"""
from __future__ import annotations
import re

# Cues measured on these voices and proven not to be spoken (see DELIVERY_NOTES.md). Anything else is passed through only when
# it is short (<= MAX_CUE_WORDS) because long free-text cues were also never read, but the vocabulary below is what we verified.
SAFE_CUES = frozenset({"excited", "shouting", "laughing", "whispering", "angry", "sad", "gasping", "serious", "in awe", "softly",
                       "laugh", "sigh", "pause"})
MAX_CUE_WORDS = 6
# directions that ask for no energy at all; with a role default cue they are replaced by it (the writer's words are kept otherwise)
FLAT_WORDS = re.compile(r"^(flat|deadpan|even|factual|steady|monotone|neutral|bored|low,? steady|reading aloud)$", re.I)
ENERGY_DB_MAX = 4.0
_CAPS = re.compile(r"\b[A-Z]{3,}\b")


def enabled(prof: dict | None) -> bool:
    return bool(prof and prof.get("delivery"))


def cfg(ent: dict | None) -> dict:
    return dict((ent or {}).get("delivery") or {})


def clean_cue(direction: str | None) -> str:
    d = re.sub(r"[\[\]()]", " ", direction or "")
    d = re.sub(r"\s+", " ", d).strip(" ,")
    words = d.split()
    return " ".join(words[:MAX_CUE_WORDS]) if len(words) > MAX_CUE_WORDS else d


def is_flat(direction: str | None) -> bool:
    d = clean_cue(direction)
    return bool(d) and all(FLAT_WORDS.match(p.strip()) for p in re.split(r",", d) if p.strip())


def lead_cue(beat: dict, ent: dict) -> str:
    """The leading cue for this beat: the writer's direction, else the role's proven default (may be '')."""
    c = cfg(ent)
    d = clean_cue(beat.get("direction"))
    default = (c.get("default_cue") or "").strip() if c.get("default_cue_safe") else ""
    if d and default and is_flat(d):
        return default
    return d or default


def split_half(text: str) -> tuple[str, str]:
    parts = [p for p in re.findall(r"[^.!?…]+[.!?…]+\s*|[^.!?…]+$", text) if p.strip()]
    if len(parts) >= 2:
        k = max(1, len(parts) // 2)
        return "".join(parts[:k]).strip(), "".join(parts[k:]).strip()
    m = [x.start() for x in re.finditer(r"[,—]|\.\.\.", text)]
    if m:
        i = m[len(m) // 2]
        j = i + (3 if text[i:i + 3] == "..." else 1)
        return text[:j].strip(), text[j:].strip()
    return text, ""


def build_spoken(beat: dict, ent: dict, body: str) -> str:
    """`body` = the already pronunciation-mapped text. Result = '[lead cue] body', with an optional mid-line cue when the beat has
    `direction2` and the role's delivery block says inline cues are safe."""
    cue = lead_cue(beat, ent)
    d2 = clean_cue(beat.get("direction2")) if cfg(ent).get("inline_cues_safe") else ""
    if d2:
        a, b = split_half(body)
        body = f"{a} [{d2}] {b}".strip() if b else body
    return f"[{cue}] {body}" if cue else body


def dynamics_db(beat: dict, ent: dict, base_db: float) -> float:
    """Line-to-line loudness contrast. `base_db` is the franchise-neutral emotion offset (+/-2.5 dB). Delivery roles scale it by
    `energy_scale` and give a ShOuTeD line (an ALL-CAPS word, '!' ending) a little extra; clamped to +/-ENERGY_DB_MAX."""
    c = cfg(ent)
    v = base_db * float(c.get("energy_scale", 1.0))
    text = str(beat.get("text", ""))
    if c.get("caps_boost_db") and _CAPS.search(text) and base_db >= 0:
        v += float(c["caps_boost_db"])
    return max(-ENERGY_DB_MAX, min(ENERGY_DB_MAX, v))


def sampling_extra(ent: dict) -> dict | None:
    """Optional extra sampling fields stored on the role (top_p / repetition_penalty / volume). None keeps the old request."""
    ex = {k: ent[k] for k in ("top_p", "repetition_penalty", "volume") if ent.get(k) is not None}
    return ex or None


def cue_read_aloud_suspect(cued_s: float, uncued_s: float, cue: str) -> bool:
    """True when a cued clip is longer than its uncued twin by more than ~60 % of what speaking the cue would cost (0.3 s/word),
    and by more than the 0.5 s run-to-run noise measured on these voices."""
    n = len(clean_cue(cue).split())
    return (cued_s - uncued_s) > max(0.5, 0.6 * 0.3 * n)


def lint_line(text: str) -> list[str]:
    """Writer helper: reasons a line will read flat (see DELIVERY_NOTES.md)."""
    t = text.strip()
    out = []
    if len(t.split()) > 22 and t.count(".") + t.count("!") + t.count("?") < 2:
        out.append("long sentence: split it (10-16 words per sentence performs best)")
    if len(t.split()) >= 6 and not re.search(r"[!?…]|\.\.\.|—", t) and not _CAPS.search(t):
        out.append("no exclamation, ellipsis, dash or stressed word: add one beat or one CAPS word")
    if re.search(r"\[[^\]]*\]", t):
        out.append("cues belong in `direction`, not in the caption text")
    return out
