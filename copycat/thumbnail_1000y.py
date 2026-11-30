"""Thumbnails for "What If Naruto Trained For 1,000 YEARS With Shadow Clones? (Part 1)".

    python -m copycat.thumbnail_1000y            ->  releases/copycat/naruto-1000y-part1/thumbnail_{a,b,c}.png/.jpg + thumbnails_sheet.jpg

Every picture is a real vault still from the naruto-1000y-s* whitelists (crop / cut-out / grade / glow / composite only).
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import thumbnail as T
from .fonts import font

ROOT = T.ROOT
W, H = T.W, T.H
T.FRANCHISE = "naruto"
OUT = ROOT / "releases/copycat/naruto-1000y-part1"

YELLOW = (255, 214, 28)
WHITE = (255, 255, 255)
ORANGE = (255, 122, 26)
CYAN = (90, 200, 255)
GOLD = (255, 205, 72)

USED = {}


def src(vid):
    return T.load(vid)


def cover(vid, focus, height, dst, flip=False, blur=0.0):
    """Full-canvas placement of a still: source `focus` (norm) lands on canvas `dst` (norm); height = image height / canvas height."""
    img = src(vid)
    if flip:
        img = img[:, ::-1]
        focus = (1 - focus[0], focus[1])
    ih, iw = img.shape[:2]
    s = H * height / ih
    M = np.float32([[s, 0, dst[0] * W - focus[0] * iw * s], [0, s, dst[1] * H - focus[1] * ih * s]])
    out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) / 255
    return T.blur(out, blur) if blur else out


def rgbf(c):
    return np.array(c, np.float32) / 255


def tint(x, color, amt):
    """Multiply-ish colour grade toward `color` keeping luminance."""
    lum = (x @ np.float32([0.3, 0.55, 0.15]))[..., None]
    return x * (1 - amt) + lum * rgbf(color) * 1.7 * amt


def glow(out, center, rx, ry, color, gain):
    X, Y = T.grid()
    r2 = ((X - center[0]) / rx) ** 2 + ((Y - center[1]) / ry) ** 2
    return T.screen(out, np.exp(-r2 * 2.2)[..., None] * rgbf(color) * gain)


def rays(out, center, color, gain, n=44, seed=3, r0=160):
    X, Y = T.grid()
    cx, cy = center[0] * W, center[1] * H
    ang = np.arctan2(Y * H - cy, X * W - cx)
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.28, n)
    wd = rng.uniform(0.35, 1.0, n)
    m = np.zeros((H, W), np.float32)
    for i in range(n):
        a0 = 2 * np.pi * i / n + ph[i] * 0.05
        d = np.abs(((ang - a0 + np.pi) % (2 * np.pi)) - np.pi)
        m = np.maximum(m, (d < 0.03 * wd[i]).astype(np.float32) * rng.uniform(0.4, 1))
    rr = np.hypot(X * W - cx, Y * H - cy)
    m = T.blur(m * T.smooth((rr - r0) / 200) * (1 - 0.45 * T.smooth(rr / 1100)), 1.2)
    return T.screen(out, m[..., None] * rgbf(color) * gain)


def vignette(out, strength=0.55):
    X, Y = T.grid()
    v = 1 - strength * T.smooth(np.sqrt(((X - 0.5) * 1.1) ** 2 + ((Y - 0.5) * 1.25) ** 2) * 1.3 - 0.3)
    return out * v[..., None]


def cutout(out, vid, poly, src_pt, dst, scale, rim=WHITE, rim_w=6, glow_c=None, glow_gain=0.9, glow_r=30, grade=(1.1, 1.18), band=34, flip=False):
    img, a = T.cutout_alpha(vid, poly, band)
    col, al = T.warp_rgba(img, a, src_pt, (dst[0] * W, dst[1] * H), scale, 0, flip)
    col = T.grade((col * 255).astype(np.uint8), *grade)
    return T.sticker(out, col, al, rim, rim_w, glow_c, glow_r, glow_gain), al


def text(img, lines, pos, angle=-3, gap=-90, stroke=12):
    """lines: [(text, fill, size, maxw, glow)]  -> alpha-composited onto the PIL image."""
    spec = [[t, f, s, mw, gl, "left"] for t, f, s, mw, gl in lines]
    img.alpha_composite(T.text_layer(spec, pos, angle, gap, stroke))


def badge(img, digits, pos, scale=1.0):
    """The 'YEARS TRAINED' odometer plate (look of copycat/scoreboard.py: dark plate, orange keyline, drum tiles)."""
    pw, ph = int(250 * scale), int(128 * scale)
    pad = 40
    lay = Image.new("RGBA", (pw + 2 * pad, ph + 2 * pad), (0, 0, 0, 0))
    g = Image.new("L", lay.size, 0)
    ImageDraw.Draw(g).rounded_rectangle((pad, pad, pad + pw, pad + ph), 18, fill=255)
    gl = Image.new("RGBA", lay.size, ORANGE + (0,))
    gl.putalpha(g.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.9)))
    lay = Image.alpha_composite(lay, gl)
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle((pad, pad, pad + pw, pad + ph), 18, fill=(14, 10, 8, 245), outline=ORANGE, width=max(2, int(4 * scale)))
    lf = font("bebas", 31 * scale)
    lab = "YEARS TRAINED"
    d.text((pad + pw / 2, pad + 7 * scale), lab, font=lf, fill=(255, 200, 150), anchor="mt")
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


def arrow(img, p0, p1, color=WHITE, w=34, head=62):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    v = np.array(p1, float) - np.array(p0, float)
    L = np.linalg.norm(v)
    u = v / L
    n = np.array([-u[1], u[0]])
    base = np.array(p1) - u * head
    pts = [tuple(np.array(p0) + n * w / 2), tuple(base + n * w / 2), tuple(base + n * head * 0.85), tuple(p1),
           tuple(base - n * head * 0.85), tuple(base - n * w / 2), tuple(np.array(p0) - n * w / 2)]
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).polygon(pts, fill=255)
    big = sh.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(1.2))
    blk = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    blk.putalpha(big)
    lay = Image.alpha_composite(lay, Image.merge("RGBA", (Image.new("L", (W, H), 0),) * 3 + (big,)))
    d = ImageDraw.Draw(lay)
    d.polygon(pts, fill=color + (255,))
    img.alpha_composite(lay)


def to_img(out):
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).convert("RGBA")


# ---------------------------------------------------------------------------------------------------- A
def thumb_a():
    USED["a"] = ["nr_0402", "nr_0010", "nr_0029"]
    # sea of real shadow-clone frames, tinted orange / teal and darkened
    b1 = cover("nr_0010", (0.5, 0.5), 1.35, (0.5, 0.5))
    b2 = cover("nr_0029", (0.5, 0.5), 1.0, (0.5, 0.5))
    b1 = T.grade((b1 * 255).astype(np.uint8), 1.25, 1.35)
    b2 = T.grade((b2 * 255).astype(np.uint8), 1.2, 1.2)
    X, Y = T.grid()
    m = T.smooth((X - 0.35) / 0.4)[..., None]
    gm = T.gradient_map(b1, [[2, 10, 18], [10, 70, 90], [40, 160, 175], [200, 245, 240]])
    out = gm * 0.62 + b1 * 0.38
    out = out * 1.05
    # darken behind the type (left) and a little overall
    left = T.smooth(1 - X / 0.62)[..., None]
    out = out * (1 - 0.78 * left)
    out = out * 0.9
    out = glow(out, (0.72, 0.40), 0.30, 0.5, (255, 120, 20), 0.55)
    out = rays(out, (0.70, 0.40), (255, 180, 60), 0.30, seed=7, r0=240)
    poly = [(480, 450), (520, 425), (700, 420), (790, 330), (810, 230), (760, 150), (740, 60),
            (800, 0), (1290, 0), (1310, 70), (1230, 150), (1210, 230), (1310, 280), (1290, 330), (1400, 470), (1440, 520), (1440, 1080),
            (580, 1080), (600, 960), (700, 860), (800, 760), (870, 650), (640, 640), (500, 600), (470, 540)]
    s = 0.92
    out, al = cutout(out, "nr_0402", poly, (1000, 380), (0.70, 0.50), s, rim=(255, 255, 255), rim_w=7, glow_c=(255, 140, 30), glow_gain=0.95,
                     glow_r=34, grade=(1.12, 1.25))
    out = vignette(out, 0.5)
    img = to_img(out)
    text(img, [("1,000", YELLOW, 300, 620, (255, 110, 10)), ("YEARS", WHITE, 270, 620, (255, 110, 10))], (330, 400), angle=-3, gap=-70, stroke=14)
    badge(img, "1,000", (40, 24), 0.8)
    return img.convert("RGB")


# ---------------------------------------------------------------------------------------------------- B
def thumb_b():
    USED["b"] = ["nr_0455", "nr_1535"]
    X, Y = T.grid()
    # left: DAY 1, a struggling Naruto, cold and drained
    L = cover("nr_0455", (0.48, 0.40), 1.40, (0.27, 0.47))
    g = L @ np.float32([0.3, 0.55, 0.15])
    L = np.dstack([g * 0.55, g * 0.85, g * 1.15])
    L = T.grade((np.clip(L, 0, 1) * 255).astype(np.uint8), 1.35, 0.9) * 0.9
    # right: YEAR 1,000, smug thumbs-up, warm and saturated
    R = cover("nr_1535", (0.50, 0.50), 0.92, (0.74, 0.50), blur=0.0)
    R = T.grade((R * 255).astype(np.uint8), 1.2, 1.45)
    R = tint(R, (255, 160, 70), 0.22)
    dist = (X - (0.5 + 0.10 * (Y - 0.5)))
    mr = T.smooth(dist / 0.05 * 0.5 + 0.5)[..., None]
    out = L * (1 - mr) + R * mr
    g0 = glow(out, (0.75, 0.40), 0.42, 0.6, (255, 150, 30), 0.5)
    g0 = rays(g0, (0.76, 0.42), (255, 200, 80), 0.18, seed=11, r0=300)
    out = out * (1 - mr) + g0 * mr
    seam = np.exp(-(dist / 0.012) ** 2).astype(np.float32)
    out = T.screen(out, T.blur(seam, 4)[..., None] * rgbf((255, 220, 140)) * 1.0)
    out = out * (1 - 0.0)
    out = vignette(out, 0.5)
    # top band for text legibility
    out = out * (1 - 0.6 * T.smooth((Y - 0.68) / 0.32))[..., None]
    out = out * (1 - 0.55 * T.smooth(1 - Y / 0.12))[..., None]
    img = to_img(out)
    text(img, [("DAY 1", (200, 225, 255), 200, 420, (40, 90, 200))], (230, 610), angle=-2, stroke=12)
    text(img, [("YEAR 1,000", YELLOW, 160, 600, (255, 110, 10))], (850, 640), angle=-2, stroke=12)
    arrow(img, (440, 440), (760, 440), WHITE, 44, 80)
    return img.convert("RGB")


# ---------------------------------------------------------------------------------------------------- C
def thumb_c():
    USED["c"] = ["nr_1338", "nr_0073"]
    X, Y = T.grid()
    K = cover("nr_1338", (0.52, 0.45), 1.38, (0.74, 0.52))
    K = T.grade((K * 255).astype(np.uint8), 1.2, 1.3)
    out = K * 0.95
    left = T.smooth(1 - X / 0.56)[..., None]
    out = out * (1 - 0.70 * left)
    out = tint(out, (255, 120, 40), 0.10)
    out = vignette(out, 0.45)
    poly = [(470, 110), (540, 10), (640, 0), (720, 0), (870, 0), (960, 130), (950, 200), (910, 280), (1000, 380), (1060, 470), (1110, 550), (1190, 700),
            (1200, 1000), (1150, 1080), (250, 1080), (230, 980), (300, 670), (350, 520), (420, 420), (490, 320), (460, 200)]
    out, al = cutout(out, "nr_0073", poly, (700, 560), (0.30, 0.93), 0.52, rim=(255, 255, 255), rim_w=6, glow_c=(255, 140, 30), glow_gain=0.9,
                     glow_r=24, grade=(1.1, 1.25))
    img = to_img(out)
    text(img, [("HE'S ONLY", WHITE, 120, 520, (255, 110, 10)), ("12?!", YELLOW, 250, 400, (255, 110, 10))], (270, 225), angle=-3, gap=-60, stroke=13)
    return img.convert("RGB")


def jpg_under(im, path, limit=1_900_000):
    for q in (95, 92, 90, 86, 82, 78):
        im.save(path, quality=q, optimize=True, subsampling=0 if q >= 90 else 2)
        if path.stat().st_size < limit:
            break


def sheet(ims):
    pad = 20
    sw = W * 3 + pad * 4
    cv = Image.new("RGB", (sw, H + 180 + pad * 3), (18, 18, 22))
    for i, im in enumerate(ims):
        cv.paste(im, (pad + i * (W + pad), pad))
        sm = im.resize((320, 180), Image.LANCZOS)
        cv.paste(sm, (pad + i * (W + pad) + (W - 320) // 2, H + pad * 2))
    return cv


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ims = []
    for k, fn in (("a", thumb_a), ("b", thumb_b), ("c", thumb_c)):
        im = fn()
        im.save(OUT / f"thumbnail_{k}.png", optimize=True)
        jpg_under(im, OUT / f"thumbnail_{k}.jpg")
        ims.append(im)
    sh = sheet(ims)
    sh.save(OUT / "thumbnails_sheet.jpg", quality=88)
    for p in sorted(OUT.glob("*.jpg")):
        print(p.name, p.stat().st_size // 1024, "KB")
    print(json.dumps(USED))


if __name__ == "__main__":
    main()
