"""Reproducible render benchmarks for the copycat engine.

    python -m copycat.bench pick  <project>                         # which shot stands for each scene class, and the class mix
    python -m copycat.bench run   <project> --label NAME [--frames 90] [--classes dialogue,crowd] [--no-encode]
    python -m copycat.bench compare benchmarks/A.json benchmarks/B.json
    python -m copycat.bench ceiling benchmarks/A.json [--cpus 4]    # Amdahl: what a cold render can gain at most
    python -m copycat.bench golden <project> --out DIR              # reference frames (PNG, no grain) of every kind of shot
    python -m copycat.bench verify <project> --golden DIR [--tol 0] # the current renderer against them: identical / max diff / PSNR

Seven scene classes, each measured on one real shot of a real project (same shot every time: the choice is a pure function of
edit.json):

    dialogue     a character still with a caption and a slow camera        (the most common shot)
    multi        a duo / reaction layout (two or three panels)
    crowd        a scene-builder composite (layer stack, crowd sprites)
    combat       a still with power treatments (impact, shake, surge ...)
    camera       an impact punch zoom / fast pan
    static       a clone grid or a title card (nothing moves but grain and captions)
    environment  a still with atmosphere vfx (dust, embers, glow)

For every class the run measures, on ONE core and without the farm (so the numbers are per-frame costs, not scheduling):
  * compose: Python frame maths per frame, split into scene / captions / scoreboard / grain / other, plus context set-up;
  * encode: the production encoder fed with the same frames: wall, ffmpeg CPU (child rusage), Python CPU, bytes written;
  * peak RSS and a hash of every composed frame (two runs with equal hashes drew bit-identical pictures).
Results go to ``benchmarks/<label>.json`` (committed: they are the before/after record).  Farm-level numbers (workers, reuse,
resume) come from ``build/copycat/<p>/video/picture_render_report.json`` after a real render.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "benchmarks"
ORDER = ("dialogue", "multi", "crowd", "combat", "camera", "static", "environment")
FAST_CAMS = ("impact_punch_zoom", "whip_pan", "snap_zoom")


def classify(shot):
    """Exactly one class per shot (priority order: the costliest property wins)."""
    if str(shot.get("asset_id") or "").startswith("sc_") or shot.get("camera") == "parallax":
        return "crowd"
    if shot.get("type") == "duo":
        return "multi"
    if shot.get("type") in ("clone_grid", "card", "insert"):
        return "static"
    if shot.get("power"):
        return "combat"
    if shot.get("vfx"):
        return "environment"
    if shot.get("camera") in FAST_CAMS:
        return "camera"
    return "dialogue"


def pick(edit, fps=30):
    """class -> the shot that stands for it (median duration among its members, ties by id), plus each class's frame share."""
    groups = {}
    for s in edit["shots"]:
        groups.setdefault(classify(s), []).append(s)
    chosen, share = {}, {}
    total = sum(s["end"] - s["start"] for s in edit["shots"]) or 1.0
    for c, lst in groups.items():
        lst = sorted(lst, key=lambda s: (s["end"] - s["start"], s["id"]))
        chosen[c] = lst[len(lst) // 2]["id"]
        share[c] = round(sum(s["end"] - s["start"] for s in lst) / total, 4)
    return chosen, share, {c: len(v) for c, v in groups.items()}


def _cpu():
    a, b = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    return a.ru_utime + a.ru_stime, b.ru_utime + b.ru_stime


def _io():
    try:
        d = dict(l.split(": ") for l in open("/proc/self/io").read().strip().splitlines())
        return int(d["read_bytes"]), int(d["write_bytes"])
    except Exception:                                                  # noqa: BLE001
        return 0, 0


class _Timers:
    """Wall-clock buckets around the painters of one SegmentContext (instance attributes, restored afterwards)."""

    def __init__(self):
        self.t = {}
        self._undo = []

    def wrap(self, obj, attr, bucket):
        if obj is None or not hasattr(obj, attr):
            return
        fn = getattr(obj, attr)
        had = attr in vars(obj)

        def timed(*a, **k):
            t0 = time.perf_counter()
            try:
                return fn(*a, **k)
            finally:
                self.t[bucket] = self.t.get(bucket, 0.0) + time.perf_counter() - t0

        setattr(obj, attr, timed)
        self._undo.append((obj, attr, fn if had else None))

    def restore(self):
        for obj, attr, fn in reversed(self._undo):
            if fn is None:
                delattr(obj, attr)
            else:
                setattr(obj, attr, fn)
        self._undo = []


def env_info():
    from . import render_cache as RC
    try:
        ff = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]
    except Exception:                                                  # noqa: BLE001
        ff = "?"
    try:
        rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "copycat"], capture_output=True, text=True, cwd=ROOT).stdout.strip())
    except Exception:                                                  # noqa: BLE001
        rev, dirty = "?", False
    mem = 0
    try:
        mem = int(next(l for l in open("/proc/meminfo") if l.startswith("MemTotal")).split()[1]) // 1024
    except Exception:                                                  # noqa: BLE001
        pass
    code = getattr(RC, "code_digest", None)
    return dict(cpus=len(os.sched_getaffinity(0)), mem_mb=mem, python=platform.python_version(), ffmpeg=ff, git=rev,
                dirty=dirty, renderer_code=(code() if code else None), load1=round(os.getloadavg()[0], 2))


def bench_shot(pid, edit, vault, sid, frames, encode=True, tmp=None):
    from . import compositor as CP
    W, H = edit.get("width", 1920), edit.get("height", 1080)
    tmp = Path(tmp or tempfile.mkdtemp(prefix="bench_", dir=str(ROOT / "build")))
    jobs, _total = CP.build_jobs(edit, W, H, tmp, vault, {sid})
    job = jobs[0]
    n = min(frames, job["f1"] - job["f0"])
    rss0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    t0 = time.perf_counter()
    ctx = CP.SegmentContext(job)
    setup = time.perf_counter() - t0
    tm = _Timers()
    tm.wrap(ctx.scene, "frame", "scene")
    tm.wrap(ctx.g["cap"], "draw", "captions")
    tm.wrap(ctx.g["cap"], "draw_plate", "captions")
    tm.wrap(ctx.sb, "draw", "scoreboard")
    tm.wrap(ctx.g["grain"], "apply", "grain")
    h = hashlib.sha1()
    c0 = _cpu()
    t0 = time.perf_counter()
    t_hash = 0.0
    try:
        for i in range(n):
            fr = ctx.frame(i)
            th = time.perf_counter()
            h.update(fr.tobytes())
            t_hash += time.perf_counter() - th
    finally:
        tm.restore()
    wall = time.perf_counter() - t0 - t_hash
    c1 = _cpu()
    parts = {k: round(v / n * 1000, 2) for k, v in tm.t.items()}
    parts["other"] = round(max(0.0, wall / n * 1000 - sum(parts.values())), 2)
    res = dict(shot=sid, type=job["shot"].get("type"), camera=job["shot"].get("camera"), asset=job["shot"].get("asset_id"),
               frames=n, shot_frames=job["f1"] - job["f0"], setup_s=round(setup, 3), compose_ms=round(wall / n * 1000, 2),
               compose_cpu_ms=round((c1[0] - c0[0]) / n * 1000 - t_hash / n * 1000, 2), parts_ms=parts, frames_sha1=h.hexdigest())
    if encode:
        job2 = dict(job, i0=0, i1=n, threads=1, out=str(tmp / f"{sid}.mp4"))
        io0, c0, t0 = _io(), _cpu(), time.perf_counter()
        CP.render_segment(job2)
        wall = time.perf_counter() - t0
        c1, io1 = _cpu(), _io()
        size = os.path.getsize(job2["out"])
        res.update(encode_wall_ms=round(wall / n * 1000, 2), encode_py_cpu_ms=round((c1[0] - c0[0]) / n * 1000, 2),
                   ffmpeg_cpu_ms=round((c1[1] - c0[1]) / n * 1000, 2), bytes_per_frame=size // n,
                   kbps=round(size * 8 / (n / edit.get("fps", 30)) / 1000), wall_fps_1core=round(n / wall, 2),
                   io_write_mb=round((io1[1] - io0[1]) / 1e6, 2))
        os.remove(job2["out"])
    res["rss_peak_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
    res["rss_before_mb"] = rss0 // 1024
    try:
        os.rmdir(tmp)
    except OSError:
        pass
    return res


def run(pid, label, frames=90, classes=None, encode=True, crf=20):
    from . import compositor as CP
    edit = json.load(open(CP.find_edit(pid)))
    CP.apply_franchise(pid)
    CP.CRF[0] = crf
    vault = CP.load_vault_index(pid)
    chosen, share, counts = pick(edit)
    out = dict(label=label, project=pid, created=time.strftime("%Y-%m-%d %H:%M:%S"), env=env_info(), frames_per_class=frames,
               crf=crf, preset=os.environ.get("COPYCAT_PRESET", "faster"), share=share, counts=counts, classes={})
    for c in ORDER:
        if c not in chosen or (classes and c not in classes):
            continue
        print(f"[bench] {c:<12} {chosen[c]} ...", flush=True)
        r = bench_shot(pid, edit, vault, chosen[c], frames, encode)
        out["classes"][c] = r
        enc = f"  x264 {r['ffmpeg_cpu_ms']:6.1f} ms  1-core {r['wall_fps_1core']:5.2f} fps  {r['kbps']} kbps" if encode else ""
        print(f"[bench] {c:<12} compose {r['compose_ms']:7.1f} ms/frame {r['parts_ms']}{enc}", flush=True)
    OUT.mkdir(exist_ok=True)
    p = OUT / f"{label}.json"
    p.write_text(json.dumps(out, indent=1))
    print(f"[bench] wrote {p.relative_to(ROOT)}")
    return out


def _mix(rec, key):
    """Frame-share weighted mean of a per-class metric (classes that were not measured are left out and re-normalised)."""
    w = {c: rec["share"].get(c, 0.0) for c in rec["classes"] if key in rec["classes"][c]}
    tot = sum(w.values()) or 1.0
    return sum(rec["classes"][c][key] * w[c] for c in w) / tot


def ceiling(rec, cpus=4):
    py, x = _mix(rec, "compose_ms"), _mix(rec, "ffmpeg_cpu_ms")
    over = max(0.0, _mix(rec, "encode_py_cpu_ms") - _mix(rec, "compose_cpu_ms"))          # tobytes + pipe write in Python
    cpu = py + x + over
    rows = [("per-frame CPU now (mix)", cpu, 1.0),
            ("frame maths 2x faster", py / 2 + x + over, cpu / (py / 2 + x + over)),
            ("frame maths free (limit)", x + over, cpu / (x + over) if x + over else float("inf")),
            ("encoder 2x faster (not allowed: quality settings)", py + x / 2 + over, cpu / (py + x / 2 + over))]
    print(f"mix of {rec['project']} ({rec['label']}): frame maths {py:.1f} ms, x264 {x:.1f} ms, pipe {over:.1f} ms per frame, one core")
    for name, c, s in rows:
        print(f"  {name:<52} {c:7.1f} ms CPU/frame   {cpus * 1000 / c:6.1f} fps on {cpus} cores   {s:4.2f}x")
    return dict(py=py, x264=x, pipe=over)


def compare(a, b):
    print(f"{'class':<12} {'compose ms':>20} {'x264 cpu ms':>20} {'1-core fps':>18}  frames")
    for c in ORDER:
        if c not in a["classes"] or c not in b["classes"]:
            continue
        x, y = a["classes"][c], b["classes"][c]
        same = "identical" if x["frames_sha1"] == y["frames_sha1"] else "DIFFERENT"

        def col(k, inv=False):
            if k not in x or k not in y:
                return f"{'-':>20}"
            r = (x[k] / y[k]) if not inv else (y[k] / x[k])
            return f"{x[k]:7.1f} -> {y[k]:6.1f} {r:4.2f}x"
        print(f"{c:<12} {col('compose_ms')} {col('ffmpeg_cpu_ms')} {col('wall_fps_1core', True)}  {same}")
    for k, name in (("compose_ms", "frame maths"), ("ffmpeg_cpu_ms", "x264 cpu")):
        try:
            print(f"mix {name}: {_mix(a, k):.1f} -> {_mix(b, k):.1f} ms/frame ({_mix(a, k) / _mix(b, k):.2f}x)")
        except (KeyError, ZeroDivisionError):
            pass


# --------------------------------------------------------------------------- golden frames (visual regression)
def feature(shot):
    """What kind of picture a shot is: two shots with the same feature run the same renderer code paths."""
    p = shot.get("power")
    kinds = tuple(x.get("kind") for x in p) if isinstance(p, list) else ((p.get("kind"),) if isinstance(p, dict) else ((str(p),) if p else ()))
    aid = str(shot.get("asset_id") or "")
    return (shot.get("type"), kinds, tuple(shot.get("vfx") or ()), shot.get("grade"), shot.get("transition_in"),
            aid if aid.startswith("sc_") else "", bool(shot.get("end_scene")), bool(shot.get("stamp")))


def golden_shots(edit, limit=None):
    """One shot per feature (median duration), plus every shot on screen within 2.5 s of a scoreboard event or preview span,
    plus the first and last shot (fades) and every flash-forward shot."""
    groups = {}
    for s in edit["shots"]:
        groups.setdefault(feature(s), []).append(s)
    ids = set()
    for s in edit["shots"]:                                             # every camera and layout at least once
        groups.setdefault(("camera", s.get("camera"), s.get("layout")), []).append(s)
    for lst in groups.values():
        lst = sorted(lst, key=lambda s: (s["end"] - s["start"], s["id"]))
        ids.add(lst[len(lst) // 2]["id"])
    sb = edit.get("scoreboard") or {}
    marks = [float(e["t"]) for e in sb.get("events") or []]
    for a, b in (sb.get("preview") or {}).get("spans") or []:
        marks += [float(a), float(b)]
    for x in edit.get("flash_forward") or []:
        if isinstance(x, dict):
            marks += [float(v) for k, v in x.items() if k in ("t", "start", "end", "t0", "t1") and isinstance(v, (int, float))]
        elif isinstance(x, (list, tuple)):
            marks += [float(v) for v in x if isinstance(v, (int, float))]
    for s in edit["shots"]:
        if any(s["start"] - 1.2 <= m <= s["end"] + 0.2 for m in marks):
            ids.add(s["id"])
    ids.add(edit["shots"][0]["id"])
    ids.add(edit["shots"][-1]["id"])
    out = [s["id"] for s in edit["shots"] if s["id"] in ids]
    return out[:limit] if limit else out


def _sample(n):
    return sorted({0, min(1, n - 1), n // 10, n // 3, n // 2, 2 * n // 3, n - 1})


def _golden_frames(pid, shots=None):
    """Yields (shot id, frame index, RGB uint8 frame) with grain off (grain is a per-frame overlay tested on its own)."""
    from . import compositor as CP
    os.environ["COPYCAT_NOGRAIN"] = "1"
    edit = json.load(open(CP.find_edit(pid)))
    CP.apply_franchise(pid)
    vault = CP.load_vault_index(pid)
    W, H = edit.get("width", 1920), edit.get("height", 1080)
    want = shots or golden_shots(edit)
    jobs, _ = CP.build_jobs(edit, W, H, Path("/tmp"), vault, set(want))
    for job in jobs:
        ctx = CP.SegmentContext(job)
        for i in _sample(ctx.n):
            yield job["shot"]["id"], i, ctx.frame(i)


def golden(pid, out, shots=None):
    import cv2
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    idx, t0 = {}, time.time()
    for sid, i, fr in _golden_frames(pid, shots):
        cv2.imwrite(str(out / f"{sid}_{i:05d}.png"), fr[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 2])
        idx.setdefault(sid, []).append(i)
    (out / "index.json").write_text(json.dumps(dict(project=pid, env=env_info(), shots=idx), indent=1))
    n = sum(len(v) for v in idx.values())
    print(f"[golden] {len(idx)} shots, {n} frames -> {out} ({time.time() - t0:.0f}s)")


def verify(pid, gdir, tol=0, shots=None):
    """Current renderer vs golden frames.  Exit status 1 when any frame differs by more than ``tol`` levels."""
    import cv2
    import numpy as np
    gdir = Path(gdir)
    idx = json.load(open(gdir / "index.json"))["shots"]
    want = [s for s in idx if not shots or s in shots]
    rows, worst, bad = {}, 0, 0
    for sid, i, fr in _golden_frames(pid, want):
        ref = cv2.imread(str(gdir / f"{sid}_{i:05d}.png"))
        if ref is None:
            continue
        d = np.abs(fr[..., ::-1].astype(np.int16) - ref.astype(np.int16))
        mx = int(d.max())
        r = rows.setdefault(sid, dict(frames=0, exact=0, max=0, npx=0, sse=0.0))
        r["frames"] += 1
        r["exact"] += mx == 0
        r["max"] = max(r["max"], mx)
        r["npx"] = max(r["npx"], int((d.max(axis=2) > 0).sum()))
        r["sse"] += float((d.astype(np.float64) ** 2).mean())
    for sid, r in rows.items():
        mse = r["sse"] / r["frames"]
        r["psnr"] = 99.0 if mse == 0 else round(10 * float(np.log10(255 ** 2 / mse)), 1)
        worst = max(worst, r["max"])
        bad += r["max"] > tol
        if r["exact"] != r["frames"]:
            print(f"[verify] {sid}: {r['exact']}/{r['frames']} identical, max diff {r['max']}, up to {r['npx']} px differ, PSNR {r['psnr']} dB")
    n = sum(r["frames"] for r in rows.values())
    ex = sum(r["exact"] for r in rows.values())
    print(f"[verify] {len(rows)} shots, {n} frames: {ex} bit-identical, worst difference {worst} level(s); "
          f"{'PASS' if not bad else 'FAIL'} at tolerance {tol}")
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pick")
    p.add_argument("project")
    p = sub.add_parser("run")
    p.add_argument("project")
    p.add_argument("--label", required=True)
    p.add_argument("--frames", type=int, default=90)
    p.add_argument("--classes")
    p.add_argument("--no-encode", action="store_true")
    p.add_argument("--crf", type=int, default=20)
    p = sub.add_parser("compare")
    p.add_argument("a")
    p.add_argument("b")
    p = sub.add_parser("ceiling")
    p.add_argument("a")
    p.add_argument("--cpus", type=int, default=4)
    p = sub.add_parser("golden")
    p.add_argument("project")
    p.add_argument("--out", required=True)
    p.add_argument("--shots")
    p = sub.add_parser("verify")
    p.add_argument("project")
    p.add_argument("--golden", required=True)
    p.add_argument("--tol", type=int, default=0)
    p.add_argument("--shots")
    a = ap.parse_args(argv)
    if a.cmd == "golden":
        return golden(a.project, a.out, a.shots.split(",") if a.shots else None)
    if a.cmd == "verify":
        return verify(a.project, a.golden, a.tol, set(a.shots.split(",")) if a.shots else None)
    if a.cmd == "pick":
        from . import compositor as CP
        edit = json.load(open(CP.find_edit(a.project)))
        chosen, share, counts = pick(edit)
        for c in ORDER:
            if c in chosen:
                print(f"{c:<12} {chosen[c]}  shots={counts[c]:<4} share of frames={share[c] * 100:5.1f}%")
    elif a.cmd == "run":
        run(a.project, a.label, a.frames, set(a.classes.split(",")) if a.classes else None, not a.no_encode, a.crf)
    elif a.cmd == "compare":
        compare(json.load(open(a.a)), json.load(open(a.b)))
    elif a.cmd == "ceiling":
        ceiling(json.load(open(a.a)), a.cpus)


if __name__ == "__main__":
    sys.exit(main())
