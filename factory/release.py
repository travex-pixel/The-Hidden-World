"""Read-only S3 import and regression audit. Writes under the caller's destination."""

from pathlib import Path
import argparse
import shutil
from collections import Counter
from factory.common import PROJECTS, ROOT, read, sha, write
from factory.checks import (
    config_checks,
    counter_proof,
    packaging_checks,
    shot_checks,
    spoken_checks,
    spoken_numbers,
)
from copycat.handover import counter_events


def audit(out):
    source = PROJECTS / "naruto-1000y-p4-s3"
    segment = out / "segments/s3"
    segment.mkdir(parents=True, exist_ok=False)
    for file in (
        "script.json",
        "brief.md",
        "whitelist.json",
        "edit.json",
        "shot_overrides.json",
        "frame_inventory.json",
        "episode1_timeline_audio.json",
        "preflight_waivers.json",
        "handover.json",
    ):
        shutil.copyfile(source / file, segment / file)
    shutil.copytree(source / "plan", segment / "plan")
    script = read(segment / "script.json")
    labels = read(segment / "whitelist.json")
    edit = read(segment / "edit.json")
    assets = {
        a["id"]: a for a in read(ROOT / "assets/cache/naruto/vault.json")["assets"]
    }
    story = dict(itachi_alive=True, retired=["kaguya"])
    curated = read(segment / "handover.json")["story"]
    story.update(dead=curated["dead"], dead_may_speak=curated["dead_may_speak"])
    issues = []
    history = []
    cfg = read(segment / "plan/cfg_base.json")["_config"]
    for code in config_checks(cfg):
        issues.append((code, "config"))
    for chapter in script["chapters"]:
        for beat in chapter["beats"]:
            for code in spoken_checks(beat, story):
                issues.append((code, beat["id"]))
    for shot in edit["shots"]:
        for panel in (
            shot.get("panels", [])
            if shot["type"] == "duo"
            else [shot]
            if shot["type"] == "still"
            else []
        ):
            key = panel.get("asset_id")
            if not key:
                continue
            asset = assets.get(key, {})
            row = dict(
                id=key,
                start=shot["start"],
                duration=shot["end"] - shot["start"],
                who=labels.get(key, {}).get("who", []),
                cam_amp=shot.get("cam_amp", 1),
                age="infant" if key == "nr_0602" else asset.get("tags", {}).get("age"),
                living=shot.get("cam_profile") == "living",
                dhash=asset.get("dhash"),
                source_shot=shot["id"],
            )
            for code in shot_checks(row, story, history):
                issues.append((code, shot["id"]))
            history.append(row)
    ticks = counter_events(script, 550000)
    increments = [32200, 33600, 35000, 39000, 43200, 42000]
    cum = 550000
    spoken = []
    for inc in increments:
        cum += inc
        spoken.append(cum)
    rows, ok = counter_proof(550000, increments, spoken, [v for _, v, _ in ticks])
    original = next(s for s in edit["shots"] if s["id"] == "s164")
    seeds = {
        "eternal_eye": dict(id="nr_1245", who=["sasuke"]),
        "encoded_hold": dict(
            id=original["asset_id"],
            duration=original["end"] - original["start"],
            cam_amp=0.3,
        ),
        "caption_over_chin": dict(id="nr_0925", speaking=True, chin_y=0.75),
    }
    detected = {k: shot_checks(dict(v, start=0), story, []) for k, v in seeds.items()}
    eye_shot = next(s for s in history if s["id"] == "nr_0925" and "sasuke" in s["who"])
    detected["eternal_eye"] = shot_checks(
        dict(eye_shot, id="nr_1245", eye="eternal_mangekyo"), story, []
    )
    detected["caption_over_chin"] = shot_checks(
        dict(eye_shot, speaking=True, chin_y=0.65, crop_top=0.05, crop_height=0.75),
        story,
        [],
    )
    from PIL import Image
    import re

    release = ROOT / "releases/copycat" / source.name
    metadata = read(release / "youtube_metadata.json")
    chapters = [
        dict(seconds=int(m) * 60 + int(sec))
        for m, sec in re.findall(r"^(\d+):(\d+) ", metadata["description"], re.M)
    ]
    # The released comment has one question followed by a statement.
    question = next((q + "?" for q in metadata["pinned_comment"].split("?")[:-1]), "")
    issues.extend(
        (code, "metadata")
        for code in packaging_checks(
            metadata["titles"],
            chapters,
            997.477,
            question,
            [{"text": "4 SECONDS LEFT"}, {"text": "1,000,000"}],
        )
    )
    thumb_evidence = {}
    for f in sorted(release.glob("thumbnail_*.*")):
        with Image.open(f) as im:
            thumb_evidence[f.name] = dict(
                size=list(im.size), bytes=f.stat().st_size, format=im.format
            )
            if im.size != (1280, 720) or f.stat().st_size >= 2000000:
                issues.append(("C10", f.name))
    for chapter in script["chapters"]:
        for beat in chapter["beats"]:
            if "counter" in beat:
                index = [bid for bid, _, _ in ticks].index(beat["id"])
                if increments[index] not in spoken_numbers(beat["text"]):
                    issues.append(("C6", beat["id"]))
    from copycat.mapper import lock_check

    conflicts, over_cap, uses = lock_check(
        edit["shots"], cfg["lock_shots"], cfg["lock_seconds"], 4
    )
    report = dict(
        released_lock=dict(
            seconds=cfg["lock_seconds"], violations=len(conflicts), over_cap=over_cap
        ),
        seed_source_shots={
            "eternal_eye": eye_shot["source_shot"],
            "caption_over_chin": eye_shot["source_shot"],
            "encoded_hold": "s164",
        },
        released_qa_pass=read(release / "qa_report.json")["pass"],
        thumbnails=thumb_evidence,
        sha256=sha(segment / "script.json"),
        shots=len(edit["shots"]),
        counter_proof=rows,
        counter_ok=ok,
        findings=issues,
        seeded=detected,
        limitations=[
            "Historical spoken increments transcribed from the six tick lines",
            "Missing source frames preclude fresh face and x264 probes",
            "C5 compares shot starts including consecutive uses",
        ],
    )
    write(out / "reports/release.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    r = audit(parser.parse_args().output)
    print(r["seeded"], Counter(c for c, _ in r["findings"]))
