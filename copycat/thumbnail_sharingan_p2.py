"""Thumbnails for "What If Naruto Had 1,000 SHARINGAN? (Part 2)".

    python -m copycat.thumbnail_sharingan_p2 [a|b|c ...]
        ->  releases/copycat/naruto-sharingan-part2/thumbnail_{a,b,c}.png/.jpg + thumbnails_sheet.jpg

Every picture is a real vault still or the Sharingan-in-his-left-eye edit of one (``ns_*``, copycat.sharingan_edit); we only crop,
cut out, rotate, grade, glow and composite.

    A  Naruto front-on (ns_0029 = nr_1187 with Shisui's Mangekyo), the pinwheel the brightest thing in the frame, in front of
       Shisui's own Kotoamatsukami halo (nr_0776, graded to blood-red; Shisui himself hidden behind Naruto); "SHISUI'S / MANGEKYO".
    B  The Valley of the End (nr_2602): Sasuke's real three-tomoe Sharingan (nr_1265) against Naruto, eyes squeezed SHUT, teeth
       gritted (nr_2561, head only, turned upright, melting into the night), in front of the First Hokage's statue; "HE KEPT IT / SHUT."
    C  Itachi's real Mangekyo (nr_2409) looming over Naruto, gritting his teeth, his red eye lit (ns_0012 = nr_0073); "NOT YET."
"""
from __future__ import annotations

import json
import sys

import cv2
import numpy as np
from PIL import Image

from . import thumbnail as T
from .thumbnail_10000y import (blur, crisp, cut, disc, eye_glow, frame, glow_at, golden, hue_mask, jpg_under, lum, place, radial, rgbf,
                               screen, sheet, sticker, text_block, to_img, vignette)

ROOT = T.ROOT
W, H = T.W, T.H
T.FRANCHISE = "naruto"
OUT = ROOT / "releases/copycat/naruto-sharingan-part2"

YELLOW = (255, 214, 28)
WHITE = (255, 255, 255)
USED = {}


def red_mask(rgb01, center, rad, smin=110, vmin=80):
    """Sharingan-red pixels within `rad` of `center` (float mask, canvas px)."""
    m = hue_mask(rgb01, 170, 9, smin=smin, vmin=vmin)
    Y, X = np.mgrid[0:rgb01.shape[0], 0:rgb01.shape[1]].astype(np.float32)
    return blur(m * (np.hypot(X - center[0], Y - center[1]) < rad), 0.7)


def hot_iris(rgb01, cx, cy, r, smin=90, vmin=50, heat=(0.2, 2.4, 0.9, 0.65)):
    """(pattern, disc): the iris disc of `rgb01` with its red lifted to hot red and its black (pinwheel blades, tomoe, pupil) left black.
    Taken before any glow is added, and put back over the glow at the end, so the bloom never fogs the pattern."""
    d = blur(disc(cx, cy, r, rgb01.shape[:2]), 0.8)
    red = red_mask(rgb01, (cx, cy), r * 1.05, smin=smin, vmin=vmin)[..., None]
    l = lum(rgb01)[..., None]
    b, kr, kg, kb = heat
    hot = np.clip(np.concatenate([b + l * kr, l * kg, l * kb], -1), 0, 1)               # lit from within: hot red, brightest in the middle
    return rgb01 * (1 - red) + hot * red, d, red[..., 0]


def iris_bloom(out, iris, bloom=1.0, core=0.9):
    """Hot red iris: saturate the red, then red-only bloom at three radii (never washes to pink/white)."""
    ir = iris[..., None]
    out = np.clip(out * (1 - ir * np.array([0.0, 0.35, 0.35], np.float32)) + ir * np.array([0.10, 0.0, 0.0], np.float32), 0, 1)
    out = screen(out, (blur(iris, 3.0) * core)[..., None] * rgbf((255, 30, 25)))
    out = screen(out, (blur(iris, 12.0) * 1.6 * bloom)[..., None] * rgbf((255, 14, 18)) * 0.8)
    out = screen(out, (blur(iris, 34.0) * 2.4 * bloom)[..., None] * rgbf((220, 0, 12)) * 0.6)
    return out


# ------------------------------------------------------------------------------------------------ A: Shisui's Mangekyo
# nr_1187 / ns_0029: Naruto (12) front-on, serious; polygon traced on the real outline (thumbnail_sharingan.POLY_0004)
POLY_1187 = [(548, 190), (452, 194), (565, 76), (500, 0), (1500, 0), (1543, 15), (1450, 88), (1515, 198), (1428, 192), (1424, 250),
             (1428, 300), (1455, 303), (1470, 330), (1470, 380), (1455, 440), (1430, 520), (1405, 590), (1385, 640), (1400, 720),
             (1407, 772), (1450, 800), (1490, 820), (1503, 860), (1503, 935), (1600, 990), (1700, 1080), (380, 1080), (430, 1000),
             (490, 950), (490, 880), (505, 830), (545, 812), (580, 805), (578, 795), (560, 740), (582, 650), (565, 590), (520, 560),
             (497, 500), (493, 440), (498, 380), (505, 340), (545, 345), (542, 300), (545, 250)]
EYE_1187 = (1205.9, 465.5, 45.0)            # the painted iris (sharingan_frames.json ns_0004 / ns_0029)
HALO_0776 = (960.0, 250.0, 724.0)           # Kotoamatsukami: centre + outer radius of the bright ring (source px)


A_LOOK = dict(floor=0.4, sink=0.45, cold=(0.8, 0.87, 1.0), spill=0.7, bloom=2.6, grade=(1.2, 1.16))


def thumb_a(look=None):
    L = dict(A_LOOK, **(look or {}))
    USED["a"] = ["ns_0029 (nr_1187, Mangekyo edit)", "nr_0776 (Kotoamatsukami halo)"]
    s = 0.8
    eye = (1040, 334)
    r = EYE_1187[2] * s
    # background: Shisui's own Kotoamatsukami halo, centred on the eye, graded to blood red on black (Shisui is behind Naruto)
    hs = 1.0
    bg = frame("nr_0776", HALO_0776[:2], eye, hs)
    bg = T.gradient_map(bg, [[0, 0, 0], [10, 1, 3], [34, 2, 7], [72, 5, 11], [128, 16, 20]])
    out = bg * (1 - 0.9 * radial(eye[0] - 10, eye[1] + 330, 230, 520))[..., None]           # Shisui's silhouette sinks to black
    X, Y = T.grid()
    pool = T.smooth(1 - X / 0.5) * T.smooth((Y - 0.18) / 0.45)                                 # dark pool behind the type
    out = out * (1 - 0.72 * pool)[..., None]
    # Naruto
    img, a = cut("ns_0029", POLY_1187, 14, choke=1)
    col, al = place(img, a, EYE_1187[:2], eye, s)
    col = golden(T.grade((col * 255).astype(np.uint8), *L["grade"]), 0.2)
    X1 = np.arange(W, dtype=np.float32)[None, :, None]
    cold = T.smooth((eye[0] - 120 - X1) / 420)                                                  # the side away from the Mangekyo goes cold
    col = col * (1 - cold * (1 - np.array(L["cold"], np.float32)))
    out = T.drop_shadow(out, al, 0.85, (-16, 8), 24)
    out = sticker(out, col, al, rim=(255, 226, 214), rim_w=4, glow=(225, 20, 30), glow_r=30, glow_gain=0.8)
    # light: the face falls off away from the Mangekyo, red light spills from it onto the cheek, the iris blooms
    patt, dk, red = hot_iris(out, eye[0], eye[1], r * 1.02)
    a3 = al[..., None]
    lit = radial(eye[0] - 90, eye[1] + 10, 10.0 * r, 6.0 * r)
    out = out * (1 - a3 * (1 - (L["floor"] + (1 - L["floor"]) * lit)[..., None]))
    Yp = np.arange(H, dtype=np.float32)[:, None, None]
    out = out * (1 - a3 * L["sink"] * T.smooth((eye[1] - 60 - Yp) / 150))                  # headband and hair sink
    out = out * (1 - a3 * 0.42 * T.smooth((Yp - eye[1] - 70) / 220))                       # mouth and collar sink: light on the eyes
    hair = blur(hue_mask(out, 18, 40, smin=70, vmin=25), 1.0)[..., None] * a3                   # shadowed yellow goes amber, not olive
    hair = hair * T.smooth((0.55 - out.max(axis=2, keepdims=True)) / 0.3)
    out = out * (1 - hair * np.array([0.0, 0.1, 0.3], np.float32)) + hair * np.array([0.03, 0.0, 0.0], np.float32)
    shifted = cv2.warpAffine(al, np.float32([[1, 0, -8], [0, 1, 6]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
    out = screen(out, (blur(np.clip(al - shifted, 0, 1), 2.0) * 0.8)[..., None] * rgbf((255, 40, 30)))    # red rim from the halo
    sp = radial(eye[0] - 4, eye[1] + 2.4 * r, 3.6 * r, 4.4 * r) * 0.8 + radial(eye[0], eye[1], 2.2 * r) * 0.7
    out = screen(out, (sp * al)[..., None] * rgbf((255, 50, 32)) * L["spill"])
    out = iris_bloom(out, red * al, bloom=L["bloom"], core=0.7)
    k = (dk * 0.96)[..., None]
    out = out * (1 - k) + patt * k
    out = vignette(out, 0.42)
    im = to_img(out)
    text_block(im, [("SHISUI'S", WHITE, 160, 520, (170, 20, 20)), ("MANGEKYO", YELLOW, 200, 600, (170, 20, 20))], (30, 702),
               angle=-3, gap=-62, stroke=13, ref="bl")
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ B: he kept it shut
IRIS_1265 = (956.0, 557.0, 285.0)         # Sasuke's Sharingan (centre, radius of the dark outer ring)
# nr_2561: Naruto (12), eyes squeezed shut, teeth gritted, lying on the grass.  A hull round head + headband tail (the healing hands and
# their light stay out); inside it the grass and its shadow are keyed out by colour, flooded in from outside the hull only, so the line
# art inside the face (the same dark green as the shadow) stays.
HULL_2561 = [(180, 0), (900, 0), (900, 200), (880, 300), (870, 400), (820, 440), (760, 470), (700, 490), (640, 520), (560, 520),
             (500, 500), (430, 470), (330, 470), (250, 440), (180, 380), (160, 200)]
CUT_2561 = [(900, 330), (870, 400), (820, 440), (760, 470), (700, 490), (640, 520), (560, 520), (500, 500), (430, 470), (330, 470),
            (250, 440), (150, 400), (150, 1080), (900, 1080)]         # below the hull's bottom edge: the head dissolves toward it
FACE_2561 = (640.0, 300.0)                # between the shut eyes
_KEY = {}


def key_cut(vid, hull, h0, h1, smin):
    """Subject = hull minus the background colour (hue h0..h1, saturation > smin) connected to the outside of the hull."""
    key = (vid, tuple(hull), h0, h1, smin)
    if key not in _KEY:
        img = T.load(vid)
        hm = np.zeros(img.shape[:2], np.uint8)
        cv2.fillPoly(hm, [np.array(hull, np.int32)], 1)
        hm[:2] = 0
        hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(int)
        bgl = (((hsv[..., 0] >= h0) & (hsv[..., 0] <= h1) & (hsv[..., 1] > smin)) | (hm == 0)).astype(np.uint8)
        _, lab = cv2.connectedComponents(bgl, connectivity=4)
        outside = np.unique(lab[hm == 0])
        fg = ((hm > 0) & ~np.isin(lab, outside[outside > 0])).astype(np.uint8)
        el = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))
        fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, el(9))
        fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, el(5))
        n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
        fg = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats((1 - fg).astype(np.uint8))
        bgc = (hsv[..., 0] >= h0) & (hsv[..., 0] <= h1) & (hsv[..., 1] > smin)
        for i in range(1, n):                        # close small holes (line-art gaps), not pockets of background between spikes
            if st[i, 4] < 5000 and bgc[lab == i].mean() < 0.5:
                fg[lab == i] = 1
        fg = cv2.erode(fg & hm, el(3))
        al = np.clip((blur(fg.astype(np.float32), 1.0) - 0.5) * 2.2 + 0.5, 0, 1)
        _KEY[key] = (img, al)
    return _KEY[key]


def dissolve(a, poly, reach):
    """Alpha fades to 0 over `reach` px toward the region `poly` (source px): a cut edge that melts instead of a hard line."""
    m = np.ones(a.shape, np.uint8)
    cv2.fillPoly(m, [np.array(poly, np.int32)], 0)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    return a * T.smooth(d / reach)


def shade_holes(img, a, max_area, color):
    """Small pockets of background inside a cut-out (the gap between ear and headband) become subject, painted in shadow colour:
    a sticker rim drawn round a tiny hole only looks like a tear."""
    m = (a > 0.5).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(1 - m, connectivity=4)
    hole = np.zeros(m.shape, np.float32)
    for i in range(1, n):
        x, y, w, h, ar = st[i]
        if ar < max_area and x > 0 and y > 0 and x + w < m.shape[1] and y + h < m.shape[0]:
            hole[lab == i] = 1
    hole = cv2.dilate(hole, np.ones((3, 3), np.uint8))
    hb = blur(hole, 0.8)[..., None]
    img = (img.astype(np.float32) * (1 - hb) + np.array(color, np.float32) * hb).astype(np.uint8)
    return img, np.maximum(a, blur(hole, 0.8))


def ink_outline(out, al, w=3, amount=0.9, color=(6, 6, 12)):
    """A dark line round a cut-out whose own outer line was keyed away with the background."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * w + 1, 2 * w + 1))
    ring = np.clip(blur(cv2.dilate(al, k), 0.8) - al, 0, 1) * amount
    return out * (1 - ring[..., None]) + rgbf(color) * ring[..., None]


def thumb_b():
    USED["b"] = ["nr_1265 (Sasuke's Sharingan)", "nr_2561 (Naruto, eyes shut)", "nr_2602 (Valley of the End)"]
    Xp, Yp = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    # left: Sasuke's eye; skin and sclera go night-cold, the iris keeps its own red and pattern and glows
    ix, iy, ir = IRIS_1265
    s = 0.6
    edst = (300, 350)
    E = frame("nr_1265", (ix, iy), edst, s)
    skin = T.gradient_map(E, [[2, 3, 8], [12, 16, 30], [40, 50, 78], [140, 152, 186]])
    rr = np.hypot(Xp - edst[0], Yp - edst[1])
    skin = skin * (0.28 + 0.72 * np.exp(-(rr / 400) ** 2))[..., None]
    iris = blur(disc(edst[0], edst[1], ir * s * 0.99, (H, W)), 0.8)
    ic = np.clip(T.grade((E * 255).astype(np.uint8), 1.25, 1.35) * rgbf((255, 205, 205)) * 1.12, 0, 1)
    L = skin * (1 - iris[..., None]) + ic * iris[..., None]
    hot = iris * red_mask(E, edst, ir * s, smin=80, vmin=50)
    patt, dk, _ = hot_iris(L, edst[0], edst[1], ir * s * 0.99, smin=80, vmin=50, heat=(0.1, 2.1, 0.32, 0.32))
    L = screen(L, (blur(hot, 14.0) * 1.2)[..., None] * rgbf((255, 14, 18)) * 0.55)
    L = screen(L, (blur(hot, 40.0) * 1.8)[..., None] * rgbf((220, 0, 12)) * 0.45)
    k = (dk * 0.9)[..., None]
    L = L * (1 - k) + patt * k                                                                    # tomoe and pupil stay black
    # right: the Valley at night, the First Hokage's statue behind Naruto
    V = frame("nr_2602", (1180, 130), (1150, 120), 0.92)                                         # the First Hokage's statue, top right
    V = T.gradient_map(V, [[2, 3, 9], [10, 17, 34], [34, 52, 86], [120, 150, 200]])
    V = V * (0.45 + 0.55 * radial(1150, 150, 260, 330))[..., None]                               # moonlight on the statue's head and hand
    V = V * (1 - 0.8 * np.exp(-((Xp - 915) / 110) ** 2) * T.smooth((Yp - 250) / 120))[..., None]   # the falls under his chin go dark
    R = glow_at(V, 880, 200, 300, (50, 110, 230), 0.55, ry=240)                                  # cold backlight behind Naruto
    img, a = key_cut("nr_2561", HULL_2561, 38, 95, 80)
    img, a = crisp(img), dissolve(a, CUT_2561, 110)
    ns = 0.76
    fdst = (924, 200)
    col, al = place(img, a, FACE_2561, fdst, ns, rot=-18)
    col = T.grade((col * 255).astype(np.uint8), 1.12, 1.05)
    col = col * (0.62 + 0.38 * radial(fdst[0] - 20, fdst[1], 300, 260))[..., None] * rgbf((236, 240, 255))
    R = T.drop_shadow(R, al, 0.8, (12, 10), 20)
    R = ink_outline(R, al, 3)
    R = sticker(R, col, al, rim=(190, 220, 255), rim_w=0, glow=(80, 150, 255), glow_r=30, glow_gain=0.6)
    edge = np.clip(al - cv2.warpAffine(al, np.float32([[1, 0, 6], [0, 1, 0]]), (W, H)), 0, 1)      # Chidori light from the seam side
    R = screen(R, (blur(edge, 1.6) * 0.9)[..., None] * rgbf((140, 200, 255)))
    sx = 640 + (600 - 640) * (Yp / H)
    m = T.smooth((Xp - sx) / 3.0 * 0.5 + 0.5)
    out = L * (1 - m[..., None]) + R * m[..., None]
    band = np.exp(-(((Xp - sx) / 3.5) ** 6)).astype(np.float32)
    out = screen(out, blur(band, 16)[..., None] * rgbf((110, 170, 255)) * 1.4)
    fl = T.smooth((Yp - 300) / 160) * m * 0.95 + T.smooth((Yp - 560) / 160) * (1 - m) * 0.5       # dark floor under the type
    out = out * (1 - 0.9 * fl[..., None])
    out = vignette(out, 0.35)
    out = out * (1 - band[..., None]) + band[..., None] * rgbf((225, 238, 255))
    im = to_img(out)
    text_block(im, [("HE KEPT IT", WHITE, 112, 600, (170, 20, 20)), ("SHUT.", YELLOW, 212, 600, (170, 20, 20))], (958, 710),
               angle=-2, gap=-78, stroke=12, align="center", ref="bc")
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ C: NOT YET.
IRIS_2409 = (958.0, 538.0, 212.0)
# ns_0012 (nr_0073): Naruto gritting his teeth, looking up, red left eye; head, collar and shoulders (the examinees stay out)
POLY_0073 = [(470, 120), (490, 50), (560, 40), (585, 0), (657, 0), (673, 20), (695, 0), (772, 0), (790, 36), (866, 0), (870, 0),
             (890, 30), (960, 60), (930, 120), (985, 140), (950, 200), (935, 250), (915, 300), (1000, 420), (1110, 540), (1140, 700),
             (1170, 860), (370, 860), (370, 470), (470, 330), (480, 250), (470, 210)]        # notches of desk between the top spikes stay out
EYE_0073 = (792.0, 370.4, 22.5)
DESK_0073 = ((13, 40, 40, 170, 40, 215), (0, 8, 30, 90, 60, 140, (0, 0, 470, 420)))      # desks; the examinee's maroon sleeve


def thumb_c():
    USED["c"] = ["nr_2409 (Itachi's Mangekyo)", "ns_0012 (nr_0073, tomoe edit)"]
    Xp, Yp = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    ix, iy, ir = IRIS_2409
    s = 0.62
    edst = (900, 250)
    E = frame("nr_2409", (ix, iy), edst, s)
    l = lum(E)
    skin = T.gradient_map(E, [[0, 0, 0], [8, 6, 16], [30, 22, 44], [96, 80, 120]])
    rr = np.hypot(Xp - edst[0], Yp - edst[1])
    skin = skin * (0.3 + 0.7 * np.exp(-(rr / 460) ** 2))[..., None]
    iris = blur(disc(edst[0], edst[1], ir * s * 0.985, (H, W)), 0.8)
    ic = np.dstack([np.clip(l * 1.75, 0, 1), l * 0.10, l * 0.12])
    out = skin * (1 - iris[..., None]) + ic * iris[..., None]
    out = eye_glow(out, iris * T.smooth((l - 0.25) / 0.2), (255, 20, 20), bloom=0.9, core=0.25)
    # Naruto
    img, a = cut("ns_0012", POLY_0073, 16, choke=1, kill=DESK_0073)
    img, a = shade_holes(img, a, 1500, (14, 20, 46))
    a = np.clip((blur(a, 1.6) - 0.5) * 2.4 + 0.5, 0, 1)                                         # smoother contour under the rim
    ns = 0.95
    ndst = (390, 345)
    col, al = place(img, a, EYE_0073[:2], ndst, ns)
    col = golden(T.grade((col * 255).astype(np.uint8), 1.1, 1.05), 0.16)
    al = al * (1 - T.smooth((Yp - 640) / 80))
    col = col * (0.5 + 0.5 * radial(ndst[0] - 60, ndst[1], 300, 260))[..., None]
    out = T.drop_shadow(out, al, 0.8, (14, 10), 20)
    out = sticker(out, col, al, rim=(255, 236, 228), rim_w=3, glow=(200, 20, 30), glow_r=26, glow_gain=0.7)
    niris = red_mask(out, ndst, EYE_0073[2] * ns * 1.3) * al
    out = iris_bloom(out, niris, bloom=0.7)
    out = vignette(out, 0.4)
    im = to_img(out)
    text_block(im, [("NOT YET.", WHITE, 230, 640, (170, 20, 20))], (1250, 700), angle=-2, gap=-70, stroke=14, ref="br")
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ output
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
