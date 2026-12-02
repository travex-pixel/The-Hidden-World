"""The odometer's big 'moment' roll follows the project's scoreboard config (CONTRACT section 21); Part 1 keeps its rule."""
import json
from pathlib import Path

import pytest

from copycat import audio_drama as AD, audio_profile as AP, sfx as SFX

ROOT = Path(__file__).resolve().parent.parent


def _beats(values, gap=4.0):
    out, t = [], 1.0
    for i, v in enumerate(values):
        b = {"id": f"b{i}", "start": t, "end": t + 2.0, "text": "x"}
        if v is not None:
            b["counter"] = {"years": v}
        out.append(b)
        t += gap
    return out


def _rolls(ev):
    return [(e["beat"], e["big"]) for e in ev if e["name"] == "odometer_roll"]


def test_part1_rule_unchanged_without_config():
    bs = _beats([13, None, 178, 835, 1000, 1000])
    assert _rolls(SFX.plan_events(bs, [])) == [("b0", False), ("b2", False), ("b3", False), ("b4", True), ("b5", False)]
    assert SFX.plan_events(bs, []) == SFX.plan_events(bs, [], odo=None)
    for p in ("naruto-1000y-s1", "naruto-1000y-s2", "naruto-1000y-s3", "naruto-1000y-s4",
              "naruto-sharingan-s1", "naruto-sharingan-s2", "naruto-sharingan-s3", "naruto-sharingan-s4"):
        s = json.loads((ROOT / "copycat" / "projects" / p / "script.json").read_text())
        assert AD.odometer_config(p, s) is None, p           # no moment keys: finished films rebuild identically


def test_moment_years_10000():
    cfg = {"start_years": 7500, "moment_years": 10000}
    bs = _beats([8600, 9470, 10000, None, 10000])
    m = SFX.odometer_moment(bs, cfg)
    assert m == "b2"
    ev = SFX.plan_events(bs, [], odo={"moment": m, "start": 7500})
    assert _rolls(ev) == [("b0", False), ("b1", False), ("b2", True)]       # the restated 10,000 is not a tick
    # a Part 2 segment that starts above 1,000 and never reaches 10,000: ordinary ticks only (the old rule fired on 1,016)
    bs1 = _beats([1016, 1027, 1038])
    assert _rolls(SFX.plan_events(bs1, []))[0] == ("b0", True)
    cfg1 = {"start_years": 1000, "moment_years": 10000}
    assert SFX.odometer_moment(bs1, cfg1) is None
    assert _rolls(SFX.plan_events(bs1, [], odo={"moment": None, "start": 1000})) == [("b0", False), ("b1", False), ("b2", False)]
    assert SFX.odometer_moment(bs, {"start_years": 10000, "moment_years": 10000}) is None


def test_moment_beat_and_null_years():
    bs = _beats([1000, 1120, 1120, 1300])
    cfg = {"start_years": 1000, "moment_years": None, "moment_beat": "b2"}
    m = SFX.odometer_moment(bs, cfg)
    assert m == "b2"
    # b0 repeats the start value (no tick); b2 repeats b1 but is the moment, so it plays the big roll
    assert _rolls(SFX.plan_events(bs, [], odo={"moment": m, "start": 1000})) == [("b1", False), ("b2", True), ("b3", False)]
    assert SFX.odometer_moment(bs, {"start_years": 1000, "moment_years": None}) is None
    with pytest.raises(ValueError):
        SFX.odometer_moment(bs, {"moment_beat": "TODO"})
    with pytest.raises(ValueError):
        SFX.odometer_moment(bs, {"start_years": "TODO", "moment_years": 10000})


def test_counter_pause_follows_the_moment():
    prof = AP.profile_for("naruto")
    ch = [{"id": "b0", "speaker": "NARRATOR", "counter": {"years": 1016}}, {"id": "b1", "speaker": "NARRATOR", "counter": {"years": 10000}},
          {"id": "b2", "speaker": "NARRATOR"}]
    assert AD.beat_pause_ms(ch, 0, prof) == prof["counter_big_pause_ms"]          # Part 1 rule: every counter >= 1,000
    p2 = {**prof, "odo": {"moment": "b1", "start": 7500}}
    assert AD.beat_pause_ms(ch, 0, p2) == prof["counter_pause_ms"]
    assert AD.beat_pause_ms(ch, 1, p2) == prof["counter_big_pause_ms"]
