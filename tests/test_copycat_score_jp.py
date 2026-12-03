"""Part 3 score (copycat/score_jp.py) and sound design (copycat/sound_design.py)."""
import hashlib
import math

import numpy as np
import pytest

from copycat import music as MUSIC, score_jp as J, sound_design as SD, sfx as SFX, script_tools as ST

SR = 48000
NEW = {"shakuhachi_mist", "koto_grief", "shamisen_chase", "taiko_war", "temple_dread", "festival_triumph", "silence"}


def _h(x):
    return hashlib.sha256(np.round(np.asarray(x) * 32767).astype(np.int32).tobytes()).hexdigest()[:16]


def test_cue_names_are_the_writers_keys_everywhere():
    assert set(J.CUES) == NEW
    assert ST.JP_MUSIC == NEW and ST.MUSIC_HITS == {"drop", "slam"}
    assert not NEW & set(MUSIC.CUES)                       # no clash with the old palette


def test_old_cues_render_exactly_as_before():
    secs = [{"cue": "tension_pulse", "start": 0, "end": 5}, {"cue": "kurama_cavernous", "start": 5, "end": 9},
            {"cue": "clone_comedy", "start": 9, "end": 12}]
    assert _h(MUSIC.render_score(secs, 12.0, seed=5)) == "aabdab041beae5be"      # hashes taken before score_jp existed
    assert _h(MUSIC.render_cue("iruka_warm", 4.0, seed=2)) == "eded3f4c4272a9aa"


@pytest.mark.parametrize("cue", sorted(NEW - {"silence"}))
def test_new_cue_is_deterministic_and_sane(cue):
    a = MUSIC.render_cue(cue, 3.0, seed=4)
    b = MUSIC.render_cue(cue, 3.0, seed=4)
    assert np.array_equal(a, b)
    assert a.shape == (int(3.0 * SR) + int(J.TAIL_S * SR), 2) and np.isfinite(a).all()
    assert not np.array_equal(a, MUSIC.render_cue(cue, 3.0, seed=5))
    x = MUSIC.render_score([{"cue": cue, "start": 0, "end": 6}], 6.0, seed=1)
    k = J.kweighted_db(x[int(1.5 * SR):int(4 * SR)])
    assert abs(k - (J.REF_K_DB + J.CUES[cue]["trim_db"])) < 3.0          # levelled (fades excluded loosely)
    assert np.abs(x).max() < 0.9


@pytest.mark.parametrize("cue", sorted(NEW - {"silence"}))
def test_every_written_note_is_in_the_cue_mode(cue):
    pcs = J.pitch_classes(cue)
    assert len(pcs) == 5
    for seed in range(6):
        notes = J.melodic_notes(J.plan_cue(cue, 70.0, seed))
        assert notes and all(m % 12 in pcs for m in notes), (cue, seed)


def test_modes_are_the_japanese_pentatonics():
    assert J.MODES["in"] == (0, 1, 5, 7, 10) and J.MODES["miyako"] == (0, 1, 5, 7, 8) and J.MODES["yo"] == (0, 2, 5, 7, 9)
    assert J.pitch_classes("koto_grief") == {9, 10, 2, 4, 5}                   # A Bb D E F
    assert J.pitch_classes("festival_triumph") == {7, 9, 0, 2, 4}              # G A C D E


def test_drums_are_tuned_to_tonic_or_fifth():
    for cue in NEW - {"silence"}:
        t = J.PC[J.CUES[cue]["tonic"]]
        for kind in J.DRUMS:
            m = 69 + 12 * math.log2(J.drum_pitch(cue, kind) / 440)
            assert abs(m - round(m)) < 1e-6 and (round(m) - t) % 12 in (0, 7)


def test_plucked_string_is_in_tune():
    rng = np.random.default_rng(0)
    for kind, m in (("koto", 57), ("koto", 81), ("shamisen", 52)):
        x = J.string_note(kind, m, 0.7, rng, 1.0)
        f = np.fft.rfftfreq(len(x), 1 / SR); X = np.abs(np.fft.rfft(x * np.hanning(len(x))))
        band = (f > J.hz(m) * 0.8) & (f < J.hz(m) * 1.2)
        got = f[band][np.argmax(X[band])]
        assert abs(1200 * math.log2(got / J.hz(m))) < 6


def test_silence_cue_and_crossfade():
    assert not J.render_cue("silence", 2.0).any()
    x = MUSIC.render_score([{"cue": "taiko_war", "start": 0, "end": 6}, {"cue": "silence", "start": 6, "end": 12}], 12.0, seed=2)
    assert np.isfinite(x).all() and np.abs(x[:int(4 * SR)]).max() > 0.01
    assert np.abs(x[int(7.1 * SR):]).max() < 1e-6


def _tl():
    beats = [{"id": "b1", "start": 1.0, "end": 3.0, "counter": {"years": 10}},
             {"id": "b2", "start": 4.0, "end": 5.0},
             {"id": "b3", "start": 6.0, "end": 7.0, "counter": {"years": 1000, "flip": {"label": "X", "mode": "down"}}},
             {"id": "b4", "start": 8.6, "end": 9.5, "counter": {"years": 999}},
             {"id": "b5", "start": 11.5, "end": 12.5}]
    for b in beats:
        b.update(speaker="NARRATOR", sfx=[])
    return beats


def test_sound_design_plan_ticks_flip_moment_drop_slam_cards():
    beats = _tl()
    ev = SFX.plan_events(beats, [0.2], odo={"moment": "b4", "start": 0, "moment_after": SD.MOMENT_AFTER_S})
    rolls = {e["beat"]: e for e in ev if e["name"] == "odometer_roll"}
    assert rolls["b4"]["landing"] == pytest.approx(9.5 + SD.MOMENT_AFTER_S)
    assert rolls["b1"]["landing"] == pytest.approx(3.0 + SFX.ODO_AFTER_S)
    sd, gates = SD.plan(beats, ev, [0.2], {"b2": "drop", "b5": "slam"})
    kinds = {e["beat"]: e["name"] for e in sd if e.get("beat") and e["name"] != "slam"}
    assert kinds == {"b1": "tick", "b3": "flip", "b4": "moment"}
    risers = sorted(e["start"] + e["dur"] for e in sd if e["name"] == "riser")
    assert risers[0] == pytest.approx(rolls["b1"]["landing"])                      # the riser ends on the tick
    assert risers[-1] == pytest.approx(rolls["b4"]["landing"] - SD.HUSH_S)          # ... and into the hush for the moment
    assert all(0.8 <= e["dur"] <= 1.2 for e in sd if e["name"] == "riser")
    assert [e["start"] for e in sd if e["name"] == "slam"] == [11.5]
    assert {e["name"] for e in sd} >= {"card_whoosh", "card_hit"}
    assert ("drop", 4.0, 5.0) in gates and any(k == "hush" for k, *_ in gates)
    assert all(e["name"] not in ("odometer_roll", "card_boom") for e in SD.strip(ev))
    g = SD.music_gain(gates, 14.0)
    assert g[int(4.5 * SR)] == 0.0 and g[int(5.5 * SR)] == pytest.approx(1.0) and g[int(3.9 * SR)] == pytest.approx(1.0)
    land = rolls["b4"]["landing"]
    assert g[int((land - 0.25) * SR)] < SFX.db(-30) and g[int((land + 0.4) * SR)] == pytest.approx(1.0)
    bus = SD.render(sd, 14.0, 0.5, seed=1, speech=[(b["start"], b["end"]) for b in beats])
    assert np.isfinite(bus).all() and np.abs(bus).max() <= 0.5 * SFX.db(-2.5) * 1.5
    hush = bus[int((land - SD.HUSH_S + 0.02) * SR):int((land - 0.01) * SR)]
    assert np.abs(hush).max() < 1e-3                                              # the half second before the moment is empty


def test_plan_events_unchanged_without_moment_after():
    beats = _tl()
    a = SFX.plan_events(beats, [0.2], odo={"moment": "b4", "start": 0})
    assert [e for e in a if e["name"] == "odometer_roll"][-1]["landing"] == pytest.approx(9.5 + SFX.ODO_AFTER_S)


def test_spectral_duck_only_touches_speech():
    rng = np.random.default_rng(1)
    x = (rng.standard_normal((4 * SR, 2)) * 0.05).astype(np.float32)
    assert SD.spectral_duck(x, [], {}) is x
    y = SD.spectral_duck(x, [{"id": "b", "start": 2.0, "end": 3.0}], {"b": "whisper"})
    assert np.allclose(y[: int(1.5 * SR)], x[: int(1.5 * SR)], atol=1e-4)
    seg = slice(int(2.2 * SR), int(2.9 * SR))
    pres = lambda z: float((SFX.bp(z[seg], 1800, 4000) ** 2).mean())
    assert 10 * math.log10(pres(y) / pres(x)) < -5


def test_beast_flag_and_deeper_register_ducks():
    assert SD.enabled({"beast": True}) and not SD.enabled({}) and not SD.enabled({"beast": "yes"})
    d = dict((r, x[2]) for r, x in zip(("whisper", "low"), SD.duck_dips([{"id": "w", "start": 1, "end": 2}, {"id": "l", "start": 3, "end": 4}],
                                                                         {"w": "whisper", "l": "low"})))
    assert d == {"whisper": 9.0, "low": 5.0}


def test_flip_at_an_unchanged_value_still_gets_its_event():
    beats = [{"id": "a", "start": 0.0, "end": 1.0, "counter": {"years": 1000}, "sfx": []},
             {"id": "f", "start": 2.0, "end": 3.0, "counter": {"years": 1000, "flip": {"label": "X"}}, "sfx": []},
             {"id": "r", "start": 4.0, "end": 5.0, "counter": {"years": 1000}, "sfx": []}]
    ev = SFX.plan_events(beats, [], odo={"moment": None, "start": 0})
    assert [e["beat"] for e in ev if e["name"] == "odometer_roll"] == ["a", "f"]
