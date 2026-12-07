"""Phrase-grouped captions for vertical comedy (separate from the picture engine: the renderer calls ``draw`` last, and a
clean version simply skips it).

Pages: 1-6 words, at most 2 lines, broken at sentence / clause punctuation and pauses >= 0.35 s, timed from the forced-aligned
word times in the render manifest. Style: off-white heavy type (Anton), restrained dark outline + soft shadow, ONE accent colour on
key words only (production.json "caption_accent"). Placement: the central safe band (default centre y = 1330 of 1920, i.e. above
the bottom 20 %), horizontally centred slightly left of centre and at most 820 px wide, clear of the right-hand app controls.
Inner monologue and off-screen speakers get a small label pill above the page.
"""
from __future__ import annotations

import re

from . import fx

SIZE = 84
MAX_W = 820
CX = 520
CY = 1330
BOTTOM_LIMIT = 1536                       # nothing below the bottom 20 %
OFFWHITE = (247, 242, 232)
STROKE = (18, 12, 12)
LEAD, HOLD, MIN_PAGE = 0.10, 0.40, 0.55
ENTER, EXIT = 0.10, 0.08


def _clean(w):
    return re.sub(r"[^\w’']", "", w.lower())


def pages_for(shot: dict, prod: dict) -> list[dict]:
    ws = shot["words"]
    acc = {_clean(a) for a in prod.get("caption_accent", {}).get(shot["id"], [])}
    groups, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w)
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        brk = nxt is None or len(cur) >= 6
        if nxt is not None and not brk:
            if re.search(r"[.?!…:]$", w["w"]) and len(cur) >= 1:
                brk = True
            elif re.search(r"[,;]$", w["w"]) and len(cur) >= 3:
                brk = True
            elif nxt["start"] - w["end"] >= 0.35 and len(cur) >= 2:
                brk = True
        if brk:
            groups.append(cur)
            cur = []
    # merge single short words into the following page when the pause is small ("Son." stays alone: it is a beat)
    out = []
    for g in groups:
        out.append({"words": [{**w, "accent": _clean(w["w"]) in acc} for w in g], "start": g[0]["start"] - LEAD, "end": g[-1]["end"] + HOLD})
    for a, b in zip(out, out[1:]):
        a["end"] = min(a["end"], b["start"])
    for p in out:
        p["end"] = max(p["end"], p["start"] + MIN_PAGE)
    label = prod.get("caption_label", {}).get(shot["id"])
    for p in out:
        p["label"] = label
        p["shot"] = shot["id"]
        p["text"] = " ".join(w["w"] for w in p["words"])
        p["cy"] = prod.get("caption_y", {}).get(shot["id"], CY)
        p["italic"] = shot["id"] in prod.get("caption_italic", [])
    return out


def all_pages(manifest: dict, prod: dict) -> list[dict]:
    pages = []
    for s in manifest["shots"]:
        pages += pages_for(s, prod)
    for a, b in zip(pages, pages[1:]):          # never two pages at once
        a["end"] = min(a["end"], b["start"])
    return pages


def layout(page: dict) -> list[list[dict]]:
    """Greedy 1-2 balanced lines within MAX_W."""
    f = fx.font("anton", SIZE)
    sp = f.getlength(" ")
    widths = [f.getlength(w["w"]) for w in page["words"]]
    total = sum(widths) + sp * (len(widths) - 1)
    if total <= MAX_W or len(widths) == 1:
        return [page["words"]]
    best, bi = 1e9, 1
    for i in range(1, len(widths)):
        a = sum(widths[:i]) + sp * (i - 1)
        b = sum(widths[i:]) + sp * (len(widths) - i - 1)
        if max(a, b) < best:
            best, bi = max(a, b), i
    return [page["words"][:bi], page["words"][bi:]]


def draw(cv: fx.Canvas, pages: list[dict], t: float, accent=(255, 196, 46)):
    for p in pages:
        if not (p["start"] <= t < p["end"]):
            continue
        u_in = (t - p["start"]) / ENTER
        u_out = (p["end"] - t) / EXIT
        a = min(1.0, u_in, u_out)
        rise = (1 - fx.ease_out(min(1.0, u_in))) * 16
        lines = layout(p)
        f = fx.font("anton", SIZE)
        sp = f.getlength(" ")
        lh = SIZE * 1.12
        n = len(lines)
        cy = min(p["cy"], BOTTOM_LIMIT - lh * n / 2 - 20)
        y0 = cy - lh * (n - 1) / 2 + rise
        if p.get("label"):
            lab = fx.pill(p["label"].upper(), 34, bg=(20, 15, 18, 205))
            cv.draw(lab, at=(CX, y0 - lh / 2 - 34), anchor=(lab.w / 2, lab.h / 2), alpha=a)
        for li, ln in enumerate(lines):
            ws = [f.getlength(w["w"]) for w in ln]
            x = CX - (sum(ws) + sp * (len(ws) - 1)) / 2
            for w, ww in zip(ln, ws):
                col = accent if w.get("accent") else OFFWHITE
                spr = fx.text_sprite(w["w"], SIZE, col, STROKE, 7, "anton", 0.5, 0.0, -0.12 if p.get("italic") else 0.0, 22)
                cv.draw(spr, at=(x - 22, y0 + li * lh), anchor=(0, spr.h / 2), alpha=a)
                x += ww + sp


def srt_time(t, vtt=False):
    t = max(0.0, t)
    h, m = int(t // 3600), int(t % 3600 // 60)
    s = t - h * 3600 - m * 60
    sep = "." if vtt else ","
    return f"{h:02d}:{m:02d}:{int(s):02d}{sep}{int(round((s - int(s)) * 1000)):03d}"


def export(pages: list[dict], srt_path, vtt_path):
    srt, vtt = [], ["WEBVTT", ""]
    for i, p in enumerate(pages, 1):
        txt = (f"[{p['label']}] " if p.get("label") else "") + p["text"]
        srt += [str(i), f"{srt_time(p['start'])} --> {srt_time(p['end'])}", txt, ""]
        vtt += [f"{srt_time(p['start'], True)} --> {srt_time(p['end'], True)}", txt, ""]
    open(srt_path, "w").write("\n".join(srt))
    open(vtt_path, "w").write("\n".join(vtt))
