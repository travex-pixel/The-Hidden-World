"""Kinetic captions: word timing (copycat.words), paging, painter safe zones, opt-in hook."""
import json

import numpy as np

from copycat import captions_kinetic as K
from copycat import words as W
from copycat.compositor import CaptionPainter, build_jobs, expand_captions
from copycat.scoreboard import BADGE_RECT

H, WD = 1080, 1920


# --------------------------------------------------------------------------- word timing
def test_estimate_words_deterministic_monotone_and_syllable_weighted():
    text = "Every shadow clone brings its day home, when it pops. That's how!"
    a = W.estimate_words(text, 10.0, 14.0)
    assert a == W.estimate_words(text, 10.0, 14.0)
    assert [w["w"] for w in a] == text.split()
    assert a[0]["start"] == 10.0 and a[-1]["end"] == 14.0
    for x, y in zip(a, a[1:]):
        assert x["start"] < x["end"] <= y["start"]
    d = {w["w"]: w["end"] - w["start"] for w in a}
    assert d["Every"] > d["its"] and d["shadow"] > d["day"]
    gap_comma = a[7]["start"] - a[6]["end"]           # "home," -> "when": a pause after the comma
    gap_plain = a[3]["start"] - a[2]["end"]
    assert gap_comma > gap_plain + 0.05


def test_syllables_and_numbers():
    assert W.syllables("a") == 1 and W.syllables("Uzumaki") == 4 and W.syllables("clone") == 1
    assert W.syllables("1,000") > W.syllables("ten")
    assert W.spell_number(3600) == "three thousand six hundred"
    assert W.spell_number(2000) == "two thousand" and W.spell_number(19) == "nineteen"


def test_words_build_cached_and_deterministic(tmp_path, monkeypatch):
    monkeypatch.setattr(W, "ROOT", tmp_path)
    aud = tmp_path / "build/copycat/_wt/audio"
    aud.mkdir(parents=True)
    timing = {"duration": 9.0, "beats": [
        {"id": "b001", "speaker": "NARRATOR", "start": 0.2, "end": 3.1, "text": "So he answers them the way he always has."},
        {"id": "b002", "speaker": "NARUTO", "start": 3.5, "end": 5.0, "text": "Believe it! I am NOT done."}]}
    (aud / "timing.json").write_text(json.dumps(timing))
    r1 = W.build("_wt", log=lambda *a: None)
    b1 = (aud / "words.json").read_bytes()
    r2 = W.build("_wt", log=lambda *a: None)
    assert (aud / "words.json").read_bytes() == b1
    assert r1["methods"] == {"align": 0, "estimate": 2} == r2["methods"]
    for b, tb in zip(r1["beats"], timing["beats"]):
        assert [w["w"] for w in b["words"]] == tb["text"].split()
        assert b["words"][0]["start"] >= tb["start"] and b["words"][-1]["end"] <= tb["end"] + 1e-9


def test_onset_snap_finds_the_rise_out_of_a_gap():
    sr = W.SR
    t = np.arange(int(1.0 * sr)) / sr
    x = (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    x[int(0.30 * sr):int(0.62 * sr)] = 0.0005          # a pause, speech again at 0.62 s
    env, hop = W.onset_env(x)
    assert abs(W.snap_onset(0.70, env, hop) - 0.62) < 0.012
    assert abs(W.snap_onset(0.55, env, hop) - 0.62) < 0.012
    assert W.snap_onset(0.15, env, hop) == 0.15      # connected speech: no gap, time kept


def test_fricative_walk_back():
    sr = W.SR
    rng = np.random.default_rng(1)
    t = np.arange(int(0.8 * sr)) / sr
    x = (0.3 * np.sin(2 * np.pi * 180 * t)).astype(np.float32)
    a, b = int(0.30 * sr), int(0.45 * sr)
    x[a:b] = 0.08 * rng.standard_normal(b - a).astype(np.float32)   # "f..." noise, vowel from 0.45 s
    hf = W.hf_ratio(x)
    assert abs(W.fricative_start(0.45, hf, 0.005, 0.0) - 0.30) < 0.012
    assert W.fricative_start(0.20, hf, 0.005, 0.0) == 0.20


# --------------------------------------------------------------------------- pages
def _beat(speaker, text, t0=1.0, t1=None):
    t1 = t1 or t0 + 0.32 * len(text.split())
    return {"speaker": speaker, "words": W.estimate_words(text, t0, t1)}


BEATS = [_beat("NARRATOR", "Kisame holds the sword out, lets them run onto it, and none of them pops.", 1.0),
         _beat("CLONE", "Pull back! Get AWAY from the sword!", 6.0),
         _beat("KISAME", "There's FOX in these kids! Samehada, you greedy thing, you LIKE him!", 9.0),
         _beat("NARRATOR", "One second by the sun. Three days behind Kakashi's eye and nobody else in the whole village ever knew it.", 14.0),
         _beat("ITACHI", "Tsukuyomi.", 22.0),
         _beat("JIRAIYA", "Extraordinarily unbelievable circumstances notwithstanding, absolutely nothing", 24.0)]
COLS = {"CLONE": (255, 177, 92), "KISAME": (95, 143, 208), "ITACHI": (200, 50, 75), "JIRAIYA": (232, 224, 208)}


def test_pages_short_within_beats_and_sentence_breaks():
    pages = K.build_pages(BEATS, COLS)
    for p in pages:
        n = len(p["kin"]["words"])
        assert 1 <= n <= K.MAX_WORDS
        for w in p["kin"]["words"][:-1]:
            assert not K._END.search(w["w"]), p["text"]    # a sentence end always closes its page
    texts = [p["text"] for p in pages]
    assert "Pull back!" in texts and "Get AWAY from the sword!" in texts
    pops = {w["w"]: w["pop"] for p in pages for w in p["kin"]["words"]}
    assert pops["AWAY"] == "caps" and pops["Pull"] == "shout" and pops["Get"] == "shout" and pops["from"] == ""
    assert pops["LIKE"] == "caps" and pops["Samehada,"] == "shout"


def test_page_timing_never_overlaps_and_hands_over_without_a_gap():
    pages = K.build_pages(BEATS, COLS)
    for a, b in zip(pages, pages[1:]):
        assert a["end"] <= b["start"] + 1e-9
        if b["start"] - a["end"] < K.JOIN:
            assert a["end"] == b["start"] and a["kin"]["cont"]
    fps = 30
    lo, hi = int(round(pages[0]["start"] * fps)), int(round(pages[2]["end"] * fps))
    P = K.KineticPainter(WD, H)
    for fr in range(lo, hi):                                # contiguous pages: exactly one visible, full alpha after the entrance
        st = [P.state(p, fr, fps) for p in pages[:3]]
        on = [s for s in st if s is not None]
        assert len(on) == 1
        if fr >= lo + K.ENTER_F:
            assert on[0][0] == 1.0


def test_one_word_lit_at_a_time_and_pop_settles():
    pages = K.build_pages(BEATS, COLS)
    p = next(p for p in pages if p["text"] == "Get AWAY from the sword!")
    P = K.KineticPainter(WD, H)
    fps = 30
    f0 = int(round((p["kin"]["words"][0]["t"] + 0.1) * fps))
    for fr in range(f0, int(round(p["end"] * fps))):
        _, _, ws = P.state(p, fr, fps)
        assert sum(h > 0.5 for _, h in ws) == 1
    t_on = p["kin"]["words"][1]["t"] - K.LEAD
    assert K.pop_scale("caps", K.POP_RISE) > 1.25 and abs(K.pop_scale("caps", 1.0) - K.POP_SETTLE) < 1e-9
    assert K.pop_scale("", 0.05) == 1.0
    _, _, ws = P.state(p, int(round((t_on + K.POP_RISE) * fps)), fps)
    assert ws[1][0] > 1.2                                   # AWAY pops


def test_highlight_colours_readable():
    assert K.highlight_colour("NARRATOR", COLS) == K.NARRATOR_HL
    assert K.highlight_colour("JIRAIYA", COLS) == K.NARRATOR_HL   # pale speaker colour -> warm yellow
    import colorsys
    for sp in ("CLONE", "KISAME", "ITACHI"):
        c = K.highlight_colour(sp, COLS)
        h, l, s = colorsys.rgb_to_hls(*[v / 255 for v in c])
        assert l >= 0.55 and s >= 0.7


# --------------------------------------------------------------------------- painter safe zones
def _hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def test_painter_respects_safe_zones():
    from copycat.vfx import END_RECTS
    pages = K.build_pages(BEATS, COLS)
    END_SCENE = [rc for rcs in END_RECTS.values() for rc in rcs]
    assert (1250, 462, 1810, 777) in END_SCENE
    for W_, H_ in ((1920, 1080), (960, 540)):
        r = H_ / 1080
        P = K.KineticPainter(W_, H_)
        lines = set()
        for p in pages:
            x0, y0, x1, y1 = P.extent(p)
            lines.add(len(P.layout(p)["lines"]))
            assert 0 <= x0 and x1 <= W_
            assert P.extent(p, label=False)[1] >= K.BAND_TOP * r - 1, p["text"]    # the words stay in the caption band
            assert y1 <= K.SAFE_BOTTOM * H_, (p["text"], y1)                      # above the progress bar
            badge = tuple(v * r for v in BADGE_RECT)
            assert not _hit((x0, y0, x1, y1), badge)
            for box in P.rects(p):                                            # words and speaker label
                for z in END_SCENE:
                    assert not _hit(box, tuple(v * r for v in z)), (p["text"], box, z)
        assert lines == {1, 2}                             # the long Jiraiya line goes on two lines
    # the pixels actually painted (every frame of every page, pops included) stay inside the extent
    P = K.KineticPainter(WD, H)
    for p in pages[:6]:
        x0, y0, x1, y1 = P.extent(p)
        for fr in range(int(round(p["start"] * 30)), int(round(p["end"] * 30)), 2):
            f = np.full((H, WD, 3), 128, np.uint8)
            P.draw(f, p, fr, 30)
            ys, xs = np.where(np.abs(f.astype(int) - 128).max(axis=2) > 20)      # visible change (shadow > 15 %)
            if len(xs):
                assert xs.min() >= x0 - 2 and xs.max() <= x1 + 2 and ys.min() >= y0 - 2 and ys.max() <= y1 + 2


# --------------------------------------------------------------------------- opt-in
def _edit(style=None):
    e = {"id": "_kin_test_no_words", "width": 1920, "height": 1080, "fps": 30, "duration": 6.0,
         "shots": [{"id": "s001", "start": 0.0, "end": 3.0, "type": "card", "card": {"numeral": "I", "title": "T"}},
                   {"id": "s002", "start": 3.0, "end": 6.0, "type": "card", "card": {"numeral": "II", "title": "U"}}],
         "captions": [{"start": 0.5, "end": 2.5, "text": "Kisame holds the sword out.", "speaker": "NARRATOR"},
                      {"start": 3.2, "end": 5.5, "text": "Get AWAY from the sword!", "speaker": "CLONE"}]}
    if style:
        e["caption_style"] = style
    return e


def test_opt_in_only(tmp_path):
    jobs, _ = build_jobs(_edit(), 1920, 1080, tmp_path, {})
    plain = [c for j in jobs for c in j["caps"]]
    assert all("kin" not in c for c in plain)
    assert plain == [c for c in expand_captions(_edit()["captions"])]
    jobs, _ = build_jobs(_edit("kinetic"), 1920, 1080, tmp_path, {})
    kin = [c for j in jobs for c in j["caps"]]
    assert kin and all("kin" in c for c in kin)
    assert {w["w"] for c in kin for w in c["kin"]["words"]} >= {"Kisame", "AWAY", "sword!"}
    # the classic painter still draws a classic caption exactly as before; a kinetic page goes to the kinetic painter
    cp = CaptionPainter(1920, 1080)
    f1 = np.zeros((1080, 1920, 3), np.uint8)
    cp.draw(f1, plain[0], 30, 30)
    assert f1.any()
    f2 = np.zeros((1080, 1920, 3), np.uint8)
    cp.draw(f2, kin[0], int(round(kin[0]["kin"]["words"][1]["t"] * 30)), 30)
    f3 = np.zeros((1080, 1920, 3), np.uint8)
    K.painter(1920, 1080).draw(f3, kin[0], int(round(kin[0]["kin"]["words"][1]["t"] * 30)), 30)
    assert f2.any() and np.array_equal(f2, f3)
    f4 = np.zeros((1080, 1920, 3), np.uint8)
    cp.draw_plate(f4, kin[0], 30, 30)
    assert not f4.any()
