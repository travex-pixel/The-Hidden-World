"""Generates copycat/projects/naruto-sharingan-s4/shot_overrides.json (picture plan source). Run: python3 plan/gen_s4.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.dirname(HERE) + '/'
cfg = json.load(open(HERE + '/cfg_base.json'))
C = cfg['_config']
C['avg_by_chapter'] = {"cold_open": 5.0, "ch1": 5.0, "ch2": 5.0, "ch3": 4.0, "ch4": 5.2}
C['cold_avg'] = 5.0
C['wl']['reuse_cap'] = 5
C['wl']['grid_faces'] = 'auto'
C['fade_in_s'] = 0.0
C['fade_out_s'] = 1.5
C['wl']['extra_who'] = ["itachi", "kisame", "aoba", "neji", "hinata", "gaara", "orochimaru", "anbu"]
C['wl']['speaker_who'] = {"KISAME": ["kisame"]}
C['wl']['avoid'] = ['nr_0438', 'nr_1502', 'nr_0502', 'nr_0455', 'nr_0382', 'nr_0482', 'ns_0010', 'ns_0021', 'ns_0002', 'ns_0007', 'ns_0014', 'ns_0013', 'nr_2379']
SHUT = ["b001..b022", "b056..b077", "b097..b098", "b101..b106", "b162..b192"]
OPEN = ["b023..b055", "b078..b096", "b099..b100", "b107..b161"]
WLJ = json.load(open(P + 'whitelist.json'))
FO = {}
for k, v in WLJ.items():
    if k.startswith('ns_'): FO[k] = OPEN
    elif k.startswith('nr_') and 'naruto' in (v.get('who') or []) and v.get('scale') in ('closeup', 'medium'): FO[k] = SHUT
for k in ('nr_0477', 'nr_0953'): FO[k] = ["b107..b111"]
FO['nr_0141'] = ["b001..b192"]
for k in ('nr_0065', 'nr_0534', 'nr_1109', 'nr_0029', 'nr_1061', 'nr_0060', 'nr_0443', 'nr_0907', 'nr_0010'):
    FO[k] = ["b001..b111", "b113..b192"]
C['wl']['frame_only'] = FO
C['wl'].setdefault('beats', {}).update({
 "b112": {"time": "night", "scenes": ["neutral_portrait"], "who": ["naruto"]},
 "b108..b123": {"time": "night", "scenes": ["rooftop_night", "village_night", "village_under_attack", "training_ground"], "who": ["naruto", "naruto_clones"]},
})
C['lock_seconds'] = 20
C['lock_shots'] = 3
C['wl']['min_gap_s'] = 20
C['cut_n'] = {}
C['grid_plan'] = []
OV = {}
L = "interior_lamp"; N = "night"

def cn(**kw):
    for k, v in kw.items(): C['cut_n'][k] = v
def grid(*cuts): C['grid_plan'].append({"cuts": list(cuts)})
def g(k, b, f=None):
    d = {"k": k, "b": b}
    if f: d["f"] = f
    return d
def S(a, c=(0.5, 0.5, 1.0), grade=None, layout=None, **kw):
    d = {"asset_id": a}
    if c: d["crop"] = {"x": c[0], "y": c[1], "zoom": c[2]}; d["layout"] = layout or "fill_force"
    elif layout: d["layout"] = layout
    d["grade"] = grade
    d.update(kw); return d
def pin(key, a, c=(0.5, 0.5, 1.0), grade=None, **kw): OV[key] = S(a, c, grade, **kw)
def B(b, *shots):
    for i, s in enumerate(shots): OV[f"{b}#{i}"] = s
    cn(**{b: len(shots)})
def P_(t):
    d = {"asset_id": t[0], "crop": {"x": t[1][0], "y": t[1][1], "zoom": t[1][2]}}
    if t[2]: d["speaker"] = t[2]
    if len(t) > 3 and t[3]: d["grade"] = t[3]
    return d
def duo(key, variant, a, b, c=None, big=0, react=0.4, absorb=(), **kw):
    d = {"variant": variant, "big": big, "react": react}; d.update(kw)
    d["a"] = P_(a); d["b"] = P_(b)
    if c: d["c"] = P_(c)
    OV[key] = {"duo": d}
    bid = key.split('#')[0]
    C['cut_n'][bid] = 1
    for x in absorb: C['cut_n'][x] = 0

exec(open(HERE + '/plan_s4.py').read())

# ---- de-duplicate framings: one asset may serve several cuts but never the same (or near-same) crop twice
seen = {}
def _near(c1, c2): return abs(c1['x'] - c2['x']) < 0.08 and abs(c1['y'] - c2['y']) < 0.08 and abs(c1['zoom'] - c2['zoom']) < 0.14
WL = json.load(open(P + 'whitelist.json'))
def _cap(a):
    L_ = WL.get(a, {})
    if L_.get('maxz'): return float(L_['maxz'])
    return 1.5 if (L_.get('w', 2000) < 1500 or L_.get('scale') == 'closeup' and L_.get('w', 2000) < 1700) else 2.0
def _fix(a, c, key):
    if not any(_near(c, o) for o in seen.get(a, [])):
        seen.setdefault(a, []).append(dict(c)); return
    z0 = c['zoom']; orig = dict(c); cap = max(_cap(a), z0)
    cands = [(0, 0, 0.18), (0.09, 0, 0.15), (-0.09, 0, 0.15), (0, 0, -0.18), (0.09, 0, 0), (-0.09, 0, 0), (0, 0, 0.36), (0.09, 0.06, -0.15), (-0.09, 0.06, -0.15), (0.09, 0.06, 0.3), (-0.09, 0.06, 0.3), (0, 0, 0.54), (0.16, 0, 0.1), (-0.16, 0, 0.1)]
    for dx, dy, dz in cands:
        t = dict(x=round(min(0.85, max(0.15, orig['x'] + dx)), 2), y=round(min(0.85, max(0.15, orig['y'] + dy)), 2), zoom=round(z0 + dz, 2))
        if t['zoom'] < 1.0 or t['zoom'] > cap + 0.2: continue
        if not any(_near(t, o) for o in seen.get(a, [])):
            c.update(t); break
    if any(_near(c, o) for o in seen.get(a, [])): print('NUDGE FAILED', key, a)
    seen.setdefault(a, []).append(dict(c))
    print('nudged', key, a, orig['x'], orig['y'], orig['zoom'], '->', c['x'], c['y'], c['zoom'])
PRIO = ()
for k in sorted(OV, key=lambda k: (k not in PRIO, k.split('#')[0], int(k.split('#')[1].split('.')[0]))):
    v = OV[k]
    if 'duo' in v:
        for p in ('a', 'b', 'c'):
            if p in v['duo']: _fix(v['duo'][p]['asset_id'], v['duo'][p]['crop'], k + p)
    elif v.get('crop'): _fix(v['asset_id'], v['crop'], k)
order = [b['id'] for ch in json.load(open(P + 'script.json'))['chapters'] for b in ch['beats']]
for run in C['grid_plan']:
    for e in run['cuts']:
        a, _, z = e['b'].partition('..'); i0 = order.index(a); i1 = order.index(z) if z else i0
        for bid in order[i0:i1 + 1]: C['cut_n'].setdefault(bid, 1)
for k in OV:
    b, _, i = k.partition('#'); n = int(i.split('.')[0]) + 1
    if b not in C['cut_n']: C['cut_n'][b] = 1
    if C['cut_n'][b] != 0 and C['cut_n'][b] < n: C['cut_n'][b] = n
out = dict(cfg); out.update(OV)
json.dump(out, open(P + 'shot_overrides.json', 'w'), indent=1)
print(len(OV), 'overrides')
