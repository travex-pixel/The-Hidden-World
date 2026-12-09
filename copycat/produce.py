"""One command for Naruto (copycat) production: the optimised, incremental, resumable pipeline is the default.

    python -m copycat.produce <project>                  # MODE C/D  full-quality master: reuse every unchanged shot, render the rest,
                                                         #           mux, captions.srt, qa_verify, production report
    python -m copycat.produce preview <project> [--shots s012,s013 | --range 120 180 | --chapter ch2 | --changed] [--full-res]
                                                         # MODE B  fast creative preview (960x540 + the real audio) in
                                                         #         build/copycat/<p>/preview/ (never under releases/)
    python -m copycat.produce preview <project> --audio-only [--range A B | --chapter ch2]
    python -m copycat.produce frames <project> (--t 12.5,40.2 | --shots s012 | --every 60)
                                                         # MODE A  exact full-res PNG frames + contact sheet, no encode
    python -m copycat.produce status <project>           # what is cached, what changed, estimated render work
    python -m copycat.produce setup <project>            # fresh container: restore the project's vault images (+ scenes)
    python -m copycat.produce selftest <project> [--shots s001,s043]
                                                         # chunked == whole-shot frames, bit for bit, on this machine
    python -m copycat.produce plan|run|film|verify|clean|disk|recover|adopt ...
                                                         # dependency-aware, resumable scheduler (copycat/pipeline.py, docs/PRODUCTION.md)

Every run reuses verified segments from ``build/copycat/<p>/video/seg/`` (content-addressed: a shot re-renders only when
something that can change its pixels changed) and survives interruption: run the same command again and finished segments
are kept.  ``--legacy`` routes the render through the pre-2026-12 compositor driver (debugging / regression fallback only;
it prints a warning).  Audio is never re-synthesised implicitly (Fish calls cost money): if the audio master is missing,
the command stops and says so; ``--audio`` runs ``audio_drama`` + ``words`` first (both cached by content).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROD_CRF = 20                    # the production runbook's `compositor --mux --crf 20` (handoff/NEW_SESSION_PROMPT.md)
SUBCOMMANDS = ("preview", "frames", "status", "setup", "selftest", "final")
PIPELINE_COMMANDS = ("plan", "run", "film", "verify", "clean", "disk", "recover", "adopt")    # copycat/pipeline.py


def _edit(pid):
    from .compositor import find_edit
    return json.load(open(find_edit(pid)))


def _audio(pid):
    return ROOT / f"build/copycat/{pid}/audio/master.wav"


def _fmt(s):
    s = int(round(s))
    return f"{s // 3600}h{s // 60 % 60:02d}m{s % 60:02d}s" if s >= 3600 else f"{s // 60}m{s % 60:02d}s"


class Stages:
    def __init__(self):
        self.t = {}
        self.t0 = time.time()

    def run(self, name, fn, *a, **k):
        print(f"\n=== {name} ===", flush=True)
        t = time.time()
        try:
            return fn(*a, **k)
        finally:
            self.t[name] = round(time.time() - t, 2)


# ------------------------------------------------------------------------------------------------ setup / status
def setup(pid):
    """Restore every vault image the project's edit needs (fresh container).  -> number of problems."""
    from . import vault_fetch
    return vault_fetch.main([pid])


def missing_images(pid):
    from . import compositor as C
    from .vault_fetch import edit_asset_ids
    C.apply_franchise(pid)
    vault = C.load_vault_index(pid)
    return sorted(i for i in edit_asset_ids(_edit(pid)) if i in vault and not (ROOT / vault[i]["path"]).exists())


def blocked_shots(pid, miss):
    """Ids of the shots that reference a missing vault image (they cannot render in this container)."""
    from .vault_fetch import edit_asset_ids
    miss = set(miss)
    return [sh["id"] for sh in _edit(pid)["shots"] if edit_asset_ids({"shots": [sh]}) & miss]


def plan_jobs(pid, preview=False, captions=True, crf=PROD_CRF):
    from . import compositor as C
    C.CRF[0] = int(crf)
    edit = _edit(pid)
    fps = edit.get("fps", 30)
    W, H = (960, 540) if preview else (edit.get("width", 1920), edit.get("height", 1080))
    C.apply_franchise(pid)
    vault = C.load_vault_index(pid)
    from .render_farm import SegmentStore
    store = SegmentStore.__new__(SegmentStore)                           # SegmentStore() creates its directory: planning / dry runs must write nothing
    store.dir = ROOT / f"build/copycat/{pid}/video/seg"
    jobs, total = C.build_jobs(edit, W, H, store.dir, vault, None, None, captions)
    return C.segment_jobs(jobs), store, edit


def status(pid, crf=PROD_CRF):
    miss = missing_images(pid)
    if miss:
        blocked = blocked_shots(pid, miss)
        print(f"[status] {len(miss)} vault image(s) missing ({', '.join(miss[:6])}{'...' if len(miss) > 6 else ''}): run "
              f"`python -m copycat.produce setup {pid}`.\n  Shots that cannot render until then ({len(blocked)}): "
              f"{', '.join(blocked[:30]) or 'none'}{' ...' if len(blocked) > 30 else ''}")
        return 1
    fj, store, edit = plan_jobs(pid, crf=crf)
    have = [j for j in fj if store.valid(j["key"], j["frames"])]
    todo = [j for j in fj if not store.valid(j["key"], j["frames"])]
    shots = sorted({j["shot"]["id"] for j in todo})
    fps = edit.get("fps", 30)
    from .pipeline import last_render_report
    r = last_render_report(ROOT / f"build/copycat/{pid}/video")
    est = ""
    if r:
        if r.get("render_fps"):
            est = f", about {_fmt(sum(j['frames'] for j in todo) / r['render_fps'])} at the last run's {r['render_fps']} fps"
    print(f"[status] {pid}: {len(fj)} segments / {sum(j['frames'] for j in fj)} frames at crf {crf}: "
          f"{len(have)} cached, {len(todo)} to render ({sum(j['frames'] for j in todo)} frames{est})")
    if shots:
        print(f"  shots to render: {', '.join(shots[:40])}{' ...' if len(shots) > 40 else ''}")
    print(f"  audio master: {'present' if _audio(pid).exists() else 'MISSING (python -m copycat.audio_drama ' + pid + ')'}")
    m = ROOT / f"releases/copycat/{pid}/master.mp4"
    print(f"  master: {'present' if m.exists() else 'not rendered in this container'}")
    return 0


# ------------------------------------------------------------------------------------------------ MODE C / D
def final(pid, crf=PROD_CRF, workers="auto", legacy=False, run_audio=False, qa=True, captions=True):
    from . import compositor as C
    st = Stages()
    report = dict(project=pid, mode="final", crf=crf, legacy=legacy)
    miss = missing_images(pid)
    if miss:
        st.run("setup: restore vault images", setup, pid)
        miss = missing_images(pid)
        if miss:                                                       # never start a master that cannot finish
            print(f"[produce] {len(miss)} vault image(s) still missing after setup ({', '.join(miss[:6])}): see the setup "
                  f"messages above (a scene composite needs a matte that is not in this checkout).  Not rendering.", file=sys.stderr)
            return 2
    if run_audio:
        st.run("audio (audio_drama, cached)", lambda: subprocess.run([sys.executable, "-m", "copycat.audio_drama", pid], check=True))
        st.run("words (alignment, cached)", lambda: subprocess.run([sys.executable, "-m", "copycat.words", pid], check=True))
    if not _audio(pid).exists():
        print(f"[produce] audio master missing: {_audio(pid).relative_to(ROOT)}.  Run `python -m copycat.audio_drama {pid}` "
              f"(Fish calls are cached by text) or pass --audio.", file=sys.stderr)
        return 2
    C.CRF[0] = int(crf)
    if st.run("plan check", C.plan_project, pid, None, crf, True):
        print("[produce] the render plan has problems (above); fix them first", file=sys.stderr)
        return 2
    if legacy:
        print("[produce] WARNING: --legacy selected: the old compositor driver (slower, not resumable)", flush=True)
        picture, speed, edit, ok = st.run("render picture (LEGACY)", C.render_project_legacy, pid, None, False, None, None,
                                          4 if workers == "auto" else int(workers), captions)
    else:
        picture, speed, edit, ok = st.run("render picture", C.render_project, pid, None, False, None, None, workers, captions)
    if not ok:
        print("[produce] picture frame count mismatch: not muxing", file=sys.stderr)
        return 3
    st.run("captions.srt", C.write_srt, pid, edit)
    master = st.run("mux", C.mux, pid, picture, edit.get("fps", 30), captions)
    qa_pass = None
    if qa:
        from . import qa_verify
        qrep = st.run("qa_verify", qa_verify.run, pid, None, None, None)
        qa_pass = bool(qrep.get("pass"))
    rr = {}
    p = ROOT / f"build/copycat/{pid}/video/picture_render_report.json"
    if p.exists() and not legacy:
        rr = json.loads(p.read_text())
    dur = edit.get("duration")
    total = time.time() - st.t0
    report.update(stages=st.t, total_seconds=round(total, 2), episode_seconds=dur, render=rr, qa_pass=qa_pass, master=str(master))
    out = ROOT / f"build/copycat/{pid}/production_report.json"
    out.write_text(json.dumps(report, indent=1))
    segs = rr.get("segments") or 0
    reused = rr.get("reused") or 0
    print("\nPRODUCTION COMPLETE" if qa_pass in (True, None) else "\nPRODUCTION FINISHED - QA FAILED")
    print(f"- Episode duration       {_fmt(dur or 0)}")
    print(f"- Total production time  {_fmt(total)}")
    for k, v in st.t.items():
        print(f"  - {k:<26} {_fmt(v)}")
    if rr:
        print(f"- Effective render FPS   {rr.get('render_fps')} ({rr.get('workers')} workers, cpu budget {rr.get('cpu_budget')})")
        print(f"- Segments rendered      {rr.get('rendered')} ({rr.get('rendered_frames')} frames)")
        print(f"- Segments reused        {reused} ({rr.get('reused_frames')} frames), cache hit rate {100.0 * reused / max(1, segs):.0f}%")
        print(f"- Retries / failures     {rr.get('retries')} / {rr.get('failed')}")
        print(f"- Peak extra memory      {rr.get('mem_peak_gib')} GiB system-wide"
              + (f", {rr.get('tree_rss_peak_gib')} GiB in this render's own processes" if rr.get('tree_rss_peak_gib') is not None else ""))
        print(f"- Frame-integrity checks {len(rr.get('qa_warnings') or [])} warning(s), {rr.get('chunk_boundaries_checked', 0)} chunk boundaries checked")
    print(f"- Quality assurance      {'PASS' if qa_pass else ('FAIL' if qa_pass is False else 'skipped')}")
    print(f"- Report                 {out.relative_to(ROOT)}")
    return 0 if qa_pass in (True, None) else 1


# ------------------------------------------------------------------------------------------------ MODE B
def _changed_shots(pid, crf=PROD_CRF):
    fj, store, edit = plan_jobs(pid, crf=crf)
    return sorted({j["shot"]["id"] for j in fj if not store.valid(j["key"], j["frames"])}, key=lambda s: s)


def preview(pid, shots=None, rng=None, chapter=None, changed=False, full_res=False, audio_only=False, workers="auto"):
    from . import compositor as C
    edit = _edit(pid)
    fps = edit.get("fps", 30)
    by_id = {s["id"]: s for s in edit["shots"]}
    if chapter:
        cs = [s for s in edit["shots"] if s.get("chapter") == chapter]
        if not cs:
            print(f"[preview] no shots in chapter {chapter!r}; chapters: {sorted({s.get('chapter') for s in edit['shots']})}")
            return 2
        rng = (cs[0]["start"], cs[-1]["end"])
    if changed:
        shots = _changed_shots(pid)
        if not shots:
            print("[preview] nothing changed since the last full-quality render: every shot is cached")
            return 0
        print(f"[preview] {len(shots)} changed shot(s): {', '.join(shots[:30])}")
    outdir = ROOT / f"build/copycat/{pid}/preview"
    outdir.mkdir(parents=True, exist_ok=True)
    spans = [(by_id[s]["start"], by_id[s]["end"]) for s in shots] if shots else [rng or (0.0, edit["duration"])]
    tag = ("changed" if changed else (f"ch_{chapter}" if chapter else (f"shots_{shots[0]}_{len(shots)}" if shots else
           (f"{rng[0]:.0f}-{rng[1]:.0f}s" if rng else "full")))) + ("" if not full_res else "_1080p")
    audio = _audio(pid)
    if audio_only:
        if not audio.exists():
            print("[preview] audio master missing")
            return 2
        out = outdir / f"{tag}_audio.m4a"
        _audio_slices(audio, spans, out)
        print(f"[preview] {out.relative_to(ROOT)}")
        return 0
    t = time.time()
    picture, speed, edit, ok = C.render_project(pid, None, not full_res, shots, None if shots else rng, workers, True)
    out = outdir / f"{tag}.mp4"
    if audio.exists():
        a = outdir / f"{tag}.audio.m4a"
        _audio_slices(audio, spans, a)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(picture), "-i", str(a), "-map", "0:v:0", "-map", "1:a:0",
                        "-c", "copy", "-shortest", "-movflags", "+faststart", str(out)], check=True)
        a.unlink()
    else:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(picture), "-c", "copy", str(out)], check=True)
    print(f"[preview] {out.relative_to(ROOT)}  ({sum(b - a for a, b in spans):.1f}s of programme, {time.time() - t:.1f}s)")
    return 0 if ok else 3


def _audio_slices(audio, spans, out):
    """AAC of the master audio over the given programme spans, back to back (matches a picture of the same shots)."""
    fc, labels = [], []
    for k, (a, b) in enumerate(spans):
        fc.append(f"[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS[a{k}]")
        labels.append(f"[a{k}]")
    fc.append("".join(labels) + f"concat=n={len(spans)}:v=0:a=1[out]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(audio), "-filter_complex", ";".join(fc), "-map", "[out]",
                    "-c:a", "aac", "-b:a", "160k", str(out)], check=True)


# ------------------------------------------------------------------------------------------------ MODE A
def frames(pid, times=None, shots=None, every=None, preview=False):
    """Exact frames (the same maths as the master, before x264) as PNGs + a contact sheet.  -> list of paths."""
    import numpy as np
    from PIL import Image
    from . import compositor as C
    edit = _edit(pid)
    fps = edit.get("fps", 30)
    W, H = (960, 540) if preview else (edit.get("width", 1920), edit.get("height", 1080))
    C.apply_franchise(pid)
    vault = C.load_vault_index(pid)
    outdir = ROOT / f"build/copycat/{pid}/frames"
    outdir.mkdir(parents=True, exist_ok=True)
    need = set(shots or [])                                            # only the shots asked for are resolved, so a missing
    for (f0, f1), sh in zip(C.shot_frames(edit["shots"], fps), edit["shots"]):   # image elsewhere in the edit blocks nothing
        if any(f0 <= int(round(t * fps)) < f1 for t in times or []):
            need.add(sh["id"])
    jobs, total = C.build_jobs(edit, W, H, outdir, vault, None if every else need, None, True)
    want = {}
    for j in jobs:
        sid = j["shot"]["id"]
        if shots and sid in shots:
            n = j["f1"] - j["f0"]
            want.setdefault(sid, []).extend(sorted({0, n // 2, n - 1}))
        for t in times or []:
            g = int(round(t * fps))
            if j["f0"] <= g < j["f1"]:
                want.setdefault(sid, []).append(g - j["f0"])
        if every:
            want.setdefault(sid, []).extend([g - j["f0"] for g in range(j["f0"], j["f1"]) if g % int(every * fps) == 0])
    paths = []
    for j in jobs:
        idx = sorted(set(want.get(j["shot"]["id"], [])))
        if not idx:
            continue
        ctx = C.SegmentContext(dict(j, i0=min(idx)))
        for i in idx:
            g = j["f0"] + i
            p = outdir / f"f{g:06d}_{j['shot']['id']}_{g / fps:08.2f}s.png"
            Image.fromarray(ctx.frame(i)).save(p)
            paths.append(p)
    if len(paths) > 1:
        cols = min(6, len(paths))
        tw, th = 320, 180
        rows = (len(paths) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tw, rows * th), (16, 16, 16))
        for k, p in enumerate(paths):
            sheet.paste(Image.open(p).resize((tw, th)), ((k % cols) * tw, (k // cols) * th))
        sp = outdir / "contact_sheet.jpg"
        sheet.save(sp, quality=88)
        print(f"[frames] contact sheet {sp.relative_to(ROOT)}")
    for p in paths:
        print(f"[frames] {p.relative_to(ROOT)}")
    return paths


# ------------------------------------------------------------------------------------------------ selftest
def selftest(pid, shots=None, W=960, H=540):
    """Chunked rendering == whole-shot rendering, bit for bit (raw RGB before encoding), on representative shots."""
    import hashlib
    from . import compositor as C
    edit = _edit(pid)
    if not shots:
        pick = {}
        for s in edit["shots"]:
            k = (s.get("type"), C._heavy(s), bool(s.get("power")), s.get("transition_in") == "dissolve")
            if s.get("type") != "card":
                pick.setdefault(k, s["id"])
        shots = list(pick.values())
    C.apply_franchise(pid)
    vault = C.load_vault_index(pid)
    jobs, _ = C.build_jobs(edit, W, H, ROOT / "build", vault, set(shots), None, True)
    bad = 0
    for j in jobs:
        n = j["f1"] - j["f0"]
        whole = C.SegmentContext(j)
        ref = [hashlib.sha1(whole.frame(i).tobytes()).hexdigest() for i in range(n)]
        cuts = [0, max(1, n // 3), max(2, (2 * n) // 3), n]
        got = []
        for a, b in zip(cuts, cuts[1:]):
            if b <= a:
                continue
            ctx = C.SegmentContext(dict(j, i0=a))
            got += [hashlib.sha1(ctx.frame(i).tobytes()).hexdigest() for i in range(a, b)]
        ok = got == ref
        bad += not ok
        print(f"[selftest] {j['shot']['id']:6} {j['shot'].get('type'):10} {n:4} fr  chunks {cuts}  {'IDENTICAL' if ok else 'DIFFERENT'}", flush=True)
    print("[selftest] PASS" if not bad else f"[selftest] FAIL: {bad} shot(s) differ")
    return 1 if bad else 0


# ------------------------------------------------------------------------------------------------ CLI
def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in PIPELINE_COMMANDS:                           # dependency-aware scheduler, verify / clean / disk / recover
        from . import pipeline
        return pipeline.main(argv)
    cmd = argv.pop(0) if argv and argv[0] in SUBCOMMANDS else "final"
    ap = argparse.ArgumentParser(prog=f"copycat.produce {cmd}")
    ap.add_argument("project")
    ap.add_argument("--workers", default="auto")
    ap.add_argument("--crf", type=int, default=PROD_CRF)
    if cmd == "final":
        ap.add_argument("--legacy", action="store_true")
        ap.add_argument("--audio", action="store_true", help="run audio_drama + words first (cached by content)")
        ap.add_argument("--no-qa", action="store_true")
    if cmd in ("preview", "frames", "selftest"):
        ap.add_argument("--shots")
    if cmd == "preview":
        ap.add_argument("--range", nargs=2, type=float)
        ap.add_argument("--chapter")
        ap.add_argument("--changed", action="store_true")
        ap.add_argument("--full-res", action="store_true")
        ap.add_argument("--audio-only", action="store_true")
    if cmd == "frames":
        ap.add_argument("--t", help="comma list of programme times (s)")
        ap.add_argument("--every", type=float, help="one frame every N seconds")
        ap.add_argument("--preview", action="store_true", help="960x540")
    a = ap.parse_args(argv)
    shots = a.shots.split(",") if getattr(a, "shots", None) else None
    if cmd == "final":
        return final(a.project, a.crf, a.workers, a.legacy, a.audio, not a.no_qa)
    if cmd == "status":
        return status(a.project, a.crf)
    if cmd == "setup":
        return setup(a.project)
    if cmd == "selftest":
        return selftest(a.project, shots)
    if cmd == "preview":
        return preview(a.project, shots, tuple(a.range) if a.range else None, a.chapter, a.changed, a.full_res, a.audio_only, a.workers)
    if cmd == "frames":
        return 0 if frames(a.project, [float(x) for x in a.t.split(",")] if a.t else None, shots, a.every, a.preview) else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
