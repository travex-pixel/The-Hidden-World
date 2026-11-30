"""Power treatments (vfx.Power) and the duo / reaction layout (duo.py): synthetic frames, no vault needed."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from copycat import vfx
from copycat.duo import DuoScene, geometry

W, H, FPS = 960, 540, 30


def base():
    rng = np.random.default_rng(3)
    a = (rng.random((H, W, 3)) * 90 + 60).astype(np.uint8)
    return a


class PowerTests(unittest.TestCase):
    def run_kind(self, spec, times):
        p = vfx.Power(spec, "t1", W, H, FPS, (0.5, 0.4))
        outs = []
        for t in times:
            fr = base()
            outs.append(p.apply(fr, int(t * FPS), 120, None))
        return outs

    def test_each_kind_changes_frame_and_keeps_caption_band(self):
        for kind, t in (("rasengan", 1.0), ("impact", 0.05), ("surge", 1.5), ("memory", 0.2), ("seal", 1.0)):
            out = self.run_kind({"kind": kind, "at": [0.5, 0.45]}, [t])[0]
            ref = base()
            self.assertGreater(np.abs(out.astype(int) - ref.astype(int)).mean(), 0.1, kind)
            if kind in ("rasengan", "surge", "seal"):       # impact (flash) and memory (echo of the whole frame) are full-frame by design
                band = slice(int(H * 0.80), H)
                self.assertLess(np.abs(out[band].astype(int) - ref[band].astype(int)).mean(), 8.0, kind)
                badge = (slice(0, int(H * 0.15)), slice(0, int(W * 0.19)))
                self.assertLess(np.abs(out[badge].astype(int) - ref[badge].astype(int)).mean(), 6.0, kind)

    def test_never_static(self):
        for kind in ("rasengan", "surge", "seal"):
            a, b = self.run_kind({"kind": kind, "at": [0.5, 0.45]}, [1.0, 1.1])
            self.assertGreater(np.abs(a.astype(int) - b.astype(int)).mean(), 0.02, kind)

    def test_deterministic_and_unknown_kind(self):
        a = self.run_kind({"kind": "surge"}, [1.0])[0]
        b = self.run_kind({"kind": "surge"}, [1.0])[0]
        self.assertTrue((a == b).all())
        with self.assertRaises(ValueError):
            vfx.Power({"kind": "nope"}, "x", W, H, FPS)

    def test_window(self):
        out = self.run_kind({"kind": "rasengan", "t": 2.0}, [1.0])[0]
        self.assertTrue((out == base()).all())


class DuoTests(unittest.TestCase):
    def test_geometry_variants(self):
        for v, n in (("side", 2), ("diag", 2), ("inset", 2), ("trio", 3)):
            self.assertEqual(len(geometry(v, n, 0, 1920, 1080)), n)

    def test_scene_pops_reaction_and_marks_speaker(self):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for i, col in enumerate(((200, 60, 60), (60, 60, 200))):
                p = Path(d) / f"{i}.png"
                Image.new("RGB", (640, 360), col).save(p)
                paths.append(str(p))
            panels = [dict(asset_id="a", _abs_path=paths[0], crop=dict(x=.5, y=.5, zoom=1.0), speaker="IRUKA"),
                      dict(asset_id="b", _abs_path=paths[1], crop=dict(x=.5, y=.5, zoom=1.0), speaker="NARUTO")]
            shot = dict(id="d1", start=0, end=4, type="duo", panels=panels,
                        duo=dict(variant="side", big=0, react=0.5, speakers=[dict(t0=0, t1=1.8, panel=0)]))
            sc = DuoScene(shot, W, H, FPS, np.full((H, W, 3), 255, np.uint8), {"IRUKA": (217, 180, 138)})
            n = 4 * FPS
            early, late = sc.frame(int(0.4 * FPS), n), sc.frame(int(3.0 * FPS), n)
            self.assertLess(early[:, int(W * 0.8):, 2].mean(), 100)        # reaction panel (blue) not in yet
            self.assertGreater(late[:, int(W * 0.8):, 2].mean(), 150)      # ...and in later
            self.assertGreater(np.abs(sc.frame(60, n).astype(int) - sc.frame(61, n).astype(int)).sum(), 0)


if __name__ == "__main__":
    unittest.main()
