import json,sys,collections
sys.path.insert(0,'/home/user/The-Hidden-World')
from copycat import mapper
edit,rep=mapper.run('naruto-sharingan-s3',False,write=False)
for w in rep['warnings']:
    if 'absorbed' not in w: print('W',w[:170])
print(rep['shots'],rep['avg_cut_s'],rep['unique_assets'],rep['max_uses_of_one_asset'],'viol',rep.get('repetition_violations'),'dupcrop',rep['repeated_asset_crop'])
print(str(rep.get('repetition_detail'))[:800])
u=collections.defaultdict(list)
for s in edit['shots']:
    if s['type']=='still' and s.get('asset_id'): u[s['asset_id']].append((s['start'],s['id'],'s'))
    if s['type']=='duo':
        for p in s['panels']: u[p['asset_id']].append((s['start'],s['id'],'d'))
for a,v in sorted(u.items()):
    v.sort()
    for x,y in zip(v,v[1:]):
        if y[0]-x[0]<45: print('GAP45',a,'%.0f %s -> %.0f %s'%(x[0],x[1],y[0],y[1]))
    if len(v)>5: print('CAP',a,len(v))
longs=[(round(s['end']-s['start'],1),s['id'],s.get('beat_id')) for s in edit['shots'] if s['end']-s['start']>7.5 and s['type']!='card']
print('long',longs)
