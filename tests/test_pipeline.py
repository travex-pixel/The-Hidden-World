"""copycat.pipeline: fingerprints, stage states, beat diff, failure + resume, locks, dry run, safe clean, verify.

Self-contained and fast: a fake three-stage graph in a tmp "repository root", stage commands replaced by a stub runner, no ffmpeg,
no renders, no audio, no network.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from copycat import pipeline as P


# ------------------------------------------------------------------------------------------------ fake project
class Fake:
    """Graph  a (costs money) -> b -> c (heavy);  a reads src.txt, b reads a.out + mod.py, c reads b.out."""

    def __init__(self, root: Path, probe=None):
        self.root = root
        self.ctx_pid = "p1"
        self.calls = []
        self.fail = {}
        self.out = []
        self.probe_result = {"ok": True, "uncached": [], "beats": 3, "chars": 0, "calls": 0, "engine": "fish", "error": None}
        c = P.Ctx("p1", root)
        c.proj.mkdir(parents=True, exist_ok=True)
        (c.proj / "src.txt").write_text("v1")
        (root / "copycat").mkdir(exist_ok=True)
        (root / "copycat/mod.py").write_text("x = 1\n")
        self.c = c

    def stages(self):
        def cmd(name):
            return lambda c, o: [name, "--audio" if o.audio else "-"]

        def gate(ctx, opts, S):
            if opts.audio:
                return None
            p = self.probe_result
            if p["ok"] and not p["uncached"]:
                return None
            return f"{len(p['uncached'])} beats need voicing" if p["ok"] else "cannot prove the cache"

        return [
            P.Stage("a", needs=(), inputs=lambda c: {"src.txt": c.proj / "src.txt"}, outputs=lambda c: {"a.out": c.build / "a.out"},
                    cmd=cmd("a"), costs_money=True, gate=gate, cost=lambda c, S: dict(self.probe_result)),
            P.Stage("b", needs=("a",), inputs=lambda c: {"a.out": c.build / "a.out"}, code=lambda c: P.code_map(["copycat/mod.py"], c.root),
                    outputs=lambda c: {"b.out": c.build / "b.out"}, cmd=cmd("b")),
            P.Stage("c", needs=("b",), inputs=lambda c: {"b.out": c.build / "b.out"}, outputs=lambda c: {"c.out": c.build / "c.out"},
                    cmd=cmd("c"), heavy=True),
        ]

    def runner(self, argv, log, cwd, echo):
        name = argv[0]
        self.calls.append(name)
        Path(log).write_text("line 1\nline 2\n" + "\n".join(f"{name} progress {i}" for i in range(30)) + "\n")
        if self.fail.get(name):
            Path(log).write_text("starting\nTraceback (most recent call last):\nBoom: " + self.fail[name] + "\n")
            return 1
        c = self.c
        c.build.mkdir(parents=True, exist_ok=True)
        if name == "a":
            (c.build / "a.out").write_text("A:" + (c.proj / "src.txt").read_text())
        elif name == "b":
            (c.build / "b.out").write_text("B:" + (c.build / "a.out").read_text())
        else:
            (c.build / "c.out").write_text("C:" + (c.build / "b.out").read_text())
        return 0

    def pipeline(self, busy=None, preflight=None, **kw):
        c = P.Ctx("p1", self.root)
        return P.Pipeline(c, self.stages(), runner=self.runner, busy=busy or (lambda: {}), out=self.out.append,
                          preflight=preflight or (lambda pid, stage=None: {"ok": True, "skipped": "stub"}), **kw)

    def text(self):
        return "\n".join(self.out)


@pytest.fixture
def fake(tmp_path):
    return Fake(tmp_path)


# ------------------------------------------------------------------------------------------------ fingerprints and states
def test_first_run_runs_everything_in_order_then_nothing(fake):
    assert fake.pipeline().run() == 0
    assert fake.calls == ["a", "b", "c"]
    st = json.loads((fake.c.pipe / "state.json").read_text())
    assert {k: v["status"] for k, v in st["stages"].items()} == {"a": "ok", "b": "ok", "c": "ok"}
    assert all(v["fingerprint"] and v["seconds"] is not None for v in st["stages"].values())
    assert st["history"]["a"][0]["seconds"] >= 0
    fake.calls.clear()
    fake.out.clear()
    assert fake.pipeline().run() == 0
    assert fake.calls == []
    assert "everything up to date" in fake.text()
    assert not list(fake.c.pipe.glob("*.tmp"))                       # atomic write leaves no temporary


def test_fingerprint_is_content_not_mtime(fake):
    fake.pipeline().run()
    fake.calls.clear()
    f = fake.c.proj / "src.txt"
    os.utime(f, (time.time() + 500, time.time() + 500))               # touched, same bytes
    assert fake.pipeline().run() == 0 and fake.calls == []
    f.write_text("v2")
    res = fake.pipeline().evaluate(with_cost=False)
    assert res["a"].status == "stale" and res["a"].reasons == ["src.txt changed"]
    assert res["b"].status == "ok" and res["c"].status == "ok"        # early cut-off: b/c are re-checked only after a runs


def test_early_cutoff_unchanged_output_keeps_downstream(fake):
    fake.pipeline().run()
    fake.calls.clear()
    (fake.c.proj / "src.txt").write_text("v1 ")                      # changes a's input ...
    orig = fake.runner

    def same_output(argv, log, cwd, echo):                            # ... but a writes identical bytes
        fake.calls.append(argv[0])
        Path(log).write_text("ok\n")
        return 0
    fake.runner = same_output
    assert fake.pipeline().run() == 0
    assert fake.calls == ["a"]
    fake.runner = orig


def test_code_change_is_named(fake):
    fake.pipeline().run()
    (fake.root / "copycat/mod.py").write_text("x = 2\n")
    res = fake.pipeline().evaluate(with_cost=False)
    assert res["b"].status == "stale" and res["b"].reasons == ["b code changed: mod.py"]


def test_output_missing_makes_stage_stale(fake):
    fake.pipeline().run()
    (fake.c.build / "b.out").unlink()
    res = fake.pipeline().evaluate(with_cost=False)
    assert res["b"].status == "stale" and "output missing: b.out" in res["b"].reasons[0]
    assert res["c"].status == "blocked"                              # its input b.out is gone until b reruns


def test_missing_input_and_blocked(fake):
    pl = fake.pipeline()
    (fake.c.proj / "src.txt").unlink()
    res = pl.evaluate(with_cost=False)
    assert res["a"].status == "missing" and "src.txt" in res["a"].reasons[0]
    assert res["b"].status == "blocked" and res["c"].status == "blocked"
    text = pl.plan_text(res)
    assert "missing input" in text and "blocked" in text


def test_plan_text_and_json_shape(fake):
    pl = fake.pipeline()
    res = pl.evaluate()
    text = pl.plan_text(res, why=True)
    assert "never run" in text and "fingerprint" in text
    d = [S.as_dict() for S in res.values()]
    assert [x["name"] for x in d] == ["a", "b", "c"] and d[0]["status"] == "stale"
    assert pl.next_command(res) == "python -m copycat.produce run p1"


def test_select_to_from(fake):
    pl = fake.pipeline()
    assert pl.select(to="b") == ["a", "b"]
    assert pl.select(from_="b") == ["b", "c"]
    assert pl.select(to="c", from_="b") == ["b", "c"]
    with pytest.raises(SystemExit):
        pl.select(to="zzz")


# ------------------------------------------------------------------------------------------------ failure, resume, keep going
def test_failure_stops_with_actionable_message_and_resume_reruns_only_the_rest(fake):
    fake.fail["b"] = "disk exploded"
    assert fake.pipeline().run() == 1
    assert fake.calls == ["a", "b"]                                  # c never started
    t = fake.text()
    assert "FAILED" in t and "command: b" in t and "disk exploded" in t and "resume:  python -m copycat.produce run p1" in t
    st = json.loads((fake.c.pipe / "state.json").read_text())
    assert st["stages"]["b"]["status"] == "failed" and "Boom: disk exploded" in st["stages"]["b"]["detail"]
    assert len(t.split("| ")) - 1 <= 20                              # last 20 log lines at most
    res = fake.pipeline().evaluate(with_cost=False)
    assert res["b"].status == "failed" and res["b"].reasons[0].startswith("previous run failed at b: exit 1")
    assert res["c"].status == "blocked"
    fake.fail.clear()
    fake.calls.clear()
    assert fake.pipeline().run() == 0
    assert fake.calls == ["b", "c"]                                  # a was kept; resume = same command


def test_keep_going_skips_dependents_only(tmp_path):
    f = Fake(tmp_path)
    f.fail["a"] = "x"
    assert f.pipeline().run(keep_going=True) == 1
    assert f.calls == ["a"] and "skipped (needs a" in f.text()


def test_stage_that_writes_no_output_is_a_failure(fake):
    fake.runner = lambda argv, log, cwd, echo: (fake.calls.append(argv[0]), Path(log).write_text("hi\n"), 0)[2]
    assert fake.pipeline().run() == 1
    assert "wrote no a.out" in fake.text()


def test_logs_are_per_stage_and_rotated(fake):
    fake.pipeline().run()
    assert (fake.c.pipe / "logs/a.log").exists()
    (fake.c.proj / "src.txt").write_text("v9")
    fake.pipeline().run()
    assert (fake.c.pipe / "logs/a.prev.log").exists()


# ------------------------------------------------------------------------------------------------ locks and dead processes
def dead_pid():
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


def test_running_stage_of_a_dead_process_is_interrupted_and_rerun(fake):
    fake.pipeline().run()
    st = json.loads((fake.c.pipe / "state.json").read_text())
    st["stages"]["c"].update(status="running", pid=dead_pid(), start_ticks=1, started=time.time() - 60)
    (fake.c.pipe / "state.json").write_text(json.dumps(st))
    (fake.c.pipe / "run.lock").write_text(json.dumps({"pid": st["stages"]["c"]["pid"], "start_ticks": 1}))
    res = fake.pipeline().evaluate(with_cost=False)
    assert res["c"].status == "stale" and res["c"].reasons[0].startswith("interrupted")
    fake.calls.clear()
    assert fake.pipeline().run() == 0
    assert fake.calls == ["c"] and "took over a stale lock" in fake.text()


def test_recycled_pid_is_not_alive():
    me = os.getpid()
    assert P.pid_alive(me, P.proc_ticks(me))
    assert not P.pid_alive(me, (P.proc_ticks(me) or 0) + 12345)      # same pid, different start time = a recycled pid
    assert not P.pid_alive(dead_pid())


def test_live_lock_refuses_second_run(fake):
    parent = os.getppid()
    lock = fake.c.pipe / "run.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(json.dumps({"pid": parent, "start_ticks": P.proc_ticks(parent), "stage": "render"}))
    assert fake.pipeline().run() == 4
    assert "another run is active" in fake.text() and fake.calls == []
    assert lock.exists()                                             # not ours: untouched


def test_lock_is_released_after_run(fake):
    fake.pipeline().run()
    assert not (fake.c.pipe / "run.lock").exists()


# ------------------------------------------------------------------------------------------------ dry run, money gate, resources, preflight
def test_dry_run_writes_nothing_and_runs_nothing(fake):
    assert fake.pipeline().run(dry_run=True) == 0
    assert fake.calls == [] and not fake.c.pipe.exists()
    t = fake.text()
    assert "3 of 3 stage(s) would run" in t and "b          would run  - after a" in t


def test_audio_gate_stops_run_without_flag(fake):
    fake.probe_result.update(uncached=[{"beat": "b041", "chars": 120}, {"beat": "b099", "chars": 80}], chars=200, calls=2)
    assert fake.pipeline().run() == 5
    assert fake.calls == [] and "2 beats need voicing" in fake.text() and "--audio" in fake.text()
    fake.out.clear()
    assert fake.pipeline().run(dry_run=True) == 5                    # dry run reports the stop too
    assert fake.calls == []
    assert fake.pipeline().run(audio=True) == 0 and fake.calls == ["a", "b", "c"]


def test_audio_runs_without_flag_when_cache_proves_zero_calls(fake):
    assert fake.probe_result["uncached"] == []
    assert fake.pipeline().run() == 0 and fake.calls[0] == "a"


def test_audio_gate_when_probe_cannot_prove(fake):
    fake.probe_result.update(ok=False, error="boom")
    assert fake.pipeline().run() == 5 and fake.calls == []


def test_plan_marks_gated_stage_and_everything_behind_it_blocked(fake):
    fake.probe_result.update(uncached=[{"beat": "b1", "chars": 10}], chars=10, calls=1)
    res = fake.pipeline().evaluate(audio=False)
    assert res["a"].status == "blocked" and res["a"].gated and res["b"].status == "blocked"
    assert fake.pipeline().next_command(res).endswith("--audio")
    assert fake.pipeline().evaluate(audio=True)["a"].status == "stale"


def test_heavy_stage_waits_for_other_render_light_stages_do_not(fake):
    pl = fake.pipeline(busy=lambda: {"other-project": 1})
    assert pl.run() == 4
    assert fake.calls == ["a", "b"]                                  # light stages ran while a render was going
    assert "another CPU-heavy job is running: other-project" in fake.text()
    fake.out.clear()
    assert fake.pipeline().run() == 0 and fake.calls[-1] == "c"      # same command once it is free


def test_heavy_slot_lock_between_pipeline_runs(fake):
    other = fake.root / "build/copycat/.pipeline-heavy.lock"
    other.parent.mkdir(parents=True, exist_ok=True)
    parent = os.getppid()
    other.write_text(json.dumps({"pid": parent, "start_ticks": P.proc_ticks(parent), "project": "p2", "stage": "render"}))
    assert fake.pipeline().run() == 4 and "pipeline run of p2" in fake.text()
    other.write_text(json.dumps({"pid": dead_pid(), "start_ticks": 1}))
    assert fake.pipeline().run() == 0                                # a dead holder does not block


def test_other_renders_ignores_non_projects(tmp_path):
    (tmp_path / "copycat/projects/real-s1").mkdir(parents=True)
    r = P.other_renders(tmp_path, rendering=lambda: {"run": 1, "plan": 1, "real-s1": 2})
    assert r == {"real-s1": 2}


def test_preflight_absent_errors_and_bypass(fake):
    t = fake.pipeline(preflight=lambda pid, stage=None: {"ok": False, "counts": {"error": 1}, "findings": [{"severity": "error", "message": "no cast for X"}]})
    assert t.run() == 3 and fake.calls == [] and "no cast for X" in fake.text()
    assert fake.pipeline(preflight=lambda pid, stage=None: {"ok": False}).run(preflight=False) == 0
    # a preflight that blows up is NOT a pass: the run stops, and --no-preflight is the explicit way round
    def boom(pid, stage=None):
        raise RuntimeError("bad validator")
    f2 = Fake(fake.root / "x")
    (f2.root / "x").mkdir(exist_ok=True)
    assert f2.pipeline(preflight=boom).run() == 3 and "preflight CRASHED" in f2.text() and f2.calls == []
    assert f2.pipeline(preflight=boom).run(preflight=False) == 0


def test_preflight_gets_first_stage_to_run(fake):
    seen = []
    fake.pipeline(preflight=lambda pid, stage=None: seen.append((pid, stage)) or {"ok": True}).run()
    assert seen == [("p1", "a")]


def test_blockers_stop_run(fake):
    stages = fake.stages()
    stages[2].blockers = lambda c: ["segment s2 is not accepted"]
    pl = P.Pipeline(P.Ctx("p1", fake.root), stages, runner=fake.runner, busy=lambda: {}, out=fake.out.append, preflight=lambda *a, **k: {"ok": True})
    assert pl.run() == 6 and fake.calls == ["a", "b"] and "BLOCKED: segment s2" in fake.text()


# ------------------------------------------------------------------------------------------------ script / override diffs
def script(beats):
    return {"title": "t", "chapters": [{"id": "ch1", "beats": [dict({"id": i, "speaker": "NARRATOR", "text": f"text {i}", "register": "level",
                                                                    "direction": "", "visuals": [], "camera": "x", "sfx": []}, **kw)
                                                               for i, kw in beats]}]}


def test_beat_diff_names_text_and_speaker_changes():
    base = script([(f"b{n:03d}", {}) for n in range(1, 6)])
    snap = P.script_snapshot(base)
    new = script([(f"b{n:03d}", {}) for n in range(1, 6)])
    new["chapters"][0]["beats"][1]["text"] = "changed"
    new["chapters"][0]["beats"][2]["speaker"] = "KAKASHI"
    new["chapters"][0]["beats"][3]["camera"] = "zoom"
    d = P.diff_script(snap, new)
    assert d["changed"] == {"text": ["b002"], "speaker": ["b003"], "picture": ["b004"]}
    assert d["first"] == 1 and not d["added"] and not d["removed"] and not d["moved"]
    assert P.describe_script_diff(d) == "beats b002 text; b003 speaker; b004 picture fields"


def test_beat_diff_added_removed_moved_and_compact_snapshot():
    base = script([("b1", {}), ("b2", {}), ("b3", {})])
    snap = P.script_snapshot(base)
    assert all(len(v) == 30 for v in snap["beats"].values()) and "text 1" not in json.dumps(snap)   # hashes, not a copy
    new = script([("b3", {}), ("b1", {}), ("b9", {})])
    d = P.diff_script(snap, new)
    assert d["added"] == ["b9"] and d["removed"] == ["b2"] and d["moved"]
    assert P.diff_script(None, new).get("no_snapshot")
    assert P.describe_script_diff(P.diff_script(snap, base)) is None


def test_override_diff_maps_keys_to_shot_ids():
    old = P.override_hashes({"_config": {"a": 1}, "b041#0": {"crop": {"x": 1}, "asset_id": "n1"}, "b099#0": {"asset_id": "n2"}, "b100#0": {"power": []}})
    new = {"_config": {"a": 2}, "b041#0": {"crop": {"x": 2}, "asset_id": "n1"}, "b099#0": {"asset_id": "n3"}, "b100#0": {"power": []}}
    edit = {"shots": [{"id": "s031", "key": "b041#0"}, {"id": "s077", "key": "b099#0"}, {"id": "s078", "key": "b100#0"}]}
    assert P.diff_overrides(old, new, edit) == "shots s031 crop, s077 asset; _config: a"
    assert P.diff_overrides(old, new, None).startswith("overrides b041#0 crop, b099#0 asset")
    assert P.diff_overrides(None, new, edit) is None


def test_script_change_reason_in_the_audio_stage_explanation(tmp_path):
    root = tmp_path
    c = P.Ctx("p1", root)
    c.proj.mkdir(parents=True)
    base = script([(f"b{n}", {}) for n in range(1, 4)])
    (c.proj / "script.json").write_text(json.dumps(base))
    c.state = {"snapshots": {"script": P.script_snapshot(base)}}
    base["chapters"][0]["beats"][1]["text"] = "new words"
    (c.proj / "script.json").write_text(json.dumps(base))
    assert P._explain_script(c, {}) == "script.json changed: beats b2 text"


def test_module_closure_follows_absolute_and_relative_imports():
    audio = P.module_closure(["audio_drama.py"])
    assert "copycat/voicecast.py" in audio and "copycat/registers.py" in audio and "copycat/fish_audio.py" in audio
    mapper = P.module_closure(["mapper.py"])
    assert "copycat/whitelist.py" in mapper and "copycat/domain_gate.py" in mapper


def test_cache_probe_client_matches_fish_client_paths(tmp_path, monkeypatch):
    from copycat import fish_audio as FA
    monkeypatch.setattr(FA, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(FA, "ffprobe_duration", lambda p: 1.0 if Path(p).exists() else 0.0)
    probe = P.CacheProbeClient("m1")
    p = probe.synth("b007", "Hello there.", "voice1", 1.1, 0.7, extra={"top_p": 0.9, "junk": 1})
    assert p == FA.cache_path("b007", FA.cache_key("m1", "voice1", "Hello there.", 1.1, 0.7, {"top_p": 0.9}))
    assert probe.seen == [("b007", 12, False)]
    p.write_bytes(b"x")
    probe.synth("b007", "Hello there.", "voice1", 1.1, 0.7, extra={"top_p": 0.9})
    assert probe.seen[-1][2] is True
    try:                                                              # same path the real client would read (no API: cache hit)
        c = FA.FishClient(model="m1", session=object(), cache_dir=tmp_path)
    except ImportError:
        return
    assert c.synth("b007", "Hello there.", "voice1", 1.1, 0.7, extra={"top_p": 0.9}) == p


# ------------------------------------------------------------------------------------------------ verify
def make_segments(root, n=3, trunc=None):
    c = P.Ctx("p1", root)
    seg = c.video / "seg"
    seg.mkdir(parents=True)
    segs = []
    for i in range(n):
        k = f"key{i:02d}"
        (seg / f"{k}.mp4").write_bytes(b"v" * (100 + i))
        (seg / f"{k}.json").write_text(json.dumps({"frames": 30, "bytes": 100 + i}))
        segs.append({"label": f"s{i:03d}", "shot": f"s{i:03d}", "i0": 0, "i1": 30, "key": k})
    (c.video / "picture_manifest.json").write_text(json.dumps({"segments": segs}))
    if trunc is not None:
        (seg / f"key{trunc:02d}.mp4").write_bytes(b"v" * 10)
    return c, seg


def test_verify_ok_and_orphans_and_parts(tmp_path):
    c, seg = make_segments(tmp_path)
    (seg / "orphan.mp4").write_bytes(b"o" * 50)
    (seg / "orphan.json").write_text("{}")
    (seg / "keyzz.part.mp4").write_bytes(b"p")
    (seg / "x.json.tmp").write_text("t")
    out = []
    assert P.verify("p1", root=tmp_path, out=out.append) == 0
    t = "\n".join(out)
    assert "3/3 segments" in t and "orphans" in t and "partial files (.part/.tmp): 2" in t


def test_verify_catches_truncated_missing_and_wrong_frames(tmp_path):
    c, seg = make_segments(tmp_path, trunc=1)
    (seg / "key02.json").unlink()
    out = []
    assert P.verify("p1", root=tmp_path, out=out.append) == 1
    t = "\n".join(out)
    assert "key01" in t and "truncated" in t and "key02" in t and "sidecar missing" in t and "produce run p1" in t
    c2, seg2 = make_segments(tmp_path / "w")
    (seg2 / "key00.json").write_text(json.dumps({"frames": 29, "bytes": 100}))
    assert P.verify("p1", root=tmp_path / "w", out=[].append) == 1


def test_verify_deep_uses_packet_counts(tmp_path):
    make_segments(tmp_path)
    counts = {"key00": 30, "key01": 30, "key02": 29}
    out = []
    rc = P.verify("p1", deep=True, root=tmp_path, out=out.append, count_packets=lambda p: counts[Path(p).stem])
    assert rc == 1 and "decodes to 29 packets" in "\n".join(out)
    assert P.verify("p1", deep=True, root=tmp_path, out=[].append, count_packets=lambda p: 30) == 0


def test_verify_without_manifest_is_not_an_error(tmp_path):
    (tmp_path / "build/copycat/p1").mkdir(parents=True)
    assert P.verify("p1", root=tmp_path, out=[].append) == 0


# ------------------------------------------------------------------------------------------------ clean / disk
def old(path, age=3600):
    t = time.time() - age
    os.utime(path, (t, t))


@pytest.fixture
def clean_root(tmp_path, monkeypatch):
    from copycat import compositor as C
    monkeypatch.setattr(C, "ROOT", tmp_path)                           # gc_segments resolves build/ from here
    for p in ("p1", "p2"):
        (tmp_path / "copycat/projects" / p).mkdir(parents=True)
    c, seg = make_segments(tmp_path)
    (seg / "orphan.mp4").write_bytes(b"o" * 500)
    (seg / "orphan.json").write_text("{}")
    (seg / "key00.part.mp4").write_bytes(b"p" * 40)
    (c.build / "preview").mkdir()
    (c.build / "preview/x.mp4").write_bytes(b"q" * 70)
    (c.build / "audio").mkdir()
    (c.build / "audio/master.wav").write_bytes(b"w" * 900)
    (c.build / "audio/timing.json").write_text("{}")
    (c.build / "scratch").mkdir()
    (c.build / "scratch/a.json.tmp").write_text("z" * 9)
    (c.pipe / "logs").mkdir(parents=True)
    (c.pipe / "logs/a.prev.log").write_text("old")
    (c.pipe / "logs/a.log").write_text("new")
    (c.pipe / "state.json").write_text(json.dumps({"stages": {"a": {"status": "ok", "finished": time.time() + 10}}}))
    (tmp_path / "releases/copycat/p1").mkdir(parents=True)
    (tmp_path / "releases/copycat/p1/master.mp4").write_bytes(b"m" * 100)
    (tmp_path / "releases/copycat/p1/qa_report.json").write_text(json.dumps({"pass": True}))
    (tmp_path / "assets/cache/fish-audio").mkdir(parents=True)
    (tmp_path / "assets/cache/fish-audio/b1_x.mp3").write_bytes(b"a" * 10)
    p2 = P.Ctx("p2", tmp_path)
    (p2.build / "video/seg").mkdir(parents=True)
    (p2.build / "video/seg/zzz.mp4").write_bytes(b"u" * 33)
    for f in list(c.build.rglob("*")) + list(p2.build.rglob("*")) + [c.pipe / "logs/a.prev.log"]:
        if f.is_file():
            old(f)
    return tmp_path


def snapshot_tree(root, skip=()):
    out = {}
    for f in Path(root).rglob("*"):
        if f.is_file() and not any(s in str(f) for s in skip):
            out[str(f.relative_to(root))] = f.stat().st_size
    return out


def test_clean_dry_run_deletes_nothing_and_reports(clean_root):
    before = snapshot_tree(clean_root)
    out = []
    assert P.clean("p1", dry_run=True, accepted=True, root=clean_root, out=out.append, rendering=lambda: {}) == 0
    assert snapshot_tree(clean_root) == before
    t = "\n".join(out)
    assert "would reclaim" in t and "orphan" in t and "preview/" in t and "--accepted" in t


def test_clean_default_removes_only_safe_things(clean_root):
    out = []
    P.clean("p1", root=clean_root, out=out.append, rendering=lambda: {})
    seg = clean_root / "build/copycat/p1/video/seg"
    assert not (seg / "orphan.mp4").exists() and not (seg / "orphan.json").exists() and not (seg / "key00.part.mp4").exists()
    assert (seg / "key00.mp4").exists() and (seg / "key01.json").exists()                  # the manifest's segments stay
    assert not (clean_root / "build/copycat/p1/preview").exists()
    assert not (clean_root / "build/copycat/p1/scratch/a.json.tmp").exists()
    assert not (clean_root / "build/copycat/p1/pipeline/logs/a.prev.log").exists()
    assert (clean_root / "build/copycat/p1/pipeline/logs/a.log").exists()                   # the latest log stays
    assert (clean_root / "build/copycat/p1/audio/master.wav").exists()                      # only with --accepted
    assert (clean_root / "build/copycat/p2/video/seg/zzz.mp4").exists()                     # other projects untouched
    assert (clean_root / "releases/copycat/p1/master.mp4").exists()
    assert (clean_root / "assets/cache/fish-audio/b1_x.mp3").exists()
    assert "reclaimed" in "\n".join(out)


def test_clean_accepted_needs_a_passing_release(clean_root, monkeypatch):
    monkeypatch.setattr(P, "_accepted_is_current", lambda ctx: True)                         # render / mux / qa recorded ok for the current inputs
    P.clean("p1", accepted=True, root=clean_root, out=[].append, rendering=lambda: {})
    b = clean_root / "build/copycat/p1"
    assert not (b / "video").exists() and not (b / "audio/master.wav").exists()
    assert (b / "audio/timing.json").exists() and (b / "pipeline/state.json").exists()
    assert (clean_root / "releases/copycat/p1/master.mp4").exists() and (clean_root / "releases/copycat/p1/qa_report.json").exists()


def test_clean_accepted_refuses_without_qa_pass(clean_root):
    (clean_root / "releases/copycat/p1/qa_report.json").write_text(json.dumps({"pass": False}))
    out = []
    P.clean("p1", accepted=True, root=clean_root, out=out.append, rendering=lambda: {})
    assert (clean_root / "build/copycat/p1/video/picture_manifest.json").exists()
    assert (clean_root / "build/copycat/p1/audio/master.wav").exists()
    assert "skipped: no release master with a passing qa_report.json" in "\n".join(out)


def test_clean_never_leaves_the_project_build_dir(clean_root, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside")
    (outside / "precious.txt").write_text("keep")
    b = clean_root / "build/copycat/p1"
    import shutil
    shutil.rmtree(b / "preview")
    os.symlink(outside, b / "preview")                                                       # preview/ -> elsewhere
    out = []
    P.clean("p1", root=clean_root, out=out.append, rendering=lambda: {})
    assert (outside / "precious.txt").read_text() == "keep"
    assert "REFUSED" in "\n".join(out)
    assert P._inside(b / "video", b) and not P._inside(outside, b) and not P._inside(b / "preview", b)


def test_clean_skips_a_project_that_is_rendering(clean_root):
    out = []
    P.clean("p1", accepted=True, root=clean_root, out=out.append, rendering=lambda: {"p1": 2})
    assert "SKIPPED" in "\n".join(out) and (clean_root / "build/copycat/p1/video/picture_manifest.json").exists()


def test_clean_all_only_touches_projects(clean_root):
    (clean_root / "build/copycat/part3/preview").mkdir(parents=True)                         # not a project (no copycat/projects/part3)
    (clean_root / "build/copycat/part3/preview/x").write_text("keep me")
    P.clean(None, all_=True, root=clean_root, out=[].append, rendering=lambda: {})
    assert (clean_root / "build/copycat/part3/preview/x").exists()
    assert not (clean_root / "build/copycat/p1/preview").exists()


def test_disk_lists_projects_and_reclaimable(clean_root):
    out = []
    P.disk(clean_root, out.append)
    t = "\n".join(out)
    assert "p1" in t and "TOTAL" in t and "+accepted" in t


# ------------------------------------------------------------------------------------------------ film
def test_film_segments_and_out_dir(tmp_path):
    for n in ("naruto-p4-s2", "naruto-p4-s1", "naruto-p4-s10", "naruto-p4-sx", "naruto-p5-s1"):
        (tmp_path / "copycat/projects" / n).mkdir(parents=True)
    assert P.film_segments("naruto-p4", tmp_path) == ["naruto-p4-s1", "naruto-p4-s2", "naruto-p4-s10"]
    assert P.film_out_dir("naruto-1000y-p4", tmp_path).name == "naruto-1000y-part4"
    assert P.film_out_dir("naruto-whatif", tmp_path).name == "naruto-whatif-full"


def test_film_join_and_encode_are_fingerprinted(tmp_path):
    segs = ["f-s1", "f-s2"]
    for s in segs:
        c = P.Ctx(s, tmp_path)
        c.rel.mkdir(parents=True)
        (c.rel / "master.mp4").write_bytes(b"M" + s.encode())
        (c.rel / "captions.srt").write_text("1\n")
        (c.rel / "qa_report.json").write_text(json.dumps({"pass": True}))
        c.proj.mkdir(parents=True)
        (c.proj / "edit.json").write_text("{}")
    od = tmp_path / "releases/copycat/f-part1"
    calls = []

    def runner(argv, log, cwd, echo):
        calls.append(argv[0] if argv[0] == "ffmpeg" else argv[3])
        Path(log).write_text("ok\n")
        od.mkdir(parents=True, exist_ok=True)
        if argv[0] == "ffmpeg":
            Path(argv[-1]).write_bytes(b"E" * 10)
        else:
            for n in ("master.mp4", "captions.srt", "chapters.txt", "join_report.json"):
                (od / n).write_text("j")
        return 0

    def film_pl():
        fc = P.Ctx("f-film", tmp_path)
        return P.Pipeline(fc, P.film_stages(fc, segs, od), runner=runner, busy=lambda: {}, out=[].append)

    assert film_pl().run(to="encode", preflight=False) == 0
    assert calls == [str(od), "ffmpeg"] or calls[-1] == "ffmpeg" and len(calls) == 2
    calls.clear()
    assert film_pl().run(to="encode", preflight=False) == 0 and calls == []                  # nothing changed: nothing repeated
    (tmp_path / "releases/copycat/f-s2/master.mp4").write_bytes(b"changed")
    assert film_pl().run(to="encode", preflight=False) == 0 and len(calls) == 2              # a new master re-joins and re-encodes
    (tmp_path / "releases/copycat/f-s2/qa_report.json").write_text(json.dumps({"pass": False}))
    (tmp_path / "releases/copycat/f-s2/master.mp4").write_bytes(b"again")
    calls.clear()
    pl = film_pl()
    assert pl.run(to="encode", preflight=False) == 6 and calls == []                         # an unaccepted segment blocks the join


def test_film_encode_over_limit_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "MAX_ENCODE_BYTES", 5)
    c = P.Ctx("g-s1", tmp_path)
    c.rel.mkdir(parents=True)
    (c.rel / "master.mp4").write_bytes(b"M")
    (c.rel / "qa_report.json").write_text(json.dumps({"pass": True}))
    (c.rel / "captions.srt").write_text("1\n")
    c.proj.mkdir(parents=True)
    (c.proj / "edit.json").write_text("{}")
    od = tmp_path / "out"

    def runner(argv, log, cwd, echo):
        od.mkdir(exist_ok=True)
        Path(log).write_text("x\n")
        if argv[0] == "ffmpeg":
            Path(argv[-1]).write_bytes(b"E" * 50)
        else:
            for n in ("master.mp4", "captions.srt", "chapters.txt", "join_report.json"):
                (od / n).write_text("j")
        return 0
    fc = P.Ctx("g-film", tmp_path)
    out = []
    pl = P.Pipeline(fc, P.film_stages(fc, ["g-s1"], od), runner=runner, busy=lambda: {}, out=out.append)
    assert pl.run(to="encode", preflight=False) == 1 and "delivery limit" in "\n".join(out)


# ------------------------------------------------------------------------------------------------ adopt + real graph shape
def test_adopt_records_finished_stages(fake):
    for st in fake.stages():
        pass
    fake.c.build.mkdir(parents=True, exist_ok=True)
    (fake.c.build / "a.out").write_text("A:v1")
    (fake.c.build / "b.out").write_text("B")
    pl = fake.pipeline()
    assert pl.adopt() == ["a", "b"]                                  # c has no output yet
    res = fake.pipeline().evaluate(with_cost=False)
    assert res["a"].status == "ok" and res["b"].status == "ok" and res["c"].status == "stale"


def test_real_graph_shape(tmp_path):
    (tmp_path / "copycat/projects/p9/plan").mkdir(parents=True)
    (tmp_path / "copycat/projects/p9/plan/gen.py").write_text("")
    st = P.project_stages(P.Ctx("p9", tmp_path))
    names = [s.name for s in st]
    assert names == ["audio", "words", "plan", "map", "setup", "storyboard", "render", "mux", "qa"]
    by = {s.name: s for s in st}
    assert by["audio"].costs_money and by["render"].heavy and by["qa"].heavy and not by["map"].heavy
    assert by["map"].needs == ("audio", "plan") and set(by["render"].needs) == {"map", "words", "setup"}
    assert by["storyboard"].optional
    no_plan = [s.name for s in P.project_stages(P.Ctx("p8", tmp_path))]
    assert "plan" not in no_plan


# ------------------------------------------------------------------------------------------------ default runner
def test_default_runner_logs_everything_and_echoes_progress(tmp_path):
    log = tmp_path / "x.log"
    echoed = []
    rc = P.default_runner([sys.executable, "-c", "print('[render] 1/9 fr'); print('chatter'); print('WARNING careful'); import sys; sys.exit(3)"],
                          log, tmp_path, echoed.append)
    assert rc == 3
    assert "chatter" in log.read_text() and "[render] 1/9 fr" in log.read_text()
    assert any("[render] 1/9" in e for e in echoed) and any("WARNING careful" in e for e in echoed) and not any("chatter" in e for e in echoed)
