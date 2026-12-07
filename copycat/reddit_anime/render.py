"""Reddit Anime compositor: deterministic frames -> FFmpeg (H.264). Same idea as the Naruto compositor (float canvas, premultiplied
sub-pixel sprite warps from ``copycat.scene``, frames piped to ffmpeg, parallel segments) with a 9:16 stage, talking sprites and a
per-episode scene module (``copycat.reddit_anime.scenes.<episode>``) that draws each frame.

    python -m copycat.reddit_anime.render <episode> [--draft] [--range A B] [--no-captions] [--out file.mp4] [--stills t1 t2 ..]
"""
from __future__ import annotations

import argparse
import importlib
import json
import math
import multiprocessing as mp
import os
import subprocess
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from copycat.scene import Sprite, defringe

from . import captions as CAP
from . import fx
from .episode import FPS, Episode
from .mouth import NAMES, CueTrack
from .rig import composite, load_rgba, prem

cv2.setNumThreads(1)


class Asset:
    """A sprite plus the factor between its pixels and the SOURCE pixels it was made from (hi-res copies are 2x)."""

    def __init__(self, rgba: np.ndarray, up: float = 1.0, decontaminate: bool = True):
        if up != 1.0:
            rgba = upscale(rgba, up)
        a = rgba[..., 3]
        rgb = defringe(rgba[..., :3], a) if decontaminate and (a < 0.999).any() else rgba[..., :3]
        self.spr = Sprite(np.clip(rgb, 0, 1), a)
        self.up = up
        self.rgba_src_size = (rgba.shape[1] / up, rgba.shape[0] / up)

    def draw(self, cv: fx.Canvas, scale: float, at, anchor, rot=0.0, alpha=1.0, mode="over"):
        """scale = design px per SOURCE px; anchor in SOURCE px."""
        sc = (scale[0] / self.up, scale[1] / self.up) if isinstance(scale, (tuple, list)) else scale / self.up
        cv.draw(self.spr, sc, at, (anchor[0] * self.up, anchor[1] * self.up), rot, alpha, mode)


def upscale(rgba: np.ndarray, f: float) -> np.ndarray:
    """Lanczos upscale of premultiplied RGBA + a light unsharp on colour so line art stays crisp in close-ups."""
    p = prem(rgba)
    H, W = p.shape[:2]
    u = cv2.resize(p, (int(W * f), int(H * f)), interpolation=cv2.INTER_LANCZOS4)
    u = np.clip(u, 0, 1)
    bl = cv2.GaussianBlur(u, (0, 0), 1.1)
    u = np.clip(u + 0.35 * (u - bl), 0, 1)
    a = np.clip(u[..., 3:4], 0, 1)
    rgb = u[..., :3] / np.maximum(a, 1e-4)
    return np.dstack([np.clip(rgb, 0, 1), a[..., 0]]).astype(np.float32)


class TalkingSprite:
    """One pose with its three mouth states, each pre-composited on the clean base (so mouth and face share ONE transform).
    ``state(frame, rest)`` resolves the speaker's cue at that frame; listeners / missing cues get ``rest`` (default closed)."""

    def __init__(self, ep: Episode, pose: str, speaker: str, cues: CueTrack, up: float = 1.0):
        d = ep.gen / "rig" / pose
        self.pose, self.speaker, self.cues = pose, speaker, cues
        self.rig = json.loads((d / "rig.json").read_text())
        base = load_rgba(d / "base.png")
        self.states = {}
        for k, name in NAMES.items():
            ov = load_rgba(d / f"{name}.png")
            self.states[k] = Asset(composite(base, prem(ov)), up)
        self.original = Asset(load_rgba(ep.asset(pose)), up)

    def state(self, frame: int, rest: int = 0, talking: bool = True) -> int:
        if not talking:
            return rest
        s = self.cues.state(self.speaker, frame, self.pose)
        return s if s else rest if self.cues.speaking(self.speaker, frame) is False and rest else s

    def asset(self, frame: int, rest: int = 0, talking: bool = True, override: int | None = None) -> Asset:
        if override is not None:
            return self.states[override]
        on_line = any(spk == self.speaker and ps in (None, self.pose) and 0 <= frame - f0 < len(st) for spk, f0, st, ps in self.cues.lines)
        if talking and on_line:
            return self.states[self.cues.state(self.speaker, frame, self.pose)]
        return self.states[rest]


class Assets:
    def __init__(self, ep: Episode, hires: bool):
        up = 2.0 if hires else 1.0
        self.ep = ep
        self.up = up
        cues = json.loads((ep.gen / "mouth_cues.json").read_text())
        self.cues = CueTrack(cues)
        spk = {"boy_nervous": "boy", "boy_panic": "boy", "girl_embarrassed": "girl", "dad_angry": "dad"}
        self.talk = {p: TalkingSprite(ep, p, s, self.cues, up) for p, s in spk.items()}
        plate = load_rgba(ep.asset("dining_room"))
        self.plate_rgba = plate
        self.plate = Asset(plate, 1.0, decontaminate=False)
        self._plate_blur = {}
        self.hero = Asset(load_rgba(ep.asset("hero")), 1.0, decontaminate=False)
        pot = load_rgba(ep.asset("potato"))
        self.potato = Asset(pot, 1.0)
        self.potato_bitten = Asset(bite(pot), 1.0)
        self.potato_rgba = pot
        self.silhouette = Asset(silhouette(pot), 1.0)

    def plate_blur(self, sigma_src: float) -> Asset:
        k = round(sigma_src, 1)
        if k not in self._plate_blur:
            p = self.plate_rgba.copy()
            p[..., :3] = cv2.GaussianBlur(p[..., :3], (0, 0), k) if k > 0.2 else p[..., :3]
            self._plate_blur[k] = Asset(p, 1.0, decontaminate=False)
        return self._plate_blur[k]


def bite(pot: np.ndarray) -> np.ndarray:
    """The potato after the bite: a scalloped bite cut out of its upper-right shoulder, the cut edge shows pale potato flesh
    and an ink line in the art's style. Pure geometry on the supplied prop (original file untouched)."""
    H, W = pot.shape[:2]
    S = 4
    from PIL import ImageDraw
    circ = [(992, 448, 64), (1050, 528, 66), (1080, 622, 58)]
    m = Image.new("L", (W * S, H * S), 0)
    d = ImageDraw.Draw(m)
    for cx, cy, r in circ:
        d.ellipse(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S), fill=255)
    cut = np.asarray(m.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255.0
    body = (pot[..., 3] > 0.5).astype(np.uint8)
    out = pot.copy()
    out[..., 3] = pot[..., 3] * (1 - cut)
    # rim: a band just inside the new edge, only where the bite crossed the potato body
    inner = cv2.GaussianBlur(cut, (0, 0), 1.0)
    band = np.clip((cv2.dilate(cut, np.ones((25, 25), np.uint8)) - cut), 0, 1) * body
    line = np.clip((cv2.dilate(cut, np.ones((7, 7), np.uint8)) - cut), 0, 1) * body
    flesh = np.array([0.96, 0.87, 0.58], np.float32)
    ink = np.array([0.30, 0.17, 0.08], np.float32)
    rgb = out[..., :3]
    rgb[:] = rgb * (1 - band[..., None] * 0.92) + flesh * band[..., None] * 0.92
    rgb[:] = rgb * (1 - line[..., None]) + ink * line[..., None]
    out[..., 3] = np.where(body > 0, np.clip(pot[..., 3] * (1 - inner * 1.0), 0, 1), out[..., 3])
    return out


def silhouette(pot: np.ndarray) -> np.ndarray:
    """Opponent '???' silhouette: the potato BODY only (no plate, no steam) as flat ink with a red rim light."""
    rgb, a = pot[..., :3], pot[..., 3]
    hsv = cv2.cvtColor((rgb * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32) / 255.0
    body = ((a > 0.5) & (hsv[..., 1] > 0.34) & (hsv[..., 2] > 0.18)).astype(np.uint8)
    body = cv2.morphologyEx(body, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))   # drop thin plate lines
    body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(body)
    keep = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    m = (lab == keep).astype(np.uint8)
    ff = m.copy()
    cv2.floodFill(ff, np.zeros((m.shape[0] + 2, m.shape[1] + 2), np.uint8), (0, 0), 1)
    m = (m | (1 - ff)).astype(np.uint8)                                     # fill holes
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    am = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
    out = np.zeros_like(pot)
    out[..., :3] = 0.05
    edge = np.clip(am - cv2.erode(am, np.ones((13, 13), np.uint8)), 0, 1)
    out[..., 0] += edge * 0.8
    out[..., 1] += edge * 0.12
    out[..., 3] = am
    return out


# --------------------------------------------------------------------------------------------- run

_G = {}


def _init(ep_id, hires, W, H, captions):
    ep = Episode(ep_id)
    man = json.loads((ep.gen / "render_manifest.json").read_text())
    scene = importlib.import_module(f"copycat.reddit_anime.scenes.{ep_id.replace('-', '_')}")
    A = Assets(ep, hires)
    pages = CAP.all_pages(man, ep.production) if captions else []
    _G.update(ep=ep, man=man, scene=scene, A=A, W=W, H=H, pages=pages, ctx=scene.Context(ep, man, A))


def render_frame(f: int) -> np.ndarray:
    g = _G
    cv = fx.Canvas(g["W"], g["H"])
    t = f / FPS
    g["scene"].frame(cv, g["ctx"], f, t)
    if g["pages"]:
        CAP.draw(cv, g["pages"], t)
    return cv.to_u8()


def _segment(job):
    f0, f1, path, crf, preset = job
    g = _G
    W, H = g["W"], g["H"]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", "-r", str(FPS), path], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(render_frame(f).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {path}")
    return path


def render(ep_id: str, out: Path, draft: bool, rng=None, captions=True, workers=None, crf=None):
    W, H = (540, 960) if draft else (1080, 1920)
    _init(ep_id, not draft, W, H, captions)
    total = int(round(_G["man"]["duration"] * FPS))
    a, b = (int(rng[0] * FPS), int(rng[1] * FPS)) if rng else (0, total)
    workers = workers or max(1, (os.cpu_count() or 2))
    n = max(1, min(workers * 2, (b - a) // 20 or 1))
    edges = np.linspace(a, b, n + 1).astype(int)
    tmp = out.parent / f".seg_{out.stem}"
    tmp.mkdir(parents=True, exist_ok=True)
    crf = crf if crf is not None else (23 if draft else 16)
    jobs = [(int(edges[i]), int(edges[i + 1]), str(tmp / f"{i:03d}.mp4"), crf, "veryfast" if draft else "medium") for i in range(n)]
    t0 = time.time()
    with mp.get_context("fork").Pool(workers) as pool:
        segs = pool.map(_segment, jobs, chunksize=1)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in segs))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    for s in segs:
        os.remove(s)
    lst.unlink()
    tmp.rmdir()
    print(f"[render] {b - a} frames {W}x{H} in {time.time() - t0:.0f}s -> {out}")
    return out


def stills(ep_id: str, times: list[float], out_dir: Path, draft: bool, captions=True):
    W, H = (540, 960) if draft else (1080, 1920)
    _init(ep_id, not draft, W, H, captions)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for t in times:
        f = int(round(t * FPS))
        p = out_dir / f"still_{t:06.2f}.png"
        Image.fromarray(render_frame(f)).save(p)
        paths.append(p)
    return paths


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--range", nargs=2, type=float)
    ap.add_argument("--no-captions", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--stills", nargs="*", type=float)
    a = ap.parse_args(argv)
    ep = Episode(a.episode)
    ep.build.mkdir(parents=True, exist_ok=True)
    if a.stills:
        for p in stills(a.episode, a.stills, ep.build / "stills", a.draft, not a.no_captions):
            print(p)
        return
    out = Path(a.out) if a.out else ep.build / ("picture_draft.mp4" if a.draft else "picture.mp4")
    render(a.episode, out, a.draft, a.range, not a.no_captions)


if __name__ == "__main__":
    main()
