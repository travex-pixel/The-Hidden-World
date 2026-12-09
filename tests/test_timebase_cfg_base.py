"""The timebase switch reads plan/cfg_base.json when shot_overrides.json does not exist yet (voicing before the first gen.py)."""
import json

from copycat.timebase_switch import project_timebase


def _proj(tmp_path, files):
    p = tmp_path / "copycat/projects/x"
    for name, data in files.items():
        f = p / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(data))
    return tmp_path


def test_cfg_base_before_gen(tmp_path):
    root = _proj(tmp_path, {"plan/cfg_base.json": {"_config": {"timebase": "shot"}}})
    assert project_timebase("x", root) == "shot"


def test_overrides_win_and_default_is_absolute(tmp_path):
    root = _proj(tmp_path, {"plan/cfg_base.json": {"_config": {"timebase": "shot"}},
                            "shot_overrides.json": {"_config": {"timebase": "absolute"}}})
    assert project_timebase("x", root) == "absolute"
    assert project_timebase("y", root) == "absolute"
