"""Limited-animation toolkit for flat anime sprites (reusable across Reddit Anime episodes and the Naruto What-If compositor).

Principles (TV-anime limited animation, not motion-graphics float):
  * HOLD, then MOVE: motion is quantised to twos/threes (``held``), most frames are still; nothing drifts forever.
  * Accents come in 3 phases: anticipation (2 frames the other way) -> snap (1 frame overshoot) -> settle (stepped ease).
  * Idle life is tiny: breathing ~0.4 % vertical on threes, a blink every few seconds, a tremble only when the acting asks for it.
  * Everything is a pure function of (frame, seed): segments render in parallel and re-renders are identical.

Pieces
  held(t, n)              quantise time to n-frame steps (animate on twos / threes)
  breathe(t, ...)         (sx, sy) squash for breathing, stepped on threes, pivot at the lower torso
  tremble(f, amp, ...)    stepped jitter (embarrassment, fear, rage), re-rolled every `every` frames
  accent(t, t0, ...)      anticipation -> snap -> settle curve: returns dict(sx, sy, dy, rot)
  recoil(t, t0, ...)      knock-back offset + tilt that springs back (hit by a line / a reveal)
  blinks(t, seed, ...)    deterministic blink schedule -> 0 open / 1 half / 2 closed
  EyeRig                  half/closed eyelid patches built from a sprite's clean base (eye boxes from production.json)
  Puppet                  TalkingSprite + EyeRig drawn under ONE transform (pivot at the torso, squash/stretch, lean)
  eye_glow(...)           additive villain eye glints at iris points (power-up)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np

from . import fx
from .episode import FPS
from .mouth import CLOSED

# ------------------------------------------------------------------------------------------------ timing primitives


def held(t: float, n: int = 2) -> float:
    """Time quantised to n-frame holds (n=2 'on twos', n=3 'on threes')."""
    return math.floor(t * FPS / n) * n / FPS


def _rng(*k) -> np.random.Generator:
    return np.random.default_rng(fx.seed(*k))


def breathe(t: float, amp: float = 0.004, period: float = 3.6, phase: float = 0.0, on: int = 3):
    """Vertical breathing squash (sx, sy) stepped on threes. amp 0.003-0.006 reads as alive without bobbing."""
    tq = held(t, on)
    v = math.sin(2 * math.pi * (tq / period + phase))
    return (1.0 - amp * 0.25 * v, 1.0 + amp * v)


def tremble(f: int, amp: float, every: int = 2, sd: int = 0):
    """Stepped jitter (dx, dy, rot_deg): a new random pose every `every` frames, held in between."""
    if amp <= 0:
        return 0.0, 0.0, 0.0
    r = _rng("tremble", sd, f // every)
    dx, dy = r.uniform(-1, 1, 2) * amp
    return float(dx), float(dy * 0.6), float(r.uniform(-1, 1) * amp * 0.08)


def accent(t: float, t0: float, strength: float = 1.0, antic: int = 2, settle: int = 6, on: int = 1):
    """Anticipation (squash down `antic` frames before t0) -> snap (stretch overshoot at t0) -> stepped settle.
    Returns dict(sx, sy, dy, rot) multipliers/offsets for a Puppet draw. Neutral outside [t0-antic, t0+settle]."""
    u = (t - t0) * FPS
    k = strength
    if -antic <= u < 0:                                   # anticipation: crouch
        a = (u + antic) / antic
        return dict(sx=1 + 0.012 * k * a, sy=1 - 0.025 * k * a, dy=10 * k * a, rot=0.0)
    if 0 <= u < settle:
        uq = math.floor(u / on) * on
        e = 1 - uq / settle
        e = e * e
        return dict(sx=1 - 0.015 * k * e, sy=1 + 0.035 * k * e, dy=-14 * k * e, rot=0.0)
    return dict(sx=1.0, sy=1.0, dy=0.0, rot=0.0)


def recoil(t: float, t0: float, dist: float = 40.0, rot: float = 3.0, frames: int = 8, direction: float = -1.0):
    """Knock-back: jumps away on t0 (1 frame), springs back with a small overshoot, stepped on twos. (dx, dy, rot)."""
    u = (t - t0) * FPS
    if u < 0 or u > frames:
        return 0.0, 0.0, 0.0
    uq = math.floor(u / 2) * 2
    e = math.cos(uq / frames * math.pi * 1.5) * (1 - uq / frames)
    return direction * dist * e, -0.25 * dist * abs(e), direction * rot * e


def blinks(t: float, seed: int = 0, every: float = 3.1, jitter: float = 1.4, start: float = 0.6, double: float = 0.25) -> int:
    """Deterministic blink schedule. A blink = frames [half, closed, closed, half] (~130 ms). Sometimes a double blink."""
    r = _rng("blink", seed)
    tb = start + r.uniform(0, every)
    f = t * FPS
    seq = (1, 2, 2, 1)
    while tb * FPS <= f + 1:
        fb = round(tb * FPS)
        if 0 <= f - fb < len(seq):
            return seq[int(f - fb)]
        if r.uniform() < double:                       # quick second blink
            fb2 = fb + len(seq) + 2
            if 0 <= f - fb2 < len(seq):
                return seq[int(f - fb2)]
        tb += every + r.uniform(-jitter, jitter)
    return 0


# ------------------------------------------------------------------------------------------------ eyelids


def _interior(rgb: np.ndarray, box) -> np.ndarray:
    """Eye interior (sclera + iris) inside `box`: bright low-saturation pixels, largest blob, holes filled."""
    x0, y0, x1, y1 = box
    reg = rgb[y0:y1, x0:x1]
    hsv = cv2.cvtColor((np.clip(reg, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32) / 255
    white = ((hsv[..., 2] > 0.78) & (hsv[..., 1] < 0.22)).astype(np.uint8)
    white = cv2.morphologyEx(white, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(white)
    if n < 2:
        return np.zeros(reg.shape[:2], np.uint8)
    m = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    # fill the iris: everything between the leftmost and rightmost white in each row, bounded by the white's vertical extent
    out = m.copy()
    for y in range(m.shape[0]):
        xs = np.where(m[y])[0]
        if len(xs) > 1:
            out[y, xs[0]:xs[-1] + 1] = 1
    for x in range(m.shape[1]):
        ys = np.where(out[:, x])[0]
        if len(ys) > 1:
            out[ys[0]:ys[-1] + 1, x] = 1
    return cv2.morphologyEx(out, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))


def _eyelid(rgb: np.ndarray, box, close: float, grow: int = 11):
    """Paint one eye `close` (0.5 half / 1.0 shut). The eye (interior grown by `grow` px so the lash and outline go too) is
    covered with skin from the top down to the new lid edge; a tapered dark lid line is drawn at that edge, curving like the
    eye's own contour. Returns (rgb_patch, alpha_patch) for `box`."""
    x0, y0, x1, y1 = box
    reg = rgb[y0:y1, x0:x1].copy()
    inner = _interior(rgb, box)
    if inner.sum() < 30:
        return reg, np.zeros(reg.shape[:2], np.float32)
    h, w = inner.shape
    lum = reg.mean(-1)
    big = cv2.dilate(inner, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1)))
    cols = np.where(inner.any(0))[0]
    top = np.full(w, np.nan)
    bot = np.full(w, np.nan)
    for x in cols:
        ys = np.where(inner[:, x])[0]
        top[x], bot[x] = ys[0], ys[-1]
    # skin colour: median of the skin band just below the grown eye
    below = []
    for x in cols:
        yb = np.where(big[:, x])[0][-1]
        for y in range(yb + 1, min(h, yb + 8)):
            if lum[y, x] > 0.45:
                below.append(reg[y, x])
    skin = np.median(np.array(below), 0) if below else np.array([0.93, 0.74, 0.6])
    lash = np.array([0.15, 0.09, 0.08], np.float32)
    ytop = np.array([np.where(big[:, x])[0][0] if big[:, x].any() else 0 for x in range(w)], np.float32)
    if close >= 0.99:
        mask = big.astype(np.float32)
        depth = 0.62
    else:
        mask = np.zeros((h, w), np.float32)
        depth = close
    line_y = np.full(w, np.nan)
    for x in cols:
        ly = top[x] + depth * (bot[x] - top[x])
        line_y[x] = ly
        if close < 0.99:
            col = big[:, x].astype(bool) & (np.arange(h) <= ly)
            mask[col, x] = 1.0
    mask = cv2.GaussianBlur(mask, (0, 0), 0.6)
    mask = np.where(big > 0, np.maximum(mask, (mask > 0.5).astype(np.float32)), mask)
    yy = np.arange(h, dtype=np.float32)[:, None]
    sh = np.clip((yy - ytop[None, :]) / 14.0, 0, 1)
    fill = skin[None, None, :] * (0.88 + 0.12 * sh[..., None])                     # soft crease shadow at the top
    out = reg * (1 - mask[..., None]) + fill * mask[..., None]
    # lid line: smoothed curve through line_y over the eye's width, thickest in the middle-outer part, tapered ends
    xs = cols.astype(np.float32)
    ys = np.convolve(np.nan_to_num(line_y[cols], nan=np.nanmean(line_y)), np.ones(5) / 5, mode="same")
    ys[:2], ys[-2:] = line_y[cols][:2], line_y[cols][-2:]
    if close >= 0.99:                                   # shut eye bows downward a little more in the middle (relaxed lid)
        u = (xs - xs.min()) / max(1.0, xs.max() - xs.min())
        ys = ys + 3.0 * np.sin(np.pi * u)
    SS = 4
    lid = np.zeros((h * SS, w * SS), np.uint8)
    n = len(xs)
    for i in range(1, n):
        u = i / max(1, n - 1)
        th = (5.5 if close >= 0.99 else 6.5) * (0.35 + 0.65 * math.sin(math.pi * min(1.0, max(0.0, u))) ** 0.5)
        cv2.line(lid, (int(xs[i - 1] * SS), int(ys[i - 1] * SS)), (int(xs[i] * SS), int(ys[i] * SS)), 255,
                 max(1, int(th * SS)), cv2.LINE_AA)
    lid = cv2.resize(lid, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    out = out * (1 - lid[..., None]) + lash * lid[..., None]
    alpha = np.clip(np.maximum(mask, lid), 0, 1)
    return out.astype(np.float32), alpha.astype(np.float32)


class EyeRig:
    """Half / closed eyelid patches for one pose: a single crop covering both eyes, drawn over the body with the same
    transform (anchor shifted by the crop origin), so no full-sprite copies are needed."""

    def __init__(self, base_rgba: np.ndarray, boxes: list, up: float = 1.0, pad: int = 10):
        from .render import Asset
        rgb = base_rgba[..., :3]
        X0 = max(0, min(b[0] for b in boxes) - pad)
        Y0 = max(0, min(b[1] for b in boxes) - pad - 8)
        X1 = max(b[2] for b in boxes) + pad
        Y1 = max(b[3] for b in boxes) + pad
        self.origin = (X0, Y0)
        self.states = {}
        for k, close in ((1, 0.5), (2, 1.0)):
            patch = np.zeros((Y1 - Y0, X1 - X0, 4), np.float32)
            for b in boxes:
                p, a = _eyelid(rgb, b, close)
                sy, sx = b[1] - Y0, b[0] - X0
                cur = patch[sy:sy + p.shape[0], sx:sx + p.shape[1]]
                cur[..., :3] = np.where(a[..., None] > cur[..., 3:4], p, cur[..., :3])
                cur[..., 3] = np.maximum(cur[..., 3], a)
            self.states[k] = Asset(patch, up, decontaminate=False)

    def draw(self, cv, state: int, scale, at, anchor, rot=0.0, alpha=1.0):
        if state not in self.states:
            return
        an = (anchor[0] - self.origin[0], anchor[1] - self.origin[1])
        self.states[state].draw(cv, scale, at, an, rot=rot, alpha=alpha)


# ------------------------------------------------------------------------------------------------ puppet


@dataclass
class Pose:
    """Where a character stands: face point in source px lands on `face_at` (design px) at `scale`; the body pivots
    (breath, lean, squash) around the lower torso (source y `torso_y`)."""
    scale: float
    face_at: tuple
    face_src: tuple
    torso_y: float


class Puppet:
    def __init__(self, talking, eyes: EyeRig | None = None, blink_seed: int = 0, breathe_amp: float = 0.004,
                 breathe_period: float = 3.6):
        self.ts, self.eyes, self.blink_seed = talking, eyes, blink_seed
        self.breathe_amp, self.breathe_period = breathe_amp, breathe_period

    def draw(self, cv, f: int, t: float, pose: Pose, rest: int = CLOSED, talking: bool = True, override: int | None = None,
             blink: bool = True, breath: bool = True, sx: float = 1.0, sy: float = 1.0, dx: float = 0.0, dy: float = 0.0,
             rot: float = 0.0, alpha: float = 1.0, eye_state: int | None = None, freeze: bool = False):
        bx, by = breathe(t, self.breathe_amp, self.breathe_period, phase=self.blink_seed * 0.37) if breath and not freeze else (1, 1)
        S = (pose.scale * sx * bx, pose.scale * sy * by)
        T = (pose.face_src[0], pose.torso_y)
        at = (pose.face_at[0] + (T[0] - pose.face_src[0]) * pose.scale + dx,
              pose.face_at[1] + (T[1] - pose.face_src[1]) * pose.scale + dy)
        asset = self.ts.asset(f, rest=rest, talking=talking and not freeze, override=override)
        asset.draw(cv, S, at, T, rot=rot, alpha=alpha)
        if self.eyes is not None:
            es = eye_state if eye_state is not None else (blinks(t, self.blink_seed) if blink and not freeze else 0)
            if es:
                self.eyes.draw(cv, es, S, at, T, rot=rot, alpha=alpha)
        return S, at, T

    @staticmethod
    def to_design(pt_src, S, at, T, rot=0.0):
        """Where a source-pixel point of the sprite lands in design px for a draw that returned (S, at, T)."""
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        vx, vy = (pt_src[0] - T[0]) * S[0], (pt_src[1] - T[1]) * S[1]
        return (at[0] + c * vx - s * vy, at[1] + s * vx + c * vy)


# ------------------------------------------------------------------------------------------------ villain FX


def eye_glow(cv, points, k: float, color=(1.0, 0.18, 0.08), radius: float = 26.0, f: int = 0):
    """Additive glint on each iris point (design px): core + soft halo + a horizontal anime streak. k 0..1."""
    if k <= 0:
        return
    r = cv.r
    H, W = cv.H, cv.W
    for i, (x, y) in enumerate(points):
        flick = 0.85 + 0.15 * ((f // 2 + i) % 3) / 2
        x0, x1 = int(max(0, (x - radius * 6) * r)), int(min(W, (x + radius * 6) * r))
        y0, y1 = int(max(0, (y - radius * 3) * r)), int(min(H, (y + radius * 3) * r))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx, dy = xx / r - x, yy / r - y
        core = np.exp(-(dx ** 2 + dy ** 2) / (2 * (radius * 0.35) ** 2))
        halo = np.exp(-(dx ** 2 + dy ** 2) / (2 * (radius * 1.3) ** 2)) * 0.6
        streak = np.exp(-(dy ** 2) / (2 * (radius * 0.12) ** 2)) * np.exp(-np.abs(dx) / (radius * 2.6)) * 0.9
        a = np.clip((core + halo + streak) * k * flick, 0, 1.5)[..., None]
        cv.img[y0:y1, x0:x1] = np.clip(cv.img[y0:y1, x0:x1] + a * np.array(color, np.float32) + core[..., None] * k * 0.6, 0, 1)


def aura(cv, sprite_alpha_asset, scale, at, anchor, k: float, f: int, color=(1.0, 0.22, 0.06), grow: float = 1.06, rot=0.0):
    """Power-up aura: the character's own silhouette, blurred and scaled up, flickering on twos (draw BEFORE the body)."""
    if k <= 0:
        return
    fl = 1.0 + 0.04 * (((f // 2) % 3) - 1)
    sc = (scale[0] * grow * fl, scale[1] * grow * fl) if isinstance(scale, tuple) else scale * grow * fl
    sprite_alpha_asset.draw(cv, sc, at, anchor, rot=rot, alpha=min(1.0, k), mode="add")


def glow_asset(rgba: np.ndarray, color=(1.0, 0.22, 0.06), sigma: float = 22.0, up: float = 1.0):
    """Blurred-silhouette glow sprite for `aura` (built once per pose)."""
    from .render import Asset
    a = cv2.GaussianBlur(rgba[..., 3], (0, 0), sigma)
    a = np.clip(a * 1.5, 0, 1)
    out = np.dstack([np.ones(a.shape + (3,), np.float32) * np.array(color, np.float32), a]).astype(np.float32)
    return Asset(out, up, decontaminate=False)


def embers(cv, f: int, k: float, region=(140, 300, 940, 1500), n: int = 40, color=(1.0, 0.55, 0.2), sd: int = 0):
    """Rising power-up particles (stepped on twos)."""
    if k <= 0:
        return
    rg = _rng("embers", sd)
    x0, y0, x1, y1 = region
    base = rg.uniform(0, 1, (n, 4))
    ff = (f // 2) * 2
    for i in range(int(n * min(1.0, k))):
        sp = 6 + base[i, 2] * 14
        y = y1 - ((base[i, 1] * (y1 - y0) + ff * sp) % (y1 - y0))
        x = x0 + base[i, 0] * (x1 - x0) + 12 * math.sin(ff * 0.2 + i)
        s = 3 + base[i, 3] * 6
        X, Y, S = int(x * cv.r), int(y * cv.r), max(1, int(s * cv.r))
        if 0 <= X < cv.W and 0 <= Y < cv.H:
            cv2.circle(cv.img, (X, Y), S, tuple(float(c) * min(1.0, k) for c in color), -1, cv2.LINE_AA)


def shadow_top(cv, k: float, height: float = 0.55, color=(0.02, 0.0, 0.02)):
    """Dramatic shadow: the upper part of the frame (eyes / brow) falls into darkness (villain / menace lighting)."""
    if k <= 0:
        return
    H = cv.H
    g = np.clip(1 - np.arange(H, dtype=np.float32) / (H * height), 0, 1) ** 1.6 * k
    cv.img[:] = cv.img * (1 - g[:, None, None]) + np.array(color, np.float32) * g[:, None, None]
