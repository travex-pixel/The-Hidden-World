"""Content-addressed cache keys for the compositor's picture segments.

A segment (one shot, or a frame range of one shot) is reusable exactly when every input that can change its pixels or its
encoding is unchanged.  The key here is built from CONTENT, never from file modification times (a fresh clone, a checkout or
an image re-download in a new session must not invalidate a cache whose inputs are byte-identical):

* the renderer's source code: the static import closure of the compositor inside ``copycat/`` (every module a frame can
  reach, including lazily imported ones), hashed by file content;
* fonts under ``assets/fonts/copycat`` (content);
* every image a shot reads: its still, insert backdrop, grid / duo panels and, for ``sc_`` scene composites, the scene spec
  plus every frame it names and the matte cache listing;
* the job description itself (shot, captions, neighbour for dissolves, scoreboard signature, flash-forward spans, fades),
  the frame range, resolution, fps, encoder settings and the environment knobs the renderer reads.

``"timebase": "shot"`` edits (CONTRACT section 34) are keyed on the job as ``compositor.localise`` rebases it to the shot's
first frame, so a shot keeps its key when the programme before it gets longer or shorter; ``Timebase`` is the exact time
arithmetic that makes this hold.

``KEY_VERSION`` is bumped whenever the key scheme or the segment container changes.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "copycat"
KEY_VERSION = "seg-v2"
ENTRY_MODULES = ["compositor.py", "duo.py", "clone_grid.py", "scene.py", "captions_kinetic.py", "vfx_motion.py",
                 "inserts_s1.py", "cards.py", "stamp.py", "scoreboard.py", "inserts.py", "vfx.py", "fonts.py", "visuals/paper.py"]
# modules the compositor imports for planning, scheduling or keys only: they never touch a pixel (not traversed)
NOT_RENDER = {"mapper.py", "render_cache.py", "render_farm.py", "renders.py", "vault_fetch.py", "domain_gate.py", "neardup.py",
              "visuals/harvester.py", "visuals/narutopedia.py", "visuals/tagger.py", "visuals/local_indexer.py",
              "frame_qa.py"}                    # frame_qa only reads finished segments (warnings), never draws a pixel
ENV_KNOBS = ("COPYCAT_GRAIN", "COPYCAT_NOGRAIN", "COPYCAT_PRESET", "COPYCAT_WHITELIST")
_IMPORT_RE = re.compile(r"^\s*from\s+(\.+)([\w.]*)\s+import\s+([^\n#]+)", re.M)


class Timebase:
    """Exact time for ``"timebase": "shot"`` edits (CONTRACT section 34).

    A time is an integer count of 1/U s with U = lcm(1000, fps): at 30 fps U = 3000, a frame is 100 units and a millisecond
    3, so "a frame-grid anchor plus a millisecond offset" is exact, and making the programme K frames longer before a point
    adds exactly K * ``fu`` units to every time after it.  Such edits store their times as 6-decimal seconds of grid values
    (``seconds``); ``units`` recovers the integer.  Everything between the two (rebasing to a shot, frame boundaries, ties)
    is integer arithmetic: no result can depend on float fuzz or on where in the programme a value sits."""

    MAX_U = 500_000         # seconds() keeps 6 decimals, cut downwards: it loses less than 1e-6 s = U / 1e6 units, and units()
    #                         rounds that back only while it stays under half a unit

    def __init__(self, fps):
        if int(fps) != fps or fps <= 0:
            raise ValueError(f"shot timebase needs an integer frame rate (got {fps!r})")
        self.fps = int(fps)
        self.U = math.lcm(1000, self.fps)
        self.fu = self.U // self.fps                    # units per frame
        if self.U > self.MAX_U:                         # e.g. 999 or 1001 fps: every rate up to 500 fps passes
            raise ValueError(f"shot timebase cannot carry {self.fps} fps exactly: its grid has {self.U} units per second and the "
                             f"6-decimal seconds written to edit.json only round-trip up to {self.MAX_U} (use a rate whose "
                             "lcm with 1000 is at most that; every integer rate up to 500 fps is)")

    def units(self, x) -> int:
        """Grid value written as seconds -> integer units."""
        return int(round(float(x) * self.U))

    def quantise(self, x) -> int:
        """Writer side: nearest grid point of a computed time (half-way goes up)."""
        return math.floor(float(x) * self.U + 0.5)

    def frame(self, u: int) -> int:
        """Nearest frame of a time in units; exactly half-way goes up."""
        return (u + self.fu // 2) // self.fu

    def seconds(self, u: int) -> float:
        """Units -> the 6-decimal seconds written to edit.json, jobs and keys.  Rounded DOWN: a frame boundary k / fps is
        then never read a frame late by code that compares it with the float k / fps (2 / 30 = 0.0666666..., written
        0.066666, not 0.066667); units() still recovers u exactly."""
        return (u * 1_000_000 // self.U) / 1e6


def _resolve(base: Path, dots: str, mod: str, names: str):
    """Files a relative import statement can load (the module, or each imported submodule of a package)."""
    d = base.parent
    for _ in range(len(dots) - 1):
        d = d.parent
    out = []
    if mod:
        p = d.joinpath(*mod.split("."))
        out += [p.with_suffix(".py"), p / "__init__.py"]
        pkg = p
    else:
        pkg = d
    for n in re.split(r"[,()\s]+", names):
        n = n.split(" as ")[0].strip()
        if n:
            out.append(pkg / f"{n}.py")
    return [q for q in out if q.is_file() and PKG in q.resolve().parents]


@lru_cache(maxsize=None)
def code_closure() -> tuple:
    """Sorted relative paths of every copycat module the renderer can import (static scan of relative imports)."""
    seen, stack = set(), [PKG / m for m in ENTRY_MODULES if (PKG / m).is_file()]
    while stack:
        f = stack.pop().resolve()
        if f in seen or str(f.relative_to(PKG)) in NOT_RENDER:
            continue
        seen.add(f)
        for dots, mod, names in _IMPORT_RE.findall(f.read_text(encoding="utf-8")):
            stack += _resolve(f, dots, mod, names)
    return tuple(sorted(str(p.relative_to(ROOT)) for p in seen))


def _sha_bytes(b: bytes) -> str:
    return hashlib.sha1(b).hexdigest()


_FILE_MEMO: dict = {}


def file_digest(path) -> str:
    """sha1 of a file's content (memoised per process on (path, size, mtime) so a run hashes each file once)."""
    p = str(path)
    try:
        st = os.stat(p)
    except OSError:
        return "missing"
    k = (p, st.st_size, st.st_mtime_ns)
    if k not in _FILE_MEMO:
        h = hashlib.sha1()
        with open(p, "rb") as fh:
            for blk in iter(lambda: fh.read(1 << 20), b""):
                h.update(blk)
        _FILE_MEMO[k] = h.hexdigest()
    return _FILE_MEMO[k]


@lru_cache(maxsize=None)
def code_digest() -> str:
    h = hashlib.sha1(KEY_VERSION.encode())
    for rel in code_closure():
        h.update(f"{rel}:{file_digest(ROOT / rel)}\n".encode())
    fonts = ROOT / "assets/fonts/copycat"
    if fonts.is_dir():
        for f in sorted(fonts.rglob("*")):
            if f.is_file():
                h.update(f"{f.relative_to(ROOT)}:{file_digest(f)}\n".encode())
    return h.hexdigest()[:16]


@lru_cache(maxsize=None)
def _scene_deps(asset_id: str) -> str:
    """Digest of a scene composite's spec, every vault frame it names and the matte cache listing."""
    try:
        from . import scene as S
        sp = S.find_scene(asset_id)
        spec = sp[1] if isinstance(sp, tuple) else sp
    except Exception:                                                  # noqa: BLE001 - not a known scene: the image alone
        return "noscene"
    from .vault_fetch import _asset_refs
    h = hashlib.sha1(json.dumps(spec, sort_keys=True, default=str).encode())
    for ref in sorted(_asset_refs(spec)):
        try:
            h.update(f"{ref}:{file_digest(S.asset_path(ref))}".encode())
        except Exception:                                              # noqa: BLE001
            h.update(f"{ref}:?".encode())
    h.update(_matte_listing().encode())
    return h.hexdigest()


@lru_cache(maxsize=None)
def _matte_listing() -> str:
    d = ROOT / "assets/cache/naruto/mattes"
    if not d.is_dir():
        return "none"
    rows = [f"{f.relative_to(d)}:{f.stat().st_size}" for f in sorted(d.rglob("*")) if f.is_file()]
    return _sha_bytes("\n".join(rows).encode())


def shot_inputs(shot: dict) -> list:
    """Content digests of every file a shot reads."""
    out = []
    if shot is None:
        return out
    if shot.get("_abs_path"):
        out.append(file_digest(shot["_abs_path"]))
    for p in shot.get("panels") or []:
        if p.get("_abs_path"):
            out.append(file_digest(p["_abs_path"]))
    aid = str(shot.get("asset_id") or "")
    if aid.startswith("sc_") or shot.get("camera") == "parallax":
        out.append(_scene_deps(aid) if aid.startswith("sc_") else _matte_listing())
    return out


def _clean(shot):
    if shot is None:
        return None
    d = {k: v for k, v in shot.items() if k not in ("_abs_path", "_sid")}     # _sid: positional id of a shot-timebase job (labels only)
    if "panels" in d:
        d["panels"] = [{k: v for k, v in p.items() if k != "_abs_path"} for p in d["panels"]]
    for k in ("start", "end"):
        if k in d:
            d[k] = round(float(d[k]), 6)
    return d


def segment_key(job: dict, extra=()) -> str:
    """The cache key of one segment job (see module doc).  ``extra``: renderer-side terms (scoreboard signature, ...)."""
    shot, prev = job["shot"], job.get("prev")
    dissolve = shot.get("transition_in") == "dissolve"
    f0, f1, total = job["f0"], job["f1"], job["total"]
    fade_in, fade_out = job.get("fade_in"), job.get("fade_out")
    a0 = job.get("abs_f0", f0)                                            # shot timebase: f0 is 0, the programme position is abs_f0
    fade = (a0 if a0 < (fade_in or 0) else None,                          # only shots the fades reach depend on their place
            (total - a0) if fade_out and a0 + (f1 - f0) > total - fade_out else None, fade_in, fade_out)
    body = dict(v=KEY_VERSION, shot=_clean(shot), inputs=shot_inputs(shot),
                prev=_clean(prev) if dissolve else None, prev_inputs=shot_inputs(prev) if dissolve else None,
                pcaps=job.get("pcaps") if dissolve else None,
                caps=job["caps"], f0=f0, f1=f1, rng=[job.get("i0", 0), job.get("i1", f1 - f0)],
                pf=[job.get("pf0"), job.get("pf1")] if dissolve else None,
                W=job["W"], H=job["H"], fps=job["fps"], fade=fade, ff=job.get("ff"),
                env={k: os.environ.get(k) for k in ENV_KNOBS}, enc=job.get("enc"), extra=list(extra), code=code_digest())
    return hashlib.sha1(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()[:20]
