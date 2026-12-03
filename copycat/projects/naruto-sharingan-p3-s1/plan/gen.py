"""Writes copycat/projects/<id>/shot_overrides.json from cfg_base.json + plan_<sN>.py (the picture plan), as Part 2's gen_s1.py did.

    python copycat/projects/<id>/plan/gen.py

plan_<sN>.py (sN = the folder's segment, e.g. plan_s1.py) is executed with these helpers in scope:
  C (the _config dict), W_ (C["wl"]), OV (shot overrides), cn(b012=2, ...), grid(g("g6", "b049..b050"), ...), g(k, b, f=None),
  pin(key, asset, (cx, cy, zoom) | None, grade="-", layout=None, **kw), duo(key, variant, a, b, c=None, big=0, react=0.4, **kw)
Crops are window CENTRES in source fractions (crops.py converts them).  Without a plan file the output is cfg_base.json as is.
"""
import json
import re
from pathlib import Path

from crops import Crops

PLAN = Path(__file__).resolve().parent
P = PLAN.parent                                    # copycat/projects/<id>
SEG = re.search(r"-(s\d+)$", P.name).group(1)
cfg = json.load(open(PLAN / "cfg_base.json"))
C = cfg["_config"]
W_ = C.setdefault("wl", {})
C.setdefault("cut_n", {})
C.setdefault("grid_plan", [])
OV = {}
CR = Crops(P / "whitelist.json") if (P / "whitelist.json").exists() else None


def cn(**kw):
    for k, v in kw.items():
        C["cut_n"][k] = v


def grid(*cuts):
    C["grid_plan"].append({"cuts": list(cuts)})


def g(k, b, f=None):
    d = {"k": k, "b": b}
    if f:
        d["f"] = f
    return d


def pin(key, a, c=None, grade="-", layout=None, **kw):
    assert CR is not None and a in CR, (key, a)
    d = {"asset_id": a}
    if c:
        d["crop"] = CR.crop(a, c)
        d["layout"] = layout or "fill_force"
    elif layout:
        d["layout"] = layout
    if grade != "-":
        d["grade"] = grade
    d.update(kw)
    OV[key] = d


def duo(key, variant, a, b, c=None, big=0, react=0.4, **kw):
    """a / b / c = (asset, (cx, cy, zoom), SPEAKER|None[, grade]) - centre semantics (duo.py)."""
    def P_(t):
        assert CR is not None and t[0] in CR, (key, t[0])
        d = {"asset_id": t[0], "crop": {"x": t[1][0], "y": t[1][1], "zoom": t[1][2]}}
        if t[2]:
            d["speaker"] = t[2]
        if len(t) > 3 and t[3]:
            d["grade"] = t[3]
        return d
    d = {"variant": variant, "big": big, "react": react}
    d.update(kw)
    d["a"] = P_(a)
    d["b"] = P_(b)
    if c:
        d["c"] = P_(c)
    OV[key] = {"duo": d}


plan_file = PLAN / f"plan_{SEG}.py"
if plan_file.exists():
    exec(plan_file.read_text())
    order = [b["id"] for ch in json.load(open(P / "script.json"))["chapters"] for b in ch["beats"]]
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
json.dump(out, open(P / "shot_overrides.json", "w"), indent=1)
print(len(OV), "overrides,", len(C["grid_plan"]), "grid runs")
