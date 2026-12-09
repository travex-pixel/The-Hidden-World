"""copycat.ship: QA freeze repairs, the mapper's repairs.json overlay, the Fish call ceiling, curated metadata protection."""
import json

import pytest

from copycat import fish_audio, mapper, ship


def qa(freezes, gates_ok=False):
    return {"pass": gates_ok, "video": {"freezes": freezes},
            "gates": [{"name": "no frozen video >= 0.7 s", "ok": not freezes, "hard": True},
                      {"name": "soft thing", "ok": False, "hard": False}]}


EDIT = {"shots": [
    {"id": "s163", "start": 620.0, "end": 626.2, "type": "still", "key": "b132#0", "cam_amp": 1.0},
    {"id": "s164", "start": 626.266666, "end": 632.7, "type": "still", "key": "b133#0", "cam_amp": 0.3, "asset_id": "sc_0341"},
    {"id": "s165", "start": 632.7, "end": 640.0, "type": "card"}]}


def test_failing_gates_ignores_soft_gates():
    assert ship.failing_gates(qa([{"start": 627.0, "dur": 0.97}])) == ["no frozen video >= 0.7 s"]


def test_freeze_on_still_climbs_the_cam_ladder():
    new, problems = ship.freeze_repairs(qa([{"start": 627.0, "dur": 0.97}]), EDIT, {})
    assert problems == [] and new["b133#0"]["cam_amp"] == 1.0                 # the S3 s164 case: 0.3 -> 1.0
    new2, _ = ship.freeze_repairs(qa([{"start": 627.0, "dur": 0.8}]), EDIT, new)
    assert new2["b133#0"]["cam_amp"] == 1.3
    new3, _ = ship.freeze_repairs(qa([{"start": 627.0, "dur": 0.8}]), EDIT, {"b133#0": {"cam_amp": 1.6}})
    assert new3 == {"b133#0": {"cam_amp": 1.6}}


def test_freeze_off_a_still_needs_the_editor():
    _, problems = ship.freeze_repairs(qa([{"start": 635.0, "dur": 1.0}]), EDIT, {})
    assert problems and "editor" in problems[0]


def test_mapper_repairs_overlay(tmp_path):
    ov = {"b133#0": {"asset_id": "sc_0341", "cam_amp": 0.3}}
    assert mapper.apply_repairs(tmp_path, ov) is ov                              # no file: untouched (edit.json byte-identical)
    (tmp_path / "repairs.json").write_text(json.dumps({"b133#0": {"cam_amp": 1.0, "_why": "x", "asset_id": "nr_9999"},
                                                       "b200#0": {"cam_amp": 1.3}, "_note": "n"}))
    out = mapper.apply_repairs(tmp_path, ov)
    assert out["b133#0"] == {"asset_id": "sc_0341", "cam_amp": 1.0}              # only REPAIR_KEYS change; the asset stays the editor's
    assert out["b200#0"] == {"cam_amp": 1.3} and ov["b133#0"]["cam_amp"] == 0.3


def test_fish_call_ceiling(tmp_path, monkeypatch):
    monkeypatch.setenv("COPYCAT_FISH_MAX_CALLS", "2")
    monkeypatch.delenv("COPYCAT_FISH_OFFLINE", raising=False)
    c = fish_audio.FishClient.__new__(fish_audio.FishClient)
    c.model, c.cache_dir, c.stats = "m", tmp_path, fish_audio.Stats()
    c.stats.api_calls = 2
    with pytest.raises(fish_audio.FishBudget):
        c.synth("b001", "Hello.", "ref")


def test_packaging_keeps_curated_metadata(tmp_path, monkeypatch):
    from copycat import packaging
    monkeypatch.setattr(packaging, "build", lambda pid: {"titles": ["generic"], "description": "d", "chapters": [], "tags": [], "hashtags": [],
                                                       "pinned_comment": "p", "timestamps_filled": False})
    monkeypatch.setattr(packaging, "render_md", lambda p: "md")
    (tmp_path / "youtube_metadata.json").write_text('{"titles": ["curated"]}')
    packaging.main(["x", "--out", str(tmp_path)])
    assert json.loads((tmp_path / "youtube_metadata.json").read_text())["titles"] == ["curated"]
    assert json.loads((tmp_path / "youtube_metadata.generated.json").read_text())["titles"] == ["generic"]
    packaging.main(["x", "--out", str(tmp_path), "--force"])
    assert json.loads((tmp_path / "youtube_metadata.json").read_text())["titles"] == ["generic"]
