"""Render farm + content-addressed segment keys (copycat.render_farm / copycat.render_cache / compositor driver).

Synthetic and fast: no vault images needed.  Real-footage exactness (chunked == whole-shot frames, bit for bit, for every
shot type) is documented in PERFORMANCE.md and re-checked by `python -m copycat.produce selftest <project>`.
"""
import json
import os
import subprocess
import time
from pathlib import Path

import pytest

from copycat import compositor as C
from copycat import frame_qa as Q
from copycat import render_cache as RC
from copycat import render_farm as RF
import numpy as np


# --------------------------------------------------------------------------- keys
def _job(tmp_path, **kw):
    img = tmp_path / "a.jpg"
    if not img.exists():
        img.write_bytes(b"image-bytes-1")
    shot = dict(id="s001", start=0.0, end=2.0, type="still", asset_id="nr_0001", camera="slow_push_in", _abs_path=str(img))
    j = dict(shot=shot, prev=None, f0=0, f1=60, pf0=0, pf1=0, total=3000, W=1920, H=1080, fps=30, caps=[], pcaps=[],
             fade_in=12, fade_out=30, enc=dict(crf=20))
    j.update(kw)
    return j


def test_code_closure_covers_lazy_render_modules_and_skips_planning_ones():
    files = RC.code_closure()
    for m in ("compositor.py", "captions_kinetic.py", "duo.py", "clone_grid.py", "scene.py", "scoreboard.py", "words.py", "vfx_motion.py"):
        assert f"copycat/{m}" in files
    for m in ("mapper.py", "render_farm.py", "render_cache.py"):
        assert f"copycat/{m}" not in files


def test_key_is_content_addressed_not_mtime(tmp_path):
    j = _job(tmp_path)
    k1 = RC.segment_key(j)
    img = tmp_path / "a.jpg"
    os.utime(img, (time.time() + 1000, time.time() + 1000))           # touch: a fresh clone / re-download, same bytes
    RC._FILE_MEMO.clear()
    assert RC.segment_key(j) == k1
    img.write_bytes(b"image-bytes-2")                                  # different content
    RC._FILE_MEMO.clear()
    assert RC.segment_key(j) != k1


def test_key_tracks_inputs_but_not_programme_length_away_from_the_fades(tmp_path):
    base = RC.segment_key(_job(tmp_path, f0=600, f1=660))
    assert RC.segment_key(_job(tmp_path, f0=600, f1=660, total=4000)) == base       # duration changed elsewhere: reusable
    assert RC.segment_key(_job(tmp_path, f0=600, f1=660, total=670)) != base        # now inside the fade-out
    assert RC.segment_key(_job(tmp_path, f0=600, f1=660, caps=[{"start": 20.1, "end": 21, "text": "x"}])) != base
    assert RC.segment_key(_job(tmp_path, f0=600, f1=660, i0=0, i1=30)) != base       # a chunk is its own segment
    j = _job(tmp_path, f0=600, f1=660)
    j["shot"] = dict(j["shot"], camera="pan_lr")
    assert RC.segment_key(j) != base
    assert RC.segment_key(_job(tmp_path, f0=600, f1=660, enc=dict(crf=17))) != base


def test_key_tracks_render_env_knobs(tmp_path, monkeypatch):
    base = RC.segment_key(_job(tmp_path))
    monkeypatch.setenv("COPYCAT_GRAIN", "4.0")
    assert RC.segment_key(_job(tmp_path)) != base


def test_chunk_ranges_deterministic_cover_and_skip_stateful_types():
    assert C.chunk_ranges({"type": "card"}, 63) == [(0, 63)]
    assert C.chunk_ranges({"type": "insert"}, 900) == [(0, 900)]
    assert C.chunk_ranges({"type": "still"}, 200) == [(0, 200)]
    r = C.chunk_ranges({"type": "still"}, 1000)
    assert r[0][0] == 0 and r[-1][1] == 1000 and all(a[1] == b[0] for a, b in zip(r, r[1:])) and len(r) == 3
    r = C.chunk_ranges({"type": "still", "asset_id": "sc_0006"}, 116)
    assert len(r) == 4 and r[-1][1] == 116 and r == C.chunk_ranges({"type": "still", "asset_id": "sc_0006"}, 116)


# --------------------------------------------------------------------------- farm
def _testsrc(out, frames, fail_marker=None):
    if fail_marker and os.path.exists(fail_marker):
        os.unlink(fail_marker)
        raise RuntimeError("injected failure")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc=size=64x36:rate=30", "-frames:v",
                    str(frames), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)], check=True)


def _worker(job):
    _testsrc(job["out"], job["frames"] - (1 if job.get("short") else 0), job.get("fail"))
    return {"warnings": []}


def _jobs(n=4, **kw):
    return [dict(key=f"k{i:02d}", frames=10 + i, cost=10 + i, label=f"s{i}", **kw) for i in range(n)]


def test_farm_renders_publishes_and_reuses(tmp_path):
    st = RF.SegmentStore(tmp_path / "seg")
    r = RF.run(_jobs(), _worker, st, workers=2, label="t", heartbeat=5)
    assert r["rendered"] == 4 and r["reused"] == 0
    for i in range(4):
        assert st.valid(f"k{i:02d}", 10 + i, deep=True)
    r = RF.run(_jobs(), _worker, st, workers=2, label="t", heartbeat=5)
    assert r["rendered"] == 0 and r["reused"] == 4


def test_farm_retries_a_failed_job(tmp_path):
    st = RF.SegmentStore(tmp_path / "seg")
    marker = tmp_path / "fail_once"
    marker.write_text("x")
    jobs = _jobs(2)
    jobs[1]["fail"] = str(marker)
    r = RF.run(jobs, _worker, st, workers=2, label="t", heartbeat=5)
    assert r["rendered"] == 2 and r["retries"] == 1 and st.valid("k01", 11)


def test_farm_rejects_wrong_frame_count_and_never_publishes_it(tmp_path):
    st = RF.SegmentStore(tmp_path / "seg")
    jobs = _jobs(1, short=True)
    with pytest.raises(RuntimeError):
        RF.run(jobs, _worker, st, workers=1, retries=1, label="t", heartbeat=5)
    assert not st.valid("k00", 10) and not st.path("k00").exists()


def test_interrupted_render_resumes_finished_segments(tmp_path):
    st = RF.SegmentStore(tmp_path / "seg")
    RF.run(_jobs(2), _worker, st, workers=1, label="t", heartbeat=5)       # "80 %": two segments finished, then stop
    (tmp_path / "seg" / "k02.part.mp4").write_bytes(b"truncated")           # a half-written temporary from the crash
    st.path("k01").write_bytes(b"corrupt")                                  # and a corrupted segment (size no longer matches)
    r = RF.run(_jobs(4), _worker, st, workers=2, label="t", heartbeat=5)
    assert r["reused"] == 1 and r["rendered"] == 3
    assert all(st.valid(f"k{i:02d}", 10 + i, deep=True) for i in range(4))


def test_store_gc_keeps_referenced(tmp_path):
    st = RF.SegmentStore(tmp_path / "seg")
    RF.run(_jobs(3), _worker, st, workers=2, label="t", heartbeat=5)
    (st.dir / "k00.part.tmp.mp4").write_bytes(b"half")                # leftover of a killed run, for a kept key
    st.gc({"k00"})
    assert st.valid("k00", 10) and not st.valid("k01", 11) and not st.path("k02").exists()
    assert not (st.dir / "k00.part.tmp.mp4").exists()


def test_auto_workers_respects_budget_and_others(monkeypatch):
    monkeypatch.setattr(RF, "cpu_budget", lambda: 4)
    monkeypatch.setattr(RF, "mem_available", lambda: 64 << 30)
    assert RF.auto_workers(100) == 4
    assert RF.auto_workers(100, others=1) == 2
    assert RF.auto_workers(2) == 2
    monkeypatch.setattr(RF, "mem_available", lambda: 2 << 30)
    assert RF.auto_workers(100) == 1


# --------------------------------------------------------------------------- frame QA
def test_frame_qa_flags_frozen_blank_and_black_rect_not_dark_or_fades():
    rng = np.random.default_rng(1)
    lit = rng.integers(60, 200, (6, Q.QH, Q.QW)).astype(np.uint8)
    f = Q.frame_findings(lit)
    assert f == []
    dark = rng.integers(0, 12, (3, Q.QH, Q.QW)).astype(np.uint8)       # a night scene: dark but textured
    assert Q.frame_findings(dark) == []
    bad = lit.copy()
    bad[2] = bad[1]                                                     # duplicated frame
    bad[3] = 0                                                          # blank frame
    bad[4, :Q.QH // 4, :Q.QW // 4] = 3                                  # black rectangle in a lit frame
    kinds = {(x["kind"], x["frame"]) for x in Q.frame_findings(bad)}
    assert ("frozen", 2) in kinds and ("blank", 3) in kinds and ("black_rect", 4) in kinds
    assert all(k != "blank" for k, _ in {(x["kind"], x["frame"]) for x in Q.frame_findings(bad, exempt={3})})


# --------------------------------------------------------------------------- default path
def test_compositor_cli_defaults_to_the_farm_driver(monkeypatch):
    called = {}

    def new(*a, **k):
        called["new"] = (a, k)
        return None, 0.0, {"fps": 30}, True

    def legacy(*a, **k):
        called["legacy"] = True
        return None, 0.0, {"fps": 30}, True
    monkeypatch.setattr(C, "render_project", new)
    monkeypatch.setattr(C, "render_project_legacy", legacy)
    monkeypatch.setattr(C, "write_srt", lambda *a, **k: None)
    C.main(["proj", "--shots", "s001"])
    assert "new" in called and "legacy" not in called
    assert called["new"][0][5] == "auto"                               # workers: adaptive by default
    called.clear()
    C.main(["proj", "--shots", "s001", "--legacy"])
    assert "legacy" in called and "new" not in called


def test_produce_final_uses_the_optimised_driver_by_default(monkeypatch, tmp_path):
    """`python -m copycat.produce <project>` (the documented production command) renders with render_project (the farm),
    never the legacy driver unless --legacy is passed."""
    from copycat import produce as P
    called = {}
    wav = tmp_path / "master.wav"
    wav.write_bytes(b"RIFF")
    (tmp_path / "build/copycat/proj").mkdir(parents=True)
    monkeypatch.setattr(P, "ROOT", tmp_path)
    monkeypatch.setattr(P, "missing_images", lambda pid: [])
    monkeypatch.setattr(P, "_audio", lambda pid: wav)
    monkeypatch.setattr(C, "plan_project", lambda *a, **k: 0)
    monkeypatch.setattr(C, "render_project", lambda *a, **k: called.setdefault("new", a) and (tmp_path / "p.mp4", 1.0, {"fps": 30}, True))
    monkeypatch.setattr(C, "render_project_legacy", lambda *a, **k: called.setdefault("legacy", a) and (tmp_path / "p.mp4", 1.0, {"fps": 30}, True))
    monkeypatch.setattr(C, "write_srt", lambda *a, **k: None)
    monkeypatch.setattr(C, "mux", lambda *a, **k: tmp_path / "master.mp4")
    assert P.main(["proj", "--no-qa"]) in (0, None)
    assert "new" in called and "legacy" not in called
    assert called["new"][5] == "auto"                                   # adaptive workers
    called.clear()
    P.main(["proj", "--no-qa", "--legacy"])
    assert "legacy" in called and "new" not in called


def test_kinetic_captions_use_the_production_palette_whatever_the_franchise(monkeypatch):
    """Every accepted master was rendered by `python -m copycat.compositor`, whose kinetic captions saw the legacy speaker
    table (see build_jobs).  Importing callers (produce, storyboard) must get the same picture, so the same palette."""
    from copycat import captions_kinetic as K
    seen = {}

    def fake(edit, colours=None):
        seen["colours"] = colours
        return []
    monkeypatch.setattr(K, "kinetic_caps", fake)
    monkeypatch.setitem(C.SPEAKER_COLORS, "NARUTO", (255, 138, 31))        # what apply_franchise() does for Naruto projects
    edit = dict(fps=30, caption_style="kinetic", captions=[dict(start=0.0, end=1.0, text="Hi", speaker="NARUTO")],
                shots=[dict(id="s001", start=0.0, end=1.0, type="card", card=dict(text="x"))])
    C.build_jobs(edit, 192, 108, Path("/tmp"), {}, None, None, True)
    assert seen["colours"] == C._BC_SPEAKER_COLORS and "NARUTO" not in seen["colours"]


def test_selected_shots_are_not_blocked_by_a_missing_image_elsewhere(tmp_path):
    """A shot whose image is not on disk (e.g. a scene composite a fresh container cannot rebuild) must not stop
    `--shots` / `--range` / `produce frames` work on the other shots; rendering it still fails loudly."""
    img = tmp_path / "a.jpg"
    img.write_bytes(b"x")
    edit = dict(fps=30, captions=[], shots=[
        dict(id="s001", start=0.0, end=1.0, type="still", asset_id="sc_9999", asset_path=str(tmp_path / "missing.jpg")),
        dict(id="s002", start=1.0, end=2.0, type="still", asset_id="nr_0001", asset_path=str(img))])
    jobs, total = C.build_jobs(edit, 192, 108, tmp_path, {}, {"s002"}, None, True)
    assert [j["shot"]["id"] for j in jobs] == ["s002"] and total == 60
    jobs, _ = C.build_jobs(edit, 192, 108, tmp_path, {}, None, (1.2, 1.8), True)
    assert [j["shot"]["id"] for j in jobs] == ["s002"]
    with pytest.raises(FileNotFoundError):
        C.build_jobs(edit, 192, 108, tmp_path, {}, None, None, True)
