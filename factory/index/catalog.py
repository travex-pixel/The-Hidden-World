"""Enrich vault records from release edits and production inventories."""

from collections import defaultdict, Counter
import json
import re
from factory.common import ROOT, PROJECTS, read, write
from copycat.visuals.imgutil import lap_var
from PIL import Image


def enrich(db):
    usage = defaultdict(Counter)
    recipes = {}
    inventories = defaultdict(list)
    for project in sorted(PROJECTS.glob("naruto-*")):
        if (project / "scenes.json").is_file():
            for scene in read(project / "scenes.json").get("scenes", []):
                if isinstance(scene, dict):
                    recipes[scene["id"]] = scene
        if (project / "frame_inventory.json").is_file():
            for label, entries in (
                read(project / "frame_inventory.json").get("needs", {}).items()
            ):
                for asset in re.findall(r"\b(?:nr|sc)_\d+\b", str(entries)):
                    inventories[asset].append(label)
        if (
            not (ROOT / "releases/copycat" / project.name / "qa_report.json").is_file()
            or not (project / "edit.json").is_file()
        ):
            continue
        for shot in read(project / "edit.json")["shots"]:
            for a in [shot] + shot.get("panels", []):
                if a.get("asset_id"):
                    usage[a["asset_id"]][project.name] += 1
    from copycat.neardup import pairs

    sources = [json.loads(raw) for (raw,) in db.execute("select data from stills")]
    duplicates = pairs(sources, root=ROOT, cache=False)
    groups = []
    queue = []
    for rowid, raw in db.execute(
        "select rowid,data from stills order by id"
    ).fetchall():
        r = json.loads(raw)
        key = r["id"]
        cluster = key
        if r["dhash"]:
            bits = int(r["dhash"], 16)
            cluster = next(
                (name for h, name in groups if (h ^ bits).bit_count() <= 4), key
            )
            groups.append((bits, cluster))
        t = r["tags"]
        label = r["label"]
        r.update(
            near_dup_cluster=cluster,
            duplicates=sorted(duplicates.get(key, [])),
            release_usage=usage[key],
            inventory=sorted(set(inventories[key])),
            scene_recipe=recipes.get(key),
            action=t.get("action"),
            expression=label.get("expression"),
            location=label.get("scene", t.get("location")),
            time=label.get("time", t.get("time")),
            scale=label.get("scale", t.get("shotType")),
        )
        if r["path"]:
            with Image.open(ROOT / r["path"]) as im:
                r.update(
                    width=im.width,
                    height=im.height,
                    blur_laplacian=round(lap_var(im), 2),
                )
        unknown = [
            k
            for k in (
                "eye",
                "age",
                "outfit",
                "expression",
                "action",
                "watermark",
                "letterbox",
                "jpeg_artifacts",
            )
            if r.get(k) is None
        ]
        if unknown:
            queue.append(dict(id=key, missing=unknown))
        db.execute("update stills set data=? where rowid=?", (json.dumps(r), rowid))
    write(ROOT / ".cache/factory/labelling_queue.json", queue)
