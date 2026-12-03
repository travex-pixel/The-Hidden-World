"""Writes copycat/projects/naruto-sharingan-p3-s4/whitelist.json: hand-verified frames (picture editor pass, Part 3 s4, 1,000 IZANAGI).
Every frame below was looked at on a contact sheet (build/copycat/naruto-sharingan-p3-s4/scratch/sheets/).  Fields: scene|time|who|expression|scale|note.
THE EYE (eye_library.md + bible): Shisui's Sharingan in Naruto's LEFT eye (viewer's right), nearly spent.  400 .. 300 (b001-b080) = dim 0.6;
200 .. 100 (b081-b128: faces blur, then only light and dark) = dim 0.8; 10 .. 1 (b129-b158) = dim 0.95 (the "1 LEFT" moment = ns_0317 and
"One." = ns_0311, the exact frames of segment 1's flash-forward, now paid off); 0 (b159 on) = 1.0, the white eye.  One step per base
series, except ns_0201 (ECU): 0.95 just before the last swap, 1.0 when it goes white (the same picture losing its last light, on purpose).
    python3 copycat/projects/naruto-sharingan-p3-s4/plan/wl_s4.py"""
import json
from pathlib import Path
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
T = """
# ---- the eye, dim 0.6 (400 .. 300)
ns_0321|neutral_portrait|night|naruto|angry|closeup|ECU fury and tears, dark grey, left eye dimmed 0.6
ns_0216|forest|night|naruto|determined|closeup|CU fist to camera, dark forest, grey-toned, left eye dimmed 0.6
ns_0235|neutral_portrait|day|naruto|shout|closeup|CU shocked shout, kunai raised, beige, left eye dimmed 0.6
ns_0327|neutral_portrait|day|naruto|determined|closeup|CU serious resolved, rock wall, left eye dimmed 0.6
ns_0351|forest|dusk|naruto,naruto_clones|shout|medium|MCU battle, gritted teeth, Rasengan, his clone, left eye dimmed 0.6
ns_0228|neutral_portrait|day|naruto,sasuke|determined|closeup|CU calm resolve, left eye dimmed 0.6 (crop RIGHT half: Sasuke at left)
# ---- the eye, dim 0.8 (200 .. 100)
ns_0334|neutral_portrait|day|naruto|determined|closeup|CU steady, rock wall, left eye dimmed 0.8
ns_0223|neutral_portrait|day|naruto|shock|closeup|CU startled, white bg, grey-toned, left eye dimmed 0.8
ns_0244|neutral_portrait|night|naruto|determined|closeup|CU serious, stormy grey sky, left eye dimmed 0.8
ns_0358|forest|day|naruto|tired_sick|medium|lying on his back in grass, face up, left eye dimmed 0.8 (sideways)
ns_0340|house|interior|naruto,sakura,kakashi|neutral|medium|MCU 3/4 looking off, left eye dimmed 0.8 (crop to Naruto only)
# ---- the eye, dim 0.95 (10 .. 1)
ns_0305|neutral_portrait|day|naruto|gentle|closeup|ECU calm, forest, left eye dimmed 0.95 (4K)
ns_0317|neutral_portrait|night|naruto|shock|closeup|CU shocked, grey on black, left eye dimmed 0.95 (s1 flash-forward frame)
ns_0311|neutral_portrait|day|naruto|gentle|closeup|CU calm, blue sky, left eye dimmed 0.95 (s1 flash-forward "One." frame)
ns_0259|neutral_portrait|day|naruto|sad_cry|closeup|CU weeping, tears, face tilted, left eye dimmed 0.95
# ---- the eye, 1.0 (0: white)
ns_0306|neutral_portrait|day|naruto|gentle|closeup|ECU calm, forest, left eye WHITE (dim 1)
ns_0252|neutral_portrait|day|naruto|sad_cry|closeup|CU crying, tears, left eye WHITE (dim 1)
# ---- Naruto at fifteen, eyes hidden / shut / small
nr_2683|forest|day|naruto,naruto_clones|determined|medium|two Narutos clasping hands (the seal)
nr_2684|forest|day|naruto,naruto_clones|shout|medium|clone and Naruto with a Rasengan
nr_2467|forest|day|naruto,naruto_clones|shout|medium|clone and Naruto with a Rasengan, blur
nr_2485|forest|day|naruto,naruto_clones|shout|wide|clones bursting out, speed lines
nr_2727|forest|day|naruto_clones|determined|wide|four clones wind chakra, dead forest
nr_2999|forest|day|naruto,naruto_clones|shout|medium|a crowd of teen clones, gritted teeth
nr_3014|forest|day|naruto_clones|shout|wide|teen clones leaping with kunai
nr_3024|forest|day|naruto_clones|shout|wide|a river of teen clones charging up a slope
nr_3040|village_day|day|naruto,naruto_clones|shout|wide|a sky full of teen clones charging (crop off the snow)
nr_3013|village_day|day|naruto_clones|grin|medium|teen clones in a row
nr_0349|object|day|naruto_clones|shout|wide|a heap of clones bursting into smoke
nr_2860|hospital|day|naruto|grin|closeup|laughing, eyes shut, bandaged head
nr_2794|neutral_portrait|dusk|naruto|sad|closeup|sad, warm light, eyes lowered
nr_2533|neutral_portrait|day|naruto|gentle|closeup|eyes shut, calm (crop right: the toad at left)
nr_2968|uchiha_hideout|day|naruto,sasuke|shock|medium|Sasuke grips Naruto's shoulder, chest to chest
nr_2803|forest|day|naruto|neutral|wide|Naruto from behind in a field
nr_3017|hospital|interior|naruto|tired_sick|medium|Naruto bandaged on a bed (crop to him: two strangers around)
nr_2870|hospital|night|naruto,masked_man|tired_sick|medium|Naruto lying in bed in the dark (crop LEFT: the masked man at the window)
nr_2648|forest|day|naruto,sakura|tired_sick|medium|Sakura heals Naruto lying down, green chakra
nr_0556|object|day||neutral|closeup|a log in a puff of smoke (substitution)
# ---- Sasuke (Shippuden; no curse mark, no Taka, no cloak)
nr_2641|neutral_portrait|day|sasuke|determined|medium|Sasuke drives a Chidori blade down
nr_2644|road_day|day|sasuke|cold|wide|Sasuke with his sword walks the red rocks (crop RIGHT: a man at left)
nr_2781|neutral_portrait|night|sasuke|shout|medium|Sasuke charging a Chidori, dark rain
nr_2787|neutral_portrait|night|sasuke|cold|closeup|Sasuke (16) waist-up, blue-grey wall
nr_2912|neutral_portrait|day|sasuke,naruto|determined|closeup|crop LEFT half only: Sasuke
nr_1421|neutral_portrait|night|sasuke|cold|closeup|Sasuke's eyes, dark
nr_3009|neutral_portrait|night|sasuke|neutral|closeup|Sasuke eyes closed, white-grey glow
nr_2785|neutral_portrait|dusk|sasuke|sad_cry|closeup|Sasuke weeping at sunset
nr_0933|neutral_portrait|dusk|sasuke|sad_cry|closeup|Sasuke weeping, warm orange light
nr_2783|neutral_portrait|dusk|sasuke|shock|closeup|Sasuke's eyes as the Mangekyo wakes, orange light
nr_1265|object|day|sasuke|angry|closeup|Sasuke's three-tomoe Sharingan, eye close-up
nr_0925|object|night|sasuke|angry|closeup|Sasuke's Mangekyo, dark, eye close-up
nr_1245|object|day|sasuke|angry|closeup|Sasuke's Mangekyo, extreme eye close-up
nr_3031|uchiha_hideout|night|sasuke,itachi|sad|closeup|Sasuke (Mangekyo, hand at his face) and Itachi side by side, close, dark
nr_2321|neutral_portrait|day|sasuke|shout|closeup|Sasuke screaming, blood on his face, grey shirt
nr_2775|uchiha_hideout|day|sasuke|tired_sick|closeup|Sasuke bleeding, a hand at his eye
nr_2876|uchiha_hideout|night|sasuke|tired_sick|wide|Sasuke clutches his bleeding eye inside Susanoo's purple ribcage
nr_3049|uchiha_hideout|day|sasuke|shout|wide|Sasuke's purple Susanoo skeleton
nr_2907|uchiha_hideout|day|sasuke|shout|wide|Sasuke's purple Susanoo, glowing eyes
nr_2892|uchiha_hideout|day|sasuke|shout|wide|purple Susanoo raises its fist, Sasuke tiny below
# ---- Itachi (dead: his body only)
nr_0739|uchiha_hideout|day|itachi|tired_sick|closeup|Itachi bloodied, last smile
nr_1443|uchiha_hideout|day|itachi|tired_sick|closeup|Itachi bloodied, last smile (other take)
nr_0627|uchiha_hideout|day|itachi,sasuke|tired_sick|medium|bloodied Itachi and Sasuke, the last time
nr_2784|uchiha_hideout|day|itachi,sasuke|tired_sick|medium|bloodied Itachi's hand slides down Sasuke's face
# ---- the masked man
nr_2922|akatsuki|night|masked_man|cold|medium|the masked man frontal, dark
nr_0808|akatsuki|day|masked_man|cold|medium|the masked man, autumn trees
nr_3101|akatsuki|night|masked_man|cold|closeup|the orange spiral mask, Sharingan in the eye-hole (crop away Kabuto)
nr_2921|akatsuki|night|masked_man|cold|closeup|the mask's single red eye (crop away the coffins)
nr_0761|akatsuki|night|masked_man|cold|medium|the masked man swirling into the air (Kamui)
nr_2856|akatsuki|day|masked_man|neutral|wide|a spiral twisting in the sky
nr_3098|akatsuki|night|masked_man|cold|medium|a blade passes through the dark masked man (crop RIGHT)
nr_2788|akatsuki|night|masked_man|cold|wide|the masked man by a railing in the dark (crop LEFT)
nr_0767|akatsuki|night|masked_man|cold|medium|the masked man from behind, roots, dark
nr_2966|forest|day|masked_man|cold|closeup|the orange mask among trees (crop RIGHT: Deidara at left)
nr_0706|object|day|masked_man|neutral|closeup|a black sleeve, a kunai in the hand
nr_1425|amegakure|day|masked_man|cold|wide|the masked man standing on a ruin in the rain (crop to him: another cloak small at right)
nr_2971|amegakure|day|masked_man|cold|wide|the masked man on a ruin in the rain (other take; crop to him)
nr_2885|summit_hall|interior|masked_man|cold|medium|the orange spiral mask from below, the cloak
nr_0693|object|day|masked_man|cold|wide|shuriken fly out of a Kamui swirl
nr_0919|memory|night|masked_man|cold|medium|the hooded masked man holds the newborn Naruto, a kunai (the night of the birth)
# ---- the fox
nr_0959|seal_mindscape|interior|kurama|angry|closeup|teeth behind the bars
nr_2378|seal_mindscape|interior|kurama|angry|wide|Kurama profile, red cage
nr_2380|seal_mindscape|interior|kurama|angry|wide|Kurama gripping bars, Naruto tiny below
nr_2382|seal_mindscape|interior|kurama|angry|wide|Kurama behind red bars, tails
nr_3025|seal_mindscape|interior|kurama|angry|wide|the fox glaring down
nr_0598|seal_mindscape|interior|kurama|angry|closeup|red eyes in the dark
nr_2375|seal_mindscape|night|kurama|angry|medium|the fox's outline in red, one red eye
nr_1189|seal_mindscape|night|kurama|angry|wide|the fox grinning in the dark
# ---- Danzo (memory)
da_0001|memory|day|danzo|angry|medium|EDIT: Danzo's bare right arm with TEN open Sharingan
nr_2358|memory|day|danzo|angry|closeup|Danzo behind his raised arm: four big Sharingan
nr_2680|memory|night|danzo|neutral|closeup|Danzo bandaged, grey-blue moonlight
nr_2896|memory|day|danzo|neutral|wide|Danzo strolls as a blast passes through where he was (Izanagi)
nr_2901|memory|day|danzo|angry|closeup|Danzo's eyed arm forms a seal by his face
# ---- the bridge (memory, twelve)
nr_0022|memory|day|naruto,sasuke,haku|neutral|wide|young Naruto and Sasuke inside Haku's ice mirrors
nr_0023|memory|day|naruto,sasuke,haku|tired_sick|wide|young Sasuke shields young Naruto from Haku's needles
# ---- fire, water, lightning, smoke
nr_2411|object|day||shout|wide|black flames of Amaterasu, close
nr_3091|uchiha_hideout|night|itachi|shout|wide|black flames swarm in a dark space
nr_2410|object|day||shout|wide|Amaterasu eats a Great Fireball
nr_1444|object|day||shout|wide|fire turning to black Amaterasu flame
nr_1625|object|day|sasuke|shout|medium|a Great Fireball (low-res: crop small)
nr_0660|object|day||shout|wide|a spiral of fire
nr_0146|object|day||shout|wide|a burst of fire, speed lines
nr_2745|object|interior||shout|wide|a wall of fire
nr_0824|object|day||shout|wide|a water dragon rising (crop LEFT: the dragon, not the man)
nr_2338|object|day||shout|wide|a blast of lightning (crop to the bolts)
nr_1238|object|day||shout|wide|lightning tearing through storm clouds
nr_0613|uchiha_hideout|night|sasuke|shout|medium|a lightning spear in the dark
nr_1988|object|day||neutral|wide|a wall of white smoke
nr_0345|object|day||neutral|wide|streaks of a cutting gale
nr_2673|object|day||shout|wide|a huge explosion over a pit
nr_0775|forest|day||shout|wide|a vacuum wave hits leaping ninja
# ---- the Leaf: Kakashi, Sakura, Tsunade, Jiraiya, the Third, Asuma's team
nr_2918|neutral_portrait|night|kakashi|neutral|closeup|Kakashi close, dark green
nr_1338|neutral_portrait|day|kakashi|determined|closeup|Kakashi portrait, sky
nr_1803|neutral_portrait|day|kakashi|neutral|closeup|Kakashi portrait, trees
nr_2665|neutral_portrait|day|kakashi|determined|closeup|Kakashi on a rock ridge
nr_0376|neutral_portrait|dusk|kakashi|sad|closeup|Kakashi, hand at his mask, autumn orange
nr_0719|forest|day|kakashi|determined|medium|Kakashi in the flak jacket, forest
nr_0168|object|day|kakashi|determined|closeup|Kakashi's Sharingan, eye close-up
nr_2854|forest|dusk|naruto,kakashi|gentle|closeup|Kakashi and Naruto side by side, smiling
nr_0699|neutral_portrait|day|kakashi|smug|closeup|Kakashi with his orange book
nr_2383|hospital|interior|kakashi,tsunade,jiraiya|tired_sick|wide|a hospital room: Tsunade, Jiraiya, Kakashi in the bed
nr_2685|village_day|day|jiraiya,kakashi|neutral|wide|Kakashi and Jiraiya in a Leaf street
nr_2649|neutral_portrait|day|sakura|sad_cry|closeup|Sakura in tears
nr_1170|forest|day|sakura|sad_cry|medium|Sakura reaching out, tears
nr_2666|neutral_portrait|day|sakura|determined|closeup|Sakura pulls her glove tight
nr_1590|neutral_portrait|day|sakura|gentle|closeup|Sakura soft smile
nr_1735|neutral_portrait|day|sakura|neutral|medium|crop RIGHT: Sakura standing (Ino and Choji at left)
nr_2802|hospital|day|sakura|gentle|medium|Sakura heals a small girl with green chakra
nr_0646|village_day|day|naruto,sakura|gentle|medium|Sakura and Naruto standing close, snow light
nr_2433|neutral_portrait|day|tsunade|determined|closeup|Tsunade calm, close
nr_2424|hokage_office|interior|tsunade|angry|closeup|Tsunade grim, close
nr_2637|village_day|day|tsunade|neutral|medium|Tsunade from behind over the Leaf rooftops
nr_2546|neutral_portrait|day|jiraiya|grin|closeup|Jiraiya smiling
nr_1485|neutral_portrait|day|jiraiya|determined|closeup|Jiraiya portrait, pale sky
nr_0518|neutral_portrait|day|jiraiya|grin|medium|Jiraiya's pose
nr_0702|neutral_portrait|day|hiruzen|neutral|closeup|the Third close under his hat
nr_0855|hokage_office|interior|hiruzen|thinking|medium|the Third with the crystal ball and his pipe
nr_1054|hokage_office|interior|hiruzen|determined|closeup|the Third with his pipe, writing
nr_0382|village_day|day|hiruzen|neutral|medium|the Third walking with his pipe (crop left: Kurenai)
nr_2692|forest|day|asuma,shikamaru|determined|medium|Asuma, Shikamaru, Izumo, Kotetsu in a row
nr_2956|neutral_portrait|interior|asuma|neutral|closeup|Asuma close, cigarette, bookshelves
nr_1811|forest|day|shikamaru|neutral|closeup|Shikamaru close, forest
# ---- places, night, rain, the end
nr_2773|uchiha_hideout|day||neutral|wide|the Uchiha hideout: a ruined round fortress on a hill
nr_3085|uchiha_hideout|night||neutral|wide|the dark hideout hall (a far figure on the throne)
nr_2639|gate|day||neutral|wide|the Leaf's main gate
nr_3041|village_day|day||neutral|wide|the Leaf village from above
nr_2678|hospital|dusk||neutral|wide|Konoha hospital at dusk
nr_2677|hospital|interior||neutral|wide|a ward with two beds
nr_0222|hospital|day||neutral|wide|Konoha hospital (sunny)
nr_2095|forest|day||neutral|wide|dark forest canopy
nr_0540|establishing|dusk||neutral|wide|forest hills, sunrays
nr_1870|establishing|dusk||neutral|wide|the sun rising over hills
nr_2621|valley_of_the_end|day||neutral|wide|the Valley of the End statues
nr_3008|village_night|night||neutral|wide|the Leaf at night under the monument (crop away the figure at right)
nr_1899|establishing|night||neutral|wide|a full moon over a cliff, a small figure on the rock
nr_1063|object|night||neutral|closeup|a red Sharingan in a glass sphere, dark (the jar)
nr_2832|object|night||cold|closeup|two ringed purple eyes over dark speed lines (crop the TOP: Naruto below)
nr_2714|object|night||cold|closeup|two ringed eyes glowing in darkness
nr_2976|object|day||cold|closeup|a ringed eye, extreme close-up
"""
CLONES_NIGHT = {"nr_2485", "nr_3014", "nr_3024", "nr_2727", "nr_2999", "nr_3040", "nr_3013", "nr_0349"}   # clone frames: night-graded in night grids
out = {"_note": "naruto-sharingan-p3-s4: hand-verified frames (picture editor pass, plan/wl_s4.py); labels per copycat/whitelist.py"}
for line in T.strip().splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    k, scene, time, who, ex, scale, note = line.split("|")
    a = V[k]
    out[k] = {"scene": scene, "time": time, "who": [w for w in who.split(",") if w], "expression": ex, "scale": scale,
              "ok_as_night": time in ("night", "interior", "dusk") or scale == "closeup" or who == "naruto_clones" or k in CLONES_NIGHT, "note": note, "w": a["width"], "h": a["height"]}
    if scene == "memory":
        out[k]["flashback"] = True
EXTRA_SC = {"sc_0003": ("uchiha_hideout", "night", ["naruto", "sasuke", "masked_man"], "Naruto and Sasuke side by side against the masked man (s1 composite)")}
specs = json.load(open(P / "scenes.json"))["scenes"] if (P / "scenes.json").exists() else []
for sc in specs:
    if sc.get("dropped") or sc["id"] not in V:
        continue
    EXTRA_SC[sc["id"]] = (sc.get("location", "uchiha_hideout"), sc.get("time", "night"), sc.get("subjects", []), sc.get("note", "")[:100])
for sid, (scene, time, who, note) in EXTRA_SC.items():
    a = V[sid]
    out[sid] = {"scene": scene, "time": time, "who": [w for w in who if w not in ("naruto_sharingan",)], "expression": "neutral",
                "scale": "medium", "ok_as_night": True, "note": "EDIT: " + note, "w": a["width"], "h": a["height"]}
json.dump(out, open(P / "whitelist.json", "w"), indent=1)
print(len(out) - 1, "frames")
