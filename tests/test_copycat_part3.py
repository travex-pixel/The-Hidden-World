"""Part 3 engine (CONTRACT sections 23-28): the beast validator, Counter 2.0 (progress bar, flip / count-down, six digits, preview),
Izanagi / dim, the flash-forward look, the end scene, the Part 2 fixes (mux limiter, duo lock, near-duplicates, punch cap, renders) and
the Part 3 scaffolds."""
import contextlib
import io
import json
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from copycat import beast, compositor, mapper, qa_verify, renders, scoreboard as sb, vfx
from tests.test_copycat_mapper import beat, make_script, make_timing

ROOT = Path(__file__).resolve().parent.parent
W, H = 960, 540


def spec(events, start=None, **kw):
    ev = []
    for i, e in enumerate(events):
        d = dict(t=e[0], years=e[1], beat=f"b{i}")
        if len(e) > 2:
            d["flip"] = e[2]
        ev.append(d)
    return dict(start_years=start, events=ev, **kw)


FLIP = {"label": "IZANAGI LEFT", "mode": "down"}


def frame():
    f = np.zeros((H, W, 3), np.uint8)
    f[..., 0], f[..., 1], f[..., 2] = 70, 90, 60
    return f


class CounterTimeline(unittest.TestCase):
    def test_flip_then_count_down(self):
        tl = sb.Timeline(spec([(5, 3600), (10, 1000, FLIP), (20, 999), (30, 400), (40, 300)], start=3400, label="JUTSU COPIED",
                              gold_from_start=True, moment_years=None))
        self.assertEqual([e["kind"] for e in tl.events], ["tick", "flip", "tick", "tick", "tick"])
        f = tl.events[1]
        self.assertEqual((f["label"], f["style"], f["old_label"]), ("IZANAGI LEFT", "blood", "JUTSU COPIED"))
        self.assertEqual([e["dir"] for e in tl.events[2:]], [-1, -1, -1])
        st = tl.state(10 + sb.FLIP_MID * 0.5)                       # before edge-on: the old face
        self.assertEqual((st["value"], st["label"], st["style"]), (3600, "JUTSU COPIED", None))
        st = tl.state(10 + sb.FLIP_MID + 0.1)                       # after: the new face
        self.assertEqual((st["value"], st["label"], st["style"]), (1000, "IZANAGI LEFT", "blood"))
        self.assertEqual(tl.state(25)["label"], "IZANAGI LEFT")

    def test_one_left_moment_and_zero(self):
        tl = sb.Timeline(spec([(5, 10), (10, 1), (30, 0)], start=100, label="IZANAGI LEFT", mode="down", style="blood",
                              moment_years=None, moment_beat="b1", moment_text="1 LEFT"))
        self.assertEqual([e["kind"] for e in tl.events], ["tick", "moment", "tick"])
        self.assertEqual(tl.moment["years"], 1)
        self.assertEqual(tl.state(31)["value"], 0)
        p = sb.ScoreboardPainter(W, H, dict(spec([(5, 10), (10, 1), (30, 0)], start=100, label="IZANAGI LEFT", mode="down",
                                                 style="blood", moment_years=None, moment_beat="b1", moment_text="1 LEFT")))
        L = p.tl.landing()
        for t in (10.5, L + 1.2, L + 2.6, 30.3, 32.0):              # the 1 LEFT moment, its banner, the roll to 0, 0 at rest
            f = frame()                                             # (the landing rings cross the frame by design)
            p.draw(f, t)
            self.assertTrue((f != frame()).any())
            self.assertTrue((f[int(H * 0.72):] == frame()[int(H * 0.72):]).all(), t)          # never the caption zone

    def test_count_down_by_number(self):
        tl = sb.Timeline(spec([(5, 300), (10, 100), (20, 10)], start=400, mode="down", moment_years=100, moment_text="100 LEFT"))
        self.assertEqual([e["kind"] for e in tl.events], ["tick", "moment", "tick"])

    def test_six_digits_and_the_new_drum(self):
        tl = sb.Timeline(spec([(5, 99999), (10, 100000)], start=48700, gold_from_start=True, moment_years=100000, moment_text="100,000 YEARS"))
        self.assertEqual([e["kind"] for e in tl.events], ["tick", "moment"])
        self.assertEqual(sb.fmt_years(100000), "100,000")
        self.assertGreater(sb.plate_width(6), sb.plate_width(5))
        p = sb.ScoreboardPainter(W, H, spec([(5, 99999), (10, 100000)], start=48700, gold_from_start=True, moment_years=100000))
        cols, lay, w, ca = p._columns(p.tl.state(10.4), 10.4)
        self.assertEqual(len(cols), 6)                              # the sixth drum rolls in
        r0, r1 = p.rect(20.0), p.rect(20.0, compact=1.0)
        self.assertAlmostEqual(r0[2] - r0[0], sb.plate_width(6) * H / 1080, delta=1.0)
        self.assertLess(r1[2] - r1[0], r0[2] - r0[0])

    def test_progress_bar_fills_eased(self):
        s = spec([(5, 55000)], start=10000, gold_from_start=True, moment_years=100000, progress={"from": 10000, "to": 100000})
        tl = sb.Timeline(s)
        self.assertAlmostEqual(tl.bar_frac(tl.state(1)), 0.0)
        mid = tl.bar_frac(tl.state(5 + sb.TICK_ROLL * 0.3))
        self.assertTrue(0.0 < mid < 0.5)
        self.assertAlmostEqual(tl.bar_frac(tl.state(9)), 0.5)
        a, b = frame(), frame()
        sb.ScoreboardPainter(W, H, s).draw(a, 9)
        sb.ScoreboardPainter(W, H, dict(s, progress=None)).draw(b, 9)
        self.assertTrue((a != b).any())                              # the bar is drawn under the plate
        self.assertIsNone(sb.Timeline(dict(s, progress=None)).bar_frac(tl.state(9)))

    def test_preview_shows_the_future_and_snaps_back(self):
        s = spec([(40, 10110)], start=10000, gold_from_start=True, moment_years=100000,
                 preview={"years": 100000, "spans": [[5.0, 25.0]]})
        tl = sb.Timeline(s)
        self.assertEqual([e["kind"] for e in tl.events], ["ff_in", "ff_out", "tick"])
        self.assertEqual(tl.state(2)["value"], 10000)
        self.assertEqual(tl.state(15)["value"], 100000)
        self.assertEqual(tl.state(30)["value"], 10000)
        self.assertIsNone(tl.moment)                                 # the preview is never the moment
        b = sb.Timeline(spec([(40, 3460)], start=3400, label="JUTSU COPIED", gold_from_start=True, moment_years=None,
                             preview={"years": 1, "label": "IZANAGI LEFT", "style": "blood", "spans": [[5.0, 25.0]]}))
        st = b.state(15)
        self.assertEqual((st["value"], st["label"], st["style"]), (1, "IZANAGI LEFT", "blood"))
        self.assertEqual(b.state(30)["label"], "JUTSU COPIED")
        self.assertTrue(b.events[0]["swap"])

    def test_old_specs_unchanged(self):
        tl = sb.Timeline(spec([(1, 0), (2, 1), (3, 13)]))
        self.assertEqual([e["kind"] for e in tl.events], ["first", "tick", "tick"])
        self.assertEqual(sb.signature(spec([(1, 0)]), 0, 5), sb.signature(spec([(1, 0)]), 0, 5))
        self.assertEqual(len(sb.signature(spec([(1, 0)]), 0, 5)), 9)              # no Counter 2.0 entry for old specs
        self.assertEqual(len(sb.signature(spec([(1, 0)], progress={"from": 0, "to": 9}), 0, 5)), 13)


class CounterMapper(unittest.TestCase):
    def setUp(self):
        bs = [beat(f"b{i}", "NARRATOR", [["naruto"]]) for i in range(1, 7)]
        bs[0]["flash_forward"] = True
        bs[1]["flash_forward"] = True
        bs[3]["counter"] = {"years": 3600}
        bs[4]["counter"] = {"years": 1000, "flip": dict(FLIP)}
        self.script, self.timing = make_script(bs), make_timing(bs)

    def test_flip_and_preview_flow_to_edit_json(self):
        cfg = dict(scoreboard=dict(start_years=3400, label="JUTSU COPIED", style="gold", moment_years=None,
                                   preview={"years": 1, "label": "IZANAGI LEFT", "style": "blood"}, align="landing"))
        blk = mapper.scoreboard_block(self.script, self.timing, cfg)
        self.assertEqual(blk["events"][1]["flip"], FLIP)
        self.assertEqual(blk["style"], "gold")
        self.assertEqual(blk["preview"]["spans"], [[0.3, 8.3]])               # b1 start .. b3 start
        t_click = self.timing["beats"][4]["start"]
        self.assertAlmostEqual(blk["events"][1]["t"], t_click - sb.FLIP_MID, places=3)  # the flip turns edge-on on the click
        self.assertEqual(mapper.flash_forward_spans(self.script, self.timing), [[0.3, 8.3]])
        with self.assertRaises(ValueError):
            mapper.scoreboard_block(self.script, self.timing, dict(scoreboard=dict(start_years=None, preview=5)))

    def test_no_flash_forward_no_keys(self):
        bs = [beat(f"b{i}", "NARRATOR", [["naruto"]]) for i in range(1, 4)]
        self.assertEqual(mapper.flash_forward_spans(make_script(bs), make_timing(bs)), [])

    def test_end_scene_holds_one_shot_to_the_end(self):
        bs = [beat(f"b{i}", "NARRATOR", [["naruto"]]) for i in range(1, 7)]
        for b in bs[3:]:
            b["end_scene"] = True
        script = make_script(bs)
        shots = [dict(id=f"s{i}", type="still", start=i * 4.0, end=i * 4.0 + 4.0, beat_id=f"b{i + 1}", camera="impact_punch_zoom",
                      punch_cap_s=2.75) for i in range(6)]
        out = mapper.end_scene_shots(shots, script, {"end_scene": {"layout": "right"}})
        self.assertEqual(len(out), 4)
        self.assertEqual((out[-1]["start"], out[-1]["end"], out[-1]["camera"]), (12.0, 24.0, "slow_push_in"))
        self.assertEqual(out[-1]["end_scene"]["layout"], "right")
        self.assertNotIn("punch_cap_s", out[-1])
        self.assertEqual(mapper.end_scene_shots(shots, make_script([beat("b1", "N", [["x"]])]), {}), shots)

    def test_punch_cap_only_on_long_punch_shots(self):
        shots = [dict(camera="impact_punch_zoom", start=0, end=8.0), dict(camera="impact_punch_zoom", start=8, end=10.0),
                 dict(camera="slow_push_in", start=10, end=20.0)]
        mapper.apply_punch_cap(shots, 2.75)
        self.assertEqual([s.get("punch_cap_s") for s in shots], [2.75, None, None])


class Camera(unittest.TestCase):
    def test_punch_cap_keeps_the_drift_moving(self):
        n = 12 * 30
        old = [compositor.camera_path("impact_punch_zoom", i, n, 30)["z"] for i in range(n)]
        new = [compositor.camera_path("impact_punch_zoom", i, n, 30, cap=2.75)["z"] for i in range(n)]
        self.assertEqual(old[:7], new[:7])                                       # the punch itself is unchanged
        self.assertLess(old[-1] - old[-31], 0.004)                               # the last second barely moved (the "frozen" tail)
        self.assertGreater(new[-1] - new[-31], 0.010)
        short = [compositor.camera_path("impact_punch_zoom", i, 60, 30, cap=2.75)["z"] for i in range(60)]
        self.assertEqual(short, [compositor.camera_path("impact_punch_zoom", i, 60, 30)["z"] for i in range(60)])


class Effects(unittest.TestCase):
    def img(self):
        rg = np.random.default_rng(3)
        return (rg.uniform(0, 1, (H, W, 3)) * 200 + 20).astype(np.uint8)

    def test_izanagi_rewind_flash_snap(self):
        p = vfx.Power({"kind": "izanagi", "t": 0.2}, "s1", W, H, 30)
        base = self.img()
        grey = p.apply(base.copy(), 8, 60)                                       # t = 0.267: the grey rewind
        sat = lambda a: float(np.abs(a.astype(int) - a.mean(2, keepdims=True)).mean())
        self.assertLess(sat(grey), sat(base) * 0.5)
        G = p.fx[0].G
        self.assertTrue(3 <= G <= 6)
        white = p.apply(base.copy(), 6 + G, 60)
        self.assertGreater(white.mean(), base.mean() + 60)
        self.assertTrue((p.apply(base.copy(), 6 + G + 12, 60) == base).all())    # long after: untouched
        self.assertTrue((p.apply(base.copy(), 2, 60) == base).all())             # before: untouched

    def test_dim_darkens_with_v(self):
        base = self.img()
        lo = vfx.Power({"kind": "dim", "v": 0.2}, "s", W, H, 30).apply(base.copy(), 5, 30)
        hi = vfx.Power({"kind": "dim", "v": 0.9}, "s", W, H, 30).apply(base.copy(), 5, 30)
        self.assertGreater(base.mean(), lo.mean())
        self.assertGreater(lo.mean(), hi.mean())
        self.assertTrue((vfx.Power({"kind": "dim", "v": 0.0}, "s", W, H, 30).apply(base.copy(), 5, 30) == base).all())

    def test_flash_forward_look_only_inside_spans(self):
        base = self.img()
        spans = [[1.0, 3.0]]
        self.assertTrue((vfx.flash_forward(base.copy(), 0.5, spans) == base).all())
        self.assertTrue((vfx.flash_forward(base.copy(), 4.0, spans) == base).all())
        mid = vfx.flash_forward(base.copy(), 2.0, spans)
        self.assertFalse((mid == base).all())
        k, skip = vfx.flash_forward_k(1.0, spans)
        self.assertGreater(skip, 0.2)

    def test_end_scene_leaves_its_rectangles_clean_of_captions_and_badge(self):
        rects = vfx.end_rects({"layout": "side"})
        cap_top = int(1080 * 0.93) - (2 * 58 + 40 + 68)                         # two lines + speaker tag (CaptionPainter)
        badge = sb.ScoreboardPainter(1920, 1080, dict(start_years=100000, progress={"from": 0, "to": 1}, events=[])).rect(1.0)
        for x0, y0, x1, y1 in rects:
            self.assertAlmostEqual((x1 - x0) / (y1 - y0), 16 / 9, places=2)
            self.assertLess(y1, cap_top)
            self.assertGreater(y0, badge[3] + 30)
        for x0, y0, x1, y1 in vfx.end_rects({"layout": "right"}):
            self.assertLess(y1, cap_top)
            self.assertGreater(x0, badge[2])
        base = self.img()
        out = vfx.end_scene(base.copy(), 5.0, {"layout": "side"})
        self.assertLess(out.mean(), base.mean())
        self.assertTrue((vfx.end_scene(base.copy(), 0.0, {"layout": "side"}) == base).all())

    def test_power_kinds(self):
        self.assertIn("izanagi", vfx.POWER_KINDS)
        self.assertIn("dim", vfx.POWER_KINDS)


class Fixes(unittest.TestCase):
    def test_mux_limiter_only_for_new_projects(self):
        self.assertEqual(compositor.mux_audio_filter("naruto-whatif-ep01"), "volume=-0.5dB")
        self.assertEqual(compositor.mux_audio_filter("naruto-1000y-p2-s1"), compositor.MUX_LIMITER)    # registers script
        self.assertEqual(compositor.mux_audio_filter("no-such-project"), "volume=-0.5dB")
        self.assertIn("alimiter", compositor.MUX_LIMITER)

    def shots(self):
        st = lambda i, a, t, **kw: dict(id=f"s{i}", type="still", asset_id=a, start=t, end=t + 3, beat_id=f"b{i}", **kw)
        duo = lambda i, a, b, t: dict(id=f"s{i}", type="duo", start=t, end=t + 3, beat_id=f"b{i}",
                                      panels=[dict(asset_id=a, crop={"x": .5}), dict(asset_id=b, crop={"x": .4})])
        return [st(0, "A", 0), duo(1, "A", "B", 3), st(2, "C", 6), st(3, "B", 9)]

    def test_lock_check_sees_duo_panels(self):
        viol, over, uses = mapper.lock_check(self.shots(), lock_shots=4, min_gap=45, cap=1)
        self.assertEqual(sorted((v["asset"], v["shot"]) for v in viol), [("A", "s1"), ("B", "s3")])
        self.assertTrue(all(v["duo"] for v in viol))
        self.assertEqual(over, ["A", "B"])
        viol, _o, _u = mapper.lock_check(self.shots(), 4, 45, None, exempt_beats={"b0", "b1"})
        self.assertEqual([(v["asset"], v["shot"]) for v in viol], [("B", "s3")])

    def test_qa_duo_check_honours_the_exemptions(self):
        edit = dict(shots=self.shots())
        vault = dict(assets=[dict(id=a, domain="anime_naruto", source="fandom") for a in "ABC"])
        p = qa_verify.provenance(edit, vault, "naruto", None, 4, None, 45.0)
        self.assertEqual(p["anti_repetition_violations"], 2)
        p = qa_verify.provenance(edit, vault, "naruto", None, 4, None, 45.0, exempt_beats={"b0", "b1"})
        self.assertEqual(p["anti_repetition_violations"], 1)
        edit["shots"][0]["lock_exempt"] = True
        edit["shots"][1]["lock_exempt"] = True
        self.assertEqual(qa_verify.provenance(edit, vault, "naruto", None, 4, None, 45.0)["anti_repetition_violations"], 1)

    def test_same_picture_at_two_sizes(self):
        from copycat import neardup
        img = lambda a: ROOT / f"assets/cache/naruto/images/{a}.jpg"
        need = ["nr_1154", "nr_2401", "nr_1069", "nr_0702", "nr_0940", "nr_1788", "nr_2410", "nr_1444", "nr_2412", "nr_0792", "nr_0950"]
        if not all(img(a).exists() for a in need):
            self.skipTest("vault images not present")
        for a, b in (("nr_1154", "nr_2401"), ("nr_1069", "nr_0702"), ("nr_0940", "nr_1788"), ("nr_2410", "nr_1444"),
                     ("nr_2410", "nr_2412"), ("nr_1444", "nr_2412")):
            self.assertTrue(neardup.same_picture(img(a), img(b)), (a, b))
        self.assertFalse(neardup.same_picture(img("nr_0792"), img("nr_0950")))
        assets = [dict(id=a, path=f"assets/cache/naruto/images/{a}.jpg") for a in need]
        with mock.patch.object(neardup, "CACHE", Path("/nonexistent/neardup_cache.json")):
            pr = neardup.pairs(assets, cache=False)
        self.assertEqual(pr["nr_2410"], {"nr_1444", "nr_2412"})
        self.assertEqual(pr["nr_0792"], set())

    def test_renders_counts_distinct_projects_not_wait_loops(self):
        procs = [(1, ["python", "-m", "copycat.compositor", "naruto-1000y-p3-s1", "--mux"]),
                 (2, ["python", "-m", "copycat.compositor", "naruto-1000y-p3-s1", "--mux"]),          # a pool worker
                 (3, ["bash", "-c", "until ! pgrep -f 'copycat.compositor naruto-sharingan-p3-s2'; do sleep 30; done"]),
                 (4, ["/usr/bin/python3", "-m", "copycat.compositor", "naruto-sharingan-p3-s1", "--plan"]),
                 (5, ["ffmpeg", "-y", "-i", "-", "build/copycat/naruto-sharingan-p3-s3/video/segments/s001.tmp.mp4"]),
                 (6, ["python3", "-m", "copycat.mapper", "naruto-1000y-p3-s2"])]
        self.assertEqual(renders.rendering(procs), {"naruto-1000y-p3-s1": 2, "naruto-sharingan-p3-s3": 1})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(renders.main([]), 0)


def bscript(n_beats=40, words=20, **kw):
    """A synthetic beast script: one chapter, NARRATOR beats of `words` words."""
    bs = []
    for i in range(1, n_beats + 1):
        bs.append(dict(id=f"b{i:03d}", speaker="NARRATOR", text=" ".join(["word"] * words) + ".", register="level",
                       pause_after_ms=200, visuals=[]))
    sc = dict(id="x", franchise="naruto", segment=kw.get("segment", 2), beast=True,
              chapters=[dict(id="ch1", card_seconds=0, music=kw.get("music", "taiko_war"), beats=bs)])
    return sc


class Beast(unittest.TestCase):
    def seg(self, sc, pid="naruto-zz-p3-s2"):
        t, beats = 0.0, []
        for c in sc["chapters"]:
            for b in c["beats"]:
                d = beast.words(b["text"]) * 60 / beast.WPM
                beats.append(dict(id=b["id"], start=round(t, 3), end=round(t + d, 3)))
                t += d + 0.2
        timing = dict(beats=beats, duration=round(t + 0.9, 3), estimated=True)
        with mock.patch.object(beast, "estimate", return_value=timing), mock.patch.object(beast, "start_value", return_value=None):
            return beast.Seg(pid, 0.0, sc)

    def run_checks(self, sc, first=False, carried=()):
        s = self.seg(sc)
        errs, notes = [], []
        beast.check_segment(s, errs, notes, first)
        beast.check_spike_windows([s], errs, False)
        beast.check_loops([s], errs, notes, list(carried))
        return errs

    def test_estimate_uses_the_audio_engine_rules(self):
        sc = bscript(10, 11)
        t = beast.estimate("naruto-zz-nonexistent", sc)
        self.assertTrue(t["estimated"])
        b = t["beats"]
        self.assertAlmostEqual(b[0]["end"] - b[0]["start"], 11 * 60 / 165, places=2)
        self.assertAlmostEqual(b[0]["start"], 0.2, places=3)                     # the Naruto lead-in

    def test_spike_windows_ticks_and_loops(self):
        sc = bscript(300, 20)                                                     # 300 beats x ~7.5 s
        bs = sc["chapters"][0]["beats"]
        errs = self.run_checks(sc)
        self.assertTrue(any("counter ticks" in e for e in errs))
        self.assertTrue(any("no spike for" in e for e in errs))
        self.assertTrue(any("loops open" in e for e in errs))
        self.assertTrue(any("average sentence" in e for e in errs))
        for k in range(0, 300, 20):                                              # a spike every ~2.5 min, a tick every ~2.5 min
            bs[k]["spike"] = "tick"
            bs[k]["counter"] = {"years": 100 + k}
            for p in bs[k:k + 1]:
                p["text"] = "Word word word. Word word word word. Word word word word word."
        for b in bs:
            b["text"] = "Short line here. Another short one."
        bs[0]["loop_open"] = ["a", "b"]
        errs = self.run_checks(sc)
        self.assertEqual(errs, [])
        bs[60]["loop_close"] = "a"
        errs = self.run_checks(sc)
        self.assertTrue(any("fewer than 2 loops" in e for e in errs))
        bs[61]["loop_close"] = "zzz"
        self.assertTrue(any("'zzz' but that loop is not open" in e for e in self.run_checks(sc)))

    def test_segment_one_hooks(self):
        sc = bscript(60, 6, segment=1)
        bs = sc["chapters"][0]["beats"]
        bs[0]["text"] = "Naruto Uzumaki is about to train for a hundred thousand years."
        for b in bs[1:6]:
            b["flash_forward"] = True
        bs[6]["spike"] = "quote"
        bs[8]["counter"] = {"years": 10110}
        errs = self.run_checks(sc, first=True)
        self.assertFalse(any("title" in e or "flash-forward" in e or "ladder" in e or "first counter" in e for e in errs), errs)
        bs[0]["text"] = " ".join(["word"] * 14) + "."
        errs = self.run_checks(sc, first=True)
        self.assertTrue(any("title statement has 14 words" in e for e in errs))
        for b in bs[1:20]:
            b["flash_forward"] = True
        self.assertTrue(any("flash-forward runs" in e for e in self.run_checks(sc, first=True)))

    def test_music_keys(self):
        sc = bscript(5, 5, music="dark_mystery")
        sc["chapters"][0]["beats"][0]["music_hit"] = "boom"
        sc["chapters"][0]["beats"][1]["spike"] = "explosion"
        errs = self.run_checks(sc)
        self.assertTrue(any("not a Part 3 cue" in e for e in errs))
        self.assertTrue(any("music_hit 'boom'" in e for e in errs))
        self.assertTrue(any("spike 'explosion'" in e for e in errs))

    def test_end_scene_rule(self):
        sc = bscript(10, 5, segment=4)
        s = self.seg(sc)
        errs, notes = [], []
        beast.check_end_scene(s, errs, notes, True)
        self.assertTrue(any("no end_scene" in e for e in errs))
        for b in sc["chapters"][0]["beats"][-3:]:
            b["end_scene"] = True
        s = self.seg(sc)
        errs = []
        beast.check_end_scene(s, errs, notes, True)
        self.assertEqual(errs, [])

    def test_spike_map_prints(self):
        sc = bscript(30, 20)
        sc["chapters"][0]["beats"][3]["spike"] = "reveal"
        out = []
        beast.spike_map([self.seg(sc)], out.append)
        self.assertIn(" 0:R", out[1])

    def test_real_scripts_run(self):
        for pid in ("naruto-1000y-p3-s1", "naruto-sharingan-p3-s1"):
            if (ROOT / f"copycat/projects/{pid}/script.json").exists():
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertIsInstance(beast.run([pid]), list)


class Scaffolds(unittest.TestCase):
    def cfg(self, pid):
        return json.loads((ROOT / f"copycat/projects/{pid}/shot_overrides.json").read_text())["_config"]

    def test_100000_years(self):
        for s, start in zip((1, 2, 3, 4), (10000, 12500, 15800, 48700)):
            pid = f"naruto-1000y-p3-s{s}"
            c = self.cfg(pid)
            sbc = c["scoreboard"]
            self.assertEqual((sbc["start_years"], sbc["label"], sbc["moment_years"], sbc["moment_text"]),
                             (start, "YEARS TRAINED", 100000, "100,000 YEARS"))
            self.assertEqual(sbc["progress"], {"from": 10000, "to": 100000})
            self.assertTrue(sbc["gold_from_start"])
            self.assertEqual(sbc.get("preview"), 100000 if s == 1 else None)
            self.assertEqual((c["fade_in_s"], c["fade_out_s"]), (0.4 if s == 1 else 0.0, 0.0))
            for f in ("plan.py", "uses.py", "crops.py", "gen.py", "cfg_base.json"):
                self.assertTrue((ROOT / f"copycat/projects/{pid}/plan/{f}").exists(), (pid, f))
            self.assertEqual(json.loads((ROOT / f"copycat/projects/{pid}/plan/cfg_base.json").read_text())["_config"]["scoreboard"]["start_years"],
                             start)

    def test_1000_izanagi(self):
        c1 = self.cfg("naruto-sharingan-p3-s1")["scoreboard"]
        self.assertEqual((c1["start_years"], c1["label"]), (3400, "JUTSU COPIED"))
        self.assertEqual((c1["preview"]["years"], c1["preview"]["label"], c1["preview"]["style"]), (1, "IZANAGI LEFT", "blood"))
        for s, start in zip((2, 3, 4), (990, 760, 400)):
            sbc = self.cfg(f"naruto-sharingan-p3-s{s}")["scoreboard"]
            self.assertEqual((sbc["start_years"], sbc["label"], sbc["mode"], sbc["style"]), (start, "IZANAGI LEFT", "down", "blood"))
        c4 = self.cfg("naruto-sharingan-p3-s4")
        self.assertEqual(c4["scoreboard"]["moment_text"], "1 LEFT")
        self.assertIn(c4["scoreboard"]["moment_beat"], ("TODO",) + tuple(
            b["id"] for ch in json.loads((ROOT / "copycat/projects/naruto-sharingan-p3-s4/script.json").read_text())["chapters"]
            for b in ch["beats"] if (b.get("counter") or {}).get("years") == 1) if (ROOT / "copycat/projects/naruto-sharingan-p3-s4/script.json").exists() else ("TODO",))
        self.assertTrue((ROOT / "copycat/projects/naruto-sharingan-p3-s4/README.md").exists())
        self.assertEqual(c4["fade_out_s"], 0.0)
        self.assertIn("end_scene", c4)

    def test_crop_helper_inverts_fill_window(self):
        import importlib.util
        p = ROOT / "copycat/projects/naruto-1000y-p3-s1/plan/crops.py"
        spec_ = importlib.util.spec_from_file_location("p3crops", p)
        m = importlib.util.module_from_spec(spec_)
        spec_.loader.exec_module(m)
        c = m.crop_of(1920, 1080, (0.6, 0.45, 1.5))
        cam = dict(z=1.0, px=0, py=0, sx=0, sy=0, amp=1)
        l, t, ww, wh = compositor.fill_window(16 / 9, 16 / 9, (c["x"], c["y"]), cam, "slow_push_in", (0, 0), 1.5)
        self.assertAlmostEqual(l + ww / 2, 0.6, places=2)
        self.assertAlmostEqual(t + wh / 2, 0.45, places=2)


if __name__ == "__main__":
    unittest.main()
