"""THE BEAST SPEC validator (docs/PART3_STRATEGY.md section 2; the Part 3 bibles' "THE BEAST SPEC").

    python -m copycat.beast check <project>                          # one segment
    python -m copycat.beast check --film <p-s1> <p-s2> <p-s3> <p-s4>   # a film (or: --film naruto-1000y-p3 = its -s1..-s4 that exist)

Times: `build/copycat/<project>/audio/timing.json` when it exists and matches the script's beats; otherwise an estimate made with
the audio engine's own timeline (`audio_drama.build_timeline`: lead-in, card gaps, pause classes, register breaths, counter pauses)
from speech at 165 words a minute (+1 s for a [laughing] / [sigh] / [gasping] cue).  In --film mode the segments are laid end to
end (the joined film's clock).

Countable rules (a breach is listed and the exit code is 1):
  segment 1  title statement = the first beat, <= 12 words, ends by 0:06 | flash_forward beats inside 0:05-0:30 | the promise ladder
             (beats with "ladder": true, else the narrator run right after the flash-forward, up to its first spike) ends by 1:00 |
             first counter tick by 1:15
  every seg  >= 6 counter ticks (a value change: tick, flip or moment) | ticks never more than 4:00 apart | a `spike` beat in every
             3:00 window | average sentence <= 12 words | chapter `music` keys from the Part 3 score, `music_hit` drop | slam,
             `spike` kinds tick | reveal | fight | averted | quote | turn, at most one `silence` chapter
  loops      `loop_open` / `loop_close` (id or list of ids) span the film in order: a close needs an open loop; from 0:30 of segment 1
             to the end of the film at least TWO loops are open (single segments start from `loops_carried` or the earlier segments)
  film       a spike between 33:00 and 37:00 of the film (the midpoint) | segment 4 ends on `end_scene` beats (one run, to the end)
Prints a compact spike map (minute: spike kinds, T = tick, R reveal, F fight, A averted, Q quote, U turn).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WPM = 165.0
CUE_EXTRA_S = 1.0
SPIKES = {"tick": "T", "reveal": "R", "fight": "F", "averted": "A", "quote": "Q", "turn": "U"}
MUSIC = {"shakuhachi_mist", "koto_grief", "shamisen_chase", "taiko_war", "temple_dread", "festival_triumph", "silence"}
MUSIC_HITS = {"drop", "slam"}
WINDOW_S, TICK_GAP_S, MIN_TICKS = 180.0, 240.0, 6
TITLE_WORDS, TITLE_END_S = 12, 6.0
FF_RANGE = (5.0, 30.0)
LADDER_END_S, FIRST_TICK_S = 60.0, 75.0
LOOPS_FROM_S, MIN_LOOPS = 30.0, 2
MIDPOINT = (33 * 60.0, 37 * 60.0)
SENTENCE_WORDS = 12.0
_CUE = re.compile(r"\[(laughing|sigh|gasping)\]", re.I)


def music_cues():
    try:
        from .score_jp import CUES
        return MUSIC | set(CUES)
    except Exception:
        return set(MUSIC)


def load_script(pid):
    return json.loads((ROOT / "copycat/projects" / pid / "script.json").read_text())


def words(text):
    return len(re.findall(r"[A-Za-z0-9'’,.-]+", text or ""))


def _ids(v):
    return [] if not v else ([v] if isinstance(v, str) else list(v))


def estimate(pid, script):
    """timing dict {"beats": [{id, start, end}], "duration", "estimated": bool} for a project."""
    p = ROOT / "build/copycat" / pid / "audio/timing.json"
    ids = [b["id"] for c in script["chapters"] for b in c["beats"]]
    if p.exists():
        t = json.loads(p.read_text())
        if [b["id"] for b in t["beats"]] == ids:
            return dict(t, estimated=False)
    from . import audio_drama as AD, audio_profile as AP, franchise as FR, registers as RG
    prof = AP.profile_for(script.get("franchise") or FR.id_for_project(pid))
    if RG.enabled(script):
        prof = RG.profile(prof)
    try:
        odo = AD.odometer_config(pid, script)
    except Exception:
        odo = None
    if odo is not None:
        prof = {**prof, "odo": odo}
    sr = AD.SR
    dur = {}
    for c in script["chapters"]:
        for b in c["beats"]:
            s = words(b.get("text")) * 60.0 / WPM + (CUE_EXTRA_S if _CUE.search(f"{b.get('direction') or ''} {b.get('direction2') or ''}") else 0.0)
            dur[b["id"]] = int(round(max(s, 0.3) * sr))
    tl = AD.build_timeline(script["chapters"], dur, sr=sr, prof=prof)
    return dict(beats=tl["beats"], cards=tl["cards"], duration=tl["duration"], estimated=True)


def mmss(t):
    t = max(0.0, float(t))
    return f"{int(t // 60)}:{int(t % 60):02d}"


def sentences(text):
    parts = [p for p in re.split(r"(?<=[.!?])\s+|[.!?]+$", (text or "").strip()) if p and words(p)]
    return parts


class Seg:
    def __init__(self, pid, offset=0.0, script=None):
        self.pid = pid
        self.script = script if script is not None else load_script(pid)
        self.timing = estimate(pid, self.script)
        self.offset = offset
        tb = {b["id"]: b for b in self.timing["beats"]}
        self.beats = []
        for c in self.script["chapters"]:
            for b in c["beats"]:
                t = tb[b["id"]]
                self.beats.append(dict(b, _ch=c["id"], _t0=float(t["start"]) + offset, _t1=float(t["end"]) + offset))
        self.duration = float(self.timing["duration"])
        self.segment = self.script.get("segment")

    @property
    def end(self):
        return self.offset + self.duration


def counter_events(seg, start=None):
    """[(time, beat, kind)] of counter beats that change the value (the picture's ticks / flips / moments)."""
    out, cur = [], start
    for b in seg.beats:
        c = b.get("counter")
        if not c:
            continue
        y = float(c.get("years", 0))
        if cur is not None and abs(y - cur) < 1e-9 and not c.get("flip"):
            continue
        out.append((b["_t0"], b["id"], "flip" if c.get("flip") else "tick"))
        cur = y
    return out


def start_value(pid):
    try:
        ov = json.loads((ROOT / "copycat/projects" / pid / "shot_overrides.json").read_text())
        v = ((ov.get("_config") or {}).get("scoreboard") or {}).get("start_years")
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
    except (OSError, ValueError):
        return None


def check_segment(seg, errs, notes, first_segment):
    """Per-segment rules (times on seg's own clock + offset)."""
    sid = seg.pid
    o = seg.offset
    bs = seg.beats
    cues = music_cues()
    for c in seg.script["chapters"]:
        if c.get("music") not in cues:
            errs.append(f"{sid} {c['id']}: music {c.get('music')!r} is not a Part 3 cue")
        for m in c.get("music_changes") or []:
            if m.get("cue") not in cues:
                errs.append(f"{sid} {c['id']}: music change {m.get('cue')!r} is not a Part 3 cue")
    if sum(1 for c in seg.script["chapters"] if c.get("music") == "silence") > 1:
        errs.append(f"{sid}: more than one chapter opens on 'silence'")
    for b in bs:
        if b.get("music_hit") is not None and b["music_hit"] not in MUSIC_HITS:
            errs.append(f"{sid} {b['id']}: music_hit {b['music_hit']!r} (drop | slam)")
        if b.get("spike") is not None and b["spike"] not in SPIKES:
            errs.append(f"{sid} {b['id']}: spike {b['spike']!r} ({' | '.join(SPIKES)})")
    # sentences
    sents = [s for b in bs for s in sentences(b.get("text"))]
    avg = sum(words(s) for s in sents) / max(len(sents), 1)
    notes.append(f"{sid}: {len(sents)} sentences, average {avg:.1f} words")
    if avg > SENTENCE_WORDS:
        errs.append(f"{sid}: average sentence {avg:.1f} words (max {SENTENCE_WORDS:g})")
    # counter ticks
    ev = counter_events(seg, start_value(sid))
    if len(ev) < MIN_TICKS:
        errs.append(f"{sid}: {len(ev)} counter ticks (need {MIN_TICKS})")
    for (ta, ba, _), (tb_, bb, _) in zip(ev, ev[1:]):
        if tb_ - ta > TICK_GAP_S:
            errs.append(f"{sid}: ticks {ba} {mmss(ta - o)} -> {bb} {mmss(tb_ - o)} are {(tb_ - ta) / 60:.1f} min apart (max 4:00)")
    if first_segment:
        b0 = bs[0]
        n0 = words(b0.get("text"))
        if n0 > TITLE_WORDS:
            errs.append(f"{sid} {b0['id']}: title statement has {n0} words (max {TITLE_WORDS})")
        if b0["_t1"] - o > TITLE_END_S:
            errs.append(f"{sid} {b0['id']}: title statement ends at {b0['_t1'] - o:.1f} s (by {TITLE_END_S:g} s)")
        if b0.get("flash_forward"):
            errs.append(f"{sid} {b0['id']}: the title statement must not be a flash_forward beat")
        ff = [b for b in bs if b.get("flash_forward")]
        if not ff:
            errs.append(f"{sid}: no flash_forward beats in the cold open")
        else:
            a, z = ff[0]["_t0"] - o, ff[-1]["_t1"] - o
            notes.append(f"{sid}: flash-forward {a:.1f}-{z:.1f} s, {len(ff)} beats")
            if a < FF_RANGE[0] - 1.0 or z > FF_RANGE[1]:
                errs.append(f"{sid}: flash-forward runs {a:.1f}-{z:.1f} s (inside {FF_RANGE[0]:g}-{FF_RANGE[1]:g} s)")
            idx = [i for i, b in enumerate(bs) if b.get("flash_forward")]
            if idx != list(range(idx[0], idx[-1] + 1)):
                errs.append(f"{sid}: flash_forward beats are not one run")
            lad = [b for b in bs if b.get("ladder")]
            if not lad:
                k = idx[-1] + 1
                while k < len(bs) and bs[k]["speaker"] == "NARRATOR" and not bs[k].get("counter"):
                    lad.append(bs[k])
                    k += 1
                    if lad[-1].get("spike"):                  # the last rung (the thumbnail's image) is the spike
                        break
            if not lad:
                errs.append(f"{sid}: no promise ladder after the flash-forward (mark it with \"ladder\": true)")
            else:
                le = lad[-1]["_t1"] - o
                notes.append(f"{sid}: promise ladder {lad[0]['id']}..{lad[-1]['id']} ends {le:.1f} s")
                if le > LADDER_END_S:
                    errs.append(f"{sid}: promise ladder ends at {mmss(le)} (by 1:00)")
        if ev and ev[0][0] - o > FIRST_TICK_S:
            errs.append(f"{sid}: first counter tick {ev[0][1]} at {mmss(ev[0][0] - o)} (by 1:15)")
    return ev


def spikes_of(segs):
    return [(b["_t0"], b["id"], b["spike"], s.pid) for s in segs for b in s.beats if b.get("spike")]


def check_spike_windows(segs, errs, film):
    sp = spikes_of(segs)
    edges = [(segs[0].offset, None, None, segs[0].pid)] + sp + [(segs[-1].end, None, None, segs[-1].pid)]
    for (ta, ba, _, pa), (tb_, bb, _, pb) in zip(edges, edges[1:]):
        if tb_ - ta > WINDOW_S:
            where = f"{pa} {mmss(ta - segs[0].offset)}" + (f" ({ba})" if ba else " (start)")
            errs.append(f"no spike for {(tb_ - ta) / 60:.1f} min: {where} -> {mmss(tb_ - segs[0].offset)}" + (f" ({bb})" if bb else " (end)"))


def carried_loops(seg):
    """Loops open at the start of a single segment: `loops_carried` in its script, else the earlier segments' ledgers."""
    if "loops_carried" in seg.script:
        return list(seg.script["loops_carried"])
    m = re.match(r"(.*-s)(\d+)$", seg.pid)
    if not m or int(m.group(2)) <= 1:
        return []
    open_ = []
    for k in range(1, int(m.group(2))):
        pid = f"{m.group(1)}{k}"
        try:
            sc = load_script(pid)
        except OSError:
            return None
        for c in sc["chapters"]:
            for b in c["beats"]:
                for i in _ids(b.get("loop_close")):
                    if i in open_:
                        open_.remove(i)
                for i in _ids(b.get("loop_open")):
                    if i not in open_:
                        open_.append(i)
    return open_


def check_loops(segs, errs, notes, carried):
    open_ = list(carried or [])
    t_from = segs[0].offset + LOOPS_FROM_S if (segs[0].segment in (1, None) and not carried) else segs[0].offset
    low = []
    first_open = None
    for s in segs:
        for b in s.beats:
            for i in _ids(b.get("loop_close")):
                if i in open_:
                    open_.remove(i)
                elif carried is not None:
                    errs.append(f"{s.pid} {b['id']}: loop_close {i!r} but that loop is not open")
            for i in _ids(b.get("loop_open")):
                if i in open_:
                    notes.append(f"{s.pid} {b['id']}: loop {i!r} opened again while open")
                else:
                    open_.append(i)
                    first_open = first_open if first_open is not None else b["_t0"]
            if b["_t1"] > t_from and len(open_) < MIN_LOOPS:
                low.append((s.pid, b["id"], b["_t0"] - s.offset, len(open_)))
    if segs[0].segment in (1, None) and not carried and (first_open is None or first_open - segs[0].offset > LOOPS_FROM_S):
        errs.append(f"{segs[0].pid}: the first loop opens at {mmss((first_open or 1e9) - segs[0].offset) if first_open else 'never'} (by 0:30)")
    if low:
        a, z = low[0], low[-1]
        errs.append(f"fewer than {MIN_LOOPS} loops open at {len(low)} beats, first {a[0]} {a[1]} {mmss(a[2])} ({a[3]} open), "
                    f"last {z[0]} {z[1]} {mmss(z[2])}")
    notes.append(f"loops open at the end: {', '.join(open_) or 'none'}")
    return open_


def check_film(segs, errs, notes):
    mid = [x for x in spikes_of(segs) if MIDPOINT[0] <= x[0] <= MIDPOINT[1]]
    if segs[-1].end < MIDPOINT[1]:
        notes.append(f"film is {mmss(segs[-1].end)} so far: midpoint check needs the segments up to 37:00")
    elif not mid:
        errs.append("no spike between 33:00 and 37:00 of the film (the midpoint)")
    else:
        notes.append(f"midpoint: {len(mid)} spikes {mmss(mid[0][0])}-{mmss(mid[-1][0])} ({', '.join(sorted({k for _t, _b, k, _p in mid}))})")
    for b in [b for s in segs for b in s.beats if b.get("midpoint")]:
        if not MIDPOINT[0] <= b["_t0"] <= MIDPOINT[1]:
            errs.append(f"{b['id']} is marked midpoint at {mmss(b['_t0'])} (33:00-37:00)")


def check_end_scene(seg, errs, notes, last):
    bs = seg.beats
    idx = [i for i, b in enumerate(bs) if b.get("end_scene")]
    if not last:
        if idx:
            errs.append(f"{seg.pid}: end_scene beats outside the last segment")
        return
    if not idx:
        errs.append(f"{seg.pid}: no end_scene beats at the end")
        return
    if idx != list(range(idx[0], len(bs))):
        errs.append(f"{seg.pid}: end_scene beats must be one run that ends the segment")
    d = seg.end - bs[idx[0]]["_t0"]
    notes.append(f"{seg.pid}: end scene {len(idx)} beats, {d:.1f} s")
    if not 12.0 <= d <= 25.0:
        notes.append(f"{seg.pid}: end scene runs {d:.1f} s (the design holds 15-20 s)")


def spike_map(segs, out=print):
    sp = spikes_of(segs)
    if not sp:
        out("spike map: no spikes")
        return
    t0 = segs[0].offset
    n = int((segs[-1].end - t0) // 60) + 1
    cells = []
    for m in range(n):
        k = "".join(SPIKES[s[2]] for s in sp if m * 60 <= s[0] - t0 < (m + 1) * 60) or "-"
        cells.append(f"{m:>2}:{k}")
    out("spike map (minute: T tick R reveal F fight A averted Q quote U turn)")
    for i in range(0, len(cells), 10):
        out("  " + " ".join(f"{c:<9}" for c in cells[i:i + 10]).rstrip())


def run(pids, film=False, out=print):
    errs, notes = [], []
    segs, off = [], 0.0
    for pid in pids:
        s = Seg(pid, off)
        segs.append(s)
        off = s.end if film else 0.0
    if not film:
        s = segs[0]
        carried = carried_loops(s)
        first = s.segment == 1 or (s.segment is None and any(b.get("flash_forward") for b in s.beats))
        check_segment(s, errs, notes, first)
        check_spike_windows([s], errs, False)
        check_loops([s], errs, notes, carried)
        last = s.segment == 4 or any(b.get("end_scene") for b in s.beats)
        check_end_scene(s, errs, notes, last)
        if s.segment and s.segment > 1:
            notes.append("film-level rules (midpoint, ticks across joins) need --film")
    else:
        for k, s in enumerate(segs):
            check_segment(s, errs, notes, k == 0)
        check_spike_windows(segs, errs, True)
        check_loops(segs, errs, notes, [])
        for k, s in enumerate(segs):
            check_end_scene(s, errs, notes, k == len(segs) - 1 and len(segs) == 4)
        evs = []
        for s in segs:
            evs += counter_events(s, start_value(s.pid))
        for (ta, ba, _), (tb_, bb, _) in zip(evs, evs[1:]):
            if tb_ - ta > TICK_GAP_S and not any(f"-> {bb} " in e for e in errs):
                errs.append(f"film: ticks {ba} {mmss(ta)} -> {bb} {mmss(tb_)} are {(tb_ - ta) / 60:.1f} min apart (max 4:00)")
        check_film(segs, errs, notes)
    est = [s.pid for s in segs if s.timing.get("estimated")]
    out(f"[beast] {' + '.join(pids)}: {mmss(segs[-1].end if film else segs[0].duration)} "
        f"({'estimated at %g wpm' % WPM if est else 'timing.json'}{'; estimated: ' + ', '.join(est) if est and len(est) < len(segs) else ''})")
    spike_map(segs if film else segs[:1], out)
    for n in notes:
        out(f"  note: {n}")
    for e in errs:
        out(f"BREACH: {e}")
    out("OK" if not errs else f"{len(errs)} breach(es)")
    return errs


def expand_film(args):
    if len(args) == 1 and not re.search(r"-s\d+$", args[0]):
        pids = [f"{args[0]}-s{k}" for k in range(1, 5) if (ROOT / f"copycat/projects/{args[0]}-s{k}/script.json").exists()]
        if not pids:
            raise SystemExit(f"no scripts for {args[0]}-s1..s4")
        return pids
    return list(args)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.beast", description="THE BEAST SPEC validator (spike map, loops, ticks, hooks)")
    ap.add_argument("cmd", choices=["check"])
    ap.add_argument("projects", nargs="+")
    ap.add_argument("--film", action="store_true", help="the projects are the segments of one film, in order (or one film prefix)")
    a = ap.parse_args(argv)
    if a.film:
        pids = expand_film(a.projects)
        return 1 if run(pids, film=True) else 0
    bad = 0
    for pid in a.projects:
        bad += bool(run([pid], film=False))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
