"""Part 2 voice registers: mapping, checker, best-of-three choice, and 'registers off = Part 1 behaviour'. No network."""
import copy
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest

from copycat import audio_drama as AD, audio_profile as AP, registers as RG, voicecast as VC

ROOT = Path(__file__).resolve().parent.parent
CAST = json.loads((ROOT / "config" / "naruto-cast.json").read_text())["cast"]
PINNED = {"NARRATOR": "1d52151a55eb4878a997bd06e816b5f6", "NARUTO": "c658e20af0364df6b73bdcef998b6a8b",
          "CLONE": "c658e20af0364df6b73bdcef998b6a8b", "IRUKA": "a7c4015df2164ef58c1e2d09841fd9b3",
          "MIZUKI": "447a128641e5439f9cde00dcb834218d", "HIRUZEN": "9b81059ed90444c2b747433f38b78e69",
          "KAKASHI": "6fb91544d42b4d57a5b408c398459237", "SASUKE": "e5feefedc15f416caca37523c949e6c5",
          "SAKURA": "1c8f6398d0314aad9e568ed188d67db6", "KURAMA": "70f2d129460b445d8ec5abb8d906e640",
          "ITACHI": "2290527a188e4b7fa50e0d0b60368bfe"}


# ----------------------------------------------------------------------------- mapping

def test_owner_picks_untouched():
    for role, vid in PINNED.items():
        e = CAST[role]
        assert e["_id"] == vid and e["pinned"], role
        assert e["speed"] == 1.0 and e["temperature"] == 0.7, role
    assert CAST["NARRATOR"]["post_fx"] == ""


def test_mapping_is_deterministic_and_in_range():
    for role in ("NARRATOR", "NARUTO", "SASUKE", "KAKASHI", "KURAMA", "ITACHI", "JIRAIYA", "HIRUZEN", "IRUKA"):
        for reg in RG.REGISTERS:
            b = {"id": "x", "text": "Hello there.", "register": reg, "direction": "[shouting]"}
            a1, a2 = RG.perform(b, role, CAST[role]), RG.perform(copy.deepcopy(b), role, CAST[role])
            assert a1 == a2
            assert RG.PACE_MIN <= a1["speed"] <= RG.PACE_MAX <= 1.08
            assert abs(a1["gain_db"]) <= 4.0
            if role == "NARRATOR":
                assert a1["temperature"] == 0.7 and a1["register"] in RG.NARRATOR_REGISTERS
            else:
                assert 0.7 <= a1["temperature"] <= 1.0


def test_narrator_ignores_writer_cue_and_folds_registers():
    ent = CAST["NARRATOR"]
    p = RG.perform({"text": "x", "register": "shout", "direction": "[laughing]"}, "NARRATOR", ent)
    assert p["register"] == "drive" and p["cue"] == RG.NARRATOR["drive"]["cue"] and p["temperature"] == 0.7
    assert RG.perform({"text": "x", "register": "whisper"}, "NARRATOR", ent)["register"] == "low"
    # a role override can never lift the narrator's temperature
    ent2 = {**ent, "registers": {"low": {"temperature": 1.0, "pace": 1.5, "gain_db": -9}}}
    p = RG.perform({"text": "x", "register": "low"}, "NARRATOR", ent2)
    assert p["temperature"] == 0.7 and p["speed"] == 1.08 and p["gain_db"] == -4.0


def test_character_cue_choice():
    ent = CAST["NARUTO"]
    # deliberate non-speech cue wins
    assert RG.perform({"text": "x", "register": "break", "direction": "[laughing]"}, "NARUTO", ent)["cue"] == "laughing"
    # a verified cue that fits the register is kept
    assert RG.perform({"text": "x", "register": "shout", "direction": "[angry]"}, "NARUTO", ent)["cue"] == "angry"
    # a cue that contradicts the register (or is not verified) falls back to the register cue
    assert RG.perform({"text": "x", "register": "whisper", "direction": "[shouting]"}, "NARUTO", ent)["cue"] == RG.TABLE["whisper"]["cue"]
    assert RG.perform({"text": "x", "register": "drive", "direction": "[over his shoulder]"}, "NARUTO", ent)["cue"] == RG.TABLE["drive"]["cue"]
    assert RG.spoken({"cue": ""}, "Hi.") == "Hi." and RG.spoken({"cue": "softly"}, "Hi.") == "[softly] Hi."


def test_role_overrides_from_cast():
    ent = {"speed": 1.0, "registers": {"max_pace": 1.0, "whisper": {"gain_db": -2.5, "cue": "softly"}}}
    p = RG.perform({"text": "x", "register": "drive"}, "HIRUZEN", ent)
    assert p["speed"] == 1.0
    w = RG.perform({"text": "x", "register": "whisper"}, "KURAMA", ent)
    assert w["gain_db"] == -2.5 and w["cue"] == "softly"
    for role, e in CAST.items():          # every override block in the cast file is well-formed
        for k, v in (e.get("registers") or {}).items():
            assert k == "max_pace" or (k in RG.REGISTERS and set(v) <= {"cue", "pace", "temperature", "gain_db"}), (role, k)
            if k != "max_pace" and "cue" in v:
                assert v["cue"] in RG.VERIFIED_CUES or v["cue"] == ""


def test_pause_adjust():
    bs = [{"register": "level"}, {"register": "whisper"}, {"register": "level"}, {"register": "shout"}]
    assert RG.pause_adjust(bs, 0, 200) == 200 + RG.PAUSES["whisper_before_ms"]
    assert RG.pause_adjust(bs, 1, 200) == 200 + RG.PAUSES["whisper_after_ms"]
    assert RG.pause_adjust(bs, 2, 200) == 200 + RG.PAUSES["shout_before_ms"]
    assert RG.pause_adjust(bs, 2, 120, min_ms=100) == 100
    assert RG.pause_adjust(bs, 0, 1500) == 1500           # long counter pauses are never extended
    assert RG.pause_adjust(bs, 0, -70) == -70             # overlaps untouched


def test_best_of_selection_and_cap():
    chapters = [{"id": "c1", "beats": [{"id": f"b{i}", "speaker": "NARUTO" if i % 2 else "NARRATOR", "text": "Hey!",
                                        "register": ["shout", "whisper", "break", "level"][i % 4]} for i in range(400)]}]
    ids = RG.best_of_ids(chapters, lambda b, c: b["speaker"])
    assert len(ids) == RG.BEST_OF_CAP
    assert all(int(i[1:]) % 2 == 1 for i in ids)       # characters only
    assert RG.take_id("b7", 0) == "b7" and RG.take_id("b7", 2) == "b7~t2"


def _m(**kw):
    base = {"act": 3.0, "loud_db": -20.0, "f0": 200.0, "range_st": 8.0, "voiced": 0.5, "jitter": 0.01, "gap": 0.2, "wpm": 150, "clip": False}
    return {**base, **kw}


def test_choose_take():
    shout = [_m(), _m(loud_db=-16, f0=240), _m(loud_db=-18)]
    assert RG.choose_take("shout", shout)[0] == 1
    assert RG.choose_take("shout", shout) == RG.choose_take("shout", copy.deepcopy(shout))
    whisper = [_m(), _m(loud_db=-26, voiced=0.3), _m(loud_db=-23)]
    assert RG.choose_take("whisper", whisper)[0] == 1
    brk = [_m(range_st=14, act=6.0), _m(range_st=10), _m(range_st=9)]   # take 0 looks broken (twice as long)
    assert RG.choose_take("break", brk)[0] == 1
    assert RG.choose_take("break", [_m(), _m(), _m()])[0] == 0          # ties keep the first take


# ----------------------------------------------------------------------------- checker

def _script(n_ch=3):
    pat = [("level", "NARRATOR", "[steady]"), ("low", "NARRATOR", "[hushed]"), ("whisper", "NARUTO", "[whispering]"),
           ("shout", "NARUTO", "[shouting]"), ("level", "SASUKE", ""), ("drive", "NARRATOR", "[fast]"),
           ("break", "NARUTO", "[crying]"), ("low", "KAKASHI", "[softly]"), ("whisper", "ITACHI", ""), ("break", "SASUKE", "")]
    chs = []
    for c in range(n_ch):
        chs.append({"id": f"ch{c + 1}", "beats": [{"id": f"c{c}b{i}", "speaker": sp, "text": "Words here.", "register": r, "direction": d}
                                                   for i, (r, sp, d) in enumerate(pat)]})
    return {"registers": True, "chapters": chs}


def test_checker_passes_good_script():
    errs, st = RG.check(_script())
    assert errs == [], errs
    assert st["per_register"]["whisper"] == 6 and st["per_register"]["break"] == 6


@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s["chapters"][0]["beats"][0].pop("register"), "without a valid register"),
    (lambda s: s["chapters"][0]["beats"][0].update(register="shout"), "narrator outside"),
    (lambda s: [b.update(register="level", direction="") for b in s["chapters"][1]["beats"][3:6]], "three in a row"),
    (lambda s: [s["chapters"][2]["beats"][i].update(register="drive", direction="") for i in (1, 2)], "whisper/low"),
    (lambda s: [s["chapters"][0]["beats"][i].update(register=r, direction="") for i, r in ((3, "level"), (6, "drive"))], "shout/break"),
    (lambda s: s["chapters"][1]["beats"][2].update(register="low"), "whisper: 5"),
    (lambda s: [b.update(direction="[sigh]") for c in s["chapters"] for b in c["beats"][:3]], "non-speech"),
    (lambda s: s["chapters"][0]["beats"][2].update(direction="[shouting]"), "contradicts"),
    (lambda s: s.pop("registers"), "registers"),
])
def test_checker_rules(mutate, needle):
    s = _script()
    mutate(s)
    errs, _ = RG.check(s)
    assert any(needle in e for e in errs), errs


def test_checker_needs_a_calm_run():
    s = _script(1)
    regs = ["level", "low", "shout", "whisper", "drive", "low", "break", "whisper", "shout", "break"]
    for b, r in zip(s["chapters"][0]["beats"], regs):
        b.update(register=r, direction="", speaker="NARUTO")
    errs, st = RG.check(s)
    assert st["chapters"][0]["calm_run"] == 2 and any("sustained quiet" in e for e in errs)


def test_check_cli_missing_project():
    assert RG.check_project("no-such-project-xyz", out=lambda *a: None) == 2


# ----------------------------------------------------------------------------- registers off = Part 1 behaviour

def test_profile_flag_is_opt_in():
    for f in ("naruto", "black-clover"):
        assert "registers" not in AP.profile_for(f)
    assert not RG.enabled({"chapters": []}) and not RG.enabled({"registers": "yes"}) and RG.enabled({"registers": True})
    prof = AP.profile_for("naruto")
    rp = RG.profile(prof)
    assert rp["registers"] and "registers" not in prof and rp["loud_i"] == prof["loud_i"] and rp["loud_tp"] == prof["loud_tp"]


def test_register_field_ignored_when_off():
    prof = AP.profile_for("naruto")
    s = _script(1)
    plain = copy.deepcopy(s)
    for b in plain["chapters"][0]["beats"]:
        b.pop("register")
    for i in range(len(s["chapters"][0]["beats"])):
        assert AD.beat_pause_ms(s["chapters"][0]["beats"], i, prof) == AD.beat_pause_ms(plain["chapters"][0]["beats"], i, prof)
    dur = {b["id"]: 48000 for b in s["chapters"][0]["beats"]}
    assert AD.build_timeline(s["chapters"], dur, prof=prof) == AD.build_timeline(plain["chapters"], dur, prof=prof)
    on = AD.build_timeline(s["chapters"], dur, prof=RG.profile(prof))
    assert on["duration"] > AD.build_timeline(s["chapters"], dur, prof=prof)["duration"]     # whisper breaths


class FakeClient:
    model = "s2.1-pro-free"

    def __init__(self, mp3):
        self.mp3, self.calls = mp3, []

    def synth(self, beat_id, spoken, ref, speed=1.0, temperature=0.7, voice_label=None, use_cache=True, validate=True, extra=None):
        self.calls.append((beat_id, spoken, ref, speed, temperature, extra))
        out = self.mp3.with_name(f"{beat_id}.mp3")
        if not out.exists():
            out.write_bytes(self.mp3.read_bytes())
        return out


@pytest.fixture()
def tone_mp3(tmp_path):
    p = tmp_path / "tone.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=180:duration=1.2", "-ac", "1", "-ar", "44100", str(p)], check=True)
    return p


def test_synth_requests_identical_when_off(tone_mp3):
    prof = AP.profile_for("naruto")
    fcast = VC.load_fish_cast(VC.fish_cast_path("naruto"))
    s = _script(1)
    plain = copy.deepcopy(s)
    for b in plain["chapters"][0]["beats"]:
        b.pop("register")
    c1, c2 = FakeClient(tone_mp3), FakeClient(tone_mp3)
    AD.synth_fish(s["chapters"], fcast, c1, True, lambda *a: None, prof)
    AD.synth_fish(plain["chapters"], fcast, c2, True, lambda *a: None, prof)
    assert c1.calls == c2.calls and len(c1.calls) == 10
    # registers on: register settings, three takes for character whisper/shout/break, narrator at 0.7
    c3 = FakeClient(tone_mp3)
    _lines, meta = AD.synth_fish(s["chapters"], fcast, c3, True, lambda *a: None, RG.profile(prof))
    payoff = [b for b in s["chapters"][0]["beats"] if b["speaker"] != "NARRATOR" and b["register"] in RG.PAYOFF]
    assert len(c3.calls) == 10 + 2 * len(payoff)
    for bid, spoken, ref, speed, temp, extra in c3.calls:
        b = next(x for x in s["chapters"][0]["beats"] if x["id"] == bid.split("~")[0])
        if b["speaker"] == "NARRATOR":
            assert temp == 0.7 and ref == PINNED["NARRATOR"]
        assert extra is None
    assert all("best_of" in meta[b["id"]] for b in payoff)
