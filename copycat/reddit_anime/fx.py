"""Anime comedy FX kit for the Reddit Anime compositor. All drawing is in DESIGN px (1080x1920) on a float32 RGB canvas
(0..1) and scaled by ``r = canvas_height / 1920``; everything is deterministic from (seed, frame).

Kit: camera shake envelope, flash, impact frame, vignette / colour grades, freeze-frame look, radial + linear speed lines,
sweat drop, anger mark, exclamation / question marks, gloom lines, confidence meter, text slabs (hook, boss nameplate, result
card, stamp), phone-chat UI. Text and icons are rendered once to premultiplied RGBA sprites (cached) and composited with
``copycat.scene.Sprite`` (the Naruto scene builder's sub-pixel premultiplied warp).
"""
from __future__ import annotations

import math
import zlib
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from copycat.fonts import font
from copycat.scene import Sprite

DW, DH = 1080, 1920
INK = (0.07, 0.05, 0.06)


def seed(*parts) -> int:
    return zlib.crc32("|".join(map(str, parts)).encode()) & 0xFFFFFFFF


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def back_out(x, s=1.7):
    x = min(max(x, 0.0), 1.0) - 1
    return 1 + x * x * ((s + 1) * x + s)


# ------------------------------------------------------------------------------------------- canvas helpers

class Canvas:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.r = H / DH
        self.img = np.zeros((H, W, 3), np.float32)

    def M(self, scale=1.0, rot_deg=0.0, at=(0, 0), anchor=(0, 0)):
        """Affine sprite px -> canvas px: sprite point `anchor` lands on design point `at`, scaled (design px per sprite px).
        `scale` may be a number or (sx, sy) for squash & stretch."""
        sx, sy = (scale if isinstance(scale, (tuple, list)) else (scale, scale))
        sx, sy = sx * self.r, sy * self.r
        c, sn = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
        A = np.array([[c, -sn], [sn, c]]) @ np.diag([sx, sy])         # rotate after a (possibly non-uniform) squash/stretch
        t = np.array(at, float) * self.r - A @ np.array(anchor, float)
        return np.hstack([A, t[:, None]])

    def draw(self, spr: Sprite, scale=1.0, at=(0, 0), anchor=(0, 0), rot=0.0, alpha=1.0, mode="over"):
        if alpha <= 0.001:
            return
        spr.draw(self.img, self.M(scale, rot, at, anchor), alpha=alpha, mode=mode)

    def fill(self, rgb):
        self.img[:] = np.array(rgb, np.float32)

    def to_u8(self):
        return (np.clip(self.img, 0, 1) * 255 + 0.5).astype(np.uint8)


def rgba_sprite(rgba_u8: np.ndarray) -> Sprite:
    x = rgba_u8.astype(np.float32) / 255.0
    return Sprite(x[..., :3], x[..., 3])


# ------------------------------------------------------------------------------------------- camera / grade

def shake(t: float, t0: float, dur: float = 0.2, amp: float = 14.0, sd: int = 0, rot: float = 0.0):
    """Decaying shake (design px, deg) starting at t0; deterministic. 6 frames at 30 fps = 0.2 s."""
    u = t - t0
    if u < 0 or u > dur:
        return 0.0, 0.0, 0.0
    k = (1 - u / dur) ** 1.4
    f = int(u * 30)
    rg = np.random.default_rng(seed("shake", sd, f))
    dx, dy = rg.uniform(-1, 1, 2) * amp * k
    return float(dx), float(dy), float(rg.uniform(-1, 1) * rot * k)


@lru_cache(maxsize=8)
def _vig(W, H, power, cx, cy):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx / W - cx) / 0.62) ** 2 + ((yy / H - cy) / 0.78) ** 2)
    return np.clip(d, 0, 1.6) ** power


def vignette(cv: Canvas, k=0.35, color=(0.05, 0.02, 0.02), power=2.2, center=(0.5, 0.45)):
    v = _vig(cv.W, cv.H, power, *center)[..., None] * k
    cv.img[:] = cv.img * (1 - v) + np.array(color, np.float32) * v


def flash(cv: Canvas, a: float, color=(1.0, 0.97, 0.92)):
    if a > 0:
        cv.img[:] = cv.img * (1 - a) + np.array(color, np.float32) * a


def impact_frame(cv: Canvas, kind: str):
    """Anime impact frame: 'invert' (negative, high contrast) or 'ink' (black/white threshold with red)."""
    if kind == "invert":
        g = cv.img.mean(-1, keepdims=True)
        cv.img[:] = np.clip(1.0 - (g - 0.5) * 1.8 - 0.5, 0, 1) * np.array([1.0, 0.95, 0.9], np.float32)
    elif kind == "ink":
        g = cv.img.mean(-1, keepdims=True)
        m = (g > 0.45).astype(np.float32)
        cv.img[:] = m * np.array([0.98, 0.94, 0.9], np.float32) + (1 - m) * np.array([0.55, 0.02, 0.04], np.float32)


def freeze_grade(cv: Canvas, k: float = 1.0):
    """Freeze-frame look: desaturated, warm-sepia, slightly crushed, with a faint scan texture."""
    g = cv.img @ np.array([0.3, 0.59, 0.11], np.float32)
    sep = np.stack([g * 1.06 + 0.03, g * 0.97 + 0.01, g * 0.85], -1)
    sep = np.clip((sep - 0.08) * 1.12, 0, 1)
    cv.img[:] = cv.img * (1 - k) + sep * k


def tint(cv: Canvas, rgb, k):
    cv.img[:] = cv.img * (1 - k) + cv.img * np.array(rgb, np.float32) * k


def blur(img: np.ndarray, sigma_px: float) -> np.ndarray:
    return cv2.GaussianBlur(img, (0, 0), sigma_px) if sigma_px > 0.3 else img


# ------------------------------------------------------------------------------------------- speed lines

def speed_lines(cv: Canvas, frame: int, center=(540, 800), inner=420, count=70, color=(1, 1, 1), alpha=0.85,
                width=(3, 13), sd=0, hold=2, outer=1500, mode="over"):
    """Radial anime speed lines (wedges) that re-randomise every `hold` frames; `inner` keeps the subject clear."""
    r = cv.r
    S = 2
    W, H = cv.W * S // 2, cv.H * S // 2
    lay = Image.new("L", (cv.W, cv.H), 0)
    d = ImageDraw.Draw(lay)
    rg = np.random.default_rng(seed("speed", sd, frame // hold))
    cx, cy = center[0] * r, center[1] * r
    for i in range(count):
        a = rg.uniform(0, 2 * math.pi)
        w = rg.uniform(*width) * r
        r0 = (inner + rg.uniform(0, 260)) * r
        r1 = outer * r * 1.2
        ca, sa = math.cos(a), math.sin(a)
        px, py = -sa * w / 2, ca * w / 2
        p0 = (cx + ca * r0, cy + sa * r0)
        d.polygon([p0, (cx + ca * r1 + px, cy + sa * r1 + py), (cx + ca * r1 - px, cy + sa * r1 - py)], fill=255)
    m = np.asarray(lay.filter(ImageFilter.GaussianBlur(0.6 * r + 0.3))).astype(np.float32)[..., None] / 255.0 * alpha
    c = np.array(color, np.float32)
    if mode == "add":
        cv.img[:] = np.clip(cv.img + c * m, 0, 1)
    else:
        cv.img[:] = cv.img * (1 - m) + c * m


def streaks(cv: Canvas, frame: int, k: float, direction=1, color=(1, 0.97, 0.92), sd=0):
    """Horizontal motion streaks for a snap-pan / whip (k 0..1)."""
    if k <= 0:
        return
    rg = np.random.default_rng(seed("streak", sd, frame))
    lay = np.zeros((cv.H, cv.W), np.float32)
    for _ in range(int(40 * k) + 6):
        y = int(rg.uniform(0, cv.H))
        h = max(1, int(rg.uniform(2, 9) * cv.r))
        x0 = int(rg.uniform(-0.2, 0.8) * cv.W)
        L = int(rg.uniform(0.3, 0.9) * cv.W)
        lay[y:y + h, max(0, x0):min(cv.W, x0 + L)] = rg.uniform(0.3, 1.0)
    lay = cv2.GaussianBlur(lay, (0, 0), sigmaX=18 * cv.r, sigmaY=0.8 * cv.r) * k
    m = np.clip(lay, 0, 1)[..., None]
    cv.img[:] = cv.img * (1 - m * 0.75) + np.array(color, np.float32) * m * 0.75


def motion_blur_x(cv: Canvas, px: float):
    if px < 1:
        return
    k = int(px * cv.r) | 1
    ker = np.ones((1, k), np.float32) / k
    cv.img[:] = cv2.filter2D(cv.img, -1, ker, borderType=cv2.BORDER_REFLECT)


# ------------------------------------------------------------------------------------------- icons (supersampled PIL)

SS = 4


def _icon(w, h, painter) -> Sprite:
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    painter(ImageDraw.Draw(im), SS)
    im = im.resize((w, h), Image.LANCZOS)
    return rgba_sprite(np.asarray(im))


@lru_cache(maxsize=None)
def sweat_drop(size=120) -> Sprite:
    """Classic anime sweat drop: pale blue teardrop with ink outline and a highlight."""
    w, h = int(size * 0.62), size

    def p(d, s):
        cx, r = w * s / 2, w * s * 0.40
        cy = h * s - r - 6 * s
        pts = [(cx, 6 * s)]
        for i in range(0, 181, 6):
            a = math.radians(i)
            pts.append((cx + r * math.cos(a - math.radians(0)), cy + r * math.sin(a)))
        pts = [(cx, 6 * s)] + [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(-20, 201, 5)]
        d.polygon(pts, fill=(176, 222, 255, 255), outline=(20, 30, 60, 255), width=int(4 * s))
        d.ellipse((cx - r * 0.45, cy - r * 0.25, cx - r * 0.05, cy + r * 0.35), fill=(255, 255, 255, 230))
    return _icon(w, h, p)


@lru_cache(maxsize=None)
def anger_mark(size=170, color=(225, 30, 40)) -> Sprite:
    """Popping-vein cross (four bulging arcs)."""
    def p(d, s):
        c = size * s / 2
        R = size * s * 0.30
        wv = int(size * s * 0.085)
        for qx, qy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            ox, oy = c + qx * R * 0.95, c + qy * R * 0.95
            bb = (ox - R, oy - R, ox + R, oy + R)
            start = {(-1, -1): 0, (1, -1): 90, (1, 1): 180, (-1, 1): 270}[(qx, qy)]
            d.arc(bb, start, start + 90, fill=(30, 10, 12, 255), width=wv + int(6 * s))
            d.arc(bb, start, start + 90, fill=color + (255,), width=wv)
    return _icon(size, size, p)


@lru_cache(maxsize=None)
def mark(text="!", size=190, fill=(255, 214, 64), stroke=(25, 12, 10), rot=0) -> Sprite:
    f = font("anton", size * SS)
    w, h = int(size * 0.9), int(size * 1.25)

    def p(d, s):
        d.text((w * s / 2, h * s / 2), text, font=f, fill=fill + (255,), anchor="mm", stroke_width=int(9 * s), stroke_fill=stroke + (255,))
    return _icon(w, h, p)


@lru_cache(maxsize=None)
def sparkle(size=90, fill=(255, 244, 170), edge=(255, 255, 255)) -> Sprite:
    """Four-point anime sparkle (drawn, so it never depends on a font having the glyph)."""
    def p(d, s):
        c, R, r = size * s / 2, size * s * 0.48, size * s * 0.11
        pts = []
        for i in range(8):
            a = math.pi / 4 * i - math.pi / 2
            rr = R if i % 2 == 0 else r
            pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
        d.polygon(pts, fill=tuple(edge) + (255,))
        pts2 = [(c + (x - c) * 0.72, c + (y - c) * 0.72) for x, y in pts]
        d.polygon(pts2, fill=tuple(fill) + (255,))
    return _icon(size, size, p)


@lru_cache(maxsize=None)
def gloom_lines(w=420, h=260, n=7, color=(70, 90, 170)) -> Sprite:
    def p(d, s):
        for i in range(n):
            x = (0.08 + 0.84 * i / (n - 1)) * w * s
            L = h * s * (0.55 + 0.45 * ((i * 37) % 7) / 6)
            d.rounded_rectangle((x - 7 * s, 0, x + 7 * s, L), radius=7 * s, fill=color + (215,), outline=(20, 25, 60, 230), width=int(3 * s))
    return _icon(w, h, p)


# ------------------------------------------------------------------------------------------- text slabs

@lru_cache(maxsize=None)
def text_sprite(text: str, size: int, fill=(246, 241, 231), stroke=(16, 10, 10), stroke_w=8, fname="anton", shadow=0.55,
                tracking=0.0, italic=0.0, pad=None) -> Sprite:
    """Big outlined display text (design px size). `italic` shears it (anime title slant)."""
    f = font(fname, size)
    pad = pad if pad is not None else int(stroke_w * 2 + size * 0.15)
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    if tracking:
        widths = [tmp.textlength(ch, font=f) + tracking * size for ch in text]
        tw = int(sum(widths))
    else:
        tw = int(tmp.textlength(text, font=f))
    asc, desc = f.getmetrics()
    W, H = tw + 2 * pad + int(abs(italic) * (asc + desc)), asc + desc + 2 * pad
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0 = pad + (int(abs(italic) * (asc + desc)) if italic > 0 else 0)

    def put(dd, col, sw, sc, dx=0, dy=0):
        if tracking:
            x = x0
            for ch, wch in zip(text, widths):
                dd.text((x + dx, pad + dy), ch, font=f, fill=col, stroke_width=sw, stroke_fill=sc)
                x += wch
        else:
            dd.text((x0 + dx, pad + dy), text, font=f, fill=col, stroke_width=sw, stroke_fill=sc)
    if shadow:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        put(ImageDraw.Draw(sh), (0, 0, 0, int(255 * shadow)), stroke_w, (0, 0, 0, int(255 * shadow)), dx=size * 0.04, dy=size * 0.06)
        sh = sh.filter(ImageFilter.GaussianBlur(size * 0.05))
        im = Image.alpha_composite(im, sh)
        d = ImageDraw.Draw(im)
    put(d, tuple(fill) + (255,), stroke_w, tuple(stroke) + (255,))
    if italic:
        im = im.transform(im.size, Image.AFFINE, (1, italic, -italic * H, 0, 1, 0), Image.BICUBIC)
    return rgba_sprite(np.asarray(im))


def slab(cv: Canvas, text: str, size: int, at, t: float, t0: float, fill=(246, 241, 231), stroke=(16, 10, 10), stroke_w=8,
         italic=0.0, slam=True, fname="anton", alpha=1.0, rot=0.0, tracking=0.0, settle=0.16, shadow=0.55):
    """Text that SLAMS in at t0 (1.35x -> 1.0 with overshoot over ~5 frames) and stays."""
    if t < t0:
        return
    spr = text_sprite(text, size, tuple(fill), tuple(stroke), stroke_w, fname, shadow, tracking, italic)
    u = (t - t0) / settle
    sc = 1.0 + (0.35 * (1 - back_out(u, 2.2)) if slam else 0.0)
    a = alpha * (min(1.0, u * 2.5) if slam else 1.0)
    cv.draw(spr, scale=sc, at=at, anchor=(spr.w / 2, spr.h / 2), rot=rot, alpha=a)


@lru_cache(maxsize=None)
def pill(text: str, size=40, bg=(18, 14, 16, 200), fg=(246, 241, 231), fname="bebas", padx=26, pady=10, tracking=0.08) -> Sprite:
    f = font(fname, size * SS)
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    widths = [tmp.textlength(ch, font=f) + tracking * size * SS for ch in text]
    asc, desc = f.getmetrics()
    W, H = int(sum(widths)) + 2 * padx * SS, asc + desc + 2 * pady * SS - int(desc * 0.6)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=H // 2, fill=bg)
    x = padx * SS
    for ch, w in zip(text, widths):
        d.text((x, pady * SS - desc * 0.15), ch, font=f, fill=fg + (255,))
        x += w
    im = im.resize((W // SS, H // SS), Image.LANCZOS)
    return rgba_sprite(np.asarray(im))


# ------------------------------------------------------------------------------------------- HUD: confidence meter

def confidence_meter(cv: Canvas, value: float, at=(60, 250), t: float = 0.0, warn: bool = False, alpha=1.0, frame=0):
    """Fighting-game style gauge: label, segmented bar, big percentage. value 0..1. Green -> amber -> red."""
    if alpha <= 0:
        return
    x, y = at
    wbar, hbar = 560, 46
    v = float(np.clip(value, 0, 1))
    col = np.array([0.25, 0.9, 0.42]) if v > 0.6 else np.array([1.0, 0.72, 0.15]) if v > 0.2 else np.array([0.95, 0.16, 0.18])
    if warn and (frame // 4) % 2 == 0:
        col = np.array([1.0, 0.9, 0.9])
    lab = pill("CONFIDENCE", 40, bg=(15, 12, 14, 215))
    cv.draw(lab, at=(x, y), anchor=(0, 0), alpha=alpha)
    r = cv.r
    X0, Y0 = int(x * r), int((y + 66) * r)
    X1, Y1 = int((x + wbar) * r), int((y + 66 + hbar) * r)
    reg = cv.img[Y0:Y1, X0:X1]
    reg[:] = reg * (1 - 0.82 * alpha) + np.array([0.06, 0.04, 0.05], np.float32) * 0.82 * alpha
    segs = 20
    fillw = (X1 - X0 - 8 * r) * v
    for i in range(segs):
        sx0 = X0 + 4 * r + i * (X1 - X0 - 8 * r) / segs
        sx1 = sx0 + (X1 - X0 - 8 * r) / segs - 3 * r
        if sx0 - (X0 + 4 * r) >= fillw:
            break
        sx1 = min(sx1, X0 + 4 * r + fillw)
        a0, b0 = int(sx0), int(max(sx0 + 1, sx1))
        cv.img[int(Y0 + 5 * r):int(Y1 - 5 * r), a0:b0] = cv.img[int(Y0 + 5 * r):int(Y1 - 5 * r), a0:b0] * (1 - alpha) + col.astype(np.float32) * alpha
    pct = f"{int(round(v * 100))}%"
    sp = text_sprite(pct, 96, tuple(int(c * 255) for c in col), (12, 8, 8), 7, "anton", 0.5)
    cv.draw(sp, at=(x + wbar + 16, y + 66 + hbar / 2 + 4), anchor=(0, sp.h / 2), alpha=alpha)


# ------------------------------------------------------------------------------------------- phone chat

@lru_cache(maxsize=None)
def bubble(text: str, mine: bool, width=470, size=40) -> Sprite:
    f = font("nunito-extrabold", size * SS)
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if tmp.textlength(trial, font=f) > (width - 60) * SS and cur:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    lines.append(cur)
    lh = int(size * 1.28 * SS)
    tw = max(tmp.textlength(l, font=f) for l in lines)
    W, H = int(tw + 56 * SS), lh * len(lines) + 34 * SS
    im = Image.new("RGBA", (W + 16 * SS, H + 8 * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bg = (58, 132, 255, 255) if mine else (236, 233, 238, 255)
    fg = (255, 255, 255, 255) if mine else (24, 22, 28, 255)
    ox = 0 if not mine else 16 * SS
    d.rounded_rectangle((ox, 0, ox + W, H), radius=int(30 * SS), fill=bg)
    tx = (ox + W - 10 * SS, H - 14 * SS) if mine else (ox + 10 * SS, H - 14 * SS)
    tail = [(tx[0], tx[1] - 18 * SS), (tx[0] + (14 if mine else -14) * SS, H + 6 * SS), (tx[0] - (22 if mine else -22) * SS, H - 4 * SS)]
    d.polygon(tail, fill=bg)
    for i, l in enumerate(lines):
        d.text((ox + 28 * SS, 15 * SS + i * lh), l, font=f, fill=fg)
    im = im.resize((im.width // SS, im.height // SS), Image.LANCZOS)
    return rgba_sprite(np.asarray(im))


@lru_cache(maxsize=None)
def phone_frame(w=700, h=1180, contact="Babe", tag="dramatized") -> Sprite:
    """Generic phone (no real app UI): dark bezel, warm-grey screen, contact header, small 'dramatized' tag."""
    S = 2
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius=86 * S, fill=(22, 20, 24, 255))
    d.rounded_rectangle((16 * S, 16 * S, (w - 16) * S, (h - 16) * S), radius=72 * S, fill=(250, 246, 240, 255))
    d.rounded_rectangle((16 * S, 16 * S, (w - 16) * S, 170 * S), radius=72 * S, fill=(238, 232, 226, 255))
    d.rectangle((16 * S, 110 * S, (w - 16) * S, 170 * S), fill=(238, 232, 226, 255))
    d.rounded_rectangle(((w / 2 - 70) * S, 30 * S, (w / 2 + 70) * S, 58 * S), radius=14 * S, fill=(22, 20, 24, 255))
    d.ellipse(((w / 2 - 34) * S, 72 * S, (w / 2 + 34) * S, 140 * S), fill=(214, 120, 110, 255))
    f = font("nunito-extrabold", 38 * S)
    d.text((w / 2 * S + 52 * S, 106 * S), contact, font=f, fill=(30, 26, 32, 255), anchor="lm")
    d.line((16 * S, 170 * S, (w - 16) * S, 170 * S), fill=(205, 198, 192, 255), width=2 * S)
    ft = font("bebas", 30 * S)
    d.rounded_rectangle(((w - 210) * S, (h - 80) * S, (w - 40) * S, (h - 40) * S), radius=20 * S, fill=(30, 26, 30, 200))
    d.text(((w - 125) * S, (h - 60) * S), tag.upper(), font=ft, fill=(250, 240, 220, 255), anchor="mm")
    im = im.resize((w, h), Image.LANCZOS)
    return rgba_sprite(np.asarray(im))
