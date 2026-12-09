"""Kinetic captions (opt-in: ``_config.captions: "kinetic"`` -> edit.json ``"caption_style": "kinetic"``).

Short pages (2-6 words, at most 2 lines) centred in the lower third, big heavy type with a thick dark outline and a
soft drop shadow; the word being spoken is lit in the speaker's colour (warm yellow for the narrator and for pale
speaker colours); CAPS words and the first word of a shouted sentence pop (scale up, settle).  Word times come from
``build/copycat/<id>/audio/words.json`` (``python -m copycat.words <id>``); without it each caption's words are
estimated by syllables (``words.estimate_words``).

The compositor calls this only when the edit asks for it: ``kinetic_caps(edit)`` replaces the caption list (each page
is a caption dict with ``start`` / ``end`` and a ``kin`` block) and ``CaptionPainter.draw`` hands pages to
``painter(W, H).draw``.  Edits without the key render exactly as before.

Review: ``python -m copycat.captions_kinetic review <project> START END [--out DIR]`` renders that window of the edit
with kinetic captions (picture + the beats' own dialogue clips) to ``DIR/review.mp4`` plus stills.
"""
from __future__ import annotations

import argparse
import colorsys
import hashlib
import json
import math
import os
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .fonts import font

ROOT = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------- style (1080p design px; scaled by H/1080)
FONT, SIZE = "anton", 96            # heavy condensed caps: big on a phone (cap height 84 px = 16 px at 360 px wide)
UPPER = True
LINE_H = 1.0                         # line pitch in em
SPACE = 0.24                         # word gap in em
STROKE = 9                           # outline px (each side)
SHADOW = (0, 7, 9, 0.78)             # dx, dy, blur, opacity
GLOW = (12, 0.36)                    # wide soft dark halo (blur, opacity): text holds on white / busy frames
ONE_LINE_W = 0.74                    # a page goes on one line when it fits this share of the width (most pages)
TWO_LINE_SCALE = 0.80                # longer pages: two balanced lines at this size, so the block stays in the band
BAND_TOP = 780                       # 1080p px: nothing above (end-scene rectangles end at 777, CONTRACT section 26)
BOTTOM = 0.880                       # baseline-ish bottom of the last line (share of H); stays above the bottom 6 %
SAFE_BOTTOM = 0.94                   # nothing drawn below this (YouTube progress bar)
LABEL_FONT, LABEL_SIZE, LABEL_TRACK = "bebas", 54, 4.0
WHITE = (255, 255, 255)
INK = (10, 9, 14)
NARRATOR_HL = (255, 212, 58)         # warm yellow
LEAD = 0.06                          # a word lights this much before its onset (reads as on time)
PAGE_LEAD = 0.12                     # a page appears this much before its first word
HOLD = 0.35                          # a page stays this long after its last word ends...
JOIN = 0.6                           # ...or until the next page when that comes within this gap (hand-over, no blank)
MAX_WORDS, TARGET_WORDS = 6, 4
BREAK_GAP = 0.45                     # a pause this long inside a clause starts a new page
ENTER_F, EXIT_F, HL_F = 4, 5, 2      # frames: page entrance, page fade-out, highlight cross-fade
POP_CAPS, POP_SHOUT, POP_SETTLE = 1.30, 1.20, 1.08
POP_RISE, POP_FALL = 0.075, 0.22     # seconds: up to the peak, then down to the settle size
VERSION = "k1"


def _code_stamp() -> str:
    return hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:10]


# --------------------------------------------------------------------------- colours
def highlight_colour(speaker: str, colours: dict) -> tuple:
    """The lit-word colour: the speaker's colour made bright enough to read on the dark outline; narrator and pale
    (near-white / grey) speaker colours use warm yellow."""
    sp = (speaker or "NARRATOR").upper()
    c = colours.get(sp)
    if sp == "NARRATOR" or not c:
        return NARRATOR_HL
    h, l, s = colorsys.rgb_to_hls(*[v / 255 for v in c])
    if s < 0.35 or (l > 0.8 and s < 0.6):
        return NARRATOR_HL
    l = min(max(l, 0.58), 0.70)
    s = max(s, 0.75)
    return tuple(int(round(v * 255)) for v in colorsys.hls_to_rgb(h, l, s))


# --------------------------------------------------------------------------- pages
_END = re.compile(r"[.!?…]+[\"')\]”’]*$")
_SOFT = re.compile(r"[,;:—–]+[\"')\]”’]*$|-$")


def is_caps(w: str) -> bool:
    letters = re.sub(r"[^A-Za-z]", "", w)
    return len(letters) >= 2 and letters.isupper()


def shout_firsts(words: list[dict]) -> set:
    """Index of the first word of every sentence that ends with '!'."""
    out, first = set(), 0
    for i, w in enumerate(words):
        if _END.search(w["w"]):
            if "!" in w["w"]:
                out.add(first)
            first = i + 1
    return out


def split_pages(words: list[dict]) -> list[list[int]]:
    """Word indexes per page: sentence ends always break, commas break once a page has 2+ words, a long pause breaks,
    long clauses are cut into near-equal pieces of <= TARGET_WORDS (never more than MAX_WORDS); a lone trailing word
    joins its neighbour."""
    clauses, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if nxt is None or _END.search(w["w"]) or (_SOFT.search(w["w"]) and len(cur) >= 2) or nxt["start"] - w["end"] > BREAK_GAP:
            clauses.append((cur, bool(nxt is None or _END.search(w["w"]))))
            cur = []
    # merge tiny clauses into the next one of the same sentence ("He. He just melted!" stays two pages: sentence ends)
    merged = []
    for c, ends in clauses:
        if merged and not merged[-1][1] and (len(merged[-1][0]) == 1 or len(c) == 1) and len(merged[-1][0]) + len(c) <= TARGET_WORDS + 1:
            merged[-1] = (merged[-1][0] + c, ends)
        else:
            merged.append((c, ends))
    pages = []
    for c, _ in merged:
        n = len(c)
        if n <= MAX_WORDS and (n <= TARGET_WORDS + 1):
            pages.append(c)
            continue
        k = math.ceil(n / TARGET_WORDS)
        base, extra = divmod(n, k)
        j = 0
        for p in range(k):
            m = base + (1 if p < extra else 0)
            pages.append(c[j:j + m])
            j += m
    return pages


def build_pages(beats: list[dict], colours: dict | None = None) -> list[dict]:
    """beats: [{speaker, words:[{w,start,end}]}] (words.json shape) -> caption dicts for the compositor."""
    colours = colours or {}
    pages = []
    for b in beats:
        ws = b.get("words") or []
        if not ws:
            continue
        sp = (b.get("speaker") or "NARRATOR").upper()
        shout = shout_firsts(ws)
        for idx in split_pages(ws):
            pw = []
            for i in idx:
                w = ws[i]
                kind = "caps" if is_caps(w["w"]) else ("shout" if i in shout else "")
                pw.append({"w": w["w"], "t": round(float(w["start"]), 3), "e": round(float(w["end"]), 3), "pop": kind})
            pages.append({"speaker": sp, "words": pw})
    out = []
    for k, p in enumerate(pages):
        t0 = max(0.0, p["words"][0]["t"] - PAGE_LEAD)
        end = p["words"][-1]["e"] + HOLD
        out.append(dict(start=round(t0, 3), end=round(end, 3), text=" ".join(w["w"] for w in p["words"]), speaker=p["speaker"],
                        kin={"words": p["words"], "hl": list(highlight_colour(p["speaker"], colours)),
                             "col": list(colours.get(p["speaker"], (206, 206, 212))), "v": VERSION}))
    for k in range(len(out) - 1):                     # hand-over: no blank flash between close pages, never an overlap
        a, b = out[k], out[k + 1]
        if b["start"] - a["end"] < JOIN or b["start"] < a["end"]:
            a["end"] = b["start"]
        a["kin"]["cont"] = a["end"] >= b["start"] - 1e-6
        b["kin"]["prev_sp"] = a["speaker"] if a["end"] >= b["start"] - 1e-6 else None
    if out:
        out[-1]["kin"].setdefault("cont", False)
        out[0]["kin"].setdefault("prev_sp", None)
    return out


def snap_to_cuts(pages: list[dict], cuts: list[float], early: float = 0.2) -> None:
    """A page start within `early` s before a picture cut moves onto the cut (at most 40 ms past its first word's onset)."""
    if not cuts:
        return
    cuts = sorted(cuts)
    import bisect
    for k, c in enumerate(pages):
        first = c["kin"]["words"][0]["t"] + 0.04         # the page may open with its first word already lit
        j = bisect.bisect_left(cuts, c["start"] - 1e-6)
        if j < len(cuts) and cuts[j] - c["start"] <= early and cuts[j] <= first and cuts[j] > c["start"]:
            if k and pages[k - 1]["end"] >= c["start"] - 1e-6:
                pages[k - 1]["end"] = round(cuts[j], 3)
            c["start"] = round(cuts[j], 3)


def kinetic_caps(edit: dict, colours: dict | None = None) -> list[dict]:
    """Caption pages for an edit: words.json of the edit's project when it matches the captions, else estimated words."""
    from . import words as W
    if colours is None:
        from .compositor import SPEAKER_COLORS
        colours = dict(SPEAKER_COLORS)
    beats = None
    pid = edit.get("id")
    wj = W.load(pid) if pid else None
    caps = edit.get("captions") or []
    if wj and wj.get("beats"):
        cs, ce = (min(c["start"] for c in caps), max(c["end"] for c in caps)) if caps else (0, 0)
        bs, be = wj["beats"][0]["start"], wj["beats"][-1]["end"]
        if not caps or (abs(cs - bs) < 0.05 and abs(ce - be) < 0.05):
            beats = wj["beats"]
    if beats is None:                                   # estimate from the edit's own captions (deterministic)
        beats = [{"speaker": c.get("speaker") or "NARRATOR", "words": W.estimate_words(c["text"], float(c["start"]), float(c["end"]))}
                 for c in caps]
    out = build_pages(beats, colours)
    snap_to_cuts(out, [float(sh["start"]) for sh in edit.get("shots") or []])
    stamp = _code_stamp()
    for c in out:
        c["kin"]["code"] = stamp                       # segment cache key follows this module's code (kinetic edits only)
    return out


# --------------------------------------------------------------------------- painter
def _sstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def pop_scale(kind: str, dt: float) -> float:
    """Scale of a popping word dt seconds after it lit (dt < 0: not yet)."""
    if not kind or dt < 0:
        return 1.0
    peak = POP_CAPS if kind == "caps" else POP_SHOUT
    if dt < POP_RISE:
        p = dt / POP_RISE
        return 1.0 + (peak - 1.0) * (1 - (1 - p) ** 3)
    if dt < POP_RISE + POP_FALL:
        return POP_SETTLE + (peak - POP_SETTLE) * (1 - _sstep((dt - POP_RISE) / POP_FALL))
    return POP_SETTLE


_NO_CACHE = bool(os.environ.get("COPYCAT_NO_OVERLAY_CACHE"))     # debugging escape hatch: bypass the overlay memos


_MEMO_CAP = 48 * 1024 * 1024         # bytes of blend memos kept (most recently used sprites; the sprite itself is never evicted)
_MEMO_LRU = {}                       # sprite -> None, oldest first (dict order).  The memo itself lives ON its sprite (spr.memo) and
#                                      this dict holds the sprite, not its id(): nothing here can be mistaken for another object


def _memo_bytes(m) -> int:
    b = m["box"]
    n = sum(a.nbytes for a in b[4:]) if b else 0
    return n + sum(a.nbytes for a in m["col"].values())


def _memo_touch(spr) -> None:
    """Mark spr's memo most recently used, then evict the oldest memos while the total exceeds the cap (always keeping spr's)."""
    _MEMO_LRU.pop(spr, None)
    _MEMO_LRU[spr] = None
    total = sum(_memo_bytes(v.memo) for v in _MEMO_LRU)
    while total > _MEMO_CAP and len(_MEMO_LRU) > 1:
        old = next(iter(_MEMO_LRU))
        del _MEMO_LRU[old]
        total -= _memo_bytes(old.memo)
        old.memo = None


class _Sprite:
    """One word (or the speaker label): fill / outline / shadow masks at one scale, centred at (cx, cy) of the arrays."""
    __slots__ = ("fill", "line", "shadow", "w", "h", "ox", "oy", "memo")      # memo: lazily cached constants of the k == 1 blend


class KineticPainter:
    def __init__(self, W: int, H: int):
        self.W, self.H, self.r = W, H, H / 1080.0
        self._spr = {}
        self._lay = {}

    # -- glyph sprites
    def sprite(self, text: str, scale: float, label: bool = False) -> _Sprite:
        key = (text, round(scale, 2), label)
        s = self._spr.get(key)
        if s is not None:
            return s
        r = self.r * round(scale, 2)
        if label:
            f = font(LABEL_FONT, LABEL_SIZE * r)
            sw = max(1, round(5 * r))
            track = LABEL_TRACK * r
            widths = [f.getlength(c) for c in text]
            tw = sum(widths) + track * (len(text) - 1)
        else:
            f = font(FONT, SIZE * r)
            sw = max(1, round(STROKE * r))
            tw = f.getlength(text)
        asc, desc = f.getmetrics()
        pad = int(sw + (GLOW[0] + SHADOW[1] + SHADOW[2]) * r * 2.2) + 2
        w, h = int(math.ceil(tw)) + 2 * pad, asc + desc + 2 * pad
        fill, line = Image.new("L", (w, h), 0), Image.new("L", (w, h), 0)
        df, dl = ImageDraw.Draw(fill), ImageDraw.Draw(line)
        if label:
            x = pad
            for c, cw in zip(text, widths):
                dl.text((x, pad), c, font=f, fill=255, stroke_width=sw, stroke_fill=255)
                df.text((x, pad), c, font=f, fill=255)
                x += cw + track
        else:
            dl.text((pad, pad), text, font=f, fill=255, stroke_width=sw, stroke_fill=255)
            df.text((pad, pad), text, font=f, fill=255)
        sh = line.filter(ImageFilter.GaussianBlur(SHADOW[2] * r))
        gl = line.filter(ImageFilter.GaussianBlur(GLOW[0] * r))
        sha = np.asarray(sh, np.float32) / 255 * SHADOW[3]
        sha = np.roll(np.roll(sha, int(round(SHADOW[1] * r)), axis=0), int(round(SHADOW[0] * r)), axis=1)
        gla = np.asarray(gl, np.float32) / 255 * GLOW[1]
        s = _Sprite()
        s.memo = None
        s.fill = np.asarray(fill, np.float32)[..., None] / 255
        s.line = np.asarray(line, np.float32)[..., None] / 255
        s.shadow = np.clip(sha + gla * (1 - sha), 0, 1)[..., None]
        s.h, s.w = h, w
        # ink box centre (cap height centre, horizontal centre of the advance)
        bb = f.getbbox("H")
        s.ox, s.oy = pad + tw / 2, pad + (bb[1] + bb[3]) / 2
        if len(self._spr) > 120:                     # ~1 MB per sprite: keep a worker small
            self._spr.clear()
        self._spr[key] = s
        return s

    # -- layout (1.0 scale): word centres per page
    def layout(self, cap: dict) -> dict:
        """Word centres at rest (cached per page text + speaker).  A page too long for one line goes on two balanced lines
        at TWO_LINE_SCALE, smaller still if the block (label and pops included) would rise above the band."""
        kin = cap["kin"]
        key = (tuple(w["w"] for w in kin["words"]), cap["speaker"])
        if key in self._lay:
            return self._lay[key]
        res = self._layout(cap, 1.0)
        if len(res["lines"]) > 1:
            for ps in (TWO_LINE_SCALE, 0.74, 0.68, 0.62):
                res = self._layout(cap, ps)
                if self.fits(cap, res):
                    break
        if len(self._lay) > 256:
            self._lay.clear()
        self._lay[key] = res
        return res

    def fits(self, cap: dict, L: dict) -> bool:
        """The words stay in the band (top >= BAND_TOP, bottom <= SAFE_BOTTOM) and nothing (label included) reaches an
        end-scene rectangle (vfx.END_RECTS, both layouts)."""
        from .vfx import END_RECTS
        r = self.r
        boxes = self._rects(cap, L)
        if boxes[0][1] < BAND_TOP * r or max(b[3] for b in boxes) > SAFE_BOTTOM * self.H:
            return False
        return not any(_overlap(b, tuple(v * r for v in rc)) for b in boxes for rcs in END_RECTS.values() for rc in rcs)

    def _layout(self, cap: dict, two_line_scale: float) -> dict:
        kin = cap["kin"]
        W, H, r = self.W, self.H, self.r
        f = font(FONT, SIZE * r)
        texts = [(w["w"].upper() if UPPER else w["w"]) for w in kin["words"]]
        wid = [f.getlength(t) for t in texts]
        sp = SPACE * SIZE * r
        total = sum(wid) + sp * (len(wid) - 1)
        ps = 1.0
        if total <= ONE_LINE_W * W or len(texts) == 1:
            lines = [list(range(len(texts)))]
        else:
            ps = two_line_scale
            f = font(FONT, SIZE * r * ps)
            wid = [f.getlength(t) for t in texts]
            sp *= ps                                         # two lines: the split with the narrowest wider line (top line no longer than +15 %)
            best = None
            for k in range(1, len(texts)):
                a = sum(wid[:k]) + sp * (k - 1)
                b = sum(wid[k:]) + sp * (len(texts) - k - 1)
                cost = max(a, b) + (0.15 * SIZE * r * ps if a < b * 0.6 else 0)
                if best is None or cost < best[0]:
                    best = (cost, k)
            lines = [list(range(best[1])), list(range(best[1], len(texts)))]
        lh = LINE_H * SIZE * r * ps
        cap_h = (f.getbbox("H")[3] - f.getbbox("H")[1])
        y_last = BOTTOM * H - cap_h / 2               # centre of the last line's caps (its bottom on BOTTOM)
        pos = [None] * len(texts)
        for li, ln in enumerate(lines):
            lw = sum(wid[i] for i in ln) + sp * (len(ln) - 1)
            x = W / 2 - lw / 2
            cy = y_last - (len(lines) - 1 - li) * lh
            for i in ln:
                pos[i] = (x + wid[i] / 2, cy)
                x += wid[i] + sp
        top = y_last - (len(lines) - 1) * lh - cap_h / 2
        res = {"texts": texts, "pos": pos, "lines": lines, "wid": wid, "sp": sp, "ps": ps, "top": top, "cx": W / 2, "cy": (top + y_last + cap_h / 2) / 2,
               "label_y": top - (24 + LABEL_SIZE * 0.40) * r}
        return res

    # -- per-frame state
    def state(self, cap: dict, fr: int, fps: float):
        """(page alpha, page scale, [(word scale, highlight 0..1)]) at frame fr, or None when the page is off."""
        c0, c1 = int(round(cap["start"] * fps)), int(round(cap["end"] * fps))
        if not (c0 <= fr < c1):
            return None
        kin = cap["kin"]
        t = fr / fps
        i = fr - c0
        handed = kin.get("prev_sp") is not None
        a_in = 1.0 if handed else _sstep((i + 1) / ENTER_F)
        a_out = 1.0 if kin.get("cont") else min(1.0, (c1 - fr) / EXIT_F)
        sc = 0.93 + 0.07 * (1 - (1 - min(1.0, (i + 1) / ENTER_F)) ** 3)
        ws = kin["words"]
        lit = -1
        for k, w in enumerate(ws):
            if t >= w["t"] - LEAD:
                lit = k
        out = []
        for k, w in enumerate(ws):
            on = w["t"] - LEAD
            off = ws[k + 1]["t"] - LEAD if k + 1 < len(ws) else cap["end"] + 1
            h = 0.0
            if k == lit:
                h = _sstep((t - on) * fps / HL_F + 0.5)
            elif k == lit - 1 and t - off < HL_F / fps:
                h = 1 - _sstep((t - off) * fps / HL_F + 0.5)
            s = pop_scale(w["pop"], t - on) if (w["pop"] and t >= on) else 1.0
            if w["pop"] and k != lit and t >= off:    # a popped word settles back once the next word lights
                s = 1.0 + (s - 1.0) * (1 - _sstep((t - off) / 0.12))
            out.append((s, h))
        return a_in * a_out, sc, out

    @staticmethod
    def _blend(frame, spr: _Sprite, cx: float, cy: float, fill_col, k: float):
        H, W = frame.shape[:2]
        x0, y0 = int(round(cx - spr.ox)), int(round(cy - spr.oy))
        xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + spr.w, W), min(y0 + spr.h, H)
        if xb <= xa or yb <= ya:
            return
        sl = (slice(ya - y0, yb - y0), slice(xa - x0, xb - x0))
        if (type(k) is float and k == 1.0 and not _NO_CACHE and xa == x0 and ya == y0 and xb == x0 + spr.w and yb == y0 + spr.h):
            # settled word: x * 1.0 == x exactly in float32, and the sprite-only terms are constants -> same ops, same order, cached.
            # Outside the box where shadow / line / fill are non-zero the blend is the identity on uint8 values (x*1 + 0*c, exact), so only that box is touched.
            m = spr.memo
            if m is None:
                nz = (spr.shadow[..., 0] != 0) | (spr.line[..., 0] != 0) | (spr.fill[..., 0] != 0)
                ys, xs = np.where(nz)
                if len(ys) == 0:
                    box = None
                else:
                    by0, by1, bx0, bx1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
                    bs = (slice(by0, by1), slice(bx0, bx1))
                    box = (by0, by1, bx0, bx1, 1 - spr.shadow[bs], 1 - spr.line[bs], spr.line[bs] * np.asarray(INK, np.float32),
                           1 - spr.fill[bs], spr.fill[bs])
                m = spr.memo = {"box": box, "col": {}}
            box = m["box"]
            if box is None:
                return
            by0, by1, bx0, bx1, o_sh, o_ln, ink, o_fi, fl = box
            ckey = tuple(float(c) for c in fill_col)
            fc = m["col"].get(ckey)
            if fc is None:
                if len(m["col"]) >= 4:
                    m["col"].clear()
                fc = m["col"][ckey] = fl * np.asarray(fill_col, np.float32)
            _memo_touch(spr)                       # (col dict may have grown)
            roi = frame[y0 + by0:y0 + by1, x0 + bx0:x0 + bx1].astype(np.float32)
            roi *= o_sh
            roi *= o_ln
            roi += ink
            roi *= o_fi
            roi += fc
            np.clip(roi, 0, 255, out=roi)
            frame[y0 + by0:y0 + by1, x0 + bx0:x0 + bx1] = roi.astype(np.uint8)
            return
        roi = frame[ya:yb, xa:xb].astype(np.float32)
        sh, ln, fi = spr.shadow[sl] * k, spr.line[sl] * k, spr.fill[sl] * k
        roi *= 1 - sh
        roi = roi * (1 - ln) + ln * np.asarray(INK, np.float32)
        roi = roi * (1 - fi) + fi * np.asarray(fill_col, np.float32)
        frame[ya:yb, xa:xb] = np.clip(roi, 0, 255).astype(np.uint8)

    def draw(self, frame, cap: dict, fr: int, fps: float):
        st = self.state(cap, fr, fps)
        if st is None:
            return
        alpha, sc, ws = st
        if alpha <= 0.002:
            return
        L = self.layout(cap)
        kin = cap["kin"]
        hl = np.asarray(kin["hl"], np.float32)
        white = np.asarray(WHITE, np.float32)
        sp = cap["speaker"]
        if sp != "NARRATOR":                           # speaker label: steady across pages of the same speaker
            la = 1.0 if kin.get("prev_sp") == sp else alpha
            lab = self.sprite(sp.replace("_", " "), 1.0, label=True)
            self._blend(frame, lab, L["cx"], L["label_y"], tuple(kin["col"]), la)
        xs = {}
        for ln in L["lines"]:                          # a popping word pushes its neighbours apart: the line re-centres
            lw = sum(L["wid"][k] * ws[k][0] for k in ln) + L["sp"] * (len(ln) - 1)
            x = L["cx"] - lw / 2
            for k in ln:
                xs[k] = x + L["wid"][k] * ws[k][0] / 2
                x += L["wid"][k] * ws[k][0] + L["sp"]
        order = sorted(range(len(ws)), key=lambda k: (ws[k][1] > 0.5, ws[k][0]))   # lit / popped words on top
        for k in order:
            s, h = ws[k]
            cx, cy = xs[k], L["pos"][k][1]
            cx = L["cx"] + (cx - L["cx"]) * sc
            cy = L["cy"] + (cy - L["cy"]) * sc
            spr = self.sprite(L["texts"][k], s * sc * L["ps"])
            self._blend(frame, spr, cx, cy, tuple(white * (1 - h) + hl * h), alpha)

    def extent(self, cap: dict, label: bool = True) -> tuple:
        """Largest rectangle (x0, y0, x1, y1) the page can ever paint (peak pop, outline, shadow; label unless label=False)."""
        return self._extent(cap, self.layout(cap), label)

    def rects(self, cap: dict) -> list:
        """[words box, label box (characters only)]: what the page can paint, as separate boxes."""
        return self._rects(cap, self.layout(cap))

    def _rects(self, cap: dict, L: dict) -> list:
        out = [self._extent(cap, L, label=False)]
        if cap["speaker"] != "NARRATOR":
            spr = self.sprite(cap["speaker"].replace("_", " "), 1.0, label=True)
            ink = _ink_box(spr)
            out.append((L["cx"] - spr.ox + ink[0], L["label_y"] - spr.oy + ink[1], L["cx"] - spr.ox + ink[2], L["label_y"] - spr.oy + ink[3]))
        return out

    def _extent(self, cap: dict, L: dict, label: bool = True) -> tuple:
        xs0, ys0, xs1, ys1 = [], [], [], []
        sc = [(POP_CAPS if w["pop"] == "caps" else POP_SHOUT) if w["pop"] else 1.0 for w in cap["kin"]["words"]]
        xs = {}
        for ln in L["lines"]:                          # every popping word at its peak at once (conservative)
            lw = sum(L["wid"][k] * sc[k] for k in ln) + L["sp"] * (len(ln) - 1)
            x = L["cx"] - lw / 2
            for k in ln:
                xs[k] = x + L["wid"][k] * sc[k] / 2
                x += L["wid"][k] * sc[k] + L["sp"]
        for k, w in enumerate(cap["kin"]["words"]):
            spr = self.sprite(L["texts"][k], sc[k] * L["ps"])
            cx, cy = xs[k], L["pos"][k][1]
            ink = _ink_box(spr)
            xs0.append(cx - spr.ox + ink[0]); ys0.append(cy - spr.oy + ink[1])
            xs1.append(cx - spr.ox + ink[2]); ys1.append(cy - spr.oy + ink[3])
        if label and cap["speaker"] != "NARRATOR":
            spr = self.sprite(cap["speaker"].replace("_", " "), 1.0, label=True)
            ink = _ink_box(spr)
            xs0.append(L["cx"] - spr.ox + ink[0]); ys0.append(L["label_y"] - spr.oy + ink[1])
            xs1.append(L["cx"] - spr.ox + ink[2]); ys1.append(L["label_y"] - spr.oy + ink[3])
        return min(xs0), min(ys0), max(xs1), max(ys1)


def _overlap(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _ink_box(spr: _Sprite, thr: float = 0.04, shadow_thr: float = 0.12):
    """Box of what can be seen: outline / fill above thr, the soft shadow + halo where it darkens more than shadow_thr."""
    ys, xs = np.where((spr.line[..., 0] > thr) | (spr.shadow[..., 0] > shadow_thr))
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(xs) else (0, 0, 0, 0)


_P = {}


def painter(W: int, H: int) -> KineticPainter:
    if _P.get("k") != (W, H):
        _P.clear()
        _P.update(k=(W, H), p=KineticPainter(W, H))
    return _P["p"]


# --------------------------------------------------------------------------- review render
def _dialogue(pid: str, t0: float, t1: float):
    """The beats' own clips placed on the timeline (mono 48 kHz) for [t0, t1): sync check without master.wav."""
    from . import words as W
    timing = json.loads((ROOT / "build/copycat" / pid / "audio/timing.json").read_text())
    rows = W.beat_rows(pid)
    n = int(round((t1 - t0) * W.SR))
    out = np.zeros(n, np.float32)
    for b in timing["beats"]:
        if b["end"] < t0 or b["start"] > t1:
            continue
        f = W.find_clip(b, rows.get(b["id"]))
        if f is None:
            continue
        z = np.load(f)
        x = z["x"].astype(np.float32)
        s = int(round((b["start"] - t0) * W.SR))
        a, bb = max(0, s), min(n, s + len(x))
        if bb > a:
            out[a:bb] += x[a - s:bb - s]
    pk = float(np.abs(out).max()) if n else 0
    return out / pk * 0.89 if pk > 0.89 else out


def _soundtrack(pid: str, t0: float, t1: float, wav: Path) -> str:
    """Write the [t0, t1) audio of the project to wav: its master.wav, else a joined release that contains it, else the
    beats' own dialogue clips.  -> the source used."""
    import subprocess
    import soundfile as sf
    m = ROOT / "build/copycat" / pid / "audio/master.wav"
    if m.exists():
        x, sr = sf.read(m, start=int(t0 * 48000), stop=int(t1 * 48000), dtype="float32")
        sf.write(wav, x, sr, subtype="PCM_16")
        return "master.wav"
    for rep in sorted((ROOT / "releases/copycat").glob("*/join_report.json")):
        try:
            j = json.loads(rep.read_text())
            off = j["offsets"][j["projects"].index(pid)]
            src = ROOT / j["master"]
        except (ValueError, KeyError, OSError, json.JSONDecodeError):
            continue
        if src.exists():
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{off + t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", str(src),
                            "-vn", "-ac", "2", "-ar", "48000", str(wav)], check=True)
            return str(src.relative_to(ROOT))
    sf.write(wav, _dialogue(pid, t0, t1), 48000, subtype="PCM_16")
    return "dialogue clips"


def review(pid: str, t0: float, t1: float, out_dir: Path, stills: list[float] | None = None, small: bool = True):
    """Render [t0, t1) of the project's edit with kinetic captions -> out_dir/review.mp4 (+ dialogue), stills PNG."""
    import subprocess
    from . import compositor as C
    edit = json.loads(C.find_edit(pid).read_text())
    edit["caption_style"] = "kinetic"
    fps = edit.get("fps", 30)
    W, H = edit.get("width", 1920), edit.get("height", 1080)
    C.apply_franchise(pid)
    vault = C.load_vault_index(pid)
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs, total = C.build_jobs(edit, W, H, out_dir, vault, rng=(t0, t1))
    f_lo, f_hi = int(round(t0 * fps)), int(round(t1 * fps))
    want = {int(round(s * fps)) for s in (stills or [])}
    vid = out_dir / "review_noaudio.mp4"
    proc = C.ffmpeg_writer(vid, W, H, fps, 4)
    g = C._globals(W, H)
    shots_png = []
    for j in jobs:
        shot, n = j["shot"], j["f1"] - j["f0"]
        scene = C.make_scene(shot, W, H, fps, g["vig"])
        sb = C.scoreboard_painter(g, W, H, j.get("sb"))
        modes = C.badge_modes(j["prev"], shot)
        for i in range(n):
            gfr = j["f0"] + i
            if not (f_lo <= gfr < f_hi):
                continue
            fr = C.compose_frame(scene, i, n, shot, g, j["caps"], gfr, fps, None, shot.get("type") == "card", sb, modes)
            g["grain"].apply(fr, gfr)
            proc.stdin.write(fr.tobytes())
            if gfr in want:
                p = out_dir / f"still_{gfr / fps:07.2f}.png"
                Image.fromarray(fr).save(p)
                if small:
                    Image.fromarray(fr).resize((640, 360), Image.LANCZOS).save(p.with_name(p.stem + "_640.png"))
                shots_png.append(p)
    proc.stdin.close()
    proc.wait()
    wav = out_dir / "soundtrack.wav"
    src = _soundtrack(pid, f_lo / fps, f_hi / fps, wav)
    print(f"[captions_kinetic] sound: {src}")
    final = out_dir / "review.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(vid), "-i", str(wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", str(final)], check=True)
    vid.unlink(missing_ok=True)
    wav.unlink(missing_ok=True)
    return final, shots_png


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.captions_kinetic")
    sub = ap.add_subparsers(dest="cmd", required=True)
    rv = sub.add_parser("review", help="render a window of a project's edit with kinetic captions")
    rv.add_argument("project")
    rv.add_argument("start", type=float)
    rv.add_argument("end", type=float)
    rv.add_argument("--out", default=str(ROOT / "build/copycat/part3/captions_test"))
    rv.add_argument("--stills", default="", help="comma-separated times (s) to save as PNG (full size + 640x360)")
    a = ap.parse_args(argv)
    st = [float(x) for x in a.stills.split(",") if x.strip()]
    final, pngs = review(a.project, a.start, a.end, Path(a.out), st)
    print(f"[captions_kinetic] {final.relative_to(ROOT)} + {len(pngs)} stills")


if __name__ == "__main__":
    main()
