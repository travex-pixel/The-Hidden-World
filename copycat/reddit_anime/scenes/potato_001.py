"""POTATO ARC — episode potato-001 composition. Every visual beat is keyed to forced-aligned word times from the render manifest,
so re-voicing the episode re-times the picture automatically.

Design space 1080 x 1920. Staging: the room plate is MIRRORED for the dinner-table shots so the potato's plate is screen-right,
where the boy is already looking (his line snap-pans right onto it). The potato sits on the plate's own front dinner plate (its
baked plate covers the empty one, contact shadow under it). Characters sit behind the near tablecloth strip, which is re-drawn
over them (table occlusion). Close-ups use the room as a depth-of-field backdrop.
"""
from __future__ import annotations

import math
from functools import lru_cache

import cv2
import numpy as np

from copycat.reddit_anime import fx
from copycat.reddit_anime.episode import FPS
from copycat.reddit_anime.mouth import CLOSED, HALF, WIDE
from copycat.reddit_anime.render import Asset

PLATE_COVER = 1080 / 941           # dining_room / hero are 941 x 1672 -> cover 1080 x 1920
TABLE_EDGE = 1432                  # src row where the near tablecloth strip starts (just above the front dinner plate)
FRONT_PLATE = (571, 1528)          # front dinner plate centre in the MIRRORED plate (src px)
POT_PLATE = (628, 965)             # potato.png: centre of its baked plate
POT_BODY = (628, 700)              # potato.png: centre of the potato body
POT_ON_PLATE = 0.51                # potato px -> plate px so its plate covers the front plate
BOSS = dict(scale=0.78, at=(540, 820), anchor=POT_BODY)   # the potato "boss" framing (reveal == final card, for the loop)

WARM_DARK = (0.10, 0.03, 0.03)


class Context:
    def __init__(self, ep, man, A):
        self.ep, self.man, self.A = ep, man, A
        self.S = {s["id"]: s for s in man["shots"]}
        self.prod = ep.production
        self._cache = {}
        self.cuts = self.build_cuts()

    # --------------------------------------------------------------------------------- timing helpers
    def w(self, sid, i):
        """start time of word i (int) or of the first word starting with text i."""
        ws = self.S[sid]["words"]
        if isinstance(i, str):
            i = next(k for k, w in enumerate(ws) if w["w"].lower().strip("“”\"'").startswith(i.lower()))
        return ws[i]["start"]

    def we(self, sid, i):
        ws = self.S[sid]["words"]
        if isinstance(i, str):
            i = next(k for k, w in enumerate(ws) if w["w"].lower().startswith(i.lower()))
        return ws[i]["end"]

    def build_cuts(self):
        S, w = self.S, self.w
        c = [
            (0.0, "hook"),
            (w("s01", 7), "vs"),                    # word 7 = the SECOND "his" ("His opponent?")
            (w("s01", 9) - 0.03, "reveal"),
            (S["s02"]["start"], "boy_think"),
            (S["s03"]["start"], "boy_ask"),
            (S["s04"]["start"], "pot_table"),
            (S["s05"]["start"], "boy_close"),
            (S["s06"]["start"], "girl_close"),
            (S["s07"]["start"], "freeze"),
            (S["s08"]["start"], "dad_close"),
            (S["s09"]["start"], "panic"),
            (S["s10"]["start"], "pot_bite"),
            (w("s10", "And") - 0.05, "dad_listen"),
            (S["s11"]["start"], "peculiar"),
            (S["s12"]["start"], "dad_out"),
            (S["s13"]["start"], "phone"),
            (w("s13", "potatoes") + 0.15, "girl_react"),
            (S["s14"]["start"], "failed"),
            (w("s14", "Potato") - 0.03, "boss_card"),
        ]
        return [(round(t * FPS), name) for t, name in c]

    def shot_at(self, f):
        cur = self.cuts[0]
        nxt_t = None
        for i, (f0, name) in enumerate(self.cuts):
            if f >= f0:
                cur = (f0, name)
                nxt_t = self.cuts[i + 1][0] if i + 1 < len(self.cuts) else int(round(self.man["duration"] * FPS))
        return cur[1], cur[0] / FPS, nxt_t / FPS

    # --------------------------------------------------------------------------------- cached assets
    def plate(self, sigma=0.0, mirror=True, strip=False):
        k = ("plate", round(sigma, 1), mirror, strip)
        if k not in self._cache:
            p = self.A.plate_rgba.copy()
            if mirror:
                p = p[:, ::-1].copy()
            if sigma > 0.2:
                p[..., :3] = cv2.GaussianBlur(p[..., :3], (0, 0), sigma)
            if strip:
                rows = np.arange(p.shape[0], dtype=np.float32)
                p[..., 3] = np.clip((rows - TABLE_EDGE) / 3.0 + 0.5, 0, 1)[:, None]
            self._cache[k] = Asset(p, 1.0, decontaminate=False)
        return self._cache[k]

    def potato(self, sigma=0.0, bitten=False):
        k = ("pot", round(sigma, 1), bitten)
        if k not in self._cache:
            from copycat.reddit_anime.render import bite
            p = self.A.potato_rgba
            p = bite(p) if bitten else p.copy()
            if sigma > 0.2:
                pm = np.dstack([p[..., :3] * p[..., 3:4], p[..., 3:4]])
                pm = cv2.GaussianBlur(pm, (0, 0), sigma)
                p = np.dstack([pm[..., :3] / np.maximum(pm[..., 3:4], 1e-4), pm[..., 3]])
            self._cache[k] = Asset(np.clip(p, 0, 1).astype(np.float32), 1.0)
        return self._cache[k]

    def glow(self):
        """Red boss aura: the potato silhouette blurred wide."""
        k = ("glow",)
        if k not in self._cache:
            a = self.A.potato_rgba[..., 3].copy()
            a[int(a.shape[0] * 0.62):] *= 0.35
            g = cv2.GaussianBlur(a, (0, 0), 38)
            rgba = np.dstack([np.full(a.shape + (3,), 1.0, np.float32) * np.array([1.0, 0.25, 0.08], np.float32), np.clip(g * 1.6, 0, 1)])
            self._cache[k] = Asset(rgba.astype(np.float32), 1.0, decontaminate=False)
        return self._cache[k]

    def shadow(self):
        k = ("shadow",)
        if k not in self._cache:
            h, w = 200, 640
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            d = ((xx - w / 2) / (w * 0.46)) ** 2 + ((yy - h / 2) / (h * 0.40)) ** 2
            a = np.clip(1 - d, 0, 1) ** 1.6
            self._cache[k] = Asset(np.dstack([np.full((h, w, 3), 0.12, np.float32), a * 0.55]), 1.0, decontaminate=False)
        return self._cache[k]

    def girl_crop(self):
        return self.A.talk["girl_embarrassed"]


# ======================================================================================================= stage helpers

def draw_plate(cv, asset, Z, vc, dx=0.0, dy=0.0, alpha=1.0):
    asset.draw(cv, PLATE_COVER * Z, (540 + dx, 960 + dy), vc, alpha=alpha)


def plate_to_design(p, Z, vc, dx=0.0, dy=0.0):
    s = PLATE_COVER * Z
    return (540 + dx + (p[0] - vc[0]) * s, 960 + dy + (p[1] - vc[1]) * s)


def potato_on_table(cv, ctx, Z, vc, dx=0.0, dy=0.0, sigma=0.0, bitten=False):
    """The potato on the mirrored front dinner plate, in the plate's own perspective, with a contact shadow."""
    s = PLATE_COVER * Z * POT_ON_PLATE
    at = plate_to_design(FRONT_PLATE, Z, vc, dx, dy)
    sh = ctx.shadow()
    sh.draw(cv, s * 1.95, (at[0], at[1] + 18 * s), (320, 100), mode="multiply")
    ctx.potato(sigma, bitten).draw(cv, s, at, POT_PLATE)


def character(cv, asset, scale, face_at, face_src, t, breathe=0.007, period=3.4, torso_y=None, rot=0.0, phase=0.0):
    """Waist-up character: breathing (0.5-1 % scale) anchored at the lower torso, so the head moves, the belt line does not."""
    b = 1.0 + breathe * math.sin(2 * math.pi * (t / period + phase))
    ty = torso_y if torso_y is not None else face_src[1] + 620
    T = (face_src[0], ty)
    at_T = (face_at[0] + (T[0] - face_src[0]) * scale, face_at[1] + (T[1] - face_src[1]) * scale)
    asset.draw(cv, scale * b, at_T, T, rot=rot)


def boss_bg(cv, ctx, f, t, intensity=1.0, lines=True, aura=1.0):
    """Surreal boss arena: red-black radial gradient, rotating-free speed lines, warm aura behind the potato."""
    H, W = cv.H, cv.W
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = 540 * cv.r, 820 * cv.r
    d = np.sqrt(((xx - cx) / W) ** 2 + ((yy - cy) / H * 0.8) ** 2)
    k = np.clip(d / 0.75, 0, 1)[..., None]
    inner = np.array([0.55, 0.12, 0.05], np.float32) * intensity + np.array([0.08, 0.02, 0.02], np.float32) * (1 - intensity)
    cv.img[:] = inner * (1 - k) + np.array([0.04, 0.01, 0.015], np.float32) * k
    if lines:
        fx.speed_lines(cv, f, center=(540, 820), inner=470, count=64, color=(0.02, 0.0, 0.0), alpha=0.55 * intensity, width=(4, 18), sd=7, hold=2)
        fx.speed_lines(cv, f + 1, center=(540, 820), inner=520, count=26, color=(1.0, 0.55, 0.25), alpha=0.32 * intensity, width=(2, 7), sd=9, hold=2, mode="add")
    if aura > 0:
        b = 1.0 + 0.025 * math.sin(2 * math.pi * t / 1.6)
        ctx.glow().draw(cv, BOSS["scale"] * 1.06 * b, BOSS["at"], BOSS["anchor"], alpha=0.75 * aura, mode="add")


def boss_potato(cv, ctx, t, bitten=False, extra=1.0, dx=0.0, dy=0.0):
    b = 1.0 + 0.006 * math.sin(2 * math.pi * t / 2.2)                # boss idle: a slow, smug breath
    ctx.potato(0.0, bitten).draw(cv, BOSS["scale"] * b * extra, (BOSS["at"][0] + dx, BOSS["at"][1] + dy), BOSS["anchor"])


def room_bg(cv, ctx, Z, vc, sigma, dx=0.0, dy=0.0, dim=0.0, mirror=True):
    draw_plate(cv, ctx.plate(sigma, mirror), Z, vc, dx, dy)
    if dim:
        cv.img *= (1 - dim)


# ======================================================================================================= shots

TABLE = dict(Z=1.5, vc=(314.0, 1115.0))       # mirrored plate view for the boy at the table


def table_shot(cv, ctx, f, t, t0, t1, pose, talking, rest, face_at=(470, 820), scale=1.12, push=0.03, freeze=False, dx=0.0,
               pot_sigma=5.0):
    u = (t - t0) / max(t1 - t0, 1e-3)
    e = fx.ease_io(u) if not freeze else 0.0
    Z = TABLE["Z"] * (1 + push * 0.5 * e)
    vc = TABLE["vc"]
    room_bg(cv, ctx, Z, vc, 3.2, dx=dx)
    ts = ctx.A.talk[pose]
    asset = ts.asset(f, rest=rest, talking=talking) if not freeze else ts.states[rest]
    sc = scale * (1 + push * e)
    character(cv, asset, sc, (face_at[0] + dx * 1.25, face_at[1]), (560, 390), t if not freeze else t0, breathe=0.0 if freeze else 0.007,
              torso_y=1010)
    draw_plate(cv, ctx.plate(1.2, True, strip=True), Z, vc, dx=dx * 0.9)
    potato_on_table(cv, ctx, Z, vc, dx=dx * 0.9, sigma=pot_sigma)
    fx.vignette(cv, 0.28)


def shot_hook(cv, ctx, f, t, t0, t1):
    """Frame 0: key art already fully lit (no black first frame), hook slammed in, label on. Smash-in then a slow push to the
    potato under the narration."""
    A = ctx.A
    k = f / 6.0
    smash = 1.0 + 0.10 * (1 - fx.ease_out(min(1.0, k)))
    push = 1.0 + 0.07 * fx.ease_io((t - 0.2) / max(t1 - 0.2, 0.1))
    z = smash * push
    sx, sy, _ = fx.shake(t, 0.0, 0.17, 10, sd=1)
    # zoom about a point between the boy and the potato, drifting the frame slightly down toward the potato
    A.hero.draw(cv, PLATE_COVER * z, (540 + sx, 960 + sy + (1 - 1 / z) * 260), (470.5, 836))
    fx.vignette(cv, 0.30)
    lab = fx.pill("r/tifu  •  dramatized", 42, bg=(16, 12, 14, 215))
    cv.draw(lab, at=(540, 96), anchor=(lab.w / 2, lab.h / 2))
    # hook: two lines over mum's hands / dad's arms (faces stay clear)
    a = 1.0
    if t > t1 - 0.12:
        a = max(0.0, (t1 - t) / 0.12)
    fx.slab(cv, "REDDIT’S WORST", 116, (540, 640), t + 0.06, 0.0, fill=(255, 205, 60), stroke_w=10, italic=-0.08, alpha=a, slam=False)
    fx.slab(cv, "FIRST IMPRESSION?", 116, (540, 762), t + 0.03, 0.0, fill=(247, 242, 232), stroke_w=10, italic=-0.08, alpha=a, slam=False)
    fx.flash(cv, 0.18 * max(0.0, 1 - f / 3))                            # bright pop on the first frames, never a blank frame


def shot_vs(cv, ctx, f, t, t0, t1):
    """'His opponent?' -> fighting-game VS split: him (top-left) vs a black '???' silhouette (bottom-right)."""
    A = ctx.A
    u = (t - t0) * FPS
    W, H, r = cv.W, cv.H, cv.r
    # left panel
    L = fx.Canvas(W, H)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = (yy / H)[..., None]
    L.img[:] = np.array([0.10, 0.36, 0.70], np.float32) * (1 - g) + np.array([0.03, 0.10, 0.28], np.float32) * g
    fx.speed_lines(L, f, center=(330, 600), inner=330, count=50, color=(0.75, 0.9, 1.0), alpha=0.5, width=(2, 9), sd=3, hold=2)
    slide = (1 - fx.ease_out(u / 5)) * -500
    character(L, A.talk["boy_nervous"].states[CLOSED], 1.05, (330 + slide, 610), (560, 390), t, breathe=0.0, torso_y=1010)
    # right panel
    R = fx.Canvas(W, H)
    R.img[:] = np.array([0.30, 0.03, 0.03], np.float32) * (1 - g) + np.array([0.08, 0.0, 0.01], np.float32) * g
    fx.speed_lines(R, f, center=(760, 1010), inner=360, count=50, color=(1.0, 0.35, 0.2), alpha=0.45, width=(2, 9), sd=4, hold=2)
    slide2 = (1 - fx.ease_out(u / 5)) * 520
    A.silhouette.draw(R, 0.66, (760 + slide2, 1010), POT_BODY)
    fx.slab(R, "???", 150, (760 + slide2, 1010), t, t0 + 0.12, fill=(255, 70, 60), stroke_w=9)
    # diagonal split
    line = lambda x: 1050 * r - (x / W) * 560 * r
    m = (yy < line(xx)).astype(np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 0.8)[..., None]
    cv.img[:] = L.img * m + R.img * (1 - m)
    # white divider
    d = np.abs(yy - line(xx)) < 7 * r
    cv.img[d] = 0.98
    fx.slab(cv, "VS", 230, (540, 770), t, t0 + 0.13, fill=(255, 214, 64), stroke=(20, 6, 6), stroke_w=13, italic=-0.12, settle=0.14)
    tag = fx.pill("THE BOYFRIEND", 40, bg=(10, 30, 70, 225))
    cv.draw(tag, at=(60, 210), anchor=(0, tag.h / 2), alpha=min(1, u / 4))
    fx.flash(cv, 0.6 * max(0.0, 1 - u / 3))


def shot_reveal(cv, ctx, f, t, t0, t1, nameplate=True):
    u = (t - t0) * FPS
    boss_bg(cv, ctx, f, t)
    sx, sy, rot = fx.shake(t, t0, 0.2, 18, sd=2)
    boss_potato(cv, ctx, t, dx=sx, dy=sy, extra=1.0 + 0.06 * (1 - fx.ease_out(u / 6)))
    fx.vignette(cv, 0.35)
    if nameplate:
        fx.slab(cv, "FINAL BOSS", 64, (540, 150), t, t0 + 0.05, fill=(255, 120, 80), stroke_w=6, tracking=0.12, fname="bebas")
        fx.slab(cv, "THE POTATO", 150, (540, 250), t, t0 + 0.02, fill=(255, 214, 64), stroke_w=11, italic=-0.08)
    if u < 1:
        fx.impact_frame(cv, "invert")
    elif u < 3:
        fx.flash(cv, 0.55 * (1 - (u - 1) / 2))


def shot_boy_think(cv, ctx, f, t, t0, t1):
    table_shot(cv, ctx, f, t, t0, t1, "boy_nervous", talking=False, rest=CLOSED)
    k = min(1.0, (t - t0 - 0.15) / 0.25)
    if k > 0:
        fx.confidence_meter(cv, 1.0, at=(60 - (1 - fx.ease_out(k)) * 700, 200), alpha=1.0)
    # a confident little sparkle by his eye on "love me"
    ts = ctx.w("s02", "love")
    if t >= ts:
        fx.slab(cv, "✦", 90, (700, 610), t, ts, fill=(255, 236, 150), stroke_w=4, shadow=0.2)


def shot_boy_ask(cv, ctx, f, t, t0, t1):
    tw = ctx.we("s03", "this") - 0.05
    k = max(0.0, (t - tw) / max(t1 - tw, 1e-3))                # snap-pan out to the right on "this?"
    dx = -900 * fx.ease_io(k) ** 2
    table_shot(cv, ctx, f, t, t0, t1, "boy_nervous", talking=True, rest=CLOSED, dx=dx)
    fx.confidence_meter(cv, 1.0, at=(60 + dx, 200))
    if k > 0:
        fx.motion_blur_x(cv, 160 * k)
        fx.streaks(cv, f, k, sd=5)


def shot_pot_table(cv, ctx, f, t, t0, t1):
    """Potato insert: low and close over the table, the potato on HIS front plate (same plate as the table shots), the room
    soft behind it; mum speaks off-screen (caption label). Arrives from the right = the end of the s03 snap-pan."""
    u = (t - t0) * FPS
    Z = 1.55 * (1 + 0.035 * fx.ease_io((t - t0) / max(t1 - t0, 0.1)))
    vc = (FRONT_PLATE[0], 1672 - 960 / (PLATE_COVER * Z))         # lowest view that still covers the frame
    land = 1 - fx.ease_out(u / 7)
    dx = 520 * land
    room_bg(cv, ctx, Z, vc, 3.0, dx=dx)
    potato_on_table(cv, ctx, Z, vc, dx=dx)
    fx.vignette(cv, 0.32)
    if land > 0.02:
        fx.motion_blur_x(cv, 140 * land)
        fx.streaks(cv, f, land, sd=6)


def shot_boy_close(cv, ctx, f, t, t0, t1):
    """'A po-ta-to? Never encountered one.' Tight close-up; a punch-in on each syllable of po-ta-to."""
    s0, s1 = ctx.w("s05", 1), ctx.we("s05", 1)
    punch = 0.0
    for i in range(3):
        ts = s0 + (s1 - s0) * i / 3
        u = (t - ts) * FPS
        if 0 <= u < 8:
            punch = max(punch, (u / 2 if u < 2 else 1 - (u - 2) / 6) * (0.035 + 0.015 * i))
    drift = 0.03 * fx.ease_io((t - t0) / max(t1 - t0, 0.1))
    room_bg(cv, ctx, 2.3, (300.0, 560.0), 6.0, dim=0.06)
    sc = 1.75 * (1 + drift + punch)
    character(cv, ctx.A.talk["boy_nervous"].asset(f, rest=CLOSED), sc, (540, 860), (560, 400), t, breathe=0.006, torso_y=900)
    fx.vignette(cv, 0.3)
    q = ctx.we("s05", 1)
    if t >= q:
        fx.slab(cv, "?", 170, (865, 420), t, q, fill=(255, 214, 64), stroke_w=9, rot=12)


def shot_girl_close(cv, ctx, f, t, t0, t1):
    """Girl close-up: tremble while she pleads, then the silence holds; gloom lines drop on 'joking'."""
    S = ctx.S["s06"]
    speaking = S["audio_start"] <= t <= S["audio_end"]
    jx = jy = 0.0
    if speaking:
        rg = np.random.default_rng(f // 2)
        jx, jy = rg.uniform(-1.6, 1.6, 2)
    room_bg(cv, ctx, 2.1, (640.0, 640.0), 6.0, mirror=False)
    drift = 0.025 * fx.ease_io((t - t0) / max(t1 - t0, 0.1))
    character(cv, ctx.A.talk["girl_embarrassed"].asset(f, rest=CLOSED), 1.62 * (1 + drift), (560 + jx, 860 + jy), (540, 600), t,
              breathe=0.008, period=2.6, torso_y=1150)
    tj = ctx.w("s06", "joking")
    if t >= tj:
        k = fx.ease_out((t - tj) / 0.35)
        gl = fx.gloom_lines()
        cv.draw(gl, scale=1.0, at=(600, 140 - (1 - k) * 120), anchor=(gl.w / 2, 0), alpha=k * 0.95)
    fx.vignette(cv, 0.28, color=(0.04, 0.03, 0.08))


def shot_freeze(cv, ctx, f, t, t0, t1):
    """Record-scratch freeze: the boy frozen mid-table, desaturated; confidence drains 100 % -> 4 % on 'He doubled down.'"""
    table_shot(cv, ctx, f, t, t0, t1, "boy_nervous", talking=False, rest=HALF, freeze=True)
    fx.freeze_grade(cv, 0.92)
    fx.vignette(cv, 0.4, color=(0.02, 0.02, 0.02))
    td = ctx.w("s07", 3)
    k = fx.ease_io((t - td) / 0.55) if t >= td else 0.0
    v = 1.0 - 0.96 * k
    fx.confidence_meter(cv, v, at=(60, 200), warn=k >= 1.0, frame=f)
    if t >= td + 0.5:
        fx.slab(cv, "CRITICAL", 74, (250, 395), t, td + 0.5, fill=(255, 70, 60), stroke_w=6, fname="bebas", tracking=0.1, rot=-4)
    u = (t - t0) * FPS
    if u < 2:
        fx.flash(cv, 0.8 * (1 - u / 2))


def dad_shot(cv, ctx, f, t, sc, talking, face_at=(540, 760), dx=0.0, dy=0.0, red=0.0, rot=0.0):
    room_bg(cv, ctx, 2.0, (470.0, 440.0), 5.0, dim=0.25 + red * 0.1, mirror=False)
    if red > 0:
        fx.tint(cv, (1.0, 0.35, 0.28), red)
    character(cv, ctx.A.talk["dad_angry"].asset(f, rest=CLOSED, talking=talking), sc, (face_at[0] + dx, face_at[1] + dy), (505, 315), t,
              breathe=0.006, period=3.0, torso_y=820, rot=rot)


def shot_dad_close(cv, ctx, f, t, t0, t1):
    push = 1 + 0.07 * fx.ease_io((t - t0) / max(t1 - t0, 0.1))
    dad_shot(cv, ctx, f, t, 1.5 * push, talking=True)
    fx.vignette(cv, 0.55, color=(0.03, 0.0, 0.0), power=1.8)
    ta = ctx.w("s08", "potato")
    if t >= ta:
        k = (t - ta) * FPS
        sc = 1.0 + 0.25 * max(0.0, 1 - k / 5) * math.sin(k * 1.3)
        cv.draw(fx.anger_mark(), scale=sc, at=(735, 430), anchor=(85, 85))


def shot_panic(cv, ctx, f, t, t0, t1):
    """Pose snap with 2-frame anticipation and a short recoil; speed lines frame the face without crossing it."""
    u = (t - t0) * FPS
    if u < 2:
        snap, dy = 0.965, 14.0
    elif u < 4:
        snap, dy = 1.05, -10.0
    else:
        k = min(1.0, (u - 4) / 6)
        snap, dy = 1.05 - 0.05 * fx.ease_out(k), -10 * (1 - fx.ease_out(k))
    H = cv.H
    g = (np.arange(H, dtype=np.float32) / H)[:, None, None]
    cv.img[:] = np.array([0.98, 0.93, 0.80], np.float32) * (1 - g) + np.array([0.62, 0.78, 0.98], np.float32) * g
    fx.speed_lines(cv, f, center=(540, 760), inner=560, count=80, color=(0.08, 0.1, 0.22), alpha=0.75, width=(3, 14), sd=11, hold=2)
    character(cv, ctx.A.talk["boy_panic"].asset(f, rest=WIDE), 1.32 * snap, (540, 800 + dy), (530, 430), t, breathe=0.0, torso_y=900)
    for i, (x0, y0, vx) in enumerate([(300, 520, -260), (790, 470, 300)]):
        k = (u - 3 - i * 2) / 14
        if 0 <= k <= 1:
            cv.draw(fx.sweat_drop(110), scale=1.0, at=(x0 + vx * k, y0 - 160 * k + 260 * k * k), anchor=(34, 55), rot=vx * 0.06 * k,
                    alpha=1 - max(0.0, k - 0.75) * 4)
    fx.vignette(cv, 0.18)


def shot_pot_bite(cv, ctx, f, t, t0, t1):
    tb = ctx.w("s10", "bite")
    boss_bg(cv, ctx, f, t, intensity=0.55, lines=False, aura=0.45)
    bitten = t >= tb
    sx, sy, _ = fx.shake(t, tb, 0.2, 16, sd=3)
    push = 1 + 0.04 * fx.ease_io((t - t0) / max(tb - t0, 0.1))
    boss_potato(cv, ctx, t, bitten=bitten, extra=push, dx=sx, dy=sy)
    fx.vignette(cv, 0.4)
    if bitten:
        u = (t - tb) * FPS
        fx.slab(cv, "CRUNCH!", 150, (330, 430), t, tb, fill=(255, 190, 50), stroke=(40, 10, 6), stroke_w=11, italic=-0.15, rot=-9)
        if u < 1:
            fx.flash(cv, 0.9)
        elif u < 2:
            fx.impact_frame(cv, "ink")


def shot_dad_listen(cv, ctx, f, t, t0, t1):
    push = 1 + 0.06 * fx.ease_io((t - t0) / max(t1 - t0, 0.1))
    dad_shot(cv, ctx, f, t, 1.45 * push, talking=False)
    fx.vignette(cv, 0.6, color=(0.02, 0.0, 0.0), power=1.6)


def shot_peculiar(cv, ctx, f, t, t0, t1):
    S = ctx.S["s11"]
    room_bg(cv, ctx, 2.4, (520.0, 520.0), 6.5, dim=0.1)
    drift = 0.02 * fx.ease_io((t - t0) / max(t1 - t0, 0.1))
    character(cv, ctx.A.talk["boy_panic"].asset(f, rest=CLOSED), 1.85 * (1 + drift), (540, 860), (530, 430), t, breathe=0.005, torso_y=900)
    # after the line: total stillness except one sweat drop sliding down his temple
    if t > S["audio_end"]:
        k = min(1.0, (t - S["audio_end"]) / 0.5)
        cv.draw(fx.sweat_drop(130), at=(250, 560 + 70 * fx.ease_io(k)), anchor=(40, 65), alpha=1.0)
    fx.vignette(cv, 0.34)


def shot_dad_out(cv, ctx, f, t, t0, t1):
    """Dead air, then OUT. OF. MY. HOUSE. — four punches toward camera, each with 2-frame anticipation, a 6-frame shake and red
    impact lines; the last one gets an impact frame."""
    S = ctx.S["s12"]
    words = S["words"]
    scales = [1.62, 1.80, 2.0, 2.3]
    sc, red, shake, last_t = 1.5, 0.0, (0, 0, 0), None
    for i, w in enumerate(words[:4]):
        ts = w["start"]
        if t >= ts - 2 / FPS:
            prev = scales[i - 1] if i else 1.5
            if t < ts:
                sc = prev * 0.975                                   # anticipation
            else:
                k = min(1.0, (t - ts) * FPS / 3)
                sc = prev + (scales[i] - prev) * fx.back_out(k, 1.4)
                last_t = ts
                red = 0.35 + 0.12 * i
    if t < words[0]["start"] - 2 / FPS:
        sc = 1.5 * (1 + 0.015 * fx.ease_io((t - t0) / max(words[0]["start"] - t0, 0.1)))
    if last_t is not None:
        shake = fx.shake(t, last_t, 0.2, 16 + 6 * (len([w for w in words[:4] if w['start'] <= t]) - 1), sd=int(last_t * 100), rot=1.2)
    if last_t is not None:
        H = cv.H
        g = (np.arange(H, dtype=np.float32) / H)[:, None, None]
        cv.img[:] = np.array([0.55, 0.04, 0.03], np.float32) * (1 - g) + np.array([0.18, 0.0, 0.01], np.float32) * g
        fx.speed_lines(cv, f, center=(540, 760), inner=600, count=90, color=(0.02, 0.0, 0.0), alpha=0.8, width=(4, 20), sd=13, hold=2)
        fx.speed_lines(cv, f + 3, center=(540, 760), inner=640, count=30, color=(1.0, 0.85, 0.6), alpha=0.5, width=(2, 6), sd=17, hold=2,
                       mode="add")
        character(cv, ctx.A.talk["dad_angry"].asset(f, rest=CLOSED), sc, (540 + shake[0], 760 + shake[1]), (505, 315), t, breathe=0.0,
                  torso_y=820, rot=shake[2])
    else:
        dad_shot(cv, ctx, f, t, sc, talking=True)
    fx.vignette(cv, 0.45, color=(0.05, 0.0, 0.0))
    if last_t is not None:
        u = (t - last_t) * FPS
        if u < 2:
            fx.flash(cv, 0.45 * (1 - u / 2), color=(1.0, 0.75, 0.6))
        if last_t == words[3]["start"] and u < 2:
            fx.impact_frame(cv, "invert" if u < 1 else "ink")


CHAT = [("s13", "afterwards", False, "srsly what WAS that"),
        ("s13", "still", False, "it was a potato."),
        ("s13", "denying", True, "never heard of one"),
        ("s13", "knowledge", True, "is it a type of rock")]


def shot_phone(cv, ctx, f, t, t0, t1):
    room_bg(cv, ctx, 2.2, (300.0, 430.0), 9.0, dim=0.45, mirror=False)
    fx.tint(cv, (0.75, 0.8, 1.05), 0.5)
    u = (t - t0) * FPS
    rise = (1 - fx.ease_out(u / 8)) * 260
    ph = fx.phone_frame()
    ps = 0.9
    cy = 690 + rise
    cv.draw(ph, scale=ps, at=(540, cy), anchor=(ph.w / 2, ph.h / 2))
    half_w = ph.w * ps / 2
    y = cy - ph.h * ps / 2 + 185
    for sid, word, mine, text in CHAT:
        tw = ctx.w(sid, word)
        if t < tw:
            break
        b = fx.bubble(text, mine, width=520, size=48)
        k = min(1.0, (t - tw) * FPS / 5)
        sc = 0.6 + 0.4 * fx.back_out(k, 2.0)
        x = 540 + half_w - 30 - b.w / 2 if mine else 540 - half_w + 30 + b.w / 2
        cv.draw(b, scale=sc, at=(x, y + b.h / 2), anchor=(b.w / 2, b.h / 2), alpha=min(1.0, k * 2))
        y += b.h + 20
    fx.vignette(cv, 0.3)


def shot_girl_react(cv, ctx, f, t, t0, t1):
    room_bg(cv, ctx, 2.1, (640.0, 640.0), 7.0, mirror=False, dim=0.1)
    fx.tint(cv, (0.85, 0.88, 1.05), 0.35)
    push = 1 + 0.05 * fx.ease_io((t - t0) / max(t1 - t0, 0.1))
    character(cv, ctx.A.talk["girl_embarrassed"].states[CLOSED], 1.75 * push, (560, 880), (540, 600), t, breathe=0.008, torso_y=1150)
    gl = fx.gloom_lines()
    cv.draw(gl, at=(600, 120), anchor=(gl.w / 2, 0), alpha=0.95)
    fx.vignette(cv, 0.3, color=(0.03, 0.03, 0.08))
    u = (t - t0) * FPS
    if u < 2:
        fx.flash(cv, 0.4 * (1 - u / 2))


def shot_failed(cv, ctx, f, t, t0, t1):
    room_bg(cv, ctx, 2.2, (520.0, 600.0), 7.0, dim=0.1)
    character(cv, ctx.A.talk["boy_panic"].states[WIDE], 1.4, (540, 760), (530, 430), t0, breathe=0.0, torso_y=900)
    fx.freeze_grade(cv, 1.0)
    fx.vignette(cv, 0.45, color=(0.02, 0.02, 0.02))
    tf = ctx.w("s14", "failed")
    fx.slab(cv, "FIRST DINNER", 76, (540, 940), t, ctx.w("s14", 0), fill=(240, 236, 228), stroke_w=6, fname="bebas", tracking=0.14)
    fx.slab(cv, "FAILED", 210, (540, 1095), t, tf, fill=(230, 40, 40), stroke=(30, 4, 4), stroke_w=12, rot=-8, settle=0.12)
    if t >= tf:
        sx, sy, _ = fx.shake(t, tf, 0.17, 10, sd=21)
        cv.img[:] = np.roll(cv.img, (int(sy * cv.r), int(sx * cv.r)), axis=(0, 1))


def shot_boss_card(cv, ctx, f, t, t0, t1):
    """Result card in the SAME framing as the opening reveal (loop): POTATO WINS / FLAWLESS VICTORY."""
    u = (t - t0) * FPS
    boss_bg(cv, ctx, f, t)
    loop_push = 1 + 0.03 * fx.ease_io((t - t0) / max(t1 - t0, 0.1))
    boss_potato(cv, ctx, t, bitten=True, extra=loop_push)
    fx.vignette(cv, 0.35)
    fx.slab(cv, "POTATO WINS", 156, (540, 245), t, t0 + 0.02, fill=(255, 214, 64), stroke_w=12, italic=-0.08)
    tu = ctx.w("s14", "undefeated")
    fx.slab(cv, "FLAWLESS VICTORY", 96, (540, 1196), t, tu, fill=(255, 92, 70), stroke=(30, 4, 4), stroke_w=8, fname="bebas", tracking=0.08)
    if u < 1:
        fx.impact_frame(cv, "invert")
    elif u < 3:
        fx.flash(cv, 0.5 * (1 - (u - 1) / 2))


SHOTS = {"hook": shot_hook, "vs": shot_vs, "reveal": shot_reveal, "boy_think": shot_boy_think, "boy_ask": shot_boy_ask,
         "pot_table": shot_pot_table, "boy_close": shot_boy_close, "girl_close": shot_girl_close, "freeze": shot_freeze,
         "dad_close": shot_dad_close, "panic": shot_panic, "pot_bite": shot_pot_bite, "dad_listen": shot_dad_listen,
         "peculiar": shot_peculiar, "dad_out": shot_dad_out, "phone": shot_phone, "girl_react": shot_girl_react,
         "failed": shot_failed, "boss_card": shot_boss_card}


def frame(cv, ctx, f, t):
    name, t0, t1 = ctx.shot_at(f)
    SHOTS[name](cv, ctx, f, t, t0, t1)
