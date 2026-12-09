"""Procedural atmosphere + transitions for the Copycat compositor.

Everything is deterministic from (shot id, effect name) and drawn with cheap
saturating uint8 blits (OpenCV).  All pixel dimensions are authored for 1080p
and scaled by ``r = H / 1080`` so the 960x540 preview looks the same.
"""
from __future__ import annotations

import math
import zlib

import cv2
import numpy as np

cv2.setNumThreads(1)

ACCENTS = {
    "crimson": (0xC1, 0x12, 0x1F),
    "emerald": (0x2E, 0xCC, 0x71),
    "gold": (0xD4, 0xA4, 0x37),
}


def seed_of(*parts) -> int:
    return zlib.crc32("|".join(str(p) for p in parts).encode()) & 0xFFFFFFFF


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def blit_add(frame, spr, cx, cy):
    """Saturating additive blit of a uint8 sprite centred on (cx, cy)."""
    H, W = frame.shape[:2]
    h, w = spr.shape[:2]
    x0, y0 = int(cx) - w // 2, int(cy) - h // 2
    fx0, fy0 = max(x0, 0), max(y0, 0)
    fx1, fy1 = min(x0 + w, W), min(y0 + h, H)
    if fx1 <= fx0 or fy1 <= fy0:
        return
    roi = frame[fy0:fy1, fx0:fx1]
    cv2.add(roi, spr[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0], dst=roi)


def blit_mul(frame, spr, cx, cy):
    H, W = frame.shape[:2]
    h, w = spr.shape[:2]
    x0, y0 = int(cx) - w // 2, int(cy) - h // 2
    fx0, fy0 = max(x0, 0), max(y0, 0)
    fx1, fy1 = min(x0 + w, W), min(y0 + h, H)
    if fx1 <= fx0 or fy1 <= fy0:
        return
    roi = frame[fy0:fy1, fx0:fx1]
    cv2.multiply(roi, spr[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0], dst=roi, scale=1 / 255.0)


# ---------------------------------------------------------------- sprites
_SPRITES: dict = {}
EMBER_COLORS = [(235, 28, 28), (255, 105, 28), (255, 160, 55)]


def ember_sprite(size: int, color_idx: int, kind: int):
    """kind 0 = sharp glow, 1 = defocused (big, soft, dim), 2 = soot with dark core.
    Returns (add_sprite uint8 HxWx3, mul_sprite uint8 or None)."""
    key = ("e", size, color_idx, kind)
    if key in _SPRITES:
        return _SPRITES[key]
    d = max(1.0, float(size))
    soft = 1.0 if kind == 1 else 0.0
    R = int(math.ceil(d * (3.2 + 2.2 * soft))) | 1
    yy, xx = np.mgrid[0:R, 0:R].astype(np.float32)
    c = (R - 1) / 2
    rr = np.hypot(xx - c, yy - c) / (d / 2)
    if kind == 1:
        inten = 0.55 * np.exp(-(rr / 1.5) ** 2) + 0.18 * np.exp(-rr / 2.6)
    elif kind == 2:
        inten = 0.65 * np.exp(-((rr - 1.15) / 0.55) ** 2) + 0.28 * np.exp(-rr / 2.2)
    else:
        inten = 1.0 * np.exp(-(rr / 0.9) ** 2) + 0.38 * np.exp(-rr / 2.0)
    col = np.array(EMBER_COLORS[color_idx], np.float32)
    white = np.clip(inten - 0.75, 0, 1)[..., None] * 140
    add = np.clip(inten[..., None] * col + white * (kind == 0), 0, 255).astype(np.uint8)
    mul = None
    if kind == 2:
        m = 1.0 - 0.92 * np.exp(-(rr / 0.8) ** 2)
        mul = np.repeat((m * 255).astype(np.uint8)[..., None], 3, axis=2)
    _SPRITES[key] = (add, mul)
    return add, mul


def soft_dot(size: int):
    key = ("d", size)
    if key not in _SPRITES:
        R = int(size * 3) | 1
        yy, xx = np.mgrid[0:R, 0:R].astype(np.float32)
        c = (R - 1) / 2
        rr = np.hypot(xx - c, yy - c) / (size / 2)
        a = np.exp(-(rr / 1.1) ** 2)
        col = np.array([238, 232, 218], np.float32)
        _SPRITES[key] = np.clip(a[..., None] * col, 0, 255).astype(np.uint8)
    return _SPRITES[key]


# ---------------------------------------------------------------- effects
class Embers:
    """60-90 rising embers with turbulence; subset defocused; a few sooty."""

    def __init__(self, seed, W, H, r, count=None, speed=1.0, haze=True):
        rng = np.random.default_rng(seed)
        n = count or int(rng.integers(60, 91))
        self.n, self.W, self.H, self.r, self.speed = n, W, H, r, speed
        self.x0 = rng.uniform(0, W, n)
        sz = np.clip(rng.lognormal(math.log(3.6), 0.45, n), 2, 9)
        self.size = sz
        self.v = rng.uniform(45, 150, n) * r * (0.6 + sz / 9.0)
        self.cyc = (H * 1.2) / self.v
        self.off = rng.uniform(0, 1, n) * self.cyc
        self.amp = rng.uniform(10, 55, n) * r
        self.fx = rng.uniform(0.15, 0.55, n)
        self.ph = rng.uniform(0, 2 * math.pi, n)
        self.drift = rng.uniform(6, 22, n) * r
        self.col = rng.choice(3, n, p=[0.5, 0.35, 0.15])
        k = rng.random(n)
        self.kind = np.where(k < 0.22, 1, np.where(k < 0.40, 2, 0))
        self.kind[sz > 7] = 1
        self.flick = rng.uniform(2.0, 6.0, n)
        self.haze = None
        if haze:
            h = int(H * 0.34)
            g = (np.linspace(0, 1, h, dtype=np.float32) ** 2.0)[:, None, None]
            self.haze = (g * np.array([120, 14, 18], np.float32) * np.ones((1, W, 1), np.float32)).astype(np.uint8)
            self.haze_y = H - h

    def draw(self, frame, t):
        r, H, W = self.r, self.H, self.W
        tt = (t * self.speed + self.off) % self.cyc
        life = tt / self.cyc
        y = H * 1.06 - tt * self.v
        x = (self.x0 + self.amp * np.sin(2 * math.pi * self.fx * t + self.ph)
             + 0.35 * self.amp * np.sin(2 * math.pi * self.fx * 2.7 * t + 2 * self.ph)
             + self.drift * t) % W
        a = np.sin(math.pi * life) ** 0.6 * (0.78 + 0.22 * np.sin(self.flick * t * 2 * math.pi + self.ph))
        sz = self.size * (1 - 0.35 * life) * r
        if self.haze is not None:
            k = 0.16 + 0.05 * math.sin(2 * math.pi * 0.23 * t)
            roi = frame[self.haze_y:]
            cv2.add(roi, cv2.convertScaleAbs(self.haze, alpha=k * 2.2), dst=roi)
        for i in range(self.n):
            ai = float(a[i])
            if ai < 0.04:
                continue
            kind = int(self.kind[i])
            s = int(round(sz[i] * 1.3 * (1.9 if kind == 1 else 1.0)))
            s = max(1, min(s, 16))
            add, mul = ember_sprite(s, int(self.col[i]), kind)
            if mul is not None:
                blit_mul(frame, mul, x[i], y[i])
            blit_add(frame, cv2.convertScaleAbs(add, alpha=ai * (0.5 if kind == 1 else 1.0)), x[i], y[i])


class Dust:
    def __init__(self, seed, W, H, r, count=46):
        rng = np.random.default_rng(seed)
        self.n, self.W, self.H, self.r = count, W, H, r
        self.x0 = rng.uniform(0, W, count)
        self.y0 = rng.uniform(0, H, count)
        self.size = np.clip(rng.lognormal(math.log(4.5), 0.4, count), 3, 11)
        self.vx = rng.uniform(4, 16, count) * r
        self.vy = rng.uniform(-14, -3, count) * r
        self.ph = rng.uniform(0, 6.28, count)
        self.al = rng.uniform(0.10, 0.28, count)

    def draw(self, frame, t):
        W, H = self.W, self.H
        x = (self.x0 + self.vx * t + 14 * self.r * np.sin(0.4 * t + self.ph)) % W
        y = (self.y0 + self.vy * t + 8 * self.r * np.sin(0.31 * t + 2 * self.ph)) % H
        tw = 0.65 + 0.35 * np.sin(0.9 * t + self.ph * 3)
        for i in range(self.n):
            s = max(2, int(round(self.size[i] * self.r)))
            blit_add(frame, cv2.convertScaleAbs(soft_dot(s), alpha=float(self.al[i] * tw[i])), x[i], y[i])


class WindStreaks:
    def __init__(self, seed, W, H, r, count=5):
        rng = np.random.default_rng(seed)
        self.W, self.H, self.r, self.n, self.seed = W, H, r, count, seed
        self.period = rng.uniform(1.3, 3.0, count)
        self.off = rng.uniform(0, 3, count)
        self.dur = rng.uniform(0.28, 0.5, count)
        self.length = (rng.uniform(320, 760, count) * r).astype(int)
        self.thick = np.maximum(1, (rng.choice([1, 1, 2], count) * r).round().astype(int))
        self.inten = rng.uniform(0.28, 0.5, count)
        self._prof = {}

    def _profile(self, L, th):
        k = (L, th)
        if k not in self._prof:
            x = np.linspace(0, 1, L, dtype=np.float32)
            along = np.clip(np.sin(np.pi * x), 0, 1) ** 1.6 * (0.35 + 0.65 * x)
            yy = np.abs(np.linspace(-1, 1, th * 2 + 1, dtype=np.float32))
            across = np.exp(-(yy / 0.7) ** 2) if th > 1 else np.exp(-(yy * 1.2) ** 2)
            p = across[:, None] * along[None, :]
            col = np.array([235, 238, 245], np.float32)
            self._prof[k] = np.clip(p[..., None] * col, 0, 255).astype(np.uint8)
        return self._prof[k]

    def draw(self, frame, t):
        for i in range(self.n):
            tt = t + self.off[i]
            cyc = int(tt // self.period[i])
            ph = (tt % self.period[i]) / self.dur[i]
            if ph >= 1.0:
                continue
            h = np.random.default_rng(self.seed + i * 977 + cyc).uniform(0.12, 0.88)
            L = int(self.length[i])
            x = -L / 2 + ph * (self.W + L)
            spr = cv2.convertScaleAbs(self._profile(L, int(self.thick[i])),
                                      alpha=float(self.inten[i] * math.sin(math.pi * ph) ** 0.5))
            blit_add(frame, spr, x, h * self.H)


class SpeedLines:
    """Radial anime focus lines converging on ``focus``; 3 variants flicker every 2 frames."""

    def __init__(self, seed, W, H, r, focus, fps):
        self.W, self.H, self.fps = W, H, fps
        self.variants = []
        hw, hh = W // 2, H // 2
        yy, xx = np.mgrid[0:hh, 0:hw].astype(np.float32)
        fx, fy = focus[0] * hw, focus[1] * hh
        th = np.arctan2(yy - fy, xx - fx)
        rad = np.hypot(xx - fx, yy - fy) / hh
        bins = ((th + np.pi) / (2 * np.pi) * 4096).astype(np.int32) % 4096
        radial = smoothstep(0.36, 0.95, rad)
        for v in range(3):
            rng = np.random.default_rng(seed + 131 * v)
            ray = np.zeros(4096, np.float32)
            for _ in range(105):
                c = rng.integers(0, 4096)
                w = rng.uniform(1.6, 6.5)
                a = rng.uniform(0.5, 1.0)
                idx = (np.arange(-14, 15) + c) % 4096
                ray[idx] = np.maximum(ray[idx], a * np.clip(1 - np.abs(np.arange(-14, 15)) / w, 0, 1))
            m = (ray[bins] * radial * 255).astype(np.uint8)
            m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
            col = np.array([255, 246, 240], np.float32) / 255.0
            self.variants.append(cv2.merge([(m * c).astype(np.uint8) for c in col]))

    def draw(self, frame, t, i):
        # strong at the hit, decays over ~1.8 s
        k = 1.0 if t < 0.5 else max(0.0, 1.0 - (t - 0.5) / 1.3) ** 1.3
        if k <= 0.02:
            return
        layer = self.variants[(i // 2) % 3]
        cv2.add(frame, cv2.convertScaleAbs(layer, alpha=0.62 * k), dst=frame)


class RedGlow:
    def __init__(self, W, H):
        yy, xx = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
        nx = (xx / (W / 2) - 0.5) * 2
        ny = (yy / (H / 2) - 0.5) * 2
        d = np.sqrt(nx ** 2 * 0.8 + ny ** 2 * 1.2) / 1.4
        m = smoothstep(0.55, 1.05, d) ** 1.6
        m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
        col = np.array([205, 14, 26], np.float32)
        self.layer = np.clip(m[..., None] * col * 0.45, 0, 255).astype(np.uint8)

    def draw(self, frame, t):
        k = 0.62 + 0.38 * math.sin(2 * math.pi * 0.55 * t)
        cv2.add(frame, cv2.convertScaleAbs(self.layer, alpha=k), dst=frame)


class Atmosphere:
    def __init__(self, shot_id, effects, W, H, fps, focus=(0.5, 0.4), embers_count=None, embers_speed=1.0):
        r = H / 1080.0
        self.fps = fps
        eff = [e for e in (effects or [])]
        s = lambda name: seed_of(shot_id, name)
        self.red = RedGlow(W, H) if "red_glow" in eff else None
        self.embers = Embers(s("embers"), W, H, r, embers_count, embers_speed) if "embers" in eff else None
        self.dust = Dust(s("dust"), W, H, r) if "dust" in eff else None
        self.wind = WindStreaks(s("wind"), W, H, r) if "wind_streaks" in eff else None
        self.speed = SpeedLines(s("speed"), W, H, r, focus, fps) if "speed_lines" in eff else None

    def apply(self, frame, i, n=None):
        t = i / self.fps
        if self.red:
            self.red.draw(frame, t)
        if self.embers:
            self.embers.draw(frame, t)
        if self.dust:
            self.dust.draw(frame, t)
        if self.wind:
            self.wind.draw(frame, t)
        if self.speed:
            self.speed.draw(frame, t, i)
        return frame


# ---------------------------------------------------------------- transitions
FLASH_ALPHA = [0.97, 0.97, 0.72, 0.5, 0.3, 0.12]      # 2 near-white frames, 4 decaying
FLASH_COLOR = (255, 238, 234)
WHIP_STRENGTH = [1.0, 0.74, 0.5, 0.27, 0.1]
DISSOLVE_FRAMES = 8


def flash(frame, i):
    if i >= len(FLASH_ALPHA):
        return frame
    a = FLASH_ALPHA[i]
    solid = np.empty_like(frame)
    solid[:] = FLASH_COLOR
    return cv2.addWeighted(frame, 1 - a, solid, a, 0)


def whip(frame, i):
    if i >= len(WHIP_STRENGTH):
        return frame
    s = WHIP_STRENGTH[i]
    H, W = frame.shape[:2]
    shift = W * 0.32 * s ** 1.6
    M = np.float32([[1, 0, shift], [0, 1, 0]])
    out = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    L = int(W * 0.085 * s) | 1
    if L > 1:
        out = cv2.blur(out, (L, 1))
    return out


def dissolve(prev, cur, i, n=DISSOLVE_FRAMES):
    if i >= n:
        return cur
    a = (i + 1) / (n + 1)
    return cv2.addWeighted(prev, 1 - a, cur, a, 0)


# --------------------------------------------------------------------------- shot grades (continuity treatments)
def _lum(x):
    return (0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2])[..., None]


def night_grade(rgb: np.ndarray) -> np.ndarray:
    """A daytime frame passing as night: cool blue-teal curve, lowered exposure and saturation, blacks lifted slightly blue,
    highlights rolled off, a faint cold moonlight rim on the brightest edges.  (The soft vignette is `grade_vignette`.)"""
    x = rgb.astype(np.float32) / 255.0
    L = _lum(x)
    x = L + (x - L) * 0.50                                         # desaturate
    x = x * np.array([0.68, 0.90, 1.12], np.float32)               # blue-teal bias
    x = np.power(np.clip(x, 0, 1), 1.25) * 0.68                    # lower exposure, deeper mids
    x = np.where(x > 0.55, 0.55 + (x - 0.55) * 0.55, x)             # no daylight highlights
    x = x + np.array([0.010, 0.026, 0.060], np.float32) * (1.0 - x) ** 2   # lifted blue blacks
    # moonlight rim: blurred bright areas, pale cyan
    hi = np.clip(_lum(x)[..., 0] - 0.30, 0, 1)
    sig = max(2.0, rgb.shape[1] * 0.012)
    glow = cv2.GaussianBlur(hi, (0, 0), sig)
    rim = np.clip(glow - 0.85 * cv2.GaussianBlur(hi, (0, 0), sig * 4.0), 0, 1)[..., None]
    x = x + rim * np.array([0.10, 0.22, 0.40], np.float32)
    return np.clip(x * 255.0, 0, 255).astype(np.uint8)


def lamp_grade(rgb: np.ndarray) -> np.ndarray:
    """Interior lamplight: warm, low-key, slightly desaturated, warm-lifted blacks, tungsten highlights."""
    x = rgb.astype(np.float32) / 255.0
    L = _lum(x)
    x = L + (x - L) * 0.86
    x = x * np.array([1.12, 0.97, 0.74], np.float32)
    x = np.power(np.clip(x, 0, 1), 1.14) * 0.88
    x = x + 0.10 * (x * x * (3 - 2 * x) - x)                        # a touch of contrast
    x = x + np.array([0.034, 0.018, 0.006], np.float32) * (1.0 - x) ** 2
    return np.clip(x * 255.0, 0, 255).astype(np.uint8)


def mist_grade(rgb: np.ndarray) -> np.ndarray:
    """Light morning haze (boat / bridge / forest scenes): colour and contrast stay, blacks are only slightly lifted,
    a gentle cool tint and a mild bloom let highlights glow into the fog."""
    x = rgb.astype(np.float32) / 255.0
    L = _lum(x)
    x = L + (x - L) * 0.80                                         # light desaturation
    x = x * np.array([0.95, 1.01, 0.99], np.float32)               # faint cool cast
    x = 0.04 + x * 0.94                                            # haze: blacks slightly lifted
    x = x + np.array([0.010, 0.020, 0.017], np.float32) * (1.0 - x) ** 1.5      # cool blacks
    hi = np.clip(_lum(x)[..., 0] - 0.45, 0, 1)
    sig = max(2.0, rgb.shape[1] * 0.018)
    bloom = cv2.GaussianBlur(hi, (0, 0), sig)[..., None]
    x = x + bloom * np.array([0.10, 0.127, 0.12], np.float32)      # mild cool bloom
    x = x * 0.94 + 0.04 * cv2.GaussianBlur(x, (0, 0), sig * 0.7)   # a touch of diffusion
    return np.clip(x * 255.0, 0, 255).astype(np.uint8)


GRADES = {"night": night_grade, "interior_lamp": lamp_grade, "mist": mist_grade}
_GV = {}


def grade_vignette(W, H, name):
    """Soft vignette that goes with a grade (uint8 3-channel multiplier). Lamp = off-centre pool of light."""
    key = (W, H, name)
    if key in _GV:
        return _GV[key]
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    cx, cy = (0.5, 0.45) if name in ("night", "mist") else (0.5, 0.40)
    nx, ny = (xx / (W / 4) - cx) * 2, (yy / (H / 4) - cy) * 2
    d = np.clip(np.sqrt(nx ** 2 + (ny * 1.1) ** 2) / math.sqrt(2), 0, 1)
    k = {"night": 0.46, "mist": 0.30}.get(name, 0.40)
    m = 1 - k * d ** 1.9
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC)
    m8 = np.clip(m * 255, 0, 255).astype(np.uint8)
    _GV[key] = cv2.merge([m8, m8, m8])
    return _GV[key]


# ==================================================================================================================
# POWER treatments (the series' energy edits of REAL frames)
#
#   shot["power"] = {"kind": "rasengan", "at": [x, y], ...}   or a list of such dicts        (edit.json / shot_overrides.json)
#
#   common keys   kind      rasengan | impact | surge | memory | seal
#                 t         seconds after the shot start when the treatment begins (default 0)
#                 dur       seconds it lasts (default: to the end of the shot; impact / memory have their own length)
#                 at        [x, y] centre in OUTPUT-frame fractions (0..1), default = the shot's focus point
#                 src_at    [x, y] centre in SOURCE-image fractions: follows the camera move of a still (wins over `at`)
#                           (impact's speed lines and a speed_burst's line layers do NOT follow it frame by frame: they sit where
#                           the centre was on an earlier frame of the treatment.  That frame's centre is computed from the scene's
#                           camera (`map_at`), never remembered from the frames drawn so far: a frame is the same picture whether
#                           it is rendered alone, in a chunk or in a whole-shot render)
#                 k         strength multiplier (default 1.0)
#   rasengan      r (radius, fraction of the frame height, 0.13) grow (s, 0.45) pulse (Hz, 1.9) arms (6) wrap (0..1, 1.0)
#   impact        flash (frames, 3) punch (zoom, 0.04) lines (bool, True) lines_s (0.7) hue ("blue" | "white")
#   surge         count (motes, 70) ramp (start strength, 0.35) glow (0..1, 0.7) tone ("gold" | "blue")
#   memory        times [s, ...] (offsets of each shimmer, default [0]) len (0.55) echoes (4) spread (px at 1080p, 36) tint (True)
#   seal          r (0.26) rings (3) glyphs (14) draw (s it takes to be inked, 1.1) color ("ink" | "gold" | "blue") spin (deg/s, 7)
#   eyes          src_pts [[x, y]..] (source fractions) | auto N + region [x0,y0,x1,y1] | at_pts (output fractions)  r (px at 1080p, 5) stagger (s, 2.5) flicker (0..1, .35) glow (0..1, .8)
#   eye_open      src_at / at, r (px at 1080p, 34), dur (0.5 s): one red flare + ring pulse for the instant the eye opens
#   izanagi       t, dur (grey phase, 0.1-0.2 s = 3-6 frames, default 0.17), k: the shot REWINDS (jumps in and pulls back out, drains to
#                 grey with an upward scan / ripple band), flashes white for 2 frames and snaps back to full colour
#   dim           v (0..1) [v1: ramp to v1 over the shot], t, dur: a gentle frame-wide vignette that darkens with v (the eye dimming)
#
# Every treatment is clear of the caption zone (y > ~72 % of the height) and of the scoreboard badge (top-left corner),
# never leaves the frame static (it always moves) and is deterministic from (shot id, kind).
# ==================================================================================================================
POWER_KINDS = ("rasengan", "impact", "surge", "memory", "seal", "eyes", "eye_open", "izanagi", "dim")
_PM: dict = {}


def _sm(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def safe_mask(W, H):
    """Float (H, W) multiplier: 1 in the picture, ~0.12 in the caption band (y > 72 %), ~0.1 over the scoreboard corner."""
    key = ("safe", W, H)
    if key not in _PM:
        y = (np.arange(H, dtype=np.float32) / H)[:, None]
        x = (np.arange(W, dtype=np.float32) / W)[None, :]
        m = 1.0 - 0.88 * _sm((y - 0.66) / 0.09)
        badge = (1.0 - _sm((x - 0.215) / 0.05)) * (1.0 - _sm((y - 0.125) / 0.03))
        m = m * (1.0 - 0.9 * badge)
        _PM[key] = m.astype(np.float32)
    return _PM[key]


def _screen(base_f, glow_f):
    """Screen-blend two float32 0..255 arrays."""
    return 255.0 - (255.0 - base_f) * (255.0 - np.clip(glow_f, 0, 255)) / 255.0


# ---- exact strip kernels ------------------------------------------------------------------------------------------------
# The power treatments are float32 expressions over the whole frame (astype -> arithmetic -> clip -> astype).  Written as one
# numpy expression each step allocates a 25 MB temporary and every pass runs at memory speed; a (H, W, 1) * (3,) broadcast is
# worse still (numpy's inner loop is 3 elements long).  The kernels below evaluate THE SAME float32 operations, in the same
# order, element by element, but a strip of rows at a time in work buffers that stay in the CPU cache, with the frame viewed
# as (H, W * 3) so every inner loop is one long contiguous run.  Results are bit-identical to the reference expressions quoted
# in each docstring (tests/test_copycat_fastpaths.py compares them); anything that is not plain uint8 / float32 falls back to
# the reference expression itself.
_STRIP_BYTES = 360_000                     # one float32 work buffer of a strip (a few of them fit in a 2 MB L2 cache)
_SCR: dict = {}


def _strip_rows(W):
    return max(4, (_STRIP_BYTES // (W * 12)) // 4 * 4)


def _scratch(W, k, dtype=np.float32):
    """Work buffer k (flat, strip rows * W * 3 elements) for frames W wide.  A fixed handful of small arrays per process."""
    b = _SCR.get((W, k))
    if b is None:
        b = _SCR[(W, k)] = np.empty(_strip_rows(W) * W * 3, dtype)
    return b


def _view(buf, n, w):
    """A C-contiguous (n, w) window of a flat work buffer."""
    return buf[:n * w].reshape(n, w)


def _plain_u8(fr):
    return (isinstance(fr, np.ndarray) and fr.dtype == np.uint8 and fr.ndim == 3 and fr.shape[2] == 3 and fr.flags.c_contiguous
            and fr.flags.writeable)


def _rgb3(src, dst):
    """dst (n, w * 3) float32 <- src (n, w) float32 repeated per channel (g, g, g, g, g, g ..): a plain copy."""
    n, w = src.shape
    cv2.cvtColor(np.ascontiguousarray(src), cv2.COLOR_GRAY2BGR, dst=dst.reshape(n, w, 3))
    return dst


def _screen_mono(fr, gl, col, muls=(), mask=None, spans=None):
    """In place, bit-identical to::

        g = gl                                  # float32 (H, W)
        for k in muls: g = g * k                # python floats
        if mask is not None: g = g * mask       # float32 (H, W)
        fr[:] = np.clip(_screen(fr.astype(np.float32), g[..., None] * col), 0, 255).astype(np.uint8)

    ``spans`` = (lo, hi): per-row column ranges outside which the caller has PROVED the result equals the input (see
    ``_SCREEN_ID``); those pixels are not touched.  Two steps of the reference are identities and are skipped: the outer clip
    (255 - x with x in [0, 255] is already in range) and the float 255 - base (done exactly in uint8 before the conversion)."""
    H, W = fr.shape[:2]
    if not (_plain_u8(fr) and isinstance(gl, np.ndarray) and gl.dtype == np.float32 and gl.shape == (H, W)
            and col.dtype == np.float32 and col.shape == (3,)
            and (mask is None or (mask.dtype == np.float32 and mask.shape == (H, W)))
            and all(type(k) is float for k in muls)):
        g = gl
        for k in muls:
            g = g * k
        if mask is not None:
            g = g * mask
        fr[:] = np.clip(_screen(fr.astype(np.float32), g[..., None] * col), 0, 255).astype(np.uint8)
        return fr
    S = _strip_rows(W)
    frv = fr.reshape(H, W * 3)
    colrow = np.tile(col, W)
    Bf, Gf, Mf, Uf = _scratch(W, 0), _scratch(W, 1), _scratch(W, 2), _scratch(W, "u8", np.uint8)
    for y in range(0, H, S):
        y1 = min(H, y + S)
        n = y1 - y
        x0, x1 = 0, W
        if spans is not None:
            x0, x1 = int(spans[0][y:y1].min()), int(spans[1][y:y1].max())
            if x1 <= x0:
                continue
        w = x1 - x0
        src = gl[y:y1, x0:x1]
        m = _view(Mf, n, w)
        for k in muls:
            np.multiply(src, k, out=m)
            src = m
        if mask is not None:
            np.multiply(src, mask[y:y1, x0:x1], out=m)
            src = m
        g3 = _rgb3(src, _view(Gf, n, w * 3))
        np.multiply(g3, colrow[:w * 3], out=g3)
        np.clip(g3, 0, 255, out=g3)
        np.subtract(255.0, g3, out=g3)
        fs = frv[y:y1, x0 * 3:x1 * 3]
        u = _view(Uf, n, w * 3)
        np.bitwise_not(fs, out=u)                                    # 255 - base, exact
        b = _view(Bf, n, w * 3)
        np.copyto(b, u)
        np.multiply(b, g3, out=b)
        np.divide(b, 255.0, out=b)
        np.subtract(255.0, b, out=b)
        np.copyto(fs, b, casting="unsafe")
    return fr


def _add_scaled(fr, layer, s, mask):
    """In place, bit-identical to::

        fr[:] = np.clip(fr.astype(np.float32) + layer.astype(np.float32) * s * mask[..., None], 0, 255).astype(np.uint8)

    (uint8 frame and layer, python float s, float32 (H, W) mask)."""
    H, W = fr.shape[:2]
    if not (_plain_u8(fr) and _plain_u8(layer) and layer.shape == fr.shape and type(s) is float
            and mask.dtype == np.float32 and mask.shape == (H, W)):
        fr[:] = np.clip(fr.astype(np.float32) + layer.astype(np.float32) * s * mask[..., None], 0, 255).astype(np.uint8)
        return fr
    S = _strip_rows(W)
    frv, lav = fr.reshape(H, W * 3), layer.reshape(H, W * 3)
    Bf, Af, Mf = _scratch(W, 0), _scratch(W, 1), _scratch(W, 2)
    for y in range(0, H, S):
        y1 = min(H, y + S)
        n = y1 - y
        a = _view(Af, n, W * 3)
        np.copyto(a, lav[y:y1])
        np.multiply(a, s, out=a)
        np.multiply(a, _rgb3(mask[y:y1], _view(Mf, n, W * 3)), out=a)
        b = _view(Bf, n, W * 3)
        np.copyto(b, frv[y:y1])
        np.add(b, a, out=b)
        np.clip(b, 0, 255, out=b)
        np.copyto(frv[y:y1], b, casting="unsafe")
    return fr


# A screen of a uint8 base b with a glow g < _SCREEN_ID leaves b unchanged: (255 - b) * (255 - g) / 255 lies in
# [(255 - b) - 0.5 - eps, 255 - b] (float32 rounding is monotonic and (255 - b) * 255 / 255 is exact), so 255 - that is in
# [b, b + 0.5 + eps] and truncates to b.  A glow <= 0 is clipped to 0 and is the exact identity.
_SCREEN_ID = 0.5


def _roi(W, H, cx, cy, rad):
    x0, x1 = int(max(0, cx - rad)), int(min(W, cx + rad))
    y0, y1 = int(max(0, cy - rad)), int(min(H, cy + rad))
    return x0, y0, x1, y1


def _zoom_about(frame, cx, cy, z):
    if abs(z - 1.0) < 1e-4:
        return frame
    H, W = frame.shape[:2]
    M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
    return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


class _Fx:
    """Base: window handling (t / dur) + the centre point."""

    def __init__(self, spec, shot_id, W, H, fps, focus):
        self.spec = spec
        self.W, self.H, self.fps, self.r = W, H, fps, H / 1080.0
        self.t0 = float(spec.get("t", 0.0))
        self.dur = spec.get("dur")
        self.k = float(spec.get("k", 1.0))
        a = spec.get("at") or focus or (0.5, 0.4)
        self.at = (float(a[0]) * W, float(a[1]) * H)
        self.src_at = spec.get("src_at")
        self.seed = seed_of(shot_id, spec["kind"], spec.get("t", 0))
        self.rng = np.random.default_rng(self.seed)
        self.map_at = None                                # Power.apply: frame index -> that frame's src_map (camera maths only)
        self._cen = {}                                    # frame index -> centre on that frame (a pure memo of centre_on)

    def tracked(self):
        """True when the centre moves with the camera AND the scene can say where it is on any frame of the shot."""
        return self.src_at is not None and self.map_at is not None

    def centre_on(self, j):
        """The centre on frame j of the shot, from the scene's camera (only meaningful when tracked())."""
        c = self._cen.get(j)
        if c is None:
            c = self._cen[j] = self.centre(self.map_at(j))
        return c

    def centre(self, src_map):
        if self.src_at is not None and src_map is not None:
            p = src_map(float(self.src_at[0]), float(self.src_at[1]))
            if p is not None:
                return p
        return self.at

    def local(self, t, D):
        """seconds since the start of this treatment, or None when it is not running."""
        tt = t - self.t0
        if tt < 0:
            return None
        if self.dur is not None and tt > float(self.dur):
            return None
        return tt


class Rasengan(_Fx):
    def __init__(self, *a):
        super().__init__(*a)
        s = self.spec
        self.R = float(s.get("r", 0.13)) * self.H
        self.grow = float(s.get("grow", 0.45))
        self.pulse = float(s.get("pulse", 1.9))
        self.arms = int(s.get("arms", 6))
        self.wrap = float(s.get("wrap", 1.0))
        self._grid = {}

    def _polar(self, w, h, cx, cy, q):
        """cached per ROI size: (rho in units of R, theta) at 1/q resolution."""
        key = (w, h, round(cx, 1), round(cy, 1))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        dx, dy = (xx + 0.5) * q - cx, (yy + 0.5) * q - cy
        return np.hypot(dx, dy) / self.R, np.arctan2(dy, dx)

    def apply(self, fr, t, i, n, src_map=None):
        tt = self.local(t, n / self.fps)
        if tt is None:
            return fr
        H, W = self.H, self.W
        cx, cy = self.centre(src_map)
        g = float(_sm(tt / self.grow)) * self.k
        if self.dur is not None:
            g *= float(1 - _sm((tt - (float(self.dur) - 0.3)) / 0.3))
        if g <= 0.01:
            return fr
        pul = 1.0 + 0.13 * math.sin(2 * math.pi * self.pulse * tt) + 0.05 * math.sin(2 * math.pi * 3.7 * tt)
        R = self.R
        # ---- broad wrap light over the rest of the frame (quarter res, whole frame) -------------------------
        base = fr.astype(np.float32)
        if self.wrap > 0:
            q = 6
            hh, ww = H // q, W // q
            yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
            d = np.hypot((xx + 0.5) * q - cx, (yy + 0.5) * q - cy) / R
            wide = (np.exp(-(d / 3.6) ** 2) * 0.62 + np.exp(-(d / 9.0) ** 2) * 0.22)
            wide = cv2.resize(wide, (W, H), interpolation=cv2.INTER_LINEAR)
            lum = (0.299 * base[..., 0] + 0.587 * base[..., 1] + 0.114 * base[..., 2]) / 255.0
            sm_ = 0.25 + 0.75 * safe_mask(W, H)                       # the wrap light fades out over the caption band / badge
            wide = wide * sm_
            wr = (wide * (0.40 + 0.75 * lum) * g * pul * self.wrap)[..., None]
            tint = np.array([72, 150, 255], np.float32)
            base = _screen(base, wr * tint * 0.9)
            base *= (1.0 - 0.10 * g * self.wrap * sm_[..., None] * np.array([0.9, 0.35, -0.2], np.float32))          # cool the scene a touch
            base = np.clip(base, 0, 255)
        # ---- the sphere (ROI at half resolution) -------------------------------------------------------------
        rad = int(R * 4.4)
        x0, y0, x1, y1 = _roi(W, H, cx, cy, rad)
        if x1 > x0 and y1 > y0:
            q = 2
            w, h = (x1 - x0) // q, (y1 - y0) // q
            rho, th = self._polar(w, h, cx - x0, cy - y0, q)
            ang = tt * 7.5
            arms = self.arms
            twist = 1.9 * np.clip(rho, 0, 3.2)
            s1 = np.maximum(0, np.sin(arms * (th + twist) - ang * 2.0)) ** 5
            s2 = np.maximum(0, np.sin((arms * 1.5) * (th + 1.0 * twist) - ang * 3.1)) ** 6
            env = _sm((rho - 0.40) / 0.25) * np.exp(-(rho / 2.7) ** 2)
            streak = (s1 * 1.0 + s2 * 0.35) * env
            core = np.exp(-(rho / 0.30) ** 2) * 1.25
            body = _sm((1.05 - rho) / 0.55) * 0.78
            halo = 1.0 / (1.0 + (rho * 1.25) ** 2.3)
            sw = np.exp(-((rho - 1.18 - 0.05 * np.sin(ang)) / 0.14) ** 2) * 0.5          # bright spinning rim
            col_core = np.array([255, 255, 255], np.float32)
            col_body = np.array([150, 220, 255], np.float32)
            col_halo = np.array([70, 150, 255], np.float32)
            col_streak = np.array([190, 232, 255], np.float32)
            glow = (core[..., None] * col_core + body[..., None] * col_body + halo[..., None] * col_halo * 0.85
                    + streak[..., None] * col_streak * 0.95 + sw[..., None] * col_streak)
            glow = glow * (g * pul)
            glow = cv2.resize(glow, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
            roi = base[y0:y1, x0:x1]
            # keep the glow out of the caption band / badge corner
            m = safe_mask(W, H)[y0:y1, x0:x1, None]
            base[y0:y1, x0:x1] = _screen(roi, glow * m)
        fr[:] = np.clip(base, 0, 255).astype(np.uint8)
        return fr


class Impact(_Fx):
    FLASH = (0.80, 0.52, 0.26, 0.10)

    def __init__(self, *a):
        super().__init__(*a)
        s = self.spec
        self.nflash = int(s.get("flash", 3))
        self.punch = float(s.get("punch", 0.04))
        self.lines = bool(s.get("lines", True))
        self.lines_s = float(s.get("lines_s", 0.7))
        self.col = np.array([226, 240, 255] if s.get("hue", "blue") == "blue" else [255, 250, 244], np.float32)
        self.sl = None
        self._solid = None

    def first_frame(self):
        """The first frame of the shot the treatment acts on: the first one apply() does not return early on (its own test,
        frame by frame, so no rounding can disagree with it)."""
        j = max(0, int(math.floor((self.t0 - 1e-6) * self.fps)) - 1)
        while j / self.fps - self.t0 < -1e-6:
            j += 1
        return j

    def lines_centre(self, cx, cy):
        """Where the speed lines converge.  They are built once per shot and do not follow the camera: they sit where the
        centre is on the treatment's FIRST frame, which is what a whole-shot render has always drawn.  That point is computed
        from the camera (centre_on), not taken from whichever frame happens to be asked for first, so a frame rendered alone
        or in a chunk that starts inside the treatment gets the same lines.  Without map_at (a caller that only knows the
        current frame's map) the centre of the first frame asked for is all there is: equal for a render in frame order."""
        return self.centre_on(self.first_frame()) if self.tracked() else (cx, cy)

    def zoom_point(self, t, src_map):
        tt = t - self.t0
        if tt < 0 or tt > 0.8:
            return None
        return self.centre(src_map), 1.0 + self.punch * self.k * math.exp(-tt / 0.13)

    def apply(self, fr, t, i, n, src_map=None):
        tt = t - self.t0
        if tt < -1e-6:
            return fr
        fi = int(round(tt * self.fps))
        H, W = self.H, self.W
        cx, cy = self.centre(src_map)
        if self.lines and tt < self.lines_s + 0.1:
            if self.sl is None:
                lx, ly = self.lines_centre(cx, cy)
                self.sl = SpeedLines(self.seed, W, H, self.r, (lx / W, ly / H), self.fps)
            k = max(0.0, 1.0 - max(0.0, tt - 0.12) / self.lines_s) ** 1.4 * self.k
            if k > 0.02:
                layer = self.sl.variants[(fi // 2) % 3]
                _add_scaled(fr, layer, 0.78 * k, safe_mask(W, H))
        if 0 <= fi < self.nflash + 1:
            a = self.FLASH[min(fi, len(self.FLASH) - 1)] * (1.0 if fi < self.nflash else 0.4) * min(1.0, 0.6 + 0.4 * self.k)
            solid = self._solid
            if solid is None or solid.shape != fr.shape or solid.dtype != fr.dtype:      # the flat flash colour: one per shot
                solid = np.empty_like(fr)
                solid[:] = self.col.astype(np.uint8)
                self._solid = solid
            cv2.addWeighted(fr, 1 - a, solid, a, 0, dst=fr)
        return fr


class Surge(_Fx):
    COLS = {"gold": [(255, 214, 120), (255, 170, 80), (255, 240, 200), (170, 215, 255)],
            "blue": [(150, 215, 255), (200, 235, 255), (110, 170, 255), (255, 230, 170)]}

    def __init__(self, *a):
        super().__init__(*a)
        s = self.spec
        n = int(s.get("count", 110))
        W, H, r = self.W, self.H, self.r
        g = self.rng
        self.n = n
        self.x = g.uniform(0.04, 0.96, n) * W
        self.size = np.clip(g.lognormal(math.log(6.5), 0.5, n), 3.5, 18) * r
        self.speed = g.uniform(60, 190, n) * r * (0.6 + self.size / (12 * r))
        self.life = g.uniform(2.2, 4.2, n)
        self.off = g.uniform(0, 1, n) * self.life
        self.sway = g.uniform(14, 60, n) * r
        self.fx = g.uniform(0.2, 0.6, n)
        self.ph = g.uniform(0, 6.28, n)
        self.flick = g.uniform(2.5, 6.0, n)
        self.col = g.integers(0, 4, n)
        self.tone = s.get("tone", "gold")
        self.ramp = float(s.get("ramp", 0.35))
        self.glow = float(s.get("glow", 0.7))
        self.ybot = 0.74 * H
        self._glo = None                                                     # (centre, exp(-d^2) at 1/8 resolution)
        self._dots = {}                                                      # (size, colour) -> tinted float dot, <= 84 small sprites

    def _glow_lo(self, cx, cy):
        """The glow's exp(-d^2) at 1/8 resolution: a function of the centre only (one entry, recomputed when it moves)."""
        key = (type(cx), type(cy), cx, cy)
        if self._glo is None or self._glo[0] != key:
            W, H = self.W, self.H
            q = 8
            hh, ww = H // q, W // q
            yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
            d = np.hypot((xx + 0.5) * q - cx, (yy + 0.62 * q * 0 + 0.5) * q - cy) / (0.34 * H)
            self._glo = (key, np.exp(-d ** 2))
        return self._glo[1]

    def apply(self, fr, t, i, n, src_map=None):
        tt = self.local(t, n / self.fps)
        if tt is None:
            return fr
        W, H, r = self.W, self.H, self.r
        cx, cy = self.centre(src_map)
        D = max(n / self.fps - self.t0, 0.5)
        inten = (self.ramp + (1.0 - self.ramp) * float(_sm(tt / D))) * self.k * float(_sm(tt / 0.5))
        palette = self.COLS.get(self.tone, self.COLS["gold"])
        if self.glow > 0 and inten > 0:                                      # warm light breathing behind the subject
            # (inten <= 0: the glow is <= 0 everywhere, the screen clips it to 0 and returns the frame unchanged)
            gl = self._glow_lo(cx, cy) * (0.30 + 0.07 * math.sin(2 * math.pi * 0.7 * tt)) * inten * self.glow
            gl = cv2.resize(gl, (W, H), interpolation=cv2.INTER_LINEAR)
            _screen_mono(fr, gl, np.array(palette[0], np.float32), mask=safe_mask(W, H))
        cyc = (tt + self.off) % self.life
        u = cyc / self.life
        y = self.ybot - u * (self.ybot * 0.92) * (0.55 + 0.45 * self.speed / self.speed.max())
        x = (self.x + self.sway * np.sin(2 * math.pi * self.fx * tt + self.ph)) % W
        a = np.sin(math.pi * u) ** 0.9 * (0.72 + 0.28 * np.sin(self.flick * tt * 2 * math.pi + self.ph)) * inten
        m = safe_mask(W, H)
        for k in range(self.n):
            ak = float(a[k])
            if ak < 0.05:
                continue
            yk = float(y[k])
            ak *= float(m[min(H - 1, max(0, int(yk))), min(W - 1, max(0, int(x[k])))])
            if ak < 0.04:
                continue
            s = max(2, min(int(self.size[k] * (1.0 - 0.3 * u[k])), 22))
            ci = int(self.col[k])
            dot = self._dots.get((s, ci))
            if dot is None:                                                  # the mote in its colour: the same for every frame
                cc = np.array(palette[ci], np.float32) / np.array([238, 232, 218], np.float32)
                dot = self._dots[(s, ci)] = soft_dot(s).astype(np.float32) * cc
            spr = np.clip(dot * (0.95 * ak) * 2.1, 0, 255).astype(np.uint8)
            blit_add(fr, spr, float(x[k]), yk)
        return fr


class Memory(_Fx):
    OFFS = [(-1.0, -0.55), (1.0, -0.3), (-0.6, 0.9), (0.85, 0.7), (0.0, -1.1), (-1.2, 0.2)]

    def __init__(self, *a):
        super().__init__(*a)
        s = self.spec
        self.times = [float(x) for x in (s.get("times") or [self.t0])]
        self.len = float(s.get("len", 0.55))
        self.echoes = max(2, min(int(s.get("echoes", 4)), len(self.OFFS)))
        self.spread = float(s.get("spread", 46)) * self.r
        self.tint = bool(s.get("tint", True))

    def apply(self, fr, t, i, n, src_map=None):
        run = [x for x in self.times if 0 <= t - x <= self.len + 0.08]
        if not run:
            return fr
        x = run[-1]
        tt = t - x
        u = min(tt / self.len, 1.0)
        amp = (1.0 - float(_sm(u))) ** 1.4 * self.k
        snap = max(0.0, 1.0 - abs(tt - self.len) / 0.07) * self.k            # a quick brightening where the echoes meet
        W, H = self.W, self.H
        if not (_plain_u8(fr) and fr.shape[:2] == (H, W) and type(amp) is float and type(snap) is float):
            return self._apply_ref(fr, tt, amp, snap)
        if not (amp > 0.01 or snap > 0.02):
            return fr                                                         # the reference converts to float and straight back
        cx, cy = W / 2, H * 0.42
        warps = []
        if amp > 0.01:                                                        # every echo is a warp of the UNTOUCHED frame
            for e in range(self.echoes):
                ox, oy = self.OFFS[e]
                ph = e * 1.7
                dx = ox * self.spread * amp + 0.25 * self.spread * amp * math.sin(tt * 18 + ph)
                dy = oy * self.spread * 0.7 * amp
                z = 1.0 + (0.018 if e % 2 else -0.012) * amp * 3
                M = np.float32([[z, 0, dx + cx - z * cx], [0, z, dy + cy - z * cy]])
                warps.append(cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(H, W * 3))
            w = 0.62 * min(1.0, amp * 1.3)
            tints = (np.tile(np.array([1.05, 0.98, 0.9], np.float32), W), np.tile(np.array([0.88, 0.97, 1.08], np.float32), W))
        if snap > 0.02:                                                       # _screen(base, full(70 * snap)): one float32 factor
            tv = (255.0 - np.clip(np.full(1, 70.0 * snap, np.float32), 0, 255))[0]
        # the reference maths (see _apply_ref), a strip of rows at a time: same float32 operations in the same order
        S = _strip_rows(W)
        frv = fr.reshape(H, W * 3)
        Bf, Af, Tf = _scratch(W, 0), _scratch(W, 1), _scratch(W, 2)
        for y in range(0, H, S):
            y1 = min(H, y + S)
            m = y1 - y
            b = _view(Bf, m, W * 3)
            np.copyto(b, frv[y:y1])
            if warps:
                acc, tmp = _view(Af, m, W * 3), _view(Tf, m, W * 3)
                for e, wp in enumerate(warps):
                    dst = tmp if e else acc                                   # (0 + echo 0 is echo 0)
                    np.copyto(dst, wp[y:y1])
                    if self.tint:
                        np.multiply(dst, tints[e % 2], out=dst)
                    if e:
                        np.add(acc, tmp, out=acc)
                np.multiply(b, 1 - w, out=b)
                np.divide(acc, self.echoes, out=acc)
                np.multiply(acc, w, out=acc)
                np.add(b, acc, out=b)
            if snap > 0.02:
                np.subtract(255.0, b, out=b)
                np.multiply(b, tv, out=b)
                np.divide(b, 255.0, out=b)
                np.subtract(255.0, b, out=b)
            np.clip(b, 0, 255, out=b)
            np.copyto(frv[y:y1], b, casting="unsafe")
        return fr

    def _apply_ref(self, fr, tt, amp, snap):
        """The reference expression of ``apply`` (whole-frame float32 arrays); the strip loop above computes exactly this."""
        W, H = self.W, self.H
        cx, cy = W / 2, H * 0.42
        base = fr.astype(np.float32)
        if amp > 0.01:
            acc = np.zeros_like(base)
            for e in range(self.echoes):
                ox, oy = self.OFFS[e]
                ph = e * 1.7
                dx = ox * self.spread * amp + 0.25 * self.spread * amp * math.sin(tt * 18 + ph)
                dy = oy * self.spread * 0.7 * amp
                z = 1.0 + (0.018 if e % 2 else -0.012) * amp * 3
                M = np.float32([[z, 0, dx + cx - z * cx], [0, z, dy + cy - z * cy]])
                ec = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
                if self.tint:
                    ec *= np.array([1.05, 0.98, 0.9], np.float32) if e % 2 == 0 else np.array([0.88, 0.97, 1.08], np.float32)
                acc += ec
            w = 0.62 * min(1.0, amp * 1.3)
            base = base * (1 - w) + acc / self.echoes * w
        if snap > 0.02:
            base = _screen(base, np.full_like(base, 70.0 * snap))
        fr[:] = np.clip(base, 0, 255).astype(np.uint8)
        return fr


class Seal(_Fx):
    COLS = {"ink": ((20, 18, 26), (240, 234, 214)), "gold": ((48, 28, 8), (255, 216, 112)), "blue": ((8, 20, 44), (160, 220, 255))}

    def __init__(self, *a):
        super().__init__(*a)
        s = self.spec
        self.R = float(s.get("r", 0.26)) * self.H
        self.rings = int(s.get("rings", 3))
        self.nglyph = int(s.get("glyphs", 16))
        self.draw_s = float(s.get("draw", 1.1))
        self.spin = float(s.get("spin", 7.0))
        self.dark, self.light = self.COLS.get(s.get("color", "ink"), self.COLS["ink"])
        g = self.rng
        self.glyphs = []                                    # per glyph: angle, polyline (unit cell, brush-like right-angle strokes)
        for k in range(self.nglyph):
            pts = [(float(g.uniform(-1, 1)), float(g.uniform(-1, 1)))]
            for _ in range(int(g.integers(4, 7))):
                x, y = pts[-1]
                if g.random() < 0.5:
                    x = float(np.clip(x + g.choice([-1, 1]) * g.uniform(0.6, 1.6), -1.4, 1.4))
                else:
                    y = float(np.clip(y + g.choice([-1, 1]) * g.uniform(0.6, 1.6), -1.4, 1.4))
                pts.append((x, y))
            self.glyphs.append((2 * math.pi * k / self.nglyph, pts))
        self.rad = [1.0, 0.80, 0.60][:self.rings]
        self.gaps = [(float(g.uniform(0, 6.28)), float(g.uniform(0.30, 0.7))) for _ in range(self.rings)]

    def _stroke(self, layer, pts, w, dark_w):
        pts = np.array(pts, np.float32).reshape(-1, 1, 2)
        pts = np.round(pts * 16).astype(np.int32)
        cv2.polylines(layer, [pts], False, self.dark, dark_w, cv2.LINE_AA, 4)
        cv2.polylines(layer, [pts], False, self.light, w, cv2.LINE_AA, 4)

    def apply(self, fr, t, i, n, src_map=None):
        tt = self.local(t, n / self.fps)
        if tt is None:
            return fr
        W, H, r = self.W, self.H, self.r
        cx, cy = self.centre(src_map)
        R = self.R
        prog = min(1.0, tt / self.draw_s)
        fade = 1.0 * float(_sm(tt / 0.15))
        if self.dur is not None:
            fade *= float(1 - _sm((tt - (float(self.dur) - 0.35)) / 0.35))
        if fade <= 0.01:
            return fr
        x0, y0, x1, y1 = _roi(W, H, cx, cy, R * 1.3)
        if x1 <= x0 or y1 <= y0:
            return fr
        layer = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
        ox, oy = cx - x0, cy - y0
        spin = math.radians(self.spin) * tt
        lw = max(2, int(round(4.0 * r)))
        dw = lw + max(2, int(round(4.0 * r)))
        cv2.setNumThreads(1)

        def P(rad, a):
            return (ox + rad * math.cos(a), oy + rad * math.sin(a))

        for ri, rr in enumerate(self.rad):
            rad = R * rr
            sgn = 1 if ri % 2 == 0 else -1
            a0 = self.gaps[ri][0] + sgn * spin
            sweep = 2 * math.pi * float(_sm(min(1.0, max(0.0, prog * 1.3 - 0.13 * ri))))
            gap0, gapw = self.gaps[ri][0] + sgn * spin * 0.5, self.gaps[ri][1]
            steps = max(8, int(sweep / 0.04))
            ang = a0 + sgn * np.linspace(0, sweep, steps)
            keep = np.abs(((ang - gap0 + math.pi) % (2 * math.pi)) - math.pi) > gapw / 2
            seg = []
            for a_, kp in zip(ang, keep):
                if kp:
                    seg.append(P(rad, a_))
                else:
                    if len(seg) > 1:
                        self._stroke(layer, seg, lw, dw)
                    seg = []
            if len(seg) > 1:
                self._stroke(layer, seg, lw, dw)
            nt = 36 if ri == 0 else 18
            for tk in range(nt):
                f = tk / nt
                if f > prog * 1.3 - 0.13 * ri:
                    continue
                ta = a0 + sgn * 2 * math.pi * f
                ln = R * (0.05 if tk % 3 else 0.09)
                self._stroke(layer, [P(rad, ta), P(rad - ln, ta)], max(1, lw - 1), dw - 1)
        # glyph band between ring 0 and ring 1
        gr = R * (self.rad[0] + (self.rad[1] if self.rings > 1 else 0.8)) / 2
        cell = R * 0.058
        for ga, pts in self.glyphs:
            if ga / (2 * math.pi) > prog * 1.1:
                continue
            a = ga + 0.55 * spin
            gx, gy = P(gr, a)
            c, s_ = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
            poly = [(gx + cell * (u * c - v * s_), gy + cell * (u * s_ + v * c)) for (u, v) in pts]
            self._stroke(layer, poly, lw, dw)
        # inscribed hexagram on the innermost ring (two triangles, drawn after the rings)
        if self.rings >= 2:
            hr = R * self.rad[-1] * 0.98
            k2 = float(_sm((prog - 0.45) / 0.55))
            for tri in (0, 1):
                a0 = (-math.pi / 2 if tri == 0 else math.pi / 2) - sgn * spin * 0.8
                verts = [P(hr, a0 + 2 * math.pi * q / 3) for q in range(3)] + [P(hr, a0)]
                nseg = k2 * 3
                pts = [verts[0]]
                for q in range(3):
                    f = min(1.0, max(0.0, nseg - q))
                    if f <= 0:
                        break
                    pts.append((verts[q][0] + (verts[q + 1][0] - verts[q][0]) * f, verts[q][1] + (verts[q + 1][1] - verts[q][1]) * f))
                if len(pts) > 1:
                    self._stroke(layer, pts, lw, dw)
            cv2.circle(layer, (int(ox), int(oy)), int(R * 0.1), self.dark, dw, cv2.LINE_AA)
            cv2.circle(layer, (int(ox), int(oy)), int(R * 0.1), self.light, lw, cv2.LINE_AA)
        m = safe_mask(W, H)[y0:y1, x0:x1]
        lay = layer.astype(np.float32)
        cov = np.clip(lay.sum(axis=2) / 90.0, 0, 1) * m * fade * min(1.0, 0.55 + 0.45 * self.k)
        roi = fr[y0:y1, x0:x1].astype(np.float32)
        lightness = (lay.max(axis=2) > 150).astype(np.float32)
        gl = cv2.GaussianBlur(lightness, (0, 0), 9 * r)[..., None] * np.array(self.light, np.float32) * 0.75 * (m * fade)[..., None]
        roi = _screen(roi, gl)
        roi = roi * (1 - cov[..., None]) + lay * cov[..., None]
        fr[y0:y1, x0:x1] = np.clip(roi, 0, 255).astype(np.uint8)
        return fr


class Eyes(_Fx):
    """A crowd of eyes lighting up red: each point ignites (random but deterministic order over `stagger` seconds) with a quick over-bright
    pop, then breathes.  Points follow the camera like `src_at`; `auto N` scatters N glints inside `region` (source fractions) when the
    clones are too small to mark by hand.  Everything is multiplied by `safe_mask` (caption band, scoreboard corner)."""

    def __init__(self, *a):
        super().__init__(*a)
        s = self.spec
        g = self.rng
        self.R = float(s.get("r", 5.0)) * self.r
        self.stagger = float(s.get("stagger", 2.5))
        self.flicker = float(s.get("flicker", 0.35))
        self.glow = float(s.get("glow", 0.8))
        pts = [tuple(p) for p in (s.get("src_pts") or [])]
        self.mode = "src"
        if not pts and s.get("at_pts"):
            pts = [tuple(p) for p in s["at_pts"]]
            self.mode = "at"
        n_auto = int(s.get("auto", 0))
        if n_auto and not pts:
            x0, y0, x1, y1 = s.get("region") or [0.05, 0.15, 0.95, 0.62]
            avoid = s.get("avoid") or []                                      # ellipses [cx, cy, rx, ry] (source fractions) that stay dark
            for _ in range(n_auto):                                           # best-candidate sampling: spread, never clumped
                best, bd = None, -1.0
                for _c in range(14):
                    c = (float(g.uniform(x0, x1)), float(g.uniform(y0, y1)))
                    if any(((c[0] - a[0]) / a[2]) ** 2 + ((c[1] - a[1]) / a[3]) ** 2 < 1.0 for a in avoid):
                        continue
                    d = min([math.hypot(c[0] - q[0], c[1] - q[1]) for q in pts] or [9.0])
                    if d > bd:
                        best, bd = c, d
                if best is not None:
                    pts.append(best)
        self.pts = pts
        n = max(len(pts), 1)
        order = g.permutation(n)
        self.t_on = [0.0] * len(pts)
        for rank, i in enumerate(order[:len(pts)]):
            self.t_on[i] = (rank / max(n - 1, 1)) * self.stagger ** 1.0 + float(g.uniform(0, 0.12))
        # earlier ones cluster a little (accelerating ignition): t^1.35 shaping keeps it reading as a wave
        mx = max(self.t_on) if self.t_on else 1.0
        self.t_on = [mx * (t / mx) ** 1.35 if mx > 0 else 0 for t in self.t_on]
        self.size = [float(g.uniform(0.75, 1.25)) for _ in pts]
        self.ph = [float(g.uniform(0, 6.283)) for _ in pts]
        self.fq = [float(g.uniform(0.6, 1.5)) for _ in pts]
        self._spr = {}

    def _sprite(self, R):
        key = round(R, 1)
        if key not in self._spr:
            rad = int(R * 6) + 2
            yy, xx = np.mgrid[-rad:rad + 1, -rad:rad + 1].astype(np.float32)
            d = np.hypot(xx, yy) / R
            core = np.clip(1.6 * (1.0 - _sm((d - 0.55) / 0.55)), 0, 1)          # small, sharp-edged core
            hot = np.exp(-(d / 0.34) ** 2)
            glow = np.exp(-(d / 2.5) ** 1.3) * 0.6                               # night: soft red bloom
            tight = np.exp(-(d / 1.5) ** 1.6) * 0.5                              # day: tight glow
            halo = np.exp(-(d / 1.9) ** 2)                                       # day: a faint dark ring so the red reads on bright ground
            self._spr[key] = (core, hot, glow, tight, halo, rad)
        return self._spr[key]

    def env(self, s, k):
        """brightness envelope of eye k, s seconds after its ignition (None before)."""
        if s < 0:
            return 0.0
        rise = float(_sm(s / 0.09))
        pop = 1.0 + 1.1 * math.exp(-s / 0.20)                                  # the over-bright pop that settles
        breath = 1.0 + self.flicker * (0.16 * math.sin(2 * math.pi * self.fq[k] * s + self.ph[k]) + 0.06 * math.sin(2 * math.pi * 3.1 * s + 2 * self.ph[k]))
        return rise * pop * breath

    def apply(self, fr, t, i, n, src_map=None):
        tt = self.local(t, n / self.fps)
        if tt is None or not self.pts:
            return fr
        W, H = self.W, self.H
        base = fr.astype(np.float32)
        add = np.zeros_like(base)
        alpha = np.zeros(base.shape[:2], np.float32)
        dark = np.zeros(base.shape[:2], np.float32)
        sm_ = safe_mask(W, H)
        touched = False
        night_c, day_c = np.array([240, 26, 26], np.float32), np.array([176, 8, 16], np.float32)
        colmap = np.zeros(base.shape, np.float32)
        for k, p in enumerate(self.pts):
            e = self.env(tt - self.t_on[k], k) * self.k
            if e <= 0.01:
                continue
            if self.mode == "src":
                m = src_map(float(p[0]), float(p[1])) if src_map is not None else (p[0] * W, p[1] * H)
            else:
                m = (p[0] * W, p[1] * H)
            if m is None:
                continue
            cx, cy = m
            R = self.R * self.size[k]
            core, hot, glow, tight, halo, rad = self._sprite(R)
            x0, y0 = int(round(cx)) - rad, int(round(cy)) - rad
            ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W, x0 + 2 * rad + 1), min(H, y0 + 2 * rad + 1)
            if ax1 <= ax0 or ay1 <= ay0:
                continue
            sl = (slice(ay0 - y0, ay1 - y0), slice(ax0 - x0, ax1 - x0))
            vis = sm_[ay0:ay1, ax0:ax1]
            # local luminance of the picture around the eye picks the look: 0 = night / dark ground, 1 = bright daylight
            win = base[max(0, int(cy) - rad):int(cy) + rad + 1, max(0, int(cx) - rad):int(cx) + rad + 1]
            lum = float(win.mean() / 255.0) if win.size else 0.3
            dk = float(_sm((lum - 0.36) / 0.22))
            ee = min(e, 1.7)
            gl = (glow[sl] * (1 - dk) * 0.8 + tight[sl] * dk * 0.45) * self.glow * ee
            add[ay0:ay1, ax0:ax1] += (gl * vis)[..., None] * np.array([255, 30, 20], np.float32) + (hot[sl] * vis * ee * (0.5 + 0.5 * dk))[..., None] * np.array([40, 140, 110], np.float32)
            a = np.clip(core[sl] * min(e, 1.4), 0, 1) * vis
            colmap[ay0:ay1, ax0:ax1] = np.where((a > alpha[ay0:ay1, ax0:ax1])[..., None], (night_c * (1 - dk) + day_c * dk), colmap[ay0:ay1, ax0:ax1])
            alpha[ay0:ay1, ax0:ax1] = np.maximum(alpha[ay0:ay1, ax0:ax1], a)
            dark[ay0:ay1, ax0:ax1] = np.maximum(dark[ay0:ay1, ax0:ax1], halo[sl] * dk * 0.38 * vis)
            touched = True
        if not touched:
            return fr
        base = base * (1.0 - dark[..., None])
        a = alpha[..., None]
        base = base * (1.0 - a) + colmap * a
        out = _screen(base, add)
        fr[:] = np.clip(out, 0, 255).astype(np.uint8)
        return fr


class EyeOpen(_Fx):
    """The instant the Sharingan opens: a hot red flare on the eye and one expanding ring, 0.5 s, then gone (subtle)."""

    def __init__(self, *a):
        super().__init__(*a)
        s = self.spec
        self.R = float(s.get("r", 34.0)) * self.r
        self.len = float(s.get("dur", 0.5)) if s.get("dur") else 0.5

    def apply(self, fr, t, i, n, src_map=None):
        tt = t - self.t0
        if tt < 0 or tt > self.len:
            return fr
        W, H = self.W, self.H
        cx, cy = self.centre(src_map)
        u = tt / self.len
        flare = math.exp(-tt / 0.11) * float(_sm(tt / 0.025)) * self.k
        ring_r = self.R * (0.5 + 2.6 * float(_sm(u)) ** 0.7)
        ring_a = (1 - float(_sm(u))) ** 1.3 * float(_sm(tt / 0.03)) * 0.8 * self.k
        rad = int(self.R * 5.2) + 2
        x0, y0, x1, y1 = _roi(W, H, cx, cy, rad)
        if x1 <= x0 or y1 <= y0:
            return fr
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
        vis = safe_mask(W, H)[y0:y1, x0:x1]
        w = max(self.R * 0.16, 1.5)
        ring = np.exp(-((d - ring_r) / w) ** 2) * ring_a
        glow = np.exp(-(d / (self.R * 1.1)) ** 2) * flare * 0.9 + np.exp(-(d / (self.R * 2.6)) ** 1.5) * flare * 0.35
        hot = np.exp(-(d / (self.R * 0.35)) ** 2) * flare
        roi = fr[y0:y1, x0:x1].astype(np.float32)
        add = (ring + glow)[..., None] * np.array([255, 36, 26], np.float32) + hot[..., None] * np.array([120, 90, 80], np.float32)
        roi = _screen(roi, add * vis[..., None])
        fr[y0:y1, x0:x1] = np.clip(roi, 0, 255).astype(np.uint8)
        return fr


def _radial(W, H, q=8, cy=0.47):
    """Cached (H, W, 1) float radial distance 0 (centre) .. ~1 (corners)."""
    key = ("rad", W, H, cy)
    if key not in _PM:
        yy, xx = np.mgrid[0:H // q, 0:W // q].astype(np.float32)
        d = np.hypot((xx / (W / q) - 0.5) * 2, (yy / (H / q) - cy) * 2 * 0.92) / math.sqrt(2)
        _PM[key] = cv2.resize(np.clip(d, 0, 1.2).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    return _PM[key]


def _grey(f32, k, tint=(0.94, 1.0, 1.08)):
    """Blend float RGB toward its (tinted) luminance by k (0..1 or an (H, W, 1) array)."""
    lum = (0.299 * f32[..., 0] + 0.587 * f32[..., 1] + 0.114 * f32[..., 2])[..., None]
    return f32 * (1 - k) + lum * np.asarray(tint, np.float32) * k


class Izanagi(_Fx):
    """Izanagi: reality rewrites itself.  On frame 0 the picture jumps IN (z 1.10) and pulls straight back out (the rewind) while it drains
    to cold grey and an upward scan band ripples the rows; then 2 frames of white flash and the colour snaps back with a tiny settle punch."""

    def __init__(self, *a):
        super().__init__(*a)
        self.G = int(min(6, max(3, round(float(self.spec.get("dur", 0.17)) * self.fps))))     # grey / scan frames
        self.dur = None

    def apply(self, fr, t, i, n, src_map=None):
        f = int(round((t - self.t0) * self.fps))
        G, k = self.G, min(1.5, self.k)
        if f < 0 or f > G + 6:
            return fr
        H, W, r = self.H, self.W, self.r
        cx, cy = self.centre(src_map)
        if f < G:                                                   # rewind: zoom back out + grey + scan ripple
            u = f / max(G - 1, 1)
            z = 1.0 + 0.10 * k * (1 - u) ** 1.5
            out = _zoom_about(fr, cx, cy, z)
            band_c = H * (1.05 - 1.2 * u)                           # the scan band travels UP (time running backwards)
            bh = 0.20 * H
            y = np.arange(H, dtype=np.float32)
            bm = np.exp(-((y - band_c) / bh) ** 2)
            dx = (np.sin(y / (17.0 * r) + f * 1.9) * 26.0 * r * k * bm + np.sin(y / (5.0 * r) + f) * 3.0 * r * k * bm)
            mx = np.tile(np.arange(W, dtype=np.float32)[None, :], (H, 1)) - dx[:, None]
            my = np.tile(y[:, None], (1, W))
            out = cv2.remap(out, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            f32 = out.astype(np.float32)
            g = min(1.0, (f + 1) / 2.0) * min(1.0, 0.85 * k)
            f32 = _grey(f32, g, (0.92, 0.98, 1.10))
            f32 = f32 * (1 + 0.30 * bm[:, None, None] * k) + 34 * bm[:, None, None] * k        # the band glows a little
            lines = (np.sin(y * 0.9 + f * 7.0) > 0.985).astype(np.float32) * 0.35 * k          # thin tracking lines
            f32 = f32 + 255 * lines[:, None, None] * bm[:, None, None]
            fr[:] = np.clip(f32, 0, 255).astype(np.uint8)
        elif f < G + 2:                                             # the flash: white, colour back underneath
            a = (0.78, 0.36)[f - G] * min(1.0, 0.6 + 0.4 * k)
            solid = np.full_like(fr, 255)
            cv2.addWeighted(fr, 1 - a, solid, a, 0, dst=fr)
        else:                                                       # snap back to full colour with a small settle
            z = 1.0 + 0.025 * k * math.exp(-(f - G - 2) / 1.4)
            fr[:] = _zoom_about(fr, cx, cy, z)
        return fr


class Dim(_Fx):
    """The eye dimming: a gentle frame-wide vignette that darkens (and slightly cools / desaturates) with v in 0..1."""

    def apply(self, fr, t, i, n, src_map=None):
        tt = self.local(t, n / self.fps)
        if tt is None:
            return fr
        v0 = float(self.spec.get("v", 0.3))
        v1 = float(self.spec.get("v1", v0))
        D = float(self.dur) if self.dur is not None else max(n / self.fps - self.t0, 1e-3)
        v = min(1.0, max(0.0, (v0 + (v1 - v0) * min(1.0, tt / D)) * self.k))
        if v <= 0.002:
            return fr
        m = _radial(self.W, self.H)
        mul = 1.0 - v * (0.16 + 0.74 * np.clip((m - 0.15) / 0.85, 0, 1) ** 1.2)
        f32 = _grey(fr.astype(np.float32), v * (0.12 + 0.30 * np.clip(m, 0, 1)), (0.95, 1.0, 1.06)) * mul
        fr[:] = np.clip(f32, 0, 255).astype(np.uint8)
        return fr


_FX = {"rasengan": Rasengan, "impact": Impact, "surge": Surge, "memory": Memory, "seal": Seal, "eyes": Eyes, "eye_open": EyeOpen,
       "izanagi": Izanagi, "dim": Dim}


# ==================================================================================================================
# FLASH-FORWARD treatment (Part 3 cold opens: beats with "flash_forward": true)
#   edit.json "flash_forward": [[t0, t1], ...]  -> the whole picture reads as "the future": cold silver bleach that grows toward the
#   edges, a soft lifted haze in the corners, a faint projector flicker, and a 4-frame white skip at each end of a span.
# ==================================================================================================================
FF_RAMP = 0.18


def flash_forward_k(t, spans):
    """(strength 0..1, skip flash 0..1) of the flash-forward look at time t (s)."""
    k, skip = 0.0, 0.0
    for a, b in spans or ():
        if a - 0.2 <= t <= b + 0.2:
            k = max(k, float(_sm((t - a) / FF_RAMP + 0.5) * _sm((b - t) / FF_RAMP + 0.5)))
            for edge in (a, b):
                fi = (t - edge) * 30.0
                if -0.5 <= fi < 4:
                    skip = max(skip, 0.26 * (1 - max(fi, 0) / 4))
    return k, skip


def flash_forward(fr, t, spans):
    k, skip = flash_forward_k(t, spans)
    if k <= 0.002 and skip <= 0.002:
        return fr
    H, W = fr.shape[:2]
    if not (_plain_u8(fr) and type(k) is float and type(skip) is float):
        return _flash_forward_ref(fr, t, k, skip)
    # the reference maths (_flash_forward_ref), a strip of rows at a time: same float32 operations in the same order
    rad = _radial(W, H)[..., 0]
    flick = 1.0 + 0.025 * k * math.sin(t * 2 * math.pi * 11.3) * math.sin(t * 2 * math.pi * 3.1)
    S = _strip_rows(W)
    frv = fr.reshape(H, W * 3)
    tint = np.tile(np.asarray((0.90, 0.99, 1.13), np.float32), W)
    Bf, Af, Tf, Mf, Kf, Lf = (_scratch(W, j) for j in range(6))
    for y in range(0, H, S):
        y1 = min(H, y + S)
        n = y1 - y
        b = _view(Bf, n, W * 3)
        np.copyto(b, frv[y:y1])
        if k > 0.002:
            m = _view(Mf, n, W)
            np.clip(rad[y:y1], 0, 1, out=m)
            kk = _view(Kf, n, W)                                      # k * (0.30 + 0.58 * m)
            np.multiply(m, 0.58, out=kk)
            np.add(kk, 0.30, out=kk)
            np.multiply(kk, k, out=kk)
            b3 = b.reshape(n, W, 3)
            lum, tmp = _view(Lf, n, W), _view(Tf, n, W)
            np.multiply(b3[..., 0], 0.299, out=lum)
            np.multiply(b3[..., 1], 0.587, out=tmp)
            np.add(lum, tmp, out=lum)
            np.multiply(b3[..., 2], 0.114, out=tmp)
            np.add(lum, tmp, out=lum)
            a = _rgb3(lum, _view(Af, n, W * 3))                       # lum * tint * kk
            np.multiply(a, tint, out=a)
            t3 = _rgb3(kk, _view(Tf, n, W * 3))
            np.multiply(a, t3, out=a)
            np.subtract(1, t3, out=t3)                                # f32 * (1 - kk)
            np.multiply(b, t3, out=b)
            np.add(b, a, out=b)
            np.multiply(b, 1 - 0.10 * k, out=b)
            np.square(m, out=m)                                       # (34 * m ** 2 + 6) * k
            np.multiply(m, 34, out=m)
            np.add(m, 6, out=m)
            np.multiply(m, k, out=m)
            np.add(b, _rgb3(m, _view(Af, n, W * 3)), out=b)
            np.multiply(b, flick, out=b)
        if skip > 0.002:
            np.multiply(b, 1 - skip, out=b)
            np.add(b, 255 * skip, out=b)
        np.clip(b, 0, 255, out=b)
        np.copyto(frv[y:y1], b, casting="unsafe")
    return fr


def _flash_forward_ref(fr, t, k, skip):
    """The reference expression of ``flash_forward`` (whole-frame float32 arrays); the strip loop computes exactly this."""
    H, W = fr.shape[:2]
    m = np.clip(_radial(W, H), 0, 1)
    f32 = fr.astype(np.float32)
    if k > 0.002:
        f32 = _grey(f32, k * (0.30 + 0.58 * m), (0.90, 0.99, 1.13))
        f32 = f32 * (1 - 0.10 * k) + (34 * m ** 2 + 6) * k                         # washed, lifted corners
        f32 *= 1.0 + 0.025 * k * math.sin(t * 2 * math.pi * 11.3) * math.sin(t * 2 * math.pi * 3.1)
    if skip > 0.002:
        f32 = f32 * (1 - skip) + 255 * skip
    fr[:] = np.clip(f32, 0, 255).astype(np.uint8)
    return fr


class FlashForwardScene:
    """Wraps a scene: frame i of the shot gets the flash-forward look at its absolute time (f0 + i) / fps."""

    def __init__(self, scene, spans, f0, fps):
        self.scene, self.spans, self.f0, self.fps = scene, spans, f0, fps

    def frame(self, i, n):
        return flash_forward(self.scene.frame(i, n), (self.f0 + i) / self.fps, self.spans)


# ==================================================================================================================
# END SCENE (Part 3 segment 4: beats with "end_scene": true -> one held shot with shots[].end_scene)
#   The last frame of the story held with a slow push; a dark gradient grows in over `ramp` s and leaves two 16:9 rectangles
#   (YouTube end-screen video elements) clean: nothing of ours is drawn inside them (captions sit below, the badge above-left).
# ==================================================================================================================
END_RECTS = {                                       # 1080p design px (x0, y0, x1, y1): 640 x 360 thumbnails
    "side": ((230, 384, 870, 744), (1050, 384, 1690, 744)),
    "right": ((1250, 120, 1810, 435), (1250, 462, 1810, 777)),
}


def end_rects(spec, W=1920, H=1080):
    r = H / 1080.0
    return [tuple(int(round(v * r)) for v in rc) for rc in END_RECTS[(spec or {}).get("layout", "side")]]


def end_scene(fr, tt, spec, guides=False):
    """Darken frame fr in place for the end scene, tt s after it starts."""
    spec = spec or {}
    H, W = fr.shape[:2]
    lay = spec.get("layout", "side")
    k = float(_sm(tt / float(spec.get("ramp", 1.2)))) * float(spec.get("darken", 0.62))
    if k > 0.002:
        key = ("end", W, H, lay)
        if key not in _PM:
            q = 4
            yy, xx = np.mgrid[0:H // q, 0:W // q].astype(np.float32)
            u, v = xx / (W / q), yy / (H / q)
            g = _sm((v - 0.18) / 0.45) if lay == "side" else _sm((u - 0.42) / 0.30)
            g = 0.35 + 0.65 * g
            for x0, y0, x1, y1 in END_RECTS[lay]:                    # a little extra depth behind each card
                dx = np.maximum(np.maximum(x0 / 1920 - u, u - x1 / 1920), 0)
                dy = np.maximum(np.maximum(y0 / 1080 - v, v - y1 / 1080), 0)
                g = np.maximum(g, 0.92 * np.exp(-(np.hypot(dx * 1.78, dy) / 0.05) ** 2))
            _PM[key] = cv2.resize(np.clip(g, 0, 1).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        f32 = fr.astype(np.float32)
        f32 = _grey(f32, 0.25 * k * _PM[key], (0.96, 0.98, 1.04)) * (1 - k * _PM[key])
        fr[:] = np.clip(f32, 0, 255).astype(np.uint8)
    if guides:                                                       # review only: outline the end-screen rectangles
        for x0, y0, x1, y1 in end_rects(spec, W, H):
            cv2.rectangle(fr, (x0, y0), (x1, y1), (120, 200, 255), max(1, int(2 * H / 1080)), cv2.LINE_AA)
    return fr


class EndSceneWrap:
    """Wraps the end-scene shot's scene: the end-scene darkening on every frame (tt = i / fps)."""

    def __init__(self, scene, spec, fps):
        self.scene, self.spec, self.fps = scene, spec, fps

    def frame(self, i, n):
        return end_scene(self.scene.frame(i, n), i / self.fps, self.spec)


def normalize_power(spec):
    """None | dict | list of dicts -> list of dicts (validated)."""
    if not spec:
        return []
    out = [spec] if isinstance(spec, dict) else list(spec)
    for s in out:
        if s.get("kind") not in _FX:
            raise ValueError(f"power: unknown kind {s.get('kind')!r} (have {', '.join(POWER_KINDS)})")
    return out


class Power:
    """All power treatments of one shot.  ``apply(frame, i, n, src_map, map_at)`` returns the treated frame (in place);
    ``src_map(sx, sy)`` maps a source-image fraction to output pixels on frame i (StillScene provides it; None for scenes
    without a source image) and ``map_at(j)`` gives the src_map of any other frame j of the shot without drawing it.  A scene
    whose camera moves must pass map_at: the treatments that anchor something to an earlier frame of a tracked centre (impact,
    speed_burst) are pure functions of the frame index only with it."""

    def __init__(self, specs, shot_id, W, H, fps, focus=(0.5, 0.4)):
        self.fx = [_FX[s["kind"]](s, shot_id, W, H, fps, focus) for s in normalize_power(specs)]
        self.fps = fps

    def __bool__(self):
        return bool(self.fx)

    def apply(self, fr, i, n, src_map=None, map_at=None):
        t = i / self.fps
        zoom = None
        for f in self.fx:
            f.map_at = map_at
            if isinstance(f, Impact):
                zp = f.zoom_point(t, src_map)
                if zp:
                    zoom = zp
            fr = f.apply(fr, t, i, n, src_map)
        if zoom:
            (cx, cy), z = zoom
            fr = _zoom_about(fr, cx, cy, z)
        return fr


# motion-polish kinds (copycat/vfx_motion.py: shake, speed_burst, chroma, ray_sweep) - opt-in like every kind above
from . import vfx_motion as _vfx_motion  # noqa: E402

_vfx_motion.register(_FX)
POWER_KINDS = POWER_KINDS + _vfx_motion.KINDS
