"""Independent reliability review of copycat.pipeline (the production scheduler), 2026-12-08.

Every test builds its project in a tmp "repository root"; stage commands are replaced by a stub runner (no ffmpeg, no render,
no audio, no network).  Tests marked ``xfail(strict=True)`` demonstrate a real defect (the reason says which); the others
document behaviour that holds.  Two harnesses: `Fake` (the three-stage graph of tests/test_pipeline.py) and `Real` (the REAL
`project_stages` graph: audio -> words -> [plan] -> map -> setup -> render -> mux -> qa, with a stub runner that writes each
stage's real output files).
"""
import hashlib
import json
import os
import time
from pathlib import Path

import pytest

from copycat import pipeline as P
from test_pipeline import Fake, clean_root, dead_pid, make_segments, old   # noqa: F401  (clean_root is a fixture)

REAL_ROOT = Path(__file__).resolve().parent.parent
GENERATED = json.dumps({"_config": {"timebase": "absolute"}, "b001#0": {"asset_id": "generated"}})
ALL_CACHED = {"ok": True, "uncached": [], "beats": 2, "chars": 0, "calls": 0, "engine": "fish", "error": None}


def sha(*parts) -> str:
    return hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()[:12]


class Real:
    """The real stage graph of one segment in a tmp root.  The runner writes what each real command writes (CONTRACT paths)."""

    def __init__(self, root: Path, monkeypatch, plan=False):
        from copycat import franchise as F
        self.root, self.calls, self.out, self.fail = root, [], [], {}
        self.probe_result = dict(ALL_CACHED)
        c = self.c = P.Ctx("p1", root)
        c.proj.mkdir(parents=True)
        (c.proj / "script.json").write_text(json.dumps({"franchise": "naruto", "chapters": [{"id": "ch1", "beats": [
            {"id": "b001", "speaker": "NARRATOR", "text": "one"}, {"id": "b002", "speaker": "NARUTO", "text": "two"}]}]}))
        (c.proj / "shot_overrides.json").write_text(GENERATED if plan else json.dumps({"_config": {"timebase": "absolute"}}))
        if plan:
            (c.proj / "plan").mkdir()
            (c.proj / "plan/gen.py").write_text("# reads build/.../audio/timing.json + words.json + script.json, like naruto-1000y-p4-s1/plan/plan_s1.py\n")
        vault = root / F.load("naruto")["vault_dir"] / "vault.json"
        vault.parent.mkdir(parents=True)
        vault.write_text(json.dumps({"assets": []}))
        monkeypatch.setattr(P, "_render_work", self.render_work)       # the real one keys the shots with the compositor (real ROOT only)

    def render_work(self, ctx, S=None):
        e = ctx.proj / "edit.json"
        if not e.exists():
            return {}
        done = (ctx.video / "picture.mp4").exists() and (ctx.video / "picture.mp4").read_text() == sha(e.read_text())
        return dict(segments=2, to_render=0 if done else 2, frames=60, units=0 if done else 60, shots=[], keys=sha(e.read_text()), fps=30, duration=2.0)

    @staticmethod
    def stage_of(argv):
        if argv[1].endswith("gen.py"):
            return "plan"
        return {"copycat.audio_drama": "audio", "copycat.words": "words", "copycat.mapper": "map", "copycat.produce": "setup",
                "copycat.storyboard": "storyboard", "copycat.qa_verify": "qa",
                "copycat.compositor": "mux" if "--mux" in argv else "render"}[argv[2]]

    def runner(self, argv, log, cwd, echo):
        name, c = self.stage_of(argv), self.c
        self.calls.append(name)
        Path(log).write_text(f"{name}: started\n")
        if self.fail.get(name):
            Path(log).write_text(f"{name}: started\nTraceback (most recent call last):\nBoom: {self.fail[name]}\n")
            return 1
        rd = lambda p: p.read_text() if p.exists() else ""            # noqa: E731
        if name == "audio":
            c.audio.mkdir(parents=True, exist_ok=True)
            h = sha(rd(c.proj / "script.json"))
            (c.audio / "timing.json").write_text(json.dumps({"beats": [], "from": h}))
            (c.audio / "loudness.json").write_text(json.dumps({"total_seconds": time.time()}))       # volatile, like the real one
            (c.audio / "master.wav").write_text("WAV" + h)
            (c.proj / "episode1_beats.json").write_text(json.dumps({"beats": [], "from": h}))
        elif name == "words":
            (c.audio / "words.json").write_text(json.dumps({"beats": [], "from": sha(rd(c.audio / "timing.json"))}))
        elif name == "plan":
            (c.proj / "shot_overrides.json").write_text(GENERATED)
        elif name == "map":
            (c.proj / "edit.json").write_text(json.dumps({"from": sha(rd(c.proj / "script.json"), rd(c.audio / "timing.json"), rd(c.proj / "shot_overrides.json"))}))
            (c.build / "mapper_report.json").write_text("{}")
        elif name == "render":
            c.video.mkdir(parents=True, exist_ok=True)
            c.rel.mkdir(parents=True, exist_ok=True)
            (c.video / "picture.mp4").write_text(sha(rd(c.proj / "edit.json")))
            (c.video / "picture_manifest.json").write_text(json.dumps({"segments": []}))
            (c.rel / "captions.srt").write_text("1\n")
        elif name == "mux":
            (c.rel / "master.mp4").write_text("MASTER of " + rd(c.video / "picture.mp4") + rd(c.audio / "master.wav"))
        elif name == "qa":
            (c.rel / "qa_report.json").write_text(json.dumps({"pass": True}))
        return 0

    def pipeline(self, **kw):
        c = P.Ctx("p1", self.root)
        kw.setdefault("preflight", lambda pid, stage=None: {"ok": True})
        return P.Pipeline(c, P.project_stages(c), runner=self.runner, busy=lambda: {}, probe=lambda pid: dict(self.probe_result),
                          out=self.out.append, **kw)

    def statuses(self):
        return {n: S.own for n, S in self.pipeline().evaluate(with_cost=False).items() if n != "storyboard"}

    def text(self):
        return "\n".join(self.out)


@pytest.fixture
def real(tmp_path, monkeypatch):
    return Real(tmp_path, monkeypatch)


@pytest.fixture
def real_plan(tmp_path, monkeypatch):
    return Real(tmp_path, monkeypatch, plan=True)


@pytest.fixture
def fake(tmp_path):
    return Fake(tmp_path)


# ================================================================================================ behaviour that holds
def test_review_real_graph_runs_in_order_then_is_stable_across_plans_and_touches(real_plan):
    r = real_plan
    assert r.pipeline().run() == 0
    assert r.calls == ["audio", "words", "plan", "map", "setup", "render", "mux", "qa"]
    assert set(r.statuses().values()) == {"ok"}
    fp1 = {n: S.fp for n, S in r.pipeline().evaluate().items()}
    fp2 = {n: S.fp for n, S in r.pipeline().evaluate().items()}
    assert fp1 == fp2 and all(fp1.values())                              # two consecutive `plan` calls: identical fingerprints
    for f in list(r.root.rglob("*")):                                    # touch EVERY file (inputs and outputs): same bytes, new mtime
        if f.is_file() and "pipeline" not in f.parts:
            os.utime(f, (time.time() + 999, time.time() + 999))
    assert set(r.statuses().values()) == {"ok"}
    r.calls.clear()
    assert r.pipeline().run() == 0 and r.calls == []                     # the volatile loudness.json is not an input of anything


def test_review_one_line_change_cascades_and_unchanged_outputs_cut_off(real):
    r = real
    r.pipeline().run()
    r.calls.clear()
    s = json.loads((r.c.proj / "script.json").read_text())
    s["chapters"][0]["beats"][0]["text"] = "changed"
    (r.c.proj / "script.json").write_text(json.dumps(s))
    assert r.pipeline().run() == 0
    assert r.calls == ["audio", "words", "map", "setup", "render", "mux", "qa"]


def test_review_money_gate_holds_with_force_from_and_keep_going(fake):
    fake.probe_result.update(uncached=[{"beat": "b041", "chars": 120}], chars=120, calls=1)
    assert fake.pipeline().run(force=True) == 5 and fake.calls == []                       # --force does not bypass the gate
    assert fake.pipeline().run(keep_going=True) == 5 and fake.calls == []                  # --keep-going skips the dependants
    assert "skipped (needs a" in fake.text()
    assert fake.pipeline().run(from_="b", keep_going=True) != 0 and "a" not in fake.calls  # --from never starts the money stage
    fake.probe_result.update(uncached=[], chars=0, calls=0)
    assert fake.pipeline().run() == 0
    fake.calls.clear()
    fake.probe_result.update(uncached=[{"beat": "b041", "chars": 120}], chars=120, calls=1)
    assert fake.pipeline().run(force=True) == 5 and fake.calls == []                       # up to date + --force + uncached: still gated


def test_review_ctrl_c_in_a_stage_releases_the_lock_and_resumes(fake):
    def boom(argv, log, cwd, echo):
        fake.calls.append(argv[0])
        if argv[0] == "b":
            raise KeyboardInterrupt
        return Fake.runner(fake, argv, log, cwd, echo)
    orig, fake.runner = fake.runner, boom
    assert fake.pipeline().run() == 130
    assert not (fake.c.pipe / "run.lock").exists() and not (fake.root / "build/copycat/.pipeline-heavy.lock").exists()
    st = json.loads((fake.c.pipe / "state.json").read_text())
    assert st["stages"]["b"]["status"] == "stale" and "interrupted" in st["stages"]["b"]["detail"]
    fake.runner = orig
    fake.calls.clear()
    assert fake.pipeline().run() == 0 and fake.calls == ["a", "b", "c"][1:]


def test_review_disk_full_while_recording_a_stage_keeps_state_valid(fake, monkeypatch):
    real_write, n = P.atomic_write_json, {"k": 0}

    def flaky(path, data):
        if Path(path).name == "state.json":
            n["k"] += 1
            if n["k"] == 3:                                               # load-recover save, "running" save, then the "ok" record
                raise OSError(28, "No space left on device")
        return real_write(path, data)
    monkeypatch.setattr(P, "atomic_write_json", flaky)
    with pytest.raises(OSError):                                          # a traceback, not a message: see the report
        fake.pipeline().run()
    assert not (fake.c.pipe / "run.lock").exists()                        # the lock is released on the way out
    st = json.loads((fake.c.pipe / "state.json").read_text())             # the previous state is intact (tmp + replace)
    assert st["stages"]["a"]["status"] == "running"
    monkeypatch.setattr(P, "atomic_write_json", real_write)
    fake.calls.clear()
    assert fake.pipeline().run() == 0 and fake.calls == ["a", "b", "c"]   # same pid => "interrupted" => the stage is redone


def test_review_half_written_state_tmp_is_ignored(fake):
    fake.pipeline().run()
    (fake.c.pipe / "state.json.tmp").write_text('{"version": 1, "stages": {"a": {"status": "ok", "fing')     # killed inside atomic_write_json
    fake.calls.clear()
    assert fake.pipeline().run() == 0 and fake.calls == []


def test_review_clean_accepted_then_project_still_reads_up_to_date(real):
    r = real
    r.pipeline().run()
    P.clean("p1", accepted=True, root=r.root, out=[].append, rendering=lambda: {}, gc=lambda p: 0)
    assert not r.c.video.exists() and not (r.c.audio / "master.wav").exists()
    assert set(r.statuses().values()) == {"ok"}
    assert (r.c.rel / "master.mp4").exists()


def test_review_project_id_with_space_reaches_the_stage_as_one_argument(tmp_path):
    c = P.Ctx("my project", tmp_path)
    c.proj.mkdir(parents=True)
    by = {s.name: s for s in P.project_stages(c)}
    assert by["audio"].cmd(c, P.Opts())[3] == "my project"               # argv list, no shell: nothing is split or expanded


# ================================================================================================ 1. destruction of work
def test_review_run_must_not_overwrite_an_accepted_master_of_an_unadopted_project(real):
    r = real
    r.pipeline().run()
    (r.c.pipe / "state.json").unlink()                                   # = a project accepted before the scheduler existed
    (r.c.rel / "master.mp4").write_text("ACCEPTED MASTER")
    assert P.qa_passed(r.c)
    r.calls.clear()
    pl = r.pipeline()
    nxt = pl.next_command(pl.evaluate())
    r.pipeline().run()
    assert (r.c.rel / "master.mp4").read_text() == "ACCEPTED MASTER", f"plan said next: {nxt}; run executed {r.calls}"


def test_review_run_must_not_run_gen_py_over_a_hand_edited_shot_overrides(real_plan):
    r = real_plan
    r.pipeline().run()
    hand = json.dumps({"_config": {"timebase": "absolute"}, "b001#0": {"asset_id": "picked by hand"}})
    (r.c.proj / "shot_overrides.json").write_text(hand)
    S = r.pipeline().evaluate(with_cost=False)["plan"]
    assert S.own == "stale" and "hand-edit conflict" in S.notes          # the conflict IS detected ...
    r.pipeline().run()
    assert (r.c.proj / "shot_overrides.json").read_text() == hand        # ... and then ignored


def test_review_default_clean_must_keep_the_finished_segments_of_an_interrupted_render(clean_root):
    seg = clean_root / "build/copycat/p1/video/seg"
    (clean_root / "build/copycat/p1/video/picture_manifest.json").unlink()   # the render was killed before it wrote a manifest
    out = []
    P.verify("p1", root=clean_root, out=out.append)
    assert "produce clean p1" in "\n".join(out)                              # verify recommends the clean
    P.clean("p1", root=clean_root, out=out.append, rendering=lambda: {})
    assert (seg / "key00.mp4").exists() and (seg / "key01.mp4").exists()


def test_review_default_clean_must_not_gc_everything_when_the_manifest_is_corrupt(clean_root):
    seg = clean_root / "build/copycat/p1/video/seg"
    (clean_root / "build/copycat/p1/video/picture_manifest.json").write_text('{"segments": [{"key": "key00"')
    P.clean("p1", root=clean_root, out=[].append, rendering=lambda: {})
    assert (seg / "key00.mp4").exists()


def test_review_clean_accepted_must_keep_the_cache_of_a_newer_unaccepted_revision(real):
    r = real
    r.pipeline().run()                                                   # rev 1 accepted
    s = json.loads((r.c.proj / "script.json").read_text())
    s["chapters"][0]["beats"][0]["text"] = "rev 2"
    (r.c.proj / "script.json").write_text(json.dumps(s))
    r.fail["mux"] = "disk full"
    assert r.pipeline().run() == 1                                       # rev 2 rendered, mux failed: the release is still rev 1
    assert r.statuses()["render"] == "ok" and r.statuses()["mux"] == "failed"
    P.clean("p1", accepted=True, root=r.root, out=[].append, rendering=lambda: {}, gc=lambda p: 0)
    assert (r.c.video / "picture.mp4").exists()


def test_review_clean_must_reject_a_project_id_that_is_not_one_project(clean_root):
    other = clean_root / "build/copycat/p2/scratch/work.json.tmp"
    other.parent.mkdir(parents=True)
    other.write_text("p2's file")
    old(other)
    P.clean(".", root=clean_root, out=[].append, rendering=lambda: {}, gc=lambda p: 0)
    assert other.exists()


def test_review_unknown_state_version_must_not_be_discarded_silently(fake):
    fake.pipeline().run()
    st = json.loads((fake.c.pipe / "state.json").read_text())
    st["version"] = P.STATE_VERSION + 1
    (fake.c.pipe / "state.json").write_text(json.dumps(st))
    fake.calls.clear()
    fake.out.clear()
    fake.pipeline().run()
    assert fake.calls == [] or "state.json" in fake.text()


# ================================================================================================ 2. money
def test_review_audio_child_must_be_told_to_stay_offline_without_audio_flag(tmp_path):
    c = P.Ctx("p1", tmp_path)
    c.proj.mkdir(parents=True)
    audio = {s.name: s for s in P.project_stages(c)}["audio"]
    assert audio.cmd(c, P.Opts(audio=False)) != audio.cmd(c, P.Opts(audio=True))


# ================================================================================================ 3. wrong "up to date"
def test_review_audio_must_go_stale_when_the_timebase_switch_changes(real):
    r = real
    r.pipeline().run()
    (r.c.proj / "shot_overrides.json").write_text(json.dumps({"_config": {"timebase": "shot", "scoreboard": {"moment_beat": "b002"}}}))
    st = r.statuses()
    assert st["map"] == "stale"                                          # the mapper sees it ...
    assert st["audio"] == "stale"                                        # ... the audio engine, which reads the same switch, does not


def test_review_plan_stage_must_go_stale_when_timing_or_words_change(real_plan):
    r = real_plan
    r.pipeline().run()
    (r.c.audio / "words.json").write_text(json.dumps({"beats": [], "from": "a new alignment"}))
    (r.c.audio / "timing.json").write_text(json.dumps({"beats": [], "from": "a new timing"}))
    assert r.statuses()["plan"] == "stale"


def test_review_run_to_map_must_include_words_when_the_plan_reads_words_json():
    pid = "naruto-1000y-p4-s1"
    plan = REAL_ROOT / "copycat/projects" / pid / "plan/plan_s1.py"
    if not plan.exists():
        pytest.skip("example project not present")
    assert "audio/words.json" in plan.read_text()
    c = P.Ctx(pid)                                                       # read-only: builds the graph, evaluates nothing
    pl = P.Pipeline(c, P.project_stages(c), runner=lambda *a: 1, busy=lambda: {}, out=lambda *_: None)
    assert "words" in pl.select(to="map")


# ================================================================================================ 4. interruption / concurrency
def test_review_empty_lock_file_of_a_starting_run_must_not_be_taken_over(tmp_path):
    lock = tmp_path / "run.lock"
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)             # exactly what the other process has done so far
    try:
        with pytest.raises(P.LockHeld):
            P.FileLock(lock).acquire()
    finally:
        os.close(fd)


# ================================================================================================ 5. messages
def test_review_preflight_errors_in_run_output_carry_code_and_fix(fake):
    finding = {"code": "SPEAKER_NO_VOICE", "severity": "error", "stage": "script", "where": {"beat": "b007"},
               "message": "speaker 'X' cannot be voiced", "rule": "voicecast", "fix": "cast a voice for X"}
    assert fake.pipeline(preflight=lambda pid, stage=None: {"ok": False, "counts": {"errors": 1}, "findings": [finding]}).run() == 3
    assert "cast a voice for X" in fake.text() and "SPEAKER_NO_VOICE" in fake.text()


def test_review_resume_command_keeps_no_preflight(fake):
    fake.fail["b"] = "x"
    assert fake.pipeline(preflight=lambda pid, stage=None: {"ok": False}).run(preflight=False) == 1
    resume = [ln for ln in fake.out if "resume:" in ln][0]
    assert "--no-preflight" in resume


def test_review_a_crashing_preflight_must_not_be_a_pass(fake):
    def boom(pid, stage=None):
        raise TypeError("'NoneType' object is not iterable")
    assert fake.pipeline(preflight=boom).run() != 0
    assert fake.calls == []


# ================================================================================================ film deliverables
def test_review_an_oversized_encode_must_not_replace_the_delivered_film(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "MAX_ENCODE_BYTES", 5)
    c = P.Ctx("g-s1", tmp_path)
    c.rel.mkdir(parents=True)
    (c.rel / "master.mp4").write_bytes(b"M")
    (c.rel / "qa_report.json").write_text(json.dumps({"pass": True}))
    (c.rel / "captions.srt").write_text("1\n")
    c.proj.mkdir(parents=True)
    (c.proj / "edit.json").write_text("{}")
    od = tmp_path / "releases/copycat/g-part1"
    od.mkdir(parents=True)
    (od / "full_movie_1080p.mp4").write_bytes(b"OK")                      # the delivered film, under the limit

    def runner(argv, log, cwd, echo):
        Path(log).write_text("x\n")
        if argv[0] == "ffmpeg":
            Path(argv[-1]).write_bytes(b"E" * 50)                         # what `ffmpeg -y` does
        else:
            for n in ("master.mp4", "captions.srt", "chapters.txt", "join_report.json"):
                (od / n).write_text("j")
        return 0
    fc = P.Ctx("g-film", tmp_path)
    out = []
    pl = P.Pipeline(fc, P.film_stages(fc, ["g-s1"], od), runner=runner, busy=lambda: {}, out=out.append)
    assert pl.run(to="encode", preflight=False) == 1 and "delivery limit" in "\n".join(out)
    assert (od / "full_movie_1080p.mp4").read_bytes() == b"OK"


def test_review_qa_must_go_stale_when_the_whitelist_changes(real):
    r = real
    r.pipeline().run()
    (r.c.proj / "whitelist.json").write_text(json.dumps({"assets": {"n_0001": {"max_uses": 0}}}))
    st = r.statuses()
    assert st["map"] == "stale" and st["qa"] == "stale"
