"""Generates ../shot_overrides.json (picture plan) from cfg_base.json + plan_s1.py (DSL: pin / duo / grid / cn / g)."""
import json
from pathlib import Path
P = Path(__file__).resolve().parent.parent
cfg = json.load(open(P / 'plan/cfg_base.json'))
C = cfg['_config']
C['avg_by_chapter'] = {"cold_open": 4.4, "ch1": 4.8, "ch2": 4.4, "ch3": 5.0, "ch4": 4.4}
C['cold_avg'] = 4.4
C['wl']['reuse_cap'] = 5
C['wl']['extra_who'] = ["shisui", "itachi", "danzo", "root", "anbu", "zabuza", "neji", "orochimaru"]
C['wl']['windows'] = {
 "kakashi": ["b001..b006", "b106", "b150..b202"], "sakura": ["b150..b197"], "team7": ["b150..b197"],
 "sasuke": ["b150..b197"], "mizuki": ["b038", "b049..b077"], "zabuza": ["b005"], "neji": ["b005"],
 "itachi": ["b008..b026"], "shisui": ["b010..b011"], "danzo": ["b010..b012", "b023"], "root": ["b010..b012"],
 "hiruzen": ["b021..b029", "b090..b123", "b140"], "iruka": ["b049..b089", "b139..b148"],
 "kurama": ["b006", "b015", "b019", "b198..b202"],
}
C['wl']['chapters'] = {
 "cold_open": {"scenes": ["training_ground", "village_day", "neutral_portrait", "object", "arena", "bridge_battle_mist", "seal_mindscape"], "time": "day",
   "who": ["naruto", "naruto_clones", "kakashi", "zabuza", "neji", "kurama"], "graded_scenes": ["neutral_portrait", "object", "seal_mindscape", "village_day"]},
 "ch1": {"scenes": ["uchiha_flashback", "village_night", "root_base", "neutral_portrait", "hospital", "hokage_office", "object"], "time": "night",
   "who": ["itachi", "shisui", "danzo", "root", "hiruzen", "naruto", "villagers", "kurama"],
   "graded_scenes": ["uchiha_flashback", "root_base", "hospital", "neutral_portrait", "object", "village_day", "hokage_office"]},
 "ch2": {"scenes": ["forest_night_ep1", "neutral_portrait", "village_night"], "time": "night", "who": ["naruto", "naruto_clones", "iruka", "mizuki"],
   "graded_scenes": ["neutral_portrait", "object"]},
 "ch3": {"scenes": ["hokage_office", "training_ground", "village_day", "ichiraku", "neutral_portrait", "object", "classroom_academy"], "time": "day",
   "who": ["naruto", "naruto_clones", "hiruzen", "iruka"], "graded_scenes": ["neutral_portrait", "object"]},
 "ch4": {"scenes": ["training_ground", "village_day", "neutral_portrait", "object"], "time": "day",
   "who": ["naruto", "naruto_clones", "kakashi", "sasuke", "sakura", "team7", "kurama"], "graded_scenes": ["neutral_portrait", "object", "seal_mindscape", "village_day"]},
}
C['wl']['beats'] = {
 "b082..b089": {"scenes": ["village_day", "neutral_portrait", "training_ground", "object"], "time": "day", "who": ["naruto", "naruto_clones", "iruka"]},
 "b198..b202": {"scenes": ["seal_mindscape", "object"], "time": "night", "who": ["naruto", "kurama"]},
}
C['wl']['frame_only'] = {}
EYE_OPEN = ["b004", "b045..b077", "b171..b182", "b191..b197"]
for _f in json.load(open(P / 'sharingan_frames.json'))['frames']:
    C['wl']['frame_only'][_f['id']] = list(EYE_OPEN)
C['cut_n'] = {}
C['grid_plan'] = []
OV = {}
def cn(**kw):
    for k, v in kw.items(): C['cut_n'][k] = v
def grid(*cuts): C['grid_plan'].append({"cuts": list(cuts)})
def g(k, b, f=None):
    d = {"k": k, "b": b}
    if f: d["f"] = f
    return d
def pin(key, a, c=None, grade='-', layout=None, **kw):
    d = {"asset_id": a}
    if c: d["crop"] = {"x": c[0], "y": c[1], "zoom": c[2]}; d["layout"] = layout or "fill_force"
    elif layout: d["layout"] = layout
    if grade != '-': d["grade"] = grade
    d.update(kw); OV[key] = d
def duo(key, variant, a, b, c=None, big=0, react=0.4, **kw):
    def P_(t):
        d = {"asset_id": t[0], "crop": {"x": t[1][0], "y": t[1][1], "zoom": t[1][2]}}
        if t[2]: d["speaker"] = t[2]
        if len(t) > 3 and t[3]: d["grade"] = t[3]
        return d
    d = {"variant": variant, "big": big, "react": react}; d.update(kw)
    d["a"] = P_(a); d["b"] = P_(b)
    if c: d["c"] = P_(c)
    OV[key] = {"duo": d}
def only(asset, *ranges): C['wl']['frame_only'].setdefault(asset, []).extend(ranges)
exec(open(P / 'plan/plan_s1.py').read())
order = [b['id'] for ch in json.load(open(P / 'script.json'))['chapters'] for b in ch['beats']]
for run in C['grid_plan']:
    for e in run['cuts']:
        a, _, z = e['b'].partition('..'); i0 = order.index(a); i1 = order.index(z) if z else i0
        for bid in order[i0:i1 + 2]: C['cut_n'].setdefault(bid, 1)
for k in OV:
    b, _, i = k.partition('#'); n = int(i.split('.')[0]) + 1
    if b not in C['cut_n']: C['cut_n'][b] = 1
    if C['cut_n'][b] != 0 and C['cut_n'][b] < n: C['cut_n'][b] = n
PROTECT = set('nr_1187 nr_0389 nr_0073 nr_0220 nr_1480 nr_1409 nr_1535 nr_0094 nr_1547 nr_0482 nr_1185 nr_0111 nr_1056 nr_1061 nr_1109 nr_0029 nr_0141'.split())
def _beats(k):
    b = k.partition('#')[0]; out = [b]; i = order.index(b)
    while i + 1 < len(order) and C['cut_n'].get(order[i + 1]) == 0: i += 1; out.append(order[i])
    return out
for k, v in OV.items():
    ids = [v['asset_id']] if 'asset_id' in v else [v['duo'][q]['asset_id'] for q in 'abc' if q in v['duo']]
    for a in ids:
        if a in PROTECT: C['wl']['frame_only'].setdefault(a, []).extend(_beats(k))
out = dict(cfg); out.update(OV)
json.dump(out, open(P / 'shot_overrides.json', 'w'), indent=1)
print(len(OV), 'overrides')
