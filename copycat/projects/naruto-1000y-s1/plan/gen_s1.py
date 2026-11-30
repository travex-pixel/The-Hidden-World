"""Generates copycat/projects/naruto-1000y-s1/shot_overrides.json (picture plan source)."""
import json, copy
P='/home/user/The-Hidden-World/copycat/projects/naruto-1000y-s1/'
base=json.load(open(P+'shot_overrides.json')) if False else None
cfg=json.load(open('/tmp/claude-0/-home-user-The-Hidden-World/34309135-d8a6-5aa6-94f3-9e908abc2fc8/scratchpad/cfg_base.json'))
wlab=json.load(open(P+'whitelist.json'))
C=cfg['_config']
C['avg_by_chapter']={"cold_open":4.6,"ch1":4.8,"ch2":4.6,"ch3":5.4,"ch4":4.4}
C['cold_avg']=4.6
C['wl']['reuse_cap']=5
C['scoreboard']={"start_years":None,"label":"YEARS TRAINED","align":"landing"}
C['wl']['windows']={
 "kakashi":["b003","b152..b192"],"sakura":["b152..b192"],"team7":["b152..b192"],
 "sasuke":["b072..b075","b152..b192"],"mizuki":["b026..b036"],
 "minato":["b005","b113..b134","b145..b147"],"kushina":["b113..b134","b145..b147"],
 "kurama":["b189..b192"],"orochimaru":["b005"],"hiruzen":["b093..b192","b005"],
 "iruka":["b024..b049","b079..b090","b093","b100"] ,
}
fl=[k for k,L in wlab.items() if k!='_note' and L.get('flashback') and set(L.get('who',[]))&{'minato','kushina'}]
fo={k:["b113..b134","b145..b147"] for k in fl}
for k,L in wlab.items():
    if k!='_note' and 'kurama' in L.get('who',[]): fo[k]=["b189..b192"]
for k in ['nr_0346','nr_0402','nr_1718','nr_1791','nr_0550','nr_1186','nr_1241','nr_2292','nr_0692','nr_1825','nr_1082','nr_0921']:
    fo[k]=["b135..b192"] if k not in fo else fo[k]
for k in ['nr_0431','nr_0438','nr_0476','nr_0174','nr_1502','nr_1552','nr_1051','nr_0889','nr_0893','nr_1874']: fo[k]=['b192']
C['wl']['frame_only']=fo
C['wl']['beats'].update({
 "b113..b134":{"scenes":["hokage_office","archive_library","object","neutral_portrait","parents_flashback"],"who":["naruto","naruto_clones","hiruzen","minato","kushina"]},
 "b145..b147":{"scenes":["training_ground","parents_flashback","object"]},
 "b189..b192":{"scenes":["seal_mindscape","object","neutral_portrait"],"time":"night","who":["naruto","kurama"]},
 "b072..b075":{"scenes":["training_ground","neutral_portrait","village_day"],"who":["naruto","sasuke","naruto_clones"]},
})
C['cut_n']={}
C['wl']['avoid']=['nr_0431','nr_0174','nr_0476','nr_1502','nr_1552','nr_1051','nr_0889','nr_0893','nr_1874']
C['grid_plan']=[]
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
    """a / b / c = (asset, (x,y,zoom), SPEAKER|None[, grade])"""
    def P_(t):
        d={"asset_id":t[0],"crop":{"x":t[1][0],"y":t[1][1],"zoom":t[1][2]}}
        if t[2]: d["speaker"]=t[2]
        if len(t)>3 and t[3]: d["grade"]=t[3]
        return d
    d={"variant":variant,"big":big,"react":react}; d.update(kw)
    d["a"]=P_(a); d["b"]=P_(b)
    if c: d["c"]=P_(c)
    OV[key]={"duo":d}
exec(open('/tmp/claude-0/-home-user-The-Hidden-World/34309135-d8a6-5aa6-94f3-9e908abc2fc8/scratchpad/plan_s1.py').read())
order=[b['id'] for ch in json.load(open(P+'script.json'))['chapters'] for b in ch['beats']]
for run in C['grid_plan']:
    for e in run['cuts']:
        a,_,z=e['b'].partition('..'); i0=order.index(a); i1=order.index(z) if z else i0
        for bid in order[i0:i1+2]: C['cut_n'].setdefault(bid,1)
for k in OV:
    b,_,i=k.partition('#'); n=int(i.split('.')[0])+1
    if b not in C['cut_n']: C['cut_n'][b]=1
    if C['cut_n'][b]!=0 and C['cut_n'][b]<n: C['cut_n'][b]=n
out=dict(cfg); out.update(OV)
json.dump(out,open(P+'shot_overrides.json','w'),indent=1)
print(len(OV),'overrides')
