"""Register sweep: synthesise the same test line per role in every register (through registers.perform, i.e. the
production mapping) and measure pitch range, loudness and pace. Writes build/copycat/part2-voice/register_measurements.json.

    FISH_API_KEY=proxy-injected python -m copycat.registers measure [--reps 2] [--roles NARUTO SASUKE]

Clips live in the shared Fish cache (assets/cache/fish-audio/, tag prefix `p2reg_`), so a re-run costs nothing.
"""
from __future__ import annotations
import json, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

from copycat import registers as RG, fish_audio as FA, voicecast as VC
from copycat.pronunciation import build_spoken

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "copycat" / "part2-voice"
ROLES = ["NARRATOR", "NARUTO", "SASUKE", "KAKASHI", "KURAMA", "ITACHI", "JIRAIYA"]
TEXT = {"NARRATOR": "Naruto holds the kunai up to the light. Three prongs. His father's jutsu, and Jiraiya knows it.",
        "_char": "You came back. After all this time... you actually came back."}
# narrator name check: every name the owner listed, in each narrator register and in the Part 1 delivery
NAME_LINES = ["Naruto holds the kunai up to the light. Three prongs. His father's jutsu, and Jiraiya knows it.",
              "Kakashi opens the Sharingan, and Itachi is already standing behind him.",
              "The Hokage sends for Tsunade, and Jiraiya goes out to find her.",
              "Kurama feels the Rasengan before it forms. Shisui's eye sees it too."]
NAMES = ["Naruto", "Kakashi", "Hokage", "jutsu", "Sharingan", "Itachi", "Shisui", "Jiraiya", "Tsunade", "Kurama", "Rasengan"]


def cast() -> dict:
    return json.loads((ROOT / "config" / "naruto-cast.json").read_text())["cast"]


def lufs_pcm(x: np.ndarray, sr: int = 48000) -> float:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
                        "-af", "ebur128", "-f", "null", "-"], input=x.astype(np.float32).tobytes(), capture_output=True)
    import re
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr.decode(errors="replace"))
    return float(m[-1]) if m else -70.0


def placed_lufs(path: Path, gain_db: float) -> float:
    """Loudness of the clip as the mix places it: decoded, trimmed, speech RMS to TARGET_RMS_DB, plus the register gain."""
    x = FA.decode_pcm(path, 48000)
    x = VC.compress_silences(x, 48000, long_ms=420.0, to_ms=300.0)
    x = VC.trim_edges(x, keep=0.012)
    x = x * VC.D.db(VC.TARGET_RMS_DB - VC.speech_rms_db(x) + gain_db)
    return lufs_pcm(x)


def jobs(reps: int, roles: list[str], name_reps: int | None = None) -> list[dict]:
    C = cast()
    out = []
    for role in roles:
        ent = C[role]
        text = TEXT.get(role, TEXT["_char"])
        regs = RG.NARRATOR_REGISTERS if RG.is_narrator(role) else RG.REGISTERS
        for rep in range(reps):
            # Part 1 delivery (registers off): plain text, role speed and temperature, no cue
            out.append({"kind": "before", "role": role, "register": "before", "rep": rep, "text": text, "spoken": build_spoken({"text": text}, "naruto"),
                        "speed": float(ent.get("speed", 1.0)), "temperature": float(ent.get("temperature", 0.7)), "gain_db": 0.0, "cue": ""})
            for r in regs:
                pf = RG.perform({"text": text, "register": r}, role, ent)
                out.append({"kind": "sweep", "role": role, "register": r, "rep": rep, "text": text, "spoken": RG.spoken(pf, text), **pf})
    if "NARRATOR" in roles:
        ent = C["NARRATOR"]
        for li, text in enumerate(NAME_LINES[1:], 1):
            for rep in range(name_reps or reps):
                out.append({"kind": "names", "role": "NARRATOR", "register": "before", "line": li, "rep": rep, "text": text,
                            "spoken": text, "speed": 1.0, "temperature": 0.7, "gain_db": 0.0, "cue": ""})
                for r in RG.NARRATOR_REGISTERS:
                    pf = RG.perform({"text": text, "register": r}, "NARRATOR", ent)
                    out.append({"kind": "names", "role": "NARRATOR", "register": r, "line": li, "rep": rep, "text": text,
                                "spoken": RG.spoken(pf, text), **pf})
    return out


def run_job(client: FA.FishClient, C: dict, j: dict) -> dict:
    tag = f"p2reg_{j['role'].lower()}_{j['kind']}_{j['register']}_{j.get('line', 0)}_r{j['rep']}"
    p = client.synth(tag, j["spoken"], C[j["role"]]["_id"], j["speed"], j["temperature"], voice_label=j["role"], validate=False)
    m = RG.measure_clip(p, j["text"])
    m["placed_lufs"] = round(placed_lufs(p, j["gain_db"]), 1)
    return {**j, "file": str(p.relative_to(ROOT)), "m": m}


def study(specs: list[dict], reps: int = 3, name: str = "cue_study") -> list[dict]:
    """Ad-hoc comparison: each spec = {role, cue, speed, temperature[, text]}; same text, `reps` takes each (cached)."""
    C = cast()
    client = FA.FishClient()
    js = []
    for sp in specs:
        text = sp.get("text") or TEXT.get(sp["role"], TEXT["_char"])
        for rep in range(reps):
            js.append({"kind": name, "role": sp["role"], "register": (sp["cue"] or "none").replace(" ", "-") + f"@{sp['speed']}t{sp['temperature']}",
                       "rep": rep, "text": text, "spoken": f"[{sp['cue']}] {text}" if sp["cue"] else text,
                       "speed": sp["speed"], "temperature": sp["temperature"], "gain_db": 0.0, "cue": sp["cue"]})
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda j: run_job(client, C, j), js))
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"{name}.json"
    prev = json.loads(f.read_text()) if f.exists() else []
    f.write_text(json.dumps(prev + rows, indent=1))
    return rows


def summarise(rows: list[dict]) -> dict:
    out: dict = {}
    for r in rows:
        if r["kind"] not in ("sweep", "before"):
            continue
        d = out.setdefault(r["role"], {}).setdefault(r["register"], [])
        d.append(r["m"])
    summ = {}
    for role, regs in out.items():
        summ[role] = {}
        for reg, ms in regs.items():
            mean = lambda k: round(float(np.mean([m[k] for m in ms])), 2)
            spread = lambda k: round(float(np.ptp([m[k] for m in ms])), 2) if len(ms) > 1 else 0.0
            summ[role][reg] = {"f0": mean("f0"), "range_st": mean("range_st"), "wpm": mean("wpm"), "raw_loud_db": mean("loud_db"), "cen": mean("cen"),
                               "voiced": mean("voiced"), "placed_lufs": mean("placed_lufs"), "dur": mean("dur"),
                               "rep_spread": {"range_st": spread("range_st"), "wpm": spread("wpm"), "raw_loud_db": spread("loud_db")}}
    return summ


def measure(reps: int = 2, roles: list[str] | None = None, name_reps: int | None = 6) -> int:
    if not FA.available():
        return 2
    roles = roles or ROLES
    C = cast()
    client = FA.FishClient()
    js = jobs(reps, roles, name_reps)
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda j: run_job(client, C, j), js))
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / "register_measurements.json"
    prev = json.loads(f.read_text()) if f.exists() else {}
    keep = [r for r in prev.get("rows", []) if r["role"] not in roles]
    rows = keep + rows
    res = {"table": RG.TABLE, "narrator": RG.NARRATOR, "summary": summarise(rows), "rows": rows, "fish": FA.STATS.as_dict()}
    f.write_text(json.dumps(res, indent=1))
    for role, regs in res["summary"].items():
        if role not in roles:
            continue
        print(role)
        for reg, s in regs.items():
            print(f"  {reg:8s} f0 {s['f0']:6.1f}  range {s['range_st']:5.2f} st  {s['wpm']:5.0f} wpm  raw {s['raw_loud_db']:6.1f} dB  "
                  f"voiced {s['voiced']:.2f}  placed {s['placed_lufs']:6.1f} LUFS")
    st = FA.STATS.as_dict()
    print(f"fish: {st['api_calls']} calls, {st['cache_hits']} cache hits")
    return 0


# ----------------------------------------------------------------------------- the owner's A/B reel

AB_LINES = [   # (speaker, register, direction, text): written to the Part 2 contract (brief.md "Voice registers")
    ("NARRATOR", "low", "[hushed]", "Itachi lifts one hand. Kakashi's Sharingan is open. Only Shisui's eye saw it coming."),
    ("NARRATOR", "level", "", "The Hokage sends for Tsunade. Jiraiya takes the boy, and a new jutsu every night."),
    ("NARRATOR", "drive", "[fast, building]", "Four thousand Rasengan! Kurama feels every one land, and Naruto is already moving!"),
    ("NARUTO", "whisper", "[whispering]", "Kurama... you awake? Good. Don't let me fall asleep."),
    ("NARUTO", "shout", "[shouting]", "Get AWAY from him! You want the fox? Come and TAKE it!"),
    ("NARUTO", "break", "[crying]", "He's okay. He's— he's okay. I didn't— I didn't lose him."),
    ("SASUKE", "low", "[softly]", "Tch. He looked at me like I wasn't even there. Like I was nothing."),
    ("SASUKE", "shout", "[shouting]", "ITACHI! Five years I've waited for this! LOOK at me!"),
    ("KAKASHI", "whisper", "[whispering]", "Don't move. Don't even breathe. If he looks at you, close your eyes."),
    ("KURAMA", "drive", "[angry]", "Move, brat! Left! LEFT! He is reading the clones, not you!"),
    ("ITACHI", "whisper", "[whispering]", "Foolish little brother. You are not ready. Not yet."),
    ("JIRAIYA", "break", "[laughing]", "Minato's kunai... Where did you get this? Ha. He'd have been so proud of you, kid."),
]
NEW_VOICES = [   # (role, register, direction, text)
    ("TSUNADE", "drive", "[excited]", "Hokage? Fine. But one more idiot dies on my watch, and I'm putting the whole council through a wall."),
    ("FUKASAKU", "low", "[softly]", "Sit still, boy. The mountain won't hurry for you. Not even for a thousand of you."),
    ("DEIDARA", "shout", "[shouting]", "Art is an EXPLOSION, hm! And you're standing in my masterpiece!"),
    ("SASORI", "low", "", "I do not like waiting. And I do not like to keep others waiting."),
    ("PAIN", "low", "", "Ten thousand years. It changes nothing. Then I will go myself."),
    ("SHIKAMARU", "level", "", "What a drag. Four thousand clones, and he still comes to me for the plan."),
    ("SHIZUNE", "break", "[crying]", "Lady Tsunade, please... He's just a kid. He's just a kid."),
]
SLATE_DB = -3.0


def ab_reel() -> int:
    """build/copycat/part2-voice/ab_reel.mp3 + ab_reel_index.txt: each line BEFORE (registers off = Part 1 delivery) then AFTER
    (registers on), with narrator slates, then the new voices. Clips are rendered by audio_drama.synth_fish exactly as a segment
    build would place them (levels included), and the whole reel is normalised to -16 LUFS."""
    from copycat import audio_drama as AD, audio_profile as AP, audition as AU
    if not FA.available():
        return 2
    prof = AP.profile_for("naruto")
    fcast = VC.load_fish_cast(VC.fish_cast_path("naruto"))
    client = FA.FishClient()
    sr = 48000
    beats = [{"id": f"p2ab_{i:02d}", "speaker": sp, "register": r, "direction": d, "text": t, "pause_class": "turn"}
             for i, (sp, r, d, t) in enumerate(AB_LINES)]
    newv = [{"id": f"p2nv_{role.lower()}", "speaker": role, "register": r, "direction": d, "text": t}
            for role, r, d, t in NEW_VOICES]
    slates = {w: {"id": f"p2slate_{w.lower().replace(' ', '_').strip('.')}", "speaker": "NARRATOR", "text": w}
              for w in ["Before.", "After.", "New voices."] + [f"{role.title()}." for role, *_ in NEW_VOICES]}
    q = lambda *a: None
    before, mb = AD.synth_fish([{"id": "ab", "beats": beats + list(slates.values())}], fcast, client, True, q, prof)
    after, ma = AD.synth_fish([{"id": "ab", "beats": beats + newv}], fcast, client, True, q, RG.profile(prof))
    gap = lambda s: np.zeros(int(s * sr), np.float32)
    slate = lambda w: before[slates[w]["id"]][0] * VC.D.db(SLATE_DB)
    parts, idx, t = [gap(0.4)], [], 0.4

    def add(x, label):
        nonlocal t
        idx.append((t, len(x) / sr, label))
        parts.append(x.astype(np.float32)); t += len(x) / sr

    def pause(s):
        nonlocal t
        parts.append(gap(s)); t += s

    report = []
    for b in beats:
        bid = b["id"]
        add(slate("Before."), "slate: Before."); pause(0.25)
        add(before[bid][0], f"{b['speaker']} [{b['register']}] BEFORE  spoken: {mb[bid]['spokenText']}  (speed {mb[bid]['speed']}, temp {mb[bid]['temperature']})")
        pause(0.6)
        add(slate("After."), "slate: After."); pause(0.25)
        m = ma[bid]
        bo = f", best of 3: kept take {m['take']}" if m.get("best_of") else ""
        add(after[bid][0], f"{b['speaker']} [{b['register']}] AFTER   spoken: {m['spokenText']}  (speed {m['speed']}, temp {m['temperature']}, {m['gain_db']:+.1f} dB{bo})")
        pause(1.1)
        mB = RG.measure_clip(ROOT / mb[bid]["cache_file"], b["text"])
        mA = RG.measure_clip(ROOT / m["cache_file"], b["text"])
        report.append({"beat": bid, "speaker": b["speaker"], "register": b["register"], "before": mB, "after": mA,
                       "before_level_db": round(AD.emotion_dynamics_db(b), 2), "after_gain_db": m["gain_db"], "best_of": m.get("best_of")})
    pause(0.6)
    add(slate("New voices."), "slate: New voices."); pause(0.9)
    for b in newv:
        role = b["speaker"]
        add(before[slates[f"{role.title()}."]["id"]][0], f"slate: {role.title()}."); pause(0.35)
        m = ma[b["id"]]
        add(after[b["id"]][0], f"{role} ({fcast[role]['title']}, {fcast[role]['_id'][:8]}) [{b['register']}]: {b['text']}")
        pause(1.0)
    x = np.concatenate(parts)
    x = AU.normalize_to(np.stack([x, x], axis=1), sr, -16.0)
    OUT.mkdir(parents=True, exist_ok=True)
    mp3 = OUT / "ab_reel.mp3"
    AU.write_mp3(x, sr, mp3)
    dur = FA.ffprobe_duration(mp3)
    fmt = lambda s: f"{int(s // 60)}:{s % 60:04.1f}"
    lines = [f"Part 2 voice A/B reel ({fmt(dur)}, normalised to -16 LUFS). Each line twice: BEFORE = Part 1 delivery (registers off: the",
             "writer's cue, temperature 0.7, speed 1.0 +/-0.03, +/-2.5 dB), AFTER = the register delivery (copycat/registers.py). Levels are",
             "as a segment build places them (a whisper sits lower, a shout higher), with no music. The narrator's 'level' pair is the",
             "same request twice (level = his approved Part 1 settings), so it sounds the same on purpose. Then the new voices: name, one line.",
             "Your ears decide: is AFTER better? Voices to confirm by ear are in the second section.", ""]
    lines += [f"{fmt(s):>7s}  ({d:4.1f} s)  {lab}" for s, d, lab in idx]
    (OUT / "ab_reel_index.txt").write_text("\n".join(lines) + "\n")
    (OUT / "ab_reel_measurements.json").write_text(json.dumps(report, indent=1))
    print(f"{mp3.relative_to(ROOT)}: {dur:.1f} s; fish {FA.STATS.api_calls} calls, {FA.STATS.cache_hits} cache hits")
    return 0
