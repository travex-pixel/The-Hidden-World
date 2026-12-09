import json
import sqlite3
from collections import Counter
from factory.common import ROOT, PROJECTS, FACTORY, DOMAIN, read
from factory.checks import shot_checks
from copycat.domain_gate import AssetDomainGate

DB = ROOT / ".cache/factory/stills.sqlite"


def build():
    DB.parent.mkdir(parents=True, exist_ok=True)
    labels, uses = {}, Counter()
    for project in sorted(PROJECTS.glob("naruto-*")):
        if (project / "whitelist.json").exists():
            labels.update(read(project / "whitelist.json"))
        if (project / "edit.json").exists():
            uses.update(s.get("asset_id") for s in read(project / "edit.json")["shots"])
    refs = {
        p.stem.split("__")[-1]: p
        for p in (ROOT / "handoff/chatgpt-part4/reference_stills").glob("*.jpg")
    }
    gate = AssetDomainGate(DOMAIN["domain"], "naruto")
    assets = read(ROOT / "assets/cache/naruto/vault.json")["assets"]
    additions = read(FACTORY / "assets/vault_additions.json")["assets"]
    with sqlite3.connect(DB) as db:
        db.execute("drop table if exists stills")
        db.execute("create virtual table stills using fts5(id, terms, data unindexed)")
        for a in assets + [dict(v, id=k) for k, v in additions.items()]:
            if not gate.allows(a):
                continue
            key = a["id"]
            label = labels.get(key, {})
            tags = a.get("tags", {})
            desc = " ".join(
                str(a.get(k) or "") for k in ("caption", "file_title", "note")
            )
            who = label.get("who") or tags.get("subjects", [])
            path = ROOT / a["path"] if a.get("path") else ROOT
            if not path.is_file():
                path = refs.get(key)
            path = refs.get(key, path)
            row = dict(
                id=key,
                who=who,
                era=tags.get("era"),
                label=label,
                tags=tags,
                quality=a.get("quality", 0),
                uses=uses[key],
                outfit=tags.get("outfit"),
                dhash=a.get("dhash"),
                source_url=a.get("source_url"),
                path=str(path.relative_to(ROOT)) if path else None,
                age="infant"
                if "baby" in desc.lower() or "infant" in desc.lower()
                else None,
                eye="eternal_mangekyo" if key == "nr_1245" else None,
            )
            db.execute(
                "insert into stills values(?,?,?)",
                (key, " ".join([desc, str(tags), str(label)]), json.dumps(row)),
            )

        from .catalog import enrich

        enrich(db)


def search(
    query,
    *,
    available=False,
    history=(),
    start=0,
    story=None,
    subject=None,
    constraints=None,
):
    import re

    terms = re.findall(r"[a-z0-9_]+", query.lower())
    if not terms:
        return []
    if not DB.exists():
        build()
    with sqlite3.connect(DB) as db:
        records = db.execute(
            "select data,bm25(stills) from stills where stills match ? order by rank,id",
            (" OR ".join('"' + t + '"' for t in terms),),
        )
        results = []
        for raw, rank in records:
            row = json.loads(raw)
            if available and not row["path"] or subject and subject not in row["who"]:
                continue
            if shot_checks(
                dict(row, start=start, **(constraints or {})), story or {}, history
            ):
                continue
            row["score"] = round(
                -rank + (row["quality"] or 0) - min(row["uses"], 50) * 0.02, 4
            )
            row["reason"] = (
                f"text relevance {-rank:.2f}, quality {row['quality']}, prior uses {row['uses']}"
            )
            results.append(row)
    return sorted(results, key=lambda r: (-r["score"], r["id"]))
