"""Builds whitelist.json for naruto-sharingan-p2-s2 from frames the picture editor looked at (contact sheets with ids in
build/copycat/naruto-sharingan-p2-s2/look/).  Run: python3 copycat/projects/naruto-sharingan-p2-s2/plan/build_wl.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE) + '/'
ROOT = os.path.abspath(P + '../../../') + '/'
V = {a['id']: a for a in json.load(open(ROOT + 'assets/cache/naruto/vault.json'))['assets']}
W = {"_note": "naruto-sharingan-p2-s2: hand-verified frames (picture editor, contact sheets in build/copycat/naruto-sharingan-p2-s2/look/); labels per copycat/whitelist.py"}


def A(i, scene, time, who, expr, scale, note, face=None, **kw):
    i = i if i.startswith(('nr_', 'ns_')) else 'nr_' + i
    a = V[i]
    d = dict(scene=scene, time=time, who=who, expression=expr, scale=scale, note=note, ok_as_night=kw.pop('night', True),
             w=a['width'], h=a['height'])
    if face:
        d['faces'] = {who[0]: list(face)}
        d['focus'] = list(face)
    d.update(kw)
    W[i] = d


# ---------------------------------------------------------------- council, the Third, Danzo, Root, the gate
A('0594', 'hokage_office', 'interior', ['hiruzen', 'danzo'], 'angry', 'wide', 'council room: Danzo, Homura, Koharu, Hiruzen at the low table', maxz=1.7)
A('0690', 'hokage_office', 'interior', ['hiruzen'], 'determined', 'wide', 'the Third at the high desk, council behind, rows of jonin', maxz=1.8)
A('0316', 'hokage_office', 'night', ['hiruzen', 'danzo'], 'angry', 'medium', 'Hiruzen and Danzo side by side, blue night sky', maxz=1.8)
A('2650', 'neutral_portrait', 'interior', ['danzo'], 'angry', 'closeup', 'Danzo bandaged face, dark room', face=(0.5, 0.35), maxz=2.4)
A('2653', 'neutral_portrait', 'interior', ['elders'], 'angry', 'closeup', 'Homura close (elder, glasses)', maxz=1.6)
A('1235', 'root_base', 'interior', ['danzo', 'root'], 'angry', 'medium', 'Danzo standing before hooded Root agents', maxz=1.8)
A('1528', 'village_night', 'night', ['root'], 'neutral', 'medium', 'Root agents in plain masks, dark field', maxz=1.6)
A('0702', 'neutral_portrait', 'day', ['hiruzen'], 'determined', 'closeup', 'the Third, hat, grass behind', face=(0.5, 0.45), maxz=2.0)
A('1069', 'neutral_portrait', 'day', ['hiruzen'], 'determined', 'closeup', 'the Third, hat, grass behind (variant)', face=(0.5, 0.48), maxz=1.6)
A('0855', 'hokage_office', 'interior', ['hiruzen'], 'thinking', 'medium', 'the Third with pipe over the crystal ball', maxz=1.8)
A('1054', 'hokage_office', 'interior', ['hiruzen'], 'thinking', 'medium', 'the Third with pipe, brush stroke on paper', maxz=1.6)
A('0610', 'hokage_office', 'interior', ['hiruzen'], 'thinking', 'wide', 'the Third seated in the office, three visitors from behind', maxz=1.6)
A('2560', 'village_day', 'day', ['jiraiya', 'elders'], 'determined', 'medium', 'Jiraiya foreground, the elders Homura and Koharu behind', maxz=1.6)
A('2639', 'gate', 'day', [], 'neutral', 'wide', 'the Leaf main gate, empty', maxz=1.8)
A('0900', 'gate', 'day', ['jiraiya', 'naruto'], 'neutral', 'wide', 'Jiraiya and Naruto walk out through the Leaf gate', maxz=1.5)
A('2238', 'village_night', 'night', [], 'neutral', 'wide', 'Konoha roofs at night (Hokage tower)', maxz=1.8)
# ---------------------------------------------------------------- hospital, Sakura, Kakashi, Sasuke asleep, Tsukuyomi
A('2677', 'hospital', 'interior', [], 'neutral', 'wide', 'hospital room, two beds by the window (crop left of the visitors)', maxz=1.8)
A('2678', 'hospital', 'dusk', [], 'neutral', 'wide', 'old Konoha hospital, warm light', maxz=1.6)
A('0222', 'hospital', 'day', [], 'neutral', 'wide', 'Konoha hospital exterior, bright', maxz=1.6)
A('0148', 'hospital', 'interior', ['naruto', 'sakura'], 'neutral', 'medium', 'Naruto and Sakura at a hospital window from behind', maxz=1.6)
A('2383', 'hospital', 'interior', ['kakashi', 'tsunade', 'jiraiya'], 'neutral', 'wide', 'Kakashi sitting up in a hospital bed, Tsunade and Jiraiya (crop out the man at right)', maxz=1.9)
A('0404', 'hospital', 'interior', ['sasuke'], 'tired_sick', 'medium', 'Sasuke lying on a wooden floor (stand-in: unconscious)', maxz=1.6)
A('0028', 'neutral_portrait', 'day', ['kakashi'], 'asleep', 'closeup', 'Kakashi eyes closed (crop face; ghosts behind)', face=(0.5, 0.4), maxz=1.8)
A('0408', 'neutral_portrait', 'day', ['sakura'], 'sad_cry', 'closeup', 'Sakura crying, grey light', face=(0.5, 0.45), maxz=1.5)
A('1044', 'neutral_portrait', 'day', ['sakura'], 'shock', 'medium', 'Sakura standing among drifting dark leaves', maxz=1.6)
A('0483', 'village_day', 'day', ['sakura'], 'gentle', 'medium', 'Sakura with a flower for Sasuke, eyes shut', maxz=1.5)
A('1366', 'neutral_portrait', 'day', ['sakura'], 'gentle', 'closeup', 'Sakura portrait, bright', face=(0.5, 0.4), maxz=1.6)
A('0094', 'training_ground', 'day', ['sakura'], 'shock', 'medium', 'Sakura worried in the forest (CROP SAKURA ONLY: Naruto shirtless at right)', maxz=2.0)
A('0112', 'tsukuyomi', 'night', ['itachi', 'kakashi'], 'angry', 'wide', 'Tsukuyomi: Kakashi on the cross, red sky', flashback=True, maxz=1.6)
A('1641', 'tsukuyomi', 'night', ['itachi', 'kakashi'], 'angry', 'wide', 'Tsukuyomi: crowd of Itachis and the cross, red sky', flashback=True, maxz=1.6)
A('2402', 'tsukuyomi', 'night', [], 'neutral', 'wide', 'Tsukuyomi world: red sky, dark moon, stake', flashback=True, maxz=1.6)
A('1917', 'tsukuyomi', 'night', ['itachi'], 'neutral', 'wide', 'a white moon on a red sky, silhouette on a pole', flashback=True, maxz=1.8)
A('2655', 'hospital', 'interior', ['itachi', 'sasuke', 'naruto'], 'angry', 'wide', 'Itachi catches Sasuke\'s Chidori in the corridor (memory)', flashback=True, maxz=1.8)
A('1103', 'neutral_portrait', 'interior', ['itachi', 'sasuke'], 'angry', 'medium', 'Itachi kicks Sasuke into the wall (memory)', flashback=True, maxz=1.5)
A('0211', 'neutral_portrait', 'interior', ['itachi'], 'angry', 'closeup', 'Itachi Sharingan close (memory)', flashback=True, maxz=1.6)
# ---------------------------------------------------------------- road, river, Jiraiya
A('1477', 'bar_interior', 'interior', ['jiraiya'], 'grin', 'medium', 'Jiraiya between two women (research)', maxz=1.5)
A('1530', 'road_day', 'day', ['jiraiya'], 'grin', 'closeup', 'Jiraiya peeping through bushes, nosebleed', maxz=1.4)
A('0708', 'road_day', 'day', ['jiraiya', 'naruto'], 'shout', 'medium', 'Jiraiya jabs a yelling Naruto (comic, speed lines)', maxz=1.5)
A('0464', 'road_day', 'day', ['naruto'], 'grin', 'closeup', 'Naruto grinning with the Gama-chan frog wallet', face=(0.6, 0.3), maxz=1.8)
A('2546', 'road_day', 'day', ['jiraiya'], 'grin', 'closeup', 'Jiraiya soft smile in the forest', face=(0.5, 0.35), maxz=2.0)
A('1485', 'neutral_portrait', 'day', ['jiraiya'], 'determined', 'closeup', 'Jiraiya portrait, sky', face=(0.5, 0.35), maxz=1.6)
A('0518', 'road_day', 'day', ['jiraiya'], 'grin', 'medium', 'Jiraiya dramatic pose on a toad', maxz=1.6)
A('0574', 'neutral_portrait', 'day', ['jiraiya'], 'sad_cry', 'closeup', 'Jiraiya looking down, grave', face=(0.55, 0.4), maxz=1.8)
A('1163', 'neutral_portrait', 'day', ['jiraiya'], 'angry', 'closeup', 'Jiraiya grave, side light (low-res)', maxz=1.25)
A('2545', 'village_day', 'dusk', ['jiraiya', 'naruto'], 'gentle', 'medium', 'Naruto (bandaged arm) on a bench beside Jiraiya, sunset balcony', maxz=1.6)
A('2635', 'river', 'day', ['naruto', 'jiraiya'], 'neutral', 'wide', 'Naruto on a lake, Jiraiya\'s back in the foreground', maxz=1.5)
A('0540', 'river', 'dusk', [], 'neutral', 'wide', 'forested hills under clouds, sun rays', maxz=1.6)
A('0547', 'river', 'day', ['jiraiya'], 'neutral', 'medium', 'Needle Jizo: Jiraiya\'s hair hardened into a spiked mound', maxz=1.5)
A('0343', 'river', 'day', [], 'neutral', 'medium', 'Swamp of the Underworld: snakes sinking in mud', maxz=1.6)
A('2547', 'river', 'day', ['jiraiya'], 'angry', 'closeup', 'Jiraiya breathing fire', maxz=1.5)
A('0560', 'object', 'day', ['jiraiya'], 'neutral', 'closeup', 'Jiraiya\'s fingertips burning with glyphs', maxz=1.4)
A('1718', 'object', 'day', [], 'neutral', 'closeup', 'a Rasengan forming above an open palm', maxz=1.8)
A('2557', 'object', 'day', [], 'neutral', 'closeup', 'a Rasengan held in an open hand against green', maxz=1.5)
A('2027', 'river', 'day', [], 'neutral', 'wide', 'forest edge with a torn, broken tree trunk', maxz=1.8)
A('2122', 'river', 'day', [], 'neutral', 'wide', 'trees slashed apart, motion', maxz=1.5)
A('2292', 'parents_flashback', 'night', ['minato'], 'determined', 'medium', 'the Fourth holding a Rasengan', flashback=True, maxz=1.8)
A('0692', 'parents_flashback', 'night', ['minato'], 'determined', 'wide', 'the Fourth forming a Rasengan, kunai on the ground', flashback=True, maxz=1.6)
A('0797', 'parents_flashback', 'day', ['minato'], 'gentle', 'medium', 'the Fourth in the Hokage cloak', flashback=True, maxz=1.6)
A('0186', 'parents_flashback', 'day', ['jiraiya', 'minato'], 'gentle', 'medium', 'young Minato and teammates with their teacher Jiraiya', flashback=True, maxz=1.5)
A('0445', 'object', 'day', [], 'neutral', 'closeup', 'an open palm in black rain', maxz=1.8)
# ---------------------------------------------------------------- Naruto (blue eyes: shut) + Rasengan training
A('1187', 'neutral_portrait', 'day', ['naruto'], 'determined', 'closeup', 'Naruto serious ECU, both eyes blue', face=(0.5, 0.42), maxz=2.3)
A('0389', 'neutral_portrait', 'day', ['naruto'], 'gentle', 'closeup', 'Naruto calm smile, plain wall', face=(0.5, 0.4), maxz=2.0)
A('1409', 'neutral_portrait', 'day', ['naruto'], 'grin', 'closeup', 'Naruto wink grin with chopsticks', face=(0.62, 0.35), maxz=1.6)
A('1535', 'neutral_portrait', 'day', ['naruto'], 'grin', 'closeup', 'Naruto thumbs-up grin, eyes shut', face=(0.5, 0.4), maxz=1.4)
A('1550', 'training_ground', 'day', ['naruto'], 'angry', 'closeup', 'Naruto gritting teeth behind a post', face=(0.78, 0.42), maxz=1.5)
A('0073', 'neutral_portrait', 'interior', ['naruto'], 'angry', 'closeup', 'Naruto gritting teeth (examinees at the top edges)', face=(0.55, 0.36), maxz=2.0)
A('1480', 'neutral_portrait', 'night', ['naruto'], 'shock', 'closeup', 'Naruto gritted shock, dark (crop: figures at the edges)', face=(0.5, 0.45), maxz=1.6)
A('1380', 'training_ground', 'day', ['naruto'], 'grin', 'medium', 'Naruto sitting, scratching his head', face=(0.52, 0.36), maxz=1.8)
A('0447', 'road_day', 'day', ['naruto'], 'tired_sick', 'closeup', 'Naruto lying on his side in the grass', face=(0.2, 0.58), maxz=1.8)
A('0465', 'training_ground', 'dusk', ['naruto'], 'shout', 'medium', 'Naruto flying kick, sunset streaks', maxz=1.5)
A('0550', 'training_ground', 'dusk', ['naruto'], 'determined', 'medium', 'Naruto holds the water balloon (Rasengan step one), autumn light', face=(0.72, 0.36), maxz=1.6)
A('1186', 'training_ground', 'day', ['naruto'], 'shout', 'medium', 'Naruto shouting, holding the rubber ball (step two)', face=(0.8, 0.45), maxz=1.8)
A('0402', 'training_ground', 'day', ['naruto'], 'grin', 'medium', 'Naruto grinning, a Rasengan in his palm', face=(0.72, 0.35), maxz=1.8)
A('2556', 'object', 'day', ['naruto'], 'neutral', 'closeup', 'a Rasengan spinning in Naruto\'s hand (orange sleeve)', maxz=1.6)
A('0346', 'object', 'day', ['naruto'], 'neutral', 'closeup', 'a Rasengan in a hand, rocks behind', maxz=1.6)
A('2558', 'castle_ruins', 'day', ['naruto', 'naruto_clones'], 'angry', 'medium', 'Naruto and his clone force a Rasengan together, bandaged', face=(0.3, 0.42), maxz=1.6)
A('2634', 'river', 'day', ['naruto', 'naruto_clones', 'jiraiya'], 'determined', 'wide', 'Naruto and a clone raise a Rasengan on a lakeshore, Jiraiya watches', maxz=1.6)
A('0216', 'training_ground', 'day', ['naruto', 'neji'], 'tired_sick', 'medium', 'Naruto on hands and knees in the dirt (CROP lower right; Neji and a clone at left)', maxz=2.0)
A('0534', 'training_ground', 'day', ['naruto_clones'], 'neutral', 'wide', 'clones spread over a field, overhead', clone_points=[[0.3, 0.45], [0.6, 0.6], [0.5, 0.3]], maxz=1.8)
A('0065', 'training_ground', 'day', ['naruto_clones', 'naruto'], 'shout', 'wide', 'clone crowd, forest bright', clone_points=[[0.25, 0.35], [0.5, 0.3]], maxz=1.6, night=False)
A('0349', 'object', 'day', ['naruto_clones'], 'neutral', 'medium', 'a heap of clones bursting into smoke', maxz=1.6)
A('0060', 'training_ground', 'day', ['naruto', 'naruto_clones'], 'shout', 'wide', 'a chain of clones in the forest trees', maxz=1.6, night=False)
# ---------------------------------------------------------------- the fox
for i, n in (('2378', 'Kurama profile behind red bars'), ('0598', 'red eyes in the dark'), ('0959', 'teeth behind the bars'),
             ('2382', 'Kurama behind red bars, tails'), ('0991', 'the cage gate')):
    A(i, 'seal_mindscape', 'interior', ['kurama'], 'smug', 'closeup' if i in ('2378', '0598', '0959') else 'wide', n, maxz=1.8)
# ---------------------------------------------------------------- Tanzaku: Tsunade, Shizune, Tonton, the bar, the bet
A('2435', 'tanzaku_town', 'day', [], 'neutral', 'wide', 'Tanzaku: walled town, castle in the middle, aerial', maxz=1.8)
A('0267', 'tanzaku_town', 'day', [], 'neutral', 'wide', 'a hot-spring town street, red bridge', maxz=1.8)
A('0833', 'castle_ruins', 'day', ['tsunade', 'orochimaru', 'kabuto'], 'angry', 'wide', 'Tsunade\'s back; Orochimaru and Kabuto by the castle wall', maxz=1.8)
A('0441', 'castle_ruins', 'day', ['tsunade'], 'sad_cry', 'closeup', 'Tsunade\'s face over a healing glow (crop out the bandaged arms at top)', maxz=1.8)
A('2429', 'parents_flashback', 'day', ['tsunade', 'nawaki'], 'gentle', 'medium', 'young Tsunade with her little brother Nawaki', flashback=True, maxz=1.6)
A('2433', 'neutral_portrait', 'day', ['tsunade'], 'gentle', 'closeup', 'Tsunade calm half-smile', face=(0.5, 0.33), maxz=2.0)
A('2424', 'neutral_portrait', 'interior', ['tsunade'], 'angry', 'closeup', 'Tsunade glare close-up, diamond mark', face=(0.5, 0.45), maxz=2.0)
A('0496', 'neutral_portrait', 'interior', ['tsunade'], 'angry', 'closeup', 'Tsunade stern (CROP right: an X-ray at left)', maxz=1.8)
A('2418', 'castle_ruins', 'day', ['tsunade'], 'angry', 'closeup', 'Tsunade glare, chakra fist rising', maxz=1.6)
A('2419', 'castle_ruins', 'day', ['tsunade'], 'shock', 'closeup', 'blood soaking Tsunade\'s collar', maxz=1.5)
A('2426', 'castle_ruins', 'day', ['tsunade'], 'shock', 'closeup', 'Tsunade bruised, lower face, blood at the lip', maxz=1.4)
A('0195', 'bar_interior', 'interior', ['tsunade', 'jiraiya'], 'smug', 'medium', 'Tsunade and Jiraiya at the bar table, sake', maxz=1.6)
A('2427', 'bar_interior', 'interior', ['tsunade', 'jiraiya'], 'neutral', 'wide', 'Jiraiya and Tsunade drinking at a table', maxz=1.8)
A('0831', 'bar_interior', 'interior', ['tsunade', 'jiraiya', 'naruto', 'shizune', 'tonton'], 'neutral', 'wide', 'overhead: the bar table, Tonton at the bench', maxz=1.9)
A('0196', 'neutral_portrait', 'day', ['shizune', 'tsunade'], 'neutral', 'medium', 'Shizune and Tsunade side by side, forest', maxz=1.6)
A('2420', 'object', 'day', ['tonton'], 'neutral', 'medium', 'Tonton the pig in her vest and pearls, sand', maxz=1.6)
A('2432', 'object', 'day', ['tonton'], 'neutral', 'medium', 'Tonton with pearls', maxz=1.4)
A('0438', 'tanzaku_town', 'day', ['tonton', 'naruto'], 'shout', 'medium', 'Tonton running in a street, Naruto chasing (CROP Tonton)', maxz=1.8)
A('0771', 'bar_interior', 'interior', ['tsunade', 'naruto', 'shizune'], 'angry', 'medium', 'Tsunade leans in, Naruto lunges, the bar', maxz=1.8)
A('0440', 'bar_interior', 'interior', ['tsunade', 'naruto', 'shizune'], 'angry', 'medium', 'Naruto challenges Tsunade in the bar', maxz=1.6)
A('0401', 'object', 'day', [], 'neutral', 'wide', 'a body\'s chakra pathways glowing (the eye\'s view)', maxz=1.6)
A('0394', 'castle_ruins', 'day', ['tsunade', 'kabuto'], 'angry', 'medium', 'Tsunade\'s chakra strike sends Kabuto reeling', maxz=1.6)
A('0561', 'object', 'day', [], 'neutral', 'closeup', 'the First Hokage\'s green crystal necklace on a cord', maxz=1.6)
A('2637', 'village_day', 'day', ['tsunade'], 'neutral', 'wide', 'Tsunade from behind, the gamble kanji on her coat, over rooftops', maxz=1.6)
# ---------------------------------------------------------------- Orochimaru, Kabuto
A('1392', 'neutral_portrait', 'interior', ['orochimaru'], 'smug', 'closeup', 'Orochimaru smiling, purple dark', face=(0.5, 0.38), maxz=2.2)
A('0897', 'neutral_portrait', 'day', ['orochimaru', 'hiruzen'], 'smug', 'closeup', 'Orochimaru under the Kazekage hat (CROP Orochimaru)', maxz=2.0)
A('0179', 'neutral_portrait', 'day', ['orochimaru', 'anko'], 'smug', 'closeup', 'Orochimaru stern, white robe (CROP Orochimaru: young Anko at right)', maxz=2.0)
A('1737', 'neutral_portrait', 'night', ['orochimaru'], 'smug', 'medium', 'Orochimaru, tongue out, hands raised, dark', maxz=1.8)
A('0444', 'neutral_portrait', 'night', ['orochimaru'], 'smug', 'closeup', 'Orochimaru\'s face peeling (Forest of Death memory)', flashback=True, maxz=1.6)
A('2319', 'castle_ruins', 'day', ['orochimaru'], 'angry', 'medium', 'the Kusanagi sliding out of Orochimaru\'s mouth', maxz=1.3)
A('1683', 'castle_ruins', 'day', ['jiraiya', 'orochimaru'], 'angry', 'medium', 'Jiraiya\'s hair shield blocks Orochimaru\'s sword', maxz=1.6)
A('0442', 'castle_ruins', 'day', ['tsunade', 'orochimaru'], 'angry', 'wide', 'Tsunade\'s kick sends Orochimaru up a pole', maxz=1.6)
A('0077', 'summons', 'day', ['tsunade', 'orochimaru', 'jiraiya', 'kabuto'], 'determined', 'wide', 'the three Sannin on three panels', maxz=1.6)
A('1767', 'summons', 'day', ['tsunade', 'orochimaru', 'jiraiya', 'kabuto'], 'determined', 'wide', 'the three Sannin on three panels (variant)', maxz=1.6)
A('1785', 'neutral_portrait', 'day', ['kabuto'], 'smug', 'closeup', 'Kabuto smiling, glasses, forest', face=(0.6, 0.38), maxz=1.8)
A('0373', 'neutral_portrait', 'day', ['kabuto'], 'smug', 'closeup', 'Kabuto close, Sound headband', face=(0.5, 0.45), maxz=1.8)
A('1546', 'castle_ruins', 'day', ['kabuto', 'tsunade'], 'smug', 'medium', 'Kabuto smiling on a green plain (Tsunade at the edge)', maxz=1.4)
A('0092', 'neutral_portrait', 'day', ['kabuto'], 'gentle', 'medium', 'Kabuto (Leaf headband) with his exam team, masked', flashback=True, maxz=1.6)
A('0178', 'object', 'interior', ['kabuto'], 'smug', 'closeup', 'Kabuto fans his ninja info cards', maxz=1.5)
A('0137', 'castle_ruins', 'day', ['kabuto'], 'angry', 'medium', 'Kabuto\'s chakra scalpels, blue light on both hands', maxz=1.8)
A('0372', 'castle_ruins', 'day', [], 'neutral', 'medium', 'a chakra scalpel strikes up at a pair of legs (blue light)', maxz=1.6)
A('0416', 'castle_ruins', 'day', ['kabuto'], 'neutral', 'medium', 'a wound knitting under Kabuto\'s healing, steam', maxz=1.6)
A('0177', 'castle_ruins', 'day', ['naruto', 'kabuto'], 'angry', 'medium', 'Naruto attacks, Kabuto\'s chakra hand', maxz=1.6)
A('1105', 'castle_ruins', 'day', ['naruto', 'naruto_clones', 'kabuto'], 'angry', 'medium', 'two Narutos strike Kabuto, blood', maxz=1.5)
A('1660', 'castle_ruins', 'day', ['naruto', 'kabuto'], 'angry', 'medium', 'Naruto drives the Rasengan into Kabuto', maxz=1.6)
A('0951', 'castle_ruins', 'day', ['naruto', 'kabuto'], 'angry', 'medium', 'the Rasengan hits Kabuto, spiral', maxz=1.6)
A('2632', 'castle_ruins', 'day', ['naruto', 'kabuto', 'tsunade'], 'angry', 'medium', 'Kabuto grips a bloodied Naruto, Tsunade behind (blue eyes)', maxz=1.8)
A('2561', 'castle_ruins', 'day', ['naruto', 'tsunade'], 'gentle', 'medium', 'Tsunade heals Naruto, green glow over his chest', maxz=1.8)
A('0772', 'castle_ruins', 'day', ['tsunade', 'naruto'], 'gentle', 'medium', 'Tsunade kisses Naruto\'s forehead, gold light', maxz=1.6)
A('0276', 'castle_ruins', 'day', ['tsunade', 'naruto'], 'gentle', 'medium', 'Tsunade kisses Naruto\'s forehead, white light', maxz=1.6)
A('0167', 'road_day', 'day', ['jiraiya', 'naruto', 'shizune'], 'shout', 'wide', 'Jiraiya, Naruto and Shizune racing through the forest', maxz=1.6)
A('0138', 'rooftop', 'day', ['sasuke'], 'angry', 'medium', 'Sasuke charging, Chidori crackling in his hand', maxz=1.6)
# ---------------------------------------------------------------- summons
A('2551', 'summons', 'day', ['manda', 'orochimaru'], 'angry', 'wide', 'Manda\'s huge head, Orochimaru tiny on top', maxz=1.8)
A('2346', 'summons', 'day', ['manda', 'katsuyu'], 'angry', 'wide', 'Manda coiled around Katsuyu', maxz=1.6)
A('2436', 'summons', 'day', ['manda', 'katsuyu'], 'angry', 'wide', 'Katsuyu splits into slugs over Manda\'s coils', maxz=1.6)
A('2437', 'summons', 'day', ['manda', 'katsuyu'], 'angry', 'wide', 'Katsuyu\'s acid strikes Manda', maxz=1.6)
A('2438', 'summons', 'day', ['manda', 'katsuyu', 'gamabunta'], 'angry', 'wide', 'slug and toad against the coiled snake, green plain', maxz=1.6)
A('2440', 'summons', 'day', ['katsuyu'], 'neutral', 'wide', 'Katsuyu, the giant slug, against the sky', maxz=1.8)
A('0193', 'summons', 'day', ['gamabunta', 'jiraiya'], 'angry', 'wide', 'Gamabunta and Jiraiya breathe the Toad Oil Flame Bullet', maxz=1.6)
A('2554', 'summons', 'day', ['gamabunta'], 'angry', 'closeup', 'Gamabunta close, pipe, scar', maxz=1.6)
A('0359', 'summons', 'day', ['gamabunta'], 'angry', 'medium', 'Gamabunta with his sword', maxz=1.6)
A('2548', 'summons', 'day', ['gamabunta'], 'angry', 'medium', 'Gamabunta\'s water gunshot', maxz=1.6)
A('2550', 'summons', 'day', ['gamabunta', 'manda'], 'angry', 'medium', 'Gamabunta holds Manda\'s jaws open', maxz=1.5)
# ---------------------------------------------------------------- the Leaf again: Kakashi, Sasuke, the roof, the night
A('1338', 'neutral_portrait', 'day', ['kakashi'], 'neutral', 'closeup', 'Kakashi portrait, village', face=(0.5, 0.35), maxz=2.0)
A('1803', 'neutral_portrait', 'day', ['kakashi'], 'neutral', 'closeup', 'Kakashi portrait, trees', face=(0.5, 0.32), maxz=1.6)
A('1759', 'neutral_portrait', 'day', ['kakashi'], 'neutral', 'closeup', 'Kakashi in a street (CROP eyes / mask)', face=(0.5, 0.3), maxz=2.0)
A('0376', 'neutral_portrait', 'day', ['kakashi'], 'neutral', 'medium', 'Kakashi, hand at his mask, autumn', maxz=1.6)
A('1194', 'neutral_portrait', 'day', ['sasuke'], 'angry', 'closeup', 'Sasuke, clean, street', face=(0.5, 0.42), maxz=2.0)
A('1376', 'neutral_portrait', 'day', ['sasuke'], 'angry', 'closeup', 'Sasuke, hands clasped, glare', face=(0.5, 0.35), maxz=2.0)
A('2636', 'neutral_portrait', 'day', ['sasuke'], 'angry', 'closeup', 'Sasuke calm, Leaf street (HD)', face=(0.5, 0.35), maxz=2.0)
A('0874', 'neutral_portrait', 'day', ['sasuke', 'naruto'], 'angry', 'medium', 'Sasuke grabs Naruto\'s collar, profile (crop Sasuke)', maxz=2.4)
A('2325', 'hospital', 'interior', ['sasuke', 'naruto'], 'angry', 'medium', 'Sasuke (dark shirt) and Naruto face each other, plain wall', maxz=1.3)
A('0220', 'rooftop', 'day', ['naruto', 'sasuke'], 'angry', 'medium', 'hospital roof face-off: Naruto (blue eyes) and Sasuke (red Sharingan)', maxz=2.3)
A('0010', 'rooftop', 'day', ['naruto_clones', 'sasuke'], 'angry', 'wide', 'clone ring around Sasuke on the hospital roof', maxz=1.8)
A('0860', 'rooftop', 'day', ['naruto', 'sasuke', 'sakura'], 'angry', 'wide', 'hospital roof: Rasengan and Chidori about to collide, water tank', maxz=2.0)
A('0871', 'rooftop', 'day', ['kakashi', 'naruto', 'sasuke'], 'angry', 'wide', 'Kakashi throws both boys into the water tanks', maxz=2.0)
A('0910', 'rooftop', 'day', ['kakashi', 'naruto', 'sasuke', 'sakura'], 'angry', 'wide', 'Kakashi catches both wrists, the tank behind', maxz=1.6)
A('0146', 'rooftop', 'day', ['sasuke'], 'angry', 'wide', 'a burst of fire with speed lines', maxz=1.5)
A('1955', 'village_night', 'night', [], 'neutral', 'wide', 'a full moon in a cloudy night sky over a gate (CROP the sky)', maxz=2.0)
A('1089', 'village_night', 'day', ['sasuke'], 'sad_cry', 'wide', 'Sasuke alone on a post over still water, from behind', maxz=1.5)

# ---------------------------------------------------------------- ns_ eye frames (left eye red, three tomoe); valid only in eye-open beats (wl.frame_only)
NS = {
    'ns_0004': ('closeup', 'determined', 'extreme close-up, serious, one blue eye one red', (0.5, 0.42), 2.4),
    'ns_0003': ('medium', 'shout', 'shouting, holding the rubber ball, red left eye', (0.8, 0.45), 1.8),
    'ns_0014': ('medium', 'determined', 'water balloon in hand, red left eye, autumn light', (0.72, 0.36), 1.7),
    'ns_0024': ('closeup', 'gentle', 'calm smile, red left eye', (0.5, 0.4), 2.2),
    'ns_0012': ('closeup', 'angry', 'gritting teeth, red left eye (examinees at the top edges)', (0.55, 0.36), 2.0),
    'ns_0006': ('closeup', 'shock', 'shocked, dark, red left eye (figures at the edges)', (0.5, 0.45), 1.6),
    'ns_0028': ('medium', 'grin', 'grin, hand on headband, red left eye', (0.52, 0.36), 1.8),
    'ns_0039': ('closeup', 'grin', 'wink grin with chopsticks, red left eye', (0.62, 0.35), 1.6),
    'ns_0040': ('closeup', 'tired_sick', 'lying on his side, red left eye', (0.22, 0.58), 1.8),
    'ns_0023': ('wide', 'shout', 'clone crowd, the front face red-eyed lower right', (0.76, 0.86), 1.8),
    'ns_0001': ('closeup', 'angry', 'furious, red left eye (CROP Naruto: Sakura at left, shirtless)', (0.8, 0.28), 2.0),
    'ns_0009': ('medium', 'determined', 'calm, determined, red left eye (CROP Naruto: Sasuke right half)', (0.3, 0.38), 2.0),
    'ns_0037': ('medium', 'angry', 'bloodied, red left eye, Kabuto\'s hand on his headband, Tsunade behind', (0.42, 0.6), 1.8),
    'ns_0007': ('closeup', 'shout', 'shouting, a forming Rasengan in his hand, red left eye (movie frame, snow light)', (0.75, 0.35), 1.6),
}
for i, (sc, ex, n, f, mz) in NS.items():
    who = ['naruto', 'naruto_clones'] if i == 'ns_0023' else (['naruto', 'kabuto', 'tsunade'] if i == 'ns_0037' else ['naruto'])
    A(i, 'neutral_portrait', 'day', who, ex, sc, n, face=f, maxz=mz)
W['ns_0040']['scene'] = 'road_day'
for k, v in W.items():
    if k != '_note' and 'naruto' in (v.get('who') or []):
        v['ok_as_night'] = True
json.dump(W, open(P + 'whitelist.json', 'w'), indent=1)
print(len(W) - 1, 'frames')
