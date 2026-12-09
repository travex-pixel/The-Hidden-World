"""Independent reliability review of copycat.preflight / copycat.handover, 2026-12-08.

A validator must turn a malformed script into FINDINGS; a traceback is a defect (and, through pipeline.run_preflight's
`except Exception: continuing without it`, a silent bypass of the gate).  `xfail(strict=True)` = a real defect; the rest holds.
Same tmp repo layout as tests/test_preflight.py (no network, no audio, no render).
"""
import json

import pytest

from copycat import handover as H
from copycat import preflight as P
from test_preflight import PID, beats_of, codes, find, good_script, put, repo, wj   # noqa: F401  (repo is a fixture)


def B(s, i=0):
    return beats_of(s)[i]


# name, mutation of a clean script, marks
SHAPES = [
    ("beats_null", lambda s: s["chapters"][0].__setitem__("beats", None), ()),
    ("beats_int", lambda s: s["chapters"][0].__setitem__("beats", 5), ()),
    ("chapters_dict", lambda s: s.__setitem__("chapters", {"a": 1}), ()),
    ("chapter_is_a_string", lambda s: s["chapters"].append("ch2"), ()),
    ("chapter_id_list", lambda s: s["chapters"][0].__setitem__("id", ["x"]), ()),
    ("beat_is_a_string", lambda s: beats_of(s).__setitem__(0, "b001"), ()),
    ("text_null", lambda s: B(s).__setitem__("text", None), ()),
    ("text_int", lambda s: B(s).__setitem__("text", 12345), ()),
    ("text_list", lambda s: B(s).__setitem__("text", ["a", "b"]), ()),
    ("text_lone_surrogate", lambda s: B(s).__setitem__("text", "Naruto waits at the edge of the field \ud83d and says nothing at all today"),
     ()),
    ("speaker_null", lambda s: B(s).__setitem__("speaker", None), ()),
    ("speaker_int", lambda s: B(s).__setitem__("speaker", 7), ()),
    ("speaker_list", lambda s: B(s).__setitem__("speaker", ["NARUTO"]), ()),
    ("speaker_missing", lambda s: B(s).pop("speaker"), ()),
    ("franchise_list", lambda s: s.__setitem__("franchise", ["naruto"]), ()),
    ("target_wpm_string", lambda s: s.__setitem__("target_wpm", "fast"), ()),
    ("pause_after_ms_string", lambda s: B(s).__setitem__("pause_after_ms", "long"), ()),
    ("card_seconds_string", lambda s: s["chapters"][0].__setitem__("card_seconds", "two"), ()),
    ("spike_list", lambda s: B(s).__setitem__("spike", [1]), ()),
    # shapes that DO become findings
    ("chapters_empty", lambda s: s.__setitem__("chapters", []), ()),
    ("beats_empty", lambda s: s["chapters"][0].__setitem__("beats", []), ()),
    ("text_empty", lambda s: B(s).__setitem__("text", ""), ()),
    ("id_missing", lambda s: B(s).pop("id"), ()),
    ("id_int", lambda s: B(s).__setitem__("id", 1), ()),
    ("cast_null", lambda s: s.__setitem__("cast", None), ()),
    ("franchise_unknown", lambda s: s.__setitem__("franchise", 5), ()),
    ("visuals_null", lambda s: B(s).__setitem__("visuals", None), ()),
    ("counter_string", lambda s: B(s, 1).__setitem__("counter", "100"), ()),
    ("part_string", lambda s: s.__setitem__("part", "9"), ()),
]


@pytest.mark.parametrize("mutate", [pytest.param(fn, id=name, marks=marks) for name, fn, marks in SHAPES])
def test_review_malformed_script_gives_findings_not_a_traceback(repo, mutate):
    s = good_script()
    mutate(s)
    put(s)
    res = P.run(PID)                                                     # must not raise
    assert res["ok"] is False and res["counts"]["errors"] >= 1
    assert all(str(f.get("fix") or "").strip() and str(f.get("message") or "").strip() for f in res["findings"])


def test_review_valid_unicode_text_is_handled(repo):
    s = good_script()
    B(s)["text"] = "Nàruto stands at the edge of the field ☀ and waits for the 日の出 over the Leaf \U0001F600"
    put(s)
    res = P.run(PID)                                                     # accents, CJK, astral plane: no crash, no VALIDATOR_CRASH
    assert "VALIDATOR_CRASH" not in codes(res)
    assert json.loads(json.dumps(res, ensure_ascii=False))["project"] == PID


@pytest.mark.parametrize("raw", ["[1, 2]", "", "﻿{}", "{", "{}"])
def test_review_unparsable_or_empty_script_files_are_findings(repo, raw):
    (H.PROJECTS / PID).mkdir(parents=True)
    (H.PROJECTS / PID / "script.json").write_text(raw, encoding="utf-8")
    res = P.run(PID)
    assert res["ok"] is False


def test_review_script_with_invalid_utf8_is_a_finding(repo):
    (H.PROJECTS / PID).mkdir(parents=True)
    (H.PROJECTS / PID / "script.json").write_bytes(b"\xff\xfe{}")
    assert codes(P.run(PID), "error") == ["SCRIPT_JSON"]


def test_review_script_json_null_must_not_pass(repo):
    (H.PROJECTS / PID).mkdir(parents=True)
    (H.PROJECTS / PID / "script.json").write_text("null")
    res = P.run(PID)
    assert res["ok"] is False


def test_review_validator_crash_finding_names_the_beat_or_key(repo):
    s = good_script()
    B(s, 3)["sfx"] = None
    put(s)
    res = P.run(PID)
    crash = find(res, "VALIDATOR_CRASH")
    assert crash and codes(res, "error") != ["VALIDATOR_CRASH"] or "b004" in json.dumps(crash)


# ----------------------------------------------------------------------------- waivers
def two_empty_lines():
    s = good_script()
    B(s, 0)["text"] = ""
    B(s, 1)["text"] = ""
    put(s)


def live(res, code):
    return [f["where"].get("beat") for f in res["findings"] if f["code"] == code and not f.get("waived")]


def test_review_a_waiver_for_one_beat_waives_only_that_beat(repo):
    two_empty_lines()
    assert sorted(live(P.run(PID), "TEXT_EMPTY")) == ["b001", "b002"]
    wj(H.PROJECTS / PID / "preflight_waivers.json", {"waivers": [{"code": "TEXT_EMPTY", "where": "b001", "reason": "r", "by": "me", "date": "d"},
                                                                 {"code": "TEXT_EMPTY", "where": "b099", "reason": "r", "by": "me", "date": "d"}]})
    res = P.run(PID)
    assert live(res, "TEXT_EMPTY") == ["b002"] and res["ok"] is False
    assert "WAIVER_UNUSED" in codes(res, "warning")                      # the stale one is reported


def test_review_a_waiver_without_where_must_not_be_a_wildcard(repo):
    two_empty_lines()
    wj(H.PROJECTS / PID / "preflight_waivers.json", {"waivers": [{"code": "TEXT_EMPTY", "beat": "b001", "reason": "r", "by": "me", "date": "d"}]})
    assert "b002" in live(P.run(PID), "TEXT_EMPTY")


def test_review_script_missing_must_not_be_waivable(repo):
    wj(H.PROJECTS / PID / "preflight_waivers.json", [{"code": "SCRIPT_MISSING", "where": "*", "reason": "r", "by": "me", "date": "d"}])
    assert P.run(PID)["ok"] is False


# ----------------------------------------------------------------------------- handover
def test_review_handover_build_keeps_the_curated_story(repo):
    put(good_script())
    H.build(PID)
    doc = json.loads(H.handover_path(PID).read_text())
    doc["story"].update(curated=True, dead=["JIRAIYA: fell at the Rain village"])
    H.handover_path(PID).write_text(json.dumps(doc, indent=1))
    H.build(PID)
    assert json.loads(H.handover_path(PID).read_text())["story"]["dead"] == ["JIRAIYA: fell at the Rain village"]


def test_review_handover_build_must_not_wipe_the_story_of_a_file_with_a_syntax_error(repo):
    put(good_script())
    H.build(PID)
    doc = json.loads(H.handover_path(PID).read_text())
    doc["story"].update(curated=True, dead=["JIRAIYA: fell at the Rain village"])
    H.handover_path(PID).write_text(json.dumps(doc, indent=1).replace('"curated": true', '"curated": true,'))     # hand edit, one comma too many
    try:
        H.build(PID)
    except Exception:                                                    # noqa: BLE001 - refusing loudly would be fine
        pass
    assert "fell at the Rain village" in H.handover_path(PID).read_text()
