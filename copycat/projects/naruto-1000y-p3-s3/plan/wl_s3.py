"""Builds copycat/projects/naruto-1000y-p3-s3/whitelist.json (hand-verified frames, picture editor pass, "THE BROTHERS").
Every frame below was looked at on a contact sheet (build/copycat/naruto-1000y-p3-s3/scratch/sheets/*.jpg) before it was listed.
Shippuden-era Naruto / Sakura / Sasuke only in the present (no Part 1 child frames, no curse mark, no Taka, no Akatsuki-cloak Sasuke,
no Sasuke Mangekyo); kid frames of Itachi / Sasuke and the massacre are memories only (`flashback`, `memory` power in the plan).
Itachi: no bloodied / dying frames except nr_0739 / nr_3090 (only on b143 / b150, where he falls before he is saved); no reanimated
Itachi (nr_2981-2990 left out).  Hiruzen: only his living Part I frames (no reanimated war look).  Labels per copycat/whitelist.py.
Run: python wl_s3.py"""
import json
from pathlib import Path
PROJ = Path(__file__).resolve().parent.parent
ROOT = PROJ.parents[2]
V = {x["id"]: x for x in json.loads((ROOT / "assets/cache/naruto/vault.json").read_text())["assets"]}

# id | scene | time | who (comma) | expression | scale | ok_as_night | note | extra (focus=x,y ; face=who:x,y ; flashback ; fight)
T = """
2850|pain_lair|night|naruto,nagato,konan|neutral|wide|1|Naruto faces Nagato and Konan inside the tree
2837|forest|day|naruto|neutral|wide|1|Naruto walks to the giant tree
2849|pain_lair|night|nagato|sad|closeup|1|Nagato in his machine|face=nagato:0.5,0.35
2851|pain_lair|night|nagato|sad|closeup|1|Nagato close, red hair|face=nagato:0.5,0.4
1463|pain_lair|night|masked_man,nagato|cold|medium|1|the masked man and Nagato in the dark
0211|neutral_portrait|interior|itachi,naruto|cold|closeup|1|Itachi's Sharingan above Naruto's hair (crop the eyes)|face=itachi:0.5,0.35
3019|neutral_portrait|interior|itachi,naruto|cold|closeup|1|Itachi's red eyes over Naruto's hair|face=itachi:0.5,0.3
1955|uchiha_flashback|night|itachi|cold|wide|1|Itachi alone in the moonlit Uchiha district|flashback
1917|uchiha_flashback|night|itachi|cold|wide|1|white moon, red sky, a figure on a pole|flashback
1627|uchiha_flashback|night||neutral|wide|1|an Uchiha street at night (crop the top: bodies below)|flashback
2093|uchiha_flashback|night|itachi|neutral|wide|1|monochrome Uchiha police HQ|flashback
2912|neutral_portrait|day|sasuke,naruto|determined|closeup|0|split: Sasuke (left) and Naruto (right) faces|face=sasuke:0.25,0.45
3014|training_ground|day|naruto,naruto_clones|shout|wide|0|teen clones leaping, kunai flying|face=naruto:0.62,0.62
2794|neutral_portrait|interior|naruto|sad|closeup|1|Naruto in warm low light, eyes lowered|face=naruto:0.5,0.45
2819|crater|day||neutral|wide|0|the Leaf flattened into a crater, from the sky
0713|crater|day||neutral|wide|0|the crater ringed by forest
1611|crater|day||neutral|wide|0|the crater from above, warm light
3024|crater|day|naruto_clones|shout|wide|0|a long line of teen clones braced up a grey slope
2999|training_ground|day|naruto,naruto_clones|shout|medium|0|a crowd of teen clones, the front one gritting his teeth|face=naruto:0.33,0.45
3013|village_day|day|naruto,naruto_clones|grin|medium|0|a row of teen clones on a wall, signs|face=naruto:0.42,0.45
2651|root_base|night||neutral|wide|1|a dim corridor and stairs, a figure waiting
2815|root_base|night||neutral|wide|1|Root's chambers: a long dark hall
2121|root_base|interior||neutral|wide|1|an underground hall: a Leaf-crest door, stairs, empty rooms
2119|root_base|interior||neutral|wide|1|stone pillars in a dusty underground room
2120|root_base|interior||neutral|wide|1|a stair cut into dark rock
1235|root_base|night|danzo,root|cold|wide|1|Danzo in a dark stone hall among Root
2371|root_base|night|root|cold|wide|1|a wall of Root masks above hooded figures
1138|root_base|night|root,anbu|cold|medium|1|a crowd of masked Root
2650|neutral_portrait|night|danzo|cold|closeup|1|Danzo close, bandaged|face=danzo:0.45,0.4
2680|neutral_portrait|night|danzo|cold|closeup|1|Danzo bandaged, grey-blue light|face=danzo:0.5,0.4
2362|root_base|night|danzo,root|cold|medium|1|Danzo with a Root agent at a barred door
2368|root_base|night|danzo,root|cold|medium|1|Danzo flanked by two masked Root
2463|neutral_portrait|day|naruto|shout|closeup|1|teen Naruto gritted teeth, tears, grey|face=naruto:0.5,0.45
3022|neutral_portrait|day|naruto|shout|closeup|0|teen Naruto shout, kunai raised, sepia|face=naruto:0.55,0.35
2793|archive_library|interior|naruto,shikamaru|neutral|wide|1|teen Naruto in an archive of shelves
0806|object|night||neutral|wide|1|a glowing sealing scroll, ninja around
0699|neutral_portrait|day|kakashi|smug|closeup|0|Kakashi lazy eye, paper in hand|face=kakashi:0.55,0.45
2665|neutral_portrait|day|kakashi|calm|closeup|0|Kakashi close, rock behind|face=kakashi:0.7,0.45
2918|neutral_portrait|night|kakashi|calm|closeup|1|Kakashi close, dark green|face=kakashi:0.5,0.45
1140|neutral_portrait|interior|kakashi|calm|medium|1|Kakashi reading his orange book, light
1338|neutral_portrait|day|kakashi|neutral|closeup|0|Kakashi close, sky|face=kakashi:0.5,0.4
1803|neutral_portrait|day|kakashi|neutral|closeup|0|Kakashi close, trees|face=kakashi:0.5,0.4
2664|neutral_portrait|day|kakashi|determined|closeup|0|Kakashi lifts his headband, Sharingan|face=kakashi:0.55,0.4
2240|training_ground|day|kakashi|grin|wide|0|Kakashi thumbs up
2203|object|interior||neutral|closeup|1|hands holding a tied scroll
2148|object|night||neutral|closeup|1|a scroll pressed flat, dark
3096|object|interior|itachi|neutral|closeup|1|hands open a bingo book on Itachi's page
2992|neutral_portrait|day|naruto|shock|closeup|0|Naruto wide-eyed, grey on white|face=naruto:0.55,0.4
2342|neutral_portrait|night|naruto|shock|closeup|1|teen Naruto stunned, black ground|face=naruto:0.5,0.4
2351|uchiha_flashback|day|itachi,sasuke|neutral|wide|1|the Uchiha clan gathered under the crest|flashback
3084|uchiha_flashback|interior|itachi,sasuke|neutral|medium|1|young Itachi and Sasuke with their father, lamp light|flashback
3053|uchiha_flashback|interior||cold|closeup|1|Fugaku Uchiha close|flashback
0922|uchiha_flashback|night|itachi,anbu|neutral|medium|1|young Itachi in an ANBU cat mask from behind|flashback
2443|hokage_office|interior|elders|cold|medium|1|Homura and Koharu (crop away Tsunade's back)
2653|neutral_portrait|interior|elders|cold|closeup|1|Homura close, glasses|face=elders:0.5,0.4
0594|hokage_office|interior|hiruzen,danzo,elders|cold|wide|1|the council room: Homura, Koharu, Danzo, the Third|flashback
2353|uchiha_flashback|night|itachi|sad|closeup|1|young Itachi, sad, dark teal|flashback
2401|uchiha_flashback|night|itachi|sad|closeup|1|Itachi at night, a tear (massacre night)|flashback
3026|neutral_portrait|day|naruto|determined|closeup|0|teen Naruto serious, green hills|face=naruto:0.5,0.4
0635|object|day||neutral|wide|0|a row of three-pronged kunai
2727|training_ground|day|naruto,naruto_clones|determined|wide|0|four teen clones form a Rasenshuriken|face=naruto:0.4,0.4
1208|uchiha_flashback|night|itachi|sad|closeup|1|Itachi trembling, tears, before that night|flashback
1464|uchiha_flashback|night|itachi|sad|medium|1|Itachi with his parents before that night|flashback
3007|uchiha_flashback|night|itachi,danzo,root|cold|wide|1|Itachi with Danzo and a Root ninja on a night rooftop (the order)|flashback
0576|hokage_office|interior|danzo|cold|wide|1|clan council at a map table, Danzo at the head|flashback
0053|village_night|night||neutral|wide|1|the Hokage faces on the mountain, dark
0382|village_day|day|hiruzen|neutral|medium|1|the Third with his pipe (crop to him)|face=hiruzen:0.27,0.25
0855|hokage_office|interior|hiruzen|thinking|medium|1|the Third with his pipe and crystal ball|face=hiruzen:0.5,0.3
2534|neutral_portrait|day|naruto|calm|closeup|1|teen Naruto calm portrait, rock|face=naruto:0.5,0.4
2681|neutral_portrait|day|naruto|calm|closeup|1|teen Naruto calm portrait (second angle)|face=naruto:0.5,0.4
0760|neutral_portrait|day|hiruzen|sad|closeup|1|the old Third close (crop right, away from Shisui)|face=hiruzen:0.73,0.4
0316|neutral_portrait|night|hiruzen,danzo|sad|closeup|1|the Third, tired eyes (crop to him, left)|face=hiruzen:0.3,0.35
0702|neutral_portrait|day|hiruzen|neutral|closeup|1|the Third in his hat|face=hiruzen:0.5,0.5
1054|object|interior|hiruzen|neutral|closeup|1|the old Third with his pipe draws with a brush|face=hiruzen:0.68,0.35
0610|hokage_office|interior|hiruzen|neutral|wide|1|the Third seated in his office
0690|hokage_office|interior|hiruzen,elders|neutral|wide|1|the Third at the council bench, shinobi below
1384|village_day|day|hiruzen|neutral|medium|0|the Third among chunin (crop to the Third)
0626|uchiha_flashback|day|itachi,hiruzen|sad|wide|1|Itachi kneels before the Third: keep my brother safe|flashback
1003|uchiha_flashback|night|itachi,sasuke|gentle|medium|1|young Itachi holds baby Sasuke|flashback
3086|uchiha_flashback|dusk|itachi,sasuke|gentle|wide|1|young Itachi carries little Sasuke down a Leaf street at pink dusk|flashback
2545|village_day|day|jiraiya,naruto|neutral|medium|0|Jiraiya (arms folded) and Naruto on a bench|face=jiraiya:0.7,0.3
1163|neutral_portrait|interior|jiraiya|determined|closeup|1|Jiraiya close, hard look|face=jiraiya:0.6,0.4
1485|neutral_portrait|day|jiraiya|gentle|closeup|0|Jiraiya portrait|face=jiraiya:0.5,0.4
2546|neutral_portrait|day|jiraiya|calm|closeup|0|Jiraiya close, forest|face=jiraiya:0.5,0.4
0518|village_day|day|jiraiya|grin|medium|0|Jiraiya posing on a toad
3000|bar_interior|interior|jiraiya|grin|medium|1|Jiraiya laughing, sake (crop to him)
2685|village_day|day|jiraiya,kakashi|neutral|wide|0|Jiraiya and Kakashi in a Leaf street, smoke
2789|neutral_portrait|day|naruto|sad_cry|closeup|1|teen Naruto crying|face=naruto:0.5,0.4
3034|neutral_portrait|day|naruto|sad_cry|closeup|1|teen Naruto weeping|face=naruto:0.5,0.4
2969|neutral_portrait|night|naruto|determined|closeup|1|teen Naruto, fist forward, dark|face=naruto:0.6,0.45
2533|myoboku|day|naruto|calm|closeup|1|teen Naruto, eyes shut (crop away Fukasaku)|face=naruto:0.62,0.45
2381|seal_mindscape|night|kurama,naruto|neutral|wide|1|dark cage, eyes in the dark, Naruto tiny
2380|seal_mindscape|night|kurama,naruto|angry|wide|1|Kurama gripping the bars, Naruto small below
0598|seal_mindscape|night|kurama|angry|closeup|1|Kurama's red eyes in the dark
0959|seal_mindscape|night|kurama|angry|wide|1|Kurama's teeth through the bars
0991|seal_mindscape|night|kurama|neutral|wide|1|Kurama behind the cage gate
2236|seal_mindscape|night|kurama|neutral|wide|1|Kurama lying behind the bars, water ripples
2341|seal_mindscape|night|kurama|angry|wide|1|red fox chakra boiling
2378|seal_mindscape|night|kurama|gentle|closeup|1|Kurama in profile behind red bars
2382|seal_mindscape|night|kurama|angry|wide|1|Kurama behind red bars, tails
3018|seal_mindscape|night|kurama,naruto|grin|closeup|1|Kurama's huge grin, Naruto tiny before it
3025|seal_mindscape|night|kurama,naruto|angry|wide|1|Kurama glaring down at small Naruto
1189|seal_mindscape|night|kurama|angry|wide|1|the fox snarling in the dark
0992|parents_flashback|day|kurama,kushina|neutral|wide|1|Kushina's chains hold the fox|flashback
2527|neutral_portrait|day|naruto|determined|closeup|1|Kurama-mode eyes, golden light
0983|battlefield|day|naruto,naruto_clones|shout|wide|0|Kurama-cloak clones with Rasengans (crop the top)
0654|battlefield|night|naruto|shout|closeup|1|Kurama-cloak Naruto close, glowing (crop right)|face=naruto:0.72,0.45
0518|village_day|day|jiraiya|grin|medium|0|Jiraiya posing on a toad
2682|training_ground|day|naruto|calm|medium|0|Naruto lying on grass, face at left|face=naruto:0.25,0.6
3038|establishing|day|naruto|calm|wide|0|teen Naruto from behind on a cliff, green hills
1870|road_day|dusk||neutral|wide|0|the sun rising over the hills
0543|hospital|interior|tsunade,sakura|determined|wide|1|Tsunade and Sakura, a green-glowing scroll
2648|hospital|day|naruto,sakura|gentle|medium|0|green chakra hands on a chest (crop to hands and glow)
2802|hospital|day|sakura|calm|medium|0|Sakura heals a girl with green chakra
2838|hospital|day|sakura|calm|wide|0|Sakura heals someone lying down, green glow
2433|neutral_portrait|day|tsunade|calm|closeup|0|Tsunade calm|face=tsunade:0.5,0.35
2424|neutral_portrait|interior|tsunade|angry|closeup|1|Tsunade glare|face=tsunade:0.5,0.4
2418|neutral_portrait|interior|tsunade|angry|closeup|1|Tsunade close, chakra fist|face=tsunade:0.65,0.4
2637|village_day|day|tsunade|calm|medium|0|Tsunade from behind over the Leaf rooftops
2814|hospital|day|tsunade|determined|wide|0|Tsunade in a ring of seals, chakra rising, ninja around
2561|hospital|day||calm|closeup|0|green healing palms on a chest (crop to hands and glow ONLY)
2919|ichiraku|day|naruto,sakura|grin|medium|0|teen Naruto grinning at Ichiraku|face=naruto:0.83,0.62
3020|neutral_portrait|day|naruto|shock|medium|0|teen Naruto (crop away Konohamaru)|face=naruto:0.8,0.3
2664|neutral_portrait|day|kakashi|determined|closeup|0|Kakashi lifts his headband, Sharingan
2409|object|night|itachi|cold|closeup|1|Itachi's Mangekyo, extreme close
2514|myoboku|day|naruto,naruto_clones|calm|wide|0|two sage clones meditating
2830|myoboku|day|naruto,naruto_clones|calm|wide|0|clones popping into smoke around a meditating Naruto
1170|neutral_portrait|day|sakura|shock|closeup|0|Sakura reaching out|face=sakura:0.45,0.3
2669|neutral_portrait|day|sakura|angry|closeup|0|Sakura furious|face=sakura:0.45,0.35
1191|neutral_portrait|day|sakura|smug|closeup|0|Sakura smirking (crop away the Inner Sakura drawing)|face=sakura:0.75,0.35
1590|neutral_portrait|day|sakura|gentle|closeup|0|Sakura smiling|face=sakura:0.5,0.4
2649|neutral_portrait|day|sakura|sad_cry|closeup|0|Sakura in tears|face=sakura:0.5,0.38
2677|hospital|interior||neutral|wide|1|a hospital ward, beds
2678|hospital|dusk||neutral|wide|0|Konoha hospital at dusk
0222|hospital|day||neutral|wide|0|the Leaf hospital
2641|neutral_portrait|day|sasuke|determined|medium|0|Sasuke drives a Chidori blade down|fight
2644|road_day|day|sasuke|calm|wide|0|Sasuke walking with his sword (crop him only)
2787|neutral_portrait|interior|sasuke|calm|closeup|1|Shippuden Sasuke close, blue-grey wall|face=sasuke:0.5,0.35
1325|neutral_portrait|interior|sasuke|cold|closeup|1|Sasuke close, dark collar, calligraphy behind|face=sasuke:0.5,0.4
1421|neutral_portrait|night|sasuke|cold|closeup|1|Sasuke's eyes, dark|face=sasuke:0.5,0.5
3009|neutral_portrait|day|sasuke|calm|closeup|1|Sasuke eyes shut, white-grey glow|face=sasuke:0.5,0.4
2781|neutral_portrait|night|sasuke|shout|medium|1|Sasuke charging a Chidori, dark rain|fight
0933|neutral_portrait|dusk|sasuke|sad_cry|closeup|0|Sasuke weeping, warm orange light|face=sasuke:0.5,0.45
2785|neutral_portrait|dusk|sasuke|sad_cry|closeup|0|Sasuke weeping at sunset|face=sasuke:0.5,0.4
1265|object|night|sasuke|cold|closeup|1|Sasuke's three-tomoe Sharingan, extreme close
1311|object|night|itachi|cold|closeup|1|Itachi's Sharingan, eye close-up
2909|training_ground|day|naruto,sasuke|shout|wide|0|Chidori meets Rasengan, Naruto and Sasuke|fight
3093|uchiha_hideout|night|itachi|calm|closeup|1|Itachi close, calm, dark stone wall|face=itachi:0.5,0.4
3089|neutral_portrait|day|itachi|tired_sick|closeup|0|Itachi worn, grey sky|face=itachi:0.62,0.42
3095|object|night|itachi|cold|closeup|1|Itachi's Sharingan eye under black hair, extreme close
3090|object|night|itachi|tired_sick|closeup|1|Itachi's Mangekyo straining (b150 only)
0739|uchiha_hideout|day|itachi|tired_sick|closeup|0|Itachi falls, bloodied smile (b143 only)
2400|road_day|day|itachi|calm|medium|0|Itachi on the riverside walk
1472|neutral_portrait|day|itachi|calm|closeup|0|Itachi portrait, sea|face=itachi:0.5,0.4
1585|neutral_portrait|day|itachi|calm|closeup|0|Itachi portrait, sea (second take)|face=itachi:0.5,0.4
3087|neutral_portrait|day|itachi|calm|closeup|0|Itachi portrait, blue sky and sea|face=itachi:0.5,0.4
0837|neutral_portrait|day|itachi|calm|closeup|0|Itachi in the Akatsuki cloak, forest|face=itachi:0.5,0.35
0653|forest|night|masked_man,itachi|cold|medium|1|the masked man (left) and Itachi (right), forest night
1330|forest|day|itachi|calm|medium|0|Itachi with a crow on his arm
2357|object|day||cold|closeup|0|a crow with a red Sharingan eye
2356|forest|day|itachi|calm|medium|0|Itachi's body breaking into crows
2773|uchiha_hideout|day||neutral|wide|0|the Uchiha hideout: a ruined round fortress on a hill
3085|uchiha_hideout|night|itachi,sasuke|cold|wide|1|Sasuke enters the dark hideout hall; Itachi on the throne far off
3092|uchiha_hideout|night|itachi|cold|medium|1|Itachi before a glowing genjutsu shape
3033|uchiha_hideout|night|itachi|cold|closeup|1|Itachi's Sharingan face, lightning streaks|fight
2770|uchiha_hideout|night|itachi,sasuke|shout|wide|1|Itachi and Sasuke clash in the dark hall|fight
2771|uchiha_hideout|night|itachi,sasuke|shout|wide|1|Sasuke's Chidori blade against Itachi|fight
2772|uchiha_hideout|night|itachi,sasuke|shout|wide|1|Itachi and Sasuke lock blades, sparks|fight
2774|uchiha_hideout|night|itachi|shout|closeup|1|Itachi before a wall of lightning|fight
2777|uchiha_hideout|day|itachi|shout|wide|0|Itachi's full red Susanoo towers over the ruins|fight
2778|uchiha_hideout|day|itachi|shout|wide|0|Susanoo raises the Yata Mirror|fight
2780|uchiha_hideout|day|itachi|shout|wide|0|Susanoo's Totsuka blade, red (crop to the blade)|fight
2410|object|night||shout|wide|1|black flames over orange fire|fight
3091|object|night|itachi|shout|wide|1|black flames swarm in a dark space|fight
0706|object|day||neutral|closeup|0|a hand with a three-pronged kunai
2726|forest|day|naruto|shout|wide|0|Naruto flies in, speed lines|fight
2485|training_ground|day|naruto,naruto_clones|shout|medium|0|teen clones in a burst of speed lines|fight
2860|hospital|day|naruto|grin|closeup|0|teen Naruto laughing with tears, bandaged|face=naruto:0.5,0.4
3017|hospital|interior|naruto|neutral|wide|1|teen Naruto bandaged on a hospital bed, visitors
2712|neutral_portrait|day|naruto,kakashi|shock|medium|0|teen Naruto and Kakashi waist-up|face=naruto:0.3,0.35
1749|neutral_portrait|day|naruto|happy|closeup|0|teen Naruto smiling, sky and trees|face=naruto:0.5,0.42
1183|neutral_portrait|day|naruto|determined|closeup|0|teen Naruto close (crop to the eyes)|face=naruto:0.5,0.42
2444|village_day|day|naruto|determined|wide|0|teen Naruto on a pole above the Leaf, monument behind
3041|village_day|day||neutral|wide|0|the Leaf village from above
0656|village_day|day||neutral|wide|0|the Leaf in its ring of forest, from above
1615|village_day|day||neutral|wide|0|the Hokage monument, five faces
3008|village_night|night||neutral|wide|1|the Leaf at night under the monument (crop away the figure at right)
2238|village_night|night||neutral|wide|1|the Hokage residence roofs at night
0255|village_night|night||neutral|wide|1|houses at night
1899|village_night|night||neutral|wide|1|full moon, a small figure on a cliff
1898|village_night|night||neutral|wide|1|stars over silhouettes (crop the top)
2639|village_day|day||neutral|wide|0|the Leaf's main gate
0267|village_day|day||neutral|wide|0|a Leaf street of shops
0433|village_day|day|villagers|neutral|wide|0|a street from above, people
2060|village_day|day|villagers|gentle|wide|0|a street crowd
2960|village_day|interior|villagers|neutral|wide|1|villagers gathered in a hall
2027|forest|day||neutral|wide|0|a forest road, fallen trees
2224|establishing|dusk||neutral|wide|0|sunset over a river path
2348|uchiha_flashback|interior|itachi,sasuke|gentle|medium|1|young Itachi pokes little Sasuke's forehead|flashback
2374|uchiha_flashback|day|itachi,sasuke|happy|medium|0|young Itachi and Sasuke smiling|flashback
0242|uchiha_flashback|interior|itachi,sasuke|neutral|medium|1|the Uchiha family portrait, sepia|flashback
1113|uchiha_flashback|day|itachi,sasuke|gentle|closeup|0|little Sasuke and young Itachi close|flashback
0204|uchiha_flashback|day|itachi,sasuke|gentle|medium|0|Itachi carries little Sasuke piggyback|flashback
2364|uchiha_flashback|dusk|itachi|sad|medium|1|Itachi and Shisui at dusk|flashback
2738|rain_village|night|masked_man|cold|wide|1|the masked man under the Rain's arch
2922|neutral_portrait|night|masked_man|cold|closeup|1|the orange spiral mask, plain dark
3101|neutral_portrait|night|masked_man|cold|closeup|1|the spiral mask, Sharingan in the eye-hole (crop right: Kabuto behind)
0808|forest|day|masked_man|cold|medium|0|the masked man, orange mask, autumn trees
2788|uchiha_hideout|night|masked_man|cold|wide|1|the masked man in the dark by a railing (crop left)
2535|rain_village|night|masked_man|cold|wide|1|a figure on a pole in the Rain, wide
0349|object|day|naruto_clones|shout|wide|0|a heap of clones bursting into smoke
2683|training_ground|day|naruto,naruto_clones|shout|medium|0|two Narutos clasping hands
3016|myoboku|day|naruto,jiraiya|grin|medium|0|teen Naruto laughing, Jiraiya behind|face=naruto:0.35,0.6
2854|forest|day|kakashi,naruto|gentle|medium|0|Kakashi and Naruto side by side, smiling
2730|ichiraku|day|naruto,sakura|gentle|medium|0|Naruto and Sakura at Ichiraku|face=naruto:0.3,0.25
"""
OUT = {"_note": "naruto-1000y-p3-s3: hand-verified frames (contact sheets in build/copycat/naruto-1000y-p3-s3/scratch/sheets/); labels per copycat/whitelist.py"}
for line in T.strip().splitlines():
    f = line.split("|")
    i, scene, time, who, expr, scale, night, note = f[:8]
    aid = i if "_" in i else "nr_" + i
    a = V[aid]
    L = dict(scene=scene, time=time, who=[w for w in who.split(",") if w], expression=expr, scale=scale,
             ok_as_night=night == "1", note=note, w=a["width"], h=a["height"])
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
    OUT[aid] = L                       # (a repeated line just re-states the same frame)
SC = {"sc_0141": ("village_day", "dusk", ["naruto", "naruto_clones"]), "sc_0142": ("road_day", "dusk", ["naruto", "sasuke"]),
      "sc_0143": ("village_day", "day", ["itachi", "sasuke"]), "sc_0144": ("uchiha_hideout", "night", ["masked_man"]),
      "sc_0002": ("village_day", "dusk", ["itachi", "sasuke"])}
for sc, (scene, time, who) in SC.items():
    a = V[sc]
    OUT[sc] = dict(scene=scene, time=time, who=who, expression="neutral", scale=a["tags"].get("shotType", "wide"), ok_as_night=False,
                   note=a.get("caption", "")[:80], w=a["width"], h=a["height"])
(PROJ / "whitelist.json").write_text(json.dumps(OUT, indent=1))
print(len(OUT) - 1, "frames")
