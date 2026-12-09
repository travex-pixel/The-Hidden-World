"""AnimeCinematicStyle compositor.

    python -m copycat.compositor <project_id> [--edit path] [--range START END]
        [--shots s012,s013] [--preview] [--mux] [--make-fixture]

Deterministic Python frame generator: per shot, the source still is loaded once and pre-scaled;
every frame a FLOAT crop window is resampled with Pillow's float-box ``Image.resize`` (an exact
sub-pixel scale+translate, bicubic, anti-aliased, ~10x faster than ``Image.transform(AFFINE)``
and algebraically the same map), layers are composited with OpenCV saturating uint8 maths and
piped to ffmpeg (libx264 crf17).  Shots (heavy ones split into frame-range chunks) render in parallel into a content-addressed
segment store (``build/copycat/<id>/video/seg/``, see ``render_cache`` / ``render_farm``): unchanged shots are reused across
runs, revisions and interruptions; ``--legacy`` selects the old driver.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing as mp
import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from .cards import CardScene
from . import franchise as franchise_mod
from .fonts import font
from .stamp import StampPainter
from .scoreboard import ScoreboardPainter, badge_mode, badge_modes, compact_blend
from .inserts import InsertScene
from .vfx import ACCENTS, Atmosphere, Power, dissolve, flash, seed_of, smoothstep, whip, DISSOLVE_FRAMES, GRADES, grade_vignette
from .render_cache import Timebase

cv2.setNumThreads(1)
ROOT = Path(__file__).resolve().parent.parent
CODE_FILES = ["compositor.py", "vfx.py", "vfx_motion.py", "scene.py", "cards.py", "fonts.py", "stamp.py", "scoreboard.py", "inserts.py", "inserts_s1.py", "clone_grid.py", "duo.py", "visuals/paper.py"]

SPEAKER_COLORS = {
    "ASTA": (46, 204, 113), "LIEBE": (222, 36, 52), "YUNO": (104, 190, 255),
    "YAMI": (158, 150, 190), "JULIUS": (222, 180, 70),
}
DEFAULT_TAG = (206, 206, 212)
_BC_SPEAKER_COLORS = dict(SPEAKER_COLORS)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def apply_franchise(pid):
    """Caption speaker-tag colours: the franchise JSON's `speaker_colours` when present, else the legacy table."""
    cols = franchise_mod.for_project(pid).get("speaker_colours")
    SPEAKER_COLORS.clear()
    SPEAKER_COLORS.update({k.upper(): hex_rgb(v) for k, v in cols.items()} if cols else _BC_SPEAKER_COLORS)
    return franchise_mod.id_for_project(pid)

# --------------------------------------------------------------------------- camera maths
def ease_io(p: float) -> float:
    p = min(max(p, 0.0), 1.0)
    c = 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2
    # blend with linear so a move never starts or ends at zero velocity (no near-frozen frames)
    return 0.55 * p + 0.45 * c


CAMERAS = ("slow_push_in", "slow_pull_out", "pan_lr", "pan_rl", "drift_up", "impact_punch_zoom")


# ---- camera profile "living" (opt-in, docs/CREATIVE_REVIEW.md item 3).  A shot carries it as `cam_profile: "living"`; the mapper
# writes it on still shots longer than `_config.camera_profile_min_s` (6 s) when `_config.camera_profile` is "living".
# Without the field nothing below is used and every frame is bit-identical to the default camera.
LIVING_MIN_S = 6.0


def living_amp(dur_s: float) -> float:
    """Move size scales with the hold: 0.7 + 0.1 x seconds, clamped to 0.7..1.5 (a 6 s hold moves 1.3x, 8 s and longer 1.5x)."""
    return min(max(0.7 + 0.1 * float(dur_s), 0.7), 1.5)


def cam_ease(name, p: float, profile=None) -> float:
    """The progress curve of a move.  Default: ease_io (starts and ends slow).  "living": a pull eases IN only (it leaves the shot
    still moving), every other move eases OUT only (it is already moving when the cut lands), blended with linear like ease_io
    so the speed never reaches zero."""
    if profile != "living":
        return ease_io(p)
    p = min(max(p, 0.0), 1.0)
    c = p * p if name == "slow_pull_out" else 1 - (1 - p) ** 2
    return 0.55 * p + 0.45 * c


def camera_path(name, i, n, fps, seed=0, amp=1.0, cap=None, profile=None):
    """Return dict(z, px, py, sx, sy): zoom, pan progress offsets in [-.5,.5] (x: right+, y: down+),
    and shake in 1080p pixels. Frame i of n; p runs exactly 0..1 across the shot.  `profile` "living" changes the
    curve (cam_ease); the punch zoom ignores it."""
    if name not in CAMERAS:
        name = "slow_push_in"
    p = i / max(n - 1, 1)
    e = cam_ease(name, p, profile)
    z, px, py, sx, sy = 1.0, 0.0, 0.0, 0.0, 0.0
    if name == "slow_push_in":
        z = 1.0 + 0.10 * amp * e
    elif name == "slow_pull_out":
        z = 1.0 + 0.10 * amp * (1 - e)
    elif name == "pan_lr":
        z, px = 1.0 + 0.08 * amp, e - 0.5
    elif name == "pan_rl":
        z, px = 1.0 + 0.08 * amp, 0.5 - e
    elif name == "drift_up":
        z, py = 1.0 + 0.06 * amp, 0.5 - e
    else:  # impact_punch_zoom
        t = i / fps
        D = n / fps
        if t < 0.25:
            z = 1.0 + 0.15 * (1 - math.exp(-t / 0.055)) / (1 - math.exp(-0.25 / 0.055))
        else:
            z = (1.15 + 0.03 * (t - 0.25) / cap if cap and D - 0.25 > cap    # punch_cap_s: keep a short shot's drift rate (no freeze)
                 else 1.15 + 0.03 * ease_io((t - 0.25) / max(D - 0.25, 1e-3)))
        if t < 0.35:
            amp = 9.0 * (1 - t / 0.35) ** 1.5
            rg = np.random.default_rng(seed + i * 7919)
            sx, sy = (rg.uniform(-1, 1, 2) * amp)
    return dict(z=z, px=px, py=py, sx=float(sx), sy=float(sy), amp=amp)


def cover_window(src_aspect, out_aspect):
    """Normalised (ww, wh) of the cover crop at zoom 1."""
    if src_aspect >= out_aspect:
        return out_aspect / src_aspect, 1.0
    return 1.0, src_aspect / out_aspect


def fill_window(src_aspect, out_aspect, focus, cam, camname, shake_norm=(0.0, 0.0), base_zoom=1.0):
    """Normalised crop window (left, top, ww, wh) inside the image, zoom around `focus`, clamped."""
    ww0, wh0 = cover_window(src_aspect, out_aspect)
    z = cam["z"] * base_zoom
    ww, wh = ww0 / z, wh0 / z
    fx, fy = focus
    l0 = min(max(fx - ww0 / 2, 0), 1 - ww0)
    t0 = min(max(fy - wh0 / 2, 0), 1 - wh0)
    p0x = (fx - l0) / ww0
    p0y = (fy - t0) / wh0
    left, top = fx - p0x * ww, fy - p0y * wh
    if camname in ("pan_lr", "pan_rl"):
        avail = 1 - ww
        travel = min(avail, 0.20 * ww * cam.get("amp", 1.0))
        mid = min(max(left, travel / 2), avail - travel / 2) if avail > travel else avail / 2
        left = mid + cam["px"] * travel
    elif camname == "drift_up":
        avail = 1 - wh
        travel = min(avail, 0.14 * wh * cam.get("amp", 1.0))
        mid = min(max(top, travel / 2), avail - travel / 2) if avail > travel else avail / 2
        top = mid + cam["py"] * travel
    left += shake_norm[0] * ww
    top += shake_norm[1] * wh
    left = min(max(left, 0.0), 1 - ww)
    top = min(max(top, 0.0), 1 - wh)
    return left, top, ww, wh


def resolve_layout(layout, w, h):
    """depth_frame stays; fill auto-switches to depth_frame for narrow (<1.45:1) or small (<1100px) sources."""
    if layout == "depth_frame":
        return "depth_frame"
    if layout == "fill_force":                 # editorial override: a tight recrop of a small / narrow frame is the point of the shot
        return "fill"
    if w / h < 1.45 or w < 1100:
        return "depth_frame"
    return "fill"


def shot_frames(shots, fps):
    """[(f0, f1)] frame ranges; frame count per shot = round(end*fps) - round(start*fps)."""
    return [(int(round(s["start"] * fps)), int(round(s["end"] * fps))) for s in shots]


# --------------------------------------------------------------------------- captions
def wrap_caption(text, width=42):
    t = " ".join(text.split())
    lines = textwrap.wrap(t, width=width, break_long_words=True) or [""]
    n = len(lines)
    if n > 1:  # balance the lines: narrowest width that keeps the same line count (no orphan words)
        for w in range(max(len(t) // n, 8), width + 1):
            alt = textwrap.wrap(t, width=w, break_long_words=True)
            if len(alt) == n:
                return alt
    return lines


def caption_pages(text, width=42, max_lines=2):
    """Split text into pages of <= max_lines lines each <= width chars; returns list of line-lists."""
    lines = wrap_caption(text, width)
    return [lines[k:k + max_lines] for k in range(0, len(lines), max_lines)]


def expand_captions(captions):
    """Split long captions into <=2-line pages with time shared proportionally to characters."""
    out = []
    for c in captions or []:
        pages = caption_pages(c["text"])
        tot = sum(sum(len(l) for l in p) for p in pages) or 1
        t, d = float(c["start"]), float(c["end"]) - float(c["start"])
        for p in pages:
            share = sum(len(l) for l in p) / tot
            out.append(dict(start=t, end=t + d * share, lines=p, speaker=(c.get("speaker") or "NARRATOR")))
            t += d * share
    return out


def speaker_label(sp):
    return sp.replace("_", " ")


class CaptionPainter:
    def __init__(self, W, H):
        self.W, self.H, self.r = W, H, H / 1080.0
        self._cache = {}

    def get(self, cap):
        key = (tuple(cap["lines"]), cap["speaker"])
        if key in self._cache:
            return self._cache[key]
        W, H, r = self.W, self.H, self.r
        f = font("nunito-extrabold", 48 * r)
        ft = font("nunito-extrabold", 36 * r)
        lh = 58 * r
        stroke = max(1, round(3 * r))
        lines = cap["lines"]
        sp = cap["speaker"].upper()
        tag = None if sp == "NARRATOR" else speaker_label(sp)
        pad = int(34 * r)
        bw = int(max(f.getlength(l) for l in lines) + 2 * pad + 20 * r)
        tag_h = int(40 * r) if tag else 0
        bh = int(len(lines) * lh + tag_h + 2 * pad)
        bw = min(bw, W)
        rgb = Image.new("RGB", (bw, bh), (0, 0, 0))
        mask = Image.new("L", (bw, bh), 0)
        shadow = Image.new("L", (bw, bh), 0)
        d_rgb, d_mask, d_sh = ImageDraw.Draw(rgb), ImageDraw.Draw(mask), ImageDraw.Draw(shadow)
        y = pad
        if tag:
            col = SPEAKER_COLORS.get(sp, DEFAULT_TAG)
            track = 3.2 * r
            tw = sum(ft.getlength(c) for c in tag) + track * (len(tag) - 1)
            x = bw / 2 - tw / 2
            for c in tag:
                for dd in (d_sh,):
                    dd.text((x, y), c, font=ft, fill=255, stroke_width=stroke)
                d_rgb.text((x, y), c, font=ft, fill=(8, 8, 12), stroke_width=max(1, round(2.5 * r)), stroke_fill=(8, 8, 12))
                d_rgb.text((x, y), c, font=ft, fill=col)
                d_mask.text((x, y), c, font=ft, fill=255, stroke_width=max(1, round(2.5 * r)))
                x += ft.getlength(c) + track
            y += tag_h
        for l in lines:
            x = bw / 2 - f.getlength(l) / 2
            d_sh.text((x, y), l, font=f, fill=255, stroke_width=stroke)
            d_rgb.text((x, y), l, font=f, fill=(12, 12, 16), stroke_width=stroke, stroke_fill=(12, 12, 16))
            d_rgb.text((x, y), l, font=f, fill=(255, 255, 255))
            d_mask.text((x, y), l, font=f, fill=255, stroke_width=stroke)
            y += lh
        sh = np.asarray(shadow.filter(ImageFilter.GaussianBlur(5 * r))).astype(np.float32) / 255 * 0.65
        sh = np.roll(sh, int(4 * r), axis=0)
        m = np.asarray(mask).astype(np.float32) / 255
        rgbf = np.asarray(rgb).astype(np.float32)
        # layer = shadow(black) under text; alpha = union, premultiplied colour
        alpha = np.clip(m + sh * (1 - m), 0, 1)
        premult = rgbf * m[..., None]
        x0 = (W - bw) // 2
        y1 = int(H * (1 - 0.07))
        y0 = y1 - bh
        res = (premult, alpha, x0, y0)
        if len(self._cache) > 64:
            self._cache.clear()
        self._cache[key] = res
        return res

    def plate(self, cap):
        """Feathered rounded translucent-black backing sized to the caption block (speaker label + lines), cached per caption."""
        key = ("plate", tuple(cap["lines"]), cap["speaker"])
        if key in self._cache:
            return self._cache[key]
        _, alpha, x0, y0 = self.get(cap)
        h, w = alpha.shape
        r = self.r
        mx, my, feather = int(44 * r), int(26 * r), 20 * r         # padding around the caption block, edge softness
        PW, PH = w + 2 * mx, h + 2 * my
        pad = int(feather * 3)
        m = Image.new("L", (PW + 2 * pad, PH + 2 * pad), 0)
        ImageDraw.Draw(m).rounded_rectangle([pad, pad, pad + PW, pad + PH], radius=int(30 * r), fill=255)
        m = np.asarray(m.filter(ImageFilter.GaussianBlur(feather))).astype(np.float32) / 255 * 0.62
        res = (m, x0 - mx - pad, y0 - my - pad)
        if len(self._cache) > 64:
            self._cache.clear()
        self._cache[key] = res
        return res

    def draw_plate(self, frame, cap, fr, fps):
        if "kin" in cap:                                   # kinetic captions: heavy outline instead of a plate
            return
        c0, c1 = int(round(cap["start"] * fps)), int(round(cap["end"] * fps))
        if not (c0 <= fr < c1):
            return
        k = min(1.0, (fr - c0 + 1) / 3.0, (c1 - fr) / 3.0)
        a, x0, y0 = self.plate(cap)
        h, w = a.shape
        ya, xa = max(y0, 0), max(x0, 0)
        yb, xb = min(y0 + h, frame.shape[0]), min(x0 + w, frame.shape[1])
        if yb <= ya or xb <= xa:
            return
        roi = frame[ya:yb, xa:xb].astype(np.float32)
        aa = a[ya - y0:yb - y0, xa - x0:xb - x0, None] * k
        frame[ya:yb, xa:xb] = np.clip(roi * (1 - aa), 0, 255).astype(np.uint8)

    def draw(self, frame, cap, fr, fps):
        if "kin" in cap:                                   # kinetic caption page (captions_kinetic.py)
            from .captions_kinetic import painter
            return painter(self.W, self.H).draw(frame, cap, fr, fps)
        c0, c1 = int(round(cap["start"] * fps)), int(round(cap["end"] * fps))
        if not (c0 <= fr < c1):
            return
        k = min(1.0, (fr - c0 + 1) / 3.0, (c1 - fr) / 3.0)
        premult, alpha, x0, y0 = self.get(cap)
        h, w = alpha.shape
        ya, xa = max(y0, 0), max(x0, 0)
        yb, xb = min(y0 + h, frame.shape[0]), min(x0 + w, frame.shape[1])
        roi = frame[ya:yb, xa:xb].astype(np.float32)
        a = alpha[ya - y0:yb - y0, xa - x0:xb - x0, None] * k
        pm = premult[ya - y0:yb - y0, xa - x0:xb - x0] * k
        # text pixels: colour replaces; shadow pixels: darken.  premult carries colour*m
        out = roi * (1 - a) + pm
        frame[ya:yb, xa:xb] = np.clip(out, 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------- image grade
def _sstep(x):
    return x * x * (3 - 2 * x)


def anime_grade(rgb: np.ndarray) -> np.ndarray:
    """Unified dark-anime grade: gentle S-curve, lifted-then-crushed cool blacks, warm highlights, sat 1.08."""
    x = np.linspace(0, 1, 256, dtype=np.float32)
    y = x + 0.55 * (_sstep(x) - x)
    y = np.clip((y - 0.028) / 0.972, 0, 1)                        # crush the very bottom
    tint_shadow = np.array([0.012, 0.026, 0.050], np.float32)       # cool lift in the toe
    warm = np.array([1.0, 0.988, 0.955], np.float32)                # warm highlights
    lut = np.empty((256, 3), np.float32)
    for c in range(3):
        lut[:, c] = y * warm[c] + tint_shadow[c] * (1 - y) ** 3 * 2.0
    lut = np.clip(lut * 255, 0, 255).astype(np.uint8)
    out = np.empty_like(rgb)
    for c in range(3):
        out[..., c] = cv2.LUT(np.ascontiguousarray(rgb[..., c]), lut[:, c])
    gray = cv2.cvtColor(out, cv2.COLOR_RGB2GRAY)
    g3 = cv2.merge([gray, gray, gray])
    return cv2.addWeighted(out, 1.08, g3, -0.08, 0)


def manga_grade(rgb: np.ndarray, accent) -> np.ndarray:
    """High-contrast ink pop, slight unsharp, selective accent glow screened at the brightest areas."""
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    g = np.clip(1.14 * (g - 0.5) + 0.5, 0, 1)
    g = g + 0.45 * (_sstep(g) - g)
    bl = cv2.GaussianBlur(g, (0, 0), 1.6 * rgb.shape[1] / 1920.0 + 0.6)
    g = np.clip(g + 0.9 * (g - bl), 0, 1)
    g = 0.025 + 0.975 * g
    hi = np.clip((g - 0.5) / 0.5, 0, 1) ** 1.2
    small = cv2.resize(hi, (max(8, rgb.shape[1] // 8), max(8, rgb.shape[0] // 8)), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 9)
    glow = cv2.resize(small, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_CUBIC)
    acc = np.array(accent, np.float32) / 255.0
    base = g[..., None]
    sc = 1 - (1 - base) * (1 - np.clip(glow, 0, 1)[..., None] * acc * 0.9)
    # faint tint through the mids too, so the image reads as inked in the accent colour
    sc = sc * (1 - 0.10 * (1 - g[..., None])) + 0.0
    return np.clip(sc * 255, 0, 255).astype(np.uint8)


def make_vignette(W, H):
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    nx, ny = (xx / (W / 4) - 0.5) * 2, (yy / (H / 4) - 0.5) * 2
    d = np.sqrt(nx ** 2 + ny ** 2) / math.sqrt(2)
    m = 1 - 0.35 * np.clip(d, 0, 1) ** 2.4
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC)
    m8 = np.clip(m * 255, 0, 255).astype(np.uint8)
    return cv2.merge([m8, m8, m8])


# --------------------------------------------------------------------------- scenes
def load_rgb(path) -> Image.Image:
    im = Image.open(path)
    try:
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    return im.convert("RGB")


def resize_to(im: Image.Image, w, h):
    w, h = max(2, int(round(w))), max(2, int(round(h)))
    if (w, h) == im.size:
        return im
    if w < im.width / 2:  # big downscale: reduce first for speed + quality
        f = max(1, int(im.width / w / 1.5))
        if f > 1:
            im = im.reduce(f)
    return im.resize((w, h), Image.LANCZOS)


class StillScene:
    """Layers 1-3 for a still shot (image layout, camera, grade, vignette) + vfx atmosphere."""

    def __init__(self, shot, W, H, fps, vig):
        self.W, self.H, self.fps, self.r = W, H, fps, H / 1080.0
        self.shot = shot
        self.vig = vig
        self.cam = shot.get("camera") or "slow_push_in"
        if self.cam not in CAMERAS:
            self.cam = "slow_push_in"
        self.seed = seed_of(shot["id"], "cam")
        self.treat = shot.get("treatment") or "anime"
        self.accent = ACCENTS.get(shot.get("accent") or "crimson", ACCENTS["crimson"])
        self.focus = tuple(shot.get("focus") or (0.5, 0.4))
        self.base_zoom = float((shot.get("crop") or {}).get("zoom", 1.0))
        self.cam_amp = float(shot.get("cam_amp", 1.0))
        self.cam_cap = shot.get("punch_cap_s")
        self.cam_profile = "living" if shot.get("cam_profile") == "living" and self.cam != "impact_punch_zoom" else None
        if self.cam_profile:                                            # before the pre-scale below: a bigger move needs the pixels
            self.cam_amp *= living_amp(float(shot.get("end", 0.0)) - float(shot.get("start", 0.0)))
        self.grade_name = shot.get("grade") if shot.get("grade") in GRADES else None
        self.gvig = grade_vignette(W, H, self.grade_name) if self.grade_name else None
        src = load_rgb(shot["_abs_path"])
        w0, h0 = src.size
        self.layout = resolve_layout(shot.get("layout") or "fill", w0, h0)
        self.src_aspect = w0 / h0
        if self.layout == "fill":
            self._init_fill(src)
        else:
            self._init_depth(src)
        vfx = [v for v in (shot.get("vfx") or []) if v != "impact_flash"]
        self.atm = Atmosphere(shot["id"], vfx, W, H, fps, self.focus)
        self.power = Power(shot.get("power"), shot["id"], W, H, fps, self.focus)       # energy edits of the real frame (vfx.py)
        self._map = None

    def _grade(self, im: Image.Image) -> Image.Image:
        a = np.asarray(im)
        a = manga_grade(a, self.accent) if self.treat == "manga_motion" else anime_grade(a)
        if self.grade_name:                                # continuity grade: night / interior_lamp
            a = GRADES[self.grade_name](a)
        return Image.fromarray(a)

    # fill ---------------------------------------------------------------
    def _init_fill(self, src):
        W, H = self.W, self.H
        w0, h0 = src.size
        s0 = max(W / w0, H / h0)                      # cover scale at zoom 1
        ps = min(1.0, s0 * 1.12 * max(1.0, self.base_zoom) * (1.0 + 0.1 * (self.cam_amp - 1.0)))   # never keep more pixels than the biggest zoom needs
        self.img = self._grade(resize_to(src, w0 * ps, h0 * ps))

    def _fill_geom(self, i, n):
        """(left, top, ww, wh): the crop window of frame i inside the image.  Camera maths only, nothing is drawn."""
        W, H, r = self.W, self.H, self.r
        cam = camera_path(self.cam, i, n, self.fps, self.seed, self.cam_amp, self.cam_cap, self.cam_profile)
        sh = (cam["sx"] * r / W, cam["sy"] * r / H)
        return fill_window(self.src_aspect, W / H, self.focus, cam, self.cam, sh, self.base_zoom)

    def _fill_map(self, l, t, ww, wh):
        W, H = self.W, self.H
        return lambda sx, sy, l=l, t=t, ww=ww, wh=wh: ((sx - l) / ww * W, (sy - t) / wh * H)

    def _frame_fill(self, i, n):
        W, H = self.W, self.H
        l, t, ww, wh = self._fill_geom(i, n)
        iw, ih = self.img.size
        box = (l * iw, t * ih, (l + ww) * iw, (t + wh) * ih)
        box = (max(box[0], 0.0), max(box[1], 0.0), min(box[2], float(iw)), min(box[3], float(ih)))
        self._map = self._fill_map(l, t, ww, wh)
        return np.array(self.img.resize((W, H), Image.BICUBIC, box=box))

    # depth frame --------------------------------------------------------
    def _init_depth(self, src):
        W, H, r = self.W, self.H, self.r
        w0, h0 = src.size
        asp = w0 / h0
        fh = 0.88 * H
        fw = fh * asp
        if fw > 0.94 * W:
            fw = 0.94 * W
            fh = fw / asp
        self.fw, self.fh = fw, fh
        # foreground: prescale to max zoom need (1.2x), never beyond native
        tw = min(w0, fw * 1.22)
        fg = resize_to(src, tw, tw / asp)
        self.fg = self._grade(fg)
        # background
        if self.treat == "manga_motion":
            yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
            nx, ny = (xx / (W / 4) - 0.5) * 2, (yy / (H / 4) - 0.5) * 2
            d = np.clip(np.sqrt(nx ** 2 + ny ** 2) / 1.4, 0, 1)
            lum = 15 - 9 * d
            base = np.stack([lum * 1.0, lum * 0.95, lum * 1.05], -1).astype(np.uint8)
            self.bg = Image.fromarray(base)
            self.bg_scale = 4.0 * 1.0
            self.bgW, self.bgH = base.shape[1], base.shape[0]
            self.bg_static = True
        else:
            self.bg_static = False
            bw, bh = int(W * 1.16), int(H * 1.16)
            cwin = cover_window(asp, bw / bh)
            fx, fy = self.focus
            l = min(max(fx - cwin[0] / 2, 0), 1 - cwin[0])
            t = min(max(fy - cwin[1] / 2, 0), 1 - cwin[1])
            crop = src.crop((int(l * w0), int(t * h0), int((l + cwin[0]) * w0), int((t + cwin[1]) * h0)))
            if self.grade_name:
                crop = Image.fromarray(GRADES[self.grade_name](np.asarray(crop)))
            q = 4
            small = np.asarray(resize_to(crop, bw / q, bh / q))
            small = cv2.GaussianBlur(small, (0, 0), 28 * r / q)
            g = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
            sm = cv2.addWeighted(small, 0.42, cv2.merge([g, g, g]), 0.58, 0)       # desaturate
            sm = (sm.astype(np.float32) * 0.36)
            sm += np.array([2.0, 3.0, 6.0], np.float32)                              # cool lift
            self.bg = Image.fromarray(np.clip(sm, 0, 255).astype(np.uint8))
            self.bgW, self.bgH = self.bg.size
        self.bw = max(2, round(3 * r))

    def _depth_geom(self, i, n):
        """(e, dx, dy, L, R, T, B, rw, rh): the eased progress, the drift and the foreground rectangle of frame i (float
        geometry).  Camera maths only, nothing is drawn."""
        W, H, r = self.W, self.H, self.r
        cam = camera_path(self.cam, i, n, self.fps, self.seed, self.cam_amp, self.cam_cap, self.cam_profile)
        e = cam_ease(self.cam, i / max(n - 1, 1), self.cam_profile)
        z = cam["z"]
        if self.cam in ("pan_lr", "pan_rl"):
            dx, dy = cam["px"] * 0.07 * W, 0.0
        elif self.cam == "drift_up":
            dx, dy = (e - 0.5) * 0.012 * W, -cam["py"] * 0.06 * H
        else:
            dx, dy = (e - 0.5) * 0.026 * W, (e - 0.5) * -0.012 * H
        dx += cam["sx"] * r
        dy += cam["sy"] * r
        rw, rh = self.fw * z, self.fh * z
        cxr, cyr = W / 2 + dx, H / 2 + dy
        L, R, T, B = cxr - rw / 2, cxr + rw / 2, cyr - rh / 2, cyr + rh / 2
        return e, dx, dy, L, R, T, B, rw, rh

    @staticmethod
    def _depth_map(L, T, rw, rh):
        return lambda sx, sy, L=L, T=T, rw=rw, rh=rh: (L + sx * rw, T + sy * rh)

    def map_at(self, i, n):
        """src_map of frame i (source-image fraction -> output px) without drawing the frame: exactly the map frame(i, n)
        leaves in self._map.  vfx.Power asks it for the frame a tracked treatment is anchored to."""
        if self.layout == "fill":
            return self._fill_map(*self._fill_geom(i, n))
        _e, _dx, _dy, L, _R, T, _B, rw, rh = self._depth_geom(i, n)
        return self._depth_map(L, T, rw, rh)

    def _frame_depth(self, i, n):
        W, H, r = self.W, self.H, self.r
        e, dx, dy, L, R, T, B, rw, rh = self._depth_geom(i, n)
        # background drifts slowly opposite to the foreground, with a gentle zoom
        if self.bg_static:
            bgm = np.array(self.bg.resize((W, H), Image.BICUBIC))
        else:
            q = 4.0
            bz = 1.0 + 0.03 * e
            ww, wh = W / q / bz, H / q / bz
            cx = self.bgW / 2 - 0.55 * dx / q
            cy = self.bgH / 2 - 0.55 * dy / q
            box = (cx - ww / 2, cy - wh / 2, cx + ww / 2, cy + wh / 2)
            box = (max(box[0], 0), max(box[1], 0), min(box[2], self.bgW), min(box[3], self.bgH))
            bgm = np.array(self.bg.resize((W, H), Image.BICUBIC, box=box))
        # foreground rectangle (float geometry: _depth_geom)
        self._map = self._depth_map(L, T, rw, rh)
        self._shadow(bgm, L, R, T, B)
        bwid = self.bw
        # accent border = analytic coverage of the expanded rect
        X0, X1 = max(int(math.floor(L - bwid)) - 1, 0), min(int(math.ceil(R + bwid)) + 1, W)
        Y0, Y1 = max(int(math.floor(T - bwid)) - 1, 0), min(int(math.ceil(B + bwid)) + 1, H)
        if X1 > X0 and Y1 > Y0:
            xs = np.arange(X0, X1, dtype=np.float32)
            ys = np.arange(Y0, Y1, dtype=np.float32)
            cx_ = np.clip(np.minimum(xs + 1 - (L - bwid), (R + bwid) - xs), 0, 1)
            cy_ = np.clip(np.minimum(ys + 1 - (T - bwid), (B + bwid) - ys), 0, 1)
            cov = (cy_[:, None] * cx_[None, :])[..., None]
            roi = bgm[Y0:Y1, X0:X1].astype(np.float32)
            acc = np.array(self.accent, np.float32)
            bgm[Y0:Y1, X0:X1] = np.clip(roi * (1 - cov) + acc * cov, 0, 255).astype(np.uint8)
            # image on the integer box strictly inside the rect
            ix0, ix1 = max(int(math.ceil(L)), 0), min(int(math.floor(R)), W)
            iy0, iy1 = max(int(math.ceil(T)), 0), min(int(math.floor(B)), H)
            if ix1 > ix0 and iy1 > iy0:
                fw_, fh_ = self.fg.size
                sx0 = (ix0 - L) / rw * fw_
                sx1 = (ix1 - L) / rw * fw_
                sy0 = (iy0 - T) / rh * fh_
                sy1 = (iy1 - T) / rh * fh_
                box = (max(sx0, 0.0), max(sy0, 0.0), min(sx1, float(fw_)), min(sy1, float(fh_)))
                part = self.fg.resize((ix1 - ix0, iy1 - iy0), Image.BICUBIC, box=box)
                bgm[iy0:iy1, ix0:ix1] = np.asarray(part)
        return bgm

    def _shadow(self, bgm, L, R, T, B):
        W, H, r = self.W, self.H, self.r
        sig = 30 * r
        oy = 22 * r
        pad = int(3 * sig)
        X0, X1 = max(int(L) - pad, 0), min(int(R) + pad, W)
        Y0, Y1 = max(int(T + oy) - pad, 0), min(int(B + oy) + pad, H)
        if X1 <= X0 or Y1 <= Y0:
            return
        xs = np.arange(X0, X1, dtype=np.float32) + 0.5
        ys = np.arange(Y0, Y1, dtype=np.float32) + 0.5
        k = 1.2 / (sig * math.sqrt(2))
        ax = 0.5 * (np.tanh(k * (xs - L)) - np.tanh(k * (xs - R)))
        ay = 0.5 * (np.tanh(k * (ys - (T + oy))) - np.tanh(k * (ys - (B + oy))))
        a = 1 - 0.62 * (ay[:, None] * ax[None, :])
        m8 = np.clip(a * 255, 0, 255).astype(np.uint8)
        roi = bgm[Y0:Y1, X0:X1]
        cv2.multiply(roi, cv2.merge([m8, m8, m8]), dst=roi, scale=1 / 255.0)

    # common --------------------------------------------------------------
    def frame(self, i, n):
        fr = self._frame_fill(i, n) if self.layout == "fill" else self._frame_depth(i, n)
        fr = np.ascontiguousarray(fr)
        cv2.multiply(fr, self.vig, dst=fr, scale=1 / 255.0)
        if self.gvig is not None:
            cv2.multiply(fr, self.gvig, dst=fr, scale=1 / 255.0)
        self.atm.apply(fr, i, n)
        if self.power:
            fr = self.power.apply(fr, i, n, self._map, lambda j: self.map_at(j, n))
        return fr


class Grain:
    def __init__(self, W, H, pool=8):
        rng = np.random.default_rng(1234)
        self.tiles = []
        for _ in range(pool):
            g = rng.normal(0, 1, (H, W)).astype(np.float32)
            g = cv2.GaussianBlur(g, (0, 0), 0.8) * float(os.environ.get("COPYCAT_GRAIN", "2.6"))
            pos = np.clip(g, 0, 255).astype(np.uint8)
            neg = np.clip(-g, 0, 255).astype(np.uint8)
            self.tiles.append((cv2.merge([pos] * 3), cv2.merge([neg] * 3)))

    def apply(self, frame, gidx):
        if os.environ.get('COPYCAT_NOGRAIN'):
            return frame
        pos, neg = self.tiles[(gidx * 5 + 3) % len(self.tiles)]
        cv2.add(frame, pos, dst=frame)
        cv2.subtract(frame, neg, dst=frame)
        return frame


# --------------------------------------------------------------------------- segment rendering
FADE_IN_F, FADE_OUT_F = 12, 30
CRF = [17]                      # segment encode quality (--crf); part of every segment's cache key


def resolve_grid(shot, vault_index):
    """clone_grid shot: absolute path of every panel's source frame (panels are copied, the edit stays untouched)."""
    out = []
    for p in shot["panels"]:
        q = ROOT / p["path"] if p.get("path") else ROOT / vault_index[p["asset_id"]]["path"]
        if not q.exists():
            raise FileNotFoundError(f"shot {shot.get('id')}: grid panel asset not found ({q})")
        out.append(dict(p, _abs_path=str(q)))
    return out


def asset_abs(shot, vault_index):
    if shot.get("type") in ("clone_grid", "duo"):
        return resolve_grid(shot, vault_index)[0]["_abs_path"]
    if shot.get("type") == "insert":                 # designed insert: the real frame behind the prop
        shot = dict(shot, asset_path=shot.get("bg_path"), asset_id=shot.get("bg_asset_id"))
    p = shot.get("asset_path")
    if p and Path(p).is_absolute() and Path(p).exists():
        return str(p)
    if p and (ROOT / p).exists():
        return str(ROOT / p)
    aid = shot.get("asset_id")
    if aid and aid in vault_index:
        q = ROOT / vault_index[aid]["path"]
        if q.exists():
            return str(q)
    raise FileNotFoundError(f"shot {shot.get('id')}: asset not found ({p or aid})")


def make_scene(shot, W, H, fps, vig):
    if shot.get("type") == "card":
        return CardScene(shot, W, H, fps)
    if shot.get("type") == "insert":
        return InsertScene(shot, W, H, fps, vig)
    if shot.get("type") == "duo":
        from .duo import DuoScene
        return DuoScene(shot, W, H, fps, vig, SPEAKER_COLORS)
    if shot.get("type") == "clone_grid":
        from .clone_grid import CloneGridScene, NARUTO_RGB
        return CloneGridScene(shot, W, H, fps, vig, SPEAKER_COLORS.get("NARUTO", NARUTO_RGB))
    if str(shot.get("asset_id") or "").startswith("sc_") or shot.get("camera") == "parallax":   # scene builder (scene.py): layers + parallax
        from .scene import make_scene_shot
        sc = make_scene_shot(shot, W, H, fps, vig)
        if sc is not None:
            return sc
    return StillScene(shot, W, H, fps, vig)


def code_stamp():
    h = hashlib.sha1()
    for f in CODE_FILES:
        p = Path(__file__).parent / f
        h.update(f"{f}:{p.stat().st_mtime_ns}".encode())
    return h.hexdigest()[:10]


def shot_hash(job):
    shot = job["shot"]
    h = hashlib.sha1()
    d = {k: v for k, v in shot.items()}
    for k in ("start", "end"):
        d[k] = round(float(d[k]), 6)
    h.update(json.dumps(d, sort_keys=True, default=str).encode())
    for s in (shot, job.get("prev")):
        if s and s.get("_abs_path"):
            try:
                h.update(str(os.stat(s["_abs_path"]).st_mtime_ns).encode())
            except OSError:
                pass
    h.update(json.dumps([job["caps"], job["f0"], job["f1"], job["total"], job["W"], job["H"], job["fps"],
                         job["prev"] if shot.get("transition_in") == "dissolve" else None],
                        sort_keys=True, default=str).encode())
    if job.get("ff"):
        h.update(repr(job["ff"]).encode())
    if job.get("sb"):
        from .scoreboard import signature
        h.update(repr((signature(job["sb"], job["f0"] / job["fps"], job["f1"] / job["fps"]),) + _badge_key(job)).encode())
    h.update(repr((job.get("fade_in"), job.get("fade_out"))).encode())
    h.update(code_stamp().encode())
    h.update(f"crf{CRF[0]}".encode())
    h.update(json.dumps(sorted(SPEAKER_COLORS.items())).encode())
    return h.hexdigest()[:16]


def _badge_key(job):
    """The key term of the badge's compact blend: exactly the pair SegmentContext draws with (scoreboard.badge_modes), written
    (this shot's mode, the mode it comes from).  That order is the one the keys have always had, so every key whose pair was
    right keeps its value; a first shot with a compact badge (insert / clone grid) used to be keyed as coming from 0.0 while
    it is drawn as (mode, mode)."""
    m_from, m_cur = badge_modes(job.get("prev"), job["shot"])
    return m_cur, m_from


def ffmpeg_writer(out, W, H, fps, threads):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(fps), "-i", "-",
           "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p",
           "-c:v", "libx264", "-crf", str(CRF[0]), "-preset", os.environ.get("COPYCAT_PRESET", "faster"),
           "-threads", str(threads), "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
           "-color_trc", "bt709", "-color_range", "tv", "-r", str(fps), "-movflags", "+faststart", str(out)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


_G = {}


def _globals(W, H):
    if _G.get("key") != (W, H):
        _G.clear()
        _G.update(key=(W, H), vig=make_vignette(W, H), grain=Grain(W, H), cap=CaptionPainter(W, H), stamp=StampPainter(W, H))
    return _G


def scoreboard_painter(g, W, H, spec):
    """The scoreboard painter of this worker (one per scoreboard spec); None when the edit has no scoreboard."""
    if not spec:
        return None
    key = json.dumps(spec, sort_keys=True)
    if g.get("sb_key") != key:
        g["sb_key"], g["sb"] = key, ScoreboardPainter(W, H, spec)
    return g["sb"]


def stamp_delay(shot, fps):
    """Frames before the CANON slam begins: its impact lands on the thunk time the audio engine exported (timing.json stamps)."""
    st = shot.get("stamp")
    if st and st.get("time") is not None:
        return StampPainter.delay_frames(float(st["time"]), float(shot["start"]), fps)
    return 0


def compose_frame(scene, i, n, shot, g, caps, gfr, fps, prev_last, is_card, sb=None, sb_modes=(0.0, 0.0)):
    fr = scene.frame(i, n)
    if not is_card:
        paper = shot.get("type") == "insert"          # caption backing plate on designed paper inserts only
        for c in caps:
            if paper:
                g["cap"].draw_plate(fr, c, gfr, fps)
            g["cap"].draw(fr, c, gfr, fps)
    tr = shot.get("transition_in") or "cut"
    if not is_card:
        if "impact_flash" in (shot.get("vfx") or []) and tr in ("cut",):
            tr = "flash"
        if tr == "flash":
            fr = flash(fr, i)
        elif tr == "whip":
            fr = whip(fr, i)
        elif tr == "dissolve" and prev_last is not None and i < DISSOLVE_FRAMES:
            fr = dissolve(prev_last, fr, i)
        if shot.get("stamp"):                        # CANON stamp: drawn AFTER the transition so a dissolve/flash never dims the slam;
            g["stamp"].draw(fr, shot["stamp"], i, n, fps, stamp_delay(shot, fps))   # upper-right, never reaches the caption zone
    if sb is not None:                               # scoreboard: always on top, drawn after the transition so a dissolve / flash never dims it
        sb.draw(fr, gfr / fps, compact_blend(sb_modes[0], sb_modes[1], i))
    return fr


class SegmentContext:
    """Everything a shot's frames need (scene, painters, the previous shot's last frame for a dissolve).  ``frame(i)`` is the
    exact per-frame maths of a render (shared by segment encoding and the frame / contact-sheet diagnostics)."""

    def __init__(self, job):
        job = localise(job)                                       # shot timebase: times rebased to the shot (no-op otherwise)
        W, H, fps = job["W"], job["H"], job["fps"]
        shot, prev = job["shot"], job["prev"]
        self.job, self.shot, self.fps = job, shot, fps
        self.f0, f1, self.total = job["f0"], job["f1"], job["total"]
        self.n = f1 - self.f0
        f0 = self.f0
        self.abs_f0 = job.get("abs_f0", f0)                       # place in the programme: read by the fades only
        self.grain0 = job.get("grain0")                           # shot timebase: grain phase of the shot's first frame
        g = self.g = _globals(W, H)
        self.caps = job["caps"]
        self.is_card = is_card = shot.get("type") == "card"
        scene = make_scene(shot, W, H, fps, g["vig"])
        if shot.get("end_scene") or job.get("ff"):                # Part 3: end-scene darkening / flash-forward look (vfx.py)
            from .vfx import EndSceneWrap, FlashForwardScene
            scene = EndSceneWrap(scene, shot["end_scene"], fps) if shot.get("end_scene") else scene
            scene = FlashForwardScene(scene, job["ff"], f0, fps) if job.get("ff") else scene
        self.scene = scene
        self.sb = scoreboard_painter(g, W, H, job.get("sb"))
        self.sb_modes = badge_modes(prev, shot)                   # the same pair the cache key carries (_badge_key)
        self.fade_in, self.fade_out = job.get("fade_in", FADE_IN_F), job.get("fade_out", FADE_OUT_F)
        prev_last = None
        if shot.get("transition_in") == "dissolve" and prev and not is_card and int(job.get("i0", 0)) < DISSOLVE_FRAMES:
            pn = job["pf1"] - job["pf0"]
            pscene = make_scene(prev, W, H, fps, g["vig"])
            prev_last = pscene.frame(pn - 1, pn)
            if prev.get("type") != "card":
                for c in job["pcaps"]:
                    if prev.get("type") == "insert":
                        g["cap"].draw_plate(prev_last, c, f0 - 1, fps)
                    g["cap"].draw(prev_last, c, f0 - 1, fps)
                if prev.get("stamp"):                    # a stamp still on screen when the shot ends is carried through the dissolve
                    g["stamp"].draw(prev_last, prev["stamp"], pn - 1, pn, fps, stamp_delay(prev, fps))
        self.prev_last = prev_last

    def frame(self, i):
        g, fps = self.g, self.fps
        gfr = self.f0 + i                                         # the clock of captions / scoreboard / flash-forward (shot timebase: i)
        fr = compose_frame(self.scene, i, self.n, self.shot, g, self.caps, gfr, fps, self.prev_last, self.is_card, self.sb, self.sb_modes)
        g["grain"].apply(fr, gfr if self.grain0 is None else self.grain0 + i)
        pfr = self.abs_f0 + i                                     # frame number in the programme (== gfr in the absolute timebase)
        if pfr < self.fade_in:
            fr = cv2.convertScaleAbs(fr, alpha=pfr / self.fade_in)
        if self.fade_out and pfr >= self.total - self.fade_out:
            fr = cv2.convertScaleAbs(fr, alpha=max(0.0, (self.total - 1 - pfr) / self.fade_out))
        return fr


def render_segment(job):
    t0 = time.time()
    ctx = SegmentContext(job)
    W, H, fps = job["W"], job["H"], job["fps"]
    out = Path(job["out"])
    tmp = out.with_suffix(".tmp.mp4")
    proc = ffmpeg_writer(tmp, W, H, fps, job.get("threads", 2))
    i0, i1 = int(job.get("i0", 0)), int(job.get("i1", ctx.n))  # frame range of the shot this job renders (chunked shots)
    try:
        for i in range(i0, i1):
            proc.stdin.write(ctx.frame(i).tobytes())
        proc.stdin.close()
        rc = proc.wait()
    except Exception:
        proc.kill()
        raise
    sid = ctx.shot.get("_sid", ctx.shot["id"])                    # the positional id (shot timebase renders under the stable key)
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed for {sid}")
    os.replace(tmp, out)
    return sid, i1 - i0, time.time() - t0


# --------------------------------------------------------------------------- driver
def load_vault_index(pid=None):
    p = (franchise_mod.vault_dir(pid) if pid else ROOT / "assets/cache/black-clover") / "vault.json"
    try:
        return {a["id"]: a for a in json.load(open(p)).get("assets", [])}
    except Exception:
        return {}


def find_edit(pid, edit=None):
    for c in ([Path(edit)] if edit else []) + [ROOT / f"copycat/projects/{pid}/edit.json",
                                              ROOT / f"build/copycat/{pid}/edit.json"]:
        if c.exists():
            return c
    raise FileNotFoundError(f"edit.json for {pid}")


def probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def build_jobs(edit, W, H, outdir, vault, only=None, rng=None, captions=True):
    fps = edit.get("fps", 30)
    shots = edit["shots"]
    tb = Timebase(fps) if edit.get("timebase") == "shot" else None      # opt-in (_config.timebase); other edits are untouched
    fr = exact_frames(edit, tb) if tb else shot_frames(shots, fps)
    total = fr[-1][1]
    caps_all = expand_captions(edit.get("captions")) if captions and not tb else []
    if tb:                                                       # shot timebase: the same pages, every time on the exact grid
        caps_all = exact_captions(edit, tb, dict(_BC_SPEAKER_COLORS)) if captions else []
        cfr = [(tb.frame(tb.units(c["start"])), tb.frame(tb.units(c["end"]))) for c in caps_all]    # frames a page is on: [c0, c1)
        skeys = stable_keys(shots)
    elif captions and edit.get("caption_style") == "kinetic":     # opt-in (_config.captions); other edits are untouched
        from .captions_kinetic import kinetic_caps
        # Palette pinned to what every accepted master was rendered with.  Production ran `python -m copycat.compositor`, where
        # this module is `__main__`: apply_franchise() recoloured __main__.SPEAKER_COLORS, but kinetic_caps() imported a second,
        # never-franchised `copycat.compositor` and so always saw the legacy table (lit word warm yellow, labels DEFAULT_TAG grey).
        # Importing callers (produce, storyboard) saw the franchise palette instead, i.e. a different picture.  Passing the legacy
        # table explicitly gives every entry point the production look, bit for bit.  CONTRACT §31 describes speaker-coloured
        # lit words: switching to the franchise palette is a creative decision for the owner (PERFORMANCE.md, "Known issues").
        caps_all = kinetic_caps(edit, dict(_BC_SPEAKER_COLORS))
    fade = edit.get("fade") or {}                                   # long-form segments: {"in": s, "out": s}; absent = 12 / 30 frames
    extra = dict(fade_in=int(round(float(fade["in"]) * fps)) if "in" in fade else FADE_IN_F,
                 fade_out=int(round(float(fade["out"]) * fps)) if "out" in fade else FADE_OUT_F)
    if edit.get("scoreboard"):
        extra["sb"] = edit["scoreboard"]
    if edit.get("flash_forward"):
        extra["ff"] = edit["flash_forward"]
    jobs = []
    for k, s in enumerate(shots):
        s = dict(s)
        if only and s["id"] not in only:                # selection first: a missing image of a shot that is not rendered
            continue                                    # (e.g. a scene composite this container cannot rebuild) blocks nothing
        if rng and not (s["end"] > rng[0] and s["start"] < rng[1]):
            continue
        if s.get("type") != "card":
            s["_abs_path"] = asset_abs(s, vault)
        if s.get("type") in ("clone_grid", "duo"):
            s["panels"] = resolve_grid(s, vault)
        f0, f1 = fr[k]
        prev = None
        if k > 0:
            prev = dict(shots[k - 1])
            if s.get("transition_in") == "dissolve":    # only a dissolve draws the previous shot: its files are needed then
                if prev.get("type") != "card":
                    prev["_abs_path"] = asset_abs(prev, vault)
                if prev.get("type") in ("clone_grid", "duo"):
                    prev["panels"] = resolve_grid(prev, vault)
        t0, t1 = f0 / fps, f1 / fps
        if tb:                                                   # by frames (integer): the pages a frame of the shot can show
            caps = [c for c, (c0, c1) in zip(caps_all, cfr) if c1 > f0 and c0 < f1]
            pcaps = [c for c, (c0, c1) in zip(caps_all, cfr) if c0 <= f0 - 1 < c1]
        else:
            caps = [c for c in caps_all if c["end"] > t0 and c["start"] < t1]
            pcaps = [c for c in caps_all if int(round(c["start"] * fps)) <= f0 - 1 < int(round(c["end"] * fps))]
        jobs.append(dict(shot=s, prev=prev, f0=f0, f1=f1, pf0=fr[k - 1][0] if k else 0, pf1=fr[k - 1][1] if k else 0,
                         total=total, W=W, H=H, fps=fps, caps=caps, pcaps=pcaps, **extra,
                         out=str(outdir / f"{s['id']}.mp4")))
        if tb:                                                   # jobs stay in programme time (f0, ids, captions); localise() rebases them
            jobs[-1].update(timebase="shot", skey=skeys[k], pskey=skeys[k - 1] if k else None)
    return jobs, total


# --------------------------------------------------------------------------- shot timebase (CONTRACT section 34)
# Opt-in per edit ("timebase": "shot", written by the mapper from _config.timebase).  The audio engine puts every beat and card
# on the frame grid, so a dialogue edit moves everything after it by whole frames; here every job is rebased to its shot's
# first frame before it is keyed or rendered, so shots the edit did not touch keep their cache key and their pixels.
SETTLE_S = 32.0             # scoreboard: an event this old changes no pixel any more.  The finite animations end 4.5 s after an
#                             event (the moment: 1.5 s roll + 3.0 s landing glow); the tick glow is exp(-tau / 0.75) and is only
#                             absorbed exactly (float64, against the breathing term) from 30.3 s.  tests/test_timebase.py proves it
#                             pixel for pixel for every event kind.
FUTURE_S = 1.0              # scoreboard: an event this long after the shot's last frame cannot show in it
FF_MARGIN_S = 0.25          # flash-forward: a span acts from 0.2 s before to 0.2 s after itself (vfx.flash_forward_k)
FF_FAR_S = 1.0              # flash-forward: the look is flat 0.2 s inside an edge, so an edge further than this outside the shot
#                             is written as exactly this far (a long span's other end may move without touching the key)
GRAIN_POOL = 8              # Grain tiles: the phase of a shot's first frame comes from its stable key


def stable_keys(shots):
    """One id per shot that survives renumbering: the mapper's ``key`` (beat#cut[.sub]); ``card#<chapter>`` for a card; else
    ``<beat>@<n>`` (the n-th shot of its beat).  A repeated id gets ``~k`` in programme order."""
    out, seen, per_beat = [], {}, {}
    for s in shots:
        k = s.get("key")
        if not k and s.get("type") == "card":
            k = f"card#{s.get('chapter')}"
        elif not k:
            n = per_beat.get(s.get("beat_id"), 0)
            per_beat[s.get("beat_id")] = n + 1
            k = f"{s.get('beat_id')}@{n}"
        c = seen.get(k, 0)
        seen[k] = c + 1
        out.append(k if not c else f"{k}~{c}")
    return out


def exact_frames(edit, tb):
    """[(f0, f1)] of a shot-timebase edit.  Its cuts and anchors must sit on the frame grid (the mapper writes them there);
    an edit that only carries the flag is refused rather than rendered a frame off."""
    us = [(tb.units(s["start"]), tb.units(s["end"])) for s in edit["shots"]]
    bad = [s["id"] for s, (a, _b) in zip(edit["shots"], us) if a % tb.fu]
    bad += [f"anchor {x}" for x in edit.get("anchors") or [] if tb.units(x) % tb.fu]
    if bad:
        raise ValueError(f"edit {edit.get('id')}: \"timebase\": \"shot\" but {len(bad)} cut(s) / anchor(s) are off the frame grid "
                         f"({', '.join(map(str, bad[:5]))}): re-run the audio engine and the mapper with _config.timebase \"shot\"")
    return [(a // tb.fu, tb.frame(b)) for a, b in us]


def exact_captions(edit, tb, colours):
    """Caption pages of a shot-timebase edit, every time a grid value (6-decimal seconds).  Pages are planned in caption /
    beat-local time by the functions of the absolute path (the same local numbers wherever the beat sits, so the same pages)
    and placed with integer arithmetic.  Only the two kinetic rules that look across beats, the hand-over and the snap to a
    picture cut, are restated here in units (tests/test_timebase.py holds them to captions_kinetic)."""
    S, U = tb.seconds, tb.U
    caps = edit.get("captions") or []
    if edit.get("caption_style") != "kinetic":
        out = []
        for c in caps:
            u0, u1 = tb.units(c["start"]), tb.units(c["end"])
            for p in expand_captions([dict(c, start=0.0, end=S(u1 - u0))]):
                out.append(dict(p, start=S(u0 + tb.units(p["start"])), end=S(u0 + tb.units(p["end"]))))
        return out
    import bisect
    from . import captions_kinetic as K, words as Wm
    beats = []                                                  # (origin in units, speaker, words in local seconds + 1)
    wj = Wm.load(edit["id"]) if edit.get("id") else None
    if wj and wj.get("beats") and caps and (abs(min(c["start"] for c in caps) - wj["beats"][0]["start"]) >= 0.05
                                            or abs(max(c["end"] for c in caps) - wj["beats"][-1]["end"]) >= 0.05):
        wj = None                                               # words.json of another audio build (same test as kinetic_caps)
    if wj and wj.get("beats"):
        for b in wj["beats"]:                                   # words.json: ms offsets from the beat's start, a frame-grid anchor
            f = round(b["start"] * tb.fps)
            if abs(b["start"] * tb.fps - f) > 0.02:
                raise ValueError(f"words.json beat {b.get('id')} starts off the frame grid ({b['start']}): the shot timebase needs "
                                 f"audio assembled on the grid (audio_drama with _config.timebase \"shot\", then words)")
            ms = lambda x, a=b["start"]: 1.0 + round((float(x) - a) * 1000) / 1000
            beats.append((f * tb.fu, b.get("speaker"), [dict(w=w["w"], start=ms(w["start"]), end=ms(w["end"])) for w in b.get("words") or []]))
    else:                                                       # no word timing: each caption estimated (deterministic)
        for c in caps:
            u0, u1 = tb.units(c["start"]), tb.units(c["end"])
            beats.append((u0, c.get("speaker") or "NARRATOR", Wm.estimate_words(c["text"], 1.0, 1.0 + S(u1 - u0))))
    pages = []                                                  # [start, end, page]; kin word times in units while we work
    join, early, lit = tb.units(K.JOIN), tb.units(0.2), tb.units(0.04)
    for org, sp, ws in beats:
        at = lambda x, org=org: org + tb.units(x) - U           # local 1.0 s is the beat's start (a page may open before it)
        new = K.build_pages([{"speaker": sp, "words": ws}], colours)
        for p in new:
            for w in p["kin"]["words"]:
                w["t"], w["e"] = at(w["t"]), at(w["e"])
            pages.append([max(0, at(p["start"])), at(p["end"]), p])
        if new and len(pages) > len(new):                       # hand-over across the beat boundary (build_pages, in units)
            a, b = pages[-len(new) - 1], pages[-len(new)]
            cont = b[0] - a[1] < join
            if cont:
                a[1] = b[0]
            a[2]["kin"]["cont"], b[2]["kin"]["prev_sp"] = cont, (a[2]["speaker"] if cont else None)
    cuts = sorted(tb.units(s["start"]) for s in edit.get("shots") or [])
    for k, pg in enumerate(pages):                              # snap_to_cuts, in units
        j = bisect.bisect_left(cuts, pg[0])
        if j < len(cuts) and pg[0] < cuts[j] <= pg[0] + early and cuts[j] <= pg[2]["kin"]["words"][0]["t"] + lit:
            if k and pages[k - 1][1] >= pg[0]:
                pages[k - 1][1] = cuts[j]
            pg[0] = cuts[j]
    stamp = K._code_stamp()
    out = []
    for u0, u1, p in pages:
        kin = dict(p["kin"], words=[dict(w, t=S(w["t"]), e=S(w["e"])) for w in p["kin"]["words"]], code=stamp)
        out.append(dict(p, start=S(u0), end=S(u1), kin=kin))
    return out


def rebase_scoreboard(spec, tb, org, n):
    """The scoreboard spec in shot-local seconds (org = the shot's first frame in units, n = its frames).  Events and preview
    edges older than SETTLE_S are long settled and move to -SETTLE_S-1, -SETTLE_S-2, ... (most recent first; order and ties
    kept, which is all the Timeline reads from them); those more than FUTURE_S after the last frame move to rank-spaced times
    after it.  The result draws the same pixels as the true distances and is the scoreboard's term of the cache key, so the
    key carries a distance only while that distance can change a pixel."""
    ev = [tb.units(e["t"]) - org for e in spec.get("events") or []]
    pv = spec.get("preview") or {}
    sp = [(tb.units(a) - org, tb.units(b) - org) for a, b in pv.get("spans") or []]
    lo, hi = -tb.units(SETTLE_S), n * tb.fu + tb.units(FUTURE_S)
    pts = set(ev) | {u for ab in sp for u in ab}
    move = {u: lo - (k + 1) * tb.U for k, u in enumerate(sorted((u for u in pts if u < lo), reverse=True))}
    move.update({u: hi + (k + 1) * tb.U for k, u in enumerate(sorted(u for u in pts if u > hi))})
    at = lambda u: tb.seconds(move.get(u, u))
    out = dict(spec, events=[dict(e, t=at(u)) for e, u in zip(spec.get("events") or [], ev)])
    if sp:
        out["preview"] = dict(pv, spans=[[at(a), at(b)] for a, b in sp])
    return out


def localise(job):
    """A shot-timebase job as its renderer sees it: every time rebased to the shot's first frame, f0 = 0, the stable key as
    the shot id (seeds follow it; the positional id stays in ``_sid`` for labels).  A pure function of the job, used for the
    cache key (segment_jobs) and by the renderer (SegmentContext): equal keys are equal pixels by construction.

    Invariants: (1) times are differences of integer units, cut to 1e-6 s only when written (Timebase.seconds: downwards, so
    a time on a frame boundary acts on that frame); captions switch on whole frames (ties up); no result depends on float fuzz.  (2) Nothing in the result changes when the programme before the
    shot gets longer or shorter by whole frames, except ``abs_f0`` (and ``total``): the fades read them, and the key carries
    them only for the shots a fade reaches.  Jobs of other edits are returned unchanged."""
    if job.get("timebase") != "shot" or "abs_f0" in job:
        return job
    tb, fps = Timebase(job["fps"]), job["fps"]
    f0, n = job["f0"], job["f1"] - job["f0"]
    org = f0 * tb.fu
    loc = lambda x: tb.seconds(tb.units(x) - org)                        # a time -> seconds after the shot's first frame
    onf = lambda x: tb.seconds((tb.frame(tb.units(x)) - f0) * tb.fu)     # a caption edge -> the whole frame it switches on

    def shot_l(s, key, fa, fb):
        d = dict(s, id=key, _sid=s["id"], start=tb.seconds((fa - f0) * tb.fu), end=tb.seconds((fb - f0) * tb.fu))
        if (d.get("stamp") or {}).get("time") is not None:
            d["stamp"] = dict(d["stamp"], time=loc(d["stamp"]["time"]))
        if isinstance(d.get("insert"), dict):                           # paper inserts animate against their beat
            d["insert"] = dict(d["insert"], **{k: loc(d["insert"][k]) for k in ("beat_start", "beat_end") if k in d["insert"]})
        return d

    def cap_l(c):
        d = dict(c, start=onf(c["start"]), end=onf(c["end"]))
        if "kin" in c:
            d["kin"] = dict(c["kin"], words=[dict(w, t=loc(w["t"]), e=loc(w["e"])) for w in c["kin"]["words"]])
        return d
    ff = None
    if job.get("ff"):                                                   # spans that cannot touch the shot are dropped, far edges clamped
        m, far, end = tb.units(FF_MARGIN_S), tb.units(FF_FAR_S), n * tb.fu
        ff = [[tb.seconds(max(a, -far)), tb.seconds(min(b, end + far))]
              for a, b in ((tb.units(a) - org, tb.units(b) - org) for a, b in job["ff"]) if b > -m and a < end + m] or None
    prev = job.get("prev")
    return dict(job, shot=shot_l(job["shot"], job["skey"], f0, job["f1"]),
                prev=shot_l(prev, job["pskey"], job["pf0"], job["pf1"]) if prev else None,
                f0=0, f1=n, pf0=0, pf1=job["pf1"] - job["pf0"], abs_f0=f0,
                caps=[cap_l(c) for c in job["caps"]], pcaps=[cap_l(c) for c in job["pcaps"]],
                sb=rebase_scoreboard(job["sb"], tb, org, n) if job.get("sb") else job.get("sb"), ff=ff,
                grain0=seed_of(job["skey"], "grain") % GRAIN_POOL)


# --------------------------------------------------------------------------- production driver (default since 2026-12)
HEAVY_CHUNK = 30            # frames per chunk of a scene-builder shot (layer stacks / crowds render at 0.2-2 fps)
LONG_SHOT = 450             # ordinary shots longer than this are split into ~LONG_CHUNK-frame chunks
LONG_CHUNK = 300
TYPE_COST = {"still": 1.0, "duo": 1.1, "clone_grid": 0.4, "card": 0.3, "insert": 0.8}


def _heavy(shot):
    return str(shot.get("asset_id") or "").startswith("sc_") or shot.get("camera") == "parallax"


def shot_cost(shot):
    """Relative CPU cost per frame (measured on naruto-1000y-p3-s1; only used for scheduling, never for keys)."""
    c = 12.0 if _heavy(shot) else TYPE_COST.get(shot.get("type"), 1.0)
    if shot.get("power"):
        c *= 1.15
    return c


def chunk_ranges(shot, n):
    """Deterministic frame ranges a shot is rendered in (a pure function of the shot, so cache keys never depend on the
    worker count).  Chunks are bit-identical to the same frames of a whole-shot render (tests/test_render_farm.py)."""
    if shot.get("type") in ("card", "insert") or n <= 0:
        return [(0, n)]
    size = HEAVY_CHUNK if _heavy(shot) else (LONG_CHUNK if n > LONG_SHOT else n)
    k = max(1, round(n / size))
    b = [round(n * q / k) for q in range(k + 1)]
    return [(b[q], b[q + 1]) for q in range(k) if b[q + 1] > b[q]]


ENCODER = dict(codec="libx264", pix="yuv420p", matrix="bt709", range="tv")


def segment_jobs(jobs):
    """Compositor jobs -> farm jobs (one per shot chunk) with content keys."""
    from . import render_cache as RC
    from .scoreboard import signature
    out = []
    for j in jobs:
        shot, n = j["shot"], j["f1"] - j["f0"]
        lj = localise(j)                                          # what the key describes (j itself outside the shot timebase)
        extra = []
        if j.get("sb") and lj is not j:                           # shot timebase: the rebased spec is what the painter gets
            extra.append(repr((json.dumps(lj["sb"], sort_keys=True),) + _badge_key(j)))
        elif j.get("sb"):
            extra.append(repr((signature(j["sb"], j["f0"] / j["fps"], j["f1"] / j["fps"]),) + _badge_key(j)))
        extra.append(json.dumps(sorted(SPEAKER_COLORS.items())))
        if lj is not j:
            extra.append("timebase=shot")
        enc = dict(ENCODER, crf=CRF[0], preset=os.environ.get("COPYCAT_PRESET", "faster"))
        for i0, i1 in chunk_ranges(shot, n):
            fj = dict(j, i0=i0, i1=i1, enc=enc)
            fj["key"] = RC.segment_key(dict(lj, i0=i0, i1=i1, enc=enc), extra)
            fj["frames"] = i1 - i0
            fj["cost"] = (i1 - i0) * shot_cost(shot)
            fj["label"] = shot["id"] + (f"[{i0}:{i1}]" if (i0, i1) != (0, n) else "")
            out.append(fj)
    return out


def _farm_worker(job):
    """render_farm worker: one chunk of one shot into job["out"], then the frame-integrity checks on what was written."""
    if job.get("threads") is None:
        job["threads"] = 2
    render_segment(job)
    from .frame_qa import segment_findings
    f = segment_findings(job["out"], job["f0"], job["i0"], job["total"], job.get("fade_in", FADE_IN_F), job.get("fade_out", FADE_OUT_F))
    return {"warnings": [", ".join(f"{k}={v}" for k, v in x.items()) for x in f[:20]]}


def ffmpeg_threads_for(workers):
    """x264 threads per segment encoder: the encoders use ~10 % of a core each at our frame rates, so 1-2 is enough."""
    from .render_farm import cpu_budget
    return max(1, min(2, cpu_budget() // max(1, workers)))


def concat(paths, out):
    lst = Path(str(out) + ".txt")
    with open(lst, "w") as fh:
        for p in paths:
            fh.write(f"file '{Path(p).resolve()}'\n")
    tmp = Path(out).with_suffix(".tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(tmp)], check=True)
    os.replace(tmp, out)
    return out


def render_project(pid, edit_path=None, preview=False, shots=None, rng=None, workers="auto", captions=True, report_extra=None):
    """Render the picture from cached / new shot segments (content-addressed, resumable, parallel).  -> (picture, speed, edit, ok)."""
    from . import render_farm as RF
    t_all = time.time()
    edit = json.load(open(find_edit(pid, edit_path)))
    fps = edit.get("fps", 30)
    W, H = (960, 540) if preview else (edit.get("width", 1920), edit.get("height", 1080))
    base = ROOT / f"build/copycat/{pid}/video"
    store = RF.SegmentStore(base / "seg")
    apply_franchise(pid)
    vault = load_vault_index(pid)
    jobs, total = build_jobs(edit, W, H, store.dir, vault, set(shots) if shots else None, rng, captions)
    t_key = time.time()
    fjobs = segment_jobs(jobs)
    t_key = time.time() - t_key
    others = 0
    try:
        from .renders import rendering
        others = len([p for p in rendering() if p != pid])
    except Exception:                                                  # noqa: BLE001
        pass
    w = workers
    if w not in (None, "auto", 0):
        w = int(w)
    nw = RF.auto_workers(len(fjobs), others=others) if w in (None, "auto", 0) else w
    for fj in fjobs:
        fj["threads"] = ffmpeg_threads_for(nw)
    label = f"render {pid}" + (" preview" if preview else "")
    rep = RF.run(fjobs, _farm_worker, store, workers=nw, label=label, fps=fps, others=others)
    partial = bool(shots or rng)
    name = "picture" + ("_partial" if partial else "") + ("_preview" if preview else "") + ("" if captions else "_nocap") + ".mp4"
    picture = base / name
    t_cat = time.time()
    concat([store.path(fj["key"]) for fj in fjobs], picture)
    nfr = count_frames(picture)
    t_cat = time.time() - t_cat
    want = sum(fj["frames"] for fj in fjobs)
    ok = nfr == want
    from .frame_qa import boundary_findings
    pos, bounds = 0, []
    for fj in fjobs:                                                    # chunk boundaries inside a shot, as picture frame indexes
        if fj["i0"] > 0:
            bounds.append(pos)
        pos += fj["frames"]
    bq = boundary_findings(picture, bounds, fps) if ok else []
    for x in bq:
        print(f"[compositor] QA WARNING chunk boundary discontinuity: {x}", flush=True)
        rep.setdefault("qa_warnings", []).append(dict(segment="boundary", finding=str(x)))
    rep["chunk_boundaries_checked"] = len(bounds)
    print(f"[compositor] {picture.relative_to(ROOT)} frames={nfr} expected={want} {'OK' if ok else 'MISMATCH'}", flush=True)
    manifest = dict(project=pid, picture=str(picture.relative_to(ROOT)), W=W, H=H, fps=fps, captions=captions, preview=preview,
                    partial=partial, frames=nfr, expected=want, ok=ok, created=time.time(),
                    segments=[dict(label=fj["label"], shot=fj["shot"]["id"], i0=fj["i0"], i1=fj["i1"], key=fj["key"]) for fj in fjobs])
    mname = base / (name.replace(".mp4", "") + "_manifest.json")
    if mname.exists():                                                  # keep one generation back (gc keeps its segments)
        os.replace(mname, mname.with_suffix(".prev.json"))
    tmpm = mname.with_suffix(".json.tmp")
    tmpm.write_text(json.dumps(manifest, indent=1))
    os.replace(tmpm, mname)
    el = time.time() - t_all
    rep.update(project=pid, picture=manifest["picture"], frames=nfr, ok=ok, total_seconds=round(el, 2), key_seconds=round(t_key, 2),
               concat_seconds=round(t_cat, 2), video_seconds=round(nfr / fps, 2), W=W, H=H, preview=preview)
    rep.pop("job_seconds", None)
    if report_extra:
        rep.update(report_extra)
    (base / (name.replace(".mp4", "") + "_render_report.json")).write_text(json.dumps(rep, indent=1))
    speed = (rep["rendered_frames"] / fps / rep["seconds"]) if rep["rendered_frames"] and rep["seconds"] else float("nan")
    print(f"[compositor] {nfr / fps:.1f}s of video: {rep['rendered']} segments rendered ({rep['rendered_frames']} fr), "
          f"{rep['reused']} reused ({rep['reused_frames']} fr), {el:.1f}s total", flush=True)
    return picture, speed, edit, ok


def gc_segments(pid, keep_generations=True):
    """Delete cached segments no current (or previous) manifest of the project refers to.  -> bytes freed."""
    from .render_farm import SegmentStore
    base = ROOT / f"build/copycat/{pid}/video"
    keep = set()
    for m in base.glob("*_manifest*.json"):
        if not keep_generations and ".prev." in m.name:
            continue
        try:
            keep |= {s["key"] for s in json.loads(m.read_text())["segments"]}
        except (OSError, ValueError, KeyError):
            pass
    return SegmentStore(base / "seg").gc(keep, min_age_s=60)


def render_project_legacy(pid, edit_path=None, preview=False, shots=None, rng=None, workers=4, captions=True):
    """The pre-2026-12 driver (mtime cache keys, markers written at the end).  ``--legacy`` only: kept as a fallback."""
    edit = json.load(open(find_edit(pid, edit_path)))
    fps = edit.get("fps", 30)
    W, H = (960, 540) if preview else (edit.get("width", 1920), edit.get("height", 1080))
    base = ROOT / f"build/copycat/{pid}/video"
    segdir = base / (("segments_preview" if preview else "segments") + ("" if captions else "_nocap"))
    segdir.mkdir(parents=True, exist_ok=True)
    apply_franchise(pid)
    vault = load_vault_index(pid)
    jobs, total = build_jobs(edit, W, H, segdir, vault, set(shots) if shots else None, rng, captions)
    todo = []
    for j in jobs:
        hsh = shot_hash(j)
        marker = Path(j["out"]).with_suffix(".hash")
        j["hash"], j["marker"] = hsh, marker
        if Path(j["out"]).exists() and marker.exists() and marker.read_text() == hsh:
            continue
        todo.append(j)
    frames_todo = sum(j["f1"] - j["f0"] for j in todo)
    print(f"[compositor] {len(jobs)} shots, {len(todo)} to render ({frames_todo} frames) at {W}x{H}", flush=True)
    t0 = time.time()
    per_ffmpeg = 2 if workers >= 4 else 4
    for j in todo:
        j["threads"] = per_ffmpeg
    todo.sort(key=lambda j: -(j["f1"] - j["f0"]))
    if todo:
        with mp.get_context("fork").Pool(min(workers, len(todo))) as pool:
            done = 0
            for sid, n, dt in pool.imap_unordered(render_segment, todo):
                done += n
                el = time.time() - t0
                print(f"  {sid}: {n} fr in {dt:.1f}s ({n / dt:.1f} fps) | total {done}/{frames_todo} "
                      f"-> {done / fps / el:.2f}x realtime", flush=True)
    for j in todo:
        j["marker"].write_text(j["hash"])
    el = time.time() - t0
    speed = frames_todo / fps / el if todo and el > 0 else float("nan")
    if todo:
        print(f"[compositor] rendered {frames_todo / fps:.1f}s of video in {el:.1f}s = {speed:.2f}x realtime", flush=True)
    # concat
    partial = bool(shots or rng)
    name = "picture" + ("_partial" if partial else "") + ("_preview" if preview else "") + ("" if captions else "_nocap") + ".mp4"
    picture = base / name
    lst = base / (name + ".txt")
    with open(lst, "w") as fh:
        for j in jobs:
            fh.write(f"file '{Path(j['out']).resolve()}'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(picture)], check=True)
    nfr = count_frames(picture)
    want = sum(j["f1"] - j["f0"] for j in jobs)
    print(f"[compositor] {picture} frames={nfr} expected={want} {'OK' if nfr == want else 'MISMATCH'}", flush=True)
    return picture, speed, edit, nfr == want


def count_frames(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return int(r.stdout.strip().split(",")[0])


MUX_LIMITER = "volume=-0.5dB,alimiter=limit=0.79:attack=1:release=40:level=disabled"


def mux_audio_filter(pid):
    """Audio filter of the final mux.  Projects whose script has "beast" or "registers" (Part 2 onwards) get a peak limiter before the
    AAC encode (the encode overshot true peak on some Part 2 segments); older projects keep the plain -0.5 dB."""
    try:
        sc = json.loads((ROOT / f"copycat/projects/{pid}/script.json").read_text())
    except (OSError, ValueError):
        return "volume=-0.5dB"
    return MUX_LIMITER if (sc.get("beast") or sc.get("registers")) else "volume=-0.5dB"


def mux(pid, picture, fps=30, captions=True):
    audio = ROOT / f"build/copycat/{pid}/audio/master.wav"
    if not audio.exists():
        raise FileNotFoundError(audio)
    out = ROOT / f"releases/copycat/{pid}/{'master' if captions else 'master_nocaptions'}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    ad, vd = probe_duration(audio), probe_duration(picture)
    frame = 1.0 / fps
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(picture), "-i", str(audio)]
    if vd > ad + frame:
        cmd += ["-t", f"{ad:.4f}", "-c:v", "copy"]                      # trim picture to audio
    elif vd < ad - frame:
        cmd += ["-vf", f"tpad=stop_mode=clone:stop_duration={ad - vd + frame:.4f},format=yuv420p",
                "-t", f"{ad:.4f}", "-c:v", "libx264", "-crf", "17", "-preset", "medium",
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    else:
        cmd += ["-c:v", "copy"]
    tmp = out.with_name(out.stem + ".tmp" + out.suffix)                 # never write onto an existing (possibly accepted) master
    cmd += ["-map", "0:v:0", "-map", "1:a:0", "-af", mux_audio_filter(pid), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(tmp)]
    try:
        subprocess.run(cmd, check=True)
        os.replace(tmp, out)
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
    print(f"[compositor] muxed {out}  video={vd:.3f}s audio={ad:.3f}s", flush=True)
    return out


def srt_time(t):
    ms = int(round(float(t) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_srt(pid, edit):
    """releases/.../captions.srt from edit.json captions (canon text; [SPEAKER] prefix for character lines)."""
    out = ROOT / f"releases/copycat/{pid}/captions.srt"
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for c in edit.get("captions") or []:
        sp = (c.get("speaker") or "NARRATOR").upper()
        txt = " ".join(str(c["text"]).split())
        rows.append((float(c["start"]), float(c["end"]), txt if sp == "NARRATOR" else f"[{sp.replace('_', ' ')}] {txt}"))
    with open(out, "w", encoding="utf-8") as fh:
        for i, (a, b, t) in enumerate(rows, 1):
            fh.write(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n\n")
    print(f"[compositor] wrote {out} ({len(rows)} cues)", flush=True)
    return out


# --------------------------------------------------------------------------- fixture
def make_fixture():
    """Synthetic 45 s programme exercising every layout / camera / vfx / transition / treatment."""
    fx = ROOT / "build/copycat/_cfx"
    (fx / "assets").mkdir(parents=True, exist_ok=True)
    (fx / "audio").mkdir(parents=True, exist_ok=True)

    def paint(name, w, h, seed, pal, face=True):
        rng = np.random.default_rng(seed)
        yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
        top, mid, bot = [np.array(c, np.float32) for c in pal]
        t = yy ** 1.2
        img = np.zeros((h, w, 3), np.float32)
        for c in range(3):
            img[..., c] = (top[c] * (1 - t) + mid[c] * t) * np.ones((1, w), np.float32)
        glow = np.exp(-(((xx - 0.7) / 0.25) ** 2 + ((yy - 0.35) / 0.25) ** 2))
        img += glow[..., None] * np.array([120, 70, 40], np.float32)
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im, "RGBA")
        for k in range(3):                                   # mountain ridges
            pts = [(0, h)]
            for xi in range(0, w + w // 12, max(w // 12, 1)):
                pts.append((xi, h * (0.55 + 0.08 * k) - rng.uniform(0, h * 0.14)))
            pts.append((w, h))
            c = tuple(int(v) for v in np.array(bot) * (0.5 + 0.25 * k)) + (255,)
            d.polygon(pts, fill=c)
        for _ in range(80):                                  # fine line-art detail
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            d.line([(x, y), (x + rng.uniform(-60, 60), y + rng.uniform(-60, 60))], fill=(255, 255, 255, 40), width=1)
        if face:                                             # stylised character bust
            cx, cy, s = w * 0.42, h * 0.46, h * 0.20
            d.polygon([(cx - s * 1.5, h), (cx - s * 0.8, cy + s * 1.0), (cx + s * 0.8, cy + s * 1.0), (cx + s * 1.5, h)],
                      fill=(26, 30, 48, 255))
            d.ellipse([cx - s * 0.62, cy - s * 0.78, cx + s * 0.62, cy + s * 0.78], fill=(238, 200, 170, 255))
            d.polygon([(cx - s * 0.75, cy - s * 0.2), (cx - s * 0.5, cy - s * 1.3), (cx - s * 0.1, cy - s * 0.7),
                       (cx + s * 0.2, cy - s * 1.5), (cx + s * 0.4, cy - s * 0.7), (cx + s * 0.8, cy - s * 1.1),
                       (cx + s * 0.72, cy - s * 0.1)], fill=(24, 22, 28, 255))
            for ex in (-0.26, 0.26):
                d.ellipse([cx + ex * s - s * 0.13, cy - s * 0.02, cx + ex * s + s * 0.13, cy + s * 0.2], fill=(255, 255, 255, 255))
                d.ellipse([cx + ex * s - s * 0.07, cy + s * 0.0, cx + ex * s + s * 0.07, cy + s * 0.18], fill=(40, 120, 70, 255))
            d.arc([cx - s * 0.2, cy + s * 0.3, cx + s * 0.2, cy + s * 0.5], 20, 160, fill=(120, 60, 60, 255), width=2)
        arr = np.asarray(im).astype(np.float32) + rng.normal(0, 3, (h, w, 1)).astype(np.float32)
        p = fx / "assets" / f"{name}.jpg"
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(p, quality=93)
        return str(p.relative_to(ROOT))

    pals = [((30, 40, 90), (140, 70, 80), (22, 26, 40)), ((20, 70, 60), (180, 120, 60), (16, 30, 28)),
            ((70, 20, 40), (200, 90, 60), (30, 14, 20)), ((15, 25, 60), (60, 110, 150), (12, 18, 36))]
    A = paint("landA", 1920, 1080, 1, pals[0])
    B = paint("landB", 2400, 1350, 2, pals[1])
    C = paint("fourthree", 1600, 1200, 3, pals[2])
    P = paint("portrait", 900, 1350, 4, pals[3])
    U = paint("ultrawide", 2400, 1000, 5, pals[0], face=False)
    S = paint("small", 800, 450, 6, pals[1])
    vault = {"domain": "anime_black_clover", "assets": []}
    shots_def = [
        ("card", None, None, 0, 3.5, dict()),
        ("still", A, "fill", 3.5, 7.0, dict(camera="slow_push_in", vfx=["embers"], transition_in="dissolve", focus=[0.42, 0.45])),
        ("still", B, "fill", 7.0, 10.0, dict(camera="pan_lr", vfx=["dust"], transition_in="whip", focus=[0.5, 0.5])),
        ("still", C, "depth_frame", 10.0, 12.5, dict(camera="slow_pull_out", vfx=["red_glow"], accent="crimson")),
        ("still", B, "fill", 12.5, 15.5, dict(camera="impact_punch_zoom", vfx=["speed_lines", "impact_flash", "embers"], transition_in="flash", focus=[0.35, 0.45])),
        ("still", P, "depth_frame", 15.5, 19.0, dict(camera="pan_rl", vfx=["embers", "dust"], accent="emerald")),
        ("still", A, "fill", 19.0, 22.0, dict(camera="slow_push_in", treatment="manga_motion", accent="crimson", vfx=["wind_streaks"], focus=[0.42, 0.45])),
        ("still", U, "fill", 22.0, 25.0, dict(camera="drift_up", vfx=["wind_streaks", "dust"], transition_in="whip")),
        ("still", S, "fill", 25.0, 27.5, dict(camera="slow_pull_out", vfx=["red_glow", "embers"])),
        ("still", P, "fill", 27.5, 31.0, dict(camera="impact_punch_zoom", treatment="manga_motion", accent="gold", vfx=["speed_lines"], transition_in="flash", focus=[0.42, 0.4])),
        ("still", C, "fill", 31.0, 34.0, dict(camera="pan_lr", vfx=["embers"], transition_in="dissolve")),
        ("still", U, "depth_frame", 34.0, 38.0, dict(camera="drift_up", accent="gold", vfx=["dust", "red_glow"])),
        ("still", A, "fill", 38.0, 45.0, dict(camera="slow_push_in", vfx=["embers", "dust"], transition_in="dissolve", focus=[0.42, 0.45])),
    ]
    shots = []
    for k, (typ, path, lay, a, b, kw) in enumerate(shots_def, 1):
        s = dict(id=f"s{k:03d}", start=a, end=b, type=typ, asset_id=None, asset_path=path, layout=lay or "fill",
                 focus=[0.5, 0.4], camera="slow_push_in", vfx=[], transition_in="cut", treatment="anime", accent=None,
                 beat_id=None, speaker=None, chapter="ch1", card=None)
        s.update(kw)
        if typ == "card":
            s["asset_path"] = None
            s["card"] = {"numeral": "I", "title": "The Boy Without Magic"}
            s["layout"] = None
        else:
            aid = f"fx_{k:03d}"
            s["asset_id"] = aid
            vault["assets"].append({"id": aid, "path": path, "domain": "anime_black_clover", "source": "local"})
        shots.append(s)
    caps = [
        dict(start=3.7, end=6.8, text="In a village at the edge of the kingdom, a boy was born with nothing.", speaker="NARRATOR"),
        dict(start=7.2, end=9.8, text="I will become the Wizard King!", speaker="ASTA"),
        dict(start=10.2, end=12.3, text="Magic is not everything, you fool.", speaker="LIEBE"),
        dict(start=12.8, end=15.2, text="Then watch me.", speaker="YUNO"),
        dict(start=15.7, end=18.8, text="Everyone fights with what they have. Nobody here is going to pity you, so stand up.", speaker="YAMI"),
        dict(start=19.2, end=21.8, text="The strongest are those who never stop.", speaker="JULIUS"),
        dict(start=22.2, end=24.8, text="Tch. This is the Black Bulls' hideout?", speaker="NOELLE"),
        dict(start=25.2, end=27.3, text="Nobody remembers the quiet ones, though they hold the line all the same.", speaker="NARRATOR"),
        dict(start=0.5, end=3.0, text="THIS CAPTION IS OVER A CARD AND MUST NOT SHOW", speaker="NARRATOR"),
        dict(start=38.2, end=44.0, text="And so the first chapter of a very long story came, quietly, to its end.", speaker="NARRATOR"),
    ]
    edit = dict(id="_cfx", width=1920, height=1080, fps=30, duration=45.0, shots=shots, captions=caps)
    (fx / "edit.json").write_text(json.dumps(edit, indent=1))
    (fx / "vault.json").write_text(json.dumps(vault, indent=1))
    # stand-in audio: tone bursts + noise bed, loudness-normalised
    import wave
    sr, dur = 48000, 45.0
    t = np.arange(int(sr * dur)) / sr
    rng = np.random.default_rng(7)
    sig = 0.05 * rng.normal(size=t.size) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.2 * t))
    env = (np.sin(2 * np.pi * 1.6 * t) > -0.3).astype(np.float32)
    sig += 0.25 * np.sin(2 * np.pi * (180 + 60 * np.sin(2 * np.pi * 0.35 * t)) * t) * env
    sig += 0.12 * np.sin(2 * np.pi * 440 * t) * (np.sin(2 * np.pi * 0.5 * t) > 0)
    st = np.stack([sig, np.roll(sig, 40)], 1)
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
    raw = fx / "audio" / "raw.wav"
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(raw), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    import re
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af",
                    f"volume={-14 - lufs:.2f}dB,alimiter=limit=0.85:level=disabled", "-ar", "48000",
                    str(fx / "audio" / "master.wav")], check=True)
    print("[compositor] fixture written to", fx)
    return fx


def plan_project(pid, edit_path=None, crf=17, mux_out=False):
    """`--plan`: validate everything a render needs (edit coverage, every asset / backdrop file, insert types, grid panels, the audio
    master) and estimate the render time, without rendering or writing anything.  Uses an in-memory mapper dry run when the project
    has no edit.json yet.  -> number of problems."""
    from . import inserts as I
    try:
        p = find_edit(pid, edit_path)
        edit, src = json.load(open(p)), str(p)
    except FileNotFoundError:
        from . import mapper
        edit, src = mapper.run(pid, False, write=False)[0], "mapper dry run (in memory)"
    apply_franchise(pid)
    vault = load_vault_index(pid)
    shots, fps = edit["shots"], edit.get("fps", 30)
    problems, kinds, ins_types = [], {}, {}
    t = 0.0
    for s in shots:
        if abs(s["start"] - t) > 1e-3:
            problems.append(f"{s['id']}: gap/overlap at {t:.3f}s (starts {s['start']:.3f})")
        t = s["end"]
        kinds[s.get("type")] = kinds.get(s.get("type"), 0) + 1
        try:
            if s.get("type") != "card":
                asset_abs(s, vault)
            if s.get("type") in ("clone_grid", "duo"):
                resolve_grid(s, vault)
            if s.get("type") == "insert":
                I.builder_for(s["insert"]["type"])
                ins_types[s["insert"]["type"]] = ins_types.get(s["insert"]["type"], 0) + 1
        except Exception as e:                                           # noqa: BLE001
            problems.append(f"{s['id']}: {e}")
    if abs(t - edit["duration"]) > 0.05:
        problems.append(f"shots end at {t:.2f}s but the edit duration is {edit['duration']:.2f}s")
    audio = ROOT / f"build/copycat/{pid}/audio/master.wav"
    if not audio.exists():
        problems.append(f"audio master missing: {audio}")
    else:
        ad = probe_duration(audio)
        if abs(ad - edit["duration"]) > 0.5:
            problems.append(f"audio {ad:.1f}s vs edit {edit['duration']:.1f}s")
    frames = int(round(edit["duration"] * fps))
    print(f"[compositor --plan] {pid}: edit from {src}")
    print(f"  {len(shots)} shots {kinds}  inserts {ins_types}  {edit['duration']:.1f}s = {frames} frames @ {fps} fps")
    print(f"  render: x264 crf {CRF[0]}, 4 workers ~ {frames / 30 / 0.55 / 60:.0f}-{frames / 30 / 0.3 / 60:.0f} min (0.3-0.55x realtime) | mux -> releases/copycat/{pid}/master.mp4")
    print(f"  {len(problems)} problem(s)" + ("" if not problems else ":"))
    for q in problems[:20]:
        print("   -", q)
    return len(problems)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.compositor")
    ap.add_argument("project_id")
    ap.add_argument("--edit")
    ap.add_argument("--range", nargs=2, type=float, metavar=("START", "END"))
    ap.add_argument("--shots")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--mux", action="store_true")
    ap.add_argument("--workers", default="auto", help="worker processes (default auto: CPU budget, shared with other renders, capped by memory)")
    ap.add_argument("--legacy", action="store_true", help="the pre-2026-12 driver (debugging / regression fallback only)")
    ap.add_argument("--gc", action="store_true", help="after the render, delete cached segments no current/previous manifest uses")
    ap.add_argument("--crf", type=int, default=17, help="x264 CRF of the picture segments (default 17)")
    ap.add_argument("--no-captions", action="store_true", help="render without burned-in captions (cached separately)")
    ap.add_argument("--make-fixture", action="store_true")
    ap.add_argument("--plan", action="store_true", help="validate the edit + files and estimate the render; render nothing, write nothing")
    a = ap.parse_args(argv)
    CRF[0] = int(a.crf)
    if a.plan:
        return 1 if plan_project(a.project_id, a.edit, a.crf, a.mux) else 0
    if a.make_fixture:
        make_fixture()
    if a.legacy:
        print("[compositor] LEGACY driver selected (--legacy): mtime cache keys, no resume, fixed workers", flush=True)
        picture, speed, edit, ok = render_project_legacy(a.project_id, a.edit, a.preview, a.shots.split(",") if a.shots else None,
                                                         a.range, 4 if a.workers == "auto" else int(a.workers), not a.no_captions)
    else:
        picture, speed, edit, ok = render_project(a.project_id, a.edit, a.preview,
                                                  a.shots.split(",") if a.shots else None, a.range, a.workers, not a.no_captions)
        if a.gc:
            print(f"[compositor] gc: freed {gc_segments(a.project_id) / 2**20:.0f} MiB of unused segments", flush=True)
    if not (a.preview or a.shots or a.range):
        write_srt(a.project_id, edit)
    if a.mux and ok:
        if a.preview or a.shots or a.range:
            print("[compositor] --mux needs a full-quality, full-length render; skipping", file=sys.stderr)
        else:
            mux(a.project_id, picture, edit.get("fps", 30), not a.no_captions)
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
