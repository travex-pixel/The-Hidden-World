"""Scene builder: real characters cut out of real frames, staged over real backgrounds with light, weather and parallax.

    python -m copycat.scene add <film> <name> --bg nr_2602 [--note ..]       # new scene skeleton in copycat/projects/<film>/scenes.json
    python -m copycat.scene build [<film> | sc_0001 ..] [--out DIR] [--clips] [--no-vault]
    python -m copycat.scene sheet [<film> | sc_0001 ..] [--out DIR]          # review sheet: still + layer stack + mattes
    python -m copycat.scene matte nr_0183 [--box x0 y0 x1 y1] [--out png]   # matte one asset (cached), checkerboard preview

Every output is an EDIT OF REAL FRAMES: each layer (background, cut-out characters, crowds) is a real vault still; we only cut,
scale, grade, light, add weather and move a camera.  Each scene is registered as a derived vault asset ``sc_NNNN``
(``edit: "scene_composite"``, ``derived_from: [ids]``, caption ``[edit: composite of real frames ...]``); its image is the composed
1920x1080 still, and the layer stack stays in the spec so the compositor can render the shot with PARALLAX instead of a flat
Ken Burns (``compositor.make_scene`` hook -> ``SceneShot``).  ``camera: "parallax"`` on an ordinary still shot uses an automatic
matte to split it into subject + background (``ParallaxStill``).

Spec (``copycat/projects/<film>/scenes.json``)::

  {"scenes": [{"id": "sc_0001", "name": "...", "note": "...", "subjects": [..], "mood": [..], "time": "night",
     "bg": {"asset": "nr_2602", "crop": [x0, y0, x1, y1] (source fractions, 16:9 cover of it), "z": 8, "grade": {..}, "blur": 0},
     "layers": [{"asset": "nr_0183", "matte": {matte spec, below}, "x": .62, "y": .93 (anchor in output fractions),
                 "h": .55 (height of the cut-out as a fraction of the frame) | "scale": output px per source px,
                 "anchor": "feet" | "center" | [ax, ay] (sprite fractions), "flip": false, "rot": 0, "z": 1.0,
                 "grade": {"exp", "contrast", "sat", "tint": [r,g,b], "lift": [r,g,b], "match": 0..1},
                 "line": 0 | "auto" | px, "soften": px, "rim": true|{k,width,color}, "wrap": 0..1 (light wrap),
                 "shadow": {"k": .55, "w": 1.0, "h": .07, "cast": [dx, dy], "cast_k": .35, "blur": px}},
                {"type": "crowd", ...crowd spec, see Crowd} ,
                {"type": "rain" | "mist" | "rays" | "plate", ...}],
     "light": {"dir": [-1, -0.4] (light comes FROM this side), "color": [r,g,b], "k": .6},
     "fog": {"color": [r,g,b], "density": .0 .. .3, "z0": 1},
     "atmosphere": {"rain": {..}, "mist": {..}, "embers": {..}, "dust": {..}, "rays": {..}, "bloom": .3},
     "grade": "rain" | "sunset" | "dusk" | "night" | "overcast" | "none" | {"preset", "k", "exp", "sat", "tint"},
     "camera": {"move": "push_in" | "pull_out" | "pan_lr" | "pan_rl" | "drift_up" | "push_lr" | "fractal", "amp": 1.0,
                "shake": [{"t": s, "k": px, "dur": s}], "z0": 30, "target": [x, y]},
     "still_t": 0.5}]}

Matte spec: ``{"method": "isnet" | "poly" | "full", "box": [x0,y0,x1,y1] (source fractions the model sees), "keep": [poly..],
"cut": [poly..], "add": [poly..] (polys in source fractions), "lo": .2, "hi": .7, "seed": [x, y] (keep the component under it),
"fill": .002, "erode": .6, "feather": .7}``.  ``isnet`` = rembg's ``isnet-anime`` model (cached raw output per box under
``assets/cache/naruto/mattes/raw``; final matte per spec under ``assets/cache/naruto/mattes``); without rembg the ``poly`` route
(hand polygon, as the thumbnails do) is used when the spec has ``keep`` polygons, else it is an error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
FRANCHISE = "naruto"
VAULT = ROOT / "assets/cache/naruto/vault.json"
IMG_DIR = ROOT / "assets/cache/naruto/images"
MATTE_DIR = ROOT / "assets/cache/naruto/mattes"
PROJECTS = ROOT / "copycat/projects"
REVIEW = ROOT / "build/copycat/part3/scenes_test"
EDIT_NAME = "scene_composite"
ID_PREFIX = "sc_"
MATTE_VERSION = 2
W0, H0 = 1920, 1080
QUALITY = 94


# ============================================================================================================ small helpers
def _h(obj, n=10):
    return hashlib.sha1(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:n]


def _seed(*parts):
    return int(hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)


def smooth(a, b, x):
    t = np.clip((x - a) / max(b - a, 1e-6), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ease(p):
    p = min(max(p, 0.0), 1.0)
    c = 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2
    return 0.55 * p + 0.45 * c


def lum(x):
    return 0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]


_VI: dict = {}


def vault_index(refresh=False):
    if refresh or "v" not in _VI:
        try:
            _VI["v"] = {a["id"]: a for a in json.loads(VAULT.read_text())["assets"]}
        except FileNotFoundError:
            _VI["v"] = {}
    return _VI["v"]


def asset_path(ref) -> Path:
    """vault id -> image path; an existing file path is used as is (tests, scratch)."""
    p = Path(str(ref))
    if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and p.exists():
        return p
    a = vault_index().get(ref)
    if a and (ROOT / a["path"]).exists():
        return ROOT / a["path"]
    q = IMG_DIR / f"{ref}.jpg"
    if q.exists():
        return q
    raise FileNotFoundError(f"scene: asset {ref} not found")


_IMG: dict = {}


def load_rgb(ref) -> np.ndarray:
    p = str(asset_path(ref))
    if p not in _IMG:
        if len(_IMG) > 24:
            _IMG.clear()
        _IMG[p] = np.asarray(Image.open(p).convert("RGB"))
    return _IMG[p]


def poly_mask(shape, polys, ss=4):
    """Antialiased union of polygons given in fractions of (w, h) -> float32 (h, w)."""
    h, w = shape[:2]
    if not polys:
        return np.zeros((h, w), np.float32)
    im = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    for poly in polys:
        d.polygon([(x * w * ss, y * h * ss) for x, y in poly], fill=255)
    return np.asarray(im.resize((w, h), Image.BOX), np.float32) / 255.0


# ============================================================================================================ matting
_SESSION: dict = {}


class MatteUnavailable(RuntimeError):
    pass


def isnet_available():
    try:
        import rembg  # noqa: F401
        return True
    except Exception:
        return False


def _isnet(rgb: np.ndarray) -> np.ndarray:
    """rembg isnet-anime -> float32 alpha in [0, 1] (no post-processing)."""
    try:
        from rembg import new_session, remove
    except Exception as e:                                         # pragma: no cover - depends on the environment
        raise MatteUnavailable(f"rembg not installed ({e})")
    if "s" not in _SESSION:
        _SESSION["s"] = new_session("isnet-anime")
    m = remove(Image.fromarray(rgb), session=_SESSION["s"], only_mask=True, post_process_mask=False)
    return np.asarray(m, np.float32) / 255.0


def _box_px(box, w, h, pad=0.0):
    x0, y0, x1, y1 = box
    bw, bh = (x1 - x0) * w, (y1 - y0) * h
    X0 = int(max(0, math.floor(x0 * w - pad * bw)))
    Y0 = int(max(0, math.floor(y0 * h - pad * bh)))
    X1 = int(min(w, math.ceil(x1 * w + pad * bw)))
    Y1 = int(min(h, math.ceil(y1 * h + pad * bh)))
    return X0, Y0, X1, Y1


def raw_matte(ref, box=(0, 0, 1, 1), cache=True) -> np.ndarray:
    """Model output for the region ``box`` (source fractions, padded 4 %), pasted into a full-size float alpha."""
    rgb = load_rgb(ref)
    h, w = rgb.shape[:2]
    X0, Y0, X1, Y1 = _box_px(box, w, h, 0.04)
    key = f"{Path(str(ref)).stem}_{_h([X0, Y0, X1, Y1, w, h, 'isnet-anime'])}"
    cp = MATTE_DIR / "raw" / f"{key}.png"
    if cache and cp.exists():
        sub = np.asarray(Image.open(cp), np.float32) / 255.0
    else:
        sub = np.round(_isnet(np.ascontiguousarray(rgb[Y0:Y1, X0:X1])) * 255).astype(np.float32) / 255.0
        if cache:
            cp.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(np.clip(sub * 255 + 0.5, 0, 255).astype(np.uint8)).save(cp)
    out = np.zeros((h, w), np.float32)
    out[Y0:Y1, X0:X1] = sub
    return out


def _fill_small_holes(a, frac):
    if frac <= 0:
        return a
    m = (a > 0.5).astype(np.uint8)
    inv = 1 - m
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
    H, W = m.shape
    area_max = frac * max(1, int(m.sum()))
    out = a.copy()
    for k in range(1, n):
        x, y, bw, bh, ar = st[k]
        if x == 0 or y == 0 or x + bw >= W or y + bh >= H:
            continue                                               # touches the border: real background
        if ar <= area_max:
            out[lab == k] = 1.0
    return out


def _keep_component(a, seed):
    m = (a > 0.35).astype(np.uint8)
    n, lab = cv2.connectedComponents(m, connectivity=8)
    if n <= 2:
        return a
    H, W = m.shape
    if seed is None:
        sizes = np.bincount(lab.ravel())
        sizes[0] = 0
        k = int(np.argmax(sizes))
    else:
        sx, sy = int(seed[0] * (W - 1)), int(seed[1] * (H - 1))
        k = int(lab[sy, sx])
        if k == 0:                                                 # seed on a gap: nearest labelled pixel
            ys, xs = np.nonzero(lab)
            j = int(np.argmin((xs - sx) ** 2 + (ys - sy) ** 2))
            k = int(lab[ys[j], xs[j]])
    keep = cv2.dilate((lab == k).astype(np.uint8), np.ones((5, 5), np.uint8))
    return a * keep.astype(np.float32)


def refine_matte(a, spec, shape):
    lo, hi = float(spec.get("lo", 0.2)), float(spec.get("hi", 0.7))
    a = smooth(lo, hi, a).astype(np.float32)
    if spec.get("keep"):
        kb = float(spec.get("keep_blur", 1.2)) * (shape[0] / 1080.0 if spec.get("keep_blur") else 1.0)
        a = a * np.clip(cv2.GaussianBlur(poly_mask(shape, spec["keep"]), (0, 0), kb), 0, 1)
    if spec.get("add"):
        a = np.maximum(a, poly_mask(shape, spec["add"]))
    if spec.get("cut"):
        a = a * (1 - poly_mask(shape, spec["cut"]))
    if spec.get("seed") is not None or spec.get("largest"):
        a = _keep_component(a, spec.get("seed"))
    a = _fill_small_holes(a, float(spec.get("fill", 0.002)))
    er = float(spec.get("erode", 0.6))
    if er > 0:                                                     # sub-pixel erosion: shift the soft edge inwards
        d = cv2.erode(a, np.ones((3, 3), np.uint8))
        a = a - min(er, 1.0) * (a - d)
        if er > 1:
            a = cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * (er - 1)) + 1,) * 2))
    fe = float(spec.get("feather", 0.7))
    if fe > 0:
        a = cv2.GaussianBlur(a, (0, 0), fe)
    return np.clip(a, 0, 1).astype(np.float32)


def grabcut_matte(ref, spec, cache=True):
    """GrabCut on the box, seeded by the model (when available) and the hand polygons: flat anime colours make this the
    robust route for figures the model is unsure about.  ``keep`` = probable foreground region (outside it = background),
    ``sure`` = polygons that are certainly foreground, ``cut`` = certainly background."""
    rgb = load_rgb(ref)
    h, w = rgb.shape[:2]
    box = spec.get("box", [0, 0, 1, 1])
    X0, Y0, X1, Y1 = _box_px(box, w, h, 0.02)
    sub = np.ascontiguousarray(rgb[Y0:Y1, X0:X1])
    sh, sw = sub.shape[:2]
    mask = np.full((sh, sw), cv2.GC_PR_BGD, np.uint8)
    hint = None
    if isnet_available() and spec.get("hint", True):
        hint = raw_matte(ref, box, cache=cache)[Y0:Y1, X0:X1]
        hi = float(spec.get("hint_hi", 0.5))
        mask[hint > float(spec.get("hint_lo", 0.12))] = cv2.GC_PR_FGD
        if spec.get("hint_sure", True):
            sure = cv2.erode((hint > hi).astype(np.uint8), np.ones((5, 5), np.uint8))
            mask[sure > 0] = cv2.GC_FGD
    def pm(polys):
        full = poly_mask((h, w), polys)
        return full[Y0:Y1, X0:X1] > 0.5
    if spec.get("keep"):
        k = pm(spec["keep"])
        mask[(~k) & (mask != cv2.GC_FGD)] = cv2.GC_BGD
        if hint is None:
            mask[k] = cv2.GC_PR_FGD
        mask[(~k)] = cv2.GC_BGD
    if spec.get("sure"):
        mask[pm(spec["sure"])] = cv2.GC_FGD
    if spec.get("cut"):
        mask[pm(spec["cut"])] = cv2.GC_BGD
    # frame border of the box is background unless the box touches the image edge
    b = 2
    if Y0 > 0:
        mask[:b][mask[:b] != cv2.GC_FGD] = cv2.GC_BGD
    if X0 > 0:
        mask[:, :b][mask[:, :b] != cv2.GC_FGD] = cv2.GC_BGD
    if X1 < w:
        mask[:, -b:][mask[:, -b:] != cv2.GC_FGD] = cv2.GC_BGD
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    if (mask == cv2.GC_FGD).any() or (mask == cv2.GC_PR_FGD).any():
        cv2.grabCut(cv2.cvtColor(sub, cv2.COLOR_RGB2BGR), mask, None, bgd, fgd, int(spec.get("iters", 6)), cv2.GC_INIT_WITH_MASK)
    fg = ((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)).astype(np.float32)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    out = np.zeros((h, w), np.float32)
    out[Y0:Y1, X0:X1] = fg
    return out


def matte_key(ref, spec):
    return f"{Path(str(ref)).stem}_{_h([MATTE_VERSION, spec])}"


def get_matte(ref, spec=None, cache=True) -> np.ndarray:
    """Final float32 alpha (source resolution) for ``ref`` under ``spec``; cached as 8-bit PNG under MATTE_DIR."""
    spec = dict(spec or {})
    rgb = load_rgb(ref)
    shape = rgb.shape
    cp = MATTE_DIR / f"{matte_key(ref, spec)}.png"
    if cache and cp.exists():
        return np.asarray(Image.open(cp), np.float32) / 255.0
    method = spec.get("method", "isnet")
    box = spec.get("box", [0, 0, 1, 1])
    if method == "isnet" and not isnet_available() and spec.get("keep"):
        method = "poly"                                            # fallback: the hand polygon alone
    if method == "isnet":
        a = raw_matte(ref, box, cache=cache)
    elif method == "grabcut":
        a = grabcut_matte(ref, spec, cache=cache)
        spec = dict(spec, lo=0.0, hi=1.0, keep=None, add=spec.get("add"))
    elif method == "poly":
        if not spec.get("keep"):
            raise MatteUnavailable(f"matte for {ref}: method poly needs 'keep' polygons")
        a = poly_mask(shape, spec["keep"])
        spec = dict(spec, lo=0.0, hi=1.0)
    elif method == "full":
        a = np.zeros(shape[:2], np.float32)
        X0, Y0, X1, Y1 = _box_px(box, shape[1], shape[0])
        a[Y0:Y1, X0:X1] = 1.0
        spec = dict(spec, lo=0.0, hi=1.0)
    else:
        raise ValueError(f"matte method {method!r}")
    a = refine_matte(a, spec, shape)
    a = np.round(a * 255).astype(np.float32) / 255.0               # exactly what the cache holds: a cold and a warm build match
    if cache:
        cp.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)).save(cp)
    return a


def pushpull(img, w):
    """Fill colours where w ~ 0 from the nearest w ~ 1 pixels (multi-scale push-pull)."""
    pyr = [(img * w[..., None], w)]
    while min(pyr[-1][1].shape) > 8:
        c, ww = pyr[-1]
        pyr.append((cv2.pyrDown(c), cv2.pyrDown(ww)))
    c, ww = pyr[-1]
    est = c / np.maximum(ww, 1e-6)[..., None]
    for c, ww in reversed(pyr[:-1]):
        up = cv2.resize(est, (ww.shape[1], ww.shape[0]), interpolation=cv2.INTER_LINEAR)
        cur = c / np.maximum(ww, 1e-6)[..., None]
        k = np.clip(ww * 3.0, 0, 1)[..., None]
        est = cur * k + up * (1 - k)
    return est


def defringe(rgb, a, solid=0.96):
    """Decontaminate edge colours: semi-transparent pixels take the colour of the nearest solid foreground (the line art),
    so no halo of the old background survives."""
    w = (a >= solid).astype(np.float32)
    if w.sum() < 16:
        return rgb
    est = pushpull(rgb, w)
    k = smooth(0.5, solid, a)[..., None]
    return rgb * k + est * (1 - k)


class Cutout:
    """A real character cut out of a real frame: float32 rgb (0..1, decontaminated), alpha, cropped to the matte."""

    def __init__(self, ref, mspec=None, alpha=None):
        rgb = load_rgb(ref).astype(np.float32) / 255.0
        a = alpha if alpha is not None else get_matte(ref, mspec)
        ys, xs = np.nonzero(a > 0.02)
        if len(xs) == 0:
            raise ValueError(f"empty matte for {ref}")
        p = 3
        x0, x1 = max(0, xs.min() - p), min(a.shape[1], xs.max() + p + 1)
        y0, y1 = max(0, ys.min() - p), min(a.shape[0], ys.max() + p + 1)
        self.box = (x0, y0, x1, y1)
        self.src_size = (a.shape[1], a.shape[0])
        aa = np.ascontiguousarray(a[y0:y1, x0:x1])
        self.rgb = defringe(np.ascontiguousarray(rgb[y0:y1, x0:x1]), aa)
        self.a = aa
        # feet: bottom-centre of the solid mass (lowest 4 % of rows)
        rows = np.nonzero((aa > 0.5).any(1))[0]
        yb = rows.max() if len(rows) else aa.shape[0] - 1
        band = aa[max(0, int(yb - 0.04 * aa.shape[0])):yb + 1] > 0.5
        cols = np.nonzero(band.any(0))[0]
        self.feet = (float(cols.mean()) if len(cols) else aa.shape[1] / 2, float(yb))


# ============================================================================================================ colour
def grade_ops(x, g):
    """Per-layer grade on float rgb 0..1: exp (stops), contrast, sat, tint (multiplier), lift (added in the shadows), gamma."""
    if not g:
        return x
    if g.get("exp"):
        x = x * (2.0 ** float(g["exp"]))
    if g.get("gamma"):
        x = np.power(np.clip(x, 0, 1), float(g["gamma"]))
    if g.get("contrast", 1.0) != 1.0:
        x = (x - 0.5) * float(g["contrast"]) + 0.5
    if g.get("sat", 1.0) != 1.0:
        L = lum(x)[..., None]
        x = L + (x - L) * float(g["sat"])
    if g.get("tint"):
        x = x * np.array(g["tint"], np.float32)
    if g.get("lift"):
        x = x + np.array(g["lift"], np.float32) * (1 - np.clip(x, 0, 1)) ** 2
    return np.clip(x, 0, 1).astype(np.float32)


def match_stats(x, a, ref, k):
    """Move the layer's colour statistics (Lab mean / std, inside its matte) toward the reference region by k."""
    if k <= 0 or ref is None:
        return x
    m = a > 0.6
    if m.sum() < 32:
        return x
    lab = cv2.cvtColor(np.clip(x, 0, 1).astype(np.float32), cv2.COLOR_RGB2LAB)
    rl = cv2.cvtColor(np.clip(ref, 0, 1).astype(np.float32), cv2.COLOR_RGB2LAB).reshape(-1, 3)
    mu, sd = lab[m].mean(0), lab[m].std(0) + 1e-3
    rmu, rsd = rl.mean(0), rl.std(0) + 1e-3
    # only shift the colour cast and the brightness, and only part of the contrast (characters must keep their own colours)
    tgt_mu = np.array([mu[0] + (rmu[0] - mu[0]) * 0.5, mu[1] + (rmu[1] - mu[1]) * 0.6, mu[2] + (rmu[2] - mu[2]) * 0.6])
    scale = np.array([1.0 + (min(rsd[0] / sd[0], 1.3) - 1.0) * 0.4, 1.0, 1.0])
    out = (lab - mu) * scale + tgt_mu
    out = lab + (out - lab) * float(k)
    return np.clip(cv2.cvtColor(out.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1)


def _grade_rain(x):
    L = lum(x)[..., None]
    x = L + (x - L) * 0.55
    x = x * np.array([0.80, 0.92, 1.06], np.float32)
    x = np.power(np.clip(x, 0, 1), 1.12) * 0.86
    return x + np.array([0.030, 0.042, 0.058], np.float32) * (1 - x) ** 2


def _grade_sunset(x):
    L = lum(x)[..., None]
    x = L + (x - L) * 0.92
    hi = smooth(0.25, 0.95, L)
    warm = np.array([1.16, 0.90, 0.66], np.float32)
    cool = np.array([0.86, 0.74, 0.96], np.float32)
    x = x * (cool * (1 - hi) + warm * hi)
    x = np.power(np.clip(x, 0, 1), 1.06)
    return x + np.array([0.050, 0.018, 0.060], np.float32) * (1 - x) ** 2


def _grade_dusk(x):
    L = lum(x)[..., None]
    x = L + (x - L) * 0.75
    x = x * np.array([0.92, 0.80, 0.92], np.float32)
    x = np.power(np.clip(x, 0, 1), 1.15) * 0.82
    return x + np.array([0.040, 0.025, 0.065], np.float32) * (1 - x) ** 2


def _grade_overcast(x):
    L = lum(x)[..., None]
    x = L + (x - L) * 0.72
    x = x * np.array([0.93, 0.97, 1.02], np.float32)
    return 0.03 + x * 0.94


def _grade_night_px(x):
    """The pixel-wise part of ``vfx.night_grade`` (same curve; its moonlight rim is added separately, see Scene._grade)."""
    L = lum(x)[..., None]
    x = L + (x - L) * 0.50
    x = x * np.array([0.68, 0.90, 1.12], np.float32)
    x = np.power(np.clip(x, 0, 1), 1.25) * 0.68
    x = np.where(x > 0.55, 0.55 + (x - 0.55) * 0.55, x)
    return x + np.array([0.010, 0.026, 0.060], np.float32) * (1.0 - x) ** 2


NIGHT_RIM_RGB = (0.10, 0.22, 0.40)


def _night_rim1(x):
    """The moonlight rim's strength (H, W), before its colour."""
    H, W = x.shape[:2]
    sm = cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hi = np.clip(lum(sm) - 0.30, 0, 1)
    sig = max(0.5, W * 0.012 / 4)
    rim = np.clip(cv2.GaussianBlur(hi, (0, 0), sig) - 0.85 * cv2.GaussianBlur(hi, (0, 0), sig * 4.0), 0, 1)
    return cv2.resize(rim, (W, H), interpolation=cv2.INTER_LINEAR)


def night_rim(x):
    """Moonlight rim of ``vfx.night_grade``, computed at quarter resolution (it is a wide soft glow)."""
    rim = _night_rim1(x)
    return cv2.merge([rim * c for c in NIGHT_RIM_RGB])


def _grade_night(x):
    y = _grade_night_px(x)
    return y + night_rim(y) if x.ndim == 3 and x.shape[0] > 8 and x.shape[1] > 8 else y


GRADE_PRESETS = {"rain": _grade_rain, "sunset": _grade_sunset, "dusk": _grade_dusk, "overcast": _grade_overcast,
                 "night": _grade_night, "none": lambda x: x}


def scene_grade(x, g):
    if not g:
        return x
    if isinstance(g, str):
        g = {"preset": g}
    f = GRADE_PRESETS.get(g.get("preset", "none"))
    if f is None:
        raise ValueError(f"grade preset {g.get('preset')!r} (have {', '.join(GRADE_PRESETS)})")
    y = f(x)
    k = float(g.get("k", 1.0))
    if k != 1.0:
        y = x + (y - x) * k
    return grade_ops(y, {kk: v for kk, v in g.items() if kk in ("exp", "contrast", "sat", "tint", "lift", "gamma")})


# ============================================================================================================ camera
MOVES = ("push_in", "pull_out", "pan_lr", "pan_rl", "drift_up", "push_lr", "push_rl", "fractal", "static")
SHOT_CAMERA = {"slow_push_in": "push_in", "slow_pull_out": "pull_out", "pan_lr": "pan_lr", "pan_rl": "pan_rl",
               "drift_up": "drift_up", "impact_punch_zoom": "push_in", "parallax": "push_lr"}


class Camera:
    """Camera at p (0..1 of the shot): zoom Z and offset D (output px) for the subject plane z = 1; a layer at depth z
    moves by g = 1 / z of that (parallax).  ``fractal`` zooms log-linearly from z0 on ``target`` out to the full frame."""

    def __init__(self, spec, W, H, fps=30, seed=0):
        spec = dict(spec or {})
        self.move = spec.get("move", "push_in")
        if self.move not in MOVES:
            raise ValueError(f"camera move {self.move!r} (have {', '.join(MOVES)})")
        self.amp = float(spec.get("amp", 1.0))
        self.W, self.H, self.fps = W, H, fps
        self.shakes = spec.get("shake") or []
        self.z0 = float(spec.get("z0", 24.0))
        self.target = spec.get("target", [0.5, 0.5])
        self.hold = float(spec.get("hold", 0.12))
        self.seed = seed

    def at(self, p, t=None):
        W, H, a = self.W, self.H, self.amp
        e = ease(p)
        Z, Dx, Dy, V = 1.0, 0.0, 0.0, None
        m = self.move
        if m == "push_in":
            Z = 1.0 + 0.10 * a * e
        elif m == "pull_out":
            Z = 1.0 + 0.10 * a * (1 - e)
        elif m == "pan_lr":
            Z, Dx = 1.0 + 0.02 * a, -(e - 0.5) * 0.08 * W * a
        elif m == "pan_rl":
            Z, Dx = 1.0 + 0.02 * a, (e - 0.5) * 0.08 * W * a
        elif m == "drift_up":
            Z, Dy = 1.0 + 0.02 * a, (e - 0.5) * 0.05 * H * a
        elif m == "push_lr":
            Z, Dx = 1.0 + 0.06 * a * e, -(e - 0.5) * 0.05 * W * a
        elif m == "push_rl":
            Z, Dx = 1.0 + 0.06 * a * e, (e - 0.5) * 0.05 * W * a
        elif m == "fractal":
            q = min(max((p - self.hold) / max(1 - 2 * self.hold * 0.5, 1e-3), 0.0), 1.0)
            q = q * q * (3 - 2 * q) * 0.7 + q * 0.3
            Z = math.exp(math.log(self.z0) * (1 - q))
            u = math.log(Z) / math.log(self.z0)
            V = (W / 2 + (self.target[0] * W - W / 2) * u, H / 2 + (self.target[1] * H - H / 2) * u)
        sx = sy = 0.0
        if t is not None:
            for s in self.shakes:
                tt = t - float(s.get("t", 0.0))
                dur = float(s.get("dur", 0.45))
                if 0 <= tt <= dur:
                    k = float(s.get("k", 12.0)) * (H / 1080.0) * (1 - tt / dur) ** 1.6
                    rg = np.random.default_rng(self.seed + int(tt * 1000) * 7 + 13)
                    sx, sy = rg.uniform(-1, 1, 2) * k
        return dict(Z=Z, Dx=Dx, Dy=Dy, V=V, sx=float(sx), sy=float(sy))

    def max_shift(self):
        """Largest |offset| any layer at z >= 1 sees (px), for background headroom."""
        m = 0.0
        for p in np.linspace(0, 1, 9):
            c = self.at(p)
            m = max(m, abs(c["Dx"]), abs(c["Dy"]))
        return m + max([float(s.get("k", 12.0)) for s in self.shakes] + [0.0]) * self.H / 1080.0

    def matrix(self, cam, z, pin=None):
        """2x3 affine for output-space points of a layer at depth z (frame-space, before the camera)."""
        W, H = self.W, self.H
        C = (W / 2, H / 2)
        if cam["V"] is not None:                                   # fractal: no parallax, pure zoom about the moving view centre
            Z = cam["Z"]
            V = cam["V"]
            return np.array([[Z, 0, C[0] - V[0] * Z + cam["sx"]], [0, Z, C[1] - V[1] * Z + cam["sy"]]], np.float64)
        g = 1.0 / max(float(z), 0.05)
        Zl = 1.0 + (cam["Z"] - 1.0) * min(g, 2.5)
        dx, dy = cam["Dx"] * g + cam["sx"], cam["Dy"] * g + cam["sy"]
        return np.array([[Zl, 0, C[0] - C[0] * Zl + dx], [0, Zl, C[1] - C[1] * Zl + dy]], np.float64)


    def matrices(self, cam, zs):
        """``matrix`` for an array of depths -> (N, 2, 3): the same float64 arithmetic, element by element."""
        W, H = self.W, self.H
        C = (W / 2, H / 2)
        zs = np.asarray(zs, np.float64)
        out = np.zeros((len(zs), 2, 3), np.float64)
        if cam["V"] is not None:
            Z = cam["Z"]
            V = cam["V"]
            out[:, 0, 0] = out[:, 1, 1] = Z
            out[:, 0, 2] = C[0] - V[0] * Z + cam["sx"]
            out[:, 1, 2] = C[1] - V[1] * Z + cam["sy"]
            return out
        g = 1.0 / np.maximum(zs, 0.05)
        Zl = 1.0 + (cam["Z"] - 1.0) * np.minimum(g, 2.5)
        dx, dy = cam["Dx"] * g + cam["sx"], cam["Dy"] * g + cam["sy"]
        out[:, 0, 0] = out[:, 1, 1] = Zl
        out[:, 0, 2] = C[0] - C[0] * Zl + dx
        out[:, 1, 2] = C[1] - C[1] * Zl + dy
        return out


def _compose(A, B):
    """A after B for 2x3 affines."""
    A3 = np.vstack([A, [0, 0, 1]])
    B3 = np.vstack([B, [0, 0, 1]])
    return (A3 @ B3)[:2]


# ============================================================================================================ sprites
_BAND_PX = 24_000                # pixels of a patch blended per step (the float32 temporaries stay in the CPU cache)


def _reference_draw():
    """COPYCAT_CROWD_REFERENCE=1: the plain numpy blends and the member-by-member crowd loop (to check the fast paths)."""
    return bool(os.environ.get("COPYCAT_CROWD_REFERENCE"))


def _over_patch(out, w, x0, y0, alpha=1.0):
    """Premultiplied "over" of a warped float32 RGBA patch whose top-left is (x0, y0), exactly as ``Sprite.draw`` does it::

        roi = out[y0:y0 + h, x0:x0 + w];  roi *= 1 - patch[..., 3:4] * alpha;  roi += patch[..., :3] * alpha

    Same float32 operations per element (alpha 1.0 multiplies are exact and skipped), but on contiguous planes instead of
    numpy's (h, w, 3) * (h, w, 1) broadcast whose inner loop is 3 elements long: bit-identical, 4-7x faster."""
    h, wd = w.shape[:2]
    step = max(1, _BAND_PX // max(wd, 1))
    for r0 in range(0, h, step):
        p = w[r0:r0 + step]
        roi = out[y0 + r0:y0 + r0 + p.shape[0], x0:x0 + wd]
        a = cv2.extractChannel(p, 3)
        rgb = cv2.cvtColor(p, cv2.COLOR_BGRA2BGR)                  # the three colour planes, order kept
        if alpha != 1.0:
            np.multiply(a, alpha, out=a)
            np.multiply(rgb, alpha, out=rgb)
        np.subtract(1, a, out=a)
        cv2.multiply(roi, cv2.cvtColor(a, cv2.COLOR_GRAY2BGR), dst=roi)
        cv2.add(roi, rgb, dst=roi)


def _fast_over(out, w, alpha):
    return (type(alpha) in (float, int) and isinstance(out, np.ndarray) and out.dtype == np.float32 and out.ndim == 3
            and out.shape[2] == 3 and out.strides[1:] == (12, 4) and w.dtype == np.float32 and w.ndim == 3 and w.shape[2] == 4
            and w.flags.c_contiguous and not _reference_draw())


class Sprite:
    """Premultiplied float32 RGBA with a mip chain; ``draw`` warps it into a frame with sub-pixel precision."""

    def __init__(self, rgb, a):
        self.levels = [np.dstack([rgb * a[..., None], a]).astype(np.float32)]
        while min(self.levels[-1].shape[:2]) > 8 and len(self.levels) < 7:
            self.levels.append(cv2.resize(self.levels[-1], (max(1, self.levels[-1].shape[1] // 2), max(1, self.levels[-1].shape[0] // 2)),
                                          interpolation=cv2.INTER_AREA))
        self.h, self.w = self.levels[0].shape[:2]

    def warp(self, shape, M):
        """The warped premultiplied RGBA patch Sprite.draw blends, and its top-left in the output: (patch, x0, y0) or None."""
        H, W = shape[:2]
        s = math.sqrt(abs(M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0]))
        lv = 0
        while lv + 1 < len(self.levels) and s * (2 ** (lv + 1)) <= 1.0:
            lv += 1
        src = self.levels[lv]
        f = 2 ** lv
        Ml = M.copy()
        Ml[:, :2] = M[:, :2] * f
        corners = np.array([[0, 0, 1], [src.shape[1], 0, 1], [0, src.shape[0], 1], [src.shape[1], src.shape[0], 1]], np.float64)
        pts = corners @ Ml.T
        x0, y0 = int(max(0, math.floor(pts[:, 0].min()) - 1)), int(max(0, math.floor(pts[:, 1].min()) - 1))
        x1, y1 = int(min(W, math.ceil(pts[:, 0].max()) + 2)), int(min(H, math.ceil(pts[:, 1].max()) + 2))
        if x1 <= x0 or y1 <= y0:
            return None
        Mr = Ml.copy()
        Mr[0, 2] -= x0
        Mr[1, 2] -= y0
        Mc = Mr.copy()
        Mc[:, 2] += Mr[:, :2] @ np.array([0.5, 0.5]) - 0.5
        return cv2.warpAffine(src, Mc, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0), x0, y0

    def draw(self, out, M, alpha=1.0, mode="over", color=None):
        """M maps sprite px (level 0) -> output px.  mode: over | add | multiply (rgba alpha = shade amount, color = shade tint)."""
        H, W = out.shape[:2]
        s = math.sqrt(abs(M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0]))
        lv = 0
        while lv + 1 < len(self.levels) and s * (2 ** (lv + 1)) <= 1.0:
            lv += 1
        src = self.levels[lv]
        f = 2 ** lv
        Ml = M.copy()
        Ml[:, :2] = M[:, :2] * f
        corners = np.array([[0, 0, 1], [src.shape[1], 0, 1], [0, src.shape[0], 1], [src.shape[1], src.shape[0], 1]], np.float64)
        pts = corners @ Ml.T
        x0, y0 = int(max(0, math.floor(pts[:, 0].min()) - 1)), int(max(0, math.floor(pts[:, 1].min()) - 1))
        x1, y1 = int(min(W, math.ceil(pts[:, 0].max()) + 2)), int(min(H, math.ceil(pts[:, 1].max()) + 2))
        if x1 <= x0 or y1 <= y0:
            return
        Mr = Ml.copy()
        Mr[0, 2] -= x0
        Mr[1, 2] -= y0
        # pixel-centre convention: OpenCV maps pixel centres, our coordinates are continuous (0 = left edge)
        Mc = Mr.copy()
        Mc[:, 2] += Mr[:, :2] @ np.array([0.5, 0.5]) - 0.5
        warped = cv2.warpAffine(src, Mc, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        if mode == "over" and _fast_over(out, warped, alpha):
            _over_patch(out, warped, x0, y0, alpha)
            return
        a = warped[..., 3:4] * alpha
        roi = out[y0:y1, x0:x1]
        if mode == "over":
            roi *= (1 - a)
            roi += warped[..., :3] * alpha
        elif mode == "add":
            roi += warped[..., :3] * alpha
        elif mode == "screen":
            roi[:] = 1 - (1 - roi) * (1 - np.clip(warped[..., :3] * alpha, 0, 1))
        else:                                                      # multiply: shadow
            col = np.array(color if color is not None else (0.0, 0.0, 0.0), np.float32)
            roi *= (1 - a * (1 - col))


def thicken_lines(rgb, a, r):
    """Darken / widen the dark line art by r px (a cut-out that will be scaled down keeps its stroke weight)."""
    if r <= 0.05:
        return rgb
    L = lum(rgb)
    k = int(math.ceil(r)) * 2 + 1
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    er = cv2.erode(rgb, ker)
    Le = lum(er)
    dark = smooth(0.42, 0.18, Le) * (Le < L - 0.05)
    frac = min(r / math.ceil(r), 1.0)
    w = (dark * frac * smooth(0.3, 0.8, a))[..., None]
    return rgb * (1 - w) + er * w


class CutoutLayer:
    """A cut-out character placed in the frame (see module doc for keys)."""

    def __init__(self, spec, scene):
        self.spec = spec
        self.z = float(spec.get("z", 1.0))
        W, H = scene.W, scene.H
        cut = Cutout(spec.get("path") or spec["asset"], spec.get("matte"))
        rgb, a = cut.rgb, cut.a
        fx, fy = cut.feet
        if spec.get("flip"):
            rgb, a = rgb[:, ::-1].copy(), a[:, ::-1].copy()
            fx = rgb.shape[1] - fx
        hh = a.shape[0]
        if spec.get("h") is not None:
            s = float(spec["h"]) * H / hh
        else:
            s = float(spec.get("scale", 1.0)) * H / 1080.0
        headroom = scene.zoom_need(self.z)
        sp = min(1.0, s * headroom)                               # never upsample beyond what is needed
        if spec.get("line"):                                       # keep the stroke weight of a cut-out that is scaled down a lot
            r = max(0.0, 0.55 * (1.0 / max(s, 1e-3) - 1.0)) if spec["line"] == "auto" else float(spec["line"])
            rgb = thicken_lines(rgb, a, min(r, 3.0))
        tw, th = max(2, int(round(rgb.shape[1] * sp))), max(2, int(round(rgb.shape[0] * sp)))
        interp = cv2.INTER_AREA if sp < 1 else cv2.INTER_CUBIC
        rgb = np.clip(cv2.resize(rgb, (tw, th), interpolation=interp), 0, 1)
        a = np.clip(cv2.resize(a, (tw, th), interpolation=interp), 0, 1)
        if spec.get("soften"):
            sg = float(spec["soften"]) * sp / max(s, 1e-6)
            rgb = cv2.GaussianBlur(rgb, (0, 0), sg)
            a = cv2.GaussianBlur(a, (0, 0), sg * 0.6)
        if spec.get("sharpen"):                                    # unsharp mask (a soft source next to a crisp one)
            bl = cv2.GaussianBlur(rgb, (0, 0), 1.2)
            rgb = np.clip(rgb + float(spec["sharpen"]) * (rgb - bl), 0, 1)
        self.pre = sp                                              # sprite px per source px
        self.s = s                                                 # output px per source px
        anc = spec.get("anchor", "feet")
        if anc == "feet":
            ax, ay = fx * sp, fy * sp
        elif anc == "center":
            ax, ay = tw / 2, th / 2
        else:
            ax, ay = anc[0] * tw, anc[1] * th
        self.anchor = (ax, ay)
        self.pos = (float(spec.get("x", 0.5)) * W, float(spec.get("y", 0.9)) * H)
        self.rot = float(spec.get("rot", 0.0))
        k = s / sp
        self.M0 = self._place(k)
        # colour: grade, match to what is behind, fog by depth, rim light, light wrap
        bgref = scene.bg_region(self.M0, tw, th, a)
        g = spec.get("grade") or {}
        rgb = match_stats(rgb, a, bgref, float(g.get("match", 0.0)))
        rgb = grade_ops(rgb, g)
        rgb = scene.fog_mix(rgb, self.z)
        light = scene.light
        rim = spec.get("rim", bool(light))
        if rim and light:
            rs = rim if isinstance(rim, dict) else {}
            rgb = rim_light(rgb, a, light["dir"], rs.get("color", light.get("color", [1, 0.95, 0.85])),
                            float(rs.get("k", light.get("k", 0.5))), float(rs.get("width", 2.2)) * sp / max(s, 1e-6) * (H / 1080.0))
        wrap = float(spec.get("wrap", 0.35))
        if wrap > 0 and bgref is not None:
            rgb = light_wrap(rgb, a, scene.bg_under(self.M0, tw, th), wrap, 6.0 * sp / max(s, 1e-6) * H / 1080.0)
        self.sprite = Sprite(rgb, a)
        self.shadow = None
        sh = spec.get("shadow")
        if sh:
            self.shadow = ShadowSprite(a, (ax, ay), sh, light, sp / max(s, 1e-6) * H / 1080.0)
        self.subjects = spec.get("subjects") or []

    def _place(self, k):
        ax, ay = self.anchor
        c, s_ = math.cos(math.radians(self.rot)), math.sin(math.radians(self.rot))
        R = np.array([[k * c, -k * s_], [k * s_, k * c]])
        t = np.array(self.pos) - R @ np.array([ax, ay])
        return np.hstack([R, t[:, None]])

    def draw(self, out, cam, scene, t):
        M = _compose(scene.camera.matrix(cam, self.z), self.M0)
        if self.shadow is not None:
            self.shadow.draw(out, M)
        self.sprite.draw(out, M)


def rim_light(rgb, a, direction, color, k, width):
    """Light from ``direction`` (the side the light comes FROM, output axes): brighten the matte edge facing it."""
    dx, dy = direction
    n = math.hypot(dx, dy) or 1.0
    dx, dy = dx / n, dy / n
    w = max(0.8, width)
    M = np.float32([[1, 0, -dx * w], [0, 1, -dy * w]])
    sh = cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), borderValue=0)
    # pixels whose neighbour toward the light is transparent are lit
    edge = np.clip(a - sh, 0, 1)
    edge = cv2.GaussianBlur(edge, (0, 0), max(0.5, w * 0.35)) * a
    col = np.array(color, np.float32)
    if col.max() > 1.5:
        col = col / 255.0
    L = lum(rgb)[..., None]
    lit = 1 - (1 - rgb) * (1 - col * 0.85)                         # screen
    m = (edge * k)[..., None] * smooth(0.03, 0.14, L)               # keep the black outline black
    return np.clip(rgb * (1 - m) + lit * m, 0, 1)


def light_wrap(rgb, a, bg_under, k, sigma):
    """Bleed the blurred background colour a few px into the cut-out's edge (the trick that hides seams)."""
    if bg_under is None:
        return rgb
    sigma = max(1.0, sigma)
    inner = cv2.GaussianBlur(a, (0, 0), sigma)
    edge = np.clip(1 - inner, 0, 1) * a
    blur = cv2.GaussianBlur(bg_under, (0, 0), sigma * 1.5)
    m = (edge * k)[..., None]
    lit = 1 - (1 - rgb) * (1 - blur)
    return np.clip(rgb * (1 - m) + lit * m, 0, 1)


class ShadowSprite:
    """Contact shadow (soft ellipse at the feet) + optional cast shadow (the silhouette squashed and sheared along the light)."""

    def __init__(self, a, feet, spec, light, pxs):
        spec = spec if isinstance(spec, dict) else {}
        self.k = float(spec.get("k", 0.55))
        self.color = spec.get("color", [0.10, 0.12, 0.18])
        h, w = a.shape
        fx, fy = feet
        cols = np.nonzero((a > 0.5).any(0))[0]
        span = (cols.max() - cols.min()) if len(cols) else w
        ew = float(spec.get("w", 0.9)) * span / 2
        eh = float(spec.get("h", 0.07)) * h
        cast = spec.get("cast")
        cast_k = float(spec.get("cast_k", 0.35))
        pad = int(max(ew, eh) * 2 + (abs(cast[0]) * h if cast else 0) + 8)
        Hc, Wc = h + 2 * pad, w + 2 * pad
        m = np.zeros((Hc, Wc), np.float32)
        cv2.ellipse(m, (int(fx + pad), int(fy + pad)), (max(1, int(ew)), max(1, int(eh))), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
        m = cv2.GaussianBlur(m, (0, 0), max(1.0, eh * 0.6))
        m *= self.k
        if cast:
            dx, sy = float(cast[0]), float(cast[1]) if len(cast) > 1 else 0.3
            src = np.zeros((Hc, Wc), np.float32)
            src[pad:pad + h, pad:pad + w] = a
            yb = fy + pad
            # x' = x + dx * (yb - y); y' = yb + sy * (yb - y)  -> cast lies "behind" (up the screen) when sy < 0
            A = np.float32([[1, -dx, dx * yb], [0, -sy, yb + sy * yb]])
            cs = cv2.warpAffine(src, A, (Wc, Hc), borderValue=0)
            cs = cv2.GaussianBlur(cs, (0, 0), float(spec.get("blur", 3.0)) * pxs + 1.0)
            fade = np.clip(1 - np.abs(np.arange(Hc, dtype=np.float32) - yb)[:, None] / max(1.0, abs(sy) * h), 0, 1)
            m = np.maximum(m, cs * cast_k * fade)
        self.pad = pad
        self.sprite = Sprite(np.zeros((Hc, Wc, 3), np.float32), np.clip(m, 0, 1))

    def draw(self, out, M):
        T = np.array([[1, 0, -self.pad], [0, 1, -self.pad]], np.float64)
        self.sprite.draw(out, _compose(M, T), mode="multiply", color=self.color)


class PlateLayer:
    """A full real frame (background, or a foreground element with a matte) covering the output at depth z."""

    def __init__(self, spec, scene, is_bg=False):
        self.spec = spec
        self.z = float(spec.get("z", 8.0 if is_bg else 3.0))
        W, H = scene.W, scene.H
        rgb = load_rgb(spec.get("path") or spec["asset"]).astype(np.float32) / 255.0
        h0, w0 = rgb.shape[:2]
        crop = spec.get("crop") or [0, 0, 1, 1]
        X0, Y0, X1, Y1 = _box_px(crop, w0, h0)
        rgb = rgb[Y0:Y1, X0:X1]
        a = None
        if spec.get("matte"):
            a = get_matte(spec.get("path") or spec["asset"], spec["matte"])[Y0:Y1, X0:X1]
        if spec.get("flip"):
            rgb = rgb[:, ::-1]
            a = a[:, ::-1] if a is not None else None
        h, w = rgb.shape[:2]
        # cover the output (with headroom for parallax travel), centred on "focus" inside the crop
        margin = 1.0 + 2.0 * scene.camera.max_shift() / max(self.z, 0.05) / W + 0.01
        cover = max(W / w, H / h) * margin * float(spec.get("zoom", 1.0))
        need = cover * scene.zoom_need(self.z)
        sp = min(1.0, need)
        rgb = np.ascontiguousarray(cv2.resize(rgb, (max(2, int(w * sp)), max(2, int(h * sp))),
                                              interpolation=cv2.INTER_AREA if sp < 1 else cv2.INTER_CUBIC))
        if a is not None:
            a = np.clip(cv2.resize(a, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_AREA if sp < 1 else cv2.INTER_CUBIC), 0, 1)
        if spec.get("fade"):                                       # soft top edge [y0, y1] (fractions of the plate height)
            y = (np.arange(rgb.shape[0], dtype=np.float32) / rgb.shape[0])[:, None]
            f = smooth(float(spec["fade"][0]), float(spec["fade"][1]), y) * np.ones((1, rgb.shape[1]), np.float32)
            a = f if a is None else a * f
        if spec.get("blur"):
            rgb = cv2.GaussianBlur(rgb, (0, 0), float(spec["blur"]) * sp / cover * H / 1080.0)
        rgb = grade_ops(rgb, spec.get("grade"))
        if not is_bg:
            rgb = scene.fog_mix(rgb, self.z)
        k = cover / sp
        if spec.get("top") is not None:                            # a ground plate: full width, its top edge at `top` (output fraction)
            k = W * margin / rgb.shape[1]
            self.M0 = np.array([[k, 0, W / 2 - rgb.shape[1] * k / 2], [0, k, float(spec["top"]) * H]], np.float64)
            self.rgb, self.a = rgb, a
            self.sprite = Sprite(rgb, a if a is not None else np.ones(rgb.shape[:2], np.float32))
            return
        fx, fy = spec.get("focus", [0.5, 0.5])
        cx, cy = fx * rgb.shape[1] * k, fy * rgb.shape[0] * k
        cx = min(max(cx, W / 2), rgb.shape[1] * k - W / 2)
        cy = min(max(cy, H / 2), rgb.shape[0] * k - H / 2)
        off = spec.get("offset", [0, 0])
        self.M0 = np.array([[k, 0, W / 2 - cx + off[0] * W], [0, k, H / 2 - cy + off[1] * H]], np.float64)
        self.rgb, self.a = rgb, a
        self.sprite = Sprite(rgb, a if a is not None else np.ones(rgb.shape[:2], np.float32))

    def draw(self, out, cam, scene, t):
        self.sprite.draw(out, _compose(scene.camera.matrix(cam, self.z), self.M0))


# ============================================================================================================ crowd
OCCLUSION_MIN = 40               # crowds with at least this many drawn members use the batched draw (bit-identical)


class CrowdLayer:
    """Many cut-outs on a ground plane: scale by distance, varied flips / tints, atmospheric perspective, per-sprite parallax.

    keys: sources [{asset, matte, h_rel (relative height, 1), flip_ok}], count, horizon (y of the vanishing line, output
    fraction), near_y (feet of the nearest row), near_h (height of a near figure, frame fraction), depth [d0, d1] (1 = near,
    d1 = farthest multiple), x_range [x0, x1] (at the near row; spreads with distance), region (polygon in output fractions:
    feet must fall inside), slope (feet y offset per x: a hill), tint_var .08, flip .5, fog (extra haze toward the horizon),
    z_near (layer depth of the nearest row, 1.0), carpet (draw figures smaller than N px as a pre-rendered band), seed."""

    def __init__(self, spec, scene):
        self.spec = spec
        W, H = scene.W, scene.H
        self.scene = scene
        rng = np.random.default_rng(int(spec.get("seed", 7)))
        self.z = float(spec.get("z_near", 1.0))
        srcs = []
        for s in spec["sources"]:
            cut = Cutout(s.get("path") or s["asset"], s.get("matte"))
            srcs.append((cut, float(s.get("h_rel", 1.0)), bool(s.get("flip_ok", True)), s.get("grade")))
        hy = float(spec.get("horizon", 0.45)) * H
        ny = float(spec.get("near_y", 0.98)) * H
        nh = float(spec.get("near_h", 0.30)) * H
        d0, d1 = spec.get("depth", [1.0, 40.0])
        n = int(spec.get("count", 600))
        xr = spec.get("x_range", [-0.1, 1.1])
        region = spec.get("region")
        reg_mask = poly_mask((H // 4, W // 4), [region] if region and not isinstance(region[0][0], list) else region) if region else None
        slope = spec.get("slope")                                  # [[x, dy], ..] piecewise-linear ground lift (output fractions)
        # sample depth so that the ground is filled evenly (more figures far away): pdf ~ 1/d^... use u -> d
        items = []
        tries = 0
        while len(items) < n and tries < n * 30:
            tries += 1
            u = rng.random()
            d = 1.0 / (1.0 / d0 + u * (1.0 / d1 - 1.0 / d0)) if spec.get("even", True) else d0 + u * (d1 - d0)
            yf = hy + (ny - hy) / d
            spread = (xr[1] - xr[0]) * W * d ** 0.0
            xc = W / 2 + (rng.random() - 0.5) * spread * max(1.0, d ** 0.35)
            if slope:
                xs = [p[0] for p in slope]
                ys = [p[1] for p in slope]
                yf += float(np.interp(xc / W, xs, ys)) * H * min(1.0, (d - d0) / max(d1 - d0, 1e-3) * 4)
            if reg_mask is not None:
                ix, iy = int(xc / 4), int(yf / 4)
                if not (0 <= ix < reg_mask.shape[1] and 0 <= iy < reg_mask.shape[0]) or reg_mask[iy, ix] < 0.5:
                    continue
            if not (-0.1 * W < xc < 1.1 * W):
                continue
            k = int(rng.integers(len(srcs)))
            cut, hrel, flip_ok, g = srcs[k]
            hpx = nh / d * hrel * (1.0 + rng.normal(0, 0.05))
            items.append(dict(d=d, x=xc, y=yf, h=hpx, k=k, flip=bool(flip_ok and rng.random() < float(spec.get("flip", 0.5))),
                              tint=rng.normal(0, float(spec.get("tint_var", 0.06)), 1), exp=rng.normal(0, 0.06)))
        hero = spec.get("hero")                                    # one chosen member at a fixed place (the fractal zoom starts on it)
        if hero:
            hy = float(hero["y"]) * H
            dh = float(hero.get("d", 1.0))
            items.append(dict(d=dh, x=float(hero["x"]) * W, y=hy, h=float(hero["h"]) * H, k=int(hero.get("src", 0)),
                              flip=bool(hero.get("flip", False)), tint=np.zeros(1), exp=0.0, hero=True))
        items.sort(key=lambda it: -it["d"])                         # far first
        self.items = items
        # sprite cache per (source, flip, tint bucket); figures are drawn from mip levels
        fog = scene.fog or {}
        fogc = np.array(fog.get("color", [0.75, 0.80, 0.88]), np.float32)
        if fogc.max() > 1.5:
            fogc = fogc / 255.0
        haze = float(spec.get("fog", 0.6))
        self.sprites = {}
        carpet_px = float(spec.get("carpet", 0))
        self.carpet = None
        need = scene.zoom_need(self.z)
        carpet_items = []
        for it in items:
            cut, hrel, flip_ok, g = srcs[it["k"]]
            tb = tuple(np.round(it["tint"] / 0.03).astype(int).tolist())
            fb = int(min(9, (math.log(it["d"]) / math.log(max(d1, 1.0001))) * 9.999))   # fog bucket by depth
            key = (it["k"], it["flip"], tb, fb)
            if key not in self.sprites:
                rgb, a = cut.rgb, cut.a
                if it["flip"]:
                    rgb, a = rgb[:, ::-1].copy(), a[:, ::-1].copy()
                # pre-shrink to the largest size this key is drawn at
                hmax = max(x["h"] for x in items if (x["k"], x["flip"]) == (it["k"], it["flip"])) * need
                sp = min(1.0, hmax / a.shape[0] * 1.05)
                if sp < 1:
                    if sp < 0.5:
                        rgb = thicken_lines(rgb, a, min(2.5, 0.45 * (1 / sp - 1)))
                    rgb = cv2.resize(rgb, (max(2, int(rgb.shape[1] * sp)), max(2, int(rgb.shape[0] * sp))), interpolation=cv2.INTER_AREA)
                    a = cv2.resize(a, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_AREA)
                rgb = grade_ops(rgb, g)
                rgb = np.clip(rgb * (1 + float(tb[0]) * 0.03), 0, 1)            # brightness only: hue shifts look wrong on a cast
                fk = haze * (fb / 9.0) ** 1.3
                rgb = rgb * (1 - fk) + fogc * fk
                if scene.light and spec.get("rim", True):
                    rgb = rim_light(rgb, a, scene.light["dir"], scene.light.get("color", [1, .95, .85]),
                                    float(scene.light.get("k", 0.5)) * 0.7, 1.6 * rgb.shape[0] / max(cut.a.shape[0], 1) * 3)
                fx, fy = cut.feet
                if it["flip"]:
                    fx = cut.a.shape[1] - fx
                self.sprites[key] = (Sprite(rgb, np.clip(a, 0, 1)), fx * rgb.shape[1] / cut.a.shape[1], fy * rgb.shape[0] / cut.a.shape[0],
                                     rgb.shape[0] / cut.a.shape[0], cut.a.shape[0])
            it["key"] = key
            if carpet_px and it["h"] < carpet_px:
                carpet_items.append(it)
        if carpet_items:
            # far figures: pre-rendered once into a band at their median depth (a few px tall: per-figure parallax is invisible)
            ids = {id(x) for x in carpet_items}
            self.items = [x for x in items if id(x) not in ids]
            self.carpet_z = float(np.median([x["d"] for x in carpet_items])) * self.z
            self.carpet = self._bake(carpet_items, W, H, need)
        self.subjects = spec.get("subjects") or []
        self._bt = None

    def _item_M(self, it):
        spr, fx, fy, pre, h0 = self.sprites[it["key"]]
        k = it["h"] / (spr.h)
        return np.array([[k, 0, it["x"] - fx * k], [0, k, it["y"] - fy * k]], np.float64)

    def _draw_item(self, out, it, C):
        spr = self.sprites[it["key"]][0]
        spr.draw(out, _compose(C, self._item_M(it)))

    def _bake(self, items, W, H, need):
        f = min(max(1.0, need), 2.0)                               # far figures: 2x is plenty even under a fractal zoom
        Wb, Hb = int(W * f), int(H * f)
        S = np.array([[f, 0, 0], [0, f, 0]], np.float64)
        rgb = np.zeros((Hb, Wb, 3), np.float32)                  # premultiplied colour over black
        al = np.zeros((Hb, Wb, 3), np.float32)                   # coverage (white sprite over black)
        for it in items:
            spr = self.sprites[it["key"]][0]
            M = _compose(S, self._item_M(it))
            spr.draw(rgb, M)
            _white_sprite(spr).draw(al, M)
        a = al[..., 0]
        col = rgb / np.maximum(a, 1e-4)[..., None]
        return Sprite(np.clip(col, 0, 1), np.clip(a, 0, 1)), 1.0 / f

    def _batch(self):
        """Per-member constants of the draw loop: sprite, placement matrix (3 x 3), depth, the sizes of its mip levels."""
        if self._bt is None:
            items = self.items
            N = len(items)
            sprs = [self.sprites[it["key"]][0] for it in items]
            M3 = np.zeros((N, 3, 3), np.float64)
            for j, it in enumerate(items):
                M3[j] = np.vstack([self._item_M(it), [0, 0, 1]])
            nl = np.array([len(sp.levels) for sp in sprs], np.int64)
            lw, lh = np.zeros((N, int(nl.max())), np.float64), np.zeros((N, int(nl.max())), np.float64)
            for j, sp in enumerate(sprs):
                for k, lev in enumerate(sp.levels):
                    lh[j, k], lw[j, k] = lev.shape[:2]
            zs = np.array([it["d"] * self.z for it in items], np.float64)
            self._bt = (sprs, M3, nl, lw, lh, zs)
        return self._bt

    def draw(self, out, cam, scene, t):
        if self.carpet is not None:
            spr, inv = self.carpet
            M = _compose(scene.camera.matrix(cam, self.carpet_z), np.array([[inv, 0, 0], [0, inv, 0]], np.float64))
            spr.draw(out, M)
        if (len(self.items) < OCCLUSION_MIN or _reference_draw() or out.dtype != np.float32 or out.ndim != 3
                or out.shape[2] != 3 or out.strides[1:] != (12, 4)):
            for it in self.items:
                C = scene.camera.matrix(cam, it["d"] * self.z)
                self._draw_item(out, it, C)
            return
        # The member-by-member loop above (far -> near, Sprite.draw "over", alpha 1), bit for bit, with the Python work done
        # once for the whole crowd: every matrix product of Sprite.draw / _compose / Camera.matrix is the same numpy routine
        # applied to a stack of matrices, and the blend is _over_patch.  (An earlier version culled occluded members first;
        # with the cheap blend that test costs more than it saves, and it held every warped patch in memory at once.)
        sprs, M3, nl, lw, lh, zs = self._batch()
        N = len(sprs)
        H, W = out.shape[:2]
        C3 = np.zeros((N, 3, 3), np.float64)
        C3[:, :2] = scene.camera.matrices(cam, zs)
        C3[:, 2, 2] = 1.0
        M = (C3 @ M3)[:, :2]                                       # _compose(camera matrix, member matrix)
        sc = np.sqrt(np.abs(M[:, 0, 0] * M[:, 1, 1] - M[:, 0, 1] * M[:, 1, 0]))
        lv = np.zeros(N, np.int64)                                 # mip level: the last k with sc * 2 ** k <= 1
        for k in range(1, lw.shape[1]):
            lv += (k < nl) & (sc * (2 ** k) <= 1.0)
        idx = np.arange(N)
        Ml = M.copy()
        Ml[:, :, :2] = M[:, :, :2] * (2.0 ** lv)[:, None, None]
        corners = np.zeros((N, 4, 3), np.float64)
        corners[:, :, 2] = 1.0
        corners[:, 1, 0] = corners[:, 3, 0] = lw[idx, lv]
        corners[:, 2, 1] = corners[:, 3, 1] = lh[idx, lv]
        pts = corners @ Ml.transpose(0, 2, 1)
        x0 = np.maximum(0, np.floor(pts[:, :, 0].min(axis=1)) - 1)
        y0 = np.maximum(0, np.floor(pts[:, :, 1].min(axis=1)) - 1)
        x1 = np.minimum(W, np.ceil(pts[:, :, 0].max(axis=1)) + 2)
        y1 = np.minimum(H, np.ceil(pts[:, :, 1].max(axis=1)) + 2)
        ok = (x1 > x0) & (y1 > y0)
        Mr = Ml.copy()
        Mr[:, 0, 2] -= x0
        Mr[:, 1, 2] -= y0
        Mc = Mr.copy()                                             # pixel-centre convention, as in Sprite.draw
        Mc[:, :, 2] += Mr[:, :, :2] @ np.array([0.5, 0.5]) - 0.5
        lvl, xa, ya = lv.tolist(), x0.astype(np.int64).tolist(), y0.astype(np.int64).tolist()
        xb, yb = x1.astype(np.int64).tolist(), y1.astype(np.int64).tolist()
        for j in np.flatnonzero(ok).tolist():
            w = cv2.warpAffine(sprs[j].levels[lvl[j]], Mc[j], (xb[j] - xa[j], yb[j] - ya[j]), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            _over_patch(out, w, xa[j], ya[j])


def _white_sprite(spr):
    """The sprite's silhouette in white, made once and kept ON the sprite (it used to sit in a dict keyed by id(spr), which
    outlives the sprite: the next sprite allocated at that address would have been given this one's silhouette)."""
    w = getattr(spr, "_white", None)
    if w is None:
        a = spr.levels[0][..., 3]
        w = spr._white = Sprite(np.ones(a.shape + (3,), np.float32), a)
    return w


# ============================================================================================================ atmosphere
def _noise(shape, seed, octaves=5, base=4):
    rng = np.random.default_rng(seed)
    h, w = shape
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = base * 2 ** o
        g = rng.random((max(2, int(n * h / w) + 2), n + 2)).astype(np.float32)
        acc += cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) * amp
        tot += amp
        amp *= 0.55
    acc /= tot
    return (acc - acc.min()) / max(acc.max() - acc.min(), 1e-6)


class RainLayer:
    """Diagonal rain streaks in depth slices (far: short / thin / dim, near: long / soft / bright), scrolling every frame;
    optional ground splashes below ``ground`` (output y fraction).  keys: z, density (1), angle (deg from vertical, 12),
    speed (frame heights per second, 2.6), length (px at 1080p, 46), k (opacity .5), color, splash (0..1), ground, seed."""

    def __init__(self, spec, scene):
        self.spec = spec
        self.z = float(spec.get("z", 0.6))
        W, H = scene.W, scene.H
        self.W, self.H = W, H
        r = H / 1080.0
        seed = int(spec.get("seed", 11))
        self.ang = math.radians(float(spec.get("angle", 12.0)))
        self.speed = float(spec.get("speed", 2.6)) * H
        self.k = float(spec.get("k", 0.5))
        col = np.array(spec.get("color", [0.86, 0.90, 0.96]), np.float32)
        self.col = col / 255.0 if col.max() > 1.5 else col
        dens = float(spec.get("density", 1.0))
        L = float(spec.get("length", 46.0)) * r
        self.tiles = []
        # three slices: (count, length mult, width, blur, opacity, speed mult)
        for j, (cnt, lm, wd, bl, op, sm) in enumerate([(900, 0.45, 1.0, 0.0, 0.45, 0.6), (420, 0.8, 1.3, 0.6, 0.7, 0.85),
                                                       (110, 1.5, 2.2, 1.6, 0.9, 1.15)]):
            rng = np.random.default_rng(seed * 31 + j)
            th = H
            tile = np.zeros((th, W), np.float32)
            n = int(cnt * dens * W / 1920)
            for _ in range(n):
                x, y = rng.random() * W, rng.random() * th
                ln = L * lm * (0.6 + 0.8 * rng.random())
                dx, dy = math.sin(self.ang) * ln, math.cos(self.ang) * ln
                v = op * (0.5 + 0.5 * rng.random())
                for ox in (0, -W, W):                            # wrap horizontally
                    for oy in (0, -th, th):
                        x0, y0 = x + ox, y + oy
                        if -ln < x0 < W + ln and -ln < y0 < th + ln:
                            cv2.line(tile, (int(x0 * 4), int(y0 * 4)), (int((x0 + dx) * 4), int((y0 + dy) * 4)), v,
                                     max(1, int(round(wd * r))), cv2.LINE_AA, shift=2)
            if bl:
                tile = cv2.GaussianBlur(tile, (0, 0), bl * r)
            self.tiles.append((tile, sm))
        self.splash = float(spec.get("splash", 0.0))
        self.ground = float(spec.get("ground", 0.8)) * H
        self.seed = seed

    def draw(self, out, cam, scene, t):
        W, H = self.W, self.H
        acc = np.zeros((H, W), np.float32)
        for j, (tile, sm) in enumerate(self.tiles):
            d = (self.speed * sm * t) % H
            sx = int(round((math.tan(self.ang) * self.speed * sm * t + j * 97) % W))
            sy = int(round(d))
            acc += np.roll(np.roll(tile, sy, axis=0), sx, axis=1)
        if self.splash > 0:
            rng = np.random.default_rng(self.seed + int(t * 30) * 101)
            r = H / 1080.0
            for _ in range(int(60 * self.splash * W / 1920)):
                x = rng.random() * W
                y = self.ground + rng.random() ** 0.7 * (H - self.ground)
                s = (0.5 + (y - self.ground) / max(H - self.ground, 1)) * 5 * r
                cv2.ellipse(acc, (int(x), int(y)), (max(1, int(s * 1.6)), max(1, int(s * 0.5))), 0, 180, 360, 0.55, 1, cv2.LINE_AA)
        a = np.clip(acc * self.k, 0, 1)[..., None]
        out *= (1 - a * 0.35)                                       # rain also dulls what it crosses
        out += a * self.col


class MistLayer:
    """Drifting fog sheet: fractal noise, strongest in a horizontal band.  keys: z, k (.35), color, y0 / y1 (band, output
    fractions), drift (frame widths per second, .012), scale (4), seed."""

    def __init__(self, spec, scene):
        self.spec = spec
        self.z = float(spec.get("z", 2.5))
        W, H = scene.W, scene.H
        self.W, self.H = W, H
        q = 4
        n = _noise((H // q, (W * 2) // q), int(spec.get("seed", 5)), base=int(spec.get("scale", 3)))
        y = (np.arange(H // q, dtype=np.float32) / (H // q))[:, None]
        y0, y1 = float(spec.get("y0", 0.45)), float(spec.get("y1", 1.0))
        band = smooth(y0 - 0.15, y0 + 0.1, y) * (1 - smooth(y1, y1 + 0.2, y))
        m = smooth(0.3, 0.85, n) * band
        self.tex = cv2.resize(m.astype(np.float32), (W * 2, H), interpolation=cv2.INTER_CUBIC)
        self.k = float(spec.get("k", 0.35))
        col = np.array(spec.get("color", [0.80, 0.84, 0.90]), np.float32)
        self.col = col / 255.0 if col.max() > 1.5 else col
        self.drift = float(spec.get("drift", 0.012)) * W

    def draw(self, out, cam, scene, t):
        W = self.W
        off = int(self.drift * t + W * 0.25) % W
        M = scene.camera.matrix(cam, self.z)
        a = np.ascontiguousarray(self.tex[:, off:off + W])
        a = cv2.warpAffine(a, M.astype(np.float32), (W, self.H), borderMode=cv2.BORDER_REFLECT)
        a = np.clip(a * self.k, 0, 1)[..., None]
        out *= (1 - a)
        out += a * self.col


class RaysLayer:
    """Light rays from a point (god rays / dusk shafts), slowly sweeping.  keys: z, at [x, y] (output fractions), color,
    k (.35), count (14), width (deg, 3), reach (frame diagonal fraction, .9), sweep (deg/s, 1.5), spread [a0, a1] deg (all)."""

    def __init__(self, spec, scene):
        self.spec = spec
        self.z = float(spec.get("z", 4.0))
        W, H = scene.W, scene.H
        self.W, self.H = W, H
        rng = np.random.default_rng(int(spec.get("seed", 3)))
        n = int(spec.get("count", 14))
        sp = spec.get("spread", [0, 360])
        self.angs = rng.uniform(sp[0], sp[1], n)
        self.wid = rng.uniform(0.5, 1.5, n) * float(spec.get("width", 3.0))
        self.amp = rng.uniform(0.4, 1.0, n)
        self.ph = rng.uniform(0, 6.28, n)
        self.at = spec.get("at", [0.5, 0.1])
        col = np.array(spec.get("color", [1.0, 0.92, 0.75]), np.float32)
        self.col = col / 255.0 if col.max() > 1.5 else col
        self.k = float(spec.get("k", 0.35))
        self.reach = float(spec.get("reach", 0.9)) * math.hypot(W, H)
        self.sweep = float(spec.get("sweep", 1.5))
        q = 4
        yy, xx = np.mgrid[0:H // q, 0:W // q].astype(np.float32)
        self.q = q
        self.xx, self.yy = xx * q, yy * q

    def field(self, t, cx, cy):
        dx, dy = self.xx - cx, self.yy - cy
        ang = np.degrees(np.arctan2(dy, dx))
        r = np.sqrt(dx * dx + dy * dy)
        f = np.zeros_like(r)
        for a0, w, am, ph in zip(self.angs, self.wid, self.amp, self.ph):
            a = a0 + self.sweep * t
            d = (ang - a + 180) % 360 - 180
            f += am * (0.8 + 0.2 * math.sin(t * 1.3 + ph)) * np.exp(-(d / w) ** 2)
        f *= np.exp(-r / self.reach * 2.2) * smooth(0, 60, r)
        return np.clip(f, 0, 1.5)

    def draw(self, out, cam, scene, t):
        M = scene.camera.matrix(cam, self.z)
        cx = M[0, 0] * self.at[0] * self.W + M[0, 2]
        cy = M[1, 1] * self.at[1] * self.H + M[1, 2]
        f = self.field(t, cx, cy)
        f = cv2.resize(np.clip(f * self.k, 0, 1).astype(np.float32), (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        g = cv2.merge([f * float(c) for c in self.col])
        tmp = 1.0 - out                                            # screen: out + g * (1 - out), in place
        tmp *= g
        out += tmp


class InsetLayer:
    """A real frame placed over a small rectangle of the scene (scene coordinates) that is only visible while the camera is
    zoomed in on it: the first beat of a fractal zoom-out (one real face -> the crowd).  keys: asset, crop, rect [cx, cy, w, h]
    (output fractions at zoom 1), fade [z_lo, z_hi] (invisible below z_lo, fully visible above z_hi), feather (.12), z."""

    def __init__(self, spec, scene):
        self.spec = spec
        self.z = float(spec.get("z", 0.5))
        W, H = scene.W, scene.H
        rgb = load_rgb(spec.get("path") or spec["asset"]).astype(np.float32) / 255.0
        h0, w0 = rgb.shape[:2]
        X0, Y0, X1, Y1 = _box_px(spec.get("crop") or [0, 0, 1, 1], w0, h0)
        rgb = np.ascontiguousarray(rgb[Y0:Y1, X0:X1])
        h, w = rgb.shape[:2]
        rgb = grade_ops(rgb, spec.get("grade"))
        fe = float(spec.get("feather", 0.12))
        yy = (np.arange(h, dtype=np.float32) / h)[:, None]
        xx = (np.arange(w, dtype=np.float32) / w)[None, :]
        a = smooth(0, fe, xx) * smooth(0, fe, 1 - xx) * smooth(0, fe, yy) * smooth(0, fe, 1 - yy)
        self.sprite = Sprite(rgb, a.astype(np.float32))
        cx, cy, rw, rh = spec["rect"]
        k = rw * W / w
        self.M0 = np.array([[k, 0, cx * W - w * k / 2], [0, k, cy * H - h * k / 2]], np.float64)
        self.fade = spec.get("fade", [3.0, 5.0])

    def draw(self, out, cam, scene, t):
        z = cam["Z"]
        al = float(smooth(self.fade[0], self.fade[1], z))
        if al <= 0.002:
            return
        self.sprite.draw(out, _compose(scene.camera.matrix(cam, self.z), self.M0), alpha=al)


LAYER_TYPES = {"cutout": CutoutLayer, "plate": PlateLayer, "crowd": CrowdLayer, "rain": RainLayer, "mist": MistLayer, "rays": RaysLayer,
               "inset": InsetLayer}


# ============================================================================================================ scene
class Scene:
    """A built scene: background plate + layers, ready to render frame p of a move (0..1)."""

    def __init__(self, spec, W=W0, H=H0, fps=30, camera=None):
        self.spec = spec
        self.W, self.H, self.fps = W, H, fps
        self.light = spec.get("light")
        self.fog = spec.get("fog")
        self.camera = Camera(camera or spec.get("camera"), W, H, fps, seed=_seed(spec.get("id", "scene"), "cam"))
        self.bg = PlateLayer(spec["bg"], self, is_bg=True)
        self._bg_cache = None
        self._acc = self._ybuf = self._dither = None               # work buffers of render_u8 (released with the scene)
        self.layers = [self.bg]
        atm = spec.get("atmosphere") or {}
        for L in spec.get("layers") or []:
            typ = L.get("type", "cutout")
            if typ not in LAYER_TYPES:
                raise ValueError(f"scene {spec.get('id')}: layer type {typ!r}")
            self.layers.append(LAYER_TYPES[typ](L, self))
        for typ in ("rain", "mist", "rays"):
            if atm.get(typ):
                for s in (atm[typ] if isinstance(atm[typ], list) else [atm[typ]]):
                    self.layers.append(LAYER_TYPES[typ](s, self))
        self.layers.sort(key=lambda L: -L.z)                     # far first (stable: spec order within one depth)
        self.bloom = float(atm.get("bloom", 0.0))
        self.top = []
        if atm.get("embers") or atm.get("dust"):
            from .vfx import Dust, Embers
            r = H / 1080.0
            if atm.get("embers"):
                e = atm["embers"] if isinstance(atm["embers"], dict) else {}
                self.top.append(Embers(_seed(spec.get("id"), "emb"), W, H, r, count=e.get("count"), speed=e.get("speed", 1.0), haze=e.get("haze", False)))
            if atm.get("dust"):
                d = atm["dust"] if isinstance(atm["dust"], dict) else {}
                self.top.append(Dust(_seed(spec.get("id"), "dust"), W, H, r, count=int(d.get("count", 46))))

    # helpers for layer preparation -------------------------------------------------------------------
    def zoom_need(self, z):
        """Max magnification a layer at depth z sees during the move (for pre-scaling without losing detail)."""
        if self.camera.move == "fractal":
            return self.camera.z0
        mx = 1.0
        for p in np.linspace(0, 1, 9):
            c = self.camera.at(p)
            mx = max(mx, 1.0 + (c["Z"] - 1.0) * min(1.0 / max(z, 0.05), 2.5))
        return mx * 1.02

    def bg_frame(self):
        if self._bg_cache is None:
            out = np.zeros((self.H, self.W, 3), np.float32)
            self.bg.sprite.draw(out, self.bg.M0)
            self._bg_cache = out
        return self._bg_cache

    def bg_under(self, M0, tw, th):
        """The background as it sits under a sprite placed by M0, in sprite pixels."""
        inv = cv2.invertAffineTransform(M0.astype(np.float32))
        return cv2.warpAffine(self.bg_frame(), inv, (tw, th), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def bg_region(self, M0, tw, th, a):
        """Background pixels around the sprite's footprint (for colour matching)."""
        pts = np.array([[0, 0, 1], [tw, 0, 1], [0, th, 1], [tw, th, 1]], np.float64) @ M0.T
        x0, x1 = int(max(0, pts[:, 0].min() - 0.3 * tw * M0[0, 0])), int(min(self.W, pts[:, 0].max() + 0.3 * tw * M0[0, 0]))
        y0, y1 = int(max(0, pts[:, 1].min())), int(min(self.H, pts[:, 1].max()))
        if x1 - x0 < 8 or y1 - y0 < 8:
            return None
        return self.bg_frame()[y0:y1, x0:x1]

    def fog_mix(self, rgb, z):
        f = self.fog
        if not f:
            return rgb
        col = np.array(f.get("color", [0.75, 0.80, 0.88]), np.float32)
        col = col / 255.0 if col.max() > 1.5 else col
        k = 1 - math.exp(-float(f.get("density", 0.1)) * max(0.0, z - float(f.get("z0", 1.0))))
        return rgb * (1 - k) + col * k

    # render -----------------------------------------------------------------------------------------
    def render(self, p, t=None, i=None):
        """Float32 frame (0..1) at move position p."""
        t = p * 5.0 if t is None else t
        cam = self.camera.at(p, t)
        out = np.zeros((self.H, self.W, 3), np.float32)
        for L in self.layers:
            L.draw(out, cam, self, t)
        out = self._grade(np.clip(out, 0, 1))
        if self.bloom > 0:
            hi = np.clip(lum(out) - 0.6, 0, 1)
            sig = self.W * 0.015
            g = cv2.GaussianBlur(hi, (0, 0), sig)[..., None]
            out = 1 - (1 - out) * (1 - g * self.bloom)
        return np.clip(out, 0, 1)

    def _grade_lut(self):
        """(64^3 LUT, preset, k) of the scene grade, or None when the scene has no grade."""
        g = self.spec.get("grade")
        if not g or g == "none" or (isinstance(g, dict) and g.get("preset", "none") == "none" and len(g) <= 1):
            return None
        preset = g if isinstance(g, str) else g.get("preset", "none")
        if getattr(self, "_lut", None) is None:
            n = 64
            v = (np.arange(n, dtype=np.float32) + 0.5) / n
            r, gg, b = np.meshgrid(v, v, v, indexing="ij")
            cube = np.stack([r, gg, b], -1).reshape(-1, 1, 3)
            self._lut = np.clip(scene_grade(cube, g), 0, 1).reshape(-1, 3).astype(np.float32)
        return self._lut, preset, (1.0 if isinstance(g, str) else float(g.get("k", 1.0)))

    def _grade(self, out):
        """The scene grade.  Pixel-wise presets run through a 64^3 LUT (ordered dither, ~10x faster than the float maths);
        ``night`` has a spatial glow and runs in full."""
        gl = self._grade_lut()
        if gl is None:
            return out
        lut, preset, k = gl
        n = 64
        H, W = out.shape[:2]
        d = np.tile(_BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W, None]
        q = np.clip((out * n + d).astype(np.int32), 0, n - 1)
        idx = (q[..., 0] << 12) | (q[..., 1] << 6) | q[..., 2]
        y = lut[idx]
        if preset == "night":                                      # the moonlight rim is spatial: added after the LUT
            y += night_rim(y) * k
        return y

    def render_u8(self, p, t=None, i=None):
        if self.bloom > 0 or _reference_draw():
            fr = np.ascontiguousarray(np.clip(self.render(p, t, i) * 255 + 0.5, 0, 255).astype(np.uint8))
        else:
            fr = self._render_u8_strips(p, t)
        tt = p * 5.0 if t is None else t
        for fx in self.top:
            fx.draw(fr, tt)
        return fr

    def _render_u8_strips(self, p, t=None):
        """``clip(render(p, t) * 255 + 0.5, 0, 255).astype(uint8)`` for a scene without bloom, bit for bit: the layers are drawn
        as in ``render``; clip -> grade LUT (-> night rim) -> clip -> 8 bit are the same float32 / int32 operations, a strip of
        rows at a time in cache-sized buffers (the whole-frame expressions allocate ~12 temporaries of 25 MB a frame)."""
        from .vfx import _rgb3, _scratch, _strip_rows, _view
        t = p * 5.0 if t is None else t
        cam = self.camera.at(p, t)
        H, W = self.H, self.W
        if self._acc is None:
            self._acc = np.empty((H, W, 3), np.float32)            # the float frame the layers are drawn into (per scene)
        out = self._acc
        out.fill(0.0)
        for L in self.layers:
            L.draw(out, cam, self, t)
        gl = self._grade_lut()
        night = gl is not None and gl[1] == "night"
        S = _strip_rows(W)
        if gl is not None and (self._dither is None or self._dither.shape != (S, W * 3)):
            self._dither = np.repeat(np.tile(_BAYER, (S // 4, W // 4 + 1))[:, :W], 3, axis=1)     # the Bayer cell of each value
        fr = np.empty((H, W, 3), np.uint8)
        frv, ov = fr.reshape(H, W * 3), out.reshape(H, W * 3)
        Bf, Tf = _scratch(W, 0), _scratch(W, 1)
        Qf, If = _scratch(W, "i32", np.int32), _scratch(W, "idx", np.intp)
        Y = None
        if night:
            if self._ybuf is None:
                self._ybuf = np.empty((H, W, 3), np.float32)
            Y = self._ybuf

        def to_u8(y, y1, b):                                       # clip(x, 0, 1) * 255 + 0.5 -> clip(0, 255) -> uint8
            np.clip(b, 0, 1, out=b)
            np.multiply(b, 255, out=b)
            np.add(b, 0.5, out=b)
            np.clip(b, 0, 255, out=b)
            np.copyto(frv[y:y1], b, casting="unsafe")

        for y in range(0, H, S):
            y1 = min(H, y + S)
            m = y1 - y
            b = _view(Bf, m, W * 3)
            np.clip(ov[y:y1], 0, 1, out=b)
            if gl is None:
                to_u8(y, y1, b)
                continue
            np.multiply(b, 64, out=b)                               # q = clip(int32(x * 64 + dither), 0, 63)
            np.add(b, self._dither[:m], out=b)
            q = _view(Qf, m, W * 3)
            np.copyto(q, b, casting="unsafe")
            np.clip(q, 0, 63, out=q)
            q3 = q.reshape(m, W, 3)
            idx, tmp = _view(If, m, W), _view(If[S * W:], m, W)
            np.left_shift(q3[..., 0], 12, out=idx)
            np.left_shift(q3[..., 1], 6, out=tmp)
            np.bitwise_or(idx, tmp, out=idx)
            np.bitwise_or(idx, q3[..., 2], out=idx)
            if night:
                np.take(gl[0], idx, axis=0, out=Y[y:y1], mode="clip")
            else:
                np.take(gl[0], idx, axis=0, out=b.reshape(m, W, 3), mode="clip")
                to_u8(y, y1, b)
        if night:                                                  # y += rim * (0.10, 0.22, 0.40) * k, then to 8 bit
            rim = _night_rim1(Y)
            coef = np.tile(np.array(NIGHT_RIM_RGB, np.float32), W)
            yv = Y.reshape(H, W * 3)
            for y in range(0, H, S):
                y1 = min(H, y + S)
                m = y1 - y
                r3 = _rgb3(rim[y:y1], _view(Tf, m, W * 3))
                np.multiply(r3, coef, out=r3)
                np.multiply(r3, gl[2], out=r3)
                b = _view(Bf, m, W * 3)
                np.add(yv[y:y1], r3, out=b)
                to_u8(y, y1, b)
        return fr

    def src_map(self, p, t=None):
        """(sx, sy) fractions of the composed still -> output px under the camera (z = 1 plane)."""
        M = self.camera.matrix(self.camera.at(p, t), 1.0)
        return lambda sx, sy, M=M: (M[0, 0] * sx * self.W + M[0, 2], M[1, 1] * sy * self.H + M[1, 2])


_BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16.0 - 0.5


def add_grain(fr, seed, k=2.2):
    rng = np.random.default_rng(seed)
    g = cv2.GaussianBlur(rng.normal(0, 1, fr.shape[:2]).astype(np.float32), (0, 0), 0.8) * k
    return np.clip(fr.astype(np.float32) + g[..., None], 0, 255).astype(np.uint8)


# ============================================================================================================ spec I/O
def spec_path(film):
    return PROJECTS / film / "scenes.json"


def load_spec(film):
    p = spec_path(film)
    if not p.exists():
        return {"_note": f"{film}: scene-builder shots (copycat/scene.py). Every scene is an edit of real frames.", "scenes": []}
    return json.loads(p.read_text())


def save_spec(film, d):
    p = spec_path(film)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    tmp.replace(p)


def all_specs():
    """{scene id: (film, spec)} over every project's scenes.json."""
    out = {}
    for p in sorted(PROJECTS.glob("*/scenes.json")):
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        for s in d.get("scenes", []):
            out[s["id"]] = (p.parent.name, s)
    return out


def find_scene(sid):
    sp = all_specs().get(sid)
    if not sp:
        raise KeyError(f"scene {sid} not found in any copycat/projects/*/scenes.json")
    return sp[1]


def next_id():
    used = set(all_specs()) | {a for a in vault_index(refresh=True) if a.startswith(ID_PREFIX)}
    k = 1
    while f"{ID_PREFIX}{k:04d}" in used:
        k += 1
    return f"{ID_PREFIX}{k:04d}"


def sources_of(spec):
    out = []

    def add(r):
        if r and r not in out:
            out.append(r)
    add(spec["bg"].get("asset"))
    for L in spec.get("layers") or []:
        add(L.get("asset"))
        for s in L.get("sources") or []:
            add(s.get("asset"))
    return out


# ============================================================================================================ build / vault
def build_still(spec, W=W0, H=H0):
    sc = Scene(spec, W, H)
    p = float(spec.get("still_t", 0.5))
    fr = sc.render_u8(p, t=p * 5.0)
    return add_grain(fr, _seed(spec["id"], "grain"), 2.0), sc


def vault_entry(spec, img):
    vi = vault_index()
    srcs = sources_of(spec)
    first = vi.get(spec["bg"].get("asset"), {})
    subs = []
    for s in spec.get("subjects") or []:                           # who is IN the composite (sources carry other people too)
        if s not in subs:
            subs.append(s)
    from .visuals import imgutil
    pil = Image.fromarray(img)
    a = {
        "id": spec["id"], "path": f"assets/cache/naruto/images/{spec['id']}.jpg", "domain": first.get("domain", "anime_naruto"),
        "franchise": FRANCHISE, "kind": "anime_still", "source": "local", "source_url": "", "page": "",
        "file_title": f"scene:{spec['id']} {spec.get('name', '')}",
        "caption": (spec.get("caption") or spec.get("note") or spec.get("name", "")).rstrip()
                   + f" [edit: composite of real frames {', '.join(srcs)}; scene builder]",
        "width": img.shape[1], "height": img.shape[0], "dhash": imgutil.dhash(pil),
        "tags": {"subjects": subs, "location": spec.get("location"), "mood": spec.get("mood") or [],
                 "shotType": spec.get("shotType", "wide"), "aspectRatio": "16:9", "time": spec.get("time"),
                 "era": spec.get("era"), "text_free": True,
                 "dominantPalette": imgutil.palette(pil) if hasattr(imgutil, "palette") else []},
        "focus": spec.get("focus", [0.5, 0.45]), "quality": 0.8,
        "derived_from": srcs, "edit": EDIT_NAME, "edit_note": spec.get("note", ""),
        "scene": {"spec": f"copycat/projects/{spec.get('_film', '')}/scenes.json", "id": spec["id"]},
    }
    if spec.get("unusable"):
        a["unusable"] = spec["unusable"]
    return a


def write_vault(entries):
    """Additive merge by id: only ``sc_*`` scene entries are added / replaced; everything else is left as it is."""
    if not entries:
        return 0
    vault = json.loads(VAULT.read_text())               # re-read right before the write: other tools edit this file too
    have = {a["id"]: k for k, a in enumerate(vault["assets"])}
    n = 0
    for e in entries:
        if e["id"] in have:
            old = vault["assets"][have[e["id"]]]
            if old.get("edit") != EDIT_NAME:
                raise RuntimeError(f"vault id {e['id']} exists and is not a scene entry: refusing to touch it")
            vault["assets"][have[e["id"]]] = e
        else:
            vault["assets"].append(e)
        n += 1
    tmp = VAULT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(vault, indent=1))
    tmp.replace(VAULT)
    vault_index(refresh=True)
    return n


def render_clip(spec, out, seconds=5.0, fps=30, W=W0, H=H0, crf=20):
    import subprocess
    sc = Scene(spec, W, H, fps)
    n = int(round(seconds * fps))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        p = i / max(n - 1, 1)
        fr = sc.render_u8(p, t=i / fps)
        fr = add_grain(fr, _seed(spec["id"], i % 8), 2.0)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    return out


def build(targets=None, out_dir=None, clips=False, vault=True, seconds=5.0):
    specs = all_specs()
    todo = []
    for sid, (film, s) in sorted(specs.items()):
        if targets and sid not in targets and film not in targets:
            continue
        todo.append((film, dict(s, _film=film)))
    entries = []
    for film, s in todo:
        img, sc = build_still(s)
        if out_dir:
            od = Path(out_dir)
            od.mkdir(parents=True, exist_ok=True)
            Image.fromarray(img).save(od / f"{s['id']}_{s.get('name', '')}.jpg", quality=90)
        if s.get("unusable") and not out_dir:
            print(f"{s['id']} unusable: {s['unusable']}")
        if vault and not out_dir:
            p = IMG_DIR / f"{s['id']}.jpg"
            p.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(img).save(p, quality=QUALITY, subsampling=0)
            entries.append(vault_entry(s, img))
        if clips:
            od = Path(out_dir) if out_dir else REVIEW
            render_clip(s, od / f"{s['id']}_{s.get('name', '')}.mp4", seconds=seconds)
        print(f"{s['id']} {s.get('name', '')}: built ({len(s.get('layers') or [])} layers)")
    if entries:
        write_vault(entries)
        print(f"vault: {len(entries)} scene entries written")
    return len(todo)


def sheet(targets=None, out_dir=None):
    """Review sheet per scene: the still, plus a strip with the background and every cut-out over a checkerboard."""
    od = Path(out_dir or REVIEW)
    od.mkdir(parents=True, exist_ok=True)
    for sid, (film, s) in sorted(all_specs().items()):
        if targets and sid not in targets and film not in targets:
            continue
        img, sc = build_still(dict(s, _film=film))
        tiles = [Image.fromarray(np.asarray(Image.fromarray(img).resize((960, 540))))]
        strip = []
        for L in [s["bg"]] + [x for x in (s.get("layers") or []) if x.get("type", "cutout") == "cutout"]:
            ref = L.get("path") or L["asset"]
            rgb = load_rgb(ref)
            if L is s["bg"]:
                t = Image.fromarray(rgb)
            else:
                a = get_matte(ref, L.get("matte"))
                chk = ((np.indices(a.shape).sum(0) // 12) % 2).astype(np.float32)[..., None] * 60 + 140
                t = Image.fromarray(np.clip(rgb * a[..., None] + chk * (1 - a[..., None]), 0, 255).astype(np.uint8))
            t.thumbnail((320, 240))
            strip.append((t, str(ref)))
        S = Image.new("RGB", (960, 540 + 260), (24, 24, 24))
        S.paste(tiles[0], (0, 0))
        d = ImageDraw.Draw(S)
        x = 0
        for t, lab in strip[:3]:
            S.paste(t, (x, 548))
            d.text((x + 4, 548 + t.size[1] - 14), lab, fill=(255, 255, 0))
            x += 322
        p = od / f"{sid}_sheet.jpg"
        S.save(p, quality=86)
        print(p)


# ============================================================================================================ compositor hooks
class SceneShot:
    """compositor scene for a shot whose asset is an ``sc_`` scene: the layer stack rendered with parallax."""

    def __init__(self, shot, W, H, fps, vig, spec=None):
        from .vfx import Atmosphere, GRADES, Power, grade_vignette
        self.W, self.H, self.fps = W, H, fps
        self.shot = shot
        self.vig = vig
        spec = spec or find_scene(shot["asset_id"])
        cam = dict(spec.get("camera") or {})
        if shot.get("scene_camera"):
            cam.update(shot["scene_camera"])
        elif shot.get("camera") in SHOT_CAMERA and not spec.get("camera"):
            cam["move"] = SHOT_CAMERA[shot["camera"]]
        if shot.get("cam_amp"):
            cam["amp"] = float(cam.get("amp", 1.0)) * float(shot["cam_amp"])
        self.scene = Scene(spec, W, H, fps, camera=cam)
        self.grade = GRADES.get(shot.get("grade")) if shot.get("grade") in GRADES else None
        self.gvig = grade_vignette(W, H, shot["grade"]) if self.grade else None
        focus = tuple(shot.get("focus") or spec.get("focus") or (0.5, 0.45))
        self.atm = Atmosphere(shot["id"], [v for v in (shot.get("vfx") or []) if v != "impact_flash"], W, H, fps, focus)
        self.power = Power(shot.get("power"), shot["id"], W, H, fps, focus)
        self._map = None

    def frame(self, i, n):
        p = i / max(n - 1, 1)
        fr = self.scene.render_u8(p, t=i / self.fps)
        if self.shot.get("treatment", "anime") == "anime":             # the house grade every still gets (compositor.anime_grade)
            from .compositor import anime_grade
            fr = anime_grade(fr)
        if self.grade:
            fr = self.grade(fr)
        fr = np.ascontiguousarray(fr)
        cv2.multiply(fr, self.vig, dst=fr, scale=1 / 255.0)
        if self.gvig is not None:
            cv2.multiply(fr, self.gvig, dst=fr, scale=1 / 255.0)
        self.atm.apply(fr, i, n)
        if self.power:
            self._map = self.scene.src_map(p, i / self.fps)
            fr = self.power.apply(fr, i, n, self._map, lambda j: self.scene.src_map(j / max(n - 1, 1), j / self.fps))
        return fr


def inpaint_bg(rgb, a, q=4):
    """Background plate for an automatic parallax: the subject removed and its hole filled (only the edges ever show)."""
    h, w = rgb.shape[:2]
    m = cv2.dilate((a > 0.15).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    small = cv2.resize(rgb, (w // q, h // q), interpolation=cv2.INTER_AREA)
    ms = cv2.resize(m, (w // q, h // q), interpolation=cv2.INTER_NEAREST)
    fill = cv2.inpaint(small, ms, 5, cv2.INPAINT_TELEA)
    fill = cv2.resize(fill, (w, h), interpolation=cv2.INTER_CUBIC)
    mm = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3)[..., None]
    return (rgb * (1 - mm) + fill * mm).astype(np.uint8)


def parallax_spec(asset_id, path, shot):
    """Scene spec for ``camera: "parallax"`` on an ordinary still: auto matte -> subject layer (z 1) over the inpainted frame (z 4)."""
    a = get_matte(path, {"method": "isnet", "largest": True, "lo": 0.3, "hi": 0.75})
    rgb = load_rgb(path)
    key = matte_key(path, {"auto_bg": 1})
    bgp = MATTE_DIR / f"{key}_bg.jpg"
    if not bgp.exists():
        bgp.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(inpaint_bg(rgb, a)).save(bgp, quality=92)
    h, w = rgb.shape[:2]
    crop = shot.get("crop") or {}
    zoom = float(crop.get("zoom", 1.0))
    focus = shot.get("focus") or [0.5, 0.45]
    # the subject is placed exactly where it sits in the cover crop of the frame
    return {"id": f"px_{asset_id}", "bg": {"path": str(bgp), "z": 4.0, "focus": focus, "zoom": zoom},
            "layers": [{"type": "plate", "path": str(path), "matte": {"method": "isnet", "largest": True, "lo": 0.3, "hi": 0.75},
                        "z": 1.0, "focus": focus, "zoom": zoom}],
            "camera": {"move": SHOT_CAMERA.get(shot.get("parallax_move", "parallax"), "push_lr"), "amp": float(shot.get("cam_amp", 1.0))}}


def make_parallax_still(shot, W, H, fps, vig):
    spec = parallax_spec(shot.get("asset_id") or Path(shot["_abs_path"]).stem, shot["_abs_path"], shot)
    return SceneShot(dict(shot, camera=None), W, H, fps, vig, spec=spec)


def make_scene_shot(shot, W, H, fps, vig):
    """compositor hook: a SceneShot for an ``sc_`` asset or ``camera: "parallax"``; None = not ours."""
    aid = str(shot.get("asset_id") or "")
    if shot.get("type") in (None, "still") and aid.startswith(ID_PREFIX):
        return SceneShot(shot, W, H, fps, vig)
    if shot.get("type") in (None, "still") and shot.get("camera") == "parallax":
        return make_parallax_still(shot, W, H, fps, vig)
    return None


# ============================================================================================================ CLI
def cmd_add(a):
    d = load_spec(a.film)
    sid = next_id()
    s = {"id": sid, "name": a.name, "note": a.note or "", "subjects": [], "bg": {"asset": a.bg, "z": 8},
         "layers": [], "camera": {"move": "push_in"}, "grade": "none"}
    d["scenes"].append(s)
    save_spec(a.film, d)
    print(f"{sid} added to {spec_path(a.film)}")


def cmd_matte(a):
    spec = {"method": a.method}
    if a.box:
        spec["box"] = a.box
    m = get_matte(a.asset, spec)
    rgb = load_rgb(a.asset).astype(np.float32)
    chk = ((np.indices(m.shape).sum(0) // 16) % 2).astype(np.float32)[..., None] * 80 + 120
    out = Path(a.out or (REVIEW / f"matte_{a.asset}.jpg"))
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(rgb * m[..., None] + chk * (1 - m[..., None]), 0, 255).astype(np.uint8)).save(out, quality=88)
    print(out)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.scene")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("film")
    p.add_argument("name")
    p.add_argument("--bg", required=True)
    p.add_argument("--note")
    p = sub.add_parser("build")
    p.add_argument("targets", nargs="*")
    p.add_argument("--out")
    p.add_argument("--clips", action="store_true")
    p.add_argument("--seconds", type=float, default=5.0)
    p.add_argument("--no-vault", action="store_true")
    p = sub.add_parser("sheet")
    p.add_argument("targets", nargs="*")
    p.add_argument("--out")
    p = sub.add_parser("matte")
    p.add_argument("asset")
    p.add_argument("--box", type=float, nargs=4)
    p.add_argument("--method", default="isnet")
    p.add_argument("--out")
    a = ap.parse_args(argv)
    if a.cmd == "add":
        cmd_add(a)
    elif a.cmd == "build":
        build(a.targets or None, a.out, a.clips, not a.no_vault, a.seconds)
    elif a.cmd == "sheet":
        sheet(a.targets or None, a.out)
    elif a.cmd == "matte":
        cmd_matte(a)


if __name__ == "__main__":
    main()
