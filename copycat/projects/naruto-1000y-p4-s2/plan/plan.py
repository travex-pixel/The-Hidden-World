import json,sys
from pathlib import Path
PROJ = Path(__file__).resolve().parent.parent       # copycat/projects/<id>
ROOT = PROJ.parents[2]
PID = PROJ.name
sys.path.insert(0,str(ROOT))
from copycat import mapper
edit,rep=mapper.run(PID,False,write=False,previous='none')   # shot timebase: solve fresh while building the picture
sc=json.load(open(str(PROJ/'script.json')))
tx={b['id']:b['text'] for c in sc['chapters'] for b in c['beats']}
for s in edit['shots']:
    if s['type']=='card': print(s['id'],'CARD'); continue
    a=s.get('asset_id') or ('+'.join(p['asset_id'][3:] for p in s.get('panels',[])) if s.get('panels') else (s.get('bg_asset_id') or ''))
    c=s.get('crop') or {}
    print(s['id'],'%.1f-%.1f'%(s['start'],s['end']),s.get('key',''),s['type'][:4],a,'z%.1f'%c.get('zoom',1) if c else '',s.get('layout','')[:4],s.get('grade','') or '',s.get('speaker','')[:5],'|',tx.get(s['beat_id'],'')[:48])
print(rep['shots'],rep['avg_cut_s'],rep['unique_assets'],rep['max_uses_of_one_asset'])
