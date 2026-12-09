"""Dependency-aware, resumable production scheduler for one copycat segment (and for a film of segments).

    python -m copycat.produce plan    <project> [--json] [--why]      # what is up to date / stale / blocked, why, and what it costs
    python -m copycat.produce run     <project> [--to S] [--from S] [--audio] [--dry-run] [--keep-going] [--force] [--no-preflight]
                                                [--overwrite-plan] [--rebuild-released]
    python -m copycat.produce film    <prefix> [plan|run] [--join] [--encode] [--audio]
    python -m copycat.produce verify  <project> [--deep]              # every stored segment against its sidecar (exit 1 if the manifest is broken)
    python -m copycat.produce clean   <project>|--all [--dry-run] [--accepted]
    python -m copycat.produce disk                                    # per-project usage + what `clean` would reclaim
    python -m copycat.produce recover <project>                       # diagnose a stuck / failed project, print the one next command
    python -m copycat.produce adopt   <project>                       # record a finished, pre-pipeline project as accepted / up to date

Stage graph (one segment)::

    audio -> words ----------------------> render -> mux -> qa
    plan  -> map -> setup ----------------^    (storyboard is optional)

A stage's FINGERPRINT is the hash of: the content digests of its input files / directories (``render_cache.file_digest``), the
digests of the code modules that matter (``render_cache`` import-closure scan), and its config knobs.  Upstream stages feed
downstream ones through their OUTPUT FILES (a stage that reruns and writes identical bytes does not invalidate its children: early
cut-off); where an output is too big to hash (the picture, the master) the upstream stage's recorded fingerprint stands in.

State: ``build/copycat/<p>/pipeline/state.json`` (atomic: tmp + os.replace), logs in ``pipeline/logs/<stage>.log``, run lock in
``pipeline/run.lock`` (pid + process start time, so a dead or recycled pid is detected).  Nothing in here renders, voices or
decodes anything itself: every stage is the documented command, run as a subprocess.  The audio stage never runs when any beat is
uncached unless ``--audio`` is given (Fish bills by text); the cache check mirrors ``fish_audio.FishClient.synth`` and never calls the API.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "copycat"
STATE_VERSION = 1
PROD_CRF = 20
BIG_FILE = 64 << 20                      # files above this are digested once and remembered by (size, mtime) in the state
PY = sys.executable

# Measured rates (PERFORMANCE.md, CONTRACT 31) used ONLY when a project has no recorded history.  Always labelled "estimate".
FALLBACK_RENDER_FPS = 18.0               # 31,677 frames in 1,707-1,803 s, cold, 4 vCPU
FALLBACK_QA_PER_VIDEO_S = 186.3 / 1055.9
FALLBACK_MUX_S = 9.2
FALLBACK_WORDS_S = 75.0                  # per segment (222 beats), 4 cores
EST = "estimate from PERFORMANCE.md"
# preflight.run(pid, stage=...) knows script | audio | picture | all: the checks that must hold BEFORE the first stage to run
PREFLIGHT_STAGE = {"audio": "script", "words": "script", "plan": "audio", "map": "audio", "setup": "picture", "storyboard": "picture",
                   "render": "picture", "mux": "picture", "qa": "picture"}


# ------------------------------------------------------------------------------------------------ small helpers
def fmt_s(s):
    if s is None:
        return "?"
    s = int(round(s))
    return f"{s // 3600}h{s // 60 % 60:02d}m{s % 60:02d}s" if s >= 3600 else (f"{s // 60}m{s % 60:02d}s" if s >= 60 else f"{s}s")


def fmt_b(n):
    n = float(n)
    for u in ("B", "KiB", "MiB", "GiB"):
        if n < 1024 or u == "GiB":
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024


def atomic_write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True))
    os.replace(tmp, path)


def load_side_memo(path: Path) -> dict:
    """The side memo: big-file digests and audio-clip probe results keyed by (size, mtime).  It is a cache, not state: every entry is
    checked against the file before use, so `plan` (which never writes state.json) may write it and a lost write costs time only."""
    m = read_json(path, None, quiet=True) if path.exists() else None
    m = m if isinstance(m, dict) else {}
    for k in ("digest", "clip"):
        if not isinstance(m.get(k), dict):
            m[k] = {}
    return m


def save_side_memo(path: Path, memo: dict):
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(memo, sort_keys=True))
        os.replace(tmp, path)
    except OSError:
        pass


_WARNED: set = set()


def warn_once(msg: str):
    """A visible, once-per-process warning line (stderr) for something that was skipped, and what that means."""
    if msg not in _WARNED:
        _WARNED.add(msg)
        print(f"[pipeline] WARNING: {msg}", file=sys.stderr, flush=True)


def read_json(path, default=None, quiet=False):
    """The parsed file, `default` when it does not exist.  A file that exists but cannot be read / parsed also gives `default`, with a warning
    (unless `quiet`): callers treat it as absent, and the operator must be told."""
    try:
        return json.loads(Path(path).read_text())
    except FileNotFoundError:
        return default
    except (OSError, ValueError) as e:
        if not quiet:
            warn_once(f"cannot read {path} ({type(e).__name__}: {e}); treating it as absent")
        return default


def tree_size(path: Path) -> int:
    """Bytes under `path` (symlinks are never followed)."""
    p = Path(path)
    try:
        if p.is_symlink() or p.is_file():
            return p.lstat().st_size
        total = 0
        for dp, dn, fn in os.walk(p, followlinks=False):
            for f in fn:
                try:
                    total += os.lstat(os.path.join(dp, f)).st_size
                except OSError:
                    pass
        return total
    except OSError:
        return 0


def proc_ticks(pid):
    """Process start time in clock ticks since boot (/proc/<pid>/stat field 22), or None when the process does not exist / is a zombie."""
    try:
        data = Path(f"/proc/{int(pid)}/stat").read_text()
        rest = data.rsplit(")", 1)[1].split()
        return None if rest[0] == "Z" else int(rest[19])
    except (OSError, ValueError, IndexError, TypeError):
        return None


def pid_alive(pid, ticks=None):
    t = proc_ticks(pid) if pid else None
    return t is not None and (ticks is None or t == ticks)


class LockHeld(Exception):
    def __init__(self, info):
        super().__init__(f"locked by pid {info.get('pid')}")
        self.info = info


class FileLock:
    """Lock file holding {pid, start_ticks, ...}, published with a hard link so it is never observed empty.  A lock whose process is gone (or whose
    pid was recycled) is stale and is taken over; an unreadable / empty lock younger than EMPTY_LOCK_S belongs to a run that is starting."""
    EMPTY_LOCK_S = 10.0

    def __init__(self, path, **info):
        self.path, self.info, self.took_over = Path(path), info, None

    def _create(self, body) -> bool:
        tmp = self.path.with_name(f"{self.path.name}.{os.getpid()}.new")
        tmp.write_text(json.dumps(body))
        try:
            os.link(tmp, self.path)                                  # atomic: fails when the lock exists, readers see the whole body
            return True
        except FileExistsError:
            return False
        except OSError:                                              # no hard links here: fall back to O_EXCL (+ the empty-lock grace below)
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                return False
            with os.fdopen(fd, "w") as f:
                json.dump(body, f)
            return True
        finally:
            with contextlib.suppress(OSError):
                tmp.unlink()

    def acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        body = dict(self.info, pid=os.getpid(), start_ticks=proc_ticks(os.getpid()), at=time.time())
        for _ in range(3):
            if self._create(body):
                return self
            cur = read_json(self.path, {}, quiet=True) or {}
            if not cur:                                              # empty / half-written: a run that is starting right now, unless it is old
                try:
                    young = time.time() - self.path.stat().st_mtime < self.EMPTY_LOCK_S
                except OSError:
                    continue                                         # vanished meanwhile: try again
                if young:
                    raise LockHeld({})
            elif cur.get("pid") and cur["pid"] != os.getpid() and pid_alive(cur["pid"], cur.get("start_ticks")):
                raise LockHeld(cur)
            self.took_over = cur
            if (read_json(self.path, {}, quiet=True) or {}) == cur:     # still the lock we judged stale (not one a faster process just took)
                with contextlib.suppress(FileNotFoundError):
                    os.unlink(self.path)
        raise LockHeld(read_json(self.path, {}, quiet=True) or {})

    def update(self, **kw):
        body = read_json(self.path, {}, quiet=True) or {}
        if body.get("pid") == os.getpid():
            body.update(kw)
            atomic_write_json(self.path, body)

    def release(self):
        cur = read_json(self.path, {}, quiet=True) or {}
        if cur.get("pid") == os.getpid():
            with contextlib.suppress(FileNotFoundError):
                os.unlink(self.path)


# ------------------------------------------------------------------------------------------------ digests (render_cache's)
def rc():
    from . import render_cache
    return render_cache


_ABS_IMPORT = re.compile(r"^\s*(?:from\s+copycat(?:\.([\w.]+))?\s+import\s+([^\n#]+)|import\s+copycat\.([\w.]+))", re.M)


def module_closure(entries, pkg: Path = PKG, root: Path = ROOT) -> list:
    """Relative paths of the copycat modules `entries` (names like ``mapper.py``) can import: render_cache's relative-import scan
    plus ``from copycat import x`` / ``from copycat.x import y`` (audio and mapper use those)."""
    RC = rc()
    seen, stack = set(), [pkg / e for e in entries if (pkg / e).is_file()]
    while stack:
        f = stack.pop().resolve()
        if f in seen:
            continue
        seen.add(f)
        text = f.read_text(encoding="utf-8", errors="replace")
        for dots, mod, names in RC._IMPORT_RE.findall(text):
            stack += RC._resolve(f, dots, mod, names)
        for mod, names, mod2 in _ABS_IMPORT.findall(text):
            base = pkg.joinpath(*mod.split(".")) if mod else pkg
            cands = [base.with_suffix(".py"), base / "__init__.py"] if mod else []
            cands += [base / f"{n.split(' as ')[0].strip()}.py" for n in re.split(r"[,()\s]+", names) if n.strip() and n.strip() != "as"]
            if mod2:
                cands += [pkg.joinpath(*mod2.split(".")).with_suffix(".py")]
            stack += [c for c in cands if c.is_file()]
    return sorted(str(p.relative_to(root)) for p in seen if root in p.parents)


def code_map(rels, root: Path = ROOT) -> dict:
    """{module path: short content digest} (render_cache.file_digest)."""
    RC = rc()
    return {r: RC.file_digest(root / r)[:12] for r in rels}


def dir_digest(path: Path) -> str:
    """Digest of a directory tree's content (names + file digests), ignoring bytecode and temporaries."""
    RC = rc()
    h = hashlib.sha1()
    for f in sorted(Path(path).rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts and f.suffix not in (".pyc", ".tmp") and ".part" not in f.name:
            h.update(f"{f.relative_to(path)}:{RC.file_digest(f)}\n".encode())
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------ script / overrides snapshots
BEAT_GROUPS = {
    "text": ("text",),
    "speaker": ("speaker",),
    "delivery": ("register", "direction", "direction2", "emotion", "pause_class", "pause_after_ms"),
    "picture": ("visuals", "camera", "vfx", "flash_forward", "insert", "end_scene"),
}
GROUP_ORDER = ("text", "speaker", "delivery", "picture", "other")


def _h6(v) -> str:
    return hashlib.sha1(json.dumps(v, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:6]


def beat_hashes(script: dict) -> dict:
    """{beat id: 30 hex chars} = text, speaker, delivery, picture, other fields' 6-char hashes (compact: never a copy of the script)."""
    out = {}
    for ch in script.get("chapters", []):
        for b in ch.get("beats", []):
            used = {k for g in BEAT_GROUPS.values() for k in g} | {"id"}
            parts = [_h6({k: b.get(k) for k in BEAT_GROUPS[g]}) for g in ("text", "speaker", "delivery", "picture")]
            parts.append(_h6({k: v for k, v in b.items() if k not in used}))
            out[b["id"]] = "".join(parts)
    return out


def script_snapshot(script: dict) -> dict:
    head = {k: _h6(v) for k, v in script.items() if k != "chapters"}
    return {"beats": beat_hashes(script), "order": [b["id"] for c in script.get("chapters", []) for b in c.get("beats", [])],
            "chapters": [c.get("id") for c in script.get("chapters", [])], "head": head}


def diff_script(old: dict | None, script: dict) -> dict:
    """Beat-level change list against a snapshot: {changed: {group: [ids]}, added, removed, moved, head, first_changed (index)}."""
    new = script_snapshot(script)
    res = {"changed": {}, "added": [], "removed": [], "moved": False, "head": [], "first": None, "n": len(new["order"])}
    if not old:
        return dict(res, no_snapshot=True)
    ob, nb = old.get("beats", {}), new["beats"]
    res["added"] = [i for i in new["order"] if i not in ob]
    res["removed"] = [i for i in old.get("order", []) if i not in nb]
    for i in new["order"]:
        if i in ob and ob[i] != nb[i]:
            for k, g in enumerate(GROUP_ORDER):
                if ob[i][k * 6:(k + 1) * 6] != nb[i][k * 6:(k + 1) * 6]:
                    res["changed"].setdefault(g, []).append(i)
    common_old = [i for i in old.get("order", []) if i in nb]
    common_new = [i for i in new["order"] if i in ob]
    res["moved"] = common_old != common_new
    res["head"] = sorted(k for k in set(old.get("head", {})) | set(new["head"]) if old.get("head", {}).get(k) != new["head"].get(k))
    touched = set(res["added"]) | {i for v in res["changed"].values() for i in v}
    idx = [k for k, i in enumerate(new["order"]) if i in touched]
    res["first"] = min(idx) if idx else None
    return res


def _ids(ids, n=6):
    ids = list(ids)
    return ", ".join(ids[:n]) + (f" (+{len(ids) - n} more)" if len(ids) > n else "")


def describe_script_diff(d: dict) -> str | None:
    if d.get("no_snapshot"):
        return None
    parts = []
    for g in GROUP_ORDER:
        if d["changed"].get(g):
            label = {"text": "text", "speaker": "speaker", "delivery": "delivery", "picture": "picture fields", "other": "other fields"}[g]
            parts.append(f"{_ids(d['changed'][g])} {label}")
    if d["added"]:
        parts.append(f"added {_ids(d['added'])}")
    if d["removed"]:
        parts.append(f"removed {_ids(d['removed'])}")
    if d["moved"]:
        parts.append("beats reordered")
    if d["head"]:
        parts.append("header: " + ", ".join(d["head"]))
    if not parts:
        return None
    return ("beats " if (d["added"] or d["removed"] or d["changed"]) else "") + "; ".join(parts)


OVERRIDE_LABEL = {"asset_id": "asset", "crop": "crop", "layout": "layout", "power": "power", "grade": "grade", "vfx": "vfx", "duo": "duo",
                  "scene_camera": "camera", "camera": "camera", "cam_amp": "camera", "transition_in": "transition"}


def override_hashes(ov: dict) -> dict:
    """{override key (beat#cut): {field: 6-char hash}}; `_config` keys are hashed field by field under the key '_config'."""
    out = {}
    for k, v in (ov or {}).items():
        if k == "_config" and isinstance(v, dict):
            out["_config"] = {f: _h6(x) for f, x in v.items()}
        elif isinstance(v, dict):
            out[k] = {f: _h6(x) for f, x in v.items()}
        else:
            out.setdefault("_config", {})[k] = _h6(v)
    return out


def diff_overrides(old: dict | None, ov: dict, edit: dict | None = None) -> str | None:
    """'shots s031 (crop), s077 (asset); _config: lock_seconds' - override keys are mapped to the edit's shot ids when an edit exists."""
    if old is None:
        return None
    new = override_hashes(ov)
    shots = {}
    for s in (edit or {}).get("shots", []):
        if s.get("key"):
            shots.setdefault(str(s["key"]), []).append(s["id"])
    rows, cfg = [], []
    for k in sorted(set(old) | set(new)):
        o, n = old.get(k), new.get(k)
        if o == n:
            continue
        if k == "_config":
            cfg = sorted(f for f in set(o or {}) | set(n or {}) if (o or {}).get(f) != (n or {}).get(f))
            continue
        fields = sorted({OVERRIDE_LABEL.get(f, f) for f in set(o or {}) | set(n or {}) if (o or {}).get(f) != (n or {}).get(f)})
        what = "added" if o is None else ("removed" if n is None else "/".join(fields))
        ids = shots.get(k) or [k]
        rows.append(f"{'+'.join(ids)} {what}")
    parts = []
    if rows:
        parts.append(("shots " if edit else "overrides ") + ", ".join(rows[:8]) + (f" (+{len(rows) - 8} more)" if len(rows) > 8 else ""))
    if cfg:
        parts.append("_config: " + ", ".join(cfg))
    return "; ".join(parts) or None


# ------------------------------------------------------------------------------------------------ audio cache probe (no API)
class _Patch:
    def __init__(self, mod, **attrs):
        self.mod, self.attrs, self.old = mod, attrs, {}

    def __enter__(self):
        for k, v in self.attrs.items():
            self.old[k] = getattr(self.mod, k)
            setattr(self.mod, k, v)

    def __exit__(self, *a):
        for k, v in self.old.items():
            setattr(self.mod, k, v)


class CacheProbeClient:
    """Stands in for ``FishClient`` while ``audio_drama.synth_fish`` walks the script: same cache path and hit test as
    ``FishClient.synth`` (``fish_audio.cache_path`` of the request's cache key; hit = file exists and duration > MIN_CLIP_S), no API."""

    def __init__(self, model, memo=None):
        self.model, self.seen = model, []
        self.memo, self.dirty = (memo if memo is not None else {}), False

    def synth(self, beat_id, spoken_text, reference_id, speed=1.0, temperature=0.7, voice_label=None, use_cache=True, validate=True, extra=None):
        from . import fish_audio as FA
        extra = {k: v for k, v in (extra or {}).items() if k in ("top_p", "repetition_penalty", "volume") and v is not None} or None
        path = FA.cache_path(beat_id, FA.cache_key(self.model, reference_id, spoken_text, speed, temperature, extra))
        try:
            stt = path.stat()
        except OSError:
            stt = None
        m = self.memo.get(str(path)) if stt else None
        if m and m[0] == stt.st_size and m[1] == stt.st_mtime_ns:        # the same file was probed before: one stat instead of one ffprobe
            hit = bool(m[2])
        else:
            hit, sure = bool(stt) and FA.ffprobe_duration(path) > FA.MIN_CLIP_S, True
            if stt and not hit:                                          # same rule as FishClient.synth: "ffprobe could not run" is not a miss
                try:
                    hit = FA._probe_once(path) > FA.MIN_CLIP_S
                except Exception:                                        # noqa: BLE001
                    hit, sure = True, False
            if stt and sure:                                             # an unproven hit is never remembered
                self.memo[str(path)] = [stt.st_size, stt.st_mtime_ns, hit]
                self.dirty = True
        self.seen.append((beat_id, len(spoken_text), hit))
        return path


def probe_audio_cache(pid: str, root: Path = ROOT) -> dict:
    """Which beats would `audio_drama --engine fish` have to synthesise?  Runs audio_drama's OWN beat -> (voice, text, speed, temperature)
    logic (``synth_fish``) with a client that only computes ``fish_audio.cache_path`` and checks the same hit test as ``FishClient.synth``
    (file exists and ffprobe duration > MIN_CLIP_S).  The Fish API is never called.
    -> {ok, engine, beats, uncached: [{beat, chars}], chars, calls, error}.  ``ok`` False = could not prove anything (treat as uncached)."""
    try:
        import numpy as np
        from . import audio_drama as AD, fish_audio as FA
        script = AD.load_script(root / "copycat/projects" / pid / "script.json")
        fid = script.get("franchise") or AD.FR.id_for_project(pid)
        prof = AD.AP.profile_for(fid)
        if AD.RG.enabled(script):
            prof = AD.RG.profile(prof)
        fcast = AD.VC.load_fish_cast(AD.VC.fish_cast_path(fid))
        speakers = sorted({b["speaker"] for c in script["chapters"] for b in c["beats"]})
        gaps = AD.VC.missing_roles(fcast, speakers, prof["role_fallback"]) if fcast else speakers
        nbeats = sum(len(c["beats"]) for c in script["chapters"])
        if not fcast or gaps:
            return dict(ok=True, engine="piper", beats=nbeats, uncached=[], chars=0, calls=0, error=None, no_fish_voice=list(gaps), no_fish_cast=not fcast)
        side_path = root / "build/copycat" / pid / "pipeline" / "memo.json"
        side = load_side_memo(side_path)
        probe = CacheProbeClient(FA.model_name(), side["clip"])

        with _Patch(AD, fish_line_48k=lambda *a, **k: (np.zeros(1, np.float32), 1), _take_measure=lambda p, t: {}), \
                _Patch(AD.RG, choose_take=lambda reg, ms: (0, [])):
            AD.synth_fish(script["chapters"], fcast, probe, True, lambda *a: None, prof)
        if probe.dirty:
            fresh = load_side_memo(side_path)                            # keep digests another command wrote meanwhile
            fresh["clip"] = side["clip"]
            save_side_memo(side_path, fresh)
        miss = [(b, n) for b, n, hit in probe.seen if not hit]
        by_beat = {}
        for b, n in miss:
            by_beat[b.split("~t")[0]] = by_beat.get(b.split("~t")[0], 0) + n
        return dict(ok=True, engine="fish", beats=nbeats, uncached=[dict(beat=b, chars=n) for b, n in by_beat.items()],
                    chars=sum(n for _b, n in miss), calls=len(miss), error=None)
    except BaseException as e:                                          # noqa: BLE001 - nothing proven: callers treat as "may cost money"
        if isinstance(e, KeyboardInterrupt):
            raise
        return dict(ok=False, engine=None, beats=None, uncached=[], chars=None, calls=None, error=f"{type(e).__name__}: {e}"[:200])


# ------------------------------------------------------------------------------------------------ stage model
class Ctx:
    """Everything a stage needs to know about where its project lives.  `root` is the repository root (a tmp dir in tests)."""

    def __init__(self, pid, root=ROOT, **extra):
        self.pid, self.root = pid, Path(root)
        self.proj = self.root / "copycat/projects" / pid
        self.build = self.root / "build/copycat" / pid
        self.rel = self.root / "releases/copycat" / pid
        self.pipe = self.build / "pipeline"
        self.script = self.proj / "script.json"
        self.audio = self.build / "audio"
        self.video = self.build / "video"
        self.memo = {}
        self.state = None
        self.extra = extra

    def rec(self, name):
        return ((self.state or {}).get("stages") or {}).get(name)


@dataclass
class Stage:
    name: str
    title: str = ""
    needs: tuple = ()
    inputs: Callable = lambda ctx: {}                    # -> {label: Path | str(digest) | None(missing)}
    optional_inputs: tuple = ()                          # labels whose file may be absent ("absent" is then part of the fingerprint)
    code: Callable = lambda ctx: {}                      # -> {module: digest}
    config: Callable = lambda ctx: {}
    outputs: Callable = lambda ctx: {}                   # -> {label: Path}
    cleanable: tuple = ()                                # output labels `clean --accepted` may remove (not required once accepted)
    reads: dict = field(default_factory=dict)            # {upstream stage: (cleanable output labels this stage needs back)}
    cmd: Callable = None                                 # (ctx, opts) -> argv
    costs_money: bool = False
    heavy: bool = False
    optional: bool = False
    watch_outputs: bool = False                          # outputs edited by hand since the run are a conflict (the stage would overwrite them)
    satisfied: Callable = None                           # (ctx, rec) -> (ok, reason): extra "is the work really still there" check
    commit: Callable = None                              # (ctx, ran_ok) -> problem | None: runs after the command; moves a temp output over the real one only if it is good
    explain: dict = field(default_factory=dict)          # {label: (ctx, rec) -> str | None}
    cost: Callable = None                                # (ctx, status) -> dict
    eta: Callable = None                                 # (ctx, cost) -> (seconds, unit rate source) fallback in seconds
    on_ok: Callable = None                               # (ctx, state, rec)
    gate: Callable = None                                # (ctx, opts, status) -> message | None  (money gate)
    blockers: Callable = None                            # (ctx) -> [reason]


@dataclass
class Status:
    name: str
    own: str = "stale"                                   # ok | stale | missing | failed | running
    status: str = "stale"                                # own + upstream overlay: ok | stale | blocked | missing | failed | running
    reasons: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    cost: dict = field(default_factory=dict)
    eta: float | None = None
    eta_src: str | None = None
    fp: str | None = None
    digests: dict = field(default_factory=dict)
    code: dict = field(default_factory=dict)
    config: dict = field(default_factory=dict)
    missing: list = field(default_factory=list)
    gated: str | None = None
    blocked_by: list = field(default_factory=list)
    own_reasons: list = field(default_factory=list)
    code_only: bool = False                              # stale for one reason only: the engine's code changed (no input, no config)

    def as_dict(self):
        return dict(name=self.name, status=self.status, own=self.own, reasons=self.reasons, notes=self.notes, cost=self.cost,
                    eta_seconds=self.eta, eta_source=self.eta_src, fingerprint=self.fp, missing_inputs=self.missing, gate=self.gated)


class Opts:
    def __init__(self, **kw):
        self.audio = kw.get("audio", False)
        self.crf = kw.get("crf", PROD_CRF)
        self.workers = kw.get("workers")
        self.keep_going = kw.get("keep_going", False)
        self.__dict__.update({k: v for k, v in kw.items() if k not in self.__dict__})


# ------------------------------------------------------------------------------------------------ the engine
def default_runner(argv, log: Path, cwd, echo, progress_s=15.0):
    """Run `argv`; everything goes to `log`; the console gets the stage's own progress lines (at most one per progress_s) + warnings/errors."""
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    last = 0.0
    with open(log, "w", errors="replace") as lf:
        p = subprocess.Popen(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, errors="replace", env=env)
        try:
            for line in p.stdout:
                lf.write(line)
                lf.flush()
                s = line.rstrip()
                if re.search(r"ERROR|WARNING|Traceback|FAIL", s) or (s.startswith("[") and time.time() - last >= progress_s):
                    echo("        " + s[:200])
                    last = time.time()
            return p.wait()
        except BaseException:
            p.terminate()
            with contextlib.suppress(Exception):
                p.wait(10)
            raise


def other_renders(root=ROOT, rendering=None) -> dict:
    """{project: processes} of renders running now (copycat.renders), restricted to real projects: `renders.project_of` also reports the
    word after `produce` for sub-commands it does not know (`run`, `plan`, ...), which are not projects."""
    try:
        from . import renders
        r = (rendering or renders.rendering)()
    except Exception as e:                                               # noqa: BLE001
        warn_once(f"could not look for running renders ({type(e).__name__}: {e}); assuming none, so a CPU-heavy stage may start next to a render")
        return {}
    known = {p.name for p in (Path(root) / "copycat/projects").iterdir()} if (Path(root) / "copycat/projects").is_dir() else set()
    return {p: n for p, n in r.items() if p in known}


class Pipeline:
    def __init__(self, ctx: Ctx, stages: list, runner=default_runner, busy=None, probe=None, preflight=None, out=print, now=time.time):
        self.ctx, self.stages = ctx, list(stages)
        self.by_name = {s.name: s for s in self.stages}
        self.runner, self.out, self.now = runner, out, now
        self.busy = busy or (lambda: other_renders(ctx.root))
        self.preflight_fn = preflight
        self.state_path = ctx.pipe / "state.json"
        self.state = self.load()
        self.side_path, self.side_dirty = ctx.pipe / "memo.json", False
        self.side = load_side_memo(self.side_path)
        ctx.state = self.state
        ctx.probe = probe

    # ---- state
    def load(self):
        self.aside = None                                               # (reason, backup name) when a state.json had to be set aside (done by run())
        st = read_json(self.state_path, None, quiet=True)
        if self.state_path.exists() and (not isinstance(st, dict) or st.get("version") != STATE_VERSION):
            v = st.get("version") if isinstance(st, dict) else None
            self.aside = (f"version {v!r}, this scheduler writes {STATE_VERSION}" if isinstance(st, dict) else "it is not a readable JSON object",
                          f"state.json.v{v}.bak" if isinstance(st, dict) else "state.json.corrupt.bak")
            st = {}
        if not isinstance(st, dict):
            st = {}
        st.setdefault("version", STATE_VERSION)
        st.setdefault("project", self.ctx.pid)
        for k in ("stages", "history", "snapshots", "memo"):
            st.setdefault(k, {})
        return st

    def save(self):
        atomic_write_json(self.state_path, self.state)

    def save_side(self):
        if self.side_dirty:
            fresh = load_side_memo(self.side_path)                      # keep clip results the audio probe wrote meanwhile
            fresh["digest"].update(self.side["digest"])
            save_side_memo(self.side_path, fresh)
            self.side_dirty = False

    # ---- digests
    def digest(self, p: Path) -> str:
        p = Path(p)
        if p.is_dir():
            return dir_digest(p)
        try:
            stt = p.stat()
        except OSError:
            return "missing"
        if stt.st_size >= BIG_FILE:
            for memo in (self.state["memo"], self.side["digest"]):
                m = memo.get(str(p))
                if m and m[0] == stt.st_size and m[1] == stt.st_mtime_ns:
                    return m[2]
            d = rc().file_digest(p)
            self.state["memo"][str(p)] = self.side["digest"][str(p)] = [stt.st_size, stt.st_mtime_ns, d]
            self.side_dirty = True                                      # `plan` never saves state.json: the side memo keeps the hash
            return d
        return rc().file_digest(p)

    # ---- one stage's own status
    def eval_stage(self, st: Stage) -> Status:
        ctx = self.ctx
        S = Status(st.name)
        raw = st.inputs(ctx)
        for label, v in raw.items():
            if v is None:
                S.missing.append(label)
            elif isinstance(v, str):
                S.digests[label] = v
            else:
                p = Path(v)
                if p.exists():
                    S.digests[label] = self.digest(p)
                elif label in st.optional_inputs:
                    S.digests[label] = "absent"
                else:
                    S.missing.append(label)
        S.code, S.config = st.code(ctx), st.config(ctx)
        rec = ctx.rec(st.name)
        outs = st.outputs(ctx)
        if S.missing:
            S.own = "missing"
            S.reasons = [f"missing input: {', '.join(S.missing)}"]
            return S
        S.fp = hashlib.sha1(json.dumps({"stage": st.name, "v": STATE_VERSION, "inputs": S.digests, "code": S.code, "config": S.config},
                                       sort_keys=True).encode()).hexdigest()[:20]
        if rec is None:
            S.own = "stale"
            have = [k for k, p in outs.items() if k not in st.cleanable and Path(p).exists()]
            S.reasons = ["never run" + (f" (outputs exist but are not recorded: `produce adopt {ctx.pid}` records them as accepted; `produce run {ctx.pid}` rebuilds them)"
                                        if have else "")]
            return S
        if rec.get("status") == "running":
            if pid_alive(rec.get("pid"), rec.get("start_ticks")) and rec.get("pid") != os.getpid():
                S.own, S.reasons = "running", [f"running now (pid {rec['pid']})"]
            else:
                S.own = "stale"
                S.reasons = [f"interrupted: the run (pid {rec.get('pid')}) died while {st.name} was running (started {time.strftime('%H:%M:%S', time.localtime(rec.get('started', 0)))})"]
            return S
        if rec.get("fingerprint") != S.fp:
            S.own, S.reasons = "stale", self.why_changed(st, rec, S)
            return S
        if rec.get("status") == "failed":
            S.own = "failed"
            S.reasons = [f"previous run failed at {st.name}: {rec.get('detail') or 'see log'}"]
            return S
        if rec.get("status") != "ok":
            S.own, S.reasons = "stale", [f"state says {rec.get('status')}: {rec.get('detail') or ''}".strip()]
            return S
        gone = [k for k, p in outs.items() if k not in st.cleanable and not Path(p).exists()]
        if gone:
            S.own, S.reasons = "stale", [f"output missing: {', '.join(gone)}"]
            return S
        if st.watch_outputs:
            cur = {k: self.digest(Path(p)) for k, p in outs.items() if Path(p).exists()}
            was = {k: v for k, v in (rec.get("outputs") or {}).items() if v}
            hand = sorted(k for k, v in was.items() if cur.get(k) != v)
            if hand:
                S.own = "stale"
                S.reasons = [f"{', '.join(hand)} was edited by hand after {st.name} wrote it ({st.name} would overwrite it)"]
                S.notes.append("hand-edit conflict")
                return S
        if st.satisfied:
            ok, why = st.satisfied(ctx, rec)
            if not ok:
                S.own, S.reasons = "stale", [why]
                return S
        S.own, S.reasons = "ok", []
        return S

    def why_changed(self, st, rec, S) -> list:
        ctx, out = self.ctx, []
        was = rec.get("inputs") or {}
        for label in sorted(S.digests, key=lambda lb: lb == "segment keys"):
            if label == "segment keys" and out:
                continue                                                 # implied by the edit / words change already listed
            if was.get(label) != S.digests[label]:
                ex = st.explain.get(label)
                msg = None
                try:
                    msg = ex(ctx, rec) if ex else None
                except Exception as e:                                   # noqa: BLE001 - an explanation must never break planning
                    msg = f"{label} changed (the detailed explanation failed: {type(e).__name__}: {e})"
                out.append(msg or (f"{label} changed" if label in was else f"{label} is new"))
        for label in sorted(set(was) - set(S.digests)):
            out.append(f"{label} is gone")
        oldc = rec.get("code") or {}
        mods = sorted(m for m in S.code if m != "_digest" and oldc.get(m) != S.code[m])
        if mods or oldc.get("_digest") != S.code.get("_digest"):
            noun = "renderer code" if st.name == "render" else f"{st.name} code"
            out.append(f"{noun} changed" + (": " + ", ".join(Path(m).name for m in mods[:6]) + (f" (+{len(mods) - 6})" if len(mods) > 6 else "") if mods else ""))
            S.code_only = len(out) == 1
        oldcfg = rec.get("config") or {}
        for k in sorted(set(oldcfg) | set(S.config)):
            if oldcfg.get(k) != S.config.get(k):
                out.append(f"config {k}: {oldcfg.get(k)!r} -> {S.config.get(k)!r}")
                S.code_only = False
        return out or ["inputs changed"]

    # ---- all stages, with the upstream overlay
    def evaluate(self, with_cost=True, audio=False) -> dict:
        res = {}
        for st in self.stages:
            S = self.eval_stage(st)
            S.status = S.own
            S.own_reasons = list(S.reasons)
            res[st.name] = S
        # a stale stage may need back an output `clean` removed from an upstream stage that is otherwise fine
        for st in self.stages:
            S = res[st.name]
            if S.own in ("ok",):
                continue
            for up, labels in st.reads.items():
                U = res.get(up)
                upst = self.by_name.get(up)
                if U and U.own == "ok" and upst:
                    outs = upst.outputs(self.ctx)
                    gone = [lb for lb in labels if lb in outs and not Path(outs[lb]).exists()]
                    if gone:
                        U.own = U.status = "stale"
                        U.reasons = [f"{', '.join(gone)} was cleaned and {st.name} needs it back"]
        for st in self.stages:
            S = res[st.name]
            bad = [u for u in st.needs if res[u].status in ("blocked", "missing", "failed", "running")]
            stale_up = [u for u in st.needs if res[u].status == "stale"]
            if S.own in ("stale", "missing", "failed") and bad:
                S.status = "blocked"
                S.reasons = [f"waits for {', '.join(bad)} ({res[bad[0]].status})"] + [f"also: {r}" for r in S.reasons if not r.startswith("missing input")]
            elif S.own == "missing" and stale_up:
                S.status = "blocked"
                S.reasons = [f"waits for {', '.join(stale_up)} (stale; {', '.join(S.missing)} comes from there)"]
            elif S.own == "ok" and (stale_up or bad):
                S.notes.append(f"re-checked after {', '.join(stale_up + bad)} runs")
            elif S.own in ("stale", "failed") and stale_up:
                S.notes.append(f"after {', '.join(stale_up)}")
            if st.blockers and S.own != "ok":
                blk = st.blockers(self.ctx)
                if blk:
                    S.blocked_by = blk
                    S.status = "blocked"
                    S.reasons = blk + S.reasons
            if st.optional and S.status in ("stale", "missing"):
                S.notes.append("optional: runs only with --storyboard / --to " + st.name)
        self.ctx.res = res
        if with_cost:
            for st in self.stages:
                S = res[st.name]
                if S.status in ("stale", "failed", "blocked") and st.cost:
                    try:
                        S.cost = st.cost(self.ctx, S) or {}
                    except Exception as e:                               # noqa: BLE001
                        S.cost = {"error": f"{type(e).__name__}: {e}"[:160]}
                if S.status in ("stale", "failed", "blocked"):
                    S.eta, S.eta_src = self.estimate(st, S)
                if st.gate and S.own in ("stale", "failed"):
                    g = st.gate(self.ctx, Opts(audio=audio), S)
                    if g:
                        S.gated = g
                        S.status = "blocked"
                        S.reasons = S.reasons + [f"needs --audio: {g}"]
        # the gate blocks everything behind it too
        for st in self.stages:
            S = res[st.name]
            if S.status in ("stale", "failed") and any(res[u].gated for u in st.needs):
                S.status = "blocked"
                S.reasons = [f"waits for {[u for u in st.needs if res[u].gated][0]} (needs your OK to spend money)"] + S.reasons
        self.save_side()
        return res

    def estimate(self, st, S):
        hist = [h for h in (self.state["history"].get(st.name) or []) if h.get("seconds")]
        units = (S.cost or {}).get("units")
        with_units = [h for h in hist if h.get("units")]
        if units is not None and with_units:
            rate = statistics.median(h["units"] / h["seconds"] for h in with_units)
            return units / rate, f"history of {len(with_units)} run(s)"
        if units is None and hist:
            return statistics.median(h["seconds"] for h in hist), f"history of {len(hist)} run(s)"
        if st.eta:
            v = st.eta(self.ctx, S.cost or {})
            if v is not None:
                return v, EST
        return None, None

    # ---- selection
    def select(self, to=None, from_=None, storyboard=False) -> list:
        names = [s.name for s in self.stages]
        for n in (to, from_):
            if n and n not in self.by_name:
                raise SystemExit(f"unknown stage {n!r}; stages: {', '.join(names)}")
        keep = set(names)
        if to:
            anc, todo = set(), [to]
            while todo:
                n = todo.pop()
                if n not in anc:
                    anc.add(n)
                    todo += list(self.by_name[n].needs)
            keep &= anc
        if from_:
            keep &= set(names[names.index(from_):])
        return [n for n in names if n in keep and (not self.by_name[n].optional or storyboard or n in (to, from_))]

    # ---- text report
    def plan_text(self, res: dict, why=False) -> str:
        lines = [f"{self.ctx.pid}  (state: {'recorded ' + time.strftime('%Y-%m-%d %H:%M', time.localtime(self.state_path.stat().st_mtime)) if self.state_path.exists() else 'none yet'})"]
        shown = {"ok": "up to date", "stale": "stale", "blocked": "blocked", "missing": "missing input", "failed": "failed", "running": "running"}
        w = max(len(n) for n in res)
        for name, S in res.items():
            st = self.by_name[name]
            tag = shown[S.status] + (" [optional]" if st.optional and S.status != "ok" else "")
            money = " $ (spends Fish credit)" if st.costs_money and S.gated else ""
            lines.append(f"  {name:<{w}}  {tag}{money}")
            rs = S.reasons if why else S.reasons[:2]
            for r in rs:
                lines.append(f"  {'':<{w}}    - {r}")
            if not why and len(S.reasons) > 2:
                lines.append(f"  {'':<{w}}    - (+{len(S.reasons) - 2} more; --why)")
            for c in self.cost_lines(S, why):
                lines.append(f"  {'':<{w}}    . {c}")
            if S.status != "ok" and S.eta is not None:
                lines.append(f"  {'':<{w}}    . ETA {fmt_s(S.eta)} ({S.eta_src})")
            if why:
                for n in S.notes:
                    lines.append(f"  {'':<{w}}    (note) {n}")
                if S.fp:
                    lines.append(f"  {'':<{w}}    (fingerprint {S.fp})")
            elif S.notes and S.status != "ok":
                lines.append(f"  {'':<{w}}    ({S.notes[0]})")
        return "\n".join(lines)

    def cost_lines(self, S, why):
        c, out = S.cost or {}, []
        if S.name == "audio" and c:
            if c.get("error") or c.get("ok") is False:
                out.append(f"voice: cannot prove the Fish cache covers every beat ({c.get('error')}); treated as MAY COST MONEY")
            elif c.get("engine") == "piper":
                why = ("there is no Fish cast config for this franchise" if c.get("no_fish_cast")
                       else f"no Fish voice for {', '.join(c.get('no_fish_voice') or [])}")
                out.append(f"voice: FALLS BACK to local Piper for the whole script ({why}); no API cost, but not the Fish voices of an accepted take")
            elif not c.get("uncached"):
                out.append(f"voice: all {c.get('beats')} beats cached (0 API calls)")
            else:
                ids = _ids([u["beat"] for u in c["uncached"]], 12 if why else 6)
                out.append(f"voice: {len(c['uncached'])} of {c.get('beats')} beats need Fish synthesis ({c.get('chars')} characters, {c.get('calls')} API calls): {ids}")
        elif S.name == "words" and c:
            out.append(f"align: {c.get('beats_to_align')} of {c.get('beats')} beats" + (f" (everything after {c['from_beat']})" if c.get("from_beat") else ""))
        elif S.name == "render" and c:
            if c.get("missing_images"):
                out.append(f"{c['missing_images']} vault image(s) missing: run `python -m copycat.produce setup {self.ctx.pid}`")
            elif c.get("segments") is not None:
                sh = c.get("shots") or []
                out.append(f"render: {c['to_render']} of {c['segments']} segments, {c.get('units')} of {c.get('frames')} frames"
                           + (f"; shots {_ids(sh, 12 if why else 8)}" if sh else ""))
        elif c.get("error"):
            out.append(f"cost unknown: {c['error']}")
        return out

    def unadopted_release(self) -> bool:
        """A QA-passed release master with no pipeline state at all: a project accepted before the scheduler existed.  `run` would rebuild it."""
        return not self.state.get("stages") and qa_passed(self.ctx)

    def code_only_release(self, res) -> list:
        """Stale stages of a RELEASED project (QA-passed master, recorded state) when the only thing that changed is engine code:
        nothing in the project was edited, so a `run` would rebuild and replace an accepted master because of an unrelated code
        change.  [] when the project is not released, nothing is stale, or anything else changed too."""
        if not self.state.get("stages") or not qa_passed(self.ctx):
            return []
        todo = [n for n, S in res.items() if S.own != "ok" and not self.by_name[n].optional]
        return todo if todo and all(res[n].own == "stale" and res[n].code_only for n in todo) else []

    def code_only_note(self, res, names) -> str:
        p = self.ctx.pid
        why = "; ".join(f"{n}: {res[n].own_reasons[0] if res[n].own_reasons else res[n].reasons[0]}" for n in names[:4])
        return (f"{p} is released (its master passed QA) and nothing in the project changed, only engine code ({why}). `produce run` refuses to rebuild an "
                f"accepted master for that. `produce adopt {p}` keeps the accepted outputs under the current code; "
                f"`produce run {p} --rebuild-released` rebuilds on purpose (replaces releases/copycat/{p}/master.mp4)")

    def adopt_note(self) -> str:
        p = self.ctx.pid
        return (f"{p} has a release master that passed QA but no pipeline state: `produce run` refuses to rebuild it. `produce adopt {p}` records the current state "
                f"as accepted; `produce run {p} --rebuild-released` rebuilds it on purpose (overwrites releases/copycat/{p}/master.mp4)")

    def next_command(self, res) -> str | None:
        if self.unadopted_release():
            return f"python -m copycat.produce adopt {self.ctx.pid}"
        todo = [n for n, S in res.items() if S.status not in ("ok",) and not self.by_name[n].optional]
        if not todo:
            return None
        if self.code_only_release(res):
            return f"python -m copycat.produce adopt {self.ctx.pid}"
        flags = ""
        if any(S.gated for S in res.values()):
            flags = " --audio"
        return f"python -m copycat.produce run {self.ctx.pid}{flags}"

    # ---- recording
    def set_rec(self, name, **kw):
        rec = self.state["stages"].setdefault(name, {})
        rec.update(kw)
        self.save()
        return rec

    def recover_interrupted(self):
        for name, rec in self.state["stages"].items():
            if rec.get("status") == "running" and not (pid_alive(rec.get("pid"), rec.get("start_ticks")) and rec.get("pid") != os.getpid()):
                rec.update(status="stale", detail=f"interrupted (pid {rec.get('pid')} died while running)")
        self.save()

    # ---- run
    def run(self, to=None, from_=None, audio=False, dry_run=False, keep_going=False, force=False, preflight=True, storyboard=False,
            wait=0.0, workers=None, resume_cmd=None, overwrite_plan=False, rebuild_released=False) -> int:
        out, ctx = self.out, self.ctx
        names = self.select(to, from_, storyboard)
        opts = Opts(audio=audio, workers=workers, keep_going=keep_going)
        resume_cmd = resume_cmd or f"python -m copycat.produce run {shlex.quote(ctx.pid)}" + "".join(
            f" {f}" for f, on in (("--audio", audio), ("--keep-going", keep_going), ("--force", force), ("--no-preflight", not preflight),
                                  ("--storyboard", storyboard), ("--overwrite-plan", overwrite_plan), ("--rebuild-released", rebuild_released)) if on) + \
            (f" --to {to}" if to else "") + (f" --from {from_}" if from_ else "") + \
            (f" --workers {workers}" if workers not in (None, "auto", 0) else "") + (f" --wait {wait:g}" if wait else "")
        if dry_run:
            return self.dry_run(names, audio, force)
        lock = FileLock(ctx.pipe / "run.lock", project=ctx.pid, stage=None)
        try:
            lock.acquire()
        except LockHeld as e:
            out(f"[run] another run is active on {ctx.pid}: pid {e.info.get('pid')} (stage {e.info.get('stage')}); wait for it or `produce recover {ctx.pid}`")
            return 4
        try:
            if lock.took_over:
                out(f"[run] took over a stale lock (pid {lock.took_over.get('pid')} is gone)")
            self.state = self.load()
            ctx.state = self.state
            if self.aside:
                why, name = self.aside
                bak = self.state_path.with_name(name)
                k = 1
                while bak.exists():
                    bak = self.state_path.with_name(f"{name}.{k}")
                    k += 1
                os.replace(self.state_path, bak)
                out(f"[run] {self.state_path} was set aside as {bak.name} ({why}): this run starts from an empty state, so every stage counts as never run")
            if not rebuild_released and self.unadopted_release():
                out(f"[run] REFUSED: {self.adopt_note()}")
                return 7
            self.recover_interrupted()
            res = self.evaluate(with_cost=False)
            todo = [n for n in names if force or res[n].own != "ok"]
            conflict = [n for n in todo if "hand-edit conflict" in res[n].notes]
            if conflict and not overwrite_plan:
                out(f"[run] STOP: {'; '.join(f'{n}: {res[n].reasons[0]}' for n in conflict)}.")
                out("      Move the change into plan/plan_<sN>.py or cfg_base.json (gen.py regenerates shot_overrides.json from them), "
                    "or pass --overwrite-plan to let gen.py replace the hand edit")
                out(f"      resume: {resume_cmd} --overwrite-plan")
                return 6
            if not todo:
                out(f"[run] {ctx.pid}: everything up to date" + (f" ({', '.join(names)})" if len(names) < len(self.stages) else ""))
                return 0
            held = [] if (rebuild_released or force) else self.code_only_release(res)
            if held:
                out(f"[run] REFUSED: {self.code_only_note(res, held)}")
                return 7
            out(f"[run] {ctx.pid}: {len(todo)} stage(s) to run: {', '.join(todo)}")
            if preflight and not self.run_preflight(todo[0], resume_cmd):
                return 3
            failed, rc_final, n = set(), 0, len(names)
            for i, name in enumerate(names, 1):
                st = self.by_name[name]
                tag = f"[{i}/{n}] {name:<10}"
                if any(u in failed for u in st.needs):
                    out(f"{tag} skipped (needs {', '.join(u for u in st.needs if u in failed)}, which failed)")
                    failed.add(name)
                    continue
                S = self.evaluate(with_cost=False)[name]
                if S.own == "ok" and not (force and name in todo):
                    out(f"{tag} up to date")
                    continue
                if S.own == "running":
                    out(f"{tag} already running in another process ({S.reasons[0]})")
                    return 4
                blk = st.blockers(ctx) if st.blockers else []
                if blk:
                    out(f"{tag} BLOCKED: {blk[0]}")
                    failed.add(name)
                    rc_final = rc_final or 6
                    if keep_going:
                        continue
                    return 6
                if S.own == "missing":
                    out(f"{tag} cannot run: {S.reasons[0]}. Resume: {resume_cmd}")
                    failed.add(name)
                    rc_final = rc_final or 1
                    if keep_going:
                        continue
                    return 1
                if st.gate:
                    S.cost = st.cost(ctx, S) if st.cost else {}
                    msg = st.gate(ctx, opts, S)
                    if msg:
                        out(f"{tag} STOP: {msg}")
                        out(f"      resume (this spends money): {resume_cmd}{'' if audio else ' --audio'}")
                        failed.add(name)
                        rc_final = rc_final or 5
                        if keep_going:
                            continue
                        return 5
                rc = self.exec_stage(st, S, i, n, opts, lock, wait, resume_cmd)
                if rc != 0:
                    failed.add(name)
                    rc_final = rc_final or rc
                    if not keep_going:
                        return rc_final
            return rc_final
        except KeyboardInterrupt:
            out("\n[run] interrupted (Ctrl-C); run the same command to resume")
            return 130
        finally:
            lock.release()

    def run_preflight(self, first_stage, resume_cmd=None) -> bool:
        """Call the validator (copycat.preflight.run(pid, stage=...) -> {ok, counts, findings, skipped}); absent = skipped; errors block;
        a validator that crashes is NOT a pass (--no-preflight is the explicit way round)."""
        fn = self.preflight_fn
        if fn is None:
            try:
                from . import preflight
                fn = preflight.run
            except ImportError:
                self.out("[run] preflight: skipped (copycat.preflight not available)")
                return True
        bypass = f"{resume_cmd or 'python -m copycat.produce run ' + self.ctx.pid} --no-preflight" if "--no-preflight" not in (resume_cmd or "") else resume_cmd
        try:
            r = fn(self.ctx.pid, stage=PREFLIGHT_STAGE.get(first_stage, first_stage)) or {}
        except Exception as e:                                           # noqa: BLE001
            self.out(f"[run] preflight CRASHED ({type(e).__name__}: {e}): the validator did not finish, which is not a pass. "
                     f"Fix the script / validator (`python -m copycat.preflight {self.ctx.pid}`), or run without it on purpose: {bypass}")
            return False
        counts = r.get("counts") or {}
        sk = r.get("skipped")
        self.out(f"[run] preflight ({PREFLIGHT_STAGE.get(first_stage, first_stage)}): {'ok' if r.get('ok') else 'ERRORS'} "
                 f"{json.dumps(counts, sort_keys=True) if counts else ''}{f' ({len(sk)} skipped)' if isinstance(sk, (list, dict)) and sk else ''}".rstrip())
        fs = [f for f in (r.get("findings") or [])]
        live = [f for f in fs if not (isinstance(f, dict) and f.get("waived"))]
        rank = {"error": 0, "warning": 1, "info": 2}
        live.sort(key=lambda f: rank.get((f.get("severity") or f.get("level")) if isinstance(f, dict) else None, 3))
        for f in live[:15]:
            if isinstance(f, dict):
                w = f.get("where") or {}
                loc = w.get("beat") or w.get("shot") or w.get("chapter") or ""
                code = f.get("code") or ""
                self.out(f"        [{f.get('severity') or f.get('level') or '?'}] {code}{(' ' + str(loc)) if loc else ''}: {f.get('message') or f.get('msg') or f}")
                if f.get("fix"):
                    self.out(f"            fix: {f['fix']}")
            else:
                self.out(f"        {f}")
        if len(live) > 15:
            self.out(f"        ... and {len(live) - 15} more: python -m copycat.preflight {self.ctx.pid}")
        if len(live) < len(fs):
            self.out(f"        ({len(fs) - len(live)} waived finding(s) not shown)")
        if not r.get("ok"):
            self.out(f"[run] preflight found errors: fix them, or pass --no-preflight to run anyway: {bypass}")
            return False
        return True

    def dry_run(self, names, audio, force) -> int:
        out = self.out
        res = self.evaluate(with_cost=True, audio=audio)
        todo = [n for n in names if force or res[n].own != "ok"]
        out(f"[dry-run] {self.ctx.pid}: {len(todo)} of {len(names)} stage(s) would run")
        if self.unadopted_release():
            out(f"[dry-run] `run` would REFUSE: {self.adopt_note()}")
        elif not force and self.code_only_release(res):
            out(f"[dry-run] `run` would REFUSE: {self.code_only_note(res, self.code_only_release(res))}")
        rc = 0
        for n in names:
            S = res[n]
            if n not in todo:
                out(f"  {n:<10} up to date (skip)")
                continue
            head = "would STOP at" if S.gated else "would run "
            ups = [u for u in self.by_name[n].needs if u in todo]
            why = (f"after {', '.join(ups)} (its inputs are produced there: {', '.join(S.missing)})" if S.own == "missing" and ups
                   else (S.own_reasons[0] if S.own_reasons else "forced"))
            out(f"  {n:<10} {head} - {why}")
            for c in self.cost_lines(S, False):
                out(f"  {'':<10}   . {c}")
            if S.eta is not None:
                out(f"  {'':<10}   . ETA {fmt_s(S.eta)} ({S.eta_src})")
            if S.gated:
                out(f"  {'':<10}   ! {S.gated}")
                rc = 5
        return rc

    def _heavy_slot(self, st, lock, wait):
        """Take the container-wide CPU-heavy slot; returns (FileLock|None, message|None).  Busy = another project renders, or another pipeline run is heavy."""
        deadline = self.now() + wait
        hl = FileLock(self.ctx.root / "build/copycat/.pipeline-heavy.lock", project=self.ctx.pid, stage=st.name)
        while True:
            busy = self.busy()
            held = None
            if not busy:
                try:
                    hl.acquire()
                    return hl, None
                except LockHeld as e:
                    held = e.info
            if self.now() >= deadline:
                what = ", ".join(f"{p} ({n} process{'es' if n > 1 else ''})" for p, n in busy.items()) if busy else \
                    f"the pipeline run of {held.get('project')} (pid {held.get('pid')}, stage {held.get('stage')})"
                return None, f"another CPU-heavy job is running: {what}. One heavy stage at a time per container: re-run when it finishes, or pass --wait SECONDS"
            time.sleep(min(10, max(0.05, deadline - self.now())))

    def exec_stage(self, st, S, i, n, opts, lock, wait, resume_cmd) -> int:
        ctx, out = self.ctx, self.out
        tag = f"[{i}/{n}] {st.name:<10}"
        hl = None
        if st.heavy:
            hl, msg = self._heavy_slot(st, lock, wait)
            if msg:
                out(f"{tag} BUSY: {msg}")
                return 4
        try:
            argv = st.cmd(ctx, opts)
            logs = ctx.pipe / "logs"
            logs.mkdir(parents=True, exist_ok=True)
            log = logs / f"{st.name}.log"
            if log.exists():
                os.replace(log, logs / f"{st.name}.prev.log")
            t0 = self.now()
            lock.update(stage=st.name)
            self.set_rec(st.name, status="running", fingerprint=S.fp, started=t0, pid=os.getpid(), start_ticks=proc_ticks(os.getpid()),
                         cmd=" ".join(shlex.quote(a) for a in argv), detail="")
            why = S.reasons[0] if S.reasons else "forced"
            out(f"{tag} running - {why}")
            if S.cost:
                for c in self.cost_lines(S, False):
                    out(f"{'':<14}{c}")
            try:
                rc = self.runner(argv, log, ctx.root, out)
            except BaseException:
                self.set_rec(st.name, status="stale", detail="interrupted (Ctrl-C or kill)", seconds=round(self.now() - t0, 2))
                raise
            secs = self.now() - t0
            outs = st.outputs(ctx)
            ctx.memo.clear()
            problem = None
            cp = st.commit(ctx, rc == 0) if st.commit else None
            if rc != 0:
                problem = f"exit {rc}"
            elif cp:
                problem = cp
            else:
                gone = [k for k, p in outs.items() if k not in st.cleanable and not Path(p).exists()]
                if gone:
                    problem = f"finished but wrote no {', '.join(gone)}"
                elif st.satisfied:
                    ok_, why_ = st.satisfied(ctx, {})
                    if not ok_:
                        problem = f"finished but its result does not hold: {why_}"
            if problem:
                tail = self.log_tail(log, 20)
                last = next((ln for ln in reversed(tail) if ln.strip()), "")
                self.set_rec(st.name, status="failed", fingerprint=S.fp, seconds=round(secs, 2), finished=self.now(),
                             detail=problem + (": " + last.strip()[:160] if last and rc != 0 else ""), inputs=S.digests, code=S.code, config=S.config)
                out(f"{tag} FAILED after {fmt_s(secs)}: {problem}")
                out(f"  command: {' '.join(shlex.quote(a) for a in argv)}")
                out(f"  log:     {log}  (last {len(tail)} lines)")
                for ln in tail:
                    out("    | " + ln.rstrip())
                out(f"  resume:  {resume_cmd}")
                return 1
            outputs = {k: (None if k in st.cleanable else self.digest(Path(p))) for k, p in outs.items() if Path(p).exists()}
            rec = self.set_rec(st.name, status="ok", fingerprint=S.fp, seconds=round(secs, 2), finished=self.now(), pid=os.getpid(), inputs=S.digests,
                               code=S.code, config=S.config, outputs=outputs, detail="")
            if st.on_ok:
                st.on_ok(ctx, self.state, rec)
            h = self.state["history"].setdefault(st.name, [])
            h.append({"at": self.now(), "seconds": round(secs, 2), "units": rec.get("units"), "unit": rec.get("unit")})
            del h[:-8]
            self.save()
            out(f"{tag} ok in {fmt_s(secs)}")
            return 0
        finally:
            if hl:
                hl.release()

    @staticmethod
    def log_tail(log: Path, n=20) -> list:
        try:
            return Path(log).read_text(errors="replace").splitlines()[-n:]
        except OSError:
            return []

    # ---- adoption
    def adopt(self) -> list:
        """Record the current fingerprints of stages whose required outputs exist as `ok` (a project finished before the pipeline existed)."""
        done = []
        for st in self.stages:
            S = self.eval_stage(st)
            if S.own == "missing" or not S.fp:
                continue
            outs = st.outputs(self.ctx)
            if st.optional and not (outs and all(Path(p).exists() for p in outs.values())):
                continue                                # an optional stage is adopted only when all it makes is there
            if any(k not in st.cleanable and not Path(p).exists() for k, p in outs.items()):
                continue
            if st.satisfied and not st.satisfied(self.ctx, {})[0]:
                continue
            if not outs and not st.satisfied:
                continue
            if S.own == "ok":
                continue
            rec = self.set_rec(st.name, status="ok", fingerprint=S.fp, seconds=None, finished=self.now(), inputs=S.digests, code=S.code,
                               config=S.config, detail="adopted: outputs were present, not produced by this pipeline",
                               outputs={k: (None if k in st.cleanable else self.digest(Path(p))) for k, p in outs.items() if Path(p).exists()})
            if st.on_ok:
                st.on_ok(self.ctx, self.state, rec)
            done.append(st.name)
        self.save()
        return done


# ------------------------------------------------------------------------------------------------ the segment stage graph
def _read(path):
    return read_json(path, None)


def _edit(ctx):
    return _read(ctx.proj / "edit.json") or {}


def _franchise_paths(ctx):
    """(fish cast config, vault.json) of the project's franchise; None when the franchise registry cannot say."""
    try:
        from . import franchise as F
        fr = F.for_project(ctx.pid) if ctx.root == ROOT else F.load((_read(ctx.script) or {}).get("franchise", F.DEFAULT))
        return ctx.root / fr["cast_config"], ctx.root / fr["vault_dir"] / "vault.json"
    except Exception as e:                                               # noqa: BLE001
        warn_once(f"{ctx.pid}: cannot read the franchise registry ({type(e).__name__}: {e}); the cast config and vault.json are NOT part of the audio / map / qa "
                  f"fingerprints, so a change to them will not show as stale")
        return None, None


def _mod_code(*entries):
    cache = {}

    def f(ctx):
        k = tuple(entries)
        if k not in cache:
            cache[k] = module_closure(entries, ctx.root / "copycat", ctx.root)
        return code_map(cache[k], ctx.root)
    return f


def _timebase_switch(ctx) -> str:
    """The project's `_config.timebase` as audio_drama / the mapper read it (shot_overrides.json, curation.json, mapper_config.json): the audio engine
    snaps its timeline to frames when it says "shot".  Only this switch is fingerprinted (not the rest of shot_overrides.json, which `plan` regenerates)."""
    vals = []
    for n in ("shot_overrides.json", "curation.json", "mapper_config.json"):
        d = _read(ctx.proj / n)
        d = d if isinstance(d, dict) else {}
        cfg = d.get("_config") if isinstance(d.get("_config"), dict) else {}
        vals.append(f"{n}={cfg.get('timebase', d.get('timebase'))}")
    return "; ".join(vals)


def _audio_inputs(ctx):
    cast, _v = _franchise_paths(ctx)
    d = {"script.json": ctx.script}
    if cast:
        d["cast config"] = cast
    d["voicecast.json"] = ctx.proj / "voicecast.json"
    d["timebase switch"] = _timebase_switch(ctx)
    return d


def _probe(ctx):
    key = ("probe", rc().file_digest(ctx.script) if ctx.script.exists() else "none")
    if key not in ctx.memo:
        ctx.memo[key] = (getattr(ctx, "probe", None) or (lambda pid: probe_audio_cache(pid, ctx.root)))(ctx.pid)
    return ctx.memo[key]


def _audio_cost(ctx, S):
    p = _probe(ctx)
    return dict(p, units=None)


def _audio_gate(ctx, opts, S):
    """The money gate: the audio stage runs without --audio only when the cache provably covers every beat."""
    if opts.audio:
        return None
    p = _probe(ctx)
    if p.get("ok") and not p.get("uncached"):
        return None
    if not p.get("ok"):
        return f"cannot prove the Fish cache covers every beat ({p.get('error')}); the audio stage may cost money. Re-run with --audio if that is intended"
    return (f"{len(p['uncached'])} beat(s) ({p['chars']} characters, {p['calls']} Fish calls) need voicing: {_ids([u['beat'] for u in p['uncached']], 10)}. "
            f"Re-run with --audio to pay for them")


def _explain_script(ctx, rec):
    script = _read(ctx.script)
    if not script:
        return None
    d = describe_script_diff(diff_script((ctx.state or {}).get("snapshots", {}).get("script"), script))
    return f"script.json changed: {d}" if d else None


def _explain_overrides(ctx, rec):
    ov = _read(ctx.proj / "shot_overrides.json")
    d = diff_overrides((ctx.state or {}).get("snapshots", {}).get("overrides"), ov or {}, _edit(ctx))
    return f"shot_overrides.json changed: {d}" if d else None


def _snap_script(ctx, state, rec):
    script = _read(ctx.script)
    if script:
        state["snapshots"]["script"] = script_snapshot(script)


def _snap_overrides(ctx, state, rec):
    ov = _read(ctx.proj / "shot_overrides.json")
    if ov is not None:
        state["snapshots"]["overrides"] = override_hashes(ov)


def _words_cost(ctx, S):
    tp = ctx.audio / "timing.json"
    timing = _read(tp)
    script = _read(ctx.script)
    state = ctx.state or {}
    snap = state.get("snapshots", {}).get("script")
    audio_stale = getattr(ctx, "res", {}).get("audio") is not None and ctx.res["audio"].status != "ok"
    if timing and not (audio_stale and script and snap):
        old = {b["id"]: b for b in (_read(ctx.audio / "words.json") or {}).get("beats", [])}
        try:
            from . import words
            keyf = words.beat_key
        except (ImportError, AttributeError) as e:
            warn_once(f"words.beat_key is unavailable ({e}); every beat is counted as needing alignment in the cost estimate")
            keyf = lambda b: None                                        # noqa: E731
        todo = [b for b in timing["beats"] if old.get(b["id"], {}).get("key") != keyf(b)]
        first = todo[0]["id"] if todo else None
        return dict(beats=len(timing["beats"]), beats_to_align=len(todo), from_beat=first, units=len(todo))
    if script and snap:                                                   # audio has not run yet: the first touched beat moves everything after it
        d = diff_script(snap, script)
        n = d["n"]
        k = d["first"]
        if k is not None:
            return dict(beats=n, beats_to_align=n - k, from_beat=script_snapshot(script)["order"][k], units=n - k)
    return {}


def _words_eta(ctx, c):
    n, k = c.get("beats"), c.get("beats_to_align")
    return FALLBACK_WORDS_S * (k / n) if n and k is not None else FALLBACK_WORDS_S


def _render_work(ctx, S=None):
    """What the farm would have to redo, with produce.status's logic (vault images present, content-addressed segment store)."""
    from . import produce as P
    if not (ctx.proj / "edit.json").exists():
        return {}
    miss = P.missing_images(ctx.pid)
    if miss:
        return dict(missing_images=len(miss))
    key = ("render_work", rc().file_digest(ctx.proj / "edit.json"), _words_digest(ctx))
    if key not in ctx.memo:
        fj, store, edit = P.plan_jobs(ctx.pid, crf=PROD_CRF)
        todo = [j for j in fj if not store.valid(j["key"], j["frames"])]
        ctx.memo[key] = dict(segments=len(fj), to_render=len(todo), frames=sum(j["frames"] for j in fj), units=sum(j["frames"] for j in todo),
                             shots=sorted({j["shot"]["id"] for j in todo}), keys=hashlib.sha1(",".join(j["key"] for j in fj).encode()).hexdigest()[:16],
                             fps=edit.get("fps", 30), duration=edit.get("duration"))
    return ctx.memo[key]


def _words_digest(ctx):
    p = ctx.audio / "words.json"
    return rc().file_digest(p) if p.exists() else "none"


LAST_RENDER_REPORT = "picture_render_report_last.json"


def last_render_report(video_dir) -> dict:
    """The report of the last render that drew frames.  The mux pass re-runs the driver with every segment reused and
    rewrites ``picture_render_report.json`` (0 frames rendered), so throughput, workers and memory of the real render are
    kept in ``picture_render_report_last.json`` by the render stage (``_render_on_ok``)."""
    video_dir = Path(video_dir)
    return _read(video_dir / LAST_RENDER_REPORT) or _read(video_dir / "picture_render_report.json") or {}


def _render_eta(ctx, c):
    rep = last_render_report(ctx.video)
    fps = rep.get("render_fps") or FALLBACK_RENDER_FPS
    return (c.get("units") or 0) / fps if c.get("units") is not None else None


def _render_inputs(ctx):
    w = _render_work(ctx)
    d = {"edit.json": ctx.proj / "edit.json", "words.json": ctx.audio / "words.json"}
    if w.get("keys"):
        d["segment keys"] = w["keys"]
    elif w.get("missing_images"):
        d["vault images"] = None                                        # cannot key without the vault images: `setup` first
    return d


def _render_code(ctx):
    RC = rc()
    m = code_map(list(RC.code_closure()), ROOT) if ctx.root == ROOT else {}
    m["_digest"] = RC.code_digest() if ctx.root == ROOT else ""
    return m


def _manifest(ctx):
    return _read(ctx.video / "picture_manifest.json")


def _seg_problems(ctx, manifest, deep=False, count_packets=None) -> list:
    """Problems of the segments `manifest` lists: sidecar / video missing, size, frame count (and packet count when deep)."""
    seg = ctx.video / "seg"
    bad = []
    for s in manifest.get("segments", []):
        k, frames = s["key"], s["i1"] - s["i0"]
        side = read_json(seg / f"{k}.json")
        mp4 = seg / f"{k}.mp4"
        if side is None:
            bad.append(f"{s['label']} ({k}): sidecar missing")
        elif not mp4.exists():
            bad.append(f"{s['label']} ({k}): video missing")
        elif mp4.stat().st_size != side.get("bytes"):
            bad.append(f"{s['label']} ({k}): size {mp4.stat().st_size} != recorded {side.get('bytes')} (truncated?)")
        elif side.get("frames") != frames:
            bad.append(f"{s['label']} ({k}): sidecar says {side.get('frames')} frames, manifest wants {frames}")
        elif deep:
            if count_packets is None:
                from .render_farm import count_packets
            n = count_packets(mp4)
            if n != frames:
                bad.append(f"{s['label']} ({k}): decodes to {n} packets, expected {frames}")
    return bad


def _render_satisfied(ctx, rec):
    w = _render_work(ctx)
    if w.get("missing_images"):
        return False, f"{w['missing_images']} vault image(s) missing (run `produce setup {ctx.pid}`)"
    seg_dir = ctx.video / "seg"
    have_any = seg_dir.is_dir() and any(seg_dir.glob("*.json"))
    if w.get("to_render") == 0 and (ctx.video / "picture.mp4").exists():
        return True, ""
    if not have_any and not (ctx.video / "picture.mp4").exists() and (ctx.rel / "master.mp4").exists():
        return True, ""                                                   # video cache cleaned after acceptance: the master is the record
    if w.get("to_render") == 0:
        return False, "picture.mp4 missing (re-concat of cached segments)"
    return False, f"{w.get('to_render')} of {w.get('segments')} segments to render ({w.get('units')} frames)"


def _render_on_ok(ctx, state, rec):
    src = ctx.video / "picture_render_report.json"
    rep = _read(src) or {}
    if rep.get("rendered_frames"):
        rec["units"], rec["unit"] = rep["rendered_frames"], "frames"
        tmp = ctx.video / (LAST_RENDER_REPORT + ".tmp")
        tmp.write_bytes(src.read_bytes())
        os.replace(tmp, ctx.video / LAST_RENDER_REPORT)


def _setup_satisfied(ctx, rec):
    if ctx.root != ROOT:
        return True, ""
    from . import produce as P
    miss = P.missing_images(ctx.pid)
    return (not miss), f"{len(miss)} vault image(s) missing: {', '.join(miss[:5])}"


def _audio_master_digest(ctx):
    rec = ctx.rec("audio")
    return (rec or {}).get("fingerprint")


def _mux_inputs(ctx):
    return {"render": (ctx.rec("render") or {}).get("fingerprint"), "audio": _audio_master_digest(ctx)}


def _plan_reads(ctx) -> set:
    """Which of script.json / timing.json / words.json the project's plan generators mention (plan/**/*.py): those are inputs of the plan stage."""
    d = ctx.proj / "plan"
    text = ""
    if d.is_dir():
        for f in sorted(d.rglob("*.py")):
            with contextlib.suppress(OSError):
                text += f.read_text(encoding="utf-8", errors="replace")
    return {n for n in ("script.json", "timing.json", "words.json") if n in text}


def _qa_inputs(ctx):
    _cast, vault = _franchise_paths(ctx)
    d = {"master.mp4": ctx.rel / "master.mp4", "edit.json": ctx.proj / "edit.json", "timing.json": ctx.audio / "timing.json", "script.json": ctx.script,
         "shot_overrides.json": ctx.proj / "shot_overrides.json", "whitelist.json": ctx.proj / "whitelist.json",
         "voice_report.json": ctx.audio / "voice_report.json", "episode1_timeline_audio.json": ctx.proj / "episode1_timeline_audio.json"}
    if vault:
        d["vault.json"] = vault
    return d


def _qa_eta(ctx, c):
    edit = _edit(ctx)
    return FALLBACK_QA_PER_VIDEO_S * edit["duration"] if edit.get("duration") else None


def qa_passed(ctx) -> bool:
    return bool((read_json(ctx.rel / "qa_report.json") or {}).get("pass")) and (ctx.rel / "master.mp4").exists()


def _workers_arg(ctx, opts):
    from . import render_farm as RF
    others = len([p for p in other_renders(ctx.root) if p != ctx.pid])
    w = opts.workers if opts.workers not in (None, "auto", 0) else RF.auto_workers(10 ** 6, others=others)
    return str(int(w))


def project_stages(ctx: Ctx) -> list:
    """The stage graph of one segment.  `plan` is present only for projects with plan/gen.py (older ones keep a hand-written shot_overrides.json)."""
    has_plan = (ctx.proj / "plan" / "gen.py").exists()
    stages = [
        Stage("audio", "voice, music and mix (audio_drama)", inputs=_audio_inputs, optional_inputs=("voicecast.json", "cast config"),
              code=_mod_code("audio_drama.py"), config=lambda c: {"engine": "fish"},
              outputs=lambda c: {"timing.json": c.audio / "timing.json", "loudness.json": c.audio / "loudness.json", "master.wav": c.audio / "master.wav",
                                 "episode1_beats.json": c.proj / "episode1_beats.json"},
              cleanable=("master.wav",), cmd=lambda c, o: [PY, "-m", "copycat.audio_drama", c.pid, "--engine", "fish"] + ([] if o.audio else ["--fish-offline"]), costs_money=True, heavy=True,
              explain={"script.json": _explain_script}, cost=_audio_cost, gate=_audio_gate, on_ok=_snap_script),
        Stage("words", "word alignment for kinetic captions", needs=("audio",),
              inputs=lambda c: {"timing.json": c.audio / "timing.json", "episode1_beats.json": c.proj / "episode1_beats.json"},
              code=_mod_code("words.py"), outputs=lambda c: {"words.json": c.audio / "words.json"},
              cmd=lambda c, o: [PY, "-m", "copycat.words", c.pid], heavy=True, cost=_words_cost, eta=_words_eta),
    ]
    if has_plan:
        reads = _plan_reads(ctx)

        def plan_inputs(c):
            d = {"plan/": c.proj / "plan", "whitelist.json": c.proj / "whitelist.json"}
            if "script.json" in reads:
                d["script.json"] = c.script
            if "timing.json" in reads:
                d["timing.json"] = c.audio / "timing.json"
            if "words.json" in reads:
                d["words.json"] = c.audio / "words.json"
            return d
        stages.append(Stage("plan", "picture plan -> shot_overrides.json (plan/gen.py)", needs=(("audio",) if reads & {"timing.json", "words.json"} else ()) + (("words",) if "words.json" in reads else ()),
                            inputs=plan_inputs, optional_inputs=("whitelist.json",),
                            outputs=lambda c: {"shot_overrides.json": c.proj / "shot_overrides.json"}, watch_outputs=True,
                            cmd=lambda c, o: [PY, str(c.proj / "plan" / "gen.py")]))
    map_needs = ("audio", "plan") if has_plan else ("audio",)

    def map_inputs(c):
        _cast, vault = _franchise_paths(c)
        d = {"script.json": c.script, "timing.json": c.audio / "timing.json", "shot_overrides.json": c.proj / "shot_overrides.json",
             "whitelist.json": c.proj / "whitelist.json", "curation.json": c.proj / "curation.json",
             "mapper_config.json": c.proj / "mapper_config.json", "scenes.json": c.proj / "scenes.json"}
        if vault:
            d["vault.json"] = vault
        for other in ((_read(c.proj / "shot_overrides.json") or {}).get("_config", {}).get("avoid_assets_from") or []):
            d[f"edit.json of {other}"] = c.root / "copycat/projects" / other / "edit.json"
        if (c.proj / "repairs.json").exists():                # copycat.ship's QA repairs (absent: fingerprint unchanged)
            d["repairs.json"] = c.proj / "repairs.json"
        return d

    stages += [
        Stage("map", "mapper: beats -> edit.json", needs=map_needs, inputs=map_inputs,
              optional_inputs=("whitelist.json", "curation.json", "mapper_config.json", "scenes.json", "shot_overrides.json"),
              code=_mod_code("mapper.py"), outputs=lambda c: {"edit.json": c.proj / "edit.json", "mapper_report.json": c.build / "mapper_report.json"},
              cmd=lambda c, o: [PY, "-m", "copycat.mapper", c.pid], explain={"script.json": _explain_script, "shot_overrides.json": _explain_overrides},
              on_ok=_snap_overrides),
        Stage("setup", "restore the vault images the edit uses", needs=("map",), inputs=lambda c: {"edit.json": c.proj / "edit.json"},
              outputs=lambda c: {}, cmd=lambda c, o: [PY, "-m", "copycat.produce", "setup", c.pid], satisfied=_setup_satisfied),
        Stage("storyboard", "review sheets (optional)", needs=("map",), optional=True, inputs=lambda c: {"edit.json": c.proj / "edit.json"},
              code=_mod_code("storyboard.py"), outputs=lambda c: {"storyboard": c.build / "storyboard"},
              cmd=lambda c, o: [PY, "-m", "copycat.storyboard", c.pid]),
        Stage("render", "picture: content-addressed incremental render + captions.srt", needs=("map", "words", "setup"), inputs=_render_inputs,
              optional_inputs=("words.json",), code=_render_code, config=lambda c: {"crf": PROD_CRF, "env": {k: os.environ.get(k) for k in rc().ENV_KNOBS}},
              outputs=lambda c: {"picture.mp4": c.video / "picture.mp4", "manifest": c.video / "picture_manifest.json", "captions.srt": c.rel / "captions.srt"},
              cleanable=("picture.mp4", "manifest"), heavy=True,
              cmd=lambda c, o: [PY, "-m", "copycat.compositor", c.pid, "--crf", str(o.crf), "--workers", _workers_arg(c, o)],
              satisfied=_render_satisfied, cost=_render_work, eta=_render_eta, on_ok=_render_on_ok),
        Stage("mux", "mux picture + audio master -> releases/<p>/master.mp4", needs=("render", "audio"), inputs=_mux_inputs,
              code=_mod_code("compositor.py"), outputs=lambda c: {"master.mp4": c.rel / "master.mp4"},
              reads={"audio": ("master.wav",), "render": ("picture.mp4",)},
              cmd=lambda c, o: [PY, "-m", "copycat.compositor", c.pid, "--crf", str(o.crf), "--mux", "--workers", _workers_arg(c, o)],
              eta=lambda c, cost: FALLBACK_MUX_S),
        Stage("qa", "qa_verify gates on the real master", needs=("mux",), inputs=_qa_inputs, code=_mod_code("qa_verify.py"),
              optional_inputs=("shot_overrides.json", "whitelist.json", "voice_report.json", "episode1_timeline_audio.json"),
              outputs=lambda c: {"qa_report.json": c.rel / "qa_report.json"}, cmd=lambda c, o: [PY, "-m", "copycat.qa_verify", c.pid],
              heavy=True, eta=_qa_eta, satisfied=lambda c, r: (qa_passed(c), "qa_report.json does not say pass")),
    ]
    return stages


def _video_seconds(ctx):
    return _edit(ctx).get("duration")


def load_pipeline(pid, root=ROOT, **kw) -> Pipeline:
    ctx = Ctx(pid, root)
    return Pipeline(ctx, project_stages(ctx), **kw)


# ------------------------------------------------------------------------------------------------ film graph
def film_segments(prefix, root=ROOT) -> list:
    """`<prefix>-s1..sN` project ids that exist, in numeric order."""
    base = Path(root) / "copycat/projects"
    found = []
    for p in base.glob(f"{prefix}-s*"):
        m = re.fullmatch(re.escape(prefix) + r"-s(\d+)", p.name)
        if m and p.is_dir():
            found.append((int(m.group(1)), p.name))
    return [n for _k, n in sorted(found)]


def film_out_dir(prefix, root=ROOT) -> Path:
    name = re.sub(r"-p(\d+)$", r"-part\1", prefix)
    return Path(root) / "releases/copycat" / (name if name != prefix else prefix + "-full")


ENCODE_ARGS = ["-c:v", "libx264", "-preset", "slow", "-tune", "animation", "-b:v", "640k", "-maxrate", "5000k", "-bufsize", "10000k",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "112k", "-movflags", "+faststart"]
MAX_ENCODE_BYTES = 400 << 20


def film_stages(ctx: Ctx, segs: list, out_dir: Path, intro="The Promise") -> list:
    seg_ctx = [Ctx(s, ctx.root) for s in segs]

    def join_inputs(c):
        d = {}
        for s in seg_ctx:
            d[f"{s.pid}/master.mp4"] = s.rel / "master.mp4"
            d[f"{s.pid}/captions.srt"] = s.rel / "captions.srt"
            d[f"{s.pid}/edit.json"] = s.proj / "edit.json"
        return d

    def join_blockers(c):
        return [f"{s.pid} is not accepted (no master.mp4 + passing qa_report.json): `produce run {s.pid}`" for s in seg_ctx if not qa_passed(s)]

    def encode_check(c, rec):
        f = out_dir / "full_movie_1080p.mp4"
        if f.exists() and f.stat().st_size >= MAX_ENCODE_BYTES:
            return False, f"full_movie_1080p.mp4 is {fmt_b(f.stat().st_size)}, over the {fmt_b(MAX_ENCODE_BYTES)} delivery limit"
        return True, ""

    enc_final, enc_tmp = out_dir / "full_movie_1080p.mp4", out_dir / "full_movie_1080p.tmp.mp4"

    def encode_commit(c, ran_ok):
        """The encode writes to a temp name; the delivered film is replaced only by a finished encode under the size limit."""
        if not enc_tmp.exists():
            return None
        size = enc_tmp.stat().st_size
        if not ran_ok or size >= MAX_ENCODE_BYTES:
            enc_tmp.unlink()
            return (None if not ran_ok else f"finished but its result does not hold: the encode is {fmt_b(size)}, over the {fmt_b(MAX_ENCODE_BYTES)} delivery limit "
                                            f"(the existing full_movie_1080p.mp4 was not touched)")
        os.replace(enc_tmp, enc_final)
        return None

    return [
        Stage("join", "copycat.join: stream-copy the masters, merged srt, chapters, verification", inputs=join_inputs,
              code=_mod_code("join.py"), config=lambda c: {"intro": intro, "segments": segs},
              outputs=lambda c: {n: out_dir / n for n in ("master.mp4", "captions.srt", "chapters.txt", "join_report.json")},
              cmd=lambda c, o: [PY, "-m", "copycat.join", str(out_dir), *segs, "--intro-title", intro], blockers=join_blockers),
        Stage("encode", "delivery encode (ffmpeg, under 400 MiB)", needs=("join",), inputs=lambda c: {"join": (c.rec("join") or {}).get("fingerprint")},
              config=lambda c: {"args": ENCODE_ARGS}, outputs=lambda c: {"full_movie_1080p.mp4": out_dir / "full_movie_1080p.mp4"}, heavy=True,
              cmd=lambda c, o: ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stats", "-i", str(out_dir / "master.mp4"), "-map", "0:v", "-map", "0:a",
                                *ENCODE_ARGS, str(enc_tmp)],
              satisfied=encode_check, commit=encode_commit),
    ]


# ------------------------------------------------------------------------------------------------ verify / clean / disk / recover
def manifest_keep(ctx: Ctx):
    """(set of segment keys the manifests of this project use, None) or (None, why): None keys = the manifests cannot say which segments are in use
    (the current one is missing or any is unreadable), so nothing may be called an orphan or deleted."""
    keep = set()
    cur = ctx.video / "picture_manifest.json"
    if not cur.exists():
        return None, f"no current manifest ({cur.name} absent: the render was interrupted before it wrote one, or the video cache was cleaned)"
    for m in sorted(ctx.video.glob("*_manifest*.json")):
        d = read_json(m, None)
        try:
            keep |= {s["key"] for s in d["segments"]}
        except (TypeError, KeyError):
            return None, f"{m.name} is unreadable or malformed"
    return keep, None


def verify(pid, deep=False, root=ROOT, out=print, count_packets=None) -> int:
    ctx = Ctx(pid, root)
    seg = ctx.video / "seg"
    keep, nokeep = manifest_keep(ctx)
    cur = _manifest(ctx)
    rc_ = 0
    if cur is None:
        out(f"[verify] {pid}: no current manifest ({ctx.video / 'picture_manifest.json'} absent): nothing rendered here, or the video cache was cleaned")
    else:
        bad = _seg_problems(ctx, cur, deep, count_packets)
        n = len(cur.get("segments", []))
        out(f"[verify] {pid}: {n - len(bad)}/{n} segments of the current manifest are valid" + (" (deep: packet counts decoded)" if deep else ""))
        for b in bad[:25]:
            out(f"  INVALID {b}")
        if len(bad) > 25:
            out(f"  ... and {len(bad) - 25} more")
        if bad:
            rc_ = 1
            out(f"  fix: python -m copycat.produce run {pid}   (invalid segments are discarded and re-rendered; valid ones are kept)")
    if seg.is_dir():
        orphans = [p for p in seg.iterdir() if p.name.split(".")[0] not in keep and ".part" not in p.name and not p.name.endswith(".tmp")] if keep is not None else []
        parts = [p for p in seg.iterdir() if ".part" in p.name or p.name.endswith(".tmp")]
        if keep is None:
            out(f"  cannot tell which segments are orphans: {nokeep}. They are all kept (`produce clean` never deletes segments in that case)")
        if orphans:
            out(f"  orphans (no manifest uses them): {len(orphans)} files, {fmt_b(sum(p.stat().st_size for p in orphans))}  -> `produce clean {pid}`")
        if parts:
            out(f"  partial files (.part/.tmp): {len(parts)}, {fmt_b(sum(p.stat().st_size for p in parts))}  -> `produce clean {pid}`")
        if not orphans and not parts and keep is not None:
            out("  no orphan or partial files")
    return rc_


def _is_project(root, name):
    return (Path(root) / "copycat/projects" / name).is_dir()


def project_id_problem(pid, root=ROOT) -> str | None:
    """None when `pid` names exactly one existing directory directly under copycat/projects/ (not '', '.', '..', nor anything with a separator)."""
    if not isinstance(pid, str) or not pid or pid in (".", "..") or "/" in pid or "\\" in pid or "\0" in pid:
        return f"{pid!r} is not a project id (one directory name under copycat/projects/)"
    d = Path(root) / "copycat/projects" / pid
    if not d.is_dir() or d.is_symlink() or d.resolve().parent != (Path(root) / "copycat/projects").resolve():
        return f"{pid!r} is not a directory of copycat/projects/"
    return None


def _inside(path: Path, base: Path) -> bool:
    try:
        rp, rb = Path(os.path.realpath(path)), Path(os.path.realpath(base))
        return rb in rp.parents and not Path(path).is_symlink()
    except OSError:
        return False


def _gc_plan(ctx: Ctx, min_age_s=60.0) -> list:
    """The files `compositor.gc_segments` would delete (same rule: not in any manifest, plus every .part), for dry runs and byte counts."""
    seg = ctx.video / "seg"
    if not seg.is_dir():
        return []
    keep, nokeep = manifest_keep(ctx)
    now, out = time.time(), []
    for p in seg.iterdir():
        stem = p.name.split(".")[0]
        if keep is None:                                                 # cannot tell what is in use: only partial files may go
            if ".part" not in p.name:
                continue
        elif stem in keep and ".part" not in p.name:
            continue
        with contextlib.suppress(OSError):
            if now - p.stat().st_mtime >= min_age_s:
                out.append(p)
    return out


def _accepted_is_current(ctx: Ctx) -> bool:
    """render, mux and qa are recorded `ok` for the CURRENT fingerprints (so the release master on disk is what the current inputs produce)."""
    pl = Pipeline(ctx, project_stages(ctx), out=lambda *_: None)
    return all(pl.eval_stage(pl.by_name[n]).own == "ok" for n in ("render", "mux", "qa") if n in pl.by_name)


def clean_plan(ctx: Ctx, accepted=False, now=None) -> list:
    """[{item, paths, bytes, note}] of what `clean` would remove for one project; every path is inside build/copycat/<p>/."""
    now = now or time.time()
    items = []
    seg = ctx.video / "seg"
    g = _gc_plan(ctx)
    keep, nokeep = manifest_keep(ctx) if seg.is_dir() else (set(), None)
    if keep is None:
        items.append(dict(item="orphan / stale-generation segments (gc_segments)", paths=g, bytes=sum(tree_size(p) for p in g), kind="rm",
                          note=None if g else f"kept: {nokeep}; every segment is kept", partial_only=True))
    else:
        items.append(dict(item="orphan / stale-generation segments (gc_segments)", paths=g, bytes=sum(tree_size(p) for p in g), kind="gc"))
    parts = []
    if ctx.build.is_dir():
        for dp, dn, fn in os.walk(ctx.build, followlinks=False):
            if Path(dp) == seg or Path(dp).name == "pipeline" or seg in Path(dp).parents:
                continue
            for f in fn:
                p = Path(dp) / f
                if (".part" in f or f.endswith(".tmp")) and now - p.lstat().st_mtime >= 60:
                    parts.append(p)
    items.append(dict(item="partial files (.part / .tmp)", paths=parts, bytes=sum(tree_size(p) for p in parts), kind="rm"))
    prev = [ctx.build / "preview"] if (ctx.build / "preview").exists() else []
    items.append(dict(item="preview/ (review renders)", paths=prev, bytes=sum(tree_size(p) for p in prev), kind="rm"))
    logs = ctx.pipe / "logs"
    old = []
    st = read_json(ctx.pipe / "state.json", {}) or {}
    if logs.is_dir():
        for f in logs.glob("*.log"):
            rec = (st.get("stages") or {}).get(f.name.split(".")[0], {})
            if rec.get("status") == "ok" and rec.get("finished") and f.stat().st_mtime < rec["finished"] and f.name.endswith(".prev.log"):
                old.append(f)
    items.append(dict(item="pipeline logs older than the last successful run", paths=old, bytes=sum(tree_size(p) for p in old), kind="rm"))
    if accepted:
        ok = qa_passed(ctx)
        acc = []
        why = None
        if not ok:
            why = "skipped: no release master with a passing qa_report.json"
        elif not _accepted_is_current(ctx):
            ok = False
            why = "skipped: the release master is not the current build (render, mux and qa are not all recorded ok for the current inputs): a newer revision keeps its cache"
        if ok:
            if ctx.video.exists():
                acc.append(ctx.video)
            if (ctx.audio / "master.wav").exists():
                acc.append(ctx.audio / "master.wav")
        items.append(dict(item="--accepted: video/ cache + audio/master.wav", paths=acc, bytes=sum(tree_size(p) for p in acc), kind="rm", note=why))
    return items


def project_busy(ctx: Ctx, rendering=None) -> str | None:
    lk = read_json(ctx.pipe / "run.lock", quiet=True)
    if lk and lk.get("pid") != os.getpid() and pid_alive(lk.get("pid"), lk.get("start_ticks")):
        return f"a pipeline run is active (pid {lk['pid']})"
    if ctx.pid in other_renders(ctx.root, rendering):
        return "a render of this project is running"
    return None


def clean(pid=None, all_=False, dry_run=False, accepted=False, root=ROOT, out=print, rendering=None, gc=None) -> int:
    root = Path(root)
    if pid:
        bad = project_id_problem(pid, root)
        if bad:
            out(f"[clean] REFUSED: {bad}")
            return 2
    pids = [pid] if pid else sorted(p.name for p in (root / "build/copycat").iterdir() if p.is_dir() and _is_project(root, p.name)) if (root / "build/copycat").is_dir() else []
    if not pids:
        out("[clean] nothing to clean")
        return 0
    total = 0
    for p in pids:
        ctx = Ctx(p, root)
        if not ctx.build.is_dir():
            out(f"[clean] {p}: no build directory")
            continue
        busy = project_busy(ctx, rendering)
        if busy:
            out(f"[clean] {p}: SKIPPED, {busy}")
            continue
        items = clean_plan(ctx, accepted)
        out(f"[clean] {p}" + ("  (dry run)" if dry_run else ""))
        for it in items:
            freed = 0
            if it.get("note") and not it["paths"]:
                out(f"    {it['item']:<56} {it['note']}")
                continue
            if it.get("partial_only") and it["paths"]:
                out(f"    {it['item']:<56} (manifest missing or unreadable: only partial files are removed, every segment is kept)")
            if not dry_run and it["paths"]:
                if it["kind"] == "gc":
                    before = sum(tree_size(x) for x in it["paths"])
                    gcf = gc
                    if gcf is None:
                        from . import compositor as C
                        gcf = C.gc_segments
                    gcf(p)
                    freed = before
                else:
                    for x in it["paths"]:
                        if not _inside(x, ctx.build):
                            out(f"    REFUSED {x}: not inside {ctx.build}")
                            continue
                        size = tree_size(x)
                        if x.is_dir() and not x.is_symlink():
                            shutil.rmtree(x)
                        else:
                            x.unlink()
                        freed += size
            else:
                freed = it["bytes"]
            total += freed
            out(f"    {it['item']:<56} {fmt_b(freed):>10}  ({len(it['paths'])} item{'s' if len(it['paths']) != 1 else ''}{', would free' if dry_run and it['paths'] else ''})")
    out(f"[clean] {'would reclaim' if dry_run else 'reclaimed'} {fmt_b(total)} in total; releases/, assets/cache/fish-audio and per-beat clips are never touched")
    return 0


def disk(root=ROOT, out=print) -> int:
    root = Path(root)
    base = root / "build/copycat"
    if not base.is_dir():
        out("[disk] no build/copycat")
        return 0
    rows, tot = [], [0, 0, 0]
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        size = tree_size(d)
        proj = _is_project(root, d.name)
        rec = acc = 0
        if proj:
            ctx = Ctx(d.name, root)
            rec = sum(i["bytes"] for i in clean_plan(ctx, False))
            acc = sum(i["bytes"] for i in clean_plan(ctx, True)) - rec
        rows.append((d.name, size, tree_size(d / "video"), rec, acc, proj))
        tot = [tot[0] + size, tot[1] + rec, tot[2] + acc]
    out(f"{'project':<34}{'total':>11}{'video':>11}{'clean':>11}{'+accepted':>11}")
    for n, s, v, r, a, proj in sorted(rows, key=lambda r: -r[1]):
        if s < (1 << 20) and not r:
            continue
        out(f"{n + ('' if proj else ' *'):<34}{fmt_b(s):>11}{fmt_b(v):>11}{fmt_b(r):>11}{fmt_b(a):>11}")
    out(f"{'TOTAL':<34}{fmt_b(tot[0]):>11}{'':>11}{fmt_b(tot[1]):>11}{fmt_b(tot[2]):>11}   (* = not a project: never cleaned)")
    try:
        du = shutil.disk_usage(root)
        out(f"filesystem: {fmt_b(du.free)} free of {fmt_b(du.total)}")
    except OSError:
        pass
    return 0


def recover(pid, root=ROOT, out=print, probe=None, rendering=None) -> int:
    pl = load_pipeline(pid, root, probe=probe, out=out)
    ctx = pl.ctx
    out(f"[recover] {pid}")
    findings, nxt = [], None
    lk = read_json(ctx.pipe / "run.lock", quiet=True)
    if lk:
        if pid_alive(lk.get("pid"), lk.get("start_ticks")):
            out(f"  - a run is ACTIVE: pid {lk['pid']}, stage {lk.get('stage')}. Wait for it (logs: {ctx.pipe / 'logs'}).")
            out(f"next: tail -f {ctx.pipe / 'logs' / (str(lk.get('stage')) + '.log')}")
            return 0
        findings.append(f"stale lock from pid {lk.get('pid')} (the process is gone); the next run takes it over")
    for name, rec in pl.state["stages"].items():
        if rec.get("status") == "running" and not pid_alive(rec.get("pid"), rec.get("start_ticks")):
            findings.append(f"stage {name} was interrupted (pid {rec.get('pid')} died): the next run redoes it")
        if rec.get("status") == "failed":
            findings.append(f"stage {name} failed: {rec.get('detail')}  (log: {ctx.pipe / 'logs' / (name + '.log')})")
    if ctx.proj.is_dir() and ctx.root == ROOT and (ctx.proj / "edit.json").exists():
        try:
            from . import produce as P
            miss = P.missing_images(pid)
            if miss:
                findings.append(f"{len(miss)} vault image(s) missing (fresh container)")
                nxt = f"python -m copycat.produce setup {pid}"
        except Exception as e:                                           # noqa: BLE001
            findings.append(f"could not check vault images: {e}")
    cur = _manifest(ctx)
    if cur:
        bad = _seg_problems(ctx, cur)
        if bad:
            findings.append(f"{len(bad)} segment(s) of the current manifest are invalid (first: {bad[0]})")
    res = pl.evaluate(with_cost=True)
    if not (ctx.audio / "master.wav").exists() and res["mux"].status != "ok":
        findings.append("audio/master.wav is missing and the mux needs it" + (" (cleaned after acceptance?)" if (ctx.rel / "master.mp4").exists() else ""))
    gated = next((S.gated for S in res.values() if S.gated), None)
    if gated:
        findings.append(f"audio: {gated}")
    if nxt is None:
        todo = [n for n, S in res.items() if S.status != "ok" and not pl.by_name[n].optional]
        nxt = (f"python -m copycat.produce run {pid}" + (" --audio" if gated else "")) if todo else None
        if pl.unadopted_release():
            findings.append(pl.adopt_note())
            nxt = f"python -m copycat.produce adopt {pid}"
    for f in findings:
        out(f"  - {f}")
    if not findings:
        out("  - nothing wrong found")
    out(f"next: {nxt}" if nxt else "next: nothing to do (every stage is up to date)")
    return 0


# ------------------------------------------------------------------------------------------------ film commands
def film(prefix, action="plan", join=False, encode=False, audio=False, dry_run=False, keep_going=False, intro="The Promise", out_dir=None,
         preflight=True, wait=0.0, root=ROOT, out=print, as_json=False, why=False, pipeline_factory=None, overwrite_plan=False, rebuild_released=False) -> int:
    root = Path(root)
    segs = film_segments(prefix, root)
    if not segs:
        out(f"[film] no projects {prefix}-s1.. under copycat/projects")
        return 2
    nums = [int(s.rsplit("-s", 1)[1]) for s in segs]
    if nums != list(range(1, len(nums) + 1)):
        out(f"[film] WARNING segments are not contiguous from s1: {', '.join(segs)}")
    od = Path(out_dir) if out_dir else film_out_dir(prefix, root)
    mk = pipeline_factory or (lambda pid: load_pipeline(pid, root, out=out))
    fctx = Ctx(f"{prefix}-film", root)
    fpl = Pipeline(fctx, film_stages(fctx, segs, od, intro), out=out)
    if action == "plan":
        summary = {}
        for s in segs:
            pl = mk(s)
            res = pl.evaluate(with_cost=True, audio=audio)
            summary[s] = {n: S.status for n, S in res.items()}
            if not as_json:
                todo = [n for n, S in res.items() if S.status != "ok" and not pl.by_name[n].optional]
                out(f"  {s:<24} " + ("up to date" if not todo else f"{len(todo)} stage(s) to go, first: {todo[0]} - {res[todo[0]].reasons[0] if res[todo[0]].reasons else ''}"))
                if why:
                    out(pl.plan_text(res, True))
        fres = fpl.evaluate(with_cost=False)
        if as_json:
            out(json.dumps(dict(prefix=prefix, segments=summary, film={n: S.as_dict() for n, S in fres.items()}, out_dir=str(od)), indent=1))
        else:
            out(f"  film -> {od}")
            out(fpl.plan_text(fres, why))
        return 0
    rcs = []
    # pass 1: every segment's cheap + audio stages up to the mapper (they may be prepared ahead); pass 2: renders, one at a time
    for s in segs:
        rc_ = mk(s).run(to="map", audio=audio, dry_run=dry_run, keep_going=keep_going, preflight=preflight, wait=wait,
                        overwrite_plan=overwrite_plan, rebuild_released=rebuild_released)
        rcs.append(rc_)
        if rc_ and not keep_going:
            return rc_
    for s in segs:
        rc_ = mk(s).run(audio=audio, dry_run=dry_run, keep_going=keep_going, preflight=False, wait=wait,
                        overwrite_plan=overwrite_plan, rebuild_released=rebuild_released)
        rcs.append(rc_)
        if rc_ and not keep_going:
            return rc_
    if any(rcs):
        out("[film] some segments did not finish: join/encode not attempted")
        return max(rcs)
    if join or encode:
        return fpl.run(to="encode" if encode else "join", dry_run=dry_run, keep_going=keep_going, preflight=False, wait=wait,
                       resume_cmd=f"python -m copycat.produce film {prefix} run --join" + (" --encode" if encode else "") + (" --audio" if audio else "")
                       + (" --keep-going" if keep_going else "") + (" --no-preflight" if not preflight else "") + (f" --wait {wait:g}" if wait else ""))
    return 0


# ------------------------------------------------------------------------------------------------ CLI
COMMANDS = ("plan", "run", "film", "verify", "clean", "disk", "recover", "adopt")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in COMMANDS:
        print(__doc__)
        return 2
    cmd = argv.pop(0)
    ap = argparse.ArgumentParser(prog=f"copycat.produce {cmd}")
    if cmd == "clean":
        ap.add_argument("project", nargs="?")
        ap.add_argument("--all", action="store_true")
        ap.add_argument("--dry-run", action="store_true")
        ap.add_argument("--accepted", action="store_true", help="also remove video/ and audio/master.wav of projects whose release master passed QA")
    elif cmd == "disk":
        pass
    else:
        ap.add_argument("project", help="project id" if cmd != "film" else "film prefix, e.g. naruto-1000y-p4")
    if cmd == "film":
        ap.add_argument("action", nargs="?", choices=("plan", "run"), default="plan")
        ap.add_argument("--join", action="store_true")
        ap.add_argument("--encode", action="store_true", help="delivery encode after the join (implies --join)")
        ap.add_argument("--intro-title", default="The Promise")
        ap.add_argument("--out", help="join output directory (default releases/copycat/<prefix with -pN -> -partN>)")
    if cmd in ("plan", "film"):
        ap.add_argument("--json", action="store_true")
        ap.add_argument("--why", action="store_true", help="every reason, fingerprints, full cost detail")
    if cmd in ("run", "film"):
        ap.add_argument("--audio", action="store_true", help="allow the audio stage to call Fish for uncached beats (costs money)")
        ap.add_argument("--dry-run", action="store_true")
        ap.add_argument("--keep-going", action="store_true")
        ap.add_argument("--no-preflight", action="store_true")
        ap.add_argument("--overwrite-plan", action="store_true", help="let plan/gen.py overwrite a shot_overrides.json that was edited by hand")
        ap.add_argument("--rebuild-released", action="store_true", help="rebuild a project whose release master passed QA but that has no pipeline state (see `adopt`)")
        ap.add_argument("--wait", type=float, default=0.0, help="seconds to wait for another heavy job instead of stopping")
    if cmd == "run":
        ap.add_argument("--to")
        ap.add_argument("--from", dest="from_")
        ap.add_argument("--force", action="store_true", help="rerun the selected stages even when up to date")
        ap.add_argument("--storyboard", action="store_true", help="include the optional storyboard stage")
        ap.add_argument("--workers", default=None)
    if cmd == "verify":
        ap.add_argument("--deep", action="store_true", help="ffprobe packet counts of every segment")
    a = ap.parse_args(argv)
    if cmd in ("plan", "run", "verify", "recover", "adopt"):
        bad = project_id_problem(a.project)
        if bad:
            print(f"[{cmd}] REFUSED: {bad}", file=sys.stderr)
            return 2
    if cmd == "plan":
        pl = load_pipeline(a.project)
        res = pl.evaluate(with_cost=True)
        if a.json:
            print(json.dumps(dict(project=a.project, stages=[S.as_dict() for S in res.values()], next=pl.next_command(res)), indent=1))
        else:
            print(pl.plan_text(res, a.why))
            nxt = pl.next_command(res)
            if pl.unadopted_release():
                print(f"note: {pl.adopt_note()}")
            elif pl.code_only_release(res):
                print(f"note: {pl.code_only_note(res, pl.code_only_release(res))}")
            print(f"next: {nxt}" if nxt else "next: nothing to do")
        return 0
    if cmd == "run":
        return load_pipeline(a.project).run(a.to, a.from_, a.audio, a.dry_run, a.keep_going, a.force, not a.no_preflight, a.storyboard, a.wait,
                                            a.workers, overwrite_plan=a.overwrite_plan, rebuild_released=a.rebuild_released)
    if cmd == "film":
        return film(a.project, a.action, a.join or a.encode, a.encode, getattr(a, "audio", False), getattr(a, "dry_run", False),
                    getattr(a, "keep_going", False), a.intro_title, a.out, not getattr(a, "no_preflight", False), getattr(a, "wait", 0.0),
                    as_json=a.json, why=a.why, overwrite_plan=getattr(a, "overwrite_plan", False),
                    rebuild_released=getattr(a, "rebuild_released", False))
    if cmd == "verify":
        return verify(a.project, a.deep)
    if cmd == "clean":
        if not a.project and not a.all:
            ap.error("give a project or --all")
        return clean(a.project, a.all, a.dry_run, a.accepted)
    if cmd == "disk":
        return disk()
    if cmd == "recover":
        return recover(a.project)
    if cmd == "adopt":
        pl = load_pipeline(a.project)
        done = pl.adopt()
        print(f"[adopt] {a.project}: recorded {', '.join(done) if done else 'nothing'} as up to date")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
