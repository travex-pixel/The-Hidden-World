"""Writes copycat/projects/naruto-sharingan-p3-s2/whitelist.json: hand-verified frames (picture editor pass, Part 3 s2, 1,000 IZANAGI).
Every frame below was looked at on a contact sheet (build/copycat/naruto-sharingan-p3-s2/scratch/sheets/).  Fields: scene|time|who|expression|scale|note.
Eye phase (eye_library.md): counts 990 .. 920 -> dim 0 bases (ns_0201 0203 0204 0207 0209 0212 0232); 880 .. 760 -> dim 0.2 steps of OTHER bases
(ns_0307 = 0202, ns_0331 = 0205, ns_0214 = 0211, ns_0226 = 0213, ns_0355 = 0210): one step per series in this segment.
    python copycat/projects/naruto-sharingan-p3-s2/plan/wl_s2.py"""
import json
from pathlib import Path
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
T = """
# ---- the eye, dim 0 (990 .. 920)
ns_0201|neutral_portrait|day|naruto|gentle|closeup|ECU calm, forest, left eye red (4K)
ns_0203|neutral_portrait|night|naruto|shock|closeup|CU shocked, grey on black, left eye red
ns_0204|neutral_portrait|day|naruto|determined|closeup|CU serious, rock wall, left eye red
ns_0207|neutral_portrait|night|naruto|angry|closeup|ECU fury and tears, dark grey, left eye red
ns_0209|forest|dusk|naruto,naruto_clones|shout|medium|MCU battle, Rasengan, his clone, left eye red
ns_0212|neutral_portrait|day|naruto|shock|closeup|CU startled, white bg, grey-toned, left eye red
ns_0232|neutral_portrait|day|naruto|shout|closeup|CU shocked shout, kunai raised, beige, left eye red (p3-s2 edit)
# ---- the eye, dim 0.2 (880 .. 760)
ns_0307|neutral_portrait|day|naruto|grin|closeup|CU warm smile, blue sky, left eye dimmed 0.2
ns_0331|neutral_portrait|day|naruto|determined|closeup|CU steady, rock wall, left eye dimmed 0.2
ns_0214|forest|night|naruto|determined|closeup|CU fist to camera, dark forest, left eye dimmed 0.2
ns_0226|neutral_portrait|day|naruto,sasuke|determined|closeup|CU calm resolve, left eye dimmed 0.2 (crop RIGHT half: Sasuke at left)
ns_0355|forest|day|naruto|gentle|medium|lying on his back in grass, left eye dimmed 0.2 (sideways)
# ---- Naruto at fifteen, eyes blue / shut / small
nr_2533|neutral_portrait|day|naruto|gentle|closeup|eyes shut, calm (crop right: the toad at left)
nr_2683|forest|day|naruto,naruto_clones|determined|medium|two Narutos clasping hands (the seal)
nr_2684|forest|day|naruto,naruto_clones|shout|medium|clone and Naruto with a Rasengan
nr_2467|forest|day|naruto,naruto_clones|shout|medium|clone and Naruto with a Rasengan, blur
nr_2485|forest|day|naruto,naruto_clones|shout|wide|clones bursting out, speed lines
nr_2727|forest|day|naruto_clones|determined|wide|four clones wind chakra, dead forest
nr_2789|neutral_portrait|day|naruto|sad_cry|closeup|crying, pale
nr_3034|neutral_portrait|day|naruto|sad_cry|closeup|weeping, tears
nr_2860|neutral_portrait|day|naruto|grin|closeup|laughing, eyes shut, bandaged face
nr_2870|forest|night|naruto|tired_sick|closeup|Naruto lying limp, eyes open (crop LEFT: the face only)
nr_2682|forest|day|naruto|tired_sick|medium|Naruto lying on his back in grass, eyes open, blue eyes (source of ns_0210/ns_0355)
nr_3035|forest|day|naruto,kakuzu|tired_sick|medium|Naruto pinned under grey thread tendrils
nr_2726|forest|day|naruto,kakuzu|shout|wide|Naruto flies at Kakuzu, speed lines
nr_2999|forest|day|naruto,naruto_clones|shout|medium|a crowd of teen clones, gritted teeth
nr_3014|forest|day|naruto_clones|shout|wide|teen clones leaping with kunai
nr_3024|forest|day|naruto_clones|shout|wide|a river of teen clones charging up a slope
nr_3040|forest|day|naruto_clones|shout|wide|a sea of clones charging, blue sky
nr_0349|object|day|naruto_clones|shout|wide|a heap of clones bursting into smoke
nr_0600|forest|night|naruto,naruto_clones,sakura|shout|wide|clone and Naruto with a Rasengan, Sakura watching
nr_2557|object|day|naruto|determined|closeup|a Rasengan in an open hand
nr_2712|forest|day|naruto,kakashi|neutral|medium|Naruto and Kakashi waist-up, blue sky
nr_2854|forest|dusk|naruto,kakashi|gentle|closeup|Kakashi and Naruto side by side, smiling
nr_2468|forest|dusk|naruto,kakashi,sakura|neutral|wide|Kakashi, Sakura, Naruto in a red autumn forest at dusk (crop away the old woman)
nr_2794|neutral_portrait|dusk|naruto|sad|closeup|sad, warm light, eyes lowered
nr_2529|neutral_portrait|night|naruto|determined|closeup|serious, grey-toned, dark
nr_2731|forest|day|naruto,shikamaru,kakashi,sakura|neutral|wide|Naruto and Yamato in front, Team 7 and Team 10 behind, dead trees
nr_2803|forest|day|naruto|neutral|wide|Naruto from behind in a field
# ---- Hidan
nr_2696|neutral_portrait|day|hidan|cold|closeup|Hidan close, slicked hair, grey wall
nr_3059|neutral_portrait|day|hidan|cold|closeup|Hidan close, purple-grey bg
nr_3060|forest|day|hidan|angry|closeup|Hidan's ritual face, black skin, white skull
nr_2698|forest|day|hidan,shikamaru|angry|wide|Hidan in ritual form, a shadow line on the ground, the team far
nr_2699|forest|day|hidan|angry|medium|Hidan in ritual form in his blood circle
nr_2700|object|night|hidan|neutral|closeup|the red triple scythe on its cable
nr_2701|forest|day|asuma,hidan|shout|medium|Asuma's chakra blade cuts at Hidan's neck, white flash
nr_2704|forest|day|hidan,asuma|angry|wide|Hidan in the circle stabs himself, Asuma kneels far
nr_2694|forest|day|hidan,kakuzu|angry|medium|Hidan with scythe argues with Kakuzu, forest
nr_2697|forest|day|hidan,izumo,kotetsu|shout|medium|Izumo and Kotetsu pin Hidan
nr_2977|forest|day|hidan,kakuzu|cold|medium|Hidan and Kakuzu before a red torii
nr_3057|forest|day|hidan|cold|medium|Hidan waist-up on cracked earth (crop RIGHT: Deidara at left)
nr_3064|forest|day|hidan,asuma|angry|wide|Hidan faces a Leaf ninja among trees
nr_3065|forest|night|hidan|angry|medium|Hidan in skull form frozen by shadow
nr_3072|forest|day|hidan|grin|medium|Hidan runs grinning with his scythe
nr_3073|forest|day|hidan,kakuzu|cold|wide|Hidan shirtless with scythe, Kakuzu blurred
nr_3030|forest|day|hidan,asuma|shout|wide|Hidan lunges with his scythe at a sprawled Leaf ninja
nr_1798|forest|day|hidan,shikamaru|angry|medium|Hidan bound by shadow threads, scythe
nr_0311|forest|day|shikamaru,hidan|determined|wide|Shikamaru leading Hidan away, dead trees
nr_2723|forest|night|shikamaru,hidan|cold|wide|Shikamaru faces Hidan in the dark forest of tags
nr_3062|forest|night|shikamaru,hidan|cold|wide|Shikamaru before Hidan caught in shadow threads at a pit
nr_2724|forest|night|hidan|shout|medium|Hidan buried in the pit, rocks, dark
nr_2717|forest|day|hidan,kakuzu|neutral|wide|Hidan and Kakuzu walk the dead forest (an owl in front)
# ---- Kakuzu
nr_2686|forest|day|kakuzu|angry|medium|Kakuzu punches forward, blue sky
nr_2695|object|night|kakuzu|cold|closeup|Kakuzu counting bounty money, dark
nr_2709|forest|day|kakuzu|angry|closeup|Kakuzu's black threads seize a ninja
nr_2710|forest|day|kakuzu|shock|closeup|Kakuzu close, green eye, a blade at his mask
nr_2718|forest|day|kakuzu,hidan|angry|wide|Kakuzu unmasked with three black heart-monsters
nr_2721|forest|day|kakuzu,kakashi|shock|medium|Kakuzu's threads spill from his chest (crop TOP: Kakashi below)
nr_2725|forest|day|kakuzu|angry|wide|Kakuzu's many-armed thread form
nr_2728|forest|day|kakashi,kakuzu|neutral|wide|Kakashi over the defeated Kakuzu in a crater
nr_2729|forest|day|kakashi,kakuzu|shout|wide|Kakashi's Lightning Blade crackles at Kakuzu
nr_3066|neutral_portrait|day|kakuzu|cold|closeup|Kakuzu frontal: hood, mask, green eyes
nr_3067|forest|day|kakuzu|cold|medium|Kakuzu waist-up among broken trees
nr_3068|forest|day|kakuzu|cold|wide|Kakuzu with his three masked heart-monsters
nr_3069|forest|day|kakuzu,hidan|neutral|wide|Kakuzu's threads drag him and Hidan
nr_3070|forest|dusk|kakuzu|angry|wide|Kakuzu's thread mass against a red sky
nr_2948|object|day|kakuzu|cold|closeup|a stitched hand clutching a heart (crop RIGHT: the hand only)
nr_1413|forest|day|kakashi,kakuzu|angry|medium|Kakashi grapples Kakuzu
nr_2706|forest|day|kotetsu,kakuzu|shout|medium|Kotetsu swings the conch mace
nr_2708|forest|day|izumo|shout|wide|Izumo's water wave
nr_0647|object|night||neutral|closeup|a heart held in a hand, dark
# ---- Asuma's team
nr_2956|neutral_portrait|interior|asuma|neutral|closeup|Asuma close, cigarette, bookshelves
nr_2964|forest|day|asuma|determined|medium|Asuma crosses his chakra trench knives
nr_3081|forest|day|asuma|shout|closeup|Asuma punches forward with a trench knife
nr_3082|forest|day|asuma|shout|closeup|Asuma thrusts a wind-charged trench knife
nr_3076|forest|day|asuma|determined|closeup|Asuma channels wind chakra, cigarette
nr_2702|forest|day|asuma|shout|medium|Asuma thrusts his chakra trench knife, blue sky
nr_2692|forest|day|asuma,shikamaru,izumo,kotetsu|determined|medium|Asuma, Shikamaru, Izumo, Kotetsu in a row
nr_3080|forest|day|asuma,izumo,kotetsu|determined|wide|Asuma, Kotetsu, Izumo in formation, dirt field
nr_3083|object|day|asuma|neutral|closeup|a bingo book open on Asuma's page
nr_2965|memory|day|naruto,shikamaru,asuma,choji|grin|wide|a barbecue table: Naruto, Choji, Shikamaru, Asuma
nr_1649|forest|day|hidan|neutral|wide|a trench knife in the dirt, Hidan far in the clearing
nr_2690|neutral_portrait|day|izumo|neutral|closeup|Izumo close, blue sky
nr_2691|neutral_portrait|day|kotetsu|neutral|closeup|Kotetsu close, blue sky
nr_3075|object|day|asuma|neutral|closeup|Asuma's silver lighter, a flame
nr_3079|object|day|shikamaru|neutral|closeup|the lighter ignites, an explosive tag behind
nr_2343|object|day||neutral|closeup|an explosive tag
nr_0758|forest|day|shikamaru|determined|closeup|Shikamaru forms the seal, eyes narrowed
nr_1434|neutral_portrait|day|shikamaru|cold|closeup|Shikamaru close, white bg
nr_1811|forest|day|shikamaru|neutral|closeup|Shikamaru close, forest
nr_2861|neutral_portrait|day|shikamaru|cold|closeup|Shikamaru waist-up, white bg
nr_2955|forest|day|shikamaru,ino|determined|wide|Shadow Imitation: Shikamaru and Ino crouched, long shadows
nr_2722|forest|night|shikamaru|smug|closeup|Shikamaru smirking with the lighter, tag-lined forest
nr_3078|forest|night|shikamaru|neutral|medium|Shikamaru with a stag in the dark forest
nr_2715|forest|dusk|shikamaru,choji,ino|neutral|medium|Shikamaru, Choji, Ino at dusk, dark
nr_3063|forest|day|shikamaru,hidan|shout|medium|Shikamaru leaps and cuts, white flash
# ---- Kakashi, Sakura, Rin
nr_0168|object|day|kakashi|determined|closeup|Kakashi's Sharingan, eye close-up
nr_0376|neutral_portrait|dusk|kakashi|sad|closeup|Kakashi, hand at his mask, autumn orange
nr_0544|forest|day|kakashi|shout|medium|Kakashi's Lightning Cutter, lightning
nr_0556|object|day|kakashi|neutral|closeup|a log in a puff of smoke (substitution)
nr_0719|forest|day|kakashi|determined|medium|Kakashi in the flak jacket, forest
nr_1338|neutral_portrait|day|kakashi|determined|closeup|Kakashi portrait, sky
nr_1803|neutral_portrait|day|kakashi|neutral|closeup|Kakashi portrait, trees
nr_2665|neutral_portrait|day|kakashi|determined|closeup|Kakashi on a rock ridge
nr_2808|forest|day|kakashi|shout|wide|Kakashi's lightning hounds strike
nr_2918|neutral_portrait|night|kakashi|neutral|closeup|Kakashi close, dark green
nr_0700|memory|day|kakashi,rin|gentle|medium|young Rin heals young Kakashi (memory)
nr_0825|memory|day|rin|gentle|closeup|Rin smiling (memory)
nr_0967|memory|day|rin|gentle|closeup|Rin close (memory)
nr_1170|forest|day|sakura|sad_cry|medium|Sakura reaching out, tears
nr_2649|neutral_portrait|day|sakura|sad_cry|closeup|Sakura in tears
nr_2666|neutral_portrait|day|sakura|determined|closeup|Sakura pulls her glove tight
nr_2668|forest|day|sakura|shout|closeup|Sakura punching, chakra fist
nr_2669|neutral_portrait|dusk|sakura|angry|closeup|Sakura furious, fire light
nr_2648|forest|day|sakura,naruto|tired_sick|medium|Sakura heals Naruto with green chakra
nr_0753|forest|day|sakura|shout|wide|Sakura smashes through rock
nr_2474|neutral_portrait|night|sakura|determined|medium|Sakura in a fight, dark grey
nr_1590|neutral_portrait|day|sakura|gentle|closeup|Sakura soft smile
# ---- fire, smoke, night
nr_0660|object|day||shout|wide|a spiral of fire
nr_0146|object|day||shout|wide|a burst of fire, speed lines
nr_2745|object|interior||shout|wide|a wall of fire
nr_2762|forest|night||shout|wide|a sea of fire under dark trees
nr_2673|object|day||shout|wide|a huge explosion over a pit
nr_0775|forest|day||shout|wide|a vacuum wave hits leaping ninja
nr_0706|object|day||neutral|closeup|a kunai thrown, speed lines
nr_1988|object|day||neutral|wide|a wall of white smoke
nr_0345|object|day||neutral|wide|streaks of a cutting gale
nr_0505|house|night||shock|wide|a roof bursting apart, debris
nr_0604|forest|night||neutral|wide|dark writhing trees at night
nr_1899|forest|night||neutral|wide|a full moon over the trees
nr_2238|village_night|night||neutral|wide|the Leaf's roofs at night
nr_0053|village_night|night||neutral|wide|the Hokage faces in the dark
# ---- Orochimaru, Sasuke, Itachi
nr_2732|hideout|night|orochimaru|tired_sick|closeup|Orochimaru, sickly, eyes shut, dark
nr_1392|hideout|night|orochimaru|cold|closeup|Orochimaru's face, snake eyes, purple dark
nr_1469|hideout|night|orochimaru|cold|closeup|Orochimaru close, dark
nr_2733|hideout|night|sasuke,orochimaru|cold|wide|Sasuke rises out of the white snake mass (crop LEFT: a head at right)
nr_1100|hideout|night|sasuke,orochimaru|angry|medium|a blade cuts through Orochimaru's white snake form
nr_0984|hideout|night|sasuke,orochimaru|angry|wide|Sasuke's Chidori blade strikes Orochimaru, doorway glow
nr_2779|hideout|day|orochimaru|angry|wide|eight white snake heads rear (crop LEFT: red Susanoo at right)
sc_0221|hideout|night|sasuke,orochimaru|cold|medium|EDIT: Sasuke standing over the white snake mass (scene composite)
nr_1265|object|night|sasuke|angry|closeup|Sasuke's three-tomoe Sharingan, eye close-up
nr_2644|road_day|day|sasuke|cold|wide|Sasuke with his sword walks the red rocks (crop RIGHT: a man at left)
nr_2787|neutral_portrait|night|sasuke|cold|closeup|Sasuke (16) waist-up, blue-grey wall
nr_3009|neutral_portrait|night|sasuke|neutral|closeup|Sasuke eyes closed, white-grey glow
nr_2772|hideout|night|itachi,sasuke|angry|wide|Itachi and Sasuke lock blades in the dark hall
nr_2770|hideout|night|itachi,sasuke|angry|wide|Itachi and Sasuke clash in the dark hall
nr_2774|hideout|night|itachi|cold|closeup|Itachi before a wall of lightning, dark
nr_3093|neutral_portrait|night|itachi|neutral|closeup|Itachi close, dark stone wall
nr_3087|neutral_portrait|day|itachi|neutral|closeup|Itachi portrait, sea
# ---- Tsunade, the Third, Root, the Uchiha district
nr_2418|neutral_portrait|day|tsunade|angry|closeup|Tsunade's fist, glaring
nr_2424|hokage_office|interior|tsunade|angry|closeup|Tsunade glaring close
nr_2433|neutral_portrait|day|tsunade|determined|closeup|Tsunade calm, close
nr_2637|village_day|day|tsunade|neutral|medium|Tsunade from behind over the Leaf rooftops
nr_0702|neutral_portrait|day|hiruzen|determined|closeup|the Third close under his hat
nr_0855|hokage_office|interior|hiruzen|determined|medium|the Third with the crystal ball and his pipe
nr_1054|hokage_office|interior|hiruzen|determined|closeup|the Third with his pipe, writing
nr_0316|hokage_office|night|hiruzen,danzo|sad|medium|the Third, pained (crop LEFT: Danzo at right)
nr_0382|village_day|day|hiruzen|neutral|medium|the Third walking with his pipe (crop left: Kurenai)
nr_1490|house|night|root|cold|medium|white Root masks in the dark
nr_3045|house|night|root|cold|closeup|a Root member under a hood in shadow
nr_1138|house|night|root,anbu|cold|wide|masked Root crowd
nr_3032|house|night|root|cold|wide|masked Root ninja on a dark rock (crop RIGHT: the children at left)
nr_0596|house|night|anbu|neutral|wide|dark figures in a lamplit hall
nr_1627|uchiha_district|night||neutral|wide|an Uchiha street at night (crop the top: bodies below)
nr_1955|uchiha_district|night||neutral|wide|the Uchiha police building under the moon (crop top: a figure below)
"""
out = {"_note": "naruto-sharingan-p3-s2: hand-verified frames (picture editor pass, plan/wl_s2.py); labels per copycat/whitelist.py"}
for line in T.strip().splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    k, scene, time, who, ex, scale, note = line.split("|")
    a = V[k]
    out[k] = {"scene": scene, "time": time, "who": [w for w in who.split(",") if w], "expression": ex, "scale": scale,
              "ok_as_night": time in ("night", "interior", "dusk") or scale == "closeup", "note": note, "w": a["width"], "h": a["height"]}
    if scene == "memory":
        out[k]["flashback"] = True
json.dump(out, open(P / "whitelist.json", "w"), indent=1)
print(len(out) - 1, "frames")
