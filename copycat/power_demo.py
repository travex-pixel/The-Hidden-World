"""Review stills / clips of the power treatments over real frames.

    python -m copycat.power_demo <project_id> [--out DIR] [--clips] [--only kind|duo|end_scene]

Writes ``build/copycat/<id>/fx_test/<kind>_<frame>_<t>.png`` (and, with --clips, a short mp4 per treatment) using the real
StillScene + caption painter, so what you see is what the compositor renders.  The demo table is the list of
``(kind, asset, crop, spec, times)`` below - copy a spec into ``shot_overrides.json`` as ``"power": {...}`` to use it.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

DEMOS = [
    ("rasengan", "nr_1791", {"x": 0.5, "y": 0.4, "zoom": 1.0}, {"kind": "rasengan", "src_at": [0.2, 0.42]}, [0.2, 0.7, 1.6, 3.0]),
    ("rasengan", "nr_1718", {"x": 0.5, "y": 0.5, "zoom": 1.0}, {"kind": "rasengan", "src_at": [0.5, 0.5], "r": 0.16}, [0.3, 1.5]),
    ("impact", "nr_1124", {"x": 0.5, "y": 0.5, "zoom": 1.0}, {"kind": "impact", "t": 0.5, "at": [0.55, 0.5]}, [0.4, 0.5, 0.534, 0.567, 0.62, 0.8, 1.2]),
    ("surge", "nr_0550", {"x": 0.55, "y": 0.4, "zoom": 1.0}, {"kind": "surge"}, [0.3, 1.5, 3.2]),
    ("surge", "nr_1550", {"x": 0.6, "y": 0.4, "zoom": 1.0}, {"kind": "surge", "tone": "blue"}, [1.5, 3.2]),
    ("memory", "nr_1818", {"x": 0.5, "y": 0.45, "zoom": 1.0}, {"kind": "memory", "times": [0.0]}, [0.05, 0.2, 0.35, 0.5, 0.6]),
    ("seal", "nr_0806", {"x": 0.5, "y": 0.5, "zoom": 1.0}, {"kind": "seal", "at": [0.5, 0.40]}, [0.3, 0.7, 1.2, 2.5]),
    ("eyes", "nr_0029", {"x": 0.5, "y": 0.45, "zoom": 1.0}, {"kind": "eyes", "auto": 300, "region": [0.05, 0.2, 0.95, 0.62], "avoid": [[0.38, 0.36, 0.2, 0.1]], "r": 4.4, "stagger": 3.0, "flicker": 0.4, "glow": 0.9}, [0.3, 1.0, 1.8, 2.6, 3.4, 5.0]),
    ("eyes", "nr_1109", {"x": 0.5, "y": 0.45, "zoom": 1.0}, {"kind": "eyes", "auto": 220, "region": [0.12, 0.24, 0.9, 0.7], "avoid": [[0.5, 0.58, 0.22, 0.13]], "r": 4.2, "stagger": 3.0, "flicker": 0.4, "glow": 1.0}, [0.5, 1.5, 2.5, 3.5, 5.0]),
    ("eyes", "nr_1061", {"x": 0.5, "y": 0.45, "zoom": 1.0}, {"kind": "eyes", "auto": 240, "region": [0.05, 0.2, 0.95, 0.62], "avoid": [[0.38, 0.36, 0.2, 0.1]], "r": 4.2, "stagger": 3.5, "flicker": 0.5, "glow": 1.0, "t": 0.4}, [1.0, 2.5, 4.5]),
    ("eyes", "nr_0010", {"x": 0.5, "y": 0.5, "zoom": 1.0}, {"kind": "eyes", "auto": 200, "region": [0.02, 0.05, 0.98, 0.93], "avoid": [[0.5, 0.45, 0.3, 0.22]], "r": 5.2, "stagger": 3.0, "flicker": 0.4, "glow": 1.0}, [0.5, 1.5, 2.5, 4.0]),
    ("eyes", "nr_0534", {"x": 0.5, "y": 0.5, "zoom": 1.0}, {"kind": "eyes", "src_pts": [[0.498, 0.382], [0.520, 0.688], [0.314, 0.643], [0.7255, 0.643]], "r": 4.0, "stagger": 1.5, "glow": 1.0}, [0.2, 1.0, 2.0, 3.5]),
    ("eyes", "nr_0222", {"x": 0.5, "y": 0.4, "zoom": 1.0}, {"kind": "eyes", "auto": 40, "region": [0.12, 0.12, 0.88, 0.42], "r": 4.0, "stagger": 2.0, "glow": 1.0}, [0.3, 2.0, 3.5]),
    ("eye_open", "ns_0004", {"x": 0.55, "y": 0.45, "zoom": 1.0}, {"kind": "eye_open", "src_at": [0.6281, 0.4306], "r": 34, "t": 0.3}, [0.2, 0.33, 0.4, 0.5, 0.65, 0.9]),
    ("eye_open", "ns_0019", {"x": 0.5, "y": 0.5, "zoom": 1.0}, {"kind": "eye_open", "src_at": [0.5444, 0.4702], "r": 22, "t": 0.3}, [0.4, 0.55]),
    ("seal", "nr_0952", {"x": 0.5, "y": 0.85, "zoom": 1.0}, {"kind": "seal", "at": [0.5, 0.40], "color": "gold"}, [1.5]),
    # Part 3: Izanagi (rewind: jump in + pull back, grey, upward scan ripple; 2 white frames; colour snaps back) and the eye dimming
    ("izanagi", "nr_1124", {"x": 0.5, "y": 0.5, "zoom": 1.0}, {"kind": "izanagi", "t": 0.4, "at": [0.5, 0.45]},
     [0.367, 0.4, 0.467, 0.533, 0.567, 0.6, 0.667, 1.0]),
    ("izanagi", "ns_0004", {"x": 0.55, "y": 0.45, "zoom": 1.0}, {"kind": "izanagi", "t": 0.3, "src_at": [0.6281, 0.4306], "dur": 0.2},
     [0.333, 0.4, 0.5, 0.6]),
    ("dim", "ns_0004", {"x": 0.55, "y": 0.45, "zoom": 1.0}, {"kind": "dim", "v": 0.0, "v1": 1.0, "dur": 3.0}, [0.1, 1.5, 2.95]),
    ("dim", "nr_1187", {"x": 0.5, "y": 0.45, "zoom": 1.0}, {"kind": "dim", "v": 0.35}, [0.5]),
]
END_DEMO = ("nr_0950", {"x": 0.5, "y": 0.45, "zoom": 1.0}, {"layout": "side"})


DUO_DEMOS = [
    ("side", dict(variant="side", big=0, react=0.4), ("nr_1409", {"x": 0.68, "y": 0.35, "zoom": 1.5}, "NARUTO"), ("nr_1042", {"x": 0.5, "y": 0.45, "zoom": 1.3}, "IRUKA"), 0),
    ("diag", dict(variant="diag", big=1, react=0.4), ("nr_1042", {"x": 0.5, "y": 0.45, "zoom": 1.2}, "IRUKA"), ("nr_1187", {"x": 0.5, "y": 0.45, "zoom": 1.1}, "NARUTO"), 1),
    ("inset", dict(variant="inset", big=0, react=0.5), ("nr_1187", {"x": 0.5, "y": 0.45, "zoom": 1.1}, "NARUTO"), ("nr_1818", {"x": 0.5, "y": 0.42, "zoom": 1.2}, "IRUKA"), 0),
]


def duo_stills(out, vault):
    from .duo import DuoScene
    from .compositor import SPEAKER_COLORS, make_vignette, CaptionPainter
    W, H, fps = 1920, 1080, 30
    vig, cap = make_vignette(W, H), CaptionPainter(W, H)
    for name, d, a, b, act in DUO_DEMOS:
        panels = [dict(asset_id=x[0], crop=x[1], speaker=x[2], _abs_path=str(ROOT / vault[x[0]]["path"])) for x in (a, b)]
        D = 3.0
        d = dict(d, speakers=[dict(t0=0, t1=D, panel=act)])
        sh = dict(id="duo_" + name, start=0, end=D, type="duo", panels=panels, duo=d)
        sc = DuoScene(sh, W, H, fps, vig, SPEAKER_COLORS)
        n = int(D * fps)
        for t in (0.1, 0.5, 0.6, 2.5):
            fr = sc.frame(int(t * fps), n)
            cap.draw(fr, dict(lines=["Duo layout test caption line."], speaker=panels[act]["speaker"], start=0, end=9), int(t * fps), fps)
            Image.fromarray(fr).save(out / f"duo_{name}_{t:.2f}.png")


def end_scene_stills(out, vault):
    """The end scene (vfx.end_scene) over a held still with a caption and the gold badge, plain and with the two end-screen
    rectangles outlined (review only: nothing is drawn inside them in the film)."""
    from .compositor import StillScene, make_vignette, CaptionPainter
    from .scoreboard import ScoreboardPainter
    from .vfx import EndSceneWrap, end_scene
    W, H, fps = 1920, 1080, 30
    aid, crop, es = END_DEMO
    D = 18.0
    n = int(D * fps)
    shot = dict(id="demo_end", type="still", layout="fill", focus=[crop["x"], crop["y"]], crop=crop, camera="slow_push_in", cam_amp=1.6,
                vfx=[], treatment="anime", _abs_path=str(ROOT / vault[aid]["path"]), end_scene=es)
    sc = EndSceneWrap(StillScene(shot, W, H, fps, make_vignette(W, H)), es, fps)
    cap = CaptionPainter(W, H)
    sb = ScoreboardPainter(W, H, dict(start_years=100000, gold_from_start=True, moment_years=100000, label="YEARS TRAINED",
                                      progress={"from": 10000, "to": 100000}, events=[]))
    line = dict(lines=["In a dream, one second can last forever.", "How long could you train in there?"], speaker="MASKED_MAN", start=0, end=99)
    for t in (0.3, 2.0, 17.5):
        fr = sc.frame(int(t * fps), n)
        cap.draw(fr, line, int(t * fps), fps)
        sb.draw(fr, t)
        Image.fromarray(fr).save(out / f"end_scene_{t:.1f}.png")
        if t == 2.0:
            end_scene(fr, 99, dict(es, darken=0.0), guides=True)
            Image.fromarray(fr).save(out / "end_scene_guides.png")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("project", nargs="?", default="naruto-1000y-s1")
    ap.add_argument("--out")
    ap.add_argument("--clips", action="store_true")
    ap.add_argument("--only")
    a = ap.parse_args(argv)
    from .compositor import StillScene, make_vignette, CaptionPainter, load_vault_index, apply_franchise, ROOT as R
    apply_franchise(a.project)
    vault = load_vault_index(a.project)
    out = Path(a.out) if a.out else ROOT / "build/copycat" / a.project / "fx_test"
    out.mkdir(parents=True, exist_ok=True)
    W, H, fps = 1920, 1080, 30
    vig = make_vignette(W, H)
    cap = CaptionPainter(W, H)
    caption = dict(lines=["The caption zone stays clean of every treatment."], speaker="NARRATOR", start=0, end=9)
    if not a.only or a.only == "duo":
        duo_stills(out, vault)
    if not a.only or a.only == "end_scene":
        end_scene_stills(out, vault)
    for kind, aid, crop, spec, times in DEMOS:
        if a.only and kind != a.only or a.only in ("duo", "end_scene"):
            continue
        dur = max(times) + 0.8
        n = int(dur * fps)
        shot = dict(id=f"demo_{kind}_{aid}", type="still", layout="fill", focus=[crop["x"], crop["y"]], crop=crop, camera="slow_push_in",
                    vfx=[], power=spec, treatment="anime", _abs_path=str(R / vault[aid]["path"]), cam_amp=1.3)
        sc = StillScene(shot, W, H, fps, vig)
        frames = []
        want = {int(round(t * fps)): t for t in times}
        for i in range(n):
            if not (a.clips or i in want):
                continue
            fr = sc.frame(i, n)
            cap.draw(fr, caption, i, fps)
            if i in want:
                Image.fromarray(fr).save(out / f"{kind}_{aid}_{want[i]:.2f}.png")
            frames.append(fr)
        if a.clips:
            p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                                  "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", str(out / f"{kind}_{aid}.mp4")], stdin=subprocess.PIPE)
            for fr in frames:
                p.stdin.write(fr.tobytes())
            p.stdin.close()
            p.wait()
    print("fx stills ->", out)


if __name__ == "__main__":
    sys.exit(main())
