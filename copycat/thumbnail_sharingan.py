"""Thumbnails for "What If Naruto Had 1,000 SHARINGAN?" (part 1).

    python -m copycat.thumbnail_sharingan   ->  releases/copycat/naruto-sharingan-part1/thumbnail_{a,b,c}.png/.jpg + thumbnails_sheet.jpg

Every picture is a real vault still (or the Sharingan-in-his-left-eye edit of one, ``ns_*`` / ``copycat.sharingan_edit``);
we only crop, cut out, grade, glow and composite.  Scratch goes to build/copycat/naruto-sharingan/thumb/.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import sharingan_edit as SE
from . import thumbnail as T
from .fonts import font

ROOT = T.ROOT
W, H = T.W, T.H
T.FRANCHISE = "naruto"
OUT = ROOT / "releases/copycat/naruto-sharingan-part1"
SCRATCH = ROOT / "build/copycat/naruto-sharingan/thumb"

YELLOW = (255, 214, 28)
WHITE = (255, 255, 255)
RED = (235, 22, 30)
HOT = (255, 70, 50)
GOLD = (255, 205, 72)
USED = {}


# ------------------------------------------------------------------------------------------------ small helpers
def rgbf(c):
    return np.array(c, np.float32) / 255


def to_img(out):
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).convert("RGBA")


def screen(a, b):
    return 1 - (1 - a) * (1 - np.clip(b, 0, 1))


def blur(a, r):
    return cv2.GaussianBlur(a, (0, 0), r)


def vignette(out, strength=0.55):
    X, Y = T.grid()
    v = 1 - strength * T.smooth(np.sqrt(((X - 0.5) * 1.1) ** 2 + ((Y - 0.5) * 1.25) ** 2) * 1.3 - 0.3)
    return out * v[..., None]


def radial(cx, cy, rx, ry=None):
    ry = ry or rx
    X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    return np.exp(-(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2))


def glow_at(out, cx, cy, rx, color, gain, ry=None):
    return screen(out, radial(cx, cy, rx, ry)[..., None] * rgbf(color) * gain)


def rays(out, center, color, gain, n=40, seed=3, r0=120):
    X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    ang = np.arctan2(Y - center[1], X - center[0])
    rng = np.random.default_rng(seed)
    m = np.zeros((H, W), np.float32)
    for i in range(n):
        a0 = 2 * np.pi * i / n + rng.uniform(0, 0.12)
        d = np.abs(((ang - a0 + np.pi) % (2 * np.pi)) - np.pi)
        m = np.maximum(m, (d < 0.028 * rng.uniform(0.35, 1.0)).astype(np.float32) * rng.uniform(0.4, 1))
    rr = np.hypot(X - center[0], Y - center[1])
    m = blur(m * T.smooth((rr - r0) / 200) * (1 - 0.5 * T.smooth(rr / 1100)), 1.2)
    return screen(out, m[..., None] * rgbf(color) * gain)


# ------------------------------------------------------------------------------------------------ cut-outs
def _clean(img, a, zone_px=90, yclip=420):
    """Strip leftover background colour (teal / grey-blue / pale) near the silhouette, keep the biggest blob, soft hard-edge."""
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    Hh, S, V = hsv[..., 0].astype(int), hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    dist = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    teal = (Hh >= 62) & (Hh <= 104) & (S > 22) & (V > 80)
    grey = (S < 45) & (V > 110) & (V < 215) & (Hh >= 70) & (Hh <= 115)
    kill = (dist < zone_px) & (teal | grey)
    kill = cv2.dilate(kill.astype(np.uint8), np.ones((3, 3))) > 0
    m = ((a > 0.5) & ~kill).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 1:
        m = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    m = cv2.erode(m, np.ones((3, 3)))
    al = blur(m.astype(np.float32), 1.1)
    return np.clip((al - 0.5) * 2 + 0.5, 0, 1)


# Naruto, ns_0004 (frontal, determined, one blue + one red eye); polygon traced on the real outline (source px, 1920x1080)
POLY_0004 = [(548, 190), (452, 194), (565, 76), (500, 0), (1500, 0), (1543, 15), (1450, 88), (1515, 198), (1428, 192), (1424, 250), (1428, 300),
             (1455, 303), (1470, 330), (1470, 380), (1455, 440), (1430, 520), (1405, 590), (1385, 640), (1400, 720), (1407, 772), (1450, 800),
             (1490, 820), (1503, 860), (1503, 935), (1600, 990), (1700, 1080), (380, 1080), (430, 1000), (490, 950), (490, 880), (505, 830),
             (545, 812), (580, 805), (578, 795), (560, 740), (582, 650), (565, 590), (520, 560), (497, 500), (493, 440), (498, 380), (505, 340),
             (545, 345), (542, 300), (545, 250)]
# Naruto, ns_0024 (frontal, calm smile): the clone template
POLY_0024 = [(273, 133), (367, 20), (487, 7), (1013, 0), (1067, 67), (1173, 157), (1073, 253), (1013, 317), (1003, 400), (1024, 440), (1016, 560),
             (993, 607), (967, 660), (987, 667), (1033, 673), (1073, 747), (1101, 867), (1127, 900), (1200, 960), (1200, 1076), (240, 1076),
             (387, 920), (400, 800), (460, 700), (437, 627), (429, 453), (440, 400), (400, 347), (315, 309), (353, 240)]
EYE_0004 = (1205.9, 465.5, 45.0)            # cx, cy, r of the painted iris (sharingan_frames.json)
EYE_0024 = (846.7, 432.0, 24.0)

_CUT = {}


def cut(vid, poly, band, clean=True):
    if vid not in _CUT:
        img, a = T.cutout_alpha(vid, poly, band)
        _CUT[vid] = (img, _clean(img, a) if clean else a)
    return _CUT[vid]


def hero_alpha_0004():
    img, a = cut("ns_0004", POLY_0004, 14, clean=False)
    return img, a


def place(img, a, src_pt, dst, scale, flip=False):
    return T.warp_rgba(img, a, src_pt, dst, scale, 0, flip)


def sticker(canvas, col, al, rim=WHITE, rim_w=6, glow=None, glow_r=30, glow_gain=0.8):
    return T.sticker(canvas, col, al, rim, rim_w, glow, glow_r, glow_gain)


# ------------------------------------------------------------------------------------------------ the eye
def red_mask(col, center, rad):
    """Pixels of the painted iris near `center` (float mask)."""
    hsv = cv2.cvtColor((np.clip(col, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = (((h <= 9) | (h >= 168)) & (s > 120) & (v > 90)).astype(np.float32)
    X, Y = np.meshgrid(np.arange(col.shape[1], dtype=np.float32), np.arange(col.shape[0], dtype=np.float32))
    m *= (np.hypot(X - center[0], Y - center[1]) < rad).astype(np.float32)
    return blur(m, 0.8)


def eye_light(out, al, eye, r, spill=0.5, bloom=1.0, dim=0.62, dim_r=8.0):
    """Make the red eye the brightest thing: darken the face away from it, bloom the iris, spill red light on the skin around it."""
    cx, cy = eye
    d2 = radial(cx, cy, dim_r * r)
    a3 = al[..., None]
    out = out * (1 - a3 * (1 - (dim + (1 - dim) * d2[..., None])))               # face falls off away from the eye
    iris = red_mask(out, eye, r * 1.6)
    # skin spill: warm red light thrown from the eye, strongest on the cheek below it
    sp = radial(cx - 0.1 * r, cy + 2.2 * r, 3.6 * r, 4.2 * r) * 0.85 + radial(cx, cy, 2.0 * r) * 0.6
    out = screen(out, (sp * al)[..., None] * rgbf((255, 55, 35)) * spill * 0.55)
    # iris: saturated hot red with a bright core (glows are red-channel only, so it never washes out to pink)
    ir = iris[..., None]
    out = np.clip(out * (1 - ir * np.array([0.0, 0.3, 0.3], np.float32)) + ir * np.array([0.12, 0.0, 0.0], np.float32), 0, 1)
    out = screen(out, (blur(iris, r * 0.5) * 0.9)[..., None] * rgbf((255, 20, 25)) * bloom)
    out = screen(out, (blur(iris, r * 1.4) * 1.0)[..., None] * rgbf((255, 10, 15)) * 0.85 * bloom)
    out = screen(out, (blur(iris, r * 3.4) * 1.0)[..., None] * rgbf((230, 0, 10)) * 0.7 * bloom)
    return out


# ------------------------------------------------------------------------------------------------ type + badge
def text_block(img, lines, anchor, angle=-2, gap=-70, stroke=12, align="left", ref="tl"):
    """lines: [(text, fill, size, maxw, glow)].  anchor = canvas (x, y) of the block's top-left (ref 'tl'), top-right ('tr') or centre ('c')."""
    spec = [[t, f, s, mw, gl, align] for t, f, s, mw, gl in lines]
    lay = T.text_layer(spec, (W / 2, H / 2), angle, gap, stroke)
    bb = lay.getchannel("A").point(lambda v: 255 if v > 90 else 0).getbbox()
    if ref == "tl":
        dx, dy = anchor[0] - bb[0], anchor[1] - bb[1]
    elif ref == "tr":
        dx, dy = anchor[0] - bb[2], anchor[1] - bb[1]
    elif ref == "bl":
        dx, dy = anchor[0] - bb[0], anchor[1] - bb[3]
    elif ref == "br":
        dx, dy = anchor[0] - bb[2], anchor[1] - bb[3]
    else:
        dx, dy = anchor[0] - (bb[0] + bb[2]) / 2, anchor[1] - (bb[1] + bb[3]) / 2
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    full.alpha_composite(lay, (int(dx), int(dy)))
    img.alpha_composite(full)
    return (bb[0] + dx, bb[1] + dy, bb[2] + dx, bb[3] + dy)


def badge(img, digits, pos, scale=1.0, label="JUTSU COPIED"):
    """The film's 'JUTSU COPIED' odometer plate (look of copycat/scoreboard.py: dark plate, orange keyline, drum tiles)."""
    ORANGE = (255, 122, 26)
    pw, ph = int(292 * scale), int(128 * scale)
    pad = 40
    lay = Image.new("RGBA", (pw + 2 * pad, ph + 2 * pad), (0, 0, 0, 0))
    g = Image.new("L", lay.size, 0)
    ImageDraw.Draw(g).rounded_rectangle((pad, pad, pad + pw, pad + ph), 18, fill=255)
    gl = Image.new("RGBA", lay.size, ORANGE + (0,))
    gl.putalpha(g.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.9)))
    lay = Image.alpha_composite(lay, gl)
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle((pad, pad, pad + pw, pad + ph), 18, fill=(14, 10, 8, 245), outline=ORANGE, width=max(2, int(4 * scale)))
    d.text((pad + pw / 2, pad + 7 * scale), label, font=font("bebas", 31 * scale), fill=(255, 200, 150), anchor="mt")
    syms = list(digits)
    tw, th, gap, cw = 44 * scale, 78 * scale, 4 * scale, 17 * scale
    total = sum(cw if s == "," else tw for s in syms) + gap * (len(syms) - 1)
    x = pad + (pw - total) / 2
    y = pad + 40 * scale
    df = font("anton", 72 * scale)
    for s in syms:
        if s == ",":
            d.text((x + cw / 2, y + th - 8 * scale), ",", font=df, fill=GOLD, anchor="mb")
            x += cw + gap
            continue
        d.rounded_rectangle((x, y, x + tw, y + th), 8, fill=(34, 26, 20, 255), outline=(90, 62, 30, 255), width=2)
        d.text((x + tw / 2, y + th / 2 + 3 * scale), s, font=df, fill=(255, 232, 140), anchor="mm")
        d.line((x + 3, y + th / 2, x + tw - 3, y + th / 2), fill=(0, 0, 0, 160), width=2)
        x += tw + gap
    img.alpha_composite(lay, (int(pos[0] - pad), int(pos[1] - pad)))


# ------------------------------------------------------------------------------------------------ clone wall (A)
_HEAD = {}


def clone_head():
    """The ns_0024 head + collar (calm smile, Sharingan in the left eye) as RGBA premultiplied + iris mask, tight crop."""
    if not _HEAD:
        img, a = cut("ns_0024", POLY_0024, 30)
        ys, xs = np.where(a > 0.5)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        img, a = img[y0:y1, x0:x1], a[y0:y1, x0:x1]
        eye = (EYE_0024[0] - x0, EYE_0024[1] - y0)
        m = red_mask(img.astype(np.float32) / 255, eye, EYE_0024[2] * 1.7)
        _HEAD.update(img=img, a=a, eye=eye, red=m)
    return _HEAD


def clone_wall(seed=5, dark=1.0):
    """Rows of the same real Naruto head, near-silhouette, each with its red left eye lit (a shadow-clone wall)."""
    hd = clone_head()
    img, a, red = hd["img"], hd["a"], hd["red"]
    lum = np.clip(img.astype(np.float32) / 255 @ np.float32([0.3, 0.55, 0.15]), 0, 1)
    sil = T.gradient_map(np.dstack([lum] * 3), [[7, 9, 18], [17, 24, 44], [36, 50, 80], [70, 92, 128]])
    rgba4 = np.dstack([sil * a[..., None], a]).astype(np.float32)
    rng = np.random.default_rng(seed)
    canvas = np.zeros((H, W, 3), np.float32) + rgbf((7, 9, 16))
    # soft ember light low down, so the wall reads as a crowd in front of a hot sky
    canvas = glow_at(canvas, W * 0.55, H * 1.0, 700, (90, 10, 14), 0.8, ry=420)
    glints = np.zeros((H, W), np.float32)
    rows = 7
    for k in range(rows):
        t = k / (rows - 1)
        s = 0.17 + 0.11 * t                              # far rows small, near rows bigger
        eye_y = 50 + 690 * (t ** 1.1) * 0.93
        step = hd["img"].shape[1] * s * 0.72
        x = -rng.uniform(0, step) + (step / 2 if k % 2 else 0)
        while x < W + step:
            sj = s * rng.uniform(0.93, 1.07)
            ew, eh = int(img.shape[1] * sj), int(img.shape[0] * sj)
            ex, ey = hd["eye"][0] * sj, hd["eye"][1] * sj
            sm = np.dstack([cv2.resize(rgba4, (ew, eh), interpolation=cv2.INTER_AREA), cv2.resize(red, (ew, eh), interpolation=cv2.INTER_AREA)])
            px, py = int(round(x - ex)), int(round(eye_y + rng.uniform(-6, 6) - ey))
            x0, y0 = max(px, 0), max(py, 0)
            x1, y1 = min(px + ew, W), min(py + eh, H)
            if x1 > x0 and y1 > y0:
                c = sm[y0 - py:y1 - py, x0 - px:x1 - px]
                al = np.clip(c[..., 3], 0, 1)[..., None]
                shade = (0.55 + 0.45 * t) * rng.uniform(0.8, 1.15) * dark
                canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1 - al) + c[..., :3] / np.maximum(al, 1e-3) * shade * al
                gm = c[..., 4] * al[..., 0]
                glints[y0:y1, x0:x1] = glints[y0:y1, x0:x1] * (1 - al[..., 0]) + gm
            x += step * rng.uniform(0.92, 1.12)
    g1 = blur(glints, 1.3)
    g2 = blur(glints, 5.5)
    g3 = blur(glints, 14)
    canvas = screen(canvas, np.clip(glints, 0, 1)[..., None] * rgbf((255, 70, 55)) * 1.0)
    canvas = screen(canvas, (g1 * 1.8)[..., None] * rgbf((255, 40, 35)))
    canvas = screen(canvas, (g2 * 4.2)[..., None] * rgbf((235, 20, 25)) * 0.9)
    canvas = screen(canvas, (g3 * 3.2)[..., None] * rgbf((150, 10, 18)) * 0.8)
    return canvas


# ---------------------------------------------------------------------------------------------------- A
def thumb_a():
    USED["a"] = ["ns_0004 (nr_1187)", "ns_0024 (nr_0389)"]
    X, Y = T.grid()
    out = clone_wall()
    # dark pool behind the type (left / bottom-left) so the type stays readable over the crowd
    pool = T.smooth(1 - X / 0.62)[..., None] * T.smooth((Y - 0.25) / 0.5)[..., None]
    out = out * (1 - 0.7 * pool)
    # hero
    img, a = hero_alpha_0004()
    s = 0.68
    eye_dst = (1036, 314)
    col, al = place(img, a, EYE_0004[:2], eye_dst, s)
    col = T.grade((col * 255).astype(np.uint8), 1.1, 1.12)
    hero_r = EYE_0004[2] * s
    # red haze behind the head, then the cut-out with a hard rim
    out = glow_at(out, eye_dst[0] - 60, eye_dst[1] + 120, 420, (160, 10, 20), 0.75, ry=420)
    out = sticker(out, col, al, rim=(255, 236, 228), rim_w=5, glow=(225, 20, 30), glow_r=36, glow_gain=0.9)
    out = eye_light(out, al, eye_dst, hero_r, spill=1.0, dim=0.4, dim_r=9.5)
    out = vignette(out, 0.45)
    img_ = to_img(out)
    text_block(img_, [("1,000", YELLOW, 300, 560, (170, 20, 20)), ("SHARINGAN", WHITE, 175, 790, (170, 20, 20))], (34, 700), angle=-3, gap=-58, stroke=13, ref="bl")
    badge(img_, "1,000", (40, 28), 0.8)
    return img_.convert("RGB")


# ---------------------------------------------------------------------------------------------------- B / C placeholders
def naruto_eye_crop(U=1.6, box=(880, 200, 1500, 700), seed=7):
    """Extreme close-up of Naruto's left eye from the *unedited* nr_1187: clean upscale, then the Sharingan is repainted at the larger
    size with copycat.sharingan_edit.render_eye (so the iris pattern is crisp, not an enlarged 90px paint), lid line restored on top."""
    x0, y0, x1, y1 = box
    src = np.asarray(Image.open(SE.source_path("nr_1187")).convert("RGB"))
    up = cv2.resize(src[y0:y1, x0:x1], None, fx=U, fy=U, interpolation=cv2.INTER_LANCZOS4)
    up = cv2.bilateralFilter(up, 7, 26, 5)                                   # flat colour areas: drop the DVD mush
    f = up.astype(np.float32)
    f = f + 0.9 * (f - cv2.GaussianBlur(f, (0, 0), 1.6))
    g = f @ np.float32([0.299, 0.587, 0.114])
    ink = np.clip((cv2.GaussianBlur(g, (0, 0), 5) - g) / 55.0, 0, 1)         # thin dark strokes (line art) get crisper / darker
    up = np.clip(f * (1 - 0.8 * ink[..., None]), 0, 255).astype(np.uint8)
    spec = next(e for e in SE.load_spec()["frames"] if e["id"] == "ns_0004")
    cx, cy = (EYE_0004[0] - x0) * U, (EYE_0004[1] - y0) * U
    eye = dict(spec["eye"], cx=cx / up.shape[1], cy=cy / up.shape[0], r=45.0 * U, ry=51.0 * U)
    out, _ = SE.render_eye(up, eye, seed)
    hsv = cv2.cvtColor(up, cv2.COLOR_RGB2HSV)
    Y, X = np.mgrid[0:up.shape[0], 0:up.shape[1]]
    lid = ((hsv[..., 2] < 70) & (Y < cy - 0.1 * eye["r"]) & (np.hypot(X - cx, (Y - cy) * 0.9) < 1.5 * eye["r"])).astype(np.float32)
    lid = cv2.GaussianBlur(lid, (0, 0), 0.8)[..., None]
    out = (out * (1 - lid) + up * lid).astype(np.uint8)
    return out.astype(np.float32) / 255, (cx, cy), 45.0 * U


def seam_x(y, x_top=690, x_bot=600):
    return x_top + (x_bot - x_top) * (y / H)


# ---------------------------------------------------------------------------------------------------- B
def thumb_b():
    USED["b"] = ["nr_1187 -> Sharingan repainted (ns_0004 spec)", "nr_0168 (Kakashi)"]
    X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    # left: Naruto
    nimg, (ex, ey), nr_ = naruto_eye_crop()
    dst = (405, 222)
    M = np.float32([[1, 0, dst[0] - ex], [0, 1, dst[1] - ey]])
    L = cv2.warpAffine(nimg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # right: Kakashi (real Sharingan close-up)
    k = np.asarray(Image.open(ROOT / "assets/cache/naruto/images/nr_0168.jpg").convert("RGB")).astype(np.float32) / 255
    ks = 0.46
    kc = (752, 490)
    kd = (985, 205)
    M = np.float32([[ks, 0, kd[0] - kc[0] * ks], [0, ks, kd[1] - kc[1] * ks]])
    R = cv2.warpAffine(k, M, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)
    ones = np.ones((H, W), np.float32)
    L = eye_light(L, ones, dst, nr_, spill=0.8, dim=0.72, dim_r=4.5, bloom=0.3)
    R = eye_light(R, ones, kd, 255 * ks, spill=0.8, dim=0.72, dim_r=2.6, bloom=0.3)
    sx = seam_x(Y)
    m = T.smooth((X - sx) / 3.0 * 0.5 + 0.5)                     # 1 on the right of the seam
    out = L * (1 - m[..., None]) + R * m[..., None]
    band = np.exp(-(((X - sx) / 4.0) ** 6)).astype(np.float32)
    out = screen(out, blur(band, 14)[..., None] * rgbf((255, 30, 30)) * 1.2)
    fl = T.smooth((Y - 385) / 110)[..., None]                                          # dark floor for the type (also hides the frame edge)
    out = out * (1 - 0.995 * fl) + rgbf((26, 2, 8)) * 0.94 * fl * (0.55 + 0.45 * T.smooth((Y - 385) / 110)[..., None])
    out = out * (1 - 0.55 * T.smooth(1 - Y / 60))[..., None]
    out = vignette(out, 0.4)
    out = out * (1 - band[..., None] * 1.0) + band[..., None] * rgbf((255, 245, 240))
    img = to_img(out)
    text_block(img, [("HE COPIED", WHITE, 118, 900, (170, 20, 20)), ("1,000 JUTSU", YELLOW, 150, 1000, (170, 20, 20))], (W / 2, 566), angle=0, gap=-92, stroke=12, align="center", ref="c")
    return img.convert("RGB")


POLY_0874 = [(245, 0), (940, 0), (935, 90), (878, 150), (872, 240), (852, 330), (842, 420), (852, 455), (806, 480), (792, 520), (748, 562), (735, 588),
             (800, 632), (812, 700), (790, 735), (128, 735), (200, 660), (285, 585), (290, 480), (282, 380), (300, 340), (268, 300), (300, 255), (240, 192),
             (330, 150), (370, 108), (240, 48)]
EYE_0874 = (776.0, 312.0)


def thumb_c():
    """Sasuke (Part I, black eyes, no curse mark) glares across the frame at Naruto's one red eye, the only red in the picture."""
    USED["c"] = ["nr_0874 (Sasuke cut-out)", "ns_0004 (nr_1187)"]
    X, Y = T.grid()
    out = np.zeros((H, W, 3), np.float32) + rgbf((14, 5, 12))
    out = glow_at(out, 900, 360, 620, (120, 12, 24), 0.9, ry=520)
    out = rays(out, (1020, 340), (200, 40, 40), 0.16, n=36, seed=4, r0=200)
    # Sasuke
    img, a = cut("nr_0874", POLY_0874, 22, clean=False)
    ss = 1.0
    dst = (440, 405)
    col, al = place(img, a, EYE_0874, dst, ss)
    col = T.grade((col * 255).astype(np.uint8), 1.12, 1.0)
    fade = T.smooth((np.arange(H, dtype=np.float32) - (dst[1] - EYE_0874[1] * ss)) / 110)[:, None]       # flat top of the source frame melts into the dark
    fade_b = 1 - T.smooth((np.arange(H, dtype=np.float32) - 600) / 120)[:, None]                         # chest melts away (hides Naruto's hand)
    al = al * fade * fade_b
    col = col * (0.82 + 0.18 * fade_b[..., None])
    out = sticker(out, col, al, rim=(255, 236, 228), rim_w=0, glow=(90, 20, 40), glow_r=26, glow_gain=0.6)
    # Naruto
    img, a = hero_alpha_0004()
    s = 0.72
    eye_dst = (1062, 336)
    col, al = place(img, a, EYE_0004[:2], eye_dst, s)
    col = T.grade((col * 255).astype(np.uint8), 1.12, 1.1)
    out = T.drop_shadow(out, al, 0.8, (-14, 8), 22)
    out = sticker(out, col, al, rim=(255, 236, 228), rim_w=4, glow=(225, 20, 30), glow_r=30, glow_gain=1.0)
    out = eye_light(out, al, eye_dst, EYE_0004[2] * s, spill=1.3, dim=0.5, dim_r=10.0, bloom=1.35)
    out = vignette(out, 0.4)
    img_ = to_img(out)
    text_block(img_, [("THAT'S MY", WHITE, 112, 480, (170, 20, 20)), ("CLAN'S EYE", YELLOW, 112, 480, (170, 20, 20))], (24, 16), angle=-2, gap=-96, stroke=11, align="left", ref="tl")
    return img_.convert("RGB")


# ---------------------------------------------------------------------------------------------------- output
def jpg_under(im, path, limit=1_900_000):
    for q in (95, 92, 90, 86, 82, 78):
        im.save(path, quality=q, optimize=True, subsampling=0 if q >= 90 else 2)
        if path.stat().st_size < limit:
            break


def sheet(ims):
    pad = 20
    cw = W * 3 + pad * 4
    cv = Image.new("RGB", (cw, H + 180 + 90 + pad * 4), (18, 18, 22))
    for i, im in enumerate(ims):
        x = pad + i * (W + pad)
        cv.paste(im, (x, pad))
        cv.paste(im.resize((320, 180), Image.LANCZOS), (x + 20, H + pad * 2))
        cv.paste(im.resize((160, 90), Image.LANCZOS), (x + 20 + 320 + 40, H + pad * 2))
    return cv


def main(only=None):
    OUT.mkdir(parents=True, exist_ok=True)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    ims = []
    for k, fn in (("a", thumb_a), ("b", thumb_b), ("c", thumb_c)):
        im = fn()
        im.save(OUT / f"thumbnail_{k}.png", optimize=True)
        jpg_under(im, OUT / f"thumbnail_{k}.jpg")
        ims.append(im)
    sheet(ims).save(OUT / "thumbnails_sheet.jpg", quality=90)
    for p in sorted(OUT.glob("*.jpg")):
        print(p.name, p.stat().st_size // 1024, "KB")
    print(json.dumps(USED))


if __name__ == "__main__":
    main()
