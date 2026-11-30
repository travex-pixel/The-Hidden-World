"""Scoreboard (copycat/scoreboard.py), its mapper block, the corner rule, the join tool and the 1,000-years project configs."""
import json
import unittest
from pathlib import Path

import numpy as np

from copycat import clone_grid, join, mapper, qa_verify, scoreboard as sb

ROOT = Path(__file__).resolve().parent.parent
W, H = 960, 540


def spec(events, start=None, **kw):
    return dict(start_years=start, events=[dict(t=t, years=y, beat=f"b{i}") for i, (t, y) in enumerate(events)], **kw)


class Formatting(unittest.TestCase):
    def test_format(self):
        self.assertEqual(sb.fmt_years(0), "0")
        self.assertEqual(sb.fmt_years(0.5), "½")
        self.assertEqual(sb.fmt_years(178), "178")
        self.assertEqual(sb.fmt_years(1000), "1,000")

    def test_symbols_and_layout(self):
        self.assertEqual(sb.symbols(835), {0: 5, 1: 3, 2: 8})
        self.assertEqual(sb.symbols(0.5), {0: sb.HALF})
        lay, w = sb.layout_x(4)
        self.assertIn(("c",), lay)
        self.assertNotIn(("c",), sb.layout_x(3)[0])
        self.assertLess(w, sb.PW - 40)                      # even "1,000" sits inside the plate


class TimelineTests(unittest.TestCase):
    def test_kinds(self):
        tl = sb.Timeline(spec([(5, 0), (9, 0.5), (12, 1), (20, 13)]))
        self.assertEqual([e["kind"] for e in tl.events], ["first", "tick", "tick", "tick"])
        self.assertEqual(tl.first_t, 5)
        self.assertFalse(tl.state(4.9)["visible"])
        st = tl.state(5.2)
        self.assertTrue(st["visible"])
        self.assertLess(st["slide"], 1)

    def test_start_years_visible_from_zero_and_repeats_are_ignored(self):
        tl = sb.Timeline(spec([(10, 835), (20, 900), (30, 999), (40, 1000), (90, 1000)], start=835))
        st = tl.state(0.0)
        self.assertTrue(st["visible"])
        self.assertEqual(st["value"], 835)
        self.assertEqual([e["years"] for e in tl.events], [900, 999, 1000])
        self.assertEqual(tl.moment["years"], 1000)
        self.assertEqual(tl.moment["roll"], sb.MOMENT_ROLL)

    def test_moment_choreography(self):
        tl = sb.Timeline(spec([(10, 999), (30, 1000)], start=900))
        T = 30
        self.assertEqual(tl.state(T - 1)["gold"], 0.0)
        self.assertGreater(tl.state(T + 0.9)["hold"], 0.9)                        # big pose during the roll
        L = tl.landing()
        self.assertAlmostEqual(L, T + sb.MOMENT_ROLL)
        self.assertEqual(tl.state(L + 0.5)["gold"], 1.0)
        self.assertGreater(tl.state(L + 1.5)["hold"], 0.9)                         # holds ~2 s after landing
        self.assertEqual(tl.state(L + sb.MOMENT_HOLD_S + sb.MOMENT_RETURN_S + 0.1)["hold"], 0.0)
        self.assertEqual(tl.state(L + 60)["gold"], 1.0)                            # gold for the rest of the video

    def test_gold_from_start_when_segment_starts_at_1000(self):
        tl = sb.Timeline(spec([(5, 1000)], start=1000))
        self.assertEqual(tl.state(0)["gold"], 1.0)
        self.assertEqual(tl.events, [])


class CornerRule(unittest.TestCase):
    def panel(self, x, y, w=300, h=200):
        return dict(rect=[x, y, w, h])

    def test_modes(self):
        self.assertEqual(sb.badge_mode(None), 0.0)
        self.assertEqual(sb.badge_mode(dict(type="still")), 0.0)
        self.assertEqual(sb.badge_mode(dict(type="card")), 0.0)
        self.assertEqual(sb.badge_mode(dict(type="insert")), 1.0)
        hit = dict(type="clone_grid", grid=dict(mode="grid"), panels=[self.panel(70, 45)])
        miss = dict(type="clone_grid", grid=dict(mode="grid"), panels=[self.panel(900, 45), self.panel(70, 400)])
        self.assertEqual(sb.badge_mode(hit), 1.0)
        self.assertEqual(sb.badge_mode(miss), 0.0)
        self.assertEqual(sb.badge_mode(dict(type="clone_grid", grid=dict(mode="mosaic"), panels=[])), 1.0)

    def test_blend_is_smooth(self):
        v = [sb.compact_blend(0.0, 1.0, i) for i in range(12)]
        self.assertTrue(all(b >= a for a, b in zip(v, v[1:])))
        self.assertAlmostEqual(v[-1], 1.0)
        self.assertLess(v[0], 0.3)

    def test_reserved_band_clears_compact_badge(self):
        """With the scoreboard on, clone-grid panels start below the compact badge, so the compact rule never overlaps them."""
        old = clone_grid.TOP_INSET
        try:
            clone_grid.TOP_INSET = mapper.SCOREBOARD_TOP_INSET
            for n in (2, 3, 4, 6, 9):
                top = min(r[1] for r in clone_grid.layout(n))
                compact_bottom = sb.COMPACT[1][1] + sb.PH * sb.COMPACT[0]
                self.assertGreater(top, compact_bottom + 8, n)
                self.assertLessEqual(max(r[1] + r[3] for r in clone_grid.layout(n)), 745)
        finally:
            clone_grid.TOP_INSET = old
        self.assertEqual(min(r[1] for r in clone_grid.layout(2)), clone_grid.SAFE[1])      # old projects: unchanged


class Painting(unittest.TestCase):
    def frame(self):
        rng = np.random.default_rng(3)
        return rng.integers(60, 200, (H, W, 3), dtype=np.uint8)

    def test_hidden_before_first_event_leaves_frame_untouched(self):
        p = sb.ScoreboardPainter(W, H, spec([(5.0, 0)]))
        f = self.frame()
        g = f.copy()
        p.draw(g, 4.0)
        self.assertTrue((f == g).all())

    def test_badge_size_and_corner(self):
        p = sb.ScoreboardPainter(W, H, spec([(1.0, 0), (3.0, 1)]))
        x0, y0, x1, y1 = p.rect(2.0)
        self.assertTrue(0.09 <= (y1 - y0) / H <= 0.11, (y1 - y0) / H)
        self.assertLess(x1, W * 0.25)
        self.assertLess(y1, H * 0.22)
        x0c, y0c, x1c, y1c = p.rect(2.0, compact=1.0)
        self.assertLess(y1c - y0c, (y1 - y0) * 0.75)

    def test_never_touches_caption_zone_during_ticks_and_moment(self):
        sp = spec([(1.0, 0), (3.0, 13), (6.0, 999), (8.0, 1000)])
        p = sb.ScoreboardPainter(W, H, sp)
        base = self.frame()
        zone = slice(int(H * 0.78), H)
        for t in (1.2, 1.6, 3.2, 3.8, 6.4, 8.2, 8.9, 9.5, 10.5, 11.7, 13.0):
            if 9.5 <= t <= 10.4:
                pass
            f = base.copy()
            p.draw(f, t)
            if 9.5 <= t <= 9.7:                              # the white flash is full-frame by design
                continue
            diff = np.abs(f[zone].astype(int) - base[zone].astype(int)).max()
            if t < sp["events"][3]["t"] + sb.MOMENT_ROLL or t > 9.7 + 0.05:
                self.assertLessEqual(diff, 30, t)            # at most soft glow / sparks falling; no plate, no text

    def test_tick_changes_pixels_and_calm_between_ticks_is_nearly_static(self):
        p = sb.ScoreboardPainter(W, H, spec([(1.0, 0), (5.0, 1)]))
        base = self.frame()
        a, b, c = base.copy(), base.copy(), base.copy()
        p.draw(a, 3.0)
        p.draw(b, 3.5)
        p.draw(c, 5.3)
        calm = np.abs(a.astype(int) - b.astype(int)).mean()
        busy = np.abs(a.astype(int) - c.astype(int)).mean()
        self.assertLess(calm, 0.25)
        self.assertGreater(busy, calm * 3)

    def test_moment_flash_is_six_frames(self):
        sp = spec([(1.0, 999), (3.0, 1000)], start=900)
        p = sb.ScoreboardPainter(W, H, sp)
        L = 3.0 + sb.MOMENT_ROLL
        base = np.full((H, W, 3), 100, np.uint8)
        probe = (slice(int(H * 0.9), H), slice(0, 100))                                            # far from the badge and the rings
        lum = []
        for k in range(-2, 10):
            f = base.copy()
            p.draw(f, L + k / 30.0 + 1e-4)
            lum.append(float(f[probe].mean()))
        flash = [v for v in lum if v > 104]
        self.assertEqual(len(flash), sb.FLASH_FRAMES)
        self.assertLessEqual(max(lum), 100 + 155 * sb.FLASH_PEAK + 1)          # low opacity

    def test_signature_changes_with_events(self):
        a = sb.signature(spec([(1, 0), (5, 1)]), 0, 10)
        b = sb.signature(spec([(1, 0), (5, 2)]), 0, 10)
        self.assertNotEqual(a, b)
        self.assertEqual(sb.signature(spec([(1, 0), (5, 1)]), 0, 10), a)
        self.assertEqual(sb.signature(spec([(1, 0), (50, 2)]), 0, 10), sb.signature(spec([(1, 0), (60, 2)]), 0, 10))     # later events cannot change these frames


class MapperBlock(unittest.TestCase):
    script = dict(chapters=[dict(id="c", beats=[dict(id="b1", counter=dict(years=0)), dict(id="b2"), dict(id="b3", counter=dict(years=1))])])
    timing = dict(beats=[dict(id="b1", start=4.0), dict(id="b2", start=6.0), dict(id="b3", start=9.0)])

    def test_fallback_to_beat_start(self):
        blk = mapper.scoreboard_block(self.script, self.timing, {})
        self.assertEqual([(e["t"], e["years"]) for e in blk["events"]], [(4.0, 0), (9.0, 1)])
        self.assertIsNone(blk["start_years"])

    def test_exported_counter_times_win(self):
        t = dict(self.timing, counters=[dict(beat="b3", time=9.4, years=1)])
        blk = mapper.scoreboard_block(self.script, t, dict(scoreboard=dict(start_years=13)))
        self.assertEqual([(e["t"], e["years"]) for e in blk["events"]], [(4.0, 0), (9.4, 1)])
        self.assertEqual(blk["start_years"], 13)

    def test_no_scoreboard_for_old_projects(self):
        self.assertIsNone(mapper.scoreboard_block(dict(chapters=[dict(id="c", beats=[dict(id="b1")])]), dict(beats=[dict(id="b1", start=0)]), {}))
        for pid in ("naruto-whatif-ep01", "bc-whatif-ep01"):
            e = json.loads((ROOT / f"copycat/projects/{pid}/edit.json").read_text())
            self.assertNotIn("scoreboard", e)
            self.assertNotIn("fade", e)


class JoinTool(unittest.TestCase):
    def test_srt_merge_offsets(self):
        a = "1\n00:00:01,000 --> 00:00:02,500\nHello\n\n"
        b = "1\n00:00:00,500 --> 00:00:01,000\n[NARUTO] Hi\n\n"
        out = join.merge_srt([(0, a), (100.0, b)])
        self.assertIn("2\n00:01:40,500 --> 00:01:41,000\n[NARUTO] Hi", out)
        self.assertEqual(len(join.parse_srt(out)), 2)

    def test_chapters_first_line_zero_and_format(self):
        txt = join.chapters_text([(0, [(43.0, "I", "NIGHT ONE")]), (1000.0, [(3700.0 - 1000.0, "V", "THE DEAL")])])
        lines = txt.strip().splitlines()
        self.assertEqual(lines[0], "0:00 The Promise")
        self.assertEqual(lines[1], "0:43 I. Night One")
        self.assertEqual(lines[2], "1:01:40 V. The Deal")
        self.assertEqual(join.chapters_text([(0, [(0.0, "I", "A")])]).splitlines()[0], "0:00 I. A")
        self.assertEqual(join.yt_time(59.6), "1:00")


class QaPicks(unittest.TestCase):
    def test_ticks_are_hero_frames_and_32_frames(self):
        shots = [dict(id=f"s{i}", start=i * 10.0, end=i * 10.0 + 10.0, type="still", beat_id=None) for i in range(100)]
        edit = dict(fps=30, shots=shots, scoreboard=spec([(105.0, 1), (505.0, 999), (905.0, 1000)], start=0))
        picks = qa_verify.pick_frames(edit, 32)
        self.assertEqual(len(picks), 32)
        times = [t for t, _ in picks]
        self.assertTrue(any(abs(t - 105.5) < 0.1 for t in times))
        self.assertTrue(any(abs(t - (905.0 + sb.MOMENT_ROLL + 0.9)) < 0.1 for t in times))


class ProjectConfigs(unittest.TestCase):
    def test_starter_configs(self):
        start = {1: None, 2: 13, 3: 178, 4: 835}
        for s, v in start.items():
            pid = f"naruto-1000y-s{s}"
            cfg = json.loads((ROOT / f"copycat/projects/{pid}/shot_overrides.json").read_text())["_config"]
            self.assertEqual(cfg["scoreboard"]["start_years"], v)
            if s != 1:                                               # segment 1 is finished (windows / grid plan filled in)
                self.assertEqual(cfg["wl"]["windows"], {})
                self.assertEqual(cfg["grid_plan"], [])
            self.assertEqual(cfg["grid_faces"], "auto")
            self.assertEqual(cfg["fade_out_s"], 0.0)                 # no fade-to-black: the join feels like one film
            self.assertEqual(cfg["fade_in_s"], 0.4 if s == 1 else 0.0)
            script = json.loads((ROOT / f"copycat/projects/{pid}/script.json").read_text())
            self.assertFalse(any("stamp" in b for c in script["chapters"] for b in c["beats"]))
            self.assertTrue({c["id"] for c in script["chapters"]} <= set(cfg["wl"]["chapters"]), pid)
            if s > 1:
                first = script["chapters"][0]
                self.assertEqual(first["id"], "cold_open")
                self.assertFalse(first.get("card_seconds"))          # the bridge renders without a chapter card


if __name__ == "__main__":
    unittest.main()
