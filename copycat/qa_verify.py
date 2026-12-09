"""QA on the ACTUAL muxed MP4.

    python -m copycat.qa_verify <project_id> [--video path] [--edit path] [--vault path]

Writes releases/copycat/<id>/qa_report.json + qa_contact_sheet.png, dumps 16 full-res frames to
build/copycat/<id>/qa/frames/, prints a PASS/FAIL table, exits non-zero if any hard gate fails.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import franchise as franchise_mod
from .fonts import font

ROOT = Path(__file__).resolve().parent.parent
OK_DOMAINS = {"anime_black_clover", "anime_naruto", "anime_fantasy"}
REAL_SOURCES = {"fandom", "jikan", "local"}


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe(path):
    r = sh(["ffprobe", "-v", "error", "-of", "json", "-show_streams", "-show_format", str(path)])
    return json.loads(r.stdout)


# ------------------------------------------------------------------ provenance
def load_json(p):
    try:
        return json.load(open(p))
    except Exception:
        return None


def domain_gate(domain, franchise=None):
    """Best-effort wrapper over copycat.domain_gate.AssetDomainGate (API unknown -> probe methods)."""
    try:
        from copycat.domain_gate import AssetDomainGate  # type: ignore
    except Exception:
        return None
    try:
        gate = AssetDomainGate(domain, franchise)
    except Exception:
        try:
            gate = AssetDomainGate()
        except Exception:
            return None

    def check(asset):
        for name in ("is_allowed", "allows", "check", "validate", "accepts", "allowed"):
            fn = getattr(gate, name, None)
            if callable(fn):
                try:
                    res = fn(asset)
                except TypeError:
                    try:
                        res = fn(asset.get("domain"))
                    except Exception:
                        continue
                except Exception:
                    return False
                return bool(res) if res is not None else True
        return asset.get("domain") in OK_DOMAINS
    return check


def gap_exempt_beats(pid, cfgq):
    """The beat ids of `_config.gap_exempt` ranges ("b035..b038"), expanded in script order (the mapper's rule)."""
    ge = (cfgq or {}).get("gap_exempt") or []
    if not ge:
        return set()
    try:
        sc = json.loads((ROOT / f"copycat/projects/{pid}/script.json").read_text())
    except (OSError, ValueError):
        return set()
    order = [b["id"] for c in sc["chapters"] for b in c["beats"]]
    out = set()
    for r in ge:
        a, _, b = r.partition("..")
        if a in order and (not b or b in order):
            i0, i1 = order.index(a), order.index(b) if b else order.index(a)
            out.update(order[min(i0, i1):max(i0, i1) + 1])
    return out


def provenance(edit, vault, franchise=None, wl=None, lock_shots=8, cap=None, min_gap=45.0, exempt_beats=()):
    vidx = {a["id"]: a for a in (vault or {}).get("assets", [])}
    shots = edit["shots"]
    gate = domain_gate(edit.get("domain") or (vault or {}).get("domain") or "anime_black_clover", franchise)
    off, noasset, missing = 0, 0, []
    rt = {"real": 0.0, "generated": 0.0, "cards": 0.0, "unknown": 0.0, "designed_insert": 0.0, "clone_grid": 0.0}
    uses, crops, grid_panels, grid_bad, nonwl = {}, {}, 0, [], []
    inserts = {}
    used = set()
    viol = []
    last = {}
    content = []
    for k, s in enumerate(shots):
        d = s["end"] - s["start"]
        if s.get("type") == "card":
            rt["cards"] += d
            continue
        content.append(s)
        if s.get("type") == "clone_grid":              # our own comic page of real, whitelisted face crops
            rt["clone_grid"] += d
            for pn in s["panels"]:
                grid_panels += 1
                a = vidx.get(pn["asset_id"])
                if a is None or not ((gate(a) if gate else True) and a.get("domain") in OK_DOMAINS):
                    off += 1
                    grid_bad.append(pn["asset_id"])
                if wl is not None and pn["asset_id"] not in wl:
                    nonwl.append(f"{s['id']}:{pn['asset_id']}")
            continue
        if s.get("type") == "duo":                    # comic split of 2-3 real whitelisted frames: panels count as uses (spacing, caps, crops)
            rt["real"] += d
            for pn in s["panels"]:
                aid = pn["asset_id"]
                a = vidx.get(aid)
                if a is None or not ((gate(a) if gate else True) and a.get("domain") in OK_DOMAINS):
                    off += 1
                used.add(aid)
                uses[aid] = uses.get(aid, 0) + 1
                c = pn.get("crop") or {}
                ck = (aid, c.get("x"), c.get("y"), c.get("zoom"))
                crops[ck] = crops.get(ck, 0) + 1
                if wl is not None and aid not in wl:
                    nonwl.append(f"{s['id']}:{aid}")
                if aid in last:
                    pk, pt = last[aid]
                    ex_ = set(exempt_beats or ())       # the same exemptions as stills: both shots lock_exempt / in gap_exempt beats
                    both = ((s.get("lock_exempt") or s.get("beat_id") in ex_) and
                            (shots[pk].get("lock_exempt") or shots[pk].get("beat_id") in ex_))
                    if (k - pk < lock_shots or s["start"] - pt < min_gap) and pk != k and not both:
                        viol.append(dict(asset=aid, shot=s["id"], prev_shot_idx=pk, gap_shots=k - pk, gap_s=round(s["start"] - pt, 1)))
                last[aid] = (k, s["start"])
            continue
        if s.get("type") == "insert":                 # our own designed prop (never a "generic fallback"): exempt from the domain gate,
            rt["designed_insert"] += d                # but the real frame blurred behind it must still be a gate-approved vault asset
            inserts[s["insert"]["type"]] = round(inserts.get(s["insert"]["type"], 0.0) + d, 1)
            bg = vidx.get(s.get("bg_asset_id"))
            if bg is None:
                missing.append(s["id"])
            elif not ((gate(bg) if gate else True) and bg.get("domain") in OK_DOMAINS):
                off += 1
            if wl is not None and s.get("bg_asset_id") not in wl:
                nonwl.append(f"{s['id']}:{s.get('bg_asset_id')}")
            continue
        aid = s.get("asset_id")
        if not aid and not s.get("asset_path"):
            noasset += 1
            continue
        a = vidx.get(aid)
        if aid:
            used.add(aid)
            uses[aid] = uses.get(aid, 0) + 1
            c = s.get("crop") or {}
            ck = (aid, c.get("x"), c.get("y"), c.get("zoom"))
            crops[ck] = crops.get(ck, 0) + 1
            if wl is not None and aid not in wl:
                nonwl.append(f"{s['id']}:{aid}")
        if a is None:
            missing.append(s["id"])
            rt["unknown"] += d
        else:
            ok = gate(a) if gate else a.get("domain") in OK_DOMAINS
            if not ok or a.get("domain") not in OK_DOMAINS:
                off += 1
            rt["real" if a.get("source") in REAL_SOURCES else "generated"] += d
        if aid in last:
            pk, pt = last[aid]
            ex_ = set(exempt_beats or ())
            if (k - pk < lock_shots or s["start"] - pt < min_gap) and not ((s.get("lock_exempt") or s.get("beat_id") in ex_) and
                                                                           (shots[pk].get("lock_exempt") or shots[pk].get("beat_id") in ex_)):
                viol.append(dict(asset=aid, shot=s["id"], prev_shot_idx=pk, gap_shots=k - pk, gap_s=round(s["start"] - pt, 1)))
        last[aid] = (k, s["start"])
    tot = sum(s["end"] - s["start"] for s in shots) or 1
    lens = [s["end"] - s["start"] for s in shots]
    first = [s["end"] - s["start"] for s in shots if s["start"] < 30]
    return dict(
        off_domain_assets=off, shots_without_asset=noasset, shots_with_asset_missing_from_vault=missing,
        runtime_share={k: round(v / tot, 4) for k, v in rt.items()},
        unique_assets=len(used), anti_repetition_violations=len(viol), anti_repetition_detail=viol[:20],
        max_shot_s=round(max(lens), 3), avg_cut_s=round(sum(lens) / len(lens), 3),
        avg_cut_first30s=round(sum(first) / len(first), 3) if first else None,
        shots=len(shots), cards=sum(1 for s in shots if s.get("type") == "card"), gate_module=bool(gate),
        max_uses_of_one_asset=max(uses.values()) if uses else 0, assets_over_cap=sorted(k for k, v in uses.items() if v > (cap or 99)),
        repeated_crops=sum(1 for v in crops.values() if v > 1), non_whitelisted=nonwl, whitelist_checked=wl is not None,
        clone_grids=dict(shots=sum(1 for s in shots if s.get("type") == "clone_grid"), panels=grid_panels, share=round(rt["clone_grid"] / tot, 4),
                         off_domain_panels=grid_bad),
        designed_inserts=dict(shots=sum(1 for s in shots if s.get("type") == "insert"), share=round(rt["designed_insert"] / tot, 4), seconds_by_type=inserts,
                              provenance="designed_insert"))


# ------------------------------------------------------------------ audio / video analysis
def audio_metrics(path):
    out = {}
    r = sh(["ffmpeg", "-nostats", "-i", str(path), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"])
    e = r.stderr
    summ = e[e.rfind("Summary:"):] if "Summary:" in e else e
    g = lambda pat: (re.findall(pat, summ) or [None])[-1]
    I, LRA, TP = g(r"I:\s+(-?[\d.]+) LUFS"), g(r"LRA:\s+(-?[\d.]+) LU"), g(r"Peak:\s+(-?[\d.inf]+) dBFS")
    out["integrated_lufs"] = float(I) if I else None
    out["lra"] = float(LRA) if LRA else None
    out["true_peak_dbtp"] = float(TP) if TP and TP not in ("-inf",) else None
    r = sh(["ffmpeg", "-nostats", "-i", str(path), "-map", "0:a:0", "-af", "silencedetect=noise=-45dB:d=2.0", "-f", "null", "-"])
    starts = re.findall(r"silence_start: (-?[\d.]+)", r.stderr)
    durs = re.findall(r"silence_duration: ([\d.]+)", r.stderr)
    out["silences"] = [dict(start=float(a), dur=float(b)) for a, b in zip(starts, durs)]
    r = sh(["ffmpeg", "-nostats", "-i", str(path), "-map", "0:a:0", "-af", "astats=metadata=0", "-f", "null", "-"])
    ov = r.stderr[r.stderr.rfind("Overall"):]
    m = re.search(r"Peak level dB:\s+(-?[\d.]+|-inf)", ov)
    out["peak_db"] = float(m.group(1)) if m and m.group(1) != "-inf" else None
    return out


def video_metrics(path):
    r = sh(["ffmpeg", "-nostats", "-i", str(path), "-an", "-vf",
            "blackdetect=d=0.4:pix_th=0.06,freezedetect=n=-60dB:d=0.7", "-f", "null", "-"])
    e = r.stderr
    black = [dict(start=float(a), end=float(b), dur=float(c)) for a, b, c in
             re.findall(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)", e)]
    fs = re.findall(r"freeze_start: ([\d.]+)", e)
    fd = re.findall(r"freeze_duration: ([\d.]+)", e)
    freezes = [dict(start=float(a), dur=float(b)) for a, b in zip(fs, fd)]
    if len(fs) > len(fd):                       # freeze that runs to the end
        freezes += [dict(start=float(a), dur=None) for a in fs[len(fd):]]
    return dict(black=black, freezes=freezes)


SB_ZONE = (0, 0, 960 * 360 // 1920, 540 * 170 // 1080)        # scoreboard badge corner at the 960x540 analysis size (x0, y0, x1, y1)


def sharpness(path, shots, duration, mask_scoreboard=False):
    """Laplacian variance of 1 fps samples at 960x540, aggregated per shot (median).  `mask_scoreboard`: the badge corner is blanked first
    (a crisp plate must not make a soft shot look sharp)."""
    import cv2
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", "fps=1,scale=960:540,format=gray", "-f", "rawvideo", "-"]
    p = subprocess.run(cmd, capture_output=True)
    n = len(p.stdout) // (960 * 540)
    vals = []
    for k in range(n):
        f = np.frombuffer(p.stdout, np.uint8, 960 * 540, k * 960 * 540).reshape(540, 960)
        if mask_scoreboard:
            f = f.copy()
            f[SB_ZONE[1]:SB_ZONE[3], SB_ZONE[0]:SB_ZONE[2]] = int(f.mean())
        vals.append(float(cv2.Laplacian(f, cv2.CV_64F).var()))
    per = {}
    for s in shots:
        if s.get("type") == "card":
            continue
        ts = [t for t in range(n) if s["start"] <= t + 0.5 < s["end"]]
        if not ts:
            ts = [min(n - 1, int((s["start"] + s["end"]) / 2))]
        per[s["id"]] = float(np.median([vals[t] for t in ts]))
    med = float(np.median(list(per.values()))) if per else 0
    blurry = [k for k, v in per.items() if v < 0.25 * med]
    return dict(median_lapvar=round(med, 1), blurry_shots=blurry, per_shot={k: round(v, 1) for k, v in per.items()})


# ------------------------------------------------------------------ scoreboard
def scoreboard_ticks(path, spec, duration):
    """Counter ticks found in the real MP4 vs expected from the edit.  The badge corner (0,0,360x170 at 1080p) is sampled at 10 fps; a tick
    is the burst of change (rolling drums, pop, sparks) in the 1.4 s after an event.  Returns dict(expected, found, missing, events, ...)."""
    from .scoreboard import Timeline
    tl = Timeline(spec)
    ev = tl.events
    out = dict(present=True, start_years=tl.start, expected=len(ev), found=0, missing=[], events=[dict(t=e["t"], years=e["years"], kind=e["kind"]) for e in ev])
    if not ev:
        return out
    w, h = 360, 170
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf", f"fps=10,crop={w}:{h}:0:0,scale=180:85,format=gray", "-f", "rawvideo", "-"]
    p = subprocess.run(cmd, capture_output=True)
    sz = 180 * 85
    n = len(p.stdout) // sz
    if n < 3:
        out.update(note="video too short to analyse")
        return out
    fr = np.frombuffer(p.stdout, np.uint8, n * sz).reshape(n, 85, 180).astype(np.float32)
    diff = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))            # diff[k] = change between samples k and k+1 (time (k+1)/10)
    base = float(np.median(diff)) + 1e-3
    thr = max(2.2, 5.0 * base)
    for e in ev:
        a, b = int(max(0, e["t"] * 10 - 1)), int(min(len(diff), (e["t"] + 1.4) * 10 + 1))
        peak = float(diff[a:b].max()) if b > a else 0.0
        e["peak"] = round(peak, 2)
        if peak >= thr:
            out["found"] += 1
        else:
            out["missing"].append(dict(t=e["t"], years=e["years"], peak=round(peak, 2)))
    out.update(threshold=round(thr, 2), baseline=round(base, 3))
    return out


def edge_luma(path, t):
    """Mean luma (0-255) of the frame at time t (clamped), 64x36 gray."""
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", str(path), "-frames:v", "1", "-an", "-vf", "scale=64:36,format=gray", "-f", "rawvideo", "-"]
    p = subprocess.run(cmd, capture_output=True)
    return float(np.frombuffer(p.stdout, np.uint8).mean()) if p.stdout else 0.0


# ------------------------------------------------------------------ audio cast (Fish Audio)
QA_MAX_VOICES = 8          # the cast gate asks for min(QA_MAX_VOICES, distinct cast voices of the roles that speak)


def cast_expectation(pid, roles) -> dict:
    """role -> the Fish voice id the franchise cast config gives it (resolved as the audio engine does: CHILD roles, the
    franchise role fallback, DEFAULT); {} when the cast config cannot be read."""
    from . import audio_profile as AP, voicecast as VC
    try:
        fr = franchise_mod.load(franchise_mod.id_for_project(pid))
        cast = json.loads((ROOT / fr.get("cast_config", "")).read_text()).get("cast", {})
    except (OSError, ValueError, KeyError, TypeError):
        return {}
    usable = {k: v for k, v in cast.items() if isinstance(v, dict) and v.get("_id")}
    fb = AP.profile_for(fr.get("id")).get("role_fallback")
    out = {}
    for r in roles:
        role = VC.resolve_role(usable, r, None, fb)
        if role in usable:
            out[r] = usable[role]["_id"]
    return out


def audio_cast(pid):
    """Distinct Fish voice ids, per-voice line counts and cache/API usage from the voice report + audio timeline, and how the
    voices compare with the cast config (expected distinct voices, roles off their cast voice, fallbacks)."""
    vr = load_json(ROOT / f"build/copycat/{pid}/audio/voice_report.json")
    tl = load_json(ROOT / f"copycat/projects/{pid}/episode1_timeline_audio.json")
    if not vr:
        return dict(available=False)
    counts = vr.get("per_voice_line_counts") or {}
    ids = sorted({k.split(":", 1)[1] for k in counts if ":" in k} | set(vr.get("voice_ids") or []))
    used = {}
    for k in counts:
        if ":" in k:
            r, v = k.split(":", 1)
            used.setdefault(r, set()).add(v)
    expect = cast_expectation(pid, sorted(used))
    off_cast = sorted(r for r, vs in used.items() if r not in expect or vs != {expect[r]})
    required = min(QA_MAX_VOICES, len(set(expect.values()))) if expect else QA_MAX_VOICES
    return dict(available=True, engine=vr.get("engine"), model=vr.get("model"), distinct_voice_ids=len(ids),
                cast_distinct_voices=len(set(expect.values())), required_voices=required, off_cast_roles=off_cast,
                fallbacks=len(vr.get("fallbacks") or []),
                reported_distinct=vr.get("distinct_voice_ids"), per_voice_line_counts=counts,
                lines=sum(counts.values()), cache_hits=vr.get("cache_hits"), api_calls=vr.get("api_calls"),
                retries=vr.get("retries"), flagged_clips=len(vr.get("flagged_clips") or []),
                timeline_beats=len((tl or {}).get("beats") or []), timeline_engine=(tl or {}).get("engine"))


# ------------------------------------------------------------------ contact sheet
def pick_frames(edit, n=32):
    """n (time, shot) picks: hero moments first (first frame, every chapter card, every CANON stamp at its impact, two clone
    grids mid-pop, two paper inserts, the last shot), then evenly spread shots to fill the sheet."""
    shots = edit["shots"]
    fps = edit.get("fps", 30)
    cards = [s for s in shots if s.get("type") == "card"]
    content = [s for s in shots if s.get("type") != "card"]
    picks = []                                           # (time, shot)

    def add(t, s):
        if len(picks) < n and all(abs(t - u) > 0.4 for u, _ in picks):
            picks.append((t, s))
    if content:
        add(1.0, next((s for s in shots if s["start"] <= 1.0 < s["end"]), shots[0]))
    for c in cards:
        add(c["start"] + 0.62 * (c["end"] - c["start"]), c)
    for s in shots:                                      # stamps: a moment after the thunk
        st = s.get("stamp")
        if st:
            t = float(st.get("time") or s["start"]) + 0.35
            add(min(t, s["end"] - 0.05), s)
    sb = edit.get("scoreboard")
    if sb:                                               # scoreboard ticks: a moment into the roll; the 1,000 moment at its landing + hold
        from .scoreboard import Timeline, MOMENT_ROLL
        for e in Timeline(sb).events:
            if e["kind"] == "moment":
                add(e["t"] + MOMENT_ROLL + 0.9, next((q for q in shots if q["start"] <= e["t"] + MOMENT_ROLL + 0.9 < q["end"]), shots[-1]))
            elif e["kind"] in ("tick", "flip"):          # a flip: just after its new face lands
                dt = 0.5 if e["kind"] == "tick" else 0.75
                add(e["t"] + dt, next((q for q in shots if q["start"] <= e["t"] + dt < q["end"]), shots[-1]))
    for kind, count in (("clone_grid", 2), ("insert", 2), ("duo", 2)):
        pool = [s for s in content if s.get("type") == kind and s["end"] - s["start"] > 2.0]
        for j in range(count):
            if pool:
                s = pool[int((j + 0.5) * len(pool) / count)]
                add(s["start"] + (0.45 if kind == "clone_grid" else 0.8 if kind == "insert" else 0.75) * (s["end"] - s["start"]), s)
    last = content[-1] if content else None
    if last:
        add((last["start"] + last["end"]) / 2, last)
    rest = n - len(picks)
    pool = [s for s in content if s is not last]
    if pool and rest > 0:
        idx = np.linspace(0, len(pool) - 1, rest + 6).round().astype(int)
        for i in idx:
            s = pool[int(i)]
            if all(s is not q for _, q in picks):                 # one look per shot while there are still shots to show
                add((s["start"] + s["end"]) / 2, s)
    if len(picks) < n:                                   # short programme: extra looks at the longest shots
        for s in sorted(content, key=lambda s: s["start"] - s["end"]):
            add(s["start"] + 0.2 * (s["end"] - s["start"]), s)
    picks.sort(key=lambda x: x[0])
    return picks[:n]


def contact_sheet(video, edit, outdir, sheet_path, n=32, cols=8):                # 32 frames (4 rows of 8) per ~17-minute segment
    outdir.mkdir(parents=True, exist_ok=True)
    picks = pick_frames(edit, n)
    tiles = []
    for k, (t, s) in enumerate(picks):
        fp = outdir / f"{k:02d}_{s['id']}_{t:07.2f}.png"
        sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", str(fp)])
        tiles.append((fp, t, s))
    tw, th = 480, 270
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (tw * cols, th * rows), (10, 10, 12))
    f = font("nunito-bold", 17)
    for k, (fp, t, s) in enumerate(tiles):
        try:
            im = Image.open(fp).convert("RGB").resize((tw, th), Image.LANCZOS)
        except Exception:
            continue
        d = ImageDraw.Draw(im)
        tag = {"card": "CARD", "insert": "INSERT", "clone_grid": "GRID", "duo": "DUO"}.get(s.get("type"), "") + ("  STAMP" if s.get("stamp") else "")
        if any(e["t"] <= t < e["t"] + 2.2 for e in (edit.get("scoreboard") or {}).get("events", [])):
            tag += "  TICK"
        label = f"{int(t // 60):02d}:{t % 60:05.2f}  {s['id']}  {tag}".rstrip()
        d.rectangle([0, 0, 8 + d.textlength(label, font=f) + 8, 26], fill=(0, 0, 0))
        d.text((8, 2), label, font=f, fill=(255, 255, 255))
        sheet.paste(im, ((k % cols) * tw, (k // cols) * th))
    sheet.save(sheet_path)
    return [dict(shot=s["id"], t=round(t, 2), file=str(fp.relative_to(ROOT))) for fp, t, s in tiles]


# ------------------------------------------------------------------ main
def run(pid, video=None, edit_path=None, vault_path=None):
    edit_p = Path(edit_path) if edit_path else next(
        (p for p in (ROOT / f"copycat/projects/{pid}/edit.json", ROOT / f"build/copycat/{pid}/edit.json") if p.exists()))
    edit = json.load(open(edit_p))
    fr_id = franchise_mod.id_for_project(pid)
    vault_p = Path(vault_path) if vault_path else next(
        (p for p in (ROOT / franchise_mod.load(fr_id)["vault_dir"] / "vault.json", ROOT / f"build/copycat/{pid}/vault.json") if p.exists()), None)
    vault = load_json(vault_p) if vault_p else None
    video = Path(video) if video else ROOT / f"releases/copycat/{pid}/master.mp4"
    rel = ROOT / f"releases/copycat/{pid}"
    rel.mkdir(parents=True, exist_ok=True)
    info = probe(video)
    vs = next(s for s in info["streams"] if s["codec_type"] == "video")
    as_ = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    num, den = (vs.get("r_frame_rate") or "0/1").split("/")
    fps = float(num) / float(den or 1)
    vdur = float(vs.get("duration") or info["format"]["duration"])
    adur = float(as_.get("duration") or info["format"]["duration"]) if as_ else None
    wl_p = ROOT / f"copycat/projects/{pid}/whitelist.json"
    wl = {k for k in (load_json(wl_p) or {}) if not k.startswith("_")} if wl_p.exists() else None
    ovr = load_json(ROOT / f"copycat/projects/{pid}/shot_overrides.json") or {}
    cfgq = ovr.get("_config", {}) if wl is not None else {}
    cap = int((cfgq.get("wl") or {}).get("reuse_cap", 4)) if wl is not None else None
    rep = dict(project=pid, video=str(video),
               provenance=provenance(edit, vault, fr_id, wl, int(cfgq.get("lock_shots") or 8), cap, float(cfgq.get("lock_seconds", 45)) if wl is not None else 45.0,
                                 gap_exempt_beats(pid, cfgq)),
               vault_found=bool(vault))
    rep["format"] = dict(width=vs["width"], height=vs["height"], fps=fps, codec=vs["codec_name"], pix_fmt=vs["pix_fmt"],
                         video_dur=vdur, audio_dur=adur, audio_codec=as_ and as_["codec_name"])
    sbspec = edit.get("scoreboard")
    # the measurement passes are independent ffmpeg decodes of the same file: run them side by side (same results, ~1/3 the wall time)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as ex:
        f_audio = ex.submit(audio_metrics, video) if as_ else None
        f_video = ex.submit(video_metrics, video)
        f_sharp = ex.submit(sharpness, video, edit["shots"], vdur, bool(sbspec))
        f_sb = ex.submit(scoreboard_ticks, video, sbspec, vdur) if sbspec else None
        rep["audio"] = f_audio.result() if f_audio else {}
        rep["video"] = f_video.result()
        rep["audio_cast"] = audio_cast(pid)
        rep["sharpness"] = f_sharp.result()
        rep["scoreboard"] = f_sb.result() if f_sb else dict(present=False)
    if edit.get("fade") is not None:                 # long-form segment: it must join its neighbours without a dip to black
        fd = edit["fade"]
        rep["edges"] = dict(first_luma=round(edge_luma(video, 0.04), 1), last_luma=round(edge_luma(video, vdur - 0.08), 1),
                            fade_in_s=fd.get("in"), fade_out_s=fd.get("out"))
    rep["contact_sheet_frames"] = contact_sheet(video, edit, ROOT / f"build/copycat/{pid}/qa/frames", rel / "qa_contact_sheet.png")

    P, A, V = rep["provenance"], rep["audio"], rep["video"]
    F = rep["format"]
    gates = []

    def gate(name, ok, val, hard=True):
        gates.append(dict(name=name, ok=bool(ok), value=val, hard=hard))

    gate("off-domain assets == 0", P["off_domain_assets"] == 0, P["off_domain_assets"])
    gate("non-card shots without asset == 0", P["shots_without_asset"] == 0, P["shots_without_asset"])
    gate("all shot assets resolve in vault", not P["shots_with_asset_missing_from_vault"],
         P["shots_with_asset_missing_from_vault"][:8])
    gate("anti-repetition (45 s between uses of one asset)", P["anti_repetition_violations"] == 0, P["anti_repetition_violations"])
    if P["whitelist_checked"]:
        gate("0 non-whitelisted stills / panels / insert backdrops", not P["non_whitelisted"], P["non_whitelisted"][:8])
        gate("no real asset used more than 4x as a single frame", not P["assets_over_cap"], f"max {P['max_uses_of_one_asset']}")
        gate("never the same crop twice", P["repeated_crops"] == 0, P["repeated_crops"])
    gate("0 off-franchise assets", P["off_domain_assets"] == 0, P["off_domain_assets"])
    gate("provenance split (info): real stills / inserts / grids / cards", True,
         {k: v for k, v in P["runtime_share"].items() if v}, hard=False)
    gate("format 1920x1080 30fps h264 yuv420p",
         (F["width"], F["height"], round(F["fps"]), F["codec"], F["pix_fmt"]) == (1920, 1080, 30, "h264", "yuv420p"),
         f"{F['width']}x{F['height']} {F['fps']:.2f} {F['codec']} {F['pix_fmt']}")
    if adur is not None:
        gate("A/V duration diff <= 0.05 s", abs(vdur - adur) <= 0.05, round(abs(vdur - adur), 3))
        gate("integrated loudness -14 +-1 LUFS", A["integrated_lufs"] is not None and abs(A["integrated_lufs"] + 14) <= 1, A["integrated_lufs"])
        gate("true peak < -1.0 dBTP", A["true_peak_dbtp"] is not None and A["true_peak_dbtp"] < -1.0, A["true_peak_dbtp"])
        gate("no silence >= 2.0 s @ -45 dB", not A["silences"], len(A["silences"]))
        gate("no 0 dBFS clipping", A["peak_db"] is not None and A["peak_db"] < -0.1, A["peak_db"])
    else:
        gate("audio stream present", False, None)
    AC = rep["audio_cast"]
    # every role on its cast voice, no fallback voice, and as many distinct voices as the cast gives the speaking roles (at most
    # QA_MAX_VOICES): a script whose roles share a voice by design (a clone speaking in Naruto's voice) is not a failure
    gate(f"audio cast: distinct Fish voices >= min({QA_MAX_VOICES}, cast), every role on its cast voice, 0 fallbacks",
         bool(AC.get("available")) and AC["distinct_voice_ids"] >= AC["required_voices"] and not AC["off_cast_roles"]
         and AC["fallbacks"] == 0,
         f"{AC.get('distinct_voice_ids')} / {AC.get('required_voices')} required; off-cast {AC.get('off_cast_roles')}; "
         f"fallbacks {AC.get('fallbacks')}" if AC.get("available") else None)
    badblack = [b for b in V["black"] if b["dur"] >= 0.6]
    gate("no black >= 0.6 s", not badblack, len(badblack))
    gate("no frozen video >= 0.7 s", not V["freezes"], len(V["freezes"]))
    gate("blurry shots (info)", not rep["sharpness"]["blurry_shots"], rep["sharpness"]["blurry_shots"], hard=False)
    SB = rep["scoreboard"]
    if SB.get("present"):
        gate("scoreboard ticks found == expected", SB["found"] == SB["expected"], f"{SB['found']} / {SB['expected']}"
             + (f" missing {[m['years'] for m in SB['missing']]}" if SB["missing"] else ""))
    if "edges" in rep:
        E_ = rep["edges"]
        if not E_["fade_out_s"]:
            gate("last frame is not a fade-to-black (join)", E_["last_luma"] > 8.0, E_["last_luma"], hard=False)
        if not E_["fade_in_s"]:
            gate("first frame is not a fade-from-black (join)", E_["first_luma"] > 12.0, E_["first_luma"], hard=False)
    gate("max shot length <= 12 s (info)", P["max_shot_s"] <= 12, P["max_shot_s"], hard=False)
    rep["gates"] = gates
    rep["pass"] = all(g["ok"] for g in gates if g["hard"])
    json.dump(rep, open(rel / "qa_report.json", "w"), indent=1)
    print(f"{'GATE':44} {'RESULT':6} VALUE")
    for g in gates:
        st = "PASS" if g["ok"] else ("FAIL" if g["hard"] else "WARN")
        print(f"{g['name']:44} {st:6} {g['value']}")
    if AC.get("available"):
        print(f"\nAUDIO CAST ({AC['engine']} {AC['model']}): {AC['distinct_voice_ids']} distinct voices, {AC['lines']} lines "
              f"| cache hits {AC['cache_hits']} / API calls {AC['api_calls']} (retries {AC['retries']}, flagged clips {AC['flagged_clips']})")
        for k, n in sorted(AC["per_voice_line_counts"].items(), key=lambda kv: -kv[1]):
            print(f"  {k.split(':')[0]:14} {n:3d} lines  {k.split(':')[-1][:8]}")
    if SB.get("present"):
        print(f"SCOREBOARD: ticks found {SB['found']} / expected {SB['expected']} (start {SB['start_years']})")
    print(f"avg cut {P['avg_cut_s']}s (first 30 s: {P['avg_cut_first30s']}s) | unique assets {P['unique_assets']} | "
          f"shots {P['shots']} (cards {P['cards']}) | report -> {rel / 'qa_report.json'}")
    print("OVERALL:", "PASS" if rep["pass"] else "FAIL")
    return rep


def plan(pid, edit_path=None, vault_path=None):
    """`--plan`: the picture-plan gates of the QA (provenance, whitelist, repetition, crops, insert types, timing) on the edit alone -
    no video needed, nothing written under releases/.  Uses an in-memory mapper dry run when the project has no edit.json yet."""
    from . import inserts as I
    try:
        edit_p = Path(edit_path) if edit_path else next(p for p in (ROOT / f"copycat/projects/{pid}/edit.json", ROOT / f"build/copycat/{pid}/edit.json") if p.exists())
        edit, src = json.load(open(edit_p)), str(edit_p)
    except StopIteration:
        from . import mapper
        edit, src = mapper.run(pid, False, write=False)[0], "mapper dry run (in memory)"
    fr_id = franchise_mod.id_for_project(pid)
    vault_p = Path(vault_path) if vault_path else next(
        (p for p in (ROOT / franchise_mod.load(fr_id)["vault_dir"] / "vault.json", ROOT / f"build/copycat/{pid}/vault.json") if p.exists()), None)
    vault = load_json(vault_p) if vault_p else None
    wl_p = ROOT / f"copycat/projects/{pid}/whitelist.json"
    wl = {k for k in (load_json(wl_p) or {}) if not k.startswith("_")} if wl_p.exists() else None
    ovr = load_json(ROOT / f"copycat/projects/{pid}/shot_overrides.json") or {}
    cfgq = ovr.get("_config", {}) if wl is not None else {}
    cap = int((cfgq.get("wl") or {}).get("reuse_cap", 4)) if wl is not None else None
    P = provenance(edit, vault, fr_id, wl, int(cfgq.get("lock_shots") or 8), cap, float(cfgq.get("lock_seconds", 45)) if wl is not None else 45.0,
                                 gap_exempt_beats(pid, cfgq))
    gates = []

    def gate(name, ok, val, hard=True):
        gates.append(dict(name=name, ok=bool(ok), value=val, hard=hard))
    gate("off-domain assets == 0", P["off_domain_assets"] == 0, P["off_domain_assets"])
    gate("non-card shots without asset == 0", P["shots_without_asset"] == 0, P["shots_without_asset"])
    gate("all shot assets resolve in vault", not P["shots_with_asset_missing_from_vault"], P["shots_with_asset_missing_from_vault"][:8])
    gate("anti-repetition", P["anti_repetition_violations"] == 0, P["anti_repetition_violations"])
    if P["whitelist_checked"]:
        gate("0 non-whitelisted stills / panels / insert backdrops", not P["non_whitelisted"], P["non_whitelisted"][:8])
        gate("no real asset used more than the reuse cap", not P["assets_over_cap"], f"max {P['max_uses_of_one_asset']}")
        gate("never the same crop twice", P["repeated_crops"] == 0, P["repeated_crops"])
    bad = []
    for s_ in edit["shots"]:
        if s_.get("type") == "insert":
            try:
                I.builder_for(s_["insert"]["type"])
            except Exception:                                  # noqa: BLE001
                bad.append(f"{s_['id']}:{s_['insert']['type']}")
    gate("all insert types known", not bad, bad[:8])
    tp = ROOT / f"build/copycat/{pid}/audio/timing.json"
    if tp.exists():
        td = json.load(open(tp))["duration"]
        gate("edit duration == audio timing duration (+-0.05 s)", abs(td - edit["duration"]) <= 0.05, round(edit["duration"] - td, 3))
    gate("max shot length <= 12 s (info)", P["max_shot_s"] <= 12, P["max_shot_s"], hard=False)
    gate("provenance split (info)", True, {k: v for k, v in P["runtime_share"].items() if v}, hard=False)
    print(f"[qa_verify --plan] {pid}: edit from {src}")
    for g in gates:
        print(f"{g['name']:56} {'PASS' if g['ok'] else ('FAIL' if g['hard'] else 'WARN'):6} {g['value']}")
    ok = all(g["ok"] for g in gates if g["hard"])
    print("PLAN OVERALL:", "PASS" if ok else "FAIL", f"| avg cut {P['avg_cut_s']}s | shots {P['shots']} (cards {P['cards']})")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.qa_verify")
    ap.add_argument("project_id")
    ap.add_argument("--video")
    ap.add_argument("--edit")
    ap.add_argument("--vault")
    ap.add_argument("--plan", action="store_true", help="picture-plan gates on the edit only (no video, nothing written)")
    a = ap.parse_args(argv)
    if a.plan:
        return 0 if plan(a.project_id, a.edit, a.vault) else 1
    rep = run(a.project_id, a.video, a.edit, a.vault)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
