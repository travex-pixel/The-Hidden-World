"""Thumbnails for Film A, "What If Naruto Trained For 100,000 YEARS? (100,000 Clones vs PAIN)" (Part 3).

    python -m copycat.thumbnail_100000y [a|b|c ...]
        ->  releases/copycat/naruto-1000y-part3/thumbnail_{a,b,c}.png/.jpg + thumbnails_sheet.jpg

Every picture element is a real vault still or a vault edit of real stills (sc_0006 = the scene builder's sea of real Sage-Mode
clones); we only cut out (rembg isnet-anime through copycat.scene.get_matte), scale, grade, glow and composite.  The gold
"YEARS TRAINED 100,000" plate is drawn by the film's own odometer (copycat.scoreboard.ScoreboardPainter), progress bar full.

    A  (A1) "100,000 vs PAIN": Naruto gritting his teeth at the front of his own clones (nr_2999, the frame's clones kept), the
       sea of Sage-Mode clones to the horizon behind him (sc_0006), and on the ridge under a blood-red sky the six Paths of Pain
       (nr_2950) as black silhouettes, the Rinnegan the only cold light.
    B  (A2, reworked) "JIRAIYA LIVES": Naruto in tears (nr_2789, the news of Jiraiya's death in the show, haze levelled out)
       beside Jiraiya, alive and smirking (nr_2546), warm light behind him: the tears read as joy.
    C  (own) "ONE PUNCH.": Pain's Deva Path taking Naruto's fist (nr_2824), face folding in, Rinnegan lit, impact rays kept
       off the face, the white flash behind turned orange-hot.
"""
from __future__ import annotations

import json
import math
import sys

import cv2
import numpy as np
from PIL import Image

from . import scene as SC
from . import scoreboard as SB
from . import thumbnail as T
from .thumbnail_10000y import (blur, disc, eye_glow, frame, glow_at, golden, hue_mask, jpg_under, lum, radial, rays, rgbf,
                               screen, text_block, to_img, vignette)

ROOT = T.ROOT
W, H = T.W, T.H
T.FRANCHISE = "naruto"
OUT = ROOT / "releases/copycat/naruto-1000y-part3"

YELLOW = (255, 214, 28)
GOLD = (255, 190, 20)
WHITE = (255, 255, 255)
PURPLE = (176, 120, 255)
RED = (230, 24, 30)
USED = {}
BAN = {"nr_2317", "nr_0755", "nr_0728", "nr_0756", "nr_1193", "nr_1141", "nr_1502", "nr_0482", "nr_1616", "nr_1251", "nr_1512"}


# ------------------------------------------------------------------------------------------------ shared helpers (film B imports these)
def src(vid):
    assert vid not in BAN, vid
    return SC.load_rgb(vid)


_MAT = {}


def matte(vid, box=(0, 0, 1, 1), cut=None, keep=None, erode=0.6):
    """isnet-anime matte of the real frame (copycat.scene.get_matte; cached under assets/cache/naruto/mattes), largest figure kept;
    `cut` / `keep` polygons in source px (scene.py takes fractions).  Returns (rgb01 decontaminated, alpha), both full source size."""
    key = (vid, tuple(box), json.dumps(cut), json.dumps(keep), erode)
    if key not in _MAT:
        h, w = src(vid).shape[:2]
        frac = lambda polys: [[[round(x / w, 5), round(y / h, 5)] for x, y in poly] for poly in polys]
        spec = {"method": "isnet", "box": list(box), "largest": True, "erode": erode}
        if cut:
            spec["cut"] = frac(cut)
        if keep:
            spec["keep"] = frac(keep)
        a = SC.get_matte(vid, spec)
        rgb = src(vid).astype(np.float32) / 255
        _MAT[key] = (SC.defringe(rgb, a), a)
    return _MAT[key]


def put(rgb01, a, src_pt, dst, scale, rot=0.0):
    """Cut-out onto the canvas: source px `src_pt` lands on canvas `dst`."""
    return T.warp_rgba((np.clip(rgb01, 0, 1) * 255).astype(np.uint8), a, src_pt, dst, scale, rot, False)


def over(out, col, al):
    return out * (1 - al[..., None]) + col * al[..., None]


def gmap(x, stops):
    return T.gradient_map(x, stops)


def grade(x, contrast=1.1, sat=1.1):
    return T.grade((np.clip(x, 0, 1) * 255).astype(np.uint8), contrast, sat)


def rim(out, al, dx, dy, color, k=1.0, r=1.6):
    """Light on the matte edge facing (dx, dy)."""
    sh = cv2.warpAffine(al, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
    e = np.clip(al - sh, 0, 1)
    return screen(out, (blur(e, r) * k)[..., None] * rgbf(color))


def ink_ring(out, al, w=3, amount=0.9, color=(4, 4, 8)):
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * w + 1, 2 * w + 1))
    ring = np.clip(blur(cv2.dilate(al, k), 0.8) - al, 0, 1) * amount
    return out * (1 - ring[..., None]) + rgbf(color) * ring[..., None]


def badge(img, pos, scale, spec, draw_t=30.0):
    """The film's own odometer plate (copycat.scoreboard), plate top-left at canvas `pos`.  The painter docks the plate at its corner
    of a 1080p-design frame, so it draws on a padded copy of the region around `pos` and the result is pasted back."""
    r = scale
    Hv, Wv = int(round(1080 * r)), int(round(1920 * r))
    painter = SB.ScoreboardPainter(Wv, Hv, spec)
    cx, cy = SB.CORNER[0] * r, SB.CORNER[1] * r
    x0, y0 = int(round(pos[0] - cx)), int(round(pos[1] - cy))
    cw, ch = min(Wv, int(900 * r)), min(Hv, int(420 * r))
    s = np.asarray(img.convert("RGB"))
    pad = np.zeros((Hv, Wv, 3), np.uint8)
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + cw, W), min(y0 + ch, H)
    pad[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] = s[Y0:Y1, X0:X1]
    painter.draw(pad, draw_t)
    o = s.copy()
    o[Y0:Y1, X0:X1] = pad[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    img.paste(Image.fromarray(o).convert("RGBA"))
    rect = painter.rect(draw_t)
    return (rect[0] + x0, rect[1] + y0, rect[2] + x0, rect[3] + y0)


def gold_badge(img, pos=(26, 22), scale=0.86):
    return badge(img, pos, scale, dict(start_years=100000, style="gold", gold_from_start=True, moment_years=100000,
                                       label="YEARS TRAINED", progress={"from": 0, "to": 100000}))


def fade_edge(a, x0, x1, axis=1):
    """Alpha *= ramp from 1 at x0 to 0 at x1 (source px, along `axis`)."""
    n = a.shape[axis]
    t = np.arange(n, dtype=np.float32)
    r = T.smooth((t - x1) / (x0 - x1)) if x0 != x1 else np.ones(n, np.float32)
    return a * (r[None, :] if axis == 1 else r[:, None])


def sheet(ims):
    pad = 20
    cv = Image.new("RGB", (W * len(ims) + pad * (len(ims) + 1), H + 180 + pad * 3), (18, 18, 22))
    for i, im in enumerate(ims):
        x = pad + i * (W + pad)
        cv.paste(im, (x, pad))
        cv.paste(im.resize((320, 180), Image.LANCZOS), (x + 20, H + pad * 2))
        cv.paste(im.resize((160, 90), Image.LANCZOS), (x + 20 + 320 + 40, H + pad * 2))
    return cv


def run(builders, out_dir, used, argv=None):
    argv = sys.argv[1:] if argv is None else argv
    only = [k for k in argv if k in builders] or list(builders)
    out_dir.mkdir(parents=True, exist_ok=True)
    for k in only:
        im = builders[k]()
        im.save(out_dir / f"thumbnail_{k}.png", optimize=True)
        jpg_under(im, out_dir / f"thumbnail_{k}.jpg")
    ims = [Image.open(out_dir / f"thumbnail_{k}.png").convert("RGB") for k in builders if (out_dir / f"thumbnail_{k}.png").exists()]
    sheet(ims).save(out_dir / "thumbnails_sheet.jpg", quality=90)
    for p in sorted(out_dir.glob("thumbnail*.jpg")):
        print(p.name, p.stat().st_size // 1024, "KB")
    print(json.dumps(used))


# ------------------------------------------------------------------------------------------------ A: 100,000 vs PAIN
EYES_2999 = ((926, 849), (1183, 849))            # Naruto's irises (source px, 2400x1383)
CUT_2999 = [[(0, 0), (150, 0), (150, 560), (0, 560)]]     # a clone's hair sliced by the frame edge, top left
EYES_2950 = ((243, 175), (578, 205), (941, 178), (1212, 202), (1510, 178), (1807, 178))   # between each Path's eyes


def rinnegan_glow(out, centers, sep, color=PURPLE, k=1.0):
    m = np.zeros((H, W), np.float32)
    for (x, y) in centers:
        for dx in (-sep / 2, sep / 2):
            m = np.maximum(m, disc(x + dx, y, max(2.2, sep * 0.2), (H, W)))
    out = screen(out, (blur(m, 1.0) * 1.0 * k)[..., None] * rgbf((235, 215, 255)))
    return eye_glow(out, m, color, bloom=1.3 * k, core=0.6)


def thumb_a(P=None):
    P = dict(dict(nx=925, ny=410, ns=0.6, px=-6, py=228, ps=0.36, horizon=330, words=1), **(P or {}))
    USED["a"] = ["nr_2999 (Naruto + his clones)", "sc_0006 (sea of sage clones, vault edit)", "nr_2950 (six Paths of Pain)", "badge"]
    X, Y = T.grid()
    Xp, Yp = X * W, Y * H
    # sky + sea: sc_0006 graded to a blood-red dusk; the far clones sink into it
    hz = P["horizon"]
    bg = frame("sc_0006", (960, 360), (640, hz + 10), 1.0)
    sky = T.smooth((Yp - hz) / -50)[..., None]                                                       # 1 above the hills
    red_sky = gmap(bg, [[10, 0, 2], [80, 6, 6], [190, 30, 10], [255, 130, 40]])
    red_sky = red_sky * (0.45 + 0.55 * T.smooth(Yp / hz))[..., None]
    sea = grade(bg, 1.15, 1.25) * rgbf((255, 205, 175))
    sea = sea * (0.4 + 0.6 * T.smooth((Yp - hz) / 300))[..., None]                                    # far rows dark
    out = sky * red_sky + (1 - sky) * sea
    out = glow_at(out, 360, hz - 30, 620, (255, 90, 10), 0.9, ry=170)                                 # sun behind the ridge
    # six Paths on the ridge: dark, cold, red rim from the sky, Rinnegan the cold light
    prgb, pa = matte("nr_2950", erode=1.0)
    pa = fade_edge(pa, 300, 440, axis=0)
    pc, pal = put(prgb, pa, (0, 175), (P["px"], P["py"]), P["ps"])
    pc = grade(pc, 1.2, 0.9) * rgbf((150, 120, 150))
    out = T.drop_shadow(out, pal, 0.6, (0, 0), 16)
    out = over(out, pc, pal)
    out = rim(out, pal, 0, 3, (255, 110, 50), 1.3)
    out = rinnegan_glow(out, [(P["px"] + x * P["ps"], P["py"] + (y - 175) * P["ps"]) for x, y in EYES_2950], 52 * P["ps"])
    # Naruto at the front of his clones; the left clone cut, his shoulder melting into the sea
    nrgb, na = matte("nr_2999", cut=CUT_2999)
    mid = ((EYES_2999[0][0] + EYES_2999[1][0]) / 2, EYES_2999[0][1])
    na = fade_edge(na, 720, 470)
    col, al = put(nrgb, na, mid, (P["nx"], P["ny"]), P["ns"])
    col = golden(grade(col, 1.12, 1.15), 0.08)
    lit = radial(P["nx"], P["ny"] + 20, 380, 330)
    col = col * (0.5 + 0.5 * lit)[..., None] * rgbf((255, 236, 222))
    out = T.drop_shadow(out, al, 0.75, (-12, 8), 20)
    out = over(out, col, al)
    out = rim(out, al, 6, 4, (255, 120, 40), 1.2)
    pool = T.smooth(1 - Xp / 640) * T.smooth((Yp - 400) / 200)                                       # dark under the type
    out = out * (1 - 0.45 * pool[..., None])
    out = grade(out, 1.06, 1.15)
    out = vignette(out, 0.35)
    im = to_img(out)
    lines = [("100,000", YELLOW, 230, 640, (255, 90, 10))]
    if P["words"] > 1:
        lines.append(("vs PAIN", WHITE, 120, 420, (120, 40, 200)))
    text_block(im, lines, (24, 700), angle=-3, gap=-60, stroke=13, ref="bl")
    gold_badge(im)
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ B: JIRAIYA LIVES
EYES_2506 = ((569, 373), (1351, 373), 60)         # Sage Mode ECU: iris centres, iris radius (source px)
EYES_2537 = ((1235, 450), (1430, 450))            # Jiraiya (Sage Mode fight with Pain, bloodied), eyes


def sage_eyes(out, eyes, r, k=1.0):
    """The toad eyes: amber irises + orange pigment, bloomed (the glowing focal point)."""
    m = np.zeros((H, W), np.float32)
    for (x, y) in eyes:
        m = np.maximum(m, disc(x, y, r, (H, W)))
    iris = m * hue_mask(out, 10, 32, smin=90, vmin=90)
    out = screen(out, (blur(iris, 1.5) * 0.5 * k)[..., None] * rgbf((255, 200, 80)))
    return eye_glow(out, iris, (255, 140, 20), bloom=1.0 * k, core=0.35)


EYES_2546 = ((878, 329), (1056, 329))            # Jiraiya, alive, the smirk (nr_2546)
CORE_1257 = (860, 380)                            # Jiraiya under Pain's rods: the death the show gave him (nr_1257)


def brush_x(cx, cy, size, width, seed=5):
    """A hand-thrown red X (two tapered, slightly bent strokes, drawn at 4x): the death that does not happen."""
    ss = 4
    m = np.zeros((H * ss, W * ss), np.uint8)
    rng = np.random.default_rng(seed)
    for sgn in (1, -1):
        p0 = np.array([cx - size * 0.5, cy - sgn * size * 0.5])
        p1 = np.array([cx + size * 0.5, cy + sgn * size * 0.5])
        bend = rng.uniform(-0.06, 0.06) * size
        for t in np.linspace(0, 1, 90):
            p = p0 + (p1 - p0) * t + np.array([0, bend * math.sin(math.pi * t)])
            r = width * (0.35 + 0.65 * math.sin(math.pi * min(1, t * 1.15)) ** 0.6)
            cv2.circle(m, (int(p[0] * ss), int(p[1] * ss)), int(r * ss / 2), 255, -1, cv2.LINE_AA)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


EYES_2789 = ((610, 212), (900, 290))             # Naruto crying (ep. 153, the news of Jiraiya's death; nr_2789, 1364x768)


def thumb_b(P=None):
    P = dict(dict(nx=330, ny=235, ns=0.82, jx=1010, jy=222, js=0.68, one_line=True), **(P or {}))
    USED["b"] = ["nr_2789 (Naruto in tears)", "nr_2546 (Jiraiya, alive)", "badge"]
    Xp, Yp = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    # Naruto in tears: the frame's haze levelled out, warm, the tears catching the light
    nm = ((EYES_2789[0][0] + EYES_2789[1][0]) / 2, (EYES_2789[0][1] + EYES_2789[1][1]) / 2)
    N = frame("nr_2789", nm, (P["nx"], P["ny"]), P["ns"])
    lo = np.percentile(N.reshape(-1, 3), 0.5, axis=0)
    N = np.clip((N - lo) / (1 - lo), 0, 1) ** 1.25
    N = golden(grade(N, 1.22, 1.3), 0.06)
    tear = T.smooth((lum(N) - 0.8) / 0.12) * (1 - hue_mask(N, 15, 40, smin=60, vmin=60))           # the tears catch the light
    N = screen(N, (blur(tear, 2.5) * 0.9)[..., None] * rgbf((200, 230, 255)))
    N = N * (0.5 + 0.5 * radial(P["nx"] + 20, P["ny"] + 120, 420, 380))[..., None]
    out = N * (1 - 0.85 * T.smooth((Xp - (P["nx"] + 330)) / 160))[..., None]                     # the bench behind him goes dark
    out = glow_at(out, P["jx"], P["jy"] + 40, 460, (255, 140, 30), 0.7, ry=380)                     # warm light behind Jiraiya
    # Jiraiya, alive
    jrgb, ja = matte("nr_2546")
    ja = fade_edge(ja, 860, 1080, axis=0)
    jm = ((EYES_2546[0][0] + EYES_2546[1][0]) / 2, EYES_2546[0][1])
    col, al = put(jrgb, ja, jm, (P["jx"], P["jy"]), P["js"])
    col = grade(col, 1.12, 1.18) * rgbf((255, 244, 230))
    col = col * (0.65 + 0.35 * radial(P["jx"], P["jy"] + 60, 380, 380))[..., None]
    out = T.drop_shadow(out, al, 0.85, (-16, 10), 24)
    out = over(out, col, al)
    out = rim(out, al, -6, 0, (255, 200, 120), 1.2)
    out = vignette(out, 0.33)
    im = to_img(out)
    if P["one_line"]:
        text_block(im, [("JIRAIYA LIVES", YELLOW, 150, 820, (255, 90, 10))], (24, 704), angle=-2, gap=-60, stroke=13, ref="bl")
    else:
        text_block(im, [("JIRAIYA", WHITE, 130, 540, (190, 0, 10)), ("LIVES", YELLOW, 210, 520, (255, 90, 10))], (26, 704),
                   angle=-3, gap=-60, stroke=13, ref="bl")
    gold_badge(im)
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ C: ONE PUNCH
EYES_2824 = ((1241, 350, 62), (1619, 624, 62))    # Pain's Rinnegan, mid-impact (nr_2824)
HIT_2824 = (700, 430)                             # where the fist lands: the cheek folds in (source px)


def thumb_c(P=None):
    P = dict(dict(cx=820, cy=372, s=0.76, rot=0.0, hit=1.0, words=2), **(P or {}))
    USED["c"] = ["nr_2824 (Pain's Deva Path taking the punch)", "badge"]
    X, Y = T.grid()
    Xp, Yp = X * W, Y * H
    out = frame("nr_2824", (1300, 520), (P["cx"], P["cy"]), P["s"])
    sky = T.smooth((lum(out) - 0.82) / 0.1) * (1 - hue_mask(out, 5, 30, smin=40, vmin=40))               # the white flash behind
    sky = sky * T.smooth((620 - Xp) / 80) * T.smooth((330 - Yp) / 60)
    out = out * (1 - sky[..., None]) + sky[..., None] * gmap(out, [[120, 20, 0], [255, 120, 20], [255, 200, 90]])
    out = np.clip((out - 0.06) / 0.94, 0, 1) ** 1.1
    out = grade(out, 1.25, 1.35)
    hx, hy = P["cx"] + (HIT_2824[0] - 1300) * P["s"], P["cy"] + (HIT_2824[1] - 520) * P["s"]
    # red-hot impact: the air around the blow goes orange, rays burst from the cheek, a white-hot core
    heat = radial(hx, hy, 520, 420)
    out = out * (1 - 0.25 * heat[..., None]) + heat[..., None] * out * rgbf((255, 150, 80)) * 0.25
    pre = out
    out = rays(out, (hx, hy), (255, 200, 120), 0.6 * P["hit"], n=56, seed=9, r0=60, width=0.03)
    face = radial(P["cx"] + 40, P["cy"] + 40, 330, 300)                                            # rays stay off the face
    out = out * (1 - face[..., None]) + pre * face[..., None]
    out = glow_at(out, hx, hy, 130, (255, 240, 200), 0.9 * P["hit"])
    out = glow_at(out, hx, hy, 300, (255, 120, 20), 0.6 * P["hit"])
    # Rinnegan: the cold light in a hot frame
    em = np.zeros((H, W), np.float32)
    for (x, y, r) in EYES_2824:
        em = np.maximum(em, disc(P["cx"] + (x - 1300) * P["s"], P["cy"] + (y - 520) * P["s"], r * P["s"], (H, W)))
    out = eye_glow(out, em * hue_mask(out, 115, 165, smin=25, vmin=60), PURPLE, bloom=0.8, core=0.2)
    pool = T.smooth(1 - Xp / 520) * T.smooth((Yp - 330) / 200)                                       # dark under the type
    out = out * (1 - 0.6 * pool[..., None])
    out = vignette(out, 0.3)
    im = to_img(out)
    text_block(im, [("ONE", WHITE, 170, 420, (255, 90, 10)), ("PUNCH.", YELLOW, 210, 560, (255, 90, 10))], (26, 702),
               angle=-4, gap=-60, stroke=13, ref="bl")
    gold_badge(im)
    return im.convert("RGB")


BUILDERS = {"a": thumb_a, "b": thumb_b, "c": thumb_c}


def main(argv=None):
    run(BUILDERS, OUT, USED, argv)


if __name__ == "__main__":
    main()
