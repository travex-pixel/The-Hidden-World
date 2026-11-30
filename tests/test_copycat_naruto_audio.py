"""Franchise-aware audio engine + script validator (Naruto series). Fast, no synthesis."""
import json
import numpy as np
import pytest

from copycat import audio_drama as AD, audio_profile as AP, pronunciation as PR, sfx as SFX, music as MUSIC, script_tools as ST, voicecast as VC

SR = AD.SR
NP = AP.profile_for("naruto")


def _beat(i, sp="CLONE", pc="banter", **kw):
    return {"id": f"b{i}", "speaker": sp, "text": f"line {i}", "pause_class": pc, "sfx": [], **kw}


def _chapters():
    return [{"id": "ch1", "numeral": "I", "title": "X", "card_seconds": 3.2, "music": "iruka_warm",
             "music_changes": [{"beat": "b3", "cue": "archive_hushed"}],
             "beats": [_beat(1), _beat(2), _beat(3, "NARRATOR", "turn", stamp={"label": "CANON", "note": "n"}), _beat(4, "NARUTO", "reveal")]}]


def test_black_clover_profile_is_unchanged():
    bc = AP.profile_for("black-clover")
    for pc, rng in AD.PAUSE_CLASSES.items():
        for i in range(30):
            b = {"id": f"x{i}", "pause_class": pc}
            assert AD.pause_for(b) == AD.pause_for(b, bc)
    assert AD.pause_for({"id": "q", "pause_after_ms": 10}, bc) == AD.clamp_pause_ms(10)
    assert AP.profile_for(None)["id"] == "black-clover" and AP.profile_for("unknown")["id"] == "black-clover"


def test_naruto_pause_ranges_are_tight():
    for pc, (lo, hi) in {"banter": (110, 150), "turn": (160, 210), "reveal": (400, 520)}.items():
        for i in range(60):
            assert lo <= AD.pause_for({"id": f"x{i}", "pause_class": pc}, NP) <= hi


def test_clone_runs_overlap_and_card_gap_and_music_changes_and_stamps():
    durs = {f"b{i}": SR for i in (1, 2, 3, 4)}
    tl = AD.build_timeline(_chapters(), durs, prof=NP)
    b = {x["id"]: x for x in tl["beats"]}
    assert b["b1"]["pause_ms"] == -70 and b["b2"]["start"] == pytest.approx(b["b1"]["end"] - 0.07)   # clone vs clone overlap
    assert b["b2"]["pause_ms"] >= 100                       # CLONE -> NARRATOR is a normal banter pause
    assert tl["cards"][0]["end"] - tl["cards"][0]["start"] == pytest.approx(NP["card_gap_s"])
    assert [(s["cue"]) for s in tl["sections"]] == ["iruka_warm", "archive_hushed"]
    assert tl["sections"][1]["start"] == pytest.approx(b["b3"]["start"])
    assert b["b3"]["stamp"]["label"] == "CANON" and "stamp" not in b["b1"]
    assert tl["beats"][0]["start"] == pytest.approx(NP["lead_in_s"] + NP["card_gap_s"])
    gaps = AD.dialogue_gaps(tl)
    assert max(gaps) <= AD.MAX_DIALOGUE_GAP_S


def test_black_clover_timeline_unchanged_without_profile():
    ch = [{"id": "c", "numeral": None, "title": None, "card_seconds": 0, "music": "tension_pulse", "beats": [_beat(1), _beat(2)]}]
    tl = AD.build_timeline(ch, {"b1": SR, "b2": SR})
    assert tl["beats"][0]["start"] == 0.35 and tl["beats"][0]["pause_ms"] >= 160     # no overlap for BC


def test_stamp_event_and_thunk_length():
    ev = SFX.plan_events([{"start": 10.0, "end": 12.0, "sfx": [], "stamp": {"label": "CANON"}}, {"start": 20.0, "end": 21.0, "sfx": []}], [])
    st = [e for e in ev if e["name"] == "stamp_thunk"]
    assert len(st) == 1 and st[0]["start"] == pytest.approx(10.25)
    x = SFX.render("stamp_thunk")
    assert len(x) / SR <= 0.35 and np.isfinite(x).all() and np.abs(x).max() == pytest.approx(1.0)


def test_naruto_music_palette_renders():
    for cue in ("clone_comedy", "iruka_warm", "archive_hushed", "bell_test_taut", "kurama_cavernous"):
        x = MUSIC.render_cue(cue, 5.0, seed=1)
        assert x.shape[1] == 2 and np.isfinite(x).all() and np.abs(x).max() > 0.01


def test_naruto_pronunciation_spoken_only():
    # name respelling is switched off for Naruto (the owner preferred the plain booth reading): text is spoken as written
    f = PR.apply_anime_pronunciation_map
    assert f("Naruto Uzumaki met Kakashi Hatake.", "naruto") == "Naruto Uzumaki met Kakashi Hatake."
    assert f("Mizuki-sensei? Hokage jutsu.", "naruto") == "Mizuki-sensei? Hokage jutsu."
    assert f("Liebe") == "Lee-beh"                            # default set unchanged
    assert PR.build_spoken({"text": "Naruto!", "direction": "[loud]"}, "naruto") == "[loud] Naruto!"


def test_role_fallback_clone_uses_naruto_voice():
    cast = {"NARUTO": {"_id": "n"}, "NARRATOR": {"_id": "x"}}
    assert VC.fish_entry(cast, "CLONE", None, NP["role_fallback"])[0] == "NARUTO"
    assert VC.missing_roles(cast, ["CLONE", "KAKASHI"], NP["role_fallback"]) == ["KAKASHI"]
    assert VC.fish_cast_path("naruto").name == "naruto-cast.json" and VC.fish_cast_path(None).name == "black-clover-cast.json"


# ---- script validator

def _script(**kw):
    s = json.loads((AD.ROOT / "copycat" / "projects" / "naruto-whatif-ep01" / "script.json").read_text())
    s.update(kw)
    return s


def test_naruto_script_validates_and_has_canon_stamps():
    s = _script()
    assert ST.validate(s) == []
    assert 6 <= sum("stamp" in b for c in s["chapters"] for b in c["beats"]) <= 9


def test_validator_targets_override_and_later_speakers():
    s = _script()
    s["targets"] = {"words": [100, 200], "beats": [1, 5], "stamps": [0, 1]}
    P = ST.profile(s)
    assert P["words"] == (100, 200) and P["beats"] == (1, 5)
    assert {"DANZO", "ZABUZA", "HAKU", "KABUTO", "OROCHIMARU", "JIRAIYA"} <= set(P["speaker_subjects"]) | P["speakers"]
    assert "ZABUZA" in P["speaker_subjects"]
    with pytest.raises(ValueError):
        ST.profile(_script(targets={"nonsense": 1}))


def test_validator_rejects_bad_stamp_and_unknown_speaker():
    s = _script()
    b = s["chapters"][0]["beats"][3]
    b["stamp"] = {"label": "FAKE", "note": "x" * 61}
    assert any("bad stamp" in e for e in ST.validate(s))
    s = _script()
    s["chapters"][0]["beats"][1]["speaker"] = "BOB"
    assert any("BOB" in e for e in ST.validate(s))


def test_black_clover_script_still_validates():
    s = json.loads((AD.ROOT / "copycat" / "projects" / "bc-whatif-ep01" / "script.json").read_text())
    assert ST.validate(s) == []


# ---- YEARS TRAINED odometer + join-safe segment mixes

def test_odometer_roll_shapes_and_pitch_rises_with_years():
    n = SFX.render("odometer_roll", years=1)
    assert 0.85 <= len(n) / SR <= 0.95 and np.isfinite(n).all() and np.abs(n).max() == pytest.approx(1.0, abs=1e-3)
    land = int(SFX.ODO_LAND_S * SR)
    assert np.abs(n[land:land + 480]).max() > 3 * np.abs(n[:land - 480]).max()          # the landing click is the loudest event
    assert SFX.odometer_pitch(0) < SFX.odometer_pitch(13) < SFX.odometer_pitch(1000)
    big = SFX.render("odometer_roll", years=1000)
    assert 4.0 <= len(big) / SR <= 4.2 and SFX.ODO_BIG_LAND_S == 1.6 and np.isfinite(big).all()


def test_counter_event_lands_after_speech_and_pause_is_extended():
    ch = [{"id": "c", "numeral": None, "title": None, "card_seconds": 0, "music": "tension_pulse",
           "beats": [_beat(1, "NARRATOR", "turn", counter={"years": 13}), _beat(2, "NARRATOR", "turn"),
                     _beat(3, "NARRATOR", "turn", counter={"years": 1000}), _beat(4, "NARUTO", "turn")]}]
    tl = AD.build_timeline(ch, {f"b{i}": SR for i in (1, 2, 3, 4)}, prof=NP)
    b = {x["id"]: x for x in tl["beats"]}
    assert b["b1"]["pause_ms"] >= 900 and b["b2"]["pause_ms"] < 300 and b["b3"]["pause_ms"] >= 1500
    ev = [e for e in SFX.plan_events(tl["beats"], []) if e["name"] == "odometer_roll"]
    assert [e["beat"] for e in ev] == ["b1", "b3"]
    assert ev[0]["landing"] == pytest.approx(b["b1"]["end"] + 0.25) and ev[0]["start"] == pytest.approx(ev[0]["landing"] - SFX.ODO_LAND_S)
    assert ev[1]["big"] and ev[1]["start"] == pytest.approx(ev[1]["landing"] - SFX.ODO_BIG_LAND_S)
    # a pause too short for the click: land over the last word, quieter
    short = SFX.plan_events([{"id": "x", "start": 1.0, "end": 3.0, "sfx": [], "counter": {"years": 5}}, {"id": "y", "start": 3.1, "end": 4.0, "sfx": []}], [])
    assert short[0]["landing"] < 3.0 and short[0]["rel_db"] < SFX.ODO_REL_DB


def test_black_clover_unaffected_by_counter_and_join_safe_settings():
    bc = AP.profile_for("black-clover")
    assert not bc["join_safe"] and bc["counter_pause_ms"] == 0 and bc["tail_s"] == 2.5
    assert NP["join_safe"] and NP["lead_in_s"] <= 0.35 and NP["music_fade_in_s"] <= 0.15 and NP["end_fade_s"] <= 0.7
    assert not any(e["name"] == "odometer_roll" for e in SFX.plan_events([{"start": 1, "end": 2, "sfx": []}], []))


def test_join_safe_music_starts_and_ends_clean_and_tail_is_not_opened():
    secs = [{"cue": "tension_pulse", "start": 0, "end": 8}]
    x = MUSIC.render_score(secs, 8.0, seed=3, fade_in_s=0.12, end_fade_s=0.65)
    assert np.abs(x[int(0.2 * SR):int(0.3 * SR)]).max() > 0.01 and abs(x[0]).max() < 1e-3
    assert np.abs(x[-int(0.02 * SR):]).max() < 0.02 * np.abs(x).max()
    ch = [{"id": "c", "numeral": None, "title": None, "card_seconds": 0, "music": "tension_pulse", "beats": [_beat(1), _beat(2, pc="turn")]}]
    tl = AD.build_timeline(ch, {"b1": SR, "b2": SR}, prof=NP)
    held = AD.duck_curve(tl, tl["duration"], hold_tail=True)
    opened = AD.duck_curve(tl, tl["duration"], hold_tail=False)
    assert held[-1] < opened[-1] - 3
