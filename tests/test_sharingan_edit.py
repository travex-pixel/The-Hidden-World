"""Sharingan eye edit (copycat/sharingan_edit.py), the `eyes` / `eye_open` power kinds (vfx.py) and the JUTSU COPIED scoreboard label."""
import unittest

import numpy as np

from copycat import mapper, scoreboard, sharingan_edit as se, vfx


def synth_eye(w=240, h=180, cx=120, cy=90, rx=22, ry=26):
    """skin, an eye-white almond, a blue iris with a dark pupil and a white highlight dot, a dark lash line on top."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    im = np.zeros((h, w, 3), np.uint8)
    im[:] = (240, 190, 160)                                              # skin
    almond = ((xx - cx) / 60.0) ** 2 + ((yy - cy) / 34.0) ** 2 < 1
    im[almond] = (245, 245, 250)                                         # eye-white
    iris = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1
    grad = (90 + 80 * (yy - (cy - ry)) / (2 * ry)).clip(0, 255)
    im[iris] = np.stack([60 + 0 * grad, grad * 0.8 + 30, 200 + 0 * grad], -1)[iris].astype(np.uint8)
    pup = ((xx - cx) / 7.0) ** 2 + ((yy - cy) / 8.0) ** 2 < 1
    im[pup] = (10, 12, 40)
    im[(xx - (cx + 9)) ** 2 + (yy - (cy - 10)) ** 2 < 6] = (255, 255, 255)    # highlight
    im[(yy < cy - 30) & (yy > cy - 34) & almond] = (20, 10, 10)             # lash line
    return im


EYE = dict(cx=120 / 240, cy=90 / 180, r=22, ry=26, tomoe=3)


class EyeEdit(unittest.TestCase):
    def setUp(self):
        self.im = synth_eye()
        self.out, self.info = se.render_eye(self.im, EYE, seed=7)

    def test_deterministic(self):
        again, _ = se.render_eye(self.im, EYE, seed=7)
        self.assertTrue(np.array_equal(self.out, again))

    def test_iris_becomes_red_and_stays_inside_ellipse(self):
        h, w = self.im.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx + 0.5 - 120) / 22) ** 2 + ((yy + 0.5 - 90) / 26) ** 2)
        changed = np.abs(self.out.astype(int) - self.im.astype(int)).sum(-1) > 12
        self.assertGreater(changed.sum(), 400)
        self.assertEqual(int((changed & (d > 1.32)).sum()), 0, "nothing changes outside the (dilated) ellipse")
        inner = self.out[(d < 0.9)].astype(int)
        self.assertGreater(float((inner[:, 0] > inner[:, 2] + 40).mean()), 0.5, "the iris is red now")

    def test_skin_white_and_lash_untouched(self):
        h, w = self.im.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        sclera = (self.im[..., 0] > 240) & (self.im[..., 2] > 245) & (np.hypot((xx - 120) / 22.0, (yy - 90) / 26.0) > 1.4)
        lash = (self.im[..., 0] == 20)
        skin = (self.im[..., 2] == 160) & (np.hypot((xx - 120) / 22.0, (yy - 90) / 26.0) > 1.4)
        for m in (sclera, lash, skin):
            self.assertGreater(m.sum(), 50)
            self.assertTrue(np.array_equal(self.out[m], self.im[m]))

    def test_highlight_kept(self):
        self.assertGreater(int(self.out[80, 129].min()), 200)

    def test_far_shot_is_plain_red_without_tomoe(self):
        im = synth_eye(w=160, h=120, cx=80, cy=60, rx=3, ry=3.4)
        out, _ = se.render_eye(im, dict(cx=0.5, cy=0.5, r=3, ry=3.4), seed=1)
        px = out[60, 80].astype(int)
        self.assertLess(px.sum(), 400)
        ring = out[58:63, 83:86].astype(int).reshape(-1, 3)
        self.assertTrue(((ring[:, 0] > ring[:, 2] + 20)).any())

    def test_eyelid_clips_pattern(self):
        im = self.im.copy()
        im[:, :, :][(np.mgrid[0:180, 0:240][0] < 82)] = (240, 190, 160)          # skin (an eyelid) covers the top of the iris
        out, _ = se.render_eye(im, EYE, seed=7)
        self.assertTrue(np.array_equal(out[:78], im[:78]))

    def test_spec_and_vault_registration(self):
        spec = se.load_spec()
        ids = [e["id"] for e in spec["frames"]]
        self.assertEqual(len(ids), len(set(ids)))
        for e in spec["frames"]:
            self.assertTrue(e["id"].startswith("ns_") and e["src"].startswith("nr_"))
            self.assertTrue(0 < e["eye"]["cx"] < 1 and 0 < e["eye"]["cy"] < 1 and e["eye"]["r"] > 1)

    def test_mapper_ignores_derived_frames_without_whitelist(self):
        import json, tempfile, pathlib
        from copycat.domain_gate import AssetDomainGate
        a = dict(id="ns_9999", path="README.md", domain="anime_naruto", franchise="naruto", kind="anime_still", tags={"subjects": ["naruto"]}, edit="sharingan_left")
        b = dict(a, id="nr_9999")
        b.pop("edit")
        with tempfile.TemporaryDirectory() as d:
            v = pathlib.Path(d) / "vault.json"
            v.write_text(json.dumps({"assets": [a, b]}))
            out, _, _ = mapper.load_assets(AssetDomainGate("anime_naruto", "naruto"), {}, None, v, None)
        self.assertEqual([x["id"] for x in out], ["nr_9999"])


MK = dict(EYE, pattern="mangekyo_shisui")


def ring_runs(img, rho, cx=120, cy=90, rx=22, ry=26, n=720):
    """dark runs met walking once around the ellipse at normalised radius rho (dark = R < 75), and the share of red samples."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    px = img[(cy + rho * ry * np.sin(th)).astype(int), (cx + rho * rx * np.cos(th)).astype(int)].astype(int)
    dark = px[:, 0] < 75
    red = (px[:, 0] > 120) & (px[:, 0] > px[:, 1] + 60)
    gap = n // 60                                                       # breaks under 6 deg (a highlight dot, an aliased pixel) are not gaps
    closed = dark.copy()
    for k in range(1, gap + 1):
        closed |= np.roll(dark, k) & np.roll(dark, k - gap - 1)
    return int((closed & ~np.roll(closed, 1)).sum()), float(red.mean())


class MangekyoPattern(unittest.TestCase):
    def setUp(self):
        self.im = synth_eye()
        self.out, _ = se.render_eye(self.im, MK, seed=7)

    def test_deterministic(self):
        again, _ = se.render_eye(self.im, MK, seed=7)
        self.assertTrue(np.array_equal(self.out, again))

    def test_default_is_tomoe_and_unchanged(self):
        tomoe, _ = se.render_eye(self.im, EYE, seed=7)
        explicit, _ = se.render_eye(self.im, dict(EYE, pattern="tomoe"), seed=7)
        self.assertTrue(np.array_equal(tomoe, explicit), "pattern 'tomoe' is the default")
        self.assertFalse(np.array_equal(tomoe, self.out))
        self.assertEqual(se.pattern_name({}), "tomoe")
        with self.assertRaises(ValueError):
            se.pattern_name({"pattern": "rinnegan"})

    def test_stays_inside_the_mask(self):
        h, w = self.im.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx + 0.5 - 120) / 22) ** 2 + ((yy + 0.5 - 90) / 26) ** 2)
        changed = np.abs(self.out.astype(int) - self.im.astype(int)).sum(-1) > 12
        self.assertEqual(int((changed & (d > 1.32)).sum()), 0, "nothing changes outside the (dilated) ellipse")
        sclera = (self.im[..., 0] > 240) & (self.im[..., 2] > 245) & (d > 1.4)
        lash = self.im[..., 0] == 20
        self.assertTrue(np.array_equal(self.out[sclera | lash], self.im[sclera | lash]))
        self.assertGreater(int(self.out[80, 129].min()), 200, "highlight kept")
        lid = self.im.copy()
        lid[np.mgrid[0:180, 0:240][0] < 82] = (240, 190, 160)              # an eyelid covers the top of the iris
        out, _ = se.render_eye(lid, MK, seed=7)
        self.assertTrue(np.array_equal(out[:78], lid[:78]))

    def test_four_blades_red_ring_and_darker_than_tomoe(self):
        blades, red_share = ring_runs(self.out, 0.72)
        self.assertEqual(blades, 4, "four black blades cross the mid-iris")
        self.assertGreater(red_share, 0.12, "with red gaps between them")
        _, ring_red = ring_runs(self.out, 0.16)
        self.assertGreater(ring_red, 0.6, "red ring around the pupil")
        self.assertLess(int(self.out[90, 120, 0]), 75, "dark pupil")
        tomoe, _ = se.render_eye(self.im, EYE, seed=7)
        self.assertLess(ring_runs(self.out, 0.72)[1], ring_runs(tomoe, 0.72)[1], "the pinwheel is mostly black")
        self.assertEqual(ring_runs(tomoe, 0.72)[0], 0)

    def test_blades_sweep_clockwise(self):
        # blade centre angle at mid and outer radius: the outer one is further clockwise (screen y down: larger atan2 angle)
        def blade_angle(rho):
            th = np.linspace(0, 2 * np.pi, 1440, endpoint=False)
            px = self.out[(90 + rho * 26 * np.sin(th)).astype(int), (120 + rho * 22 * np.cos(th)).astype(int)].astype(int)
            dark = (px[:, 0] < 75).astype(float)
            # circular mean of the dark samples with 4-fold symmetry folded out
            z = (dark * np.exp(4j * th)).sum()
            return np.angle(z) / 4
        d = (blade_angle(0.85) - blade_angle(0.5)) % (np.pi / 2)
        self.assertTrue(0.05 < d < np.pi / 4, f"outer part of the blades lies clockwise of the inner part ({np.degrees(d):.0f} deg)")

    def test_small_iris_still_four_blades(self):
        im = synth_eye(w=160, h=120, cx=80, cy=60, rx=14, ry=16)
        out, _ = se.render_eye(im, dict(cx=0.5, cy=0.5, r=14, ry=16, pattern="mangekyo_shisui"), seed=1)
        self.assertEqual(ring_runs(out, 0.72, 80, 60, 14, 16)[0], 4)

    def test_vault_entry_marks_the_pattern(self):
        src = dict(id="nr_0001", caption="Naruto.", tags={"subjects": []})
        a = se.vault_entry(dict(id="ns_9998", src="nr_0001", eye=MK), src, self.out)
        self.assertEqual(a["eye_pattern"], "mangekyo_shisui")
        self.assertIn("Mangekyo", a["caption"])
        b = se.vault_entry(dict(id="ns_9997", src="nr_0001", eye=EYE), src, self.out)
        self.assertNotIn("eye_pattern", b)
        self.assertTrue(b["caption"].endswith("[edit: Sharingan in his left eye]"))


class Dimming(unittest.TestCase):
    """eye key `dim` (Part 3, the Izanagi price): 0 = unchanged Sharingan, 1 = blind white-grey iris."""
    STEPS = (0.0, 0.2, 0.4, 0.6, 0.8, 0.95, 1.0)

    def setUp(self):
        self.im = synth_eye()
        h, w = self.im.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        self.d = np.sqrt(((xx + 0.5 - 120) / 22) ** 2 + ((yy + 0.5 - 90) / 26) ** 2)
        self.outs = {s: se.render_eye(self.im, dict(EYE, dim=s), seed=7)[0] for s in self.STEPS}

    def stats(self, out):
        f = out[self.d < 0.9].astype(float)
        return dict(chroma=float((f[:, 0] - (f[:, 1] + f[:, 2]) / 2).mean()), lum=float(f.mean()), ink=float((f.max(1) < 60).mean()), sd=float(f.mean(1).std()))

    def test_default_unchanged(self):
        base, _ = se.render_eye(self.im, EYE, seed=7)
        self.assertTrue(np.array_equal(base, self.outs[0.0]), "dim 0 is the plain Sharingan, byte for byte")
        self.assertTrue(np.array_equal(base, se.render_eye(self.im, dict(EYE, dim=None), seed=7)[0]))
        e = dict(src="nr_0001", id="ns_9990", eye=EYE)
        self.assertEqual(se._seed(e), se._seed(dict(e, eye=dict(EYE, dim=0.6))), "a dim series shares its base's grain")

    def test_deterministic(self):
        for s in (0.4, 1.0):
            self.assertTrue(np.array_equal(self.outs[s], se.render_eye(self.im, dict(EYE, dim=s), seed=7)[0]))

    def test_monotonic_loss_of_light(self):
        st = [self.stats(self.outs[s]) for s in self.STEPS]
        for a, b in zip(st, st[1:]):
            if a["chroma"] > 10:
                self.assertLess(b["chroma"], a["chroma"] - 5, "the red light falls at every step")
            else:
                self.assertLessEqual(b["chroma"], a["chroma"] + 1)
            self.assertLessEqual(b["ink"], a["ink"] + 0.02, "the pattern never gets stronger")
        bright = [float(np.percentile(self.outs[s][self.d < 0.9].max(-1), 75)) for s in (0.0, 0.2, 0.4, 0.6)]
        self.assertTrue(all(b < a - 3 for a, b in zip(bright, bright[1:])), f"the eye gets darker through 0.6 {bright}")
        self.assertLess(st[3]["ink"], st[0]["ink"], "pattern thinner by 0.6")
        self.assertGreater(st[2]["chroma"], 40, "0.4 still reads as a red Sharingan")

    def test_blind_eye_is_blank_and_pale(self):
        s = self.stats(self.outs[1.0])
        self.assertLess(abs(s["chroma"]), 8, "no red left")
        self.assertGreater(s["lum"], 190, "pale white-grey")
        self.assertLess(s["sd"], 12, "no pattern, no pupil")
        self.assertEqual(s["ink"], 0.0)

    def test_stays_inside_the_eye(self):
        sclera = (self.im[..., 0] > 240) & (self.im[..., 2] > 245) & (self.d > 1.4)
        lash = self.im[..., 0] == 20
        for s in self.STEPS:
            out = self.outs[s]
            changed = np.abs(out.astype(int) - self.im.astype(int)).sum(-1) > 12
            self.assertEqual(int((changed & (self.d > 1.32)).sum()), 0)
            self.assertTrue(np.array_equal(out[sclera | lash], self.im[sclera | lash]))

    def test_vault_entry_and_series(self):
        src = dict(id="nr_0001", caption="Naruto.", tags={"subjects": []})
        a = se.vault_entry(dict(id="ns_9996", src="nr_0001", eye=dict(EYE, dim=0.6), dim_of="ns_9995"), src, self.im)
        self.assertEqual((a["eye_dim"], a["dim_of"]), (0.6, "ns_9995"))
        self.assertIn("dimmed 60 %", a["caption"])
        b = se.vault_entry(dict(id="ns_9994", src="nr_0001", eye=dict(EYE, dim=1.0)), src, self.im)
        self.assertIn("blind", b["caption"])
        c = se.vault_entry(dict(id="ns_9993", src="nr_0001", eye=EYE), src, self.im)
        self.assertNotIn("eye_dim", c)


class Specs(unittest.TestCase):
    def test_every_spec_has_unique_ids_and_valid_entries(self):
        import json, pathlib
        seen = set()
        paths = sorted(pathlib.Path(se.ROOT).glob(se.SPECS_GLOB))
        self.assertGreaterEqual(len(paths), 1)
        for p in paths:
            d = json.loads(p.read_text())
            for e in d["frames"]:
                self.assertNotIn(e["id"], seen, f"{e['id']} twice across the specs")
                seen.add(e["id"])
                kind = se.edit_kind(e)
                self.assertTrue(e["id"].startswith(se.EDITS[kind][0]) and e["src"].startswith("nr_"))
                for q in se.entry_eyes(e, required=False):
                    self.assertTrue(0 < q["cx"] < 1 and 0 < q["cy"] < 1 and q["r"] > 1 and 0 <= se.eye_dim(q) <= 1)
                if e.get("dim_of"):
                    base = next(x for x in d["frames"] if x["id"] == e["dim_of"])
                    self.assertEqual(base["src"], e["src"])
        self.assertLessEqual(se.all_spec_ids(), seen | {x["id"] for x in se.load_spec()["frames"]})

    def test_resolve_spec(self):
        self.assertEqual(se.resolve_spec("naruto-sharingan-p3-s1"), se.ROOT / "copycat/projects/naruto-sharingan-p3-s1/sharingan_frames.json")


class Clones(unittest.TestCase):
    def test_patch_moves_eye_and_stays_local(self):
        im = np.full((120, 200, 3), 210, np.uint8)
        yy, xx = np.mgrid[0:120, 0:200]
        im[(xx - 40) ** 2 + (yy - 60) ** 2 < 64] = (200, 20, 30)           # a red eye at (40, 60)
        cl = [{"from": [40 / 200, 60 / 120], "r": 16, "to": [150 / 200, 60 / 120], "rot": 30}]
        a, b = se.apply_clones(im, cl), se.apply_clones(im, cl)
        self.assertTrue(np.array_equal(a, b))
        self.assertGreater(int(a[60, 150, 0]) - int(a[60, 150, 2]), 120, "red eye pasted at the target")
        far = np.hypot(xx - 150, yy - 60) > 17
        self.assertTrue(np.array_equal(a[far], im[far]))


class EyesPower(unittest.TestCase):
    W, H = 640, 360

    def run_fx(self, spec, t=2.0, shot="s1"):
        fx = vfx.Power([spec], shot, self.W, self.H, 30)
        fr = np.full((self.H, self.W, 3), 40, np.uint8)
        return fx.apply(fr, int(t * 30), 150, lambda x, y: (x * self.W, y * self.H))

    def test_deterministic_and_visible(self):
        sp = {"kind": "eyes", "auto": 60, "region": [0.1, 0.1, 0.9, 0.9], "r": 4, "stagger": 1.0}
        a, b = self.run_fx(sp), self.run_fx(sp)
        self.assertTrue(np.array_equal(a, b))
        self.assertGreater(int((a[..., 0].astype(int) - a[..., 2].astype(int) > 60).sum()), 100)
        self.assertFalse(np.array_equal(a, self.run_fx(sp, shot="other")))

    def test_ignites_over_time(self):
        sp = {"kind": "eyes", "auto": 60, "region": [0.1, 0.1, 0.5, 0.5], "r": 4, "stagger": 2.0}
        early, late = self.run_fx(sp, 0.1), self.run_fx(sp, 3.0)
        red = lambda f: int((f[..., 0].astype(int) - f[..., 2].astype(int) > 60).sum())
        self.assertLess(red(early), red(late))

    def test_stays_out_of_caption_band_and_scoreboard_corner(self):
        pts = [[0.5, 0.95], [0.3, 0.9], [0.08, 0.08], [0.1, 0.06], [0.5, 0.4]]
        out = self.run_fx({"kind": "eyes", "src_pts": pts, "r": 6, "stagger": 0.2}, 2.0)
        red = (out[..., 0].astype(int) - out[..., 2].astype(int) > 60)
        self.assertEqual(int(red[int(self.H * 0.78):].sum()), 0)
        self.assertEqual(int(red[: int(self.H * 0.14), : int(self.W * 0.24)].sum()), 0)
        self.assertGreater(int(red.sum()), 10)                      # the point at the centre does light up

    def test_eye_open_is_brief(self):
        sp = {"kind": "eye_open", "src_at": [0.5, 0.5], "r": 30, "t": 0.2}
        mid = self.run_fx(sp, 0.3)
        gone = self.run_fx(sp, 1.0)
        base = np.full((self.H, self.W, 3), 40, np.uint8)
        self.assertGreater(int(np.abs(mid.astype(int) - base).sum()), 1000)
        self.assertTrue(np.array_equal(gone, base))


class JutsuLabel(unittest.TestCase):
    def test_mapper_block_carries_label_and_moment(self):
        timing = {"beats": [{"id": "b1", "start": 1.0, "end": 3.0}], "counters": []}
        script = {"chapters": [{"beats": [{"id": "b1", "counter": {"years": 1}}]}]}
        blk = mapper.scoreboard_block(script, timing, {"scoreboard": {"start_years": None, "label": "JUTSU COPIED", "moment_text": "1,000 JUTSU", "align": "landing"}})
        self.assertEqual(blk["label"], "JUTSU COPIED")
        self.assertEqual(blk["moment_text"], "1,000 JUTSU")
        tl = scoreboard.Timeline(blk)
        self.assertEqual((tl.label, tl.moment_text), ("JUTSU COPIED", "1,000 JUTSU"))

    def test_labels_fit_the_plate(self):
        spr = scoreboard.sprites(1080, "JUTSU COPIED")
        for text in ("JUTSU COPIED", "YEARS TRAINED", "A MUCH LONGER LABEL THAN THE PLATE"):
            m = spr.label_mask(text)
            cols = np.where(m.max(axis=0) > 0.1)[0]
            self.assertGreaterEqual(int(cols.min()), 0.05 * spr.pw)
            self.assertLessEqual(int(cols.max()), 0.95 * spr.pw)

    def test_years_trained_unchanged(self):
        spr = scoreboard.sprites(1080, "YEARS TRAINED")
        a = spr.label_mask("YEARS TRAINED")
        cols = np.where(a.max(axis=0) > 0.1)[0]
        self.assertGreater(int(cols.max() - cols.min()), 0.7 * spr.pw * 0.78)


if __name__ == "__main__":
    unittest.main()
