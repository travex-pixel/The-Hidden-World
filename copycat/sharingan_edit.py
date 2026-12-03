"""Sharingan eye edit: paint Naruto's single Sharingan (LEFT eye = the eye on the viewer's right) into REAL frames.

    python -m copycat.sharingan_edit add nr_0402 --cx 0.612 --cy 0.418 --r 23 [--ry 27] [--rot 0] [--tomoe 3] [--glow 0] [--pattern P] [--note ".."]
    python -m copycat.sharingan_edit add nr_1187 --like ns_0004 --pattern mangekyo_shisui --new   # second edit, same eye, Mangekyo
    python -m copycat.sharingan_edit build [ns_0001 ..] [--out DIR]     # derived image per spec entry + vault entry (idempotent)
    python -m copycat.sharingan_edit sheet [ns_0001 ..] [--name sheet]  # build/copycat/naruto-sharingan/eye_review/<name>_NN.jpg
    python -m copycat.sharingan_edit detect nr_0402 [--out PNG]         # blue-iris candidates with suggested --cx/--cy/--r/--ry
    python -m copycat.sharingan_edit catalogue                          # eye_review/catalogue.jpg (usable entries, pattern labels)
    python -m copycat.sharingan_edit list

The spec is ``copycat/projects/naruto-sharingan-s1/sharingan_frames.json`` (committed); derived images live in the git-ignored
``assets/cache/naruto/images/`` and are rebuilt from the spec by ``build``.  Method (see CONTRACT.md section 18):

1. classify the iris/pupil pixels of the existing blue eye inside the (dilated) ellipse (hue adaptive around the median iris hue, holes filled
   so pupil and highlights belong to it, only the component that touches the eye centre, skin / eyelid line / eye-white stay out);
2. recolour them to Sharingan red from the ORIGINAL luminance (shading, gradients and the dark outline survive; highlight dots are restored);
3. paint pupil, thin ring at 55 % of the radius, tomoe on the ring every 360/n degrees and a dark outer edge at 4x+ supersampling, clipped by
   the SAME iris mask (an eyelid covering the iris covers the pattern too);
4. match the source: edge softness measured around the eye is applied to the painted layer, grain of flat areas is added, optional red bloom.
Deterministic (noise seeded from the entry).  Far shots (r < 9 px) skip the tomoe, r < 4.5 px is a plain red iris with a dark centre.
Patterns (eye key ``pattern``): ``tomoe`` (default; entries without the key) or ``mangekyo_shisui`` = Shisui's Mangekyo: black four-bladed
pinwheel (blades leave a small black hub around a red ring and dark pupil, sweep clockwise and widen to the rim, thin red gaps), dark rim,
red ramp started higher (MK_FLOOR) so the gaps read; same mask, eyelid clipping, softness / grain matching and highlights.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "copycat/projects/naruto-sharingan-s1/sharingan_frames.json"
VAULT = ROOT / "assets/cache/naruto/vault.json"
IMG_DIR = ROOT / "assets/cache/naruto/images"
REVIEW = ROOT / "build/copycat/naruto-sharingan/eye_review"
EDIT_NAME = "sharingan_left"
SUBJECT = "naruto_sharingan"
ID_PREFIX = "ns_"
QUALITY = 94
SPECS_GLOB = "copycat/projects/*/sharingan_frames.json"   # every film's spec: ids are unique across them, build keeps the others' entries
EDITS = {"sharingan_left": ("ns_", ("naruto", "naruto_sharingan")),      # entry key "edit" -> (id prefix, subjects added)
         "danzo_arm_sharingan": ("da_", ("danzo",))}
PATTERNS = ("tomoe", "mangekyo_shisui")         # eye["pattern"]; tomoe is the default (entries without the key)
MK_FLOOR = 0.3                                   # Mangekyo red ramp starts here (0..1 of the ramp): mostly black pattern needs brighter red gaps

# red ramp (RGB) from the normalised original luminance t in 0..1: dark rim -> deep red -> bright red
RAMP_T = np.array([0.0, 0.35, 0.7, 1.0])
RAMP_RGB = np.array([[80, 2, 10], [185, 12, 24], [226, 30, 32], [246, 62, 52]], np.float32)
INK = np.array([12, 0, 6], np.float32)
# dimming (eye key ``dim`` 0..1, the Izanagi price): the red greys, pattern thins / blurs / fades, a milky film creeps in from the rim
INK_DIM = np.array([70, 62, 66], np.float32)                 # pattern ink colour at dim 1 (it has faded out by then)
FILM = np.array([224, 226, 231], np.float32)                 # the milky film (a blind eye's pale white-grey), shaded by the source
DIM_STEPS = (0.2, 0.4, 0.6, 0.8, 0.95, 1.0)                  # the Part 3 series (count 760 / 400 / ... / 1 / 0 -> nearest step)


# --------------------------------------------------------------------------------------------------------- geometry
def axes(eye):
    r = float(eye["r"])
    ry = float(eye.get("ry") or r * 1.15)
    return r, ry, math.radians(float(eye.get("rot", 0.0)))


def ell_dist(shape, cx, cy, rx, ry, rot, ox=0, oy=0):
    """normalised elliptical distance (1 = ellipse edge) of every pixel of a crop whose top-left is (ox, oy) in image px."""
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = xx + ox + 0.5 - cx, yy + oy + 0.5 - cy
    c, s = math.cos(rot), math.sin(rot)
    u, v = dx * c + dy * s, -dx * s + dy * c
    return np.sqrt((u / rx) ** 2 + (v / ry) ** 2)


def _smooth(x, lo, hi):
    t = np.clip((x - lo) / max(hi - lo, 1e-6), 0, 1)
    return t * t * (3 - 2 * t)


# --------------------------------------------------------------------------------------------------------- iris mask
def iris_mask(rgb, eye, cx, cy, ox, oy, mode=None):
    """Soft mask (0..1, crop-sized float32) of the iris + pupil of the existing eye, plus info.  rgb = crop (uint8)."""
    rx, ry, rot = axes(eye)
    h, w = rgb.shape[:2]
    d = ell_dist((h, w), cx, cy, rx, ry, rot, ox, oy)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    H, S, V = hsv[..., 0].astype(np.float32), hsv[..., 1].astype(np.float32), hsv[..., 2].astype(np.float32)
    skin = (((H <= 24) | (H >= 168)) & (S > 38) & (V > 110))
    white = (S < 40) & (V > 165)
    # adaptive iris hue: median hue of saturated, non-skin, non-white pixels in the inner ellipse
    cand = (d < 0.9) & (S > 55) & (V > 45) & ~skin & ~white & (H > 60) & (H < 150)
    lo_h, hi_h = 82.0, 138.0
    if eye.get("hue"):
        lo_h, hi_h = float(eye["hue"][0]), float(eye["hue"][1])
    elif cand.sum() >= 6:
        mh = float(np.median(H[cand]))
        lo_h, hi_h = max(60.0, mh - 24), min(150.0, mh + 24)
    blue = (H >= lo_h) & (H <= hi_h) & (S > 50) & (V > 38) & (d < 1.3)
    dark = (V < 78) & (d < 0.55)
    ring = (d > 1.05) & (d < 1.8) & ~skin
    scl = float(np.percentile(V[ring], 80)) if ring.sum() > 12 else 255.0
    lowc = (d < 0.97) & ~skin & ~white & (V < 0.86 * scl)          # darker-than-sclera pixels: grey / desaturated / night irises
    region = (blue | dark | lowc).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(region, connectivity=8)
    keep = np.zeros_like(region)
    core = d < 0.62
    for i in range(1, n):
        comp = lab == i
        if (comp & core).sum() >= max(2, 0.04 * (core.sum())):
            keep |= comp.astype(np.uint8)
    # close the small gaps, then fill the holes (pupil, highlight dots)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, k)
    flood = keep.copy()
    pad = np.pad(flood, 1)
    m2 = np.zeros((pad.shape[0] + 2, pad.shape[1] + 2), np.uint8)
    cv2.floodFill(pad, m2, (0, 0), 2)
    holes = (pad[1:-1, 1:-1] == 0)
    filled = ((keep > 0) | holes) & (d < 1.28)
    # a hole that touches the crop border is not a hole (flood reached it); nothing to do
    area_ell = float(np.pi * rx * ry)
    frac = filled.sum() / max(area_ell, 1.0)
    info = dict(mode="blue", frac=round(float(frac), 2), hue=[round(lo_h), round(hi_h)])
    if mode == "ellipse" or (mode is None and frac < 0.30):
        # fallback: the ellipse itself minus skin / eye-white (low-contrast or odd-coloured irises)
        ring2 = (d > 1.1) & (d < 1.9)
        ref = float(np.median(V[ring2])) if ring2.sum() > 12 else 255.0
        filled = (d < 1.0) & ~white & (V < 0.93 * ref)
        info["mode"] = "ellipse"
    m = filled.astype(np.float32)
    if max(rx, ry) >= 6:
        m = cv2.GaussianBlur(m, (0, 0), 0.5 + 0.03 * min(max(rx, ry), 16))     # ~1 px feather, sub-pixel anti-aliased edge
        m = _smooth(m, 0.08, 0.92)
    else:
        m = cv2.GaussianBlur(m, (0, 0), 0.45)
    hl = (V > 205) & (S < 80)
    return m, hl.astype(np.float32), d, info


# --------------------------------------------------------------------------------------------------------- measuring the source
def edge_sigma(gray, cx, cy, reach):
    """Edge softness (Gaussian sigma, px) of the strong edges around the eye: sigma = amplitude / (max gradient * sqrt(2 pi))."""
    h, w = gray.shape
    x0, x1 = int(max(0, cx - reach)), int(min(w, cx + reach))
    y0, y1 = int(max(0, cy - reach)), int(min(h, cy + reach))
    g = gray[y0:y1, x0:x1].astype(np.float32)
    if g.shape[0] < 6 or g.shape[1] < 6:
        return 0.8
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 8.0
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 8.0
    mag = np.sqrt(gx * gx + gy * gy)
    mx = cv2.dilate(mag, np.ones((3, 3), np.uint8))
    rng = cv2.dilate(g, np.ones((7, 7), np.uint8)) - cv2.erode(g, np.ones((7, 7), np.uint8))
    sel = (mag >= mx - 1e-6) & (rng > 38) & (mag > 6)
    if sel.sum() < 4:
        return 0.8
    sig = rng[sel] / (mag[sel] * math.sqrt(2 * math.pi) + 1e-6)
    return float(np.clip(np.median(sig), 0.3, 2.6))


def grain_std(gray, cx, cy, reach):
    h, w = gray.shape
    x0, x1 = int(max(0, cx - reach)), int(min(w, cx + reach))
    y0, y1 = int(max(0, cy - reach)), int(min(h, cy + reach))
    g = gray[y0:y1, x0:x1].astype(np.float32)
    if g.size < 64:
        return 0.0
    hp = g - cv2.GaussianBlur(g, (0, 0), 1.2)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    flat = cv2.erode((np.sqrt(gx * gx + gy * gy) < 6).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    if flat.sum() < 30:
        return 0.0
    return float(np.clip(np.std(hp[flat]) * 1.1, 0.0, 3.2))


# --------------------------------------------------------------------------------------------------------- painting
def _pts(poly, cx, cy, rx, ry, rot, ox, oy, ss):
    c, s = math.cos(rot), math.sin(rot)
    out = []
    for (u, v) in poly:
        a, b = u * rx, v * ry
        x = cx + a * c - b * s - ox
        y = cy + a * s + b * c - oy
        out.append((x * ss, y * ss))
    return np.array(out, np.float32)


def _circle(r, n=64):
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _annulus_polys(r0, r1, n=96):
    outer = _circle(r1, n)
    inner = _circle(r0, n)[::-1]
    return outer, inner


def tomoe_poly(theta, ring, head, length_deg, n=28):
    """comma: round head on the ring at angle theta, tail tapering clockwise along (and slightly inside) the ring."""
    pts_out, pts_in = [], []
    for i in range(n + 1):
        s = i / n
        phi = theta + math.radians(length_deg) * s
        rho = ring - 0.05 * s
        wdt = head * (1 - s) ** 0.9
        pts_out.append(((rho + wdt) * math.cos(phi), (rho + wdt) * math.sin(phi)))
        pts_in.append(((rho - wdt) * math.cos(phi), (rho - wdt) * math.sin(phi)))
    return pts_out + pts_in[::-1]


def blade_poly(theta, rho0, rho1, gap0, gap1, sweep_deg, n=40, n_blades=4):
    """one Mangekyo blade from radius rho0 (inside the hub) to rho1 (under the rim): it fills its 360/n_blades sector minus a red gap whose
    width (iris-radius units) grows from gap0 to gap1, so the blade itself widens toward the rim; its centre line sweeps clockwise on
    screen (image y points down: +angle = clockwise) by sweep_deg, easing in (straight out of the hub, curling toward the rim)."""
    front, back = [], []
    sw = math.radians(sweep_deg)
    sector = math.pi / n_blades
    for i in range(n + 1):
        t = i / n
        rho = rho0 + (rho1 - rho0) * t
        half = max(sector - 0.5 * (gap0 + (gap1 - gap0) * t ** 1.2) / rho, 0.05)
        c = theta + sw * t ** 1.5
        front.append((rho * math.cos(c + half), rho * math.sin(c + half)))
        back.append((rho * math.cos(c - half), rho * math.sin(c - half)))
    return front + back[::-1]


def pattern_name(eye):
    p = str(eye.get("pattern") or "tomoe")
    if p not in PATTERNS:
        raise ValueError(f"unknown eye pattern {p!r} (one of {', '.join(PATTERNS)})")
    return p


def paint_mangekyo(r_eff, base, layer, annulus, dot):
    """Shisui's Mangekyo (four-bladed pinwheel) as ink layers; same size levels as the tomoe pattern.
    >= 20 px: pupil 10 %, red ring to 24 %, black hub to 40 %, four blades sweeping clockwise and widening to the rim, thin red gaps, rim;
    9-20 px: one dark centre (no inner red ring), wider gaps so they survive the source blur; 4.5-9 px: dark centre + four stubby blades;
    < 4.5 px: plain red iris with a dark centre (as the tomoe pattern)."""
    far, tiny, small = r_eff < 4.5, r_eff < 9, r_eff < 20
    if far:
        return [annulus(0.80, 1.06) * 0.5, layer([_circle(0.32)])], None
    rim = annulus(0.90 if not tiny else 0.84, 1.24) * (0.9 if not tiny else 0.7)     # reaches past the ellipse: iris pixels a slightly small
                                                                                  # ellipse leaves outside stay dark, not a bright red sliver
    ths = [base + math.pi / 2 * k for k in range(4)]
    if tiny:
        centre = layer([_circle(0.34)])
        blades = layer([blade_poly(th, 0.2, 1.04, 0.30, 0.55, 40.0, 16) for th in ths]) * 0.8
        return [rim, centre, blades], None
    if small:
        centre = layer([_circle(0.30 if r_eff < 14 else 0.34)])
        blades = layer([blade_poly(th, 0.22, 1.05, 0.2, 0.84 if r_eff < 14 else 0.72, 56.0, 28) for th in ths])
        return [rim, centre, blades], None
    hub = annulus(0.22, 0.36)
    pupil = layer([_circle(0.10)])
    blades = layer([blade_poly(th, 0.30, 1.05, 0.10, 0.74, 66.0) for th in ths])
    return [rim, pupil, hub, blades], annulus(0.09, 0.235)       # the inner red ring sits on the source's dark pupil: lift it


def paint_pattern(shape, cx, cy, rx, ry, rot, ox, oy, eye, lift=False):
    """ink coverage (0..1, crop-sized) of rim, pupil, ring and tomoe; drawn supersampled.  Levels by iris size (geometric-mean radius):
    >= 20 px pupil 22 %, ring 6.5 % wide at 50 %, tomoe commas (head 17 %, short tail) on the ring, rim; 9-20 px pupil, hairline ring and three dots;
    4.5-9 px pupil + faint ring; < 4.5 px plain red iris with a dark centre.  `pattern: "mangekyo_shisui"` draws paint_mangekyo instead.
    lift=True returns (ink, lift) where lift (or None) marks red areas painted over the source's dark pupil, to be brightened."""
    h, w = shape
    r_eff = math.sqrt(rx * ry)
    ss = int(np.clip(round(176 / (2 * max(rx, ry))), 3, 10))
    tomoe_n = int(eye.get("tomoe", 3))
    spin = math.radians(float(eye.get("spin", 0.0)))
    base = -math.pi / 2 + spin
    pattern = pattern_name(eye)

    def layer(polys, holes=()):
        big = np.zeros((h * ss, w * ss), np.uint8)
        for poly in polys:
            cv2.fillPoly(big, [np.round(_pts(poly, cx, cy, rx, ry, rot, ox, oy, ss) * 16).astype(np.int32)], 255, lineType=cv2.LINE_AA, shift=4)
        for poly in holes:
            cv2.fillPoly(big, [np.round(_pts(poly, cx, cy, rx, ry, rot, ox, oy, ss) * 16).astype(np.int32)], 0, lineType=cv2.LINE_AA, shift=4)
        return big.astype(np.float32) / 255

    def annulus(r0, r1):
        return layer([_circle(r1)], [_circle(r0)])

    def dot(th, rad, head):
        return [(rad * math.cos(th) + head * math.cos(t), rad * math.sin(th) + head * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 36, endpoint=False)]

    if pattern == "mangekyo_shisui":
        layers, up = paint_mangekyo(r_eff, base, layer, annulus, dot)
        ink = cv2.resize(np.maximum.reduce(layers), (w, h), interpolation=cv2.INTER_AREA)
        if not lift:
            return ink
        return ink, (None if up is None else cv2.resize(up, (w, h), interpolation=cv2.INTER_AREA))
    far, tiny, small = r_eff < 4.5, r_eff < 9, r_eff < 20
    rim = annulus(0.80, 1.06) * 0.5 if far else annulus(0.92 if not tiny else 0.86, 1.06) * (0.85 if not tiny else 0.6)
    pupil = layer([_circle(0.32 if far else 0.26 if tiny else 0.24 if small else 0.22)])
    ring = np.zeros_like(pupil)
    tom = np.zeros_like(pupil)
    if not far and tomoe_n > 0:
        if tiny:
            ring = annulus(0.46, 0.60) * 0.55
        elif small:
            ring = annulus(0.485, 0.535) * 0.75
            tom = layer([dot(base + 2 * math.pi * k / tomoe_n, 0.51, 0.15) for k in range(tomoe_n)])
        else:
            ring = annulus(0.465, 0.535) * 0.92
            tom = layer([tomoe_poly(base + 2 * math.pi * k / tomoe_n, 0.50, 0.17, 38.0) for k in range(tomoe_n)]
                        + [dot(base + 2 * math.pi * k / tomoe_n, 0.50, 0.17) for k in range(tomoe_n)])
    ink = np.maximum.reduce([rim, pupil, ring, tom])
    ink = cv2.resize(ink, (w, h), interpolation=cv2.INTER_AREA)
    return (ink, None) if lift else ink


def ramp(t):
    out = np.empty(t.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(t, RAMP_T, RAMP_RGB[:, c])
    return out


def eye_dim(eye):
    return float(np.clip(float(eye.get("dim") or 0.0), 0.0, 1.0))


def dim_curves(dim):
    """the dimming schedule (all monotonic in dim): red saturation kept, pattern opacity, film front (normalised iris radius the film
    has crept in to), film opacity, highlight weight.  dim 0 = the plain Sharingan; 1 = blank pale iris, no pattern."""
    return dict(sat=1.0 - 0.85 * dim ** 1.3,
                ink=(1.0 - dim) ** 0.3,
                front=1.0 - 1.1 * dim ** 2.2,
                film=0.35 + 0.2 * dim ** 2 + 0.45 * dim ** 8,
                veil=0.1 * dim + 0.9 * dim ** 8,
                hl=0.9 * (1.0 - 0.55 * dim))


def _dim_red(red, dim):
    c = dim_curves(dim)
    lum = (red * np.array([0.299, 0.587, 0.114], np.float32)).sum(-1, keepdims=True)
    grey = lum + (red - lum) * c["sat"]
    return grey * (1.0 - 0.5 * dim) + 10.0 * dim                # it loses light: duller and darker (the film brings the pale)


def _dim_ink(ink, dim, r_eff):
    """thinner (only the cores survive a raised threshold), blurrier and fainter pattern."""
    ink = cv2.GaussianBlur(ink, (0, 0), dim * max(0.5, 0.06 * r_eff))
    ink = _smooth(ink, 0.25 * dim, 1.0)
    return ink * dim_curves(dim)["ink"]


def _dim_film(out, m, line, d, tn, dim, seed, rx, ry, src=None):
    """milky film spreading from the iris edge inward (irregular front), shaded by the source luminance; at dim 1 it covers the whole iris
    and only a faint grey outline is left."""
    c = dim_curves(dim)
    rng = np.random.default_rng(seed + 7919)
    nz = cv2.GaussianBlur(rng.normal(0, 1, d.shape).astype(np.float32), (0, 0), max(1.2, 0.3 * max(rx, ry)))
    nz /= float(nz.std()) + 1e-6
    w = 0.12 + 0.2 * dim
    front = _smooth(d + 0.06 * nz, c["front"] - w, c["front"] + w)
    cov = np.maximum(front, c["veil"]) * c["film"]
    shade = cv2.GaussianBlur(np.clip(tn, 0, 1).astype(np.float32), (0, 0), max(1.0, 0.35 * max(rx, ry)))   # broad shading only: no pupil ghost
    film = FILM * (0.72 + 0.34 * shade)[..., None]
    if src is not None:                               # never brighter than the eye-white of this frame (dark / graded frames stay dark)
        v, sat = src.max(-1), src.max(-1) - src.min(-1)
        white = (d > 1.05) & (d < 1.9) & (sat < 40)
        if white.sum() > 12:
            film = film * float(np.clip(np.percentile(v[white], 90) / 236.0, 0.55, 1.0))
    line = line * _smooth(d, 0.9, 1.02)                # inside the iris the film covers the source's own dark outline too (no ragged ring)
    a = (np.clip(cov, 0, 1) * m * (1 - 0.85 * line))[..., None]
    out = out * (1 - a) + film * a
    edge = (_smooth(d, 0.80, 0.93) * (1 - _smooth(d, 0.98, 1.08)) * m * (1 - line) * 0.3 * dim ** 3)[..., None]
    return out * (1 - edge) + np.array([128, 130, 138], np.float32) * edge


def render_eye(rgb, eye, seed=0):
    """rgb uint8 HxWx3 (source frame) -> (out uint8, info).  `eye` = {cx, cy (fractions), r (px), ry, rot, tomoe, glow, spin, hue, mask}."""
    H, W = rgb.shape[:2]
    cx, cy = eye["cx"] * W, eye["cy"] * H
    rx, ry, rot = axes(eye)
    reach = max(rx, ry) * 1.35 + 4
    pad = int(max(rx, ry) * 2.8 + 6)
    x0, y0 = int(max(0, cx - pad)), int(max(0, cy - pad))
    x1, y1 = int(min(W, cx + pad)), int(min(H, cy + pad))
    crop = rgb[y0:y1, x0:x1].copy()
    m, hl, d, info = iris_mask(crop, eye, cx, cy, x0, y0, eye.get("mask"))
    f = crop.astype(np.float32)
    Vc = crop.max(axis=2)
    hsv_ = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV)
    navy = (hsv_[..., 0] >= info['hue'][0]) & (hsv_[..., 0] <= info['hue'][1]) & (hsv_[..., 1] > 100)     # the iris's own dark-blue outline is recoloured, lashes are not
    line = cv2.GaussianBlur(((Vc < 64) & (d > 0.64) & ~navy).astype(np.float32), (0, 0), 0.5)    # lid / lash line stays on top of the red
    Y = (0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]) / 255.0
    sel = (m > 0.5) & (hl < 0.5)
    if sel.sum() >= 4:
        lo, hi = np.percentile(Y[sel], [6, 94])
    else:
        lo, hi = 0.1, 0.8
    hi = max(hi, lo + 0.12)
    tn = np.clip((Y - lo) / (hi - lo), 0, 1)
    ta = np.clip((Y - 0.08) / 0.62, 0, 1)
    t = np.clip(0.6 * tn + 0.4 * ta, 0, 1) ** 0.9
    ink, up = paint_pattern(Y.shape, cx, cy, rx, ry, rot, x0, y0, eye, lift=True)
    if up is not None:              # Mangekyo: brighter red inside the rim so the black pinwheel reads (shading kept; the iris outline beyond
        fl = MK_FLOOR * (1 - _smooth(d, 0.84, 0.98))    # the painted rim keeps its own dark tone); its inner red ring sits on the dark pupil: lift it
        t = np.maximum(t + fl * (1 - t), 0.7 * up)
    red = ramp(t)
    dim = eye_dim(eye)
    if dim > 0:
        red = _dim_red(red, dim)
    hl = cv2.GaussianBlur(hl, (0, 0), 0.7) if max(rx, ry) >= 8 else hl
    mr = (m * (1 - (dim_curves(dim)["hl"] if dim > 0 else 0.9) * hl) * (1 - 0.85 * line))[..., None]
    out = f * (1 - mr) + red * mr
    # painted pattern: blur to the source softness, clipped by the iris mask
    gray = cv2.cvtColor(rgb[max(0, int(cy - reach * 2.2)):int(cy + reach * 2.2) + 1, max(0, int(cx - reach * 2.2)):int(cx + reach * 2.2) + 1], cv2.COLOR_RGB2GRAY)
    sig_src = edge_sigma(gray, gray.shape[1] / 2, gray.shape[0] / 2, reach * 2.0) if min(gray.shape) > 8 else 0.8
    extra = math.sqrt(max(sig_src ** 2 - 0.45 ** 2, 0.0))
    if extra > 0.15:
        ink = cv2.GaussianBlur(ink, (0, 0), extra)
    if dim > 0:
        ink = _dim_ink(ink, dim, math.sqrt(rx * ry))
    cover = ink * m * (1 - 0.85 * hl) * (1 - line)
    out = out * (1 - cover[..., None]) + (INK if dim <= 0 else INK * (1 - dim) + INK_DIM * dim) * cover[..., None]
    # grain / softness of the source on the painted area
    gs = grain_std(gray, gray.shape[1] / 2, gray.shape[0] / 2, reach * 2.0)
    if gs > 0.25:
        rng = np.random.default_rng(seed)
        nz = rng.normal(0, gs, Y.shape).astype(np.float32)
        nz = cv2.GaussianBlur(nz, (0, 0), 0.5) * 1.6
        out += nz[..., None] * np.clip(cover + 0.6 * m * 0.0, 0, 1)[..., None]
    if dim > 0:
        out = _dim_film(out, m, line, d, tn, dim, seed, rx, ry, f)
    glow = float(eye.get("glow", 0.0)) * (1.0 - dim)
    if glow > 0:
        core = np.clip(m * 1.0, 0, 1)
        halo = cv2.GaussianBlur(core, (0, 0), max(rx, ry) * 0.55)
        halo2 = cv2.GaussianBlur(core, (0, 0), max(rx, ry) * 1.4)
        add = (halo * 0.55 + halo2 * 0.45)[..., None] * np.array([255, 40, 30], np.float32) * glow * 0.55
        out = 255 - (255 - np.clip(out, 0, 255)) * (255 - np.clip(add, 0, 255)) / 255.0
    res = rgb.copy()
    res[y0:y1, x0:x1] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    info.update(sigma=round(sig_src, 2), grain=round(gs, 2), px=[x0, y0, x1, y1], mask_px=int((m > 0.5).sum()), dim=dim)
    return res, info


def entry_eyes(entry, required=True):
    """the eyes of a spec entry: `eye` (one dict) and / or `eyes` (a list, one left eye per visible clone)."""
    out = ([entry["eye"]] if entry.get("eye") else []) + list(entry.get("eyes") or [])
    if not out and required and not entry.get("clones"):
        raise ValueError(f"{entry.get('id')}: no eye")
    return out


def focus_eyes(entry):
    """eyes for sheets / labels: the entry's eyes, or (a clone-only entry such as Danzo's arm) a pseudo-eye on each pasted patch."""
    eyes_ = entry_eyes(entry, required=False)
    if eyes_:
        return eyes_
    return [dict(cx=c["to"][0], cy=c["to"][1], r=round(float(c["r"]) * float(c.get("scale", 1.0)) * 0.45, 1)) for c in entry.get("clones") or []]


def _seed(entry, k=0):
    eye = {q: v for q, v in entry_eyes(entry)[k].items() if q != "dim"}      # a dim series shares its base frame's grain
    return int(hashlib.sha1(json.dumps([entry["src"], eye, k], sort_keys=True).encode()).hexdigest()[:8], 16)


# --------------------------------------------------------------------------------------------------------- spec / vault
def resolve_spec(x):
    """--spec value: a path, or a project id (copycat/projects/<id>/sharingan_frames.json)."""
    p = Path(x)
    if p.suffix == ".json":
        return p if p.is_absolute() else (ROOT / p if not p.exists() else p.resolve())
    return ROOT / "copycat/projects" / x / "sharingan_frames.json"


def all_spec_ids():
    """ids of every film's spec (and the current one): build keeps their vault entries, new ids never collide."""
    ids = set()
    for p in set(ROOT.glob(SPECS_GLOB)) | {SPEC}:
        if p.exists():
            d = json.loads(p.read_text())
            ids |= {e["id"] for e in (d["frames"] if isinstance(d, dict) else d)}
    return ids


def edit_kind(entry):
    k = entry.get("edit") or EDIT_NAME
    if k not in EDITS:
        raise ValueError(f"{entry.get('id')}: unknown edit {k!r} (one of {', '.join(EDITS)})")
    return k


def load_spec():
    if not SPEC.exists():
        return {"_note": "Sharingan left-eye edits (copycat/sharingan_edit.py)", "frames": []}
    d = json.loads(SPEC.read_text())
    if isinstance(d, list):
        d = {"frames": d}
    return d


def save_spec(d):
    SPEC.parent.mkdir(parents=True, exist_ok=True)
    SPEC.write_text(json.dumps(d, indent=1) + "\n")


def next_id(spec, prefix=ID_PREFIX, start=None):
    """first free id >= the spec's `id_start` (Part 3 starts at 201), unique across every film's spec and the vault."""
    used = {e["id"] for e in spec["frames"]} | all_spec_ids()
    try:
        used |= {a["id"] for a in json.loads(VAULT.read_text())["assets"] if a["id"].startswith(prefix)}
    except (OSError, ValueError, KeyError):
        pass
    n = int(start or spec.get("id_start", 1))
    while f"{prefix}{n:04d}" in used:
        n += 1
    return f"{prefix}{n:04d}"


def source_path(src):
    return IMG_DIR / f"{src}.jpg"


def apply_clones(im, clones):
    """copy whole eye patches (eye + the skin folds around it) of the SAME frame to new places: Danzo's arm.  Each clone =
    {"from": [x, y] (fractions), "r": patch radius px, "to": [x, y], "scale", "rot" deg}.  The patch is rotated / scaled, its skin tone
    shifted to the target's (median of the bright skin pixels), and laid in with a soft round edge; in the soft edge the darker of patch and
    target wins, so the target's own folds run into the pasted ones instead of being cut.  Deterministic."""
    out = im.astype(np.float32).copy()
    H, W = im.shape[:2]
    for c in clones:
        r = float(c["r"])
        sc = float(c.get("scale", 1.0))
        fx, fy = c["from"][0] * W, c["from"][1] * H
        tx, ty = c["to"][0] * W, c["to"][1] * H
        R = int(math.ceil(r * sc)) + 3
        M = cv2.getRotationMatrix2D((fx, fy), float(c.get("rot", 0.0)), sc)
        M[0, 2] += tx - fx
        M[1, 2] += ty - fy
        x0, y0, x1, y1 = int(max(0, tx - R)), int(max(0, ty - R)), int(min(W, tx + R + 1)), int(min(H, ty + R + 1))
        M[0, 2] -= x0
        M[1, 2] -= y0
        patch = cv2.warpAffine(im, M, (x1 - x0, y1 - y0), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        tgt = out[y0:y1, x0:x1]
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.sqrt((xx + 0.5 - tx) ** 2 + (yy + 0.5 - ty) ** 2) / (r * sc)
        a = 1 - _smooth(d, 0.62, 1.0)
        def skin(x):                                    # plain skin: bright, not red, not a fold line
            v, sat = x.max(-1), x.max(-1) - x.min(-1)
            return (d < 1.0) & (v > 0.8 * np.percentile(v[d < 1.0], 90)) & (sat < 60)
        sp, st = skin(patch), skin(tgt)
        if sp.sum() > 8 and st.sum() > 8:
            patch = patch + (np.median(tgt[st], 0) - np.median(patch[sp], 0))[None, None, :]
        blend = patch * a[..., None] + tgt * (1 - a[..., None])
        edge = ((a > 0) & (a < 1))[..., None]
        out[y0:y1, x0:x1] = np.where(edge, np.minimum(blend, np.minimum(tgt, patch) * 0.5 + blend * 0.5), blend)
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def build_entry(entry):
    im = np.asarray(Image.open(source_path(entry["src"])).convert("RGB"))
    out, info = im, None
    if entry.get("clones"):
        out = apply_clones(im, entry["clones"])
        info = dict(mode="clone", frac=0, sigma=0, grain=0, dim=0)
    for k, eye in enumerate(entry_eyes(entry, required=False)):
        out, inf = render_eye(out, eye, _seed(entry, k))
        info = info or inf
    return im, out, info


def vault_entry(entry, src_asset, out_img):
    a = json.loads(json.dumps(src_asset))
    a["id"] = entry["id"]
    a["path"] = f"assets/cache/naruto/images/{entry['id']}.jpg"
    a["derived_from"] = entry["src"]
    kind = edit_kind(entry)
    a["edit"] = kind
    tags = a.setdefault("tags", {})
    subs = list(tags.get("subjects") or [])
    for s in EDITS[kind][1]:
        if s not in subs:
            subs.append(s)
    tags["subjects"] = subs
    try:
        from .visuals import imgutil
        a["dhash"] = imgutil.dhash(Image.fromarray(out_img))
    except Exception:
        pass
    pats = sorted({pattern_name(q) for q in focus_eyes(entry)})
    dim = max(eye_dim(q) for q in focus_eyes(entry))
    what = "Mangekyo Sharingan (Shisui's four-bladed pinwheel)" if pats == ["mangekyo_shisui"] else "Sharingan"
    if kind == "danzo_arm_sharingan":
        tail = " [edit: ten open Sharingan in Danzo's right arm]"
    elif dim >= 1.0:
        tail = " [edit: his left eye blind, a blank white-grey iris (Izanagi spent)]"
    elif dim > 0:
        tail = f" [edit: {what} in his left eye, dimmed {round(dim * 100)} % (Izanagi)]"
    else:
        tail = f" [edit: {what} in his left eye]"
    a["caption"] = (a.get("caption") or "").rstrip() + (tail if a.get("caption") else "")
    if pats != ["tomoe"]:
        a["eye_pattern"] = pats[0] if len(pats) == 1 else pats
    if dim > 0:
        a["eye_dim"] = dim
    if entry.get("dim_of"):
        a["dim_of"] = entry["dim_of"]
    if entry.get("note"):
        a["edit_note"] = entry["note"]
    if entry.get("unusable"):
        a["unusable"] = entry["unusable"]
    return a


def build(ids=None, out_dir=None):
    spec = load_spec()
    vault = json.loads(VAULT.read_text())
    by_id = {a["id"]: a for a in vault["assets"]}
    new = {}
    n = 0
    for e in spec["frames"]:
        if ids and e["id"] not in ids:
            continue
        if e["src"] not in by_id:
            print("skip", e["id"], "unknown source", e["src"])
            continue
        im, out, info = build_entry(e)
        p = Path(out_dir) / f"{e['id']}.jpg" if out_dir else IMG_DIR / f"{e['id']}.jpg"
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(out).save(p, quality=QUALITY, subsampling=0)
        new[e["id"]] = vault_entry(e, by_id[e["src"]], out)
        n += 1
        print(f"{e['id']} <- {e['src']}  r={focus_eyes(e)[0]['r']} dim={info.get('dim', 0)} mode={info['mode']} frac={info['frac']} sigma={info['sigma']} grain={info['grain']}")
    if out_dir or not new:
        return n
    wanted = all_spec_ids()                          # every film's spec: building one film never drops another's entries
    vault = json.loads(VAULT.read_text())            # re-read right before the write: other tools (the harvester) edit this file too
    assets = []
    for a in vault["assets"]:
        if a.get("edit") in EDITS and a["id"].startswith(EDITS[a["edit"]][0]):
            if a["id"] in new:
                assets.append(new.pop(a["id"]))
            elif a["id"] in wanted:
                assets.append(a)
            continue
        assets.append(a)
    assets.extend(new[k] for k in sorted(new))
    vault["assets"] = assets
    tmp = VAULT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(vault, indent=1))
    tmp.replace(VAULT)                               # atomic swap
    print(f"built {n} frames; vault now has {sum(1 for a in assets if a.get('edit') in EDITS)} derived entries")
    return n


# --------------------------------------------------------------------------------------------------------- review sheets
def _label(img, text):
    cv2.putText(img, text, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(img, text, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 230, 120), 1, cv2.LINE_AA)
    return img


def review_row(entry, before, after, tile=300):
    H, W = before.shape[:2]
    eyes_ = focus_eyes(entry)
    e = max(eyes_, key=lambda q: q["r"])
    cx, cy = e["cx"] * W, e["cy"] * H
    half = int(max(e["r"], e.get("ry") or 0) * 3.2 + 8)
    x0, y0 = int(np.clip(cx - half, 0, max(W - 2 * half, 0))), int(np.clip(cy - half, 0, max(H - 2 * half, 0)))
    x1, y1 = min(W, x0 + 2 * half), min(H, y0 + 2 * half)

    def zoom(im):
        c = im[y0:y1, x0:x1]
        return cv2.resize(c, (tile, tile), interpolation=cv2.INTER_CUBIC if tile / c.shape[1] < 1 else cv2.INTER_NEAREST)

    def full(im):
        s = tile / max(H, W)
        return cv2.resize(im, (int(W * s), int(H * s)), interpolation=cv2.INTER_AREA)

    cells = [zoom(before), zoom(after)]
    # 100 % crop (no scaling) around the eye: what a viewer sees at the frame's native size
    n100 = 2 * 60
    a0, b0 = int(np.clip(cx - 60, 0, max(W - n100, 0))), int(np.clip(cy - 60, 0, max(H - n100, 0)))
    c100 = after[b0:b0 + n100, a0:a0 + n100]
    c100 = cv2.resize(c100, (tile, tile), interpolation=cv2.INTER_NEAREST) if min(c100.shape[:2]) == n100 else np.zeros((tile, tile, 3), np.uint8)
    fb, fa = full(before), full(after)
    for c in (fb, fa):
        for q in eyes_:
            cv2.circle(c, (int(q["cx"] * W * tile / max(H, W)), int(q["cy"] * H * tile / max(H, W))), 10 if len(eyes_) == 1 else 5, (255, 255, 0), 1, cv2.LINE_AA)
    cells += [c100, fb, fa]
    row = np.zeros((tile, tile * 3 + fb.shape[1] + fa.shape[1] + 4, 3), np.uint8)
    x = 0
    for c in cells:
        row[:c.shape[0], x:x + c.shape[1]] = c
        x += c.shape[1] + (1 if c is not cells[-1] else 0)
    pat = "  MANGEKYO" if pattern_name(e) == "mangekyo_shisui" else ""
    _label(row, f"{entry['id']} <- {entry['src']}  r={e['r']}{pat}")
    return row


def sheet(ids=None, per=6, name="sheet"):
    spec = load_spec()
    REVIEW.mkdir(parents=True, exist_ok=True)
    rows = []
    for e in spec["frames"]:
        if ids and e["id"] not in ids:
            continue
        im, out, _ = build_entry(e)
        rows.append(review_row(e, im, out))
    outs = []
    for i in range(0, len(rows), per):
        chunk = rows[i:i + per]
        w = max(r.shape[1] for r in chunk)
        sh = np.zeros((sum(r.shape[0] for r in chunk) + 3 * len(chunk), w, 3), np.uint8)
        y = 0
        for r in chunk:
            sh[y:y + r.shape[0], :r.shape[1]] = r
            y += r.shape[0] + 3
        p = REVIEW / f"{name}_{i // per + 1:02d}.jpg"
        Image.fromarray(sh).save(p, quality=84)
        outs.append(p)
    print("sheets ->", REVIEW, len(outs))
    return outs


def catalogue(out=None, cols=4, fw=256, ez=128):
    """one labelled tile per USABLE entry (no `unusable` key): full frame + eye zoom, label id / pattern / r; Mangekyo first.  Reads the
    built images (run `build` first)."""
    spec = load_spec()
    es = [e for e in spec["frames"] if not e.get("unusable") and not e.get("dim_of") and (IMG_DIR / f"{e['id']}.jpg").exists()]
    es.sort(key=lambda e: (pattern_name(focus_eyes(e)[0]) != "mangekyo_shisui", e["id"]))
    fh = fw * 9 // 16
    tw, th = fw + ez + 2, max(fh, ez) + 18
    tiles = []
    for e in es:
        im = np.asarray(Image.open(IMG_DIR / f"{e['id']}.jpg").convert("RGB"))
        H, W = im.shape[:2]
        q = max(focus_eyes(e), key=lambda x: x["r"])
        t = np.full((th, tw, 3), 24, np.uint8)
        s = min(fw / W, fh / H)
        f = cv2.resize(im, (int(W * s), int(H * s)), interpolation=cv2.INTER_AREA)
        t[18:18 + f.shape[0], :f.shape[1]] = f
        half = int(max(q["r"], q.get("ry") or 0) * 2.2 + 6)
        x0 = int(np.clip(q["cx"] * W - half, 0, max(W - 2 * half, 0)))
        y0 = int(np.clip(q["cy"] * H - half, 0, max(H - 2 * half, 0)))
        z = cv2.resize(im[y0:y0 + 2 * half, x0:x0 + 2 * half], (ez, ez), interpolation=cv2.INTER_AREA)
        t[18:18 + ez, fw + 2:fw + 2 + ez] = z
        mk = pattern_name(q) == "mangekyo_shisui"
        kind = "DANZO ARM" if edit_kind(e) == "danzo_arm_sharingan" else "MANGEKYO" if mk else "tomoe"
        lab = f"{e['id']}  {kind}  r{q['r']:g}  <- {e['src']}" + (f"  dim {eye_dim(q):g}" if eye_dim(q) > 0 else "")
        cv2.putText(t, lab, (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (120, 200, 255) if mk else (255, 230, 120), 1, cv2.LINE_AA)
        tiles.append(t)
    if not tiles:
        return None
    rows = (len(tiles) + cols - 1) // cols
    sh = np.zeros((rows * (th + 3), cols * (tw + 3), 3), np.uint8)
    for k, t in enumerate(tiles):
        r, c = divmod(k, cols)
        sh[r * (th + 3):r * (th + 3) + th, c * (tw + 3):c * (tw + 3) + tw] = t
    strips = []                                       # dim series: one strip of eye zooms (dim 0 -> 1) per base
    by_id = {e["id"]: e for e in spec["frames"]}
    for b, steps in sorted(dim_series(spec).items()):
        q = by_id[b]["eye"]
        cells = []
        for dv, eid in sorted(steps.items()):
            if not (IMG_DIR / f"{eid}.jpg").exists():
                continue
            im = np.asarray(Image.open(IMG_DIR / f"{eid}.jpg").convert("RGB"))
            H, W = im.shape[:2]
            half = int(max(q["r"], q.get("ry") or 0) * 2.2 + 6)
            x0 = int(np.clip(q["cx"] * W - half, 0, max(W - 2 * half, 0)))
            y0 = int(np.clip(q["cy"] * H - half, 0, max(H - 2 * half, 0)))
            z = np.full((ez + 16, ez, 3), 24, np.uint8)
            z[16:] = cv2.resize(im[y0:y0 + 2 * half, x0:x0 + 2 * half], (ez, ez), interpolation=cv2.INTER_AREA)
            cv2.putText(z, f"{eid} {dv:g}", (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 230, 120), 1, cv2.LINE_AA)
            cells.append(np.pad(z, ((0, 0), (0, 2), (0, 0))))
        if cells:
            strips.append(np.hstack(cells))
    if strips:
        per = max(1, sh.shape[1] // (strips[0].shape[1] + 8))
        rows_ = []
        for i in range(0, len(strips), per):
            ch = strips[i:i + per]
            row = np.zeros((ch[0].shape[0] + 4, sh.shape[1], 3), np.uint8)
            x = 0
            for st in ch:
                w = min(st.shape[1], sh.shape[1] - x)
                row[:st.shape[0], x:x + w] = st[:, :w]
                x += st.shape[1] + 8
            rows_.append(row)
        sh = np.vstack([sh, np.full((6, sh.shape[1], 3), 60, np.uint8)] + rows_)
    p = Path(out) if out else REVIEW / "catalogue.jpg"
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(sh).save(p, quality=80)
    print("catalogue ->", p, len(tiles), "frames")
    return p


# --------------------------------------------------------------------------------------------------------- detection helper
def detect(src, top=12):
    """blue-iris candidates of a frame: connected blue blobs that touch eye-white and a dark pupil; returns [{cx,cy,r,ry,score}]."""
    im = np.asarray(Image.open(source_path(src)).convert("RGB"))
    H, W = im.shape[:2]
    hsv = cv2.cvtColor(im, cv2.COLOR_RGB2HSV)
    Hh, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    blue = ((Hh >= 88) & (Hh <= 128) & (S > 70) & (V > 70)).astype(np.uint8)
    white = ((S < 45) & (V > 185)).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(blue, connectivity=8)
    out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < 5 or a > 0.0012 * W * H or w > 0.08 * W or h > 0.1 * H:
            continue
        fill = a / float(w * h)
        asp = w / float(h)
        if fill < 0.45 or asp < 0.35 or asp > 1.8:
            continue
        pad = max(2, int(0.6 * max(w, h)))
        win = (slice(max(0, y - pad), y + h + pad), slice(max(0, x - pad), x + w + pad))
        wh = white[win].mean()
        dk = (V[win] < 70).mean()
        score = wh * 2 + dk + fill
        out.append(dict(cx=round(float(cen[i][0]) / W, 4), cy=round(float(cen[i][1]) / H, 4), r=round(w / 2 + 0.5, 1), ry=round(h / 2 + 0.5, 1), score=round(float(score), 2)))
    out.sort(key=lambda d: -d["score"])
    return im, out[:top]



def snap(entry, iters=1):
    """refine centre / radius of a hand-measured eye: search the ellipse that best covers the detected iris region (cover - 1.3 * spill)."""
    im = np.asarray(Image.open(source_path(entry["src"])).convert("RGB"))
    H, W = im.shape[:2]
    e = dict(entry["eye"])
    for _ in range(iters):
        rx, ry, rot = axes(e)
        cx, cy = e["cx"] * W, e["cy"] * H
        pad = int(max(rx, ry) * 3.2 + 6)
        x0, y0, x1, y1 = int(max(0, cx - pad)), int(max(0, cy - pad)), int(min(W, cx + pad)), int(min(H, cy + pad))
        crop = im[y0:y1, x0:x1]
        big = dict(e, r=rx * 1.7, ry=ry * 1.7)
        m, _, _, info = iris_mask(crop, big, cx, cy, x0, y0, "blue")
        R = m > 0.5
        best = None
        for sc in (0.75, 0.85, 0.95, 1.05, 1.15, 1.3):
            for dy in np.linspace(-0.9, 0.9, 13) * ry:
                for dx in np.linspace(-0.9, 0.9, 13) * rx:
                    d = ell_dist(R.shape, cx + dx, cy + dy, rx * sc, ry * sc, rot, x0, y0)
                    ins = d < 1.0
                    score = (ins & R).sum() - 1.3 * (ins & ~R).sum() - 0.15 * (~ins & R).sum()
                    if best is None or score > best[0]:
                        best = (score, dx, dy, sc)
        _, dx, dy, sc = best
        e["cx"], e["cy"] = round((cx + dx) / W, 4), round((cy + dy) / H, 4)
        e["r"] = round(rx * sc, 1)
        if e.get("ry"):
            e["ry"] = round(ry * sc, 1)
    return e

# --------------------------------------------------------------------------------------------------------- CLI
def cmd_add(a):
    spec = load_spec()
    vault = {x["id"] for x in json.loads(VAULT.read_text())["assets"]}
    if a.src not in vault:
        sys.exit(f"{a.src} is not in the vault")
    if a.like:
        like = next((e for e in spec["frames"] if e["id"] == a.like), None)
        if not like or like["src"] != a.src:
            sys.exit(f"--like {a.like}: no spec entry with source {a.src}")
        eye = json.loads(json.dumps(like["eye"]))
        for k in ("cx", "cy", "r"):
            if getattr(a, k) is not None:
                eye[k] = getattr(a, k)
    elif a.cx is None or a.cy is None or a.r is None:
        sys.exit("--cx, --cy and --r are required (or --like ns_XXXX to copy an entry's eye)")
    else:
        eye = dict(cx=a.cx, cy=a.cy, r=a.r)
    for k in ("ry", "rot", "glow", "spin", "dim"):
        v = getattr(a, k)
        if v is not None:
            eye[k] = v
    if a.tomoe is not None or not a.like:
        eye["tomoe"] = 3 if a.tomoe is None else a.tomoe
    if a.mask:
        eye["mask"] = a.mask
    if a.pattern:
        if a.pattern == "tomoe":
            eye.pop("pattern", None)
        else:
            eye["pattern"] = a.pattern
    eye.setdefault("glow", 0.0)
    old = next((e for e in spec["frames"] if e["src"] == a.src and not a.new and not e.get("dim_of") and edit_kind(e) == EDIT_NAME), None)
    if old:
        old["eye"] = eye
        if a.note:
            old["note"] = a.note
        eid = old["id"]
    else:
        eid = next_id(spec)
        spec["frames"].append(dict(src=a.src, id=eid, eye=eye, note=a.note or ""))
    save_spec(spec)
    print("spec:", eid, "<-", a.src, json.dumps(eye))
    print("next: python -m copycat.sharingan_edit build", eid, "&& python -m copycat.sharingan_edit sheet", eid)


def cmd_series(a):
    """dim series of base entries: one entry per step (same source and eye, `dim` set, `dim_of` = the base); re-running updates them."""
    spec = load_spec()
    steps = [float(x) for x in a.steps.split(",")] if a.steps else list(DIM_STEPS)
    for bid in a.ids:
        base = next((e for e in spec["frames"] if e["id"] == bid), None)
        if not base or base.get("dim_of"):
            sys.exit(f"{bid}: no base entry in {SPEC}")
        for st in steps:
            if st <= 0:
                continue                                  # dim 0 is the base frame itself
            eye = dict(base["eye"], dim=round(st, 3))
            old = next((e for e in spec["frames"] if e.get("dim_of") == bid and eye_dim(e["eye"]) == round(st, 3)), None)
            if old:
                old["eye"] = eye
                eid = old["id"]
            else:
                eid = next_id(spec, start=a.start)
                spec["frames"].append(dict(src=base["src"], id=eid, eye=eye, dim_of=bid,
                                           note=f"dim {st:g} of {bid}" + (f": {base['note']}" if base.get("note") else "")))
            print(bid, "dim", st, "->", eid)
    save_spec(spec)


def dim_series(spec=None):
    """{base id: {dim: id}} (dim 0.0 = the base) for every base that has a dim series."""
    spec = spec or load_spec()
    out = {}
    for e in spec["frames"]:
        if e.get("dim_of"):
            out.setdefault(e["dim_of"], {0.0: e["dim_of"]})[eye_dim(e["eye"])] = e["id"]
    return out


def dimsheet(ids=None, name="dim", per=4, tile=176):
    """per base: one row of eye zooms (dim 0 .. 1) above one row of full frames, labelled; reads the BUILT images."""
    spec = load_spec()
    series = dim_series(spec)
    by_id = {e["id"]: e for e in spec["frames"]}
    bases = [b for b in series if not ids or b in ids]
    REVIEW.mkdir(parents=True, exist_ok=True)
    blocks = []
    for b in bases:
        steps = sorted(series[b].items())
        q = by_id[b]["eye"]
        zs, fs = [], []
        for dv, eid in steps:
            im = np.asarray(Image.open(IMG_DIR / f"{eid}.jpg").convert("RGB"))
            H, W = im.shape[:2]
            half = int(max(q["r"], q.get("ry") or 0) * 2.4 + 6)
            x0 = int(np.clip(q["cx"] * W - half, 0, max(W - 2 * half, 0)))
            y0 = int(np.clip(q["cy"] * H - half, 0, max(H - 2 * half, 0)))
            z = cv2.resize(im[y0:y0 + 2 * half, x0:x0 + 2 * half], (tile, tile), interpolation=cv2.INTER_CUBIC)
            zs.append(_label(z.copy(), f"{eid} {dv:g}"))
            f = cv2.resize(im, (tile, int(tile * H / W)), interpolation=cv2.INTER_AREA)
            fs.append(f)
        fh = max(f.shape[0] for f in fs)
        fs = [np.pad(f, ((0, fh - f.shape[0]), (0, 0), (0, 0))) for f in fs]
        sep = lambda r: np.hstack([np.pad(c, ((0, 0), (0, 2), (0, 0))) for c in r])
        blocks.append(np.vstack([sep(zs), sep(fs), np.zeros((4, len(zs) * (tile + 2), 3), np.uint8)]))
    outs = []
    for i in range(0, len(blocks), per):
        ch = blocks[i:i + per]
        w = max(x.shape[1] for x in ch)
        sh = np.vstack([np.pad(x, ((0, 0), (0, w - x.shape[1]), (0, 0))) for x in ch])
        p = REVIEW / f"{name}_{i // per + 1:02d}.jpg"
        Image.fromarray(sh).save(p, quality=82)
        outs.append(p)
    print("dim sheets ->", REVIEW, len(outs))
    return outs


def main(argv=None):
    global SPEC
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--spec", default=argparse.SUPPRESS,
                        help="spec file or project id (default copycat/projects/naruto-sharingan-s1/sharingan_frames.json; Part 3: naruto-sharingan-p3-s1)")
    ap = argparse.ArgumentParser(prog="copycat.sharingan_edit", parents=[common])
    sp = ap.add_subparsers(dest="cmd", required=True)
    _add = sp.add_parser
    sp.add_parser = lambda *x, **k: _add(*x, parents=[common], **k)
    p = sp.add_parser("add")
    p.add_argument("src")
    p.add_argument("--cx", type=float, help="eye centre x as a fraction of the source image (required unless --like)")
    p.add_argument("--cy", type=float)
    p.add_argument("--r", type=float, help="iris radius in source pixels")
    p.add_argument("--ry", type=float)
    p.add_argument("--rot", type=float)
    p.add_argument("--tomoe", type=int)
    p.add_argument("--pattern", choices=list(PATTERNS), help="eye pattern (default tomoe); mangekyo_shisui = Shisui's four-bladed pinwheel")
    p.add_argument("--like", help="copy the eye measurements of this spec entry (same source); use with --new for a second pattern")
    p.add_argument("--glow", type=float)
    p.add_argument("--spin", type=float)
    p.add_argument("--dim", type=float, help="0..1: the Izanagi dimming (0 = full Sharingan, 1 = blind white-grey iris)")
    p.add_argument("--mask", choices=["ellipse", "blue"], help="force the iris classification (default: blue, ellipse fallback when too little blue)")
    p.add_argument("--note")
    p.add_argument("--new", action="store_true", help="a second edit of the same source (different eye / crop)")
    p.set_defaults(fn=cmd_add)
    p = sp.add_parser("build")
    p.add_argument("ids", nargs="*")
    p.add_argument("--out")
    p.set_defaults(fn=lambda a: build(set(a.ids) or None, a.out))
    p = sp.add_parser("sheet")
    p.add_argument("ids", nargs="*")
    p.add_argument("--name", default="sheet", help="file name prefix: <name>_NN.jpg (keeps other sheets)")
    p.add_argument("--per", type=int, default=6, help="rows per sheet")
    p.set_defaults(fn=lambda a: sheet(set(a.ids) or None, a.per, a.name))
    p = sp.add_parser("catalogue", help="build/copycat/naruto-sharingan/eye_review/catalogue.jpg: every usable entry, labelled with its pattern")
    p.add_argument("--out")
    p.set_defaults(fn=lambda a: catalogue(a.out))
    p = sp.add_parser("detect")
    p.add_argument("src")
    p.add_argument("--out")
    def _detect(a):
        im, c = detect(a.src)
        for i, d in enumerate(c):
            print(i, json.dumps(d))
        if a.out:
            v = im.copy()
            for i, d in enumerate(c):
                cv2.circle(v, (int(d["cx"] * v.shape[1]), int(d["cy"] * v.shape[0])), int(max(6, d["r"] * 2)), (0, 255, 0), 1)
                cv2.putText(v, str(i), (int(d["cx"] * v.shape[1]) + 6, int(d["cy"] * v.shape[0]) - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
            Image.fromarray(v).save(a.out)
    p.set_defaults(fn=_detect)
    p = sp.add_parser("snap", help="refine the centre / radius of spec entries to the detected iris (writes the spec)")
    p.add_argument("ids", nargs="+")
    def _snap(a):
        spec = load_spec()
        for e in spec["frames"]:
            if e["id"] in a.ids:
                old = dict(e["eye"])
                e["eye"] = snap(e)
                print(e["id"], old["cx"], old["cy"], old["r"], "->", e["eye"]["cx"], e["eye"]["cy"], e["eye"]["r"])
        save_spec(spec)
    p.set_defaults(fn=_snap)
    p = sp.add_parser("list")
    p.set_defaults(fn=lambda a: [print(e["id"], e["src"], edit_kind(e), len(focus_eyes(e)), "eye(s) r=%s" % focus_eyes(e)[0]["r"], pattern_name(focus_eyes(e)[0]),
                                       "dim=%g" % eye_dim(focus_eyes(e)[0]), e.get("note", "")) for e in load_spec()["frames"]])
    p = sp.add_parser("series", help="dim series (Izanagi) of base entries: one new entry per step, dim 0 = the base itself")
    p.add_argument("ids", nargs="+")
    p.add_argument("--steps", help="comma list (default %s)" % ",".join(f"{x:g}" for x in DIM_STEPS))
    p.add_argument("--start", type=int, help="first id number to try for new entries")
    p.set_defaults(fn=cmd_series)
    p = sp.add_parser("dimsheet", help="eye_review/<name>_NN.jpg: per base, the dim steps side by side (zoom + full frame); build first")
    p.add_argument("ids", nargs="*")
    p.add_argument("--name", default="dim")
    p.add_argument("--per", type=int, default=4)
    p.set_defaults(fn=lambda a: dimsheet(set(a.ids) or None, a.name, a.per))
    a = ap.parse_args(argv)
    if getattr(a, "spec", None):
        SPEC = resolve_spec(a.spec)
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
