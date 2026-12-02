"""Voice registers (Part 2 delivery): the owner's note on Part 1 was "Needs more voice tone variation."

    python -m copycat.registers check <project>          # contrast rules for a registers script (exit 1 on failure)
    FISH_API_KEY=proxy-injected python -m copycat.registers measure [--reps 2]   # per-register test lines, measured
    FISH_API_KEY=proxy-injected python -m copycat.registers reel        # the owner's A/B reel (build/copycat/part2-voice/)

A script opts in with top-level `"registers": true`; every beat then carries `"register"`, one of
whisper / low / level / drive / shout / break (the NARRATOR uses low / level / drive only). Without the flag nothing
here runs and a script builds exactly as before (same Fish requests, same cache keys, same mix).

Per register the audio build sets (TABLE / NARRATOR, measured in build/copycat/part2-voice/register_measurements.json):
  cue          one short bracket cue from the verified set (never spoken; it nudges the voice)
  pace         Fish prosody speed for the line, 0.94-1.08 (1.12 flattens pitch, measured in Part 1)
  temperature  sampling temperature, 0.7-1.0 for characters; the narrator stays at 0.7 (his approved pronunciation)
  gain_db      loudness offset (+/-4 dB) applied after each clip is level-normalised, i.e. in the mix
and the timeline adds a longer breath around a whisper and a shorter one before a shout. Payoff lines (character
whisper / shout / break, at most BEST_OF_CAP per segment) are synthesised three times and the take whose measured
pitch range and energy best fit the register is kept (cached, so a rebuild picks the same take without new requests).
Roles may override any of it with a `registers` block in config/naruto-cast.json:
  {"max_pace": 1.0, "whisper": {"gain_db": -3.0}, ...}
"""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTERS = ("whisper", "low", "level", "drive", "shout", "break")
NARRATOR_REGISTERS = ("low", "level", "drive")
QUIET = frozenset({"whisper", "low"})
PEAK = frozenset({"shout", "break"})
CALM = frozenset({"whisper", "low", "level"})
PAYOFF = frozenset({"whisper", "shout", "break"})
NARRATOR_ROLE = "NARRATOR"

PACE_MIN, PACE_MAX = 0.94, 1.08
CHAR_TEMP_MIN, CHAR_TEMP_MAX = 0.7, 1.0
NARRATOR_TEMPERATURE = 0.7
GAIN_MAX_DB = 4.0

# Character registers. Values from the measured sweep (see module doc); cues are from VERIFIED_CUES only.
TABLE: dict[str, dict] = {
    "whisper": {"cue": "in a hushed whisper", "pace": 0.94, "temperature": 0.8, "gain_db": -4.0},
    "low":     {"cue": "softly", "pace": 0.95, "temperature": 0.75, "gain_db": -2.0},
    "level":   {"cue": "", "pace": 1.0, "temperature": 0.8, "gain_db": 0.0},
    "drive":   {"cue": "excited", "pace": 1.08, "temperature": 0.9, "gain_db": 1.5},
    "shout":   {"cue": "shouting", "pace": 1.05, "temperature": 1.0, "gain_db": 4.0},
    "break":   {"cue": "crying", "pace": 0.95, "temperature": 1.0, "gain_db": 1.0},
}
# Narrator: pace, level and a cue only. Temperature fixed, no respelling, no post-FX (owner, Part 1). `drive` has no
# cue: [excited]/[urgent]/[fast] measured no faster than pace 1.08 alone, so it would be risk without effect.
NARRATOR: dict[str, dict] = {
    "low":   {"cue": "softly", "pace": 0.94, "temperature": NARRATOR_TEMPERATURE, "gain_db": -2.5},
    "level": {"cue": "", "pace": 1.0, "temperature": NARRATOR_TEMPERATURE, "gain_db": 0.0},
    "drive": {"cue": "", "pace": 1.08, "temperature": NARRATOR_TEMPERATURE, "gain_db": 1.5},
}
# Bracket cues measured not to be read aloud on these voices (Part 1 study + the Part 2 cue study: "crying" and
# "in a hushed whisper" added <= 0.3 s over the uncued line; "voice breaking" added 0.9 s on Sasuke and is NOT used).
VERIFIED_CUES = frozenset({"excited", "shouting", "laughing", "whispering", "angry", "sad", "gasping", "serious", "in awe",
                           "softly", "laugh", "sigh", "crying", "in a hushed whisper"})
NONSPEECH_CUES = ("laughing", "laugh", "sigh", "gasping")      # ~1 s of non-speech sound each: deliberate only
NONSPEECH_RX = re.compile(r"\b(laugh\w*|sigh\w*|gasp\w*)\b", re.I)
MAX_NONSPEECH = 8

# Timeline (ms): a breath around a whisper, a quicker cut into a shout. Never past PAUSE_CAP_MS (dialogue-gap assert).
PAUSES = {"whisper_before_ms": 180, "whisper_after_ms": 220, "shout_before_ms": -90}
PAUSE_CAP_MS = 1200

# Mix (registers scripts only): lighter dialogue/mix compression, deeper music ducking under quiet lines, and a
# limiter-then-linear master so loudnorm does not ride the levels (Part 1 masters went through its dynamic mode).
DIALOGUE_COMP = (-14.0, 1.35)       # (threshold dB, ratio); Part 1: (-18, 1.8)
MIX_COMP = (-17.0, 1.3)             # Part 1: (-20, 1.6)
DUCK_EXTRA_DB = {"whisper": 6.0, "low": 3.0}
DUCK_LEAD_S, DUCK_TAIL_S = 0.15, 0.25
LRA_MAX = 11.0                      # QA cap: contrast raises loudness range; Part 1 cap was 9 LU
LOUDNORM_LRA = 20.0                 # loudnorm only stays linear when the measured LRA is under its LRA target

BEST_OF = 3
BEST_OF_CAP = 60

# direction words that contradict a register (checker + cue choice)
_LOUD = re.compile(r"shout|yell|scream|roar|bellow|excited|triumph|full voice", re.I)
_SOFT = re.compile(r"whisper|hush|quiet|soft|murmur|gentle|tender|sleepy|barely", re.I)
_EXTREME = re.compile(r"shout|yell|scream|roar|bellow|whisper", re.I)


# ----------------------------------------------------------------------------- mapping

def enabled(script: dict | None) -> bool:
    return bool(script and script.get("registers") is True)


def is_narrator(role: str) -> bool:
    return role == NARRATOR_ROLE


def register_of(beat: dict, role: str) -> str:
    """The beat's register, folded into what the role may use (narrator: whisper->low, shout/break->drive)."""
    r = str(beat.get("register") or "level").strip().lower()
    if r not in REGISTERS:
        r = "level"
    if is_narrator(role) and r not in NARRATOR_REGISTERS:
        r = "low" if r == "whisper" else "drive"
    return r


def _clean(direction: str | None) -> list[str]:
    d = re.sub(r"[\[\]()]", " ", direction or "")
    return [p.strip().lower() for p in re.split(r"[,;]", d) if p.strip()]


def direction_consistent(direction: str | None, register: str) -> bool:
    d = " ".join(_clean(direction))
    if not d:
        return True
    if register in QUIET and _LOUD.search(d):
        return False
    if register in ("drive", "shout") and _SOFT.search(d):
        return False
    if register == "level" and _EXTREME.search(d):
        return False
    return True


def role_table(role: str, ent: dict | None) -> dict[str, dict]:
    """Register table for a role: defaults (narrator or character) + the role's `registers` overrides, clamped."""
    base = NARRATOR if is_narrator(role) else TABLE
    ov = dict((ent or {}).get("registers") or {})
    max_pace = float(ov.get("max_pace", PACE_MAX))
    out = {}
    for r, row in base.items():
        v = {**row, **(ov.get(r) or {})}
        v["pace"] = round(max(PACE_MIN, min(PACE_MAX, max_pace, float(v["pace"]))), 3)
        if is_narrator(role):
            v["temperature"] = NARRATOR_TEMPERATURE
        else:
            v["temperature"] = round(max(CHAR_TEMP_MIN, min(CHAR_TEMP_MAX, float(v["temperature"]))), 3)
        v["gain_db"] = round(max(-GAIN_MAX_DB, min(GAIN_MAX_DB, float(v["gain_db"]))), 2)
        out[r] = v
    return out


def cue_for(beat: dict, role: str, register: str, row: dict) -> str:
    """Narrator: the register cue only (tested for pronunciation). Characters: a deliberate non-speech cue from the
    writer, else the writer's verified cue when it fits the register, else the register cue."""
    if is_narrator(role):
        return row["cue"]
    parts = _clean(beat.get("direction"))
    for p in parts:
        if p in NONSPEECH_CUES:
            return p
    for p in parts:
        if p in VERIFIED_CUES and direction_consistent(p, register):
            return p
    return row["cue"]


def perform(beat: dict, role: str, ent: dict | None) -> dict:
    """-> {register, cue, speed, temperature, gain_db}. Pure and deterministic."""
    reg = register_of(beat, role)
    row = role_table(role, ent)[reg]
    base_speed = float((ent or {}).get("speed", 1.0))
    speed = round(max(PACE_MIN, min(PACE_MAX, base_speed * row["pace"])), 3)
    return {"register": reg, "cue": cue_for(beat, role, reg, row), "speed": speed,
            "temperature": row["temperature"], "gain_db": row["gain_db"]}


def spoken(perf: dict, body: str) -> str:
    return f"[{perf['cue']}] {body}" if perf["cue"] and body else body


def pause_adjust(beats: list[dict], i: int, pause_ms: int, min_ms: int = 100) -> int:
    """Pause after beats[i] with the register breaths. Overlaps (negative pauses) are left alone."""
    if pause_ms < 0:
        return pause_ms
    cur = str(beats[i].get("register") or "")
    nxt = str(beats[i + 1].get("register") or "") if i + 1 < len(beats) else ""
    p = pause_ms
    if cur == "whisper":
        p += PAUSES["whisper_after_ms"]
    if nxt == "whisper":
        p += PAUSES["whisper_before_ms"]
    if nxt == "shout" and cur != "whisper":
        p += PAUSES["shout_before_ms"]
    p = max(min_ms, p)
    return int(min(p, max(pause_ms, PAUSE_CAP_MS)))


def profile(prof: dict) -> dict:
    """Audio profile for a registers script (a copy; the stored franchise profile is never changed)."""
    return {**prof, "registers": True, "loud_lra": LRA_MAX}


def duck_dips(tl_beats: list[dict], regs: dict[str, str]) -> list[tuple[float, float, float]]:
    """Extra music dips (start, end, dB) under whisper / low lines, for audio_drama.duck_curve(dips=...)."""
    out = []
    for b in tl_beats:
        d = DUCK_EXTRA_DB.get(regs.get(b["id"], ""))
        if d:
            out.append((max(0.0, b["start"] - DUCK_LEAD_S), b["end"] + DUCK_TAIL_S, d))
    return out


def best_of_ids(chapters: list[dict], role_of) -> list[str]:
    """Beat ids that get three takes: character whisper/shout/break lines, in script order, at most BEST_OF_CAP."""
    ids = []
    for c in chapters:
        for b in c["beats"]:
            role = role_of(b, c)
            if not is_narrator(role) and str(b.get("text", "")).strip() and register_of(b, role) in PAYOFF:
                ids.append(b["id"])
    return ids[:BEST_OF_CAP]


# ----------------------------------------------------------------------------- take measurement / choice

def take_id(beat_id: str, k: int) -> str:
    """Cache tag of take k. Take 0 is the plain beat id (shares the cache with a single-take build)."""
    return beat_id if k == 0 else f"{beat_id}~t{k}"


def measure_clip(path: Path, text: str) -> dict:
    """Pitch / energy / pace of one Fish clip (raw, before the pipeline's level normalisation)."""
    import numpy as np
    from copycat import audition as AU, fish_audio as FA
    x = FA.decode_pcm(Path(path), AU.M_SR)
    a = AU.analyze(x, text)
    f0 = a["f0"]
    out = {"dur": round(a["dur"], 2), "act": round(a["act_dur"], 2), "wpm": round(a["words"] / max(a["act_dur"], 0.1) * 60, 1),
           "loud_db": round(a["rms_db"][1], 1), "dyn_db": round(a["rms_db"][1] - a["rms_db"][0], 1),
           "voiced": round(a["voiced_frac"], 3), "gap": round(a["longest_gap"], 2), "peak": round(a["peak"], 3),
           "cen": round(float(np.median(a["cen"]))) if len(a["cen"]) else 0,
           "clip": a["clip_frac"] > 1e-4 or a["peak"] >= 0.999}
    if len(f0) >= 5:
        p10, p90 = np.percentile(f0, [10, 90])
        out.update({"f0": round(float(np.median(f0)), 1), "range_st": round(float(12 * np.log2(p90 / p10)), 2),
                    "jitter": round(float(np.median(a["jit"])) if len(a["jit"]) else 0.0, 4)})
    else:
        out.update({"f0": 0.0, "range_st": 0.0, "jitter": 0.0})
    return out


def _ok(m: dict, med_act: float) -> bool:
    return (not m.get("clip") and m.get("gap", 0) <= 1.2 and 70 <= m.get("wpm", 0) <= 330
            and abs(m.get("act", 0) - med_act) <= 0.35 * max(med_act, 0.1))


def score_take(register: str, m: dict, ref: dict) -> float:
    """How well one take fits its register, relative to the mean of its sibling takes (`ref`). Higher = better.
    whisper: quiet, breathy (fewer voiced frames), low and narrow pitch. shout: loud, high, wide.
    break: wide pitch range and unsteady pitch (the crack), a little louder."""
    import math
    st = lambda a, b: 12 * math.log2(max(a, 1.0) / max(b, 1.0))
    dl = m["loud_db"] - ref["loud_db"]
    df = st(m["f0"], ref["f0"]) if m["f0"] and ref["f0"] else 0.0
    dr = m["range_st"] - ref["range_st"]
    dv = (m["voiced"] - ref["voiced"]) * 10
    dj = (m["jitter"] - ref["jitter"]) * 200
    if register == "whisper":
        return round(-dl - 0.5 * dv - 0.5 * df - 0.25 * dr, 3)
    if register == "shout":
        return round(dl + df + 0.5 * dr, 3)
    if register == "break":
        return round(dr + 0.5 * dj + 0.25 * dl, 3)
    return 0.0


def choose_take(register: str, measures: list[dict]) -> tuple[int, list[float]]:
    """-> (index of the kept take, per-take scores). Takes that look broken (clipping, long internal silence,
    duration far from the siblings = cue read aloud or truncation) are never kept unless all are."""
    import statistics
    med_act = statistics.median(m["act"] for m in measures)
    keys = ("loud_db", "f0", "range_st", "voiced", "jitter")
    voiced = [m for m in measures if m["f0"]] or measures
    ref = {k: sum(m[k] for m in voiced) / len(voiced) for k in keys}
    scores = [score_take(register, m, ref) if m["f0"] else -99.0 for m in measures]
    ok = [i for i, m in enumerate(measures) if _ok(m, med_act)] or list(range(len(measures)))
    best = max(ok, key=lambda i: (scores[i], -i))
    return best, scores


# ----------------------------------------------------------------------------- checker

def _beats(script: dict):
    for c in script.get("chapters", []):
        for b in c.get("beats", []):
            yield c, b


def check(script: dict) -> tuple[list[str], dict]:
    """Contrast rules for a registers script. -> (violations, stats)."""
    errs: list[str] = []
    if not enabled(script):
        return ['script has no top-level "registers": true'], {}
    flat = list(_beats(script))
    bad = [b.get("id") for _c, b in flat if b.get("register") not in REGISTERS]
    if bad:
        errs.append(f"{len(bad)} beat(s) without a valid register: {', '.join(map(str, bad[:8]))}")
    nb = [b["id"] for _c, b in flat if b.get("speaker") == NARRATOR_ROLE and b.get("register") in REGISTERS
          and b.get("register") not in NARRATOR_REGISTERS]
    if nb:
        errs.append(f"narrator outside low/level/drive: {', '.join(nb[:8])}")
    regs = [b.get("register") for _c, b in flat]
    for i in range(2, len(regs)):
        if regs[i] and regs[i] == regs[i - 1] == regs[i - 2]:
            errs.append(f"three in a row ({regs[i]}): {flat[i - 2][1]['id']}..{flat[i][1]['id']}")
    stats = {"beats": len(flat), "per_register": {r: regs.count(r) for r in REGISTERS}, "chapters": []}
    for c in script.get("chapters", []):
        rs = [b.get("register") for b in c.get("beats", [])]
        n = max(len(rs), 1)
        q = sum(r in QUIET for r in rs) / n
        p = sum(r in PEAK for r in rs) / n
        run = best = 0
        for r in rs:
            run = run + 1 if r in CALM else 0
            best = max(best, run)
        stats["chapters"].append({"id": c.get("id"), "beats": len(rs), "quiet": round(q, 3), "peak": round(p, 3), "calm_run": best})
        if q < 0.20:
            errs.append(f"chapter {c.get('id')}: whisper/low {q:.0%} < 20%")
        if p < 0.14:
            errs.append(f"chapter {c.get('id')}: shout/break {p:.0%} < 14%")
        if best < 3:
            errs.append(f"chapter {c.get('id')}: no sustained quiet run (3+ beats of whisper/low/level)")
    for r in ("whisper", "break"):
        if regs.count(r) < 6:
            errs.append(f"{r}: {regs.count(r)} beats < 6 per segment")
    ns = [b["id"] for _c, b in flat if NONSPEECH_RX.search(f"{b.get('direction') or ''} {b.get('direction2') or ''}")]
    stats["nonspeech"] = len(ns)
    if len(ns) > MAX_NONSPEECH:
        errs.append(f"{len(ns)} non-speech cues (laugh/sigh/gasp) > {MAX_NONSPEECH}: {', '.join(ns[:12])}")
    inc = [f"{b['id']}({b.get('register')}: {b.get('direction')})" for _c, b in flat
           if b.get("register") in REGISTERS and not direction_consistent(b.get("direction"), b["register"])]
    if inc:
        errs.append(f"direction contradicts register: {'; '.join(inc[:6])}" + (f" (+{len(inc) - 6} more)" if len(inc) > 6 else ""))
    return errs, stats


def check_project(project: str, out=print) -> int:
    path = ROOT / "copycat" / "projects" / project / "script.json"
    if not path.exists():
        out(f"no script: {path.relative_to(ROOT)}")
        return 2
    errs, st = check(json.loads(path.read_text()))
    if st:
        pr = st["per_register"]
        out(f"{project}: {st['beats']} beats  " + "  ".join(f"{r} {pr[r]}" for r in REGISTERS) + f"  non-speech {st['nonspeech']}")
        for c in st["chapters"]:
            out(f"  {c['id']}: {c['beats']} beats, whisper/low {c['quiet']:.0%}, shout/break {c['peak']:.0%}, longest calm run {c['calm_run']}")
    for e in errs:
        out("VIOLATION: " + e)
    out("OK" if not errs else f"{len(errs)} violation(s)")
    return 1 if errs else 0


# ----------------------------------------------------------------------------- CLI

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="contrast rules for a registers script")
    c.add_argument("project")
    m = sub.add_parser("measure", help="synthesise and measure per-register test lines (Fish)")
    m.add_argument("--reps", type=int, default=2)
    m.add_argument("--roles", nargs="*")
    sub.add_parser("reel", help="the owner's A/B reel: build/copycat/part2-voice/ab_reel.mp3 (Fish)")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return check_project(a.project)
    from copycat import register_lab
    if a.cmd == "reel":
        return register_lab.ab_reel()
    return register_lab.measure(a.reps, a.roles)


if __name__ == "__main__":
    sys.exit(main())
