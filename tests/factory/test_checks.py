import pytest
from factory.checks import (
    shot_checks,
    counter_proof,
    spoken_checks,
    config_checks,
    packaging_checks,
)


@pytest.mark.parametrize(
    "code,changes",
    [
        ("C1", dict(id="nr_1245", who=["sasuke"])),
        ("C2", dict(age="infant")),
        ("C3", dict(chin_y=0.8, speaking=True)),
        ("C4", dict(id="sc_0341", duration=6.4, cam_amp=0.3)),
        ("C7", dict(who=["kaguya"])),
        ("C9", dict(living=True, duration=4)),
    ],
)
def test_shot(code, changes):
    assert code in shot_checks(
        dict({"id": "nr_0925", "start": 0}, **changes),
        dict(itachi_alive=True, retired=["kaguya"]),
        [],
    )


def test_reuse():
    still = dict(id="a", start=46, dhash="0000000000000000")
    assert shot_checks(
        still, {}, [dict(still, id="b", start=2, dhash="0000000000000001")]
    ) == ["C5"]
    assert not shot_checks(still, {}, [dict(still, start=1)])


def test_counter():
    assert counter_proof(550000, [225000], [775000], [775000])[1]
    assert not counter_proof(550000, [225000], [775000], [750000])[1]


def test_spoken():
    assert spoken_checks(
        dict(speaker="MINATO", text="The canon breaks."), dict(dead=["minato"])
    ) == ["C7", "C8"]


def test_camera():
    assert config_checks(dict(timebase="absolute", camera_profile="living")) == ["C9"]


def test_packaging():
    chapters = [dict(seconds=s) for s in (0, 12, 22)]
    assert not packaging_checks(
        ["a", "b", "c"], chapters, 35, "Who rang the bell?", [dict(text="THE BELL")]
    )
    assert packaging_checks(
        ["a" * 101, "b", "c"], chapters, 35, "Who rang the bell?", []
    ) == ["C10"]


def test_released_s3_round_trip(tmp_path):
    from factory.release import audit
    from factory.common import PROJECTS, sha

    r = audit(tmp_path)
    assert r["sha256"] == sha(PROJECTS / "naruto-1000y-p4-s3/script.json")
    assert r["seeded"] == {
        "eternal_eye": ["C1"],
        "encoded_hold": ["C4"],
        "caption_over_chin": ["C3"],
    }
    assert r["counter_ok"] and r["released_qa_pass"]
    # s171 -> s180 is 33.1s: valid for the shipped 15s policy but below the new 45s minimum.
    assert r["findings"] == [("C5", "s180")]


def test_reasoned_factory_waiver():
    from factory.checks.waivers import evaluate

    valid = {
        "code": "C7",
        "where": "b014",
        "reason": "The character speaks in the approved dream sequence.",
    }
    assert evaluate(["C7"], "b014", [valid]) == ([], [valid])
    assert evaluate(["C7"], "b015", [valid])[0]
    with pytest.raises(ValueError):
        evaluate(["C7"], "b014", [dict(valid, reason="")])


def test_era_outfit_and_explicit_eye():
    shot = dict(
        id="nr_1245",
        start=0,
        era="shippuden",
        required_era="academy",
        outfit="cloak",
        required_outfit="vest",
        eye="eternal_mangekyo",
        required_eye="rinnegan",
    )
    assert shot_checks(shot, {}, []) == ["C1", "C2"]
