"""Thumbnails for "What If Naruto Trained For 1,000,000 YEARS? (4 SECONDS LEFT) | Episode 3" (Part 4, segment 3: the counter
runs 550,000 -> 775,000 years; the episode ends on "Four real seconds remain.").

    python -m copycat.thumbnail_1000000y [a|c ...]
        ->  releases/copycat/naruto-1000y-p4-s3/thumbnail_{a,c}.png/.jpg + thumbnails_sheet.jpg

Same house style as Part 3 (copycat.thumbnail_100000y, whose helpers this imports): every picture element is a real vault still;
we only cut out (rembg isnet-anime through copycat.scene.get_matte), scale, grade, glow and composite.  The gold "YEARS TRAINED"
plate is drawn by the film's own odometer (copycat.scoreboard.ScoreboardPainter) with this segment's progress bar
(100,000 -> 1,000,000), stopped where the episode stops: 775,000.  The years are cumulative training years, not Naruto's age.

    C  (LEAD, the bible's C) "4 SECONDS LEFT": the original Sage Mode face (nr_3023, Naruto ~16, movie frame), close crop on the
       right, under the real crimson ringed moon of the Infinite Tsukuyomi (nr_3163) hanging behind him on the left; its light
       is a crimson band across his eyes (multiplied in, so the iris, the toad pigment and every ink line stay untouched; only
       the white catch-lights take the moon's colour).  Urgent: the face lit from the moon side, the rest falling into the dark.
    A  (the bible's A) "1,000,000": the same Sage face on the right; on the left the crimson ringed moon (nr_3163) over the real
       cracked battlefield at night (nr_3050) with a few distant clone silhouettes on the plain (nr_3021's standing Sage clone,
       black against the moon, toad eyes lit); gold "1,000,000".  No plate by default (one number on the picture; P badge=True
       adds it).

Packaging rules (brief.md "## Packaging"): 1280x720, face 40-60 % of the frame height, text <= 3 words or one number, heavy black
outline, never over the face, each .jpg under 2 MB.
"""
from __future__ import annotations

import cv2
import numpy as np

from . import thumbnail as T
from .thumbnail_100000y import badge, fade_edge, grade, matte, over, put, rim, run, src
from .thumbnail_10000y import blur, disc, eye_glow, glow_at, golden, lum, rgbf, screen, text_block, to_img, vignette

ROOT = T.ROOT
W, H = T.W, T.H
T.FRANCHISE = "naruto"
OUT = ROOT / "releases/copycat/naruto-1000y-p4-s3"

YELLOW = (255, 214, 28)
WHITE = (255, 255, 255)
CRIMSON = (235, 30, 36)
EMBER = (255, 90, 10)
SAGE = (255, 140, 20)
USED = {}

YEARS_END = 775000                                 # where episode 3's counter stops


def years_badge(img, pos=(26, 22), scale=0.86, years=YEARS_END):
    """The segment's own plate: gold, YEARS TRAINED, progress 100,000 -> 1,000,000 (cfg_base _config.scoreboard)."""
    return badge(img, pos, scale, dict(start_years=years, style="gold", gold_from_start=True, moment_years=1000000,
                                       label="YEARS TRAINED", progress={"from": 100000, "to": 1000000}))


def still(vid, src_pt, dst, scale, border=cv2.BORDER_REFLECT_101):
    """A whole vault still on the canvas (source px `src_pt` lands on canvas `dst`); edges mirror real pixels, never smear."""
    img = src(vid).astype(np.float32) / 255
    M = np.float32([[scale, 0, dst[0] - src_pt[0] * scale], [0, scale, dst[1] - src_pt[1] * scale]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_AREA if scale < 1 else cv2.INTER_LANCZOS4, borderMode=border)


# ------------------------------------------------------------------------------------------------ sources (measured on the stills)
EYES_3023 = ((890, 368), (1127, 370))             # Sage Naruto's iris centres (nr_3023, 1920x1080); iris radius ~25 px
CATCH_3023 = ((876, 376), (1113, 379))            # the white catch-lights in the irises
MID_3023 = (1008, 369)
MOON_3163 = (950, 535, 440)                        # ringed moon centre + radius (nr_3163, 1912x1076)
# nr_3021: three Sage Mode clones in red cloaks; the right one stands full length, cloak blown out (the outline traced on it,
# the rubble behind his cloak and the wind streaks left out)
KEEP_3021 = [[(1335, 192), (1375, 140), (1440, 140), (1490, 200), (1490, 300), (1530, 400), (1560, 660), (1555, 800), (1520, 980),
              (1500, 1085), (1250, 1085), (1230, 950), (1090, 920), (1080, 880), (1200, 620), (1250, 480), (1295, 355),
              (1345, 300), (1355, 250)]]
BOX_3021 = (0.57, 0.05, 0.86, 1.0)
EYES_3021 = ((1415, 272), (1447, 267))
FEET_3021 = (1400, 1080)


def sky_moon(P):
    """nr_3163: the crimson ringed moon at (mx, my) with radius mr, its dark sky; a crimson halo; far right sinks to black."""
    sc = P["mr"] / MOON_3163[2]
    out = still("nr_3163", MOON_3163[:2], (P["mx"], P["my"]), sc)
    out = np.clip((out - 0.02) / 0.98, 0, 1)
    out = grade(out, 1.12, 1.25)
    out = glow_at(out, P["mx"], P["my"], P["mr"] * 1.25, CRIMSON, 0.35)
    edge = P["mx"] + (1912 - MOON_3163[0]) * sc                      # canvas x where the real frame ends (mirrored beyond)
    Xp = np.arange(W, dtype=np.float32)[None, :]
    return out * (1 - 0.92 * T.smooth((Xp - edge + 80) / 260))[..., None]


def sage_face(P, light_k=1.0):
    """nr_3023 cut out at (fx, fy) = canvas position of the point between the eyes, scale fs.  Crimson moonlight from the left:
    a key light multiplied over the face side nearer the moon and a band across the eyes (ink lines x anything = ink); the white
    catch-lights take the moon's colour.  Returns (rgb, alpha, eye canvas points)."""
    rgb, a = matte("nr_3023", erode=0.6)
    a = fade_edge(a, 1600, 1919)                                       # headband tail melts out instead of a cut at the frame
    col, al = put(rgb, a, MID_3023, (P["fx"], P["fy"]), P["fs"])
    col = golden(grade(col, 1.1, 1.12), 0.06)
    cv = lambda p: (P["fx"] + (p[0] - MID_3023[0]) * P["fs"], P["fy"] + (p[1] - MID_3023[1]) * P["fs"])
    eyes = [cv(e) for e in EYES_3023]
    Xp, Yp = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    # moon side lit crimson, far side falls into a deep crimson-violet shadow (never olive), chest falls off
    side = T.smooth((Xp - (P["fx"] - 80 * P["fs"])) / (440 * P["fs"]))[..., None]   # 0 on the moon side, 1 away from it
    down = T.smooth((Yp - (P["fy"] + 360 * P["fs"])) / (340 * P["fs"]))[..., None]
    key = rgbf(P.get("key_lit", (244, 178, 172))) * (1 - side) + rgbf(P.get("key_dark", (150, 92, 118))) * side
    key = key * (1 - 0.5 * down)
    # a band of moonlight across the eyes (multiplied: ink stays ink, the iris keeps its drawing)
    band = np.exp(-(((Yp - P["fy"]) / (90 * P["fs"])) ** 2))[..., None]
    bc = rgbf(P.get("band_col", (255, 158, 150))) * 1.16
    light = key * (1 - light_k * band * 0.6) + light_k * band * 0.6 * bc
    col = np.clip(col * light, 0, 1)
    # the catch-lights reflect the moon
    cm = np.zeros((H, W), np.float32)
    for c in CATCH_3023:
        x, y = cv(c)
        cm = np.maximum(cm, disc(x, y, 7 * P["fs"], (H, W)))
    cm = blur(cm, 0.8) * T.smooth((lum(col) - 0.55) / 0.2)
    col = col * (1 - cm[..., None]) + cm[..., None] * rgbf((255, 186, 182))
    return col, al, eyes


# ------------------------------------------------------------------------------------------------ C: 4 SECONDS LEFT (lead)
def thumb_c(P=None):
    P = dict(dict(mx=230, my=250, mr=360, fx=968, fy=280, fs=0.78, shade=0.4, badge=True), **(P or {}))
    USED["c"] = ["nr_3023 (Sage Naruto face)", "nr_3163 (crimson ringed moon)"] + (["badge 775,000"] if P["badge"] else [])
    Xp, Yp = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    out = sky_moon(P)
    col, al, eyes = sage_face(P)
    out = T.drop_shadow(out, al, 0.8, (14, 10), 26)
    out = glow_at(out, P["fx"] - 300 * P["fs"], P["fy"], 260, CRIMSON, 0.25, ry=320)
    out = over(out, col, al)
    out = rim(out, al, 5, 1, (255, 70, 60), 1.4, 1.8)                           # moon-side rim (left edge)
    pool = T.smooth(1 - Xp / 560) * T.smooth((Yp - 360) / 220)                  # dark under the type
    out = out * (1 - 0.55 * pool[..., None])
    out = vignette(out, 0.3)
    im = to_img(out)
    b4 = text_block(im, [("4", YELLOW, 400, 400, EMBER)], (22, 704), angle=-3, gap=-60, stroke=14, ref="bl")
    text_block(im, [("SECONDS", WHITE, 120, 400, CRIMSON), ("LEFT", YELLOW, 150, 400, EMBER)], (b4[2] + 8, 690), angle=-3,
               gap=-60, stroke=12, ref="bl")
    if P["badge"]:
        years_badge(im)
    return im.convert("RGB")


# ------------------------------------------------------------------------------------------------ A: 1,000,000
def battlefield(out, P):
    """nr_3050, the cracked battlefield at night: the plain under the moon, graded to crimson-black; its far ridge fades into
    the sky so the moon sets behind the hills."""
    hz = P["hz"]
    g = still("nr_3050", (640, 140), (640, hz), P.get("gs", 1.0))
    g = T.gradient_map(np.clip(g * 2.2, 0, 1), [[6, 3, 5], [46, 12, 14], [120, 38, 32], [200, 90, 66]])
    Yp = np.arange(H, dtype=np.float32)[:, None]
    land = T.smooth((Yp - (hz - 50)) / 70)
    return out * (1 - land[..., None]) + g * land[..., None]


def clone_row(out, P):
    """A few distant Sage clones (nr_3021's standing clone, some mirrored) on the plain, near-black against the moon (the yellow
    hair and red cloak just alive), a thin crimson rim from it, toad eyes lit."""
    rgb, a = matte("nr_3021", box=BOX_3021, keep=KEEP_3021, erode=1.0)
    rgb8 = (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    m = np.zeros((H, W), np.float32)
    for (x, y, s, flip) in P["clones"]:
        c, al = T.warp_rgba(rgb8, a, FEET_3021, (x, y), s, 0.0, flip)
        c = grade(c, 1.1, 1.3) * P.get("clone_lift", 0.13) * rgbf((255, 150, 130))
        out = T.drop_shadow(out, al, 0.5, (0, 0), 6)
        out = over(out, c, al)
        for d in ((2, 0), (-2, 0), (0, -2)):                               # backlit by the moon: a thin rim round the top
            out = rim(out, al, d[0], d[1], (255, 90, 60), 0.5, 1.0)
        for e in EYES_3021:
            ex = (FEET_3021[0] - e[0]) if flip else (e[0] - FEET_3021[0])
            m = np.maximum(m, disc(x + ex * s, y + (e[1] - FEET_3021[1]) * s, max(1.5, 7 * s), (H, W)))
    out = screen(out, (blur(m, 0.7) * 0.9)[..., None] * rgbf((255, 200, 90)))
    return eye_glow(out, m, SAGE, bloom=0.7, core=0.5)


def thumb_a(P=None):
    P = dict(dict(mx=330, my=300, mr=265, hz=470, fx=965, fy=300, fs=0.72, shade=0.3, badge=False,
                  clones=[(92, 478, 0.15, False), (200, 468, 0.115, True), (318, 482, 0.165, False), (452, 470, 0.125, True), (560, 474, 0.1, False)]), **(P or {}))
    USED["a"] = ["nr_3023 (Sage Naruto face)", "nr_3163 (crimson ringed moon)", "nr_3050 (cracked battlefield, night)",
                 "nr_3021 (a standing Sage clone, as distant silhouettes)"] + (["badge 775,000"] if P["badge"] else [])
    Xp, Yp = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    out = sky_moon(P)
    out = battlefield(out, P)
    out = clone_row(out, P)
    col, al, eyes = sage_face(P, light_k=0.6)
    out = T.drop_shadow(out, al, 0.8, (14, 10), 26)
    out = over(out, col, al)
    out = rim(out, al, 5, 1, (255, 70, 60), 1.3, 1.8)
    pool = T.smooth(1 - Xp / 700) * T.smooth((Yp - 480) / 200)
    out = out * (1 - 0.5 * pool[..., None])
    out = vignette(out, 0.3)
    im = to_img(out)
    text_block(im, [("1,000,000", YELLOW, 230, 700, EMBER)], (24, 702), angle=-3, gap=-60, stroke=13, ref="bl")
    if P["badge"]:
        years_badge(im)
    return im.convert("RGB")


BUILDERS = {"c": thumb_c, "a": thumb_a}


def main(argv=None):
    run(BUILDERS, OUT, USED, argv)


if __name__ == "__main__":
    main()
