"""Compact state handover between segments and films (so the next writer does not have to load ~100 KB scripts).

    python -m copycat.handover build <project>     # copycat/projects/<p>/handover.json (about 3 KB)
    python -m copycat.handover check <project>     # compare with the previous segment's handover (exit 1 on any error)
    python -m copycat.handover film  <prefix>      # copycat/films/<prefix>.handover.md + .json: the whole film on one page

handover.json
  "auto"   derived mechanically from script.json (+ timing.json): id, film prefix, part, segment, title, duration, beat count,
           counter {label, start, end, ticks, mode}, speakers with line counts, new speakers vs the previous segment, the last
           three beats verbatim (the hook the next segment must pick up), loops still open at the end (carried loops included),
           chapter ids + titles, and `script_hash` (sha256, first 16 hex, of the canonical script JSON).  `build` rewrites it.
  "story"  CURATED by a person or an editor: alive / dead / changed_from_original / locations / promises / running_jokes (+ notes,
           `dead_may_speak`).  `build` creates an empty template with "curated": false the first time and NEVER overwrites it afterwards.

Previous segment (`previous_pid`): same film prefix, segment - 1; for segment 1 the LAST existing segment of the previous part
(naruto-1000y-p4-s1 -> naruto-1000y-p3-s4; naruto-1000y-p2-s1 -> naruto-1000y-s4, part 1 has no "pN" in its prefix).

`check` rules (findings have the same shape as copycat.preflight's):
  counter   this segment's scoreboard start (`_config.scoreboard.start_years`) == the previous segment's counter end
  stale     the handover's `script_hash` == the script's hash (the handover is stale otherwise: run `build`)
  dead      a speaker listed under story.dead (previous handover or this one) who speaks is an ERROR unless every such beat carries a
            `flash_forward` / `flashback` / `dream` marker (beat key, truthy; the scripts so far only use `flash_forward`) or the
            name is listed in `story.dead_may_speak` {NAME: reason} (the reason is quoted; the finding is then `info`)
  speakers  a speaker without a colour in the franchise's `speaker_colours` is unknown (preflight reports the same thing as SPEAKER_*)
  info      new speakers vs the previous segment, loops carried, the previous hook next to this segment's opening
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "copycat" / "projects"
BUILD = ROOT / "build" / "copycat"
FILMS = ROOT / "copycat" / "films"

DEAD_MARKERS = ("flash_forward", "flashback", "dream")   # beat keys that let a dead character speak (documented choice)
TARGET_BYTES = 4096
RULE_HANDOVER = "copycat/handover.py (docs/PREFLIGHT.md, 'Handover format')"
STORY_KEYS = ("alive", "dead", "dead_may_speak", "changed_from_original", "locations", "promises", "running_jokes", "notes")
_PID = re.compile(r"^(?P<prefix>.+?)(?:-p(?P<part>\d+))?-s(?P<seg>\d+)$")


# ----------------------------------------------------------------------------- ids and paths

def parse_pid(pid: str):
    """'naruto-1000y-p4-s1' -> ('naruto-1000y-p4', 4, 1); 'naruto-1000y-s2' -> ('naruto-1000y', 1, 2); None for other ids."""
    m = _PID.match(pid)
    if not m:
        return None
    part = int(m.group("part")) if m.group("part") else 1
    prefix = pid[: pid.rfind("-s")]
    return prefix, part, int(m.group("seg"))


def film_base(pid: str):
    """The film family without the part: 'naruto-1000y' for naruto-1000y-p3-s2."""
    m = _PID.match(pid)
    return m.group("prefix") if m else None


def sibling_pids(prefix: str) -> list[str]:
    return [f"{prefix}-s{k}" for k in range(1, 9) if (PROJECTS / f"{prefix}-s{k}" / "script.json").exists()]


def previous_pid(pid: str):
    """The project whose end this one must pick up, or None (segment 1 of the first part, or an unparsable id)."""
    p = parse_pid(pid)
    if not p:
        return None
    prefix, part, seg = p
    if seg > 1:
        return f"{prefix}-s{seg - 1}"
    if part <= 1:
        return None
    base = film_base(pid)
    prev_prefix = base if part - 1 == 1 else f"{base}-p{part - 1}"
    sib = sibling_pids(prev_prefix)
    return sib[-1] if sib else None


def script_path(pid: str) -> Path:
    return PROJECTS / pid / "script.json"


def handover_path(pid: str) -> Path:
    return PROJECTS / pid / "handover.json"


def load_script(pid: str) -> dict:
    return json.loads(script_path(pid).read_text(encoding="utf-8"))


class HandoverError(ValueError):
    pass


def load_handover(pid: str, strict: bool = False):
    """The parsed handover.json; None when absent.  An unparsable file is also None, unless `strict` (then HandoverError: never mistake it for 'no handover')."""
    p = handover_path(pid)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        if strict:
            raise HandoverError(f"{p} is not valid JSON ({e}); fix the syntax by hand: `handover build` will not overwrite a file it cannot read (the curated story block lives there)") from e
        return None


def script_hash(script: dict) -> str:
    blob = json.dumps(script, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


def beats_of(script: dict):
    for c in script.get("chapters", []):
        for b in c.get("beats", []):
            yield c, b


def finding(code, severity, stage, where, message, rule, fix) -> dict:
    return {"code": code, "severity": severity, "stage": stage, "where": where, "message": message, "rule": rule, "fix": fix}


def _quote(text, n=90) -> str:
    t = " ".join(str(text or "").split())
    return '"' + (t if len(t) <= n else t[: n - 1] + "…") + '"'


def _ids(v):
    return [] if not v else ([v] if isinstance(v, str) else list(v))


# ----------------------------------------------------------------------------- the mechanical part

def scoreboard_config(pid: str) -> dict:
    """The effective scoreboard spec: shot_overrides.json `_config.scoreboard`, else plan/cfg_base.json, else {}."""
    for name in ("shot_overrides.json", "plan/cfg_base.json"):
        p = PROJECTS / pid / name
        if p.exists():
            try:
                sb = (json.loads(p.read_text(encoding="utf-8")).get("_config") or {}).get("scoreboard")
            except ValueError:
                sb = None
            if isinstance(sb, dict):
                return sb
    return {}


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def counter_events(script: dict, start=None):
    """[(beat id, value, kind)] of counter beats that change the value (a flip is always an event): the picture's ticks."""
    out, cur = [], start
    for _c, b in beats_of(script):
        c = b.get("counter")
        if not isinstance(c, dict) or _num(c.get("years")) is None:
            continue
        y = c["years"]
        if cur is not None and abs(y - cur) < 1e-9 and not c.get("flip"):
            continue
        out.append((b["id"], y, "flip" if c.get("flip") else "tick"))
        cur = y
    return out


def counter_mode(script: dict, sb: dict) -> str:
    mode = sb.get("mode") or "up"
    for _c, b in beats_of(script):
        fl = (b.get("counter") or {}).get("flip") if isinstance(b.get("counter"), dict) else None
        if isinstance(fl, dict) and fl.get("mode"):
            mode = fl["mode"]
    return mode


def estimate_duration(script: dict) -> float:
    wpm = float(script.get("target_wpm") or 170)
    t = sum(float(c.get("card_seconds") or 0) for c in script.get("chapters", []))
    for _c, b in beats_of(script):
        t += len(str(b.get("text", "")).split()) / wpm * 60 + (b.get("pause_after_ms") or 0) / 1000
    return t


def segment_duration(pid: str, script: dict):
    p = BUILD / pid / "audio" / "timing.json"
    try:
        if p.exists():
            return round(float(json.loads(p.read_text(encoding="utf-8"))["duration"]), 1), "timing.json"
    except (ValueError, KeyError, TypeError):
        pass
    return round(estimate_duration(script), 1), "estimate (words / target_wpm + pauses + cards)"


def open_loops_after(script: dict, carried) -> list[str]:
    open_ = list(carried or [])
    for _c, b in beats_of(script):
        for i in _ids(b.get("loop_close")):
            if i in open_:
                open_.remove(i)
        for i in _ids(b.get("loop_open")):
            if i not in open_:
                open_.append(i)
    return open_


def summarize(pid: str, script: dict | None = None, _depth: int = 0) -> dict:
    """The `auto` block, computed from the script (and timing.json).  Reads the previous segment's handover when it exists, else its script."""
    script = script if script is not None else load_script(pid)
    p = parse_pid(pid)
    prefix, part, seg = p if p else (None, script.get("part"), script.get("segment"))
    sb = scoreboard_config(pid)
    ev = counter_events(script, _num(sb.get("start_years")))
    vals = [b["counter"]["years"] for _c, b in beats_of(script) if isinstance(b.get("counter"), dict) and _num(b["counter"].get("years")) is not None]
    spk = Counter(b.get("speaker") for _c, b in beats_of(script))
    prev = previous_pid(pid)
    prev_speakers, carried = set(), []
    if prev and _depth == 0:
        ph = load_handover(prev)
        pa = (ph or {}).get("auto") if ph else None
        if pa is None and script_path(prev).exists():
            pa = summarize(prev, _depth=1)
        if pa:
            prev_speakers = set(pa.get("speakers") or {})
            if parse_pid(prev) and parse_pid(prev)[0] == prefix:        # loops carry within one film (the beast validator's rule)
                carried = list(pa.get("open_loops") or [])
    if "loops_carried" in script:
        carried = list(script["loops_carried"])
    last = [b for _c, b in beats_of(script)][-3:]
    dur, dsrc = segment_duration(pid, script)
    return {
        "id": pid, "film": prefix, "part": script.get("part", part), "segment": script.get("segment", seg), "title": script.get("title"),
        "duration_s": dur, "duration_source": dsrc, "beats": sum(1 for _ in beats_of(script)),
        "counter": {"label": sb.get("label"), "start": _num(sb.get("start_years")), "end": vals[-1] if vals else None,
                    "ticks": len(ev), "mode": counter_mode(script, sb)},
        "speakers": dict(sorted(spk.items(), key=lambda kv: (-kv[1], str(kv[0])))),
        "new_speakers": sorted(s for s in spk if s not in prev_speakers) if prev_speakers else [],
        "last_beats": [{"id": b["id"], "speaker": b.get("speaker"), "text": b.get("text")} for b in last],
        "loops_carried": carried,
        "open_loops": open_loops_after(script, carried),
        "chapters": [{"id": c.get("id"), "title": c.get("title")} for c in script.get("chapters", [])],
        "script_hash": script_hash(script),
    }


def story_template() -> dict:
    return {"curated": False, "alive": [], "dead": [], "dead_may_speak": {}, "changed_from_original": [], "locations": [],
            "promises": [], "running_jokes": [], "notes": ""}


def build(pid: str, write: bool = True) -> dict:
    """Create / refresh handover.json.  The `story` block is kept exactly as it is once present."""
    script = load_script(pid)
    old = load_handover(pid, strict=True) or {}
    doc = {"auto": summarize(pid, script), "story": old.get("story") if isinstance(old.get("story"), dict) else story_template()}
    if write:
        handover_path(pid).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return doc


# ----------------------------------------------------------------------------- the check

def _norm_name(n) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", str(n).upper()).strip("_")


def _dead_entries(story: dict | None) -> dict:
    """{SPEAKER_KEY: note}: names under story.dead ('Name' or 'Name: note'), keyed like speakers."""
    out = {}
    for d in (story or {}).get("dead") or []:
        name, _, note = str(d).partition(":")
        out[_norm_name(name)] = note.strip()
    return out


def _may_speak(story: dict | None) -> dict:
    return {_norm_name(k): str(v) for k, v in ((story or {}).get("dead_may_speak") or {}).items()}


def check_ex(pid: str):
    """-> (findings, skipped).  `skipped` = [{check, reason}] for rules whose inputs do not exist yet."""
    F, S = [], []
    stage = "script"
    if not script_path(pid).exists():
        return [finding("SCRIPT_MISSING", "error", stage, {"file": f"copycat/projects/{pid}/script.json"},
                        f"{pid}: script.json not found", "CONTRACT section 1", "create the segment script first")], S
    script = load_script(pid)
    cur = summarize(pid, script)
    hv = f"copycat/projects/{pid}/handover.json"
    try:
        own = load_handover(pid, strict=True)
    except HandoverError as e:
        own = None
        F.append(finding("HANDOVER_INVALID", "error", stage, {"file": hv}, f"{pid}: handover.json cannot be read: {e}", RULE_HANDOVER,
                         f"fix the JSON syntax of {hv} by hand (do not run `handover build` over it: it refuses, the curated story block would be lost)"))
    if own is None:
        if not F:
            F.append(finding("HANDOVER_MISSING", "info", stage, {"file": hv}, f"{pid} has no handover.json yet",
                             RULE_HANDOVER, f"when the segment is final: python -m copycat.handover build {pid}"))
    else:
        h = (own.get("auto") or {}).get("script_hash")
        if h != cur["script_hash"]:
            F.append(finding("HANDOVER_STALE", "error", stage, {"file": hv},
                             f"{pid}: handover.json was derived from script hash {h!r} but script.json now hashes to {cur['script_hash']!r}",
                             RULE_HANDOVER + ": the handover must match the script it summarises",
                             f"python -m copycat.handover build {pid} (the curated story block is kept), then re-read story.alive / dead"))
    # speakers known to the franchise
    try:
        from . import franchise as FR
        colours = set(FR.load(script.get("franchise") or FR.DEFAULT).get("speaker_colours") or {})
    except Exception:                                                                     # noqa: BLE001
        colours = set()
    if colours:
        unk = sorted(s for s in cur["speakers"] if s not in colours)
        for s in unk:
            ids = [b["id"] for _c, b in beats_of(script) if b.get("speaker") == s]
            F.append(finding("HANDOVER_UNKNOWN_SPEAKER", "error", stage, {"file": f"copycat/projects/{pid}/script.json", "beat": ids[0], "beats": ids[:12]},
                             f"speaker {s!r} speaks {len(ids)} time(s) (first {ids[0]}) but has no colour in the franchise's speaker_colours",
                             "config/franchises/<franchise>.json speaker_colours",
                             f"use one of the franchise's speakers ({', '.join(sorted(colours)[:8])}, ...) or have the owner approve and register {s}"))
    prev = previous_pid(pid)
    if prev is None:
        S.append({"check": "handover.previous", "reason": f"{pid} has no previous segment (first segment of the first part)"})
        return F, S
    # previous side: handover, else its script
    ph = load_handover(prev)
    prev_auto = (ph or {}).get("auto")
    prev_story = (ph or {}).get("story") or {}
    if prev_auto is None:
        if not script_path(prev).exists():
            S.append({"check": "handover.previous", "reason": f"previous segment {prev} has neither handover.json nor script.json"})
            return F, S
        F.append(finding("HANDOVER_PREV_MISSING", "warning", stage, {"file": f"copycat/projects/{prev}/handover.json"},
                         f"previous segment {prev} has no handover.json; its state was derived from its script instead (no curated story, so dead/alive facts are unchecked)",
                         RULE_HANDOVER, f"python -m copycat.handover build {prev} and fill its story block"))
        prev_auto = summarize(prev)
    else:
        if script_path(prev).exists():
            ps = load_script(prev)
            if script_hash(ps) != prev_auto.get("script_hash"):
                F.append(finding("HANDOVER_PREV_STALE", "warning", stage, {"file": f"copycat/projects/{prev}/handover.json"},
                                 f"{prev}/handover.json no longer matches {prev}/script.json (hash {prev_auto.get('script_hash')!r} vs {script_hash(ps)!r}); its counter end {prev_auto.get('counter', {}).get('end')!r} may be out of date",
                                 RULE_HANDOVER, f"python -m copycat.handover build {prev}"))
    if ph is not None and not prev_story.get("curated"):
        F.append(finding("HANDOVER_NOT_CURATED", "info", stage, {"file": f"copycat/projects/{prev}/handover.json"},
                         f"{prev}'s story block is not curated (curated: false): dead / alive facts cannot be checked against this segment",
                         RULE_HANDOVER, f"fill story.alive / dead / promises in {prev}/handover.json from the series state and set \"curated\": true"))
    # counter
    pe = (prev_auto.get("counter") or {}).get("end")
    cs = (cur["counter"] or {}).get("start")
    if pe is None:
        S.append({"check": "handover.counter", "reason": f"previous segment {prev} has no counter beats"})
    elif cs is None:
        S.append({"check": "handover.counter", "reason": f"{pid} has no scoreboard start_years (shot_overrides.json / plan/cfg_base.json)"})
    elif abs(cs - pe) <= 1e-9:
        F.append(finding("HANDOVER_COUNTER_OK", "info", stage, {"file": f"copycat/projects/{pid}/plan/cfg_base.json"},
                         f"counter continuity: {prev} ended at {pe:g} and {pid} starts at {cs:g}", "CONTRACT section 12", "none"))
    else:
        F.append(finding("HANDOVER_COUNTER_START", "error", stage, {"file": f"copycat/projects/{pid}/plan/cfg_base.json", "beat": None},
                         f"{pid} starts its counter at {cs:g} but {prev} ended at {pe:g}",
                         "CONTRACT section 12: segment N's scoreboard start_years = the previous segment's last counter value",
                         f"set _config.scoreboard.start_years to {pe:g} in {pid}/shot_overrides.json and plan/cfg_base.json (or fix the previous segment's last counter beat)"))
    # dead speakers
    dead = dict(_dead_entries(prev_story))
    for k, v in _dead_entries((own or {}).get("story")).items():
        dead.setdefault(k, v)
    may = {**_may_speak(prev_story), **_may_speak((own or {}).get("story"))}
    if not dead:
        S.append({"check": "handover.dead", "reason": "no story.dead facts recorded (previous handover has curated: false or an empty dead list)"})
    for name, note in sorted(dead.items()):
        beats = [b for _c, b in beats_of(script) if _norm_name(b.get("speaker")) == name]
        if not beats:
            continue
        marked = [b["id"] for b in beats if any(b.get(k) for k in DEAD_MARKERS)]
        unmarked = [b["id"] for b in beats if b["id"] not in marked]
        first = beats[0]
        if not unmarked:
            continue
        if name in may:
            F.append(finding("HANDOVER_DEAD_EXEMPT", "info", stage, {"file": f"copycat/projects/{pid}/script.json", "beat": unmarked[0], "beats": unmarked[:12]},
                             f"{name} is recorded as dead{(' (' + note + ')') if note else ''} and speaks in {len(unmarked)} beat(s) ({', '.join(unmarked[:6])}"
                             f"{'...' if len(unmarked) > 6 else ''}); allowed by story.dead_may_speak: {may[name]!r}",
                             RULE_HANDOVER + ": story.dead_may_speak", "no action (confirm the reason still describes the scene)"))
            continue
        F.append(finding("HANDOVER_DEAD_SPEAKS", "error", stage, {"file": f"copycat/projects/{pid}/script.json", "beat": unmarked[0], "beats": unmarked[:12]},
                         f"{name} is recorded as dead{(' (' + note + ')') if note else ''} but speaks in {len(unmarked)} beat(s): {', '.join(unmarked[:8])}"
                         f"{'...' if len(unmarked) > 8 else ''}; first {unmarked[0]} = {_quote(next(b['text'] for b in beats if b['id'] == unmarked[0]))}",
                         "handover story.dead + " + RULE_HANDOVER + f": a dead speaker needs a beat marker ({' / '.join(DEAD_MARKERS)}: true) or a story.dead_may_speak entry",
                         f"either move those lines to a living speaker or the narrator, mark the beats {{\"flashback\": true}} / {{\"dream\": true}} if they are a flashback or dream, "
                         f"or, if {name} is really alive, correct story.dead in the handover"))
    # info: new speakers, loops, hook
    new = [s for s in cur["speakers"] if s not in (prev_auto.get("speakers") or {})]
    if new:
        F.append(finding("HANDOVER_NEW_SPEAKER", "info", stage, {"file": f"copycat/projects/{pid}/script.json"},
                         f"speakers new since {prev}: {', '.join(new)}", RULE_HANDOVER,
                         "make sure each has a pinned voice and a caption colour (preflight SPEAKER_* checks that)"))
    carried_open = [l for l in (prev_auto.get("open_loops") or [])]
    closed = {i for _c, b in beats_of(script) for i in _ids(b.get("loop_close"))}
    if carried_open:
        F.append(finding("HANDOVER_LOOPS_CARRIED", "info", stage, {"file": f"copycat/projects/{pid}/script.json"},
                         f"{prev} ended with open loops: {', '.join(carried_open)}"
                         f"{'; this segment closes: ' + ', '.join(sorted(closed & set(carried_open))) if closed & set(carried_open) else ''}",
                         "CONTRACT section 23 (loops)", "none; loops that stay open must be picked up by a later segment"))
    pl = prev_auto.get("last_beats") or []
    first_beats = [b for _c, b in beats_of(script)][:2]
    if pl:
        F.append(finding("HANDOVER_HOOK", "info", stage, {"file": f"copycat/projects/{pid}/script.json", "beat": first_beats[0]["id"] if first_beats else None},
                         f"{prev} ended on {pl[-1]['id']} {pl[-1]['speaker']}: {_quote(pl[-1]['text'])}; {pid} opens with "
                         + (f"{first_beats[0]['id']} {first_beats[0]['speaker']}: {_quote(first_beats[0]['text'])}" if first_beats else "nothing"),
                         "docs/PART3_STRATEGY.md: each segment answers the last cliffhanger in its first 20 seconds",
                         "read the pair and confirm the opening picks up the hook"))
    return F, S


def check(pid: str) -> list[dict]:
    return check_ex(pid)[0]


# ----------------------------------------------------------------------------- the film page

def _voices(franchise_id: str) -> dict:
    try:
        from . import franchise as FR
        cast = json.loads((ROOT / FR.load(franchise_id)["cast_config"]).read_text(encoding="utf-8")).get("cast", {})
    except Exception:                                                                     # noqa: BLE001
        return {}
    return {k: v for k, v in cast.items() if isinstance(v, dict) and v.get("_id")}


def film(prefix: str, write: bool = True) -> dict:
    pids = sibling_pids(prefix)
    if not pids:
        raise SystemExit(f"no scripts for {prefix}-s1..s8 under {PROJECTS}")
    segs, stories = [], {}
    for pid in pids:
        h = load_handover(pid)
        auto = (h or {}).get("auto") or summarize(pid)
        if h and auto.get("script_hash") != script_hash(load_script(pid)):
            auto = summarize(pid)
        segs.append(auto)
        stories[pid] = (h or {}).get("story") or story_template()
    last = segs[-1]
    story = next((stories[a["id"]] for a in reversed(segs) if stories[a["id"]].get("curated")), None)
    spk = Counter()
    for a in segs:
        spk.update(a["speakers"])
    fr_id = "naruto"
    try:
        fr_id = load_script(pids[0]).get("franchise") or "black-clover"
    except OSError:
        pass
    voices = _voices(fr_id)
    cast = []
    for name, n in spk.most_common():
        v = voices.get(name)
        cast.append({"speaker": name, "lines": n, "voice": (v.get("title") or v["_id"][:8]) if v else None,
                     "voice_id": v["_id"] if v else None, "pinned": bool(v and v.get("pinned"))})
    doc = {"film": prefix, "title": segs[0].get("title"), "segments": [
        {"id": a["id"], "segment": a["segment"], "duration_s": a["duration_s"], "beats": a["beats"], "counter": a["counter"],
         "ticks": a["counter"]["ticks"], "new_speakers": a["new_speakers"], "open_loops": a["open_loops"]} for a in segs],
        "alive_dead_source": next((a["id"] for a in reversed(segs) if stories[a["id"]].get("curated")), None),
        "story": story, "final_hook": last["last_beats"], "open_loops": last["open_loops"], "cast": cast,
        "total_duration_s": round(sum(a["duration_s"] for a in segs), 1)}
    md = _film_md(doc, segs)
    if write:
        FILMS.mkdir(parents=True, exist_ok=True)
        (FILMS / f"{prefix}.handover.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (FILMS / f"{prefix}.handover.md").write_text(md, encoding="utf-8")
    doc["_md"] = md
    return doc


def _mmss(s) -> str:
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def _fmt(v) -> str:
    return "-" if v is None else (f"{v:,.0f}" if float(v).is_integer() else f"{v:g}")


def _film_md(doc: dict, segs: list[dict]) -> str:
    L = [f"# {doc['title']}", "", f"Film handover for `{doc['film']}`: {len(segs)} segment(s), {_mmss(doc['total_duration_s'])} in total.", ""]
    lab = next((a["counter"]["label"] for a in segs if a["counter"].get("label")), "counter")
    L += [f"## Counter ledger ({lab})", "", "| segment | start | end | ticks | length | beats |", "|---|---:|---:|---:|---:|---:|"]
    for a in segs:
        c = a["counter"]
        L.append(f"| {a['id']} | {_fmt(c['start'])} | {_fmt(c['end'])} | {c['ticks']} | {_mmss(a['duration_s'])} | {a['beats']} |")
    L += ["", "## Who is alive, dead, and what changed", ""]
    st = doc.get("story")
    if st and st.get("curated"):
        L.append(f"(curated story block of {doc['alive_dead_source']})")
        for key, head in (("alive", "Alive"), ("dead", "Dead"), ("changed_from_original", "Changed from the original"),
                          ("locations", "Where things stand"), ("promises", "Promises to keep"), ("running_jokes", "Running jokes")):
            if st.get(key):
                L += ["", f"**{head}**"] + [f"- {x}" for x in st[key]]
        if st.get("dead_may_speak"):
            L += ["", "**Dead but allowed to speak**"] + [f"- {k}: {v}" for k, v in st["dead_may_speak"].items()]
        if st.get("notes"):
            L += ["", st["notes"]]
    else:
        L.append("No segment of this film has a curated story block yet (`story.curated` is false in every handover.json).")
    L += ["", "## The final hook (the last three beats, verbatim)", ""]
    L += [f"- {b['id']} {b['speaker']}: {b['text']}" for b in doc["final_hook"]]
    L += ["", "## Open loops at the end", "", ", ".join(doc["open_loops"]) or "none"]
    L += ["", "## Cast and voices", "", "| speaker | lines | voice | pinned |", "|---|---:|---|---|"]
    L += [f"| {c['speaker']} | {c['lines']} | {c['voice'] or 'NO VOICE'} {('(' + c['voice_id'][:8] + ')') if c['voice_id'] else ''} | {'yes' if c['pinned'] else 'no'} |" for c in doc["cast"]]
    L += ["", "## Chapters", ""]
    for a in segs:
        L.append(f"- {a['id']}: " + "; ".join(f"{c['id']} {c['title'] or ''}".strip() for c in a["chapters"]))
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------- CLI

def _print_findings(fs):
    for f in fs:
        w = f["where"]
        loc = w.get("beat") or w.get("shot") or w.get("chapter") or ""
        print(f"{f['severity'].upper():7} {f['code']:26} {w.get('file', '')} {loc}\n        {f['message']}\n        fix: {f['fix']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="copycat.handover", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("build", "check", "film"):
        sub.add_parser(n).add_argument("project" if n != "film" else "prefix")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        try:
            doc = build(a.project)
        except HandoverError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1
        size = handover_path(a.project).stat().st_size
        print(f"wrote {handover_path(a.project).relative_to(ROOT)} ({size} bytes; story curated: {doc['story'].get('curated')})")
        if size > TARGET_BYTES:
            print(f"WARNING: handover.json is {size} bytes, target is about {TARGET_BYTES}")
        return 0
    if a.cmd == "check":
        fs, sk = check_ex(a.project)
        _print_findings(fs)
        for s in sk:
            print(f"SKIPPED {s['check']}: {s['reason']}")
        errs = sum(f["severity"] == "error" for f in fs)
        print(f"HANDOVER {'FAIL' if errs else 'PASS'} errors={errs} warnings={sum(f['severity'] == 'warning' for f in fs)} skipped={len(sk)}")
        return 1 if errs else 0
    doc = film(a.prefix)
    print(f"wrote {FILMS.relative_to(ROOT)}/{a.prefix}.handover.md and .json ({len(doc['segments'])} segments)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
