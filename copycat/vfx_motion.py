"""Motion-polish power kinds (registered into ``vfx.Power``; opt-in like every power kind: nothing changes unless a shot asks).

    shot["power"] = {"kind": "shake", "t": 1.2}                    # or a list, stacked with the other kinds

  shake        t, dur (.45 s), k (px at 1080p, 16), rot (deg, .5): decaying camera shake on an impact; the frame is zoomed just
               enough that no border shows
  speed_burst  t, dur (.7 s), at / src_at (centre), count (110), r0 (inner radius, frame-height fraction, .16), k: radial speed
               lines that burst out of the centre + a short radial zoom blur of the picture (the blur follows a tracked centre
               every frame; a line layer stays put while the centre is inside one 8 px cell: see SpeedBurst.layer_centre)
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

from .vfx import _Fx, _SCREEN_ID, _plain_u8, _rgb3, _scratch, _screen, _screen_mono, _strip_rows, _view, safe_mask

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
        self._bufs = None

    def layer_centre(self, i, v, cx, cy):
        """Where line layer v is drawn on frame i.  A layer is made once per (variant, 8 px cell of the centre) and reused
        while the centre stays in the cell, so it sits where the centre was on the FIRST frame of the burst that showed this
        variant in this cell: what a whole-shot render has always drawn.  That frame is found from the camera (centre_on),
        not from which frames were drawn before, so frame i is the same picture alone, in a chunk or in the whole shot.
        Without map_at the first frame asked for decides (equal for a render in frame order)."""
        if not self.tracked():
            return cx, cy
        cell = (int(cx) // 8, int(cy) // 8)
        j = max(0, int(math.floor(self.t0 * self.fps)) - 1)
        while j < i:
            tt = j / self.fps - self.t0
            if _env(tt, self.dur_, 0.04) * self.k > 0.01 and int(round(tt * self.fps)) // 2 % 3 == v:      # apply() draws a layer on j
                c = self.centre_on(j)
                if (int(c[0]) // 8, int(c[1]) // 8) == cell:
                    return c
            j += 1
        return self.centre_on(i)                                           # frame i is the first (the same value as cx, cy)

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
            self._bufs = None                                              # the float frames are only held while the burst runs
            return fr
        cx, cy = self.centre(src_map)
        W, H = self.W, self.H
        v = int(round(tt * self.fps)) // 2 % 3
        lx, ly = self.layer_centre(i, v, cx, cy)
        if not (_plain_u8(fr) and fr.shape[:2] == (H, W) and type(e) is float and self.col.dtype == np.float32
                and self.col.shape == (3,)):
            return self._apply_ref(fr, tt, e, cx, cy, v, lx, ly)
        if self._bufs is None:
            self._bufs = [np.empty((H, W, 3), np.float32) for _ in range(4)]
        f = self._bufs[0]
        np.copyto(f, fr)
        for k, z in enumerate((1.015, 1.03, 1.045)):                       # radial zoom blur: three zoomed copies of the frame
            M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
            cv2.warpAffine(f, M, (W, H), dst=self._bufs[k + 1], borderMode=cv2.BORDER_REPLICATE)
        L = self._layer(v, lx, ly)
        sm = safe_mask(W, H)
        la = min(1.0, e * 1.2)
        # the reference maths (see _apply_ref), a strip of rows at a time: same float32 operations in the same order
        S = _strip_rows(W)
        frv = fr.reshape(H, W * 3)
        fv, w1, w2, w3 = (x.reshape(H, W * 3) for x in self._bufs)
        colrow = np.tile(self.col, W)
        Bf, Af, Tf, Mf = _scratch(W, 0), _scratch(W, 1), _scratch(W, 2), _scratch(W, 3)
        for y in range(0, H, S):
            y1 = min(H, y + S)
            m = y1 - y
            fs = fv[y:y1]
            acc = _view(Af, m, W * 3)
            np.add(fs, w1[y:y1], out=acc)
            np.add(acc, w2[y:y1], out=acc)
            np.add(acc, w3[y:y1], out=acc)
            b = _view(Bf, m, W * 3)
            np.multiply(fs, 1 - 0.6 * e, out=b)
            np.divide(acc, 4.0, out=acc)
            np.multiply(acc, 0.6 * e, out=acc)
            np.add(b, acc, out=b)
            a1 = _view(Mf, m, W)
            np.multiply(L[y:y1], la, out=a1)
            np.multiply(a1, sm[y:y1], out=a1)
            a3 = _rgb3(a1, _view(Tf, m, W * 3))
            np.subtract(1, a3, out=acc)
            np.multiply(b, acc, out=b)
            np.multiply(a3, colrow, out=a3)
            np.add(b, a3, out=b)
            np.clip(b, 0, 255, out=b)
            np.copyto(frv[y:y1], b, casting="unsafe")
        return fr

    def _apply_ref(self, fr, tt, e, cx, cy, v, lx, ly):
        """The reference expression of ``apply`` (whole-frame float32 arrays); the strip loop above computes exactly this."""
        f = fr.astype(np.float32)
        acc = f.copy()
        for k, z in enumerate((1.015, 1.03, 1.045)):
            M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
            acc += cv2.warpAffine(f, M, (self.W, self.H), borderMode=cv2.BORDER_REPLICATE)
        f = f * (1 - 0.6 * e) + acc / 4.0 * (0.6 * e)
        L = self._layer(v, lx, ly)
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
        self._geo = None                                                   # (centre, angle field, radial falloff)
        self._t64 = None

    def _fields(self, cx, cy):
        """Angle from the source and the radial falloff at 1/4 resolution: functions of the centre only (one entry)."""
        key = (type(cx), type(cy), cx, cy)
        if self._geo is None or self._geo[0] != key:
            ang = np.degrees(np.arctan2(self.xx - cx, self.yy - cy))       # 0 = straight down from the source
            r = np.hypot(self.xx - cx, self.yy - cy)
            self._geo = (key, ang, np.clip(r / (0.08 * self.H), 0, 1) * np.exp(-r / (1.4 * self.H)))
        return self._geo[1], self._geo[2]

    def apply(self, fr, t, i, n, src_map=None):
        tt = t - self.t0
        if tt < 0 or tt > self.dur_:
            return fr
        p = tt / self.dur_
        env = math.sin(math.pi * p) ** 0.8 * self.k
        cx, cy = self.centre(src_map)
        ang, radial = self._fields(cx, cy)
        base = self.a0 + (self.a1 - self.a0) * (p * p * (3 - 2 * p))
        f = np.zeros_like(ang)
        t64 = self._t64
        if t64 is None or t64.shape != ang.shape:
            t64 = self._t64 = np.empty(ang.shape, np.float64)
        for o, am in zip(self.offs, self.amps):
            bo = base + o
            if not (type(bo) is np.float64 and type(am) is np.float64 and -359.0 < bo < 359.0):
                d = (ang - bo + 180) % 360 - 180
                f += am * np.exp(-(d / (self.wid * 0.5)) ** 2)
                continue
            # the same float64 operations in one work array.  ang is in [-180, 180], so v = ang - bo + 180 lies in (-360, 720)
            # and v % 360 is: v itself in [0, 360), v - 360 (exact) above, v + 360 below (numpy's remainder does just that)
            np.subtract(ang, bo, out=t64)
            np.add(t64, 180, out=t64)
            neg, hi = t64 < 0, t64 >= 360
            if neg.any():
                np.add(t64, 360, out=t64, where=neg)
            if hi.any():
                np.subtract(t64, 360, out=t64, where=hi)
            np.subtract(t64, 180, out=t64)
            np.divide(t64, self.wid * 0.5, out=t64)
            np.square(t64, out=t64)
            np.negative(t64, out=t64)
            np.exp(t64, out=t64)
            np.multiply(am, t64, out=t64)
            np.add(f, t64, out=f, casting="same_kind")
        f *= radial
        lo = np.clip(f, 0, 1.2)
        W, H = self.W, self.H
        f = cv2.resize(lo, (W, H), interpolation=cv2.INTER_CUBIC)
        if not (type(env) is float and f.dtype == np.float32 and self.col.dtype == np.float32 and self.col.shape == (3,)):
            g = (f * env * 0.55 * safe_mask(W, H))[..., None] * self.col
            fr[:] = np.clip(_screen(fr.astype(np.float32), g), 0, 255).astype(np.uint8)
            return fr
        _screen_mono(fr, f, self.col, (env, 0.55), safe_mask(W, H), self._spans(lo, env))
        return fr

    def _spans(self, lo, env):
        """Per output row, the column range outside which the rays provably leave the frame unchanged (None = unknown).

        The glow is  cubic(lo) * env * 0.55 * mask * colour  with mask <= 1.  A bicubic sample is a weighted sum of a 4 x 4
        block of ``lo`` whose absolute weights add up to at most 1.375 ** 2 < 2, and for an exact 4x enlargement every pixel of
        output block (j, i) reads low-resolution cells within 2 of (j, i): so |glow| <= 2 * max(lo over the 5 x 5 block) *
        |env| * 0.55 * max|colour|.  Where that bound is below ``_SCREEN_ID`` the screen returns the pixel unchanged."""
        W, H = self.W, self.H
        h, w = lo.shape
        if (w * 4, h * 4) != (W, H) or lo.dtype != np.float32:
            return None
        k = 2.0 * abs(env) * 0.55 * float(np.abs(self.col).max())
        if not k < float("inf"):
            return None
        act = cv2.dilate(lo, np.ones((5, 5), np.uint8)) * k >= _SCREEN_ID * 0.999
        rows = act.any(axis=1)
        first = np.where(rows, act.argmax(axis=1), w)
        last = np.where(rows, w - act[:, ::-1].argmax(axis=1), 0)
        return np.repeat(first * 4, 4), np.repeat(last * 4, 4)


def register(fx_table):
    fx_table.update({"shake": Shake, "speed_burst": SpeedBurst, "chroma": Chroma, "ray_sweep": RaySweep})
