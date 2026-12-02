"""Builds copycat/projects/naruto-1000y-p2-s4/whitelist.json (hand-verified frames, picture editor pass).
Every frame below was looked at on a contact sheet (build/copycat/naruto-1000y-p2-s4/wl/*.jpg) before it was listed.
ERA: Naruto is fifteen -> only Shippuden Naruto frames (the Part 1 clone crowds are small figures / backs, used for the
clone army only).  Sasuke: Shippuden face / Chidori frames cropped so the hideout / Team Hebi never shows.
Labels per copycat/whitelist.py.  Run: python wl_s4.py"""
import json
from pathlib import Path
PROJ = Path(__file__).resolve().parent.parent
ROOT = PROJ.parents[2]
V = {x["id"]: x for x in json.loads((ROOT / "assets/cache/naruto/vault.json").read_text())["assets"]}

# id | scene | time | who (comma) | expression | scale | ok_as_night | note | extra (focus=x,y ; face=who:x,y ; clones=x,y;x,y)
T = """
2444|village_day|day|naruto|grin|wide|0|Naruto (15) on a pole above the Leaf, Hokage monument behind (the return)|focus=0.62,0.55
2463|neutral_portrait|night|naruto|shout|closeup|1|Naruto (15) gritted teeth, tears, dark grey palette|face=naruto:0.5,0.45
2467|training_ground|day|naruto,naruto_clones|determined|medium|1|Naruto (15) and a clone forming a Rasengan, red-tinged eyes (973 px)|face=naruto:0.78,0.33
2485|sky_battle|day|naruto,naruto_clones|shout|medium|1|Naruto (15) leaping arms up, two clones crouched, speed lines (Parachute on Deidara)|clones=0.5,0.3;0.4,0.5
2342|neutral_portrait|night|naruto|shock|closeup|1|Naruto (15) stunned close-up, plain black ground, grey palette|face=naruto:0.5,0.45
2534|neutral_portrait|day|naruto|determined|closeup|1|Naruto (15) calm frontal portrait, rock behind (the 10,000 hold)|face=naruto:0.5,0.42
2681|neutral_portrait|day|naruto|calm|closeup|1|Naruto (15) neutral portrait, rock behind (near-duplicate of 2534)|face=naruto:0.5,0.42
1749|neutral_portrait|day|naruto|gentle|closeup|1|Naruto (15) warm smile, sky and trees|face=naruto:0.55,0.45
1183|neutral_portrait|day|naruto|calm|closeup|1|Naruto calm close-up, forest; later collar: crop to the eyes|face=naruto:0.5,0.42
2682|training_ground|day|naruto|gentle|medium|1|Naruto (15) lying on grass holding a plant, face at left|face=naruto:0.25,0.58
2684|training_ground|day|naruto,naruto_clones|determined|medium|1|Naruto (15) and a clone form a Rasengan (wider take of 2467)|face=naruto:0.88,0.3
1161|village_day|day|naruto,sakura|shout|wide|1|Sakura (Shippuden) punches Naruto (comic, 848 px)
0646|village_day|day|naruto,sakura|gentle|medium|1|Sakura and Naruto standing close, snow light (crop to the two)
2648|desert|day|naruto,sakura|gentle|medium|1|Sakura heals Naruto with green chakra; crop to her hands and the glow
0600|training_ground|day|naruto,naruto_clones,sakura|determined|wide|1|two Narutos (15) form a Rasengan, Sakura at right (crop to the two)
2461|hokage_office|interior|naruto,sakura,kakashi|neutral|medium|1|Sakura, Naruto, Kakashi (Shippuden) three-shot, warm interior: single-face crops
2468|road_day|dusk|naruto,sakura,kakashi,chiyo|neutral|wide|1|Kakashi, Sakura, Naruto, Chiyo in an autumn forest at dusk
2488|desert|day|naruto,gaara,kakashi|gentle|wide|0|Leaf and Sand in the desert, Naruto shakes Gaara's hand
2380|seal_mindscape|interior|kurama,naruto|angry|wide|1|Kurama behind the bars, Naruto (15) small below
2513|neutral_portrait|day|naruto|determined|closeup|1|Sage Mode close-up, toad eyes, red cloak collar|face=naruto:0.5,0.4
2506|object|day|naruto|determined|closeup|1|Sage Mode eyes, orange pigment, extreme close-up
2528|neutral_portrait|day|naruto|determined|closeup|1|Sage Mode portrait, sky, windblown|face=naruto:0.6,0.4
2516|desert|day|naruto,naruto_clones|shout|wide|1|two Sage Narutos hold big Rasengans above their heads
2517|desert|day|naruto,naruto_clones|determined|wide|1|three Sage Narutos form Rasengans
2514|sand_village|day|naruto_clones|calm|wide|1|two clones sit still in Sage cloaks by a stone pillar
1853|desert|day|naruto|calm|wide|1|Naruto sits cross-legged in the Sage cloak amid smoke
2666|training_ground|day|sakura|determined|closeup|1|Sakura (Shippuden) pulls on her glove
2667|training_ground|day|sakura|shout|medium|0|Sakura (Shippuden) lifts a boulder over her head, blue sky
2668|desert|day|sakura|shout|closeup|1|Sakura (Shippuden) throws a chakra punch
2669|neutral_portrait|day|sakura|angry|closeup|1|Sakura (Shippuden) furious, gritted teeth, fire light
2649|neutral_portrait|day|sakura|sad_cry|closeup|1|Sakura (Shippuden) in tears
2474|sand_street|night|sakura|determined|medium|1|Sakura (Shippuden) determined, chakra threads behind, dark
1590|village_day|day|sakura|gentle|closeup|0|Sakura (Shippuden) soft smile, wooden fence
1191|neutral_portrait|day|sakura|grin|closeup|1|Sakura (Shippuden) smirk; Inner Sakura doodle at left (crop right)
0753|sand_street|night|sakura,sasori|shout|wide|1|Sakura punches through Sasori's puppets, debris
1029|neutral_portrait|night|sakura|sad_cry|closeup|1|Sakura (Shippuden) crying, dark
2450|training_ground|day|kakashi,sakura|shock|wide|0|Kakashi crouched on ground split by Sakura's punch (bell test)
2647|sand_street|night|sakura|determined|wide|1|Sakura amid iron-sand spikes
2646|desert|day|sakura,sasori|shock|wide|1|iron-sand mesh over a crater, Sakura small below
0543|hospital|interior|sakura,tsunade|determined|wide|1|Sakura studies medicine with Tsunade
2641|neutral_portrait|day|sasuke|determined|medium|1|Sasuke (Shippuden) drives a Chidori blade down; crop face / blade, keep the rock out
2644|desert|day|sasuke|calm|wide|0|Sasuke (Shippuden) walking in red-rock pillars; crop him only (a figure far left)
1325|neutral_portrait|day|sasuke|determined|closeup|1|Sasuke (Shippuden) close-up, plain sign behind
2321|neutral_portrait|day|sasuke|shout|closeup|1|Sasuke shouting, cut at the eye (hurt)
1421|neutral_portrait|night|sasuke|determined|closeup|1|Sasuke eyes close-up, dark
1265|object|day|sasuke|determined|closeup|1|Sharingan eye close-up, three tomoe
0613|object|night|sasuke|determined|medium|1|Chidori Sharp Spear: lightning blades from a dark figure
0618|object|day|sasuke|shout|medium|0|Chidori lightning in the trees (crop the lightning)
1194|uchiha_flashback|day|sasuke|gentle|closeup|1|young Sasuke (memory only)
2621|establishing|day||neutral|wide|1|Valley of the End, dark teal
1874|object|night||sad|wide|1|a Leaf headband lying on the ground
2661|training_ground|day|kakashi|calm|closeup|1|Kakashi dangles a bell before his mask
2662|training_ground|day|kakashi|calm|medium|0|Kakashi holds up the two bells, sky
2663|object|day||neutral|closeup|1|two bells on a string, dark green
2664|neutral_portrait|day|kakashi|determined|closeup|1|Kakashi lifts his headband, Sharingan (crop away the jonin behind)
2665|neutral_portrait|day|kakashi|calm|closeup|1|Kakashi (Shippuden) close-up, rock behind
1803|neutral_portrait|day|kakashi|calm|closeup|0|Kakashi portrait, trees
1338|neutral_portrait|day|kakashi|calm|closeup|0|Kakashi portrait, sky
0891|training_ground|day|kakashi|gentle|medium|0|Kakashi reading the orange book, sky
2243|training_ground|day|kakashi|calm|medium|1|Kakashi holds a bell (2567 px)
2240|training_ground|day|kakashi|grin|wide|0|Kakashi thumbs up (passes the team)
0168|object|day|kakashi|determined|closeup|1|Kakashi's Sharingan eye
0719|training_ground|day|kakashi|calm|medium|1|Kakashi in flak jacket, hands at his sides, forest
0376|neutral_portrait|dusk|kakashi|sad|closeup|1|Kakashi in autumn leaves, hand at his mask
0607|memorial|day||sad|wide|1|the memorial stone
2454|neutral_portrait|dusk|gaara|calm|closeup|1|Gaara (Shippuden) calm close-up, orange sky
2670|neutral_portrait|day|gaara|calm|closeup|1|Gaara (Shippuden) close-up
0819|sand_village|interior|gaara|calm|medium|1|Gaara in white Kazekage robes writing at a desk
1351|neutral_portrait|day|gaara|calm|closeup|1|Gaara (Shippuden) close-up, plain ground
1352|neutral_portrait|day|gaara|calm|closeup|1|Gaara portrait, plain ground
2452|sky_battle|night|gaara|determined|wide|1|Gaara on a sand ridge, a giant sand hand rising, a clay bird
2451|sky_battle|night|gaara,deidara|determined|wide|1|Gaara's sand wall before the moon, a clay bird
2455|sand_village|night|gaara|determined|wide|1|a dome of sand spread above the Sand village
2466|neutral_portrait|day|chiyo|calm|closeup|1|Chiyo close-up, eyes half closed
2464|neutral_portrait|interior|ebizo|calm|closeup|1|Ebizo, Sand elder, eyes closed, profile close-up
2465|sand_village|interior|chiyo,ebizo|calm|medium|1|Chiyo and Ebizo, the Sand elders
2446|sand_village|day|chiyo|calm|wide|1|Chiyo from behind on a sandstone balcony
2445|sand_village|day||neutral|wide|1|the Sand village: Kazekage dome and towers
0826|sand_village|day||neutral|wide|0|the Sand hospital
1131|sand_village|dusk|temari,sand_ninja|determined|medium|1|Temari and Sand ninja, orange sky
0744|sand_village|day|kankuro|determined|closeup|0|Kankuro (Shippuden) close-up, Sand behind
2462|hospital|night|kankuro|sad|wide|1|Kankuro poisoned on a hospital table, medics
2458|desert|day|kankuro,sasori|shout|wide|0|Kankuro's puppets attack Hiruko
2459|desert|day|kankuro,deidara,sasori|determined|wide|0|Kankuro's puppet arm; Deidara and Hiruko in hats beyond
2447|desert|day|deidara,sasori|neutral|wide|1|Deidara and Hiruko in straw hats in a sandstorm
2448|object|day|deidara|grin|closeup|1|Deidara's palm mouth chewing clay
2449|object|night|deidara|neutral|closeup|1|a white clay spider on a Sand ninja's shoulder
2453|sky_battle|day|deidara|grin|wide|1|Deidara's white clay centipede coiling in a grey sky
2456|sky_battle|night|deidara|grin|wide|1|Deidara on his clay bird above the dark Sand village (crop the top: no captive)
2457|sky_battle|night|deidara|neutral|wide|1|the clay bird with a captive over the Sand rooftops (the show's version: memory only)
2487|sky_battle|day|deidara|shout|closeup|1|Deidara bursting up, speed lines
2671|sky_battle|day|deidara|shock|closeup|1|Deidara close-up, explosion glare
2672|desert|day|deidara,sasori|neutral|wide|0|Deidara and Hiruko on a desert mesa
2673|sky_battle|day||shout|wide|1|an explosion over a mesa
2675|sky_battle|day|deidara|neutral|wide|0|a white clay bird in flight, rider on its back
2460|desert|day|sasori|neutral|medium|1|Hiruko hunched, kunai flying at it
2469|sand_street|night|sasori|neutral|wide|1|Hiruko broken, tail in pieces
2470|sand_street|night|sasori,sakura|shout|wide|1|Hiruko smashed open
2471|sand_street|night|sasori|calm|closeup|1|Sasori's real face
2472|sand_street|night|sasori|determined|medium|1|the Third Kazekage puppet in iron sand
2473|sand_street|night|sasori,sakura|determined|medium|1|Sasori's puppets loom over Sakura
2475|sand_street|night|sasori|determined|wide|1|iron sand gathering, dark
2476|object|day|sasori|neutral|closeup|1|a vial of antidote in a hand
2477|sand_street|night|sasori|calm|wide|1|Sasori stands beside the broken Hiruko
2478|neutral_portrait|day|sasori|calm|closeup|1|Sasori close-up, sky
2481|sand_street|night|sasori|determined|medium|1|Sasori's puppet body behind a puppet shield, chakra threads
2482|sand_street|day|sasori|shout|medium|1|Sasori's puppet body throws fire
0656|establishing|day||neutral|wide|1|the Leaf from above
2060|village_day|day|villagers|gentle|wide|0|street crowd
0057|village_day|day|villagers|neutral|wide|0|crowd before the academy
0718|ichiraku|day||neutral|wide|0|Ichiraku Ramen, day
0034|ichiraku|dusk||gentle|wide|1|Ichiraku at sunset
0703|ichiraku|interior|ayame|gentle|closeup|1|Ayame at Ichiraku, smiling
2639|village_day|day||neutral|wide|0|the Leaf's main gate
0053|village_night|night|minato|neutral|wide|1|the Hokage faces on the mountain, dark
1898|village_night|night||neutral|wide|1|stars
1899|village_night|night||calm|wide|1|full moon, a small figure on a cliff
0952|village_night|night||calm|wide|1|campfire under a starry sky
2238|village_night|night||neutral|wide|1|the Hokage residence roofs, night
0702|neutral_portrait|day|hiruzen|calm|closeup|1|the Third Hokage
0855|hokage_office|interior|hiruzen|calm|medium|1|the Third with the crystal ball
1054|hokage_office|interior|hiruzen|determined|closeup|1|the Third draws a seal
0610|hokage_office|interior|hiruzen|calm|wide|1|the Third seated in the office
2546|neutral_portrait|day|jiraiya|grin|closeup|0|Jiraiya smiling, forest
1485|neutral_portrait|day|jiraiya|calm|closeup|0|Jiraiya portrait
2433|neutral_portrait|day|tsunade|gentle|closeup|0|Tsunade calm half-smile
2418|neutral_portrait|day|tsunade|angry|closeup|1|Tsunade, chakra fist
2637|village_day|day|tsunade|calm|wide|0|Tsunade from behind over the Leaf rooftops
0638|parents_flashback|day|minato,kakashi|determined|wide|1|Minato's Flying Thunder God saves young Kakashi
0921|parents_flashback|night|minato|determined|wide|1|Minato's flash jump in the forest
1707|parents_flashback|day|minato|determined|medium|1|the Fourth's cloak, three-pronged kunai
0635|object|day||neutral|closeup|1|three-pronged kunai in a row, sand
0706|object|day||neutral|closeup|1|a kunai thrown, speed lines
0749|parents_flashback|day|minato|gentle|closeup|1|Minato portrait
0959|seal_mindscape|interior|kurama|angry|closeup|1|Kurama's teeth through the bars
0991|seal_mindscape|interior|kurama|neutral|wide|1|Kurama behind the cage gate
2236|seal_mindscape|interior|kurama|calm|wide|1|Kurama in the cage, water ripples
2378|seal_mindscape|interior|kurama|calm|closeup|1|Kurama profile in the red-bar cage
2381|seal_mindscape|interior|kurama|calm|wide|1|dark red cage, eyes in the dark, Naruto tiny
2382|seal_mindscape|interior|kurama|neutral|wide|1|Kurama behind red bars, tails
0598|seal_mindscape|interior|kurama|angry|closeup|1|Kurama's red eyes in the dark
0349|object|night|naruto_clones|shout|wide|1|a heap of clones bursting into smoke|clones=0.5,0.5
0534|training_ground|day|naruto_clones|determined|wide|1|clones training across a field (small figures)|clones=0.5,0.5
1061|forest_night|night|naruto_clones|determined|wide|1|a sea of clones from behind, forest night|clones=0.5,0.6
2489|rain_village|day|pain,konan|calm|medium|1|Pain and Konan at the top of a Rain tower
2512|neutral_portrait|day|pain|calm|closeup|1|Pain (Deva Path) frontal, ringed eyes
2509|object|day|pain|calm|closeup|1|a Rinnegan eye
2494|rain_village|night|pain|neutral|wide|1|a cloaked figure walking into a dark tunnel in the Rain
2496|rain_village|day|pain|neutral|wide|1|the Rain village, grey towers, a cloaked figure
2536|rain_village|day||neutral|wide|1|the Rain village gate in the rain
1425|rain_village|day|pain|neutral|wide|1|an Akatsuki cloak on a stone head in the rain, spires
1146|object|day||neutral|closeup|1|a written document held in two hands (960 px)
2203|object|day||neutral|closeup|1|a hand untying a scroll
"""

out = {"_note": "naruto-1000y-p2-s4: hand-verified frames (picture editor pass, wl_s4.py); labels per copycat/whitelist.py"}
for line in T.strip().splitlines():
    p = line.split("|")
    aid = "nr_" + p[0]
    a = V[aid]
    L = {"scene": p[1], "time": p[2], "who": [w for w in p[3].split(",") if w], "expression": p[4], "scale": p[5],
         "ok_as_night": p[6] == "1", "note": p[7], "w": a["width"], "h": a["height"]}
    for ex in (p[8].split(";") if len(p) > 8 and p[8] else []):
        k, _, v = ex.partition("=")
        if k == "focus":
            L["focus"] = [float(x) for x in v.split(",")]
        elif k == "face":
            who, _, xy = v.partition(":")
            L.setdefault("faces", {})[who] = [float(x) for x in xy.split(",")]
        elif k == "clones":
            L["clone_points"] = [[float(x) for x in q.split(",")] for q in ex[7:].split(";")]
    out[aid] = L
# clone_points lists use ';' inside the extra field too: re-parse those lines properly
for line in T.strip().splitlines():
    p = line.split("|")
    if len(p) > 8 and p[8].startswith("clones="):
        out["nr_" + p[0]]["clone_points"] = [[float(x) for x in q.split(",")] for q in p[8][7:].split(";")]
(PROJ / "whitelist.json").write_text(json.dumps(out, indent=1))
print(len(out) - 1, "frames")
