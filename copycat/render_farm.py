"""Generic parallel segment renderer: resource-aware workers, a content-addressed segment store, resume, retries, telemetry.

Nothing here knows about Naruto or the compositor's pictures: a caller hands over *jobs* (dicts with ``key`` = content key,
``frames``, ``cost`` = relative CPU cost, ``label``) and a picklable *worker* ``fn(job) -> None`` that writes the segment to
``job["out"]`` (a temporary name inside the store).  The farm

* skips jobs whose verified segment is already in the store (``<store>/<key>.mp4`` + ``<key>.json`` sidecar whose frame count
  and byte size match): reuse across runs, revisions, interruptions and (with ``copycat.cache_store``) sessions;
* schedules the rest longest-first over ``workers`` processes (``auto`` = CPU budget of this container / cgroup, capped by
  available memory and by other renders already running on the machine);
* verifies each new segment (packet count == frames) before publishing it atomically (rename, then sidecar);
* retries a failed job (exception, wrong frame count, crashed / OOM-killed worker) up to ``retries`` times, rebuilding the pool
  when a worker dies, without losing finished work;
* prints live progress (frames, effective fps, cache hits, ETA from measured throughput, memory) and returns a report.

Used by ``copycat.compositor`` (picture segments).  Other engines (Reddit stories, true crime, other anime) can reuse it by
providing their own jobs + worker; see PERFORMANCE.md "Adopting the farm".
"""
from __future__ import annotations

import json
import math
import multiprocessing as mp
import os
import subprocess
import sys
import time
import traceback
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path


# --------------------------------------------------------------------------------------------------- resources
def cpu_budget() -> int:
    """CPUs this process may use: affinity mask, capped by a cgroup v2/v1 CPU quota."""
    try:
        n = len(os.sched_getaffinity(0))
    except AttributeError:
        n = os.cpu_count() or 1
    q = None
    try:
        a, b = Path("/sys/fs/cgroup/cpu.max").read_text().split()[:2]
        if a != "max":
            q = float(a) / float(b)
    except (OSError, ValueError):
        try:
            a = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_quota_us").read_text())
            b = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_period_us").read_text())
            if a > 0:
                q = a / b
        except (OSError, ValueError):
            pass
    if q:
        n = min(n, max(1, int(math.floor(q + 0.01))))
    return max(1, n)


def meminfo() -> dict:
    out = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, v = line.split(":", 1)
            out[k] = int(v.split()[0]) * 1024
    except (OSError, ValueError):
        pass
    return out


def mem_available() -> int:
    return meminfo().get("MemAvailable", 8 << 30)


def mem_used() -> int:
    m = meminfo()
    return m.get("MemTotal", 0) - m.get("MemAvailable", 0)


def tree_rss(root_pid: int | None = None) -> int:
    """Resident memory (bytes) of this process and every descendant (workers and their ffmpeg children), from /proc.
    Unlike ``mem_used`` it does not count other programs that happen to grow during the render; pages shared between forked
    workers are counted once per process, so it is an upper bound.  0 where /proc is absent."""
    root_pid = root_pid or os.getpid()
    kids, rss = {}, {}
    try:
        page = os.sysconf("SC_PAGE_SIZE")
        for name in os.listdir("/proc"):
            if not name.isdigit():
                continue
            try:
                with open(f"/proc/{name}/stat") as f:
                    rest = f.read().rsplit(")", 1)[1].split()
                kids.setdefault(int(rest[1]), []).append(int(name))
                rss[int(name)] = int(rest[21]) * page
            except (OSError, IndexError, ValueError):
                continue
    except (OSError, ValueError, AttributeError):
        return 0
    total, stack, seen = 0, [root_pid], set()
    while stack:
        p = stack.pop()
        if p in seen:
            continue
        seen.add(p)
        total += rss.get(p, 0)
        stack += kids.get(p, [])
    return total


def auto_workers(n_jobs: int, mem_per_worker: float = 2.2e9, others: int = 0) -> int:
    """Worker processes for this run: one per CPU (frame generation is single-threaded Python/OpenCV and the per-segment x264
    encoders are light), shared fairly with `others` renders already running, capped by memory and by the job count."""
    cpus = cpu_budget()
    w = max(1, cpus // (1 + max(0, others)))
    w = min(w, max(1, int(mem_available() * 0.8 // mem_per_worker)))
    return max(1, min(w, n_jobs or 1))


# --------------------------------------------------------------------------------------------------- store
def count_packets(path) -> int:
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        return int(r.stdout.strip().split(",")[0])
    except ValueError:
        return -1


class SegmentStore:
    """``<dir>/<key>.mp4`` + ``<key>.json`` ({frames, bytes, label, created, secs}).  Valid = both present and consistent."""

    def __init__(self, d):
        self.dir = Path(d)
        self.dir.mkdir(parents=True, exist_ok=True)

    def path(self, key):
        return self.dir / f"{key}.mp4"

    def meta(self, key):
        try:
            return json.loads((self.dir / f"{key}.json").read_text())
        except (OSError, ValueError):
            return None

    def valid(self, key, frames, deep=False):
        p, m = self.path(key), self.meta(key)
        if not m or not p.exists() or m.get("frames") != frames or p.stat().st_size != m.get("bytes"):
            return False
        return not deep or count_packets(p) == frames

    def publish(self, key, tmp, frames, label, secs, info=None):
        """Atomically publish a verified segment (rename the video, then write the sidecar that makes it valid)."""
        p = self.path(key)
        os.replace(tmp, p)
        side = self.dir / f"{key}.json"
        t = side.with_suffix(".json.tmp")
        t.write_text(json.dumps(dict(frames=frames, bytes=p.stat().st_size, label=label, created=time.time(), secs=round(secs, 2),
                                     info=info or {})))
        os.replace(t, side)

    def drop(self, key):
        for s in (".json", ".mp4"):
            try:
                (self.dir / f"{key}{s}").unlink()
            except OSError:
                pass

    def keys(self):
        return {p.stem for p in self.dir.glob("*.json") if not p.name.endswith(".tmp")}

    def gc(self, keep: set, min_age_s=0.0):
        """Delete segments not in `keep` (and stray temporaries).  -> bytes freed."""
        freed, now = 0, time.time()
        for p in list(self.dir.iterdir()):
            stem = p.name.split(".")[0]
            if stem in keep and ".part" not in p.name:              # a kept key's leftover .part from a killed run still goes
                continue
            try:
                if now - p.stat().st_mtime < min_age_s:
                    continue
                freed += p.stat().st_size
                p.unlink()
            except OSError:
                pass
        return freed


# --------------------------------------------------------------------------------------------------- runner
def _run_one(args):
    fn, job = args
    t0 = time.time()
    try:
        info = fn(job) or {}
        n = count_packets(job["out"])
        if n != job["frames"]:
            raise RuntimeError(f"segment has {n} frames, expected {job['frames']}")
        return job["key"], None, time.time() - t0, info
    except BaseException:                                              # noqa: BLE001 - reported to the parent, retried there
        try:
            Path(job["out"]).unlink()
        except OSError:
            pass
        return job["key"], traceback.format_exc(limit=6), time.time() - t0, {}


def _fmt_t(s):
    s = int(max(0, s))
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


class Telemetry:
    def __init__(self, label, jobs_total, frames_total, cost_total, reused_frames, reused_jobs, workers, fps, stream=sys.stdout):
        self.label, self.jobs_total, self.frames_total, self.cost_total = label, jobs_total, frames_total, cost_total
        self.reused_frames, self.reused_jobs, self.workers, self.fps = reused_frames, reused_jobs, workers, fps
        self.t0 = time.time()
        self.done_frames = self.done_cost = self.done_jobs = 0
        self.failures = self.retries = 0
        self.mem0 = mem_used()
        self.mem_peak = 0                       # system-wide growth since the start (includes other programs)
        self.rss_peak = 0                       # this render's own process tree
        self.stream = stream
        self.last_beat = 0.0

    def sample_mem(self):
        self.mem_peak = max(self.mem_peak, mem_used() - self.mem0)
        self.rss_peak = max(self.rss_peak, tree_rss())

    def eta(self):
        el = time.time() - self.t0
        if self.done_cost <= 0 or el < 1:
            return None
        return (self.cost_total - self.done_cost) / (self.done_cost / el)

    def line(self, note=""):
        el = time.time() - self.t0
        fps = self.done_frames / el if el > 0 else 0.0
        eta = self.eta()
        pct = 100.0 * self.done_frames / max(1, self.frames_total)
        return (f"[{self.label}] {self.done_frames}/{self.frames_total} fr ({pct:.0f}%) | jobs {self.done_jobs}/{self.jobs_total}"
                f" | reused {self.reused_jobs} ({self.reused_frames} fr) | {fps:.1f} fps = {fps / self.fps:.2f}x realtime"
                f" | workers {self.workers} | {_fmt_t(el)} elapsed" + (f", ETA {_fmt_t(eta)}" if eta is not None else "")
                + f" | mem +{self.mem_peak / 2**30:.1f} GiB" + (f" | {self.failures} failed" if self.failures else "") + (f" | {note}" if note else ""))

    def emit(self, note=""):
        self.sample_mem()
        print(self.line(note), file=self.stream, flush=True)
        self.last_beat = time.time()


def run(jobs, fn, store: SegmentStore, workers="auto", retries=2, label="render", fps=30, heartbeat=30.0, deep_verify=False,
        others=0, mem_per_worker=2.2e9):
    """Render every job whose segment is not in the store.  -> report dict (raises RuntimeError if a job still fails)."""
    todo, reused_f, reused_j = [], 0, 0
    for j in jobs:
        if store.valid(j["key"], j["frames"], deep_verify):
            reused_f += j["frames"]
            reused_j += 1
        else:
            todo.append(j)
    todo.sort(key=lambda j: -j["cost"])                                 # longest processing time first
    w = auto_workers(len(todo), mem_per_worker, others) if workers in (None, "auto", 0) else max(1, min(int(workers), len(todo) or 1))
    tel = Telemetry(label, len(todo), sum(j["frames"] for j in todo), sum(j["cost"] for j in todo), reused_f, reused_j, w, fps)
    print(f"[{label}] {len(jobs)} segments: {reused_j} reused from the cache ({reused_f} fr), {len(todo)} to render "
          f"({tel.frames_total} fr) on {w} worker(s) [cpu budget {cpu_budget()}, {mem_available() / 2**30:.1f} GiB free]", flush=True)
    attempts = {j["key"]: 0 for j in todo}
    errors = {}
    secs = {}
    queue = list(todo)
    while queue:
        ctx = mp.get_context("fork")
        broken = False
        with ProcessPoolExecutor(max_workers=w, mp_context=ctx) as ex:
            futs = {}
            for j in queue:
                j["out"] = str(store.dir / f"{j['key']}.part.mp4")
                attempts[j["key"]] += 1
                futs[ex.submit(_run_one, (fn, j))] = j
            queue = []
            pending = set(futs)
            while pending:
                done, pending = wait(pending, timeout=heartbeat, return_when=FIRST_COMPLETED)
                for f in done:
                    j = futs[f]
                    try:
                        key, err, dt, info = f.result()
                    except BrokenProcessPool:
                        broken, err, dt, info = True, "worker process died (crash or out of memory)", 0.0, {}
                    if err is None:
                        store.publish(j["key"], j["out"], j["frames"], j.get("label", ""), dt, info)
                        for w_ in info.get("warnings") or []:
                            print(f"[{label}] QA WARNING {j.get('label')}: {w_}", flush=True)
                        secs[j["key"]] = dt
                        tel.done_frames += j["frames"]
                        tel.done_cost += j["cost"]
                        tel.done_jobs += 1
                        tel.emit(f"{j.get('label', '')} {j['frames']} fr in {dt:.1f}s ({j['frames'] / max(dt, 1e-6):.1f} fps)")
                    else:
                        errors[j["key"]] = err
                        tel.failures += 1
                        if attempts[j["key"]] <= retries:
                            tel.retries += 1
                            queue.append(j)
                            print(f"[{label}] WARNING {j.get('label')} failed (attempt {attempts[j['key']]}), will retry: "
                                  f"{err.strip().splitlines()[-1]}", flush=True)
                        else:
                            print(f"[{label}] ERROR {j.get('label')} failed {attempts[j['key']]} times:\n{err}", flush=True)
                if not done or time.time() - tel.last_beat >= heartbeat:
                    tel.emit("working")
                if broken:
                    for f in pending:                                  # the pool is unusable: resubmit what was in flight
                        j = futs[f]
                        if not store.valid(j["key"], j["frames"]) and attempts[j["key"]] <= retries:
                            queue.append(j)
                    pending = set()
        if broken:
            print(f"[{label}] WARNING a worker died; restarting the pool for {len(queue)} job(s)", flush=True)
    failed = [j for j in todo if not store.valid(j["key"], j["frames"])]
    warnings = []
    for j in jobs:                                                      # QA findings of every segment in the programme (new + reused)
        for w_ in ((store.meta(j["key"]) or {}).get("info") or {}).get("warnings") or []:
            warnings.append(dict(segment=j.get("label"), finding=w_))
    el = time.time() - tel.t0
    tel.sample_mem()
    report = dict(segments=len(jobs), reused=reused_j, reused_frames=reused_f, rendered=len(todo) - len(failed),
                  rendered_frames=tel.done_frames, failed=len(failed), retries=tel.retries, workers=w, cpu_budget=cpu_budget(),
                  seconds=round(el, 2), render_fps=round(tel.done_frames / el, 2) if el > 0 and tel.done_frames else None,
                  mem_peak_gib=round(tel.mem_peak / 2**30, 2), tree_rss_peak_gib=round(tel.rss_peak / 2**30, 2), job_seconds=secs, qa_warnings=warnings)
    if failed:
        raise RuntimeError(f"{len(failed)} segment(s) failed after {retries} retries: " + ", ".join(j.get("label", j["key"]) for j in failed[:10]))
    return report
