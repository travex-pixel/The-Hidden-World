"""Preflight: one validator for narrative AND technical problems, run before audio, before the mapper, before a render.

    python -m copycat.preflight <project> [--json] [--film <prefix>] [--remediate] [--stage script|audio|picture|all]
    python -m copycat.preflight --film naruto-1000y-p3          # every segment of a film, one report

It calls the project's own validators instead of re-implementing them (copycat.script_tools incl. registers + beast, copycat.tells,
copycat.beast film mode, copycat.qa_verify.provenance, copycat.franchise, copycat.handover) and adds the cross-file checks nobody
ran before: speakers vs cast / colours, identifiers, assets vs vault and disk, timing.json / edit.json consistency, voiced vs written
text, counter continuity, handover, film metadata.  Checks whose inputs do not exist yet (no audio, no edit) are listed as `skipped`
with the reason: never as passes.  It never writes to script.json or anything else except, with --remediate,
build/copycat/<p>/preflight/remediation.{json,md}.

Finding = {code, severity: error|warning|info, stage: script|audio|picture, where: {file, beat|shot|chapter [, beats]},
           message (names the beat / shot, quotes the value), rule (which rule, where it is written), fix (a concrete action)}.
Importing callers: `copycat.preflight.run(pid, stage="all", film=None) -> {project, ok, counts, findings, skipped}`.
The code table is in docs/PREFLIGHT.md.  Exit code 1 on any error.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import re
import sys
from pathlib import Path

from . import beast as BS
from . import franchise as FR
from . import handover as H
from . import registers as RG
from . import script_tools as ST
from . import tells as TL

STAGES = ("script", "audio", "picture")
SEVERITIES = ("error", "warning", "info")
RUN_BEAST = True            # tests switch the (slow, timeline-estimating) beast pass off for tiny scripts
FRAME_TOL = 1.0             # shot edges / durations are compared within this many frames
CONTIGUOUS_TOL_S = 0.002
OVERLAP_TOL_S = 0.5         # registers pull a shout 90 ms early; anything under this is the engine's own breath handling
MAX_SHOT_S = 12.0           # qa_verify --plan: "max shot length <= 12 s"

# ----------------------------------------------------------------------------- plumbing


def _rel(p) -> str:
    p = Path(p)
    try:
        return p.resolve().relative_to(H.ROOT.resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def _pdir(pid) -> Path:
    return H.PROJECTS / pid


def _bdir(pid) -> Path:
    return H.BUILD / pid


def _q(text, n=80) -> str:
    t = " ".join(str(text if text is not None else "").split())
    return '"' + (t if len(t) <= n else t[: n - 1] + "…") + '"'


def _readj(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _beats(script):
    chs = script.get("chapters")
    return [(c, b) for c in (chs if isinstance(chs, list) else []) if isinstance(c, dict)
            for b in (c["beats"] if isinstance(c.get("beats"), list) else []) if isinstance(b, dict)]


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


class Report:
    def __init__(self, pid: str, stages):
        self.pid = pid
        self.stages = stages
        self.findings: list[dict] = []
        self.skipped: list[dict] = []

    def want(self, stage) -> bool:
        return stage in self.stages

    def add(self, code, severity, stage, where, message, rule, fix):
        self.findings.append({"code": code, "severity": severity, "stage": stage, "where": {k: v for k, v in where.items() if v is not None},
                              "message": message, "rule": rule, "fix": fix})

    def skip(self, check, stage, reason):
        self.skipped.append({"check": check, "stage": stage, "reason": reason})

    def extend(self, fs):
        for f in fs:
            self.findings.append(f)


def _sfile(pid) -> str:
    return _rel(_pdir(pid) / "script.json")


@contextlib.contextmanager
def _validator_roots():
    """script_tools / beast read their own ROOT: follow handover's (identical to theirs in production; differs only in tests)."""
    old = (ST.ROOT, BS.ROOT)
    ST.ROOT, BS.ROOT = H.ROOT / "copycat", H.ROOT
    try:
        yield
    finally:
        ST.ROOT, BS.ROOT = old


# ----------------------------------------------------------------------------- script stage: identity, metadata, structure

CONTRACT_KEYS = ("id", "domain", "title", "part", "target_wpm", "cast", "chapters")
CHAPTER_KEYS = ("id", "numeral", "title", "card_seconds", "music", "beats")
BEAT_KEYS = ("id", "speaker", "text", "pause_after_ms", "visuals", "camera", "vfx", "sfx")
VISUAL_KEYS = ("subjects", "location", "mood", "shot", "query", "non_canon")
R_CONTRACT = "CONTRACT section 1 (copycat/CONTRACT.md) + handoff/chatgpt-part4/PROMPT.md Stage 3"


def required_keys(parsed):
    keys = list(CONTRACT_KEYS)
    if parsed:
        keys += ["franchise", "segment"]
        if parsed[1] >= 2:
            keys += ["registers", "targets"]
        if parsed[1] >= 3:
            keys += ["beast"]
    return keys


def check_structure(R: Report, pid, script, fr) -> bool:
    """Identity + required keys + ids.  Returns False when the structure is too broken for script_tools to run."""
    f = _sfile(pid)
    ok = True
    parsed = H.parse_pid(pid)
    if script.get("id") != pid:
        R.add("ID_MISMATCH", "error", "script", {"file": f}, f'script.json id {script.get("id")!r} does not match the project folder name {pid!r}',
              R_CONTRACT + ": `id` = the project id (folder name)", f'set "id": "{pid}" in script.json (or move the project to a folder named {script.get("id")!r})')
    missing = [k for k in required_keys(parsed) if k not in script]
    for k in missing:
        sev = "error"
        R.add("META_KEY_MISSING", sev, "script", {"file": f}, f"top-level key {k!r} is missing from script.json",
              R_CONTRACT + " (the required top-level keys)", f'add "{k}" ({_key_hint(k, pid, parsed)})')
        if k in ("chapters", "cast"):
            ok = False
    if parsed:
        prefix, part, seg = parsed
        if "part" in script and script["part"] != part:
            R.add("PART_MISMATCH", "error", "script", {"file": f}, f'script.json part {script["part"]!r} but the project id {pid!r} says part {part}',
                  "naming convention <film>[-pN]-sK (docs/PART3_STRATEGY.md; CONTRACT section 28)", f'set "part": {part} (or rename the project)')
        if "segment" in script and script["segment"] != seg:
            R.add("SEGMENT_MISMATCH", "error", "script", {"file": f}, f'script.json segment {script["segment"]!r} but the project id {pid!r} says segment {seg}',
                  "naming convention <film>[-pN]-sK; PROMPT.md Stage 3 (`segment`)", f'set "segment": {seg} (or rename the project)')
    elif not re.search(r"-s\d+$", pid):
        R.skip("script.segment_identity", "script", f"project id {pid!r} has no -sN suffix (an episode project): part / segment fields are not cross-checked")
    dom = fr.get("domain") if fr else None
    if dom and script.get("domain") and script["domain"] != dom:
        R.add("DOMAIN_MISMATCH", "error", "script", {"file": f}, f'domain {script["domain"]!r} but franchise {fr["id"]!r} is {dom!r}',
              "config/franchises/<franchise>.json `domain`; CONTRACT 'Domain gate'", f'set "domain": "{dom}"')
    chs = script.get("chapters")
    if not isinstance(chs, list) or not chs:
        if "chapters" in script:
            R.add("META_KEY_MISSING", "error", "script", {"file": f}, "chapters is empty or not a list", R_CONTRACT, "give the script at least one chapter with beats")
        return False
    seen_ch = {}
    for c in chs:
        if not isinstance(c, dict):
            R.add("CHAPTER_KEY_MISSING", "error", "script", {"file": f}, f"a chapter entry is {type(c).__name__}, not an object", R_CONTRACT, "chapters are objects with id, numeral, title, card_seconds, music, beats")
            ok = False
            continue
        for k in CHAPTER_KEYS:
            if k not in c:
                R.add("CHAPTER_KEY_MISSING", "error", "script", {"file": f, "chapter": c.get("id")}, f"chapter {c.get('id')!r} has no key {k!r}",
                      R_CONTRACT + " (chapter keys)", f'add "{k}" to chapter {c.get("id")!r}' + (' (use null when it has no card)' if k in ("numeral", "title") else ""))
                ok = ok and k != "beats"
        seen_ch.setdefault(c.get("id"), 0)
        seen_ch[c.get("id")] += 1
    for cid, n in seen_ch.items():
        if n > 1:
            R.add("CHAPTER_ID_DUP", "error", "script", {"file": f, "chapter": cid}, f"chapter id {cid!r} is used by {n} chapters",
                  "CONTRACT section 1: chapter ids are unique (cold_open, ch1, ch2 ...)", "rename the later chapters so every id is unique")
    # beats
    seen: dict = {}
    idx = 0
    prev_n = 0
    gaps = []
    for c, b in _beats(script):
        idx += 1
        bid = b.get("id")
        for k in BEAT_KEYS:
            if k not in b:
                R.add("BEAT_KEY_MISSING", "error", "script", {"file": f, "beat": bid}, f"beat {bid!r} (#{idx}) has no key {k!r}",
                      R_CONTRACT + " (beat keys)", f'add "{k}" to {bid} ({_beat_key_hint(k)})')
                ok = False
        vs = b.get("visuals")
        if isinstance(vs, list):
            for j, v in enumerate(vs):
                for k in VISUAL_KEYS:
                    if not isinstance(v, dict) or k not in v:
                        R.add("BEAT_KEY_MISSING", "error", "script", {"file": f, "beat": bid}, f"{bid} visual #{j + 1} has no key {k!r}",
                              R_CONTRACT + " (visuals[] keys)", f'add "{k}" to that visual (location and shot may be null)')
                        ok = False
                        break
        elif "visuals" in b:
            R.add("BEAT_KEY_MISSING", "error", "script", {"file": f, "beat": bid}, f"{bid} visuals is {type(vs).__name__}, not a list of 1-3 cuts", R_CONTRACT, "make visuals a list of 1-3 objects")
            ok = False
        if not isinstance(bid, str) or not re.fullmatch(r"b\d+", bid):
            R.add("BEAT_ID_INVALID", "error", "script", {"file": f, "beat": bid}, f"beat #{idx} has id {bid!r}", "CONTRACT section 1: beat ids look like b001, unique, ordered", f'rename it to "b{idx:03d}"')
            continue
        n = int(bid[1:])
        if bid in seen:
            R.add("BEAT_ID_DUP", "error", "script", {"file": f, "beat": bid}, f"beat id {bid} is used twice (#{seen[bid]} and #{idx})", "CONTRACT section 1: beat ids are unique", f"renumber so beat #{idx} is b{idx:03d}")
        elif n < prev_n:
            R.add("BEAT_ID_ORDER", "warning", "script", {"file": f, "beat": bid}, f"beat #{idx} has id {bid} but the previous beat is b{prev_n:03d}: ids should increase in script order (the engine uses script order and unique ids, so this is harmless to the build)",
                  "CONTRACT section 1 `id`: unique, ordered; PROMPT.md Stage 3 (b001... unique, ordered)", "renumber the beats in order if you can (also the loop / counter / music_change references to them); leave it if the script is already voiced")
        elif n != prev_n + 1:
            gaps.append((bid, prev_n))
        seen.setdefault(bid, idx)
        prev_n = max(prev_n, n)
    if gaps:
        bid, pn = gaps[0]
        R.add("BEAT_ID_GAP", "warning", "script", {"file": f, "beat": bid, "beats": [g[0] for g in gaps[:20]]},
              f"{len(gaps)} gap(s) in the beat numbering (first: {bid} follows b{pn:03d}); ids stay valid, but PROMPT.md asks for b001... with no holes",
              "PROMPT.md Stage 3 (`id` b001... unique, ordered)", "no action needed if lines were deleted on purpose; renumbering also means updating every loop / counter / music_change reference")
    return ok


def check_shape(R: Report, pid, script) -> bool:
    """Wrong-typed containers / values that every later check would trip over (chapters, beats, ids, text, speaker, numbers).
    Each one becomes a SCRIPT_SHAPE finding naming the place; False = the other checks were not run on this script."""
    f = _sfile(pid)
    ok = True

    def bad(where, msg, fix):
        nonlocal ok
        ok = False
        R.add("SCRIPT_SHAPE", "error", "script", dict(where, file=f), msg, R_CONTRACT + " (value types)", fix)

    def num(v):
        return v is None or _num(v) is not None

    chs = script.get("chapters")
    if "chapters" in script and not isinstance(chs, list):
        bad({}, f"chapters is {type(chs).__name__}, not a list of chapter objects", 'make "chapters" a list: [{"id": "cold_open", "beats": [...]}, ...]')
        chs = []
    if isinstance(script.get("franchise"), (list, dict)):
        bad({}, f"franchise is {type(script['franchise']).__name__}, not a franchise id string", 'use a registered id such as "naruto"')
    if "target_wpm" in script and not num(script["target_wpm"]):
        bad({}, f"target_wpm is {script['target_wpm']!r}, not a number", 'use a number such as 170')
    for ci, c in enumerate(chs or [], 1):
        if not isinstance(c, dict):
            bad({"chapter": f"#{ci}"}, f"chapter #{ci} is {type(c).__name__}, not an object", "chapters are objects with id, numeral, title, card_seconds, music, beats")
            continue
        cid = c.get("id")
        if "id" in c and not isinstance(cid, str):
            bad({"chapter": f"#{ci}"}, f"chapter #{ci} has id {cid!r}, not a string", 'give it a string id such as "ch1"')
        if "card_seconds" in c and not num(c["card_seconds"]):
            bad({"chapter": cid}, f"chapter {cid!r} card_seconds is {c['card_seconds']!r}, not a number", "use a number of seconds (0 for no card)")
        if "beats" in c and not isinstance(c["beats"], list):
            bad({"chapter": cid}, f"chapter {cid!r} beats is {type(c['beats']).__name__}, not a list of beat objects", 'make "beats" a list of beat objects')
            continue
        for bi, b in enumerate(c.get("beats") or [], 1):
            if not isinstance(b, dict):
                bad({"chapter": cid}, f"beat #{bi} of chapter {cid!r} is {type(b).__name__}, not an object", "beats are objects with id, speaker, text, ...")
                continue
            bid = b.get("id")
            w = {"beat": bid if isinstance(bid, str) else f"#{bi} of {cid}"}
            sp = b.get("speaker")
            if "speaker" not in b:
                bad(w, f"beat {w['beat']!r} has no key 'speaker'", 'add "speaker" (an approved speaker key)')
            elif not isinstance(sp, str):
                bad(w, f"beat {w['beat']} speaker is {sp!r}, not a speaker name string", 'use one approved speaker key, e.g. "NARRATOR"')
            if "text" in b:
                t = b["text"]
                if not isinstance(t, str):
                    bad(w, f"beat {w['beat']} text is {type(t).__name__}, not a string", "the spoken words, as one string")
                else:
                    try:
                        t.encode("utf-8")
                    except UnicodeEncodeError:
                        bad(w, f"beat {w['beat']} text contains a lone surrogate (an unpaired \\ud83d-style escape): it cannot be stored or hashed", "replace the broken character (it was half of an emoji or a bad copy-paste)")
            if "pause_after_ms" in b and not num(b["pause_after_ms"]):
                bad(w, f"beat {w['beat']} pause_after_ms is {b['pause_after_ms']!r}, not a number of milliseconds", "use 180 / 300 / 650 (per pause_class)")
            if b.get("spike") is not None and not isinstance(b["spike"], str):
                bad(w, f"beat {w['beat']} spike is {b['spike']!r}, not a spike name", f"use one of {list(BS.SPIKES)} (or remove the key)")
    return ok


def _key_hint(k, pid, parsed):
    if k == "id":
        return f'"{pid}"'
    if k == "part" and parsed:
        return f"{parsed[1]}"
    if k == "segment" and parsed:
        return f"{parsed[2]}"
    return {"franchise": '"naruto"', "domain": '"anime_naruto"', "registers": "true", "beast": "true", "targets": "an object with this segment's targets (words, beats, narr_share ...)",
            "target_wpm": "170", "cast": "an object {SPEAKER: {description}}", "chapters": "a list of chapters", "title": "the film title"}.get(k, "see CONTRACT section 1")


def _beat_key_hint(k):
    return {"id": '"b001"-style id', "speaker": "an approved speaker key", "text": "the spoken words", "pause_after_ms": "180 / 300 / 650 per pause_class",
            "visuals": "1-3 cuts", "camera": "a camera move or null", "vfx": "a list, may be empty", "sfx": "a list, may be empty"}.get(k, "see CONTRACT section 1")


# ----------------------------------------------------------------------------- script stage: speakers

def _cast_config(fr) -> dict:
    p = H.ROOT / fr.get("cast_config", "")
    try:
        return _readj(p).get("cast", {})
    except (OSError, ValueError):
        return {}


def check_speakers(R: Report, pid, script, fr):
    f = _sfile(pid)
    colours = set(fr.get("speaker_colours") or {})
    cast_cfg = _cast_config(fr)
    cast = script.get("cast") or {}
    by: dict = {}
    for _c, b in _beats(script):
        by.setdefault(b.get("speaker"), []).append(b.get("id"))
    cfg_name = fr.get("cast_config", "the franchise cast config")
    for sp, ids in by.items():
        loc = {"file": f, "beat": ids[0], "beats": ids[:20]}
        n = f"{len(ids)} beat(s): {', '.join(map(str, ids[:8]))}{'...' if len(ids) > 8 else ''}"
        if sp not in cast:
            R.add("SPEAKER_NOT_IN_CAST", "error", "script", loc, f"speaker {sp!r} speaks in {n} but is not in the script's own `cast` block",
                  "CONTRACT section 1 (`cast`); script_tools.validate", f'add "{sp}": {{"description": ...}} to cast, or give those beats an approved speaker')
        if sp not in colours:
            R.add("SPEAKER_NO_COLOUR", "error", "script", loc, f"speaker {sp!r} ({n}) has no colour in {fr.get('id')} speaker_colours, so its captions cannot be drawn",
                  f"config/franchises/{fr.get('id')}.json speaker_colours (approved cast)",
                  f"use one of: {', '.join(sorted(colours)[:10])}...; a new speaker needs the owner's approval, a colour and a pinned voice")
        from . import audio_profile as AP, voicecast as VC
        usable = {k: v for k, v in cast_cfg.items() if isinstance(v, dict) and v.get("_id")}   # what voicecast.load_fish_cast keeps
        fb = AP.profile_for(fr.get("id")).get("role_fallback")
        role = VC.resolve_role(usable, sp, None, fb)
        if role not in usable:
            R.add("SPEAKER_NO_VOICE", "error", "script", loc, f"speaker {sp!r} ({n}) cannot be voiced: no entry with a voice id in {cfg_name}, no role fallback and no DEFAULT entry, so the audio engine has nothing to synthesise with",
                  f"copycat/voicecast.py resolve_role / missing_roles; {cfg_name}", f"cast a voice for {sp} (python -m copycat.cast_director) and pin it, or give those lines to an approved speaker")
        elif not usable[role].get("pinned"):
            R.add("SPEAKER_VOICE_UNPINNED", "warning", "script", loc, f"speaker {sp!r} ({n}) would be voiced by role {role!r}, whose voice in {cfg_name} is not pinned: an unpinned voice can change between runs (re-audition / --refresh)",
                  f"{cfg_name} (`pinned: true` keeps a voice across --refresh)", f"listen to the {role} candidates and set pinned: true on the one to keep")
    _check_voice_count(R, f, by, cast_cfg, fr, cfg_name)


def _check_voice_count(R: Report, f, by: dict, cast_cfg: dict, fr: dict, cfg_name: str):
    """Speakers that share one Fish voice (e.g. a clone speaking in Naruto's voice).  qa_verify's cast gate asks for
    min(8, distinct cast voices of the speaking roles) and every role on its cast voice, so sharing by design passes QA;
    reported as info so a share that is NOT intended is seen before any voicing is paid for."""
    from . import audio_profile as AP, voicecast as VC
    usable = {k: v for k, v in cast_cfg.items() if isinstance(v, dict) and v.get("_id")}
    if not usable:
        return
    fb = AP.profile_for(fr.get("id")).get("role_fallback")
    shared = {}
    for sp in by:
        role = VC.resolve_role(usable, sp, None, fb)
        if role in usable:
            shared.setdefault(usable[role]["_id"], []).append(sp)
    share = "; ".join("/".join(sorted(s)) for s in shared.values() if len(s) > 1)
    if share:
        R.add("CAST_SHARED_VOICES", "info", "script", {"file": f},
              f"the script's {len(by)} speakers resolve to {len(shared)} distinct Fish voices in {cfg_name} (shared: {share})",
              f"{cfg_name}; copycat/qa_verify.py cast gate (min(8, cast voices), every role on its cast voice)",
              "nothing to do if the share is intended; otherwise cast and pin a voice of its own for that speaker")


# ----------------------------------------------------------------------------- script stage: script_tools (+ registers + beast) mapped to findings

R_ST = "copycat/script_tools.py validate()/main()"
_DROP = [r"^b\d+: id not unique", r"^b\d+: speaker \S+ not in franchise speakers", r"^b\d+: speaker \S+ not in cast",
         r"^registers: \d+ beat\(s\) without a valid register", r"^registers: narrator outside low/level/drive"]


def _crash_beat(exc):
    """The beat id a validator was processing when it raised (a local `bid` / `b` / `beat` in the innermost frame that has one), or None."""
    found = None
    tb = exc.__traceback__
    while tb is not None:
        loc = tb.tb_frame.f_locals
        for name in ("bid", "beat_id"):
            if isinstance(loc.get(name), str) and re.fullmatch(r"b\d+", loc[name]):
                found = loc[name]
        for name in ("b", "beat", "bt"):
            if isinstance(loc.get(name), dict) and isinstance(loc[name].get("id"), str):
                found = loc[name]["id"]
        tb = tb.tb_next
    return found


def _guard(R: Report, pid, check, fn, *args):
    """Run one check; a crash becomes a VALIDATOR_CRASH finding that names the check and, when known, the beat (never a traceback, never a pass)."""
    try:
        return fn(*args)
    except Exception as e:                                              # noqa: BLE001 - a validator crash is itself a finding
        bid = _crash_beat(e)
        R.add("VALIDATOR_CRASH", "error", "script", {"file": _sfile(pid), "beat": bid, "check": check},
              f"{check} crashed ({type(e).__name__}: {e})" + (f" while processing beat {bid}" if bid else "") + ": the script's shape is not what the validator expects",
              "copycat/preflight.py: a validator that crashes has not validated anything",
              (f"look at beat {bid}: one of its fields has the wrong type; " if bid else "") + f"run `python -m copycat.preflight {pid}` after correcting it (waivers do not apply to a crash)")
        return None


def run_script_tools(pid) -> tuple[list[str], str | None]:
    """The VIOLATION lines of `python -m copycat.script_tools <pid>` (validate + totals + registers + beast), or (None, crash text)."""
    buf = io.StringIO()
    try:
        with _validator_roots(), contextlib.redirect_stdout(buf):
            ST.main([pid])
    except Exception as e:                                              # noqa: BLE001 - a validator crash is itself a finding
        bid = _crash_beat(e)
        return [], f"{type(e).__name__}: {e}" + (f" (while checking beat {bid})" if bid else "")
    return [ln[len("VIOLATION: "):] for ln in buf.getvalue().splitlines() if ln.startswith("VIOLATION: ")], None


def map_violations(R: Report, pid, script, lines):
    f = _sfile(pid)
    bm, prev_cam, order = {}, {}, []
    last = None
    for c, b in _beats(script):
        bm[b.get("id")] = (c, b)
        prev_cam[b.get("id")] = last
        last = b
        order.append(b.get("id"))
    P = ST.profile(script)

    def beat(bid):
        return bm.get(bid, ({}, {}))[1]

    def add(code, sev, bid, msg, rule, fix, extra=None, stage="script"):
        where = {"file": f}
        if bid:
            where["beat"] = bid
        if extra:
            where.update(extra)
        R.add(code, sev, stage, where, msg, rule, fix)

    for ln in lines:
        if any(re.match(p, ln) for p in _DROP):
            continue
        m = re.match(r"^(b\d+): (\d+) chars > (\d+)$", ln)
        if m:
            bid, n, mx = m.group(1), int(m.group(2)), int(m.group(3))
            b = beat(bid)
            add("LINE_LENGTH", "error", bid, f"{bid} {b.get('speaker')} line is {n} chars, over the {mx} char limit: {_q(b.get('text'))}",
                R_ST + f" MAX_CHARS={mx} (CONTRACT section 1: one beat = one breath)", f"cut it to {mx} characters or fewer (about {mx // 6} words), or split it into two beats")
            continue
        m = re.match(r"^(b\d+): narrator beat (\d+) chars < (\d+)$", ln)
        if m:
            bid, n, mn = m.group(1), int(m.group(2)), int(m.group(3))
            add("LINE_LENGTH", "error", bid, f"{bid} narrator line is {n} chars, under the narrator minimum of {mn}: {_q(beat(bid).get('text'))}",
                R_ST + f" narr_min={mn} (script `targets.narr_min`, default {ST.NARR_MIN}; narrator beats must carry a full thought)",
                f"extend it to at least {mn} characters with a concrete detail, or merge it with the neighbouring narrator beat")
            continue
        m = re.match(r"^(b\d+): (\d+) chars < (\d+)$", ln)
        if m:
            bid, n = m.group(1), int(m.group(2))
            mn = P["min_chars"]
            add("LINE_LENGTH", "error", bid, f"{bid} {beat(bid).get('speaker')} line is {n} chars, under the minimum of {mn}: {_q(beat(bid).get('text'))}",
                R_ST + f" min_chars={mn} (script `targets.min_chars`; floor exempt only for {sorted(ST.LOCKED_SHORT)})", f"lengthen the line to at least {mn} characters or merge it into the previous beat")
            continue
        m = re.match(r"^(b\d+): TTS-unfriendly punctuation$", ln)
        if m:
            bid = m.group(1)
            txt = beat(bid).get("text") or ""
            bad = sorted(set(ST.BAD_PUNCT.findall(txt)))
            names = ", ".join(("semicolon ';'" if x == ";" else f"'{x}'") for x in bad) or "a banned mark"
            add("TTS_PUNCTUATION", "error", bid, f"{bid} {beat(bid).get('speaker')} line contains {names}: {_q(txt)}",
                R_ST + " BAD_PUNCT: no ( ) [ ] ; : en/em dash or ellipsis in spoken text (the voice reads them badly); a character's interrupted line may end in ONE em dash",
                "use a full stop or a comma instead; keep stage directions in `direction`, not in `text`")
            continue
        m = re.match(r"^(b\d+): bad camera$", ln)
        if m:
            bid = m.group(1)
            add("CAMERA_VALUE", "error", bid, f"{bid} camera {beat(bid).get('camera')!r} is not a known move", R_ST + " CAMERAS / CONTRACT section 1 `camera`",
                f"use one of {sorted(c for c in ST.CAMERAS if c)} or null")
            continue
        m = re.match(r"^(b\d+): consecutive camera (\S+)$", ln)
        if m:
            bid, cam = m.group(1), m.group(2)
            pb = prev_cam.get(bid)
            add("CAMERA_REPEAT", "error", bid, f"{bid} repeats camera {cam!r} already used by the previous beat {pb.get('id') if pb else '?'}",
                R_ST + " (no identical camera move on consecutive beats)", f"give {bid} a different move from {sorted(c for c in ST.CAMERAS if c and c != cam)} or null")
            continue
        m = re.match(r"^(b\d+): bad (vfx|sfx)$", ln)
        if m:
            bid, kind = m.group(1), m.group(2)
            allowed = ST.VFX if kind == "vfx" else ST.SFX
            bad = [x for x in beat(bid).get(kind, []) if x not in allowed]
            add(f"{kind.upper()}_VALUE", "error", bid, f"{bid} {kind} {bad} not in the {kind} vocabulary", R_ST + f" {kind.upper()} / CONTRACT section 1 `{kind}`", f"use only {sorted(allowed)}")
            continue
        m = re.match(r"^(b\d+): bad pause_class (.+)$", ln)
        if m:
            add("PAUSE_CLASS", "error", m.group(1), f"{m.group(1)} pause_class {beat(m.group(1)).get('pause_class')!r} is not a pause class", R_ST + " PAUSE_CLASSES", f"use one of {sorted(ST.PAUSE_CLASSES)}")
            continue
        m = re.match(r"^(b\d+): pause_after_ms (\S+) != (\d+) for (\w+)$", ln)
        if m:
            add("PAUSE_CLASS", "error", m.group(1), f"{m.group(1)} pause_after_ms is {m.group(2)} but pause_class {m.group(4)!r} means {m.group(3)}", R_ST + f" PAUSE_CLASSES {ST.PAUSE_CLASSES}",
                f"set pause_after_ms to {m.group(3)} or change pause_class")
            continue
        m = re.match(r"^(b\d+): pause out of range$", ln)
        if m:
            add("PAUSE_RANGE", "error", m.group(1), f"{m.group(1)} pause_after_ms {beat(m.group(1)).get('pause_after_ms')!r} outside 0-700", R_ST + " (int, 0-700 ms)", "use 190, 300 or 650 per pause_class")
            continue
        m = re.match(r"^(b\d+): bad music_hit (.+) \(drop \| slam\)$", ln)
        if m:
            add("MUSIC_HIT_VALUE", "error", m.group(1), f"{m.group(1)} music_hit {m.group(2)} is not allowed", R_ST + " MUSIC_HITS; CONTRACT section 23", 'use "drop" or "slam" (or remove the key)')
            continue
        m = re.match(r"^(\S+): bad music (\S+)$", ln)
        if m:
            add("MUSIC_CUE", "error", None, f"chapter {m.group(1)} music {m.group(2)!r} is not a known cue", R_ST + " MUSIC | NARUTO_MUSIC | JP_MUSIC; CONTRACT section 23", f"use one of the Part 3 cues {sorted(BS.music_cues())}", {"chapter": m.group(1)})
            continue
        m = re.match(r"^(\S+): bad music_change (.+)$", ln)
        if m:
            add("MUSIC_CUE", "error", None, f"chapter {m.group(1)} has a bad music_change {m.group(2)}: its cue is unknown or its beat is not in that chapter", R_ST + "; CONTRACT section 23",
                "give every music_change a known cue and a beat id that exists inside the same chapter", {"chapter": m.group(1)})
            continue
        m = re.match(r"^(b\d+): empty text$", ln)
        if m:
            add("TEXT_EMPTY", "error", m.group(1), f"{m.group(1)} has empty text", R_ST, "write the line or delete the beat")
            continue
        m = re.match(r"^(b\d+): digits in text$", ln)
        if m:
            add("TEXT_DIGITS", "error", m.group(1), f"{m.group(1)} contains digits: {_q(beat(m.group(1)).get('text'))}", R_ST + " (numbers are spoken, never typed: PROMPT.md 'Spoken numbers natural')", "spell the number out in words")
            continue
        m = re.match(r"^(b\d+): dialogue attribution in narrator text$", ln)
        if m:
            add("NARRATOR_ATTRIBUTION", "error", m.group(1), f"{m.group(1)} narrator text has an attribution word (said / replied / whispered / shouted / exclaimed): {_q(beat(m.group(1)).get('text'))}",
                R_ST + " BAD_ATTRIB; CONTRACT section 1 (no 'he said')", "drop the attribution: the speaker has their own beat")
            continue
        m = re.match(r"^(b\d+): bad direction (.+)$", ln)
        if m:
            add("DIRECTION_FORMAT", "error", m.group(1), f"{m.group(1)} direction {beat(m.group(1)).get('direction')!r} is not valid", R_ST + " DIRECTION", 'use "" or one or two bracketed cues such as "[softly]" or "[sigh] [softly]"')
            continue
        m = re.match(r"^(b\d+): (bad stamp .+|CANON stamp on a non_canon beat)$", ln)
        if m:
            add("STAMP", "error", m.group(1), f"{m.group(1)}: {m.group(2)}", R_ST + " stamp rules (CONTRACT section 6)", "remove the stamp, or fix its label / note")
            continue
        m = re.match(r"^CANON stamps (\d+) outside (\d+)-(\d+)$", ln)
        if m:
            add("STAMP_COUNT", "error", None, f"{m.group(1)} CANON stamps in the script, expected {m.group(2)}-{m.group(3)}", R_ST + " profile stamps (CONTRACT section 6)", "remove or add stamps to reach the target")
            continue
        m = re.match(r"^(b\d+): visuals count$", ln)
        if m:
            add("VISUALS_COUNT", "error", m.group(1), f"{m.group(1)} has {len(beat(m.group(1)).get('visuals') or [])} visual cuts", R_ST + "; CONTRACT section 1 (1-3 cuts)", "give the beat between 1 and 3 visuals")
            continue
        m = re.match(r"^(b\d+): bad subjects (.+)$", ln)
        if m:
            add("VISUAL_VALUE", "error", m.group(1), f"{m.group(1)} visual subjects {m.group(2)} are not in the franchise's subject vocabulary (or empty)", R_ST + " profile subjects (config/franchises/<f>.json subjects)",
                "use only subject keys from handoff/chatgpt-part4/rules/visual_vocabulary.json")
            continue
        m = re.match(r"^(b\d+): bad (location|mood|shot) (.+)$", ln)
        if m:
            add("VISUAL_VALUE", "error", m.group(1), f"{m.group(1)} visual {m.group(2)} {m.group(3)!r} is not in the vocabulary", R_ST + f" ({m.group(2)} vocabularies; CONTRACT 'Moods' / 'Shot types')",
                {"location": f"use one of {sorted(P['locations'])} or null", "mood": f"use one of {sorted(P['moods'])}", "shot": f"use one of {sorted(ST.SHOTS)} or null"}[m.group(2)])
            continue
        m = re.match(r"^(b\d+): query/non_canon$", ln)
        if m:
            add("VISUAL_VALUE", "error", m.group(1), f"{m.group(1)} has a visual with an empty query or a non-boolean non_canon", R_ST, 'give every visual a query string and "non_canon": true|false')
            continue
        m = re.match(r"^(b\d+): first visual lacks speaker (\S+)$", ln)
        if m:
            add("VISUAL_SPEAKER", "error", m.group(1), f"{m.group(1)}: {m.group(2)} speaks but the first visual's subjects {beat(m.group(1)).get('visuals', [{}])[0].get('subjects')} do not show them",
                R_ST + " speaker_subjects (the speaker is on screen when they talk)", f"put a subject key for {m.group(2)} first in that visual's subjects")
            continue
        m = re.match(r"^(\S+) missing from cast$", ln)
        if m:
            add("CAST_REQUIRED", "error", None, f"{m.group(1)} must be in the script's cast", R_ST + " required_cast", f"add {m.group(1)} to cast")
            continue
        if ln == "revision marker missing":
            add("REVISION_MARKER", "error", None, f'script.json revision is {script.get("revision")!r}, the validator requires 2',
                R_ST + ' `s.get("revision") != 2`. NB handoff/chatgpt-part4/PROMPT.md Stage 3 tells writers "revision (1)", the engine wants 2 (every shipped script has 2)', 'set "revision": 2 (the engine revision) in script.json')
            continue
        m = re.match(r"^(punch zooms > \d+|sfx cues outside .+|total words \d+ outside .+|narrator share .+ outside .+|reveal pauses > \d+|direction coverage .+ outside .+|beats \d+ outside .+|non_canon > 20%)$", ln)
        if m:
            add("SEGMENT_TARGET", "error", None, f"segment total out of range: {ln}", R_ST + " main(): profile / script `targets` (docs/PART3_STRATEGY.md; PROMPT.md section 2)",
                "bring the total back inside the range by adding or trimming beats (the writer's call); if the range itself is wrong set `targets` in script.json")
            continue
        m = re.match(r"^registers: (.+)$", ln)
        if m:
            _map_register(R, pid, script, m.group(1), f)
            continue
        m = re.match(r"^beast: (.+)$", ln)
        if m:
            _map_beast(R, pid, m.group(1), f, script=script)
            continue
        add("SCRIPT_RULE", "error", (re.match(r"^(b\d+)\b", ln) or [None, None])[1], f"script_tools: {ln}", R_ST, "fix the script so copycat.script_tools passes")


def _map_register(R, pid, script, text, f):
    R_RG = "copycat/registers.py check() (CONTRACT section 22)"
    first = (re.search(r"\b(b\d+)\b", text) or [None, None])[1]
    where = {"file": f}
    if first:
        where["beat"] = first
    if text.startswith("three in a row"):
        code, fix = "REGISTER_RUN", "change the register of the middle beat so no three beats in a row share one register"
    elif re.match(r"chapter \S+: (whisper/low|shout/break) ", text):
        code, fix = "REGISTER_CHAPTER_MIX", "rebalance the chapter's registers: at least 20% whisper/low and 14% shout/break"
        where = {"file": f, "chapter": re.match(r"chapter (\S+):", text).group(1)}
    elif text.startswith("chapter") and "no sustained quiet run" in text:
        code, fix = "REGISTER_CHAPTER_MIX", "give the chapter a run of 3+ consecutive whisper/low/level beats"
        where = {"file": f, "chapter": re.match(r"chapter (\S+):", text).group(1)}
    elif re.match(r"(whisper|break): \d+ beats", text):
        code, fix = "REGISTER_COUNT", "use whisper and break at least 6 times each per segment"
    elif "non-speech cues" in text:
        code, fix = "REGISTER_NONSPEECH", "keep laugh / sigh / gasp cues to 8 or fewer per segment (in `direction` only)"
    elif text.startswith("direction contradicts register"):
        code, fix = "REGISTER_DIRECTION", "make `direction` agree with the beat's register (no shouting direction on whisper/low, no whisper direction on drive/shout, no extreme direction on level)"
    else:
        code, fix = "REGISTER_RULE", "see copycat.registers check"
    R.add(code, "error", "script", where, f"registers: {text}", R_RG, fix)


def _map_beast(R, pid, text, f, stage="script", script=None):
    R_BS = "copycat/beast.py + CONTRACT section 23 (THE BEAST SPEC)"
    ids = re.findall(r"\b(b\d{3,})\b", text)
    t = text
    if script is not None and "flash-forward runs" in t:
        ffb = [b.get("id") for _c, b in _beats(script) if b.get("flash_forward")]
        mm = re.search(r"runs ([\d.]+)-([\d.]+) s", t)
        if ffb and mm:
            ids = [ffb[-1] if float(mm.group(2)) > BS.FF_RANGE[1] else ffb[0]]
            t = f"{t} (the flash_forward beats are {ffb[0]}..{ffb[-1]}; the {'last' if ids[0] == ffb[-1] else 'first'} one, {ids[0]}, is the one outside the window)"
            text = t
    rules = [
        (r"flash-forward runs", "BEAST_FLASH_FORWARD", "move the flash_forward beats so the run starts at 0:04-0:05 or later and ends by 0:30 (shorten a beat, trim a pause or drop one flash_forward beat)", ids[:1]),
        (r"flash_forward beats are not one run|no flash_forward|must not be a flash_forward", "BEAST_FLASH_FORWARD", "segment 1 needs one continuous run of flash_forward beats after a title-statement first beat", ids[:1]),
        (r"title statement", "BEAST_TITLE", "make b001 the film title as a statement of 12 words or fewer that ends by 0:06", ids[:1]),
        (r"promise ladder", "BEAST_LADDER", "end the promise ladder (spike beat) by 1:00; mark its beats with \"ladder\": true", ids[:1]),
        (r"first counter tick", "BEAST_FIRST_TICK", "put the first counter tick before 1:15", ids[:1]),
        (r"counter ticks \(need", "BEAST_TICKS", "add `counter` beats (with spike: tick) until the segment has 6 value changes", []),
        (r"ticks \S+ .* min apart", "BEAST_TICK_GAP", "add a counter tick (or move one) so no two ticks are more than 4:00 apart", ids[1:2] or ids[:1]),
        (r"no spike", "BEAST_SPIKE_GAP", "put a `spike` beat (tick | reveal | fight | averted | quote | turn) inside every 3:00 window", ids[-1:]),
        (r"average sentence", "BEAST_SENTENCE", "shorten sentences: the segment average must be 12 words or fewer", []),
        (r"loop", "BEAST_LOOPS", "keep at least two loops open from 0:30 on, and only close a loop that is open (loop_open / loop_close)", ids[:1]),
        (r"midpoint", "BEAST_MIDPOINT", "put a spike between 33:00 and 37:00 of the film (a beat marked `midpoint` must lie there)", ids[:1]),
        (r"end_scene", "BEAST_END_SCENE", "segment 4 ends on one unbroken run of end_scene beats; no end_scene elsewhere", ids[:1]),
        (r"music|Part 3 cue", "BEAST_MUSIC", "use cues from the Part 3 score; at most one `silence` chapter", ids[:1]),
        (r"spike '|music_hit", "BEAST_VALUE", "spike kinds: tick | reveal | fight | averted | quote | turn; music_hit: drop | slam", ids[:1]),
    ]
    for rx, code, fix, bids in rules:
        if re.search(rx, t):
            where = {"file": f}
            if bids:
                where["beat"] = bids[0]
            R.add(code, "error", stage, where, f"beast: {text}", R_BS, fix)
            return
    R.add("BEAST_RULE", "error", stage, {"file": f, **({"beat": ids[0]} if ids else {})}, f"beast: {text}", R_BS, "see python -m copycat.beast check")


def check_registers_values(R: Report, pid, script):
    """Every beat's register against registers.REGISTERS (narrator: low / level / drive), with the offending value quoted."""
    if script.get("registers") is not True:
        return
    f = _sfile(pid)
    bad, nbad = [], []
    for _c, b in _beats(script):
        r = b.get("register")
        if r not in RG.REGISTERS:
            bad.append((b.get("id"), r))
        elif b.get("speaker") == RG.NARRATOR_ROLE and r not in RG.NARRATOR_REGISTERS:
            nbad.append((b.get("id"), r))
    for bid, r in bad:
        R.add("REGISTER_VALUE", "error", "script", {"file": f, "beat": bid}, f"{bid} register {r!r} is not one of {list(RG.REGISTERS)}", "copycat/registers.py REGISTERS; CONTRACT section 22",
              f"set register to one of {list(RG.REGISTERS)} (narrator: {list(RG.NARRATOR_REGISTERS)})")
    for bid, r in nbad:
        R.add("REGISTER_VALUE", "error", "script", {"file": f, "beat": bid}, f"{bid} is a NARRATOR beat with register {r!r}; the narrator only uses {list(RG.NARRATOR_REGISTERS)}",
              "copycat/registers.py NARRATOR_REGISTERS; CONTRACT section 22", f"use one of {list(RG.NARRATOR_REGISTERS)}")


def check_spike_values(R: Report, pid, script):
    f = _sfile(pid)
    for _c, b in _beats(script):
        sp = b.get("spike")
        if sp is not None and (not isinstance(sp, str) or sp not in BS.SPIKES):
            R.add("SPIKE_VALUE", "error", "script", {"file": f, "beat": b.get("id")}, f"{b.get('id')} spike {sp!r} is not a spike kind", "copycat/beast.py SPIKES; CONTRACT section 23",
                  f"use one of {list(BS.SPIKES)} (or remove the key)")


# ----------------------------------------------------------------------------- script stage: house style (tells)

def check_tells(R: Report, pid, script, fr):
    f = _sfile(pid)
    if fr.get("id") != "naruto":
        R.skip("script.tells", "script", f"copycat.tells is the Naruto house-style checker; franchise is {fr.get('id')!r}")
        return
    counts, notes = TL.count(script)
    beats = _beats(script)
    per_beat = {}
    for c, b in beats:
        mini = {"chapters": [{"id": c.get("id"), "beats": [b]}]}
        pc, _n = TL.count(mini)
        for k, v in pc.items():
            if v:
                per_beat.setdefault(k, []).append((b.get("id"), v, b))
    for key, label, cap in TL.CAPS:
        n = counts[key]
        if n <= cap:
            continue
        hits = per_beat.get(key, [])
        ids = [h[0] for h in hits]
        ex = "; ".join(f"{h[0]} {_q(h[2].get('text'), 60)}" for h in hits[:3])
        where = {"file": f}
        if ids:
            where["beat"] = ids[0]
            where["beats"] = ids[:30]
        R.add("TELLS_CAP", "error", "script", where, f"{label}: {n} in the segment, cap is {cap}" + (f". Beats: {', '.join(ids[:10])}{'...' if len(ids) > 10 else ''}. e.g. {ex}" if ids else ""),
              "copycat/tells.py CAPS; handoff/chatgpt-part4/PROMPT.md section 2 'No AI tells'", f"reword {n - cap} or more of those occurrences so the count is at most {cap}")
    fl, op = notes["flow_share"], notes["opener_share"]
    if fl < TL.FLOW_MIN:
        R.add("TELLS_CAP", "error", "script", {"file": f}, f"only {fl:.0%} of narrator beats have a long flowing sentence (>= 14 words), minimum is {TL.FLOW_MIN:.0%}", "copycat/tells.py FLOW_MIN", "let more narrator beats run a 14+ word sentence")
    if op > TL.OPENER_MAX:
        R.add("TELLS_CAP", "error", "script", {"file": f}, f"{op:.0%} of narrator beats open with Naruto / Then / He, maximum is {TL.OPENER_MAX:.0%}", "copycat/tells.py OPENER_MAX", "vary the opening word of narrator beats")


# ----------------------------------------------------------------------------- counters

def scoreboard_spec(pid):
    """(spec dict, source file) from shot_overrides.json `_config.scoreboard`, else plan/cfg_base.json; ({}, None) when there is none."""
    for name in ("shot_overrides.json", "plan/cfg_base.json"):
        p = _pdir(pid) / name
        if p.exists():
            try:
                sb = (_readj(p).get("_config") or {}).get("scoreboard")
            except ValueError:
                continue
            if isinstance(sb, dict):
                return sb, p
    return {}, None


def ledger_from_brief(pid, seg):
    """{start, end, ticks, totals[]} from the brief's machine-findable ledger rows `| N | a -> b | ... | ticks |` and `| SN | time | ... | total |`."""
    p = _pdir(pid) / "brief.md"
    if not p.exists() or not seg:
        return None
    txt = p.read_text(encoding="utf-8")
    out = {}
    m = re.search(rf"^\|\s*{seg}\s*\|\s*([\d,\.]+)\s*(?:→|->)\s*([\d,\.]+)\s*\|(.*)$", txt, re.M)
    if m:
        out["start"], out["end"] = float(m.group(1).replace(",", "")), float(m.group(2).replace(",", ""))
        cells = [c.strip() for c in m.group(3).split("|") if c.strip()]
        if cells and re.fullmatch(r"\d+", cells[-1]):
            out["ticks"] = int(cells[-1])
    totals = []
    for r in re.finditer(rf"^\|\s*S{seg}\s*\|(.*)$", txt, re.M):
        cells = [c.strip() for c in r.group(1).split("|") if c.strip()]
        if cells:
            v = re.sub(r"[*\s,]", "", cells[-1])
            if re.fullmatch(r"\d+(\.\d+)?", v):
                totals.append(float(v))
    if totals:
        out["totals"] = totals
    return out or None


def check_counters(R: Report, pid, script):
    f = _sfile(pid)
    spec, spec_file = scoreboard_spec(pid)
    start = _num(spec.get("start_years"))
    mode = spec.get("mode") or "up"
    prev = start
    vals = []
    for _c, b in _beats(script):
        ct = b.get("counter")
        if ct is None:
            continue
        bid = b.get("id")
        if not isinstance(ct, dict) or _num(ct.get("years")) is None:
            R.add("COUNTER_FORMAT", "error", "script", {"file": f, "beat": bid}, f'{bid} counter {ct!r} is not of the form {{"years": number}}', "CONTRACT section 12 (beat field `counter`)", f'write the counter as {{"years": 100250}} (optionally with "flip")')
            continue
        fl = ct.get("flip")
        if isinstance(fl, dict) and fl.get("mode"):
            mode = fl["mode"]
        y = ct["years"]
        if prev is not None and ((mode != "down" and y < prev) or (mode == "down" and y > prev)):
            R.add("COUNTER_NOT_MONOTONIC", "error", "script", {"file": f, "beat": bid},
                  f"{bid} counter {y:g} goes the wrong way: the previous value is {prev:g} and this film counts {'down' if mode == 'down' else 'up'}",
                  "CONTRACT sections 12 / 24 (the counter only moves in the film's direction; a flip changes direction)",
                  f"set {bid} to a value {'<=' if mode == 'down' else '>='} {prev:g}, or add a flip with mode if the film really turns around here")
        prev = y
        vals.append((bid, y))
    prog = spec.get("progress") if isinstance(spec.get("progress"), dict) else None
    if prog and mode != "down" and _num(prog.get("from")) is not None and _num(prog.get("to")) is not None:
        for bid, y in vals:
            if not prog["from"] <= y <= prog["to"]:
                R.add("COUNTER_RANGE", "error", "script", {"file": f, "beat": bid}, f"{bid} counter {y:g} is outside the badge's progress range {prog['from']:g}-{prog['to']:g} ({_rel(spec_file)})",
                      "CONTRACT section 24 (`progress` bar spans from..to)", "fix the counter value or the scoreboard spec's progress range")
    # brief ledger
    parsed = H.parse_pid(pid)
    led = ledger_from_brief(pid, parsed[2] if parsed else None)
    if led is None:
        R.skip("script.counter_ledger", "script", "brief.md has no machine-findable ledger row (`| N | start → end | ... |`) for this segment")
    elif vals:
        bf = _rel(_pdir(pid) / "brief.md")
        if "end" in led and abs(led["end"] - vals[-1][1]) > 1e-9:
            R.add("COUNTER_LEDGER", "error", "script", {"file": f, "beat": vals[-1][0]}, f"the script's last counter is {vals[-1][1]:g} ({vals[-1][0]}) but the brief's ledger says segment {parsed[2]} ends at {led['end']:g}",
                  f"{bf} counter ledger (the film bible is the source of the numbers)", f"change {vals[-1][0]} to {led['end']:g}, or correct the ledger if the story changed")
        if "start" in led and start is not None and abs(led["start"] - start) > 1e-9:
            R.add("COUNTER_LEDGER", "error", "script", {"file": _rel(spec_file)}, f"scoreboard start_years is {start:g} but the brief's ledger starts segment {parsed[2]} at {led['start']:g}", f"{bf} counter ledger",
                  f"set _config.scoreboard.start_years to {led['start']:g}")
        ev = H.counter_events(script, start)
        if "ticks" in led and led["ticks"] != len(ev):
            R.add("COUNTER_LEDGER", "warning", "script", {"file": f}, f"the ledger lists {led['ticks']} genuine ticks for segment {parsed[2]} but the script has {len(ev)} counter events", f"{bf} counter ledger", "add or remove counter beats (or fix the ledger)")
        tot = led.get("totals") or []
        for k, (bid, y) in enumerate(vals):
            if k < len(tot) and abs(tot[k] - y) > 1e-9:
                R.add("COUNTER_LEDGER", "error", "script", {"file": f, "beat": bid}, f"{bid} is counter tick #{k + 1} with value {y:g} but the ledger's total for that tick is {tot[k]:g}", f"{bf} counter ledger", f"change {bid}'s counter to {tot[k]:g}")
                break
        if tot and len(tot) != len(vals):
            R.add("COUNTER_LEDGER", "warning", "script", {"file": f}, f"the ledger has {len(tot)} tick rows for segment {parsed[2]}, the script has {len(vals)} counter beats", f"{bf} counter ledger", "make the counter beats and ledger rows correspond one to one")
    return spec, spec_file


def check_spec_vs_script(R: Report, pid, script, spec, spec_file):
    """The scoreboard spec (shot_overrides / plan/cfg_base) against the script's first and last counter and the other copy of the spec."""
    if not spec:
        R.skip("picture.scoreboard_spec", "picture", "no _config.scoreboard in shot_overrides.json or plan/cfg_base.json")
        return
    sf = _rel(spec_file)
    vals = [(b.get("id"), b["counter"]["years"]) for _c, b in _beats(script) if isinstance(b.get("counter"), dict) and _num(b["counter"].get("years")) is not None]
    start = _num(spec.get("start_years"))
    parsed = H.parse_pid(pid)
    if start is None and parsed and (parsed[2] > 1 or parsed[1] > 1):
        R.add("SCOREBOARD_SPEC", "warning", "picture", {"file": sf}, f"{pid} is not the first segment but its scoreboard spec has no numeric start_years ({spec.get('start_years')!r}): the badge would first appear on the first counter beat instead of continuing",
              "CONTRACT section 12 (`start_years`: s2-s4 = the previous segment's last value, shown from frame 0)", "set _config.scoreboard.start_years to the previous segment's last counter value")
    if start is not None and vals and (spec.get("mode") or "up") != "down" and vals[0][1] < start:
        R.add("SCOREBOARD_SPEC", "error", "picture", {"file": sf, "beat": vals[0][0]}, f"scoreboard start_years {start:g} is above the script's first counter {vals[0][1]:g} ({vals[0][0]})", "CONTRACT section 12", "lower start_years or raise the first counter beat")
    # the two copies of the config
    other = [p for p in (_pdir(pid) / "shot_overrides.json", _pdir(pid) / "plan" / "cfg_base.json") if p.exists() and p != spec_file]
    for p in other:
        try:
            sb2 = (_readj(p).get("_config") or {}).get("scoreboard")
        except ValueError:
            continue
        if isinstance(sb2, dict):
            for k in ("start_years", "label", "mode", "style"):
                if sb2.get(k) != spec.get(k):
                    R.add("SCOREBOARD_SPEC", "warning", "picture", {"file": _rel(p)}, f"scoreboard {k} is {sb2.get(k)!r} here and {spec.get(k)!r} in {sf}", "CONTRACT section 9 (`_config.scoreboard`: the mapper reads shot_overrides.json)",
                          f"make {_rel(p)} and {sf} agree on {k}")


# ----------------------------------------------------------------------------- film / metadata consistency

def check_film_metadata(R: Report, pid, script, film):
    parsed = H.parse_pid(pid)
    f = _sfile(pid)
    if not parsed:
        R.skip("script.film_metadata", "script", f"project id {pid!r} has no -sN suffix: not a segment of a film")
        return []
    prefix = film or parsed[0]
    if film and film != parsed[0]:
        R.add("FILM_PREFIX", "error", "script", {"file": f}, f"--film {film!r} is not this project's film prefix {parsed[0]!r}", "naming convention <film>[-pN]-sK", f"use --film {parsed[0]} (or pick a project of film {film})")
    sibs = H.sibling_pids(prefix)
    others = [s for s in sibs if s != pid]
    if not others:
        R.skip("script.film_metadata", "script", f"no sibling segments of {prefix} exist yet: nothing to compare title / part / franchise / domain with")
        return sibs
    for key in ("title", "part", "franchise", "domain"):
        diff = []
        for s in others:
            try:
                v = _readj(H.script_path(s)).get(key)
            except (OSError, ValueError):
                continue
            if v != script.get(key):
                diff.append((s, v))
        if diff:
            R.add("METADATA_CONFLICT", "error", "script", {"file": f}, f"{key} is {script.get(key)!r} here but " + "; ".join(f"{s} has {v!r}" for s, v in diff[:3]),
                  "all segments of a film share title / part / franchise / domain (PROMPT.md Stage 3; CONTRACT section 14 join)", f"make {key} identical in every segment of {prefix}")
    nums = sorted(H.parse_pid(s)[2] for s in sibs)
    if nums and nums != list(range(1, nums[-1] + 1)):
        R.add("FILM_SEGMENT_GAP", "warning", "script", {"file": f}, f"film {prefix} has segments {nums} (not consecutive from 1)", "CONTRACT section 14 (four segments s1..s4)", "write the missing segment(s) or check the folder names")
    return sibs


def check_film_beast(R: Report, film_prefix):
    sibs = H.sibling_pids(film_prefix)
    if len(sibs) < 2:
        R.skip("script.beast_film", "script", f"film {film_prefix} has fewer than two segments with a script: film-level beast rules need the joins")
        return
    if not RUN_BEAST:
        return
    try:
        with _validator_roots():
            errs = BS.run(sibs, film=True, out=lambda *_a: None)
    except Exception as e:                                                  # noqa: BLE001
        R.skip("script.beast_film", "script", f"beast film mode failed: {type(e).__name__}: {e}")
        return
    film_only = [e for e in errs if re.match(r"^(film:|no spike|fewer than|\S+ b\d+ is marked midpoint|no end_scene|.*end_scene|no spike between)", e)]
    for e in film_only:
        _map_beast(R, sibs[0], e, _rel(H.PROJECTS / f"{film_prefix}-s*" / "script.json"))


# ----------------------------------------------------------------------------- audio stage

def _tokens(text):
    return str(text or "").split()


def check_audio(R: Report, pid, script, fr):
    d = _bdir(pid) / "audio"
    tp = d / "timing.json"
    parsed_beats = [(b.get("id"), b) for _c, b in _beats(script)]
    sids = [i for i, _b in parsed_beats]
    sf = _sfile(pid)
    if not tp.exists():
        for chk in ("audio.timing", "audio.dialogue", "audio.words", "audio.voice_report"):
            R.skip(chk, "audio", f"{_rel(tp)} does not exist (audio not built yet)")
        return None
    tf = _rel(tp)
    try:
        timing = _readj(tp)
        tb = timing["beats"]
    except (ValueError, KeyError) as e:
        R.add("TIMING_INVALID", "error", "audio", {"file": tf}, f"timing.json cannot be read: {type(e).__name__}: {e}", "CONTRACT section 3", f"rebuild the audio: python -m copycat.produce {pid} --audio")
        return None
    tids = [b.get("id") for b in tb]
    if tids != sids:
        miss = [i for i in sids if i not in set(tids)]
        extra = [i for i in tids if i not in set(sids)]
        first = next((k for k, (a, b) in enumerate(zip(sids, tids)) if a != b), min(len(sids), len(tids)))
        bad = (miss + extra + [sids[first] if first < len(sids) else tids[first]])[0]
        R.add("TIMING_BEATS_MISMATCH", "error", "audio", {"file": tf, "beat": bad},
              f"timing.json has {len(tids)} beats, the script has {len(sids)}; missing from the audio: {miss[:8] or 'none'}; not in the script: {extra[:8] or 'none'}; first difference at position {first + 1}",
              "CONTRACT section 3: timing.json beats = the script's beats, same ids, same order", f"the audio is stale: rebuild it (python -m copycat.produce {pid} --audio; costs Fish calls), or restore the script to what was voiced")
    tmap = {b.get("id"): b for b in tb}
    stale = []
    for bid, b in parsed_beats:
        t = tmap.get(bid)
        if not t:
            continue
        if " ".join(_tokens(t.get("text"))) != " ".join(_tokens(b.get("text"))):
            stale.append(bid)
            R.add("AUDIO_STALE_TEXT", "error", "audio", {"file": tf, "beat": bid}, f"{bid} was voiced as {_q(t.get('text'))} but the script now says {_q(b.get('text'))}",
                  "CONTRACT section 3 (timing.json `text` = the voiced script text); CLAUDE.md policy 3", f"if the script change is intended, re-voice {bid} (python -m copycat.produce {pid} --audio: only changed lines are synthesised); otherwise restore the script text")
        if t.get("speaker") != b.get("speaker"):
            R.add("AUDIO_STALE_SPEAKER", "error", "audio", {"file": tf, "beat": bid}, f"{bid} was voiced by {t.get('speaker')!r} but the script now gives it to {b.get('speaker')!r}", "CONTRACT section 3", f"re-voice {bid} (python -m copycat.produce {pid} --audio) or restore the speaker")
    # timeline sanity
    dur = _num(timing.get("duration"))
    prev_end = 0.0
    for t in tb:
        s, e = _num(t.get("start")), _num(t.get("end"))
        bid = t.get("id")
        if s is None or e is None or e <= s:
            R.add("TIMING_INVALID", "error", "audio", {"file": tf, "beat": bid}, f"{bid} has start {t.get('start')!r}, end {t.get('end')!r}: end must be after start", "CONTRACT section 3", f"rebuild the audio: python -m copycat.produce {pid} --audio")
            continue
        if s < prev_end - OVERLAP_TOL_S:
            R.add("TIMING_OVERLAP", "error", "audio", {"file": tf, "beat": bid}, f"{bid} starts at {s:.2f} s, {prev_end - s:.2f} s before the previous beat ends ({prev_end:.2f} s)", "CONTRACT section 3 (the audio engine owns one continuous timeline)", f"rebuild the audio: python -m copycat.produce {pid} --audio")
        prev_end = max(prev_end, e)
    if dur is None or dur <= 0 or (tb and dur + 0.05 < prev_end):
        R.add("TIMING_INVALID", "error", "audio", {"file": tf}, f"timing.json duration {timing.get('duration')!r} is not positive and >= the last beat's end ({prev_end:.2f} s)", "CONTRACT section 3", f"rebuild the audio: python -m copycat.produce {pid} --audio")
    # counters
    exp = H.counter_events(script, _num(scoreboard_spec(pid)[0].get("start_years")))
    got = {c.get("beat"): c for c in (timing.get("counters") or [])}
    if exp and "counters" not in timing:
        R.add("AUDIO_COUNTER", "info", "audio", {"file": tf}, "timing.json has no `counters` list although the script has counter beats: the mapper falls back to each beat's start time", "CONTRACT section 12 (event time)", "none needed unless the tick sound should be time-aligned: rebuild the audio")
    elif "counters" in timing:
        for bid, y, _k in exp:
            c = got.get(bid)
            if c is None:
                R.add("AUDIO_COUNTER", "warning", "audio", {"file": tf, "beat": bid}, f"counter beat {bid} ({y:g}) has no entry in timing.json counters", "CONTRACT section 12 (`counters`: exported by the audio build)", f"rebuild the audio: python -m copycat.produce {pid} --audio")
            elif _num(c.get("years")) is not None and abs(c["years"] - y) > 1e-9:
                R.add("AUDIO_COUNTER", "error", "audio", {"file": tf, "beat": bid}, f"{bid} counter is {y:g} in the script but {c['years']:g} in timing.json counters", "CONTRACT section 12", f"rebuild the audio: python -m copycat.produce {pid} --audio")
        for bid in got:
            if bid not in {e[0] for e in exp}:
                R.add("AUDIO_COUNTER", "warning", "audio", {"file": tf, "beat": bid}, f"timing.json has a counter entry for {bid} but the script has no value-changing counter on it", "CONTRACT section 12", f"rebuild the audio: python -m copycat.produce {pid} --audio")
    # the voiced record (episode1_beats.json): what text / voice the engine actually sent
    vp = _pdir(pid) / "episode1_beats.json"
    cast_cfg = _cast_config(fr)
    if vp.exists():
        try:
            vb = {b.get("id"): b for b in _readj(vp).get("beats", [])}
        except ValueError:
            vb = {}
        for bid, b in parsed_beats:
            v = vb.get(bid)
            if not v or bid in stale:
                continue
            if " ".join(_tokens(v.get("captionText"))) != " ".join(_tokens(b.get("text"))):
                R.add("AUDIO_STALE_TEXT", "error", "audio", {"file": _rel(vp), "beat": bid}, f"the voiced-lines record says {bid} was {_q(v.get('captionText'))} but the script now says {_q(b.get('text'))}",
                      "episode1_beats.json is the engine's record of what was sent to the voice (CONTRACT section 33; CLAUDE.md policy 5)", f"re-voice {bid} (python -m copycat.produce {pid} --audio) or restore the script text")
            role = v.get("role")
            pin = (cast_cfg.get(role) or {}).get("_id") if role else None
            if pin and v.get("voice_id") and pin != v["voice_id"]:
                R.add("VOICE_CHANGED", "warning", "audio", {"file": _rel(vp), "beat": bid}, f"{bid} ({role}) was voiced with {v['voice_id'][:8]} but the cast config now pins {pin[:8]}", f"{fr.get('cast_config')} (pinned voices)", "re-voice that speaker's lines if the new voice is the intended one")
    else:
        R.skip("audio.voiced_record", "audio", f"{_rel(vp)} does not exist")
    # words.json
    wp = d / "words.json"
    spec_kin = False
    try:
        spec_kin = (_readj(_pdir(pid) / "shot_overrides.json").get("_config") or {}).get("captions") == "kinetic"
    except (OSError, ValueError):
        pass
    if not wp.exists():
        if spec_kin:
            R.add("WORDS_MISSING", "warning", "audio", {"file": _rel(wp)}, "kinetic captions are on but words.json (word alignment) does not exist: every caption is estimated from the beat times",
                  "CONTRACT section 31 (word timing)", f"python -m copycat.words {pid}")
        else:
            R.skip("audio.words", "audio", f"{_rel(wp)} does not exist and the project does not use kinetic captions")
    else:
        try:
            wb = {b.get("id"): b for b in _readj(wp).get("beats", [])}
        except ValueError:
            wb = {}
        noal = []
        for bid, b in parsed_beats:
            w = wb.get(bid)
            if w is None:
                noal.append(bid)
                continue
            if " ".join(x.get("w", "") for x in w.get("words", [])) != " ".join(_tokens(b.get("text"))):
                R.add("WORDS_STALE", "error", "audio", {"file": _rel(wp), "beat": bid}, f"words.json aligned {bid} as {_q(' '.join(x.get('w', '') for x in w.get('words', [])))} but the script says {_q(b.get('text'))}",
                      "CONTRACT section 31 (caption words = the beat's text split on spaces)", f"python -m copycat.words {pid} (re-aligns changed beats)")
            elif w.get("method") != "align":
                noal.append(bid)
        if noal:
            R.add("WORDS_NO_ALIGNMENT", "warning", "audio", {"file": _rel(wp), "beat": noal[0], "beats": noal[:40]},
                  f"{len(noal)} beat(s) have no word alignment (missing from words.json or only estimated): {', '.join(noal[:10])}{'...' if len(noal) > 10 else ''}",
                  "CONTRACT section 31 (kinetic captions light the spoken word from the aligner; estimated timing can drift)", f"python -m copycat.words {pid} --force (needs the aligner in build/asr)")
    # voice_report.json
    rp = d / "voice_report.json"
    if not rp.exists():
        R.skip("audio.voice_report", "audio", f"{_rel(rp)} does not exist")
    else:
        try:
            vr = _readj(rp)
        except ValueError:
            vr = {}
        rev = vr.get("script_revision")
        if rev is not None and script.get("revision") is not None and rev != script.get("revision"):
            R.add("AUDIO_STALE_REVISION", "warning", "audio", {"file": _rel(rp)}, f"the audio was built from script revision {rev} but script.json is revision {script.get('revision')}", "voice_report.json `script_revision`", f"re-voice what changed: python -m copycat.produce {pid} --audio")
        counts = {}
        for k, n in (vr.get("per_voice_line_counts") or {}).items():
            counts[k.split(":", 1)[0]] = counts.get(k.split(":", 1)[0], 0) + n
        want = {}
        for _bid, b in parsed_beats:
            want[b.get("speaker")] = want.get(b.get("speaker"), 0) + 1
        if counts and counts != want:
            diff = {k: (counts.get(k, 0), want.get(k, 0)) for k in set(counts) | set(want) if counts.get(k, 0) != want.get(k, 0)}
            R.add("AUDIO_STALE_COUNTS", "warning", "audio", {"file": _rel(rp)}, "voiced lines per speaker differ from the script: " + ", ".join(f"{k} voiced {a}, script {b}" for k, (a, b) in sorted(diff.items())[:6]),
                  "voice_report.json `per_voice_line_counts` (lines synthesised per speaker)", f"re-voice the changed lines: python -m copycat.produce {pid} --audio")
        flagged = [(str(fc.get("beat")), fc) for fc in vr.get("flagged_clips") or [] if "~" not in str(fc.get("beat"))]
        if flagged:
            R.add("AUDIO_CLIP_FLAGGED", "warning", "audio", {"file": _rel(rp), "beat": flagged[0][0], "beats": [b for b, _ in flagged[:40]]},
                  f"the audio build flagged {len(flagged)} clip(s): " + "; ".join(f"{b} ({fc.get('voice')}: {', '.join(fc.get('problems', []))})" for b, fc in flagged[:6]) + ("..." if len(flagged) > 6 else ""),
                  "voice_report.json `flagged_clips` (clip-level QA of the voice: speech rate outside the normal range)", f"listen to {', '.join(b for b, _ in flagged[:4])}...; re-voice or adjust the line's register / length only if it sounds wrong")
        if vr.get("fallbacks"):
            R.add("VOICE_FALLBACK", "warning", "audio", {"file": _rel(rp)}, f"{len(vr['fallbacks'])} line(s) fell back to another voice: {str(vr['fallbacks'][:3])[:160]}", "voice_report.json `fallbacks`", "check why the pinned voice failed and re-voice those lines")
    return timing


# ----------------------------------------------------------------------------- picture stage

def _never_use(pid):
    p = _pdir(pid) / "frame_inventory.json"
    if not p.exists():
        return None
    try:
        inv = _readj(p)
    except ValueError:
        return None
    out = {}
    for e in inv.get("never_use_in_this_film") or []:
        m = re.match(r"\s*([A-Za-z]+_\d+)\s*(.*)$", str(e))
        if m:
            out[m.group(1)] = m.group(2).strip(" ()") or str(e)
    return out


def _gather_assets(pid, ov, edit):
    """{asset_id: [(file, key)]} from shot_overrides (beat#cut -> asset_id, duo panels) and edit.json (shots, duo / grid panels, insert backdrops)."""
    uses: dict = {}

    def add(aid, f, key):
        if isinstance(aid, str) and aid:
            uses.setdefault(aid, []).append((f, key))
    if ov:
        of = _rel(_pdir(pid) / "shot_overrides.json")
        for k, v in ov.items():
            if k.startswith("_") or not isinstance(v, dict):
                continue
            add(v.get("asset_id"), of, k)
            for pn in (v.get("duo") or {}).get("panels", []) if isinstance(v.get("duo"), dict) else []:
                add(pn.get("asset_id") if isinstance(pn, dict) else None, of, k)
    if edit:
        ef = _rel(_pdir(pid) / "edit.json")
        for s in edit.get("shots", []):
            add(s.get("asset_id"), ef, s.get("id"))
            add(s.get("bg_asset_id"), ef, s.get("id"))
            for pn in s.get("panels") or []:
                add(pn.get("asset_id") if isinstance(pn, dict) else None, ef, s.get("id"))
    return uses


def check_assets(R: Report, pid, fr, ov, edit, scenes):
    uses = _gather_assets(pid, ov, edit)
    if not uses:
        R.skip("picture.assets", "picture", "shot_overrides.json / edit.json name no assets")
        return
    vp = H.ROOT / fr.get("vault_dir", "") / "vault.json"
    if not vp.exists():
        R.skip("picture.assets", "picture", f"vault index {_rel(vp)} does not exist (python -m copycat.produce setup {pid})")
        return
    vault = {a["id"]: a for a in _readj(vp).get("assets", [])}
    never = _never_use(pid)
    if never is None:
        R.skip("picture.never_use", "picture", f"{_rel(_pdir(pid) / 'frame_inventory.json')} does not exist or has no never_use_in_this_film list")
    scene_ids = {s.get("id") for s in (scenes or [])}
    for aid, where in sorted(uses.items()):
        f0, k0 = where[0]
        loc = {"file": f0, ("shot" if f0.endswith("edit.json") else "beat"): k0}
        use_txt = ", ".join(str(k) for _f, k in where[:5]) + ("..." if len(where) > 5 else "")
        if never and aid in never:
            R.add("ASSET_NEVER_USE", "error", "picture", loc, f"asset {aid} is on this film's never-use list ({never[aid]}) but is used by {use_txt}", f"{_rel(_pdir(pid) / 'frame_inventory.json')} never_use_in_this_film",
                  f"replace {aid} on {use_txt} with a frame from the inventory's `needs` list (shot_overrides asset_id), then re-run the mapper")
        if aid.startswith("sc_") and aid not in scene_ids and aid not in vault:
            R.add("SCENE_UNKNOWN", "error", "picture", loc, f"scene {aid} (used by {use_txt}) is not defined in {_rel(_pdir(pid) / 'scenes.json')} and not in the vault", "CONTRACT section 29 (scene builder: sc_* ids come from scenes.json)",
                  f"add the scene to scenes.json (python -m copycat.scene) or point {use_txt} at an existing scene id")
            continue
        a = vault.get(aid)
        if a is None and not aid.startswith("sc_"):
            R.add("ASSET_UNKNOWN", "error", "picture", loc, f"asset {aid} (used by {use_txt}) does not exist in the vault index {_rel(vp)}", "CONTRACT section 2 / 'Domain gate': every asset resolves in the vault", f"pick an id that exists in vault.json for {use_txt} (python -m copycat.vault_fetch lists the vault)")
            continue
        path = H.ROOT / (a.get("path") if a else f"{fr.get('vault_dir')}/images/{aid}.jpg")
        if not path.exists():
            R.add("ASSET_FILE_MISSING", "error", "picture", loc, f"asset {aid} (used by {use_txt}) is in the index but its image file {_rel(path)} is not on disk", "CONTRACT section 2 (`path`); images/ is git-ignored and restored per container",
                  f"python -m copycat.produce setup {pid} (restores vault images and scene composites)")
    if scenes is None:
        R.skip("picture.scenes", "picture", f"{_rel(_pdir(pid) / 'scenes.json')} does not exist: sc_* ids were only checked against the vault")
    check_scene_mattes(R, pid, uses)


def check_scene_mattes(R: Report, pid, uses):
    """A scene composite is rebuilt in every fresh container from its spec, and that build reads the cutout mattes from
    assets/cache/naruto/mattes/. A matte that exists only in one container's working tree (not committed) makes the
    scene unbuildable everywhere else unless rembg can regenerate it (isnet mattes regenerate near-exactly; grabcut ones
    do not). Reported per matte, once, with the shots that depend on it."""
    sc_uses = {aid: w for aid, w in uses.items() if aid.startswith("sc_")}
    if not sc_uses:
        return
    try:
        from . import scene as S, vault_fetch as VF
        specs = S.all_specs()
    except Exception as e:                                                      # noqa: BLE001
        R.skip("picture.scene_mattes", "picture", f"copycat.scene could not be loaded ({type(e).__name__}: {e})")
        return
    need: dict[str, list] = {}
    for aid in sorted(sc_uses):
        if aid not in specs:
            continue
        try:
            miss = VF.untracked_mattes(specs[aid][1])
        except Exception as e:                                                  # noqa: BLE001
            R.skip("picture.scene_mattes", "picture", f"matte tracking could not be checked for {aid} ({type(e).__name__}: {e})")
            return
        for m, present in miss:
            need.setdefault(m, [present, []])[1].append(aid)
    for m, (present, sids) in sorted(need.items()):
        shots = []
        for sid in sids:
            for _f, k in sc_uses[sid]:
                if str(k) not in shots:
                    shots.append(str(k))
        use_txt = ", ".join(shots[:5]) + ("..." if len(shots) > 5 else "")
        where = {"file": m}
        if present:
            R.add("SCENE_MATTE_UNTRACKED", "warning", "picture", where,
                  f"matte {Path(m).name} (scene {', '.join(sids)}; used by {use_txt}) exists only in this working tree: a fresh container cannot rebuild the scene without regenerating it",
                  "assets/cache/naruto/mattes/ holds hand-checked final mattes; they are part of the project data",
                  f"git add -f {m} && commit it on the session branch")
        else:
            R.add("SCENE_MATTE_MISSING", "warning", "picture", where,
                  f"matte {Path(m).name} (scene {', '.join(sids)}; used by {use_txt}) is neither committed nor on disk: `produce setup` must regenerate it (needs rembg; isnet mattes regenerate near-exactly, grabcut/`full` ones may differ)",
                  "assets/cache/naruto/mattes/ holds hand-checked final mattes; they are part of the project data",
                  f"pip install 'rembg[cpu]' && python -m copycat.produce setup {pid}; LOOK at the rebuilt scene, then git add -f {m}")


def check_provenance(R: Report, pid, fr, edit):
    try:
        from . import qa_verify as QV
    except Exception as e:                                                      # noqa: BLE001
        R.skip("picture.provenance", "picture", f"copycat.qa_verify could not be imported ({type(e).__name__}: {e})")
        return
    vp = H.ROOT / fr.get("vault_dir", "") / "vault.json"
    if not vp.exists():
        R.skip("picture.provenance", "picture", f"vault index {_rel(vp)} does not exist")
        return
    vault = _readj(vp)
    wlp = _pdir(pid) / "whitelist.json"
    wl = {k for k in _readj(wlp) if not k.startswith("_")} if wlp.exists() else None
    try:
        ovr = _readj(_pdir(pid) / "shot_overrides.json")
    except (OSError, ValueError):
        ovr = {}
    cfg = ovr.get("_config", {}) if wl is not None else {}
    cap = int((cfg.get("wl") or {}).get("reuse_cap", 4)) if wl is not None else None
    ex = QV.gap_exempt_beats(pid, cfg) if hasattr(QV, "gap_exempt_beats") else set()
    try:
        with _validator_roots():
            P = QV.provenance(edit, vault, fr.get("id"), wl, int(cfg.get("lock_shots") or 8), cap, float(cfg.get("lock_seconds", 45)) if wl is not None else 45.0, ex)
    except Exception as e:                                                      # noqa: BLE001
        R.skip("picture.provenance", "picture", f"qa_verify.provenance failed: {type(e).__name__}: {e}")
        return
    ef = _rel(_pdir(pid) / "edit.json")
    rq = "copycat/qa_verify.py provenance() (the --plan gates; CONTRACT 'Rules')"
    if P["off_domain_assets"]:
        R.add("ASSET_OFF_DOMAIN", "error", "picture", {"file": ef}, f"{P['off_domain_assets']} shot asset(s) fail the domain gate", rq, "replace those assets with ones from the franchise vault (domain gate)")
    if P["shots_without_asset"]:
        R.add("SHOT_NO_ASSET", "error", "picture", {"file": ef}, f"{P['shots_without_asset']} non-card shot(s) have no asset", rq, "assign an asset to each (shot_overrides asset_id), then re-run the mapper")
    for d in P["anti_repetition_detail"]:
        R.add("ASSET_REUSE", "error", "picture", {"file": ef, "shot": d["shot"]}, f"asset {d['asset']} on {d['shot']} is only {d['gap_shots']} shots / {d['gap_s']} s after its previous use",
              rq + "; CONTRACT 'An asset may not repeat within 8 consecutive shots or 45 s' (lock_shots / lock_seconds)", f"use a different asset on {d['shot']} (or a different crop where the whitelist allows reuse), then re-run the mapper")
    for x in P["non_whitelisted"]:
        sid, _, aid = str(x).partition(":")
        R.add("ASSET_NOT_WHITELISTED", "error", "picture", {"file": ef, "shot": sid}, f"asset {aid} on {sid} has no approved label in whitelist.json", "CONTRACT section 8 (whitelist mode: only approved frames)", f"label {aid} in whitelist.json after looking at it, or pick an approved frame")
    for aid in P["assets_over_cap"]:
        R.add("ASSET_OVER_CAP", "error", "picture", {"file": ef}, f"asset {aid} is used more than the reuse cap ({cap})", "CONTRACT section 8 (`reuse_cap`)", f"replace some uses of {aid}")
    if P["repeated_crops"]:
        R.add("CROP_REPEAT", "error", "picture", {"file": ef}, f"{P['repeated_crops']} asset crop(s) are used twice with the same framing", "CONTRACT section 8 (never twice with the same crop)", "give the repeated uses different crops")
    if P["max_shot_s"] > MAX_SHOT_S:
        R.add("SHOT_TOO_LONG", "warning", "picture", {"file": ef}, f"the longest shot is {P['max_shot_s']} s (qa_verify --plan guideline {MAX_SHOT_S:g} s)", rq, "split the shot or add cutaways")


def check_edit(R: Report, pid, script, edit, timing, ov):
    ef = _rel(_pdir(pid) / "edit.json")
    fps = _num(edit.get("fps")) or 30
    tol = FRAME_TOL / fps
    shots = edit.get("shots") or []
    if not shots:
        R.add("EDIT_EMPTY", "error", "picture", {"file": ef}, "edit.json has no shots", "CONTRACT section 4", f"run the mapper: python -m copycat.mapper {pid}")
        return
    ids = {}
    prev = None
    sids = {b.get("id") for _c, b in _beats(script)}
    for k, s in enumerate(shots):
        sid = s.get("id")
        a, b = _num(s.get("start")), _num(s.get("end"))
        if sid in ids:
            R.add("EDIT_SHOT_ID_DUP", "error", "picture", {"file": ef, "shot": sid}, f"shot id {sid} appears twice (#{ids[sid]} and #{k + 1})", "CONTRACT section 4 (shot ids unique)", f"re-run the mapper: python -m copycat.mapper {pid}")
        ids[sid] = k + 1
        if a is None or b is None:
            R.add("EDIT_DURATION", "error", "picture", {"file": ef, "shot": sid}, f"{sid} has start {s.get('start')!r} end {s.get('end')!r}", "CONTRACT section 4", f"re-run the mapper: python -m copycat.mapper {pid}")
            continue
        if b - a <= 0:
            R.add("EDIT_DURATION", "error", "picture", {"file": ef, "shot": sid}, f"{sid} has a non-positive duration: {a:.3f} -> {b:.3f} s", "CONTRACT section 4 (shots cover the programme with positive durations)", f"re-run the mapper: python -m copycat.mapper {pid}")
        if prev is None:
            if abs(a) > CONTIGUOUS_TOL_S:
                R.add("EDIT_START", "error", "picture", {"file": ef, "shot": sid}, f"the first shot {sid} starts at {a:.3f} s, not 0", "CONTRACT section 4 (cover [0, duration])", f"re-run the mapper: python -m copycat.mapper {pid}")
        else:
            d = a - prev[1]
            if d > CONTIGUOUS_TOL_S:
                R.add("EDIT_GAP", "error", "picture", {"file": ef, "shot": sid}, f"gap of {d:.3f} s between {prev[0]} (ends {prev[1]:.3f}) and {sid} (starts {a:.3f})", "CONTRACT section 4 (contiguous, no gaps)", f"re-run the mapper: python -m copycat.mapper {pid}")
            elif d < -CONTIGUOUS_TOL_S:
                R.add("EDIT_OVERLAP", "error", "picture", {"file": ef, "shot": sid}, f"{sid} starts at {a:.3f} s, {-d:.3f} s before {prev[0]} ends ({prev[1]:.3f})", "CONTRACT section 4 (no overlap)", f"re-run the mapper: python -m copycat.mapper {pid}")
        prev = (sid, b)
        if s.get("beat_id") and s["beat_id"] not in sids:
            R.add("EDIT_BEAT_UNKNOWN", "warning", "picture", {"file": ef, "shot": sid}, f"{sid} points at beat {s['beat_id']} which is not in the script", "CONTRACT section 4 (`beat_id`)", f"the edit is stale: re-run the mapper: python -m copycat.mapper {pid}")
    end = prev[1] if prev else 0
    dur = _num(edit.get("duration"))
    if dur is not None and abs(end - dur) > tol:
        R.add("EDIT_END_MISMATCH", "error", "picture", {"file": ef, "shot": prev[0]}, f"the last shot {prev[0]} ends at {end:.3f} s but edit.json duration is {dur:.3f} s", "CONTRACT section 4 (shots cover [0, duration])", f"re-run the mapper: python -m copycat.mapper {pid}")
    if timing is not None and _num(timing.get("duration")) is not None:
        ad = timing["duration"]
        if abs(end - ad) > tol:
            R.add("EDIT_AUDIO_MISMATCH", "error", "picture", {"file": ef, "shot": prev[0]}, f"the last shot ends at {end:.3f} s but the audio is {ad:.3f} s long (more than one frame, 1/{fps:g} s, apart)",
                  "CONTRACT section 4 + qa_verify --plan (edit duration == audio timing duration)", f"the picture plan is stale or the audio changed: re-run the mapper (python -m copycat.mapper {pid})")
        # captions inside the programme
    horizon = dur if dur is not None else end
    for k, c in enumerate(edit.get("captions") or []):
        a, b = _num(c.get("start")), _num(c.get("end"))
        if a is None or b is None or b <= a or a < -CONTIGUOUS_TOL_S or b > horizon + tol:
            R.add("EDIT_CAPTION_RANGE", "error", "picture", {"file": ef}, f"caption #{k + 1} {_q(c.get('text'), 40)} runs {c.get('start')!r} -> {c.get('end')!r}, outside the programme [0, {horizon:.3f}] or empty",
                  "CONTRACT section 4 (captions inside the programme)", f"re-run the mapper: python -m copycat.mapper {pid}")
            break
    if timing is None:
        R.skip("picture.edit_vs_audio", "picture", "no timing.json: the edit's end was not compared with the audio duration")
    # scoreboard in edit vs the script
    sb = edit.get("scoreboard")
    if isinstance(sb, dict):
        spec, _sf = scoreboard_spec(pid)
        exp = [(b.get("id"), b["counter"].get("years")) for _c, b in _beats(script) if isinstance(b.get("counter"), dict)]   # mapper.scoreboard_block: one event per counter beat
        got = [(e.get("beat"), e.get("years")) for e in sb.get("events", [])]
        if sorted(map(str, exp)) != sorted(map(str, got)):
            miss = [x for x in exp if x not in got]
            extra = [x for x in got if x not in exp]
            first = (miss or extra)[0] if (miss or extra) else None
            R.add("SCOREBOARD_EVENTS", "error", "picture", {"file": ef, **({"beat": first[0]} if first else {})},
                  f"edit.json scoreboard events differ from the script's counter beats: missing {miss[:4] or 'none'}; unexpected {extra[:4] or 'none'}",
                  "CONTRACT section 12 (the mapper writes one event per value-changing counter beat)", f"re-run the mapper: python -m copycat.mapper {pid}")
        if _num(spec.get("start_years")) is not None and sb.get("start_years") != spec.get("start_years"):
            R.add("SCOREBOARD_SPEC", "error", "picture", {"file": ef}, f"edit.json scoreboard start_years is {sb.get('start_years')!r} but the project's spec says {spec.get('start_years')!r}", "CONTRACT section 9 (`_config.scoreboard`)", f"re-run the mapper: python -m copycat.mapper {pid}")
    elif any(isinstance(b.get("counter"), dict) for _c, b in _beats(script)):
        R.add("SCOREBOARD_EVENTS", "warning", "picture", {"file": ef}, "the script has counter beats but edit.json has no scoreboard block: no badge will be drawn", "CONTRACT section 12", f"re-run the mapper: python -m copycat.mapper {pid}")


def check_picture(R: Report, pid, script, fr, timing, spec, spec_file):
    pd = _pdir(pid)
    ovp, edp = pd / "shot_overrides.json", pd / "edit.json"
    if not ovp.exists() and not edp.exists():
        for chk in ("picture.assets", "picture.edit", "picture.provenance", "picture.never_use"):
            R.skip(chk, "picture", "neither shot_overrides.json nor edit.json exists yet")
        check_spec_vs_script(R, pid, script, spec, spec_file)
        return
    ov = edit = None
    try:
        ov = _readj(ovp) if ovp.exists() else None
    except ValueError as e:
        R.add("OVERRIDES_JSON", "error", "picture", {"file": _rel(ovp)}, f"shot_overrides.json is not valid JSON: {e}", "CONTRACT section 9", "fix the JSON syntax")
    try:
        edit = _readj(edp) if edp.exists() else None
    except ValueError as e:
        R.add("EDIT_JSON", "error", "picture", {"file": _rel(edp)}, f"edit.json is not valid JSON: {e}", "CONTRACT section 4", f"re-run the mapper: python -m copycat.mapper {pid}")
    scenes = None
    sp = pd / "scenes.json"
    if sp.exists():
        try:
            sc = _readj(sp).get("scenes")
            scenes = sc if isinstance(sc, list) else list((sc or {}).values())
        except ValueError:
            scenes = []
    check_assets(R, pid, fr, ov, edit, scenes)
    check_spec_vs_script(R, pid, script, spec, spec_file)
    if edit is None:
        R.skip("picture.edit", "picture", f"{_rel(edp)} does not exist (run the mapper): shot timing, captions and provenance were not checked")
        return
    check_edit(R, pid, script, edit, timing, ov)
    check_provenance(R, pid, fr, edit)


# ----------------------------------------------------------------------------- run

def _load_fr(R: Report, pid, script):
    try:
        return FR.load(script.get("franchise") or FR.DEFAULT)
    except (OSError, ValueError, TypeError):
        R.add("FRANCHISE_UNKNOWN", "error", "script", {"file": _sfile(pid)}, f"franchise {script.get('franchise')!r} has no config/franchises/<id>.json", "copycat/franchise.py registry", "use a registered franchise id (config/franchises/)")
        return None


def run(pid: str, stage: str = "all", film: str | None = None) -> dict:
    """Run every check for `stage` (script | audio | picture | all).  -> {project, ok, counts{errors,warnings,info,skipped}, findings, skipped}."""
    if stage not in STAGES + ("all",):
        raise ValueError(f"stage must be one of {STAGES + ('all',)}, got {stage!r}")
    stages = STAGES if stage == "all" else (stage,)
    R = Report(pid, stages)
    sp = H.script_path(pid)
    script, loaded = None, False
    if not sp.exists():
        R.add("SCRIPT_MISSING", "error", "script", {"file": _rel(sp)}, f"{_rel(sp)} does not exist", "CONTRACT section 1", "create the segment's script.json")
    else:
        try:
            script, loaded = _readj(sp), True
        except (ValueError, OSError) as e:                               # UnicodeDecodeError is a ValueError
            R.add("SCRIPT_JSON", "error", "script", {"file": _rel(sp)}, f"script.json is not valid JSON: {e}", "CONTRACT section 1", "fix the JSON syntax (the error names the line / column)")
    if loaded and not isinstance(script, dict):
        R.add("SCRIPT_JSON", "error", "script", {"file": _rel(sp)}, f"script.json must be a JSON object, it holds {type(script).__name__}", "CONTRACT section 1", "wrap the script in an object")
        script = None
    if script is None:
        return _result(R)
    fr = _load_fr(R, pid, script)
    if not check_shape(R, pid, script):
        R.skip("script.checks", "script", "values of the wrong type (see the SCRIPT_SHAPE findings): every other check was not run")
        return _result(R)
    structure_ok = check_structure(R, pid, script, fr) if R.want("script") else True
    spec, spec_file = scoreboard_spec(pid)
    if R.want("script"):
        if fr:
            _guard(R, pid, "speaker check", check_speakers, R, pid, script, fr)
        check_registers_values(R, pid, script)
        check_spike_values(R, pid, script)
        if structure_ok and fr:
            lines, crash = run_script_tools(pid)
            if crash:
                bid = re.search(r"while checking beat (b\d+)", crash)
                R.add("VALIDATOR_CRASH", "error", "script", {"file": _sfile(pid), "beat": bid.group(1) if bid else None, "check": "script_tools"},
                      f"copycat.script_tools crashed on this script ({crash}); the script's shape is not what the validator expects", "copycat/script_tools.py (needs every key of CONTRACT section 1)",
                      (f"look at beat {bid.group(1)}: one of its fields has the wrong type (every list-valued key such as sfx, vfx, visuals must be a list, [] when empty); " if bid else "")
                      + f"run `python -m copycat.script_tools {pid}` to see the traceback (waivers do not apply to a crash)")
            else:
                _guard(R, pid, "script_tools mapping", map_violations, R, pid, script, lines)
            if fr:
                _guard(R, pid, "house-style check", check_tells, R, pid, script, fr)
        else:
            R.skip("script.script_tools", "script", "the script's structure is incomplete (see the BEAT_KEY_MISSING / META_KEY_MISSING findings): script_tools, registers, beast and tells were not run")
        _guard(R, pid, "counter check", check_counters, R, pid, script)
        _guard(R, pid, "film metadata check", check_film_metadata, R, pid, script, film)
        if film:
            _guard(R, pid, "film beast check", check_film_beast, R, film)
        got = _guard(R, pid, "handover check", H.check_ex, pid)
        if got:
            fs, sk = got
            R.extend([x for x in fs if x["code"] != "HANDOVER_UNKNOWN_SPEAKER"])
            R.skipped.extend({"check": s["check"], "stage": "script", "reason": s["reason"]} for s in sk)
    timing = None
    if fr and structure_ok:
        if R.want("audio"):
            timing = _guard(R, pid, "audio check", check_audio, R, pid, script, fr)
        elif R.want("picture"):
            tp = _bdir(pid) / "audio" / "timing.json"
            try:
                timing = _readj(tp) if tp.exists() else None
            except (ValueError, OSError):
                timing = None
        if R.want("picture"):
            _guard(R, pid, "picture check", check_picture, R, pid, script, fr, timing, spec, spec_file)
    elif R.want("audio") or R.want("picture"):
        R.skip("audio+picture", "audio" if R.want("audio") else "picture", "the script's structure is incomplete: audio and picture checks were not run")
    return _result(R)


def load_waivers(pid):
    p = _pdir(pid) / "preflight_waivers.json"
    if not p.exists():
        return []
    try:
        w = _readj(p)
    except (ValueError, OSError):
        return []
    raw = (w.get("waivers") if isinstance(w, dict) else w) or []
    return [x for x in raw if isinstance(x, dict)] if isinstance(raw, list) else []


NON_WAIVABLE = {"SCRIPT_MISSING", "SCRIPT_JSON", "SCRIPT_SHAPE", "VALIDATOR_CRASH", "WAIVER_INVALID"}    # "nothing was validated": no waiver can turn these into a pass


def apply_waivers(R: Report):
    """Mark findings matched by preflight_waivers.json {code, where: beat|shot|chapter|"*", reason, by, date}; unmatched waivers warn.
    A waiver without an explicit `where`, or for a code that means "nothing was validated", is reported (WAIVER_INVALID) and waives nothing."""
    ws = load_waivers(R.pid)
    wfile = _rel(_pdir(R.pid) / "preflight_waivers.json")
    valid = []
    for i, w in enumerate(ws):
        why = None
        if not isinstance(w.get("code"), str) or not w["code"]:
            why = "it has no `code`"
        elif w["code"] in NON_WAIVABLE:
            why = f"{w['code']} means the script was not validated and cannot be waived"
        elif not (isinstance(w.get("where"), str) and w["where"].strip()):
            why = "it has no `where` (a beat / shot / chapter id, or \"*\" for every finding of that code)"
        if why:
            R.add("WAIVER_INVALID", "warning", "script", {"file": wfile}, f"waiver #{i + 1} for {w.get('code')!r} is ignored: {why}", "preflight_waivers.json (docs/PREFLIGHT.md 'Waivers')",
                  "write it as {\"code\": ..., \"where\": \"b041\" | \"*\", \"reason\": ..., \"by\": ..., \"date\": ...} or delete it")
        else:
            valid.append((i, w))
    used = set()
    waived = []
    for f in R.findings:
        if f["severity"] == "info" or f["code"] in NON_WAIVABLE:
            continue
        for i, w in valid:
            loc = w["where"]
            wl = f["where"]
            if w.get("code") == f["code"] and (loc == "*" or loc in (wl.get("beat"), wl.get("shot"), wl.get("chapter")) or loc in (wl.get("beats") or [])):
                f["waived"] = {"reason": w.get("reason"), "by": w.get("by"), "date": w.get("date"), "where": loc}
                used.add(i)
                waived.append(f)
                break
    for i, w in valid:
        if i not in used:
            R.add("WAIVER_UNUSED", "warning", "script", {"file": wfile}, f"waiver for {w.get('code')!r} at {w.get('where')!r} ({w.get('reason')!r}) matches no finding",
                  "preflight_waivers.json (docs/PREFLIGHT.md 'Waivers')", "delete the stale waiver (the problem is gone or the location changed)")
    return waived


def _count(findings, skipped):
    live = [f for f in findings if not f.get("waived")]
    return {"errors": sum(f["severity"] == "error" for f in live), "warnings": sum(f["severity"] == "warning" for f in live),
            "info": sum(f["severity"] == "info" for f in live), "waived": sum(bool(f.get("waived")) for f in findings), "skipped": len(skipped)}


def _result(R: Report) -> dict:
    waived = apply_waivers(R)
    order = {s: i for i, s in enumerate(SEVERITIES)}
    stg = {s: i for i, s in enumerate(STAGES)}
    R.findings.sort(key=lambda f: (order[f["severity"]], stg.get(f["stage"], 9)))
    counts = _count(R.findings, R.skipped)
    return {"project": R.pid, "ok": counts["errors"] == 0, "counts": counts, "findings": R.findings, "waived": waived, "skipped": R.skipped}


def run_film(prefix: str, stage: str = "all") -> dict:
    pids = H.sibling_pids(prefix)
    if not pids:
        raise SystemExit(f"no segments with a script for film prefix {prefix!r}")
    res = [run(p, stage, film=prefix) for p in pids]
    findings, skipped, seen = [], [], set()
    for r in res:
        for f in r["findings"]:
            key = (f["code"], f["message"], json.dumps(f["where"], sort_keys=True))
            if key not in seen:                                    # film-level findings repeat in every segment's run
                seen.add(key)
                findings.append(f)
        skipped += [dict(s, project=r["project"]) for s in r["skipped"]]
    order = {s: i for i, s in enumerate(SEVERITIES)}
    findings.sort(key=lambda f: order[f["severity"]])
    counts = _count(findings, skipped)
    return {"project": prefix, "ok": counts["errors"] == 0, "counts": counts, "findings": findings, "waived": [f for f in findings if f.get("waived")], "skipped": skipped, "segments": pids}


# ----------------------------------------------------------------------------- remediation

WRITER_CODES = {"ID_MISMATCH", "PART_MISMATCH", "SEGMENT_MISMATCH", "META_KEY_MISSING", "DOMAIN_MISMATCH", "CHAPTER_KEY_MISSING", "CHAPTER_ID_DUP", "BEAT_KEY_MISSING",
                "BEAT_ID_INVALID", "BEAT_ID_DUP", "BEAT_ID_ORDER", "METADATA_CONFLICT", "FILM_SEGMENT_GAP", "HANDOVER_DEAD_SPEAKS", "COUNTER_FORMAT", "COUNTER_NOT_MONOTONIC",
                "COUNTER_RANGE", "COUNTER_LEDGER", "SPIKE_VALUE", "SCRIPT_RULE", "SCRIPT_SHAPE"}
EDITOR_CODES = {"OVERRIDES_JSON", "EDIT_JSON"}
ENGINE_CODES = {"WAIVER_INVALID", "SPEAKER_NO_COLOUR", "SPEAKER_NO_VOICE", "FRANCHISE_UNKNOWN", "VALIDATOR_CRASH", "SCRIPT_MISSING", "SCRIPT_JSON", "FILM_PREFIX", "VOICE_CHANGED", "VOICE_FALLBACK"}


def actor_of(f: dict) -> str:
    c = f["code"]
    if c in ENGINE_CODES or c.startswith("HANDOVER_") and c != "HANDOVER_DEAD_SPEAKS" or c.startswith(("TIMING_", "AUDIO_", "WORDS_", "EDIT_")):
        return "engine"
    if c in WRITER_CODES:
        return "writer"
    if c in EDITOR_CODES or f["stage"] == "picture" or c.startswith(("ASSET_", "SCENE_", "SCOREBOARD_", "SHOT_", "CROP_", "COUNTER_START")):
        return "editor"
    if f["stage"] == "script":
        return "writer"
    return "engine"


def remediation(res: dict, script: dict | None) -> dict:
    groups = {"writer": [], "editor": [], "engine": []}
    for f in res["findings"]:
        if f["severity"] == "info" or f.get("waived"):
            continue
        groups[actor_of(f)].append(f)
    texts = {}
    for _c, b in _beats(script or {"chapters": []}):
        texts[b.get("id")] = (b.get("speaker"), b.get("text"))
    per_beat: dict = {}
    seg_level = []
    for f in groups["writer"]:
        bids = f["where"].get("beats") or ([f["where"]["beat"]] if f["where"].get("beat") else [])
        if not bids:
            seg_level.append(f)
        for bid in bids:
            per_beat.setdefault(bid, []).append(f)
    lines = [f"Please revise the script of {res['project']} (script.json). Change ONLY the lines listed below, keep every other beat, id, counter and loop exactly as it is, and send back the whole file. Do not rewrite for taste: each item names the rule it breaks.", ""]
    for bid in sorted(per_beat, key=lambda x: (len(str(x)), str(x))):
        sp, tx = texts.get(bid, ("?", ""))
        lines.append(f"{bid} [{sp}] current text: {json.dumps(tx, ensure_ascii=False)}")
        for f in per_beat[bid]:
            lines.append(f"  - rule broken: {f['rule']}")
            lines.append(f"    problem: {f['message']}")
            lines.append(f"    a compliant line needs: {f['fix']}")
        lines.append("")
    if seg_level:
        lines.append("Segment-level items (no single beat):")
        for f in seg_level:
            lines += [f"  - [{f['code']}] {f['message']}", f"    rule: {f['rule']}", f"    needs: {f['fix']}"]
        lines.append("")
    msg = "\n".join(lines).rstrip() + "\n" if (per_beat or seg_level) else "Nothing for the writer to change."
    return {"project": res["project"], "ok": res["ok"], "counts": res["counts"], "actors": groups, "writer_message": msg}


def write_remediation(res: dict, pid: str) -> tuple[Path, Path]:
    script = None
    try:
        script = _readj(H.script_path(pid))
    except (OSError, ValueError):
        pass
    rem = remediation(res, script)
    out = _bdir(pid) / "preflight"
    out.mkdir(parents=True, exist_ok=True)
    jp, mp = out / "remediation.json", out / "remediation.md"
    jp.write_text(json.dumps(rem, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md = [f"# Preflight remediation: {pid}", "", f"errors={res['counts']['errors']} warnings={res['counts']['warnings']} skipped={res['counts']['skipped']}", ""]
    titles = {"writer": "Writer (script content)", "editor": "Editor (picture plan, assets, scoreboard)", "engine": "Engine / production (audio build, configs, handover)"}
    for who in ("writer", "editor", "engine"):
        fs = rem["actors"][who]
        md += [f"## {titles[who]}: {len(fs)} finding(s)", ""]
        for f in fs:
            w = f["where"]
            loc = w.get("beat") or w.get("shot") or w.get("chapter") or w.get("file")
            md += [f"- **{f['severity']} {f['code']}** ({loc}): {f['message']}", f"  - fix: {f['fix']}"]
        md.append("")
        if who == "writer":
            md += ["### Ready-to-paste message for the writer", "", "```text", rem["writer_message"].rstrip(), "```", ""]
    mp.write_text("\n".join(md), encoding="utf-8")
    return jp, mp


# ----------------------------------------------------------------------------- CLI

def format_human(res: dict) -> str:
    out = []
    for sev in SEVERITIES:
        fs = [f for f in res["findings"] if f["severity"] == sev]
        if not fs:
            continue
        out.append(f"== {sev.upper()}S ({len(fs)})" if sev != "info" else f"== INFO ({len(fs)})")
        for f in fs:
            w = f["where"]
            loc = w.get("beat") or w.get("shot") or w.get("chapter") or ""
            tag = "WAIVED " if f.get("waived") else ""
            out.append(f"{tag}{f['code']:24} [{f['stage']}] {Path(w.get('file', '')).name}{(' ' + loc) if loc else ''}: {f['message']}")
            out.append(f"    waiver ({f['waived']['by']}, {f['waived']['date']}): {f['waived']['reason']}" if f.get("waived") else f"    fix: {f['fix']}")
    if res["skipped"]:
        out.append(f"== SKIPPED ({len(res['skipped'])})")
        for s in res["skipped"]:
            out.append(f"{s['check']:24} [{s['stage']}] {(s['project'] + ': ') if s.get('project') else ''}{s['reason']}")
    c = res["counts"]
    out.append(f"PREFLIGHT {'PASS' if res['ok'] else 'FAIL'} errors={c['errors']} warnings={c['warnings']} skipped={c['skipped']}" + (f" waived={c['waived']}" if c.get("waived") else ""))
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="copycat.preflight", description=__doc__.split("\n\n")[0])
    ap.add_argument("project", nargs="?", help="project id, e.g. naruto-1000y-p4-s1 (optional with --film: then every segment of the film is checked)")
    ap.add_argument("--json", action="store_true", help="print one JSON object {project, ok, counts, findings, skipped}")
    ap.add_argument("--film", help="film prefix (e.g. naruto-1000y-p3): adds film-level checks (beast film rules, metadata across segments)")
    ap.add_argument("--remediate", action="store_true", help="write build/copycat/<p>/preflight/remediation.{json,md}: findings grouped by who must act")
    ap.add_argument("--stage", default="all", choices=list(STAGES) + ["all"])
    a = ap.parse_args(argv)
    if not a.project and not a.film:
        ap.error("give a project id or --film <prefix>")
    if a.project:
        res = run(a.project, a.stage, a.film)
        rem_pid = a.project
    else:
        res = run_film(a.film, a.stage)
        rem_pid = None
    if a.remediate:
        pids = [a.project] if a.project else res["segments"]
        for pid in pids:
            sub = res if a.project else run(pid, a.stage, a.film)
            jp, mp = write_remediation(sub, pid)
            if not a.json:
                print(f"remediation: {_rel(jp)}, {_rel(mp)}")
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(format_human(res))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
