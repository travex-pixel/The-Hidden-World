"""Generates copycat/projects/naruto-1000y-p2-s2/shot_overrides.json (picture plan source). Run: python gen_s2.py
Pins take the SUBJECT centre (u, v as source fractions) and a zoom; still() converts it to the mapper's crop / focus
(pan fractions of the free range), duo panels take the centre directly (duo.py lands it in the panel's middle)."""
import json, copy
from pathlib import Path
PROJ = Path(__file__).resolve().parent.parent
ROOT = PROJ.parents[2]
HERE = Path(__file__).resolve().parent
V = {x["id"]: x for x in json.loads((ROOT / "assets/cache/naruto/vault.json").read_text())["assets"]}
cfg = json.loads((HERE / "cfg_base.json").read_text())
C = cfg["_config"]
N, L = "night", "interior_lamp"

C.update({"avg_shot_s": 4.6, "max_shot": 9.5, "cold_avg": 4.4, "lock_seconds": 15, "lock_shots": 3,
          "avg_by_chapter": {"ch1": 4.4, "ch2": 4.2, "ch3": 4.6, "ch4": 4.4}})
W = C["wl"]
W.update({"reuse_cap": 5, "min_gap_s": 15, "grid_faces": "auto"})
W["speaker_fallback"] = {}
W["extra_who"] = ["tsunade", "shizune", "tonton", "manda", "gamabunta", "katsuyu", "obito", "rin", "itachi", "kabuto", "orochimaru", "jiraiya"]
W["speaker_who"] = {"TSUNADE": ["tsunade"], "CLONE": ["naruto", "naruto_clones"]}
W["mention"] = {"tsunade": r"\b(tsunade|slug princess)\b", "shizune": r"\bshizune\b", "tonton": r"\btonton\b",
                "manda": r"\bmanda\b", "gamabunta": r"\bgamabunta\b", "katsuyu": r"\bkatsuyu\b"}
ROAD = ["road_day", "training_ground", "neutral_portrait", "object", "establishing", "parents_flashback", "seal_mindscape"]
W["chapters"] = {
    "ch1": {"scenes": ROAD + ["campfire_night"], "time": "day",
            "who": ["naruto", "naruto_clones", "jiraiya", "kurama", "minato"], "graded_scenes": ["neutral_portrait", "object", "road_day"]},
    "ch2": {"scenes": ["tanzaku_town", "bar_interior", "castle_ruins", "summons", "neutral_portrait", "object", "road_day", "parents_flashback"],
            "time": "day", "who": ["naruto", "naruto_clones", "jiraiya", "tsunade", "shizune", "tonton", "orochimaru", "kabuto", "kurama",
                                   "minato", "manda", "gamabunta", "katsuyu"], "graded_scenes": ["neutral_portrait", "object", "castle_ruins"]},
    "ch3": {"scenes": ["hospital", "neutral_portrait", "object", "establishing", "gate", "parents_flashback"], "time": "interior",
            "who": ["naruto", "tsunade", "jiraiya", "hiruzen", "kakashi", "sakura", "sasuke", "itachi", "minato", "obito", "rin"]},
    "ch4": {"scenes": ["village_night", "training_ground", "neutral_portrait", "object", "seal_mindscape", "gate", "hideout"], "time": "night",
            "who": ["naruto", "naruto_clones", "sasuke", "orochimaru", "kabuto", "kurama", "itachi", "jiraiya"],
            "graded_scenes": ["neutral_portrait", "object", "training_ground", "gate"]},
}
W["beats"] = {"b006..b014": {"time": "night"}, "b020..b024": {"time": "interior"}, "b025..b026": {"time": "night"},
              "b027..b030": {"time": "interior"}, "b041": {"time": "night"}, "b076..b119": {"time": "night"},
              "b146": {"time": "night"}, "b188..b191": {"time": "day"}, "b195..b197": {"time": "lamp"}}
W["frame_only"] = {"nr_" + i: ["b197"] for i in "2210 0913 0447 1547 0214 0892 0952 0550 1185 0073 0346 2556 1718 0402 0464 1380".split()}   # not clone-grid material (pinned stills only)
W.pop("windows", None)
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
    if abs(centre(0.0) - centre(1.0)) < 1e-6:       # no free range on this axis: aim the camera move at the subject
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


def P(key, i, u=0.5, v=0.45, z=1.0, grade="-", **kw):
    aid = "nr_" + i
    d = {"asset_id": aid, "crop": still(aid, u, v, z), "layout": "fill_force"}
    if grade != "-":
        d["grade"] = grade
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


exec((HERE / "plan_s2.py").read_text())

sc = json.loads((PROJ / "script.json").read_text())
order = [b["id"] for ch in sc["chapters"] for b in ch["beats"]]
for run in C["grid_plan"]:
    for e in run["cuts"]:
        a, _, z = e["b"].partition("..")
        i0 = order.index(a)
        i1 = order.index(z) if z else i0
        for bid in order[i0:i1 + 2]:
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
