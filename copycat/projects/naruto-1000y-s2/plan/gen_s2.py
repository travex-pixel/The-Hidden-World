"""Generates copycat/projects/naruto-1000y-s2/shot_overrides.json (picture plan source). Run: python gen_s2.py"""
import json
P='/home/user/The-Hidden-World/copycat/projects/naruto-1000y-s2/'
HERE=P+'plan/'
cfg=json.load(open(HERE+'cfg_base.json'))
C=cfg['_config']
C['avg_by_chapter']={"cold_open":4.4,"ch1":4.8,"ch2":4.6,"ch3":5.0,"ch4":4.6}
C['cold_avg']=4.4
C['lock_seconds']=15
C['lock_shots']=3
C['wl']['min_gap_s']=15
C['avg_shot_s']=5.0
C['max_shot']=10.5
C['wl']['reuse_cap']=5
C['scoreboard']={"start_years":13,"label":"YEARS TRAINED","align":"landing"}
C['wl']['windows']={}
C['wl']['frame_only']={
 **{k:["b116..b148"] for k in ["nr_0346","nr_0402","nr_0550","nr_0951","nr_1186","nr_1241","nr_1718","nr_1791"]},
 "nr_0544":["b123..b134"],"nr_0174":["b146..b148"],"nr_0913":["b141..b143"],"nr_1073":["b138..b143"],
 "nr_0619":["b101..b148"],"nr_0263":["b138..b143"],
}
C['wl']['beats'].update({
 "b035..b047":{"time":"day"},
 "b048..b070":{"time":"mist"},
 "b076..b087":{"time":"night","scenes":["woods_morning","neutral_portrait","tazuna_house"],"graded_scenes":["woods_morning","neutral_portrait"],"who":["naruto","haku","iruka"]},
 "b088..b092":{"time":"lamp","scenes":["gato_office","object","neutral_portrait"],"who":["naruto_clones","gato","naruto"]},
 "b093..b101":{"time":"day"},
 "b072":{"time":"mist"},"b102":{"time":"mist"},
 "b138..b145":{"time":"day"},
 "b146..b148":{"time":"interior","scenes":["classroom_academy","hokage_office","exam_hall","neutral_portrait"],"who":["naruto","naruto_clones","sakura","iruka"]},
})
C['wl']['avoid']=['nr_0431','nr_0438','nr_0455','nr_0476','nr_0007','nr_0206','nr_0497','nr_0624','nr_1051','nr_1141']
C['cut_n']={}
C['grid_plan']=[]
C['extra_inserts']={}
OV={}
INSV={}
def view(key,**kw): INSV[key]={'view':kw}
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
LR=[
 {"date":"02 MAR","item":"Harbour dues, quarter","amount":"48,000"},
 {"date":"02 MAR","item":"Timber for the bridge works","amount":"126,500"},
 {"date":"03 MAR","item":"Hired swords, retainer","amount":"92,000"},
 {"date":"03 MAR","item":"Rope, nails, pitch","amount":"17,300"},
 {"date":"04 MAR","item":"Dock labour, week 1","amount":"33,800"},
 {"date":"04 MAR","item":"Zabuza Momochi. Disposal. No payment.","amount":"-","paid":False},
 {"date":"05 MAR","item":"Lamp oil, warehouse","amount":"2,150"},
 {"date":"05 MAR","item":"Cartage, east road","amount":"12,400"},
]
def ins(beat,spec):
    if spec.get("rows")=="LEDGER": spec["rows"]=LR
    C['extra_inserts'][beat]=spec
exec(open(HERE+'plan_s2.py').read())
sc=json.load(open(P+'script.json'))
order=[b['id'] for ch in sc['chapters'] for b in ch['beats']]
for run in C['grid_plan']:
    for e in run['cuts']:
        a,_,z=e['b'].partition('..'); i0=order.index(a); i1=order.index(z) if z else i0
        for bid in order[i0:i1+2]: C['cut_n'].setdefault(bid,1)
for k in OV:
    b,_,i=k.partition('#'); n=int(i.split('.')[0])+1
    if b not in C['cut_n']: C['cut_n'][b]=1
    if C['cut_n'][b]!=0 and C['cut_n'][b]<n: C['cut_n'][b]=n
out=dict(cfg); out.update(OV); out.update(INSV)
json.dump(out,open(P+'shot_overrides.json','w'),indent=1)
print(len(OV),'overrides')
