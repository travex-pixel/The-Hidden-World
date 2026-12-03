"""Writes copycat/projects/naruto-sharingan-p3-s1/whitelist.json: hand-verified frames (picture editor pass, Part 3 s1, 1,000 IZANAGI).
Every frame below was looked at on a contact sheet (build/copycat/naruto-sharingan-p3-s1/scratch/sheets/).  Fields: scene|time|who|expression|scale|note.
    python copycat/projects/naruto-sharingan-p3-s1/plan/wl_s1.py"""
import json
from pathlib import Path
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
T = """
# ---- the eye: Shisui's Sharingan in Naruto's LEFT eye (ns_ edits of real Shippuden frames); dim 0 = 1,000 .. 990, 0.95 = the "1 LEFT" flash-forward
ns_0201|neutral_portrait|day|naruto|gentle|closeup|ECU calm small smile, forest, left eye red (4K)
ns_0202|neutral_portrait|day|naruto|grin|closeup|CU warm smile, blue sky, left eye red
ns_0203|neutral_portrait|night|naruto|shock|closeup|CU shocked, grey on black, left eye red
ns_0204|neutral_portrait|day|naruto|determined|closeup|CU serious, rock wall, left eye red
ns_0205|neutral_portrait|day|naruto|determined|closeup|CU steady, rock wall, left eye red
ns_0206|hokage_office|interior|naruto,sakura,kakashi|neutral|medium|MCU 3/4 with Sakura and Kakashi, left eye red (crop to Naruto)
ns_0207|neutral_portrait|night|naruto|angry|closeup|ECU fury and tears, gritted teeth, dark grey, left eye red
ns_0209|neutral_portrait|dusk|naruto,naruto_clones|shout|medium|MCU battle, Rasengan, his clone, left eye red
ns_0210|training_ground|day|naruto|gentle|medium|lying in the grass looking at a leaf, left eye red (sideways)
ns_0211|forest|night|naruto|determined|closeup|CU fist to camera, dark night forest, grey-toned, left eye red
ns_0212|neutral_portrait|day|naruto|shock|closeup|CU startled wide eyes, white bg, grey-toned, left eye red
ns_0213|neutral_portrait|day|naruto,sasuke|determined|closeup|CU calm resolve, day, left eye red (crop RIGHT half: Sasuke at left)
ns_0323|neutral_portrait|night|naruto|angry|closeup|the 1 LEFT eye: ns_0207 dimmed 0.95, nearly white (flash-forward only)
ns_0329|neutral_portrait|day|naruto|determined|closeup|ns_0204 dimmed 0.95, nearly white (flash-forward / thumbnail only)
ns_0317|neutral_portrait|night|naruto|shock|closeup|ns_0203 dimmed 0.95, nearly white (flash-forward only)
ns_0311|neutral_portrait|day|naruto|grin|closeup|ns_0202 dimmed 0.95, nearly white (flash-forward / thumbnail only)
# ---- Naruto at fifteen (Shippuden, orange-black jacket), eyes blue or shut
nr_2342|neutral_portrait|night|naruto|shock|closeup|shocked, grey on black
nr_2463|neutral_portrait|night|naruto|angry|closeup|gritted teeth, tears, dark grey
nr_2534|neutral_portrait|day|naruto|determined|closeup|serious, rock wall
nr_2681|neutral_portrait|day|naruto|gentle|closeup|calm, rock
nr_1749|neutral_portrait|day|naruto|grin|closeup|warm smile, blue sky
nr_1183|neutral_portrait|day|naruto|gentle|closeup|small smile, forest
nr_2969|forest|night|naruto|determined|closeup|fist to camera, dark forest
nr_2992|neutral_portrait|day|naruto|shock|closeup|startled, white bg, grey-toned
nr_2794|neutral_portrait|dusk|naruto|sad|closeup|sad, warm light
nr_2789|neutral_portrait|day|naruto|sad_cry|closeup|crying
nr_3034|neutral_portrait|day|naruto|sad_cry|closeup|weeping, tears
nr_3022|neutral_portrait|day|naruto|shout|closeup|shocked shout, kunai raised, beige
nr_2860|hospital|day|naruto|grin|closeup|laughing with tears, bandaged face
nr_2533|neutral_portrait|day|naruto|gentle|closeup|eyes shut, calm (crop right: the toad at left)
nr_2682|training_ground|day|naruto|gentle|medium|lying on his back in grass, a leaf
nr_2558|training_ground|dusk|naruto,naruto_clones|shout|medium|Rasengan with his clone, battle
nr_2683|training_ground|day|naruto,naruto_clones|determined|medium|two Narutos clasping hands (the seal)
nr_2726|forest|day|naruto|shout|wide|flying in with speed lines
nr_2727|forest|day|naruto_clones|determined|wide|four clones in a dead forest
nr_2999|forest|day|naruto,naruto_clones|shout|medium|a crowd of teen clones, gritted teeth, forest
nr_3024|battlefield|day|naruto_clones|shout|wide|a river of teen clones charging up a slope
nr_3014|forest|day|naruto_clones|shout|wide|teen clones leaping with kunai over a gorge
nr_3013|village_day|day|naruto_clones|grin|medium|teen clones in a row with signs
nr_2557|object|day|naruto|determined|closeup|a Rasengan in an open hand
nr_2444|village_day|day|naruto|grin|wide|teen Naruto on a pole above the Leaf, Hokage faces behind
nr_2731|neutral_portrait|day|naruto|neutral|medium|crop RIGHT: Naruto, hand raised, blue sky (Yamato, Kakashi behind)
nr_2712|neutral_portrait|day|naruto,kakashi|neutral|medium|Naruto and Kakashi waist-up, blue sky
nr_2854|rooftop|dusk|naruto,kakashi|gentle|closeup|Kakashi and Naruto side by side, smiling
nr_2912|neutral_portrait|day|naruto,sasuke|determined|closeup|crop RIGHT half only: Naruto, eyes blue
nr_2803|training_ground|day|naruto|neutral|wide|Naruto from behind in a field
nr_3035|battlefield|day|naruto|tired_sick|medium|pinned under grey spikes (the death stand-in)
nr_2461|hokage_office|interior|naruto,sakura,kakashi|neutral|medium|Sakura, Naruto, Kakashi three-shot, warm interior
nr_2730|ichiraku|interior|naruto,sakura|gentle|medium|Naruto and Sakura at Ichiraku (crop the faces: sling)
nr_2919|ichiraku|interior|naruto,sakura,teuchi|grin|medium|Teuchi, Sakura, Naruto grinning at Ichiraku
nr_2963|village_day|day|naruto,sakura|neutral|medium|Naruto and Sakura on a wooden bridge (crop: Sai and Yamato)
nr_1161|village_day|day|naruto,sakura|shout|medium|Sakura punches Naruto flying (comic)
nr_0646|village_day|day|naruto,sakura|gentle|medium|Sakura and Naruto standing close, snow light
nr_2545|village_day|dusk|naruto,jiraiya|neutral|medium|Jiraiya with Naruto on a bench, warm
nr_3016|forest|day|jiraiya,naruto|grin|medium|Jiraiya writing in his notebook on a rock, Naruto laughing below
# ---- Danzo
da_0001|uchiha_district|day|danzo|angry|medium|EDIT: Danzo's bare right arm with TEN open Sharingan
nr_2358|uchiha_district|day|danzo|angry|closeup|Danzo behind his raised arm: four big Sharingan
nr_2359|uchiha_district|day|danzo|angry|medium|Danzo's bare arm, the First's face in his shoulder (source of da_0001)
nr_2650|neutral_portrait|day|danzo|angry|closeup|Danzo close, bandaged, dark
nr_2654|object|day|danzo|neutral|closeup|Danzo's right eye: Shisui's Sharingan under the bandage
nr_2680|neutral_portrait|night|danzo|neutral|closeup|Danzo bandaged, grey-blue moonlight
nr_2887|uchiha_district|day|danzo|angry|medium|Danzo grips the gold seal-lock braces on his arm
nr_2894|uchiha_district|day|danzo|shock|closeup|Danzo's face, purple light streaking past
nr_2896|uchiha_district|day|danzo|neutral|wide|Danzo strolls as a blast passes through where he was (Izanagi)
nr_2897|uchiha_district|day|danzo|angry|closeup|Danzo bites a kunai, wind blades from the eyed arm
nr_2898|uchiha_district|day|danzo|shock|medium|wood bursts from Danzo's arm, a trunk over him
nr_2899|uchiha_district|day|danzo|angry|wide|Danzo, robe open, eyed arm, vacuum great sphere
nr_2900|uchiha_district|day|danzo|angry|wide|vacuum waves rake a purple shape, cliffs (crop to the waves)
nr_2901|uchiha_district|day|danzo|angry|closeup|Danzo's eyed arm forms a seal by his face
nr_3088|neutral_portrait|night|danzo|neutral|closeup|Danzo with a sword hilt over his shoulder, dark
nr_2362|root_base|day|danzo|neutral|medium|Danzo standing, blue night (crop left: Kinoe at right)
nr_2651|root_base|night|danzo|neutral|wide|Danzo in a dark hall
nr_0316|hokage_office|night|hiruzen,danzo|angry|medium|the Third and Danzo, blue sky
nr_2815|root_base|night||neutral|wide|an empty dark hall (Danzo's empty house)
nr_0369|root_base|interior||neutral|wide|a dark empty corridor
# ---- the Third, Jiraiya, Tsunade, Kakashi, Sakura
nr_0702|neutral_portrait|day|hiruzen|determined|closeup|the Third close under his hat
nr_0855|hokage_office|interior|hiruzen|determined|medium|the Third with the crystal ball
nr_1054|hokage_office|interior|hiruzen|determined|closeup|the Third with his pipe, writing
nr_0382|village_day|day|hiruzen|neutral|medium|the Third walking with his pipe (crop left: Kurenai)
nr_0610|hokage_office|interior|hiruzen|neutral|wide|the Third's office from above
nr_1384|village_day|day|hiruzen|neutral|medium|the Third among chunin
nr_0090|hokage_office|interior|hiruzen|neutral|wide|the Third before a hall of jonin
nr_2546|neutral_portrait|day|jiraiya|grin|closeup|Jiraiya smiling
nr_1485|neutral_portrait|day|jiraiya|determined|closeup|Jiraiya portrait, pale sky
nr_0518|neutral_portrait|day|jiraiya|grin|medium|Jiraiya's pose
nr_0574|neutral_portrait|day|jiraiya|determined|closeup|Jiraiya close, looking up
nr_2685|village_day|day|jiraiya,kakashi|neutral|wide|Kakashi and Jiraiya in a Leaf street, a puff of smoke
nr_1145|village_day|day|jiraiya|grin|medium|Jiraiya on a toad
nr_0628|rooftop|day|jiraiya,kakashi|neutral|wide|Jiraiya and Kakashi on a rooftop water tank
nr_2423|village_day|dusk|tsunade,jiraiya|sad|medium|Tsunade on a bench, Jiraiya walking away, sunset
nr_2427|bar_interior|interior|tsunade,jiraiya|neutral|medium|Jiraiya and Tsunade at a table
nr_2418|neutral_portrait|day|tsunade|angry|closeup|Tsunade's fist, glaring
nr_2424|neutral_portrait|interior|tsunade|angry|closeup|Tsunade glaring close
nr_2433|neutral_portrait|day|tsunade|determined|closeup|Tsunade calm, close
nr_2637|village_day|day|tsunade|neutral|medium|Tsunade from behind over the Leaf rooftops
nr_2442|hokage_office|interior|tsunade,elders|neutral|wide|an office: Tsunade and the elders on sofas
nr_2383|hospital|interior|kakashi,tsunade,jiraiya|tired_sick|wide|a hospital room: Tsunade, Jiraiya, Kakashi in the bed
nr_0699|neutral_portrait|day|kakashi|smug|closeup|Kakashi with his orange book
nr_1338|neutral_portrait|day|kakashi|determined|closeup|Kakashi portrait, sky
nr_1803|neutral_portrait|day|kakashi|neutral|closeup|Kakashi portrait, trees
nr_2918|neutral_portrait|night|kakashi|neutral|closeup|Kakashi close, dark green
nr_0376|neutral_portrait|dusk|kakashi|sad|closeup|Kakashi, hand at his mask, autumn
nr_2665|neutral_portrait|day|kakashi|determined|closeup|Kakashi on a rock ridge, blue
nr_2661|training_ground|interior|kakashi|smug|closeup|Kakashi holds up a bell
nr_2662|training_ground|day|kakashi|smug|medium|Kakashi holds up two bells
nr_0719|training_ground|day|kakashi|determined|medium|Kakashi in the flak jacket, forest
nr_0168|object|day|kakashi|determined|closeup|Kakashi's Sharingan, eye close-up
nr_2450|training_ground|day|kakashi|neutral|wide|a training field split into cracked slabs
nr_2663|object|day||neutral|closeup|two bells on a string
nr_2648|aftermath|day|sakura,naruto|gentle|medium|Sakura heals Naruto lying down, green glow on his chest
nr_1735|neutral_portrait|day|sakura|neutral|medium|crop RIGHT: Sakura standing (Ino and Choji at left)
nr_2649|neutral_portrait|day|sakura|sad_cry|closeup|Sakura in tears
nr_2666|neutral_portrait|day|sakura|determined|closeup|Sakura pulls her glove tight
nr_2667|training_ground|day|sakura|shout|medium|Sakura lifts a boulder
nr_2668|training_ground|day|sakura|shout|closeup|Sakura punching, chakra fist
nr_2669|neutral_portrait|day|sakura|angry|closeup|Sakura furious, fire light
nr_2474|neutral_portrait|night|sakura|determined|medium|Sakura in a fight, dark grey
nr_2802|hospital|day|sakura|gentle|medium|Sakura heals a small girl with green chakra
nr_2838|hospital|day|sakura|gentle|wide|Sakura heals someone lying down, green glow
nr_2647|aftermath|day|sakura|determined|wide|Sakura in the dust and rubble
nr_1590|neutral_portrait|day|sakura|gentle|closeup|Sakura soft smile (800 px)
# ---- Kurama
nr_0598|seal_mindscape|interior|kurama|angry|closeup|the fox's red eyes in the dark
nr_2378|seal_mindscape|interior|kurama|neutral|closeup|the fox in profile in the red cage
nr_2375|seal_mindscape|night|kurama|angry|medium|the fox's outline in red, one red eye
nr_2382|seal_mindscape|interior|kurama|angry|wide|the fox behind red bars, tails
nr_1189|seal_mindscape|night|kurama|angry|wide|the fox grinning in the dark
nr_2379|seal_mindscape|interior|kurama|angry|closeup|the fox's grin (crop to the face only)
nr_3018|seal_mindscape|interior|kurama,naruto|angry|wide|the fox's huge grin, Naruto tiny before it
nr_3025|seal_mindscape|interior|kurama,naruto|angry|wide|the fox glaring down, green floor
nr_2236|seal_mindscape|interior|kurama|neutral|wide|the cage with ripples
nr_0991|seal_mindscape|interior|kurama|neutral|wide|the cage gate
nr_2341|seal_mindscape|night|kurama|angry|wide|red fox chakra boiling
# ---- the flash-forward: the masked man; Itachi; Asuma; Akatsuki
nr_3101|akatsuki|night|masked_man|cold|closeup|the orange spiral mask, Sharingan in the eye-hole (crop away Kabuto)
nr_2921|akatsuki|night|masked_man|cold|closeup|the mask's single red eye (crop away the coffins)
nr_2922|akatsuki|night|masked_man|cold|medium|the masked man frontal, dark
nr_0808|akatsuki|day|masked_man|cold|medium|the masked man, autumn trees
nr_2788|akatsuki|night|masked_man|cold|wide|the masked man by a railing in the dark
nr_2349|river|day|itachi,kisame|neutral|wide|two straw hats on a lake in the rain
nr_3093|neutral_portrait|night|itachi|neutral|closeup|Itachi close, dark stone wall
nr_3087|neutral_portrait|day|itachi|neutral|closeup|Itachi portrait, sea
nr_3019|neutral_portrait|day|itachi,naruto|neutral|closeup|Itachi's red eyes over Naruto's hair
nr_2964|forest|day|asuma|determined|medium|Asuma crosses his chakra trench knives
nr_3082|forest|day|asuma|determined|closeup|Asuma thrusts a wind blade
nr_2956|neutral_portrait|day|asuma|neutral|closeup|Asuma close, cigarette
nr_2692|road_day|day|asuma,shikamaru|determined|medium|Asuma, Shikamaru, Izumo, Kotetsu in a row
nr_2977|road_day|day|akatsuki|cold|medium|two Akatsuki cloaks before a red torii
nr_2688|road_day|day|akatsuki|neutral|wide|the Fire Temple gate, two small cloaked figures
# ---- places, props, wood
nr_2639|gate|day||neutral|wide|the Leaf's main gate
nr_3041|village_day|day||neutral|wide|the Leaf village from above
nr_0656|village_day|day||neutral|wide|a walled village from above, forest
nr_2238|village_night|night||neutral|wide|the Leaf's roofs at night
nr_1899|village_night|night||neutral|wide|full moon over the trees
nr_0053|village_night|night||neutral|wide|the Hokage faces in the dark
nr_1627|uchiha_district|night||neutral|wide|an Uchiha street at night (crop the top: bodies below)
nr_0494|uchiha_district|interior||neutral|medium|the Uchiha shrine room, the fan crest, two flames
nr_0505|village_night|day||shock|wide|a roof bursting apart, debris
nr_0506|village_night|day||shock|wide|a floor smashed in, debris
sc_0201|village_night|night||neutral|wide|BUILT: the Wood Release sea of trees through the streets at night (nr_0740 graded, dust)
nr_0368|village_night|day||neutral|wide|grey wooden roots crawl over a tiled roof
nr_0740|village_night|day||neutral|wide|trees burst up through a street grid, from above
nr_0604|forest|night||neutral|wide|dark writhing trees at night
nr_0345|object|day||neutral|wide|streaks of a cutting gale
nr_0775|forest|day||shout|wide|a vacuum wave hits leaping ninja
nr_1988|object|day||neutral|wide|a wall of white smoke
nr_0349|object|day|naruto_clones|shout|wide|a heap of clones bursting into smoke
nr_0556|object|day||neutral|closeup|a log in a puff of smoke (substitution)
nr_0706|object|day||neutral|closeup|a kunai thrown, speed lines
nr_1625|object|day||shout|wide|a great fireball
nr_2745|object|interior||shout|wide|a wall of fire roaring down a hall
nr_0146|object|day||shout|wide|a burst of fire, speed lines
nr_1063|object|night||neutral|closeup|a red Sharingan in a glass sphere, dark (the jar)
nr_2363|uchiha_flashback|interior|shisui|determined|closeup|Shisui, both eyes red (memory)
nr_2203|object|day||neutral|closeup|hands hold a tied scroll
nr_2024|village_day|day|villagers|neutral|wide|villagers file up a cliff path to safety
nr_2790|aftermath|day|villagers|tired_sick|wide|villagers in the rubble
nr_2960|hokage_office|interior|villagers|neutral|wide|villagers gathered in a hall
nr_0718|ichiraku|day||neutral|wide|Ichiraku Ramen
nr_0703|ichiraku|interior|ayame|gentle|closeup|Ayame at Ichiraku
nr_1870|establishing|dusk||neutral|wide|the sun rising over hills
nr_0540|establishing|dusk||neutral|wide|forest hills, sunrays
nr_2677|hospital|interior||neutral|wide|a ward with two beds
nr_0712|hospital|day||neutral|wide|Konoha hospital
nr_2678|hospital|dusk||neutral|wide|Konoha hospital at dusk
nr_0814|village_day|day|anbu|neutral|closeup|an ANBU mask (boar), hooded
nr_1137|village_day|day|anbu|neutral|medium|four ANBU
"""
CROPS = {}
out = {"_note": "naruto-sharingan-p3-s1: hand-verified frames (picture editor pass, plan/wl_s1.py); labels per copycat/whitelist.py"}
for line in T.strip().splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    k, scene, time, who, ex, scale, note = line.split("|")
    a = V[k]
    out[k] = {"scene": scene, "time": time, "who": [w for w in who.split(",") if w], "expression": ex, "scale": scale,
              "ok_as_night": time in ("night", "interior") or scale == "closeup", "note": note, "w": a["width"], "h": a["height"]}
# frames kept out of the clone grids (and auto picks): tears, eyes shut, a leaf, a bandaged face -> only where they are pinned
ONLY = {"nr_2789": ["b097"], "nr_3034": ["b101"], "ns_0210": ["b179"], "nr_2533": ["b019", "b074", "b122", "b169..b170"],
        "nr_2860": ["b120..b121", "b141", "b165..b166"], "nr_2463": ["b070"], "nr_2794": ["b039", "b157", "b171"]}
for k in out:                       # Sharingan edits never go into the clone grids: grid panels are mirrored at random (the eye would swap sides)
    if k.startswith("ns_") and k not in ONLY:
        ONLY[k] = ["b001"]
for k, v in ONLY.items():
    out[k]["only"] = v
json.dump(out, open(P / "whitelist.json", "w"), indent=1)
print(len(out) - 1, "frames")
