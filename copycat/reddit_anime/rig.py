"""Three-state mouth rig (CLOSED / HALF / WIDE) for baked-in sprite mouths.

    python -m copycat.reddit_anime.rig <episode> [--pose boy_nervous ...]

Input:  assets/<pose>.png (never modified) + rig/mouth_calibration.json (mouth box in source px) + production.json "rig" block.
Output: generated/rig/<pose>/  base.png (clean or original face), closed.png / half.png / wide.png (transparent overlays, aligned
        to the source canvas, so they inherit every sprite transform), mask.png (mouth matte), rig.json, qa.png.

Method (no ellipse stamps, no face stretching):

* mouth matte: colour distance from the skin sampled in a ring round the box -> component under the box centre -> holes filled.
* every image column of the mouth is split into a TOP band (upper outline + upper teeth), an INTERIOR (throat / tongue) and a
  BOTTOM band (lower outline). A state with openness k re-assembles each column from the ORIGINAL pixels: the top band stays
  where it is, the interior is resampled to k x its height, the bottom band slides rigidly (line weight preserved). k = 0 closes
  the lips into one line (the two outlines overlap). All column parameters are smoothed across x, sampling is sub-pixel.
* ``mode: "open"`` (mouth drawn open): the base is the sprite with the mouth inpainted from the surrounding skin (OpenCV Telea,
  1.5 px feather) so a smaller mouth never shows the old one underneath.
* ``mode: "teeth"`` (clenched teeth, e.g. inside a beard): the original is CLOSED; HALF / WIDE split the teeth along the seam
  between the rows, insert a dark gap and slide the lower teeth + lower lip down, tapering to zero at the corners so the
  surrounding beard / mustache never moves. The base stays the original sprite (the overlay always covers the old mouth).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .episode import Episode

STATES = ("closed", "half", "wide")


def load_rgba(p: Path) -> np.ndarray:
    return np.asarray(Image.open(p).convert("RGBA")).astype(np.float32) / 255.0


def save_rgba(p: Path, x: np.ndarray):
    Image.fromarray(np.clip(np.round(x * 255), 0, 255).astype(np.uint8), "RGBA").save(p, optimize=True)


def lum(rgb):
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def gsmooth(v: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian smoothing of a 1-D profile that ignores NaNs."""
    v = np.asarray(v, np.float64)
    ok = ~np.isnan(v)
    if not ok.any():
        return v
    r = int(max(1, round(3 * sigma)))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    num = np.convolve(np.where(ok, v, 0), k, "same")
    den = np.convolve(ok.astype(float), k, "same")
    out = num / np.maximum(den, 1e-9)
    out[den < 1e-6] = np.nan
    return out


# --------------------------------------------------------------------------------------------- matte

def skin_colour(rgba: np.ndarray, box) -> np.ndarray:
    x0, y0, x1, y1 = box
    H, W = rgba.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    outer = (xx >= x0 - 22) & (xx <= x1 + 22) & (yy >= y0 - 22) & (yy <= y1 + 22)
    inner = (xx >= x0 - 3) & (xx <= x1 + 3) & (yy >= y0 - 3) & (yy <= y1 + 3)
    ring = outer & ~inner & (rgba[..., 3] > 0.95)
    px = rgba[ring][:, :3]
    L = lum(px)
    sat = px.max(1) - px.min(1)
    px = px[(L > 0.45) & (L < 0.95) & (sat > 0.12) & (px[:, 0] > px[:, 2])]
    return np.median(px, axis=0)


def mouth_matte(rgba: np.ndarray, box, spec: dict) -> np.ndarray:
    """Soft matte (0..1) of the mouth: outline + interior, full source size."""
    H, W = rgba.shape[:2]
    x0, y0, x1, y1 = box
    p = int(spec.get("pad", 4))
    skin = skin_colour(rgba, box)
    rgb = rgba[..., :3]
    d = np.sqrt(((rgb - skin) ** 2).sum(-1)) * 255
    lo, hi = spec.get("dist", [16, 42])
    soft = np.clip((d - lo) / (hi - lo), 0, 1)
    region = np.zeros((H, W), bool)
    region[y0 - p:y1 + p + 1, x0 - p:x1 + p + 1] = True
    hard = ((soft > 0.5) & region).astype(np.uint8)
    hard = cv2.morphologyEx(hard, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    n, lab = cv2.connectedComponents(hard, connectivity=8)
    seed = spec.get("seed") or [(x0 + x1) // 2, (y0 + y1) // 2]
    sid = lab[int(seed[1]), int(seed[0])]
    if sid == 0:                                                     # seed on a gap: take the largest component in the box
        sid = int(np.argmax(np.bincount(lab[region].ravel(), minlength=n)[1:]) + 1)
    comp = (lab == sid).astype(np.uint8)
    ff = comp.copy()
    m = np.zeros((H + 2, W + 2), np.uint8)
    cv2.floodFill(ff, m, (0, 0), 1)
    filled = comp | (1 - ff)                                         # holes inside the mouth
    for poly in spec.get("cut", []):                                 # hand polygons (source px) removed from the matte
        cv2.fillPoly(filled, [np.int32(poly)], 0)
    dil = cv2.dilate(filled, np.ones((3, 3), np.uint8))
    a = np.where(filled > 0, 1.0, np.where(dil > 0, soft, 0.0)).astype(np.float32)
    return a


# --------------------------------------------------------------------------------------------- column model

def classify(rgb: np.ndarray) -> dict:
    L = lum(rgb)
    mx, mn = rgb.max(-1), rgb.min(-1)
    return {"ink": (mx < 0.30) & (mx - mn < 0.16), "teeth": (mn > 0.70) & (mx - mn < 0.20) & (L > 0.78), "L": L}


def column_model(rgba: np.ndarray, a: np.ndarray, spec: dict) -> dict:
    """Per column x of the matte: y_top, y_bot, top band end c0, bottom band start c1 (and seam s for teeth mode)."""
    H, W = a.shape
    cls = classify(rgba[..., :3])
    xs = np.nonzero((a > 0.5).any(0))[0]
    xa, xb = int(xs.min()), int(xs.max())
    n = xb - xa + 1
    yt, yb, c0, c1, seam, tink = (np.full(n, np.nan) for _ in range(6))
    has_teeth = np.zeros(n, bool)
    for i, x in enumerate(range(xa, xb + 1)):
        col = np.nonzero(a[:, x] > 0.5)[0]
        if len(col) < 3:
            continue
        t, b = col.min(), col.max()
        yt[i], yb[i] = t, b
        ink, teeth = cls["ink"][t:b + 1, x], cls["teeth"][t:b + 1, x]
        top_ok = ink | teeth
        k = 0
        while k < len(top_ok) and (top_ok[k] or (k + 1 < len(top_ok) and top_ok[k + 1] and k < 3)):
            k += 1
        j = len(ink) - 1
        while j >= 0 and (ink[j] or (j - 1 >= 0 and ink[j - 1] and len(ink) - j < 3)):
            j -= 1
        c0[i], c1[i] = t + k, t + j + 1
        r = 0
        while r < len(ink) and ink[r]:
            r += 1
        tink[i] = r if r else np.nan
        if spec.get("mode") == "teeth":                              # darkest row strictly inside the white teeth span
            tw = np.nonzero(teeth)[0]
            has_teeth[i] = len(tw) >= 4
            if len(tw) >= 6:
                lo_, hi_ = tw.min() + 2, tw.max() - 2
                Lc = cls["L"][t + lo_:t + hi_ + 1, x]
                if len(Lc) > 2 and Lc.min() < 0.70:
                    seam[i] = t + lo_ + int(np.argmin(Lc)) + 0.5
    if spec.get("mode") == "teeth":                                  # one smooth seam curve through the detected points
        ok = ~np.isnan(seam)
        xs_ = np.arange(n)
        if ok.sum() >= 6:
            cf = np.polyfit(xs_[ok], seam[ok], 2)
            res = np.abs(np.polyval(cf, xs_[ok]) - seam[ok])
            keep = res < max(2.5, np.percentile(res, 75) * 1.5)
            cf = np.polyfit(xs_[ok][keep], seam[ok][keep], 2)
            tt = np.nonzero(has_teeth)[0]
            seam = np.where((xs_ >= tt.min()) & (xs_ <= tt.max()), np.polyval(cf, xs_), np.nan)
            spec = {**spec, "_teeth_span": [int(tt.min()), int(tt.max())]}
    sig = float(spec.get("smooth", 2.5))
    out = {"xa": xa, "xb": xb, "yt": yt, "yb": yb, "tink": tink}
    for k, v in (("c0", c0), ("c1", c1), ("seam", seam)):
        v = v if k == "seam" else gsmooth(v, sig)
        out[k] = v
    inner = out["c1"] - out["c0"]
    out["inner"] = np.where(np.isnan(inner), 0, np.clip(inner, 0, None))
    # how much a column may move: 1 in the middle of the mouth, easing to 0 at the corners
    u = np.linspace(0, 1, n)
    if spec.get("_teeth_span"):                                     # teeth mode tapers over the teeth span, not the matte
        a_, b_ = spec["_teeth_span"]
        u = np.clip((np.arange(n) - a_) / max(b_ - a_, 1), 0, 1)
    taper = np.clip(np.minimum(u, 1 - u) / float(spec.get("taper", 0.18)), 0, 1)
    out["taper"] = taper * taper * (3 - 2 * taper)
    return out


def remap_state(rgba: np.ndarray, a: np.ndarray, cm: dict, k: float, spec: dict) -> np.ndarray:
    """RGBA overlay (source canvas) of the mouth at openness k, built column by column from the original pixels."""
    H, W = a.shape
    src = np.dstack([rgba[..., :3] * a[..., None], a])               # premultiplied, matte as alpha
    out = np.zeros((H, W, 4), np.float32)
    ys = np.arange(H, dtype=np.float32)
    overlap = float(spec.get("close_overlap", 0.55))
    gap_rgb = np.array(spec.get("gap_rgb", [0.22, 0.07, 0.07]), np.float32)
    for i, x in enumerate(range(cm["xa"], cm["xb"] + 1)):
        if np.isnan(cm["yt"][i]):
            continue
        col = src[:, x]
        t, b = cm["yt"][i], cm["yb"][i]
        if spec.get("mode") == "teeth":
            s = cm["seam"][i]
            g = float(spec.get("max_gap", 12)) * k * cm["taper"][i]
            if np.isnan(s) or g < 0.05:
                out[:, x] = col
                continue
            # output row y samples: y < s -> y ; s <= y < s+g -> gap ; y >= s+g -> y-g
            yy = np.where(ys < s, ys, np.where(ys < s + g, np.nan, ys - g))
            v = sample_col(col, yy)
            inside = (ys >= s) & (ys < s + g)
            # dark mouth interior with a soft shade towards the teeth edges
            e = np.clip(np.minimum(ys - s, s + g - ys) / max(g * 0.5, 1e-3), 0, 1)[:, None]
            gc = gap_rgb[None] * (0.55 + 0.45 * e)
            v[inside] = np.concatenate([gc[inside], np.ones((inside.sum(), 1), np.float32)], 1)
            out[:, x] = v
            continue
        c0, c1 = cm["c0"][i], cm["c1"][i]
        if np.isnan(c0) or np.isnan(c1) or c1 - c0 < 0.5:
            out[:, x] = col
            continue
        L = c1 - c0
        kk = 1.0 + (k - 1.0) * cm["taper"][i] ** 0.35 if k > 1 else k
        Lk = L * kk
        shift = Lk - L                                               # bottom band moves by this (negative = up)
        if k == 0:
            shift -= overlap * min(c0 - t, b - c1 + 1, 4.0)
        # output rows: [t, c0) top band in place; [c0, c0+Lk) interior resampled; [c0+Lk, b+shift] bottom band
        yy = np.where(ys < c0, ys, np.where(ys < c0 + max(Lk, 0), c0 + (ys - c0) / max(kk, 1e-6), ys - shift))
        v = sample_col(col, yy)
        if k == 0:                                                  # closed: draw the bottom band OVER the top band (one line)
            bot = sample_col(col, ys - shift)
            bot[ys - shift < c1 - 0.5] = 0
            top = sample_col(col, ys)
            top[ys >= c0] = 0
            v = bot + top * (1 - bot[:, 3:4])
        out[:, x] = v
    return out


def closed_stroke(rgba: np.ndarray, a: np.ndarray, cm: dict, spec: dict) -> np.ndarray:
    """CLOSED for open-drawn mouths: one anti-aliased ink stroke along the (smoothed) upper-lip line, the original outline's
    weight and colour, tapering into the corners where it bends toward the mouth's mid-line (premultiplied RGBA overlay)."""
    from PIL import Image as _I, ImageDraw as _D
    H, W = a.shape
    cls = classify(rgba[..., :3])
    inkpx = rgba[..., :3][cls["ink"] & (a > 0.9)]
    ink = np.median(inkpx, 0) if len(inkpx) else np.array([0.1, 0.07, 0.07])
    w = float(spec.get("stroke", np.nanmedian(cm["tink"]) * 1.05))
    n = cm["xb"] - cm["xa"] + 1
    m = float(spec.get("corner_inset", 0.06))
    m = max(m, (1 - float(spec.get("closed_span", 1.0))) / 2)
    i0, i1 = int(n * m), int(n * (1 - m))
    yt = gsmooth(cm["yt"], 3.0)
    yb = gsmooth(cm["yb"], 3.0)
    mid = (yt + yb) / 2
    top = yt + w / 2
    tp = cm["taper"]
    yc = top * tp + mid * (1 - tp) * 0.55 + top * (1 - tp) * 0.45
    yc = gsmooth(yc, 2.0) + float(spec.get("drop", 0.0))
    fl = float(spec.get("closed_flatten", 1.0))
    if fl != 1.0:                                                   # keep the slant, reduce the bend
        xv = np.arange(n)
        ok = ~np.isnan(yc)
        tr = np.polyval(np.polyfit(xv[ok], yc[ok], 1), xv)
        yc = tr + (yc - tr) * fl
    S = 4
    xs = np.arange(i0, i1 + 1)
    u = (xs - i0) / max(i1 - i0, 1)
    half = w / 2 * (0.35 + 0.65 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.5)
    up = [((cm["xa"] + x + 0.5) * S, (yc[x] - h) * S) for x, h in zip(xs, half)]
    dn = [((cm["xa"] + x + 0.5) * S, (yc[x] + h) * S) for x, h in zip(xs[::-1], half[::-1])]
    x0, x1 = cm["xa"] - 4, cm["xb"] + 5
    y0, y1 = int(np.nanmin(yt)) - 6, int(np.nanmax(yb)) + 6
    im = _I.new("L", ((x1 - x0) * S, (y1 - y0) * S), 0)
    _D.Draw(im).polygon([(px - x0 * S, py - y0 * S) for px, py in up + dn], fill=255)
    al = np.asarray(im.resize((x1 - x0, y1 - y0), _I.LANCZOS)).astype(np.float32) / 255.0
    out = np.zeros((H, W, 4), np.float32)
    out[y0:y1, x0:x1, 3] = al
    out[y0:y1, x0:x1, :3] = ink[None, None] * al[..., None]
    return out


def scaled_mouth(rgba: np.ndarray, a: np.ndarray, scale) -> np.ndarray:
    """The original mouth (premultiplied, matte alpha) scaled by (sx, sy) about its upper-lip centre: a smaller copy of the
    artist's own mouth on the clean base (line weight shrinks with it, so keep sx, sy >= ~0.5)."""
    H, W = a.shape
    ys, xs = np.nonzero(a > 0.5)
    cx, cy = float(xs.mean()), float(ys.min())
    sx, sy = scale
    M = np.float32([[sx, 0, cx - sx * cx], [0, sy, cy - sy * cy]])
    src = np.dstack([rgba[..., :3] * a[..., None], a]).astype(np.float32)
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_AREA if min(sx, sy) < 1 else cv2.INTER_LINEAR, borderValue=0)


def sample_col(col: np.ndarray, yy: np.ndarray) -> np.ndarray:
    """Linear sampling of one premultiplied RGBA column at fractional rows (NaN / outside -> transparent)."""
    H = col.shape[0]
    ok = ~np.isnan(yy) & (yy >= 0) & (yy <= H - 1)
    y = np.where(ok, yy, 0)
    y0 = np.floor(y).astype(int)
    y1 = np.minimum(y0 + 1, H - 1)
    f = (y - y0)[:, None]
    v = col[y0] * (1 - f) + col[y1] * f
    v[~ok] = 0
    return v.astype(np.float32)


def clean_base(rgba: np.ndarray, a: np.ndarray, spec: dict) -> np.ndarray:
    """Sprite with the mouth removed: Telea inpaint from the surrounding skin, feathered 1.5 px into the original."""
    rgb8 = np.clip(rgba[..., :3] * 255, 0, 255).astype(np.uint8)
    m = (a > 0.02).astype(np.uint8)
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(spec.get("grow", 2)) + 1,) * 2))
    for poly in spec.get("protect", []):                             # never repaint these (hand / chin line / hair)
        cv2.fillPoly(m, [np.int32(poly)], 0)
    inp = cv2.inpaint(rgb8, m, float(spec.get("radius", 7)), cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    if spec.get("inpaint_blur", 1.2):                               # Telea leaves streaks; skin is flat cel shading
        bl = cv2.GaussianBlur(inp, (0, 0), float(spec.get("inpaint_blur", 1.2)))
        inp = np.where(m[..., None] > 0, bl, inp)
    f = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)
    f = np.maximum(f, m.astype(np.float32) * 0.999)
    f = np.clip(f * 1.6, 0, 1)[..., None]
    out = rgba.copy()
    out[..., :3] = rgba[..., :3] * (1 - f) + inp * f
    return out


def composite(base: np.ndarray, ov_premul: np.ndarray) -> np.ndarray:
    """base (straight RGBA) + premultiplied overlay -> straight RGBA."""
    a = ov_premul[..., 3:4]
    rgb = base[..., :3] * base[..., 3:4] * (1 - a) + ov_premul[..., :3]
    al = base[..., 3:4] * (1 - a) + a
    return np.dstack([rgb / np.maximum(al, 1e-6), al])


def straight(prem: np.ndarray) -> np.ndarray:
    a = prem[..., 3:4]
    return np.dstack([prem[..., :3] / np.maximum(a, 1e-6), a])


# --------------------------------------------------------------------------------------------- driver

def build_pose(ep: Episode, pose: str, spec: dict, box, log=print) -> dict:
    rgba = load_rgba(ep.asset(pose))
    a = mouth_matte(rgba, box, spec)
    cm = column_model(rgba, a, spec)
    d = ep.gen / "rig" / pose
    d.mkdir(parents=True, exist_ok=True)
    mode = spec.get("mode", "open")
    base = clean_base(rgba, a, spec) if mode == "open" else rgba.copy()
    ks = spec.get("k", {"closed": 0.0, "half": 0.45, "wide": 1.0} if mode == "open" else {"closed": 0.0, "half": 0.5, "wide": 1.0})
    save_rgba(d / "base.png", base)
    Image.fromarray((a * 255).astype(np.uint8)).save(d / "mask.png")
    states = {}
    for st in STATES:
        if mode == "open" and float(ks[st]) == 0.0 and spec.get("closed", "stroke") == "stroke":
            ov = closed_stroke(rgba, a, cm, spec)
        elif st == "half" and spec.get("half_scale"):
            ov = scaled_mouth(rgba, a, spec["half_scale"])
        else:
            ov = remap_state(rgba, a, cm, float(ks[st]), spec)
        save_rgba(d / f"{st}.png", straight(ov))
        ys, xs = np.nonzero(ov[..., 3] > 0.01)
        states[st] = {"k": ks[st], "bbox": [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None}
    xs = np.nonzero(a > 0.5)
    anchor = [float(xs[1].mean()), float(xs[0].min())]
    rec = {"pose": pose, "mode": mode, "source": str(ep.asset(pose).relative_to(ep.root)), "canvas": [rgba.shape[1], rgba.shape[0]],
           "calibration_box": list(box), "mouth_bbox": [int(xs[1].min()), int(xs[0].min()), int(xs[1].max()) + 1, int(xs[0].max()) + 1],
           "anchor_upper_lip": [round(anchor[0], 1), round(anchor[1], 1)], "states": states,
           "original_state": "closed" if mode == "teeth" else "wide" if abs(ks["wide"] - 1.0) < 1e-6 else None,
           "base": "inpainted (mouth removed)" if mode == "open" else "original sprite (overlays always cover the mouth)",
           "spec": spec}
    (d / "rig.json").write_text(json.dumps(rec, indent=1))
    qa_sheet(d, rgba, base, box, log)
    log(f"  {pose}: mode={mode} mouth={rec['mouth_bbox']} states={{{', '.join(f'{k}:{v['k']}' for k, v in states.items())}}}")
    return rec


def qa_sheet(d: Path, rgba, base, box, log=print):
    """Zoomed review strip: original | clean base | closed | half | wide (4x nearest), on mid-grey."""
    x0, y0, x1, y1 = box
    p = 40
    crop = (max(0, x0 - p), max(0, y0 - p), x1 + p, y1 + p)
    tiles = [("original", rgba), ("base", base)]
    for st in STATES:
        tiles.append((st, composite(base, prem(load_rgba(d / f"{st}.png")))))
    from PIL import ImageDraw
    s = 3
    ims = []
    for name, im in tiles:
        c = im[crop[1]:crop[3], crop[0]:crop[2]]
        bg = np.full(c.shape[:2] + (3,), 0.5, np.float32)
        rgb = c[..., :3] * c[..., 3:4] + bg * (1 - c[..., 3:4])
        t = Image.fromarray((rgb * 255).astype(np.uint8)).resize(((crop[2] - crop[0]) * s, (crop[3] - crop[1]) * s), Image.LANCZOS)
        ImageDraw.Draw(t).text((6, 4), name, fill=(255, 255, 0))
        ims.append(t)
    sheet = Image.new("RGB", (sum(i.width for i in ims) + 4 * (len(ims) - 1), ims[0].height), (20, 20, 20))
    x = 0
    for i in ims:
        sheet.paste(i, (x, 0))
        x += i.width + 4
    sheet.save(d / "qa.png")


def prem(x):
    return np.dstack([x[..., :3] * x[..., 3:4], x[..., 3:4]])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--pose", nargs="*")
    a = ap.parse_args(argv)
    ep = Episode(a.episode)
    cal = json.loads((ep.root / "rig" / "mouth_calibration.json").read_text())["sprites"]
    specs = ep.production.get("rig", {})
    recs = {}
    for pose, spec in specs.items():
        if a.pose and pose not in a.pose:
            continue
        box = spec.get("box") or cal[f"{pose}.png"]["mouthBox"]
        recs[pose] = build_pose(ep, pose, spec, box)
    return recs


if __name__ == "__main__":
    main()
