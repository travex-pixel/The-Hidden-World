"""Generates copycat/projects/naruto-1000y-p2-s4/shot_overrides.json (picture plan source: plan_s4.py).  Run: python gen_s4.py
Pins take the SUBJECT centre (u, v as source fractions) and a zoom; still() converts it to the mapper's crop (pan fractions of
the free range); duo panels take the centre directly (duo.py lands it in the panel's middle).
After writing, every use of a frame (stills + duo panels) is checked against the timing: 20 s / 3 shots apart, cap 5, never the
same crop twice, near-duplicate frames 10 shots apart."""
import json
from pathlib import Path
PROJ = Path(__file__).resolve().parent.parent
ROOT = PROJ.parents[2]
HERE = Path(__file__).resolve().parent
V = {x["id"]: x for x in json.loads((ROOT / "assets/cache/naruto/vault.json").read_text())["assets"]}
cfg = json.loads((HERE / "cfg_base.json").read_text())
C = cfg["_config"]
N, L = "night", "interior_lamp"

C.update({"avg_shot_s": 4.4, "max_shot": 10.5, "cold_avg": 4.4, "lock_seconds": 20, "lock_shots": 3,
          "avg_by_chapter": {"ch1": 4.4, "ch2": 4.4, "ch3": 4.0, "ch4": 4.6}})
C["grid_faces"] = "auto"
W = C["wl"]
W.update({"reuse_cap": 5, "min_gap_s": 20, "grid_faces": "auto"})
W["speaker_fallback"] = {}
W["extra_who"] = ["tsunade", "deidara", "sasori", "chiyo", "ebizo", "pain", "konan", "temari", "sand_ninja", "ayame", "jiraiya",
                  "gaara", "kankuro", "minato"]
W["speaker_who"] = {"TSUNADE": ["tsunade"], "DEIDARA": ["deidara"], "SASORI": ["sasori"], "PAIN": ["pain"],
                    "CLONE": ["naruto", "naruto_clones"], "GAARA": ["gaara"], "JIRAIYA": ["jiraiya"]}
W["mention"] = {"tsunade": r"\btsunade\b", "deidara": r"\bdeidara\b", "sasori": r"\b(sasori|hiruko)\b", "chiyo": r"\bchiyo\b",
                "pain": r"\b(ringed eyes|rinnegan)\b", "kankuro": r"\bkankuro\b"}
W["no_grade_scenes"] = ["seal_mindscape", "parents_flashback", "uchiha_flashback", "rain_village", "sand_street"]
LEAF = ["village_day", "training_ground", "ichiraku", "hokage_office", "neutral_portrait", "object", "establishing", "memorial"]
SAND = ["sand_village", "desert", "sky_battle", "sand_street", "neutral_portrait", "object", "hospital"]
W["chapters"] = {
    "ch1": {"scenes": LEAF + ["seal_mindscape", "parents_flashback"], "time": "day",
            "who": ["naruto", "naruto_clones", "sakura", "sasuke", "kakashi", "tsunade", "jiraiya", "kurama", "minato", "villagers", "ayame"]},
    "ch2": {"scenes": SAND + LEAF + ["rain_village"], "time": "day",
            "who": ["naruto", "naruto_clones", "sakura", "sasuke", "kakashi", "hiruzen", "gaara", "deidara", "sasori", "kankuro",
                    "chiyo", "ebizo", "temari", "sand_ninja", "pain"]},
    "ch3": {"scenes": SAND + ["seal_mindscape", "village_night"], "time": "night",
            "who": ["naruto", "naruto_clones", "sakura", "sasuke", "kakashi", "gaara", "deidara", "sasori", "chiyo", "kurama"]},
    "ch4": {"scenes": SAND + LEAF + ["seal_mindscape", "village_night", "rain_village", "parents_flashback"], "time": "day",
            "who": ["naruto", "naruto_clones", "sakura", "sasuke", "kakashi", "hiruzen", "gaara", "chiyo", "ebizo", "tsunade", "jiraiya",
                    "kurama", "minato", "pain", "konan", "temari", "sand_ninja"]},
}
W["beats"] = {"b047..b049": {"time": "night"}, "b052..b054": {"time": "night"}, "b074..b077": {"time": "night"},
              "b084..b093": {"time": "night"}, "b156": {"time": "day"}, "b177..b191": {"time": "night"}}
# grid material: Sage frames only once he is in Sage Mode; the 10,000 hold frame stays out of the grids around it
SAGE = ["nr_2513", "nr_2506", "nr_2528", "nr_2516", "nr_2517", "nr_2514", "nr_1853"]
W["frame_only"] = {a: ["b133..b146"] for a in SAGE}
W["frame_only"]["nr_2534"] = ["b001..b110", "b130..b131", "b170..b194"]
W["frame_only"]["nr_2682"] = ["b049", "b180..b189"]
W["frame_only"]["nr_1183"] = ["b001..b075", "b129", "b181..b194"]
W["windows"] = {}
C["cut_n"] = {}
C["grid_plan"] = []
C["extra_inserts"] = {}
C["gap_exempt"] = []
OV = {}


def _axis(c, w0, z):
    """focus coordinate that puts the window centre on c (compositor.fill_window, camera at rest)."""
    w = w0 / z

    def centre(f):
        l0 = min(max(f - w0 / 2, 0.0), 1 - w0)
        p = (f - l0) / w0
        left = min(max(f - p * w, 0.0), 1 - w)
        return left + w / 2
    if abs(centre(0.0) - centre(1.0)) < 1e-6:
        return round(c, 3)
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if centre(mid) < c:
            lo = mid
        else:
            hi = mid
    return round((lo + hi) / 2, 3)


def still(aid, u, v, z):
    a = V[aid]
    sa, oa = a["width"] / a["height"], 16 / 9
    ww0, wh0 = (oa / sa, 1.0) if sa >= oa else (1.0, sa / oa)
    return {"x": _axis(u, ww0, z), "y": _axis(v, wh0, z), "zoom": z}


def cn(**kw):
    C["cut_n"].update(kw)


def grid(*cuts):
    C["grid_plan"].append({"cuts": list(cuts)})


def g(k, b, f=None):
    d = {"k": k, "b": b}
    if f:
        d["f"] = f
    return d


def P(key, i, u=0.5, v=0.45, z=1.0, grade=None, **kw):
    aid = "nr_" + i
    d = {"asset_id": aid, "crop": still(aid, u, v, z), "layout": "fill_force", "grade": grade}
    d.update(kw)
    OV[key] = d


def D(key, variant, a, b, c=None, big=0, react=0.4, **kw):
    def pan(t):
        i, u, v, z = t[0], t[1], t[2], t[3]
        d = {"asset_id": "nr_" + i, "crop": {"x": u, "y": v, "zoom": z}}
        if len(t) > 4 and t[4]:
            d["speaker"] = t[4]
        if len(t) > 5 and t[5]:
            d["grade"] = t[5]
        return d
    d = {"variant": variant, "big": big, "react": react}
    d.update(kw)
    d["a"], d["b"] = pan(a), pan(b)
    if c:
        d["c"] = pan(c)
    OV[key] = {"duo": d}


# power shortcuts
def flash(t=0.0, **k): return dict({"kind": "impact", "t": t, "hue": "white", "flash": 4}, **k)
def hit(t=0.0, **k): return dict({"kind": "impact", "t": t}, **k)
def gold(**k): return dict({"kind": "surge", "tone": "gold"}, **k)
def blue(**k): return dict({"kind": "surge", "tone": "blue"}, **k)
def seal(**k): return dict({"kind": "seal", "color": "gold"}, **k)
def mem(times, **k): return dict({"kind": "memory", "times": times}, **k)
def ras(at, **k): return dict({"kind": "rasengan", "src_at": at}, **k)
def eye(at, **k): return dict({"kind": "eye_open", "src_at": at}, **k)


exec((HERE / "plan_s4.py").read_text())

sc = json.loads((PROJ / "script.json").read_text())
order = [b["id"] for ch in sc["chapters"] for b in ch["beats"]]
for run in C["grid_plan"]:
    for e in run["cuts"]:
        a, _, z = e["b"].partition("..")
        i0 = order.index(a)
        i1 = order.index(z) if z else i0
        for bid in order[i0:i1 + 1]:
            C["cut_n"].setdefault(bid, 1)
for k in OV:
    b, _, i = k.partition("#")
    n = int(i.split(".")[0]) + 1
    if b not in C["cut_n"]:
        C["cut_n"][b] = 1
    if C["cut_n"][b] != 0 and C["cut_n"][b] < n:
        C["cut_n"][b] = n
out = dict(cfg)
out.update(OV)
(PROJ / "shot_overrides.json").write_text(json.dumps(out, indent=1))
print(len(OV), "overrides,", len(C["grid_plan"]), "grid runs,", sum(1 for v in OV.values() if "duo" in v), "duos,",
      sum(1 for v in OV.values() if v.get("power") or (v.get("duo") or {}).get("power")), "power")

# ---- self-check: approximate shot times from the timing (equal cuts per beat; duo absorbs; grids by fraction)
tm = json.loads((ROOT / "build/copycat" / PROJ.name / "audio/timing.json").read_text())
tb = tm["beats"]
st = {b["id"]: b["start"] for b in tb}
nxt = {b["id"]: (tb[i + 1]["start"] if i + 1 < len(tb) else tm["duration"]) for i, b in enumerate(tb)}
WL = json.loads((PROJ / "whitelist.json").read_text())
uses = {}
seq = []
for bid in order:
    n = C["cut_n"].get(bid, 1)
    if n == 0:
        continue
    for i in range(n):
        t0 = st[bid] + (nxt[bid] - st[bid]) * i / n
        k = f"{bid}#{i}"
        seq.append((t0, k))
for idx, (t0, k) in enumerate(seq):
    v = OV.get(k)
    if not v:
        continue
    items = [(v["asset_id"], v["crop"])] if "asset_id" in v else [(p["asset_id"], p["crop"]) for q, p in v["duo"].items() if q in "abc" and isinstance(p, dict)]
    for aid, c in items:
        if aid not in WL:
            print("NOT WHITELISTED", k, aid)
        uses.setdefault(aid, []).append((t0, idx, k, (c["x"], c["y"], c["zoom"])))
bad = 0
for aid, us in uses.items():
    if len(us) > 5:
        print("CAP", aid, len(us), [u[2] for u in us]); bad += 1
    for a_, b_ in zip(us, us[1:]):
        if b_[0] - a_[0] < 20.5 or b_[1] - a_[1] < 3:
            print("LOCK", aid, a_[2], b_[2], round(b_[0] - a_[0], 1)); bad += 1
    cs = [u[3] for u in us]
    for j, c in enumerate(cs):
        if any(abs(c[0] - o[0]) < 0.03 and abs(c[1] - o[1]) < 0.03 and abs(c[2] - o[2]) < 0.06 for o in cs[:j]):
            print("SAMECROP", aid, us[j][2]); bad += 1
hs = {a: int(V[a]["dhash"], 16) for a in uses if V[a].get("dhash")}
for a in hs:
    for b in hs:
        if a < b and bin(hs[a] ^ hs[b]).count("1") <= 10:
            for ua in uses[a]:
                for ub in uses[b]:
                    if abs(ua[1] - ub[1]) < 10:
                        print("NEAR", a, ua[2], b, ub[2]); bad += 1
print("self-check:", bad, "problems;", len(uses), "distinct frames;", len(seq), "approx shots")
