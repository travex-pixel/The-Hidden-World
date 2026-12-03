"""Writes copycat/projects/naruto-sharingan-p3-s3/whitelist.json: hand-verified frames (picture editor pass, Part 3 s3, 1,000 IZANAGI).
Every frame below was looked at on a contact sheet (build/copycat/naruto-sharingan-p3-s3/scratch/sheets/).  Fields: scene|time|who|expression|scale|note.
THE EYE (eye_library.md + bible): Shisui's Sharingan in Naruto's LEFT eye (viewer's right).  Count 760 .. 700 (b001-b066) = dim 0.2;
640 .. 580 (b067-b115) = dim 0.4; 520 .. 460 (b116-b155) = dim 0.6; after Kirin (b156-b206, duller, matching s4 at 400) = dim 0.8.  One step per series per segment.
New bases added for this segment (sharingan_edit add --new, then series): ns_0239 <- nr_3026 (storm sky, serious), ns_0240 <- nr_2789 (crying).
    python3 copycat/projects/naruto-sharingan-p3-s3/plan/wl_s3.py"""
import json
from pathlib import Path
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
T = """
# ---- the eye, dim 0.2 (760 .. 700)
ns_0313|neutral_portrait|night|naruto|shock|closeup|CU shocked wide eyes, grey on black, left eye dimmed 0.2
ns_0301|neutral_portrait|day|naruto|gentle|closeup|ECU calm, forest, left eye dimmed 0.2 (4K)
ns_0319|neutral_portrait|night|naruto|angry|closeup|ECU fury and tears, dark grey, left eye dimmed 0.2
ns_0233|neutral_portrait|day|naruto|shout|closeup|CU shocked shout, kunai raised, beige, left eye dimmed 0.2
ns_0214|forest|night|naruto|determined|closeup|CU fist to camera, dark forest, grey-toned, left eye dimmed 0.2
ns_0307|neutral_portrait|day|naruto|grin|closeup|CU warm smile, blue sky, left eye dimmed 0.2
ns_0325|neutral_portrait|day|naruto|determined|closeup|CU serious resolved, rock wall, left eye dimmed 0.2
# ---- the eye, dim 0.4 (640 .. 580)
ns_0332|neutral_portrait|day|naruto|determined|closeup|CU steady, rock wall, left eye dimmed 0.4
ns_0221|neutral_portrait|day|naruto|shock|closeup|CU startled, white bg, grey-toned, left eye dimmed 0.4
ns_0350|forest|dusk|naruto,naruto_clones|shout|medium|MCU battle, gritted teeth, Rasengan, his clone, left eye dimmed 0.4
ns_0356|forest|day|naruto|gentle|medium|lying on his back, face up, left eye dimmed 0.4 (sideways)
ns_0338|house|interior|naruto,sakura,kakashi|neutral|medium|MCU 3/4 looking off, left eye dimmed 0.4 (crop to Naruto only)
# ---- the eye, dim 0.6 (520 .. 400)
ns_0243|neutral_portrait|night|naruto|determined|closeup|CU serious, stormy grey sky, left eye dimmed 0.6 (p3-s3 edit)
ns_0249|neutral_portrait|night|naruto|sad_cry|closeup|CU crying, tears, left eye dimmed 0.6 (p3-s3 edit)
ns_0228|neutral_portrait|day|naruto,sasuke|determined|closeup|CU calm resolve, left eye dimmed 0.6 (crop RIGHT half: Sasuke at left)
ns_0345|forest|day|naruto,sasuke|gentle|medium|profile facing left toward Sasuke, left eye dimmed 0.6
ns_0257|neutral_portrait|day|naruto|sad_cry|closeup|CU weeping, tears, face tilted, warm-grey light, left eye dimmed 0.6 (p3-s3 edit)
# ---- the eye, dim 0.8 (after Kirin, 460 .. 400: duller, faded pinkish; matches s4 at 400)
ns_0244|neutral_portrait|night|naruto|determined|closeup|CU serious, stormy grey sky, left eye dimmed 0.8 (p3-s3 edit)
ns_0250|neutral_portrait|night|naruto|sad_cry|closeup|CU crying, tears, left eye dimmed 0.8 (p3-s3 edit)
ns_0229|neutral_portrait|day|naruto,sasuke|determined|closeup|CU calm resolve, left eye dimmed 0.8 (crop RIGHT half: Sasuke at left)
ns_0258|neutral_portrait|day|naruto|sad_cry|closeup|CU weeping, tears, face tilted, warm-grey light, left eye dimmed 0.8 (p3-s3 edit)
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
nr_2860|neutral_portrait|day|naruto|grin|closeup|laughing, eyes shut, bandaged face
nr_2794|neutral_portrait|dusk|naruto|sad|closeup|sad, warm light, eyes lowered
nr_3038|forest|day|naruto|neutral|wide|Naruto from behind on a cliff top
nr_2657|forest|day|naruto,kakashi|neutral|wide|three figures from behind before a waterfall
nr_2533|neutral_portrait|day|naruto|gentle|closeup|eyes shut, calm (crop right: the toad at left)
nr_2968|forest|day|naruto,sasuke|shock|medium|Sasuke grips Naruto's shoulder, chest to chest
nr_2909|training_ground|day|naruto,sasuke|shout|wide|Chidori meets Rasengan
# ---- Sasuke (Shippuden, white shirt / grey; no curse mark, no Taka)
nr_2641|neutral_portrait|day|sasuke|determined|medium|Sasuke drives a Chidori blade down
nr_2644|road_day|day|sasuke|cold|wide|Sasuke with his sword walks the red rocks (crop RIGHT: a man at left)
nr_2781|neutral_portrait|night|sasuke|shout|medium|Sasuke charging a Chidori, dark rain
nr_2787|neutral_portrait|night|sasuke|cold|closeup|Sasuke (16) waist-up, blue-grey wall
nr_2912|neutral_portrait|day|sasuke,naruto|determined|closeup|crop LEFT half only: Sasuke
nr_1421|neutral_portrait|night|sasuke|cold|closeup|Sasuke's eyes, dark
nr_1325|neutral_portrait|interior|sasuke|cold|closeup|Sasuke close, dark collar (crop tight on the face)
nr_3009|neutral_portrait|night|sasuke|neutral|closeup|Sasuke eyes closed, white-grey glow
nr_2785|neutral_portrait|dusk|sasuke|sad_cry|closeup|Sasuke weeping at sunset
nr_0933|neutral_portrait|dusk|sasuke|sad_cry|closeup|Sasuke weeping, warm orange light
nr_2783|neutral_portrait|dusk|sasuke|shock|closeup|Sasuke's eyes as the Mangekyo wakes, orange light
nr_1265|object|day|sasuke|angry|closeup|Sasuke's three-tomoe Sharingan, eye close-up
nr_0925|object|night|sasuke|angry|closeup|Sasuke's Mangekyo, dark, eye close-up
nr_1245|object|day|sasuke|angry|closeup|Sasuke's Mangekyo, extreme eye close-up
nr_3031|uchiha_hideout|night|sasuke,itachi|sad|closeup|Sasuke (Mangekyo, hand at his face) and Itachi side by side, close, dark
nr_2321|neutral_portrait|day|sasuke|shout|closeup|Sasuke screaming, blood on his face, grey shirt
# ---- Itachi
nr_0837|neutral_portrait|day|itachi|neutral|closeup|Itachi Akatsuki cloak portrait, woods
nr_1472|neutral_portrait|day|itachi|neutral|medium|Itachi portrait, sea
nr_3087|neutral_portrait|day|itachi|neutral|closeup|Itachi portrait, sea (other take)
nr_3093|neutral_portrait|night|itachi|neutral|closeup|Itachi close, dark stone wall
nr_3089|neutral_portrait|day|itachi|tired_sick|closeup|Itachi worn, grey sky
nr_0211|neutral_portrait|interior|itachi|cold|closeup|Itachi's red eyes over his collar (crop the top: Naruto's hair below)
nr_3019|neutral_portrait|day|itachi,naruto|cold|closeup|Itachi's red eyes over Naruto's hair (crop the top)
nr_1311|object|day|itachi|neutral|closeup|Itachi's Sharingan eye close-up under the brow
nr_2409|object|day|itachi|neutral|closeup|Itachi's Mangekyo, eye close-up (pale)
nr_3095|object|night|itachi|cold|closeup|Itachi's Sharingan eye under black hair, extreme close, dark
nr_3090|object|night|itachi|tired_sick|closeup|Itachi's Mangekyo straining, blood at the lid
nr_0985|object|day|itachi|sad|closeup|Itachi's Mangekyo with a blood tear
nr_3033|uchiha_hideout|night|itachi|cold|closeup|Itachi's Sharingan face, lightning streaks
nr_2774|uchiha_hideout|night|itachi|cold|closeup|Itachi before a wall of lightning, dark
nr_3092|uchiha_hideout|night|itachi|cold|medium|Itachi before a glowing genjutsu shape
nr_2983|uchiha_hideout|night|itachi|neutral|medium|Itachi (dark cloak) before a red Susanoo glow
nr_2400|river|day|itachi|neutral|medium|Itachi on the riverside walk
nr_2356|road_day|day|itachi|neutral|medium|Itachi crouched with crows on a path
nr_0739|uchiha_hideout|day|itachi|tired_sick|closeup|Itachi bloodied, smiling (dying beats only)
nr_1443|uchiha_hideout|day|itachi|tired_sick|closeup|Itachi bloodied, last smile (dying beats only)
nr_0627|uchiha_hideout|day|itachi,sasuke|tired_sick|medium|bloodied Itachi pokes Sasuke's forehead (the last time)
nr_2784|uchiha_hideout|day|itachi,sasuke|tired_sick|medium|bloodied Itachi's hand slides down Sasuke's face
nr_2770|uchiha_hideout|night|itachi,sasuke|angry|wide|Itachi and Sasuke clash in the dark hall
nr_2771|uchiha_hideout|night|itachi,sasuke|shout|wide|Sasuke's Chidori blade against Itachi
nr_2772|uchiha_hideout|night|itachi,sasuke|angry|wide|Itachi and Sasuke lock blades in the dark hall
nr_3085|uchiha_hideout|night|itachi,sasuke|cold|wide|the dark hideout hall; Itachi on the throne far off
nr_2777|uchiha_hideout|day|itachi|shout|wide|Itachi's full red Susanoo towers over the ruins
nr_2778|uchiha_hideout|day|itachi|shout|wide|Susanoo raises the Yata Mirror
nr_1072|uchiha_hideout|day|itachi|shout|wide|red Susanoo against white snake heads (crop RIGHT to the Susanoo)
nr_2776|uchiha_hideout|day|itachi|shout|wide|red Susanoo flame (crop RIGHT: the snake at left)
nr_3091|uchiha_hideout|night|itachi|shout|wide|black flames swarm in a dark space
nr_2411|object|day|itachi|shout|wide|black flames of Amaterasu, close
nr_2410|object|day|itachi,sasuke|shout|wide|Amaterasu eats a Great Fireball
nr_1625|object|day|sasuke|shout|medium|a Great Fireball (low-res: crop small)
nr_2984|uchiha_hideout|night|itachi,sasuke|neutral|medium|Itachi and Sasuke side by side in a dark cave (Izanami loop)
nr_2986|uchiha_hideout|night|itachi|cold|medium|Izanami: Itachi's hand on a figure in the dark, sparks
nr_2987|uchiha_hideout|night|itachi|cold|medium|Izanami: Itachi stands over a hanging figure, dark
# ---- Itachi before (memory)
nr_0626|memory|day|itachi,hiruzen|sad|wide|Itachi kneels before the Third: keep my brother safe
nr_3007|memory|night|itachi,danzo,root|cold|wide|Itachi with Danzo and a Root ninja on a night rooftop (the order)
nr_0977|memory|night|itachi,sasuke|sad|wide|the massacre night: Itachi over little Sasuke in the street
nr_0944|memory|night|itachi|angry|medium|the massacre: a sword through a door
nr_1917|memory|night||neutral|wide|Itachi's silhouette on a pole before a huge moon, red sky
nr_1955|memory|night|itachi|neutral|wide|a lone figure before the Uchiha police building under the moon
nr_1208|memory|night|itachi|sad|closeup|Itachi trembling, tears, before that night
nr_2353|memory|night|itachi|sad|closeup|young Itachi's face, dark teal night
nr_2401|memory|night|itachi|sad_cry|closeup|Itachi (ANBU era) at night, a tear
nr_0945|memory|day|itachi,sasuke|gentle|medium|young Itachi pokes little Sasuke's forehead
nr_3086|memory|dusk|itachi,sasuke|gentle|wide|young Itachi carries little Sasuke down a Leaf street at pink dusk
nr_1207|memory|night|itachi,sasuke|gentle|medium|young Itachi holds baby Sasuke
nr_2364|memory|dusk|itachi,shisui|neutral|medium|Itachi and Shisui at dusk
nr_2352|memory|day|itachi,shisui|calm|medium|young Itachi with Shisui, forest
nr_0653|memory|night|masked_man,itachi|neutral|medium|the masked man (left) and Itachi (right), forest night
# ---- Shisui, Danzo, the clan, the council
nr_2367|memory|interior|shisui|calm|closeup|Shisui one eye close-up, blue ray background
nr_2363|memory|interior|shisui|serious|closeup|Shisui's Sharingan close-up
nr_0776|memory|night|shisui|intense|medium|Shisui casting before a glowing orange moon
nr_2361|memory|night|shisui|hurt|closeup|Shisui with a bleeding eye, night
nr_2360|memory|night|shisui|calm|closeup|Shisui with a crow, close
nr_3006|memory|day|danzo,shisui|cold|wide|silhouettes: Danzo seizes Shisui's eye on a white void
nr_2650|neutral_portrait|night|danzo|angry|closeup|Danzo close, bandaged, dark
nr_2654|object|day|danzo|neutral|closeup|Danzo's right eye: Shisui's Sharingan under the bandage
nr_3053|memory|interior|uchiha_family|cold|closeup|Fugaku Uchiha close
nr_0936|memory|interior|uchiha_family,itachi,sasuke|neutral|wide|the Uchiha family, sepia
nr_2351|memory|day|uchiha_family|neutral|wide|the Uchiha clan gathered under the crest
nr_2372|memory|day|uchiha_family|neutral|medium|Uchiha police in a line
nr_1627|uchiha_district|night||neutral|wide|an Uchiha street at night (crop the top: bodies below)
nr_2093|memory|night||neutral|wide|monochrome Uchiha police HQ, two figures
nr_0494|memory|interior||neutral|medium|Uchiha shrine room with the crest and two flames
nr_0594|hokage_office|interior|hiruzen,danzo,elders|neutral|wide|council room: Danzo, the Third, the elders
nr_0576|hokage_office|interior|danzo|cold|wide|clan council at a map table, Danzo at the head
nr_2967|hokage_office|interior|danzo,elders|cold|wide|the long council table, Danzo and the elders
# ---- the Third
nr_0316|hokage_office|night|hiruzen,danzo|sad|medium|the Third pained, eyes shut (crop LEFT: Danzo at right)
nr_0855|hokage_office|interior|hiruzen|thinking|medium|the Third with the crystal ball and his pipe
nr_1054|hokage_office|interior|hiruzen|determined|closeup|the Third with his pipe, writing
nr_0702|neutral_portrait|day|hiruzen|neutral|closeup|the Third close under his hat
nr_0610|hokage_office|interior|hiruzen|neutral|wide|the Third at his desk, three visitors from behind
nr_0690|hokage_office|interior|hiruzen,elders|serious|wide|the Third at the council bench
nr_0629|hokage_office|interior|hiruzen,kakashi|neutral|wide|the Third at his desk, lamplit office, kneeling ninja
nr_0760|memory|day|shisui,hiruzen|calm|medium|Shisui reports to the Third
# ---- the fox
nr_0959|seal_mindscape|interior|kurama|angry|closeup|teeth behind the bars
nr_0991|seal_mindscape|interior|kurama|angry|wide|cage gate
nr_2378|seal_mindscape|interior|kurama|angry|wide|Kurama profile, red cage
nr_2380|seal_mindscape|interior|kurama|angry|wide|Kurama gripping bars, Naruto tiny below
nr_2382|seal_mindscape|interior|kurama|angry|wide|Kurama behind red bars, tails
nr_3025|seal_mindscape|interior|kurama|angry|wide|the fox glaring down
nr_0598|seal_mindscape|interior|kurama|angry|closeup|red eyes in the dark
nr_2381|seal_mindscape|interior|kurama|angry|wide|dark red cage, tiny Naruto
# ---- the masked man
nr_0761|akatsuki|night|masked_man|cold|medium|the masked man swirling into the air (Kamui)
nr_2856|akatsuki|day|masked_man|neutral|wide|a spiral twisting in the sky
nr_2921|akatsuki|night|masked_man|cold|closeup|the mask's single red eye (crop away the coffins)
nr_3101|akatsuki|night|masked_man|cold|closeup|the orange spiral mask, Sharingan in the eye-hole (crop away Kabuto)
nr_2922|akatsuki|night|masked_man|cold|medium|the masked man frontal, dark
nr_0808|akatsuki|day|masked_man|cold|medium|the masked man, autumn trees
nr_2788|akatsuki|night|masked_man|cold|wide|the masked man by a railing in the dark
nr_3098|akatsuki|night|masked_man|cold|medium|a blade passes through the dark masked man
# ---- places, storm, fire, lightning
nr_2773|uchiha_hideout|day||neutral|wide|the Uchiha hideout: a ruined round fortress on a hill
nr_0710|forest|night||neutral|wide|a forest burning in the dark, smoke
nr_2095|forest|day||neutral|wide|dark forest canopy
nr_3008|village_night|night||neutral|wide|the Leaf at night under the monument (crop away the figure at right)
nr_2238|village_night|night||neutral|wide|Hokage residence roofs at night
nr_1899|village_night|night||neutral|wide|a full moon over a cliff, night
nr_1511|uchiha_hideout|day|sasuke|shout|wide|Kirin: a lightning dragon over the hideout ruins
nr_1238|uchiha_hideout|day|sasuke|shout|wide|lightning tearing through storm clouds
nr_2338|uchiha_hideout|day|sasuke|shout|wide|a blast of lightning (crop to the bolts)
nr_0613|uchiha_hideout|night|sasuke|shout|medium|a lightning spear in the dark
nr_2621|valley_of_the_end|day||neutral|wide|the Valley of the End statues
"""
out = {"_note": "naruto-sharingan-p3-s3: hand-verified frames (picture editor pass, plan/wl_s3.py); labels per copycat/whitelist.py"}
for line in T.strip().splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    k, scene, time, who, ex, scale, note = line.split("|")
    a = V[k]
    out[k] = {"scene": scene, "time": time, "who": [w for w in who.split(",") if w], "expression": ex, "scale": scale,
              "ok_as_night": time in ("night", "interior", "dusk") or scale == "closeup", "note": note, "w": a["width"], "h": a["height"]}
    if scene == "memory":
        out[k]["flashback"] = True
for sc in json.load(open(P / "scenes.json"))["scenes"] if (P / "scenes.json").exists() else []:
    if sc.get("dropped") or sc["id"] not in V:
        continue
    a = V[sc["id"]]
    out[sc["id"]] = {"scene": sc.get("location", "uchiha_hideout"), "time": sc.get("time", "night"), "who": sc.get("subjects", []),
                     "expression": "neutral", "scale": sc.get("shotType", "medium"), "ok_as_night": True,
                     "note": "EDIT: " + sc.get("note", "")[:100], "w": a["width"], "h": a["height"]}
json.dump(out, open(P / "whitelist.json", "w"), indent=1)
print(len(out) - 1, "frames")
