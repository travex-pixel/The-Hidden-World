"""The SCOREBOARD: the show's always-on "YEARS TRAINED" odometer (Naruto "1,000 Years" long-form series).

Beat field in script.json: ``"counter": {"years": N}``.  The mapper turns every such beat into an *event* (edit.json
``scoreboard.events[] = {t, years, beat}``; ``t`` = the instant the audio engine exports in ``timing.json`` ``counters`` - the
start time of the beat when that list is missing) and the compositor draws the badge on every frame with
``ScoreboardPainter.draw``.  Nothing here knows about shots except the corner rule (``badge_mode``).

edit.json block::

    "scoreboard": {"start_years": 13 | null,          # segments 2-4: showing the previous segment's last value from frame 0
                   "events": [{"t": 41.2, "years": 0, "beat": "b006"}, ...],
                   "moment_years": 1000, "label": "YEARS TRAINED", "moment_text": "1,000 YEARS",
                   # optional (CONTRACT section 21): "moment_beat": "b123" (the moment is that counter beat, whatever its value;
                   # "moment_years": null = no number milestone), "gold_from_start": true (gold from frame 0; default: start >= moment_years)}

Look: a dark rounded plate with a thin orange keyline in the top-left safe area (10 % of the frame height), a small caps label
(Bebas Neue) over mechanical odometer drums (Anton) - one drum per digit, each in its own dark tile with drum shading and
motion blur while it spins.  Between ticks it only breathes (a barely visible glow).

Events
* ``first``  (the first event when there is no ``start_years``): slide in from the left with a small overshoot.
* ``tick``   digits roll from the old to the new value over 0.9 s (per-digit stagger, fast spin, ease-out, a little mechanical
  settle), the plate pops 1.0 -> 1.18 -> 1.0, a warm glow pulses, sparks fly; for ~1.6 s the badge stays 6 % enlarged, then settles.
* ``moment`` (the first event that reaches ``moment_years`` = 1000, or the ``moment_beat`` event): the drums roll 999 -> 1,000 (1.5 s,
  every drum spins) while the badge swings out to the top centre at 1.6x; at the landing the plate flashes gold, two ring shockwaves
  leave it, the whole frame takes a 6-frame white flash, gold sparks burst, and "1,000 YEARS" slides out under the plate; after 2 s it
  returns to the corner - gold from then on.

A five-digit value ("10,000") widens the plate to the right (``plate_width``: the drums keep the 4-digit side margin, the label keeps
its size); the width eases with the drum layout while the new digit rolls in.  Up to "9,999" the plate is always ``PW`` wide.

Counter 2.0 (Part 3, CONTRACT section 24): ``progress`` (a bar under the plate), ``style`` (gold / blood), ``mode`` "down" (count-down: drums roll
backwards, a dropped drum fades), a counter event's ``flip`` (the badge turns over to a new label / style / mode), ``preview`` (the future value
during flash-forward spans: ``ff_in`` / ``ff_out`` events), six digits ("100,000").

Corner rule (``badge_mode``): a ``clone_grid`` shot whose panels reach the badge (or any mosaic) and every paper ``insert`` shot
put the badge in COMPACT mode (0.70x, docked closer to the corner); stills and cards keep it at full size.  The mode blends over
9 frames across a cut and is overridden (full pose) while the 1,000 moment plays.  The clone grid planner reserves a top band
(``clone_grid.TOP_INSET``) when the project has a scoreboard so compact badge and panels never overlap.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .fonts import font

# --------------------------------------------------------------------------- design constants (1080p design px)
PW, PH = 208, 110                  # plate
PLATE_R = 15
MARGIN = 44                        # room around the plate inside the badge canvas (shadow)
CORNER = (46, 34)                  # plate top-left in the safe area
COMPACT = (0.70, (30, 20))         # compact scale, plate top-left
LABEL_PT, LABEL_TRACK = 26, 3.3
LABEL_Y = 12                       # label cap-top offset in the plate
CAP_PT = 57                        # Anton size of the digits (cap height 0.88 em = 50 px)
TILE_W, TILE_H, TILE_Y, TILE_GAP = 35, 62, 38, 3
PITCH = 68                         # drum cell pitch (> TILE_H: neighbours never show at rest)
COMMA_W = 13
NUM_PAD = 23                       # side margin of the number inside the plate ("1,000" in PW); wider numbers widen the plate
LAYOUT_S = 0.35                    # drum layout easing when the digit count changes (plate width unchanged)
GROW_S, GROW_LEAD = 0.50, 0.15     # plate widening ("9,470" -> "10,000"): eases with the new leading drum's fade-in
GLOW_PAD = 80
S_HI = 1.7                         # hi-res canvas scale (the badge is rendered once at 1.7x and resized)
ORANGE = (255, 122, 26)
GOLD = (255, 205, 72)
CREAM = ((255, 249, 238), (255, 228, 190))      # digit gradient top / bottom
GOLD_DIG = ((255, 240, 160), (238, 160, 28))
LABEL_RGB = (255, 196, 140)
LABEL_GOLD = (255, 224, 140)

TICK_ROLL, MOMENT_ROLL = 0.90, 1.50
STAGGER = 0.075
POP_UP, POP_DOWN, POP_AMT = 0.12, 0.34, 0.18
HOLD_AMT, HOLD_END, HOLD_FALL = 0.06, 1.6, 0.6
SLIDE_S = 0.62
MOMENT_HOLD_S, MOMENT_RETURN_S = 2.0, 0.85
MOMENT_SCALE = 1.6
GOLD_GLOW = 0.25                   # residual glow of a gold badge (after its moment, or gold from the start)
FLASH_FRAMES, FLASH_PEAK = 6, 0.30
COMPACT_BLEND_FRAMES = 9
HALF = 10                          # symbol index of the "1/2" cell on the units drum

# Counter 2.0 (Part 3, CONTRACT section 23): flip / count-down, styles, progress bar, flash-forward preview
FLIP_S, FLIP_MID = 1.15, 0.40      # the badge flip: edge-on (face swap) at FLIP_MID, new face lands with an overshoot by FLIP_S
SWAP_S, SWAP_MID = 0.55, 0.20      # quick face swap (preview in / out when the style changes)
FF_ROLL, SNAP_ROLL = 0.60, 0.45    # preview: every drum spins forward into the future value / back to the real one
FLIP_POP = 0.22
BAR_Y, BAR_H, BAR_INSET = 9, 7, 8  # progress bar under the plate (design px): gap, height, side inset
BLOOD = dict(fill=((132, 12, 20), (70, 4, 10)), tile=(30, 2, 6), key=(255, 240, 238), dig=((255, 255, 255), (255, 206, 206)),
             label=(255, 232, 230), glow=(255, 34, 34), spark=(255, 74, 60), ring=(255, 120, 110), banner_fill=(46, 0, 6),
             banner_edge=(255, 70, 64), banner_text=(255, 244, 240), flashplate=(255, 236, 236), bar=((255, 110, 100), (210, 16, 28)))
GOLD_BAR = ((255, 232, 140), (238, 150, 24))
STYLES = (None, "gold", "blood")


def sstep(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_out(p):
    p = min(max(p, 0.0), 1.0)
    return 1 - (1 - p) ** 3


def ease_out_back(p, c=1.35):
    p = min(max(p, 0.0), 1.0)
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2


# --------------------------------------------------------------------------- number formatting
def fmt_years(v):
    """Display string of a counter value: whole years, 0.5 -> a single 1/2 glyph, thousands separator from 1,000."""
    if abs(v - 0.5) < 1e-9:
        return "½"
    return f"{int(round(v)):,}"


def symbols(v):
    """{place: symbol index} of a value (place 0 = units).  0.5 is the 1/2 cell of the units drum."""
    if abs(v - 0.5) < 1e-9:
        return {0: HALF}
    s = str(int(round(v)))
    return {k: int(ch) for k, ch in enumerate(reversed(s))}


def layout_x(n):
    """x of each item relative to the number's centre for an n-digit number: {('d',k): x_centre, ('c',): x_centre}; width."""
    items = []
    for k in range(n - 1, -1, -1):
        items.append((("d", k), TILE_W))
        if k > 0 and k % 3 == 0:
            items.append(((("c",) if k == 3 else ("c", k)), COMMA_W))   # ("c",) = thousands comma; ("c", 6) = millions
    total = sum(w for _, w in items) + TILE_GAP * (len([1 for i, _ in items if i[0] == "d"]) - 1)
    x, out = -total / 2.0, {}
    for key, w in items:
        out[key] = x + w / 2.0
        x += w + (TILE_GAP if key[0] == "d" else 0)
    return out, total


def n_digits(v):
    """Number of drums a value shows (0.5 = one 1/2 drum)."""
    if v is None or abs(v - 0.5) < 1e-9:
        return 1
    return len(str(int(round(v))))


def plate_width(n):
    """Plate width (design px) for an n-digit number: PW up to "9,999"; "10,000" and up widen the plate so the drums keep NUM_PAD."""
    return max(PW, layout_x(n)[1] + 2 * NUM_PAD)


def layout_k(e, tau):
    """0 -> 1 progress of the drum layout (and plate width) during event e, tau s after it.  A digit-count change that keeps the
    plate width slides the drums over LAYOUT_S (as always); one that widens the plate waits for the new leading drum, which starts
    last (per-drum stagger), and grows with its fade-in, so the plate never shows an empty slot."""
    n_old, n_new = n_digits(e["old"]), n_digits(e["years"])
    if n_new < n_old:                                   # a count-down drops a drum: the rest close up once it has faded
        return sstep((tau - e["roll"] * 0.7) / LAYOUT_S)
    if plate_width(n_old) == plate_width(n_new):
        return sstep(tau / LAYOUT_S)
    stag = STAGGER * {"moment": 1.6, "ff_in": 0.5, "ff_out": 0.4}.get(e["kind"], 1.0)
    t0 = max(0.0, stag * (max(n_old, n_new) - 1) - GROW_LEAD)
    return sstep((tau - t0) / GROW_S)


# --------------------------------------------------------------------------- timeline
class Timeline:
    """Counter events -> the badge state at any time.  Pure maths, no drawing."""

    def __init__(self, spec):
        spec = spec or {}
        self.start = spec.get("start_years")
        self.moment_years = spec.get("moment_years", 1000)       # None: no number milestone
        self.moment_beat = spec.get("moment_beat")               # the moment is this counter beat (an event), whatever its value
        self.label = spec.get("label", "YEARS TRAINED")
        self.mode = spec.get("mode", "up")                       # "down": a count-down (the moment is reached from ABOVE)
        self.style = spec.get("style")                           # None = the orange -> gold badge; "gold"; "blood" (IZANAGI LEFT)
        self.progress = spec.get("progress")                     # {"from": a, "to": b}: thin bar under the plate
        self.moment_text = spec.get("moment_text", f"{fmt_years(self.moment_years)} YEARS" if self.moment_years is not None else "")
        raw = sorted(({"t": float(e["t"]), "years": float(e["years"]), "beat": e.get("beat"), "flip": e.get("flip")}
                      for e in spec.get("events") or []), key=lambda e: e["t"])
        by_number = self.moment_beat is None and self.moment_years is not None
        down = self.mode == "down"
        reached = bool(by_number and self.start is not None and (self.start <= self.moment_years if down else self.start >= self.moment_years))
        cur, self.events, moment_done = self.start, [], reached
        label, style, mode = self.label, self.style, self.mode
        for e in raw:
            flip = e.pop("flip", None)
            beat_moment = (self.moment_beat is not None and not moment_done and cur is not None and e["beat"] == self.moment_beat)
            if cur is not None and abs(e["years"] - cur) < 1e-9 and not beat_moment and not flip:
                continue                                        # a repeated value is not a tick (an event moment still plays)
            kind = "first" if cur is None else "tick"
            if flip and cur is not None:
                kind = "flip"
            elif beat_moment or (by_number and cur is not None and not moment_done and
                                 ((e["years"] <= self.moment_years < cur) if mode == "down" else (e["years"] >= self.moment_years > cur))):
                kind, moment_done = "moment", True
            nl, ns, nm = label, style, mode
            if flip:
                nm = flip.get("mode", mode)
                nl = flip.get("label", label)
                ns = flip.get("style", "blood" if nm == "down" else style)
            roll = {"first": 0.0, "moment": MOMENT_ROLL, "flip": FLIP_S}.get(kind, TICK_ROLL)
            self.events.append(dict(e, old=cur, kind=kind, idx=len(self.events), roll=roll,
                                    dir=-1 if (cur is not None and e["years"] < cur) else 1,
                                    label=nl, style=ns, old_label=label, old_style=style))
            cur, label, style, mode = e["years"], nl, ns, nm
        self._preview(spec.get("preview"))
        self.moment = next((e for e in self.events if e["kind"] == "moment"), None)
        self.first_t = self.events[0]["t"] if self.events and self.start is None else None
        gfs = spec.get("gold_from_start")                       # explicit: Part 2 films start where Part 1 ended (gold)
        self.gold_from_start = reached if gfs is None else bool(gfs)
        if self.style == "gold":
            self.gold_from_start = True

    def _preview(self, pv):
        """Flash-forward preview: during each span [t0, t1) the badge shows the FUTURE value (and label / style), entering with every
        drum spinning forward (``ff_in``) and leaving with a quick reverse roll to the real value (``ff_out``).  Real counter events
        inside a span are folded into its ``ff_out``.  The preview never counts as the moment."""
        if not pv or not pv.get("spans") or self.start is None:
            return
        real, out = self.events, []
        spans = sorted((float(a), float(b)) for a, b in pv["spans"] if float(b) > float(a))

        def real_at(t):                                      # (value, label, style) of the real badge just before t
            v, lab, sty = self.start, self.label, self.style
            for e in real:
                if e["t"] < t - 1e-9:
                    v, lab, sty = e["years"], e["label"], e["style"]
            return v, lab, sty
        k = 0
        for t0, t1 in spans:
            while k < len(real) and real[k]["t"] < t0 - 1e-9:
                out.append(real[k])
                k += 1
            while k < len(real) and real[k]["t"] < t1 - 1e-9:
                k += 1                                          # folded into the snap back
            v0, l0, s0 = real_at(t0)
            pl, ps = pv.get("label", l0), pv.get("style", s0)
            py = float(pv["years"])
            swap = (pl, ps) != (l0, s0)
            out.append(dict(t=t0, years=py, beat=None, old=v0, kind="ff_in", roll=SWAP_S if swap else FF_ROLL, dir=1, swap=swap,
                            label=pl, style=ps, old_label=l0, old_style=s0))
            v1, l1, s1 = real_at(t1)
            swap = (pl, ps) != (l1, s1)
            out.append(dict(t=t1, years=v1, beat=None, old=py, kind="ff_out", roll=SWAP_S if swap else SNAP_ROLL, dir=-1, swap=swap,
                            label=l1, style=s1, old_label=pl, old_style=ps))
        out += real[k:]
        for i, e in enumerate(out):
            e["idx"] = i
        self.events = out

    @property
    def active(self):
        return self.start is not None or bool(self.events)

    def current(self, t):
        """(last event with e.t <= t or None)"""
        last = None
        for e in self.events:
            if e["t"] <= t + 1e-9:
                last = e
            else:
                break
        return last

    def landing(self):
        return None if not self.moment else self.moment["t"] + MOMENT_ROLL

    def bar_frac(self, st):
        """Progress-bar fill (0..1) in state st, eased with the drums on a tick; None without a `progress` spec."""
        pr = self.progress
        if not pr:
            return None
        a, b = float(pr["from"]), float(pr["to"])

        def f(v):
            return 0.0 if v is None else min(max((float(v) - a) / max(b - a, 1e-9), 0.0), 1.0)
        e, tau = st["event"], st["tau"]
        if e is None or tau is None or e["old"] is None or e["kind"] == "first":
            return f(st["value"])
        return f(e["old"]) + (f(e["years"]) - f(e["old"])) * ease_out(tau / max(e["roll"], 1e-3))

    def state(self, t):
        """dict: visible, value (settled / target), old, tau (s since the last event), event, slide (0..1 while sliding in),
        gold (0..1), hold (0..1, the moment's big pose), flash frames since landing."""
        e = self.current(t)
        st = dict(visible=True, event=e, tau=None, old=None, value=self.start, slide=None, gold=1.0 if self.gold_from_start else 0.0,
                  hold=0.0, since_landing=None, label=self.label, style=self.style, face=None)
        if e is None:
            if self.start is None:
                st["visible"] = False
            return st
        st["tau"] = t - e["t"]
        st["value"], st["old"] = e["years"], e["old"]
        st["label"], st["style"] = e.get("label", self.label), e.get("style", self.style)
        if e["kind"] == "flip" or e.get("swap"):                # face swap: the old face until edge-on, then the new one
            mid = FLIP_MID if e["kind"] == "flip" else SWAP_MID
            if st["tau"] < mid:
                st["value"], st["label"], st["style"] = e["old"], e["old_label"], e["old_style"]
                st["face"] = ("old", st["tau"] / mid)
            elif st["tau"] < e["roll"]:
                st["face"] = ("new", (st["tau"] - mid) / (e["roll"] - mid))
        if e["kind"] == "first":
            st["slide"] = st["tau"] / SLIDE_S
        if self.moment is not None:
            L = self.landing()
            if t >= L:
                st["gold"] = max(st["gold"], sstep((t - L) / 0.28))
                st["since_landing"] = t - L
            if e["kind"] == "moment" or t >= self.moment["t"]:
                tm = t - self.moment["t"]
                rise = ease_out_back(tm / 0.6) if tm >= 0 else 0.0
                fall = sstep((tm - (MOMENT_ROLL + MOMENT_HOLD_S)) / MOMENT_RETURN_S)
                st["hold"] = max(0.0, rise * (1 - fall)) if tm < MOMENT_ROLL + MOMENT_HOLD_S + MOMENT_RETURN_S else 0.0
        return st


# --------------------------------------------------------------------------- corner rule
BADGE_RECT = (CORNER[0], CORNER[1], CORNER[0] + PW, CORNER[1] + PH)


def _hit(a, b, margin=12):
    return a[0] - margin < b[2] and b[0] < a[2] + margin and a[1] - margin < b[3] and b[1] < a[3] + margin


def badge_mode(shot):
    """Target compact factor of the badge over a shot: 0.0 = full size, 1.0 = compact (0.70x, tucked into the corner).
    clone_grid: compact when any panel (1080p page rect) reaches the full-size badge, always for a mosaic; insert (paper prop): always
    compact; still / card / anything else: full size."""
    if not shot:
        return 0.0
    ty = shot.get("type")
    if ty == "insert":
        return 1.0
    if ty == "clone_grid":
        if (shot.get("grid") or {}).get("mode") == "mosaic":
            return 1.0
        for p in shot.get("panels") or []:
            x, y, w, h = p["rect"]
            if _hit(BADGE_RECT, (x, y, x + w, y + h)):
                return 1.0
        return 0.0
    return 0.0


def badge_modes(prev, shot):
    """(compact factor the badge comes from, compact factor of this shot): the pair compact_blend eases between on the shot's
    first frames.  The programme's first shot has nothing to come from: it starts in its own mode.  THE definition of what a
    shot's badge depends on besides the scoreboard spec: the renderer (compositor.SegmentContext) and the segment cache key
    (compositor.segment_jobs) both take it from here, so they cannot drift apart."""
    cur = badge_mode(shot)
    return (badge_mode(prev) if prev else cur), cur


def compact_blend(mode_prev, mode_cur, i):
    """Compact factor on frame i of a shot: eases from the previous shot's mode to this shot's over COMPACT_BLEND_FRAMES."""
    return mode_prev + (mode_cur - mode_prev) * sstep((i + 1) / COMPACT_BLEND_FRAMES)


# --------------------------------------------------------------------------- sprites
def _rr(w, h, r, ss=4):
    im = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius=r * ss, fill=255)
    return im.resize((w, h), Image.LANCZOS)


def _lerp(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(len(a)))


def _plate_parts(K, px, w):
    """The width-dependent sprites of a plate w design px wide (hi-res px): canvas, plate mask, shadow, fill, keylines, glow, sheen."""
    o = SimpleNamespace()
    o.cw, o.ch = px(w + 2 * MARGIN), px(PH + 2 * MARGIN)
    o.ox = o.oy = px(MARGIN)
    pw, ph = px(w), px(PH)
    o.pw, o.ph = pw, ph
    r = px(PLATE_R)
    plate_mask = np.asarray(_rr(pw, ph, r), np.float32) / 255
    o.plate_mask = plate_mask
    # shadow (baked, premultiplied black)
    sh = Image.new("L", (o.cw, o.ch), 0)
    sh.paste(Image.fromarray((plate_mask * 255).astype(np.uint8)), (o.ox, o.oy + px(5)))
    o.shadow = np.asarray(sh.filter(ImageFilter.GaussianBlur(px(11))), np.float32) / 255 * 0.78
    # plate fill: vertical gradient, faint top sheen
    yy = np.linspace(0, 1, ph, dtype=np.float32)[:, None]
    base = np.stack([14 + 8 * (1 - yy), 13 + 7 * (1 - yy), 18 + 10 * (1 - yy)], -1) * np.ones((1, pw, 1), np.float32)
    base[:px(2.0)] += 18
    o.fill_rgb = base
    o.fill_a = plate_mask * 0.86
    # keyline ring masks (outer line + faint inner line)
    kl = Image.new("L", (pw * 2, ph * 2), 0)
    d = ImageDraw.Draw(kl)
    w2 = max(2, int(round(2.0 * K)))
    d.rounded_rectangle([0, 0, pw * 2 - 1, ph * 2 - 1], radius=r * 2, outline=255, width=w2 * 2 // 1)
    o.keyline = np.asarray(kl.resize((pw, ph), Image.LANCZOS), np.float32) / 255
    inner = Image.new("L", (pw * 2, ph * 2), 0)
    g = px(5) * 2
    ImageDraw.Draw(inner).rounded_rectangle([g, g, pw * 2 - 1 - g, ph * 2 - 1 - g], radius=max(2, r * 2 - g), outline=255, width=2)
    o.inner = np.asarray(inner.resize((pw, ph), Image.LANCZOS), np.float32) / 255
    # glow mask (frame level, 1x design px scaled with the badge)
    g = px(GLOW_PAD)
    gm = Image.new("L", (pw + 2 * g, ph + 2 * g), 0)
    gm.paste(Image.fromarray((plate_mask * 255).astype(np.uint8)), (g, g))
    o.glow = np.asarray(gm.filter(ImageFilter.GaussianBlur(px(26))), np.float32) / 255
    o.glow_pad = g
    # sweep sheen: diagonal soft band
    o.sheen_coord = np.arange(pw, dtype=np.float32)[None, :] - np.arange(ph, dtype=np.float32)[:, None] * 0.55
    return o


def _blood_fill(P):
    """Blood-red plate fill (IZANAGI LEFT style), cached on the plate sprites."""
    if getattr(P, "_blood", None) is None:
        ph, pw = P.fill_rgb.shape[:2]
        yy = np.linspace(0, 1, ph, dtype=np.float32)[:, None, None]
        top, bot = (np.asarray(c, np.float32) for c in BLOOD["fill"])
        f = (top * (1 - yy) + bot * yy) * np.ones((1, pw, 1), np.float32)
        f[:max(1, int(round(ph * 0.03)))] += 30
        P._blood = np.clip(f, 0, 255)
    return P._blood


class _Sprites:
    """Everything static, rendered once per output size at S_HI x the 1080p design px (a wider plate for 5+ digits on demand)."""

    def __init__(self, H, label):
        self.K = S_HI * H / 1080.0
        K = self.K
        px = lambda v: int(round(v * K))
        self.px = px
        self.__dict__.update(vars(_plate_parts(K, px, PW)))       # the PW plate lives on the sprites themselves
        self._plates = {}
        # label masks (normal / moment text are made lazily)
        self._lab = {}
        self.label = label
        # tile (rounded dark rect) and drum strips
        self.tw, self.th = px(TILE_W), px(TILE_H)
        self.tile = np.asarray(_rr(self.tw, self.th, px(5)), np.float32) / 255
        vv = np.linspace(-1, 1, self.th, dtype=np.float32)
        self.drum_w = (1.0 - 0.58 * np.abs(vv) ** 3)[:, None]
        self.pitch = px(PITCH)
        self.strips = {}
        fnt = font("anton", CAP_PT * K)
        for L in (10, 11):
            cells = []
            for s in list(range(L)) + [0]:
                cell = Image.new("L", (self.tw, self.pitch), 0)
                dd = ImageDraw.Draw(cell)
                ch = "½" if s == HALF else str(s)
                dd.text((self.tw / 2, self.pitch / 2 + 0.5 * K), ch, font=fnt, fill=255, anchor="mm")
                cells.append(np.asarray(cell, np.float32) / 255)
            self.strips[L] = np.concatenate(cells, 0)
        # comma: sits on the digits' baseline (measured from the rendered '8') and hangs a little below it
        rows = np.where(self.strips[10][8 * self.pitch:9 * self.pitch].max(axis=1) > 0.5)[0]
        base = int(rows.max()) - (self.pitch - self.th) // 2
        cm = Image.new("L", (px(COMMA_W), self.th), 0)
        ImageDraw.Draw(cm).text((px(COMMA_W) / 2, base + px(1)), ",", font=font("anton", CAP_PT * K * 0.66), fill=255, anchor="ms")
        self.comma = np.asarray(cm, np.float32) / 255

    def plate(self, w):
        """Plate sprites for a plate w design px wide: the sprites themselves at PW, else built once per hi-res px width."""
        if w == PW:
            return self
        key = self.px(w)
        if key not in self._plates:
            if len(self._plates) > 24:
                self._plates.clear()
            self._plates[key] = _plate_parts(self.K, self.px, key / self.K)
        return self._plates[key]

    def label_mask(self, text, pt=LABEL_PT, track=LABEL_TRACK, width=None):
        """Label mask, sized to fit the PW plate (it never grows with a wider plate) and centred in `width` hi-res px (default PW)."""
        key = (text, pt, track) if width is None else (text, pt, track, width)
        if key not in self._lab:
            K = self.K
            mw = self.pw if width is None else width
            f = font("bebas", pt * K)
            tw = sum(f.getlength(c) for c in text) + track * K * (len(text) - 1)
            if tw > self.pw * 0.86:                       # a longer label shrinks (size and tracking) to fit the plate; "YEARS TRAINED" never does
                k = self.pw * 0.86 / tw
                pt, track = pt * k, track * k
                f = font("bebas", pt * K)
                tw = sum(f.getlength(c) for c in text) + track * K * (len(text) - 1)
            m = Image.new("L", (mw, int(round(pt * 1.1 * K))), 0)
            d = ImageDraw.Draw(m)
            x = (mw - tw) / 2
            for c in text:
                d.text((x, 0), c, font=f, fill=255)
                x += f.getlength(c) + track * K
            self._lab[key] = np.asarray(m, np.float32) / 255
        return self._lab[key]


_NO_CACHE = bool(os.environ.get("COPYCAT_NO_OVERLAY_CACHE"))     # debugging escape hatch: bypass the overlay memos
_SPR = {}
_EDGE = {}


def sprites(H, label):
    k = (H, label)
    if k not in _SPR:
        _SPR.clear()
        _SPR[k] = _Sprites(H, label)
    return _SPR[k]


# --------------------------------------------------------------------------- painter
def _paste(dst_rgb, dst_a, src_a, color, x, y, gain=1.0):
    """Premultiplied-aware 'over' of a flat colour (3-tuple or HxWx3) with mask src_a onto the canvas at (x, y)."""
    h, w = src_a.shape
    X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + w, dst_a.shape[1]), min(y + h, dst_a.shape[0])
    if X1 <= X0 or Y1 <= Y0:
        return
    a = src_a[Y0 - y:Y1 - y, X0 - x:X1 - x] * gain
    col = color if isinstance(color, tuple) else color[Y0 - y:Y1 - y, X0 - x:X1 - x]
    c = np.asarray(col, np.float32) if isinstance(col, tuple) else col
    d = dst_rgb[Y0:Y1, X0:X1]
    d[:] = d * (1 - a[..., None]) + c * a[..., None]
    dst_a[Y0:Y1, X0:X1] = dst_a[Y0:Y1, X0:X1] * (1 - a) + a


class ScoreboardPainter:
    def __init__(self, W, H, spec):
        self.W, self.H, self.r = W, H, H / 1080.0
        self.tl = Timeline(spec)
        self.spr = sprites(H, self.tl.label)
        self._last = None
        self._bars = {}
        self._cv_memo = []                     # [(key, (cv_rgb, cv_a))], newest last; pure memo of _canvas (never mutated by callers)
        self._small_memo = []                  # [(key, small)], the premultiplied + resized badge
        self._glow_memo = {}                   # (K, plate width in hi-res px, f) -> resized glow kernel (values, never id())

    # ---- column model -------------------------------------------------------------------------------------------
    def _columns(self, st, t):
        """-> (list of (place, pos in cells, alpha, speed cells/s, nsym), layout dict, number width, comma alpha)."""
        e, tau = st["event"], st["tau"]
        new = symbols(st["value"]) if st["value"] is not None else {0: 0}
        old = symbols(e["old"]) if (e and e["old"] is not None) else None
        n_new = max(new) + 1
        if (e is None or tau is None or e["kind"] in ("first", "flip") or e.get("swap") or tau >= e["roll"] + 0.4 or old is None):
            lay, w = layout_x(n_new)
            cols = [(k, float(new[k]), 1.0, 0.0, 11 if (k == 0 and new[0] == HALF) else 10) for k in sorted(new)]
            return cols, lay, w, {kc: (1.0 if n_new > kc else 0.0) for kc in (3, 6)}
        n_old = max(old) + 1
        n = max(n_old, n_new)
        roll = e["roll"]
        moment = e["kind"] in ("moment", "ff_in", "ff_out")        # every drum spins (the moment; a jump to / from the future)
        sgn = -1 if e.get("dir", 1) < 0 else 1                      # a count-down rolls the drums the other way
        stag = STAGGER * {"moment": 1.6, "ff_in": 0.5, "ff_out": 0.4}.get(e["kind"], 1.0)
        dur = max(roll - stag * (n - 1), 0.25)
        lay_o, w_o = layout_x(n_old)
        lay_n, w_n = layout_x(n_new)
        lk = layout_k(e, tau)
        lay = {}
        for key in set(lay_o) | set(lay_n):
            lay[key] = lay_o[key] + (lay_n[key] - lay_o[key]) * lk if key in lay_o and key in lay_n else lay_n.get(key, lay_o.get(key))
        w = w_o + (w_n - w_o) * lk
        cols = []
        for k in range(n):
            L = 11 if (k == 0 and HALF in (old.get(0), new.get(0))) else 10
            gone = k not in new                                  # a leading drum that a count-down drops (1,000 -> 999)
            a, b = old.get(k), (0 if gone else new[k])
            fresh = a is None
            a0 = 0 if fresh else a
            d = (b - a0) % L if sgn > 0 else -((a0 - b) % L)
            if k == 0:
                T = d + sgn * L * (3 if moment else 2)           # the units drum always spins; the others only when they change
            elif d == 0 and not fresh and not moment:            # (in the moment every drum spins, even one that lands where it was)
                T = 0
            else:
                T = d + sgn * L * (2 if moment else 1)
            p = (tau - stag * k) / dur
            pos = a0 + T * ease_out(p)
            speed = abs(T) * 3 * (1 - p) ** 2 / dur if 0 < p < 1 else 0.0
            if p >= 1:
                pos = float(b)
                q = (tau - stag * k - dur) / 0.30
                if T and q < 1:                                 # small mechanical settle
                    pos += sgn * 0.06 * math.sin(q * 9.0) * (1 - q) ** 2
            alpha = sstep(p * 2.2) if fresh else ((1.0 - sstep((p - 0.25) * 2.5)) if gone else 1.0)
            cols.append((k, pos % L, alpha, speed, L))
        ca = {}
        for kc in (3, 6):                                       # thousands / millions comma fade in or out with their digit
            if n_new <= kc:
                ca[kc] = 0.0 if n_old <= kc else 1.0 - sstep((tau - roll * 0.5) / 0.4)
            else:
                ca[kc] = 1.0 if n_old > kc else sstep((tau - roll * 0.6) / 0.4)
        return cols, lay, w, ca

    # ---- badge canvas -------------------------------------------------------------------------------------------
    def _canvas(self, st, t, fx):
        return self._canvas_k(st, t, fx)[:2]

    def _canvas_k(self, st, t, fx):
        """-> (cv_rgb, cv_a, key). The canvas is a pure function of the column model, the plate / style / label and the fx values;
        a memo on exactly those (the cached arrays are shared: callers must not write to them) skips the rebuild on settled frames."""
        cols, lay, nw, comma_a = self._columns(st, t)
        if _NO_CACHE:
            cv_rgb, cv_a = self._canvas_build(st, t, fx, (cols, lay, nw, comma_a))
            return cv_rgb, cv_a, None
        key = (tuple(cols), tuple(sorted(lay.items())), tuple(sorted(comma_a.items())), st.get("style"),
               st.get("label") or self.tl.label, tuple(sorted(fx.items(), key=lambda kv: kv[0])))
        for k, v in self._cv_memo:
            if k == key:
                return v[0], v[1], key
        cv_rgb, cv_a = self._canvas_build(st, t, fx, (cols, lay, nw, comma_a))
        self._cv_memo.append((key, (cv_rgb, cv_a)))
        del self._cv_memo[:-2]
        return cv_rgb, cv_a, key

    def _canvas_build(self, st, t, fx, colmodel):
        S = self.spr
        P = S.plate(fx.get("pw", PW))                    # plate sprites (S itself at PW)
        cv_rgb = np.zeros((P.ch, P.cw, 3), np.float32)
        cv_a = np.zeros((P.ch, P.cw), np.float32)
        gold, glow = fx["gold"], fx["glow"]
        blood = st.get("style") == "blood"
        # shadow
        cv_a[:] = P.shadow
        # plate
        _paste(cv_rgb, cv_a, P.fill_a, _blood_fill(P) if blood else P.fill_rgb, P.ox, P.oy)
        # tiles + digits
        cols, lay, nw, comma_a = colmodel
        K = S.K
        cx = P.ox + P.pw / 2
        ty = P.oy + S.px(TILE_Y)
        if blood:
            dig_top, dig_bot = (np.array(c, np.float32) for c in BLOOD["dig"])
        else:
            dig_top = np.array(_lerp(CREAM[0], GOLD_DIG[0], gold), np.float32)
            dig_bot = np.array(_lerp(CREAM[1], GOLD_DIG[1], gold), np.float32)
        warm = np.array((255, 176, 86), np.float32)
        gk = np.linspace(0, 1, S.th, dtype=np.float32)[:, None, None]
        grad = dig_top * (1 - gk) + dig_bot * gk
        if not blood:
            grad = grad * (1 - 0.35 * glow * (1 - gold)) + warm * 0.35 * glow * (1 - gold)
        tile_rgb = BLOOD["tile"] if blood else (4, 4, 7)
        for k, pos, alpha, speed, L in cols:
            kx = lay[("d", k)] * K
            x0 = int(round(cx + kx - S.tw / 2))
            _paste(cv_rgb, cv_a, S.tile, tile_rgb, x0, ty, 0.72 * alpha)
            o = int(round(pos * S.pitch + (S.pitch - S.th) / 2))
            strip = S.strips[L]
            win = strip[o:o + S.th]
            if win.shape[0] < S.th:
                win = np.concatenate([win, strip[:S.th - win.shape[0]]], 0)
            blur = int(min(S.th * 0.55, speed * self.r * S_HI * 0.9 / 30.0 * PITCH * 0.5))
            if blur >= 3:
                win = cv2.blur(win, (1, blur | 1))
                win = np.clip(win * 1.0, 0, 1)
            win = win * S.drum_w * alpha
            _paste(cv_rgb, cv_a, win, grad, x0, ty)
        for ckey, kc in ((("c",), 3), (("c", 6), 6)):
            if comma_a.get(kc, 0.0) > 0.01 and ckey in lay:
                _paste(cv_rgb, cv_a, S.comma, tuple(dig_bot), int(round(cx + lay[ckey] * K - S.px(COMMA_W) / 2)), ty, comma_a[kc])
        # label (moment: crossfades nothing - the banner carries the text)
        lab = S.label_mask(st.get("label") or self.tl.label, width=None if P is S else P.pw)
        lcol = BLOOD["label"] if blood else _lerp(LABEL_RGB, LABEL_GOLD, gold)
        _paste(cv_rgb, cv_a, lab, tuple(lcol), P.ox, P.oy + S.px(LABEL_Y - 3), 0.96)
        # keylines
        kcol = BLOOD["key"] if blood else _lerp(ORANGE, GOLD, gold)
        kcol = _lerp(kcol, (255, 236, 190), 0.55 * fx["flashplate"])
        _paste(cv_rgb, cv_a, P.keyline, tuple(kcol), P.ox, P.oy, min(1.0, 0.92 + 0.08 * glow))
        _paste(cv_rgb, cv_a, P.inner, tuple(kcol), P.ox, P.oy, 0.16 + 0.18 * glow + 0.3 * fx["flashplate"])
        # sheen sweep over the plate (tick: soft, moment: strong)
        if fx["sheen"] is not None and fx["sheen_a"] > 0:
            c = fx["sheen"] * (P.pw + P.ph * 0.55 + 90 * K) - 45 * K
            band = np.exp(-((P.sheen_coord - c) / (22 * K)) ** 2) * P.plate_mask * fx["sheen_a"]
            _paste(cv_rgb, cv_a, band, (255, 244, 220), P.ox, P.oy)
        # plate flash (moment landing): fill the plate with warm white
        if fx["flashplate"] > 0:
            _paste(cv_rgb, cv_a, P.plate_mask, BLOOD["flashplate"] if blood else (255, 226, 150), P.ox, P.oy, 0.55 * fx["flashplate"])
        if fx.get("bar") is not None and fx.get("bar_a", 0) > 0.01:
            self._bar(cv_rgb, cv_a, P, fx["bar"], fx["bar_a"], blood, gold, glow)
        return cv_rgb, cv_a

    def _bar(self, cv_rgb, cv_a, P, frac, a, blood, gold, glow):
        """Progress bar under the plate: dark rounded track, gradient fill to `frac`, a bright head and faint tenth marks."""
        S = self.spr
        K = S.K
        key = ("bar", P.pw)
        if key not in self._bars:
            bw, bh = P.pw - 2 * S.px(BAR_INSET), max(4, S.px(BAR_H))
            track = np.asarray(_rr(bw, bh, bh // 2), np.float32) / 255
            outer = np.asarray(_rr(bw + 2 * S.px(2), bh + 2 * S.px(2), bh // 2 + S.px(2)), np.float32) / 255
            self._bars[key] = (bw, bh, track, outer)
        bw, bh, track, outer = self._bars[key]
        x0, y0 = P.ox + S.px(BAR_INSET), P.oy + P.ph + S.px(BAR_Y)
        _paste(cv_rgb, cv_a, outer, (6, 4, 6), x0 - S.px(2), y0 - S.px(2), 0.78 * a)
        _paste(cv_rgb, cv_a, track, (40, 30, 34) if blood else (38, 33, 28), x0, y0, 0.95 * a)
        fill_w = max(frac * bw, float(bh))                       # never less than a dot: the bar reads as a bar at 0 %
        if True:
            xs = np.arange(bw, dtype=np.float32)[None, :]
            cover = np.clip(fill_w - xs, 0, 1)
            m = track * cover
            c0, c1 = BLOOD["bar"] if blood else GOLD_BAR
            if not blood and gold < 1:
                c0, c1 = _lerp((255, 196, 120), c0, gold), _lerp((255, 122, 26), c1, gold)
            gx = (xs / max(bw - 1, 1))[..., None]
            col = np.asarray(c1, np.float32) * (1 - gx) + np.asarray(c0, np.float32) * gx
            col = np.broadcast_to(col, (bh, bw, 3)).copy()
            col[: max(1, bh // 3)] = np.minimum(col[: max(1, bh // 3)] + 40, 255)      # top highlight
            _paste(cv_rgb, cv_a, m, col, x0, y0, a)
            head = np.exp(-((xs - fill_w) / (3.0 * K)) ** 2) * track * min(1.0, 0.55 + 0.6 * glow)
            _paste(cv_rgb, cv_a, head, (255, 250, 236), x0, y0, a)
        for q in range(1, 10):                                   # faint tenth marks over the track
            xq = x0 + int(round(q * bw / 10))
            _paste(cv_rgb, cv_a, np.full((bh, max(1, S.px(1))), 0.35, np.float32), (0, 0, 0), xq, y0, a)

    # ---- effects state ------------------------------------------------------------------------------------------
    @staticmethod
    def _plate_w(st):
        """Plate width (design px) in this state: PW up to 4 digits; while a tick changes the digit count it eases with the drum layout."""
        e, tau = st["event"], st["tau"]
        w_new = plate_width(n_digits(st["value"]))
        if e is None or tau is None or e["kind"] == "first" or e["old"] is None:
            return w_new
        w_old = plate_width(n_digits(e["old"]))
        if w_old == w_new:
            return w_new
        return w_old + (w_new - w_old) * layout_k(e, tau)

    def _pose(self, st, t, compact):
        """-> dict(scale, x, y (plate top-left, output px), pw (plate width, design px), alpha, glow, gold, flashplate, sheen, sheen_a)."""
        r, W, H = self.r, self.W, self.H
        e, tau = st["event"], st["tau"]
        pw = self._plate_w(st)
        s_c = 1.0 + (COMPACT[0] - 1.0) * compact
        x_c = (CORNER[0] + (COMPACT[1][0] - CORNER[0]) * compact) * r
        y_c = (CORNER[1] + (COMPACT[1][1] - CORNER[1]) * compact) * r
        pop = hold = glow = 0.0
        sheen = None
        sheen_a = 0.0
        alpha = 1.0
        flashplate = 0.0
        x_off = 0.0
        sx, bump = 1.0, 0.0
        if tau is not None and e is not None:
            if e["kind"] == "first":
                sl = st["slide"]
                x_off = -(pw + 70) * r * (1 - ease_out_back(sl, 1.0)) if sl < 1 else 0.0
                alpha = sstep(sl / 0.35)
                glow = max(0.0, 1 - tau / 1.1) * 0.7 * sstep(tau / 0.3)
                if 0.25 < tau < 1.0:
                    sheen, sheen_a = (tau - 0.25) / 0.75, 0.30
            else:
                up = sstep(tau / POP_UP)
                down = sstep((tau - POP_UP) / POP_DOWN)
                pop = up * (1 - down)
                hold = sstep(tau / 0.3) * (1 - sstep((tau - HOLD_END) / HOLD_FALL))
                glow = (1 - math.exp(-tau / 0.05)) * math.exp(-tau / 0.75) if tau > 0 else 0.0
                if 0.1 < tau < 0.8:
                    sheen, sheen_a = (tau - 0.1) / 0.7, 0.26
            if e["kind"] == "moment":
                pop = 0.0
                hold = 0.0
                glow = 0.45 + 0.4 * min(1.0, tau / MOMENT_ROLL)
            if e["kind"] == "flip" or e.get("swap"):        # the badge turns over: squash to edge-on, swap faces, land with an overshoot
                big = e["kind"] == "flip"
                mid = FLIP_MID if big else SWAP_MID
                face = st.get("face")
                if face is not None:
                    side, u = face
                    sx = math.cos(math.pi / 2 * min(1.0, u) ** 1.6) if side == "old" else ease_out_back(u, 1.7)
                pop = 0.0
                hold = sstep((tau - mid) / 0.3) * (1 - sstep((tau - HOLD_END - mid) / HOLD_FALL)) if big else 0.0
                bump = math.sin(math.pi * min(1.0, tau / e["roll"])) * (FLIP_POP if big else 0.07)
                glow = (max(0.0, 1 - (tau - mid) / 1.2) * (1.0 if big else 0.55)) if tau >= mid else 0.25 * tau / mid
                if big and mid <= tau < mid + 0.5:
                    flashplate = 0.7 * (1 - (tau - mid) / 0.5)
                if mid + 0.05 < tau < mid + 0.8:
                    sheen, sheen_a = (tau - mid - 0.05) / 0.75, 0.55 if big else 0.3
        scale = s_c * (1 + POP_AMT * pop + HOLD_AMT * hold + bump)
        gold = st["gold"]
        glow_b = 0.10 + 0.06 * math.sin(2 * math.pi * t / 3.4)        # breathing
        if st["hold"] > 0 or st["since_landing"] is not None:
            sl_ = st["since_landing"]
            if sl_ is not None:
                flashplate = max(0.0, 1 - sl_ / 0.45)
                glow = max(glow, 0.9 * max(0.0, 1 - sl_ / 3.0) + GOLD_GLOW)
                if sl_ < 0.9:
                    sheen, sheen_a = sl_ / 0.9, 0.85
        if self.tl.gold_from_start:                      # already gold: it carries the after-moment glow from frame 0 (Part 1's last look)
            glow = max(glow, GOLD_GLOW)
        h = st["hold"]
        x, y = x_c, y_c
        if h > 0:
            hs = MOMENT_SCALE
            hx = W / 2 - pw * hs * r / 2
            hy = 0.145 * H
            scale = scale * (1 - h) + hs * h
            x = x_c * (1 - h) + hx * h
            y = y_c * (1 - h) + hy * h
        return dict(scale=scale, x=x + x_off, y=y, pw=pw, alpha=alpha, glow=max(glow, 0.0), glow_b=glow_b, gold=gold,
                    flashplate=flashplate, sheen=sheen, sheen_a=sheen_a, hold=h, sx=max(0.0, sx))

    # ---- frame level effects ------------------------------------------------------------------------------------
    @staticmethod
    def _add(frame, layer, x, y):
        h, w = layer.shape[:2]
        X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + w, frame.shape[1]), min(y + h, frame.shape[0])
        if X1 <= X0 or Y1 <= Y0:
            return
        roi = frame[Y0:Y1, X0:X1]
        cv2.add(roi, layer[Y0 - y:Y1 - y, X0 - x:X1 - x], dst=roi)

    def _glow(self, frame, pose, color, amount):
        S = self.spr
        if amount <= 0.004:
            return
        P = S.plate(pose.get("pw", PW))
        f = pose["scale"] * self.r / S.K
        # The kernel is resize(P.glow, f) and P.glow is a function of the sprite scale K and the plate's hi-res width only
        # (_plate_parts: the plate mask, the pad and the blur radius all follow from them).  Keyed by those VALUES: plates are
        # evicted (_Sprites.plate), and an object's id() is handed to the next object allocated at its address.
        gk = (S.K, P.pw, f)
        g = None if _NO_CACHE else self._glow_memo.get(gk)
        if g is None:
            g = cv2.resize(P.glow, None, fx=f, fy=f, interpolation=cv2.INTER_LINEAR)
            if not _NO_CACHE:
                if len(self._glow_memo) > 8:
                    self._glow_memo.clear()
                self._glow_memo[gk] = g
        layer = (g[..., None] * np.asarray(color, np.float32) * amount).clip(0, 255).astype(np.uint8)
        pad = P.glow_pad * f
        self._add(frame, layer, int(round(pose["x"] - pad)), int(round(pose["y"] - pad)))

    def _sparks(self, frame, st, pose, t):
        e, tau = st["event"], st["tau"]
        if e is None or tau is None or e["kind"] == "first":
            return
        if e["kind"] in ("ff_in", "ff_out"):
            return
        moment = e["kind"] == "moment"
        sources = [(tau, e["idx"], 13, (255, 168, 60), 1.0)]
        if moment and st["since_landing"] is not None:
            sources = [(tau, e["idx"], 14, (255, 190, 90), 0.8), (st["since_landing"], e["idx"] + 99, 70, (255, 214, 96), 1.5)]
        elif moment:
            sources = [(tau, e["idx"], 20, (255, 190, 90), 0.9)]
        if e["kind"] == "flip":
            sources = [(tau - FLIP_MID, e["idx"], 34, (255, 190, 90), 1.2)]
        if e.get("style") == "blood":
            sources = [(a, b, c, BLOOD["spark"], d) for a, b, c, _col, d in sources]
        r = self.r
        pw = pose["pw"]
        cx = pose["x"] + pw * pose["scale"] * r / 2
        cy = pose["y"] + (TILE_Y + TILE_H / 2) * pose["scale"] * r
        R = int(560 * r)
        x0, y0 = int(cx) - R, int(cy) - R
        layer = None
        for tt, seed, n, col, power in sources:
            if tt is None or tt < 0 or tt > 1.4:
                continue
            rg = np.random.default_rng(seed * 7919 + 13)
            if layer is None:
                layer = np.zeros((2 * R, 2 * R, 3), np.uint8)
            for _ in range(n):
                ang = rg.uniform(-math.pi * 0.95, -math.pi * 0.05) if rg.random() < 0.7 else rg.uniform(0, math.pi * 2)
                sp = rg.uniform(160, 520) * power * r
                life = rg.uniform(0.45, 1.0)
                if tt > life:
                    continue
                ox = rg.uniform(-0.45, 0.45) * pw * pose["scale"] * r
                oy = rg.uniform(-0.2, 0.2) * TILE_H * pose["scale"] * r
                vx, vy = math.cos(ang) * sp, math.sin(ang) * sp
                g = 820 * r
                px_ = R + ox + vx * tt
                py_ = R + oy + vy * tt + 0.5 * g * tt * tt
                vy2 = vy + g * tt
                fade = (1 - tt / life) ** 1.4
                tail = 0.028
                qx, qy = px_ - vx * tail, py_ - vy2 * tail
                c = tuple(int(v * fade) for v in _lerp(col, (255, 245, 200), 0.5 * (1 - tt / life)))
                cv2.line(layer, (int(qx), int(qy)), (int(px_), int(py_)), c, max(1, int(round(rg.uniform(0.9, 2.1) * r))), cv2.LINE_AA)
        if layer is not None:
            layer = cv2.add(layer, cv2.GaussianBlur(layer, (0, 0), 2.2 * r))
            self._add(frame, layer, x0, y0)

    def _flip_pulse(self, frame, u, col):
        """Frame-edge colour pulse when the flipped face lands (u = s after the edge-on instant): 0.8 s, edges only."""
        if not (0 <= u < 0.8):
            return
        a = 0.40 * math.exp(-u / 0.26) * sstep(u / 0.05)
        key = ("edge", self.W, self.H)
        if key not in _EDGE:
            q = 8
            yy, xx = np.mgrid[0:self.H // q, 0:self.W // q].astype(np.float32)
            d = np.hypot((xx / (self.W / q) - 0.5) * 1.6, (yy / (self.H / q) - 0.5) * 1.6 * 0.95)
            m = np.clip((d - 0.55) / 0.55, 0, 1) ** 1.5
            _EDGE.clear()
            _EDGE[key] = cv2.resize(m.astype(np.float32), (self.W, self.H), interpolation=cv2.INTER_LINEAR)[..., None]
        m = _EDGE[key] * a
        frame[:] = np.clip(frame.astype(np.float32) * (1 - m) + np.asarray(col, np.float32) * m, 0, 255).astype(np.uint8)

    def _rings(self, frame, st, pose):
        sl = st["since_landing"]
        if sl is None or sl > 1.3 or st["event"] is None or st["event"]["kind"] != "moment" and st["event"]["t"] < self.tl.moment["t"]:
            pass
        if sl is None or sl > 1.3:
            return
        r = self.r
        cx = int(pose["x"] + pose["pw"] * pose["scale"] * r / 2)
        cy = int(pose["y"] + PH * pose["scale"] * r / 2)
        R = int(self.W * 0.62)
        layer = np.zeros((2 * R, 2 * R, 3), np.uint8)
        any_ = False
        for k, (delay, maxr, thick) in enumerate(((0.0, 760, 12), (0.12, 980, 6))):
            p = (sl - delay) / 1.0
            if not (0 < p < 1):
                continue
            rad = ease_out(p) * maxr * r
            a = (1 - p) ** 1.6
            col = tuple(int(v * a) for v in (_lerp(BLOOD["ring"] if st.get("style") == "blood" else GOLD, (255, 250, 230), 0.4)))
            cv2.circle(layer, (R, R), int(rad), col, max(1, int(round(thick * (1 - 0.6 * p) * r))), cv2.LINE_AA)
            any_ = True
        if any_:
            layer = cv2.add(layer, cv2.GaussianBlur(layer, (0, 0), 3.0 * r))
            self._add(frame, layer, cx - R, cy - R)

    def _banner(self, frame, st, pose, t):
        """Gold "1,000 YEARS" tag sliding out from under the plate while the badge holds at 1.6x."""
        mt = self.tl.moment
        if mt is None:
            return
        tm = t - mt["t"]
        a0 = MOMENT_ROLL + 0.1
        a1 = MOMENT_ROLL + MOMENT_HOLD_S - 0.1
        if not (a0 <= tm <= a1 + 0.5):
            return
        r = self.r
        k_in = ease_out_back((tm - a0) / 0.45, 1.0)
        k_out = 1 - sstep((tm - a1) / 0.45)
        a = min(1.0, (tm - a0) / 0.2) * k_out
        if a <= 0:
            return
        S = self.spr
        f = font("anton", 40 * r)
        text = self.tl.moment_text
        track = 7 * r
        tw = sum(f.getlength(c) for c in text) + track * (len(text) - 1)
        padx, pady = 26 * r, 9 * r
        bw, bh = int(tw + 2 * padx), int(40 * r * 1.05 + 2 * pady)
        im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        blood = st.get("style") == "blood"
        d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=int(9 * r), fill=(BLOOD["banner_fill"] if blood else (18, 14, 8)) + (225,),
                            outline=(BLOOD["banner_edge"] if blood else GOLD) + (255,), width=max(2, int(2 * r)))
        x = padx
        for c in text:
            d.text((x, bh / 2 + 1.5 * r), c, font=f, fill=(BLOOD["banner_text"] if blood else (255, 226, 120)) + (255,), anchor="lm")
            x += f.getlength(c) + track
        arr = np.asarray(im, np.float32)
        arr[..., 3] *= a
        cx = pose["x"] + pose["pw"] * pose["scale"] * r / 2
        y = pose["y"] + PH * pose["scale"] * r + 16 * r - (1 - k_in) * 30 * r
        if self.tl.progress:                                     # below the progress bar
            y += (BAR_Y + BAR_H) * pose["scale"] * r
        x0, y0 = int(cx - bw / 2), int(y)
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + bw, self.W), min(y0 + bh, self.H)
        if X1 <= X0 or Y1 <= Y0:
            return
        sub = arr[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
        al = sub[..., 3:4] / 255.0
        roi = frame[Y0:Y1, X0:X1].astype(np.float32)
        frame[Y0:Y1, X0:X1] = np.clip(roi * (1 - al) + sub[..., :3] * al, 0, 255).astype(np.uint8)

    # ---- the public draw ----------------------------------------------------------------------------------------
    def rect(self, t, compact=0.0):
        """Plate rectangle (x0, y0, x1, y1) in output px at time t (None when hidden)."""
        st = self.tl.state(t)
        if not st["visible"]:
            return None
        p = self._pose(st, t, compact)
        s = p["scale"] * self.r
        return (p["x"], p["y"], p["x"] + p["pw"] * s, p["y"] + PH * s)

    def draw(self, frame, t, compact=0.0):
        """Draw onto an RGB uint8 frame in place; t = absolute time of the frame in the segment (s)."""
        st = self.tl.state(t)
        if not st["visible"]:
            return frame
        e = st["event"]
        h = 0.0
        if self.tl.moment is not None:
            tm = t - self.tl.moment["t"]
            if -0.2 < tm < MOMENT_ROLL + MOMENT_HOLD_S + MOMENT_RETURN_S:
                h = 1.0
        ce = compact * (1 - min(1.0, st["hold"] * 1.4))
        pose = self._pose(st, t, ce)
        pose["gold"] = st["gold"]
        if pose["alpha"] <= 0.003:
            return frame
        blood = st.get("style") == "blood"
        sx = pose.get("sx", 1.0)
        # soft glow under the badge: breathing + event pulse (+ big gold bloom in the moment)
        warm = BLOOD["glow"] if blood else _lerp(ORANGE, GOLD, st["gold"])
        self._glow(frame, pose, warm, (pose["glow_b"] * 0.55 + pose["glow"] * 0.62) * min(1.0, sx))
        if st["hold"] > 0.05:
            self._glow(frame, dict(pose, scale=pose["scale"] * 1.35, x=pose["x"] - pose["pw"] * pose["scale"] * self.r * 0.175,
                                   y=pose["y"] - PH * pose["scale"] * self.r * 0.175), BLOOD["glow"] if blood else GOLD,
                       0.35 * min(1.0, st["hold"]))
        fx_ = dict(gold=st["gold"], glow=max(pose["glow"], 0.0), flashplate=pose["flashplate"], sheen=pose["sheen"],
                   sheen_a=pose["sheen_a"], pw=pose["pw"])
        if self.tl.progress:
            fx_.update(bar=self.tl.bar_frac(st), bar_a=1.0 - min(1.0, ce * 1.6))
        cv_rgb, cv_a, ckey = self._canvas_k(st, t, fx_)
        S = self.spr
        f = pose["scale"] * self.r / S.K
        interp = cv2.INTER_AREA if f < 1 else cv2.INTER_LINEAR
        mx = MARGIN * pose["scale"] * self.r
        if abs(sx - 1.0) < 1e-6:
            small = None
            skey = None if ckey is None else (ckey, f)
            if skey is not None:
                for k, v in self._small_memo:
                    if k == skey:
                        small = v
                        break
            if small is None:
                prem = np.dstack([cv_rgb * cv_a[..., None], cv_a])
                small = cv2.resize(prem, None, fx=f, fy=f, interpolation=interp)
                if skey is not None:
                    self._small_memo.append((skey, small))      # read-only from here on (the blit below only slices it)
                    del self._small_memo[:-2]
            x0, y0 = int(round(pose["x"] - mx)), int(round(pose["y"] - mx))
        else:                                                           # flip: squashed about the plate's centre line
            prem = np.dstack([cv_rgb * cv_a[..., None], cv_a])
            wq = max(1, int(round(prem.shape[1] * f * sx)))
            small = cv2.resize(prem, (wq, max(1, int(round(prem.shape[0] * f)))), interpolation=cv2.INTER_AREA)
            small[..., :3] *= 0.45 + 0.55 * min(1.0, sx)                  # the face darkens as it turns edge-on
            cxo = pose["x"] + pose["pw"] * pose["scale"] * self.r / 2
            x0, y0 = int(round(cxo - wq / 2)), int(round(pose["y"] - mx))
        hh, ww = small.shape[:2]
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + ww, self.W), min(y0 + hh, self.H)
        if X1 > X0 and Y1 > Y0:
            sub = small[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
            a = np.clip(sub[..., 3:4], 0, 1) * pose["alpha"]
            roi = frame[Y0:Y1, X0:X1].astype(np.float32)
            frame[Y0:Y1, X0:X1] = np.clip(roi * (1 - a) + sub[..., :3] * pose["alpha"], 0, 255).astype(np.uint8)
        self._sparks(frame, st, pose, t)
        if e is not None and e["kind"] == "flip" and st["tau"] is not None:
            self._flip_pulse(frame, st["tau"] - FLIP_MID, BLOOD["glow"] if e.get("style") == "blood" else GOLD)
        if self.tl.moment is not None and st["since_landing"] is not None:
            self._rings(frame, st, pose)
            self._banner(frame, st, pose, t)
            sl = st["since_landing"]
            fi = sl * 30.0
            if 0 <= fi < FLASH_FRAMES:                                  # white flash on the whole frame, low opacity
                a = FLASH_PEAK * (1 - fi / FLASH_FRAMES)
                frame[:] = np.clip(frame.astype(np.float32) * (1 - a) + 255 * a, 0, 255).astype(np.uint8)
        return frame


def signature(spec, t0, t1):
    """Hashable description of everything in the scoreboard that can change the pixels of frames in [t0, t1] (the compositor's cache key)."""
    tl = Timeline(spec)
    ev = [(round(e["t"], 3), e["years"], e["kind"]) for e in tl.events if e["t"] <= t1 + 0.1]
    sig = (tl.start, tl.label, tl.moment_text, tl.moment_years, tuple(ev[-3:]), len(ev),
           round(tl.moment["t"], 3) if tl.moment and tl.moment["t"] <= t1 + 0.1 else None, tl.moment_beat, tl.gold_from_start)
    if any(k in (spec or {}) for k in ("mode", "style", "progress", "preview")) or any(e.get("flip") for e in (spec or {}).get("events") or []):
        sig += (tl.mode, tl.style, repr(tl.progress), tuple((e.get("label"), e.get("style")) for e in tl.events if e["t"] <= t1 + 0.1)[-3:])
    return sig


def timeline_from_spec(spec):
    return Timeline(spec)


# --------------------------------------------------------------------------- review driver
TEST_EVENTS = [(0.25, 0), (1.35, 1), (2.55, 13), (3.7, 835), (4.8, 900), (5.9, 999), (6.5, 1000)]
TEST_STILLS = [("00_before", 0.1), ("01_slide_mid", 0.55), ("02_zero", 1.2), ("03_tick_0_1_pop", 1.5), ("04_tick_0_1_mid", 1.75),
               ("05_tick_1_13_roll", 2.75), ("06_tick_835_900_roll", 4.95), ("07_999_hold", 6.4), ("08_moment_roll", 7.2),
               ("09_landing", 8.08), ("10_landing_ring", 8.3), ("11_hold_banner", 9.2), ("12_return", 10.3), ("13_gold_corner", 11.8)]
# --scenario: spec keys, counter events (t, value), stills (name, t, compact), clip length, still format, clip crf
SCENARIOS = {
    "part1": dict(spec={}, events=TEST_EVENTS, stills=TEST_STILLS + [("14_compact", 5.0, 1.0)], dur=12.0, ext="png", crf=16),
    # 10,000 YEARS (Part 2): gold 1,000 from frame 0, four- and five-digit ticks, the 10,000 moment (a new drum appears)
    "10000": dict(spec=dict(start_years=1000, gold_from_start=True, moment_years=10000, moment_text="10,000 YEARS", label="YEARS TRAINED"),
                  events=[(0.8, 1016), (2.4, 7500), (3.9, 8600), (5.3, 9470), (6.6, 10000)],
                  stills=[("00_start_gold_1000", 0.4), ("01_tick_1016_roll", 1.15), ("02_1016", 2.0), ("03_tick_7500_8600_roll", 4.25),
                          ("04_8600", 5.0), ("05_9470", 6.3), ("06_moment_new_drum", 7.1), ("07_moment_roll", 7.6), ("08_landing", 8.13),
                          ("09_landing_ring", 8.35), ("10_hold_banner", 9.2), ("11_return", 10.6), ("12_10000_corner", 12.0),
                          ("13_compact_10000", 12.0, 1.0), ("14_compact_8600", 5.0, 1.0)], dur=13.0, ext="jpg", crf=20),
    # 1,000 SHARINGAN Part 2: the moment is an EVENT on a chosen counter beat (b2 here), not a number milestone
    "mangekyo": dict(spec=dict(start_years=1000, gold_from_start=True, moment_years=None, moment_beat="b2", moment_text="MANGEKYO",
                               label="JUTSU COPIED"),
                     events=[(0.8, 1240), (2.4, 1480), (4.0, 1512)],
                     stills=[("00_start_gold_1000", 0.4), ("01_moment_roll", 4.9), ("02_hold_banner", 6.4)], dur=9.0, ext="jpg", crf=20),
    # 100,000 YEARS (Part 3): gold 10,000 + progress bar, a flash-forward preview of 100,000, ticks, 99,999 -> 100,000 (a sixth drum)
    "100k": dict(spec=dict(start_years=10000, gold_from_start=True, moment_years=100000, moment_text="100,000 YEARS", label="YEARS TRAINED",
                           progress={"from": 10000, "to": 100000}, preview=dict(years=100000, spans=[[0.8, 3.0]])),
                 events=[(3.6, 10110), (5.2, 91000), (6.6, 99999), (8.0, 100000)],
                 stills=[("00_start_10000_bar", 0.4), ("01_ff_in_roll", 1.05), ("02_preview_100000", 2.2), ("03_snap_back", 3.15),
                         ("04_back_10000", 3.45), ("05_tick_10110_roll", 3.95), ("06_10110", 4.9), ("07_99999", 7.6),
                         ("08_moment_new_drum", 8.75), ("09_landing", 9.55), ("10_hold_banner", 10.6), ("11_100000_corner", 12.6),
                         ("12_compact_100000", 12.6, 1.0)], dur=13.0, ext="jpg", crf=20),
    # 1,000,000 YEARS (Part 4): gold 100,000 + progress bar to 1,000,000, a preview of 1,000,000 (seven digits, two commas),
    # small and huge ticks, 999,999 -> 1,000,000 (a seventh drum and a second comma)
    "1m": dict(spec=dict(start_years=100000, gold_from_start=True, moment_years=1000000, moment_text="1,000,000 YEARS", label="YEARS TRAINED",
                         progress={"from": 100000, "to": 1000000}, preview=dict(years=1000000, spans=[[0.8, 3.0]])),
               events=[(3.6, 100025), (5.2, 325000), (6.6, 999999), (8.0, 1000000)],
               stills=[("00_start_100000_bar", 0.4), ("01_ff_in_roll", 1.05), ("02_preview_1000000", 2.2), ("03_snap_back", 3.15),
                       ("04_back_100000", 3.45), ("05_tick_100025_roll", 3.95), ("06_325000", 6.0), ("07_999999", 7.6),
                       ("08_moment_new_drum", 8.75), ("09_landing", 9.55), ("10_hold_banner", 10.6), ("11_1000000_corner", 12.6),
                       ("12_compact_1000000", 12.6, 1.0)], dur=13.0, ext="jpg", crf=20),
    # 1,000 IZANAGI (Part 3): JUTSU COPIED 3,400 gold, a preview of "1" IZANAGI LEFT, the FLIP 3,600 -> IZANAGI LEFT 1,000, counting down,
    # the "1 LEFT" moment (moment_beat), 0
    "izanagi": dict(spec=dict(start_years=3400, gold_from_start=True, moment_years=None, moment_beat="b6", moment_text="1 LEFT",
                              label="JUTSU COPIED", preview=dict(years=1, label="IZANAGI LEFT", style="blood", spans=[[0.6, 2.4]])),
                    events=[(3.0, 3600), (4.6, 1000, {"label": "IZANAGI LEFT", "mode": "down"}), (6.6, 999), (7.8, 400), (9.0, 300),
                            (10.2, 10), (11.4, 1), (16.2, 0)],
                    stills=[("00_jutsu_3400", 0.3), ("01_preview_swap", 0.72), ("02_preview_1_left", 1.5), ("03_swap_back", 2.55),
                            ("04_tick_3600_roll", 3.35), ("05_flip_squash", 4.85), ("06_flip_edge_new", 5.12), ("07_flip_landed", 5.45),
                            ("08_izanagi_1000", 6.3), ("09_tick_1000_999_roll", 7.05), ("10_999", 7.6), ("11_down_400_300_roll", 9.35),
                            ("12_300", 10.0), ("13_moment_roll_10_1", 11.9), ("14_landing", 12.95), ("15_hold_1_left", 13.9),
                            ("16_return", 15.3), ("17_tick_0_roll", 16.45), ("18_zero", 17.3), ("19_compact_300", 10.0, 1.0)],
                    dur=17.6, ext="jpg", crf=20),
}


def _test_scene(path_a, path_b, W, H, fps, dur=12.0):
    from .compositor import make_scene, make_vignette
    vig = make_vignette(W, H)
    h = round(dur / 2, 3)
    shots = [dict(id="t1", type="still", start=0.0, end=h, camera="slow_push_in", focus=[0.5, 0.45], layout="fill", _abs_path=path_a),
             dict(id="t2", type="still", start=h, end=dur, camera="slow_pull_out", focus=[0.5, 0.45], layout="fill", _abs_path=path_b)]
    return [(s, make_scene(s, W, H, fps, vig)) for s in shots]


def run_test(out, W=1920, H=1080, fps=30, frames=None, label=None, moment_text=None, start=None, scenario="part1"):
    import subprocess
    sc_ = SCENARIOS[scenario]
    root = Path(__file__).resolve().parent.parent
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    a = str(root / "assets/cache/naruto/images/nr_0792.jpg")
    b = str(root / "assets/cache/naruto/images/nr_0950.jpg")
    dur = sc_["dur"]
    scenes = _test_scene(a, b, W, H, fps, dur)
    spec = dict(sc_["spec"], events=[dict(t=ev[0], years=ev[1], beat=f"b{i}", **({"flip": ev[2]} if len(ev) > 2 else {}))
                                      for i, ev in enumerate(sc_["events"])])
    pv = spec.get("preview")
    if pv:                                                   # the compositor's flash-forward look over the preview spans
        from .vfx import flash_forward
    for k_, v_ in (("label", label), ("moment_text", moment_text), ("start_years", start)):
        if v_ is not None:
            spec[k_] = v_
    pt = ScoreboardPainter(W, H, spec)
    total = int(round(dur * fps))

    def frame_at(f, compact=0.0):
        t = f / fps
        s, sc = scenes[0] if t < scenes[1][0]["start"] else scenes[1]
        n = int(round((s["end"] - s["start"]) * fps))
        fr = np.ascontiguousarray(sc.frame(f - int(round(s["start"] * fps)), n))
        if pv:
            fr = flash_forward(fr, t, pv["spans"])
        return pt.draw(fr, t, compact)
    for still in sc_["stills"]:
        name, t, compact = (still + (0.0,))[:3]
        f = min(int(round(t * fps)), total - 1)
        im = Image.fromarray(frame_at(f, compact))
        im.save(out / f"still_{name}.{sc_['ext']}", **({"quality": 92} if sc_["ext"] == "jpg" else {}))
    if frames:
        print(f"[scoreboard] {len(sc_['stills'])} stills ({scenario}) -> {out}")
        return
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-c:v", "libx264", "-crf", str(sc_["crf"]), "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
           str(out / "scoreboard_test.mp4")]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(total):
        p.stdin.write(frame_at(f).tobytes())
    p.stdin.close()
    p.wait()
    print(f"[scoreboard] test clip + {len(sc_['stills'])} stills ({scenario}) -> {out}")


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(prog="copycat.scoreboard")
    ap.add_argument("cmd", choices=["test"])
    ap.add_argument("--out", help="default build/copycat/scoreboard_test (part1), build/copycat/part3/scoreboard_test (100k, izanagi)")
    ap.add_argument("--scenario", choices=sorted(SCENARIOS), default="part1",
                    help="part1 = the 0 -> 1,000 film; 10000 = 10,000 YEARS (Part 2); mangekyo = 1,000 SHARINGAN Part 2 (event moment); "
                         "100k = 100,000 YEARS (Part 3: bar, preview, six digits); izanagi = 1,000 IZANAGI (Part 3: flip, count-down, 1 LEFT, 0)")
    ap.add_argument("--stills-only", action="store_true")
    ap.add_argument("--label")
    ap.add_argument("--moment-text")
    ap.add_argument("--start", type=float)
    a = ap.parse_args(argv)
    if not a.out:
        sub = f"part3/scoreboard_test/{a.scenario}" if a.scenario in ("100k", "izanagi", "1m") else "scoreboard_test"
        a.out = str(Path(__file__).resolve().parent.parent / "build/copycat" / sub)
    run_test(a.out, frames=a.stills_only, label=a.label, moment_text=a.moment_text, start=a.start, scenario=a.scenario)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
