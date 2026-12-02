"""Generates copycat/projects/naruto-sharingan-p2-s4/shot_overrides.json (picture plan source: plan_s4.py).

    python copycat/projects/naruto-sharingan-p2-s4/plan/gen_s4.py

Crops in plan_s4.py are written as the CENTRE of the wanted window in source fractions (cx, cy, zoom); pin() converts them to
the compositor's pan fractions (fill_window semantics), so what is written is what is seen.  Duo panels already use centre semantics.
"""
import json
from pathlib import Path

PLAN = Path(__file__).resolve().parent
P = PLAN.parent                                    # copycat/projects/<id>
cfg = json.load(open(PLAN / 'cfg_base.json'))
wlab = json.load(open(P / 'whitelist.json'))
C = cfg['_config']
C['avg_by_chapter'] = {"ch1": 4.3, "ch2": 4.3, "ch3": 4.0, "ch4": 4.4}
C['cold_avg'] = 4.3
C['grid_faces'] = "auto"
C['scoreboard']['start_years'] = 1700
W_ = C['wl']
W_['grid_faces'] = "auto"
W_['reuse_cap'] = 5
W_['min_gap_s'] = 20
W_['extra_who'] = ["itachi", "kisame", "orochimaru", "kabuto", "anbu", "root", "danzo", "jiraiya", "tsunade", "shizune", "elders",
                   "enma", "shisui", "neji", "choji", "kiba", "shikamaru"]
W_['speaker_who'] = {"KISAME": ["kisame"], "ITACHI": ["itachi"], "JIRAIYA": ["jiraiya"], "HIRUZEN": ["hiruzen"], "TSUNADE": ["tsunade"],
                     "DANZO": ["danzo"], "SAKURA": ["sakura"], "CLONE": ["naruto", "naruto_clones"]}
W_['speaker_fallback'] = {}
W_['mention'] = {"tsunade": r"\btsunade\b", "jiraiya": r"\bjiraiya\b", "danzo": r"\bdanzo\b", "itachi": r"\bitachi\b"}
W_['no_grade_scenes'] = ["seal_mindscape", "parents_flashback", "uchiha_flashback", "hideout"]
W_['chapters'] = {"ch1": {"time": "night"}, "ch2": {"time": "night"}, "ch3": {"time": "night"}, "ch4": {}}
W_['beats'] = {"b008..b038": {"time": "day"}, "b050..b054": {"time": "day"}, "b055..b065": {"time": "lamp"},
               "b066..b074": {"time": "lamp"}, "b163..b170": {"time": "lamp"}}
W_['windows'] = {}
C['cut_n'] = {}
C['grid_plan'] = []
OV = {}

# --- continuity: blue-eyed Naruto close-ups only where the eye is shut; Mangekyo only where it is open (before the
#     Kotoamatsukami); plain tomoe only after it.  Grids draw from the same rules.
fo = {}
SHUT = ["b001..b005", "b007..b011", "b013..b087", "b121..b138", "b159..b171"]
for k in ["nr_2561", "nr_0447", "nr_1187", "nr_0094", "nr_0913", "nr_2633", "nr_0220", "nr_0073", "nr_1186", "nr_0458",
          "nr_1409", "nr_1550", "nr_1552", "nr_0303", "nr_0065", "nr_0464", "nr_1535"]:
    fo[k] = SHUT
for k in ["ns_0029", "ns_0030", "ns_0031", "ns_0032", "ns_0033", "ns_0034", "ns_0035", "ns_0036", "ns_0038"]:
    fo[k] = ["b006", "b012", "b088..b120", "b139..b146"]
for k in ["ns_0004", "ns_0024", "ns_0014", "ns_0007", "ns_0006", "ns_0039", "ns_0028", "ns_0040", "ns_0003"]:
    fo[k] = ["b146..b158", "b172..b194"]
fo["nr_1535"] = ["b186..b194"]
fo["nr_0464"] = ["b186..b194"]
W_['frame_only'] = fo

N = "night"
L = "interior_lamp"
VD = {a: (L_['w'], L_['h']) for a, L_ in wlab.items() if not a.startswith('_')}


def _pan(asp, c, z, horiz):
    """centre fraction -> pan parameter (fill_window inverse, numeric)."""
    import sys
    sys.path.insert(0, str(P.parents[2]))
    from copycat.compositor import fill_window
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


def crop_of(a, c):
    w, h = VD[a]
    cx, cy, z = c
    return {"x": _pan(w / h, cx, z, True), "y": _pan(w / h, cy, z, False), "zoom": z}


def cn(**kw):
    for k, v in kw.items():
        C['cut_n'][k] = v


def grid(*cuts):
    C['grid_plan'].append({"cuts": list(cuts)})


def g(k, b, f=None):
    d = {"k": k, "b": b}
    if f:
        d["f"] = f
    return d


def pin(key, a, c=None, grade='-', layout=None, **kw):
    assert a in VD, (key, a)
    d = {"asset_id": a}
    if c:
        d["crop"] = crop_of(a, c)
        d["layout"] = layout or "fill_force"
    elif layout:
        d["layout"] = layout
    if grade != '-':
        d["grade"] = grade
    d.update(kw)
    OV[key] = d


def duo(key, variant, a, b, c=None, big=0, react=0.4, **kw):
    """a / b / c = (asset, (cx, cy, zoom), SPEAKER|None[, grade]) - centre semantics (duo.py)."""
    def P_(t):
        assert t[0] in VD, (key, t[0])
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


exec(open(PLAN / 'plan_s4.py').read())
order = [b['id'] for ch in json.load(open(P / 'script.json'))['chapters'] for b in ch['beats']]
for run in C['grid_plan']:
    for e in run['cuts']:
        a, _, z = e['b'].partition('..')
        i0 = order.index(a)
        i1 = order.index(z) if z else i0
        for bid in order[i0:i1 + 2]:
            C['cut_n'].setdefault(bid, 1)
for k in OV:
    b, _, i = k.partition('#')
    n = int(i.split('.')[0]) + 1
    if b not in C['cut_n']:
        C['cut_n'][b] = 1
    if C['cut_n'][b] != 0 and C['cut_n'][b] < n:
        C['cut_n'][b] = n
gb = {bid for run in C['grid_plan'] for e in run['cuts'] for bid in [e['b'].partition('..')[0]]}
miss = [b for b in order if b not in C['cut_n']]
if miss:
    print('beats without a plan:', miss)
out = dict(cfg)
out.update(OV)
json.dump(out, open(P / 'shot_overrides.json', 'w'), indent=1)
print(len(OV), 'overrides,', len(C['grid_plan']), 'grid runs')
