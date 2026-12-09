"""Independent regression review (2026-12): sticky mapper assignments (CONTRACT section 34) against the rules a fresh map enforces.

``python -m copycat.mapper <id>`` in a shot-timebase project is sticky by default (previous = the project's own edit.json), so
whatever a kept slot carries over silently is what the next render shows.  ``xfail(strict=True)`` = a demonstrated defect.
"""
import pytest

from copycat import mapper as M

import test_timebase as T


def _shots(edit):
    return {s["key"]: s for s in edit["shots"] if s.get("key")}


# Fixed 2026-12 (were xfail): pin_sticky now holds a previous frame only while it is a candidate of the cut (Assigner.base) and
# reports "no longer fits the cut: ..." otherwise; transition_in / vfx are never carried, finish_shots decides them for every map.
def test_a_changed_visual_in_the_script_is_not_overruled_by_the_previous_frame(monkeypatch):
    """The writer changes what beat b4 shows (noelle -> yami); the audio is untouched, so the cut keeps its key and length."""
    a, _, _ = T._map(monkeypatch, T._timing(0))
    assert _shots(a)["b4#0"]["asset_id"] == "n1"                       # a noelle frame
    beats = list(T.BEATS)
    beats[3] = T._beat("b4", [["yami"]])
    monkeypatch.setattr(T, "SCRIPT", dict(T.SCRIPT, chapters=[dict(T.SCRIPT["chapters"][0], beats=beats)]))
    fresh, _, _ = T._map(monkeypatch, T._timing(0))
    assert _shots(fresh)["b4#0"]["asset_id"] != "n1"                   # no fresh map would put noelle on a yami cut
    b, rep, _ = T._map(monkeypatch, T._timing(0), previous=a)
    reported = {d["key"] for d in rep["detail"]}
    assert _shots(b)["b4#0"]["asset_id"] != "n1" or "b4#0" in reported
    assert "n1 not kept: no longer fits the cut: " in {d["key"]: d["why"] for d in rep["detail"]}["b4#0"]


def test_a_retagged_frame_is_not_kept_on_a_cut_it_no_longer_fits(monkeypatch):
    """Curation fixes a wrong tag (a1 does not show asta after all; the whitelist equivalent: a label that no longer allows the
    beat).  The frame stays approved, so 'left the approved set' does not catch it."""
    a, _, _ = T._map(monkeypatch, T._timing(0))
    assert _shots(a)["b1#0"]["asset_id"] == "a1"
    assets = [dict(x, tags=dict(x["tags"], subjects=["noelle"])) if x["id"] == "a1" else x for x in T.ASSETS]
    fresh, _, _ = T._map(monkeypatch, T._timing(0), assets=assets)
    assert _shots(fresh)["b1#0"]["asset_id"] != "a1"
    b, rep, _ = T._map(monkeypatch, T._timing(0), previous=a, assets=assets)
    reported = {d["key"] for d in rep["detail"]}
    assert _shots(b)["b1#0"]["asset_id"] != "a1" or "b1#0" in reported
    assert "a1 not kept: no longer fits the cut: " in {d["key"]: d["why"] for d in rep["detail"]}["b1#0"]


def test_a_kept_still_after_a_new_chapter_card_dissolves_like_a_fresh_map(monkeypatch):
    a, _, _ = T._map(monkeypatch, T._timing(0))
    assert _shots(a)["b3#0"]["transition_in"] == "cut"
    b_ = T.BEATS                                                       # the chapter is split before b3: a 2 s card (60 frames) goes in
    script = dict(T.SCRIPT, chapters=[dict(id="c1", numeral=None, title=None, card_seconds=0, music="", beats=b_[:2]),
                                      dict(id="c2", numeral="II", title="Two", card_seconds=2.0, music="", beats=b_[2:])])
    t = T._timing(60, at=2)
    for row in t["beats"][2:]:
        row["chapter"] = "c2"
    t["cards"] = [dict(chapter="c2", numeral="II", title="Two", start=round(324 / 30, 3), end=round(384 / 30, 3))]
    monkeypatch.setattr(T, "SCRIPT", script)
    fresh, _, _ = T._map(monkeypatch, t)
    k = [s.get("key") or s["type"] for s in fresh["shots"]]
    assert k[k.index("b3#0") - 1] == "card" and _shots(fresh)["b3#0"]["transition_in"] == "dissolve"     # the house rule
    b, _rep, _ = T._map(monkeypatch, t, previous=a)
    assert _shots(b)["b3#0"]["asset_id"] == _shots(a)["b3#0"]["asset_id"]                                  # the frame is kept (fine)
    assert _shots(b)["b3#0"]["transition_in"] == "dissolve"


# --------------------------------------------------------------------------- held
def test_a_kept_frame_never_breaks_the_repetition_lock_of_a_newly_pinned_neighbour(monkeypatch):
    """Held: an explicit pin wins, and a sticky frame that would now sit inside the lock of that pin is dropped with its reason."""
    a, _, _ = T._map(monkeypatch, T._timing(0))
    ka = _shots(a)
    assert (ka["b2#1"]["asset_id"], ka["b3#1"]["asset_id"]) == ("a2", "a3")
    b, rep, _ = T._map(monkeypatch, T._timing(0), previous=a, overrides={"b2#1": {"asset_id": "a3"}})     # a3 moves next door
    kb = _shots(b)
    assert kb["b2#1"]["asset_id"] == "a3" and kb["b3#1"]["asset_id"] != "a3"
    why = {d["key"]: d["why"] for d in rep["detail"]}
    assert "a3 not kept" in why["b3#1"] and "already used" in why["b3#1"]
    ids = [s.get("asset_id") for s in b["shots"]]
    for i, x in enumerate(ids):                                        # no frame twice within the lock
        assert x is None or x not in ids[max(0, i - 2):i]


def test_fresh_and_a_missing_previous_solve_everything_again(monkeypatch):
    """Held: previous=None in _map (what --fresh / "none" does in run) keeps nothing; the report says so."""
    a, rep, _ = T._map(monkeypatch, T._timing(0), overrides={"b4#0": {"asset_id": "n2"}})
    assert rep["kept"] == 0
    b, rep, _ = T._map(monkeypatch, T._timing(0))
    assert _shots(b)["b4#0"]["asset_id"] == "n1" and rep["kept"] == 0 and {d["why"] for d in rep["detail"]} == {"no previous edit"}


def test_a_beat_with_another_cut_count_or_length_is_solved_again(monkeypatch):
    """Held: sticky_slots keeps a slot only when key, kind of shot and length in frames are all equal."""
    a, _, slots = T._map(monkeypatch, T._timing(0))
    st = M.sticky_slots(slots, a, 30)
    assert len(st) == len([s for s in slots if s["type"] != "card"])
    shorter = M.snap_timing(T._timing(0), 30, longer={"b2": -0.5})    # b2: 3.4 s per cut was the minimum -> one cut now
    b, rep, slots2 = T._map(monkeypatch, shorter, previous=a)
    keys2 = [M.slot_key(s) for s in slots2]
    assert "b2#0" in keys2 and "b2#1" not in keys2
    why = {d["key"]: d["why"] for d in rep["detail"]}
    assert why["b2#0"].startswith("length 102 -> ") and set(why) <= {"b2#0", "b5#0"}
    ka, kb = _shots(a), _shots(b)
    assert ka["b5#0"]["asset_id"] is None                              # b5 had no frame to keep: the frame b2#1 released may go there
    assert all(ka[k]["asset_id"] == kb[k]["asset_id"] for k in kb if k not in why) and rep["kept"] == len(keys2) - len(why)
    ids = [s.get("asset_id") for s in b["shots"]]
    for i, x in enumerate(ids):                                        # the kept neighbours and the re-solved cut respect the lock
        assert x is None or x not in ids[max(0, i - 2):i]


# --------------------------------------------------------------------------- added with the fixes: script signatures
def _with_sigs(edit, slots):
    """The previous edit as mapper.run writes it: with "script_sig" (T._map returns the shots only)."""
    return dict(edit, script_sig=M.script_sigs(slots))


def _rescript(monkeypatch, k, **kw):
    beats = list(T.BEATS)
    beats[k] = dict(beats[k], **kw)
    monkeypatch.setattr(T, "SCRIPT", dict(T.SCRIPT, chapters=[dict(T.SCRIPT["chapters"][0], beats=beats)]))


def test_script_signature_does_not_depend_on_the_place_and_an_unchanged_script_keeps_everything(monkeypatch):
    a, _, slots = T._map(monkeypatch, T._timing(0))
    _, _, moved = T._map(monkeypatch, T._timing(17))
    assert M.script_sigs(slots) == M.script_sigs(moved) and set(M.script_sigs(slots)) == set(_shots(a))
    assert all(len(v) == 10 for v in M.script_sigs(slots).values())
    b, rep, _ = T._map(monkeypatch, T._timing(17), previous=_with_sigs(a, slots))
    why = {d["key"]: d["why"] for d in rep["detail"]}                             # b1's picture ends 17 frames later; nothing else changed
    assert set(why) == {"b1#0"} and why["b1#0"].startswith("length ") and rep["kept"] == len(_shots(b)) - 1
    c, rep, _ = T._map(monkeypatch, T._timing(0), previous=_with_sigs(a, slots))
    assert rep["resolved"] == 0 and rep["kept"] == len(_shots(c)) and c["shots"] == a["shots"]


@pytest.mark.parametrize("field, value", [("camera", "pan_lr"), ("text", "Hello there, again."), ("speaker", "ASTA"), ("emotion", "furious")])
def test_a_beat_whose_script_changed_is_solved_again_although_its_frame_still_fits(monkeypatch, field, value):
    """The frame n1 is still a perfect candidate of b4 (the visuals did not change), so the candidate test alone would keep
    the cut and with it the camera the previous edit chose for the OLD script.  The signature says the beat changed."""
    a, _, slots = T._map(monkeypatch, T._timing(0))
    prev = _with_sigs(a, slots)
    _rescript(monkeypatch, 3, **{field: value})
    fresh, _, _ = T._map(monkeypatch, T._timing(0))
    b, rep, slots_b = T._map(monkeypatch, T._timing(0), previous=prev)
    keys = [M.slot_key(sl) for sl in slots_b]
    st = M.sticky_slots(slots_b, prev, 30)
    assert sorted(keys[i] for i in st) == sorted(set(keys) - {"b4#0"})           # every other slot is kept
    for f in ("asset_id", "camera", "speaker", "transition_in", "vfx"):
        assert _shots(b)["b4#0"][f] == _shots(fresh)["b4#0"][f]
    why = {d["key"]: d["why"] for d in rep["detail"]}
    if field in ("camera", "speaker"):                                           # these are on the shot: the result differs, the report says why
        assert why["b4#0"].startswith("script changed") and _shots(b)["b4#0"][field] == value
    assert set(why) <= {"b4#0", "b5#0"} and rep["kept"] >= len(keys) - 2          # (b5 follows b4: its camera may alternate)
    # a previous edit from before the signatures: a cut is verified by the candidate test only (the documented migration rule)
    assert keys.index("b4#0") in M.sticky_slots(slots_b, a, 30)


def test_without_signatures_an_insert_or_a_grid_is_not_taken_on_trust():
    """Their backdrop / panels have no candidate set to be verified against: solved again once, then the edit has signatures."""
    beat = T._beat("b9", [["asta"]])
    cut = dict(type="cut", start=1.0, end=4.0, beat=beat, beat_id="b9", cut_index=0, sub=0, spec=beat["visuals"][0])
    ins = dict(cut, type="insert", insert=dict(type="letter", beat_text="x", beat_start=1.0, beat_end=3.5))
    grid = dict(cut, type="grid", beats=[dict(id="b9", speaker="NARRATOR", start=1.0, end=3.0)])
    for sl, typ in ((cut, "still"), (ins, "insert"), (grid, "clone_grid"), (dict(cut, type="duo"), "duo")):
        p = dict(type=typ, start=11.0, end=14.0, key="b9#0")
        assert M._changed_slot(sl, p, {"b9#0": M.slot_sig(sl)}, 30) is None
        assert M._changed_slot(sl, p, {"b9#0": "0000000000"}, 30).startswith("script changed")
        unknown = M._changed_slot(sl, p, None, 30)
        assert (unknown or "").startswith("script unknown") == (sl["type"] in ("insert", "grid")) and (unknown is None) == (sl["type"] in ("cut", "duo"))
        assert M._changed_slot(sl, dict(p, end=14.5), None, 30) == "length 105 -> 90 frames"
    moved = dict(ins, insert=dict(ins["insert"], beat_start=7.0, beat_end=9.5))
    assert M.slot_sig(moved) == M.slot_sig(ins) != M.slot_sig(dict(ins, insert=dict(ins["insert"], type="scroll")))


# --------------------------------------------------------------------------- added with the fixes: whips and embers are programme-wide
def _programme(monkeypatch, n, special=None, longer=None):
    """n one-cut beats of 90 frames with a frame for each; ``special`` {beat index: beat fields / "mood" / "location" of its
    visual}; ``longer`` {beat index: extra frames}.  -> (timing, assets)"""
    beats, rows, f = [], [], 9
    for k in range(n):
        b, sp = T._beat(f"b{k + 1}", [[f"hero{k % 25}"]]), dict((special or {}).get(k, {}))       # 4 frames per subject, 25 shots apart
        b["visuals"] = [dict(b["visuals"][0], **{q: sp.pop(q) for q in ("mood", "location") if q in sp})]
        beats.append(dict(b, **sp))
        rows.append(dict(id=b["id"], speaker="NARRATOR", chapter="c1", start=round(f / 30, 3), end=round(f / 30 + 2.8, 3), text="Hello there."))
        f += 90 + (longer or {}).get(k, 0)
    monkeypatch.setattr(T, "SCRIPT", dict(T.SCRIPT, chapters=[dict(T.SCRIPT["chapters"][0], beats=beats)]))
    timing = dict(duration=round(rows[-1]["start"] + 3.6, 3), beats=rows, cards=[], snap_fps=30)
    return timing, [T._asset(f"x{k:03d}", [f"hero{k % 25}"], quality=round(0.9 - k / 1000, 3)) for k in range(n)]


def _col(edit, field):
    return [s.get(field) for s in edit["shots"]]


def _whips(edit):
    return [k for k, t in enumerate(_col(edit, "transition_in")) if t == "whip"]


WHIP = dict(mood="determined", location="exam_arena")                # a weak whip candidate (rank 1, +1 on a pan)
HIT = dict(mood="combat", location="royal_capital")                  # the strongest one (rank 3)


@pytest.mark.parametrize("sigs", [False, True])
@pytest.mark.parametrize("new, gone", [(90, [6]), (27, [20, 34])])
def test_whips_are_ranked_and_capped_over_kept_and_new_shots_together(monkeypatch, sigs, new, gone):
    """Six whips, the cap.  The script then makes another beat a stronger candidate (and 15 frames longer, so its cut is
    solved again and gets its whip in any case).  A fresh map drops the weakest whip (the cap) or the two whips within 12
    shots of the new one (the spacing); a sticky map that carried the kept shots' transitions would show 7 whips, or whips
    7 shots apart."""
    old = {k: WHIP for k in (6, 20, 34, 48, 62, 76)}
    ta, assets = _programme(monkeypatch, 100, old)
    a, _, slots = T._map(monkeypatch, ta, assets=assets)
    assert _whips(a) == sorted(old) and len(old) == M.MAX_WHIPS and None not in _col(a, "asset_id")
    tb, _ = _programme(monkeypatch, 100, {**old, new: HIT}, longer={new: 15})
    fresh, _, _ = T._map(monkeypatch, tb, assets=assets)
    assert _whips(fresh) == sorted(set(old) - set(gone) | {new})                 # the scenario bites: kept shots lose their whip
    b, rep, _ = T._map(monkeypatch, tb, previous=_with_sigs(a, slots) if sigs else a, assets=assets)
    assert _col(b, "transition_in") == _col(fresh, "transition_in")
    w = _whips(b)
    assert len(w) <= M.MAX_WHIPS and all(y - x >= 12 for x, y in zip(w, w[1:]))
    keep = [k for k in range(100) if k != new]
    assert [_col(b, "asset_id")[k] for k in keep] == [_col(a, "asset_id")[k] for k in keep]         # ... while every frame is kept
    why = {d["key"]: d["why"] for d in rep["detail"]}
    assert set(why) == {f"b{k + 1}#0" for k in gone + [new]} and all(why[f"b{k + 1}#0"] == "changed: transition_in" for k in gone)


@pytest.mark.parametrize("sigs", [False, True])
def test_the_embers_cap_holds_over_kept_and_new_shots_together(monkeypatch, sigs):
    """9 of 20 shots carry embers: exactly the cap.  The script then adds embers to one more beat (15 frames longer: solved
    again).  A fresh map takes the embers off the first of the ten; carried effects would leave ten on screen."""
    old = {k: dict(vfx=["embers"]) for k in range(2, 11)}
    ta, assets = _programme(monkeypatch, 20, old)
    a, _, slots = T._map(monkeypatch, ta, assets=assets)
    lim = int(M.EMBER_CAP * 20)
    emb = lambda e: [k for k, v in enumerate(_col(e, "vfx")) if "embers" in v]
    assert emb(a) == sorted(old) and len(old) == lim
    tb, _ = _programme(monkeypatch, 20, {**old, 15: dict(vfx=["embers"])}, longer={15: 15})
    fresh, _, _ = T._map(monkeypatch, tb, assets=assets)
    assert emb(fresh) == list(range(3, 11)) + [15]
    b, rep, _ = T._map(monkeypatch, tb, previous=_with_sigs(a, slots) if sigs else a, assets=assets)
    assert _col(b, "vfx") == _col(fresh, "vfx") and len(emb(b)) <= lim
    assert _col(b, "asset_id")[:15] == _col(a, "asset_id")[:15]
    why = {d["key"]: d["why"] for d in rep["detail"]}
    assert why["b3#0"] == "changed: vfx" and set(why) == {"b3#0", "b16#0"}
    # embers the script adds to a beat whose cut is kept (same length) are not overruled by the previous edit either
    tc, _ = _programme(monkeypatch, 20, {**{k: old[k] for k in range(2, 9)}, 15: dict(vfx=["embers"])})
    c, _, _ = T._map(monkeypatch, tc, previous=_with_sigs(a, slots) if sigs else a, assets=assets)
    assert emb(c) == list(range(2, 9)) + [15] and _col(c, "asset_id") == _col(a, "asset_id")
