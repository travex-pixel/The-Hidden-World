"""Independent regression review (2026-12): the fast paths and overlay memos at the PREVIEW resolution (960x540) on real shots.

The golden frames (`bench verify`) are 1920x1080 only and the synthetic fast-path tests use 320x180 / 486x270, so the strip
kernels' partial last strip at 540 rows (540 % 28 = 8), the duo lookup table, the card path, the crowd batch and the badge /
caption memos are compared here against their reference paths on frames of naruto-1000y-p4-s1, and a frame is rendered again
in another order to show it does not depend on what the process drew before.  Skipped when the vault images are not restored.
"""
import json
from pathlib import Path

import numpy as np
import pytest

from copycat import captions_kinetic as CK
from copycat import compositor as C
from copycat import scoreboard as SB
from copycat import vfx, vfx_motion
from copycat.cards import CardScene
from copycat.duo import DuoScene

ROOT = Path(__file__).resolve().parent.parent
PID = "naruto-1000y-p4-s1"
W, H = 960, 540
# shot -> frames: flash-forward + chroma + preview badge roll; surge + ray sweep; duo; chapter card; speed burst; memory; impact +
# shake punch zoom; counter tick (b017 at 73.3 s); seal; clone grid (compact badge); dissolve; scene composite + surge (one frame: slow)
PICKS = {"s002": (0, 3, 40), "s012": (0, 7, 30), "s013": (0, 11, 45), "s019": (0, 20, 50), "s021": (0, 4, 12), "s028": (0, 9, 20),
         "s005": (0, 2, 8), "s112": (0, 10, 30), "s123": (0, 5, 40), "s015": (0, 4, 9, 30), "s023": (6,)}


def _jobs():
    edit_p = ROOT / f"copycat/projects/{PID}/edit.json"
    if not edit_p.exists():
        pytest.skip("project edit not present")
    edit = json.loads(edit_p.read_text())
    C.apply_franchise(PID)
    try:
        jobs, _ = C.build_jobs(edit, W, H, Path("/nonexistent"), C.load_vault_index(PID))
    except FileNotFoundError as e:
        pytest.skip(f"vault images not restored ({e})")
    by = {j["shot"]["id"]: j for j in jobs}
    ev = (edit.get("scoreboard") or {}).get("events") or []
    if ev:                                                             # the shot the first counter tick plays in
        t = ev[0]["t"]
        tick = next(j for j in jobs if j["shot"]["start"] <= t < j["shot"]["end"])
        f = int(round((t - tick["shot"]["start"]) * 30))
        PICKS.setdefault(tick["shot"]["id"], tuple(sorted({max(0, f - 1), f + 3, f + 12} & set(range(tick["f1"] - tick["f0"])))))
    return {sid: by[sid] for sid in PICKS if sid in by}


def _render(jobs, order):
    out = {}
    for sid in order:
        ctx = C.SegmentContext(jobs[sid])
        for i in PICKS[sid]:
            if i < ctx.n:
                out[(sid, i)] = ctx.frame(i).copy()
    return out


@pytest.fixture(scope="module")
def frames():
    saved = dict(C.SPEAKER_COLORS)                                     # _jobs() applies the project's franchise palette: put it back
    try:
        yield _frames()
    finally:
        C.SPEAKER_COLORS.clear()
        C.SPEAKER_COLORS.update(saved)
        C._G.clear()


def _frames():
    jobs = _jobs()
    C._G.clear()
    fast = _render(jobs, sorted(jobs))                                 # one process, shots in programme order (memos warm up)
    again = {}
    for sid in sorted(jobs, reverse=True):                             # every frame alone, last frame first, shots backwards
        for i in reversed(PICKS[sid]):
            if (sid, i) in fast and not sid == "s023":
                ctx = C.SegmentContext(dict(jobs[sid], i0=i, i1=i + 1))
                again[(sid, i)] = ctx.frame(i).copy()
    mp = pytest.MonkeyPatch()
    try:                                                               # every reference path, no memo
        mp.setattr(vfx, "_plain_u8", lambda fr: False)
        mp.setattr(vfx_motion, "_plain_u8", lambda fr: False)
        mp.setattr(SB, "_NO_CACHE", True)
        mp.setattr(CK, "_NO_CACHE", True)
        mp.setattr(DuoScene, "frame", DuoScene._frame_ref)
        mp.setattr(CardScene, "frame", CardScene._frame_ref)
        mp.setenv("COPYCAT_CROWD_REFERENCE", "1")
        C._G.clear()
        ref = _render(jobs, sorted(jobs))
    finally:
        mp.undo()
        C._G.clear()
    return fast, again, ref


def test_preview_resolution_fast_paths_equal_the_reference_paths(frames):
    fast, _again, ref = frames
    assert len(fast) >= 25 and set(fast) == set(ref)
    bad = [(k, int(np.abs(fast[k].astype(int) - ref[k]).max())) for k in sorted(fast) if not np.array_equal(fast[k], ref[k])]
    assert not bad, bad


def test_preview_resolution_frames_do_not_depend_on_render_order(frames):
    fast, again, _ref = frames
    assert len(again) >= 25
    bad = [(k, int(np.abs(fast[k].astype(int) - again[k]).max())) for k in sorted(again) if not np.array_equal(fast[k], again[k])]
    assert not bad, bad


def test_the_picked_frames_show_what_they_are_meant_to(frames):
    fast, _again, _ref = frames
    assert all(f.shape == (H, W, 3) and f.std() > 5 for f in fast.values())
    for sid in ("s002", "s012", "s021", "s028", "s005"):               # the effect moves: frames of a shot differ
        ks = sorted(k for k in fast if k[0] == sid)
        assert not np.array_equal(fast[ks[0]], fast[ks[-1]])
