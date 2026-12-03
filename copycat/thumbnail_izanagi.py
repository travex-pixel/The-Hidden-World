"""Thumbnails for Film B, "What If Naruto Had 1,000 IZANAGI? (He Can't Die)" (Part 3).

    python -m copycat.thumbnail_izanagi [a|b|c ...]
        ->  releases/copycat/naruto-sharingan-part3/thumbnail_{a,b,c}.png/.jpg + thumbnails_sheet.jpg

Every picture element is a real vault still or an edit of one: Shisui's Sharingan in Naruto's LEFT eye (the viewer's right) is
painted by the film's own eye edit (copycat.sharingan_edit.render_eye, the ns_02xx library entries, re-rendered here on a 2x
upscale of the source so the tomoe stay sharp at thumbnail size; `dim` is the Izanagi price, red -> blind white).  The blood-red
"IZANAGI LEFT" plate is the film's own count-down odometer (copycat.scoreboard, style "blood", mode "down").

    A  (B1) "1 LEFT": Naruto at fifteen, fury and tears, gritted teeth (ns_0207 = nr_2463), the Sharingan cracking: one half
       still red and lit, the other half already blind white; the plate at 1.
    B  (B2) "COPIED.": Danzo behind his arm of stolen Sharingan (nr_2358, real frame), against Naruto's smirk with Shisui's
       eye lit (ns_0201 = nr_1183, the 4K source); the plate at 1,000, where the count starts.
    C  (B3) "DIED 999 TIMES": Naruto bandaged and battered, laughing (nr_2860), the plate at 1.
"""
from __future__ import annotations

import math

import cv2
import numpy as np

from . import sharingan_edit as SE
from . import thumbnail as T
from .thumbnail_10000y import (blur, disc, eye_glow, frame, glow_at, hue_mask, lum, radial, rays, rgbf, screen, text_block,
                               to_img, vignette)
from .thumbnail_100000y import badge, fade_edge, gmap, grade, matte, over, put, rim, run, src

ROOT = T.ROOT
W, H = T.W, T.H
T.FRANCHISE = "naruto"
OUT = ROOT / "releases/copycat/naruto-sharingan-part3"

YELLOW = (255, 214, 28)
WHITE = (255, 255, 255)
RED = (235, 20, 26)
BLOOD = (150, 0, 10)
USED = {}


def blood_badge(img, n=1, pos=(26, 22), scale=0.86):
    return badge(img, pos, scale, dict(start_years=n, style="blood", mode="down", moment_years=None, label="IZANAGI LEFT"))


# ------------------------------------------------------------------------------------------------ eye edits
def upscale(rgb, k=2):
    up = cv2.resize(rgb, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    up = cv2.bilateralFilter(up, 7, 18, 4).astype(np.float32)
    up = up + 0.6 * (up - cv2.GaussianBlur(up, (0, 0), 1.6))
    return np.clip(up, 0, 255).astype(np.uint8)


def eye_edit(vid, eye, k=2, dim=0.0, seed=7):
    """The library's eye edit re-rendered on a k-times upscale of the source (uint8 RGB, k x source size)."""
    up = upscale(src(vid), k)
    e = dict(eye, r=eye["r"] * k, ry=(eye.get("ry") or eye["r"] * 1.15) * k, dim=dim, glow=0.0)
    out, _ = SE.render_eye(up, e, seed)
    return out


def crack_mask(cx, cy, r, shape, seed=3, angle=-35.0, offset=0.0):
    """(half, lines): `half` = the side of a jagged crack through the iris that has gone blind; `lines` = the crack and its
    branches (thin, anti-aliased), drawn at 4x and box-filtered."""
    ss = 4
    h, w = shape
    rng = np.random.default_rng(seed)
    a = math.radians(angle)
    d = np.array([math.cos(a), math.sin(a)])
    nrm = np.array([-d[1], d[0]])
    pts = []
    for t in np.linspace(-1.5, 1.5, 15):
        j = rng.uniform(-0.14, 0.14) * r
        p = np.array([cx, cy]) + d * t * r + nrm * (j + offset * r)
        pts.append(p)
    pts = np.array(pts)
    half = np.zeros((h * ss, w * ss), np.uint8)
    poly = np.vstack([pts, [pts[-1] + nrm * 4 * r], [pts[0] + nrm * 4 * r]])
    cv2.fillPoly(half, [np.int32(poly * ss)], 255)
    lines = np.zeros_like(half)
    cv2.polylines(lines, [np.int32(pts * ss)], False, 255, max(1, int(0.09 * r * ss)), cv2.LINE_AA)
    for i in rng.choice(range(3, 12), 5, replace=False):                     # branches
        p = pts[i].copy()
        ang = a + rng.choice([-1, 1]) * rng.uniform(0.6, 1.3)
        seg = [p]
        for _ in range(4):
            ang += rng.uniform(-0.4, 0.4)
            p = p + np.array([math.cos(ang), math.sin(ang)]) * r * rng.uniform(0.1, 0.2)
            seg.append(p)
        cv2.polylines(lines, [np.int32(np.array(seg) * ss)], False, 255, max(1, int(0.035 * r * ss)), cv2.LINE_AA)
    half = cv2.resize(half, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    lines = cv2.resize(lines, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return half, lines


# ------------------------------------------------------------------------------------------------ A: 1 LEFT
EYE_2463 = dict(cx=0.468, cy=0.4265, r=37.0, ry=40.0, tomoe=3, mask="ellipse")      # ns_0207 (sharingan_frames.json)


def thumb_a(P=None):
    P = dict(dict(ex=860, ey=300, s=2.15, crack=1.0, angle=-50.0, offset=0.12, words="1 LEFT", focus=0.55), **(P or {}))
    USED["a"] = ["ns_0207 (nr_2463 + Shisui's eye; re-rendered, half dim 1.0 + crack)", "blood badge"]
    k = 2
    red = eye_edit("nr_2463", EYE_2463, k, 0.0)
    blind = eye_edit("nr_2463", EYE_2463, k, 1.0)
    h, w = red.shape[:2]
    cx, cy, r = EYE_2463["cx"] * w, EYE_2463["cy"] * h, EYE_2463["r"] * k
    half, lines = crack_mask(cx, cy, r, (h, w), angle=P["angle"], offset=P["offset"])
    iris = blur(disc(cx, cy, r * 1.15, (h, w)), 1.5)
    hm = (half * iris * P["crack"])[..., None]
    img = red.astype(np.float32) * (1 - hm) + blind.astype(np.float32) * hm
    img = np.clip(img, 0, 255).astype(np.uint8)
    s = P["s"] / k
    out = np.float32(cv2.warpAffine(img, np.float32([[s, 0, P["ex"] - cx * s], [0, s, P["ey"] - cy * s]]), (W, H),
                                    flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)) / 255
    Xp, Yp = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    M = np.float32([[s, 0, P["ex"] - cx * s], [0, s, P["ey"] - cy * s]])
    warp = lambda m: cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_LINEAR)
    iris_c = warp(iris)
    half_c = warp(half) * iris_c * P["crack"]
    lines_c = warp(lines) * warp(blur(disc(cx, cy, r * 1.25, (h, w)), 3.0))
    # grade: the gloom frame goes cold blue-black; the red half is the only hot colour, the blind half a milky white
    cold = gmap(out, [[0, 2, 6], [4, 16, 28], [22, 56, 76], [110, 150, 168], [225, 240, 245]])
    redp = out.copy()                                                                    # the painted iris, pattern intact
    rmask = np.clip(iris_c * (1 - half_c), 0, 1)
    out = cold * (1 - rmask[..., None]) + redp * rmask[..., None]
    out = out * ((1 - P["focus"]) + P["focus"] * radial(P["ex"] - 40, P["ey"] + 20, 520, 300))[..., None]
    blind_c = np.clip(cold * 1.08 + 0.04, 0, 1) * rgbf((238, 242, 255))                         # the blind half: milky, its own shading
    out = out * (1 - half_c[..., None]) + blind_c * half_c[..., None]
    hot = rmask * hue_mask(redp, 170, 10, smin=90, vmin=50)
    out = eye_glow(out, hot, RED, bloom=2.4, core=0.1)
    out = screen(out, (blur(rmask, 40) * 1.2)[..., None] * rgbf((255, 20, 20)) * 0.6)                  # wide halo: reads at 160 px
    out = screen(out, (radial(P["ex"], P["ey"] + 30, 260, 200) * 0.25)[..., None] * rgbf((255, 30, 20)))   # red light on the face
    out = screen(out, (blur(half_c, 8) * 0.4)[..., None] * rgbf((190, 210, 255)))
    sharp = np.clip(redp + 1.4 * (redp - blur(redp, 2.2)), 0, 1)                                     # tomoe and pupil crisp again
    l = lum(sharp)[..., None]
    patt = np.clip(sharp * rgbf((255, 150, 150)) * 1.9 * T.smooth((l - 0.03) / 0.12) + sharp * 0.2, 0, 1)    # red lifted, ink kept
    k3 = (blur(rmask, 0.8) * 0.92)[..., None]
    out = out * (1 - k3) + patt * k3                                                                   # pattern back over the bloom
    out = screen(out, (blur(lines_c, 3.0) * 0.45)[..., None] * rgbf((255, 30, 20)))
    out = out * (1 - lines_c[..., None]) + rgbf((10, 0, 2)) * lines_c[..., None]
    pool = T.smooth(1 - Xp / 560) * T.smooth((Yp - 300) / 220)
    out = out * (1 - 0.65 * pool[..., None])
    out = vignette(out, 0.4)
    im = to_img(out)
    text_block(im, [(P["words"], WHITE, 250, 560, (190, 0, 10))], (28, 700), angle=-3, gap=-60, stroke=14, ref="bl")
    blood_badge(im, 1)
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ B: COPIED
EYE_2342 = dict(cx=0.5875, cy=0.475, r=23.0, ry=25.0, tomoe=3)          # ns_0203 (sharingan_frames.json): nr_2342, 1280x720
EYES_2342 = ((515, 345), (752, 342))
ARM_2358 = ((330, 885, 82), (665, 795, 82), (1040, 820, 82), (1430, 565, 82))   # Danzo's four open Sharingan (nr_2358, real)


EYE_1183 = dict(cx=0.5836, cy=0.4065, r=75.0, ry=86.0, tomoe=3)          # ns_0201 (sharingan_frames.json): nr_1183, 3834x2150
EYES_1183 = ((1616, 877), (2237, 874))


def thumb_b(P=None):
    P = dict(dict(dx=300, dy=330, ds=0.55, nx=935, ny=300, ns=0.5, sx=600, slope=-0.16, count=1000, words="COPIED."), **(P or {}))
    USED["b"] = ["nr_2358 (Danzo's arm of Sharingan, real)", "ns_0201 (nr_1183 + Shisui's eye, re-rendered)", "blood badge"]
    Xp, Yp = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    # left: Danzo behind his arm of stolen eyes; red-black, the eyes the only light
    D = frame("nr_2358", (880, 600), (P["dx"], P["dy"]), P["ds"])
    em = np.zeros((H, W), np.float32)
    for x, y, r in ARM_2358:
        em = np.maximum(em, disc(P["dx"] + (x - 880) * P["ds"], P["dy"] + (y - 600) * P["ds"], r * P["ds"], (H, W)))
    em = blur(em, 1.0)
    dark = gmap(D, [[0, 0, 0], [8, 1, 3], [30, 6, 10], [84, 36, 40], [150, 110, 110]])
    hot = np.clip(D * rgbf((255, 60, 60)) * 1.6, 0, 1)                                               # red lifted, tomoe stay black
    L = dark * (1 - em[..., None]) + hot * em[..., None]
    L = L * (0.45 + 0.55 * radial(P["dx"] + 80, P["dy"] - 40, 520, 360))[..., None]
    pre = L.copy()
    L = eye_glow(L, em * hue_mask(D, 170, 10, smin=80, vmin=60), RED, bloom=1.0, core=0.1)
    k3 = (em * 0.85)[..., None]
    L = L * (1 - k3) + pre * k3
    # right: Naruto with Shisui's eye, the smirk of a boy who just watched the trick ten times
    nimg = eye_edit("nr_1183", EYE_1183, 1, 0.0).astype(np.float32) / 255
    mid = ((EYES_1183[0][0] + EYES_1183[1][0]) / 2, (EYES_1183[0][1] + EYES_1183[1][1]) / 2)
    s = P["ns"]
    R = np.float32(cv2.warpAffine(nimg, np.float32([[s, 0, P["nx"] - mid[0] * s], [0, s, P["ny"] - mid[1] * s]]), (W, H),
                                  flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE))
    R = grade(R, 1.12, 1.15)
    R = R * (0.5 + 0.5 * radial(P["nx"] + 40, P["ny"] + 60, 420, 380))[..., None] * rgbf((255, 238, 232))
    ex, ey = P["nx"] + (EYES_1183[1][0] - mid[0]) * s, P["ny"] + (EYES_1183[1][1] - mid[1]) * s
    er = EYE_1183["r"] * s
    pre = R.copy()
    nm = disc(ex, ey, er * 1.05, (H, W)) * hue_mask(R, 170, 10, smin=90, vmin=50)
    R = eye_glow(R, nm, RED, bloom=1.4, core=0.1)
    R = screen(R, (radial(ex, ey + 20, 170, 140) * 0.3)[..., None] * rgbf((255, 30, 20)))
    k3 = (blur(disc(ex, ey, er * 0.98, (H, W)), 0.8) * 0.85)[..., None]
    R = R * (1 - k3) + pre * k3
    sx = P["sx"] + P["slope"] * (Yp - H / 2)
    m = T.smooth((Xp - sx) / 3.0 * 0.5 + 0.5)
    out = L * (1 - m[..., None]) + R * m[..., None]
    band = np.exp(-(((Xp - sx) / 3.5) ** 6)).astype(np.float32)
    out = screen(out, blur(band, 18)[..., None] * rgbf((255, 30, 20)) * 1.4)
    fl = T.smooth((Yp - 440) / 160) * (1 - m)
    out = out * (1 - 0.6 * fl[..., None])
    out = vignette(out, 0.33)
    out = out * (1 - band[..., None]) + band[..., None] * rgbf((255, 220, 210))
    im = to_img(out)
    text_block(im, [(P["words"], WHITE, 200, 600, (190, 0, 10))], (24, 704), angle=-3, gap=-60, stroke=14, ref="bl")
    blood_badge(im, P["count"])
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ C: DIED 999 TIMES
FACE_2860 = (880, 520)                            # nr_2860: Naruto bandaged, laughing (centre of the face, source px)


def thumb_c(P=None):
    P = dict(dict(fx=905, fy=330, fs=0.74, echo=3, words=(("DIED", 130), ("999 TIMES", 175))), **(P or {}))
    USED["c"] = ["nr_2860 (Naruto bandaged, laughing; haze levelled out)", "blood badge"]
    Xp, Yp = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    # background: blood-red void, light bursting from behind his head
    out = np.zeros((H, W, 3), np.float32) + rgbf((24, 0, 4))
    out = glow_at(out, P["fx"], P["fy"] - 40, 600, (200, 10, 20), 0.9, ry=420)
    out = rays(out, (P["fx"], P["fy"] - 60), (255, 70, 50), 0.35, n=48, seed=4, r0=200, width=0.035)
    # the real frame, its flashback haze levelled out (black point up), cut out
    rgb, a = matte("nr_2860")
    lo = np.percentile(rgb.reshape(-1, 3), 1.0, axis=0)
    rgb = np.clip((rgb - lo * 0.92) / (1 - lo * 0.92), 0, 1) ** 1.15
    rgb = grade(rgb, 1.15, 1.35)
    rgb = np.clip(rgb + 0.8 * (rgb - blur(rgb, 2.0)), 0, 1)                                          # the soft flashback frame, crisper
    a = fade_edge(a, 900, 1080, axis=0)
    # echoes: the deaths he walked back from (the same cut-out, red, offset and fading)
    for i in range(P["echo"], 0, -1):
        dx, sc = -70 * i, 1 + 0.06 * i
        ec, ea = put(rgb, a, FACE_2860, (P["fx"] + dx, P["fy"] - 8 * i), P["fs"] * sc)
        g = gmap(ec, [[30, 0, 6], [150, 8, 18], [255, 90, 70]])
        out = over(out, g, ea * (0.75 / i ** 0.7))
        out = rim(out, ea, -4, 0, (255, 80, 60), 0.8 / i)
    col, al = put(rgb, a, FACE_2860, (P["fx"], P["fy"]), P["fs"])
    out = T.drop_shadow(out, al, 0.8, (-14, 10), 24)
    out = over(out, col, al)
    out = rim(out, al, -6, -2, (255, 60, 40), 1.4)
    pool = T.smooth(1 - Xp / 560) * T.smooth((Yp - 280) / 220)
    out = out * (1 - 0.5 * pool[..., None])
    out = vignette(out, 0.35)
    im = to_img(out)
    (w1, s1), (w2, s2) = P["words"]
    text_block(im, [(w1, WHITE, s1, 520, (190, 0, 10)), (w2, YELLOW, s2, 560, (190, 0, 10))], (28, 704), angle=-3, gap=-58,
               stroke=14, ref="bl")
    blood_badge(im, 1)
    return im.convert("RGB")


BUILDERS = {"a": thumb_a, "b": thumb_b, "c": thumb_c}


def main(argv=None):
    run(BUILDERS, OUT, USED, argv)


if __name__ == "__main__":
    main()
