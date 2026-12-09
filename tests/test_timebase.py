"""Shot timebase (CONTRACT section 34): exact retiming, position-independent cache keys, sticky assignments.

Synthetic and fast (no vault, no audio synthesis).  The real-footage proof is `python -m copycat.shift_test <project>`.
"""
import json
import math
import os
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from copycat import captions_kinetic as CK
from copycat import compositor as C
from copycat import mapper as M
from copycat import render_cache as RC
from copycat import scoreboard as SB
from copycat import words as W
from copycat.domain_gate import AssetDomainGate

TB = RC.Timebase(30)
S = TB.seconds
SHIFTS = (1, 2, 3, 17)                     # frames; 1-3 cover every residue of a frame's ms rounding (33.333 ms)


@pytest.fixture
def fixed(monkeypatch):
    """Keys that depend on the edit only: code digests, palette, env knobs and CRF pinned."""
    monkeypatch.setattr(RC, "code_digest", lambda: "CODE")
    monkeypatch.setattr(CK, "_code_stamp", lambda: "KIN")
    monkeypatch.setattr(C, "SPEAKER_COLORS", dict(C._BC_SPEAKER_COLORS))
    monkeypatch.setattr(C, "CRF", [20])
    for k in RC.ENV_KNOBS:
        monkeypatch.delenv(k, raising=False)


def _vault(tmp, real=False):
    vault = {}
    for k in range(3):
        p = Path(tmp) / f"t_{k}.jpg"
        if real:                                                       # a picture the renderer can open
            yy, xx = np.mgrid[0:360, 0:640]
            Image.fromarray(np.dstack([(xx * (k + 2)) % 256, (yy * 3 + 40 * k) % 256, (xx + yy) % 256]).astype(np.uint8)).save(p, quality=92)
        else:
            p.write_bytes(b"image-%d" % k)
        vault[f"t_{k}"] = {"path": str(p)}
    return vault


def _keys(edit, tmp, vault=None):
    jobs, _total = C.build_jobs(edit, 1920, 1080, Path(tmp), vault or _vault(tmp))
    return jobs, C.segment_jobs(jobs)


# --------------------------------------------------------------------------- the absolute timebase is untouched
def old_edit(style=None):
    """An edit as the mapper wrote them before the shot timebase (ms times, positional ids, no "timebase")."""
    def still(k, a, b, **kw):
        return dict(dict(id=f"s{k:03d}", start=a, end=b, type="still", asset_id=f"t_{k % 3}", asset_path=None, layout="fill", focus=[0.5, 0.4],
                         camera="slow_push_in", vfx=[], transition_in="cut", treatment="anime", accent=None, beat_id=f"b{k:03d}",
                         speaker="NARRATOR", chapter="ch1", card=None), **kw)
    shots = [dict(id="s001", start=0.0, end=2.1, type="card", asset_id=None, asset_path=None, layout="fill", focus=[0.5, 0.4], camera="slow_push_in",
                  vfx=[], transition_in="cut", treatment="anime", accent=None, beat_id=None, speaker=None, chapter="ch1",
                  card={"numeral": "I", "title": "T"}),
             still(2, 2.1, 5.437, transition_in="dissolve"), still(3, 5.437, 9.018, camera="pan_lr", vfx=["embers"]),
             still(4, 9.018, 12.5, transition_in="dissolve", power={"kind": "impact", "t": 0.4}),
             still(5, 12.5, 31.049, camera="drift_up"), still(6, 31.049, 34.2, transition_in="whip"), still(7, 34.2, 40.0)]
    caps = [dict(start=2.3, end=5.2, text="A boy was born with nothing at all.", speaker="NARRATOR"),
            dict(start=5.437, end=8.9, text="I will become the strongest! WATCH me.", speaker="ASTA"),
            dict(start=9.1, end=12.4, text="Then stand up.", speaker="YAMI"),
            dict(start=12.7, end=30.5, text="Nobody remembers the quiet ones, though they hold the line all the same, year after year.", speaker="NARRATOR"),
            dict(start=31.2, end=39.0, text="And so it ended.", speaker="NARRATOR")]
    e = dict(id="_tbtest", width=1920, height=1080, fps=30, duration=40.0, shots=shots, captions=caps,
             flash_forward=[[2.1, 5.437]], fade={"in": 0.4, "out": 1.0},
             scoreboard=dict(start_years=10, events=[dict(t=3.2, years=11, beat="b002"), dict(t=13.0, years=500, beat="b005"),
                                                      dict(t=33.0, years=1000, beat="b006")], moment_years=1000,
                             preview=dict(years=1000, spans=[[2.1, 5.437]])))
    if style:
        e["caption_style"] = style
    return e


# segment keys of old_edit() recorded on the code BEFORE the shot timebase existed (code digests pinned as in `fixed`)
OLD_KEYS = {
    None: ["e98338def22d9f80a374", "8f9072ecb5f0e3a745ad", "8de00d43c36d1521dc27", "a6ebe1705a043c41478d", "685c7b6878a9e548c1d6",
           "c2c527ae52072900df9c", "a1370dbf54b964e4bb29", "6e20db276368732cb64b"],
    "kinetic": ["e98338def22d9f80a374", "75dfb995c78f5d78f765", "897ae929f4ed8c2a283d", "06516e73324a34fb9bdb", "34b41d21cc3db629e1d6",
                "004c81e234e3142911ae", "fbf5772b9d2f3126bcdf", "6184d6ce03af94fef28a"],
}


@pytest.mark.parametrize("style", [None, "kinetic"])
def test_absolute_timebase_keys_are_what_they_were(fixed, tmp_path, style):
    _jobs, farm = _keys(old_edit(style), tmp_path)
    assert [f["key"] for f in farm] == OLD_KEYS[style]
    assert all("timebase" not in j and C.localise(j) is j for j in _jobs)


# --------------------------------------------------------------------------- the grid
def test_grid_arithmetic_is_integer_and_ties_go_up():
    assert (TB.U, TB.fu) == (3000, 100)                               # 1/3000 s: a frame is 100 units, a ms is 3
    assert all(TB.units(TB.seconds(u)) == u for u in list(range(0, 4000)) + [3_158_397, 9_999_999])      # 6 decimals carry a unit
    assert [TB.frame(u) for u in (0, 49, 50, 99, 100, 149, 150)] == [0, 0, 1, 1, 1, 1, 2]
    assert TB.quantise(0.0001666) == 0 and TB.quantise(0.00016667) == 1
    # written seconds are cut downwards: a frame boundary is never after the float frame time a painter compares it with, and
    # never as early as the frame before (so "on frame k" means frame k, for every k and for negative local times too)
    assert TB.seconds(200) == 0.066666 and TB.seconds(-200) == -0.066667 and TB.seconds(300) == 0.1
    assert all((k - 1) / 30 < TB.seconds(k * 100) <= k / 30 < TB.seconds(k * 100 + 1) for k in range(-3000, 40000))
    assert RC.Timebase(24).U == 3000 and RC.Timebase(25).fu == 40
    with pytest.raises(ValueError):
        RC.Timebase(29.97)


# --------------------------------------------------------------------------- a synthetic shot-timebase edit
CUTS = [0, 63, 163, 270, 375, 931, 1026, 1200, 2100, 2200, 2300, 2420]          # shot boundaries in frames
EDIT_AT = 265                                                                    # times after this frame move with an edit (s003 gets longer)
CAPS = [(69, 2900, "A boy was born with nothing at all.", "NARRATOR"), (163, 3463, "I will become the strongest! WATCH me.", "ASTA"),
        (273, 3300, "Then stand up.", "YAMI"),
        (381, 17800, "Nobody remembers the quiet ones, though they hold the line all the same, year after year.", "NARRATOR"),
        (936, 2800, "And so it ended.", "NARRATOR"), (1030, 4000, "Later, much later.", "NARRATOR"),
        (2110, 2500, "The quiet ones hold the line.", "NARRATOR"), (2205, 2000, "Year after year.", "ASTA"), (2305, 3000, "The end.", "NARRATOR")]
EVENTS = [(69, 900, 11), (381, 300, 500), (936, 2064, 1000)]                     # (anchor frame, ms after it, years)


def grid_edit(K=0, style=None, sb=True, dissolves=True, renumber=False, caps=CAPS, events=EVENTS, assets=None):
    """A shot-timebase edit; every time after frame EDIT_AT is K frames later (the edit a longer line of dialogue makes)."""
    mv = lambda u: u + K * 100 if u > EDIT_AT * 100 else u
    tr = {1: "dissolve", 3: "dissolve", 5: "whip"} if dissolves else {5: "whip"}
    extra = {2: dict(camera="pan_lr", vfx=["embers"]), 4: dict(camera="drift_up")}
    shots = [dict(id="s001", start=0.0, end=S(mv(CUTS[1] * 100)), type="card", asset_id=None, asset_path=None, layout="fill", focus=[0.5, 0.4],
                  camera="slow_push_in", vfx=[], transition_in="cut", treatment="anime", accent=None, beat_id=None, speaker=None, chapter="ch1",
                  card={"numeral": "I", "title": "T"})]
    for k in range(1, len(CUTS) - 1):
        n = k + 1 + (3 if renumber and k > 2 else 0)                 # renumber: a cut added by the edit shifts every later positional id
        shots.append(dict(dict(id=f"s{n:03d}", key=f"b{k + 1:03d}#0", start=S(mv(CUTS[k] * 100)), end=S(mv(CUTS[k + 1] * 100)), type="still",
                               asset_id=(assets or {}).get(k, f"t_{k % 3}"), asset_path=None, layout="fill", focus=[0.5, 0.4], camera="slow_push_in",
                               vfx=[], transition_in=tr.get(k, "cut"), treatment="anime", accent=None, beat_id=f"b{k + 1:03d}", speaker="NARRATOR",
                               chapter="ch1", card=None), **extra.get(k, {})))
    cl = [dict(start=S(mv(f * 100)), end=S(mv(f * 100 + ms * 3)), text=t, speaker=sp) for f, ms, t, sp in caps]
    e = dict(id="_tbtest", width=1920, height=1080, fps=30, timebase="shot", duration=S(mv(CUTS[-1] * 100)), shots=shots, captions=cl,
             anchors=sorted({0.0} | {S(mv(f * 100)) for f, *_ in caps} | {s["start"] for s in shots}),
             flash_forward=[[S(mv(63 * 100)), S(mv(163 * 100))]], fade={"in": 0.4, "out": 1.0})
    if sb:
        e["scoreboard"] = dict(start_years=10, events=[dict(t=S(mv(f * 100 + ms * 3)), years=y, beat=None) for f, ms, y in events],
                               moment_years=1000, preview=dict(years=1000, spans=[[S(mv(63 * 100)), S(mv(163 * 100))]]))
    if style:
        e["caption_style"] = style
    return e


def _by_shot(farm):
    out = {}
    for f in farm:
        out.setdefault(f["skey"], []).append(f["key"])
    return out


def _changed(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


@pytest.mark.parametrize("style", [None, "kinetic"])
@pytest.mark.parametrize("K", SHIFTS + (613,))
def test_keys_survive_a_shift_except_where_the_picture_changes(fixed, tmp_path, style, K):
    # no scoreboard: only the shot that got longer and the shot that dissolves out of it have another key
    a = _by_shot(_keys(grid_edit(0, style, sb=False), tmp_path)[1])
    b = _by_shot(_keys(grid_edit(K, style, sb=False, renumber=True), tmp_path)[1])
    assert _changed(a, b) == ["b003#0", "b004#0"]
    assert len(a["b005#0"]) == 2 and len(a) == len(CUTS) - 1          # the 556-frame shot is two chunks: both reusable
    # scoreboard: the shots that start within SETTLE of a counter event that sits before the edit change as well (the event's
    # distance is on screen); from b008#0 (36.8 s after it) on, the event is settled and the key forgets the distance
    a = _by_shot(_keys(grid_edit(0, style), tmp_path)[1])
    b = _by_shot(_keys(grid_edit(K, style, renumber=True), tmp_path)[1])
    assert _changed(a, b) == ["b003#0", "b004#0", "b005#0", "b006#0", "b007#0"]


def test_localised_job_is_the_same_job_wherever_the_shot_sits(fixed, tmp_path):
    ja, _ = _keys(grid_edit(0, "kinetic"), tmp_path)
    jb, _ = _keys(grid_edit(17, "kinetic", renumber=True), tmp_path)
    for a, b in zip(ja, jb):
        la, lb = C.localise(a), C.localise(b)
        assert (la["f0"], la["shot"]["start"], la["abs_f0"]) == (0, 0.0, a["f0"]) and la["shot"]["id"] == a["skey"] and la["shot"]["_sid"] == a["shot"]["id"]
        assert C.localise(la) is la                                    # idempotent: the renderer may be handed either form
        if a["skey"] in ("b008#0", "b009#0", "b010#0", "b011#0"):     # after the edit, settled: equal apart from the place
            assert b["f0"] == a["f0"] + 17 and b["shot"]["id"] != a["shot"]["id"]
            drop = lambda j: {k: v for k, v in j.items() if k not in ("abs_f0", "total", "out")} | {"shot": RC._clean(j["shot"]), "prev": None}
            assert json.dumps(drop(la), sort_keys=True, default=str) == json.dumps(drop(lb), sort_keys=True, default=str)
            assert la["grain0"] == lb["grain0"] and 0 <= la["grain0"] < C.GRAIN_POOL


def test_a_time_on_a_frame_boundary_acts_on_that_frame(fixed, tmp_path):
    # a caption and a counter event that start on local frame 11 of their shot (11 / 30 has no exact 6-decimal form)
    caps = [c if c[0] != 2110 else (2111,) + c[1:] for c in CAPS]
    jobs, _ = _keys(grid_edit(caps=caps, events=EVENTS + [(2111, 0, 1001)]), tmp_path)
    lj = C.localise(jobs[8])
    c = lj["caps"][0]
    assert 10 / 30 < c["start"] <= 11 / 30 and (lj["f0"], jobs[8]["f0"]) == (0, 2100)
    tl = SB.Timeline(lj["sb"])
    assert tl.current(11 / 30)["years"] == 1001 and tl.current(10 / 30)["years"] == 1000


def test_key_follows_what_is_on_screen(fixed, tmp_path):
    base = _by_shot(_keys(grid_edit(), tmp_path)[1])
    # a caption word: only the shot that shows it
    caps = [c if c[0] != 2110 else (2110, 2500, "The quiet ones held the line.", "NARRATOR") for c in CAPS]
    assert _changed(base, _by_shot(_keys(grid_edit(caps=caps), tmp_path)[1])) == ["b009#0"]
    # a caption that starts 2 frames later inside its shot
    caps = [c if c[0] != 2110 else (2112,) + c[1:] for c in CAPS]
    assert _changed(base, _by_shot(_keys(grid_edit(caps=caps), tmp_path)[1])) == ["b009#0"]
    # the asset of a shot (by id, and by content)
    assert _changed(base, _by_shot(_keys(grid_edit(assets={8: "t_0"}), tmp_path)[1])) == ["b009#0"]
    vault = _vault(tmp_path)
    Path(vault["t_2"]["path"]).write_bytes(b"another picture")
    RC._FILE_MEMO.clear()
    assert _changed(base, _by_shot(_keys(grid_edit(), tmp_path, vault)[1])) == ["b003#0", "b004#0", "b006#0", "b009#0"]     # its 3 shots + the dissolve out of one
    _vault(tmp_path)
    RC._FILE_MEMO.clear()
    # a scoreboard event inside the window: 1 frame later -> the shot it plays in and every shot within SETTLE after it
    ev = [EVENTS[0], EVENTS[1], (936, 2064 + 33, 1000)]
    assert _changed(base, _by_shot(_keys(grid_edit(events=ev), tmp_path)[1])) == ["b006#0", "b007#0", "b008#0"]
    # ... while a settled event may sit anywhere (b009#0 starts 36 s after it): only its value and its order are on screen
    b = _by_shot(_keys(grid_edit(events=[EVENTS[0], EVENTS[1], (936, 2064, 1001)]), tmp_path)[1])
    assert "b009#0" in _changed(base, b) and "b011#0" in _changed(base, b)
    # the positional id alone is not on screen
    assert _changed(base, _by_shot(_keys(grid_edit(renumber=True), tmp_path)[1])) == []
    # the place in the programme is on screen only where a fade reaches: the first shot and the last one carry it
    jobs = [C.localise(j) for j in _keys(grid_edit(), tmp_path)[0]]
    mid, first, last = jobs[5], jobs[0], jobs[-1]
    assert RC.segment_key(dict(mid, abs_f0=mid["abs_f0"] + 17, total=mid["total"] + 17)) == RC.segment_key(mid)
    assert RC.segment_key(dict(first, abs_f0=5)) != RC.segment_key(first)
    assert RC.segment_key(dict(last, total=last["total"] + 17)) != RC.segment_key(last)
    assert RC.segment_key(dict(last, abs_f0=last["abs_f0"] + 17, total=last["total"] + 17)) == RC.segment_key(last)


def test_keys_do_not_depend_on_workers_or_output_paths(fixed, tmp_path):
    jobs, farm = _keys(grid_edit(), tmp_path)
    again = C.segment_jobs([dict(j, threads=7, out="/elsewhere/x.mp4") for j in jobs])
    assert [f["key"] for f in farm] == [f["key"] for f in again]
    assert [f["label"] for f in farm][:3] == ["s001", "s002", "s003"]        # labels and manifests keep the positional id


def test_an_edit_that_only_carries_the_flag_is_refused(tmp_path):
    e = old_edit()
    e["timebase"] = "shot"                                            # ms cuts, off the frame grid
    with pytest.raises(ValueError, match="off the frame grid"):
        C.build_jobs(e, 1920, 1080, tmp_path, _vault(tmp_path))


# --------------------------------------------------------------------------- captions
def test_kinetic_pages_equal_the_absolute_planner_on_a_ms_exact_programme(fixed, monkeypatch):
    """exact_captions restates two rules of captions_kinetic in integer units (the hand-over across beats and the snap to a
    picture cut).  On a programme whose times are both whole ms and whole frames the two planners must agree."""
    monkeypatch.setattr(W, "load", lambda pid: None)
    shots = [dict(id=f"s{k}", start=a / 10, end=b / 10) for k, (a, b) in enumerate([(0, 30), (30, 62), (62, 90), (90, 141), (141, 200)])]
    caps = [dict(start=0.3, end=2.8, text="Nobody saw it coming, not even him.", speaker="NARRATOR"),
            dict(start=3.0, end=6.1, text="I did! I saw ALL of it.", speaker="ASTA"),                      # its page would open 0.12 s before the cut at 3.0
            dict(start=6.3, end=8.7, text="Then you should have said so.", speaker="YAMI"),               # hand-over: 0.2 s after the last page
            dict(start=10.2, end=13.9, text="He had said so. Twice. Nobody listens to the quiet ones, year after year after year.", speaker="NARRATOR"),   # after a silence
            dict(start=14.0, end=19.5, text="And so it ended.", speaker="NARRATOR")]
    edit = dict(id="_tbtest", fps=30, shots=shots, captions=caps, caption_style="kinetic")
    ref = CK.kinetic_caps(edit, dict(C._BC_SPEAKER_COLORS))
    got = C.exact_captions(edit, TB, dict(C._BC_SPEAKER_COLORS))
    assert len(ref) == len(got) > len(caps)
    for r, g in zip(ref, got):
        assert abs(r["start"] - g["start"]) < 2e-6 and abs(r["end"] - g["end"]) < 2e-6
        rk, gk = r["kin"], g["kin"]
        assert [w["w"] for w in rk["words"]] == [w["w"] for w in gk["words"]]
        assert all(abs(a["t"] - b["t"]) < 2e-6 and abs(a["e"] - b["e"]) < 2e-6 for a, b in zip(rk["words"], gk["words"]))
        strip = lambda p: {k: v for k, v in p.items() if k not in ("start", "end", "kin")}
        assert strip(r) == strip(g) and {k: v for k, v in rk.items() if k != "words"} == {k: v for k, v in gk.items() if k != "words"}
    cont = [g["kin"].get("cont") for g in got]
    assert True in cont[:-1] and False in cont[:-1] and any(abs(g["start"] - 3.0) < 1e-9 for g in got)     # hand-over, silence and cut snap all occur


def _words_json(K):
    """words.json of the grid_edit programme as the audio side writes it: ms-rounded seconds."""
    beats = []
    for f, ms, text, sp in CAPS:
        f += K if f > EDIT_AT else 0
        start = round(f / 30, 3)
        ws = W.estimate_words(text, 0.0, ms / 1000)
        beats.append(dict(id=f"b{f}", speaker=sp, start=start, end=round(start + ms / 1000, 3),
                          words=[dict(w=w["w"], start=round(start + round(w["start"] * 1000) / 1000, 3), end=round(start + round(w["end"] * 1000) / 1000, 3))
                                 for w in ws]))
    return dict(beats=beats)


@pytest.mark.parametrize("K", SHIFTS)
def test_ms_rounded_word_timing_is_retimed_exactly(fixed, tmp_path, monkeypatch, K):
    monkeypatch.setattr(W, "load", lambda pid: _words_json(0))
    ja, fa = _keys(grid_edit(0, "kinetic", sb=False), tmp_path)
    monkeypatch.setattr(W, "load", lambda pid: _words_json(K))
    jb, fb = _keys(grid_edit(K, "kinetic", sb=False), tmp_path)
    assert _changed(_by_shot(fa), _by_shot(fb)) == ["b003#0", "b004#0"]
    for a, b in zip(ja[4:], jb[4:]):                                  # word for word: the same local times after the edit
        assert C.localise(a)["caps"] == C.localise(b)["caps"]
    assert all(j["caps"] for j in ja[8:])
    w0 = ja[8]["caps"][0]["kin"]["words"][1]                           # a word is a whole number of ms after its beat's frame
    assert (TB.units(w0["t"]) - 2110 * 100) % 3 == 0


def test_words_off_the_grid_are_refused(fixed, tmp_path, monkeypatch):
    wj = _words_json(0)
    wj["beats"][3]["start"] += 0.012
    monkeypatch.setattr(W, "load", lambda pid: wj)
    with pytest.raises(ValueError, match="off the frame grid"):
        _keys(grid_edit(0, "kinetic"), tmp_path)


# --------------------------------------------------------------------------- scoreboard: SETTLE
_BG, _PAINTERS = [], {}


def _draw(spec, t, compact=0.0):
    """One frame of the badge over a busy background (one painter per spec, as in a render worker)."""
    if not _BG:
        yy, xx = np.mgrid[0:1080, 0:1920]
        _BG.append(np.dstack([(xx // 3 + yy // 5) % 256, (xx // 7 * 3 + 40) % 256, (yy // 2 + xx // 11) % 256]).astype(np.uint8))
    key = json.dumps(spec, sort_keys=True)
    if key not in _PAINTERS:
        if len(_PAINTERS) > 8:
            _PAINTERS.clear()
        _PAINTERS[key] = SB.ScoreboardPainter(1920, 1080, spec)
    fr = _BG[0].copy()
    _PAINTERS[key].draw(fr, t, compact)
    return fr


FLIP = dict(mode="down", label="IZANAGI LEFT", style="blood")
SETTLE_CASES = {                                                       # name -> spec whose LAST event (or span edge) is at t = 0
    "first": dict(events=[dict(t=0.0, years=0)]),
    "tick": dict(start_years=10, events=[dict(t=0.0, years=11)]),
    "tick_digit_count": dict(start_years=999, moment_years=None, events=[dict(t=0.0, years=1000)]),
    "tick_half": dict(start_years=0, events=[dict(t=0.0, years=0.5)]),
    "tick_after_first": dict(events=[dict(t=-40.0, years=0), dict(t=0.0, years=13)]),
    "moment": dict(start_years=999, events=[dict(t=0.0, years=1000)]),
    "tick_after_moment": dict(start_years=999, events=[dict(t=-20.0, years=1000), dict(t=0.0, years=1001)]),
    "moment_beat": dict(start_years=5, moment_beat="bm", moment_text="A NEW ERA", events=[dict(t=0.0, years=6, beat="bm")]),
    "gold_from_start": dict(start_years=1000, gold_from_start=True, events=[dict(t=0.0, years=1001)]),
    "style_gold": dict(start_years=7, style="gold", events=[dict(t=0.0, years=8)]),
    "blood_countdown": dict(start_years=10, mode="down", style="blood", label="IZANAGI LEFT", moment_years=0, events=[dict(t=0.0, years=9)]),
    "countdown_moment": dict(start_years=1, mode="down", style="blood", moment_years=0, events=[dict(t=0.0, years=0)]),
    "flip": dict(start_years=100, events=[dict(t=0.0, years=3, flip=FLIP)]),
    "tick_after_flip": dict(start_years=100, events=[dict(t=-9.0, years=3, flip=FLIP), dict(t=0.0, years=2)]),
    "progress": dict(start_years=10, progress={"from": 0, "to": 100}, events=[dict(t=0.0, years=40)]),
    "ff_out": dict(start_years=10, preview=dict(years=1000, spans=[[-8.0, 0.0]]), events=[]),
    "ff_in": dict(start_years=10, preview=dict(years=1000, spans=[[0.0, 9000.0]]), events=[]),
    "ff_swap": dict(start_years=10, preview=dict(years=3, label="IZANAGI LEFT", style="blood", spans=[[-8.0, 0.0]]), events=[]),
}


def _moved(spec, d):
    out = dict(spec, events=[dict(e, t=e["t"] + d) for e in spec["events"]])
    if spec.get("preview"):
        out["preview"] = dict(spec["preview"], spans=[[a + d, b + d] for a, b in spec["preview"]["spans"]])
    return out


@pytest.mark.parametrize("name", sorted(SETTLE_CASES))
def test_settle_an_event_older_than_SETTLE_draws_the_same_badge_at_any_age(name):
    """THE proof of SETTLE_S: tau = SETTLE and tau = SETTLE + 500 s give the same pixels at the same shot-local time, for every
    kind of event (so the key may forget how old a settled event is)."""
    spec = SETTLE_CASES[name]
    near, far = _moved(spec, -C.SETTLE_S), _moved(spec, -C.SETTLE_S - 500.0)
    for t in (0.0, 1 / 30, 0.7, 2.9):                                  # shot-local times: the breathing glow runs on them
        for compact in (0.0, 1.0):
            assert np.array_equal(_draw(near, t, compact), _draw(far, t, compact)), (name, t, compact)
    assert not np.array_equal(_draw(_moved(spec, -0.5), 0.0), _draw(_moved(spec, -500.5), 0.0))        # ... and the test can see a live one


def test_settle_is_not_shorter_than_the_longest_finite_animation():
    # the moment: roll + hold + return, then 3 s of landing glow; a flip; the slide-in.  SETTLE must clear all of them
    longest = max(SB.MOMENT_ROLL + SB.MOMENT_HOLD_S + SB.MOMENT_RETURN_S, SB.MOMENT_ROLL + 3.0, SB.FLIP_S + 1.2, SB.SLIDE_S + 1.1)
    assert C.SETTLE_S >= longest + 20
    # the tick glow never ends (exp(-tau / 0.75)); at SETTLE it is below half an ulp of the smallest breathing term it is added to
    assert math.exp(-C.SETTLE_S / 0.75) * 0.62 < 0.5 * math.ulp((0.10 - 0.06) * 0.55)
    assert math.exp(-(C.SETTLE_S - 4) / 0.75) * 0.62 > 0.5 * math.ulp((0.10 - 0.06) * 0.55)             # ... and 4 s earlier it is not


def test_rebased_scoreboard_draws_what_the_true_distances_draw(fixed):
    """A whole history (first, ticks, flip-free moment, preview) seen from shots at many distances: the rebased spec (events
    clamped to rank-spaced times) and the spec with the true local times give the same frames."""
    spec = dict(start_years=10, moment_years=1000, preview=dict(years=1000, spans=[[S(6300), S(16300)]]),
                events=[dict(t=S(7200), years=11, beat="a"), dict(t=S(40000), years=500, beat="b"), dict(t=S(99792), years=1000, beat="c"),
                        dict(t=S(450000), years=1001, beat="d"), dict(t=S(450300), years=1002, beat="e")])
    lo = TB.units(C.SETTLE_S)
    for f0, n in ((0, 63), (63, 100), (375, 556), (3327 - 960, 60), (3327, 90), (3327 + 1, 90), (4460, 40), (4470, 60), (14900, 90), (15001, 30), (30000, 60)):
        org = f0 * 100
        true = _moved(spec, -f0 / 30)
        true = dict(true, events=[dict(e, t=S(TB.units(x["t"]) - org)) for e, x in zip(true["events"], spec["events"])],
                    preview=dict(spec["preview"], spans=[[S(6300 - org), S(16300 - org)]]))
        reb = C.rebase_scoreboard(spec, TB, org, n)
        ts = [e["t"] for e in reb["events"]]
        assert ts == sorted(ts) and len(set(ts)) == len(ts)             # order (and so each event's idx) is kept
        assert all(a["t"] == b["t"] for a, b in zip(reb["events"], true["events"]) if -lo <= TB.units(b["t"]) <= n * 100 + TB.units(C.FUTURE_S))
        for i in sorted({0, 1, n // 2, n - 1}):
            assert np.array_equal(_draw(true, i / 30), _draw(reb, i / 30)), (f0, i)
    # the rebased spec of a settled shot is the same wherever the programme before it grew
    a = C.rebase_scoreboard(spec, TB, 30000 * 100, 60)
    b = C.rebase_scoreboard(_moved(spec, 17 / 30) | {"events": [dict(e, t=S(TB.units(e["t"]) + 1700)) for e in spec["events"]],
                                                     "preview": dict(spec["preview"], spans=[[S(6300 + 1700), S(16300 + 1700)]])}, TB, 30017 * 100, 60)
    assert a == b


def test_flash_forward_spans_far_edges_are_clamped_without_changing_the_look(fixed, tmp_path):
    from copycat.vfx import flash_forward_k
    e = grid_edit(sb=False)
    e["flash_forward"] = [[S(6300), S(93100)], [S(120000), S(121000)]]
    jobs, _ = _keys(e, tmp_path)
    seen = 0
    for j in jobs:
        lj, org, n = C.localise(j), j["f0"] * 100, j["f1"] - j["f0"]
        true = [[S(TB.units(a) - org), S(TB.units(b) - org)] for a, b in e["flash_forward"]]
        for i in range(n):
            assert flash_forward_k(i / 30, lj["ff"] or []) == flash_forward_k(i / 30, true)
        seen += bool(lj["ff"])
    assert seen == 8 and C.localise(jobs[8])["ff"] is None            # shots the spans cannot reach carry none
    assert C.localise(jobs[3])["ff"] == [[-C.FF_FAR_S, round(105 / 30 + C.FF_FAR_S, 6)]]       # deep inside a long span: no distance left


# --------------------------------------------------------------------------- pixels (small frames, synthetic pictures)
def test_equal_keys_are_equal_pixels_and_a_chunk_is_its_shot(fixed, tmp_path):
    vault = _vault(tmp_path, real=True)
    out = {}
    for K in (0, 17):
        jobs, _t = C.build_jobs(grid_edit(K, "kinetic", renumber=bool(K)), 480, 270, tmp_path, vault)
        out[K] = {j["skey"]: j for j in jobs}, _by_shot(C.segment_jobs(jobs))
    (ja, ka), (jb, kb) = out[0], out[17]
    for key, frames in (("b009#0", (0, 37, 99)), ("b011#0", (0, 60, 119)), ("b002#0", (0, 5, 99))):       # settled scoreboard; fade-out; dissolve + flash-forward
        assert ka[key] == kb[key] and ja[key]["shot"]["id"] != jb[key]["shot"]["id"] or key == "b002#0"
        ca, cb = C.SegmentContext(ja[key]), C.SegmentContext(jb[key])
        for i in frames:
            assert np.array_equal(ca.frame(i), cb.frame(i)), (key, i)
    long = ja["b005#0"]                                                # 556 frames, rendered as two chunks
    (a0, a1), (b0, b1) = C.chunk_ranges(long["shot"], 556)
    whole, part = C.SegmentContext(long), C.SegmentContext(dict(long, i0=b0, i1=b1))
    assert a1 == b0 and all(np.array_equal(whole.frame(i), part.frame(i)) for i in (b0, b0 + 1, b1 - 1))
    g0 = C.SegmentContext(ja["b009#0"]).frame(0)                       # the frame is not blank: picture, caption and badge are in it
    assert g0.std() > 20


@pytest.mark.parametrize("style", [None, "kinetic"])
def test_shot_timebase_draws_the_absolute_frame_when_the_seeds_are_equal(fixed, tmp_path, monkeypatch, style):
    """The look: the same edit rendered in both timebases, with the things that are MEANT to differ taken out (grain phase,
    seeds: the ids are made equal; no scoreboard glow phase).  What is left is float rounding: at most one level.  Covers the
    dissolve's previous-shot frame, whose captions are drawn at local frame -1 (negative local time)."""
    monkeypatch.setenv("COPYCAT_NOGRAIN", "1")
    monkeypatch.setattr(W, "load", lambda pid: None)
    vault = _vault(tmp_path, real=True)
    cuts = [0, 30, 62, 90, 141, 200]                                  # tenths of a second: whole ms and whole frames
    shots = [dict(id=f"b{k + 1:03d}#0", key=f"b{k + 1:03d}#0", start=a / 10, end=b / 10, type="still", asset_id=f"t_{k % 3}", asset_path=None,
                  layout="fill", focus=[0.5, 0.4], camera=("slow_push_in", "pan_lr", "drift_up")[k % 3], vfx=[], transition_in="dissolve" if k in (1, 3) else "cut",
                  treatment="anime", accent=None, beat_id=f"b{k + 1:03d}", speaker="NARRATOR", chapter="ch1", card=None)
             for k, (a, b) in enumerate(zip(cuts, cuts[1:]))]
    caps = [dict(start=0.3, end=3.0, text="Nobody saw it coming, not even him.", speaker="NARRATOR"),
            dict(start=3.0, end=6.1, text="I did! I saw ALL of it.", speaker="ASTA"),
            dict(start=6.3, end=9.0, text="Then you should have said so.", speaker="YAMI"),
            dict(start=9.0, end=13.9, text="He had said so. Twice. Nobody listens to the quiet ones.", speaker="NARRATOR")]
    edit = dict(id="_tbtest", width=480, height=270, fps=30, duration=20.0, shots=shots, captions=caps, fade={"in": 0.4, "out": 1.0})
    if style:
        edit["caption_style"] = style
    ja, _ = C.build_jobs(edit, 480, 270, tmp_path, vault)
    jb, _ = C.build_jobs(dict(edit, timebase="shot", anchors=[0.0, 3.0, 6.3, 9.0]), 480, 270, tmp_path, vault)
    assert jb[1]["pcaps"] and jb[3]["pcaps"] and C.localise(jb[1])["pcaps"][0]["start"] < 0       # a page is still up when the dissolve starts
    for k, frames in ((0, (0, 5, 45, 89)), (1, (0, 1, 3, 9, 40)), (3, (0, 2, 9, 100)), (4, (150, 176))):
        ca, cb = C.SegmentContext(ja[k]), C.SegmentContext(jb[k])
        for i in frames:
            a, b = ca.frame(i).astype(int), cb.frame(i).astype(int)
            assert np.abs(a - b).max() <= 1, (k, i)
    assert np.abs(C.SegmentContext(ja[1]).frame(3).astype(int) - C.SegmentContext(ja[1]).frame(9).astype(int)).max() > 30     # the dissolve is visible


# --------------------------------------------------------------------------- mapper: exact timing
def _timing(K=0, at=1, snap=30):
    """timing.json of a small programme as the audio engine writes it with the snap on (ms-rounded); every start from beat
    index `at` on is K frames later."""
    rows = [("b1", 9, 3400), ("b2", 120, 6100), ("b3", 324, 5033), ("b4", 539, 2967), ("b5", 661, 4100)]       # (id, frame, clip ms)
    beats = []
    for i, (bid, f, ms) in enumerate(rows):
        start = round((f + (K if i >= at else 0)) / 30, 3)
        beats.append(dict(id=bid, speaker="NARRATOR", chapter="c1", start=start, end=round(start + ms / 1000, 3), text="Hello there."))
    t = dict(duration=round(beats[-1]["end"] + 0.6, 3), beats=beats, cards=[],
             counters=[dict(beat="b3", time=round(beats[2]["end"] + 0.25, 3), years=5, roll_start=round(beats[2]["end"] - 0.2, 3))],
             stamps=[dict(beat="b4", time=round(beats[3]["start"] + 0.45, 3))])
    if snap:
        t["snap_fps"] = snap
    return t


def _units(t):
    q = TB.quantise
    return ([(q(b["start"]), q(b["end"])) for b in t["beats"]], q(t["counters"][0]["time"]), q(t["counters"][0]["roll_start"]),
            q(t["stamps"][0]["time"]), q(t["duration"]))


@pytest.mark.parametrize("K", SHIFTS)
def test_exact_timing_moves_by_whole_frames_from_ms_rounded_seconds(K):
    a, b = _units(M.exact_timing(_timing(0), TB)), _units(M.exact_timing(_timing(K), TB))
    assert a[0][0] == (900, 900 + 3400 * 3)                           # frame 9; the clip length in whole ms
    assert b[0][0] == a[0][0] and all((s1 - s0, e1 - e0) == (K * 100, K * 100) for (s0, e0), (s1, e1) in zip(a[0][1:], b[0][1:]))
    assert tuple(y - x for x, y in zip(a[1:], b[1:])) == (K * 100,) * 4       # counter, roll start, stamp and programme end move with their beat
    # ... which the ms values themselves do not do (a frame is 33.333 ms): this is why the edit is not written in ms
    ms = lambda t: [round(x["start"] * 1000) for x in t["beats"]]
    if K % 3:
        assert len({y - x for x, y in zip(ms(_timing(0))[1:], ms(_timing(K))[1:])}) > 1
    assert M.exact_timing(_timing(K), TB)["_anchors"] == [0] + [s for s, _ in b[0]]


def test_exact_timing_refuses_audio_assembled_without_the_snap():
    with pytest.raises(ValueError, match="snap_fps"):
        M.exact_timing(_timing(snap=None), TB)
    t = _timing()
    t["beats"][2]["start"] += 0.004
    with pytest.raises(ValueError, match="not on a frame"):
        M.exact_timing(t, TB)


def test_snap_timing_pads_up_never_shortens_and_is_idempotent():
    raw = dict(duration=20.5, cards=[dict(chapter="c2", start=9.019, end=11.119)],
               beats=[dict(id="a", start=0.35, end=3.764, text="x"), dict(id="b", start=4.001, end=8.8, text="y"), dict(id="c", start=11.119, end=15.05, text="z"),
                      dict(id="d", start=14.98, end=19.9, text="w")],                                   # d overlaps c (banter)
               counters=[dict(beat="b", time=9.05, years=3)], stamps=[dict(beat="c", time=11.569)])
    t = M.snap_timing(raw, 30)
    rows = sorted(t["beats"] + t["cards"], key=lambda r: r["start"])
    old = sorted(raw["beats"] + raw["cards"], key=lambda r: r["start"])
    assert t["snap_fps"] == 30 and all(abs(r["start"] * 30 - round(r["start"] * 30)) < 0.016 for r in rows)
    assert all(round((r["end"] - r["start"]) * 1000) == round((o["end"] - o["start"]) * 1000) for r, o in zip(rows, old))       # no clip shortened
    shift = [round((r["start"] - o["start"]) * 1000) for r, o in zip(rows, old)]
    assert shift == sorted(shift) and shift[0] >= 0 and all(b - a < 34 for a, b in zip([0] + shift, shift))      # each start padded by < 1 frame
    assert round((t["counters"][0]["time"] - t["beats"][1]["end"]) * 1000) == 250 and round((t["stamps"][0]["time"] - t["beats"][2]["start"]) * 1000) == 450
    assert M.snap_timing(t, 30) == t                                   # already on the grid: nothing moves
    longer = M.snap_timing(t, 30, longer={"b": 0.61})
    assert round((longer["beats"][1]["end"] - longer["beats"][1]["start"]) * 1000) == round((t["beats"][1]["end"] - t["beats"][1]["start"]) * 1000) + 610
    moved = {round(x["start"] * 30) - round(y["start"] * 30) for x, y in zip(longer["beats"][2:] + longer["cards"], t["beats"][2:] + t["cards"])}
    assert moved == {19} and longer["beats"][0] == t["beats"][0]       # 0.61 s later -> the next frame boundary: 19 frames, all of them
    assert round((longer["counters"][0]["time"] - longer["beats"][1]["end"]) * 1000) == 250          # the landing click stays after the line
    M.exact_timing(longer, TB)


# --------------------------------------------------------------------------- mapper: cuts and sticky assignments
def _asset(i, subs, **kw):
    d = dict(id=i, path=f"x/{i}.jpg", domain="anime_black_clover", kind="anime_still", source="fandom", file_title=f"File:{i}", caption="", page="",
             width=1920, height=1080, tags=dict(subjects=list(subs), location=None, mood=["quiet"], shotType="medium", aspectRatio="16:9"),
             focus=[0.5, 0.4], quality=0.8)
    d.update(kw)
    return d


def _beat(bid, subjects_list, speaker="NARRATOR"):
    vis = [dict(subjects=s, location=None, mood="quiet", shot="medium", query=" ".join(s), non_canon=False) for s in subjects_list]
    return dict(id=bid, speaker=speaker, text="Hello there.", emotion="x", pause_after_ms=200, visuals=vis, camera="slow_push_in", vfx=[], sfx=[])


BEATS = [_beat("b1", [["asta"]]), _beat("b2", [["yuno"], ["asta"]]), _beat("b3", [["yami"], ["asta"]]), _beat("b4", [["noelle"]]), _beat("b5", [["asta"]])]
SCRIPT = dict(id="t", domain="anime_black_clover", target_wpm=160, chapters=[dict(id="c1", numeral=None, title=None, card_seconds=0, music="", beats=BEATS)])
ASSETS = [_asset("a1", ["asta"]), _asset("a2", ["asta"], quality=0.7), _asset("a3", ["asta"], quality=0.6), _asset("y1", ["yuno"]), _asset("y2", ["yuno"], quality=0.5),
          _asset("m1", ["yami"]), _asset("n1", ["noelle"]), _asset("n2", ["noelle"], quality=0.4)]


def _map(monkeypatch, timing, previous=None, overrides=None, assets=ASSETS):
    """The mapper's shot-timebase path on the tiny synthetic vault (the same calls _run makes, no files)."""
    monkeypatch.setattr(M, "TB", TB)
    M.configure("black-clover", SCRIPT, {}, "t")
    M.P["wl"] = None
    overrides = overrides or {}
    timing = M.exact_timing(timing, TB)
    slots, _ = M.build_skeleton(SCRIPT, timing)
    M.snap_slots(slots, TB)
    assets = AssetDomainGate("anime_black_clover").filter(assets)
    by_id, sc = {a["id"]: a for a in assets}, M.Scorer(assets)
    A = M.Assigner(slots, assets, sc, {})
    key_slot = {M.slot_key(s): i for i, s in enumerate(slots)}
    pinned = {key_slot[k]: ov["asset_id"] for k, ov in overrides.items() if ov.get("asset_id")}
    for i, aid in pinned.items():
        A.cand[i] = [aid] + A.cand[i]
        A.base[i].setdefault(aid, 9.0)
        A.pinned[i] = aid
        A._set(i, aid)
    sticky = M.sticky_slots(slots, previous, TB.fps) if previous else {}
    held, lost = M.pin_sticky(A, slots, sticky, pinned, by_id, sc)
    A.run()
    for i in held:
        A.pinned.pop(i, None)
    shots = M.finish_shots(M.build_shots(slots, A.assign, by_id, overrides, sticky=sticky), slots, overrides)
    M.apply_sticky(shots, overrides, sticky)
    rep = M.sticky_report(shots, slots, sticky, previous, lost, TB, "prev")
    return dict(timebase="shot", fps=30, shots=shots), rep, slots


def _cut_outcomes(shifts):
    seen = set()
    for K in shifts:
        t = _timing(0)
        for b in t["beats"]:                                           # the whole programme K frames later
            d = round((b["end"] - b["start"]) * 1000)
            b["start"] = round((round(b["start"] * 30) + K) / 30, 3)
            b["end"] = round(b["start"] + d / 1000, 3)
        t["duration"] = round(t["beats"][-1]["end"] + 0.6, 3)
        t.pop("counters"), t.pop("stamps")
        slots, _ = M.build_skeleton(SCRIPT, M.exact_timing(t, TB))
        M.snap_slots(slots, TB)
        seen.add(tuple((M.slot_key(s), M._nframes(s["start"], s["end"], 30)) for s in slots if s["beat_id"] != "b1"))
    return seen


def test_cuts_fall_the_same_way_wherever_the_beat_sits(monkeypatch):
    """b2's picture is 204 frames for two cuts: 3.4 s each, exactly the MIN_CUT_MAIN threshold; b3's is 215 frames, its middle
    cut a half frame.  Plain float subtraction decides both by the last bit, i.e. by the place; the TIE bias must not."""
    monkeypatch.setattr(M, "TB", TB)
    M.configure("black-clover", SCRIPT, {}, "t")
    seen = _cut_outcomes(range(0, 600))
    assert len(seen) == 1
    cuts = dict(next(iter(seen)))
    assert (cuts["b2#0"], cuts["b2#1"]) == (102, 102) and (cuts["b3#0"], cuts["b3#1"]) == (108, 107)       # two cuts kept; the half frame went up
    monkeypatch.setattr(M, "TIE", 0.0)                                # the bias is what does it: without it the place decides
    assert len(_cut_outcomes(range(0, 600))) > 1


def test_shot_times_are_exact_grid_values_and_shots_carry_their_key(monkeypatch):
    edit, rep, _ = _map(monkeypatch, _timing(0))
    for s in edit["shots"]:
        assert TB.units(s["start"]) % 100 == 0 and s["key"] == f"{s['beat_id']}#{s['key'].split('#')[1]}" and round(s["start"], 6) == s["start"]
    assert rep["kept"] == 0 and rep["resolved"] == len(edit["shots"]) and {d["why"] for d in rep["detail"]} == {"no previous edit"}
    assert C.exact_frames(dict(edit, anchors=[]), TB)[0][0] == 0


def test_sticky_keeps_every_unchanged_slot_and_solves_the_changed_beat_again(monkeypatch):
    a, _, _ = _map(monkeypatch, _timing(0), overrides={"b5#0": {"asset_id": "a3"}, "b4#0": {"asset_id": "n2"}})
    ka = {s["key"]: s for s in a["shots"]}
    assert ka["b4#0"]["asset_id"] == "n2" and ka["b5#0"]["asset_id"] == "a3"
    # b3 gets 18 frames longer; the pins are gone from the overrides: a fresh solve would take the better frames n1 / a1
    longer = M.snap_timing(_timing(0), 30, longer={"b3": 0.6})
    fresh, _, _ = _map(monkeypatch, longer)
    assert {s["key"]: s["asset_id"] for s in fresh["shots"]}["b4#0"] == "n1"
    b, rep, _ = _map(monkeypatch, longer, previous=a)
    kb = {s["key"]: s for s in b["shots"]}
    again = {d["key"]: d["why"] for d in rep["detail"]}
    assert set(again) == {"b3#0", "b3#1"} and all(w.startswith("length ") for w in again.values())
    assert rep["kept"] == len(b["shots"]) - 2 and rep["previous"] == "prev"
    for k in set(kb) - set(again):                                    # the same shot apart from its place (and b4 / b5 moved 18 frames)
        assert M._portable(ka[k], TB) == M._portable(kb[k], TB)
    assert TB.units(kb["b4#0"]["start"]) - TB.units(ka["b4#0"]["start"]) == 1800
    # an explicit override wins over the sticky frame, and the report says the shot changed
    c, rep, _ = _map(monkeypatch, longer, previous=a, overrides={"b4#0": {"asset_id": "n1", "camera": "pan_lr"}})
    kc = {s["key"]: s for s in c["shots"]}
    assert (kc["b4#0"]["asset_id"], kc["b4#0"]["camera"]) == ("n1", "pan_lr")
    assert "asset_id" in {d["key"]: d["why"] for d in rep["detail"]}["b4#0"]


def test_a_sticky_frame_that_cannot_be_kept_is_reported_not_silently_replaced(monkeypatch):
    a, _, _ = _map(monkeypatch, _timing(0), overrides={"b4#0": {"asset_id": "n2"}})
    b, rep, _ = _map(monkeypatch, _timing(0), previous=a, assets=[x for x in ASSETS if x["id"] != "n2"])
    why = {d["key"]: d["why"] for d in rep["detail"]}
    assert set(why) == {"b4#0"} and "n2 not kept: no longer in the approved set" in why["b4#0"] and "asset_id" in why["b4#0"]
    assert {s["key"]: s["asset_id"] for s in b["shots"]}["b4#0"] == "n1"


def test_project_switch_reads_config_and_rejects_typos(tmp_path, monkeypatch):
    monkeypatch.setattr(M, "ROOT", tmp_path)
    proj = tmp_path / "copycat/projects/p"
    proj.mkdir(parents=True)
    assert M.project_timebase("p") == "absolute"                      # no file, no key: the old behaviour
    (proj / "shot_overrides.json").write_text(json.dumps({"_config": {"timebase": "shot"}, "b1#0": {"asset_id": "x"}}))
    assert M.project_timebase("p") == "shot"
    (proj / "shot_overrides.json").write_text(json.dumps({"_config": {"timebase": "shots"}}))
    with pytest.raises(ValueError, match="timebase"):
        M.project_timebase("p")
    assert M._rt(1.23449) == 1.234                                     # outside a shot-timebase run the mapper writes ms, as always


# --------------------------------------------------------------------------- audio: the frame snap
def _chapters():
    b = lambda i, text, pause: dict(id=f"b{i}", speaker="NARRATOR", text=text, pause_after_ms=pause)
    return [dict(id="cold_open", beats=[b(1, "One.", 200), b(2, "Two.", 350)]),
            dict(id="ch1", card_seconds=2.1, numeral="I", title="T", beats=[b(3, "Three.", 120), b(4, "Four.", 500), b(5, "Five.", 200)])]


def test_audio_snap_puts_every_start_on_a_frame_and_only_adds_silence():
    AD = pytest.importorskip("copycat.audio_drama")
    sr, step = 48000, 1600
    dur = {"b1": 150_001, "b2": 97_777, "b3": 48_000, "b4": 201_234, "b5": 77_000}
    off = AD.build_timeline(_chapters(), dur, lead_in=0.35, tail=0.6)
    assert off == AD.build_timeline(_chapters(), dur, lead_in=0.35, tail=0.6, snap_fps=None) and "snap_fps" not in off
    t, want = int(round(0.35 * sr)), []                               # off = the plain sample arithmetic, as before the switch existed
    for ch in _chapters():
        if ch.get("card_seconds"):
            t += int(round(ch["card_seconds"] * sr))
        for b in ch["beats"]:
            want.append((round(t / sr, 3), round((t + dur[b["id"]]) / sr, 3)))
            t += dur[b["id"]] + int(round(off["beats"][len(want) - 1]["pause_ms"] * sr / 1000))
    assert [(b["start"], b["end"]) for b in off["beats"]] == want
    on = AD.build_timeline(_chapters(), dur, lead_in=0.35, tail=0.6, snap_fps=30)
    assert on["snap_fps"] == 30
    rows = on["beats"] + on["cards"]
    assert all(abs(r["start"] * 30 - round(r["start"] * 30)) < 0.016 for r in rows)                        # ms-rounded frame boundaries
    pads = [round((a["start"] - b["start"]) * 1000) for a, b in zip(on["beats"], off["beats"])]
    assert pads == sorted(pads) and pads[0] >= 0 and all(y - x <= 34 for x, y in zip([0] + pads, pads))      # padded up, < 1 frame per start
    assert all(round((b["end"] - b["start"]) * 1000) == round(dur[b["id"]] / sr * 1000) for b in on["beats"])       # clip length in ms, wherever it sits
    M.exact_timing(dict(on, duration=on["duration"]), TB)             # what the mapper needs
    # one clip 0.5 s + 7 samples longer: everything after it moves by the same whole number of frames, nothing else changes
    longer = AD.build_timeline(_chapters(), dict(dur, b2=dur["b2"] + 24_007), lead_in=0.35, tail=0.6, snap_fps=30)
    ua, ub = M.exact_timing(on, TB), M.exact_timing(longer, TB)
    q = TB.quantise
    d = q(ub["beats"][2]["start"]) - q(ua["beats"][2]["start"])
    assert d in (1500, 1600) and [q(y["start"]) - q(x["start"]) for x, y in zip(ua["beats"], ub["beats"])] == [0, 0, d, d, d]
    assert [q(y["end"]) - q(y["start"]) - q(x["end"]) + q(x["start"]) for x, y in zip(ua["beats"], ub["beats"])] == [0, 1500, 0, 0, 0]
    assert q(ub["duration"]) - q(ua["duration"]) == d
    with pytest.raises(ValueError):
        AD.build_timeline(_chapters(), dur, lead_in=0.35, tail=0.6, sr=44100, snap_fps=24000 / 1001)


# --------------------------------------------------------------------------- words: the cache key
def test_word_cache_key_is_the_text_and_the_clip_not_the_place():
    b = dict(id="b7", text="Then stand up.", start=12.333, end=15.101)
    moved = dict(b, start=12.933, end=15.701)
    assert W.beat_key(b) == W.beat_key(moved)
    assert W.beat_key(b) != W.beat_key(dict(b, text="Then stand down.")) and W.beat_key(b) != W.beat_key(dict(b, end=15.2))
    row = dict(id="b7", speaker="YAMI", start=12.333, end=15.101, method="align", key=W.beat_key(b),
               words=[dict(w="Then", start=12.401, end=12.7), dict(w="stand", start=12.75, end=13.3), dict(w="up.", start=13.36, end=15.101)])
    got = W._reuse(row, moved, None)                                  # the cached row at the beat's new place: same offsets, to the ms
    assert got["start"] == 12.933 and [(w["start"], w["end"]) for w in got["words"]] == [(13.001, 13.3), (13.35, 13.9), (13.96, 15.701)]
    assert got["key"] == W.beat_key(moved) and got["method"] == "align"
    assert W._reuse(row, b, None) == row                              # unmoved: byte-identical (words.json is rewritten the same)
    legacy = dict(row, key=W._legacy_key(b))                          # rows written before the key forgot the place stay valid
    assert W._reuse(legacy, moved, None)["words"] == got["words"]
    assert W._reuse(row, dict(moved, text="Then stand down."), None) is None        # other words: align again
    assert W._reuse(row, dict(moved, end=15.9), None) is None                       # another take (longer clip): align again
    assert W._reuse(dict(row, clip="a.mp3"), moved, "b.mp3") is None                # re-voiced, same length: align again
    assert W._reuse(dict(row, clip="a.mp3"), moved, "a.mp3")["clip"] == "a.mp3"
