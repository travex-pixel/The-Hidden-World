"""Builds copycat/projects/naruto-1000y-p2-s2/whitelist.json (hand-verified frames, picture editor pass).
Every frame below was looked at on a contact sheet (build/copycat/naruto-1000y-p2-s2/wl/*.jpg) before it was listed.
Labels per copycat/whitelist.py; Part 1 labels (faces / clone_points / focus) are reused where a frame was already verified there.
Run: python wl_s2.py"""
import json, glob
from pathlib import Path
PROJ = Path(__file__).resolve().parent.parent
ROOT = PROJ.parents[2]
V = {x["id"]: x for x in json.loads((ROOT / "assets/cache/naruto/vault.json").read_text())["assets"]}
OLD = {}
for f in sorted(glob.glob(str(ROOT / "copycat/projects/naruto-*/whitelist.json"))):
    if "p2-" in f:
        continue
    for k, v in json.loads(Path(f).read_text()).items():
        if not k.startswith("_"):
            OLD.setdefault(k, v)

# id | scene | time | who (comma) | expression | scale | ok_as_night | note | extra (focus=x,y ; face=who:x,y ; flashback)
T = """
0389|neutral_portrait|day|naruto|gentle|closeup|1|Naruto soft smile, plain wall
1187|neutral_portrait|day|naruto|determined|closeup|1|Naruto serious, eyes wide, street
1409|neutral_portrait|day|naruto|grin|closeup|1|Naruto wink with chopsticks
1480|neutral_portrait|night|naruto|shock|closeup|1|Naruto gritted shock, dark
1535|neutral_portrait|day|naruto|grin|closeup|1|thumbs-up grin
1547|neutral_portrait|day|naruto|shout|closeup|1|grimace, motion blur (crop out the pink face at right)|face=naruto:0.3,0.63
1550|training_ground|day|naruto|determined|closeup|1|gritting teeth behind a post
1791|training_ground|day|naruto|shout|closeup|1|Rasengan charge shout|rasengan
0141|training_ground|day|naruto|shout|medium|0|Naruto leaping at the sun
0465|training_ground|dusk|naruto|shout|medium|1|flying kick, sunset sky
1124|training_ground|day|naruto,kakashi|shout|medium|0|lunges at Kakashi
1380|training_ground|day|naruto|thinking|medium|1|sitting, scratching head
1185|neutral_portrait|day|naruto|calm|medium|1|Naruto calm in forest, black shirt (crop out the girl at right)|focus=0.3,0.4
0913|aftermath|day|naruto|sad_cry|medium|1|Naruto crying (crop his face only)|face=naruto:0.35,0.35
0892|village_day|day|naruto|sad_cry|wide|1|alone on the swing
0952|campfire_night|night|naruto|gentle|wide|1|campfire under the stars, two tiny figures
2210|campfire_night|night|naruto|neutral|medium|1|Naruto carries the giant scroll (legs + scroll)
0402|training_ground|day|naruto|determined|medium|0|Naruto with Rasengan|rasengan
0346|object|day|naruto|neutral|closeup|0|Rasengan in Naruto's hand|rasengan
1718|object|day|naruto|neutral|closeup|1|Rasengan sphere in hand|rasengan
2556|object|day|naruto|neutral|closeup|0|Rasengan in an open palm, orange sleeve|rasengan
0464|road_day|day|naruto|grin|closeup|0|Naruto grinning with Gama-chan wallet on the road (ep 86)
0550|training_ground|dusk|naruto|determined|medium|1|Rasengan training balloon, sunset light
0073|classroom_academy|interior|naruto|determined|closeup|1|gritting teeth
0447|road_day|day|naruto|neutral|closeup|1|Naruto lying in the grass, looking up
0214|object|day|naruto|determined|medium|1|Naruto writing his name in blood on a scroll
0561|object|day||neutral|closeup|1|the First Hokage's crystal necklace on a cord
1105|castle_ruins|day|naruto,naruto_clones,kabuto|shout|medium|1|two Narutos hit Kabuto, blood|fight
0177|castle_ruins|day|naruto,kabuto|shout|medium|1|Naruto attacks, Kabuto's chakra hand|fight
1660|castle_ruins|day|naruto,kabuto|shout|medium|1|Naruto drives a Rasengan into Kabuto|fight
0951|castle_ruins|day|naruto,kabuto|shout|medium|1|Rasengan hits Kabuto, swirl|fight
2632|castle_ruins|day|naruto,kabuto,tsunade|shock|medium|1|Kabuto grips bloodied Naruto, Tsunade behind|fight
2561|castle_ruins|day|naruto,tsunade|gentle|medium|1|Tsunade heals Naruto, green glow
0440|bar_interior|interior|tsunade,naruto,shizune|angry|medium|1|Naruto challenges Tsunade in the bar
0771|bar_interior|interior|tsunade,naruto,shizune|angry|medium|1|Tsunade and Naruto face off in the bar
0276|castle_ruins|day|tsunade,naruto|gentle|medium|1|Tsunade kisses Naruto's forehead, white
0772|castle_ruins|day|tsunade,naruto|gentle|medium|1|Tsunade kisses Naruto's forehead, gold light
0831|bar_interior|interior|tsunade,jiraiya,naruto,shizune|neutral|wide|1|overhead: the bar table, Tonton at the bench
0195|bar_interior|interior|tsunade,jiraiya|neutral|medium|1|Tsunade drugs Jiraiya's sake
0708|road_day|day|jiraiya,naruto|shock|medium|0|Jiraiya grabs a yelling Naruto (comic)
0900|gate|day|jiraiya,naruto|neutral|wide|1|Jiraiya and Naruto walk out through the Leaf gate
2545|village_day|dusk|jiraiya,naruto|neutral|medium|1|Jiraiya arms crossed (crop Jiraiya only)|focus=0.72,0.3
0148|hospital|interior|naruto,sakura|sad|medium|1|Naruto at the hospital window
2325|hospital|interior|naruto,sasuke|calm|medium|1|Sasuke (dark shirt) and Naruto look at each other
0220|neutral_portrait|day|naruto,sasuke|calm|medium|1|Naruto and Sasuke face-off; Sasuke's eyes red
0874|neutral_portrait|day|naruto,sasuke|angry|medium|1|Sasuke grabs Naruto's collar, profile
0203|training_ground|day|naruto,sasuke|angry|medium|0|Naruto and Sasuke grappling on a hill|fight
0240|training_ground|day|naruto,sasuke|grin|medium|1|Sasuke and Naruto close
0060|training_ground|day|naruto,naruto_clones|shout|wide|0|clones in the forest trees
0065|training_ground|day|naruto_clones,naruto|shout|wide|0|clone crowd, forest bright
0029|village_night|night|naruto_clones|shout|wide|1|clone crowd, dark forest
1061|village_night|night|naruto_clones|shout|wide|1|thousand clones, dark
1109|village_night|night|naruto_clones|shout|wide|1|clone crowd, dark
0534|training_ground|day|naruto_clones|grin|wide|0|clones in a field, overhead
0010|training_ground|day|naruto_clones,sasuke|shout|wide|0|clone circle around Sasuke
0349|object|day|naruto_clones|shout|medium|1|a heap of clones bursting into smoke
0518|road_day|day|jiraiya|shout|medium|0|Jiraiya's dramatic pose on a toad
1145|village_day|day|jiraiya,gamabunta|grin|medium|0|Jiraiya arrives on a giant toad
1485|neutral_portrait|day|jiraiya|determined|closeup|1|Jiraiya portrait
0574|neutral_portrait|interior|jiraiya|sad|closeup|1|Jiraiya looking down, tired
1163|neutral_portrait|interior|jiraiya|determined|closeup|1|Jiraiya grave, side light
2546|road_day|day|jiraiya|gentle|closeup|1|Jiraiya soft smile in the forest
1530|road_day|day|jiraiya|grin|closeup|0|Jiraiya peeping through the bushes, nosebleed
1477|bar_interior|interior|jiraiya|grin|medium|0|Jiraiya with two girls (research)
0186|parents_flashback|day|jiraiya,minato|calm|medium|0|young Minato with his teacher Jiraiya|flashback
0193|summons|day|jiraiya,gamabunta|shout|wide|0|Gamabunta and Jiraiya breathe fire
0560|object|interior|jiraiya|determined|closeup|1|Jiraiya's fingertips burning with seal glyphs
0598|seal_mindscape|interior|kurama|angry|closeup|0|red eyes dark
0950|seal_mindscape|night|kurama|angry|wide|0|chained
0959|seal_mindscape|interior|kurama|angry|closeup|0|teeth bars
0991|seal_mindscape|interior|kurama|angry|wide|0|cage gate
2236|seal_mindscape|interior|kurama|angry|wide|0|cage with ripples
2378|seal_mindscape|interior|kurama|angry|closeup|0|Kurama face in red-bar cage, profile
2380|seal_mindscape|interior|kurama|angry|wide|0|Kurama gripping bars, tiny figure below
2381|seal_mindscape|interior|kurama|neutral|wide|0|red cage dark, eyes in the dark
2382|seal_mindscape|interior|kurama|angry|medium|0|Kurama behind red bars, tails
0926|parents_flashback|night|minato,kurama|determined|wide|0|the Fourth facing the Nine-Tails|flashback
0692|parents_flashback|night|minato|determined|wide|0|Minato, Rasengan, kunai scattered on the ground|flashback
2292|parents_flashback|night|minato|determined|medium|0|Minato holds a Rasengan|flashback
0921|parents_flashback|night|minato|determined|wide|0|Minato's flash jump in the forest|flashback
0797|neutral_portrait|day|minato|determined|medium|0|Minato in the Hokage cloak|flashback
1707|parents_flashback|day|minato|neutral|medium|0|Fourth Hokage cloak, three-pronged kunai|flashback
0749|neutral_portrait|day|minato|gentle|closeup|0|Minato portrait|flashback
0823|neutral_portrait|day|minato|gentle|closeup|0|young Minato smiling|flashback
1182|parents_flashback|interior|minato|gentle|closeup|0|Minato smiling|flashback
1825|parents_flashback|day|minato|determined|medium|0|Minato with giant Rasengan|flashback
0916|parents_flashback|day|minato,kakashi,obito,rin|neutral|medium|0|Team Minato standing|flashback
1123|parents_flashback|interior|minato,kakashi,obito,rin|grin|medium|0|Team Minato smiling pose|flashback
0635|object|day||neutral|closeup|1|row of three-pronged kunai
0706|object|day||neutral|closeup|1|a kunai thrown, speed lines
0556|object|day||neutral|medium|1|a log in a puff of smoke (substitution)
0540|establishing|dusk||neutral|wide|1|forest hills, clouds, sun rays
2435|tanzaku_town|day||neutral|wide|1|Tanzaku Quarters from above, castle in the middle
0267|tanzaku_town|day||neutral|wide|0|a hot-spring town street, bridge
0222|hospital|day||neutral|wide|0|Konoha hospital exterior
0712|hospital|day||neutral|wide|1|Konoha hospital exterior, wooden
2238|village_night|night||neutral|wide|1|Konoha roofs at night
0656|establishing|day||neutral|wide|0|Konoha from above
1615|gate|day||neutral|wide|0|Hokage monument (crop to the first faces only)
2418|castle_ruins|day|tsunade|angry|closeup|1|Tsunade's fist charged with chakra, glare|fight
2419|castle_ruins|day|tsunade|tired_sick|closeup|1|Tsunade bloodied, collar|fight
2421|castle_ruins|day|tsunade|determined|closeup|1|Tsunade bleeding, seal released on forehead|fight
2422|castle_ruins|day|tsunade|determined|medium|1|Tsunade bloodied, hands together|fight
2424|neutral_portrait|interior|tsunade|angry|closeup|1|Tsunade glare closeup
2427|bar_interior|interior|tsunade,jiraiya|neutral|wide|1|Jiraiya and Tsunade drinking at a table
2428|bar_interior|interior|tsunade|grin|medium|0|Tsunade's love of gambling (comic, cards and cash)
2429|parents_flashback|day|tsunade|gentle|medium|0|young Tsunade with her little brother Nawaki|flashback
2433|neutral_portrait|day|tsunade|calm|closeup|1|Tsunade calm portrait
0441|neutral_portrait|day|tsunade|calm|closeup|1|Tsunade's face over green healing light (crop out the arms at top)|focus=0.5,0.6
0442|castle_ruins|day|tsunade,orochimaru|shout|wide|1|Tsunade sends Orochimaru flying|fight
0394|castle_ruins|day|tsunade,kabuto|shout|medium|1|Tsunade strikes at Kabuto|fight
0833|castle_ruins|day|tsunade,kabuto,orochimaru|neutral|wide|1|Tsunade's back; Kabuto and Orochimaru by the castle wall
1767|summons|day|tsunade,orochimaru,kabuto,jiraiya|determined|wide|0|the three Sannin on their summons
2281|training_ground|day|tsunade,sakura|neutral|wide|0|Sakura and Tsunade facing each other
2430|tanzaku_town|day|shizune|neutral|closeup|1|Shizune portrait
2420|object|day|tonton|neutral|medium|0|Tonton the pig
2432|object|day|tonton|neutral|medium|0|Tonton the pig with pearls
2551|summons|day|manda,orochimaru|angry|wide|1|Manda, the great snake
0359|summons|day|gamabunta|angry|medium|1|Gamabunta with his sword
0461|summons|night|gamabunta|angry|wide|1|Gamabunta summoned, dark
2548|summons|day|gamabunta|shout|medium|0|Gamabunta's water gunshot
2440|summons|day|katsuyu|neutral|wide|0|Katsuyu, the great slug
2436|summons|day|katsuyu,manda|shout|wide|0|Katsuyu splits, Manda
2437|summons|day|katsuyu,manda|shout|wide|0|Katsuyu's acid hits Manda
2438|summons|day|katsuyu,manda,gamabunta|shout|wide|0|toad and slug against the snake
0897|neutral_portrait|day|orochimaru|smug|closeup|1|Orochimaru (classic) revealed under the Kazekage hat, the Third at left (crop Orochimaru only)|face=orochimaru:0.68,0.42
1433|neutral_portrait|day|orochimaru|smug|closeup|1|Orochimaru (classic) close, high black collar, sky
0179|neutral_portrait|day|orochimaru,anko|neutral|closeup|1|Orochimaru (classic) stern, white robe; young Anko at right (crop Orochimaru only)|face=orochimaru:0.3,0.33
1392|neutral_portrait|interior|orochimaru|smug|closeup|1|Orochimaru smiling portrait
0391|neutral_portrait|day|orochimaru|smug|closeup|1|Orochimaru true face
1469|village_night|night|orochimaru|smug|closeup|1|Orochimaru, tongue out, dark
1737|neutral_portrait|night|orochimaru|smug|medium|1|Orochimaru, tongue, hands raised, dark
1771|neutral_portrait|interior|orochimaru|calm|closeup|1|Orochimaru in white
2319|castle_ruins|day|orochimaru|angry|medium|1|Orochimaru lunges, the Kusanagi out of his mouth|fight
0956|hideout|night|orochimaru,kabuto|neutral|wide|1|Orochimaru and Kabuto in a dark cave
0137|castle_ruins|day|kabuto|determined|medium|1|Kabuto's chakra scalpel hands
0373|neutral_portrait|day|kabuto|smug|closeup|1|Kabuto smile
1546|neutral_portrait|day|kabuto|gentle|medium|1|Kabuto smiling
1785|neutral_portrait|day|kabuto|smug|closeup|1|Kabuto smiling
0178|object|interior|kabuto|smug|closeup|1|Kabuto fans his info cards
1338|neutral_portrait|day|kakashi|neutral|closeup|1|Kakashi portrait
1803|neutral_portrait|day|kakashi|neutral|closeup|1|Kakashi portrait
1759|neutral_portrait|day|kakashi|neutral|closeup|1|Kakashi (crop eyes / mask only)
0376|neutral_portrait|day|kakashi|neutral|closeup|1|Kakashi, hand at mask, autumn
2383|hospital|interior|kakashi,tsunade,jiraiya|calm|wide|1|hospital room: Kakashi in bed, Tsunade and Jiraiya
0702|neutral_portrait|day|hiruzen|gentle|closeup|1|the Third, hat
1069|neutral_portrait|day|hiruzen|gentle|closeup|1|the Third, hat
1029|neutral_portrait|night|sakura|sad_cry|closeup|1|Sakura crying, dark
1090|neutral_portrait|night|sakura,sasuke|sad_cry|closeup|1|Sakura tears, Sasuke behind
1194|neutral_portrait|day|sasuke|neutral|closeup|1|Sasuke, clean, street
1376|neutral_portrait|day|sasuke|smug|closeup|1|Sasuke, hands clasped
0144|training_ground|day|sasuke|determined|medium|1|Sasuke throws shuriken
0172|training_ground|day|sasuke|determined|closeup|1|Sasuke with windmill shuriken
0404|interior|interior|sasuke|tired_sick|medium|1|Sasuke lying hurt on a wooden floor
1265|object|day|sasuke|angry|closeup|1|Sharingan eye close-up (Sasuke)
0209|neutral_portrait|day|itachi,sasuke|shock|medium|1|Itachi pins Sasuke to the wall
1103|neutral_portrait|interior|itachi,sasuke|shout|medium|1|Itachi kicks Sasuke, one move|fight
0211|neutral_portrait|interior|itachi|neutral|closeup|1|Itachi Sharingan closeup
0837|neutral_portrait|day|itachi|neutral|closeup|1|Itachi in the Akatsuki cloak
1038|seal_mindscape|night|itachi,kakashi|neutral|wide|1|Tsukuyomi: Kakashi on the cross
1641|seal_mindscape|night|itachi,kakashi|neutral|wide|1|Tsukuyomi: red sky, crosses, cloaks
"""
OUT = {"_note": "naruto-1000y-p2-s2: hand-verified frames (picture editor pass, contact sheets in build/copycat/naruto-1000y-p2-s2/wl/); labels per copycat/whitelist.py"}
for line in T.strip().splitlines():
    f = line.split("|")
    i, scene, time, who, expr, scale, night, note = f[:8]
    aid = "nr_" + i
    a = V[aid]
    L = dict(scene=scene, time=time, who=[w for w in who.split(",") if w], expression=expr, scale=scale,
             ok_as_night=night == "1", note=note, w=a["width"], h=a["height"])
    o = OLD.get(aid, {})
    for k in ("focus", "faces", "clone_points"):
        if k in o:
            L[k] = o[k]
    for ex in f[8:]:
        if ex.startswith("focus="):
            L["focus"] = [float(x) for x in ex[6:].split(",")]
        elif ex.startswith("face="):
            w_, xy = ex[5:].split(":")
            L.setdefault("faces", {})[w_] = [float(x) for x in xy.split(",")]
        elif ex == "flashback":
            L["flashback"] = True
        elif ex == "fight":
            L["fight"] = True
        elif ex == "rasengan":
            L["power"] = "rasengan"
    OUT[aid] = L
(PROJ / "whitelist.json").write_text(json.dumps(OUT, indent=1))
print(len(OUT) - 1, "frames")
