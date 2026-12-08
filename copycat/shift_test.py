"""Shift test of the shot timebase (CONTRACT section 34): what does a one-beat dialogue edit cost?

    python -m copycat.shift_test <project> [--beat b0NN] [--delta 0.6] [--keep]

No audio is synthesised and the project itself is never written to.  A temporary copy of the project (its own id under
copycat/projects/ and build/copycat/, removed afterwards) is mapped twice with ``_config.timebase: "shot"``:

  A  the project's timing.json / words.json re-timed onto the frame grid (mapper.snap_timing: what the audio engine writes
     with the switch on), mapped from scratch;
  B  A with one mid-programme beat lengthened by --delta seconds (its words stretched, everything after it moved by the
     snapped amount), mapped with ``--previous`` = edit A.

It then reports (i) how many shots B kept exactly, (ii) how many of B's farm jobs (segments, frames) have a cache key that
A's job list already holds, with every miss put down to a reason, and (iii) renders a few frames of shots after the edit
from job A and from job B and compares them bit for bit.  Exit code 0 = the reusable share is above --min-reuse, every miss
is explained and the pixels match.  Single process, a few frames: safe next to a running render.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build/copycat/vnext"


def retime_words(words: dict, old: dict, new: dict, stretch: dict | None = None) -> dict:
    """words.json moved with its beats: every word keeps its whole-ms distance from its beat's start (scaled for a beat in
    ``stretch`` {id: factor}).  Row keys are re-made by words.beat_key, as words.build would."""
    from . import words as Wm
    ob, nb = {b["id"]: b for b in old["beats"]}, {b["id"]: b for b in new["beats"]}
    rows = []
    for r in words["beats"]:
        o, n = ob[r["id"]], nb[r["id"]]
        k = (stretch or {}).get(r["id"], 1.0)
        at = lambda x: round(min(n["start"] + round((x - o["start"]) * 1000 * k) / 1000, n["end"]), 3)
        row = dict(r, start=n["start"], end=n["end"], words=[dict(w, start=at(w["start"]), end=at(w["end"])) for w in r.get("words") or []])
        row["key"] = Wm.beat_key(dict(n, text=o.get("text", n.get("text"))))
        rows.append(row)
    return dict(words, duration=new["duration"], beats=rows)


def _farm(pid, edit):
    from . import compositor as C
    C.apply_franchise(pid)
    vault = C.load_vault_index(pid)
    jobs, _total = C.build_jobs(edit, edit.get("width", 1920), edit.get("height", 1080), ROOT / f"build/copycat/{pid}/video/seg", vault)
    return jobs, C.segment_jobs(jobs)


def _why(ja, jb, under, mapper_why):
    """Why B's job has another key than A's job of the same shot: the parts of the localised job that differ."""
    from . import compositor as C, render_cache as RC
    if under:
        return "under the edited beat"
    if jb["skey"] in mapper_why:
        return f"solved again by the mapper ({mapper_why[jb['skey']]})"
    if ja is None:
        return "other: a shot key the first edit does not have"
    la, lb = C.localise(ja), C.localise(jb)
    fade = lambda j: (j["abs_f0"] if j["abs_f0"] < (j.get("fade_in") or 0) else None,
                      (j["total"] - j["abs_f0"]) if j.get("fade_out") and j["abs_f0"] + j["f1"] > j["total"] - j["fade_out"] else None)
    diff = []
    if RC._clean(la["shot"]) != RC._clean(lb["shot"]) or la["f1"] != lb["f1"]:
        diff.append("shot")
    if la["caps"] != lb["caps"]:
        diff.append("captions")
    if lb["shot"].get("transition_in") == "dissolve" and (RC._clean(la["prev"]) != RC._clean(lb["prev"]) or la["pcaps"] != lb["pcaps"] or la["pf1"] != lb["pf1"]):
        diff.append("prev")
    if (la.get("sb"), C.badge_mode(la["shot"]), C.badge_mode(la.get("prev"))) != (lb.get("sb"), C.badge_mode(lb["shot"]), C.badge_mode(lb.get("prev"))):
        diff.append("scoreboard")
    if la.get("ff") != lb.get("ff"):
        diff.append("flash_forward")
    if fade(la) != fade(lb):
        diff.append("fade")
    if "shot" in diff or "captions" in diff:
        return "other: " + ", ".join(diff)
    for k, label in (("prev", "dissolve from a changed shot"), ("scoreboard", f"scoreboard event within SETTLE ({C.SETTLE_S:g} s before / {C.FUTURE_S:g} s after the shot)"),
                     ("fade", "programme fade"), ("flash_forward", "flash-forward span")):
        if k in diff:
            return label
    return "other: no difference found in the job (inputs or code changed between the two runs?)"


def run(project, beat=None, delta=0.6, keep=False, shots_px=6, frames_px=3, min_reuse=0.95):
    from . import compositor as C, mapper as M, words as Wm
    src = ROOT / "copycat/projects" / project
    tim_p = ROOT / "build/copycat" / project / "audio/timing.json"
    if not (src / "script.json").exists() or not tim_p.exists():
        raise SystemExit(f"shift_test: {project} needs script.json and build/copycat/{project}/audio/timing.json")
    tid = f"{project}-shift{os.getpid()}"
    proj, build = ROOT / "copycat/projects" / tid, ROOT / "build/copycat" / tid
    if proj.exists() or build.exists():                                   # never reuse (or later delete) somebody's directory
        raise SystemExit(f"shift_test: {tid} already exists; remove it first")
    try:
        shutil.copytree(src, proj)
        (build / "audio").mkdir(parents=True)
        ov_p = proj / "shot_overrides.json"
        ov = json.loads(ov_p.read_text()) if ov_p.exists() else {}
        ov.setdefault("_config", {})["timebase"] = "shot"                 # the one switch
        ov_p.write_text(json.dumps(ov, indent=1))
        timing0 = json.loads(tim_p.read_text())
        wp = ROOT / "build/copycat" / project / "audio/words.json"
        words0 = json.loads(wp.read_text()) if wp.exists() else None
        if words0 and [b["id"] for b in words0["beats"]] != [b["id"] for b in timing0["beats"]]:
            words0 = None

        def stage(timing, words, previous):
            (build / "audio/timing.json").write_text(json.dumps(timing))
            if words:
                (build / "audio/words.json").write_text(json.dumps(words))
            edit, rep = M.run(tid, write=True, previous=previous)
            jobs, farm = _farm(tid, edit)
            return edit, rep, jobs, farm

        # ---- A: the programme as it is, on the frame grid
        tA = M.snap_timing(timing0, M.TIMEBASE_FPS)
        wA = retime_words(words0, timing0, tA) if words0 else None
        editA, repA, jobsA, farmA = stage(tA, wA, "none")
        (build / "edit_A.json").write_text(json.dumps(editA))
        # ---- B: one beat longer
        ids = [b["id"] for b in tA["beats"]]
        bid = beat or min(tA["beats"], key=lambda b: abs(b["start"] - tA["duration"] / 2))["id"]
        if bid not in ids:
            raise SystemExit(f"shift_test: no beat {bid} in timing.json")
        b0 = tA["beats"][ids.index(bid)]
        tB = M.snap_timing(tA, M.TIMEBASE_FPS, longer={bid: delta})
        b1 = tB["beats"][ids.index(bid)]
        wB = retime_words(wA, tA, tB, {bid: (b1["end"] - b1["start"]) / (b0["end"] - b0["start"])}) if wA else None
        editB, repB, jobsB, farmB = stage(tB, wB, str(build / "edit_A.json"))
        after_b = lambda t, b: min([x["start"] for x in t["beats"] + t.get("cards", []) if x["start"] > b["start"]] or [t["duration"]])
        span = (b1["start"], after_b(tB, b1))                            # the edited beat's picture in B
        moved = round(span[1] - after_b(tA, b0), 6)
        # ---- (i) the mapper
        st = repB["sticky"]
        a_by = {s.get("key"): s for s in editA["shots"] if s.get("key")}
        same = lambda p, s: all(p.get(k) == s.get(k) for k in ("type", "asset_id", "crop", "camera", "power", "grade", "transition_in", "panels", "grid", "duo"))
        keyed = [s for s in editB["shots"] if s.get("key")]
        same_n = sum(1 for s in keyed if s["key"] in a_by and same(a_by[s["key"]], s))
        # ---- words: which beats would be aligned again
        realign = [b["id"] for a, b in zip(tA["beats"], tB["beats"]) if Wm.beat_key(a) != Wm.beat_key(b)]
        # ---- (ii) segment cache keys
        keysA = {f["key"] for f in farmA}
        ja_by = {j["skey"]: j for j in jobsA}
        mapper_why = {d["key"]: d["why"] for d in st["detail"]}
        seg_hit = sum(1 for f in farmB if f["key"] in keysA)
        fr_hit = sum(f["frames"] for f in farmB if f["key"] in keysA)
        fr_all = sum(f["frames"] for f in farmB)
        misses, reasons = [], {}
        for f in farmB:
            if f["key"] in keysA:
                continue
            s = f["shot"]
            under = s["end"] > span[0] + 1e-9 and s["start"] < span[1] - 1e-9
            why = _why(ja_by.get(f["skey"]), f, under, mapper_why)
            misses.append(dict(shot=s["id"], key=f["skey"], label=f["label"], frames=f["frames"], start=s["start"], why=why))
            r = reasons.setdefault(why, dict(segments=0, frames=0, shots=[]))
            r["segments"] += 1
            r["frames"] += f["frames"]
            if s["id"] not in r["shots"]:
                r["shots"].append(s["id"])
        # ---- (iii) pixels: shots after the edit whose every key matched, rendered from job A and from job B
        hit = {}
        for f in farmB:
            hit[f["skey"]] = hit.get(f["skey"], True) and f["key"] in keysA
        after = [j for j in jobsB if j["shot"]["start"] >= span[1] and hit.get(j["skey"]) and j["skey"] in ja_by]
        pick = []
        for want in (lambda j: j["shot"].get("type") == "duo", lambda j: j["shot"].get("type") == "clone_grid", lambda j: bool(j["shot"].get("power")),
                     lambda j: j["shot"].get("transition_in") == "dissolve", lambda j: j["shot"].get("type") == "insert"):
            c = [j for j in after if want(j) and j not in pick]
            if c and len(pick) < shots_px:
                pick.append(c[len(c) // 2])
        rest, need = [j for j in after if j not in pick], shots_px - len(pick)
        if rest and need > 0:                                            # the others: spread over the programme after the edit
            pick += [rest[(len(rest) - 1) * q // max(1, need - 1)] for q in range(need)]
        pick = list({j["skey"]: j for j in pick}.values())
        px = []
        for jb in pick:
            ja = ja_by[jb["skey"]]
            n = jb["f1"] - jb["f0"]
            ca, cb = C.SegmentContext(dict(ja, i0=0, i1=n)), C.SegmentContext(dict(jb, i0=0, i1=n))
            idx = sorted({0, n // 2, n - 1})[:frames_px]
            ok = all(np.array_equal(ca.frame(i), cb.frame(i)) for i in idx)
            px.append(dict(shot_a=ja["shot"]["id"], shot_b=jb["shot"]["id"], key=jb["skey"], type=jb["shot"].get("type"), frames=idx,
                           moved_frames=jb["f0"] - ja["f0"], identical=bool(ok)))
        res = dict(project=project, beat=bid, delta=delta, moved_s=moved, shots=len(editB["shots"]),
                   mapper=dict(kept=st["kept"], resolved=st["resolved"], detail=st["detail"], same_look=same_n, keyed_shots=len(keyed),
                               shots_a=len(editA["shots"]), shots_b=len(editB["shots"])),
                   words=dict(beats=len(ids), realign=realign),
                   cache=dict(segments=len(farmB), segments_reusable=seg_hit, frames=fr_all, frames_reusable=fr_hit,
                              frames_to_render=fr_all - fr_hit, share_to_render=round((fr_all - fr_hit) / fr_all, 4), reasons=reasons, misses=misses),
                   pixels=px)
        unexplained = [m for m in misses if m["why"].startswith("other")]
        res["ok"] = bool(not unexplained and (px or not after) and all(p["identical"] for p in px) and fr_hit / fr_all >= min_reuse)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"shift_test_{project}.json").write_text(json.dumps(res, indent=1))
        return res
    finally:
        if not keep:
            shutil.rmtree(proj, ignore_errors=True)
            shutil.rmtree(build, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.shift_test", description=__doc__.split("\n\n")[0])
    ap.add_argument("project")
    ap.add_argument("--beat", help="the beat to lengthen (default: the one nearest the middle of the programme)")
    ap.add_argument("--delta", type=float, default=0.6, help="seconds the beat gets longer (default 0.6)")
    ap.add_argument("--min-reuse", type=float, default=0.95, help="share of frames that must be reusable (default 0.95)")
    ap.add_argument("--keep", action="store_true", help="keep the temporary project (for debugging)")
    a = ap.parse_args(argv)
    r = run(a.project, a.beat, a.delta, a.keep, min_reuse=a.min_reuse)
    m, c = r["mapper"], r["cache"]
    print(f"shift test {r['project']}: beat {r['beat']} +{r['delta']:g} s -> everything after it moves {r['moved_s']:g} s")
    print(f"(i)   mapper: {m['kept']} shots kept exactly, {m['resolved']} solved again ({m['shots_a']} -> {m['shots_b']} shots); "
          f"same frame / crop / camera / power as before: {m['same_look']} of {m['keyed_shots']}")
    for d in m["detail"]:
        print(f"        AGAIN {d['shot']} {d['key']}: {d['why']}")
    print(f"      words: {len(r['words']['realign'])} of {r['words']['beats']} beats would be aligned again ({', '.join(r['words']['realign'])})")
    print(f"(ii)  cache: {c['segments_reusable']} of {c['segments']} segments and {c['frames_reusable']} of {c['frames']} frames reusable; "
          f"{c['frames_to_render']} frames ({100 * c['share_to_render']:.2f} %) to render")
    for why, v in sorted(c["reasons"].items(), key=lambda q: -q[1]["frames"]):
        print(f"        {v['segments']:3d} segments {v['frames']:5d} frames: {why}  [{', '.join(v['shots'])}]")
    print(f"(iii) pixels: {sum(1 for p in r['pixels'] if p['identical'])} of {len(r['pixels'])} shots after the edit bit-identical from job A and job B")
    for p in r["pixels"]:
        print(f"        {p['shot_a']} -> {p['shot_b']} ({p['key']}, {p['type']}, moved {p['moved_frames']} frames) frames {p['frames']}: "
              f"{'identical' if p['identical'] else 'DIFFERENT'}")
    print(f"report: {OUT / ('shift_test_' + r['project'] + '.json')}")
    print("OK" if r["ok"] else "FAILED")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
