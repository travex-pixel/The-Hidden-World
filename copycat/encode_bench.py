"""Delivery-encode benchmark: what the upload copy of a segment costs and how close it stays to the master.

    python -m copycat.encode_bench <project> [--full] [--alternatives] [--window START LEN]... [--out benchmarks/<name>.json]

The delivery copy is a smaller H.264 file made from the QA-passed master (``releases/copycat/<p>/master.mp4``) for upload and
sharing.  The settings below are the ones segment 1 of Part 4 was delivered with (x264 ``-preset slow -tune animation``, ABR
900 kb/s, VBV 5000/10000 kb/s, AAC 128 kb/s, triple bitrate on the first 1,200 frames).  This tool only MEASURES: wall time,
CPU time (user + sys of ffmpeg), output size and bitrate, and quality against the master (PSNR and SSIM on luma+chroma, every
frame).  It never changes a delivery setting and never writes into releases/ unless --deliver is given (then the measured
full encode of the production settings is moved into place as the segment's delivery file, atomically).

--full          encode the whole segment with the production settings (the real delivery encode)
--alternatives  also encode the windows with alternative settings, for the economics table (not used for delivery)
--window S L    an excerpt window in seconds (repeatable; default: three 40 s windows at the start, middle and end)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import resource
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PRODUCTION = dict(name="production (as segment 1)", vargs=["-c:v", "libx264", "-preset", "slow", "-tune", "animation", "-b:v", "900k",
                                                          "-maxrate", "5000k", "-bufsize", "10000k"],
                  zones="0,1200,b=3.0", aargs=["-c:a", "aac", "-b:a", "128k"])
ALTERNATIVES = [
    dict(name="preset medium, same rate", vargs=["-c:v", "libx264", "-preset", "medium", "-tune", "animation", "-b:v", "900k",
                                                 "-maxrate", "5000k", "-bufsize", "10000k"], zones="0,1200,b=3.0"),
    dict(name="two-pass slow, same rate", vargs=["-c:v", "libx264", "-preset", "slow", "-tune", "animation", "-b:v", "900k",
                                                 "-maxrate", "5000k", "-bufsize", "10000k"], zones="0,1200,b=3.0", passes=2),
    dict(name="preset veryslow, same rate", vargs=["-c:v", "libx264", "-preset", "veryslow", "-tune", "animation", "-b:v", "900k",
                                                   "-maxrate", "5000k", "-bufsize", "10000k"], zones="0,1200,b=3.0"),
]


def child_cpu() -> float:
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def run(cmd, log):
    c0, t0 = child_cpu(), time.time()
    with open(log, "a") as f:
        f.write(" ".join(cmd) + "\n")
        p = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT)
    if p.returncode:
        raise RuntimeError(f"ffmpeg failed ({p.returncode}): see {log}")
    return time.time() - t0, child_cpu() - c0


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size,bit_rate:stream=codec_type,bit_rate,nb_frames",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), {})
    return dict(bytes=int(d["format"]["size"]), seconds=float(d["format"]["duration"]),
                video_kbps=round(int(v.get("bit_rate", 0)) / 1000, 1), audio_kbps=round(int(a.get("bit_rate", 0)) / 1000, 1),
                frames=int(v.get("nb_frames", 0) or 0))


def quality(ref, dist, ss=None, t=None, log=None):
    """PSNR and SSIM of `dist` against `ref` (the same window of the master), every frame; -> dict."""
    cut = (["-ss", f"{ss:.3f}"] if ss is not None else []) + (["-t", f"{t:.3f}"] if t is not None else [])
    cmd = ["ffmpeg", "-hide_banner", "-nostats", *cut, "-i", str(ref), "-i", str(dist), "-lavfi",
           "[0:v]setpts=PTS-STARTPTS,split[r1][r2];[1:v]setpts=PTS-STARTPTS[d];[d][r1]psnr[dp];[dp][r2]ssim", "-f", "null", "-"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if log:
        Path(log).open("a").write(" ".join(cmd) + "\n" + p.stderr[-2000:] + "\n")
    m1 = re.search(r"PSNR .*average:([\d.inf]+) min:([\d.inf]+)", p.stderr)
    m2 = re.search(r"SSIM .*All:([\d.]+) \(([\d.inf]+)\)", p.stderr)
    return dict(psnr_avg_db=float(m1.group(1)) if m1 else None, psnr_min_db=float(m1.group(2)) if m1 else None,
                ssim_all=float(m2.group(1)) if m2 else None, ssim_db=float(m2.group(2)) if m2 else None)


def window_zones(zones: str | None, ss: float | None, t: float | None, fps: float = 30.0) -> str | None:
    """x264 zones are frame numbers of the encode; an excerpt starts at frame 0, so shift the programme's zones by the window
    start and clip them to the window (a window outside every zone gets none)."""
    if not zones or not ss:
        return zones
    f0 = round(ss * fps)
    n = round((t or 1e9) * fps)
    out = []
    for z in zones.split("/"):
        a, b, rest = z.split(",", 2)
        a, b = int(a) - f0, int(b) - f0
        if b < 0 or a >= n:
            continue
        out.append(f"{max(a, 0)},{min(b, n - 1)},{rest}")
    return "/".join(out) or None


def encode(master, out, spec, log, ss=None, t=None):
    cut = (["-ss", f"{ss:.3f}"] if ss is not None else []) + (["-t", f"{t:.3f}"] if t is not None else [])
    zones = window_zones(spec.get("zones"), ss, t)
    x264 = (["-x264-params", f"zones={zones}"] if zones else [])
    aargs = spec.get("aargs") or PRODUCTION["aargs"]
    common = ["ffmpeg", "-v", "error", "-y", *cut, "-i", str(master), "-map", "0:v", "-map", "0:a", *spec["vargs"], *x264,
              "-pix_fmt", "yuv420p"]
    wall = cpu = 0.0
    if spec.get("passes") == 2:
        pl = str(out) + ".2pass"
        w, c = run(common + ["-pass", "1", "-passlogfile", pl, "-an", "-f", "null", "/dev/null"], log)
        wall, cpu = wall + w, cpu + c
        w, c = run(common + ["-pass", "2", "-passlogfile", pl, *aargs, "-movflags", "+faststart", str(out)], log)
        for f in Path(out).parent.glob(Path(pl).name + "*"):
            f.unlink()
    else:
        w, c = run(common + [*aargs, "-movflags", "+faststart", str(out)], log)
    return round(wall + w, 2), round(cpu + c, 2)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.encode_bench")
    ap.add_argument("project")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--alternatives", action="store_true")
    ap.add_argument("--window", nargs=2, type=float, action="append", metavar=("START", "LEN"))
    ap.add_argument("--deliver", metavar="NAME", help="move the full production encode to releases/copycat/<p>/NAME (e.g. segment2_1080p.mp4)")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    master = ROOT / "releases/copycat" / a.project / "master.mp4"
    qa = json.loads((ROOT / "releases/copycat" / a.project / "qa_report.json").read_text())
    if not qa.get("pass"):
        failed = [g.get("name") for g in qa.get("gates") or [] if g.get("hard", True) and not g.get("ok")]
        if a.deliver:       # a delivery file is only ever made from a master that passed QA
            print(f"[encode_bench] REFUSED --deliver: {a.project}'s master has not passed QA ({failed})", file=sys.stderr)
            return 2
        print(f"[encode_bench] WARNING: {a.project}'s master has not passed QA ({failed}); measuring only, nothing is "
              f"delivered", file=sys.stderr)
    work = ROOT / "build/copycat" / a.project / "encode_bench"
    work.mkdir(parents=True, exist_ok=True)
    log = work / "ffmpeg.log"
    mp = probe(master)
    dur = mp["seconds"]
    wins = a.window or [(0.0, 40.0), (dur / 2 - 20, 40.0), (dur - 60, 40.0)]
    rec = dict(project=a.project, master=dict(path=str(master.relative_to(ROOT)), **mp), cpus=os.cpu_count(),
               loadavg_start=os.getloadavg(), created=time.strftime("%Y-%m-%d %H:%M:%S"), production=dict(PRODUCTION), runs=[])
    if a.full:
        out = work / "full_production.mp4"
        w, c = encode(master, out, PRODUCTION, log)
        q = quality(master, out, log=log)
        r = dict(kind="full", spec=PRODUCTION["name"], wall_s=w, cpu_s=c, fps=round(mp["frames"] / w, 1) if w else None,
                 x_realtime=round(dur / w, 2) if w else None, **probe(out), **q)
        rec["runs"].append(r)
        print(f"[encode_bench] full production encode: {w:.0f} s wall, {c:.0f} s CPU, {r['bytes'] / 2**20:.1f} MiB, "
              f"PSNR {q['psnr_avg_db']} dB, SSIM {q['ssim_all']}", flush=True)
        if a.deliver:
            dst = master.parent / a.deliver
            tmp = dst.with_name(dst.name + ".tmp")
            os.replace(out, tmp)
            os.replace(tmp, dst)
            r["delivered_as"] = str(dst.relative_to(ROOT))
    specs = [PRODUCTION] + (ALTERNATIVES if a.alternatives else [])
    if a.alternatives:
        for spec in specs:
            tot = dict(wall_s=0.0, cpu_s=0.0, bytes=0, seconds=0.0, q=[])
            for k, (ss, ln) in enumerate(wins):
                out = work / f"win{k}_{re.sub(r'[^a-z0-9]+', '_', spec['name'])}.mp4"
                w, c = encode(master, out, spec, log, ss, ln)
                pr = probe(out)
                q = quality(master, out, ss, ln, log)
                tot["wall_s"] += w
                tot["cpu_s"] += c
                tot["bytes"] += pr["bytes"]
                tot["seconds"] += pr["seconds"]
                tot["q"].append(q)
                out.unlink()
            n = len(tot["q"])
            r = dict(kind="windows", spec=spec["name"], windows=wins, wall_s=round(tot["wall_s"], 2), cpu_s=round(tot["cpu_s"], 2),
                     bytes=tot["bytes"], seconds=round(tot["seconds"], 2), total_kbps=round(tot["bytes"] * 8 / 1000 / tot["seconds"], 1),
                     psnr_avg_db=round(sum(x["psnr_avg_db"] for x in tot["q"]) / n, 3),
                     psnr_min_db=min(x["psnr_min_db"] for x in tot["q"]),
                     ssim_all=round(sum(x["ssim_all"] for x in tot["q"]) / n, 5))
            rec["runs"].append(r)
            print(f"[encode_bench] {spec['name']:<28} windows: {r['wall_s']:.0f} s wall, {r['cpu_s']:.0f} s CPU, "
                  f"{r['total_kbps']} kb/s, PSNR {r['psnr_avg_db']} dB (min {r['psnr_min_db']}), SSIM {r['ssim_all']}", flush=True)
    rec["loadavg_end"] = os.getloadavg()
    dst = Path(a.out) if a.out else work / "encode_bench.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(rec, indent=1))
    print(f"[encode_bench] wrote {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
