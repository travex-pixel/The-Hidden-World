"""Builds ../whitelist.json from the hand-verified labels of earlier projects + labels for the new frames (looked at on contact sheets)."""
import json, glob
from pathlib import Path
from PIL import Image
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
IMG = ROOT / 'assets/cache/naruto/images'
U = {}
for p in sorted(glob.glob(str(ROOT / 'copycat/projects/*/whitelist.json'))):
    for k, v in json.load(open(p)).items():
        if k != '_note' and k not in U: U[k] = v
old = [k for k in json.load(open(ROOT / 'copycat/projects/naruto-1000y-s1/whitelist.json')) if k != '_note']
EXCL = set('''nr_0346 nr_0402 nr_1718 nr_1791 nr_0550 nr_1186 nr_1241 nr_2292 nr_0692 nr_1825 nr_1082 nr_0921
nr_0431 nr_0174 nr_0476 nr_1502 nr_1552 nr_1051 nr_0889 nr_0893 nr_0314 nr_0577 nr_0602 nr_0637 nr_0639 nr_0667 nr_0671
nr_0696 nr_0749 nr_0797 nr_0813 nr_0823 nr_0924 nr_0926 nr_0992 nr_0999 nr_1159 nr_1182 nr_1189 nr_1278 nr_1408 nr_1430 nr_1468
nr_1515 nr_1533 nr_1664 nr_1707 nr_0863 nr_0950 nr_0714 nr_0782 nr_0060 nr_0225 nr_0239 nr_0467'''.split())
EXTRA = '''nr_0449 nr_0450 nr_0215 nr_0549 nr_0478 nr_0699 nr_0719 nr_0039 nr_0070 nr_0036 nr_0316 nr_0587 nr_1557 nr_1158 nr_1235
nr_0494 nr_1917 nr_1955 nr_0148 nr_0712 nr_2383 nr_1624 nr_0904 nr_1265 nr_1311 nr_2387 nr_2366 nr_2357 nr_1141 nr_0594
nr_0546
nr_0339 nr_0357 nr_0146 nr_0041 nr_0172 nr_0144 nr_1493 nr_0845 nr_0090 nr_1610 nr_0002 nr_0094 nr_0220 nr_0482 nr_1185 nr_0111 nr_1056 nr_1547 nr_0230 nr_0874 nr_1874 nr_0911'''.split()
ids = [k for k in old if k not in EXCL] + [k for k in EXTRA if k not in old]
W = {'_note': 'naruto-sharingan-s1: hand-verified frames (picture editor pass); labels per copycat/whitelist.py'}
for k in ids:
    if k in U: W[k] = {a: b for a, b in U[k].items()}
def L(scene, time, who, expr='neutral', scale='medium', night=False, note='', **kw):
    d = dict(scene=scene, time=time, who=who, expression=expr, scale=scale, ok_as_night=night, note=note); d.update(kw); return d
NEW = {
 'nr_0148': L('hospital', 'interior', ['naruto'], 'sad', 'medium', False, 'hospital window, Naruto looking in at a bedridden person (stand-in for the hospital room)'),
 'nr_2348': L('uchiha_flashback', 'interior', ['itachi'], 'calm', 'medium', True, 'young Itachi (ANBU hairband) touches little Sasuke forehead, interior'),
 'nr_2350': L('uchiha_flashback', 'day', ['itachi'], 'calm', 'medium', True, 'young Itachi, Sasuke and Shisui on a porch, flashback colour'),
 'nr_2351': L('uchiha_flashback', 'day', [], 'neutral', 'wide', True, 'Uchiha clan gathered under the crest, wide'),
 'nr_2352': L('uchiha_flashback', 'day', ['itachi'], 'calm', 'medium', True, 'young Itachi with Shisui, forest'),
 'nr_2353': L('uchiha_flashback', 'night', ['itachi'], 'sad', 'closeup', True, 'young Itachi face, dark teal night, sad', focus=[0.5, 0.5]),
 'nr_2354': L('uchiha_flashback', 'day', ['itachi'], 'calm', 'medium', True, 'Itachi and Shisui, forest'),
 'nr_2358': L('root_base', 'day', ['danzo'], 'grim', 'closeup', True, 'Danzo arm covered in Sharingan eyes, bandaged face', focus=[0.5, 0.45]),
 'nr_2359': L('root_base', 'day', ['danzo'], 'grim', 'medium', True, 'Danzo bare arm, ominous'),
 'nr_2360': L('uchiha_flashback', 'night', ['shisui'], 'calm', 'closeup', True, 'Shisui with crow, close-up, night', focus=[0.35, 0.45]),
 'nr_2361': L('uchiha_flashback', 'night', ['shisui'], 'hurt', 'closeup', True, 'Shisui, bleeding eye, close-up, night', focus=[0.5, 0.4]),
 'nr_2362': L('root_base', 'day', ['danzo', 'root'], 'grim', 'medium', True, 'Danzo with a Root agent, medium'),
 'nr_2363': L('uchiha_flashback', 'interior', ['shisui'], 'calm', 'closeup', True, 'Shisui Sharingan close-up', focus=[0.5, 0.45]),
 'nr_2364': L('uchiha_flashback', 'dusk', ['itachi', 'shisui'], 'calm', 'medium', True, 'Itachi and Shisui, dusk, medium'),
 'nr_2367': L('uchiha_flashback', 'interior', ['shisui'], 'calm', 'closeup', True, 'Shisui one eye close-up, blue ray background', focus=[0.5, 0.45]),
 'nr_2368': L('root_base', 'day', ['danzo', 'root'], 'grim', 'medium', True, 'Danzo flanked by two masked Root agents'),
 'nr_2371': L('root_base', 'night', ['root'], 'neutral', 'wide', True, 'Root base hall, masked cloaked agents, night'),
 'nr_2372': L('uchiha_flashback', 'day', [], 'neutral', 'medium', True, 'Uchiha police-style line'),
 'nr_2373': L('uchiha_flashback', 'night', ['shisui'], 'grim', 'closeup', True, 'Shisui face, serious, night', focus=[0.5, 0.5]),
 'nr_2374': L('uchiha_flashback', 'day', ['itachi'], 'happy', 'medium', True, 'young Itachi and Sasuke smiling, bright flashback'),
 'nr_2375': L('seal_mindscape', 'night', ['kurama'], 'angry', 'medium', False, 'fox outline red, red eye, night forest'),
 'nr_2378': L('seal_mindscape', 'interior', ['kurama'], 'angry', 'closeup', False, 'Kurama face in red-bar cage, profile'),
 'nr_2379': L('seal_mindscape', 'interior', ['kurama'], 'grin', 'wide', False, 'Kurama grin over a tiny Naruto'),
 'nr_2380': L('seal_mindscape', 'interior', ['kurama'], 'angry', 'wide', False, 'Kurama gripping bars, Naruto small below'),
 'nr_2381': L('seal_mindscape', 'interior', ['kurama'], 'neutral', 'wide', False, 'red cage dark, Naruto tiny, eyes in the dark'),
 'nr_2382': L('seal_mindscape', 'interior', ['kurama'], 'angry', 'medium', False, 'Kurama behind red bars, tails'),
 'nr_2383': L('hospital', 'interior', ['kakashi'], 'calm', 'wide', False, 'hospital room, Kakashi in the bed, Tsunade and Jiraiya (crop to bed / empty parts)'),
 'nr_0914': L('village_day', 'day', [], 'neutral', 'wide', False, 'Leaf village rooftops, bright aerial'),
 'nr_0220': L('neutral_portrait', 'day', ['naruto', 'sasuke'], 'calm', 'medium', True, 'Naruto (left) and Sasuke face-off; CROP NARUTO ONLY (Sasuke eyes are red in the source)', crop_only={'x': 0.3, 'y': 0.36, 'zoom': 1.9}),
 'nr_0482': L('neutral_portrait', 'night', ['naruto'], 'hurt', 'medium', True, 'Naruto hurt in the rain, dark, someone behind him'),
 'nr_1185': L('neutral_portrait', 'day', ['naruto'], 'calm', 'medium', True, 'Naruto calm in the forest with a girl at right (crop Naruto)'),
 'nr_1056': L('neutral_portrait', 'day', ['naruto'], 'serious', 'closeup', True, 'Naruto with goggles, serious'),
 'nr_1547': L('neutral_portrait', 'day', ['naruto'], 'shout', 'closeup', True, 'Naruto grimace, motion blur'),
 'nr_0230': L('neutral_portrait', 'day', ['naruto'], 'serious', 'closeup', True, 'Naruto narrow serious, Anko and others around'),
 'nr_0874': L('neutral_portrait', 'day', ['naruto', 'sasuke'], 'angry', 'medium', True, 'Sasuke grabs Naruto collar, profile'),
 'nr_0094': L('neutral_portrait', 'day', ['naruto'], 'angry', 'closeup', True, 'Naruto furious close-up, forest, Sakura beside (crop Naruto)'),
 'nr_2357': L('uchiha_flashback', 'day', [], 'neutral', 'closeup', True, 'crow with red Sharingan eye, extreme close-up', focus=[0.45, 0.35]),
}
for k, v in NEW.items(): W[k] = v
# corrections to labels from older projects
W['nr_0892'].update({'scene': 'village_day', 'ok_as_night': True, 'note': 'little Naruto alone on the swing, kids watching'})
W['nr_1624'] = L('village_day', 'day', [], 'sad', 'wide', True, 'empty swing at the Academy gate')
W['nr_0904'] = L('village_night', 'night', ['villagers'], 'angry', 'wide', True, "villagers' hateful red-eyed glares (Naruto's childhood), dark")
W['nr_1955'] = L('village_night', 'night', ['itachi'], 'neutral', 'wide', True, 'lone dark figure before the Uchiha police building under the moon', focus=[0.5, 0.55])
W['nr_1917'] = L('village_night', 'night', [], 'neutral', 'wide', True, 'full moon and pole silhouette, red sky (Uchiha night)', focus=[0.5, 0.45])
W['nr_0494'] = L('uchiha_flashback', 'interior', [], 'neutral', 'medium', True, 'Uchiha shrine room with crest and two flames', focus=[0.5, 0.5])
W['nr_1557'] = L('root_base', 'interior', ['danzo'], 'grim', 'closeup', True, 'Danzo lifting the bandage, Sharingan eye', focus=[0.45, 0.4])
W['nr_1158'] = L('root_base', 'interior', ['danzo', 'root'], 'grim', 'medium', True, 'Danzo with hooded Root')
W['nr_1235'] = L('root_base', 'interior', ['danzo', 'root'], 'grim', 'wide', True, 'Danzo seated before the Root agents')
W['nr_0316'] = L('hokage_office', 'night', ['hiruzen', 'danzo'], 'sad', 'medium', True, 'Hiruzen and Danzo, blue night')
for k in ('nr_1265', 'nr_1311', 'nr_2387', 'nr_2366'):
    W[k] = L('object', 'day', [], 'neutral', 'closeup', True, 'Sharingan eye close-up', focus=[0.5, 0.5])
W['nr_0168']['who'] = []
# Naruto ns_ frames (edited eye, left eye red) - labelled from their sources
V = {a['id']: a for a in json.load(open(ROOT / 'assets/cache/naruto/vault.json'))['assets']}
sf = json.load(open(P / 'sharingan_frames.json'))['frames']
SKIP = {'ns_0002', 'ns_0003', 'ns_0007', 'ns_0010', 'ns_0014', 'ns_0018', 'ns_0021'}      # Rasengan / rubber-ball frames and a tiny one
for f in sf:
    nid, src = f['id'], f['src']
    if nid not in V or nid in SKIP: continue
    s = dict(U.get(src) or W.get(src) or NEW.get(src) or {})
    d = L(s.get('scene', 'neutral_portrait'), s.get('time', 'day'), ['naruto'], s.get('expression', 'neutral'), s.get('scale', 'closeup'), True,
          'SHARINGAN-EDIT left eye red: ' + f.get('note', ''))
    for key in ('focus', 'crop_only', 'faces', 'clone_points'):
        if key in s: d[key] = s[key]
    W[nid] = d
for k, v in W.items():
    if k == '_note': continue
    if v.get('who') and set(v['who']) <= {'naruto', 'naruto_clones'}: v['ok_as_night'] = True      # day frames may be night-graded (clone grids, pins)
    f = IMG / (k + '.jpg')
    if f.exists():
        im = Image.open(f); v['w'], v['h'] = im.size
    else: v.setdefault('w', 1440); v.setdefault('h', 1080)
json.dump(W, open(P / 'whitelist.json', 'w'), indent=1)
print(len(W) - 1, 'frames;', sum(1 for k in W if k.startswith('ns_')), 'eye frames')
