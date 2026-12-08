"""Window-centre crops for shot overrides (from naruto-1000y-p2-s1/plan/gen_s1.py), reusable by every plan.

    from crops import crop_of, Crops
    C = Crops(PROJ / "whitelist.json")            # frame sizes from the whitelist labels (w, h)
    C.crop("nr_1042", (0.52, 0.40, 1.3))          # -> {"x": pan_x, "y": pan_y, "zoom": 1.3}

Plans write a crop as the CENTRE of the wanted window in source fractions (cx, cy, zoom); the compositor's `crop` holds pan
fractions (compositor.fill_window semantics).  `pan()` inverts fill_window numerically, so what is written is what is seen.
Duo panels already use centre semantics (duo.py): give them (cx, cy, zoom) as they are.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]          # copycat/projects/<id>/plan/crops.py -> repo root
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def pan(asp, c, z, horiz, out_aspect=16 / 9):
    """Centre fraction c of a window at zoom z in a source of aspect `asp` -> the pan parameter that puts it there."""
    from copycat.compositor import fill_window
    cam = dict(z=1.0, px=0, py=0, sx=0, sy=0, amp=1)

    def centre(f):
        l, t, ww, wh = fill_window(asp, out_aspect, (f, 0.5) if horiz else (0.5, f), cam, "slow_push_in", (0, 0), z)
        return (l + ww / 2) if horiz else (t + wh / 2)
    lo, hi = 0.0, 1.0
    if c <= centre(lo):
        return 0.0
    if c >= centre(hi):
        return 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        if centre(m) < c:
            lo = m
        else:
            hi = m
    return round((lo + hi) / 2, 3)


def crop_of(w, h, c):
    """(w, h) of the source, c = (cx, cy, zoom) window centre -> the shot override's {"x", "y", "zoom"}."""
    cx, cy, z = c
    return {"x": pan(w / h, cx, z, True), "y": pan(w / h, cy, z, False), "zoom": z}


class Crops:
    """Frame sizes from a whitelist (labels carry w / h) so plans can say crop(asset, (cx, cy, zoom))."""

    def __init__(self, whitelist_path):
        wl = json.loads(Path(whitelist_path).read_text())
        self.sizes = {a: (v["w"], v["h"]) for a, v in wl.items() if not a.startswith("_")}

    def __contains__(self, a):
        return a in self.sizes

    def crop(self, a, c):
        w, h = self.sizes[a]
        return crop_of(w, h, c)
