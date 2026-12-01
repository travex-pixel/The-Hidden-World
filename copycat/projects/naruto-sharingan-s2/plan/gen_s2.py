"""Generates copycat/projects/naruto-sharingan-s2/shot_overrides.json from plan_s2.py. Run: python gen_s2.py"""
import json
P='/home/user/The-Hidden-World/copycat/projects/naruto-sharingan-s2/'
HERE=P+'plan/'
cfg=json.load(open(HERE+'cfg_base.json'))
C=cfg['_config']
C['avg_by_chapter']={"cold_open":4.4,"ch5":4.8,"ch6":4.8,"ch7":4.6,"ch8":4.8}
C['lock_seconds']=15; C['lock_shots']=3; C['avg_shot_s']=5.0; C['max_shot']=10.5
C['scoreboard']={"start_years":61,"label":"JUTSU COPIED","moment_text":"1,000 JUTSU","align":"landing"}
C['wl']['reuse_cap']=5; C['wl']['min_gap_s']=15; C['wl']['grid_faces']='auto'
EYE=["b004..b032","b057..b060","b078..b087","b100..b120","b133","b157..b170","b176..b192"]
wl=json.load(open(P+'whitelist.json'))
C['wl']['frame_only']={k:EYE for k in wl if k.startswith('ns_')}
C['wl']['frame_only'].update({'nr_0653':["b011","b019"],**{k:["b017..b022"] for k in ["nr_0813","nr_1430","nr_1515","nr_1159","nr_0924"]},
  "nr_0863":["b015"],"nr_0999":["b014"],"nr_1468":["b014"],"nr_0755":["b176..b204"],"nr_0220":["b176..b184"],"nr_0599":["b152..b154"],
  "nr_2358":["b209"],"nr_1557":["b209"],**{k:["b205..b209"] for k in ["nr_2368","nr_1158","nr_1235","nr_2371","nr_1528","nr_2308","nr_0922"]}})
NOEYE=["b001..b023","b025..b113","b115..b132","b134..b209"]
CROWD={'nr_0534','nr_1061','nr_1109','nr_0029','nr_0010','nr_0065','nr_0084','nr_0238'}
for k,v in wl.items():
    if k.startswith('nr_') and k not in C['wl']['frame_only'] and k not in CROWD and set(v.get('who',[]))&{'naruto','naruto_clones'}:
        C['wl']['frame_only'][k]=NOEYE
C['wl']['windows']={}
C['wl']['avoid']=['ns_0002','nr_0402','nr_0346']
C['wl']['beats']={
 "b001..b039":{"scenes":["seal_mindscape","uchiha_flashback","parents_flashback","object","neutral_portrait","village_day"],"time":"interior"},
 "b040..b041":{"time":"day"},
 "b042..b094":{"time":"day"},
 "b095..b141":{"time":"mist"},
 "b142..b151":{"time":"day"},
 "b152..b204":{"time":"mist"},
 "b205..b206":{"time":"day"},
 "b207..b209":{"time":"interior"},
}
C['wl']['chapters']={"ch5":{"scenes":["seal_mindscape","uchiha_flashback","parents_flashback","object","neutral_portrait","village_day","training_ground"],"time":"interior"},
 "ch6":{"scenes":["training_ground","neutral_portrait","object","hokage_office","village_day"],"time":"day"},
 "ch7":{"scenes":["bridge_battle_mist","shore_fight","training_ground","neutral_portrait","object","woods_morning"],"time":"mist"},
 "ch8":{"scenes":["bridge_battle_mist","ice_mirrors","woods_morning","gato_office","neutral_portrait","object","danzo_room","road_day"],"time":"mist"}}
C['cut_n']={}; C['grid_plan']=[]; C['extra_inserts']={}
OV={}
def cn(**kw):
    for k,v in kw.items(): C['cut_n'][k]=v
def grid(*cuts): C['grid_plan'].append({"cuts":list(cuts)})
def g(k,b,f=None):
    d={"k":k,"b":b}
    if f: d["f"]=f
    return d
def pin(key,a,c=None,grade='-',layout=None,**kw):
    d={"asset_id":a}
    if c: d["crop"]={"x":c[0],"y":c[1],"zoom":c[2]}; d["layout"]=layout or "fill_force"
    elif layout: d["layout"]=layout
    if grade!='-': d["grade"]=grade
    d.update(kw); OV[key]=d
def duo(key,variant,a,b,c=None,big=0,react=0.4,**kw):
    def P_(t):
        d={"asset_id":t[0],"crop":{"x":t[1][0],"y":t[1][1],"zoom":t[1][2]}}
        if t[2]: d["speaker"]=t[2]
        if len(t)>3 and t[3]: d["grade"]=t[3]
        return d
    d={"variant":variant,"big":big,"react":react}; d.update(kw)
    d["a"]=P_(a); d["b"]=P_(b)
    if c: d["c"]=P_(c)
    OV[key]={"duo":d}
exec(open(HERE+'plan_s2.py').read())
sc=json.load(open(P+'script.json'))
order=[b['id'] for ch in sc['chapters'] for b in ch['beats']]
for run in C['grid_plan']:
    for e in run['cuts']:
        a,_,z=e['b'].partition('..'); i0=order.index(a); i1=order.index(z) if z else i0
        for bid in order[i0:i1+1]: C['cut_n'].setdefault(bid,1)
for k in OV:
    b,_,i=k.partition('#'); n=int(i.split('.')[0])+1
    if b not in C['cut_n']: C['cut_n'][b]=1
    if C['cut_n'][b]!=0 and C['cut_n'][b]<n: C['cut_n'][b]=n
miss=[b for b in order if b not in C['cut_n']]
print('beats without cn:',miss)
out=dict(cfg); out.update(OV)
json.dump(out,open(P+'shot_overrides.json','w'),indent=1)
print(len(OV),'overrides')
