"""Frame-integrity checks for rendered picture segments (cheap: one low-resolution decode of each NEW segment).

Defects this catches (each has happened before or is a risk of parallel / chunked rendering):

* ``frozen``   two consecutive frames identical at 192x108.  Every frame carries per-frame film grain and every shot moves, so
               a repeated frame means a frame was written twice (a dropped / duplicated frame), never an intentional hold.
* ``blank``    a flat frame (luma std < 1.2) outside the programme's fade-in / fade-out frames: a missing layer or a failed draw.
* ``black_rect`` a large near-black, flat block (>= 1/16 of the frame) inside an otherwise lit frame (mean luma > 45) whose
               dark region is a RECTANGLE (fills >= 90 % of its bounding box): the "black rectangle" defect (a layer that
               rendered as zeros).  Dark artwork darkened further by a grade + vignette (e.g. a night close-up's corner) is
               flat too, but its dark region is irregular / radial, so it does not trigger it.
* ``boundary`` (picture level) the luma change across a chunk boundary inside one shot is > 4x the median change of the
               neighbouring frame pairs and large in absolute terms: a discontinuity between independently rendered chunks.

Thresholds were checked against a full rendered segment (naruto-1000y-p3-s1, 31,677 frames: dark night shots, white flashes,
cards, fades, grids).  Without the rectangle test, 20 frames of one night-graded close-up (s120) were flagged; with it, none.  Findings are WARNINGS in the render log + report; ``qa_verify`` stays the gate.
"""
from __future__ import annotations

import subprocess

import numpy as np

QW, QH = 192, 108


def decode_gray(path, w=QW, h=QH, start=None, frames=None):
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.4f}"]
    cmd += ["-i", str(path), "-an", "-vf", f"scale={w}:{h}:flags=area,format=gray"]
    if frames:
        cmd += ["-frames:v", str(frames)]
    cmd += ["-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (w * h)
    return np.frombuffer(raw[: n * w * h], np.uint8).reshape(n, h, w)


def frame_findings(fr, idx0=0, exempt=()):
    """fr: (n, h, w) uint8 luma.  exempt: absolute frame indexes (fades) where flat / dark frames are expected."""
    out = []
    n = len(fr)
    if n == 0:
        return [dict(kind="empty", frame=idx0)]
    f32 = fr.reshape(n, -1).astype(np.float32)
    std = f32.std(1)
    mean = f32.mean(1)
    for i in range(1, n):
        if np.array_equal(fr[i], fr[i - 1]):
            out.append(dict(kind="frozen", frame=idx0 + i))
    h, w = fr.shape[1:]
    bh, bw = h // 4, w // 4
    for i in range(n):
        g = idx0 + i
        if g in exempt:
            continue
        if std[i] < 1.2:
            out.append(dict(kind="blank", frame=g, mean=round(float(mean[i]), 1)))
            continue
        if mean[i] > 45:
            blocks = fr[i, : bh * 4, : bw * 4].reshape(4, bh, 4, bw).swapaxes(1, 2).reshape(16, -1)
            bmax, bstd = blocks.max(1), blocks.astype(np.float32).std(1)
            hit = [int(b) for b in np.flatnonzero((bmax < 10) & (bstd < 1.5)) if _rect_like(fr[i], b // 4, b % 4, bh, bw)]
            if hit:
                out.append(dict(kind="black_rect", frame=g, blocks=hit, mean=round(float(mean[i]), 1)))
    return out


def _rect_like(img, r, c, bh, bw, dark=14, fill=0.9):
    """True when the near-black region holding grid block (r, c) is a rectangle (fills >= ``fill`` of its bounding box)."""
    import cv2
    n, lab, stats, _ = cv2.connectedComponentsWithStats((img < dark).astype(np.uint8), connectivity=4)
    blk = lab[r * bh:(r + 1) * bh, c * bw:(c + 1) * bw]
    ids = np.bincount(blk.ravel(), minlength=n)
    ids[0] = 0                                                       # label 0 = not dark
    k = int(ids.argmax())
    if k == 0:
        return False
    x, y, w, h, area = stats[k]
    return area >= fill * w * h


def segment_findings(path, f0, i0, total, fade_in, fade_out):
    """Checks on one encoded segment of a shot (frames f0+i0 ... in the programme)."""
    fr = decode_gray(path)
    g0 = f0 + i0
    exempt = set(range(0, fade_in or 0)) | (set(range(total - (fade_out or 0), total)) if fade_out else set())
    return frame_findings(fr, g0, exempt)


def boundary_findings(picture, boundaries, fps, ratio=4.0, min_abs=6.0):
    """boundaries: programme frame indexes b where frame b starts a new CHUNK of the same shot."""
    out = []
    for b in boundaries:
        if b < 3:
            continue
        fr = decode_gray(picture, start=(b - 3) / fps, frames=6).astype(np.float32)
        if len(fr) < 6:
            continue
        d = [float(np.abs(fr[k + 1] - fr[k]).mean()) for k in range(5)]
        at = d[2]                                                  # frames b-1 -> b
        ref = float(np.median([d[0], d[1], d[3], d[4]]))
        if at > min_abs and at > ratio * max(ref, 0.5):
            out.append(dict(kind="boundary", frame=b, jump=round(at, 2), typical=round(ref, 2)))
    return out
