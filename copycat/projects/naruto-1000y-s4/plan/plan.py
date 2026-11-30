import json,sys
sys.path.insert(0,'/home/user/The-Hidden-World')
from copycat import mapper
edit,rep=mapper.run('naruto-1000y-s4',False,write=False)
sc=json.load(open('/home/user/The-Hidden-World/copycat/projects/naruto-1000y-s4/script.json'))
tx={b['id']:b['text'] for c in sc['chapters'] for b in c['beats']}
for s in edit['shots']:
    if s['type']=='card': print(s['id'],'CARD'); continue
    a=s.get('asset_id') or ('+'.join(p['asset_id'][3:] for p in s.get('panels',[])) if s.get('panels') else (s.get('bg_asset_id') or ''))
    c=s.get('crop') or {}
    print(s['id'],'%.1f-%.1f'%(s['start'],s['end']),s.get('key',''),s['type'][:4],a,'z%.1f'%c.get('zoom',1) if c else '',s.get('layout','')[:4],s.get('grade','') or '',s.get('speaker','')[:5],'|',tx.get(s['beat_id'],'')[:48])
print(rep['shots'],rep['avg_cut_s'],rep['unique_assets'],rep['max_uses_of_one_asset'])
