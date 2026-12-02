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
