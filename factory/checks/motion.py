"""Encode a sample with native still camera math, then test decoded x264 frames."""

import subprocess
import tempfile
from pathlib import Path
import numpy as np
from copycat.compositor import StillScene


def encoded_probe(shot, path):
    width, height, fps = 1920, 1080, 30
    frames = max(2, round((shot["end"] - shot["start"]) * fps))
    sample = min(frames, 45)
    clip = StillScene(
        dict(shot, _abs_path=str(path)),
        width,
        height,
        fps,
        np.full((height, width, 3), 255, np.uint8),
    )
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "hold.mp4"
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "1920x1080",
            "-framerate",
            "30",
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-threads",
            "2",
            str(out),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
            for i in range(sample):
                enc.stdin.write(clip.frame(i, frames).tobytes())
            enc.stdin.close()
            if enc.wait():
                raise ValueError("x264 motion probe failed")
        decoded = subprocess.run(
            [
                "ffmpeg",
                "-i",
                str(out),
                "-vf",
                "freezedetect=n=-60dB:d=0.7",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return {
            "sample_frames": sample,
            "fps": fps,
            "crf": 20,
            "frozen": "freeze_start:" in decoded.stderr,
        }
