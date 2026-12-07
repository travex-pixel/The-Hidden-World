"""POTATO ARC V2 — a tighter, dialogue-led cut (~36 s) staged like a low-budget TV anime episode.

Direction (what changed from V1, see docs/REDDIT_ANIME.md "V2"):
  * Cold open IS the premise: frame 0 is the VS screen (boyfriend vs a glowing potato) + the hook; no intro narration.
  * Characters act: limited animation through ``copycat.reddit_anime.anim`` (held poses on twos/threes, anticipation ->
    snap -> settle accents, recoils, blinks, stepped trembling); breathing is ~0.4 % and stepped, so nothing floats.
  * Coverage: two-shot at the table, over-the-shoulder inserts (blurred foreground character), extreme eye close-ups,
    reaction cuts, a wordless freeze-frame gag, and the father powering up like an anime villain (shadow -> eye glow ->
    aura + embers -> four punches toward camera).
  * Off-screen mum speaks over an over-the-shoulder potato insert; no production labels are shown to viewers.
Every beat is keyed to aligned word times in the render manifest; the sound plan (``sound_plan``) uses the same cuts.
"""
from __future__ import annotations

import math

import cv2
import numpy as np

from copycat.reddit_anime import anim as AN
from copycat.reddit_anime import fx
from copycat.reddit_anime.episode import FPS
from copycat.reddit_anime.mouth import CLOSED, HALF, WIDE
from copycat.reddit_anime.render import Asset
from copycat.reddit_anime.rig import composite, load_rgba, prem
from copycat.reddit_anime.scenes import potato_001 as V1
from copycat.reddit_anime.scenes.potato_001 import (BOSS, FRONT_PLATE, PLATE_COVER, POT_BODY, POT_PLATE, TABLE_EDGE, boss_bg,
                                                    boss_potato, draw_plate, plate_to_design, potato_on_table, room_bg)

FACE = {"boy_nervous": (560, 390), "boy_panic": (530, 430), "girl_embarrassed": (540, 600), "dad_angry": (505, 315)}
TORSO = {"boy_nervous": 1010, "boy_panic": 900, "girl_embarrassed": 1150, "dad_angry": 820}
TWO = dict(Z=1.25, vc=(560.0, 1000.0))          # mirrored room, front plate centred low, table edge ~1580 design


class Context(V1.Context):
    def __init__(self, ep, man, A):
        self.puppets = {}
        super().__init__(ep, man, A)
        if A is None:                               # sound-only use (audio.build): cuts and word times are enough
            return
        prod = self.prod
        for i, (pose, ts) in enumerate(A.talk.items()):
            eyes = None
            if pose in prod.get("eyes", {}):
                base = load_rgba(ep.gen / "rig" / pose / "base.png")
                eyes = AN.EyeRig(base, prod["eyes"][pose], up=A.up)
            self.puppets[pose] = AN.Puppet(ts, eyes, blink_seed=11 + 7 * i)
        dad = load_rgba(ep.gen / "rig" / "dad_angry" / "base.png")
        self.dad_glow = AN.glow_asset(dad, (1.0, 0.2, 0.05), sigma=26)
        self.eye_pts = {k: [tuple(p) for p in v] for k, v in prod.get("eye_points", {}).items()}

    # ------------------------------------------------------------------------------------------- cuts
    def build_cuts(self):
        S, w, we = self.S, self.w, self.we
        c = [
            (0.0, "vs_open"),
            (w("s01", "potato") - 0.03, "boss_reveal"),
            (S["s02"]["start"], "two_shot"),
            (we("s02", "rock") - 0.02, "whip"),
            (S["s03"]["start"], "ots_potato"),
            (S["s04"]["start"], "eye_ecu"),
            (S["s05"]["start"], "girl_ots"),
            (S["s06"]["start"], "boy_stubborn"),
            (S["s06"]["audio_end"] + 0.05, "freeze"),
            (S["s08"]["start"], "dad_eyes"),
            (w("s08", "Everybody") - 0.03, "dad_low"),
            (S["s09"]["start"], "panic"),
            (S["s10"]["start"], "bite"),
            (S["s10"]["audio_start"] - 0.1, "critic"),
            (S["s11"]["start"], "mortified"),
            (S["s12"]["start"], "power_up"),
            (S["s13"]["start"], "phone"),
            (S["s14"]["start"], "result"),
        ]
        return [(round(t * FPS), n) for t, n in c]

    def cut_t(self, name):
        return next(f0 for f0, n in self.cuts if n == name) / FPS

    # ------------------------------------------------------------------------------------------- cached looks
    def blurred_pose(self, pose, sigma=10.0, dark=0.55):
        """A character as an out-of-focus foreground shape (over-the-shoulder framing)."""
        k = ("blur", pose, sigma, dark)
        if k not in self._cache:
            d = self.ep.gen / "rig" / pose
            rgba = composite(load_rgba(d / "base.png"), prem(load_rgba(d / "closed.png")))
            p = prem(rgba)
            p = cv2.GaussianBlur(p, (0, 0), sigma)
            a = np.clip(p[..., 3:4], 0, 1)
            rgb = p[..., :3] / np.maximum(a, 1e-4) * dark
            self._cache[k] = Asset(np.dstack([np.clip(rgb, 0, 1), a[..., 0]]).astype(np.float32), 1.0, decontaminate=False)
        return self._cache[k]


# =============================================================================================== helpers

def zoom(cv, z: float, center=(540, 960)):
    """Camera punch-in on the finished frame (captions are drawn later, so they never zoom)."""
    if abs(z - 1) < 1e-4:
        return
    cx, cy = center[0] * cv.r, center[1] * cv.r
    M = np.array([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]], np.float32)
    cv.img[:] = cv2.warpAffine(cv.img, M, (cv.W, cv.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def steps(t, marks, values, base):
    """Stepped camera: the value jumps (3-frame snap) at each mark and HOLDS — limited-animation punch-ins, no drifting."""
    v = base
    for m, val in zip(marks, values):
        if t >= m:
            u = min(1.0, (t - m) * FPS / 3)
            v = v + (val - v) * fx.back_out(u, 1.2)
    return v


def pose_of(name, scale, face_at):
    return AN.Pose(scale, face_at, FACE[name], TORSO[name])


def table_strip(cv, ctx, Z, vc, dx=0.0, shadows=()):
    """Near tablecloth over the characters + contact shadows where they meet the table (grounding)."""
    draw_plate(cv, ctx.plate(1.0, True, strip=True), Z, vc, dx=dx)
    edge = plate_to_design((0, TABLE_EDGE), Z, vc, dx)[1]
    r = cv.r
    for (x0, x1, k) in shadows:
        X0, X1 = int(max(0, x0 * r)), int(min(cv.W, x1 * r))
        Y0, Y1 = int(edge * r), int(min(cv.H, (edge + 70) * r))
        if X1 <= X0 or Y1 <= Y0:
            continue
        yy = np.linspace(1, 0, Y1 - Y0, dtype=np.float32)[:, None] ** 2
        xx = np.clip(np.sin(np.linspace(0, np.pi, X1 - X0, dtype=np.float32)), 0, 1)[None, :] ** 0.7
        m = (yy * xx * k)[..., None]
        cv.img[Y0:Y1, X0:X1] *= (1 - m)


def hook_text(cv, t, alpha=1.0):
    lab = fx.pill("r/tifu  •  dramatized", 40, bg=(16, 12, 14, 215))
    cv.draw(lab, at=(540, 84), anchor=(lab.w / 2, lab.h / 2), alpha=alpha)
    fx.slab(cv, "HE PRETENDED", 104, (540, 186), t, -1, fill=(247, 242, 232), stroke_w=10, italic=-0.08, alpha=alpha, slam=False)
    fx.slab(cv, "POTATOES DON’T EXIST", 104, (540, 296), t, -1, fill=(255, 205, 60), stroke_w=10, italic=-0.08, alpha=alpha,
            slam=False)


def focus_lines(cv, f, center, inner, color=(1, 1, 1), alpha=0.6, sd=0, count=70):
    fx.speed_lines(cv, f, center=center, inner=inner, count=count, color=color, alpha=alpha, width=(3, 12), sd=sd, hold=2)


# =============================================================================================== shots

def shot_vs_open(cv, ctx, f, t, t0, t1):
    """Frame 0 = finished VS screen + hook (no black / no slide-in): the premise is readable from the first frame."""
    W, H, r = cv.W, cv.H, cv.r
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = (yy / H)[..., None]
    L = fx.Canvas(W, H)
    L.img[:] = np.array([0.10, 0.36, 0.72], np.float32) * (1 - g) + np.array([0.03, 0.10, 0.28], np.float32) * g
    focus_lines(L, f, (290, 600), 360, (0.75, 0.9, 1.0), 0.5, sd=3, count=50)
    tw = ctx.w("s01", "His")
    acc = AN.accent(t, tw, 1.3)
    ctx.puppets["boy_nervous"].draw(L, f, t, pose_of("boy_nervous", 0.98, (290, 600)), talking=False, sx=acc["sx"], sy=acc["sy"],
                                    dy=acc["dy"])
    R = fx.Canvas(W, H)
    R.img[:] = np.array([0.34, 0.04, 0.03], np.float32) * (1 - g) + np.array([0.08, 0.0, 0.01], np.float32) * g
    focus_lines(R, f, (770, 1060), 330, (1.0, 0.4, 0.2), 0.45, sd=4, count=50)
    pulse = 1.0 + 0.03 * (((f // 3) % 2))                       # held 2-pose throb on threes
    ctx.glow().draw(R, 0.50 * 1.06 * pulse, (770, 1080), POT_BODY, alpha=0.8, mode="add")
    ctx.potato().draw(R, 0.50 * pulse, (770, 1080), POT_BODY)
    line = lambda x: 1060 * r - (x / W) * 560 * r
    m = cv2.GaussianBlur((yy < line(xx)).astype(np.float32), (0, 0), 0.8)[..., None]
    cv.img[:] = L.img * m + R.img * (1 - m)
    cv.img[np.abs(yy - line(xx)) < 7 * r] = 0.98
    vs = AN.accent(t, tw, 2.0)
    spr = fx.text_sprite("VS", 230, (255, 214, 64), (20, 6, 6), 13, "anton", 0.55, 0.0, -0.12)
    cv.draw(spr, scale=(vs["sx"], vs["sy"]), at=(610, 800 + vs["dy"]), anchor=(spr.w / 2, spr.h / 2))
    tag = fx.pill("THE BOYFRIEND", 38, bg=(10, 30, 70, 225))
    cv.draw(tag, at=(52, 1010), anchor=(0, tag.h / 2))
    tag2 = fx.pill("???", 38, bg=(70, 10, 10, 225))
    cv.draw(tag2, at=(1028, 1300), anchor=(tag2.w, tag2.h / 2))
    hook_text(cv, t)
    if f < 2:
        fx.flash(cv, 0.15 * (1 - f / 2))


def shot_boss_reveal(cv, ctx, f, t, t0, t1):
    u = (t - t0) * FPS
    boss_bg(cv, ctx, f, t)
    sx, sy, _ = fx.shake(t, t0, 0.2, 18, sd=2)
    boss_potato(cv, ctx, AN.held(t, 2), dx=sx, dy=sy, extra=1.0 + 0.06 * (1 - fx.ease_out(u / 6)))
    fx.vignette(cv, 0.35)
    fx.slab(cv, "FINAL BOSS", 64, (540, 150), t, t0 + 0.05, fill=(255, 120, 80), stroke_w=6, tracking=0.12, fname="bebas")
    fx.slab(cv, "THE POTATO", 150, (540, 250), t, t0 + 0.02, fill=(255, 214, 64), stroke_w=11, italic=-0.08)
    if u < 1:
        fx.impact_frame(cv, "invert")
    elif u < 3:
        fx.flash(cv, 0.55 * (1 - (u - 1) / 2))


def two_shot_layer(cv, ctx, f, t, boy_talk=True, freeze=False, boy_extra=None, girl_extra=None, boy_rest=CLOSED):
    """Boy (left, talking) and girlfriend (right, listening) behind the table; potato on HIS plate in the foreground."""
    Z, vc = TWO["Z"], TWO["vc"]
    room_bg(cv, ctx, Z, vc, 2.4)
    ge = girl_extra or {}
    ctx.puppets["girl_embarrassed"].draw(cv, f, t, pose_of("girl_embarrassed", 0.80, (790, 880)), talking=False, freeze=freeze,
                                         **ge)
    be = boy_extra or {}
    ctx.puppets["boy_nervous"].draw(cv, f, t, pose_of("boy_nervous", 0.94, (350, 830)), talking=boy_talk, rest=boy_rest,
                                    freeze=freeze, **be)
    table_strip(cv, ctx, Z, vc, shadows=[(80, 640, 0.35), (600, 1040, 0.3)])
    potato_on_table(cv, ctx, Z, vc, sigma=1.0)
    fx.vignette(cv, 0.26)


def shot_two_shot(cv, ctx, f, t, t0, t1):
    w = ctx.w
    a1 = AN.accent(t, w("s02", "Excuse"), 1.4)
    a2 = AN.accent(t, w("s02", "yellow"), 1.0)
    lean = steps(t, [w("s02", "What"), w("s02", "strange")], [-2.0, -3.5], 0.0)     # leans toward the potato, in holds
    boy = dict(sx=a1["sx"] * a2["sx"], sy=a1["sy"] * a2["sy"], dy=a1["dy"] + a2["dy"], rot=lean)
    rx, ry, rr = AN.recoil(t, w("s02", "rock"), dist=14, rot=2.0, direction=1)
    tx, ty, tr = AN.tremble(f, 1.2 if t >= w("s02", "rock") else 0.0, every=2, sd=5)
    girl = dict(dx=rx + tx, dy=ry + ty, rot=rr + tr)
    two_shot_layer(cv, ctx, f, t, boy_extra=boy, girl_extra=girl)
    z = steps(t, [w("s02", "strange")], [1.07], 1.0)
    zoom(cv, z, (520, 1300))
    k = min(1.0, (t - t0 - 0.1) / 0.2)
    if k > 0:
        fx.confidence_meter(cv, 1.0, at=(60 - (1 - fx.ease_out(k)) * 700, 160))
    te = w("s02", "Excuse")
    if t >= te:
        fx.slab(cv, "!", 150, (480, 500), t, te, fill=(255, 214, 64), stroke_w=9, rot=10)


def shot_whip(cv, ctx, f, t, t0, t1):
    """Whip-pan from the two-shot onto the potato (4-6 frames of streaks)."""
    k = (t - t0) / max(t1 - t0, 1e-3)
    two_shot_layer(cv, ctx, f, t, boy_talk=True)
    zoom(cv, 1.07 + 0.5 * k * k, (556, 1650))
    fx.motion_blur_x(cv, 60 + 160 * k)
    fx.streaks(cv, f, 0.5 + 0.5 * k, sd=6)


def shot_ots_potato(cv, ctx, f, t, t0, t1):
    """Over-the-shoulder from the father's side: his blurred shoulder frames the potato; mum answers from off-screen."""
    u = (t - t0) * FPS
    Z = 1.55
    vc = (FRONT_PLATE[0] + 30, 1672 - 960 / (PLATE_COVER * Z))
    land = 1 - fx.ease_out(u / 6)
    room_bg(cv, ctx, Z, vc, 3.0, dx=-260 * land)
    potato_on_table(cv, ctx, Z, vc, dx=-260 * land)
    sm = AN.held(t, 2)
    b = 1 + 0.03 * math.sin(2 * math.pi * sm / 3.0)                 # the steam-y potato idles, on twos
    ctx.glow().draw(cv, PLATE_COVER * Z * 0.51 * 1.05 * b, plate_to_design(FRONT_PLATE, Z, vc, -260 * land), POT_PLATE,
                    alpha=0.18, mode="add")
    ctx.blurred_pose("dad_angry", 12, 0.38).draw(cv, 1.9, (1010 - 260 * land, 760), (300, 600))
    fx.vignette(cv, 0.34)
    if land > 0.02:
        fx.motion_blur_x(cv, 120 * land)
        fx.streaks(cv, f, land, sd=7)
    zoom(cv, steps(t, [ctx.w("s03", "potato")], [1.06], 1.0), (480, 1500))


def shot_eye_ecu(cv, ctx, f, t, t0, t1):
    """'A po-ta-to?' — extreme close-up on his eyes; one stepped punch-in per syllable; sparkles in his pupils."""
    s0, s1 = ctx.w("s04", 1), ctx.we("s04", 1)
    marks = [s0 + (s1 - s0) * i / 3 for i in range(3)]
    sc = steps(t, marks, [4.3, 4.7, 5.2], 4.0)
    H = cv.H
    g = (np.arange(H, dtype=np.float32) / H)[:, None, None]
    cv.img[:] = np.array([0.96, 0.86, 0.62], np.float32) * (1 - g) + np.array([0.98, 0.62, 0.30], np.float32) * g
    pup = ctx.puppets["boy_nervous"]
    pose = AN.Pose(sc, (540, 700), (586, 340), TORSO["boy_nervous"])
    S, at, T = pup.draw(cv, f, t, pose, blink=False)
    focus_lines(cv, f, (540, 700), 520, (1, 1, 1), 0.7, sd=8, count=80)
    k = 0.55 + 0.45 * ((f // 3) % 2)
    pts = [AN.Puppet.to_design(p, S, at, T) for p in ctx.eye_pts["boy_nervous"]]
    AN.eye_glow(cv, [(x - 4 * sc, y - 5 * sc) for x, y in pts], 0.8 * k, color=(1.0, 1.0, 1.0), radius=3.2 * sc, f=f)
    for i, m in enumerate(marks):
        if t >= m:
            cv.draw(fx.sparkle(90 + 20 * i), at=(150 + 380 * i, 260 - 40 * (i % 2)), anchor=((90 + 20 * i) / 2, (90 + 20 * i) / 2))


def shot_girl_ots(cv, ctx, f, t, t0, t1):
    """Her close-up over his (blurred) shoulder: gentle at first, a small embarrassed tremble on 'potato'."""
    room_bg(cv, ctx, 2.0, (650.0, 640.0), 6.0, mirror=False)
    tp = ctx.w("s05", "potato")
    a = AN.accent(t, ctx.w("s05", 0), 0.7)
    amp = 0.0 if t < tp else 1.6
    tx, ty, tr = AN.tremble(f, amp, every=3, sd=9)
    lean = steps(t, [ctx.w("s05", "you")], [1.5], 0.0)
    ctx.puppets["girl_embarrassed"].draw(cv, f, t, pose_of("girl_embarrassed", 1.42, (640, 880)), sx=a["sx"], sy=a["sy"],
                                         dy=a["dy"] + ty, dx=tx, rot=lean + tr)
    ctx.blurred_pose("boy_nervous", 11, 0.5).draw(cv, 2.2, (40, 1500), (560, 520))
    fx.vignette(cv, 0.26, color=(0.04, 0.03, 0.08))


def boy_stubborn_layer(cv, ctx, f, t, freeze=False, talking=True, rest=CLOSED):
    w = ctx.w
    room_bg(cv, ctx, 2.2, (420.0, 560.0), 6.0, dim=0.04)
    a1 = AN.accent(t, w("s06", "Never"), 1.0) if not freeze else AN.accent(-9, 0)
    a2 = AN.accent(t, w("s06", "dangerous"), 1.8) if not freeze else AN.accent(-9, 0)
    tilt = steps(t, [w("s06", "Never"), w("s06", "Is")], [-3.0, 1.5], 0.0)            # turns his nose up, then leans in
    ctx.puppets["boy_nervous"].draw(cv, f, t, pose_of("boy_nervous", 1.5, (540, 800)), talking=talking, rest=rest, freeze=freeze,
                                    sx=a1["sx"] * a2["sx"], sy=a1["sy"] * a2["sy"], dy=a1["dy"] + a2["dy"], rot=tilt)


def shot_boy_stubborn(cv, ctx, f, t, t0, t1):
    td = ctx.w("s06", "dangerous")
    boy_stubborn_layer(cv, ctx, f, t)
    if t >= td:
        AN.shadow_top(cv, min(1.0, (t - td) * FPS / 3) * 0.8, height=0.42, color=(0.06, 0.0, 0.1))
        fx.tint(cv, (0.75, 0.6, 1.05), 0.25)
    zoom(cv, steps(t, [td], [1.12], 1.0), (560, 760))
    fx.vignette(cv, 0.3)
    if t >= td:
        cv.draw(fx.mark("!", 200), at=(860, 380), anchor=(60, 95), rot=12, alpha=1.0)


def shot_freeze(cv, ctx, f, t, t0, t1):
    """The wordless beat: record scratch, everything freezes, confidence drains 100 % -> 4 %."""
    td = ctx.w("s06", "dangerous")
    boy_stubborn_layer(cv, ctx, f, t0, freeze=True, talking=False, rest=HALF)
    AN.shadow_top(cv, 0.8, height=0.42, color=(0.06, 0.0, 0.1))
    zoom(cv, 1.12, (560, 760))
    fx.freeze_grade(cv, 0.95)
    fx.vignette(cv, 0.45, color=(0.02, 0.02, 0.02))
    u = (t - t0) * FPS
    if u < 2:
        fx.flash(cv, 0.8 * (1 - u / 2))
    k = fx.ease_io((t - t0 - 0.12) / 0.5) if t > t0 + 0.12 else 0.0
    fx.confidence_meter(cv, 1.0 - 0.96 * k, at=(60, 160), warn=k >= 1.0, frame=f)
    if k >= 1.0:
        fx.slab(cv, "CRITICAL", 74, (250, 345), t, t0 + 0.62, fill=(255, 70, 60), stroke_w=6, fname="bebas", tracking=0.1, rot=-4)


def dad_layer(cv, ctx, f, t, scale, face_at, talking=True, dim=0.3, red=0.0, glow=0.0, aura=0.0, embers=0.0, shadow=0.0,
              shake=(0, 0, 0), extra=None, mirror=False, room=True):
    if room:
        room_bg(cv, ctx, 2.0, (470.0, 440.0), 5.0, dim=dim, mirror=mirror)
        if red > 0:
            fx.tint(cv, (1.0, 0.32, 0.25), red)
    pose = pose_of("dad_angry", scale, (face_at[0] + shake[0], face_at[1] + shake[1]))
    e = extra or {}
    T = (FACE["dad_angry"][0], TORSO["dad_angry"])
    at = (pose.face_at[0] + (T[0] - pose.face_src[0]) * scale, pose.face_at[1] + (T[1] - pose.face_src[1]) * scale)
    if aura > 0:
        AN.aura(cv, ctx.dad_glow, (scale * 1.0, scale * 1.0), (at[0] + e.get("dx", 0), at[1] + e.get("dy", 0)), T, aura, f,
                grow=1.05 + 0.04 * aura)
    AN.embers(cv, f, embers, sd=3)
    S, at2, T2 = ctx.puppets["dad_angry"].draw(cv, f, t, pose, talking=talking, rot=shake[2] + e.get("rot", 0), **{k: v for k, v in e.items() if k != "rot"})
    AN.shadow_top(cv, shadow, height=0.36, color=(0.03, 0.0, 0.0))
    pts = [AN.Puppet.to_design(p, S, at2, T2, shake[2] + e.get("rot", 0)) for p in ctx.eye_pts["dad_angry"]]
    AN.eye_glow(cv, pts, glow, radius=14 * scale / 1.5, f=f)


def shot_dad_eyes(cv, ctx, f, t, t0, t1):
    """'Son.' — his eyes in the dark; the glare ignites."""
    H = cv.H
    cv.img[:] = np.array([0.08, 0.01, 0.01], np.float32)
    k = min(1.0, max(0.0, (t - ctx.w("s08", "Son")) * FPS / 4))
    dad_layer(cv, ctx, f, t, 3.4, (560, 900), room=False, shadow=0.0, glow=1.0 * k)
    g = np.clip((np.arange(H, dtype=np.float32) / H - 0.18) / 0.15, 0, 1)
    band = np.exp(-((np.arange(H, dtype=np.float32) / H - 0.43) / 0.17) ** 2)
    cv.img *= (0.25 + 0.75 * band)[:, None, None]
    fx.vignette(cv, 0.6, color=(0.02, 0.0, 0.0), power=1.6)


def shot_dad_low(cv, ctx, f, t, t0, t1):
    w = ctx.w
    marks = [w("s08", "Everybody"), w("s08", "potato")]
    z = steps(t, marks, [1.0, 1.08], 0.95)
    stage = 1.0 if t >= marks[1] else 0.5
    a = AN.accent(t, marks[1], 1.0)
    dad_layer(cv, ctx, f, t, 1.5, (540, 760), dim=0.38, red=0.15 * stage, glow=0.35 * stage, aura=0.25 * stage,
              embers=0.25 * stage, shadow=0.35, extra=dict(sx=a["sx"], sy=a["sy"], dy=a["dy"]))
    zoom(cv, z, (540, 700))
    fx.vignette(cv, 0.55, color=(0.03, 0.0, 0.0), power=1.8)
    if t >= marks[1]:
        cv.draw(fx.anger_mark(), scale=1.0 + 0.25 * max(0.0, 1 - (t - marks[1]) * FPS / 5), at=(760, 420), anchor=(85, 85))


def shot_panic(cv, ctx, f, t, t0, t1):
    w = ctx.w
    u = (t - t0) * FPS
    a = AN.accent(t, t0 + 2 / FPS, 2.0)
    a2 = AN.accent(t, w("s09", "encounter"), 1.4)
    rx, ry, rr = AN.recoil(t, t0 + 2 / FPS, dist=34, rot=3.0, direction=-1)
    tx, ty, tr = AN.tremble(f, 2.4, every=2, sd=12)
    H = cv.H
    g = (np.arange(H, dtype=np.float32) / H)[:, None, None]
    cv.img[:] = np.array([0.98, 0.93, 0.80], np.float32) * (1 - g) + np.array([0.62, 0.78, 0.98], np.float32) * g
    focus_lines(cv, f, (540, 760), 560, (0.08, 0.1, 0.22), 0.75, sd=11, count=80)
    ctx.puppets["boy_panic"].draw(cv, f, t, pose_of("boy_panic", 1.3, (540, 800)), rest=WIDE, blink=False,
                                  sx=a["sx"] * a2["sx"], sy=a["sy"] * a2["sy"], dy=a["dy"] + a2["dy"] + ry + ty, dx=rx + tx,
                                  rot=rr + tr)
    for i, (x0, y0, vx) in enumerate([(300, 520, -260), (790, 470, 300), (260, 700, -200)]):
        k = (AN.held(t, 2) - t0 - (3 + i * 5) / FPS) * FPS / 14
        if 0 <= k <= 1:
            cv.draw(fx.sweat_drop(110), at=(x0 + vx * k, y0 - 160 * k + 260 * k * k), anchor=(34, 55), rot=vx * 0.06 * k,
                    alpha=1 - max(0.0, k - 0.75) * 4)
    if u < 1:
        fx.flash(cv, 0.6)
    fx.vignette(cv, 0.18)


def shot_bite(cv, ctx, f, t, t0, t1):
    tb = t0 + 0.12
    boss_bg(cv, ctx, f, t, intensity=0.6, lines=t >= tb, aura=0.5)
    sx, sy, _ = fx.shake(t, tb, 0.2, 18, sd=3)
    boss_potato(cv, ctx, AN.held(t, 2), bitten=t >= tb, extra=1.04, dx=sx, dy=sy)
    fx.vignette(cv, 0.4)
    if t >= tb:
        u = (t - tb) * FPS
        fx.slab(cv, "CRUNCH!", 160, (330, 420), t, tb, fill=(255, 190, 50), stroke=(40, 10, 6), stroke_w=11, italic=-0.15, rot=-9)
        if u < 1:
            fx.impact_frame(cv, "invert")
        elif u < 2:
            fx.impact_frame(cv, "ink")


def shot_critic(cv, ctx, f, t, t0, t1):
    """'Mm. Peculiar.' — fake-calm food critic: pastel shoujo sparkle backdrop, eyes closed on 'Peculiar'."""
    H = cv.H
    g = (np.arange(H, dtype=np.float32) / H)[:, None, None]
    cv.img[:] = np.array([1.0, 0.86, 0.90], np.float32) * (1 - g) + np.array([0.85, 0.80, 1.0], np.float32) * g
    rg = np.random.default_rng(41)
    for i in range(14):
        x, y, s = rg.uniform(60, 1020), rg.uniform(120, 1250), rg.uniform(40, 90)
        tw = 0.5 + 0.5 * (((f // 4) + i) % 3) / 2
        sp = fx.sparkle(int(s), (255, 255, 255), (240, 160, 200))
        cv.draw(sp, at=(x, y), anchor=(sp.w / 2, sp.h / 2), alpha=tw)
    tp = ctx.w("s10", "Peculiar")
    eyes = 2 if t >= tp - 0.05 else None
    tilt = steps(t, [ctx.w("s10", 0), tp], [2.0, -2.5], 0.0)
    ctx.puppets["boy_nervous"].draw(cv, f, t, pose_of("boy_nervous", 1.6, (540, 820)), eye_state=eyes, rot=tilt)
    fx.vignette(cv, 0.16, color=(0.3, 0.2, 0.3))


def shot_mortified(cv, ctx, f, t, t0, t1):
    """'Please. Stop. Talking.' — each word a stepped punch-in; her trembling grows; gloom lines drop."""
    ws = ctx.S["s11"]["words"]
    marks = [x["start"] for x in ws[:3]]
    room_bg(cv, ctx, 2.2, (650.0, 640.0), 7.0, mirror=False, dim=0.12)
    fx.tint(cv, (0.78, 0.84, 1.1), 0.4)
    n = sum(1 for m in marks if t >= m)
    tx, ty, tr = AN.tremble(f, [0.8, 1.8, 3.0, 4.2][n], every=2, sd=13)
    ctx.puppets["girl_embarrassed"].draw(cv, f, t, pose_of("girl_embarrassed", 1.75, (580, 900)), dx=tx, dy=ty, rot=tr)
    gl = fx.gloom_lines()
    k = fx.ease_out(min(1.0, (t - t0) / 0.3))
    cv.draw(gl, scale=1.2, at=(600, 110 - (1 - k) * 120), anchor=(gl.w / 2, 0), alpha=0.95 * k)
    zoom(cv, steps(t, marks, [1.04, 1.09, 1.15], 1.0), (580, 760))
    fx.vignette(cv, 0.32, color=(0.03, 0.03, 0.1))


def shot_power_up(cv, ctx, f, t, t0, t1):
    """Dead air -> the father powers up (lights die, eyes ignite, aura + embers rise, the room shakes harder on twos),
    then OUT. OF. MY. HOUSE. as four punches toward camera with impact frames."""
    words = ctx.S["s12"]["words"][:4]
    w0 = words[0]["start"]
    if t < w0:
        k = AN.held(t - t0, 2) / max(w0 - t0, 0.1)
        k = min(1.0, max(0.0, k))
        tx, ty, tr = AN.tremble(f, 1.0 + 5.0 * k, every=2, sd=17)
        dad_layer(cv, ctx, f, t, 1.45 + 0.08 * k, (540 + tx * 0.3, 760 + ty * 0.3), talking=False, dim=0.35 + 0.35 * k,
                  red=0.35 * k, glow=k, aura=k, embers=k, shadow=0.35 + 0.3 * k)
        focus_lines(cv, f, (540, 700), 640 - 120 * k, (0.0, 0.0, 0.0), 0.35 + 0.4 * k, sd=19, count=int(40 + 60 * k))
        AN.shadow_top(cv, 0.2 * k, 0.3)
        cv.img[:] = np.roll(cv.img, (int(ty * cv.r * k), int(tx * cv.r * k)), axis=(0, 1))
        fx.vignette(cv, 0.5 + 0.2 * k, color=(0.05, 0.0, 0.0))
        return
    scales = [1.62, 1.80, 2.0, 2.3]
    sc, last, idx = 1.53, None, -1
    for i, wd in enumerate(words):
        ts = wd["start"]
        if t >= ts - 2 / FPS:
            prev = scales[i - 1] if i else 1.53
            if t < ts:
                sc = prev * 0.975
            else:
                sc = prev + (scales[i] - prev) * fx.back_out(min(1.0, (t - ts) * FPS / 3), 1.4)
                last, idx = ts, i
    shake = fx.shake(t, last, 0.2, 16 + 7 * idx, sd=int(last * 100), rot=1.2) if last is not None else (0, 0, 0)
    H = cv.H
    g = (np.arange(H, dtype=np.float32) / H)[:, None, None]
    cv.img[:] = np.array([0.55, 0.04, 0.03], np.float32) * (1 - g) + np.array([0.15, 0.0, 0.01], np.float32) * g
    focus_lines(cv, f, (540, 760), 600, (0.02, 0.0, 0.0), 0.8, sd=13, count=90)
    fx.speed_lines(cv, f + 3, center=(540, 760), inner=640, count=30, color=(1.0, 0.85, 0.6), alpha=0.5, width=(2, 6), sd=17,
                   hold=2, mode="add")
    dad_layer(cv, ctx, f, t, sc, (540, 760), talking=True, room=False, glow=1.0, aura=1.0, embers=0.8, shadow=0.2, shake=shake)
    fx.vignette(cv, 0.45, color=(0.05, 0.0, 0.0))
    if last is not None:
        u = (t - last) * FPS
        if u < 2:
            fx.flash(cv, 0.45 * (1 - u / 2), color=(1.0, 0.75, 0.6))
        if idx == 3 and u < 2:
            fx.impact_frame(cv, "invert" if u < 1 else "ink")


CHAT = [("s13", "Even", False, "what WAS that"),
        ("s13", "text", True, "a delicious yellow rock"),
        ("s13", "never", False, "IT’S A POTATO"),
        ("s13", "character", True, "never heard of one")]


def shot_phone(cv, ctx, f, t, t0, t1):
    room_bg(cv, ctx, 2.2, (300.0, 430.0), 9.0, dim=0.45, mirror=False)
    fx.tint(cv, (0.75, 0.8, 1.05), 0.5)
    u = (t - t0) * FPS
    rise = (1 - fx.ease_out(u / 6)) * 260
    ph = fx.phone_frame()
    ps, cy = 0.9, 690 + rise
    cv.draw(ph, scale=ps, at=(540, cy), anchor=(ph.w / 2, ph.h / 2))
    half_w = ph.w * ps / 2
    y = cy - ph.h * ps / 2 + 185
    for sid, word, mine, text in CHAT:
        tw = ctx.w(sid, word)
        if t < tw:
            break
        b = fx.bubble(text, mine, width=520, size=50)
        k = min(1.0, (t - tw) * FPS / 4)
        sc = 0.6 + 0.4 * fx.back_out(k, 2.0)
        x = 540 + half_w - 30 - b.w / 2 if mine else 540 - half_w + 30 + b.w / 2
        cv.draw(b, scale=sc, at=(x, y + b.h / 2), anchor=(b.w / 2, b.h / 2), alpha=min(1.0, k * 2))
        y += b.h + 20
    fx.vignette(cv, 0.3)


def shot_result(cv, ctx, f, t, t0, t1):
    """Result screen, same framing as the boss reveal (loop): POTATO WINS / FLAWLESS VICTORY."""
    u = (t - t0) * FPS
    boss_bg(cv, ctx, f, t)
    boss_potato(cv, ctx, AN.held(t, 2), bitten=True, extra=1.0)
    fx.vignette(cv, 0.35)
    fx.slab(cv, "POTATO WINS", 156, (540, 245), t, ctx.w("s14", 0), fill=(255, 214, 64), stroke_w=12, italic=-0.08)
    fx.slab(cv, "FLAWLESS VICTORY", 96, (540, 1196), t, ctx.w("s14", "undefeated"), fill=(255, 92, 70), stroke=(30, 4, 4),
            stroke_w=8, fname="bebas", tracking=0.08)
    if u < 1:
        fx.impact_frame(cv, "invert")
    elif u < 3:
        fx.flash(cv, 0.5 * (1 - (u - 1) / 2))


SHOTS = {"vs_open": shot_vs_open, "boss_reveal": shot_boss_reveal, "two_shot": shot_two_shot, "whip": shot_whip,
         "ots_potato": shot_ots_potato, "eye_ecu": shot_eye_ecu, "girl_ots": shot_girl_ots, "boy_stubborn": shot_boy_stubborn,
         "freeze": shot_freeze, "dad_eyes": shot_dad_eyes, "dad_low": shot_dad_low, "panic": shot_panic, "bite": shot_bite,
         "critic": shot_critic, "mortified": shot_mortified, "power_up": shot_power_up, "phone": shot_phone, "result": shot_result}


def frame(cv, ctx, f, t):
    name, t0, t1 = ctx.shot_at(f)
    SHOTS[name](cv, ctx, f, t, t0, t1)


# =============================================================================================== sound

def sound_plan(ctx, L):
    """SFX / room / music / dead-air plan from the same cuts and word times as the picture. `L` = copycat.reddit_anime.audio."""
    S, w, we, ct = ctx.S, ctx.w, ctx.we, ctx.cut_t
    D, taiko = L.D, L.taiko
    sfx = [
        (taiko("odaiko", 0.9, 1), 0.0, -7, 0.0),                       # cold-open hit on frame 0
        (taiko("nagado", 0.8, 2), w("s01", "His"), -9, 0.0),          # VS accent
        (D.whoosh(0.45, 3), ct("boss_reveal") - 0.3, -11, 0.0),
        (taiko("odaiko", 1.0, 3), ct("boss_reveal"), -7, 0.0),
        (D.bass_drop(2.0, 5), ct("boss_reveal"), -12, 0.0),
        (L.pop(700, 1), w("s02", "Excuse"), -16, -0.2),
        (D.whoosh(0.5, 7), ct("whip") - 0.1, -8, 0.3),
        (L.clink(), ct("ots_potato") + 0.2, -19, 0.2),
        (L.ding(2300.0), w("s04", 1), -15, 0.0),
    ]
    s0, s1 = w("s04", 1), we("s04", 1)
    for i in range(3):
        sfx.append((taiko("shime", 0.6 + 0.15 * i, 10 + i), s0 + (s1 - s0) * i / 3, -12, 0.0))
    sfx += [
        (L.wobble(), w("s05", "potato"), -24, 0.2),                   # tiny embarrassed wobble
        (L.sting(), w("s06", "dangerous") + 0.05, -10, 0.0),
        (L.scratch(), ct("freeze") - 0.03, -7, 0.0),
        (L.gliss_down(0.6), ct("freeze") + 0.12, -13, 0.0),
        (L.rumble(3.2), S["s08"]["start"], -12, 0.0),
        (taiko("odaiko", 0.7, 20), w("s08", "Son"), -10, 0.0),
        (L.ding(900.0), w("s08", "Son") + 0.1, -18, 0.0),              # the glint
        (taiko("nagado", 0.9, 21), w("s08", "potato"), -8, 0.0),
        (D.whoosh(0.4, 22), ct("panic") - 0.25, -9, 0.0),
        (taiko("nagado", 0.9, 23), ct("panic"), -8, 0.0),
        (L.crunch(), ct("bite") + 0.12, -4, 0.0),
        (D.bass_drop(1.4, 24), ct("bite") + 0.12, -13, 0.0),
        (L.ding(2600.0), w("s10", "Peculiar"), -17, 0.2),
    ]
    for i, x in enumerate(S["s11"]["words"][:3]):
        sfx.append((taiko("shime", 0.5, 40 + i), x["start"], -20, 0.0))
    p0, w0 = S["s12"]["start"], S["s12"]["words"][0]["start"]
    sfx += [(L.power_charge(w0 - p0 + 0.05), p0 + 0.18, -8, 0.0)]
    for i, x in enumerate(S["s12"]["words"][:4]):
        sfx.append((taiko("odaiko" if i % 2 == 0 else "nagado", 0.75 + 0.08 * i, 30 + i), x["start"], -14 + i, 0.0))
    sfx.append((D.card_boom(3.0, 34), S["s12"]["words"][3]["start"] + 0.05, -12, 0.0))
    for i, (sid, word, mine, _t) in enumerate(CHAT):
        sfx.append((L.pop(1050 if mine else 820, i), w(sid, word), -14, 0.2 if mine else -0.2))
    sfx.append((L.victory_sting(), ct("result"), -9, 0.0))
    music = [
        ("taiko_war", 0.0, ct("two_shot"), -1.0, 0.0),
        ("pluck", ct("two_shot"), ct("freeze"), -4.0, 0.02),            # comic koto bed; HARD stop on the record scratch
        ("temple_dread", S["s08"]["start"], ct("panic"), -1.0, 0.1),
        ("shamisen_chase", ct("panic"), ct("bite"), -4.0, 0.02),
        ("koto_grief", ct("phone"), ct("result"), -6.0, 0.15),
    ]
    rooms = [(ct("two_shot"), ct("eye_ecu")), (ct("girl_ots"), ct("freeze")), (ct("mortified"), ct("power_up"))]
    dead_air = [(S["s12"]["start"] + 0.02, S["s12"]["start"] + 0.18)]   # a true hole before the charge-up swells
    return {"sfx": sfx, "music": music, "rooms": rooms, "dead_air": dead_air}
