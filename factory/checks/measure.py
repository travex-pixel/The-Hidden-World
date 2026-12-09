"""Cache a reproducible, capped x264 hold probe for soft source stills."""

import hashlib
import json
from PIL import Image
from copycat.visuals.imgutil import lap_var
from factory.common import ROOT, read, write, sha
from .motion import encoded_probe


def measure(package):
    manifest = read(package / "assets/manifest.json")["assets"]
    reports = []
    for segment in sorted((package / "segments").iterdir()):
        for s in read(segment / "picture_plan.json"):
            if s.get("listener") or s["duration"] < 0.7:
                continue
            asset = manifest[s["id"]]
            path = ROOT / asset["path"]
            with Image.open(path) as im:
                blur = lap_var(im)
            if blur >= 100 and not s["id"].startswith("sc_"):
                continue
            shot = dict(
                id=s["beat"],
                start=0,
                end=s["duration"],
                cam_amp=s["cam_amp"],
                camera="slow_push_in",
                cam_profile="living"
                if s["duration"] > 6 and not s["id"].startswith("sc_")
                else None,
            )
            if isinstance(s.get("crop"), dict):
                shot.update(crop=s["crop"], focus=[s["crop"]["x"], s["crop"]["y"]])
            key = hashlib.sha256(
                json.dumps(
                    [shot, asset["sha256"], sha(ROOT / "copycat/compositor.py")],
                    sort_keys=True,
                ).encode()
            ).hexdigest()
            cache = ROOT / ".cache/factory/motion" / (key + ".json")
            if not cache.exists():
                write(cache, encoded_probe(shot, path))
            reports.append(
                dict(segment=segment.name, beat=s["beat"], asset=s["id"], **read(cache))
            )
    return reports
