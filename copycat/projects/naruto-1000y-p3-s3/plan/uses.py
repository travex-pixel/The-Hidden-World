import json,sys,collections
from pathlib import Path
PROJ = Path(__file__).resolve().parent.parent       # copycat/projects/<id>
ROOT = PROJ.parents[2]
PID = PROJ.name
e=json.load(open(str(PROJ/'edit.json')))
u=collections.defaultdict(list)
for s in e['shots']:
    def add(a,c,kind):
        u[a].append((round(s['start']),s.get('key') or s['id'],kind,(c.get('x'),c.get('y'),c.get('zoom')) if c else None))
    if s['type']=='still' and s['asset_id']: add(s['asset_id'],s.get('crop'),'s')
    if s['type']=='duo':
        for p in s['panels']: add(p['asset_id'],p.get('crop'),'d')
    if s['type']=='clone_grid':
        for p in s['panels']: u['GRID:'+p['asset_id']].append((round(s['start']),s['id']))
lim=int(sys.argv[1]) if len(sys.argv)>1 else 5
for a,v in sorted(u.items(),key=lambda kv:-len(kv[1])):
    if a.startswith('GRID') : continue
    if len(v)>=lim: print(a,len(v),[ (t,k,kd) for t,k,kd,c in v])
dups=collections.Counter()
for a,v in u.items():
    if a.startswith('GRID'):continue
    cs=collections.Counter(c for *_,c in v)
    for c,n in cs.items():
        if n>1: print('DUPCROP',a,c,[(t,k) for t,k,kd,cc in v if cc==c])
