"""Builds whitelist.json for naruto-sharingan-s4: kept frames from naruto-1000y-s4 + new hand-looked-at frames. Run: python3 plan/build_wl.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE) + '/'
ROOT = os.path.abspath(P + '../../../') + '/'
V = {a['id']: a for a in json.load(open(ROOT + 'assets/cache/naruto/vault.json'))['assets']}
OLD = json.load(open(ROOT + 'copycat/projects/naruto-1000y-s4/whitelist.json'))
KEEP = """0001 0002 0057 0060 0065 0073 0090 0141 0160 0161 0171 0172 0174 0211 0215 0222 0239 0248 0249 0356 0357 0362 0376 0389 0427 0428 0443
0452 0457 0471 0476 0478 0501 0534 0539 0540 0546 0549 0595 0598 0610 0633 0656 0702 0705 0707 0712 0778 0806 0814 0816 0827 0837 0845 0855 0897
0904 0907 0908 0927 0959 0991 1019 1054 1060 1069 1126 1137 1187 1194 1338 1351 1352 1366 1376 1380 1392 1409 1472 1480 1490 1535 1550 1601 1610 1616
1803 1870 2060 2111 2186 2224 2236 2238 2317 2345 2347 0010 0391 0483 0344""".split()
W = {"_note": "naruto-sharingan-s4: frames looked at by the picture editor (contact sheets with ids); kept from naruto-1000y-s4 + new"}
for k in KEEP:
    W['nr_' + k] = dict(OLD['nr_' + k])
def A(i, scene, time, who, expr, scale, note, **kw):
    a = V[i]
    d = dict(scene=scene, time=time, who=who, expression=expr, scale=scale, note=note, ok_as_night=kw.pop('night', False), w=a['width'], h=a['height'])
    d.update(kw); W[i] = d
# relabels of kept frames
W['nr_0010'].update(who=['naruto_clones', 'sasuke'], scene='training_ground', note='huge clone circle around Sasuke (night grade + eyes for the thousand)')
W['nr_0010']['ok_as_night'] = True
for k in ('nr_0534', 'nr_0065'): W[k]['ok_as_night'] = True
# ---- arena / Neji / Hyuga
A('nr_0930', 'arena', 'day', ['neji'], 'intense', 'closeup', 'Neji Byakugan close-up bandaged fist')
A('nr_0333', 'arena', 'day', ['neji'], 'intense', 'wide', 'Rotation dome, Neji small inside')
A('nr_0361', 'arena', 'day', ['neji', 'hinata'], 'neutral', 'wide', 'Neji and Hinata gentle fist, ring')
A('nr_1405', 'neutral_portrait', 'day', ['hinata'], 'shy', 'closeup', 'Hinata blushing hands clasped')
A('nr_1457', 'arena', 'day', ['neji', 'hinata'], 'intense', 'medium', 'Hinata and Neji face to face', maxz=1.5)
A('nr_1540', 'arena', 'day', ['neji', 'hinata'], 'neutral', 'wide', 'Neji Hinata and referee in ring', maxz=1.4)
A('nr_0551', 'hyuga_house', 'interior', ['neji'], 'neutral', 'medium', 'Hiashi bows before Neji (stand-in for Hiashi)', maxz=1.5)
A('nr_0456', 'hyuga_house', 'night', ['neji'], 'neutral', 'wide', 'Hyuga family gathered, man in black centre (stand-in for Hiashi seated)', flashback=True, maxz=1.5)
# ---- Sasuke vs Gaara
A('nr_0066', 'arena', 'day', ['sasuke', 'gaara'], 'intense', 'wide', 'Sasuke kicks sand armor in the arena, Gaara behind', fight=True)
A('nr_0138', 'arena', 'day', ['sasuke'], 'intense', 'medium', 'Sasuke charging, white lightning in his hand, dust', fight=True)
A('nr_0149', 'arena', 'day', ['sasuke', 'gaara'], 'tense', 'medium', 'Gaara and Sasuke face off, sand edge', fight=True)
A('nr_0154', 'arena', 'day', ['sasuke'], 'intense', 'medium', 'Sasuke against the sand sphere on the slope', fight=True)
A('nr_0208', 'arena', 'day', ['sasuke', 'gaara'], 'neutral', 'medium', 'Gaara, proctor and Sasuke at the start of the match')
A('nr_0618', 'arena', 'day', ['sasuke', 'gaara'], 'intense', 'wide', 'Sasuke lightning hand meets sand-armoured Gaara mid-air', fight=True)
A('nr_0732', 'arena', 'day', ['gaara'], 'pain', 'closeup', 'Gaara half-transformed cracked face, blood', maxz=1.5)
A('nr_0731', 'arena', 'dusk', ['gaara'], 'angry', 'closeup', 'Gaara dark glare against fire')
A('nr_0355', 'arena', 'day', ['gaara'], 'neutral', 'wide', 'Shukaku sand beast over forest', maxz=1.5)
A('nr_0422', 'arena', 'day', ['gaara'], 'neutral', 'medium', 'small Shukaku sand form in the trees')
A('nr_1428', 'neutral_portrait', 'day', ['gaara'], 'calm', 'closeup', 'Gaara calm face', maxz=1.5)
A('nr_1429', 'neutral_portrait', 'day', ['gaara'], 'calm', 'closeup', 'Gaara calm face pale', maxz=1.5)
A('nr_0335', 'arena', 'day', ['gaara'], 'neutral', 'medium', 'Gaara with sand arms out')
# ---- Sasuke / Sakura / Kakashi extras
A('nr_0220', 'neutral_portrait', 'day', ['naruto', 'sasuke'], 'serious', 'medium', 'Naruto and Sasuke face to face behind fence', maxz=1.5)
A('nr_0240', 'neutral_portrait', 'dusk', ['naruto', 'sasuke'], 'warm', 'medium', 'Naruto winks, Sasuke beside him, evening', maxz=1.5)
A('nr_0906', 'neutral_portrait', 'day', ['team7', 'kakashi', 'naruto', 'sasuke', 'sakura'], 'warm', 'medium', 'team photo Kakashi Sasuke Sakura Naruto', maxz=1.4)
A('nr_0404', 'interior', 'interior', ['sasuke'], 'hurt', 'medium', 'Sasuke lying hurt on a wooden floor, window above', maxz=1.4)
A('nr_1044', 'stands_asleep', 'day', ['sakura'], 'calm', 'medium', 'Sakura standing among drifting dark leaves', maxz=1.4)
A('nr_1047', 'stands_asleep', 'day', ['sakura'], 'neutral', 'medium', 'Sakura falling among feathers and leaves, sky', maxz=1.3)
A('nr_0914', 'establishing', 'day', [], 'calm', 'wide', 'Konoha rooftops aerial bright')
# ---- fox and cage
for i, n in (('nr_2378', 'Kurama profile red cage'), ('nr_2380', 'Kurama gripping bars, Naruto tiny below'), ('nr_2381', 'dark red cage, tiny Naruto'), ('nr_2382', 'Kurama behind red bars tails')):
    A(i, 'seal_mindscape', 'interior', ['kurama'], 'angry', 'wide', n, maxz=1.6)
A('nr_0953', 'seal_mindscape', 'interior', ['naruto', 'kurama'], 'intense', 'wide', 'Naruto in a ball of red chakra (fox chakra)', frame_note='red chakra only after b106')
A('nr_0477', 'arena', 'day', ['naruto'], 'intense', 'medium', 'Naruto standing in a ring of red chakra', maxz=1.5)
A('nr_2375', 'seal_mindscape', 'night', ['kurama'], 'angry', 'wide', 'fox outline red eye, night')
# ---- Itachi / Kisame / crows
A('nr_2349', 'road_day', 'day', ['itachi', 'kisame'], 'neutral', 'wide', 'Itachi and Kisame in straw hats, rain', maxz=1.6)
A('nr_2355', 'neutral_portrait', 'day', ['itachi', 'kisame'], 'neutral', 'medium', 'Itachi and Kisame on grass, no hats', maxz=1.5)
A('nr_2390', 'road_day', 'day', ['kisame'], 'neutral', 'medium', 'Kisame with Samehada on shoulder, sky', maxz=1.5)
A('nr_2356', 'road_day', 'day', ['itachi'], 'neutral', 'medium', 'Itachi crouched with crows on a path', maxz=1.5)
A('nr_2357', 'object', 'day', [], 'neutral', 'closeup', 'crow with red Sharingan eye, extreme close-up', maxz=1.6)
A('nr_2384', 'establishing', 'day', [], 'neutral', 'wide', 'swarm of crows over a roof, Akatsuki below', maxz=1.5)
A('nr_2387', 'object', 'interior', [], 'neutral', 'closeup', 'red Sharingan eye close-up', maxz=1.5)
A('nr_2388', 'object', 'interior', [], 'neutral', 'closeup', 'red Sharingan eye wide', maxz=1.5)
A('nr_2389', 'object', 'interior', [], 'neutral', 'closeup', 'red Sharingan eye wide, dark skin', maxz=1.5)
A('nr_0168', 'object', 'day', ['kakashi'], 'neutral', 'closeup', 'Kakashi red three-tomoe eye with scar extreme close-up', maxz=1.5)
A('nr_1265', 'object', 'day', ['itachi'], 'neutral', 'closeup', 'Sharingan eye close-up', maxz=1.5)
A('nr_1311', 'object', 'day', ['itachi'], 'neutral', 'closeup', 'Sharingan eye close-up under eyebrow', maxz=1.5)
# ---- night forest clone crowds (the thousand: dark grade + eyes)
for i, n in (('nr_0029', 'huge clone crowd in a dark forest'), ('nr_1061', 'huge clone crowd in a dark forest'), ('nr_1109', 'huge clone crowd in a dark forest')):
    A(i, 'rooftop_night', 'night', ['naruto_clones'], 'neutral', 'wide', n + ' (stand-in for rooftops)', night=True, maxz=1.8)

# ---- second batch
A('nr_0212', 'training_ground', 'day', ['kakashi'], 'intense', 'medium', 'Kakashi back view, Chidori lightning in his hand (training)', maxz=1.5)
A('nr_1386', 'training_ground', 'day', ['sasuke', 'kakashi'], 'intense', 'wide', 'Sasuke attacks Kakashi on a hillside, green hills')
A('nr_0733', 'arena', 'day', ['gaara'], 'angry', 'medium', 'Gaara half-swallowed by a Shukaku clawed arm', maxz=1.5)
A('nr_0396', 'arena', 'day', ['gaara'], 'sad', 'medium', 'small Gaara alone on a sand dune')
A('nr_1305', 'neutral_portrait', 'day', ['gaara'], 'sad', 'closeup', 'Gaara crying close-up (sand skin, black eyes)', maxz=1.4, flashback=True)
A('nr_0041', 'village_under_attack', 'day', [], 'neutral', 'wide', 'fireball explosion, tiny figures')
A('nr_0146', 'village_under_attack', 'day', [], 'neutral', 'wide', 'fireball explosion with speed lines', maxz=1.5)
A('nr_2373', 'uchiha_flashback', 'night', [], 'serious', 'closeup', 'Shisui face, serious, night (flashback)', flashback=True, maxz=1.4)
A('nr_2364', 'uchiha_flashback', 'dusk', ['itachi'], 'neutral', 'medium', 'Itachi and Shisui at dusk (flashback)', flashback=True, maxz=1.4)
A('nr_2363', 'uchiha_flashback', 'interior', [], 'serious', 'closeup', 'Shisui Sharingan close-up (flashback)', flashback=True, maxz=1.4)
A('nr_2354', 'uchiha_flashback', 'day', ['itachi'], 'neutral', 'medium', 'young Itachi and Shisui in the forest (flashback)', flashback=True, maxz=1.4)
# ---- ns_ Sharingan frames (left eye red).  Only valid in beat ranges set by wl.frame_only
NS = {
 'ns_0001': (['naruto', 'sakura'], 'closeup', 'furious Naruto, Sakura beside (crop to Naruto)'),
 'ns_0003': (['naruto'], 'medium', 'Naruto shouting, offering fruit (crop to face)'),
 'ns_0004': (['naruto'], 'closeup', 'extreme close-up, serious, one blue eye one red'),
 'ns_0006': (['naruto'], 'closeup', 'shocked, dark, wide-eyed'),
 'ns_0009': (['naruto', 'sasuke'], 'medium', 'calm face-off with Sasuke (crop Naruto)'),
 'ns_0012': (['naruto'], 'closeup', 'gritting teeth, extreme close-up, desk'),
 'ns_0017': (['naruto'], 'closeup', 'grimace, motion blur, ghost overlay'),
 'ns_0020': (['naruto', 'sasuke'], 'medium', 'profile staring down Sasuke (crop Naruto)'),
 'ns_0022': (['naruto'], 'medium', 'narrow serious (crop Naruto, others in frame)'),
 'ns_0023': (['naruto', 'naruto_clones'], 'wide', 'foreground face among clones, lower right'),
 'ns_0024': (['naruto'], 'closeup', 'calm quiet smile, extreme close-up'),
 'ns_0028': (['naruto'], 'medium', 'grin, hand on headband'),
 'ns_0019': (['naruto', 'sasuke', 'sakura'], 'medium', 'low angle calm, team (crop Naruto)'),
}
for i, (who, sc, n) in NS.items():
    A(i, 'neutral_portrait', 'day', who, 'serious', sc, n, maxz=2.2 if sc == 'closeup' else 1.8)
FACES = {'ns_0004': (.5, .45), 'ns_0006': (.5, .5), 'ns_0012': (.5, .45), 'ns_0017': (.45, .6), 'ns_0001': (.8, .3), 'ns_0003': (.82, .42), 'ns_0022': (.57, .47),
         'ns_0009': (.3, .4), 'ns_0020': (.6, .3), 'ns_0024': (.5, .45), 'ns_0028': (.55, .4), 'ns_0023': (.6, .75), 'ns_0019': (.55, .45)}
for k, v in W.items():
    if k.startswith('ns_'):
        v['ok_as_night'] = True; v['faces'] = {'naruto': list(FACES[k])}; v['focus'] = list(FACES[k])
    elif k != '_note' and 'naruto' in (v.get('who') or []): v['ok_as_night'] = True
for k, v in W.items():
    if k.startswith('nr_') and k not in OLD and 'who' not in v: print('no who', k)
json.dump(W, open(P + 'whitelist.json', 'w'), indent=1)
print(len(W) - 1, 'frames')
