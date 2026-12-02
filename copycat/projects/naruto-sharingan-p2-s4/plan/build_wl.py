"""Builds whitelist.json for naruto-sharingan-p2-s4 (the finale).  Every frame below was looked at by the picture editor on
contact sheets with ids (and the key ones zoomed).  Run: python copycat/projects/naruto-sharingan-p2-s4/plan/build_wl.py"""
import json
from pathlib import Path

P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
V = {a['id']: a for a in json.load(open(ROOT / 'assets/cache/naruto/vault.json'))['assets']}
W = {"_note": "naruto-sharingan-p2-s4: frames looked at by the picture editor (contact sheets with ids, key frames zoomed)"}


def A(i, scene, time, who, expr, scale, note, **kw):
    i = i if i.startswith(('nr_', 'ns_')) else 'nr_' + i
    a = V[i]
    d = dict(scene=scene, time=time, who=who, expression=expr, scale=scale, note=note, ok_as_night=kw.pop('night', False),
             w=a['width'], h=a['height'])
    d.update(kw)
    W[i] = d


N, D, I, K = 'night', 'day', 'interior', 'dusk'
# ---------------------------------------------------------------- hospital / Naruto (eye shut = ordinary blue eye)
A('2678', 'hospital', K, [], 'calm', 'wide', 'Konoha hospital exterior at dusk')
A('0222', 'hospital', D, [], 'calm', 'wide', 'Konoha hospital exterior, day')
A('2677', 'hospital', D, [], 'calm', 'wide', 'hospital ward, two empty beds (patient + visitors at right: crop left)')
A('2383', 'hospital', I, ['jiraiya', 'kakashi', 'tsunade'], 'serious', 'wide', 'hospital room: Tsunade left, Jiraiya at the window, Kakashi in bed, Yamato right (crop)')
A('1047', 'hospital', D, ['sakura'], 'sleep', 'medium', 'Sakura falling asleep among dark leaves (sleep genjutsu), eyes shut: crop her')
A('2561', 'hospital', D, ['naruto'], 'hurt', 'medium', 'Naruto lying, eyes shut, healing hands over him (hospital stand-in)', faces={'naruto': [0.3, 0.37]}, night=True)
A('1187', 'neutral_portrait', D, ['naruto'], 'serious', 'closeup', 'Naruto serious, eyes wide, street', faces={'naruto': [0.5, 0.45]}, night=True)
A('0094', 'neutral_portrait', D, ['naruto'], 'angry', 'closeup', 'Naruto furious close-up, Sakura beside (crop Naruto)', faces={'naruto': [0.75, 0.3]}, night=True)
A('0913', 'neutral_portrait', D, ['naruto'], 'sad', 'closeup', 'Naruto crying (crop his face only)', faces={'naruto': [0.38, 0.45]}, night=True)
A('2633', 'neutral_portrait', D, ['naruto'], 'intense', 'medium', 'Naruto fist raised, head tilted (Past Arc HD, same look)')
A('0220', 'neutral_portrait', D, ['naruto', 'sasuke'], 'serious', 'medium', 'Naruto (left) and Sasuke (right, REAL two-tomoe Sharingan) behind a fence, ep 107')
A('0073', 'neutral_portrait', I, ['naruto'], 'intense', 'closeup', 'Naruto gritting teeth (examinees at the top edges: crop)', faces={'naruto': [0.5, 0.36]}, night=True)
A('1186', 'neutral_portrait', D, ['naruto'], 'shout', 'closeup', 'Naruto shouting, offering fruit (crop face)', faces={'naruto': [0.78, 0.42]}, night=True)
A('0458', 'village_day', D, ['naruto'], 'sad', 'wide', 'Naruto sitting alone in a street under a cloak, banners')
A('1482', 'interior', I, ['naruto'], 'hurt', 'wide', 'Naruto face down on a wooden floor, exhausted (face hidden)')
A('1409', 'neutral_portrait', D, ['naruto'], 'happy', 'closeup', 'Naruto grin with chopsticks')
A('1535', 'neutral_portrait', D, ['naruto'], 'happy', 'closeup', 'Naruto thumbs-up grin')
A('0464', 'road_day', D, ['naruto'], 'happy', 'closeup', 'Naruto grinning, eyes shut, frog wallet, on the road (ep 86)')
A('1550', 'training_ground', D, ['naruto'], 'intense', 'closeup', 'Naruto gritting teeth behind a wooden post', faces={'naruto': [0.72, 0.45]}, night=True)
A('1552', 'forest_night', D, ['naruto'], 'intense', 'medium', 'Naruto in a fighting stance among vines', faces={'naruto': [0.5, 0.3]}, night=True)
A('1124', 'training_ground', D, ['naruto', 'kakashi'], 'intense', 'medium', 'Naruto lunges at Kakashi, bell test', flashback=True)
A('0890', 'training_ground', D, ['kakashi', 'naruto', 'sakura', 'sasuke'], 'calm', 'wide', 'Kakashi lectures Team 7, low angle', flashback=True)
A('0906', 'neutral_portrait', D, ['kakashi', 'naruto', 'sakura', 'sasuke'], 'warm', 'medium', 'Team 7 photo', flashback=True)
A('0850', 'training_ground', D, ['kakashi', 'naruto', 'sakura', 'sasuke'], 'calm', 'wide', 'Team 7 at the three posts (bell test lunch)', flashback=True)
A('0792', 'training_ground', D, [], 'calm', 'wide', 'aerial: the training ground clearing')
A('0709', 'object', D, ['naruto', 'kakashi'], 'sad', 'medium', 'Valley: Kakashi carries Naruto; Sasuke\'s SCRATCHED headband in Naruto\'s hand (crop the headband)')
# ---------------------------------------------------------------- Naruto's eye (ns_): Mangekyo until b146, tomoe after
for i, sc, t, ex, f in (('ns_0029', 'neutral_portrait', D, 'serious', [0.6, 0.42]), ('ns_0030', 'hospital', I, 'calm', [0.55, 0.4]),
                        ('ns_0031', 'neutral_portrait', I, 'intense', [0.5, 0.35]), ('ns_0032', 'neutral_portrait', D, 'angry', [0.75, 0.3]),
                        ('ns_0033', 'neutral_portrait', N, 'shocked', [0.55, 0.45]), ('ns_0034', 'neutral_portrait', D, 'shout', [0.78, 0.45]),
                        ('ns_0035', 'forest_night', D, 'intense', [0.72, 0.85]),
                        ('ns_0038', 'neutral_portrait', D, 'shout', [0.75, 0.35])):
    A(i, sc, t, ['naruto'], ex, 'closeup', 'MANGEKYO-EDIT (Shisui pinwheel, left eye)', faces={'naruto': f}, night=True)
for i, sc, t, ex, f in (('ns_0004', 'neutral_portrait', D, 'serious', [0.6, 0.42]), ('ns_0024', 'neutral_portrait', I, 'calm', [0.55, 0.4]),
                        ('ns_0014', 'neutral_portrait', K, 'calm', [0.72, 0.35]), ('ns_0007', 'neutral_portrait', D, 'shout', [0.75, 0.35]),
                        ('ns_0006', 'neutral_portrait', N, 'shocked', [0.55, 0.45]), ('ns_0039', 'neutral_portrait', D, 'happy', [0.6, 0.32]),
                        ('ns_0028', 'neutral_portrait', D, 'happy', [0.55, 0.4]),
                        ('ns_0003', 'neutral_portrait', D, 'shout', [0.78, 0.45])):
    A(i, sc, t, ['naruto'], ex, 'closeup', 'SHARINGAN-EDIT (three tomoe, left eye)', faces={'naruto': f}, night=True)
# ---------------------------------------------------------------- Kakashi
A('0105', 'hospital', D, ['kakashi'], 'calm', 'medium', 'Kakashi seated (Iruka at right: crop left)')
A('1803', 'neutral_portrait', D, ['kakashi'], 'calm', 'closeup', 'Kakashi portrait, trees')
A('1338', 'neutral_portrait', D, ['kakashi'], 'calm', 'closeup', 'Kakashi portrait, sky')
A('2665', 'neutral_portrait', D, ['kakashi'], 'serious', 'closeup', 'Kakashi close-up, rock behind, eye half shut (same look)')
A('0699', 'neutral_portrait', D, ['kakashi'], 'calm', 'closeup', 'Kakashi\'s lazy eye over chakra paper')
A('1759', 'neutral_portrait', D, ['kakashi'], 'calm', 'closeup', 'Kakashi, street behind (crop eyes / mask only)')
A('0376', 'memorial', K, ['kakashi'], 'sad', 'closeup', 'Kakashi in autumn leaves, hand at his mask')
A('0719', 'neutral_portrait', D, ['kakashi'], 'calm', 'medium', 'Kakashi in flak jacket, standing, forest')
A('0891', 'village_day', D, ['kakashi'], 'calm', 'medium', 'Kakashi reading his orange book, sky')
A('2240', 'training_ground', D, ['kakashi'], 'happy', 'medium', 'Kakashi thumbs up, forest sky')
A('0129', 'training_ground', D, ['kakashi'], 'calm', 'medium', 'Kakashi, hands in pockets, kids from behind at the bottom (crop)')
A('0168', 'object', D, ['kakashi'], 'intense', 'closeup', 'Kakashi\'s REAL Sharingan, extreme close-up, scar')
A('2664', 'neutral_portrait', D, ['kakashi'], 'intense', 'closeup', 'Kakashi lifts his headband: REAL Sharingan. The plate shows the war-era kanji and jonin stand behind: eye-only crops, zoom >= 2.3', maxz=3.2)
A('0212', 'training_ground', N, ['kakashi'], 'intense', 'medium', 'Kakashi from behind, Lightning Blade in his hand, dark')
A('0544', 'training_ground', D, ['kakashi'], 'intense', 'wide', 'Kakashi crouched in blue lightning')
A('1034', 'training_ground', D, [], 'intense', 'wide', 'Kakashi\'s ninja hounds bite down (grey, Zabuza)')
A('0743', 'training_ground', D, [], 'intense', 'wide', 'two water dragons / a water wall, tiny fighters')
A('1793', 'training_ground', D, ['kakashi'], 'intense', 'wide', 'ground split into earth walls, Kakashi small (movie)')
A('0556', 'training_ground', D, [], 'intense', 'medium', 'substitution: a log in a burst of smoke')
A('0505', 'rooftop_night', D, ['kakashi'], 'intense', 'wide', 'a roof bursting apart, debris (Kakashi small)')
A('0506', 'rooftop_night', D, [], 'intense', 'wide', 'a floor crater smashed in, debris')
A('1066', 'training_ground', D, ['kakashi'], 'happy', 'medium', 'Kakashi holds up the bells')
A('2243', 'training_ground', D, ['kakashi'], 'calm', 'medium', 'Kakashi holds a bell')
A('2662', 'training_ground', D, ['kakashi'], 'calm', 'medium', 'Kakashi holds up the two bells, sky')
# ---------------------------------------------------------------- Sakura / Sasuke
A('0483', 'hospital', D, ['sakura'], 'sad', 'medium', 'Sakura, eyes shut, holding a white flower')
A('1170', 'hospital', D, ['sakura'], 'shocked', 'medium', 'Sakura reaching out, shocked')
A('1029', 'neutral_portrait', D, ['sakura'], 'sad', 'closeup', 'Sakura crying close-up')
A('1090', 'neutral_portrait', N, ['sakura', 'sasuke'], 'sad', 'closeup', 'Sakura in tears, Sasuke behind')
A('1628', 'gate', D, ['sakura', 'naruto', 'neji', 'choji', 'kiba', 'shikamaru'], 'sad', 'wide', 'Sakura asks Naruto to bring Sasuke back (the promise)', flashback=True)
A('0206', 'village_day', D, ['sakura', 'sasuke'], 'calm', 'wide', 'the bench: Sakura and Sasuke', flashback=True)
A('1366', 'neutral_portrait', D, ['sakura'], 'happy', 'closeup', 'Sakura smiling')
A('1194', 'neutral_portrait', D, ['sasuke'], 'calm', 'closeup', 'Sasuke (12), clean, street', flashback=True)
A('0138', 'training_ground', D, ['sasuke'], 'intense', 'medium', 'Sasuke (12) charging, Chidori in his hand, dust (no curse mark)', flashback=True)
A('0874', 'neutral_portrait', D, ['sasuke', 'naruto'], 'angry', 'medium', 'Sasuke grabs Naruto\'s collar, profile', flashback=True)
A('0413', 'forest_night', N, ['sasuke'], 'calm', 'wide', 'five silhouettes (Sasuke + Sound Four) before a huge moon')
A('0895', 'hideout', N, ['orochimaru', 'sasuke', 'kabuto'], 'calm', 'medium', 'Orochimaru\'s hideout: bandaged Orochimaru, Sasuke (12) and Kabuto behind, dark')
A('1265', 'object', D, ['sasuke'], 'intense', 'closeup', 'three-tomoe Sharingan, extreme close-up (Sasuke)')
# ---------------------------------------------------------------- Jiraiya / Tsunade / Shizune
A('2442', 'hospital', I, ['tsunade', 'shizune'], 'serious', 'wide', 'Tsunade and Shizune on a couch (elders at right: crop left)')
A('0628', 'hospital', D, ['jiraiya', 'kakashi'], 'calm', 'wide', 'Jiraiya on the hospital roof by the water tower (Kakashi small)')
A('0574', 'neutral_portrait', D, ['jiraiya'], 'serious', 'closeup', 'Jiraiya close, looking up')
A('1485', 'neutral_portrait', D, ['jiraiya'], 'calm', 'closeup', 'Jiraiya portrait')
A('2560', 'neutral_portrait', D, ['jiraiya'], 'serious', 'closeup', 'Jiraiya close (crop away the elders)')
A('2546', 'neutral_portrait', D, ['jiraiya'], 'happy', 'closeup', 'Jiraiya smiling, forest')
A('0167', 'road_day', D, ['jiraiya'], 'serious', 'closeup', 'Jiraiya\'s face, low right (kids falling top-left: crop his face)')
A('0496', 'hospital', I, ['tsunade'], 'serious', 'closeup', 'Tsunade stern (an X-ray at left: crop her)')
A('2545', 'road_day', K, ['jiraiya', 'naruto'], 'calm', 'medium', 'Naruto (12) on a bench beside Jiraiya, arms folded, sunset')
A('0518', 'road_day', D, ['jiraiya'], 'happy', 'medium', 'Jiraiya\'s dramatic pose on a toad')
A('2433', 'neutral_portrait', D, ['tsunade'], 'calm', 'closeup', 'Tsunade calm half-smile')
A('0900', 'gate', D, ['jiraiya', 'naruto'], 'calm', 'wide', 'Jiraiya and Naruto walk out through the Leaf gate (backs)')
# ---------------------------------------------------------------- Kurama
A('0959', 'seal_mindscape', I, ['kurama'], 'angry', 'wide', 'the fox\'s huge red eyes behind the bars, Naruto tiny')
A('2381', 'seal_mindscape', I, ['kurama'], 'angry', 'wide', 'dark red cage, the fox\'s eye, tiny Naruto')
A('2378', 'seal_mindscape', I, ['kurama'], 'angry', 'wide', 'Kurama in profile, red cage')
A('2380', 'seal_mindscape', I, ['kurama'], 'angry', 'wide', 'Kurama gripping the bars, Naruto tiny below')
A('2382', 'seal_mindscape', I, ['kurama'], 'angry', 'wide', 'Kurama behind red bars, tails')
A('2375', 'seal_mindscape', N, ['kurama'], 'angry', 'wide', 'fox outline, one red eye, rain, night')
A('0991', 'seal_mindscape', I, ['kurama'], 'angry', 'wide', 'Kurama behind the cage gate')
# ---------------------------------------------------------------- Danzo / Root / council / Hiruzen
A('1235', 'root_base', N, ['danzo', 'root'], 'cold', 'wide', 'Danzo in a dark stone hall among Root members')
A('2650', 'root_base', N, ['danzo'], 'cold', 'closeup', 'Danzo close-up, bandaged eye, dark Root base')
A('2680', 'root_base', N, ['danzo'], 'cold', 'closeup', 'Danzo bandaged, grey-blue light')
A('2368', 'root_base', I, ['danzo', 'root'], 'cold', 'medium', 'Danzo between two white-masked Root members')
A('2362', 'root_base', D, ['danzo', 'root'], 'cold', 'wide', 'Danzo in black robes, a Root member at a barred door')
A('2651', 'root_base', N, ['root'], 'cold', 'wide', 'a dim corridor and stairs, a masked man waiting, rain')
A('2652', 'memorial', K, ['danzo', 'kakashi'], 'cold', 'medium', 'Danzo comes up behind white-haired Kakashi at dusk, rooftops')
A('1557', 'object', D, ['danzo'], 'cold', 'closeup', 'Danzo pulls the bandage off: a REAL Sharingan beneath')
A('2654', 'object', D, ['danzo'], 'cold', 'closeup', 'Danzo\'s right eye: Shisui\'s Sharingan, extreme close-up')
A('0316', 'hokage_office', N, ['hiruzen', 'danzo'], 'cold', 'medium', 'Hiruzen (left) and Danzo, blue night sky: two old men')
A('0594', 'hokage_office', I, ['danzo', 'hiruzen', 'elders'], 'cold', 'wide', 'the council room: Homura, Koharu, Danzo, the Third at the head')
A('0690', 'hokage_office', I, ['hiruzen', 'elders'], 'serious', 'wide', 'the Third at the council bench, shinobi below')
A('2443', 'hokage_office', I, ['elders'], 'cold', 'medium', 'Homura and Koharu (Tsunade\'s back at centre: crop the elders)')
A('2653', 'hokage_office', I, ['elders'], 'cold', 'closeup', 'Homura close-up')
A('0702', 'neutral_portrait', D, ['hiruzen'], 'serious', 'closeup', 'the Third, hat, hard and tired')
A('1054', 'hokage_office', D, ['hiruzen'], 'serious', 'closeup', 'the Third with his pipe, drawing a seal (close)')
A('0855', 'hokage_office', I, ['hiruzen'], 'happy', 'medium', 'the Third smiling behind the crystal ball')
A('1674', 'forest_night', I, ['enma'], 'intense', 'medium', 'Enma, the monkey king, leaping')
A('0059', 'forest_night', N, [], 'intense', 'wide', 'Enma\'s Adamantine Prison Wall, dark forest')
A('0161', 'forest_night', N, ['hiruzen'], 'intense', 'wide', 'three Hiruzen with the Adamantine staff, dark forest')
A('0439', 'forest_night', N, [], 'intense', 'wide', 'the Adamantine staff on the forest floor, dark')
A('1138', 'root_base', N, ['root'], 'cold', 'wide', 'a crowd of masked Root ninja in darkness')
A('1490', 'root_base', N, ['root'], 'cold', 'wide', 'Root masks close, dark')
A('2371', 'root_base', N, ['root'], 'cold', 'wide', 'a wall of Root masks above hooded members')
A('1137', 'village_day', D, ['anbu'], 'cold', 'medium', 'masked ANBU in a line, daylight')
A('2148', 'object', N, [], 'calm', 'closeup', 'a scroll pressed flat under a hand, dark')
A('1146', 'object', D, [], 'calm', 'closeup', 'a written document held flat by a hand')
A('0706', 'object', D, [], 'intense', 'closeup', 'a kunai in a hand')
A('0546', 'seal_mindscape', N, [], 'intense', 'wide', 'a seal formula of glowing glyphs (crop the glyphs)')
# ---------------------------------------------------------------- Shisui
A('2363', 'uchiha_flashback', D, ['shisui'], 'calm', 'closeup', 'Shisui Uchiha, Sharingan', flashback=True)
A('0776', 'uchiha_flashback', N, ['shisui'], 'intense', 'medium', 'Shisui casting Kotoamatsukami before a glowing orange moon', flashback=True)
A('2367', 'uchiha_flashback', D, ['shisui'], 'intense', 'closeup', 'Shisui\'s Mangekyo: Kotoamatsukami, blue speed lines', flashback=True)
A('2360', 'uchiha_flashback', N, ['shisui'], 'calm', 'closeup', 'Shisui with a crow on his shoulder, night', flashback=True)
A('0760', 'uchiha_flashback', D, ['shisui', 'hiruzen'], 'calm', 'medium', 'Shisui reports to the Third', flashback=True)
# ---------------------------------------------------------------- village / night / places / clones / wind
A('2238', 'rooftop_night', N, [], 'calm', 'wide', 'Konoha roofs at night')
A('2639', 'gate', D, [], 'calm', 'wide', 'the Leaf gate, green doors')
A('0540', 'establishing', D, [], 'calm', 'wide', 'forest hills, clouds, sun rays')
A('1899', 'forest_night', N, ['naruto'], 'calm', 'wide', 'full moon, a small figure on a cliff')
A('0952', 'forest_night', N, [], 'calm', 'wide', 'starry sky over a tiny campfire (tall frame)')
A('0057', 'village_day', D, ['villagers'], 'calm', 'wide', 'villagers crowd before the academy')
A('0607', 'memorial', D, [], 'calm', 'wide', 'the memorial stone, flowers')
A('0656', 'establishing', D, [], 'calm', 'wide', 'the Leaf from above')
A('0972', 'gate', D, ['kakashi', 'naruto', 'sakura', 'sasuke'], 'happy', 'wide', 'Team 7 at the Leaf gate (Tazuna)', flashback=True)
A('1061', 'rooftop_night', N, ['naruto_clones'], 'intense', 'wide', 'a sea of clones in the dark', clone_points=[[0.2, 0.5], [0.5, 0.45], [0.8, 0.5]])
A('1109', 'rooftop_night', N, ['naruto_clones'], 'intense', 'wide', 'clone crowd in the dark')
A('0029', 'rooftop_night', N, ['naruto_clones'], 'intense', 'wide', 'clone army, dark (near-dup of nr_1061: keep apart)')
A('0010', 'rooftop_night', D, ['naruto_clones', 'sasuke'], 'intense', 'wide', 'huge clone circle on the hospital roof (night grade + eyes)', night=True)
A('0065', 'training_ground', D, ['naruto', 'naruto_clones'], 'intense', 'wide', 'clone crowd leaping, bright forest')
A('0534', 'training_ground', D, ['naruto_clones'], 'intense', 'wide', 'clones in a field, overhead')
A('0465', 'rooftop_night', D, ['naruto'], 'intense', 'wide', 'Naruto flying kick, Great Vacuum Cannon')
A('0345', 'object', D, [], 'intense', 'wide', 'wind: streaks of a cutting gale')
A('0537', 'training_ground', D, [], 'intense', 'wide', 'a wall of wind (Temari at left: crop)')
A('0775', 'training_ground', D, ['root'], 'intense', 'wide', 'Wind Release: Vacuum Wave, masked men blown off their feet')
A('0129', 'training_ground', D, ['kakashi'], 'calm', 'medium', 'Kakashi, hands in pockets, kids from behind at the bottom (crop)')
# ---------------------------------------------------------------- Akatsuki / Orochimaru
A('0427', 'road_day', D, ['itachi', 'kisame'], 'calm', 'medium', 'Itachi and Kisame in straw hats')
A('2349', 'road_day', D, ['itachi', 'kisame'], 'calm', 'wide', 'Itachi and Kisame in cloaks, rain, wide')
A('2392', 'neutral_portrait', N, ['kisame'], 'cold', 'closeup', 'Kisame close-up, cloak collar up, night')
A('2390', 'neutral_portrait', D, ['kisame'], 'cold', 'medium', 'Kisame from behind, Samehada on his shoulder, sky')
A('0837', 'neutral_portrait', D, ['itachi'], 'calm', 'closeup', 'Itachi close-up, cloak, forest')
A('1472', 'neutral_portrait', D, ['itachi'], 'calm', 'closeup', 'Itachi portrait, red eyes, sea')
A('1585', 'neutral_portrait', D, ['itachi'], 'calm', 'closeup', 'Itachi portrait, sea (second take)')
A('1392', 'hideout', N, ['orochimaru'], 'cold', 'closeup', 'Orochimaru smiling, purple dark')

json.dump(W, open(P / 'whitelist.json', 'w'), indent=1)
print(len(W) - 1, 'frames')
