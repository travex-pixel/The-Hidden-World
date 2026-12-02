"""Thumbnails for "What If Naruto Trained For 10,000 YEARS With Shadow Clones? (Part 2)".

    python -m copycat.thumbnail_10000y [a|b|c ...]
        ->  releases/copycat/naruto-1000y-part2/thumbnail_{a,b,c}.png/.jpg + thumbnails_sheet.jpg

Every picture is a real vault still (assets/cache/naruto): we only crop, cut out, grade, glow, repeat and composite.
The gold "YEARS TRAINED 10,000" plate is drawn by the film's own odometer (copycat.scoreboard.ScoreboardPainter).

    A  Naruto (15) in Sage Mode (nr_2528), huge, off-centre right, in front of a wall of his own Sage-Mode clones (the same
       frame repeated as near-silhouettes with lit toad eyes); the gold badge; "10,000 / YEARS".
    B  Itachi's Mangekyo (nr_2409, iris the only hot colour) beside bloodied twelve-year-old Naruto gritting his teeth (nr_2632)
       against the Tsukuyomi moon (nr_2402); the hand that grips his head in the source frame is kept but turned into the
       red world's red/black; "72 HOURS. / HE COUNTED."
    C  Pain's Rinnegan (Deva Path close-up nr_2512, the Rain village nr_2496 behind) looming over Naruto in Sage Mode
       (nr_2513, same episode); "10,000 YEARS / NOT ENOUGH?"

"""
from __future__ import annotations

import json
import sys

import cv2
import numpy as np
from PIL import Image

from . import scoreboard as SB
from . import thumbnail as T

ROOT = T.ROOT
W, H = T.W, T.H
T.FRANCHISE = "naruto"
OUT = ROOT / "releases/copycat/naruto-1000y-part2"

YELLOW = (255, 214, 28)
WHITE = (255, 255, 255)
PURPLE = (170, 120, 255)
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


def rays(out, center, color, gain, n=40, seed=3, r0=120, width=0.028):
    X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    ang = np.arctan2(Y - center[1], X - center[0])
    rng = np.random.default_rng(seed)
    m = np.zeros((H, W), np.float32)
    for i in range(n):
        a0 = 2 * np.pi * i / n + rng.uniform(0, 0.12)
        d = np.abs(((ang - a0 + np.pi) % (2 * np.pi)) - np.pi)
        m = np.maximum(m, (d < width * rng.uniform(0.35, 1.0)).astype(np.float32) * rng.uniform(0.4, 1))
    rr = np.hypot(X - center[0], Y - center[1])
    m = blur(m * T.smooth((rr - r0) / 200) * (1 - 0.5 * T.smooth(rr / 1100)), 1.2)
    return screen(out, m[..., None] * rgbf(color) * gain)


def frame(vid, src_pt, dst, scale, interp=cv2.INTER_AREA):
    """A whole vault still on the canvas: source px `src_pt` lands on canvas `dst`; edges replicate (masked later)."""
    img = T.load(vid).astype(np.float32) / 255
    M = np.float32([[scale, 0, dst[0] - src_pt[0] * scale], [0, scale, dst[1] - src_pt[1] * scale]])
    return cv2.warpAffine(img, M, (W, H), flags=interp, borderMode=cv2.BORDER_REPLICATE)


def lum(x):
    return x @ np.float32([0.3, 0.55, 0.15])


# ------------------------------------------------------------------------------------------------ cut-outs
def defringe(img, a, sigma=2.0):
    """Edge pixels take the colour of the subject just inside them (its black line art), not the old background."""
    f = img.astype(np.float32)
    core = (a > 0.97).astype(np.float32)
    core = cv2.erode(core, np.ones((3, 3), np.uint8))
    num = blur(f * core[..., None], sigma)
    den = blur(core, sigma)[..., None]
    fill = num / np.maximum(den, 1e-4)
    band = ((a < 0.97) & (den[..., 0] > 0.02)).astype(np.float32)[..., None]
    out = f * (1 - band) + fill * band
    return np.clip(out, 0, 255).astype(np.uint8)


_CUT = {}


def cut(vid, poly, band=24, choke=1, kill=(), zone=70):
    """GrabCut cut-out inside a traced polygon (source px): background-coloured pixels near the outline (`kill` = HSV boxes
    (h0, h1, s0, s1, v0, v1[, (x0, y0, x1, y1)]), e.g. sky caught between hair spikes) removed, biggest blob kept, edge choked
    by `choke` px and de-fringed."""
    key = (vid, tuple(poly), band, choke, tuple(kill), zone)
    if key not in _CUT:
        img, a = T.cutout_alpha(vid, poly, band)
        m = (a > 0.5).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        if kill:
            hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(int)
            near = cv2.distanceTransform(m, cv2.DIST_L2, 5) < zone
            Yy, Xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
            k = np.zeros(m.shape, bool)
            for h0, h1, s0, s1, v0, v1, *box in kill:
                kk = (hsv[..., 0] >= h0) & (hsv[..., 0] <= h1) & (hsv[..., 1] >= s0) & (hsv[..., 1] <= s1) & (hsv[..., 2] >= v0) & (hsv[..., 2] <= v1)
                if box:
                    x0, y0, x1, y1 = box[0]
                    kk &= (Xx >= x0) & (Xx < x1) & (Yy >= y0) & (Yy < y1)
                k |= kk
            k = cv2.dilate((k & near).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            m = (m.astype(bool) & ~k).astype(np.uint8)
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        if n > 1:
            m = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
        if choke:
            m = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * choke + 1, 2 * choke + 1)))
        al = blur(m.astype(np.float32), 1.0)
        al = np.clip((al - 0.5) * 2.2 + 0.5, 0, 1)
        _CUT[key] = (defringe(img, al), al)
    return _CUT[key]


def place(img, a, src_pt, dst, scale, flip=False, rot=0.0):
    return T.warp_rgba(img, a, src_pt, dst, scale, rot, flip)


def sticker(canvas, col, al, rim=WHITE, rim_w=6, glow=None, glow_r=30, glow_gain=0.8):
    return T.sticker(canvas, col, al, rim, rim_w, glow, glow_r, glow_gain)


def hue_mask(rgb01, h0, h1, smin=120, vmin=120):
    hsv = cv2.cvtColor((np.clip(rgb01, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0].astype(int), hsv[..., 1], hsv[..., 2]
    if h0 <= h1:
        hm = (h >= h0) & (h <= h1)
    else:
        hm = (h >= h0) | (h <= h1)
    return (hm & (s > smin) & (v > vmin)).astype(np.float32)


def golden(rgb01, amt=0.12):
    """Lemon-yellow hair toward gold (green channel down on yellow pixels only)."""
    m = hue_mask(rgb01, 22, 36, smin=90, vmin=90)
    m = blur(m, 1.0)[..., None]
    return rgb01 * (1 - m * np.array([0.0, amt, amt * 0.5], np.float32))


def disc(cx, cy, r, shape):
    Y, X = np.mgrid[0:shape[0], 0:shape[1]].astype(np.float32)
    return (np.hypot(X - cx, Y - cy) < r).astype(np.float32)


def eye_glow(out, mask, color, bloom=1.0, core=0.6):
    """Bloom a (canvas-sized) eye mask: tight hot core + wide soft halo, colour-only so it never washes to white."""
    out = screen(out, (blur(mask, 2.0) * core)[..., None] * rgbf(color))
    out = screen(out, (blur(mask, 7.0) * 1.6 * bloom)[..., None] * rgbf(color) * 0.8)
    out = screen(out, (blur(mask, 22.0) * 2.6 * bloom)[..., None] * rgbf(color) * 0.55)
    return out


# ------------------------------------------------------------------------------------------------ type + badge
def text_block(img, lines, anchor, angle=-2, gap=-70, stroke=12, align="left", ref="tl"):
    """lines: [(text, fill, size, maxw, glow)].  anchor = canvas (x, y) of the block's corner `ref` (tl/tr/bl/br) or centre ('c')."""
    spec = [[t, f, s, mw, gl, align] for t, f, s, mw, gl in lines]
    lay = T.text_layer(spec, (W / 2, H / 2), angle, gap, stroke)
    bb = lay.getchannel("A").point(lambda v: 255 if v > 90 else 0).getbbox()
    ref = "cc" if ref == "c" else ref
    dx = anchor[0] - {"l": bb[0], "r": bb[2], "c": (bb[0] + bb[2]) / 2}[ref[1]]
    dy = anchor[1] - {"t": bb[1], "b": bb[3], "c": (bb[1] + bb[3]) / 2}[ref[0]]
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    full.alpha_composite(lay, (int(dx), int(dy)))
    img.alpha_composite(full)
    return (bb[0] + dx, bb[1] + dy, bb[2] + dx, bb[3] + dy)


def gold_badge(img, pos, scale=1.0, years=10000):
    """The film's own odometer plate (copycat.scoreboard), gold "YEARS TRAINED 10,000", plate top-left at canvas `pos`.
    The painter always docks the plate at its corner, so it draws on a padded copy of the region around `pos`."""
    r = scale
    Hv = int(round(1080 * r))
    Wv = int(round(1920 * r))
    painter = SB.ScoreboardPainter(Wv, Hv, dict(start_years=years, gold_from_start=True, moment_years=years, label="YEARS TRAINED"))
    cx, cy = SB.CORNER[0] * r, SB.CORNER[1] * r
    x0, y0 = int(round(pos[0] - cx)), int(round(pos[1] - cy))
    cw, ch = min(Wv, int(760 * r)), min(Hv, int(420 * r))
    src = np.asarray(img.convert("RGB"))
    pad = np.zeros((Hv, Wv, 3), np.uint8)
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + cw, W), min(y0 + ch, H)
    pad[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] = src[Y0:Y1, X0:X1]
    painter.draw(pad, 30.0)
    out = src.copy()
    out[Y0:Y1, X0:X1] = pad[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    rect = painter.rect(30.0)
    img.paste(Image.fromarray(out).convert("RGBA"))
    return (rect[0] + x0, rect[1] + y0, rect[2] + x0, rect[3] + y0)


# ------------------------------------------------------------------------------------------------ A: Sage Mode + clone wall
# nr_2528: Naruto (15) in Sage Mode, front-on, determined (HD redraw, sky); polygon traced on the real outline, headband tail cut at the knot
POLY_2528 = [(510, 100), (585, 48), (600, 0), (1272, 0), (1300, 30), (1415, 80), (1322, 96), (1350, 186), (1290, 152), (1282, 300),
             (1288, 330), (1282, 470), (1240, 515), (1226, 560), (1200, 640), (1168, 650), (1166, 700), (1172, 770), (1255, 800),
             (1335, 805), (1440, 826), (1505, 852), (1600, 950), (1700, 1080), (215, 1080), (330, 950), (420, 880), (510, 836),
             (600, 800), (690, 770), (733, 760), (733, 650), (690, 668), (702, 600), (656, 592), (690, 540), (660, 520), (630, 452),
             (624, 330), (640, 300), (637, 210), (592, 200)]
EYES_2528 = ((805, 368), (1110, 368))     # iris centres (source px)
HEAD_2528 = [(510, 100), (585, 48), (600, 0), (1272, 0), (1300, 30), (1415, 80), (1322, 96), (1350, 186), (1290, 152), (1282, 300),
             (1288, 330), (1282, 470), (1240, 515), (1226, 560), (1200, 640), (1168, 650), (1166, 700), (1172, 800), (1260, 830),
             (1260, 900), (660, 900), (660, 830), (733, 800), (733, 650), (690, 668), (702, 600), (656, 592), (690, 540), (660, 520),
             (630, 452), (624, 330), (640, 300), (637, 210), (592, 200)]
SKY_2528 = ((95, 112, 18, 255, 150, 255),)          # pale blue sky caught between the hair spikes


def sage_mask(rgb01, eyes, r):
    """Orange toad-eye pigment + amber irises around the given eye centres (px of rgb01)."""
    m = hue_mask(rgb01, 0, 22, smin=110, vmin=110)
    near = np.zeros(m.shape, np.float32)
    for (x, y) in eyes:
        near = np.maximum(near, disc(x, y, r, m.shape))
    return m * near


_HEAD = {}


def clone_head():
    if not _HEAD:
        img, a = cut("nr_2528", HEAD_2528, 20, choke=1, kill=SKY_2528)
        a = a * (1 - T.smooth((np.arange(a.shape[0], dtype=np.float32)[:, None] - 800) / 90))   # collar fades out
        ys, xs = np.where(a > 0.02)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, 0, ys.max() + 1
        img, a = img[y0:y1, x0:x1], a[y0:y1, x0:x1]
        f = img.astype(np.float32) / 255
        eyes = [(x - x0, y - y0) for x, y in EYES_2528]
        _HEAD.update(img=f, a=a, eyes=eyes, glint=sage_mask(f, eyes, 95) * a)
    return _HEAD


def clone_wall(seed=11):
    """Rows of the same real Sage-Mode head, near-silhouette (night blue), toad eyes lit: the thousand clones gathering nature
    energy.  Far rows small and hazy, near rows big and dark."""
    hd = clone_head()
    img, a, gl = hd["img"], hd["a"], hd["glint"]
    sil = T.gradient_map(img, [[2, 4, 10], [6, 12, 26], [16, 30, 50], [40, 62, 86]])
    rgba = np.dstack([sil * a[..., None], a]).astype(np.float32)
    rng = np.random.default_rng(seed)
    X, Y = T.grid()
    canvas = np.zeros((H, W, 3), np.float32) + rgbf((10, 16, 32))
    canvas = canvas * (1 - 0.6 * T.smooth(Y[..., None] / 0.9))
    canvas = glow_at(canvas, W * 0.72, H * 0.40, 480, (150, 70, 10), 0.5, ry=280)          # warm glow behind the hero
    glints = np.zeros((H, W), np.float32)
    ex_mid = (hd["eyes"][0][0] + hd["eyes"][1][0]) / 2
    ey_mid = (hd["eyes"][0][1] + hd["eyes"][1][1]) / 2
    rows = 8
    for k in range(rows):
        t = k / (rows - 1)
        s = 0.05 + 0.15 * t ** 1.6
        eye_y = 28 + 690 * (t ** 1.25)
        step = img.shape[1] * s * 0.74
        x = -rng.uniform(0, step) + (step / 2 if k % 2 else 0)
        haze = 1 - t                                         # far rows lift toward the haze colour
        while x < W + step:
            sj = s * rng.uniform(0.94, 1.06)
            ew, eh = int(img.shape[1] * sj), int(img.shape[0] * sj)
            sm = cv2.resize(rgba, (ew, eh), interpolation=cv2.INTER_AREA)
            sg = cv2.resize(gl, (ew, eh), interpolation=cv2.INTER_AREA)
            px, py = int(round(x - ex_mid * sj)), int(round(eye_y + rng.uniform(-5, 5) - ey_mid * sj))
            X0, Y0, X1, Y1 = max(px, 0), max(py, 0), min(px + ew, W), min(py + eh, H)
            if X1 > X0 and Y1 > Y0:
                c = sm[Y0 - py:Y1 - py, X0 - px:X1 - px]
                g = sg[Y0 - py:Y1 - py, X0 - px:X1 - px]
                al = np.clip(c[..., 3], 0, 1)[..., None]
                col = c[..., :3] / np.maximum(al, 1e-3) * rng.uniform(0.85, 1.15)
                col = col * (1 - 0.35 * haze) + rgbf((34, 48, 74)) * 0.35 * haze
                canvas[Y0:Y1, X0:X1] = canvas[Y0:Y1, X0:X1] * (1 - al) + col * al
                glints[Y0:Y1, X0:X1] = glints[Y0:Y1, X0:X1] * (1 - al[..., 0]) + g * (0.45 + 0.55 * t)
            x += step * rng.uniform(0.92, 1.1)
    canvas = screen(canvas, np.clip(glints * 1.2, 0, 1)[..., None] * rgbf((255, 170, 60)))
    canvas = screen(canvas, (blur(glints, 1.8) * 1.4)[..., None] * rgbf((255, 120, 20)))
    canvas = screen(canvas, (blur(glints, 6.0) * 2.6)[..., None] * rgbf((255, 90, 0)) * 0.7)
    return canvas


def thumb_a():
    USED["a"] = ["nr_2528 (hero + clone wall)", "scoreboard badge"]
    X, Y = T.grid()
    out = clone_wall()
    pool = T.smooth(1 - X / 0.56)[..., None] * T.smooth((Y - 0.12) / 0.5)[..., None]          # dark pool behind the type
    out = out * (1 - 0.75 * pool)
    img, a = cut("nr_2528", POLY_2528, 24, kill=SKY_2528)
    s = 0.72
    mid = ((EYES_2528[0][0] + EYES_2528[1][0]) / 2, EYES_2528[0][1])
    dst = (910, 258)
    col, al = place(img, a, mid, dst, s)
    col = golden(T.grade((col * 255).astype(np.uint8), 1.1, 1.08) * rgbf((255, 246, 228)), 0.14)   # warm it into the orange light
    eyes = [(dst[0] + (x - mid[0]) * s, dst[1] + (y - mid[1]) * s) for x, y in EYES_2528]
    out = glow_at(out, dst[0], dst[1] + 60, 400, (255, 110, 10), 0.5, ry=340)
    out = rays(out, (dst[0], dst[1] + 20), (255, 170, 60), 0.16, n=44, seed=5, r0=300)
    out = T.drop_shadow(out, al, 0.75, (-12, 10), 20)
    out = sticker(out, col, al, rim=(255, 238, 205), rim_w=5, glow=(255, 130, 20), glow_r=34, glow_gain=1.0)
    # light: the face falls off toward the jacket and the edges, the toad eyes are the brightest colour in the frame
    a3 = al[..., None]
    Yp = Y * H
    ex = (eyes[0][0] + eyes[1][0]) / 2
    fall = (1 - 0.55 * T.smooth((Yp - (eyes[0][1] + 230)) / 260)) * (0.6 + 0.4 * radial(ex, eyes[0][1] + 20, 380, 230))
    out = out * (1 - a3 * (1 - fall[..., None]))                                          # lit band across the eyes, the rest falls off
    em = sage_mask(out, eyes, 46 * s * 1.6) * al
    out = eye_glow(out, em, (255, 140, 20), bloom=0.9, core=0.35)
    out = vignette(out, 0.42)
    im = to_img(out)
    text_block(im, [("10,000", YELLOW, 300, 640, (255, 110, 10)), ("YEARS", WHITE, 230, 600, (255, 110, 10))], (30, 700),
               angle=-3, gap=-62, stroke=13, ref="bl")
    gold_badge(im, (40, 26), 0.92)
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ B: Tsukuyomi
# nr_2632: Naruto (12), bloodied, teeth gritted.  POLY = face, left hair, collar (up to the gloved hand gripping his headband in
# the source); SHADOW = the rest of the head under the hand; ARM = the hand and forearm, drawn over him in Tsukuyomi colours.
POLY_2632 = [(640, 140), (600, 190), (535, 165), (520, 240), (430, 245), (450, 300), (365, 340), (430, 372), (395, 450), (420, 520),
             (405, 560), (445, 620), (470, 690), (455, 790), (440, 830), (400, 880), (330, 960), (300, 1080), (950, 1080), (930, 960),
             (900, 880), (862, 840), (850, 760), (862, 700), (875, 640), (905, 575), (850, 600), (800, 628), (745, 648), (700, 640),
             (668, 612), (650, 560), (645, 500), (640, 400)]
SHADOW_2632 = [(640, 140), (675, 138), (712, 235), (800, 150), (797, 250), (905, 212), (882, 310), (962, 300), (935, 380), (915, 460),
               (905, 575), (850, 600), (800, 628), (745, 648), (700, 640), (668, 612), (650, 560), (645, 500), (640, 400)]
ARM_2632 = [(615, 505), (640, 468), (700, 440), (750, 410), (850, 378), (900, 345), (960, 318), (1060, 278), (1110, 258), (1110, 550),
            (1000, 555), (950, 560), (905, 573), (850, 598), (800, 626), (745, 646), (700, 638), (668, 610), (650, 560)]
GRASS_2632 = ((33, 90, 50, 255, 40, 255),)
EYES_2632 = ((640, 672), (812, 656))
IRIS_2409 = (958, 538, 212)


def thumb_b():
    USED["b"] = ["nr_2409 (Itachi's Mangekyo)", "nr_2632 (Naruto, 12, bloodied)", "nr_2402 (Tsukuyomi moon)"]
    Xp, Yp = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    # right: Itachi's eye.  Skin and sclera go to red-black, the iris is the one hot thing
    ix, iy, ir = IRIS_2409
    s = 0.56
    edst = (968, 236)
    E = frame("nr_2409", (ix, iy), edst, s)
    l = lum(E)
    skin = T.gradient_map(E, [[0, 0, 0], [26, 2, 6], [70, 8, 14], [150, 30, 30]])
    rr = np.hypot(Xp - edst[0], Yp - edst[1])
    skin = skin * (0.35 + 0.65 * np.exp(-(rr / 430) ** 2))[..., None]
    iris = np.clip(disc(edst[0], edst[1], ir * s * 0.985, (H, W)), 0, 1)
    iris = blur(iris, 0.8)
    ic = np.dstack([np.clip(l * 1.75, 0, 1), l * 0.10, l * 0.12])
    R = skin * (1 - iris[..., None]) + ic * iris[..., None]
    hot = iris * T.smooth((l - 0.25) / 0.2)
    R = eye_glow(R, hot, (255, 20, 20), bloom=0.9, core=0.25)
    # left: the Tsukuyomi moon (nr_2402), Naruto's head a silhouette against it, only his face lit
    ns = 1.05
    nmid = ((EYES_2632[0][0] + EYES_2632[1][0]) / 2, (EYES_2632[0][1] + EYES_2632[1][1]) / 2)
    ndst = (300, 292)
    L = frame("nr_2402", (960, 490), (392, 118), 0.72)
    L = T.grade((L * 255).astype(np.uint8), 1.1, 1.15) * rgbf((200, 150, 150)) * 0.62
    L = L * (1 - 0.85 * T.smooth((Yp - 330) / 300))[..., None]                              # the world sinks to black below the moon
    img, a = cut("nr_2632", POLY_2632, 18, kill=GRASS_2632, zone=50)
    _, a_sh = cut("nr_2632", SHADOW_2632, 10, kill=GRASS_2632, zone=50)
    arm_img, a_arm = cut("nr_2632", ARM_2632, 14, kill=GRASS_2632, zone=50, choke=0)
    a_arm = cv2.dilate(a_arm, np.ones((5, 5), np.uint8))                                     # covers the face cut's top edge
    col, full = place(img, np.maximum(a, a_sh), nmid, ndst, ns)
    col = T.grade((col * 255).astype(np.uint8), 1.12, 1.05) * rgbf((255, 236, 230))
    face_light = 0.55 + 0.45 * radial(ndst[0] + 30, ndst[1] + 60, 330, 320)
    col = col * face_light[..., None]
    L = T.over(L, col, full)
    # the hand on his head belongs to the red world: Tsukuyomi negative colours (red / black), lit from the moon
    acol, aal = place(arm_img, a_arm, nmid, ndst, ns)
    acol = T.gradient_map(acol, [[0, 0, 0], [16, 1, 3], [70, 6, 12], [200, 60, 50]])
    acol = acol * (0.6 + 0.4 * T.smooth(1 - Xp / 640))[..., None]
    L = T.drop_shadow(L, aal, 0.6, (0, 8), 10)
    L = T.over(L, acol, aal)
    # red light from the eye on the side of his face that looks at it
    edge = np.clip(full - cv2.warpAffine(full, np.float32([[1, 0, -9], [0, 1, 0]]), (W, H)), 0, 1) * (1 - aal)
    L = screen(L, (blur(edge, 2.5) * 1.3)[..., None] * rgbf((255, 40, 30)) * T.smooth((Yp - 250) / 80)[..., None])
    # seam
    sx = 660 + (585 - 660) * (Yp / H)
    m = T.smooth((Xp - sx) / 3.0 * 0.5 + 0.5)
    out = L * (1 - m[..., None]) + R * m[..., None]
    band = np.exp(-(((Xp - sx) / 3.5) ** 6)).astype(np.float32)
    out = screen(out, blur(band, 16)[..., None] * rgbf((255, 30, 30)) * 1.3)
    # floor under the type on the right
    fl = T.smooth((Yp - 400) / 170) * T.smooth((Xp - sx + 40) / 60)
    out = out * (1 - 0.92 * fl[..., None])
    out = vignette(out, 0.35)
    out = out * (1 - band[..., None]) + band[..., None] * rgbf((255, 236, 228))
    im = to_img(out)
    text_block(im, [("72 HOURS.", YELLOW, 180, 620, (170, 20, 20)), ("HE COUNTED.", WHITE, 124, 560, (170, 20, 20))], (944, 702),
               angle=-2, gap=-70, stroke=12, align="center", ref="bc")
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ C: Pain
# nr_2513: Naruto in Sage Mode, Pain arc (ep 163, the same episode as nr_2512)
POLY_2513 = [(640, 0), (1345, 0), (1390, 120), (1432, 258), (1395, 212), (1350, 165), (1365, 335), (1320, 290), (1300, 330), (1310, 400),
             (1322, 470), (1300, 560), (1260, 600), (1230, 690), (1190, 770), (1210, 790), (1210, 900), (1300, 930), (1500, 1010),
             (1650, 1080), (200, 1080), (300, 1030), (560, 950), (690, 900), (690, 860), (650, 760), (612, 800), (650, 700), (610, 690),
             (660, 600), (640, 560), (600, 520), (585, 420), (600, 370), (620, 360), (615, 300), (600, 278), (515, 300), (590, 250),
             (455, 272), (560, 205), (392, 212), (480, 140), (560, 60)]
SKY_2513 = ((97, 114, 60, 160, 100, 190), (8, 23, 70, 145, 100, 186, (300, 0, 650, 340)), (8, 23, 70, 145, 100, 186, (1280, 0, 1520, 420)))
EYES_2513 = ((800, 460), (1110, 460))
EYES_2512 = ((512, 418), (868, 418))


def thumb_c():
    USED["c"] = ["nr_2512 (Pain, Deva Path)", "nr_2496 (Rain village)", "nr_2513 (Naruto, Sage Mode)"]
    X, Y = T.grid()
    Xp, Yp = X * W, Y * H
    rain = frame("nr_2496", (1300, 500), (900, 380), 0.75)
    rain = T.gradient_map(rain, [[4, 3, 10], [18, 14, 34], [44, 36, 74], [100, 86, 140]]) * 0.75
    out = rain
    # Pain: cold, dark, lit only around the eyes; the Rinnegan glows
    pmid = ((EYES_2512[0][0] + EYES_2512[1][0]) / 2, EYES_2512[0][1])
    ps = 0.84
    pdst = (905, 250)
    pain = frame("nr_2512", pmid, pdst, ps)
    pain = T.grade((pain * 255).astype(np.uint8), 1.15, 0.72) * rgbf((214, 205, 255))
    pain = pain * (0.3 + 0.7 * radial(pdst[0], pdst[1] + 20, 400, 230))[..., None]
    pain = pain * (0.5 + 0.5 * T.smooth((Yp - 40) / 190))[..., None]                      # headband sinks: the eyes are the light
    pm = T.smooth((Xp - 360) / 260)
    out = out * (1 - pm[..., None]) + pain * pm[..., None]
    peyes = [(pdst[0] + (x - pmid[0]) * ps, pdst[1] + (y - pmid[1]) * ps) for x, y in EYES_2512]
    em = np.zeros((H, W), np.float32)
    for (x, y) in peyes:
        em = np.maximum(em, disc(x, y, 46 * ps, (H, W)))
    em = em * hue_mask(out, 112, 165, smin=18, vmin=60)
    out = eye_glow(out, em, PURPLE, bloom=1.0, core=0.35)
    # Naruto
    img, a = cut("nr_2513", POLY_2513, 22, kill=SKY_2513)
    ns = 0.5
    nmid = ((EYES_2513[0][0] + EYES_2513[1][0]) / 2, EYES_2513[0][1])
    ndst = (262, 506)
    col, al = place(img, a, nmid, ndst, ns)
    col = T.grade((col * 255).astype(np.uint8), 1.1, 1.12)
    col = golden(col, 0.1) * (0.72 + 0.28 * radial(ndst[0], ndst[1] + 10, 240, 220))[..., None]
    out = glow_at(out, ndst[0], ndst[1] + 40, 300, (255, 110, 10), 0.55, ry=300)
    out = T.drop_shadow(out, al, 0.8, (14, 10), 20)
    out = sticker(out, col, al, rim=(255, 236, 210), rim_w=4, glow=(255, 120, 20), glow_r=28, glow_gain=0.9)
    edge = np.clip(al - cv2.warpAffine(al, np.float32([[1, 0, -7], [0, 1, 0]]), (W, H)), 0, 1)
    out = screen(out, (blur(edge, 2.0) * 1.2)[..., None] * rgbf(PURPLE))
    em = sage_mask(out, [(ndst[0] + (x - nmid[0]) * ns, ndst[1] + (y - nmid[1]) * ns) for x, y in EYES_2513], 40 * ns * 1.8) * al
    out = eye_glow(out, em, (255, 140, 20), bloom=0.4, core=0.2)
    out = vignette(out, 0.4)
    im = to_img(out)
    text_block(im, [("10,000 YEARS", YELLOW, 140, 625, (255, 110, 10)), ("NOT ENOUGH?", WHITE, 140, 625, (120, 40, 200))], (22, 12),
               angle=-2, gap=-88, stroke=12, ref="tl")
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ output
def jpg_under(im, path, limit=1_900_000):
    for q in (95, 92, 90, 86, 82, 78):
        im.save(path, quality=q, optimize=True, subsampling=0 if q >= 90 else 2)
        if path.stat().st_size < limit:
            break


def sheet(ims):
    pad = 20
    cv = Image.new("RGB", (W * len(ims) + pad * (len(ims) + 1), H + 180 + pad * 3), (18, 18, 22))
    for i, im in enumerate(ims):
        x = pad + i * (W + pad)
        cv.paste(im, (x, pad))
        cv.paste(im.resize((320, 180), Image.LANCZOS), (x + 20, H + pad * 2))
        cv.paste(im.resize((160, 90), Image.LANCZOS), (x + 20 + 320 + 40, H + pad * 2))
    return cv


BUILDERS = {"a": thumb_a, "b": thumb_b, "c": thumb_c}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    only = [k for k in argv if k in BUILDERS] or list(BUILDERS)
    OUT.mkdir(parents=True, exist_ok=True)
    for k in only:
        im = BUILDERS[k]()
        im.save(OUT / f"thumbnail_{k}.png", optimize=True)
        jpg_under(im, OUT / f"thumbnail_{k}.jpg")
    ims = [Image.open(OUT / f"thumbnail_{k}.png").convert("RGB") for k in BUILDERS if (OUT / f"thumbnail_{k}.png").exists()]
    sheet(ims).save(OUT / "thumbnails_sheet.jpg", quality=90)
    for p in sorted(OUT.glob("*.jpg")):
        print(p.name, p.stat().st_size // 1024, "KB")
    print(json.dumps(USED))


if __name__ == "__main__":
    main()
