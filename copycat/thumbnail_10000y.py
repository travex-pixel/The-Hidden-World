"""Thumbnails for "What If Naruto Trained For 10,000 YEARS With Shadow Clones? (Part 2)".

    python -m copycat.thumbnail_10000y [a|b|c ...]
        ->  releases/copycat/naruto-1000y-part2/thumbnail_{a,b,c}.png/.jpg + thumbnails_sheet.jpg

Every picture is a real vault still (assets/cache/naruto): we only crop, cut out, grade, glow, repeat and composite.
The gold "YEARS TRAINED 10,000" plate is drawn by the film's own odometer (copycat.scoreboard.ScoreboardPainter).

    A  Naruto (15) in Sage Mode (nr_2528), huge, off-centre right, in front of a wall of his own Sage-Mode clones (the same
       frame repeated as near-silhouettes with lit toad eyes); the gold badge; "10,000 / YEARS".
    B  Itachi's Mangekyo (nr_2409) over the Tsukuyomi sky (nr_2402), bloodied twelve-year-old Naruto gritting his teeth
       (nr_2632) below it; "72 HOURS. / HE COUNTED."
    C  Pain's Rinnegan (Deva Path close-up nr_2512, the Rain village nr_2496 behind) looming over Naruto in Sage Mode
       (nr_2513, same episode); "10,000 YEARS / NOT ENOUGH?"

Scratch goes to build/copycat/part2/thumb/.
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
SCRATCH = ROOT / "build/copycat/part2/thumb"

YELLOW = (255, 214, 28)
WHITE = (255, 255, 255)
ORANGE = (255, 122, 26)
SAGE = (255, 140, 20)
RED = (235, 22, 30)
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
    if ref == "c":
        dx, dy = anchor[0] - (bb[0] + bb[2]) / 2, anchor[1] - (bb[1] + bb[3]) / 2
    else:
        dx = anchor[0] - (bb[0] if ref[1] == "l" else bb[2])
        dy = anchor[1] - (bb[1] if ref[0] == "t" else bb[3])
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


def sage_mask(rgb01, eyes, r):
    """Orange toad-eye pigment + amber irises around the given eye centres (source px)."""
    m = hue_mask(rgb01, 0, 22, smin=110, vmin=110)
    near = np.zeros(m.shape, np.float32)
    for (x, y) in eyes:
        near = np.maximum(near, disc(x, y, r, m.shape))
    return m * near


_HEAD = {}


def clone_head():
    if not _HEAD:
        img, a = cut("nr_2528", HEAD_2528, 20, choke=1)
        a = a * (1 - T.smooth((np.arange(a.shape[0], dtype=np.float32)[:, None] - 820) / 80))   # collar fades out
        ys, xs = np.where(a > 0.02)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, 0, ys.max() + 1
        img, a = img[y0:y1, x0:x1], a[y0:y1, x0:x1]
        f = img.astype(np.float32) / 255
        eyes = [(x - x0, y - y0) for x, y in EYES_2528]
        _HEAD.update(img=f, a=a, eyes=eyes, glint=sage_mask(f, eyes, 95) * a)
    return _HEAD


def clone_wall(seed=11):
    """Rows of the same real Sage-Mode head, near-silhouette, toad eyes lit (the thousand clones gathering nature energy)."""
    hd = clone_head()
    img, a, gl = hd["img"], hd["a"], hd["glint"]
    sil = T.gradient_map(img, [[6, 8, 20], [14, 20, 42], [30, 40, 72], [64, 74, 112]])
    rgba = np.dstack([sil * a[..., None], a, gl]).astype(np.float32)
    rng = np.random.default_rng(seed)
    canvas = np.zeros((H, W, 3), np.float32) + rgbf((8, 8, 18))
    canvas = glow_at(canvas, W * 0.62, H * 0.35, 760, (120, 60, 14), 0.9, ry=520)       # warm haze behind the crowd
    glints = np.zeros((H, W), np.float32)
    ex_mid = (hd["eyes"][0][0] + hd["eyes"][1][0]) / 2
    ey_mid = (hd["eyes"][0][1] + hd["eyes"][1][1]) / 2
    rows = 7
    for k in range(rows):
        t = k / (rows - 1)
        s = 0.085 + 0.075 * t
        eye_y = 40 + 640 * (t ** 1.08)
        step = img.shape[1] * s * 0.78
        x = -rng.uniform(0, step) + (step / 2 if k % 2 else 0)
        while x < W + step:
            sj = s * rng.uniform(0.94, 1.06)
            ew, eh = int(img.shape[1] * sj), int(img.shape[0] * sj)
            sm = np.dstack([cv2.resize(rgba[..., :4], (ew, eh), interpolation=cv2.INTER_AREA),
                            cv2.resize(rgba[..., 4], (ew, eh), interpolation=cv2.INTER_AREA)])
            px, py = int(round(x - ex_mid * sj)), int(round(eye_y + rng.uniform(-6, 6) - ey_mid * sj))
            X0, Y0, X1, Y1 = max(px, 0), max(py, 0), min(px + ew, W), min(py + eh, H)
            if X1 > X0 and Y1 > Y0:
                c = sm[Y0 - py:Y1 - py, X0 - px:X1 - px]
                al = np.clip(c[..., 3], 0, 1)[..., None]
                shade = (0.5 + 0.5 * t) * rng.uniform(0.82, 1.15)
                canvas[Y0:Y1, X0:X1] = canvas[Y0:Y1, X0:X1] * (1 - al) + c[..., :3] / np.maximum(al, 1e-3) * shade * al
                glints[Y0:Y1, X0:X1] = glints[Y0:Y1, X0:X1] * (1 - al[..., 0]) + c[..., 4] * (0.55 + 0.45 * t)
            x += step * rng.uniform(0.92, 1.1)
    canvas = screen(canvas, np.clip(glints, 0, 1)[..., None] * rgbf((255, 150, 40)) * 0.9)
    canvas = screen(canvas, (blur(glints, 2.0) * 1.6)[..., None] * rgbf((255, 120, 20)))
    canvas = screen(canvas, (blur(glints, 7.0) * 3.2)[..., None] * rgbf((255, 100, 10)) * 0.8)
    return canvas


def thumb_a():
    USED["a"] = ["nr_2528 (hero + clone wall)", "scoreboard badge"]
    X, Y = T.grid()
    out = clone_wall()
    pool = T.smooth(1 - X / 0.58)[..., None] * T.smooth((Y - 0.15) / 0.5)[..., None]          # dark pool behind the type
    out = out * (1 - 0.72 * pool)
    img, a = cut("nr_2528", POLY_2528, 24)
    s = 0.74
    mid = ((EYES_2528[0][0] + EYES_2528[1][0]) / 2, EYES_2528[0][1])
    dst = (900, 262)
    col, al = place(img, a, mid, dst, s)
    col = T.grade((col * 255).astype(np.uint8), 1.08, 1.12)
    eyes = [(dst[0] + (x - mid[0]) * s, dst[1] + (y - mid[1]) * s) for x, y in EYES_2528]
    out = glow_at(out, dst[0], dst[1] + 60, 460, (255, 120, 20), 0.55, ry=380)
    out = rays(out, (dst[0], dst[1] + 20), (255, 170, 60), 0.18, n=44, seed=5, r0=260)
    out = T.drop_shadow(out, al, 0.7, (-12, 10), 20)
    out = sticker(out, col, al, rim=(255, 240, 214), rim_w=5, glow=(255, 130, 20), glow_r=34, glow_gain=0.95)
    # light: face falls off away from the eyes, toad eyes bloom
    a3 = al[..., None]
    fall = radial((eyes[0][0] + eyes[1][0]) / 2, eyes[0][1] + 40, 330, 300)[..., None]
    out = out * (1 - a3 * (1 - (0.62 + 0.38 * fall)))
    em = sage_mask(out, eyes, 46 * s * 1.6) * al
    out = eye_glow(out, em, (255, 140, 20), bloom=0.55, core=0.25)
    out = vignette(out, 0.42)
    im = to_img(out)
    text_block(im, [("10,000", YELLOW, 300, 640, (255, 110, 10)), ("YEARS", WHITE, 230, 600, (255, 110, 10))], (30, 700),
               angle=-3, gap=-62, stroke=13, ref="bl")
    gold_badge(im, (40, 28), 0.95)
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ B: Tsukuyomi
# nr_2632: Naruto (12), bloodied, teeth gritted (Tsunade arc); polygon = head + collar, stopping under the hand on his headband
POLY_2632 = [(440, 470), (470, 440), (520, 470), (560, 440), (600, 470), (620, 520), (650, 590), (700, 640), (760, 648), (810, 628),
             (850, 600), (880, 560), (900, 600), (880, 700), (880, 760), (860, 800), (900, 860), (920, 940), (960, 1080), (280, 1080),
             (380, 960), (400, 900), (430, 860), (470, 790), (460, 730), (420, 660), (410, 600), (430, 560)]
EYES_2632 = ((640, 672), (812, 656))
IRIS_2409 = (958, 538, 212)


def thumb_b():
    USED["b"] = ["nr_2409 (Itachi's Mangekyo)", "nr_2402 (Tsukuyomi sky)", "nr_2632 (Naruto, 12, bloodied)"]
    X, Y = T.grid()
    sky = frame("nr_2402", (960, 420), (640, 360), 0.78)
    sky = T.grade((sky * 255).astype(np.uint8), 1.15, 1.2) * 0.55
    out = sky
    # Itachi's eye
    ix, iy, ir = IRIS_2409
    s = 0.6
    dst = (930, 250)
    eye = frame("nr_2409", (ix, iy), dst, s)
    l = lum(eye)
    iris = disc(dst[0], dst[1], ir * s * 0.99, (H, W))
    tint = np.dstack([l * 1.15, l * 0.18, l * 0.22])
    eye = eye * (1 - 0.75) + tint * 0.75
    eye = eye * (1 - iris[..., None]) + T.grade((frame("nr_2409", (ix, iy), dst, s) * 255).astype(np.uint8), 1.25, 1.9) * iris[..., None]
    pm = T.smooth((X * W - 360) / 260) * T.smooth(1 - (Y * H - 330) / 260)
    out = out * (1 - pm[..., None]) + eye * pm[..., None]
    out = eye_glow(out, iris * (lum(out) < 0.9), (255, 30, 30), bloom=0.5, core=0.2)
    # Naruto
    img, a = cut("nr_2632", POLY_2632, 20)
    ns = 1.15
    nmid = ((EYES_2632[0][0] + EYES_2632[1][0]) / 2, (EYES_2632[0][1] + EYES_2632[1][1]) / 2)
    ndst = (330, 420)
    col, al = place(img, a, nmid, ndst, ns)
    col = T.grade((col * 255).astype(np.uint8), 1.12, 1.15)
    out = sticker(out, col, al, rim=(255, 90, 80), rim_w=3, glow=(230, 20, 20), glow_r=30, glow_gain=0.9)
    out = vignette(out, 0.4)
    im = to_img(out)
    text_block(im, [("72 HOURS.", YELLOW, 190, 620, (170, 20, 20)), ("HE COUNTED.", WHITE, 120, 620, (170, 20, 20))], (1250, 700),
               angle=-2, gap=-70, stroke=12, align="right", ref="br")
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ C: Pain
POLY_2513 = [(470, 0), (1500, 0), (1400, 100), (1430, 250), (1350, 230), (1360, 330), (1300, 300), (1310, 400), (1322, 470),
             (1300, 560), (1260, 600), (1230, 690), (1190, 770), (1210, 790), (1210, 900), (1300, 930), (1500, 1010), (1650, 1080),
             (200, 1080), (300, 1030), (560, 950), (690, 900), (690, 860), (650, 760), (612, 800), (650, 700), (610, 690),
             (660, 600), (640, 560), (600, 520), (585, 420), (600, 370), (620, 360), (615, 300), (515, 300), (580, 250),
             (460, 275), (560, 190), (390, 212), (480, 120)]
EYES_2513 = ((800, 460), (1110, 460))
EYES_2512 = ((512, 418), (868, 418))


def thumb_c():
    USED["c"] = ["nr_2512 (Pain, Deva Path)", "nr_2496 (Rain village)", "nr_2513 (Naruto, Sage Mode)"]
    X, Y = T.grid()
    rain = frame("nr_2496", (1300, 500), (900, 380), 0.75)
    rain = T.gradient_map(rain, [[6, 4, 14], [24, 18, 44], [60, 48, 96], [130, 110, 170]]) * 0.8
    out = rain
    # Pain
    pmid = ((EYES_2512[0][0] + EYES_2512[1][0]) / 2, EYES_2512[0][1])
    ps = 0.82
    pdst = (900, 250)
    pain = frame("nr_2512", pmid, pdst, ps)
    pain = T.grade((pain * 255).astype(np.uint8), 1.12, 0.9)
    pm = T.smooth((X * W - 330) / 240)
    out = out * (1 - pm[..., None]) + pain * pm[..., None]
    peyes = [(pdst[0] + (x - pmid[0]) * ps, pdst[1] + (y - pmid[1]) * ps) for x, y in EYES_2512]
    em = np.zeros((H, W), np.float32)
    for (x, y) in peyes:
        em = np.maximum(em, disc(x, y, 44 * ps, (H, W)))
    out = out * (1 - 0.35 * (1 - radial(pdst[0], pdst[1] + 20, 420, 300))[..., None])
    out = eye_glow(out, em * hue_mask(out, 115, 160, smin=20, vmin=90), PURPLE, bloom=0.8, core=0.3)
    # Naruto
    img, a = cut("nr_2513", POLY_2513, 22)
    ns = 0.42
    nmid = ((EYES_2513[0][0] + EYES_2513[1][0]) / 2, EYES_2513[0][1])
    ndst = (250, 470)
    col, al = place(img, a, nmid, ndst, ns)
    col = T.grade((col * 255).astype(np.uint8), 1.1, 1.15)
    out = T.drop_shadow(out, al, 0.8, (14, 10), 20)
    out = sticker(out, col, al, rim=(255, 236, 210), rim_w=4, glow=(255, 120, 20), glow_r=28, glow_gain=0.9)
    out = vignette(out, 0.4)
    im = to_img(out)
    text_block(im, [("10,000 YEARS", YELLOW, 120, 560, (255, 110, 10)), ("NOT ENOUGH?", WHITE, 120, 560, (120, 40, 200))], (24, 16),
               angle=-2, gap=-80, stroke=11, ref="tl")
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
    SCRATCH.mkdir(parents=True, exist_ok=True)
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
