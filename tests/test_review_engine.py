"""Independent reliability review, 2026-12-08: the engine calls the scheduler's mux and audio stages rely on.

No ffmpeg, no Fish API, no render: subprocesses and the HTTP layer are replaced.  `xfail(strict=True)` = a real defect.
"""
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from copycat import pipeline as P


# ================================================================================================ mux: the release master
def test_review_a_failed_mux_must_leave_the_accepted_master_intact(tmp_path, monkeypatch):
    from copycat import compositor as C
    monkeypatch.setattr(C, "ROOT", tmp_path)
    audio = tmp_path / "build/copycat/p1/audio/master.wav"
    audio.parent.mkdir(parents=True)
    audio.write_bytes(b"wav")
    picture = tmp_path / "build/copycat/p1/video/picture.mp4"
    picture.parent.mkdir(parents=True)
    picture.write_bytes(b"picture")
    master = tmp_path / "releases/copycat/p1/master.mp4"
    master.parent.mkdir(parents=True)
    master.write_bytes(b"ACCEPTED MASTER " * 64)

    def ffmpeg(cmd, check=False, **kw):
        assert cmd[0] == "ffmpeg" and "-y" in cmd
        Path(cmd[-1]).write_bytes(b"ftyp....partial")                   # what `ffmpeg -y <out>` leaves when it dies half way
        raise subprocess.CalledProcessError(1, cmd)
    monkeypatch.setattr(C, "probe_duration", lambda p: 10.0)
    monkeypatch.setattr(C, "subprocess", SimpleNamespace(run=ffmpeg, CalledProcessError=subprocess.CalledProcessError))
    with pytest.raises(subprocess.CalledProcessError):
        C.mux("p1", picture, 30)
    assert master.read_bytes() == b"ACCEPTED MASTER " * 64


def test_review_compositor_must_not_mux_a_picture_whose_frame_count_is_wrong(tmp_path, monkeypatch):
    from copycat import compositor as C
    muxed = []
    monkeypatch.setattr(C, "CRF", list(C.CRF))
    monkeypatch.setattr(C, "render_project", lambda *a, **k: (tmp_path / "picture.mp4", 1.0, {"fps": 30}, False))
    monkeypatch.setattr(C, "write_srt", lambda pid, edit: None)
    monkeypatch.setattr(C, "mux", lambda *a, **k: muxed.append(a))
    assert C.main(["p1", "--crf", "20", "--mux"]) == 2
    assert muxed == []


# ================================================================================================ money: the cache hit test
def fish(monkeypatch, tmp_path):
    pytest.importorskip("requests")
    from copycat import fish_audio as FA
    calls = []
    monkeypatch.setattr(FA, "CACHE_DIR", tmp_path / "fish")
    (tmp_path / "fish").mkdir()
    monkeypatch.setattr(FA, "model_name", lambda: "m-test")
    monkeypatch.setattr(FA, "api_key", lambda: "not-a-key")              # never read the environment or .env
    monkeypatch.setattr(FA, "validate_clip", lambda p, t: [])
    monkeypatch.setattr(FA.FishClient, "tts_bytes", lambda self, body: calls.append(body["text"]) or b"SYNTHESISED TAKE")   # the API, replaced
    return FA, calls


def test_review_a_transient_ffprobe_failure_must_not_resynthesise_a_cached_clip(tmp_path, monkeypatch):
    FA, calls = fish(monkeypatch, tmp_path)
    c = FA.FishClient(model="m-test", session=object())
    clip = FA.cache_path("b007", FA.cache_key("m-test", "voice1", "Hello there.", 1.0, 0.7))
    clip.write_bytes(b"THE ACCEPTED TAKE")

    def busy(cmd, **kw):
        raise subprocess.TimeoutExpired(cmd, 30)
    monkeypatch.setattr(FA, "subprocess", SimpleNamespace(run=busy, TimeoutExpired=subprocess.TimeoutExpired))
    c.synth("b007", "Hello there.", "voice1")
    assert calls == [] and clip.read_bytes() == b"THE ACCEPTED TAKE"


def test_review_probe_predicts_exactly_what_the_real_client_does_registers_best_of_three(tmp_path, monkeypatch):
    """The probe runs audio_drama's own synth_fish: same beats, same texts, same cache paths, 3 takes for a character shout / whisper,
    nothing for an empty line; a corrupt clip and a changed voice id are misses.  Holds (as long as both run in the same instant)."""
    import numpy as np
    FA, calls = fish(monkeypatch, tmp_path)
    from copycat import audio_drama as AD, registers as RG, voicecast as VC
    monkeypatch.setattr(FA, "ffprobe_duration", lambda p: 1.0 if Path(p).exists() and Path(p).stat().st_size > 4 else 0.0)
    script = {"franchise": "naruto", "registers": True, "chapters": [{"id": "ch1", "beats": [
        {"id": "b001", "speaker": "NARRATOR", "text": "The village slept under a white moon.", "register": "level"},
        {"id": "b002", "speaker": "NARUTO", "text": "I will never give up!", "register": "shout", "direction": "shouting"},
        {"id": "b003", "speaker": "SASUKE", "text": "Be quiet.", "register": "whisper", "direction": "whispering"},
        {"id": "b004", "speaker": "NARUTO", "text": "", "register": "level"}]}]}
    proj = tmp_path / "copycat/projects/p1"
    proj.mkdir(parents=True)
    (proj / "script.json").write_text(json.dumps(script))
    r = P.probe_audio_cache("p1", tmp_path)
    assert r["ok"] and r["engine"] == "fish", r
    assert {u["beat"] for u in r["uncached"]} == {"b001", "b002", "b003"} and r["calls"] == 1 + RG.BEST_OF + RG.BEST_OF

    # the real run (API replaced): it makes exactly the predicted number of calls and fills the cache
    monkeypatch.setattr(AD, "fish_line_48k", lambda *a, **k: (np.zeros(1, np.float32), 1))
    monkeypatch.setattr(AD, "_take_measure", lambda p, t: {})
    monkeypatch.setattr(RG, "choose_take", lambda reg, ms: (0, []))
    prof = RG.profile(AD.AP.profile_for("naruto"))
    fcast = VC.load_fish_cast(VC.fish_cast_path("naruto"))
    AD.synth_fish(script["chapters"], fcast, FA.FishClient(model="m-test", session=object()), True, lambda *a: None, prof)
    assert len(calls) == r["calls"] and sum(len(t) for t in calls) == r["chars"]
    r2 = P.probe_audio_cache("p1", tmp_path)
    assert r2["ok"] and r2["uncached"] == [] and r2["calls"] == 0
    calls.clear()
    AD.synth_fish(script["chapters"], fcast, FA.FishClient(model="m-test", session=object()), True, lambda *a: None, prof)
    assert calls == []                                                   # probe says cached => the real client calls nothing

    victim = sorted((tmp_path / "fish").glob("b001_*.mp3"))[0]
    victim.write_bytes(b"x")                                             # truncated clip
    r3 = P.probe_audio_cache("p1", tmp_path)
    assert [u["beat"] for u in r3["uncached"]] == ["b001"] and r3["calls"] == 1
    assert P._audio_gate(SimpleNamespace(pid="p1", root=tmp_path, script=proj / "script.json", memo={}, probe=None), P.Opts(audio=False), None)

    monkeypatch.setattr(FA, "model_name", lambda: "another-model")       # FISH_MODEL changed: every key moves
    assert P.probe_audio_cache("p1", tmp_path)["calls"] == 1 + 2 * RG.BEST_OF


def test_review_probe_that_cannot_run_closes_the_gate(tmp_path):
    proj = tmp_path / "copycat/projects/p1"
    proj.mkdir(parents=True)
    (proj / "script.json").write_text('{"chapters": [{"id": "c", "beats": [{"id": "b1"}]}]}')      # no speaker: synth_fish cannot walk it
    r = P.probe_audio_cache("p1", tmp_path)
    assert r["ok"] is False and r["error"]
    ctx = SimpleNamespace(pid="p1", root=tmp_path, script=proj / "script.json", memo={}, probe=None)
    assert "may cost money" in P._audio_gate(ctx, P.Opts(audio=False), None)
    assert P._audio_gate(ctx, P.Opts(audio=True), None) is None
