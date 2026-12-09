"""copycat.handover: build / check / film on tiny scripts in a temp repo layout (no network, no audio, no render)."""
import json
from pathlib import Path

import pytest

from copycat import handover as H

REAL_ROOT = Path(__file__).resolve().parent.parent


def beat(i, speaker="NARRATOR", text="The sun comes up over the Leaf and the training ground is quiet.", **kw):
    b = {"id": f"b{i:03d}", "speaker": speaker, "text": text, "register": "level", "direction": "", "emotion": "level",
         "pause_class": "banter", "pause_after_ms": 190, "camera": None, "vfx": [], "sfx": [],
         "visuals": [{"subjects": ["naruto"], "location": None, "mood": "quiet", "shot": "wide", "query": "x", "non_canon": False}]}
    b.update(kw)
    return b


def script(pid, beats, part=3, segment=1, **kw):
    s = {"id": pid, "domain": "anime_naruto", "franchise": "naruto", "title": "What If Test", "part": part, "segment": segment,
         "target_wpm": 170, "revision": 2, "cast": {"NARRATOR": {"description": "n"}, "NARUTO": {"description": "n"}},
         "chapters": [{"id": "ch1", "numeral": "I", "title": "T", "card_seconds": 2.0, "music": "shamisen_chase", "beats": beats}]}
    s.update(kw)
    return s


@pytest.fixture()
def repo(tmp_path, monkeypatch):
    (tmp_path / "copycat" / "projects").mkdir(parents=True)
    (tmp_path / "build" / "copycat").mkdir(parents=True)
    (tmp_path / "config").symlink_to(REAL_ROOT / "config")
    monkeypatch.setattr(H, "ROOT", tmp_path)
    monkeypatch.setattr(H, "PROJECTS", tmp_path / "copycat" / "projects")
    monkeypatch.setattr(H, "BUILD", tmp_path / "build" / "copycat")
    monkeypatch.setattr(H, "FILMS", tmp_path / "copycat" / "films")
    return tmp_path


def put(pid, s, start_years=None, extra_cfg=None):
    d = H.PROJECTS / pid
    d.mkdir(parents=True, exist_ok=True)
    (d / "script.json").write_text(json.dumps(s))
    if start_years is not None:
        (d / "shot_overrides.json").write_text(json.dumps({"_config": {"scoreboard": {"start_years": start_years, "label": "YEARS TRAINED", **(extra_cfg or {})}}}))


def codes(fs, sev=None):
    return [f["code"] for f in fs if sev is None or f["severity"] == sev]


def test_parse_and_previous_pid(repo):
    assert H.parse_pid("naruto-1000y-p4-s1") == ("naruto-1000y-p4", 4, 1)
    assert H.parse_pid("naruto-1000y-s3") == ("naruto-1000y", 1, 3)
    assert H.parse_pid("naruto-whatif-ep01") is None
    assert H.previous_pid("film-p3-s2") == "film-p3-s1"
    assert H.previous_pid("film-p3-s1") is None            # no previous part on disk
    put("film-p2-s3", script("film-p2-s3", [beat(1)], part=2, segment=3))
    put("film-p2-s4", script("film-p2-s4", [beat(1)], part=2, segment=4))
    assert H.previous_pid("film-p3-s1") == "film-p2-s4"     # the LAST existing segment of the previous part
    put("film-s4", script("film-s4", [beat(1)], part=1, segment=4))
    assert H.previous_pid("film-p2-s1") == "film-s4"        # part 1 has no pN in its prefix


def test_build_writes_auto_block_and_empty_story_template(repo):
    beats = [beat(1), beat(2, "NARUTO", "I will not quit.", loop_open="vow"), beat(3, counter={"years": 100}),
             beat(4, loop_open=["a", "b"], loop_close="vow"), beat(5, "NARUTO", "Fine then.", counter={"years": 100}), beat(6, text="Last line of the day, and a hook to pick up.")]
    put("film-p3-s1", script("film-p3-s1", beats), start_years=50)
    doc = H.build("film-p3-s1")
    a = doc["auto"]
    assert (a["id"], a["film"], a["part"], a["segment"], a["beats"]) == ("film-p3-s1", "film-p3", 3, 1, 6)
    assert a["counter"] == {"label": "YEARS TRAINED", "start": 50, "end": 100, "ticks": 1, "mode": "up"}   # the repeated 100 is not a tick
    assert a["speakers"] == {"NARRATOR": 4, "NARUTO": 2}
    assert [b["id"] for b in a["last_beats"]] == ["b004", "b005", "b006"] and a["last_beats"][1]["text"] == "Fine then."
    assert a["open_loops"] == ["a", "b"]                                        # vow was closed
    assert a["chapters"] == [{"id": "ch1", "title": "T"}]
    assert len(a["script_hash"]) == 16 and a["duration_source"].startswith("estimate")
    assert doc["story"]["curated"] is False and doc["story"]["dead"] == []
    on_disk = json.loads(H.handover_path("film-p3-s1").read_text())
    assert on_disk == doc and H.handover_path("film-p3-s1").stat().st_size < 4096


def test_build_never_overwrites_curated_story(repo):
    put("film-p3-s1", script("film-p3-s1", [beat(1)]))
    H.build("film-p3-s1")
    p = H.handover_path("film-p3-s1")
    d = json.loads(p.read_text())
    d["story"].update(curated=True, alive=["Naruto: awake"], dead=["Zabuza"], notes="keep me")
    p.write_text(json.dumps(d))
    s = script("film-p3-s1", [beat(1), beat(2, "NARUTO", "A new line changes the hash.")])
    put("film-p3-s1", s)
    again = H.build("film-p3-s1")
    assert again["story"]["notes"] == "keep me" and again["story"]["curated"] is True and again["story"]["alive"] == ["Naruto: awake"]
    assert again["auto"]["beats"] == 2 and again["auto"]["script_hash"] != d["auto"]["script_hash"]


def test_check_counter_start_must_equal_previous_end(repo):
    put("film-p3-s1", script("film-p3-s1", [beat(1, counter={"years": 900})], segment=1), start_years=100)
    put("film-p3-s2", script("film-p3-s2", [beat(1, counter={"years": 1200})], segment=2), start_years=850)
    H.build("film-p3-s1")
    fs, _ = H.check_ex("film-p3-s2")
    bad = [f for f in fs if f["code"] == "HANDOVER_COUNTER_START"]
    assert bad and bad[0]["severity"] == "error" and "850" in bad[0]["message"] and "900" in bad[0]["message"]
    assert "900" in bad[0]["fix"]
    put("film-p3-s2", script("film-p3-s2", [beat(1, counter={"years": 1200})], segment=2), start_years=900)
    fs, _ = H.check_ex("film-p3-s2")
    assert "HANDOVER_COUNTER_START" not in codes(fs) and "HANDOVER_COUNTER_OK" in codes(fs)


def test_check_stale_handover_is_an_error(repo):
    put("film-p3-s1", script("film-p3-s1", [beat(1)]))
    H.build("film-p3-s1")
    assert "HANDOVER_STALE" not in codes(H.check("film-p3-s1"))
    put("film-p3-s1", script("film-p3-s1", [beat(1, text="The line was edited after the handover was built.")]))
    st = [f for f in H.check("film-p3-s1") if f["code"] == "HANDOVER_STALE"]
    assert st and st[0]["severity"] == "error" and "handover build" in st[0]["fix"]


def test_check_previous_handover_stale_and_missing(repo):
    put("film-p3-s1", script("film-p3-s1", [beat(1, counter={"years": 5})]), start_years=0)
    put("film-p3-s2", script("film-p3-s2", [beat(1)], segment=2), start_years=5)
    assert "HANDOVER_PREV_MISSING" in codes(H.check("film-p3-s2"), "warning")
    H.build("film-p3-s1")
    put("film-p3-s1", script("film-p3-s1", [beat(1, counter={"years": 6})]), start_years=0)       # prev changed after its handover
    assert "HANDOVER_PREV_STALE" in codes(H.check("film-p3-s2"), "warning")


def _two_segments(dead_may_speak=None, marker=None):
    put("film-p3-s1", script("film-p3-s1", [beat(1)]), start_years=0)
    H.build("film-p3-s1")
    p = H.handover_path("film-p3-s1")
    d = json.loads(p.read_text())
    d["story"].update(curated=True, dead=["Zabuza: killed on the bridge"], dead_may_speak=dead_may_speak or {})
    p.write_text(json.dumps(d))
    z = beat(2, "ZABUZA", "I told you I would be back, brat.")
    if marker:
        z[marker] = True
    put("film-p3-s2", script("film-p3-s2", [beat(1), z, beat(3, "ZABUZA", "And I meant every word.", **({marker: True} if marker else {}))], segment=2))


def test_dead_speaker_is_an_error_naming_beats(repo):
    _two_segments()
    f = [x for x in H.check("film-p3-s2") if x["code"] == "HANDOVER_DEAD_SPEAKS"]
    assert f and f[0]["severity"] == "error" and f[0]["where"]["beat"] == "b002" and f[0]["where"]["beats"] == ["b002", "b003"]
    assert "ZABUZA" in f[0]["message"] and "I told you" in f[0]["message"] and "flashback" in f[0]["fix"]


@pytest.mark.parametrize("marker", ["flashback", "dream", "flash_forward"])
def test_dead_speaker_with_flashback_marker_is_fine(repo, marker):
    _two_segments(marker=marker)
    assert not [x for x in H.check("film-p3-s2") if x["code"].startswith("HANDOVER_DEAD")]


def test_dead_may_speak_downgrades_to_info_with_reason(repo):
    _two_segments(dead_may_speak={"ZABUZA": "reanimated by Edo Tensei in this segment"})
    f = [x for x in H.check("film-p3-s2") if x["code"].startswith("HANDOVER_DEAD")]
    assert [x["code"] for x in f] == ["HANDOVER_DEAD_EXEMPT"] and f[0]["severity"] == "info" and "Edo Tensei" in f[0]["message"]


def test_unknown_speaker_and_new_speakers(repo):
    put("film-p3-s1", script("film-p3-s1", [beat(1)]))
    H.build("film-p3-s1")
    put("film-p3-s2", script("film-p3-s2", [beat(1), beat(2, "NARUTO", "Hello there, old friend."), beat(3, "NOBODY", "I am not on the colour list.")], segment=2))
    fs = H.check("film-p3-s2")
    unk = [f for f in fs if f["code"] == "HANDOVER_UNKNOWN_SPEAKER"]
    assert unk and unk[0]["severity"] == "error" and "NOBODY" in unk[0]["message"] and unk[0]["where"]["beat"] == "b003"
    new = [f for f in fs if f["code"] == "HANDOVER_NEW_SPEAKER"]
    assert new and "NARUTO" in new[0]["message"] and new[0]["severity"] == "info"


def test_check_without_a_previous_segment_is_skipped_not_passed(repo):
    put("film-p3-s1", script("film-p3-s1", [beat(1)]))
    fs, sk = H.check_ex("film-p3-s1")
    assert not [f for f in fs if f["severity"] == "error"] and sk and "no previous segment" in sk[0]["reason"]


def test_film_page_and_json(repo):
    put("film-p3-s1", script("film-p3-s1", [beat(1), beat(2, "NARUTO", "Start the count.", counter={"years": 10}, loop_open="x")]), start_years=0)
    put("film-p3-s2", script("film-p3-s2", [beat(1), beat(2, "NARUTO", "Last words here, friend.", counter={"years": 30})], segment=2), start_years=10)
    H.build("film-p3-s1")
    H.build("film-p3-s2")
    doc = H.film("film-p3")
    md = (H.FILMS / "film-p3.handover.md").read_text()
    js = json.loads((H.FILMS / "film-p3.handover.json").read_text())
    assert js["film"] == "film-p3" and [s["counter"]["end"] for s in js["segments"]] == [10, 30]
    assert "| film-p3-s2 | 10 | 30 | 1 |" in md and "Cast and voices" in md and "Last words here, friend." in md and "x" in doc["open_loops"]
    assert any(c["speaker"] == "NARUTO" and c["pinned"] for c in js["cast"])


def test_committed_handovers_are_small_and_current():
    """The generated handover.json files shipped with the repo: compact, and matching their scripts (read-only)."""
    seen = 0
    for pid in ("naruto-1000y-p3-s1", "naruto-1000y-p3-s2", "naruto-1000y-p3-s3", "naruto-1000y-p3-s4", "naruto-1000y-p4-s1"):
        p = REAL_ROOT / "copycat/projects" / pid / "handover.json"
        if not p.exists():
            continue
        seen += 1
        assert p.stat().st_size < 4500, pid
        d = json.loads(p.read_text())
        assert d["auto"]["script_hash"] == H.script_hash(json.loads((REAL_ROOT / "copycat/projects" / pid / "script.json").read_text())), pid
        assert set(d["story"]) >= {"curated", "alive", "dead", "changed_from_original", "locations", "promises", "running_jokes"}
    if seen:
        s4 = json.loads((REAL_ROOT / "copycat/projects/naruto-1000y-p3-s4/handover.json").read_text())
        assert s4["story"]["curated"] is True and s4["auto"]["counter"]["end"] == 100000
