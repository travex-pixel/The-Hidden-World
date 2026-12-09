"""Fixes from the independent performance review: plan remembers what it probed, and the render reports its own memory."""
import json
import os

from copycat import pipeline as PL, render_farm as RF


def test_side_memo_roundtrip_and_garbage(tmp_path):
    p = tmp_path / "pipeline" / "memo.json"
    assert PL.load_side_memo(p) == {"digest": {}, "clip": {}}
    PL.save_side_memo(p, {"digest": {"a": [1, 2, "x"]}, "clip": {}})
    assert PL.load_side_memo(p)["digest"]["a"] == [1, 2, "x"]
    p.write_text("not json")
    assert PL.load_side_memo(p) == {"digest": {}, "clip": {}}
    p.write_text(json.dumps({"digest": [], "clip": 3}))
    assert PL.load_side_memo(p) == {"digest": {}, "clip": {}}


def test_probe_client_probes_a_clip_once(tmp_path, monkeypatch):
    from copycat import fish_audio as FA
    clip = tmp_path / "clip.wav"
    clip.write_bytes(b"x" * 100)
    calls = []
    monkeypatch.setattr(FA, "cache_key", lambda *a, **k: "k")
    monkeypatch.setattr(FA, "cache_path", lambda beat, key: clip)
    monkeypatch.setattr(FA, "ffprobe_duration", lambda p: calls.append(p) or 2.0)
    memo = {}
    c = PL.CacheProbeClient("m", memo)
    c.synth("b001", "hello", "ref")
    assert calls == [clip] and c.dirty and c.seen[-1][2] is True
    c2 = PL.CacheProbeClient("m", memo)
    c2.synth("b001", "hello", "ref")
    assert calls == [clip] and not c2.dirty and c2.seen[-1][2] is True     # remembered: no second ffprobe
    clip.write_bytes(b"y" * 250)                                           # the file changed: probed again
    c3 = PL.CacheProbeClient("m", memo)
    c3.synth("b001", "hello", "ref")
    assert len(calls) == 2


def test_probe_client_never_remembers_an_unproven_hit(tmp_path, monkeypatch):
    from copycat import fish_audio as FA
    clip = tmp_path / "clip.wav"
    clip.write_bytes(b"x" * 100)
    monkeypatch.setattr(FA, "cache_key", lambda *a, **k: "k")
    monkeypatch.setattr(FA, "cache_path", lambda beat, key: clip)
    monkeypatch.setattr(FA, "ffprobe_duration", lambda p: 0.0)

    def boom(p):
        raise RuntimeError("ffprobe could not run")
    monkeypatch.setattr(FA, "_probe_once", boom)
    memo = {}
    c = PL.CacheProbeClient("m", memo)
    c.synth("b001", "hello", "ref")
    assert c.seen[-1][2] is True and memo == {} and not c.dirty


def test_missing_clip_is_a_miss_and_not_remembered(tmp_path, monkeypatch):
    from copycat import fish_audio as FA
    monkeypatch.setattr(FA, "cache_key", lambda *a, **k: "k")
    monkeypatch.setattr(FA, "cache_path", lambda beat, key: tmp_path / "absent.wav")
    memo = {}
    c = PL.CacheProbeClient("m", memo)
    c.synth("b001", "hello", "ref")
    assert c.seen[-1][2] is False and memo == {}


def test_tree_rss_counts_this_process():
    own = RF.tree_rss()
    assert own > 1_000_000
    assert RF.tree_rss(os.getpid()) > 0
    assert RF.tree_rss(2 ** 30) == 0                                       # no such process


def test_worker_memory_estimate_covers_the_measured_peak():
    import inspect
    assert inspect.signature(RF.auto_workers).parameters["mem_per_worker"].default >= 2.0e9


# ---- a released segment must not be rebuilt because unrelated engine code changed (found when a telemetry edit in render_farm.py
#      marked audio, map, mux and qa of an adopted, released segment stale)
from test_review_pipeline import Real, P                                   # noqa: E402
import pytest                                                              # noqa: E402


@pytest.fixture
def released(tmp_path, monkeypatch):
    r = Real(tmp_path, monkeypatch)
    assert r.pipeline().run() == 0
    (r.c.rel / "master.mp4").write_text("ACCEPTED MASTER")
    pl = r.pipeline()
    pl.adopt()                                                             # the accepted file is what the state describes
    assert all(v == "ok" for v in r.statuses().values()), r.statuses()
    r.calls.clear()
    r.out.clear()
    return r


def old_code(r, *names):
    """From now on the named stages' code differs from what the state recorded (as after an engine update)."""
    r.newer |= set(names)


@pytest.fixture(autouse=True)
def _engine_update(monkeypatch):
    real_stages = P.project_stages
    newer = set()

    def stages(ctx):
        out = real_stages(ctx)
        for st in out:
            if st.name in newer:
                st.code = (lambda c, f=st.code: dict(f(c), _digest="a newer engine"))
        return out
    monkeypatch.setattr(P, "project_stages", stages)
    Real.newer = newer
    yield
    newer.clear()


def test_code_only_change_does_not_rebuild_a_released_master(released):
    r = released
    old_code(r, "audio", "mux", "qa")
    pl = r.pipeline()
    res = pl.evaluate()
    assert pl.code_only_release(res) == ["audio", "mux", "qa"]
    assert pl.next_command(res).endswith("produce adopt p1")
    assert r.pipeline().run() == 7
    assert r.calls == [] and (r.c.rel / "master.mp4").read_text() == "ACCEPTED MASTER"
    assert "REFUSED" in r.text() and "--rebuild-released" in r.text()
    r.pipeline().adopt()
    assert all(v == "ok" for v in r.statuses().values())
    assert r.pipeline().run() == 0 and r.calls == []


def test_code_change_plus_a_project_edit_rebuilds_as_usual(released):
    r = released
    old_code(r, "mux")
    s = json.loads((r.c.proj / "script.json").read_text())
    s["chapters"][0]["beats"][0]["text"] = "one, revised"
    (r.c.proj / "script.json").write_text(json.dumps(s))
    pl = r.pipeline()
    assert pl.code_only_release(pl.evaluate()) == []
    assert r.pipeline().run() == 0 and "audio" in r.calls and "mux" in r.calls


def test_code_only_change_rebuilds_an_unreleased_project(tmp_path, monkeypatch):
    r = Real(tmp_path, monkeypatch)
    assert r.pipeline().run(to="map") == 0                                 # no master yet: work in progress
    old_code(r, "map")
    r.calls.clear()
    pl = r.pipeline()
    assert pl.code_only_release(pl.evaluate()) == []
    assert r.pipeline().run(to="map") == 0 and r.calls == ["map"]


def test_rebuild_released_and_force_override_the_refusal(released):
    r = released
    old_code(r, "qa")
    assert r.pipeline().run(rebuild_released=True) == 0 and r.calls == ["qa"]
