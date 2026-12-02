"""Generates copycat/projects/naruto-1000y-p2-s3/shot_overrides.json (picture plan source).
Run:  python copycat/projects/naruto-1000y-p2-s3/plan/gen_s3.py
The plan (plan_s3.py) gives every crop as the CENTRE of the wanted window in source fractions (cx, cy, zoom).
Duo panels take centres directly; still pins are converted here to the compositor's focus semantics (a pan fraction of the
free range on the 16:9 axis), so a still and a duo panel with the same numbers show the same thing.
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.dirname(HERE) + '/'
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(P[:-1])))
cfg = json.load(open(HERE + '/cfg_base.json'))
C = cfg['_config']
WLF = json.load(open(P + 'whitelist.json'))
C['avg_by_chapter'] = {"ch9": 4.6, "ch10": 4.6, "ch11": 4.6, "ch12": 4.8}
C['max_shot'] = 11.0
C['grid_faces'] = "auto"
C['wl']['reuse_cap'] = 5
C['wl']['min_gap_s'] = 45
C['wl']['grid_faces'] = "auto"
C['fade_in_s'] = 0.0
C['fade_out_s'] = 0.0
EVERY = ["myoboku", "neutral_portrait", "object", "road_day", "training_ground", "seal_mindscape", "village_day", "gate", "town",
         "campfire_night", "forest_night", "sand_village", "mist_village", "rain_village", "cloud", "stone_village", "waterfall",
         "parents_flashback", "rain_flashback", "aftermath", "inn", "hideout"]
ALLWHO = ["naruto", "naruto_clones", "jiraiya", "tsunade", "sakura", "sasuke", "kurama", "orochimaru", "kabuto", "gaara", "fukasaku",
          "shima", "toads", "pain", "konan", "killer_bee", "kisame", "minato", "kakashi", "temari", "sand_ninja", "villagers", "kage",
          "rain_orphans", "yahiko", "nagato", "hinata", "kiba", "yamato"]
C['wl']['chapters'] = {
    "ch9": {"scenes": EVERY, "time": "day", "who": ALLWHO, "graded_scenes": EVERY},
    "ch10": {"scenes": EVERY, "time": "day", "who": ALLWHO, "graded_scenes": EVERY},
    "ch11": {"scenes": EVERY, "time": "day", "who": ALLWHO, "graded_scenes": EVERY},
    "ch12": {"scenes": EVERY, "time": "night", "who": ALLWHO, "graded_scenes": EVERY},
}
C['wl']['extra_who'] = ["jiraiya", "tsunade", "orochimaru", "kabuto", "gaara", "minato", "fukasaku", "shima", "toads", "pain", "konan",
                        "killer_bee", "kisame", "temari", "sand_ninja", "kage", "rain_orphans", "yahiko", "nagato", "yamato", "hinata", "kiba"]
C['wl']['speaker_who'] = {"FUKASAKU": ["fukasaku"], "PAIN": ["pain"], "GAARA": ["gaara"], "JIRAIYA": ["jiraiya"],
                          "CLONE": ["naruto", "naruto_clones"], "KURAMA": ["kurama"], "SASUKE": ["sasuke"]}
C['wl']['mention'] = {}
C['wl']['avoid'] = ["nr_2535", "nr_1425", "nr_2317", "nr_0755", "nr_0728", "nr_0756", "nr_1193", "nr_1502", "nr_0482", "nr_1616"]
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


ALT = {}      # key -> [(asset, (cx, cy, z))]  alternatives for a pinned still
DALT = {}     # (key, panel) -> [(asset, (cx, cy, z))]
RAW = set()   # keys whose crop is already in engine (pan) semantics


def pin(key, a, c=None, grade=None, layout=None, alt=None, raw=False, **kw):
    if alt:
        ALT[key] = list(alt)
    if raw:
        RAW.add(key)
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
    """a / b / c = (asset, (cx,cy,zoom), SPEAKER|None[, grade[, alt]])"""
    def P_(t, q):
        d = {"asset_id": t[0], "crop": {"x": t[1][0], "y": t[1][1], "zoom": t[1][2]}}
        if t[2]:
            d["speaker"] = t[2]
        if len(t) > 3 and t[3]:
            d["grade"] = t[3]
        if len(t) > 4 and t[4]:
            DALT[(key, q)] = list(t[4])
        return d
    d = {"variant": variant, "big": big, "react": react}
    d.update(kw)
    d["a"] = P_(a, "a")
    d["b"] = P_(b, "b")
    if c:
        d["c"] = P_(c, "c")
    OV[key] = {"duo": d}


def ins(beat, **spec):
    C['extra_inserts'][beat] = spec


exec(open(HERE + '/pools_s3.py').read())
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
for b in order:
    C['cut_n'].setdefault(b, 1)


# ---- centre -> engine crop for stills (compositor.fill_window: focus kept at its zoom-1 screen position)
def cover(asp, out=16 / 9):
    return (out / asp, 1.0) if asp >= out else (1.0, asp / out)


def axis(c, z, w0):
    best, bf = 9, c
    w = w0 / z
    for k in range(1001):
        f = k / 1000
        l0 = min(max(f - w0 / 2, 0), 1 - w0)
        p0 = (f - l0) / w0
        left = min(max(f - p0 * w, 0.0), 1 - w)
        e = abs(left + w / 2 - c)
        if e < best - 1e-9:
            best, bf = e, f
    return round(bf, 3)


def to_engine(aid, crop):
    L = WLF[aid]
    ww0, wh0 = cover(L['w'] / L['h'])
    z = crop['zoom']
    return {"x": axis(crop['x'], z, ww0), "y": axis(crop['y'], z, wh0), "zoom": z}


# ---- resolve alternatives: >= GAP s between uses of one frame (pins + duo panels), <= 5 uses, never the same crop twice
GAP = 46.0
T = json.load(open(os.path.join(ROOT, 'build/copycat/naruto-1000y-p2-s3/audio/timing.json')))
BT = {b['id']: (b['start'], b['end']) for b in T['beats']}
NXT = {b['id']: (T['beats'][i + 1]['start'] if i + 1 < len(T['beats']) else T['duration']) for i, b in enumerate(T['beats'])}


def slot_t(key):
    b, _, i = key.partition('#')
    n = C['cut_n'].get(b, 1) or 1
    s0 = BT[b][0]
    e0 = NXT[b]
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


def ok(a, t):
    Lu = used.get(a, [])
    if len(Lu) >= 5:
        return False
    return all(abs(t - t0) >= GAP for t0, _ in Lu)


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
    node = v if q is None else v['duo'][q]
    prim = (node['asset_id'], node.get('crop'))
    alts = ALT.get(k, []) if q is None else DALT.get((k, q), [])
    chosen = None
    for a, c in [prim] + list(alts):
        crop = (dict(x=c[0], y=c[1], zoom=c[2]) if isinstance(c, tuple) else c) if c else None
        if a not in WLF:
            bad.append((k, q, a, 'NOT WHITELISTED'))
            continue
        if ok(a, t):
            chosen = (a, crop)
            break
    if chosen is None:
        bad.append((k, q, prim[0], round(t)))
        chosen = (prim[0], prim[1])
    a, crop = chosen
    if crop:
        crop = uniq(a, crop)
    node['asset_id'] = a
    used.setdefault(a, []).append((t, crop or {}))
    if crop:
        node['crop'] = crop if (q is not None or k in RAW) else to_engine(a, crop)
        if q is None and 'layout' not in node:
            node['layout'] = 'fill_force'
for b in bad:
    print('UNRESOLVED', b)
out = dict(cfg)
out.update(OV)
json.dump(out, open(P + 'shot_overrides.json', 'w'), indent=1)
print(len(OV), 'overrides', len(used), 'frames pinned')
