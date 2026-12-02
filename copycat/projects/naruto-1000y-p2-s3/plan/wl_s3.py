"""Builds copycat/projects/naruto-1000y-p2-s3/whitelist.json (hand-verified frames, picture editor pass).
Every frame below was looked at on a contact sheet (build/copycat/naruto-1000y-p2-s3/wl/*.jpg) before it was listed.
Labels per copycat/whitelist.py; earlier labels (faces / clone_points / focus) are reused where a frame was verified before.
ERA: young-Naruto frames carry only b001..b103 (he is 12-13 in IX-X and early XI); teen (Shippuden) Naruto frames only
b104..b193 (he turns fourteen at b104).  Sage-mode close-ups are pinned as eye crops in X (orange pigment + toad pupils only).
Run: python wl_s3.py"""
import json, glob
from pathlib import Path
PROJ = Path(__file__).resolve().parent.parent
ROOT = PROJ.parents[2]
V = {x["id"]: x for x in json.loads((ROOT / "assets/cache/naruto/vault.json").read_text())["assets"]}
OLD = {}
for f in sorted(glob.glob(str(ROOT / "copycat/projects/naruto-*/whitelist.json"))):
    if "p2-s3" in f:
        continue
    for k, v in json.loads(Path(f).read_text()).items():
        if not k.startswith("_"):
            OLD.setdefault(k, v)

YOUNG = ["b001..b103"]
TEEN = ["b104..b193"]
# id | scene | time | who (comma) | expression | scale | ok_as_night | note | extra (focus=x,y ; face=who:x,y ; only=Y|T|b..b ; flashback)
T = """
0073|neutral_portrait|interior|naruto|determined|closeup|1|gritting at a desk (crop his face)|only=Y|face=naruto:0.5,0.25
0141|training_ground|day|naruto|shout|medium|0|leaping at the sun|only=Y
0389|neutral_portrait|day|naruto|gentle|closeup|1|soft smile, plain wall|only=Y
0402|training_ground|day|naruto|determined|medium|0|Naruto with Rasengan|only=Y
0447|road_day|day|naruto|calm|closeup|1|lying in the grass, looking up (a bug on the blade)|only=Y
0464|road_day|day|naruto|grin|closeup|0|grinning with the frog wallet|only=Y
0465|training_ground|dusk|naruto|shout|medium|1|flying kick, sunset sky|only=Y
0502|training_ground|day|naruto|determined|medium|0|walking on water, shirtless (the duck pond)|only=Y
0550|training_ground|dusk|naruto|determined|medium|1|Rasengan balloon, sunset light|only=Y
0892|village_day|day|naruto|sad_cry|wide|1|alone on the swing (memory)|only=Y|flashback
0913|aftermath|day|naruto|sad_cry|medium|1|crying (crop his face only)|only=Y|face=naruto:0.35,0.35
1185|neutral_portrait|day|naruto|calm|medium|1|calm in a forest, black shirt (crop out the girl at right)|only=Y|focus=0.3,0.4|face=naruto:0.3,0.33
1186|training_ground|day|naruto|grin|medium|0|rubber ball grin|only=Y
1187|neutral_portrait|day|naruto|determined|closeup|1|serious, eyes wide|only=Y
1380|training_ground|day|naruto|thinking|medium|1|sitting, scratching his head|only=Y
1409|neutral_portrait|day|naruto|grin|closeup|1|wink with chopsticks|only=Y
1480|neutral_portrait|night|naruto|shock|closeup|1|wide-eyed shock, dark|only=Y
1535|neutral_portrait|day|naruto|grin|closeup|1|thumbs-up grin|only=Y
1547|neutral_portrait|day|naruto|shout|closeup|1|grimace, motion blur (crop out the pink face at right)|only=Y|face=naruto:0.3,0.63
1550|training_ground|day|naruto|determined|closeup|1|gritting teeth behind a post|only=Y
1552|neutral_portrait|day|naruto|angry|closeup|1|angry, vines|only=Y
1791|training_ground|day|naruto|shout|closeup|1|Rasengan charge shout|only=Y
1378|neutral_portrait|day|naruto|calm|medium|1|eyes closed, hands together in a sign (Kakashi top-left: crop him out)|only=Y|face=naruto:0.42,0.55
2633|neutral_portrait|day|naruto|shout|closeup|0|fist raised (Past Arc, HD)|only=Y|face=naruto:0.5,0.45
0397|training_ground|day|naruto,hinata,kiba|calm|wide|0|sitting cross-legged (crop to Naruto, left)|only=Y
2631|village_day|day|naruto,villagers|nervous|medium|0|hands up, nervous (crop out the girl at left)|only=Y
2545|road_day|dusk|naruto,jiraiya|gentle|medium|1|Naruto and Jiraiya on a bench at sunset|only=Y
2635|road_day|day|naruto,jiraiya|determined|wide|0|Naruto on a lake, Jiraiya's back (training on the road)|only=Y
2634|road_day|day|naruto,naruto_clones,jiraiya|determined|wide|0|Naruto and a clone raise a big Rasengan, Jiraiya at right|only=Y
0900|gate|day|naruto,jiraiya|neutral|wide|0|Jiraiya and Naruto walk out of the gate|only=Y
0708|road_day|day|jiraiya,naruto|shock|medium|0|Jiraiya grabs a yelling Naruto (comic)|only=Y
0952|campfire_night|night|naruto,jiraiya|gentle|wide|1|campfire under the stars, two tiny figures|only=Y
0214|object|day|naruto,toads|determined|medium|1|writing his name on the toad contract (crop the scroll / the hand only)
0010|training_ground|day|naruto_clones,sasuke|intense|wide|0|clone circle around Sasuke on a roof
1061|forest_night|night|naruto_clones|shout|wide|1|a thousand clones in the dark forest|only=Y
1109|forest_night|night|naruto_clones|shout|wide|1|clone crowd in the dark forest|only=Y
0065|training_ground|day|naruto_clones|shout|wide|0|clone crowd, bright forest|only=Y
0349|object|day|naruto_clones|neutral|wide|1|a heap of clones bursting into smoke
0443|training_ground|day|naruto,naruto_clones|shout|medium|0|two Narutos combo|only=Y
0534|training_ground|day|naruto_clones|neutral|wide|0|clones in a field from above|only=Y
2534|neutral_portrait|day|naruto|calm|closeup|1|teen Naruto calm portrait, rock|only=T|face=naruto:0.5,0.4
2681|neutral_portrait|day|naruto|calm|closeup|1|teen Naruto calm portrait (second angle of 2534; use rarely)|only=T|face=naruto:0.5,0.4
1749|neutral_portrait|day|naruto|grin|closeup|0|teen Naruto smiling, sky|only=T|face=naruto:0.48,0.45
2463|neutral_portrait|night|naruto|shout|closeup|1|teen Naruto gritting his teeth, grey|only=T|face=naruto:0.45,0.4
2342|neutral_portrait|night|naruto|shock|closeup|1|teen Naruto shocked, black background|only=T|face=naruto:0.5,0.45
2444|village_day|day|naruto|grin|wide|0|teen Naruto on a pole above the Leaf, Hokage faces behind|only=T
1670|road_day|day|naruto,jiraiya|calm|wide|0|teen Naruto and Jiraiya back to back under a tree, a big scroll|only=T
2682|waterfall|day|naruto|calm|medium|0|teen Naruto lying on the grass holding up a leafy stem|only=T
1717|waterfall|day|naruto,toads|shout|medium|0|wind cannon with Gamatatsu, Naruto's back|only=T
2467|training_ground|day|naruto,naruto_clones|shout|medium|0|teen Naruto and a clone push a big Rasengan|only=T|face=naruto:0.22,0.25
2485|training_ground|day|naruto,naruto_clones|shout|medium|0|teen clones in a burst of speed lines|only=T
2517|myoboku|day|naruto,naruto_clones|determined|wide|0|three Sage-mode Narutos form Rasengans|only=T
2516|myoboku|day|naruto,naruto_clones|determined|wide|0|two Sage-mode Narutos hold big Rasengans|only=T
2514|myoboku|day|naruto_clones|calm|wide|1|two clones sit cross-legged by the oil falls, gathering nature energy|only=T
1853|myoboku|day|naruto,fukasaku|calm|wide|0|a sage clone summoned home in rings of smoke|only=T
2513|myoboku|day|naruto|determined|closeup|1|Sage Mode close-up (toad eyes)|only=b074..b079,b097..b101,b104..b193|face=naruto:0.5,0.45
2528|myoboku|day|naruto|determined|closeup|0|Sage Mode portrait, sky|only=b074..b079,b097..b101,b104..b193|face=naruto:0.5,0.5
2506|myoboku|day|naruto|determined|closeup|1|Sage Mode eyes, extreme close-up|only=b074..b079,b097..b101,b104..b193|face=naruto:0.5,0.42
2510|myoboku|day|naruto,fukasaku,toads|determined|wide|0|Sage Mode Naruto on Gamabunta's head|only=T
2533|myoboku|day|naruto,fukasaku|calm|closeup|1|Fukasaku on teen Naruto's shoulder, eyes shut|only=T
2539|myoboku|day|fukasaku,naruto|shout|medium|0|Fukasaku lunges with the staff, Naruto's face hidden|focus=0.3,0.5
2505|myoboku|day|naruto,toads|gentle|medium|0|teen Naruto with grown Gamakichi|only=T
2492|myoboku|day|toads,naruto|neutral|wide|0|teen Naruto tiny before the Great Toad Sage's throne|only=T
2657|waterfall|day|naruto,yamato|neutral|wide|0|a waterfall between cliffs (crop above the figures)|only=T
2515|myoboku|day|fukasaku|neutral|closeup|1|Fukasaku close-up, cape
2542|myoboku|day|fukasaku|smug|closeup|1|Fukasaku close with his staff
2544|myoboku|day|fukasaku|determined|medium|0|Fukasaku crouched, heaving a great stone
2524|myoboku|day|fukasaku,shima|calm|medium|0|Fukasaku lying on a mat, Shima's back
2543|myoboku|day|fukasaku,naruto|shout|medium|0|Fukasaku's staff swing (crop to Fukasaku and the staff)|focus=0.3,0.25
2537|myoboku|day|fukasaku,jiraiya|neutral|medium|0|Fukasaku on Jiraiya's shoulder (crop to Fukasaku)|focus=0.38,0.55
2518|myoboku|day|fukasaku,shima|shout|wide|0|Fukasaku and Shima in the air, a sound-wave spiral
2540|myoboku|night|jiraiya,fukasaku,shima|determined|closeup|1|Jiraiya in Sage Mode, the two toads on his shoulders, glowing eyes
1712|myoboku|day|jiraiya,fukasaku,shima|shout|wide|0|Sage Jiraiya and the toads, fire and oil stream
2530|myoboku|day|jiraiya,fukasaku|shout|wide|0|Sage Art Goemon, fire and wind
2541|myoboku|day|jiraiya|shock|wide|0|Jiraiya kicked across the spike rocks
2526|myoboku|day|shima|neutral|closeup|1|Shima close-up
2519|myoboku|day|shima|shout|wide|0|Shima spits a stream through the dust
2490|myoboku|day||neutral|wide|1|Mount Myoboku: giant leaves, mushroom rocks, waterfall, sunrise
2491|myoboku|interior|toads|neutral|wide|1|the Great Toad Sage on his throne
2504|myoboku|day|toads|neutral|wide|0|the field of petrified toads around the oil fountain (a tiny figure)
2511|myoboku|day|toads|shout|wide|0|three great toads in a cloud of smoke
2520|myoboku|day|toads|neutral|closeup|0|Gamabunta close-up
2522|myoboku|day|toads|calm|wide|0|two great toads at a low table, waterfalls behind
2525|myoboku|day||neutral|wide|0|Myoboku's spike rocks and the toad tower
2553|myoboku|interior|toads|neutral|medium|1|a great toad with a pipe
1485|neutral_portrait|day|jiraiya|determined|closeup|0|Jiraiya portrait
0518|road_day|day|jiraiya|determined|medium|0|Jiraiya pose
0574|neutral_portrait|day|jiraiya|thinking|closeup|1|Jiraiya close, looking up
2546|neutral_portrait|day|jiraiya|gentle|closeup|0|Jiraiya smiling, forest
2560|neutral_portrait|day|jiraiya|neutral|closeup|0|Jiraiya close (crop away the elders)|focus=0.2,0.5
0560|object|day|jiraiya|neutral|closeup|1|Jiraiya's fingers glowing with seal kanji
1163|neutral_portrait|interior|jiraiya|determined|closeup|1|Jiraiya grave, side light
1530|road_day|day|jiraiya|grin|closeup|0|Jiraiya peeping through the bushes (comic)
1477|inn|interior|jiraiya|grin|medium|1|Jiraiya between two women in a tavern, grinning
0167|road_day|day|jiraiya|smug|medium|0|Jiraiya smirks (crop his face)|focus=0.75,0.6
2547|neutral_portrait|day|jiraiya|determined|closeup|0|Jiraiya breathing fire, face close
2495|rain_village|day|jiraiya|neutral|wide|1|Jiraiya alone in the rain on a lake, the Rain's towers
1538|rain_flashback|interior|jiraiya,orochimaru,rain_orphans|neutral|wide|1|the Sannin with the Rain orphans (flashback)|flashback
2423|village_day|dusk|tsunade,jiraiya|neutral|wide|1|Tsunade on a bench, Jiraiya walking away at sunset
0186|parents_flashback|day|jiraiya,minato|calm|medium|0|young Minato with his teacher Jiraiya|flashback
2433|neutral_portrait|day|tsunade|calm|closeup|0|Tsunade calm portrait
1366|neutral_portrait|day|sakura|gentle|closeup|0|Sakura smiling
0483|neutral_portrait|day|sakura|gentle|medium|0|Sakura with a flower
1194|neutral_portrait|day|sasuke|neutral|closeup|0|Sasuke, street
1376|neutral_portrait|day|sasuke|smug|closeup|0|Sasuke, hands clasped
0874|neutral_portrait|day|sasuke,naruto|neutral|closeup|0|Sasuke profile (crop to Sasuke only)|focus=0.25,0.4
0138|training_ground|day|sasuke|intense|medium|0|Sasuke charging, white lightning in his hand
0144|training_ground|day|sasuke|determined|medium|0|Sasuke throws a shuriken
1392|neutral_portrait|night|orochimaru|smug|closeup|1|Orochimaru smiling portrait
0391|neutral_portrait|day|orochimaru|smug|closeup|1|Orochimaru true face
1785|neutral_portrait|day|kabuto|smug|closeup|1|Kabuto smiling
0373|neutral_portrait|day|kabuto|smug|closeup|1|Kabuto smile
0956|hideout|night|orochimaru,kabuto|neutral|wide|1|Orochimaru and Kabuto in a dark cave
0598|seal_mindscape|interior|kurama|angry|closeup|1|red eyes in the dark
0959|seal_mindscape|interior|kurama|angry|closeup|1|teeth behind the bars
0991|seal_mindscape|interior|kurama|angry|wide|1|the cage gate
2236|seal_mindscape|interior|kurama|calm|wide|1|Kurama lying behind the bars, ripples
2378|seal_mindscape|interior|kurama|neutral|closeup|1|Kurama's face in profile, red bars
2380|seal_mindscape|interior|kurama|angry|wide|1|Kurama gripping the bars, Naruto small below
2381|seal_mindscape|interior|kurama|neutral|wide|1|red cage dark, eyes in the dark
2382|seal_mindscape|interior|kurama|angry|medium|1|Kurama behind red bars, tails
2379|seal_mindscape|interior|kurama|grin|closeup|1|Kurama's grin (crop to the face only, never the figure below)|focus=0.5,0.3
0357|sand_village|day|gaara|neutral|closeup|1|Gaara calm portrait
0396|sand_village|day|gaara|sad|medium|1|small Gaara alone on a sand dune
1428|neutral_portrait|night|gaara|cold|closeup|1|Gaara close-up, light across his face
1429|neutral_portrait|day|gaara|cold|closeup|1|Gaara close-up
2454|sand_village|dusk|gaara|calm|closeup|1|Gaara as Kazekage, orange sky
2670|neutral_portrait|day|gaara|calm|closeup|0|Gaara (Shippuden) calm close-up
0819|sand_village|interior|gaara|calm|medium|1|Gaara in white Kazekage robes writing at a desk
1705|sand_village|interior|gaara|tired_sick|medium|1|Gaara at a desk, hand over his face, dark office
1352|neutral_portrait|day|gaara|neutral|closeup|0|Gaara portrait
2445|sand_village|day||neutral|wide|0|Sunagakure: the Kazekage dome
0826|sand_village|day||neutral|wide|0|a Sand village dome building, sky
1617|sand_village|day||neutral|wide|0|the Sand's academy front
2455|sand_village|night||neutral|wide|1|a wall of sand over the Sand village rooftops
1131|sand_village|dusk|temari,sand_ninja|determined|medium|1|Temari leads Sand ninja, orange sky
0747|mist_village|day||neutral|wide|1|Kirigakure: towers in the mist
0171|mist_village|dusk||neutral|wide|1|a fishing town at sunset (Land of Waves)
0619|mist_village|day||neutral|wide|0|the Great Naruto Bridge from above
2398|cloud|day|killer_bee,kisame|shout|closeup|0|Killer B (crop to B only, left)|focus=0.2,0.4
2032|stone_village|day||neutral|wide|0|a walled village in red rock country (the Stone)
1368|object|interior|kage|neutral|wide|1|five banners: water, wind, fire, earth, lightning (crop to the banners)|focus=0.5,0.2
2532|rain_village|night||neutral|wide|1|the Rain village under a storm (a beast at left: crop right)|focus=0.65,0.5
2496|rain_village|night|pain|neutral|wide|1|the Rain: grey towers and pipes, a cloak small at left
2536|rain_village|night||neutral|wide|1|the Rain village gate, a hooded figure before it
2494|rain_village|night|pain|neutral|wide|1|a dark pipe-tunnel mouth, a cloaked figure small at its centre
2498|rain_village|night|konan,jiraiya|neutral|wide|1|paper wings over the Rain's pipes (crop to the pipes)|focus=0.4,0.7
0445|object|night||neutral|closeup|1|an open palm in black rain
2493|rain_village|night|konan|neutral|wide|1|a cloaked woman in the rain on water, paper sheets flying (the village's eyes)
1097|rain_flashback|night|jiraiya,orochimaru,tsunade|neutral|wide|1|the young Sannin in the rain (flashback)|flashback
2489|rain_village|day|pain,konan|neutral|medium|1|Pain on the top of a tower, the Rain's spires (crop to Pain)|focus=0.75,0.45
2512|rain_village|interior|pain|neutral|closeup|1|Pain frontal close-up, ringed eyes, studs on the nose
2508|rain_village|night|pain|neutral|closeup|1|a Path of Pain in shadow, ringed eyes
2507|rain_village|night|pain|neutral|closeup|1|a Path of Pain close-up, orange hair, studs
2509|object|night|pain|neutral|closeup|1|a Rinnegan, ring inside ring
1257|object|night|pain,jiraiya|shock|closeup|1|black rods driven down (crop to the rods only)|focus=0.42,0.1
2523|rain_flashback|night|yahiko,konan,nagato|sad|wide|1|Yahiko's group in the rain (flashback)|flashback
2531|rain_flashback|day|yahiko,konan,nagato|neutral|medium|1|the Rain orphans at a window (flashback)|flashback
0635|object|day||neutral|closeup|0|a row of three-pronged kunai
0706|object|day||neutral|closeup|0|a kunai thrown, speed lines
1707|parents_flashback|interior|minato|neutral|medium|0|the Fourth's cloak, a three-pronged kunai|flashback
0921|parents_flashback|night|minato|determined|wide|1|Minato's flash jump in the forest|flashback
0638|parents_flashback|day|minato,kakashi|intense|wide|1|Minato's Flying Thunder God|flashback
0823|parents_flashback|day|minato|gentle|closeup|0|young Minato smiling|flashback
0749|parents_flashback|day|minato|gentle|closeup|0|Minato portrait|flashback
2639|gate|day||neutral|wide|0|the Leaf's main gate, empty
0433|town|day|villagers|neutral|wide|1|a town street from above
0255|town|night||neutral|wide|1|houses at night
0034|town|dusk|villagers|neutral|wide|1|a ramen stand at sunset
0540|road_day|day||neutral|wide|0|forest hills, clouds, sunrays
1870|road_day|dusk||neutral|wide|1|dawn sun over the hills
1951|road_day|day|villagers|neutral|wide|0|a snowy forest path (crop to the snow and trees)|focus=0.2,0.5
2658|waterfall|day||neutral|wide|0|a waterfall over a mossy ridge, mist
2659|waterfall|day||neutral|wide|0|a waterfall between root-covered cliffs
2660|waterfall|day||neutral|wide|0|a tall waterfall over red cliffs, tiny figures
1047|object|day|sakura|neutral|wide|0|leaves flying (crop to the leaves at top)|focus=0.6,0.15
0713|aftermath|day||neutral|wide|0|the Leaf flattened into a crater
1611|aftermath|day||neutral|wide|0|the crater where the Leaf stood
2203|object|interior||neutral|closeup|1|hands holding a tied scroll
2538|object|day|fukasaku,tsunade|neutral|wide|0|a scroll of names (crop to the names at bottom right)|focus=0.8,0.85
2148|object|night||neutral|closeup|1|a scroll pressed flat, dark|focus=0.75,0.5
1146|object|night||neutral|closeup|1|a page of writing held flat by a hand
"""
OUT = {"_note": "naruto-1000y-p2-s3: hand-verified frames (picture editor pass, contact sheets in build/copycat/naruto-1000y-p2-s3/wl/); labels per copycat/whitelist.py"}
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
        elif ex.startswith("only="):
            v = ex[5:]
            L["only"] = YOUNG if v == "Y" else TEEN if v == "T" else v.split(",")
        elif ex == "flashback":
            L["flashback"] = True
    OUT[aid] = L
(PROJ / "whitelist.json").write_text(json.dumps(OUT, indent=1))
print(len(OUT) - 1, "frames")
