"""Builds whitelist.json for naruto-sharingan-s2: old hand-verified 1000y-s2 labels + new frames (looked at on contact sheets)."""
import json
R='/home/user/The-Hidden-World/'
old=json.load(open(R+'copycat/projects/naruto-1000y-s2/whitelist.json'))
vault={a['id']:a for a in json.load(open(R+'assets/cache/naruto/vault.json'))['assets']}
DROP=set("0346 0402 0431 0438 0455 0476 0497 0624 1051 1141 1718 1791 1241 0951 0239 0225 1383 0608 0633 0972 1039 1040 1054 1379 1818 0106 0105 2145 0263 1898 1899 2111".split())
DROP={'nr_'+d for d in DROP}
W={'_note':'naruto-sharingan-s2: 1000y-s2 hand-verified labels + frames looked at on contact sheets (picture editor pass)'}
for k,v in old.items():
    if k=='_note' or k in DROP: continue
    W[k]=v
def add(i,scene,time,who,expr='neutral',scale='medium',note='',night=False,**kw):
    a=vault[i]; d=dict(scene=scene,time=time,who=who,expression=expr,scale=scale,ok_as_night=night,note=note,w=a['width'],h=a['height'])
    d.update(kw); W[i]=d
# --- the cage
add('nr_2378','seal_mindscape','interior',['kurama'],'angry','closeup','Kurama profile in red bars',True,focus=[0.6,0.5])
add('nr_2380','seal_mindscape','interior',['kurama','naruto'],'angry','medium','Kurama gripping bars, Naruto tiny below',True,focus=[0.5,0.45])
add('nr_2381','seal_mindscape','interior',['naruto','kurama'],'neutral','wide','red cage, eye in the dark, Naruto tiny',True,focus=[0.5,0.55])
add('nr_2382','seal_mindscape','interior',['kurama'],'neutral','medium','Kurama behind red bars, tails',True)
add('nr_2379','seal_mindscape','interior',['kurama','naruto'],'grin','medium','Kurama grin over Naruto arms spread',True)
add('nr_2375','seal_mindscape','interior',['kurama'],'angry','closeup','fox outline red eye',True,focus=[0.55,0.4])
add('nr_0863','uchiha_flashback','night',['kurama'],'neutral','wide','fox controlled, figures below',True,flashback=True,focus=[0.4,0.35])
add('nr_0999','uchiha_flashback','night',['kurama'],'neutral','wide','fox under moon over ruined village',True,flashback=True)
add('nr_1468','uchiha_flashback','night',['kurama'],'neutral','wide','fox over burning village',True,flashback=True)
add('nr_1063','object','interior',[],'neutral','closeup','red Sharingan sphere',True)
add('nr_0653','uchiha_flashback','night',['masked_man','itachi'],'neutral','medium','masked man (left) and Itachi (right), forest night',True,flashback=True,focus=[0.25,0.5])
add('nr_0460','seal_mindscape','interior',['naruto'],'angry','closeup','Naruto fox-red eyes snarl',True,focus=[0.5,0.5])
# --- Kushina (flashback)
for i,e in (('nr_0813','gentle'),('nr_1430','gentle'),('nr_1515','grin'),('nr_1159','gentle')):
    add(i,'parents_flashback','day',['kushina'],e,'closeup','Kushina face',False,flashback=True,focus=[0.5,0.4])
add('nr_0924','parents_flashback','interior',['kushina'],'gentle','medium','Kushina with baby Naruto',False,flashback=True)
# --- Sharingan close-ups (real)
add('nr_0168','object','day',['kakashi'],'neutral','closeup','Kakashi Sharingan with scar, extreme close-up',True,focus=[0.5,0.5])
add('nr_2387','object','interior',[],'neutral','closeup','Sharingan eye close-up',True)
add('nr_2388','object','interior',[],'neutral','closeup','Sharingan eye wide',True)
add('nr_2389','object','interior',[],'neutral','closeup','Sharingan eye wide',True)
add('nr_1265','object','day',[],'neutral','closeup','Sharingan eye close-up',True)
add('nr_1311','object','day',[],'neutral','closeup','Sharingan eye close-up',True)
add('nr_0755','training_ground','night',['sasuke'],'angry','closeup','Sasuke red eyes (crop the eyes only)',True,focus=[0.5,0.3])
add('nr_0220','neutral_portrait','day',['naruto','sasuke'],'angry','medium','Naruto and Sasuke face off, Sasuke red eyes',True)
# --- Zabuza / Haku / bridge
add('nr_0599','bridge_battle_mist','mist',['haku','naruto'],'neutral','medium','Haku and Naruto in the mist',True,focus=[0.5,0.5])
add('nr_0131','shore_fight','mist',['kakashi','zabuza'],'neutral','medium','Kakashi and Zabuza clash in mist',True,fight=True)
add('nr_0689','bridge_battle_mist','mist',['kakashi','zabuza'],'neutral','medium','lightning flash between two fighters in mist',True,fight=True)
add('nr_0384','bridge_battle_mist','mist',[],'neutral','medium','foot and needles on the bridge',True)
add('nr_0591','bridge_battle_mist','mist',['haku','zabuza'],'neutral','medium','Haku carrying Zabuza',True)
add('nr_0328','bridge_battle_mist','mist',['zabuza'],'sad_cry','closeup','Zabuza wounded, tears',True)
add('nr_1046','bridge_battle_mist','mist',['zabuza','haku'],'sad_cry','medium','Zabuza holding Haku',True)
add('nr_1130','bridge_battle_mist','mist',['zabuza','haku'],'sad_cry','medium','Zabuza holding Haku',True)
add('nr_1642','bridge_battle_mist','mist',['zabuza','haku'],'sad_cry','medium','Zabuza and Haku, wounded',True)
add('nr_1048','bridge_battle_mist','mist',['zabuza'],'angry','closeup','Zabuza bandaged, scarred',True)
add('nr_1650','bridge_battle_mist','mist',['zabuza'],'angry','closeup','Zabuza wounded face',True)
add('nr_1562','bridge_battle_mist','mist',['zabuza'],'angry','closeup','Zabuza masked face close',True)
add('nr_0085','bridge_battle_mist','mist',['kakashi','zabuza'],'neutral','wide','small figures fighting in mist',True,fight=True)
add('nr_0022','ice_mirrors','mist',['naruto','sasuke'],'neutral','wide','Naruto and Sasuke inside the ice mirrors',True)
add('nr_0023','ice_mirrors','mist',['naruto','sasuke'],'tired_sick','medium','Sasuke and Naruto hurt, blue',True)
add('nr_0964','ice_mirrors','mist',['naruto','sasuke'],'tired_sick','medium','Sasuke and Naruto down with needles, blue',True)
add('nr_1155','ice_mirrors','mist',['sasuke'],'angry','medium','Sasuke low angle in the mirror reflections',True,focus=[0.3,0.4])
add('nr_0013','bridge_battle_mist','mist',['sasuke','zabuza','haku'],'angry','medium','blue lightning figures',True,fight=True)
add('nr_0069','bridge_battle_mist','mist',['kakashi'],'angry','medium','Lightning Blade blue bolts',True,fight=True)
add('nr_0212','bridge_battle_mist','mist',['kakashi'],'angry','medium','Kakashi Chidori close, headband',True,fight=True)
add('nr_1431','bridge_battle_mist','mist',[],'neutral','wide','blue lightning burst, small figures',True)
add('nr_0451','bridge_battle_mist','mist',['kakashi'],'neutral','wide','two lightning bolts meeting',True)
add('nr_1155','ice_mirrors','mist',['sasuke'],'angry','medium','Sasuke low angle in the mirror reflections',True,focus=[0.3,0.4])
add('nr_1096','gato_office','day',['gato'],'angry','medium','Gato blasted by light',False)
# --- Danzo / Root
add('nr_2358','danzo_room','interior',['danzo'],'angry','closeup','Danzo arm of Sharingan eyes',True,focus=[0.5,0.5])
add('nr_2368','danzo_room','interior',['danzo','root'],'neutral','medium','Danzo flanked by masked Root, dim',True,focus=[0.5,0.45])
add('nr_1557','danzo_room','interior',['danzo'],'angry','closeup','Danzo bandage lifted, Sharingan eye',True,focus=[0.6,0.4])
add('nr_1158','danzo_room','interior',['danzo','root'],'neutral','medium','Danzo with hooded Root, wooden room, dim',True,focus=[0.5,0.45])
add('nr_1235','danzo_room','interior',['danzo','root'],'neutral','wide','Danzo seated in front of Root cave',True,focus=[0.5,0.45])
add('nr_2371','danzo_room','interior',['root'],'neutral','wide','Root base hall masked cloaked agents night',True)
add('nr_1528','danzo_room','interior',['root'],'neutral','wide','Root masked agents dim',True)
add('nr_2308','road_day','day',['root'],'neutral','medium','four masked agents in forest',False,focus=[0.15,0.4])
add('nr_0922','road_day','day',['anbu'],'neutral','medium','ANBU cat mask in forest',False)
# --- clone crowds
add('nr_1061','forest_night_ep1','day',['naruto_clones'],'neutral','wide','huge clone army in forest',True,power='clones')
add('nr_1109','forest_night_ep1','day',['naruto_clones'],'neutral','wide','huge clone army around Naruto',True,power='clones')
add('nr_0029','forest_night_ep1','day',['naruto_clones'],'neutral','wide','clone army forest night',True,power='clones')
add('nr_0010','training_ground','day',['naruto_clones','sasuke'],'shout','wide','clone circle around Sasuke',False,fight=True,power='clones')
add('nr_0084','training_ground','day',['naruto_clones'],'shout','medium','clone pile impact',False,fight=True)
add('nr_0238','training_ground','day',['naruto_clones'],'shout','medium','clones with swords',False,fight=True)
# --- memorial / places
add('nr_0607','object','day',[],'neutral','medium','memorial stone',False)
add('nr_0695','object','day',[],'neutral','medium','small shrine under a great tree',False)
add('nr_0677','object','day',[],'neutral','medium','grave in the rain',True)
add('nr_0892','village_day','day',['naruto'],'sad_cry','wide','Naruto on the swing, kids watching',False,focus=[0.5,0.6])
add('nr_1624','village_day','day',[],'neutral','wide','empty swing at the Academy',False)
add('nr_2383','hokage_office','interior',['kakashi'],'neutral','medium','hospital bed (crop Kakashi only)',True)
add('nr_0041','training_ground','day',['sasuke'],'neutral','wide','Great Fireball explosion, tiny figures on a dock',False,fight=True)
add('nr_0129','training_ground','day',['kakashi','team7'],'neutral','medium','Kakashi hands in pockets, field, three kids from behind',False)
add('nr_0203','training_ground','day',['naruto','sasuke'],'angry','medium','Naruto and Sasuke grappling on a hill',False,fight=True)
add('nr_0240','training_ground','day',['naruto','sasuke'],'grin','medium','Sasuke and Naruto close, Naruto holds him',False)
add('nr_0622','woods_morning','day',['haku'],'neutral','closeup','Haku portrait with sparkles',False,focus=[0.5,0.45])
# --- Sharingan-edited Naruto (ns_), eye open: restricted by wl.frame_only
KEEP_NS={'ns_00'+x for x in '01 03 04 06 07 09 12 13 14 20 22 23 24 28'.split()}
NS=json.load(open(R+'copycat/projects/naruto-sharingan-s1/sharingan_frames.json'))['frames']
for f in NS:
    i=f['id']
    if i not in vault or i not in KEEP_NS: continue
    src=old.get(f['src']) or {}
    a=vault[i]
    d=dict(scene=src.get('scene','neutral_portrait'),time=src.get('time','day'),who=['naruto'],expression=src.get('expression','neutral'),
           scale=src.get('scale','closeup'),ok_as_night=True,note='SHARINGAN-EDIT '+f.get('note',''),w=a['width'],h=a['height'])
    e=f['eye']; d['faces']={'naruto':[round(e['cx'],3),round(min(e['cy']+0.08,0.9),3)]}; d['focus']=[round(e['cx'],3),round(e['cy']+0.05,3)]
    W[i]=d
for i,pts in (('nr_1061',[[0.2,0.3],[0.5,0.3],[0.8,0.3],[0.3,0.65],[0.7,0.65],[0.5,0.5]]),('nr_1109',[[0.2,0.3],[0.5,0.25],[0.8,0.3],[0.3,0.7],[0.7,0.7],[0.5,0.5]]),
              ('nr_0029',[[0.25,0.3],[0.5,0.3],[0.75,0.35],[0.3,0.7],[0.7,0.7]]),('nr_0010',[[0.15,0.3],[0.85,0.3],[0.2,0.75],[0.8,0.75],[0.5,0.9]])):
    W[i]['clone_points']=pts
json.dump(W,open(R+'copycat/projects/naruto-sharingan-s2/whitelist.json','w'),indent=1)
print(len(W))
