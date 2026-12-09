"""One command from an approved script (or a voiced, mapped segment) to a QA-passed, delivered, packaged release.

    python -m copycat.ship <project> [--audio] [--max-fish-calls N] [--repairs 2] [--no-deliver] [--dry-run]

What it does, in order (every step is resumable: run the same command again and finished work is reused, never redone):

  1. preflight     `copycat.preflight` (stage `script` while audio still has to be made, else `all`).  Errors STOP the run: they are
                   the writer's or editor's call (CLAUDE.md rule 14: validators report, never rewrite); waivers stay explicit.
  2. produce run   the dependency-aware scheduler (audio -> words -> plan -> map -> setup -> render -> mux -> qa).  Fish is called only
                   with --audio, through the content-addressed clip cache, and never more than --max-fish-calls billed calls per run
                   (COPYCAT_FISH_MAX_CALLS; default 2 x beats = one synthesis + one validation re-roll per line).  A transient
                   failure (non-zero exit outside QA) is retried once.
  3. QA repairs    if qa_verify fails only on gates ship knows how to fix, it writes `repairs.json` (read by the mapper over the
                   editor's shot_overrides; see mapper.apply_repairs) and runs again: only the repaired shots re-render.
                   Known repair: a freeze (freezedetect after x264) on a still -> raise that shot's cam_amp (S3 s164: 0.3 and 0.5
                   froze, 1.0 passed).  Up to --repairs rounds.  Any other failing gate STOPS with the report.
  4. deliver       `encode_bench --full --deliver segment<N>_1080p.mp4` when the delivery file is missing or older than the master.
  5. package       `copycat.packaging` (never overwrites a curated youtube_metadata.json) + `handover build` / `check`.
  6. report        releases/copycat/<p>/ship_report.json: every step, its exit code and time, the repairs, Fish calls / cache hits.

Exit codes: 0 shipped, 2 stopped for a human decision (preflight errors, a QA gate ship cannot repair, the Fish cap), 3 failed.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
REPAIRABLE = {"no frozen video >= 0.7 s"}
CAM_LADDER = (1.0, 1.3, 1.6)                      # freeze repair: the next rung above the shot's current cam_amp


def _run(cmd, log, env=None, dry=False):
    t0 = time.time()
    print("[ship] $", " ".join(cmd), flush=True)
    if dry:
        log.append({"cmd": cmd, "exit": None, "dry_run": True})
        return 0
    p = subprocess.run(cmd, cwd=ROOT, env={**os.environ, **(env or {})})
    log.append({"cmd": cmd, "exit": p.returncode, "seconds": round(time.time() - t0, 1)})
    return p.returncode


def _json(p):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return None


def failing_gates(qa: dict) -> list[str]:
    g = qa.get("gates") or {}
    items = g.items() if isinstance(g, dict) else ((x.get("name"), x) for x in g)
    out = []
    for name, v in items:
        ok = v.get("ok", v.get("pass")) if isinstance(v, dict) else v
        if ok is False and (not isinstance(v, dict) or v.get("hard", True)):     # soft gates never fail QA
            out.append(name)
    return out


def freeze_repairs(qa: dict, edit: dict, repairs: dict) -> tuple[dict, list[str]]:
    """Freeze spans -> the still shots under them -> the next cam_amp rung.  Returns (new repairs, problems ship cannot fix)."""
    new = {k: dict(v) for k, v in repairs.items()}
    problems = []
    shots = edit.get("shots") or []
    for fz in (qa.get("video") or {}).get("freezes") or []:
        a = float(fz["start"])
        b = a + float(fz.get("dur") or 1.0)
        hit = [s for s in shots if s.get("start", 0) < b and s.get("end", 0) > a]
        still = [s for s in hit if s.get("type") == "still" and s.get("key")]
        if not still:
            problems.append(f"freeze {a:.2f}-{b:.2f}s is not on a still shot ({[s.get('id') for s in hit]}): needs the editor")
            continue
        for s in still:
            cur = float(new.get(s["key"], {}).get("cam_amp") or s.get("cam_amp") or 1.0)
            nxt = next((r for r in CAM_LADDER if r > cur + 1e-6), None)
            if nxt is None:
                problems.append(f"{s['id']} ({s['key']}) still freezes at cam_amp {cur}: swap the asset or cut the hold (editor)")
                continue
            new.setdefault(s["key"], {})["cam_amp"] = nxt
            new[s["key"]]["_why"] = f"qa freeze {a:.2f}s for {b - a:.2f}s on {s['id']} ({s.get('asset_id')}); cam_amp {cur} -> {nxt}"
    return new, problems


def beats(proj: Path) -> int:
    s = _json(proj / "script.json") or {}
    return sum(len(c.get("beats", [])) for c in s.get("chapters", []))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.ship", description=__doc__.split("\n\n")[0])
    ap.add_argument("project")
    ap.add_argument("--audio", action="store_true", help="allow the audio stage to call Fish (cached; capped)")
    ap.add_argument("--max-fish-calls", type=int, default=None, help="billed Fish calls allowed in this run (default 2 x beats)")
    ap.add_argument("--repairs", type=int, default=2, help="automatic QA repair rounds")
    ap.add_argument("--no-deliver", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print the commands only")
    a = ap.parse_args(argv)
    pid = a.project
    proj = ROOT / "copycat/projects" / pid
    rel = ROOT / "releases/copycat" / pid
    if not (proj / "script.json").exists():
        print(f"[ship] {proj / 'script.json'} not found")
        return 3
    log = []
    report = {"project": pid, "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "steps": log, "repairs": {}, "stopped": None}

    def finish(code, why=None):
        report["stopped"] = why
        report["exit"] = code
        report["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        vr = _json(ROOT / "build/copycat" / pid / "audio/voice_report.json") or {}
        report["fish"] = {k: vr.get(k) for k in ("api_calls", "cache_hits", "flagged") if k in vr} or vr.get("stats")
        if not a.dry_run:
            rel.mkdir(parents=True, exist_ok=True)
            (rel / "ship_report.json").write_text(json.dumps(report, indent=1))
        print(f"[ship] {pid}: {'DRY RUN (nothing ran)' if a.dry_run else 'SHIPPED' if code == 0 else 'STOPPED' if code == 2 else 'FAILED'}" + (f" - {why}" if why else ""))
        return code

    # 1. preflight
    audio_done = (ROOT / "build/copycat" / pid / "audio/timing.json").exists()
    stage = "all" if audio_done else "script"
    pf = ROOT / "build/copycat" / pid / "ship_preflight.json"
    if not a.dry_run:
        pf.parent.mkdir(parents=True, exist_ok=True)
        p = subprocess.run([PY, "-m", "copycat.preflight", pid, "--stage", stage, "--json"], cwd=ROOT, capture_output=True, text=True)
        pf.write_text(p.stdout)
        res = _json(pf) or {}
        log.append({"cmd": ["preflight", stage], "exit": p.returncode, "counts": res.get("counts")})
        if not res.get("ok", p.returncode == 0):
            errs = [f for f in res.get("findings", []) if f.get("severity") == "error"][:12]
            report["preflight_errors"] = errs
            return finish(2, f"preflight ({stage}) has {res.get('counts', {}).get('errors', '?')} errors: see {pf.relative_to(ROOT)}")

    # 2-3. run + repairs
    env = {}
    if a.audio:
        env["COPYCAT_FISH_MAX_CALLS"] = str(a.max_fish_calls if a.max_fish_calls is not None else 2 * max(1, beats(proj)))
    run_cmd = [PY, "-m", "copycat.produce", "run", pid] + (["--audio"] if a.audio else [])
    rp = proj / "repairs.json"
    for rnd in range(a.repairs + 1):
        code = _run(run_cmd, log, env, a.dry_run)
        if a.dry_run:
            break
        qa = _json(rel / "qa_report.json") or {}
        qa_fresh = (rel / "qa_report.json").exists() and (rel / "master.mp4").exists() and \
            (rel / "qa_report.json").stat().st_mtime >= (rel / "master.mp4").stat().st_mtime - 1
        if code != 0 and not (qa_fresh and qa.get("pass") is False):
            if rnd == 0:                                     # a transient failure: the scheduler resumes where it stopped
                print("[ship] run failed outside QA; retrying once (resumable)")
                code = _run(run_cmd, log, env)
                qa = _json(rel / "qa_report.json") or {}
            if code != 0 and qa.get("pass") is not False:
                return finish(3, "produce run failed (see the last pipeline log under build/copycat/<p>/pipeline/logs)")
        if qa.get("pass"):
            break
        bad = failing_gates(qa)
        report["qa_failed_gates"] = bad
        if not bad or set(bad) - REPAIRABLE:
            return finish(2, f"QA failed on gates ship does not repair: {sorted(set(bad) - REPAIRABLE) or 'unknown'}")
        if rnd == a.repairs:
            return finish(2, f"QA still failing after {a.repairs} repair rounds: {bad}")
        cur = _json(rp) or {}
        new, problems = freeze_repairs(qa, _json(proj / "edit.json") or {}, cur)
        if problems or new == cur:
            report["unrepairable"] = problems
            return finish(2, "; ".join(problems) or "no repair applies")
        rp.write_text(json.dumps(new, indent=1) + "\n")
        report["repairs"] = new
        print(f"[ship] repair round {rnd + 1}: {len(new)} shot(s) in {rp.relative_to(ROOT)}")

    # 4. deliver
    seg = (_json(proj / "script.json") or {}).get("segment")
    if not a.no_deliver and seg:
        name = f"segment{seg}_1080p.mp4"
        d = rel / name
        if a.dry_run or not d.exists() or d.stat().st_mtime < (rel / "master.mp4").stat().st_mtime:
            if _run([PY, "-m", "copycat.encode_bench", pid, "--full", "--deliver", name, "--out", f"benchmarks/delivery_encode_{pid}.json"],
                    log, dry=a.dry_run) != 0:
                return finish(3, "delivery encode failed")
        report["delivery"] = str(d.relative_to(ROOT))

    # 5. package + handover
    _run([PY, "-m", "copycat.packaging", pid], log, dry=a.dry_run)
    _run([PY, "-m", "copycat.handover", "build", pid], log, dry=a.dry_run)
    if _run([PY, "-m", "copycat.handover", "check", pid], log, dry=a.dry_run) not in (0, None):
        report["handover"] = "check reported problems (curate handover.json 'story' before the next segment)"
    return finish(0)


if __name__ == "__main__":
    sys.exit(main())
