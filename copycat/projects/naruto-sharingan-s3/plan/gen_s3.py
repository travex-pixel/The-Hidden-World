"""Generates copycat/projects/naruto-sharingan-s3/shot_overrides.json (picture plan source).
Run:  python copycat/projects/naruto-sharingan-s3/plan/gen_s3.py
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.dirname(HERE) + '/'
cfg = json.load(open(HERE + '/cfg_base.json'))
C = cfg['_config']
C['avg_by_chapter'] = {"cold_open": 4.8, "ch9": 4.8, "ch10": 4.8, "ch11": 4.8, "ch12": 5.0}
C['max_shot'] = 9.0
C['wl']['reuse_cap'] = 5
C['scoreboard'] = {"start_years": 118, "label": "JUTSU COPIED", "moment_text": "1,000 JUTSU", "align": "landing"}
C['fade_in_s'] = 0.0
C['fade_out_s'] = 0.0
G = ["neutral_portrait", "object", "village_day", "training_ground", "seal_mindscape", "rooftop_night"]
ALLWHO = ["naruto", "naruto_clones", "kakashi", "hiruzen", "danzo", "root", "anbu", "sasuke", "sakura", "team7", "kurama", "orochimaru", "kabuto", "ibiki", "anko", "gaara", "kankuro", "temari", "rock_lee", "neji", "hinata", "itachi", "shisui", "villagers"]
C['wl']['chapters'] = {
    "ch9": {"scenes": ["village_night", "rooftop_night", "root_base", "hokage_office", "neutral_portrait", "object"], "time": "night", "who": ALLWHO, "graded_scenes": G + ["hokage_office"]},
    "ch10": {"scenes": ["exam_hall", "neutral_portrait", "classroom_academy", "object", "hokage_office"], "time": "interior", "who": ALLWHO, "graded_scenes": G},
    "ch11": {"scenes": ["forest_of_death", "neutral_portrait", "object", "training_ground"], "time": "mist", "who": ALLWHO, "graded_scenes": G + ["village_day", "barrier_roof"]},
    "ch12": {"scenes": ["village_night", "rooftop_night", "arena", "hokage_office", "neutral_portrait", "object", "training_ground"], "time": "night", "who": ALLWHO, "graded_scenes": G + ["arena", "hokage_office", "village_day"]},
}
EYE_R = ["b004", "b007..b040", "b057..b064", "b074..b081", "b101..b137", "b142..b149", "b160..b164", "b003", "b088", "b090", "b110", "b169", "b189"]
C['wl']['frame_only'] = {"ns_%04d" % i: EYE_R for i in (1, 3, 4, 6, 7, 9, 12, 13, 19, 22, 23, 24, 26, 28)}

_wl = json.load(open(P + 'whitelist.json'))
_order = [b['id'] for ch in json.load(open(P + 'script.json'))['chapters'] for b in ch['beats']]
_GRID = {"b003", "b088", "b090", "b110", "b169", "b189"}
_rng, _cur = [], None
for _b in _order:
    if _b in _GRID:
        if _cur:
            _rng.append(_cur[0] + ".." + _cur[1]); _cur = None
    else:
        _cur = (_cur[0], _b) if _cur else (_b, _b)
if _cur:
    _rng.append(_cur[0] + ".." + _cur[1])
for _k, _v in _wl.items():
    if _k.startswith('nr_') and 'naruto' in (_v.get('who') or []) and 'naruto_clones' not in _v['who'] and _v.get('scale') != 'wide':
        C['wl']['frame_only'][_k] = _rng
C['wl']['beats'] = {
    "b154..b169": {"time": "day", "scenes": ["arena", "neutral_portrait", "object"], "graded_scenes": []},
    "b170..b182": {"time": "lamp", "scenes": ["hokage_office", "neutral_portrait", "object"]},
    "b183..b189": {"time": "day", "scenes": ["village_day", "training_ground", "neutral_portrait", "object"]},
}
C['wl']['extra_who'] = []
C['wl']['mention'] = {}
C['wl']['avoid'] = ["nr_0482", "ns_0010", "ns_0021", "nr_0064", "nr_2379", "nr_0402", "nr_1791"]
C['cut_n'] = {}
C['grid_plan'] = []
C['extra_inserts'] = {}
OV = {}
N, M, L = "night", "mist", "interior_lamp"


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


ALT = {}      # key -> [(asset, crop)]  alternatives for a pinned still
DALT = {}     # (key, panel) -> [(asset, crop)]


def pin(key, a, c=None, grade=None, layout=None, alt=None, **kw):
    if alt:
        ALT[key] = list(alt)
    d = {"asset_id": a}
    if c:
        d["crop"] = {"x": c[0], "y": c[1], "zoom": c[2]}
        d["layout"] = layout or "fill_force"
    elif layout:
        d["layout"] = layout
    d["grade"] = grade
    d.update(kw)
    OV[key] = d


def duo(key, variant, a, b, c=None, big=0, react=0.4, **kw):
    """a / b / c = (asset, (x,y,zoom), SPEAKER|None[, grade])"""
    def P_(t):
        d = {"asset_id": t[0], "crop": {"x": t[1][0], "y": t[1][1], "zoom": t[1][2]}}
        if t[2]:
            d["speaker"] = t[2]
        if len(t) > 3 and t[3]:
            d["grade"] = t[3]
        if len(t) > 4 and t[4]:
            DALT[(key, id(t))] = list(t[4])
            d["_k"] = id(t)
        return d
    d = {"variant": variant, "big": big, "react": react}
    d.update(kw)
    d["a"] = P_(a)
    d["b"] = P_(b)
    if c:
        d["c"] = P_(c)
    OV[key] = {"duo": d}


def ins(beat, **spec):
    C['extra_inserts'][beat] = spec


exec(open(HERE + '/plan_s3.py').read())

order = [b['id'] for ch in json.load(open(P + 'script.json'))['chapters'] for b in ch['beats']]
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
# ---- resolve alternatives: >= GAP s between uses of one frame (pins + duo panels), <= 5 uses, never the same crop twice
GAP = 48.0
T = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(P[:-1]))), 'build/copycat/naruto-sharingan-s3/audio/timing.json')))
BT = {b['id']: (b['start'], b['end']) for b in T['beats']}
def slot_t(key):
    b, _, i = key.partition('#')
    n = max(1, C['cut_n'].get(b, 1)) if C['cut_n'].get(b, 1) else 1
    s0, e0 = BT[b]
    return s0 + int(i.split('.')[0]) * (e0 - s0) / n
events = []
for k, v in OV.items():
    if 'duo' in v:
        for q in ('a', 'b', 'c'):
            if q in v['duo']:
                events.append((slot_t(k), k, q))
    else:
        events.append((slot_t(k), k, None))
events.sort()
used = {}      # asset -> [(t, crop)]
import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(P[:-1]))))
from copycat import mapper as _m
_V = {e['id']: e.get('dhash') for e in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(P[:-1]))), 'assets/cache/naruto/vault.json')))['assets']}
_NEAR = {}
def near(a):
    if a not in _NEAR:
        h = int(_V[a], 16) if _V.get(a) else None
        _NEAR[a] = [b for b, hb in _V.items() if h is not None and hb and b != a and b[:2] in ('nr', 'ns') and bin(h ^ int(hb, 16)).count('1') <= _m.NEAR_DUP]
    return _NEAR[a]
def ok(a, t, crop):
    L = used.get(a, [])
    if len(L) >= 5:
        return False
    if not all(abs(t - t0) >= GAP for t0, _ in L):
        return False
    for b in near(a):
        if any(abs(t - t0) < 42.0 for t0, _ in used.get(b, [])):
            return False
    return True
def uniq(a, crop):
    c = dict(crop)
    n = 0
    taken = [cc for _, cc in used.get(a, []) if cc]
    while any(abs(c['x'] - o['x']) < 0.02 and abs(c['y'] - o['y']) < 0.02 and abs(c['zoom'] - o['zoom']) < 0.05 for o in taken):
        n += 1
        c = dict(x=round(crop['x'] + (0.03 if n % 2 else -0.03) * ((n + 1) // 2), 3), y=crop['y'], zoom=round(crop['zoom'] + 0.07 * n, 2))
    return c
bad = []
for t, k, q in events:
    v = OV[k]
    if q is None:
        node = v
    else:
        node = v['duo'][q]
    prim = (node['asset_id'], node.get('crop'))
    alts = (ALT.get(k, []) if q is None else DALT.get((k, node.pop('_k', None)), [])) + CLS.get(node['asset_id'], [])
    if q is not None:
        node.pop('_k', None)
    chosen = None
    for a, c in [prim] + list(alts):
        crop = (dict(x=c[0], y=c[1], zoom=c[2]) if isinstance(c, tuple) else c) if c else None
        if ok(a, t, crop):
            chosen = (a, crop)
            break
    if chosen is None:
        bad.append((k, q, prim[0], round(t)))
        chosen = (prim[0], prim[1])
    a, crop = chosen
    if crop:
        crop = uniq(a, crop)
    node['asset_id'] = a
    if crop:
        node['crop'] = crop
        if q is None and 'layout' not in node:
            node['layout'] = 'fill_force'
    used.setdefault(a, []).append((t, crop or {}))
for b in bad:
    print('UNRESOLVED', b)
out = dict(cfg)
out.update(OV)
json.dump(out, open(P + 'shot_overrides.json', 'w'), indent=1)
print(len(OV), 'overrides')
