"""Generates copycat/projects/naruto-sharingan-p2-s2/shot_overrides.json (picture plan source: plan_s2.py).

    python3 copycat/projects/naruto-sharingan-p2-s2/plan/gen_s2.py

Still crops in plan_s2.py are the CENTRE of the wanted window in source fractions (u, v, zoom); S() converts them to the
compositor's pan fractions with compositor.fill_window (the helper of naruto-1000y-p2-s1/plan/gen_s1.py), so what is written
is what is seen.  Duo panels take the centre directly (duo.py lands it in the panel's middle).
"""
import json
import sys
from pathlib import Path

PLAN = Path(__file__).resolve().parent
P = PLAN.parent
ROOT = P.parents[2]
sys.path.insert(0, str(ROOT))
from copycat.compositor import fill_window  # noqa: E402

cfg = json.load(open(PLAN / 'cfg_base.json'))
WLJ = json.load(open(P / 'whitelist.json'))
VD = {a: (L_['w'], L_['h']) for a, L_ in WLJ.items() if not a.startswith('_')}
C = cfg['_config']
C['scoreboard']['start_years'] = 1090
C.update({"avg_shot_s": 4.4, "max_shot": 9.5, "cold_avg": 4.4, "lock_seconds": 15, "lock_shots": 3, "fade_in_s": 0.0, "fade_out_s": 0.0,
          "grid_faces": "auto", "avg_by_chapter": {"ch5": 4.4, "ch6": 4.4, "ch7": 4.2, "ch8": 4.4}})
W_ = C['wl']
W_.update({"reuse_cap": 5, "min_gap_s": 15, "grid_faces": "auto"})
W_['speaker_fallback'] = {}
W_['extra_who'] = ["tsunade", "shizune", "tonton", "manda", "gamabunta", "katsuyu", "elders", "nawaki", "minato", "itachi",
                   "kabuto", "orochimaru", "jiraiya", "danzo", "root", "neji", "anko"]
W_['speaker_who'] = {"TSUNADE": ["tsunade"], "CLONE": ["naruto", "naruto_clones"], "HIRUZEN": ["hiruzen"], "JIRAIYA": ["jiraiya"],
                     "KABUTO": ["kabuto"], "OROCHIMARU": ["orochimaru"]}
W_['mention'] = {"tsunade": r"\b(tsunade|grandma)\b", "shizune": r"\bshizune\b", "tonton": r"\btonton\b", "manda": r"\bmanda\b",
                 "gamabunta": r"\bgamabunta\b", "katsuyu": r"\bkatsuyu\b"}
W_['no_grade_scenes'] = ["seal_mindscape", "parents_flashback", "uchiha_flashback", "tsukuyomi"]
W_['chapters'] = {ch: {"time": "day"} for ch in ("ch5", "ch6", "ch7", "ch8")}
W_['beats'] = {"b008..b014": {"time": "night"}, "b039..b046": {"time": "night"}, "b102..b105": {"time": "night"},
               "b186..b196": {"time": "night"}}
W_['windows'] = {}
C['cut_n'] = {}
C['grid_plan'] = []
C['extra_inserts'] = {}
C['gap_exempt'] = []
OV = {}
N, L = "night", "interior_lamp"


def _aid(i):
    return i if i.startswith(('nr_', 'ns_')) else 'nr_' + i


def _pan(asp, c, z, horiz):
    """centre fraction -> pan parameter (fill_window inverse, numeric)."""
    cam = dict(z=1.0, px=0, py=0, sx=0, sy=0, amp=1)

    def centre(f):
        l, t, ww, wh = fill_window(asp, 16 / 9, (f, 0.5) if horiz else (0.5, f), cam, 'slow_push_in', (0, 0), z)
        return (l + ww / 2) if horiz else (t + wh / 2)
    lo, hi = 0.0, 1.0
    if c <= centre(lo):
        return 0.0
    if c >= centre(hi):
        return 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        if centre(m) < c:
            lo = m
        else:
            hi = m
    return round((lo + hi) / 2, 3)


def S(i, u=0.5, v=0.5, z=1.0, g=None, pan=False, **kw):
    a = _aid(i)
    assert a in VD, a
    w, h = VD[a]
    crop = {"x": u, "y": v, "zoom": z} if pan else {"x": _pan(w / h, u, z, True), "y": _pan(w / h, v, z, False), "zoom": z}
    d = {"asset_id": a, "crop": crop, "layout": "fill_force", "grade": g}
    d.update(kw)
    return d


def cn(**kw):
    C['cut_n'].update(kw)


def B(b, *shots):
    for k, s in enumerate(shots):
        OV[f"{b}#{k}"] = s
    cn(**{b: len(shots)})


def D(key, variant, a, b, c=None, react=0.4, big=0, absorb=(), **kw):
    """a / b / c = (frame, u, v, zoom, SPEAKER|None[, grade]) - centre semantics (duo.py)."""
    def P_(t):
        aid = _aid(t[0])
        assert aid in VD, (key, aid)
        d = {"asset_id": aid, "crop": {"x": t[1], "y": t[2], "zoom": t[3]}}
        if len(t) > 4 and t[4]:
            d["speaker"] = t[4]
        if len(t) > 5 and t[5]:
            d["grade"] = t[5]
        return d
    d = {"variant": variant, "big": big, "react": react}
    d.update(kw)
    d["a"], d["b"] = P_(a), P_(b)
    if c:
        d["c"] = P_(c)
    OV[key] = {"duo": d}
    bid, _, idx = key.partition('#')
    if int(idx) == 0 and bid not in C['cut_n']:
        C['cut_n'][bid] = 1
    for x in absorb:
        C['cut_n'][x] = 0


GRID_BEATS = {}


def G(b, *cuts):
    """one grid run on beat b: cuts = ('g9', f0, f1) | ('real', f0, f1, S(...)); keys follow the piece order."""
    run = []
    for k, c in enumerate(cuts):
        e = {"k": c[0], "b": b}
        if (c[1], c[2]) != (0.0, 1.0):
            e["f"] = [c[1], c[2]]
        run.append(e)
        if c[0] == 'real':
            OV[f"{b}#{k}"] = c[3]
        else:
            GRID_BEATS[b] = c[0]
    C['grid_plan'].append({"cuts": run})
    cn(**{b: max(1, sum(1 for c in cuts if c[0] == 'real'))})


# power shortcuts
def IMP(t=0.0, **k): return dict({"kind": "impact", "t": t}, **k)
def FL(t=0.0, **k): return dict({"kind": "impact", "t": t, "hue": "white", "flash": 5}, **k)
def GOLD(t=0.0, **k): return dict({"kind": "surge", "tone": "gold", "t": t}, **k)
def BLUE(t=0.0, **k): return dict({"kind": "surge", "tone": "blue", "t": t}, **k)
def MEM(*times, **k): return dict({"kind": "memory", "times": list(times) or [0.3]}, **k)
def RAS(src_at, t=0.0, **k): return dict({"kind": "rasengan", "src_at": list(src_at), "t": t}, **k)
def RASAT(at, t=0.0, **k): return dict({"kind": "rasengan", "at": list(at), "t": t}, **k)
def EO(src_at, r=40, t=0.3): return {"kind": "eye_open", "src_at": list(src_at), "r": r, "t": t}
def SEAL(at=(0.5, 0.45), t=0.0, color="blue", **k): return dict({"kind": "seal", "at": list(at), "t": t, "color": color}, **k)


exec(open(PLAN / 'plan_s2.py').read())

# ---- grid panels: which Naruto frames may appear in which grids (wl.frame_only; pins are not affected by it)
order = [b['id'] for ch in json.load(open(P / 'script.json'))['chapters'] for b in ch['beats']]
OPEN_ALL = {"ns_0004", "ns_0003", "ns_0014", "ns_0024", "ns_0012", "ns_0028", "ns_0039", "ns_0023", "ns_0006", "ns_0007",
            "nr_0534", "nr_0349", "nr_0065", "nr_0060"}
GRID_SETS = {   # grid beat -> frames its panels may come from (eye open: ns_ red; eye shut: blue)
    "b034": {"ns_0012", "ns_0028", "ns_0003", "ns_0024", "ns_0014", "ns_0039"},
    "b036": OPEN_ALL, "b096": OPEN_ALL, "b112": OPEN_ALL, "b119": OPEN_ALL,
    "b040": {"ns_0012", "ns_0006", "ns_0003", "ns_0004", "ns_0007"},
    "b061": {"nr_1187", "nr_1409", "nr_0464", "nr_1535", "nr_1380", "nr_0073"},
    "b135": {"nr_1550", "nr_0073", "nr_1480", "nr_1187"},
    "b174": {"nr_1550", "nr_0073", "nr_1480", "nr_1187"},
}
assert set(GRID_SETS) == set(GRID_BEATS), (set(GRID_SETS) ^ set(GRID_BEATS))
pinned_beats = {}
for k, v in OV.items():
    bid = k.split('#')[0]
    for a in ([v['asset_id']] if 'asset_id' in v else [v['duo'][q]['asset_id'] for q in 'abc' if q in v.get('duo', {})]):
        pinned_beats.setdefault(a, set()).add(bid)
FO = {}
for a, L_ in WLJ.items():
    if a.startswith('_'):
        continue
    who = set(L_.get('who') or [])
    if not who or not who <= {"naruto", "naruto_clones"}:
        continue
    rng = set(pinned_beats.get(a, ())) | {gb for gb, st in GRID_SETS.items() if a in st}
    FO[a] = sorted(rng, key=order.index) or ["b196"]
W_['frame_only'] = FO

for run in C['grid_plan']:
    for e in run['cuts']:
        a, _, z = e['b'].partition('..')
        for bid in order[order.index(a):(order.index(z) if z else order.index(a)) + 1]:
            C['cut_n'].setdefault(bid, 1)
for k in OV:
    b, _, i = k.partition('#')
    n = int(i.split('.')[0]) + 1
    if b not in C['cut_n']:
        C['cut_n'][b] = 1
    if C['cut_n'][b] != 0 and C['cut_n'][b] < n and b not in GRID_BEATS:
        C['cut_n'][b] = n
miss = [b for b in order if b not in C['cut_n']]
if miss:
    print('beats without a plan:', miss)
out = dict(cfg)
out.update(OV)
json.dump(out, open(P / 'shot_overrides.json', 'w'), indent=1)
print(len(OV), 'overrides,', len(C['grid_plan']), 'grid runs,', sum(1 for v in OV.values() if 'duo' in v), 'duos,',
      sum(1 for v in OV.values() if v.get('power') or (v.get('duo') or {}).get('power')), 'power')
