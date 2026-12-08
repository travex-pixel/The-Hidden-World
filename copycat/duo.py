"""Duo / reaction layout: a comic-style split of two (or three) REAL frames.

Shot (edit.json)::

  {"type": "duo", "panels": [{"asset_id", "path", "crop": {"x","y","zoom"}, "grade": null|"night"|..., "speaker": "NARUTO"}, ...],
   "duo": {"variant": "side" | "diag" | "inset" | "trio", "big": 0, "react": 0.35, "tilt": -3.0,
           "speakers": [{"t0": s, "t1": s, "panel": k}, ...]}}

* panel ``big`` (default 0) is the large one: it fills the frame until the reaction; the others POP in over it at ``react`` (fraction of the
  shot, or seconds when > 1) with a scale overshoot and a white edge flash.  Inset: the reaction panel is a slightly tilted card top-right.
* every panel drifts slowly, neighbours in opposite directions; a thin dark gutter separates them.
* the active speaker's panel is edged in the speaker's caption colour (``speakers`` schedule, derived from the beats by the mapper);
  the others dim a little.
shot_overrides.json:  "b086#0": {"duo": {"variant": "side", "big": 1, "react": 0.4,
                                          "a": {"asset_id": "nr_1042", "crop": {"x": .5, "y": .45, "zoom": 1.3}, "speaker": "IRUKA"},
                                          "b": {"asset_id": "nr_1409", "crop": {...}, "speaker": "NARUTO"}}}
(``a`` is the left panel / the big one in "inset"; ``c`` adds a third in "trio".)
"""
from __future__ import annotations

import math

import cv2
import numpy as np
from PIL import Image

from .vfx import _rgb3, _scratch, _strip_rows, _view

GUT = 14
KEY = (8, 8, 10)


def _backout(u):
    c1 = 1.70158
    return 1 + (c1 + 1) * (u - 1) ** 3 + c1 * (u - 1) ** 2


def geometry(variant, n, big, W, H):
    """-> list of (polygon [(x,y)..], bbox) per panel, panel 0 = a, 1 = b, 2 = c, in 1080p-fraction of W,H."""
    sw = 0.615
    if variant == "inset":
        full = [(0, 0), (W, 0), (W, H), (0, H)]
        iw, ih = 0.30 * W, 0.37 * H
        x0, y0 = W - iw - 0.04 * W, 0.07 * H
        small = [(x0, y0), (x0 + iw, y0), (x0 + iw, y0 + ih), (x0, y0 + ih)]
        return [full, small] if big == 0 else [small, full]
    if variant == "trio":
        a = [(0, 0), (0.58 * W, 0), (0.52 * W, H), (0, H)]
        b = [(0.58 * W + GUT, 0), (W, 0), (W, 0.5 * H - GUT / 2), (0.55 * W + GUT, 0.5 * H - GUT / 2)]
        c = [(0.55 * W + GUT, 0.5 * H + GUT / 2), (W, 0.5 * H + GUT / 2), (W, H), (0.52 * W + GUT, H)]
        return [a, b, c]
    sk = 0.07 * W if variant == "diag" else 0.0          # lean of the gutter
    xc = sw * W if big == 0 else (1 - sw) * W
    left = [(0, 0), (xc + sk / 2, 0), (xc - sk / 2, H), (0, H)]
    right = [(xc + sk / 2 + GUT, 0), (W, 0), (W, H), (xc - sk / 2 + GUT, H)]
    return [left, right]


def _bbox(poly, W, H):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    return max(0, int(math.floor(min(xs)))), max(0, int(math.floor(min(ys)))), min(W, int(math.ceil(max(xs)))), min(H, int(math.ceil(max(ys))))


class DuoScene:
    def __init__(self, shot, W, H, fps, vig, colors=None):
        from .compositor import load_rgb, anime_grade, GRADES, grade_vignette, resize_to
        from .vfx import Power, seed_of
        self.W, self.H, self.fps, self.r = W, H, fps, H / 1080.0
        self.vig = vig
        self.shot = shot
        d = shot["duo"]
        self.d = d
        self.colors = colors or {}
        self.panels = shot["panels"]
        n = len(self.panels)
        self.variant = d.get("variant", "side")
        self.big = int(d.get("big", 0))
        self.tilt = float(d.get("tilt", -3.0))
        D = shot["end"] - shot["start"]
        rc = float(d.get("react", 0.35))
        self.react = rc if rc > 1.0 else rc * D
        self.speakers = d.get("speakers") or []
        self.geo = geometry(self.variant, n, self.big, 1920, 1080)
        self.geo = [[(x * self.r, y * self.r) for x, y in poly] for poly in self.geo]
        self.pw = []
        self.seed = seed_of(shot["id"], "duo")
        self.tiles = []
        for k, p in enumerate(self.panels):
            src = load_rgb(p["_abs_path"])
            poly = self.geo[k]
            x0, y0, x1, y1 = _bbox(poly, W, H)
            if k == self.big:                                    # the big panel is drawn over the whole frame (the others pop over it)
                x0, y0, x1, y1 = 0, 0, W, H
            bw, bh = x1 - x0, y1 - y0
            self.tiles.append(dict(src=src, bbox=(x0, y0, x1, y1), poly=poly, cache=None))
        self.gvig = None
        g = None
        for p in self.panels:
            g = p.get("grade") or g
        self.grades = [p.get("grade") for p in self.panels]
        self._prep = [None] * n
        self.GR, self.anime_grade, self.GV = GRADES, anime_grade, grade_vignette
        self.power = Power(shot.get("power"), shot["id"], W, H, fps, (0.5, 0.4))
        self._masks = {}                                           # polygon -> (mask, plan): see frame()

    # ---------------------------------------------------------------------------------------------
    def _prepared(self, k):
        if self._prep[k] is not None:
            return self._prep[k]
        t = self.tiles[k]
        src = t["src"]
        x0, y0, x1, y1 = t["bbox"]
        bw, bh = x1 - x0, y1 - y0
        iw, ih = src.size
        c = self.panels[k].get("crop") or {"x": 0.5, "y": 0.4, "zoom": 1.0}
        asp = bw / bh
        z = max(1.0, float(c.get("zoom", 1.0)))
        # cover window at zoom z (normalised), kept a little bigger than the visible window for the drift
        if iw / ih >= asp:
            wh, ww = 1.0, asp * ih / iw
        else:
            ww, wh = 1.0, iw / ih / asp
        ww, wh = ww / z, wh / z
        a = np.asarray(src, np.uint8)
        a = self.anime_grade(a)
        g = self.panels[k].get("grade")
        if g in self.GR:
            a = self.GR[g](a)
        im = Image.fromarray(np.ascontiguousarray(a))
        # scale the source so the cover window is ~ bbox * 1.12 pixels
        s = min(1.0, bw * 1.15 / max(1.0, ww * iw))
        if s < 1.0:
            im = im.resize((max(2, int(iw * s)), max(2, int(ih * s))), Image.LANCZOS)
        self._prep[k] = (im, ww, wh)
        return self._prep[k]

    def _focus_target(self, k):
        """Pixel (in the panel's bbox) where the crop focus should land: the middle of the panel's VISIBLE part."""
        t = self.tiles[k]
        x0, y0, x1, y1 = t["bbox"]
        vx0, vy0, vx1, vy1 = _bbox(t["poly"], self.W, self.H)
        return (vx0 + vx1) / 2 - x0, (vy0 + vy1) / 2 - y0

    def _render_panel(self, k, tt, D):
        t = self.tiles[k]
        x0, y0, x1, y1 = t["bbox"]
        bw, bh = x1 - x0, y1 - y0
        im, ww, wh = self._prepared(k)
        iw, ih = im.size
        c = self.panels[k].get("crop") or {"x": 0.5, "y": 0.4, "zoom": 1.0}
        u = min(max(tt / max(D, 0.5), 0.0), 1.0)
        dirn = 1 if k % 2 == 0 else -1
        push = 1.0 + 0.055 * (u if dirn > 0 else 1 - u)               # neighbours push / pull in opposition
        w2, h2 = ww / push, wh / push
        tx, ty = self._focus_target(k)
        fx, fy = float(c["x"]), float(c["y"])
        left = fx - (tx / bw) * w2 + dirn * (u - 0.5) * 0.035 * w2
        top = fy - (ty / bh) * h2 + (u - 0.5) * 0.02 * h2 * -dirn
        left = min(max(left, 0.0), 1 - w2)
        top = min(max(top, 0.0), 1 - h2)
        box = (left * iw, top * ih, (left + w2) * iw, (top + h2) * ih)
        return np.asarray(im.resize((bw, bh), Image.BICUBIC, box=box))

    def _mask(self, poly, shift=(0, 0), scale=1.0, centre=None, aa=True):
        W, H = self.W, self.H
        m = np.zeros((H, W), np.uint8)
        pts = np.array(poly, np.float64)
        if centre is not None:
            pts = centre + (pts - centre) * scale
        pts = np.round(pts * 16).astype(np.int32)
        cv2.fillConvexPoly(m, pts, 255, cv2.LINE_AA, 4)
        return m

    def _active(self, t):
        for s in self.speakers:
            if s["t0"] - 0.02 <= t <= s["t1"] + 0.15:
                return s["panel"]
        return None

    # ---------------------------------------------------------------------------------------------
    # frame(): the pixels of _frame_ref, bit for bit.  What the reference does with whole-frame float32 arrays is only
    # arithmetic where a panel's mask is partial:
    #   * mask 0            -> out * 1 + lay * 0: the pixel is left alone, so only the mask's bounding box is visited;
    #   * mask 255, alpha 1 -> out * 0 + lay * 1 = the panel pixel after dim / flash, a function of its uint8 value alone
    #                          (a 256-entry table built with the reference's own float32 operations);
    #   * anything else     -> the reference float32 expression, a strip of rows at a time (the anti-aliased edges).
    # The gutter under a popping panel is not blended where that panel then covers the pixel completely.  Masks depend only
    # on the polygon, so the few that a shot uses are kept (they are the same on every frame once a panel has landed).
    def _mask_plan(self, poly, scale=1.0, centre=None):
        """(mask, plan) of a polygon; plan = {strip: (y0, y1, a, f0, f1, b)}: the mask is zero outside columns [a, b) of the
        strip's rows and 255 on every row in [f0, f1)."""
        pts = np.array(poly, np.float64)
        if centre is not None:
            pts = centre + (pts - centre) * scale
        pts = np.round(pts * 16).astype(np.int32)
        key = pts.tobytes()
        hit = self._masks.get(key)
        if hit is not None:
            return hit
        W, H = self.W, self.H
        m = np.zeros((H, W), np.uint8)
        cv2.fillConvexPoly(m, pts, 255, cv2.LINE_AA, 4)
        plan = {}
        bx, by, bw, bh = cv2.boundingRect(m)
        S = _strip_rows(W)
        for j in range(by // S, (by + bh + S - 1) // S if bw else 0):
            ys, ye = j * S, min(H, j * S + S)
            ms = m[ys:ye, bx:bx + bw]
            cols = np.flatnonzero(ms.any(axis=0))
            if not cols.size:
                continue
            a, b = bx + int(cols[0]), bx + int(cols[-1]) + 1
            full = (ms == 255).all(axis=0)
            fc = np.flatnonzero(full)
            f0 = f1 = a
            if fc.size and full[fc[0]:fc[-1] + 1].all():
                f0, f1 = bx + int(fc[0]), bx + int(fc[-1]) + 1
            plan[j] = (ys, ye, a, f0, f1, b)
        if len(self._masks) >= 8:                                  # steady state needs 2 per popping panel
            self._masks.pop(next(iter(self._masks)))
        self._masks[key] = (m, plan)
        return m, plan

    def frame(self, i, n):
        W, H, r = self.W, self.H, self.r
        t = i / self.fps
        D = n / self.fps
        out = None
        act = self._active(t)
        order = [self.big] + [k for k in range(len(self.panels)) if k != self.big]
        keyrow = np.tile(np.array(KEY, np.float32), W)
        Bf, Af, Tf, Mf = _scratch(W, 0), _scratch(W, 1), _scratch(W, 2), _scratch(W, 3)
        for rank, k in enumerate(order):
            tile = self.tiles[k]
            e = t - (0.0 if rank == 0 else self.react + 0.12 * (rank - 1))
            if e < 0:
                continue
            u = e / 0.17
            sc = 0.62 + 0.38 * _backout(min(u, 1.0)) if rank and u < 1 else 1.0
            al = min(1.0, u / 0.5) if rank else 1.0
            img = self._render_panel(k, t, D)
            x0, y0, x1, y1 = tile["bbox"]
            poly = tile["poly"]
            cen = np.mean(np.array(poly, np.float64), axis=0)
            tilt = self.tilt if (self.variant == "inset" and rank) else 0.0
            dim = 1.0 if (act is None or act == k) else 0.86
            # what a fully covered pixel becomes: clip(out * 0 + lay * 1), lay = value * dim (then the pop's white flash)
            lay = np.arange(256, dtype=np.uint8).astype(np.float32) * dim
            flash = None
            if 0 <= e < 0.2 and rank:
                flash = 0.75 * (1 - e / 0.2) ** 1.5
                lay = lay * (1 - flash) + 255.0 * flash
            lut = np.clip(lay, 0, 255).astype(np.uint8)
            lut = None if np.array_equal(lut, np.arange(256)) else lut
            if rank == 0:                                          # the big panel owns the whole frame (mask 255 everywhere)
                if out is None and img.shape == (H, W, 3):
                    out = np.array(img) if lut is None else cv2.LUT(img, lut)
                    outv = out.reshape(H, W * 3)
                    poly_t = poly
                else:                                              # (never: rank 0 is drawn first, over the whole frame)
                    return self._frame_ref(i, n)
            else:
                if out is None:
                    return self._frame_ref(i, n)
                # panel layer + its mask ------------------------------------------------------------------
                if tilt or sc != 1.0:
                    layer = np.zeros((H, W, 3), np.uint8)
                    layer[y0:y1, x0:x1] = img
                    M = cv2.getRotationMatrix2D((float(cen[0]), float(cen[1])), tilt, sc)
                    src = cv2.warpAffine(layer, M, (W, H), flags=cv2.INTER_LINEAR)
                    ox = oy = 0
                    pts = np.array(poly, np.float64)
                    pts = (np.hstack([pts, np.ones((len(pts), 1))]) @ M.T)
                    poly_t = [tuple(p) for p in pts]
                else:
                    src, ox, oy = img, x0, y0
                    poly_t = poly
                m, plan = self._mask_plan(poly_t)
                if plan and src is img:                            # the layer is black outside the panel's box
                    ys_, ye_ = min(v[0] for v in plan.values()), max(v[1] for v in plan.values())
                    xa_, xb_ = min(v[2] for v in plan.values()), max(v[5] for v in plan.values())
                    if ys_ < y0 or ye_ > y1 or xa_ < x0 or xb_ > x1:
                        src = np.zeros((H, W, 3), np.uint8)
                        src[y0:y1, x0:x1] = img
                        ox = oy = 0
                solid = al == 1.0                                  # mask 255 then means "replace the pixel"
                # gutter ring under the popping panel -------------------------------------------------------
                m_g, plan_g = self._mask_plan(poly, scale=sc * (1 + 2.2 * GUT * r / max(1.0, (x1 - x0))), centre=cen)
                for j, (ys, ye, ga, _f0, _f1, gb) in plan_g.items():
                    segs = [(ga, gb)]
                    if solid and j in plan:
                        pf0, pf1 = plan[j][3], plan[j][4]
                        if pf1 > pf0:
                            segs = [(ga, min(gb, pf0)), (max(ga, pf1), gb)]
                    for xa, xb in segs:
                        if xb <= xa:
                            continue
                        nn, w = ye - ys, xb - xa
                        mg = _view(Mf, nn, w)
                        np.copyto(mg, m_g[ys:ye, xa:xb])
                        np.divide(mg, 255.0, out=mg)
                        np.multiply(mg, al, out=mg)
                        g3 = _rgb3(mg, _view(Tf, nn, w * 3))
                        kk = _view(Af, nn, w * 3)
                        np.multiply(g3, keyrow[:w * 3], out=kk)
                        np.subtract(1, g3, out=g3)
                        o = outv[ys:ye, xa * 3:xb * 3]
                        b = _view(Bf, nn, w * 3)
                        np.copyto(b, o)
                        np.multiply(b, g3, out=b)
                        np.add(b, kk, out=b)
                        np.copyto(o, b, casting="unsafe")
                # the panel ---------------------------------------------------------------------------------
                for j, (ys, ye, pa, pf0, pf1, pb) in plan.items():
                    if solid and pf1 > pf0:
                        segs = [(pa, pf0, False), (pf0, pf1, True), (pf1, pb, False)]
                    else:
                        segs = [(pa, pb, False)]
                    for xa, xb, full in segs:
                        if xb <= xa:
                            continue
                        sv = src[ys - oy:ye - oy, xa - ox:xb - ox]
                        if full:
                            out[ys:ye, xa:xb] = sv if lut is None else cv2.LUT(sv, lut)
                            continue
                        nn, w = ye - ys, xb - xa
                        mf = _view(Mf, nn, w)
                        np.copyto(mf, m[ys:ye, xa:xb])
                        np.divide(mf, 255.0, out=mf)
                        np.multiply(mf, al, out=mf)
                        m3 = _rgb3(mf, _view(Tf, nn, w * 3))
                        la = _view(Af, nn, w * 3)
                        np.copyto(la.reshape(nn, w, 3), sv)
                        np.multiply(la, dim, out=la)
                        if flash is not None:
                            np.multiply(la, 1 - flash, out=la)
                            np.add(la, 255.0 * flash, out=la)
                        np.multiply(la, m3, out=la)
                        np.subtract(1, m3, out=m3)
                        o = outv[ys:ye, xa * 3:xb * 3]
                        b = _view(Bf, nn, w * 3)
                        np.copyto(b, o)
                        np.multiply(b, m3, out=b)
                        np.add(b, la, out=b)
                        np.clip(b, 0, 255, out=b)
                        np.copyto(o, b, casting="unsafe")
            if rank == 0 and t < self.react:                      # before the reaction pops, the big panel is the whole frame
                poly_t = [(2, 2), (W - 3, 2), (W - 3, H - 3), (2, H - 3)]
            pts = np.round(np.array(poly_t) * 16).astype(np.int32).reshape(-1, 1, 2)
            if act == k:
                sp = self.panels[k].get("speaker") or ""
                col = self.colors.get(sp.upper(), (255, 255, 255))
                cv2.polylines(out, [pts], True, tuple(int(c) for c in col), max(3, int(round(8 * r))), cv2.LINE_AA, 4)
            elif rank or self.variant == "inset":
                cv2.polylines(out, [pts], True, KEY, max(2, int(round(3 * r))), cv2.LINE_AA, 4)
        if out is None:
            return self._frame_ref(i, n)
        fr = np.ascontiguousarray(out)
        cv2.multiply(fr, self.vig, dst=fr, scale=1 / 255.0)
        if self.power:
            fr = self.power.apply(fr, i, n, None)
        return fr

    def _frame_ref(self, i, n):
        """The reference composition (whole-frame float32 blends).  ``frame`` draws exactly these pixels with less work."""
        W, H, r = self.W, self.H, self.r
        t = i / self.fps
        D = n / self.fps
        out = np.empty((H, W, 3), np.uint8)
        out[:] = KEY
        act = self._active(t)
        order = [self.big] + [k for k in range(len(self.panels)) if k != self.big]
        for rank, k in enumerate(order):
            tile = self.tiles[k]
            e = t - (0.0 if rank == 0 else self.react + 0.12 * (rank - 1))
            if e < 0:
                continue
            u = e / 0.17
            sc = 0.62 + 0.38 * _backout(min(u, 1.0)) if rank and u < 1 else 1.0
            al = min(1.0, u / 0.5) if rank else 1.0
            img = self._render_panel(k, t, D)
            x0, y0, x1, y1 = tile["bbox"]
            poly = tile["poly"]
            cen = np.mean(np.array(poly, np.float64), axis=0)
            tilt = self.tilt if (self.variant == "inset" and rank) else 0.0
            if rank:                                                  # gutter ring under the popping panel
                m_g = self._mask(poly, scale=sc * (1 + 2.2 * GUT * r / max(1.0, (x1 - x0))), centre=cen)
                m_g = m_g.astype(np.float32)[..., None] / 255.0 * al
                out[:] = (out * (1 - m_g) + np.array(KEY, np.float32) * m_g).astype(np.uint8)
            layer = np.zeros((H, W, 3), np.uint8)
            layer[y0:y1, x0:x1] = img
            if tilt or sc != 1.0:
                M = cv2.getRotationMatrix2D((float(cen[0]), float(cen[1])), tilt, sc)
                layer = cv2.warpAffine(layer, M, (W, H), flags=cv2.INTER_LINEAR)
                pts = np.array(poly, np.float64)
                pts = (np.hstack([pts, np.ones((len(pts), 1))]) @ M.T)
                poly_t = [tuple(p) for p in pts]
                m = self._mask(poly_t)
            else:
                poly_t = poly
                m = self._mask(poly)
            if rank == 0:                                          # the big panel owns the whole frame until the reaction pops over it
                m = np.full((H, W), 255, np.uint8)
            mf = (m.astype(np.float32) / 255.0 * al)[..., None]
            dim = 1.0 if (act is None or act == k) else 0.86
            lay = layer.astype(np.float32) * dim
            if 0 <= e < 0.2 and rank:
                a = 0.75 * (1 - e / 0.2) ** 1.5
                lay = lay * (1 - a) + 255.0 * a
            out[:] = np.clip(out * (1 - mf) + lay * mf, 0, 255).astype(np.uint8)
            if rank == 0 and t < self.react:                      # before the reaction pops, the big panel is the whole frame
                poly_t = [(2, 2), (W - 3, 2), (W - 3, H - 3), (2, H - 3)]
            pts = np.round(np.array(poly_t) * 16).astype(np.int32).reshape(-1, 1, 2)
            if act == k:
                sp = self.panels[k].get("speaker") or ""
                col = self.colors.get(sp.upper(), (255, 255, 255))
                cv2.polylines(out, [pts], True, tuple(int(c) for c in col), max(3, int(round(8 * r))), cv2.LINE_AA, 4)
            elif rank or self.variant == "inset":
                cv2.polylines(out, [pts], True, KEY, max(2, int(round(3 * r))), cv2.LINE_AA, 4)
        fr = np.ascontiguousarray(out)
        cv2.multiply(fr, self.vig, dst=fr, scale=1 / 255.0)
        if self.power:
            fr = self.power.apply(fr, i, n, None)
        return fr
