from itertools import combinations
from factory.framing import framing
from copycat import handover
from factory.common import DOMAIN, ROOT, read, sha, write
from factory.index import search

NUMERALS = "I II III IV V VI VII VIII IX X XI XII".split()


def compile_segments(p, direction, answers):
    if len(answers["segments"]) != 4:
        raise ValueError("Four segments required")
    assets, states, chapters_by_seg, proofs = {}, [], [], []
    for i, entry in enumerate(answers["segments"]):
        if len(entry["chapters"]) != 3:
            raise ValueError("The short serial uses three chapters per segment")
        folder = p / "segments" / f"s{i + 1}"
        cast, chapters, plan, whitelist, pins, history, times = (
            {},
            [],
            [],
            {},
            {},
            [],
            [],
        )
        number, clock = 0, 0.0
        start = direction["counter_start"] + sum(direction["increments"][:i])
        expected = start + direction["increments"][i]
        cfg = {
            "_config": {
                "timebase": "shot",
                "camera_profile": "living",
                "lock_shots": 4,
                "lock_seconds": 45,
                "wl": {"chapters": {}, "reuse_cap": 4, "min_gap_s": 45},
                "scoreboard": {
                    "label": direction["counter_label"],
                    "start_years": start,
                    "progress": {
                        "from": direction["counter_start"],
                        "to": direction["counter_start"] + sum(direction["increments"]),
                    },
                },
            }
        }
        for j, ch in enumerate(entry["chapters"]):
            times.append(
                dict(title=ch["title"], seconds=round(clock), source="estimated")
            )
            clock += 2
            beats = []
            for line in ch["lines"]:
                number += 1
                bid = f"b{number:03}"
                sp = line["speaker"]
                subject = line["subject"]
                visual = dict(
                    subjects=[subject],
                    location="konoha_village",
                    mood=line.get("mood", "emotional"),
                    shot="medium",
                    query=line.get("query", subject + " quiet portrait"),
                    non_canon=False,
                )
                beat = dict(
                    id=bid,
                    text=line["text"],
                    speaker=sp,
                    register="low",
                    direction="[softly]" if number % 2 else "",
                    emotion="softly",
                    pause_class="turn",
                    pause_after_ms=300,
                    visuals=[visual],
                    camera=None,
                    vfx=[],
                    sfx=[],
                )
                if "counter" in line:
                    beat["counter"] = {"years": line["counter"]}
                beats.append(beat)
                cast[sp] = dict(description=direction["cast"][sp])
                duration = len(line["text"].split()) * 60 / direction["wpm"] + 0.3
                constraints = dict(
                    required_era=line.get("era"),
                    required_age=line.get("age"),
                    required_outfit=line.get("outfit"),
                    required_eye=line.get("eye"),
                    infancy_line=line.get("infancy", False),
                )
                current_story = states[-1]["story"] if states else direction["story"]
                picks = search(
                    visual["query"],
                    available=True,
                    history=history,
                    start=clock,
                    story=current_story,
                    subject=subject,
                    constraints=constraints,
                )
                if not picks:
                    raise ValueError(
                        f"{folder.name}/{bid}: no eligible local {subject} reference"
                    )
                if sp != "NARRATOR":
                    picks = [
                        r
                        for r in picks
                        if framing(
                            r["id"],
                            r.get("width", 1920) / r.get("height", 1080),
                            r["label"],
                            sp,
                        )
                    ]
                    if not picks:
                        raise ValueError(
                            f"{bid}: annotate a source chin or face box for {sp}"
                        )
                pick = picks[0]
                key = pick["id"]
                assets[key] = {
                    k: pick[k] for k in ("id", "path", "source_url", "dhash")
                }
                assets[key].update(
                    DOMAIN,
                    sha256=sha(ROOT / pick["path"]),
                    provenance="Repository reference still; underlying anime artwork belongs to its rights holders.",
                    crop="contain",
                )
                whitelist[key] = pick["label"] or dict(
                    who=pick["who"], scene="neutral_portrait", time="neutral"
                )
                cfg["_config"].setdefault("cut_n", {})[bid] = 1
                pins[bid + "#0"] = dict(asset_id=key, cam_amp=1.0)
                shot = dict(
                    id=key,
                    beat=bid,
                    start=round(clock, 3),
                    duration=round(duration, 3),
                    text=line["text"],
                    dhash=pick["dhash"],
                    who=pick["who"],
                    crop="contain",
                    cam_amp=1.0,
                    composition="Full reference frame; verify speaking face at final crop.",
                    candidates=[
                        dict(id=r["id"], reason=r["reason"]) for r in picks[:4]
                    ],
                )
                history.append(shot)
                plan.append(shot)
                clock += duration
            chapters.append(
                dict(
                    id=f"ch{j + 1}",
                    numeral=NUMERALS[3 * i + j],
                    title=ch["title"],
                    card_seconds=2,
                    music="archive_hushed",
                    music_changes=[],
                    beats=beats,
                )
            )
        reactions = []
        for shot in plan:
            beat = next(
                b for ch in chapters for b in ch["beats"] if b["id"] == shot["beat"]
            )
            if beat["speaker"] == "NARRATOR":
                continue
            label = whitelist[shot["id"]]
            frame = framing(
                shot["id"],
                label.get("w", 1920) / label.get("h", 1080),
                label,
                beat["speaker"],
            )
            if frame is None:
                raise ValueError(f"Label the speaking chin for {shot['id']}")
            shot.update(frame, speaking=True)
            override = pins[shot["beat"] + "#0"]
            if not frame.get("inset"):
                override.update(
                    crop=frame["crop"], camera="slow_push_in", layout="fill_force"
                )
                continue
            members = [sp.lower() for sp in direction["cast"] if sp != "NARRATOR"]
            listeners = search(
                " ".join(members),
                available=True,
                history=plan + reactions,
                start=shot["start"],
                story=direction["story"],
            )
            listener = next(
                (
                    r
                    for r in listeners
                    if set(r["who"]) & set(members)
                    and not set(r["who"]) & set(shot["who"])
                ),
                None,
            )
            if not listener:
                raise ValueError(f"No fresh reaction panel for {shot['beat']}")
            rid = listener["id"]
            reactions.append(dict(listener, start=shot["start"]))
            shot["listener"] = rid
            whitelist[rid] = listener["label"]
            assets[rid] = {
                k: listener[k] for k in ("id", "path", "source_url", "dhash")
            }
            assets[rid].update(
                DOMAIN,
                sha256=sha(ROOT / listener["path"]),
                provenance="Tracked handoff still; underlying artwork belongs to its rights holders.",
                crop="reaction background",
            )
            pins[shot["beat"] + "#0"] = {
                "duo": {
                    "variant": "inset",
                    "big": 0,
                    "react": 0,
                    "tilt": 0,
                    "a": {"asset_id": rid},
                    "b": {"asset_id": shot["id"], "speaker": beat["speaker"]},
                }
            }
        script = dict(
            id=f"{direction['series']}-s{i + 1}",
            domain="anime_naruto",
            franchise="naruto",
            title=direction["titles"][0],
            part=handover.parse_pid(direction["series"] + "-s1")[1],
            segment=i + 1,
            registers=False,
            beast=False,
            target_wpm=direction["wpm"],
            targets=direction["targets"],
            loops_carried=[],
            revision=2,
            cast=cast,
            chapters=chapters,
        )
        write(folder / "script.json", script)
        write(folder / "plan/cfg_base.json", cfg)
        write(folder / "shot_overrides.json", dict(cfg, **pins))
        write(folder / "whitelist.json", whitelist)
        write(folder / "picture_plan.json", plan)
        (folder / "brief.md").write_text(
            entry["summary"]
            + f"\n\n| {i + 1} | {start} -> {expected} | 1 |\n| S{i + 1} | closing beat | {expected} |\n"
        )
        intervals = []
        for a, b in combinations(range(len(plan) + 1), 2):
            seconds = (
                plan[b - 1]["start"] + plan[b - 1]["duration"] - plan[a]["start"] + 2.5
            )
            if 40 <= seconds <= 58:
                intervals.append((a, b, seconds))
        pairs = next(
            ((a, b) for a, b in combinations(intervals, 2) if a[1] <= b[0]), None
        )
        choices = pairs or intervals[:2]
        if len(choices) < 2:
            raise ValueError("Insufficient whole-beat Shorts windows")
        shorts = [
            dict(
                name=f"clip{k}",
                title=[entry["chapters"][k - 1]["title"]],
                ranges=[[plan[a]["beat"], plan[b - 1]["beat"]]],
                estimated_seconds=round(sec, 2),
            )
            for k, (a, b, sec) in enumerate(choices, 1)
        ]
        write(folder / "shorts.json", dict(shorts=shorts))
        states.append(dict(segment=i + 1, story=entry["state"], counter=expected))
        chapters_by_seg.append(
            dict(segment=i + 1, duration=round(clock, 2), chapters=times)
        )
        ticks = [v for _, v, _ in handover.counter_events(script, start)]
        proofs.append(
            dict(
                segment=i + 1,
                start=start,
                increments=[direction["increments"][i]],
                spoken=entry["spoken_values"],
                ticks=ticks,
            )
        )
    for concept in direction["concepts"]:
        key = concept["asset"]
        if key not in assets:
            matches = [a for a in search(key, available=True) if a["id"] == key]
            if not matches:
                raise ValueError(f"Missing thumbnail source {key}")
            a = matches[0]
            assets[key] = {k: a[k] for k in ("id", "path", "source_url", "dhash")}
            assets[key].update(
                DOMAIN,
                sha256=sha(ROOT / a["path"]),
                provenance="Repository reference still; underlying artwork belongs to its rights holders.",
                crop="thumbnail right column",
            )
    write(
        p / "reports/image_matches.json",
        {
            f"s{k}": read(p / "segments" / f"s{k}" / "picture_plan.json")
            for k in range(1, 5)
        },
    )
    from urllib.parse import quote

    catalog = {
        a["id"]: a for a in read(ROOT / "assets/cache/naruto/vault.json")["assets"]
    }
    for key, asset in assets.items():
        src = catalog.get(key, {})
        asset.update(
            source_page=(
                "https://naruto.fandom.com/wiki/"
                + quote(src["file_title"].replace(" ", "_"))
            )
            if src.get("file_title")
            else None,
            retrieved_date=src.get("retrieved_date"),
            original_retrieval_recorded=bool(src.get("retrieved_date")),
            rebuild="python -m factory.assets_restore"
            if asset["path"].startswith("handoff/")
            else "python -m copycat.vault_fetch --ids " + key,
        )
    write(p / "assets/manifest.json", dict(DOMAIN, assets=assets))
    write(p / "handover/series_state.json", states)
    write(p / "reports/counter_proof.json", proofs)
    write(p / "packaging/chapters.json", chapters_by_seg)
    write(
        p / "bible_delta.json",
        dict(DOMAIN, initial=direction["story"], final=states[-1]),
    )
    info = dict(
        titles=direction["titles"],
        chosen=direction["titles"][0],
        rationale=direction["rationale"],
        concepts=direction["concepts"],
        question=direction["question"],
        description=direction["logline"],
    )
    write(p / "packaging/titles.json", info)
    (p / "packaging/thumbnail_concepts.md").write_text(
        "\n".join(
            c["asset"] + " — " + c["text"] + " — " + c["layout"]
            for c in info["concepts"]
        )
        + "\n"
    )
    (p / "packaging/hooks.md").write_text(
        direction["hook"] + "\n" + "\n".join(direction["arc"]) + "\n"
    )
