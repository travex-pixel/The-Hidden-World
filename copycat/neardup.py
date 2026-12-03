"""Same picture at two sizes / crops (Part 3 fix for the mapper's near-duplicate rule).

The vault's 64-bit dHash only catches a frame stored twice at the SAME framing: the wiki often holds one frame as a 16:9 HD
capture and as a 4:3-ish SD crop or a slight zoom (nr_1154 / nr_2401, nr_1069 / nr_0702, nr_0940 / nr_1788, nr_2410 / nr_1444 /
nr_2412), whose dHashes differ by 13-25 bits, as much as unrelated frames.  Two stages:

1. colour prefilter: 6x6x6 RGB histogram of the central region of a 64x48 thumbnail; pairs whose histogram intersection is below
   ``HIST_MIN`` (0.62) are different pictures (the known pairs sit at 0.71-0.94; 99 % of random pairs below 0.61);
2. ``match``: the central 50 % x 60 % of one grey thumbnail (64 px high) searched in the other at five scales (0.8-1.25) with
   normalised cross-correlation, both ways; ``NCC_MIN`` 0.86 (known pairs 0.89-1.0, random pairs 99.9 % below 0.83).

Opt-in in the mapper: ``_config.near_dup_crops: true`` (on by default for ``"beast": true`` scripts).  Results are cached per pair in
``build/copycat/neardup_cache.json`` (key: both ids + file sizes), features in memory.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
HIST_MIN = 0.62
NCC_MIN = 0.86
CACHE = ROOT / "build/copycat/neardup_cache.json"
_F: dict = {}


def features(path):
    """(hist (216,) float32 summing to 1, grey thumbnail 64 px high float32, low-contrast flag) of an image file."""
    key = (str(path), os.path.getsize(path))
    if key not in _F:
        im = Image.open(path)
        im.draft("RGB", (320, 240))
        im = im.convert("RGB")
        a = np.asarray(im.resize((64, 48), Image.BILINEAR))
        w = a.shape[1]
        c = np.ascontiguousarray(a[6:42, int(w * .15):int(w * .85)])
        h = cv2.calcHist([c], [0, 1, 2], None, [6, 6, 6], [0, 256] * 3).flatten()
        g = im.convert("L")
        gw = max(8, int(round(g.width * 64 / g.height)))
        t = np.asarray(g.resize((gw, 64), Image.BILINEAR), np.float32)
        _F[key] = (h / max(h.sum(), 1), t, float(t.std()) < 8.0)
    return _F[key]


def match(ta, tb):
    """Best normalised cross-correlation of either thumbnail's centre found in the other (scales 0.8-1.25)."""
    best = -1.0
    for a_, b_ in ((ta, tb), (tb, ta)):
        h, w = a_.shape
        t = a_[int(h * .2):int(h * .8), int(w * .25):int(w * .75)]
        for s in (0.8, 0.9, 1.0, 1.1, 1.25):
            tt = cv2.resize(t, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            if tt.shape[0] > b_.shape[0] or tt.shape[1] > b_.shape[1]:
                continue
            best = max(best, float(cv2.matchTemplate(b_, tt, cv2.TM_CCOEFF_NORMED).max()))
    return best


def same_picture(path_a, path_b):
    ha, ta, fa = features(path_a)
    hb, tb, fb = features(path_b)
    if fa or fb or np.minimum(ha, hb).sum() < HIST_MIN:
        return False
    return match(ta, tb) >= NCC_MIN


def pairs(assets, root=ROOT, cache=True):
    """{asset id: set(ids of the same picture at another size / crop)} over `assets` (vault entries with `id`, `path`)."""
    items = [(a["id"], Path(root) / a["path"]) for a in assets if a.get("path") and (Path(root) / a["path"]).exists()]
    out = {i: set() for i, _ in items}
    if len(items) < 2:
        return out
    store = {}
    if cache and CACHE.exists():
        try:
            store = json.loads(CACHE.read_text())
        except ValueError:
            store = {}
    feats = [features(p) for _, p in items]
    H = np.stack([f[0] for f in feats]).astype(np.float32)
    flat = np.array([f[2] for f in feats])
    sizes = [os.path.getsize(p) for _, p in items]
    dirty = False
    for i in range(len(items) - 1):
        inter = np.minimum(H[i][None, :], H[i + 1:]).sum(1)
        for j in np.nonzero(inter >= HIST_MIN)[0] + i + 1:
            if flat[i] or flat[j]:
                continue
            (ia, _pa), (ib, _pb) = items[i], items[j]
            key = "|".join(sorted((f"{ia}:{sizes[i]}", f"{ib}:{sizes[j]}")))
            if key not in store:
                store[key] = round(match(feats[i][1], feats[j][1]), 4)
                dirty = True
            if store[key] >= NCC_MIN:
                out[ia].add(ib)
                out[ib].add(ia)
    if cache and dirty:
        try:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            tmp = CACHE.with_suffix(".tmp")
            tmp.write_text(json.dumps(store))
            os.replace(tmp, CACHE)
        except OSError:
            pass
    return out
