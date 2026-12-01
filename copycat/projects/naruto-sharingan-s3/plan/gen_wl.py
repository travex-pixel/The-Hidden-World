"""Builds copycat/projects/naruto-sharingan-s3/whitelist.json (hand-verified frames).  Run before gen_s3.py."""
import json, re, os
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.dirname(HERE) + '/'
R = os.path.dirname(os.path.dirname(os.path.dirname(P[:-1]))) + '/'
old = json.load(open(R + 'copycat/projects/naruto-1000y-s3/whitelist.json'))
s1 = json.load(open(R + 'copycat/projects/naruto-sharingan-s1/whitelist.json'))
V = {e['id']: e for e in json.load(open(R + 'assets/cache/naruto/vault.json'))['assets']}
EXC = {'nr_0402', 'nr_1718', 'nr_0346', 'nr_1241', 'nr_0550', 'nr_1791', 'nr_0951', 'nr_0546', 'nr_0141x'}
src = open(HERE + '/plan_s3.py').read() + ' nr_0382 nr_0090 nr_1039 nr_0316 nr_0094 nr_0220 nr_0874 nr_1433 nr_1771 nr_1066 nr_2240 nr_1382 nr_0020 nr_0240 nr_0183 nr_1316'
used = set(re.findall(r'\b(n[rs]_\d{4})\b', src))


def L(scene, time, who, expr, scale, note, ok=True, **kw):
    d = dict(scene=scene, time=time, who=who, expression=expr, scale=scale, ok_as_night=ok, note=note)
    d.update(kw)
    return d


NEW = {
    'nr_0020': L('exam_hall', 'interior', ['sasuke', 'sakura'], 'neutral', 'medium', 'Sasuke and Sakura standing in a hall'),
    'nr_0183': L('exam_hall', 'interior', ['sasuke'], 'neutral', 'wide', 'Sasuke in an academy hall'),
    'nr_0240': L('neutral_portrait', 'night', ['sasuke'], 'angry', 'medium', 'Sasuke close beside someone, night'),
    'nr_1433': L('neutral_portrait', 'day', ['orochimaru'], 'calm', 'closeup', 'Orochimaru calm'),
    'nr_1771': L('neutral_portrait', 'interior', ['orochimaru'], 'calm', 'closeup', 'Orochimaru in white'),
    'nr_1316': L('uchiha_flashback', 'night', [], 'neutral', 'wide', 'night cliff, a crow flying up'),
    'nr_0001': L('arena', 'day', [], 'neutral', 'wide', 'chunin arena wide with the statue hands'),
    'nr_0016': L('exam_hall', 'interior', [], 'neutral', 'wide', 'genin teams lined up in a hall'),
    'nr_0017': L('exam_hall', 'day', [], 'neutral', 'wide', 'big crowd of genin outdoors'),
    'nr_0103': L('forest_of_death', 'night', [], 'neutral', 'wide', 'dark tangled roots'),
    'nr_0156': L('exam_hall', 'interior', ['gaara', 'kankuro'], 'neutral', 'medium', 'Gaara and Kankuro'),
    'nr_0169': L('arena', 'day', ['rock_lee', 'gaara'], 'neutral', 'wide', 'sand wave against Lee'),
    'nr_0212': L('village_night', 'night', ['kakashi'], 'determined', 'medium', 'Kakashi with lightning in hand, dark'),
    'nr_0234': L('exam_hall', 'interior', ['rock_lee'], 'determined', 'medium', 'Lee kicking, a fallen figure on the floor'),
    'nr_0335': L('forest_of_death', 'day', ['gaara'], 'neutral', 'medium', 'Gaara with sand'),
    'nr_0355': L('forest_of_death', 'day', [], 'neutral', 'wide', 'sand beast over the trees'),
    'nr_0369': L('hokage_office', 'interior', [], 'neutral', 'wide', 'dark empty corridor with pillars'),
    'nr_0412': L('forest_of_death', 'day', [], 'neutral', 'closeup', 'ball of sand closing'),
    'nr_0414': L('exam_hall', 'interior', ['sasuke', 'rock_lee'], 'shout', 'medium', 'Sasuke and Lee tangled in a kick'),
    'nr_0509': L('arena', 'day', ['rock_lee'], 'shout', 'medium', 'Lee in his stance'),
    'nr_0511': L('arena', 'day', ['rock_lee'], 'shout', 'medium', 'Lee green aura, a gate opening'),
    'nr_0520': L('exam_hall', 'day', ['rock_lee'], 'grin', 'closeup', 'Lee thumbs up'),
    'nr_0544': L('village_night', 'night', ['kakashi'], 'determined', 'medium', 'Kakashi crouched in blue lightning'),
    'nr_0784': L('forest_of_death', 'day', [], 'neutral', 'wide', 'genin lined up before the forest'),
    'nr_0905': L('arena', 'day', ['rock_lee'], 'shout', 'wide', 'Lee spinning kick'),
    'nr_0930': L('arena', 'day', ['neji'], 'angry', 'closeup', 'Neji Byakugan face and bandaged fist'),
    'nr_1029': L('neutral_portrait', 'night', ['sakura'], 'sad', 'closeup', 'Sakura crying, dark'),
    'nr_1090': L('neutral_portrait', 'night', ['sakura', 'sasuke'], 'sad', 'closeup', 'Sakura tears, Sasuke behind'),
    'nr_1193': L('neutral_portrait', 'night', ['sasuke'], 'angry', 'closeup', 'Sasuke with red Sharingan, dark street', focus=[0.55, 0.45]),
    'nr_1251': L('neutral_portrait', 'day', ['orochimaru'], 'calm', 'closeup', 'Orochimaru calm, yellow eyes'),
    'nr_1252': L('forest_of_death', 'day', ['orochimaru'], 'shout', 'closeup', 'snake mouth, fangs'),
    'nr_1330': L('uchiha_flashback', 'day', ['itachi'], 'calm', 'medium', 'Itachi with a crow on his arm'),
    'nr_1428': L('neutral_portrait', 'day', ['gaara'], 'cold', 'closeup', 'Gaara close-up'),
    'nr_1429': L('neutral_portrait', 'day', ['gaara'], 'cold', 'closeup', 'Gaara close-up'),
    'nr_1456': L('arena', 'interior', ['neji', 'hinata'], 'angry', 'medium', 'Neji and Hinata, gentle fist'),
    'nr_1469': L('forest_of_death', 'night', ['orochimaru'], 'smile', 'closeup', 'Orochimaru with tongue out, dark'),
    'nr_1482': L('exam_hall', 'interior', ['naruto'], 'hurt', 'wide', 'Naruto flat on a wooden floor'),
    'nr_1525': L('exam_hall', 'day', ['rock_lee'], 'serious', 'closeup', 'Lee'),
    'nr_1528': L('root_base', 'night', ['root'], 'neutral', 'wide', 'Root masked agents, dim'),
    'nr_1536': L('exam_hall', 'day', ['rock_lee'], 'serious', 'closeup', 'Lee'),
    'nr_1540': L('arena', 'day', ['neji', 'hinata'], 'neutral', 'medium', 'Neji and Hinata with the referee'),
    'nr_1711': L('arena', 'day', ['rock_lee'], 'shout', 'wide', 'Lee green aura in the forest'),
    'nr_2318': L('forest_of_death', 'night', ['root', 'anbu'], 'neutral', 'wide', 'masked agents on a fallen tree'),
    'nr_2386': L('uchiha_flashback', 'day', [], 'neutral', 'wide', 'crow swarm on a pink sky'),
    'ns_0003': L('neutral_portrait', 'day', ['naruto'], 'shout', 'closeup', 'SHARINGAN-EDIT left eye red: shouting, offering fruit', focus=[0.78, 0.5], crop_only={'x': 0.78, 'y': 0.5, 'zoom': 1.4}),
    'ns_0007': L('neutral_portrait', 'day', ['naruto'], 'shout', 'closeup', 'SHARINGAN-EDIT left eye red: shouting (crop out the Rasengan)', focus=[0.8, 0.3], crop_only={'x': 0.8, 'y': 0.3, 'zoom': 1.9}),
}
WL = {'_note': 'naruto-sharingan-s3: hand-verified frames (picture editor pass); built by plan/gen_wl.py'}
for k, v in old.items():
    if k.startswith('nr_') and k not in EXC:
        WL[k] = v
for k in sorted(used):
    if k in NEW:
        continue
    if k in s1 and k not in WL:
        WL[k] = dict(s1[k])
for extra in ['nr_2353', 'nr_2363', 'nr_2348', 'nr_1557', 'nr_2358', 'nr_2359', 'nr_2362', 'nr_2368', 'nr_1235', 'nr_0316', 'nr_2371', 'nr_2387', 'nr_1265', 'nr_1061', 'nr_1109', 'nr_0029', 'nr_2357']:
    if extra in s1:
        WL.setdefault(extra, dict(s1[extra]))
for k, v in NEW.items():
    v = dict(v)
    e = V[k]
    v.setdefault('w', e['width'])
    v.setdefault('h', e['height'])
    WL[k] = v
# ns eye frames: s1 labels (looked at) for the ones used; the rest are labelled above
NS_OK = (1, 3, 4, 6, 7, 9, 12, 13, 19, 22, 23, 24, 26, 28)
for i in NS_OK:
    k = 'ns_%04d' % i
    if k not in WL and k in s1:
        WL[k] = dict(s1[k])
for k in list(WL):
    if k.startswith('ns_') and int(k[3:]) not in NS_OK:
        del WL[k]
# crops that must never be shown wide (Sasuke / ostrich / Rasengan neighbours)
for k, cr in (('ns_0009', (0.3, 0.38, 1.85)), ('ns_0013', (0.8, 0.5, 1.9))):
    WL[k]['crop_only'] = {'x': cr[0], 'y': cr[1], 'zoom': cr[2]}
WL['nr_0073'].pop('crop_only', None)
missing = sorted(k for k in used if k not in WL)
print('whitelist', len(WL), 'missing', missing)
json.dump(WL, open(P + 'whitelist.json', 'w'), indent=1)
