"""Pure checks shared by matching, release inspection and package validation."""
import re
from collections import Counter
from copycat.visuals.imgutil import hamming


def counter_proof(start, increments, spoken, ticks):
    rows = []
    value = start
    for index, increment in enumerate(increments):
        value += increment
        text = spoken[index] if index < len(spoken) else None
        picture = ticks[index] if index < len(ticks) else None
        rows.append(dict(increment=increment, expected=value, spoken=text, picture=picture,
                         ok=value == text == picture))
    return rows, len(increments) == len(spoken) == len(ticks) and all(r["ok"] for r in rows)


def shot_checks(shot, story, history):
    issues = []
    eye = shot.get("eye")
    who = shot.get("who", [])
    if "sasuke" in who and story.get("itachi_alive") and (eye == "eternal_mangekyo" or shot["id"] == "nr_1245"):
        issues.append("C1")
    if (shot.get("age") in ("baby", "infant") and not shot.get("infancy_line")
            or shot.get("required_era") and shot.get("era") != shot["required_era"]):
        issues.append("C2")
    if shot.get("speaking") and shot.get("chin_y") is not None:
        y = (shot["chin_y"] - shot.get("crop_top", 0)) / shot.get("crop_height", 1)
        if y * 1080 >= 780:
            issues.append("C3")
    composite = shot["id"].startswith("sc_")
    if shot.get("duration", 0) >= .7 and (composite or shot.get("soft")) and shot.get("cam_amp", 1) < 1:
        issues.append("C4")
    repeats = [h for h in history if h["id"] == shot["id"] or
               h.get("dhash") and shot.get("dhash") and hamming(h["dhash"], shot["dhash"]) <= 4]
    if len(repeats) >= 4 or any(abs(h["start"] - shot["start"]) < 45 for h in repeats):
        issues.append("C5")
    if set(who) & set(story.get("retired", [])):
        issues.append("C7")
    if shot.get("living") and (composite or shot.get("duration", 0) <= 6):
        issues.append("C9")
    return issues


def spoken_checks(beat, story):
    speaker = beat["speaker"].lower()
    issues = []
    if speaker in story.get("retired", []) or (speaker in story.get("dead", []) and
            speaker not in story.get("dead_may_speak", [])):
        issues.append("C7")
    if re.search(r"\bcanon\b", beat["text"], re.I) or (speaker == "naruto" and beat.get("voice_override")):
        issues.append("C8")
    return issues


def config_checks(config):
    return [] if (config.get("timebase"), config.get("camera_profile")) == ("shot", "living") else ["C9"]


def packaging_checks(titles, chapters, duration, question, concepts):
    starts = [c["seconds"] for c in chapters]
    bad = (not 3 <= len(titles) <= 5 or any(not t or len(t) > 100 for t in titles)
           or len(starts) < 3 or starts[0] != 0 or any(b-a < 10 for a,b in zip(starts, starts[1:]+[duration]))
           or question.count("?") != 1 or not question.endswith("?")
           or any(len(c["text"].split()) > 3 for c in concepts))
    return ["C10"] if bad else []
