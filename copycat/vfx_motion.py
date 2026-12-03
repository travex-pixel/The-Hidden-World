"""Motion-polish power kinds (registered into ``vfx.Power``; opt-in like every power kind: nothing changes unless a shot asks).

    shot["power"] = {"kind": "shake", "t": 1.2}                    # or a list, stacked with the other kinds

  shake        t, dur (.45 s), k (px at 1080p, 16), rot (deg, .5): decaying camera shake on an impact; the frame is zoomed just
               enough that no border shows
  speed_burst  t, dur (.7 s), at / src_at (centre), count (110), r0 (inner radius, frame-height fraction, .16), k: radial speed
               lines that burst out of the centre + a short radial zoom blur of the picture
  chroma       t, dur (.35 s), k (px at 1080p, 9): chromatic split on a big hit (red out, blue in, from the centre)
  ray_sweep    t, dur (1.6 s), at / src_at (light source), from / to (deg, -60 / 60, 0 = straight down), width (deg, 9), rays (5),
               color ([255, 236, 200]), k (.55): a fan of light rays sweeping across the frame
All are deterministic (seeded from shot id + kind + t), stay out of the caption band where they draw (``safe_mask``) and never
leave the frame static.
"""
from __future__ import annotations

import math

import cv2
import numpy as np

from .vfx import _Fx, _screen, safe_mask

KINDS = ("shake", "speed_burst", "chroma", "ray_sweep")


def _env(tt, dur, attack=0.06):
    """0 -> 1 quickly, then decays to 0 at dur."""
    if tt < 0 or tt > dur:
        return 0.0
    a = min(1.0, tt / max(attack, 1e-3))
    return a * (1.0 - tt / dur) ** 1.5


class Shake(_Fx):
    def __init__(self, *a):
        super().__init__(*a)
        s = self.spec
        self.dur_ = float(s.get("dur", 0.45))
        self.amp = float(s.get("k", 16.0)) * self.r
        self.rot = float(s.get("rot", 0.5))

    def apply(self, fr, t, i, n, src_map=None):
        tt = t - self.t0
        e = _env(tt, self.dur_, 0.01)
        if e <= 0:
            return fr
        rg = np.random.default_rng(self.seed + int(round(tt * self.fps)) * 7919)
        dx, dy = rg.uniform(-1, 1, 2) * self.amp * e
        ang = rg.uniform(-1, 1) * self.rot * e
        H, W = fr.shape[:2]
        z = 1.0 + 2.2 * (self.amp * e) / min(W, H) + abs(math.radians(ang)) * 0.6
        M = cv2.getRotationMatrix2D((W / 2, H / 2), ang, z)
        M[0, 2] += dx
        M[1, 2] += dy
        return cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


class SpeedBurst(_Fx):
    def __init__(self, *a):
        super().__init__(*a)
        s = self.spec
        self.dur_ = float(s.get("dur", 0.7))
        self.count = int(s.get("count", 110))
        self.r0 = float(s.get("r0", 0.16))
        self.col = np.array(s.get("color", [255, 255, 255]), np.float32)
        self.cache = {}

    def _layer(self, v, cx, cy):
        key = (v, int(cx) // 8, int(cy) // 8)
        if key in self.cache:
            return self.cache[key]
        H, W = self.H, self.W
        rng = np.random.default_rng(self.seed + v * 131)
        L = np.zeros((H, W), np.float32)
        R = math.hypot(W, H)
        for _ in range(self.count):
            th = rng.uniform(0, 2 * math.pi)
            r1 = self.r0 * H * rng.uniform(0.9, 1.6)
            r2 = R * rng.uniform(0.7, 1.1)
            w = rng.uniform(1.0, 4.5) * self.r
            p1 = (cx + math.cos(th) * r1, cy + math.sin(th) * r1)
            dth = w / r2
            pts = np.array([p1, (cx + math.cos(th - dth) * r2, cy + math.sin(th - dth) * r2),
                            (cx + math.cos(th + dth) * r2, cy + math.sin(th + dth) * r2)], np.float32)
            cv2.fillConvexPoly(L, np.round(pts * 4).astype(np.int32), rng.uniform(0.55, 1.0), cv2.LINE_AA, shift=2)
        L = cv2.GaussianBlur(L, (0, 0), 0.8)
        self.cache[key] = L
        return L

    def apply(self, fr, t, i, n, src_map=None):
        tt = t - self.t0
        e = _env(tt, self.dur_, 0.04) * self.k
        if e <= 0.01:
            return fr
        cx, cy = self.centre(src_map)
        # radial zoom blur
        f = fr.astype(np.float32)
        acc = f.copy()
        for k, z in enumerate((1.015, 1.03, 1.045)):
            M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
            acc += cv2.warpAffine(f, M, (self.W, self.H), borderMode=cv2.BORDER_REPLICATE)
        f = f * (1 - 0.6 * e) + acc / 4.0 * (0.6 * e)
        L = self._layer(int(round(tt * self.fps)) // 2 % 3, cx, cy)
        a = (L * min(1.0, e * 1.2) * safe_mask(self.W, self.H))[..., None]
        f = f * (1 - a) + self.col * a
        fr[:] = np.clip(f, 0, 255).astype(np.uint8)
        return fr


class Chroma(_Fx):
    def __init__(self, *a):
        super().__init__(*a)
        s = self.spec
        self.dur_ = float(s.get("dur", 0.35))
        self.px = float(s.get("k", 9.0)) * self.r

    def apply(self, fr, t, i, n, src_map=None):
        tt = t - self.t0
        e = _env(tt, self.dur_, 0.01)
        if e <= 0:
            return fr
        H, W = fr.shape[:2]
        d = self.px * e
        cx, cy = W / 2, H / 2
        out = fr.copy()
        for c, sgn in ((0, 1.0), (2, -1.0)):
            z = 1.0 + sgn * 2 * d / W
            M = np.float32([[z, 0, cx - z * cx + sgn * d * 0.5], [0, z, cy - z * cy]])
            out[..., c] = cv2.warpAffine(np.ascontiguousarray(fr[..., c]), M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        return out


class RaySweep(_Fx):
    def __init__(self, *a):
        super().__init__(*a)
        s = self.spec
        self.dur_ = float(s.get("dur", 1.6))
        self.a0, self.a1 = float(s.get("from", -60)), float(s.get("to", 60))
        self.wid = float(s.get("width", 9.0))
        self.n = int(s.get("rays", 5))
        self.col = np.array(s.get("color", [255, 236, 200]), np.float32)
        rng = np.random.default_rng(self.seed)
        self.offs = rng.uniform(-1, 1, self.n) * self.wid * 2.2
        self.amps = rng.uniform(0.5, 1.0, self.n)
        q = 4
        yy, xx = np.mgrid[0:self.H // q, 0:self.W // q].astype(np.float32)
        self.xx, self.yy = xx * q, yy * q

    def apply(self, fr, t, i, n, src_map=None):
        tt = t - self.t0
        if tt < 0 or tt > self.dur_:
            return fr
        p = tt / self.dur_
        env = math.sin(math.pi * p) ** 0.8 * self.k
        cx, cy = self.centre(src_map)
        ang = np.degrees(np.arctan2(self.xx - cx, self.yy - cy))       # 0 = straight down from the source
        base = self.a0 + (self.a1 - self.a0) * (p * p * (3 - 2 * p))
        f = np.zeros_like(ang)
        for o, am in zip(self.offs, self.amps):
            d = (ang - (base + o) + 180) % 360 - 180
            f += am * np.exp(-(d / (self.wid * 0.5)) ** 2)
        r = np.hypot(self.xx - cx, self.yy - cy)
        f *= np.clip(r / (0.08 * self.H), 0, 1) * np.exp(-r / (1.4 * self.H))
        f = cv2.resize(np.clip(f, 0, 1.2), (self.W, self.H), interpolation=cv2.INTER_CUBIC)
        g = (f * env * 0.55 * safe_mask(self.W, self.H))[..., None] * self.col
        fr[:] = np.clip(_screen(fr.astype(np.float32), g), 0, 255).astype(np.uint8)
        return fr


def register(fx_table):
    fx_table.update({"shake": Shake, "speed_burst": SpeedBurst, "chroma": Chroma, "ray_sweep": RaySweep})
