"""Part 2 engine work (CONTRACT section 21): scoreboard moment_years / moment_beat / gold_from_start, the five-digit plate, the mapper's
scoreboard keys + align_moment + placeholders, top-level grid_faces, the dropped-pin warning, the join's chapter-card rule, scaffolds."""
import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from copycat import clone_grid, join, mapper, scoreboard as sb
from tests.test_copycat_mapper import asset, beat, make_script, make_timing

ROOT = Path(__file__).resolve().parent.parent
W, H = 960, 540


def spec(events, start=None, **kw):
    return dict(start_years=start, events=[dict(t=t, years=y, beat=f"b{i}") for i, (t, y) in enumerate(events)], **kw)


TEN_K = dict(gold_from_start=True, moment_years=10000, moment_text="10,000 YEARS")


class Moment(unittest.TestCase):
    def test_10000_moment_and_gold_from_frame_0(self):
        tl = sb.Timeline(spec([(5, 1016), (20, 8600), (40, 9470), (60, 10000), (90, 10000)], start=1000, **TEN_K))
        self.assertEqual([e["kind"] for e in tl.events], ["tick", "tick", "tick", "moment"])     # 1,000 is not the moment; the repeat is no tick
        self.assertEqual(tl.moment["years"], 10000)
        L = tl.landing()
        for t in (0.0, 5.5, 59.0, 60.5, L - 0.01, L + 0.05, L + 30):
            self.assertEqual(tl.state(t)["gold"], 1.0, t)                                     # gold the whole way, no dip at the landing
        self.assertGreater(tl.state(60 + 0.9)["hold"], 0.9)
        self.assertEqual(tl.moment_text, "10,000 YEARS")

    def test_defaults_unchanged(self):
        tl = sb.Timeline(spec([(5, 999), (9, 1000)], start=900))
        self.assertEqual((tl.moment_years, tl.moment_text, tl.gold_from_start, tl.moment_beat), (1000, "1,000 YEARS", False, None))
        self.assertTrue(sb.Timeline(spec([], start=1000)).gold_from_start)                    # auto: a segment starting at 1,000
        self.assertFalse(sb.Timeline(spec([], start=1000, gold_from_start=False)).gold_from_start)
        self.assertEqual(sb.Timeline(spec([], start=1000, gold_from_start=False)).state(0)["gold"], 0.0)

    def test_no_number_milestone(self):
        tl = sb.Timeline(spec([(5, 999), (9, 1000)], start=900, moment_years=None))
        self.assertIsNone(tl.moment)
        self.assertEqual([e["kind"] for e in tl.events], ["tick", "tick"])

    def test_event_moment_on_a_beat_whatever_the_value(self):
        tl = sb.Timeline(spec([(2, 1240), (5, 1480), (9, 1512)], start=1000, moment_years=None, moment_beat="b1",
                              moment_text="MANGEKYO", gold_from_start=True))
        self.assertEqual([e["kind"] for e in tl.events], ["tick", "moment", "tick"])
        self.assertEqual((tl.moment["beat"], tl.moment_text), ("b1", "MANGEKYO"))
        sp = spec([(2, 1240), (5, 1240)], start=1000, moment_years=None, moment_beat="b1")
        self.assertEqual([e["kind"] for e in sb.Timeline(sp).events], ["tick", "moment"])       # a repeated value still plays the moment
        p = sb.ScoreboardPainter(W, H, sp)
        cols = p._columns(p.tl.state(5.6), 5.6)[0]
        self.assertEqual(len(cols), 4)
        self.assertTrue(all(speed > 0 for _, _, _, speed, _ in cols))                          # in the moment every drum spins

    def test_signature_sees_new_keys(self):
        a = sb.signature(spec([(1, 1016)], start=1000), 0, 10)
        self.assertNotEqual(a, sb.signature(spec([(1, 1016)], start=1000, gold_from_start=False), 0, 10))
        self.assertNotEqual(a, sb.signature(spec([(1, 1016)], start=1000, moment_beat="b0"), 0, 10))


class FiveDigits(unittest.TestCase):
    def test_plate_width(self):
        for n in (1, 2, 3, 4):
            self.assertEqual(sb.plate_width(n), sb.PW)                                       # Part 1 plates never change
        w5 = sb.plate_width(5)
        self.assertGreater(w5, sb.PW)
        self.assertGreaterEqual((w5 - sb.layout_x(5)[1]) / 2, sb.NUM_PAD)                    # "10,000" keeps the 4-digit side margin
        self.assertEqual(sb.n_digits(10000), 5)
        self.assertEqual(sb.n_digits(0.5), 1)

    def test_badge_widens_with_the_new_drum_and_stays_in_the_corner(self):
        p = sb.ScoreboardPainter(W, H, spec([(2, 9470), (6, 10000)], start=8600, **TEN_K))
        narrow, wide = p.rect(5.0), p.rect(20.0)                                            # (after the tick's 1.6 s enlargement)
        self.assertAlmostEqual(narrow[2] - narrow[0], sb.PW * p.r, places=3)
        self.assertAlmostEqual(wide[2] - wide[0], sb.plate_width(5) * p.r, places=3)
        self.assertLess(wide[2], W * 0.2)                                                    # still a corner badge
        c = p.rect(20.0, compact=1.0)
        self.assertLess(c[2] - c[0], (wide[2] - wide[0]) * 0.75)
        ws = [p._plate_w(p.tl.state(6 + k / 30.0)) for k in range(0, 60)]
        self.assertTrue(all(b >= a for a, b in zip(ws, ws[1:])))                              # grows monotonically during the roll
        self.assertEqual(ws[0], sb.PW)
        self.assertEqual(ws[-1], sb.plate_width(5))
        lk0 = sb.layout_k(p.tl.moment, 0.3)
        self.assertEqual(lk0, 0.0)                                                           # waits for the new leading drum
        self.assertEqual(sb.layout_k(dict(old=68, years=100, kind="tick"), 0.35), 1.0)       # Part 1 layout easing unchanged

    def test_label_keeps_its_size_on_the_wide_plate(self):
        S = sb.sprites(H, "YEARS TRAINED")
        base = S.label_mask("YEARS TRAINED")
        wide = S.label_mask("YEARS TRAINED", width=S.plate(sb.plate_width(5)).pw)
        span = lambda m: np.ptp(np.where(m.max(axis=0) > 0.5)[0])
        self.assertEqual(span(base), span(wide))
        self.assertIs(S.plate(sb.PW), S)

    def test_draw_through_the_moment_keeps_the_caption_zone(self):
        p = sb.ScoreboardPainter(W, H, spec([(1.0, 9470), (3.0, 10000)], start=8600, **TEN_K))
        base = np.random.default_rng(3).integers(60, 200, (H, W, 3), dtype=np.uint8)
        L = p.tl.landing()
        for t in (0.5, 1.4, 3.3, 3.6, 4.0, 4.4, L + 1.2, L + 2.6, L + 4.0):                 # (the landing rings cross the frame by design)
            f = base.copy()
            p.draw(f, t)
            self.assertFalse(np.array_equal(f, base), t)
            zone = slice(int(H * 0.78), H)
            self.assertLessEqual(int(np.abs(f[zone].astype(int) - base[zone].astype(int)).max()), 30, t)


_CG = (clone_grid.TOP_INSET, clone_grid.MIST_NATIVE)


def reset_mapper():
    """Module state a mapper run leaves behind, back to its defaults for the other test files."""
    mapper.configure("black-clover", dict(chapters=[]), {}, "bc")
    clone_grid.TOP_INSET, clone_grid.MIST_NATIVE = _CG


class MapperKeys(unittest.TestCase):
    def tearDown(self):
        reset_mapper()

    script = dict(chapters=[dict(id="c", beats=[dict(id="b1", counter=dict(years=8600)), dict(id="b2", counter=dict(years=9470)),
                                                dict(id="b3", counter=dict(years=10000))])])
    timing = dict(beats=[dict(id="b1", start=4.0), dict(id="b2", start=6.0), dict(id="b3", start=9.0)],
                  counters=[dict(beat="b1", time=5.0), dict(beat="b2", time=7.0), dict(beat="b3", time=12.0)])
    sbc = dict(start_years=7500, label="YEARS TRAINED", moment_years=10000, moment_text="10,000 YEARS", gold_from_start=True, align="landing")

    def test_keys_flow_to_edit_json(self):
        blk = mapper.scoreboard_block(self.script, self.timing, dict(scoreboard=dict(self.sbc, moment_beat="b2")))
        for k in ("moment_years", "moment_text", "gold_from_start", "moment_beat"):
            self.assertIn(k, blk)
        self.assertNotIn("align_moment", blk)

    def test_align_moment_lands_the_long_roll_on_the_click(self):
        old = mapper.scoreboard_block(self.script, self.timing, dict(scoreboard=self.sbc))
        new = mapper.scoreboard_block(self.script, self.timing, dict(scoreboard=dict(self.sbc, align_moment=True)))
        self.assertEqual([e["t"] for e in old["events"]], [round(5 - sb.TICK_ROLL, 3), round(7 - sb.TICK_ROLL, 3), round(12 - sb.TICK_ROLL, 3)])
        self.assertEqual([e["t"] for e in new["events"]][:2], [e["t"] for e in old["events"]][:2])
        self.assertAlmostEqual(new["events"][2]["t"] + sb.MOMENT_ROLL, 12.0, places=3)
        self.assertAlmostEqual(sb.Timeline(new).landing(), 12.0, places=3)

    def test_placeholders_stop_the_mapper(self):
        with self.assertRaisesRegex(ValueError, "placeholder"):
            mapper.scoreboard_block(self.script, self.timing, dict(scoreboard=dict(self.sbc, start_years="TODO")))
        with self.assertRaisesRegex(ValueError, "moment_beat"):
            mapper.scoreboard_block(self.script, self.timing, dict(scoreboard=dict(self.sbc, moment_beat="TODO")))

    def test_grid_faces_at_the_top_of_config(self):
        sc = dict(chapters=[], era="part1")
        mapper.configure("naruto", sc, dict(grid_faces="auto", wl={"reuse_cap": 5}), "x")
        self.assertEqual(mapper.P["wl_cfg"]["grid_faces"], "auto")
        mapper.configure("naruto", sc, dict(grid_faces="auto", wl={"grid_faces": "derived"}), "x")
        self.assertEqual(mapper.P["wl_cfg"]["grid_faces"], "derived")                       # wl wins
        mapper.configure("naruto", sc, dict(grid_faces="auto"), "x")
        self.assertIsNone(mapper.P["wl_cfg"])
        for pid in ("naruto-1000y-s1", "naruto-sharingan-s1", "naruto-whatif-ep02"):        # finished films: cut with the library crops
            cfg = json.loads((ROOT / f"copycat/projects/{pid}/shot_overrides.json").read_text())["_config"]
            self.assertEqual(cfg.get("wl", {}).get("grid_faces", cfg.get("grid_faces")), "library", pid)


class DroppedPin(unittest.TestCase):
    def tearDown(self):
        reset_mapper()

    def test_blocker_names_the_conflict(self):
        beats = [beat(f"b{i}", "NARRATOR", [["asta"]]) for i in range(1, 4)]
        script, timing = make_script(beats), make_timing(beats)
        mapper.configure("black-clover", script, {}, "t")
        slots, _ = mapper.build_skeleton(script, timing)
        assets = [asset("a1", ["asta"]), asset("a2", ["asta"], dhash="f" * 16)]
        A = mapper.Assigner(slots, assets, mapper.Scorer(assets), {})
        A._set(0, "a1")
        self.assertIn("already used on b1", A.blocker(1, "a1"))
        self.assertIsNone(A.blocker(1, "a2"))

    def test_mapper_prints_a_dropped_pin(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            edit, rep = mapper.run("naruto-sharingan-s1", False, write=False)
        lines = [ln for ln in buf.getvalue().splitlines() if "DROPPED" in ln]
        self.assertTrue(lines)
        self.assertIn("b195#0 -> ns_0020", lines[0])
        self.assertTrue(any("ns_0020 breaks" in w for w in rep["warnings"]))


class JoinCards(unittest.TestCase):
    def test_card_excuses(self):
        cards = [(0.0, 2.3)]
        self.assertEqual(join.card_excuses([(100.0, 900.0, cards, {"in": 0.0, "out": 0.0})]), [(100.0, 102.3)])
        self.assertEqual(join.card_excuses([(100.0, 900.0, cards, {})]), [])                  # old automatic fades are never excused
        self.assertEqual(join.card_excuses([(100.0, 900.0, cards, {"in": 0.4, "out": 0.0})]), [])
        self.assertEqual(join.card_excuses([(0.0, 10.0, [(8.0, 10.0)], {"in": 0.4, "out": 0.0})]), [(8.0, 10.0)])

    def test_black_on_a_chapter_card_is_info_not_a_failure(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "j.mp4"
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                                "color=gray:s=160x90:r=30:d=2.2,drawbox=enable='between(t,1.0,1.25)':x=0:y=0:w=160:h=90:color=black:t=fill",
                                "-c:v", "libx264", "-pix_fmt", "yuv420p", str(f)], capture_output=True)
            if r.returncode:
                self.skipTest("ffmpeg unavailable")
            bad = join.verify(f, [1.0, 1.2], 30.0)
            ok = join.verify(f, [1.0, 1.2], 30.0, [(1.0, 2.2)])
        name = "join 1: no black frames within +-0.6 s"
        c_bad = next(c for c in bad["checks"] if c["name"] == name)
        c_ok = next(c for c in ok["checks"] if c["name"] == name)
        self.assertFalse(c_bad["ok"])
        self.assertTrue(c_ok["ok"])
        self.assertIn("chapter card", c_ok["info"])
        self.assertTrue(ok["ok"])


class Scaffolds(unittest.TestCase):
    def cfg(self, pid):
        d = json.loads((ROOT / f"copycat/projects/{pid}/shot_overrides.json").read_text())
        return d["_config"]

    def test_10000_years(self):
        for s, start in zip((1, 2, 3, 4), (1000, 1038, 1500, 7500)):
            pid = f"naruto-1000y-p2-s{s}"
            c = self.cfg(pid)
            sbc = c["scoreboard"]
            self.assertEqual(sbc["start_years"], start)
            self.assertEqual((sbc["label"], sbc["moment_years"], sbc["moment_text"]), ("YEARS TRAINED", 10000, "10,000 YEARS"))
            self.assertTrue(sbc["gold_from_start"] and sbc["align_moment"])
            self.assertEqual(sbc["align"], "landing")
            self.assertEqual((c["fade_in_s"], c["fade_out_s"]), (0.4 if s == 1 else 0.0, 1.5 if s == 4 else 0.0))
            for f in ("plan.py", "uses.py", "cfg_base.json"):
                self.assertTrue((ROOT / f"copycat/projects/{pid}/plan/{f}").exists(), (pid, f))

    def test_sharingan_part2(self):
        for s in (1, 2, 3, 4):
            pid = f"naruto-sharingan-p2-s{s}"
            sbc = self.cfg(pid)["scoreboard"]
            self.assertEqual(sbc["label"], "JUTSU COPIED")
            self.assertTrue(sbc["gold_from_start"])
            self.assertIsNone(sbc["moment_years"])                                           # the moment is an event (moment_beat)
            if s == 1:
                self.assertEqual(sbc["start_years"], 1000)
            else:                                                                            # placeholder until the script exists
                self.assertTrue(sbc["start_years"] == "TODO" or sbc["start_years"] >= 1000, pid)
            self.assertTrue((ROOT / f"copycat/projects/{pid}/README.md").exists())


if __name__ == "__main__":
    unittest.main()
