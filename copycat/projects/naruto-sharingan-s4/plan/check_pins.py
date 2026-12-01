"""Pin checker: emulates the mapper's lock (3 shots / 20 s / 10 shots for near-duplicates / cap 5) on the planned pins. Run: python3 plan/check_pins.py"""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE) + '/'; ROOT = os.path.abspath(P + '../../../') + '/'
ov = json.load(open(P + 'shot_overrides.json')); C = ov['_config']
sc = json.load(open(P + 'script.json')); t = json.load(open(ROOT + 'build/copycat/naruto-sharingan-s4/audio/timing.json'))
bs = {b['id']: b for b in t['beats']}
V = {a['id']: a for a in json.load(open(ROOT + 'assets/cache/naruto/vault.json'))['assets']}
order = [b['id'] for c in sc['chapters'] for b in c['beats']]
slots = []
for b in order:
    n = C['cut_n'].get(b, 1)
    for i in range(n):
        s = bs[b]['start'] + (bs[b]['end'] - bs[b]['start']) * i / max(n, 1)
        k = f'{b}#{i}'; v = ov.get(k); a = []
        if v:
            a = [v['duo'][p]['asset_id'] for p in 'abc' if 'duo' in v and p in v['duo']] if 'duo' in v else ([v['asset_id']] if v.get('asset_id') else [])
        slots.append((s, k, a))
H = {k: int(v['dhash'], 16) for k, v in V.items()}
use = collections.defaultdict(list)
for j, (s, k, a) in enumerate(slots):
    for x in a: use[x].append((j, s, k))
bad = 0
for x, us in use.items():
    if len(us) > 5: print('CAP', x, len(us), [u[2] for u in us]); bad += 1
    for p in range(len(us)):
        for q in range(p + 1, len(us)):
            if us[q][0] - us[p][0] < 3 or us[q][1] - us[p][1] < 20: print('LOCK', x, us[p][2], us[q][2]); bad += 1
ids = list(use)
for p in range(len(ids)):
    for q in range(p + 1, len(ids)):
        a, b = ids[p], ids[q]
        if bin(H[a] ^ H[b]).count('1') <= 10:
            for u in use[a]:
                for w in use[b]:
                    if abs(u[0] - w[0]) < 10: print('NEAR', a, u[2], b, w[2]); bad += 1
print('problems', bad, 'slots', len(slots))
