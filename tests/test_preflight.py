"""copycat.preflight: every finding family on tiny scripts in a temp repo layout (no network, no audio, no render)."""
import copy
import json
from pathlib import Path

import pytest

from copycat import handover as H
from copycat import preflight as P

REAL_ROOT = Path(__file__).resolve().parent.parent
PID = "naruto-1000y-p9-s1"
LONG = ["Naruto stands at the edge of the training ground and waits for the sun to rise over the Leaf.",
        "Behind him the village is still asleep, and every window along the main road is dark and quiet.",
        "The clones line up one after another, and each of them already knows what the day will cost him.",
        "A cold wind comes down from the Hokage mountain and carries the smell of wet stone across the field."]
CAMS = ["pan_lr", "slow_push_in", "pan_rl", "slow_pull_out", "drift_up"]
TARGETS = {"words": [0, 99999], "beats": [1, 999], "stamps": [0, 0], "sfx": [0, 99], "narr_share": [0, 1], "dirs": [0, 1], "punch": 99, "reveals": 99,
           "narr_min": 20, "min_chars": 4}


def beat(i, speaker="NARRATOR", text=None, **kw):
    b = {"id": f"b{i:03d}", "speaker": speaker, "text": text or LONG[i % len(LONG)], "register": "level", "direction": "", "emotion": "level",
         "pause_class": "banter", "pause_after_ms": 190, "camera": CAMS[i % len(CAMS)], "vfx": [], "sfx": [],
         "visuals": [{"subjects": ["naruto"], "location": None, "mood": "emotional", "shot": "wide", "query": "x", "non_canon": False}]}
    b.update(kw)
    return b


def good_script(pid=PID, n=6, **kw):
    beats = [beat(i + 1) for i in range(n)]
    beats[2] = beat(3, "NARUTO", "I can do this all day, and I mean it.")
    s = {"id": pid, "domain": "anime_naruto", "franchise": "naruto", "title": "What If Test", "part": 9, "segment": 1, "registers": False, "beast": False,
         "target_wpm": 170, "targets": copy.deepcopy(TARGETS), "revision": 2,
         "cast": {"NARRATOR": {"description": "n"}, "NARUTO": {"description": "n"}},
         "chapters": [{"id": "ch1", "numeral": "I", "title": "T", "card_seconds": 2.0, "music": "shamisen_chase", "beats": beats}]}
    s.update(kw)
    return s


@pytest.fixture()
def repo(tmp_path, monkeypatch):
    (tmp_path / "copycat" / "projects").mkdir(parents=True)
    (tmp_path / "build" / "copycat").mkdir(parents=True)
    (tmp_path / "config").symlink_to(REAL_ROOT / "config")
    (tmp_path / "assets" / "cache" / "naruto" / "images").mkdir(parents=True)
    monkeypatch.setattr(H, "ROOT", tmp_path)
    monkeypatch.setattr(H, "PROJECTS", tmp_path / "copycat" / "projects")
    monkeypatch.setattr(H, "BUILD", tmp_path / "build" / "copycat")
    monkeypatch.setattr(H, "FILMS", tmp_path / "copycat" / "films")
    monkeypatch.setattr(P, "RUN_BEAST", False)
    return tmp_path


def wj(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))
    return path


def put(s, pid=PID):
    wj(H.PROJECTS / pid / "script.json", s)


def beats_of(s):
    return s["chapters"][0]["beats"]


def codes(res, sev=None):
    return [f["code"] for f in res["findings"] if sev is None or f["severity"] == sev]


def find(res, code):
    return [f for f in res["findings"] if f["code"] == code]


def vault(*ids, missing_files=()):
    root = H.ROOT / "assets/cache/naruto"
    assets = []
    for i in ids:
        assets.append({"id": i, "path": f"assets/cache/naruto/images/{i}.jpg", "domain": "anime_naruto", "source": "fandom", "tags": {}})
        if i not in missing_files:
            (root / "images" / f"{i}.jpg").write_bytes(b"x")
    wj(root / "vault.json", {"domain": "anime_naruto", "franchise": "naruto", "assets": assets})


# ----------------------------------------------------------------------------- the clean case and the plumbing

def test_clean_script_has_no_errors_and_audio_picture_are_skipped_with_reasons(repo):
    put(good_script())
    res = P.run(PID)
    assert res["ok"] and res["counts"]["errors"] == 0, [f["message"] for f in res["findings"] if f["severity"] == "error"]
    reasons = " | ".join(s["reason"] for s in res["skipped"])
    assert "timing.json does not exist" in reasons and "neither shot_overrides.json nor edit.json" in reasons
    assert res["counts"]["skipped"] == len(res["skipped"]) > 0 and set(res) == {"project", "ok", "counts", "findings", "waived", "skipped"}


def test_finding_shape_and_stage_filter(repo):
    s = good_script()
    beats_of(s)[1]["camera"] = beats_of(s)[0]["camera"]
    put(s)
    res = P.run(PID, stage="script")
    for f in res["findings"]:
        assert set(f) == {"code", "severity", "stage", "where", "message", "rule", "fix"}
        assert f["severity"] in ("error", "warning", "info") and f["stage"] == "script" and f["where"]["file"].endswith(".json")
    assert not res["skipped"] or all(s_["stage"] == "script" for s_ in res["skipped"])
    with pytest.raises(ValueError):
        P.run(PID, stage="render")


def test_missing_and_broken_script(repo):
    res = P.run("naruto-1000y-p9-s7")
    assert codes(res) == ["SCRIPT_MISSING"] and not res["ok"]
    (H.PROJECTS / PID).mkdir()
    (H.PROJECTS / PID / "script.json").write_text("{not json")
    assert codes(P.run(PID)) == ["SCRIPT_JSON"]


# ----------------------------------------------------------------------------- speakers

def test_speaker_outside_the_approved_cast(repo):
    s = good_script()
    s["cast"]["ZZZ_STRANGER"] = {"description": "x"}
    s["cast"]["TAZUNA"] = {"description": "x"}
    beats_of(s)[3] = beat(4, "ZZZ_STRANGER", "Who are you people, and why are you here?", visuals=beats_of(s)[0]["visuals"])
    beats_of(s)[4] = beat(5, "TAZUNA", "My bridge will be finished one day, I promise.")
    put(s)
    res = P.run(PID, stage="script")
    stranger = [f for f in res["findings"] if "ZZZ_STRANGER" in f["message"]]
    assert {f["code"] for f in stranger} == {"SPEAKER_NO_COLOUR", "SPEAKER_VOICE_UNPINNED"} and all(f["where"]["beat"] == "b004" for f in stranger)
    assert [f["severity"] for f in stranger if f["code"] == "SPEAKER_VOICE_UNPINNED"] == ["warning"] and "change between runs" in stranger[-1]["message"] + stranger[0]["message"]
    taz = find(res, "SPEAKER_VOICE_UNPINNED")
    assert any("TAZUNA" in f["message"] and "not pinned" in f["message"] and f["where"]["beat"] == "b005" for f in taz)
    assert not res["ok"]


def test_speaker_missing_from_scripts_own_cast_block(repo):
    s = good_script()
    del s["cast"]["NARUTO"]
    put(s)
    f = find(P.run(PID, stage="script"), "SPEAKER_NOT_IN_CAST")
    assert f and f[0]["where"]["beat"] == "b003" and "NARUTO" in f[0]["message"]


# ----------------------------------------------------------------------------- narrator rules (script_tools surfaced with beat ids)

def test_narrator_length_semicolon_revision_and_camera_repeat(repo):
    s = good_script()
    b = beats_of(s)
    b[0]["text"] = "Too short."                                          # narrator < narr_min (20)
    b[1]["text"] = "The wind drops; the field goes still and the clones wait."
    b[3]["camera"] = b[4]["camera"] = "pan_lr"
    b[5]["text"] = "x" * 300
    s["revision"] = 1
    put(s)
    res = P.run(PID, stage="script")
    ln = {f["where"]["beat"]: f for f in find(res, "LINE_LENGTH")}
    assert "narrator" in ln["b001"]["message"] and '"Too short."' in ln["b001"]["message"] and "at least 20" in ln["b001"]["fix"]
    assert "300 chars" in ln["b006"]["message"] and "260" in ln["b006"]["fix"]
    tts = find(res, "TTS_PUNCTUATION")
    assert tts[0]["where"]["beat"] == "b002" and "semicolon" in tts[0]["message"] and "The wind drops;" in tts[0]["message"]
    cam = find(res, "CAMERA_REPEAT")
    assert cam[0]["where"]["beat"] == "b005" and "b004" in cam[0]["message"] and "pan_lr" in cam[0]["message"]
    rev = find(res, "REVISION_MARKER")
    assert rev and "1" in rev[0]["message"] and "2" in rev[0]["fix"]


def test_house_style_tells_cap_names_beats(repo):
    s = good_script()
    beats_of(s)[1]["text"] = "The canon of this village says the canon never changes, and the canon is wrong."
    put(s)
    f = find(P.run(PID, stage="script"), "TELLS_CAP")
    assert f and f[0]["where"]["beat"] == "b002" and "canon" in f[0]["message"] and "cap is 0" in f[0]["message"]


# ----------------------------------------------------------------------------- identifiers and value sets

def test_identity_and_required_keys(repo):
    s = good_script()
    s["id"] = "naruto-1000y-p9-s2"
    s["part"] = 3
    s["segment"] = 4
    del s["franchise"]
    del s["target_wpm"]
    put(s)
    res = P.run(PID, stage="script")
    c = codes(res, "error")
    assert {"ID_MISMATCH", "PART_MISMATCH", "SEGMENT_MISMATCH"} <= set(c)
    keys = [f["message"] for f in find(res, "META_KEY_MISSING")]
    assert any("'franchise'" in m for m in keys) and any("'target_wpm'" in m for m in keys)
    assert "naruto-1000y-p9-s2" in find(res, "ID_MISMATCH")[0]["message"] and PID in find(res, "ID_MISMATCH")[0]["message"]


def test_ids_chapters_duplicates_and_order(repo):
    s = good_script()
    b = beats_of(s)
    b[3]["id"] = "b002"                               # duplicate
    b[5]["id"] = "b004"                               # goes backwards after b006 would have been... (ordered check)
    s["chapters"].append({"id": "ch1", "numeral": "II", "title": "T2", "card_seconds": 0, "music": "koto_grief", "beats": [beat(7)]})
    put(s)
    res = P.run(PID, stage="script")
    assert find(res, "BEAT_ID_DUP")[0]["where"]["beat"] == "b002"
    assert find(res, "CHAPTER_ID_DUP")[0]["where"]["chapter"] == "ch1"
    s2 = good_script()
    beats_of(s2)[4]["id"] = "b009"
    beats_of(s2)[5]["id"] = "b006"
    put(s2)
    r2 = P.run(PID, stage="script")
    assert find(r2, "BEAT_ID_ORDER")[0]["where"]["beat"] == "b006" and find(r2, "BEAT_ID_GAP")


def test_value_sets_are_quoted(repo):
    s = good_script()
    b = beats_of(s)
    b[0]["camera"] = "dolly_zoom"
    b[1]["vfx"] = ["lens_flare"]
    b[2]["sfx"] = ["kazoo"]
    b[3]["pause_class"] = "dramatic"
    b[4]["spike"] = "explosion"
    s["chapters"][0]["music"] = "polka"
    put(s)
    res = P.run(PID, stage="script")
    by = {f["code"]: f for f in res["findings"]}
    assert "'dolly_zoom'" in by["CAMERA_VALUE"]["message"] and "pan_lr" in by["CAMERA_VALUE"]["fix"]
    assert "lens_flare" in by["VFX_VALUE"]["message"] and "embers" in by["VFX_VALUE"]["fix"]
    assert "kazoo" in by["SFX_VALUE"]["message"]
    assert "'dramatic'" in by["PAUSE_CLASS"]["message"] and "banter" in by["PAUSE_CLASS"]["fix"]
    assert "'explosion'" in by["SPIKE_VALUE"]["message"] and "tick" in by["SPIKE_VALUE"]["fix"]
    assert "polka" in by["MUSIC_CUE"]["message"] and by["MUSIC_CUE"]["where"]["chapter"] == "ch1"


def test_register_value_set(repo):
    s = good_script(registers=True)
    beats_of(s)[0]["register"] = "yell"
    beats_of(s)[1]["register"] = "shout"                                   # narrator may not shout
    put(s)
    res = P.run(PID, stage="script")
    msgs = {f["where"]["beat"]: f["message"] for f in find(res, "REGISTER_VALUE")}
    assert "'yell'" in msgs["b001"] and "'shout'" in msgs["b002"] and "NARRATOR" in msgs["b002"]


def test_missing_beat_key_skips_script_tools_instead_of_passing(repo):
    s = good_script()
    del beats_of(s)[2]["camera"]
    put(s)
    res = P.run(PID, stage="script")
    f = find(res, "BEAT_KEY_MISSING")
    assert f and f[0]["where"]["beat"] == "b003" and "'camera'" in f[0]["message"]
    assert any(k["check"] == "script.script_tools" for k in res["skipped"])


# ----------------------------------------------------------------------------- counters and film metadata

def test_counter_direction_and_spec_range(repo):
    s = good_script()
    b = beats_of(s)
    b[0]["counter"] = {"years": 100}
    b[2]["counter"] = {"years": 90}
    b[4]["counter"] = {"years": "many"}
    put(s)
    res = P.run(PID, stage="script")
    mono = find(res, "COUNTER_NOT_MONOTONIC")
    assert mono and mono[0]["where"]["beat"] == "b003" and "100" in mono[0]["message"] and "90" in mono[0]["message"]
    assert find(res, "COUNTER_FORMAT")[0]["where"]["beat"] == "b005"
    s = good_script()
    beats_of(s)[0]["counter"] = {"years": 100}
    beats_of(s)[2]["counter"] = {"years": 90, "flip": {"label": "LEFT", "mode": "down"}}   # a flip turns the direction around: fine
    put(s)
    assert "COUNTER_NOT_MONOTONIC" not in codes(P.run(PID, stage="script"))


def test_counter_ledger_in_brief(repo):
    s = good_script()
    beats_of(s)[0]["counter"] = {"years": 110}
    beats_of(s)[3]["counter"] = {"years": 400}
    put(s)
    (H.PROJECTS / PID / "brief.md").write_text("| Segment | Starts → ends |\n|---|---|\n| 1 | 100 → 500 | 2 |\n\n| S1 | day 1 | x | 10 | 110 |\n| S1 | day 2 | x | 290 | **500** |\n")
    wj(H.PROJECTS / PID / "shot_overrides.json", {"_config": {"scoreboard": {"start_years": 100, "label": "Y"}}})
    res = P.run(PID, stage="script")
    led = find(res, "COUNTER_LEDGER")
    assert any("ends at 500" in f["message"] and f["where"]["beat"] == "b004" for f in led)
    assert any("#2" in f["message"] and "500" in f["message"] for f in led)


def test_scoreboard_start_must_continue_the_previous_segment(repo):
    p1, p2 = "naruto-1000y-p9-s1", "naruto-1000y-p9-s2"
    a = good_script(p1)
    beats_of(a)[1]["counter"] = {"years": 700}
    put(a, p1)
    wj(H.PROJECTS / p1 / "shot_overrides.json", {"_config": {"scoreboard": {"start_years": 0}}})
    b = good_script(p2, segment=2)
    beats_of(b)[1]["counter"] = {"years": 900}
    put(b, p2)
    wj(H.PROJECTS / p2 / "plan" / "cfg_base.json", {"_config": {"scoreboard": {"start_years": 650, "label": "Y"}}})
    res = P.run(p2, stage="script")
    f = find(res, "HANDOVER_COUNTER_START")
    assert f and f[0]["severity"] == "error" and "650" in f[0]["message"] and "700" in f[0]["message"]


def test_film_metadata_conflict_between_segments(repo):
    p1, p2 = "naruto-1000y-p9-s1", "naruto-1000y-p9-s2"
    put(good_script(p1), p1)
    other = good_script(p2, segment=2)
    other["title"] = "What If Something Else"
    other["domain"] = "anime_fantasy"
    put(other, p2)
    res = P.run(p1, stage="script")
    msgs = [f["message"] for f in find(res, "METADATA_CONFLICT")]
    assert any(m.startswith("title") and "Something Else" in m for m in msgs) and any(m.startswith("domain") for m in msgs)
    assert not find(P.run(p1, stage="script", film="naruto-1000y-p9"), "FILM_PREFIX")
    assert find(P.run(p1, stage="script", film="naruto-sharingan-p2"), "FILM_PREFIX")


def test_film_beast_findings_are_mapped(repo, monkeypatch):
    p1, p2 = "naruto-1000y-p9-s1", "naruto-1000y-p9-s2"
    put(good_script(p1), p1)
    put(good_script(p2, segment=2), p2)
    monkeypatch.setattr(P, "RUN_BEAST", True)
    monkeypatch.setattr(P.BS, "run", lambda pids, film=False, out=print: ["film: ticks b012 10:00 -> b030 15:30 are 5.5 min apart (max 4:00)", "naruto-1000y-p9-s1: 2 counter ticks (need 6)"] if film else [])
    res = P.run(p1, stage="script", film="naruto-1000y-p9")
    f = find(res, "BEAST_TICK_GAP")
    assert f and f[0]["where"]["beat"] == "b030" and "4:00" in f[0]["fix"]
    assert not find(res, "BEAST_TICKS")                                       # a per-segment rule is not repeated in film mode


# ----------------------------------------------------------------------------- audio

def build_audio(pid, s, **over):
    beats = []
    t = 0.0
    for c in s["chapters"]:
        for b in c["beats"]:
            beats.append({"id": b["id"], "speaker": b["speaker"], "chapter": c["id"], "start": round(t, 3), "end": round(t + 2.0, 3), "text": b["text"]})
            t += 2.3
    d = {"duration": round(t, 3), "sample_rate": 48000, "beats": beats, "cards": [], "counters": []}
    d.update(over)
    wj(H.BUILD / pid / "audio" / "timing.json", d)
    return d


def test_audio_stale_text_and_speaker_and_missing_beats(repo):
    s = good_script()
    put(s)
    build_audio(PID, s)
    assert not [c for c in codes(P.run(PID, stage="audio")) if c.startswith(("AUDIO_", "TIMING_"))]
    beats_of(s)[1]["text"] = "A different sentence that was written after the voice was recorded."
    beats_of(s)[2]["speaker"] = "NARRATOR"
    put(s)
    res = P.run(PID, stage="audio")
    st = find(res, "AUDIO_STALE_TEXT")
    assert st[0]["where"]["beat"] == "b002" and "was voiced as" in st[0]["message"] and "A different sentence" in st[0]["message"] and "The clones line up" in st[0]["message"]
    assert find(res, "AUDIO_STALE_SPEAKER")[0]["where"]["beat"] == "b003"
    s["chapters"][0]["beats"].append(beat(7))
    put(s)
    mm = find(P.run(PID, stage="audio"), "TIMING_BEATS_MISMATCH")
    assert mm and "b007" in mm[0]["message"] and mm[0]["severity"] == "error"


def test_audio_timing_validity(repo):
    s = good_script()
    put(s)
    d = build_audio(PID, s)
    d["beats"][2]["end"] = d["beats"][2]["start"]            # zero length
    d["beats"][4]["start"] = d["beats"][3]["end"] - 3.0       # overlaps the previous beat by far more than a breath
    wj(H.BUILD / PID / "audio" / "timing.json", d)
    res = P.run(PID, stage="audio")
    assert find(res, "TIMING_INVALID")[0]["where"]["beat"] == "b003" and find(res, "TIMING_OVERLAP")[0]["where"]["beat"] == "b005"


def test_words_alignment_and_stale_words(repo):
    s = good_script()
    put(s)
    build_audio(PID, s)
    words = []
    for _c, b in [(None, b) for b in beats_of(s)]:
        ws = [{"w": w, "start": 0, "end": 1} for w in b["text"].split()]
        words.append({"id": b["id"], "speaker": b["speaker"], "method": "align", "words": ws})
    words[1]["method"] = "estimate"
    words[2]["words"][0]["w"] = "Changed"
    del words[4]
    wj(H.BUILD / PID / "audio" / "words.json", {"project": PID, "beats": words})
    res = P.run(PID, stage="audio")
    assert find(res, "WORDS_STALE")[0]["where"]["beat"] == "b003"
    na = find(res, "WORDS_NO_ALIGNMENT")[0]
    assert na["severity"] == "warning" and na["where"]["beats"] == ["b002", "b005"] and "python -m copycat.words" in na["fix"]


def test_voiced_record_and_counters_in_timing(repo):
    s = good_script()
    beats_of(s)[1]["counter"] = {"years": 5}
    put(s)
    build_audio(PID, s, counters=[{"beat": "b002", "time": 3.0, "years": 6, "kind": "tick"}])
    wj(H.PROJECTS / PID / "episode1_beats.json", {"beats": [{"id": "b001", "role": "NARRATOR", "voice_id": "deadbeef0000", "captionText": "Old words that were voiced.", "speaker": "NARRATOR"}]})
    res = P.run(PID, stage="audio")
    assert find(res, "AUDIO_COUNTER")[0]["severity"] == "error" and "6" in find(res, "AUDIO_COUNTER")[0]["message"]
    rec = find(res, "AUDIO_STALE_TEXT")
    assert rec and rec[0]["where"]["file"].endswith("episode1_beats.json") and "Old words" in rec[0]["message"]
    assert find(res, "VOICE_CHANGED")[0]["severity"] == "warning"


# ----------------------------------------------------------------------------- picture

def shot(i, a, b, aid="nr_0001", beat_id="b001", **kw):
    d = {"id": f"s{i:03d}", "start": a, "end": b, "type": "still", "asset_id": aid, "asset_path": f"assets/cache/naruto/images/{aid}.jpg", "beat_id": beat_id, "chapter": "ch1", "camera": "pan_lr", "vfx": []}
    d.update(kw)
    return d


def test_assets_unknown_missing_never_use_and_scene(repo):
    put(good_script())
    vault("nr_0001", "nr_0002", "nr_0003", missing_files=("nr_0002",))
    (H.ROOT / "assets/cache/naruto/images/sc_0001.jpg").write_bytes(b"x")
    wj(H.PROJECTS / PID / "frame_inventory.json", {"never_use_in_this_film": ["nr_0003 (manga page)", "nr_0099"]})
    wj(H.PROJECTS / PID / "scenes.json", {"scenes": [{"id": "sc_0001"}]})
    wj(H.PROJECTS / PID / "shot_overrides.json", {"_config": {}, "b001#0": {"asset_id": "nr_0001"}, "b002#0": {"asset_id": "nr_7777"}, "b003#0": {"asset_id": "nr_0002"},
                                                  "b004#0": {"asset_id": "nr_0003"}, "b005#0": {"asset_id": "sc_9999"}, "b006#0": {"asset_id": "sc_0001"}})
    res = P.run(PID, stage="picture")
    assert find(res, "ASSET_UNKNOWN")[0]["where"]["beat"] == "b002#0" and "nr_7777" in find(res, "ASSET_UNKNOWN")[0]["message"]
    fm = find(res, "ASSET_FILE_MISSING")
    assert fm[0]["where"]["beat"] == "b003#0" and "images/nr_0002.jpg" in fm[0]["message"] and "produce setup" in fm[0]["fix"]
    nu = find(res, "ASSET_NEVER_USE")
    assert nu[0]["where"]["beat"] == "b004#0" and "manga page" in nu[0]["message"]
    assert find(res, "SCENE_UNKNOWN")[0]["where"]["beat"] == "b005#0"
    assert not [f for f in res["findings"] if "nr_0001" in f["message"] or "sc_0001" in f["message"]]


def make_edit(shots, duration, **kw):
    e = {"id": PID, "width": 1920, "height": 1080, "fps": 30, "duration": duration, "shots": shots, "captions": [{"start": 0.0, "end": 1.5, "text": "hello", "speaker": "NARRATOR"}]}
    e.update(kw)
    return e


def test_edit_timing_contiguity_overlap_end_and_captions(repo):
    s = good_script()
    put(s)
    audio = build_audio(PID, s)                                              # duration 13.8
    vault("nr_0001", "nr_0002", "nr_0003", "nr_0004", "nr_0005")
    ids = ["nr_0001", "nr_0002", "nr_0003", "nr_0004", "nr_0005"]
    ok = [shot(i + 1, i * 2.76, (i + 1) * 2.76, ids[i], f"b00{i + 1}") for i in range(5)]
    ok[-1]["end"] = audio["duration"]
    wj(H.PROJECTS / PID / "edit.json", make_edit(ok, audio["duration"]))
    res = P.run(PID, stage="picture")
    assert not [c for c in codes(res, "error") if c.startswith(("EDIT_", "SHOT_"))], [f["message"] for f in res["findings"] if f["severity"] == "error"]
    bad = copy.deepcopy(ok)
    bad[1]["start"] = 3.2                                                    # gap after s001 (ends 2.76)
    bad[2]["start"] = 5.0                                                    # overlaps s002 (ends 5.52)
    bad[3]["end"] = bad[3]["start"]                                          # zero duration
    bad[4]["end"] = audio["duration"] - 0.5                                  # last shot ends half a second before the audio
    wj(H.PROJECTS / PID / "edit.json", make_edit(bad, audio["duration"], captions=[{"start": 0.0, "end": audio["duration"] + 5, "text": "late caption", "speaker": "NARRATOR"}]))
    res = P.run(PID, stage="picture")
    c = {}
    for f in res["findings"]:
        c.setdefault(f["code"], []).append(f)
    assert c["EDIT_GAP"][0]["where"]["shot"] == "s002" and c["EDIT_OVERLAP"][0]["where"]["shot"] == "s003" and c["EDIT_DURATION"][0]["where"]["shot"] == "s004"
    assert "EDIT_END_MISMATCH" in c and "EDIT_AUDIO_MISMATCH" in c and "late caption" in c["EDIT_CAPTION_RANGE"][0]["message"]


def test_scoreboard_events_vs_script_and_spec(repo):
    s = good_script()
    beats_of(s)[1]["counter"] = {"years": 50}
    beats_of(s)[3]["counter"] = {"years": 70}
    put(s)
    audio = build_audio(PID, s)
    vault("nr_0001")
    wj(H.PROJECTS / PID / "shot_overrides.json", {"_config": {"scoreboard": {"start_years": 10, "label": "Y"}}})
    sh = [shot(1, 0.0, audio["duration"])]
    edit = make_edit(sh, audio["duration"], scoreboard={"start_years": 11, "events": [{"t": 2.3, "years": 50, "beat": "b002"}]})
    wj(H.PROJECTS / PID / "edit.json", edit)
    res = P.run(PID, stage="picture")
    ev = find(res, "SCOREBOARD_EVENTS")
    assert ev and "b004" in ev[0]["message"] and ev[0]["where"]["beat"] == "b004"
    assert any("11" in f["message"] and "10" in f["message"] for f in find(res, "SCOREBOARD_SPEC"))


def test_picture_provenance_via_qa_verify(repo):
    s = good_script()
    put(s)
    audio = build_audio(PID, s)
    vault("nr_0001")
    sh = [shot(1, 0.0, 2.0), shot(2, 2.0, 4.0, beat_id="b002"), shot(3, 4.0, audio["duration"], beat_id="b003")]
    wj(H.PROJECTS / PID / "edit.json", make_edit(sh, audio["duration"], domain="anime_naruto"))
    res = P.run(PID, stage="picture")
    rep = find(res, "ASSET_REUSE")
    assert rep and rep[0]["where"]["shot"] == "s002" and "nr_0001" in rep[0]["message"] and "8 consecutive shots" in rep[0]["rule"]


# ----------------------------------------------------------------------------- CLI, remediation, real projects

def test_cli_json_exit_code_and_human_summary(repo, capsys):
    s = good_script()
    beats_of(s)[1]["camera"] = beats_of(s)[0]["camera"]
    put(s)
    assert P.main([PID, "--json", "--stage", "script"]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["project"] == PID and out["ok"] is False and out["counts"]["errors"] >= 1 and {"findings", "skipped", "counts"} <= set(out)
    assert P.main([PID, "--stage", "script"]) == 1
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert last.startswith("PREFLIGHT FAIL errors=") and " warnings=" in last and " skipped=" in last
    put(good_script())
    assert P.main([PID, "--stage", "script"]) == 0
    assert capsys.readouterr().out.strip().splitlines()[-1].startswith("PREFLIGHT PASS errors=0")


def test_remediation_groups_by_actor_and_never_rewrites_lines(repo):
    s = good_script()
    beats_of(s)[0]["text"] = "Too short."
    beats_of(s)[1]["text"] = "The wind drops; the field goes still and the clones wait."
    put(s)
    before = (H.PROJECTS / PID / "script.json").read_text()
    vault("nr_0001")
    wj(H.PROJECTS / PID / "shot_overrides.json", {"_config": {}, "b001#0": {"asset_id": "nr_7777"}})
    assert P.main([PID, "--remediate"]) == 1
    rd = H.BUILD / PID / "preflight"
    rem = json.loads((rd / "remediation.json").read_text())
    assert (rd / "remediation.md").exists()
    assert {f["code"] for f in rem["actors"]["writer"]} >= {"LINE_LENGTH", "TTS_PUNCTUATION"}
    assert {f["code"] for f in rem["actors"]["editor"]} == {"ASSET_UNKNOWN"}
    msg = rem["writer_message"]
    assert 'b001 [NARRATOR] current text: "Too short."' in msg and "b002 [NARRATOR]" in msg and "The wind drops; the field goes still" in msg
    assert "rule broken:" in msg and "a compliant line needs:" in msg
    assert (H.PROJECTS / PID / "script.json").read_text() == before            # preflight never touches the writing


def test_film_cli_runs_every_segment(repo, capsys):
    for k in (1, 2):
        put(good_script(f"naruto-1000y-p9-s{k}", segment=k), f"naruto-1000y-p9-s{k}")
    assert P.main(["--film", "naruto-1000y-p9", "--json", "--stage", "script"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["project"] == "naruto-1000y-p9" and out["segments"] == ["naruto-1000y-p9-s1", "naruto-1000y-p9-s2"]


@pytest.mark.skipif(not (REAL_ROOT / "copycat/projects/naruto-1000y-p4-s1/script.json").exists(), reason="project not in this checkout")
def test_real_project_script_stage_runs_clean_of_engine_noise():
    """Read-only smoke test on an accepted production: no crash, only rule-based findings, every finding well formed."""
    res = P.run("naruto-1000y-p4-s1", stage="script")
    assert "VALIDATOR_CRASH" not in codes(res) and "SPEAKER_NO_VOICE" not in codes(res) and "SPEAKER_NO_COLOUR" not in codes(res)
    for f in res["findings"]:
        assert f["message"] and f["rule"] and f["fix"] and f["where"]["file"]
    assert not [f for f in res["findings"] if f["severity"] == "error" and not f["code"].startswith("BEAST_")]


def test_speaker_with_no_resolvable_voice_is_an_error(repo, monkeypatch):
    monkeypatch.setattr(P, "_cast_config", lambda fr: {"NARRATOR": {"_id": "x", "pinned": True}})
    put(good_script())
    f = find(P.run(PID, stage="script"), "SPEAKER_NO_VOICE")
    assert f and f[0]["severity"] == "error" and "NARUTO" in f[0]["message"]


def test_waivers_mark_findings_and_flag_unused_ones(repo, capsys):
    s = good_script()
    beats_of(s)[1]["camera"] = beats_of(s)[0]["camera"]
    put(s)
    assert not P.run(PID, stage="script")["ok"]
    wj(H.PROJECTS / PID / "preflight_waivers.json", {"waivers": [
        {"code": "CAMERA_REPEAT", "where": "b002", "reason": "released as is", "by": "lead engineer", "date": "2026-12-08"},
        {"code": "LINE_LENGTH", "where": "*", "reason": "stale", "by": "x", "date": "d"}]})
    res = P.run(PID, stage="script")
    assert res["ok"] and res["counts"]["errors"] == 0 and res["counts"]["waived"] == 1
    assert res["waived"][0]["waived"]["reason"] == "released as is" and res["waived"][0]["code"] == "CAMERA_REPEAT"
    assert find(res, "WAIVER_UNUSED")[0]["severity"] == "warning" and "LINE_LENGTH" in find(res, "WAIVER_UNUSED")[0]["message"]
    assert P.main([PID, "--stage", "script"]) == 0
    out = capsys.readouterr().out
    assert "WAIVED CAMERA_REPEAT" in out and "waived=1" in out.splitlines()[-1]
