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
