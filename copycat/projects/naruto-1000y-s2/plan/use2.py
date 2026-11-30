import sys,json,collections
sys.path.insert(0,'/home/user/The-Hidden-World')
from copycat import mapper
edit,rep=mapper.run('naruto-1000y-s2',False,write=False)
u=collections.defaultdict(list)
for s in edit['shots']:
    def add(a,c,kind):
        u[a].append((round(s['start']),s.get('key') or s['id'],kind,(round(c.get('x',0),2),round(c.get('y',0),2),round(c.get('zoom',1),2)) if c else None))
    if s['type']=='still' and s.get('asset_id'): add(s['asset_id'],s.get('crop'),'s')
    if s['type']=='duo':
        for p in s['panels']: add(p['asset_id'],p.get('crop'),'d')
lim=int(sys.argv[1]) if len(sys.argv)>1 else 4
for a,v in sorted(u.items(),key=lambda kv:-len(kv[1])):
    if len(v)>=lim: print(a,len(v),[(t,k) for t,k,kd,c in v])
for a,v in u.items():
    cs=collections.Counter(c for *_,c in v)
    for c,n in cs.items():
        if n>1: print('DUPCROP',a,c,[(t,k) for t,k,kd,cc in v if cc==c])
print(rep['shots'],rep['avg_cut_s'],len(u))
for x in rep['warnings']:
    if 'ignored' in x: print(x)
