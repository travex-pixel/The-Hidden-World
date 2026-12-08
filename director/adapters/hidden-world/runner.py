"""DIRECTOR runner for The Hidden World pipeline.

Runs the UNMODIFIED pipeline against a job's working copy of an episode
(director/jobs/<job>/work/episode/) instead of episodes/<id>/, so source
episodes are never touched. Only the episode loader is redirected.

usage:
  python runner.py validate <episode_dir>
  python runner.py build <episode_dir> --out <dir> [--quality preview|final] [--seed N]
  python runner.py extra-qa <mp4> <episode_dir> <timeline.json>
"""
from __future__ import annotations
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pipeline import schema  # noqa: E402


def load_from(folder: Path):
    def _load(_ep_id: str) -> dict:
        ep = json.loads((folder / "episode.json").read_text())
        schema.validate(ep, folder)
        return ep
    return _load


def cmd_validate(folder: Path) -> int:
    try:
        ep = load_from(folder)("")
    except schema.EpisodeError as e:
        print(json.dumps({"ok": False, "errors": [x.strip() for x in str(e).split(";") if x.strip()]})); return 2
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        print(json.dumps({"ok": False, "errors": [f"{type(e).__name__}: {e}"]})); return 2
    print(json.dumps({"ok": True, "id": ep["id"], "scenes": len(ep["scenes"]), "sources": len(ep["sources"])})); return 0


def cmd_build(folder: Path, argv: list[str]) -> int:
    from pipeline import build
    build.load_episode = load_from(folder)
    ep = json.loads((folder / "episode.json").read_text())
    return build.main([ep["id"], *argv])


def cmd_extra_qa(mp4: Path, folder: Path, timeline: Path) -> int:
    """Checks the stock verify.py does not do: black and frozen stretches, caption length."""
    if not mp4.exists():
        print(json.dumps({"error": f"missing render: {mp4}"})); return 2
    ep = json.loads((folder / "episode.json").read_text())
    tl = json.loads(timeline.read_text())
    err = subprocess.run(["ffmpeg", "-v", "info", "-i", str(mp4), "-vf", "blackdetect=d=0.5:pix_th=0.06:pic_th=0.90,freezedetect=n=0.003:d=3", "-an", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    black = [{"start": float(a), "end": float(b), "duration": float(c)} for a, b, c in re.findall(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)", err)]
    fs = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", err)]
    fd = [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", err)]
    frozen = [{"start": s, "duration": d} for s, d in zip(fs, fd)]
    def scene_at(t):
        for s in tl:
            if s["start"] <= t < s["end"]:
                return s["id"]
        return tl[-1]["id"] if tl else None
    for b in black: b["scene"] = scene_at(b["start"])
    for f in frozen: f["scene"] = scene_at(f["start"])
    # Intentional silent/black beats are declared in the episode; only flag undeclared ones.
    intentional = {s["id"] for s in ep["scenes"] if s.get("allow_black") or s.get("silent")}
    long_caps = [{"scene": s["id"], "chars": len(s.get("caption", ""))} for s in ep["scenes"] if len(s.get("caption", "")) > 90]
    print(json.dumps({
        "black_segments": black, "unexpected_black": [b for b in black if b["scene"] not in intentional and b["duration"] >= 1.0],
        "frozen_segments": frozen, "long_captions": long_caps,
        "scene_durations": [{"scene": s["id"], "seconds": round(s["end"] - s["start"], 2)} for s in tl],
    }))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(2)
    if a[0] == "validate": sys.exit(cmd_validate(Path(a[1])))
    if a[0] == "build": sys.exit(cmd_build(Path(a[1]), a[2:]))
    if a[0] == "extra-qa": sys.exit(cmd_extra_qa(Path(a[1]), Path(a[2]), Path(a[3])))
    print(__doc__); sys.exit(2)
