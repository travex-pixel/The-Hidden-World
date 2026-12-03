"""Builds copycat/projects/naruto-1000y-p3-s2/whitelist.json (hand-verified frames, picture editor pass).
Every frame below was looked at on a contact sheet (build/copycat/naruto-1000y-p3-s2/scratch/sheets/*.jpg) before it was listed.
Shippuden-era Naruto / Sakura / Sasuke only (no Part 1 child frames, no curse mark, no Taka); no corpses, no dying Jiraiya / Nagato,
no bloodied Jiraiya.  Labels per copycat/whitelist.py.   Run: python wl_s2.py"""
import json
from pathlib import Path
PROJ = Path(__file__).resolve().parent.parent
ROOT = PROJ.parents[2]
V = {x["id"]: x for x in json.loads((ROOT / "assets/cache/naruto/vault.json").read_text())["assets"]}

# id | scene | time | who (comma) | expression | scale | ok_as_night | note | extra (focus=x,y ; face=who:x,y ; fight)
T = """
2532|rain_village|night||neutral|wide|1|the Rain village under storm
2498|rain_village|night|konan|neutral|wide|1|paper wings over the Rain's pipes
2493|rain_village|night|konan|neutral|wide|1|Konan in the rain, paper sheets flying
2744|rain_village|day|konan|neutral|medium|1|Konan's paper shikigami swarm
2994|rain_village|night|konan|neutral|medium|1|a storm of paper over a dark sky
2748|rain_village|day|konan|neutral|medium|1|Konan with paper wings on the pipes
2826|forest|day|konan|cold|medium|1|Konan in a cloak among green trees|face=konan:0.45,0.36
3012|rain_village|interior|konan|cold|medium|1|Konan in a dark room|face=konan:0.5,0.4
2804|village_day|day|konan|cold|closeup|1|Konan close, a paper-bound ninja at left|face=konan:0.52,0.45
2742|object|day|konan|neutral|closeup|1|a paper flower in Konan's hands
2679|forest|day|pain,konan|neutral|wide|0|the six Paths and Konan walking in a forest
2489|rain_village|day|pain,konan|cold|medium|1|the Deva Path on a tower (crop to Pain)|face=pain:0.73,0.3
2499|pain_lair|day|pain|cold|wide|1|the six Paths together
2950|pain_lair|night|pain|cold|wide|1|the six Paths in a line, cloaks
2503|pain_lair|night|pain|cold|wide|1|six Paths line-up, dark
2497|neutral_portrait|day|pain|cold|closeup|1|the Animal Path close|face=pain:0.5,0.4
2500|neutral_portrait|day|pain|cold|closeup|1|the Asura Path close|face=pain:0.5,0.4
2501|neutral_portrait|day|pain|cold|closeup|1|the Naraka Path close|face=pain:0.5,0.4
2502|neutral_portrait|day|pain|cold|closeup|1|the Preta Path close|face=pain:0.5,0.45
2507|neutral_portrait|day|pain|cold|closeup|1|the Human Path close|face=pain:0.5,0.4
2508|neutral_portrait|night|pain|cold|closeup|1|a Path in shadow, ringed eyes|face=pain:0.5,0.4
2509|object|day|pain|cold|closeup|1|Rinnegan close
2512|neutral_portrait|day|pain|cold|closeup|1|the Deva Path portrait|face=pain:0.5,0.4
2753|rain_village|day|pain|cold|medium|1|Pain crouched on the Rain's pipes
2747|rain_village|day|pain|shout|medium|1|the Animal Path with a summoned hound in smoke|fight
2751|rain_village|day|pain|neutral|wide|1|a giant summon bound and broken
2796|village_under_attack|day|pain|shout|wide|0|a giant centipede bursts from summoning smoke in the Leaf|fight
2797|village_under_attack|day|pain|shout|medium|0|the Human Path rips a soul from a Leaf ninja|fight
2769|village_under_attack|day|pain|shout|medium|0|the Asura Path fires rockets from its arms|fight
2798|village_under_attack|day|pain|shout|medium|0|the Asura Path fires a beam from its head|fight
2799|village_under_attack|day|pain|cold|medium|0|a Path with a black spiked rod|fight
2800|village_under_attack|day|pain|cold|wide|0|the Paths land inside the Leaf|fight
2801|village_under_attack|day|sakura|shout|wide|0|a giant centipede in a Leaf street|fight
2805|village_under_attack|day|pain|shout|wide|0|the Asura Path, six arms, ruined Leaf|fight
2806|village_under_attack|day|kakashi,pain|shout|wide|0|Kakashi pulled across the street, speed lines|fight
2807|village_under_attack|day|kakashi|tired_sick|medium|0|Kakashi kneels in the rubble, from behind (exhausted, alive)
2812|village_under_attack|day|kakashi,pain|shout|wide|0|Kakashi's earth wall against the Deva Path|fight
2813|village_under_attack|day|kakashi,pain|shout|wide|0|Kakashi against the Asura Path|fight
2816|village_under_attack|day|pain|shout|medium|0|the King of Hell's tongue pulls a soul|fight
2817|village_under_attack|day|pain|shout|closeup|0|the Naraka Path's face, a kunai in the foreground|fight
2818|village_under_attack|day|pain|shout|medium|0|a Rasengan hits the Naraka Path|fight
2819|crater|day||neutral|wide|0|the Leaf flattened into a crater, from the sky
2820|village_under_attack|day|pain|cold|wide|0|Pain floats high above the Leaf
2822|village_under_attack|day|pain|shout|medium|0|a Path struck, fire behind|fight
2823|crater|day|naruto,pain|shout|medium|0|Sage Mode Naruto's punch at Pain|fight
2824|crater|day|pain|shout|closeup|0|Pain's face struck by a punch|fight
2825|crater|day|naruto,pain|shout|wide|0|Sage Naruto drives a Rasengan into the Asura Path|fight
2827|crater|day|naruto,pain|shout|wide|0|a senjutsu Rasenshuriken swallows two Paths|fight
2828|village_under_attack|day|pain|shout|wide|0|the King of Hell rises, purple fire
2829|crater|day|naruto,pain|shout|wide|0|the Deva Path's push in the crater|fight
2830|crater|day|naruto|calm|medium|0|Sage Naruto sits cross-legged in summoning smoke
2831|crater|day|naruto,pain|shout|medium|0|Sage Naruto lunges at Pain|fight
2832|crater|day|naruto,pain|shock|medium|0|ringed eyes looming over Naruto (crop to the eyes)
2833|crater|day|naruto,pain|cold|wide|0|the Deva Path in the crater (crop to Pain, never the pinned Naruto)
2836|crater|day|naruto,pain|shout|wide|0|Naruto's Rasengan hits the Deva Path|fight
2837|forest|day|naruto|neutral|wide|1|Naruto walks to the giant tree, a figure inside
2839|pain_lair|night|nagato,konan|sad|wide|1|Konan and Nagato inside the tree
2849|pain_lair|night|nagato|sad|closeup|1|Nagato in his machine, hands together|face=nagato:0.5,0.35
2850|pain_lair|night|naruto,nagato,konan|neutral|wide|1|Naruto faces Nagato and Konan in the tree
2851|pain_lair|night|nagato|sad|closeup|1|Nagato close, red hair|face=nagato:0.5,0.4
2714|pain_lair|night|nagato|cold|closeup|1|ringed eyes glowing in the dark
2976|object|day|nagato|neutral|closeup|1|Nagato's Rinnegan close
3003|pain_lair|night|nagato,pain,konan|neutral|wide|1|Nagato in the machine, rods in his back (crop right)
2738|rain_village|night|masked_man|cold|wide|1|a masked man in a hood under the Rain's arch
2922|pain_lair|night|masked_man|cold|closeup|1|the masked man, orange spiral mask, frontal in the dark|face=masked_man:0.5,0.3
2416|akatsuki_cave|day|akatsuki,pain|neutral|medium|1|Akatsuki group
2852|crater|day|naruto,villagers|joy|wide|0|the village cheers, throwing people into the air in the crater
2510|myoboku|day|naruto,fukasaku|determined|wide|0|Sage Mode Naruto on Gamabunta's head|face=naruto:0.5,0.25
2506|neutral_portrait|day|naruto|determined|closeup|1|Sage Mode eyes, extreme close-up|face=naruto:0.5,0.45
2513|neutral_portrait|day|naruto|determined|closeup|0|Sage Mode close-up|face=naruto:0.5,0.4
2528|neutral_portrait|day|naruto|determined|closeup|0|Sage Mode portrait, sky|face=naruto:0.55,0.35
2533|neutral_portrait|day|naruto,fukasaku|calm|closeup|1|Naruto eyes shut, Fukasaku on his shoulder|face=naruto:0.62,0.45
2514|myoboku|day|naruto_clones|calm|wide|0|two clones sit cross-legged, gathering nature energy
2516|myoboku|day|naruto,naruto_clones|determined|wide|0|two Sage-mode Narutos hold big Rasengans
2517|myoboku|day|naruto,naruto_clones|determined|wide|0|three Sage-mode Narutos form Rasengans
1853|myoboku|day|naruto|calm|wide|0|Sage Naruto meditating in summoning smoke
2521|crater|day|naruto,pain|shout|wide|0|Sage Naruto breaks free from the petrified Preta Path|fight
2463|neutral_portrait|night|naruto|shout|closeup|1|teen Naruto gritting his teeth, grey|face=naruto:0.5,0.45
2534|neutral_portrait|day|naruto|calm|closeup|1|teen Naruto calm portrait, rock|face=naruto:0.5,0.4
2681|neutral_portrait|day|naruto|calm|closeup|1|teen Naruto calm, second angle|face=naruto:0.5,0.4
1749|neutral_portrait|day|naruto|gentle|closeup|1|teen Naruto soft smile, forest sky|face=naruto:0.5,0.42
1183|neutral_portrait|day|naruto|determined|closeup|1|teen Naruto serious, forest light|face=naruto:0.5,0.42
2794|neutral_portrait|day|naruto|sad|closeup|1|teen Naruto serious, warm light|face=naruto:0.5,0.45
2789|neutral_portrait|day|naruto|sad_cry|closeup|1|teen Naruto in tears|face=naruto:0.5,0.4
2969|neutral_portrait|day|naruto|determined|closeup|1|teen Naruto raises his fist|face=naruto:0.6,0.45
2992|neutral_portrait|day|naruto|shock|closeup|1|teen Naruto wide-eyed, grey|face=naruto:0.55,0.4
2444|village_day|day|naruto|grin|wide|0|teen Naruto on a pole above the Leaf
2999|village_day|day|naruto,naruto_clones|shout|medium|0|a crowd of teen clones, the front one gritting his teeth|face=naruto:0.4,0.45
3013|village_day|day|naruto,naruto_clones|grin|medium|0|a row of teen clones with signs on a wall
3014|village_day|day|naruto,naruto_clones|shout|wide|0|teen clones leaping with kunai
3024|crater|day|naruto_clones|shout|wide|0|a long line of teen clones braced up a grey slope against the push|fight
3021|crater|day|naruto,naruto_clones|neutral|medium|0|three Sage Mode clones in red cloaks, rocky ground
3036|crater|day|naruto,pain|shout|medium|0|Naruto drives a Rasengan into the Deva Path, speed lines|fight
3023|crater|day|naruto|determined|closeup|0|Sage Mode Naruto frontal, toad eyes, grey storm sky|face=naruto:0.5,0.3
3029|pain_lair|day|pain|cold|closeup|0|the Deva Path's ringed eyes in dark and white haze|face=pain:0.5,0.33
3044|village_day|day|pain|shout|wide|0|the Animal Path's many-headed dog in white mist (crop to the dog)|fight
1463|pain_lair|night|masked_man,nagato|cold|medium|1|the masked man and Nagato together in the dark
0712|hospital|day||neutral|wide|0|the Leaf hospital, day
2727|forest|day|naruto,naruto_clones|determined|wide|0|four teen clones form a Rasenshuriken
2485|training_ground|day|naruto,naruto_clones|shout|medium|0|teen clones in a burst of speed lines
2467|training_ground|day|naruto,naruto_clones|shout|medium|0|teen Naruto and a clone push a big Rasengan
2730|ichiraku|interior|naruto,sakura|gentle|medium|1|Naruto and Sakura at Ichiraku
2919|ichiraku|interior|naruto,sakura,teuchi|grin|medium|1|Teuchi, Sakura, Naruto grinning at Ichiraku
2461|hokage_office|interior|naruto,sakura,kakashi|neutral|medium|1|Sakura, Naruto, Kakashi three-shot
2545|village_day|dusk|jiraiya,naruto|neutral|medium|1|Jiraiya and Naruto on a bench
0303|forest_night_ep1|night|iruka,naruto|gentle|medium|1|Iruka and teen Naruto shake hands
2854|forest|day|kakashi,naruto|gentle|medium|1|Kakashi smiling, Naruto on his back
2381|seal_mindscape|night|kurama,naruto|neutral|wide|1|Naruto before the cage
2380|seal_mindscape|night|kurama,naruto|neutral|wide|1|Naruto meets Kurama at the cage
2378|seal_mindscape|night|kurama|gentle|closeup|1|Kurama close, smiling
2382|seal_mindscape|night|kurama|angry|medium|1|Kurama behind red bars
0991|seal_mindscape|night|kurama|neutral|wide|1|the fox in the cage
0959|seal_mindscape|night|kurama|angry|wide|1|the fox's grin behind the bars
2236|seal_mindscape|night|kurama|angry|wide|1|the fox sealed, cage
2341|seal_mindscape|night|kurama|angry|wide|1|red fox chakra boiling
0598|seal_mindscape|night|kurama|angry|closeup|1|red eyes in the dark
1189|seal_mindscape|night|kurama|angry|wide|1|the fox snarling in the dark
1664|village_night|night|kurama|angry|wide|1|the fox attacks the Leaf, fires (memory)|flashback
0685|object|day||neutral|closeup|1|a marked kunai in a blaze of yellow light
0635|object|day||neutral|closeup|1|a row of marked kunai
0692|forest|night|minato|neutral|wide|1|marked kunai stuck in the ground at night (crop away the figure)
0706|object|day||neutral|closeup|0|a hand throws a kunai
0638|forest|day|minato,kakashi|shout|medium|1|the yellow flash saves young Kakashi (memory)|flashback
0718|ichiraku|day||neutral|wide|0|Ichiraku ramen stand
0034|ichiraku|dusk|villagers|neutral|wide|1|a ramen stand at sunset
0703|ichiraku|interior|ayame|gentle|closeup|1|Ayame smiling
0267|village_day|day||neutral|wide|0|a Leaf street of shops, empty
0497|village_day|day|sakura|neutral|wide|0|the flower shop street
0606|village_day|day||neutral|wide|0|the academy exterior
1594|village_day|day||neutral|wide|0|the Hokage building
0656|establishing|day||neutral|wide|0|the Leaf in its ring of forest, from above
3041|establishing|day||neutral|wide|0|the Leaf panorama under the cliffs
0914|establishing|day||neutral|wide|0|the Leaf panorama, misty
2238|village_night|night||neutral|wide|1|Hokage building roofs at night
3008|village_night|night||neutral|wide|1|the Leaf at night under the monument (crop away the figure at right)
1870|establishing|dusk||neutral|wide|1|the sun rising over the hills
0607|object|day||neutral|wide|0|the memorial stone
1615|establishing|day||neutral|wide|0|the Hokage monument, five faces
1611|crater|day||neutral|wide|0|the crater glowing gold
0713|crater|day||neutral|wide|0|a vast crater in the forest
2027|road_day|day||neutral|wide|1|an empty forest track
0540|establishing|day||neutral|wide|1|misty green hills
0222|hospital|day||neutral|wide|0|the Leaf hospital
2678|hospital|dusk||neutral|wide|1|Konoha hospital at dusk
2383|hospital|interior|jiraiya,tsunade,kakashi|neutral|wide|1|hospital room, Jiraiya and Tsunade by a bed
0057|village_day|day|villagers|neutral|wide|0|crowd before the academy
0433|village_day|day|villagers|neutral|wide|0|a street from above, people
2024|village_day|day|villagers,iruka|neutral|wide|0|children in a line along the cliff path to the shelter
2117|shelter|interior|villagers|neutral|wide|1|villagers huddled in the shelter, a shaft of light
2960|village_day|interior|villagers|neutral|wide|1|villagers gathered in a hall
0717|village_day|day|genin_crowd|neutral|medium|0|a crowd of jonin
2933|village_day|day|genin_crowd,shikamaru|neutral|wide|0|a crowd of ninja
0089|classroom_academy|interior|villagers|grin|wide|1|academy children
1589|object|day||gentle|closeup|1|two hands reaching for each other, white
0237|object|day|tora_cat|shout|closeup|0|the grumpy cat squeezed
0766|object|day||neutral|closeup|1|Icha Icha books
0891|village_day|day|kakashi|calm|medium|0|Kakashi reading his book
2665|neutral_portrait|day|kakashi|calm|closeup|1|Kakashi close-up, rock behind|face=kakashi:0.4,0.4
2664|neutral_portrait|day|kakashi|determined|closeup|1|Kakashi lifts his headband, Sharingan|face=kakashi:0.5,0.4
2662|training_ground|day|kakashi|calm|medium|0|Kakashi holds up the bells, sky|face=kakashi:0.55,0.35
2406|object|day|kakashi|neutral|closeup|1|Kakashi's Mangekyo eye
0846|neutral_portrait|interior|iruka|gentle|closeup|1|Iruka smiling|face=iruka:0.5,0.4
1818|neutral_portrait|day|iruka|neutral|closeup|1|Iruka close|face=iruka:0.5,0.4
2424|neutral_portrait|interior|tsunade|angry|closeup|1|Tsunade glare|face=tsunade:0.5,0.4
2433|neutral_portrait|day|tsunade|calm|closeup|1|Tsunade calm|face=tsunade:0.5,0.35
2418|neutral_portrait|day|tsunade|angry|closeup|1|Tsunade close, chakra fist|face=tsunade:0.65,0.4
2638|village_day|day|tsunade|shout|wide|0|Tsunade strikes the great drum
2814|village_day|day|tsunade|determined|wide|0|Tsunade's healing circle, Katsuyu
2546|neutral_portrait|day|jiraiya|gentle|closeup|1|Jiraiya smiling, forest|face=jiraiya:0.5,0.4
1163|neutral_portrait|interior|jiraiya|determined|closeup|1|Jiraiya grave, side light
1485|neutral_portrait|day|jiraiya|determined|closeup|1|Jiraiya portrait|face=jiraiya:0.5,0.4
0702|neutral_portrait|day|hiruzen|neutral|closeup|1|the Third in his hat|face=hiruzen:0.5,0.5
1069|neutral_portrait|day|hiruzen|neutral|closeup|1|the Third in his hat (second angle)|face=hiruzen:0.5,0.5
0316|hokage_office|night|hiruzen,danzo|sad|closeup|1|the Third, tired eyes (crop to him, left)|face=hiruzen:0.3,0.35
0382|village_day|day|hiruzen|neutral|medium|1|the Third with his pipe
0855|hokage_office|interior|hiruzen|thinking|medium|1|the Third with his pipe and crystal ball
0161|barrier_roof|day|hiruzen|determined|wide|0|the Third in battle armour with Enma's staff, clones
0160|barrier_roof|day|hiruzen|determined|medium|0|the Third's staff clashing|fight
0344|barrier_roof|day|hiruzen|determined|medium|0|the Third on the roof, an earth dragon|fight
0690|hokage_office|interior|hiruzen|neutral|wide|1|the Third addressing the shinobi
1384|village_day|day|hiruzen|neutral|medium|0|the Third among chunin
0090|hokage_office|interior|hiruzen|neutral|wide|1|ninja assembled before the Hokage dais
1674|summons|day|enma|shout|medium|0|Enma the monkey king leaps
0439|object|day|enma|neutral|wide|1|the adamantine staff in tree roots
0059|forest|day|enma|neutral|wide|0|Enma's adamantine prison wall
0356|village_day|day|anbu|neutral|closeup|0|a fox-masked ANBU
2649|neutral_portrait|day|sakura|sad_cry|closeup|1|Sakura (Shippuden) in tears|face=sakura:0.5,0.38
2669|neutral_portrait|day|sakura|angry|closeup|1|Sakura (Shippuden) furious|face=sakura:0.5,0.4
2666|training_ground|day|sakura|determined|closeup|0|Sakura pulls on her glove
2667|training_ground|day|sakura|shout|medium|0|Sakura lifts a boulder
2668|training_ground|day|sakura|shout|closeup|0|Sakura throws a chakra punch|fight
1170|neutral_portrait|day|sakura|shock|closeup|0|Sakura reaching out in tears|face=sakura:0.5,0.4
1590|neutral_portrait|day|sakura|gentle|closeup|1|Sakura smiling|face=sakura:0.5,0.4
1161|village_day|day|sakura,naruto|shout|wide|0|Sakura punches Naruto (comic)|fight
0753|village_under_attack|day|sakura|shout|wide|0|Sakura's punch shatters the ground|fight
2787|neutral_portrait|interior|sasuke|calm|closeup|1|Sasuke (Shippuden) close|face=sasuke:0.5,0.4
2641|neutral_portrait|day|sasuke|determined|medium|0|Sasuke drives a Chidori blade down|fight
2644|road_day|day|sasuke|calm|wide|0|Sasuke walking (crop him only)
2636|neutral_portrait|day|sasuke|calm|closeup|0|Sasuke calm, Leaf street|face=sasuke:0.5,0.4
2338|object|day||shout|wide|1|a blast of blue lightning
2781|neutral_portrait|day|sasuke|determined|medium|1|Sasuke's Chidori crackling (crop to the hand)|fight
2515|myoboku|day|fukasaku|neutral|closeup|1|Fukasaku close
2716|forest|day|shikamaru,kakashi|neutral|medium|0|Shikamaru, Ino, Choji (crop to Shikamaru)
0452|village_under_attack|day|aoba|shout|medium|0|a jonin breathes fire from a rooftop|fight
2758|rain_village|day|pain,jiraiya|shout|medium|0|the Preta Path absorbs a Rasengan|fight
"""
OUT = {"_note": "naruto-1000y-p3-s2: hand-verified frames (contact sheets in build/copycat/naruto-1000y-p3-s2/scratch/sheets/); labels per copycat/whitelist.py"}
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
    assert aid not in OUT, aid
    OUT[aid] = L
for sc in ("sc_0001",) + tuple(json.loads((PROJ / "plan/sc_ids.json").read_text()) if (PROJ / "plan/sc_ids.json").exists() else ()):
    if sc in V:
        a = V[sc]
        OUT[sc] = dict(scene="establishing", time="day", who=[w for w in a["tags"].get("subjects", []) if w in ("pain", "naruto", "hiruzen", "jiraiya", "nagato", "konan", "villagers", "naruto_clones")],
                       expression="neutral", scale=a["tags"].get("shotType", "wide"), ok_as_night=False, note=a.get("caption", "")[:80], w=a["width"], h=a["height"])
(PROJ / "whitelist.json").write_text(json.dumps(OUT, indent=1))
print(len(OUT) - 1, "frames")
