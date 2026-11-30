"""Review sheets: python -m copycat.storyboard <project_id> [--per 12]

12 shots per sheet (4x3). Each cell shows the asset as it will be framed (fill crop around focus, or an
approximated depth_frame), labelled with shot id / time / beat#cut / asset / speaker / beat text.
Weak matches and unmatched cuts are outlined in red.
"""
from __future__ import annotations

import argparse
import json
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CW, CH, LAB, PAD = 480, 270, 58, 4


def _font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def frame(img: Image.Image, layout: str, focus, w=CW, h=CH, zoom=1.0, grade=None) -> Image.Image:
    out = _frame(img, layout, focus, w, h, zoom, grade)
    if grade:
        import numpy as np
        from .vfx import GRADES, grade_vignette
        a = GRADES[grade](np.asarray(out))
        a = (a.astype("float32") * grade_vignette(w, h, grade).astype("float32") / 255.0).astype("uint8")
        out = Image.fromarray(a)
    return out


def _frame(img, layout, focus, w, h, zoom, grade):
    img = img.convert("RGB")
    iw, ih = img.size
    fx, fy = focus
    from .compositor import resolve_layout       # show what the compositor will really render (small / narrow frames fall back to depth_frame)
    layout = resolve_layout(layout, iw, ih)
    if layout == "fill":
        tr = w / h
        if iw / ih > tr:
            cw, chh = ih * tr, ih
        else:
            cw, chh = iw, iw / tr
        cw, chh = cw / zoom, chh / zoom
        x0 = min(max(fx * iw - cw / 2, 0), iw - cw)
        y0 = min(max(fy * ih - chh / 2, 0), ih - chh)
        return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + chh))).resize((w, h), Image.LANCZOS)
    bg = img.copy()
    tr = w / h
    if iw / ih > tr:
        cw, chh = ih * tr, ih
    else:
        cw, chh = iw, iw / tr
    x0, y0 = (iw - cw) / 2, (ih - chh) / 2
    bg = bg.crop((int(x0), int(y0), int(x0 + cw), int(y0 + chh))).resize((w, h)).filter(ImageFilter.GaussianBlur(10))
    bg = Image.eval(bg, lambda v: int(v * 0.5))
    fg = img.copy()
    fg.thumbnail((int(w * 0.92), int(h * 0.94)), Image.LANCZOS)
    bg.paste(fg, ((w - fg.width) // 2, (h - fg.height) // 2))
    return bg


def insert_cell(s, w=CW, h=CH):
    """Thumbnail of a designed insert at the end of its shot (all ink revealed), rendered with the real insert engine."""
    try:
        import hashlib
        import numpy as np
        from . import inserts
        from .compositor import make_vignette
        bg = ROOT / s["bg_path"]
        code = "".join(str((ROOT / "copycat" / f).stat().st_mtime_ns) for f in ("inserts.py", "inserts_s1.py", "visuals/paper.py"))
        key = hashlib.sha1((json.dumps([s["insert"], s["start"], s["end"], s["bg_path"], w, h], sort_keys=True) + code).encode()).hexdigest()[:16]
        cache = ROOT / "build/copycat/_insert_thumbs"
        cache.mkdir(parents=True, exist_ok=True)
        if (cache / f"{key}.png").exists():
            return Image.open(cache / f"{key}.png").convert("RGB")
        spec = dict(s["insert"])
        spec["shot_start"], spec["shot_end"] = s["start"], s["end"]
        shot = dict(id=s["id"], start=s["start"], end=s["end"], insert=spec, vfx=[], _abs_path=str(bg))
        sc = inserts.InsertScene(shot, w, h, 30, make_vignette(w, h))
        sc.t0 = s["end"] - 0.05
        im = Image.fromarray(_frame_at(sc, 0.92))
        im.save(cache / f"{key}.png")
        return im
    except Exception as e:                              # pragma: no cover
        im = Image.new("RGB", (w, h), (40, 40, 60))
        ImageDraw.Draw(im).text((10, 10), f"insert render failed: {e}"[:60], fill=(255, 120, 120))
        return im


def grid_cell(s, w=CW, h=CH):
    """Thumbnail of a clone_grid shot with every panel popped in (rendered by the real scene), speaker highlight of the first line on."""
    try:
        from .clone_grid import CloneGridScene
        from .compositor import make_vignette, resolve_grid
        sh = dict(s, panels=resolve_grid(s, {}))
        sh["_abs_path"] = sh["panels"][0]["_abs_path"]
        sc = CloneGridScene(sh, w, h, 30, make_vignette(w, h))
        n = max(2, int(round((s["end"] - s["start"]) * 30)))
        i = max(0, n - 6)
        return Image.fromarray(sc.frame(i, n))
    except Exception as e:                              # pragma: no cover
        im = Image.new("RGB", (w, h), (40, 40, 60))
        ImageDraw.Draw(im).text((10, 10), f"grid render failed: {e}"[:60], fill=(255, 120, 120))
        return im


def duo_cell(s, w=CW, h=CH):
    """Thumbnail of a duo shot with the reaction panel in (rendered by the real scene)."""
    try:
        from .duo import DuoScene
        from .compositor import make_vignette, resolve_grid, SPEAKER_COLORS
        sh = dict(s, panels=resolve_grid(s, {}))
        sc = DuoScene(sh, w, h, 30, make_vignette(w, h), SPEAKER_COLORS)
        n = max(2, int(round((s["end"] - s["start"]) * 30)))
        return Image.fromarray(sc.frame(int(n * 0.8), n))
    except Exception as e:                              # pragma: no cover
        im = Image.new("RGB", (w, h), (40, 40, 60))
        ImageDraw.Draw(im).text((10, 10), f"duo render failed: {e}"[:60], fill=(255, 120, 120))
        return im


def _frame_at(sc, p):
    """Frame of an InsertScene at shot progress p (ink state taken at that time)."""
    import numpy as np
    from PIL import Image as PI
    from . import inserts
    t = sc.spec["shot_start"] + p * (sc.spec["shot_end"] - sc.spec["shot_start"])
    fr = sc.canvas_at(t)
    cx, cy, z = inserts.view_window(sc.D, sc.view, p, sc.W, sc.H)
    ww, wh = inserts.W0 / z, inserts.H0 / z
    K = inserts.K
    box = ((cx - ww / 2) * K, (cy - wh / 2) * K, (cx + ww / 2) * K, (cy + wh / 2) * K)
    return np.array(PI.fromarray(fr).resize((sc.W, sc.H), PI.BICUBIC, box=box))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--per", type=int, default=12)
    a = ap.parse_args(argv)
    proj = ROOT / "copycat/projects" / a.project
    script = json.loads((proj / "script.json").read_text())
    rep_p = ROOT / "build/copycat" / a.project / "mapper_report.json"
    rep = json.loads(rep_p.read_text()) if rep_p.exists() else {}
    if (proj / "edit.json").exists():
        edit = json.loads((proj / "edit.json").read_text())
    else:                                              # before the first real mapper run: review the in-memory dry run
        from . import mapper
        edit, rep = mapper.run(a.project, False, write=False)
        print(f"[storyboard] no edit.json for {a.project}: using the mapper dry run (nothing written under copycat/)", file=sys.stderr)
    weak = {w["shot"] for w in rep.get("weak_matches", [])}
    unm = {u["shot"] for u in rep.get("unmatched_cuts", [])}
    texts = {b["id"]: b["text"] for c in script["chapters"] for b in c["beats"]}
    cutidx = {}
    shots = edit["shots"]
    for s in shots:                                    # beat#cut index by order within a beat
        if s["beat_id"]:
            cutidx.setdefault(s["beat_id"], 0)
    seen = {}
    out = ROOT / "build/copycat" / a.project / "storyboard"
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("sheet_*.jpg"):
        f.unlink()
    f1, f2 = _font(12), _font(11)
    sbp = None
    if edit.get("scoreboard"):                         # the badge as it will be on screen (mid-shot; mid-roll when a counter ticks inside the shot)
        import numpy as np
        from .scoreboard import ScoreboardPainter, badge_mode
        sbp = ScoreboardPainter(CW, CH, edit["scoreboard"])
    n_sheets = (len(shots) + a.per - 1) // a.per
    for si in range(n_sheets):
        chunk = shots[si * a.per:(si + 1) * a.per]
        cols = 4
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (CW + PAD), rows * (CH + LAB + PAD)), (16, 16, 20))
        d = ImageDraw.Draw(sheet)
        for k, s in enumerate(chunk):
            x, y = (k % cols) * (CW + PAD), (k // cols) * (CH + LAB + PAD)
            bid = s["beat_id"]
            ci = ""
            if bid:
                ci = f"{bid}#{seen.get(bid, 0)}"
                seen[bid] = seen.get(bid, 0) + 1
            if s["type"] == "card":
                cell = Image.new("RGB", (CW, CH), (30, 10, 14))
                ImageDraw.Draw(cell).text((20, 110), f"CARD {s['card']['numeral']}  {s['card']['title']}", fill=(240, 220, 200), font=f1)
            elif s["type"] == "clone_grid":
                cell = grid_cell(s)
                ImageDraw.Draw(cell).rectangle([0, 0, 118, 16], fill=(20, 20, 20))
                ImageDraw.Draw(cell).text((4, 2), f"GRID {s['grid']['n']} {s['grid']['mode']}", fill=(255, 200, 80), font=f2)
            elif s["type"] == "duo":
                cell = duo_cell(s)
                ImageDraw.Draw(cell).rectangle([0, 0, 118, 16], fill=(20, 20, 20))
                ImageDraw.Draw(cell).text((4, 2), f"DUO {s['duo'].get('variant')}", fill=(120, 200, 255), font=f2)
            elif s["type"] == "insert":
                cell = insert_cell(s)
                ImageDraw.Draw(cell).rectangle([0, 0, 150, 16], fill=(20, 20, 20))
                ImageDraw.Draw(cell).text((4, 2), "INSERT " + s["insert"]["type"], fill=(120, 255, 160), font=f2)
            elif s["asset_path"]:
                try:
                    cell = frame(Image.open(ROOT / s["asset_path"]), s["layout"], s["focus"],
                                 zoom=(s.get("crop") or {}).get("zoom", 1.0), grade=s.get("grade"))
                except Exception as e:                  # pragma: no cover
                    cell = Image.new("RGB", (CW, CH), (60, 0, 0))
            else:
                cell = Image.new("RGB", (CW, CH), (90, 0, 0))
                ImageDraw.Draw(cell).text((20, 120), "NO ASSET", fill=(255, 255, 255), font=f1)
            if sbp is not None:
                ev = [e for e in sbp.tl.events if s["start"] - 1e-6 <= e["t"] < s["end"]]
                tt = min(ev[0]["t"] + 1.0, s["end"] - 0.02) if ev else (s["start"] + s["end"]) / 2
                arr = np.array(cell.convert("RGB"))
                sbp.draw(arr, tt, badge_mode(s))
                cell = Image.fromarray(arr)
                if ev:
                    ImageDraw.Draw(cell).text((CW - 120, 2), f"TICK -> {ev[0]['years']:g}", fill=(255, 170, 60), font=f2)
            if s.get("power"):
                pw = [s["power"]] if isinstance(s["power"], dict) else s["power"]
                ImageDraw.Draw(cell).rectangle([0, CH - 16, 150, CH], fill=(20, 20, 20))
                ImageDraw.Draw(cell).text((4, CH - 14), "FX " + "+".join(q["kind"] for q in pw), fill=(255, 140, 220), font=f2)
            sheet.paste(cell, (x, y))
            if s["id"] in weak or s["id"] in unm:
                d.rectangle([x, y, x + CW - 1, y + CH + LAB - 1], outline=(255, 40, 40), width=3)
            d.text((x + 4, y + CH + 2), f"{s['id']} {s['start']:.1f}-{s['end']:.1f}s {ci} {s['asset_id'] or ('+'.join(p_['asset_id'][3:] for p_ in s['panels']) if s.get('panels') else '-')} "
                   f"{s['speaker'] or ''} {s['layout'][:5]}/{s['camera'][:9]}" + (f" z{s['crop']['zoom']}" if s.get("crop") and s["crop"]["zoom"] > 1 else "") + (f" [{s['grade']}]" if s.get("grade") else ""), fill=(255, 215, 120), font=f2)
            t = textwrap.wrap(texts.get(bid, ""), 62)[:1]
            d.text((x + 4, y + CH + 16), (t[0] if t else "")[:60], fill=(215, 215, 215), font=f1)
            if s["id"] in weak:
                d.text((x + 4, y + CH + 32), "WEAK", fill=(255, 80, 80), font=f1)
        sheet.save(out / f"sheet_{si + 1:02d}.jpg", quality=82)
    print(f"{n_sheets} sheets -> {out}")


if __name__ == "__main__":
    sys.exit(main())
