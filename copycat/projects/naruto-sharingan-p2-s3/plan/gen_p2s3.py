"""Generates copycat/projects/naruto-sharingan-p2-s3/{whitelist.json, shot_overrides.json} (picture plan source: plan_p2s3.py).

    python copycat/projects/naruto-sharingan-p2-s3/plan/gen_p2s3.py

Crops in plan_p2s3.py are the CENTRE of the wanted window in source fractions (cx, cy, zoom); pin() converts them to the
compositor's pan fractions (fill_window semantics, helper from naruto-1000y-p2-s1/plan/gen_s1.py).  Duo panels use centre
semantics already.  The script also checks the reuse lock itself (45 s / 4 shots per frame, an ns_ edit and its nr_ source and
the tomoe / Mangekyo twins count as one picture, near-duplicates 10 shots apart, cap 5, never the same crop twice).
"""
import json
import sys
from pathlib import Path

PLAN = Path(__file__).resolve().parent
P = PLAN.parent                                    # copycat/projects/<id>
ROOT = P.parents[2]
sys.path.insert(0, str(ROOT))
from copycat.compositor import fill_window          # noqa: E402
from copycat import mapper as _m                     # noqa: E402

cfg = json.load(open(PLAN / 'cfg_base.json'))
C = cfg['_config']
script = json.load(open(P / 'script.json'))
timing = json.load(open(ROOT / 'build/copycat' / P.name / 'audio/timing.json'))
VAULT = {e['id']: e for e in json.load(open(ROOT / 'assets/cache/naruto/vault.json'))['assets']}
ORDER = [b['id'] for ch in script['chapters'] for b in ch['beats']]
SPANS = _m._beat_spans(script, timing)

# ------------------------------------------------------------------ config
C['avg_by_chapter'] = {"ch9": 4.6, "ch10": 4.2, "ch11": 4.4, "ch12": 4.8}
C['grid_faces'] = "auto"
C['max_shot'] = 9.0
C['scoreboard'] = {"start_years": 1400, "label": "JUTSU COPIED", "moment_years": None, "moment_text": "MANGEKYO",
                   "gold_from_start": True, "align": "landing", "align_moment": True, "moment_beat": "b165"}
C['fade_in_s'] = 0.0
C['fade_out_s'] = 0.0
W_ = C['wl']
W_['grid_faces'] = "auto"
W_['reuse_cap'] = 5
W_['min_gap_s'] = 45
W_['extra_who'] = ["orochimaru", "kurama", "shikamaru", "choji", "kiba", "akamaru", "neji", "rock_lee", "sound_four",
                   "kimimaro", "itachi", "shisui", "hiruzen", "uchiha_family", "zabuza", "kisame", "gaara"]
W_['speaker_who'] = {"SHIKAMARU": ["shikamaru"], "NEJI": ["neji"], "KURAMA": ["kurama"], "SAKURA": ["sakura"],
                     "SASUKE": ["sasuke"], "KAKASHI": ["kakashi"], "CLONE": ["naruto", "naruto_clones"]}
W_['speaker_fallback'] = {}
W_['mention'] = {}
W_['no_grade_scenes'] = ["seal_mindscape", "parents_flashback", "uchiha_flashback", "tsukuyomi"]
ALLWHO = ["naruto", "naruto_clones", "sasuke", "sakura", "kakashi", "hiruzen", "kurama", "shikamaru", "choji", "kiba", "akamaru",
          "neji", "rock_lee", "sound_four", "kimimaro", "orochimaru", "itachi", "shisui", "uchiha_family", "team7", "zabuza", "kisame",
          "gaara", "villagers", "kabuto", "tsunade"]
W_['chapters'] = {
    "ch9": {"time": "night", "who": ALLWHO},
    "ch10": {"time": "day", "who": ALLWHO},
    "ch11": {"time": "day", "who": ALLWHO},
    "ch12": {"time": "mist", "who": ALLWHO},
}
W_['beats'] = {
    "b136..b156": {"time": "mist"},
    "b180..b181": {"time": "day"},
    "b182..b185": {"time": "night"},
    "b186..b194": {"time": "interior"},
}
W_['windows'] = {}
C['cut_n'] = {}
C['grid_plan'] = []
C['extra_inserts'] = {}
C['gap_exempt'] = []
OV = {}

# ------------------------------------------------------------------ crop helpers (centre -> pan)
def VD(a):
    e = VAULT[a]
    return e['width'], e['height']


def _pan(asp, c, z, horiz):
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
    w, h = VD(a)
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
    assert a in VAULT, (key, a)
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
        assert t[0] in VAULT, (key, t[0])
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


exec(open(PLAN / 'labels_p2s3.py').read())
exec(open(PLAN / 'plan_p2s3.py').read())

# ------------------------------------------------------------------ cut_n bookkeeping (as gen_s1.py)
for run in C['grid_plan']:
    for e in run['cuts']:
        a, _, z = e['b'].partition('..')
        i0 = ORDER.index(a)
        i1 = ORDER.index(z) if z else i0
        for bid in ORDER[i0:i1 + 2]:
            C['cut_n'].setdefault(bid, 1)
for k in OV:
    b, _, i = k.partition('#')
    n = int(i.split('.')[0]) + 1
    if b not in C['cut_n']:
        C['cut_n'][b] = 1
    if C['cut_n'][b] != 0 and C['cut_n'][b] < n:
        C['cut_n'][b] = n
miss = [b for b in ORDER if b not in C['cut_n']]
if miss:
    print('beats without a plan:', miss)

# ------------------------------------------------------------------ whitelist
used = set()
for v in OV.values():
    if 'duo' in v:
        for q in ('a', 'b', 'c'):
            if q in v['duo']:
                used.add(v['duo'][q]['asset_id'])
    else:
        used.add(v['asset_id'])
WL = {'_note': 'naruto-sharingan-p2-s3: hand-verified frames (picture editor pass, contact sheets under build/copycat/naruto-sharingan-p2-s3/look); built by plan/gen_p2s3.py'}
missing = []
for k in sorted(used | set(GRID_EXTRA)):
    if k not in LAB:
        missing.append(k)
        continue
    d = dict(LAB[k])
    d.setdefault('w', VAULT[k]['width'])
    d.setdefault('h', VAULT[k]['height'])
    WL[k] = d
if missing:
    print('NO LABEL:', missing)
json.dump(WL, open(P / 'whitelist.json', 'w'), indent=1)

# ------------------------------------------------------------------ frame_only: eye frames only in eye-open beats
fo = {}
for k in WL:
    if k.startswith('ns_'):
        pat = VAULT[k].get('eye_pattern', 'tomoe')
        fo[k] = list(EYE_MK if pat == 'mangekyo_shisui' else EYE_OPEN)
    elif k in NO_GRID:
        fo[k] = list(NO_GRID[k])
W_['frame_only'] = fo

out = dict(cfg)
out.update(OV)
json.dump(out, open(P / 'shot_overrides.json', 'w'), indent=1)
print(len(OV), 'overrides,', len(C['grid_plan']), 'grid runs,', len(WL) - 1, 'whitelisted frames')
