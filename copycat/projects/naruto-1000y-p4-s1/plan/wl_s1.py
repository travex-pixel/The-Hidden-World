"""Writes copycat/projects/naruto-1000y-p4-s1/whitelist.json: hand-verified frames (picture editor pass, Part 4 s1).
Every frame below was looked at on a contact sheet.  REUSE = frames already hand-labelled by an earlier segment (labels copied,
`only` dropped); T = new labels, scene|time|who|expression|scale|note.
    python copycat/projects/naruto-1000y-p4-s1/plan/wl_s1.py"""
import json
from pathlib import Path
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
REUSE = """
nr_1923 nr_2402 nr_1899 nr_2387 nr_2783 nr_3031 nr_0925 nr_1245 nr_1265 nr_2892 nr_2907 nr_3049 nr_2787 nr_3009 nr_1325 nr_1421
nr_2641 nr_2644 nr_2912 nr_2968 nr_2909 nr_1330 nr_1311 nr_2409 nr_3095 nr_0211 nr_3019 nr_1472 nr_1585 nr_3087 nr_3093
nr_2942 nr_2918 nr_1803 nr_1338 nr_2665 nr_0699 nr_2664 nr_0719 nr_1590 nr_2802 nr_2838 nr_2648 nr_2561 nr_2474 nr_2669 nr_1170 nr_2649
nr_1429 nr_2454 nr_2670 nr_1428 nr_0702 nr_0855 nr_1054 nr_0382 nr_0610 nr_0629 nr_0705 nr_0549 nr_0679 nr_0685
nr_1182 nr_0823 nr_0749 nr_0797 nr_0696 nr_1707 nr_0669 nr_0813 nr_1515 nr_1430 nr_0714 nr_0637 nr_0602
nr_0635 nr_0706 nr_0692 nr_0921 nr_1087 nr_3098 nr_0678 nr_2378 nr_2379 nr_2380 nr_2382 nr_2236 nr_3018 nr_3025 nr_1189 nr_0959 nr_0598 nr_2375
nr_1183 nr_1749 nr_2342 nr_2463 nr_2534 nr_2681 nr_2712 nr_2789 nr_2794 nr_2969 nr_2992 nr_3022 nr_3026 nr_3034
nr_2506 nr_2513 nr_2528 nr_3023 nr_2527 nr_0654 nr_2444 nr_2467 nr_2485 nr_2557 nr_2558 nr_2683 nr_2684 nr_2726 nr_2727 nr_2731 nr_2803 nr_2860
nr_3028 nr_3038 nr_2999 nr_3013 nr_3014 nr_3021 nr_3024 nr_2514 nr_2516 nr_2517 nr_2830 nr_1853 nr_0349 nr_0593 nr_0680 nr_0983
nr_2533 nr_2682 nr_2657 nr_2510 nr_2930 nr_2932 nr_2938 nr_2944 nr_2945 nr_2957 nr_2975 nr_2978 nr_3051 nr_2939 nr_2931 nr_2926 nr_2913 nr_2995
nr_0718 nr_0267 nr_0914 nr_3041 nr_0656 nr_1594 nr_1615 nr_2238 nr_0255 nr_3008 nr_2639 nr_2224 nr_1870 nr_0952 nr_2678 nr_0222 nr_2677
nr_0792 nr_2490 nr_2525 nr_2450 nr_2027 nr_2660 nr_2658 nr_0445 nr_0560 nr_1589 nr_2203 nr_1988 nr_3050 nr_2468 sc_0006 sc_0141 sc_0123
"""
T = """
sc_0301|battlefield|night|naruto,naruto_clones|determined|closeup|Sage face under the crimson ringed moon, plain of clones (composite)
sc_0302|battlefield|night|naruto_clones|neutral|wide|the red ringed moon over a plain of exposed clones (composite)
nr_3156|battlefield|night|madara|cold|wide|the red ringed moon, Madara rising before it
nr_3163|battlefield|night|-|neutral|wide|the red ringed moon in a dark sky
nr_3165|battlefield|night|-|neutral|wide|white moonlight pouring over the battlefield
nr_3160|battlefield|night|-|neutral|wide|white cocoons hanging from the God Tree branches
nr_3161|battlefield|night|-|neutral|wide|rows of cocoons on roots under the moon
nr_3162|village_night|night|-|neutral|wide|cocooned sleepers over the Leaf
nr_3168|battlefield|night|-|neutral|medium|wrapped sleepers on a root, close
nr_3179|battlefield|night|hinata|asleep|medium|Hinata wrapped in roots, asleep
nr_3135|battlefield|night|-|neutral|wide|the God Tree towering over the battlefield
nr_3191|battlefield|day|ten_tails|angry|wide|the Ten-Tails roaring over the ridge
nr_3144|battlefield|day|ten_tails|angry|wide|the Ten-Tails rising
nr_3145|battlefield|day|ten_tails|angry|wide|the Ten-Tails with the Gedo chains
nr_3143|battlefield|day|ten_tails|angry|closeup|the Ten-Tails' eye
nr_3142|battlefield|day|ten_tails|angry|wide|the Ten-Tails' barrage
nr_3113|battlefield|day|ten_tails|angry|wide|the Ten-Tails firing wooden spears
nr_3114|battlefield|day|ten_tails|angry|wide|wooden spears raining down
nr_3119|battlefield|day|ten_tails|angry|wide|the Ten-Tails silhouette
nr_0581|battlefield|day|kabuto,madara|cold|medium|the coffin opens: reanimated Madara
nr_0108|battlefield|day|-|neutral|medium|Edo Tensei coffins rising
nr_1411|battlefield|day|-|neutral|medium|a coffin rising from the earth
nr_3109|battlefield|day|madara|smug|medium|Madara breaks the release seal
nr_2979|battlefield|day|madara|cold|wide|Madara facing the Allied army
nr_3146|battlefield|day|madara|cold|closeup|Madara close face
nr_2991|battlefield|day|madara|smug|closeup|Madara with both Rinnegan
nr_3120|battlefield|day|madara|cold|wide|Madara absorbing the tree
nr_3128|battlefield|day|madara|cold|medium|Madara in the Six Paths cloak
nr_3132|battlefield|night|madara|cold|medium|Madara with the third eye
nr_3141|battlefield|day|madara|cold|medium|Madara stands over the field
nr_3153|battlefield|day|madara|cold|medium|Six Paths Madara with staff
nr_3185|battlefield|day|madara|smug|closeup|Madara grins
nr_3107|battlefield|day|madara|cold|wide|Madara above the war
nr_2404|battlefield|day|madara|cold|closeup|Madara's Rinnegan
nr_2405|battlefield|day|madara|cold|closeup|Madara's eyes
nr_3151|spirit_space|day|hagoromo|gentle|medium|Hagoromo seated in the spirit space
nr_3176|spirit_space|day|hagoromo|gentle|closeup|Hagoromo close face
nr_3174|spirit_space|day|hagoromo|gentle|medium|Hagoromo with his staff
nr_3136|spirit_space|day|hagoromo|gentle|wide|Hagoromo floating, white space
nr_3155|spirit_space|day|hagoromo,naruto,sasuke|gentle|wide|Hagoromo gives Naruto and Sasuke his power
nr_3186|cave|night|kabuto|shock|closeup|Sage Mode Kabuto
nr_1179|cave|night|kabuto|smug|closeup|Kabuto with snake eyes
nr_1746|battlefield|day|kabuto|smug|medium|Kabuto in a hood
nr_1406|cave|night|kabuto|smug|medium|Kabuto hooded at war
nr_3189|cave|night|kabuto,itachi|angry|medium|Kabuto's blade slashes at Itachi
nr_2324|battlefield|day|-|neutral|wide|Edo Tensei coffins in a row
nr_3180|battlefield|day|kakashi,obito|shock|medium|Kakashi and Guy see Obito unmasked
nr_1328|battlefield|day|obito|cold|closeup|Obito unmasked, scarred face
nr_0641|battlefield|day|obito|cold|closeup|the mask cracks
nr_0686|battlefield|day|obito|cold|closeup|the mask shatters
nr_3118|battlefield|day|zetsu|cold|closeup|Black Zetsu
nr_2310|battlefield|day|obito|cold|medium|Obito as the Ten-Tails jinchuriki
nr_2407|battlefield|day|obito|cold|closeup|Obito's eye
nr_1250|battlefield|day|sasuke|determined|closeup|Sasuke's Rinnegan opens
nr_2314|battlefield|night|sasuke|determined|wide|Sasuke's purple Susanoo
nr_2326|battlefield|night|sasuke|determined|wide|Susanoo rib cage
nr_1597|battlefield|night|sasuke|determined|wide|Susanoo armour
nr_3116|battlefield|night|sasuke|determined|wide|winged Perfect Susanoo
nr_3123|battlefield|night|sasuke|determined|wide|Susanoo on the dark field
nr_3175|battlefield|night|sasuke|determined|wide|purple Susanoo in profile
nr_2941|battlefield|day|gaara|determined|wide|Gaara on his sand above the Fourth Division
nr_1307|battlefield|day|neji,hinata|determined|medium|Neji and Hinata side by side in war vests
nr_2940|battlefield|day|neji|determined|medium|Neji in his war vest
nr_2396|battlefield|day|neji|determined|closeup|Neji's Byakugan
nr_2415|battlefield|day|neji|determined|closeup|Neji close
nr_0957|battlefield|day|neji|determined|medium|Neji's arms spread, shielding (pre-impact)
nr_1275|battlefield|day|hinata|determined|closeup|Hinata's Byakugan
nr_1605|battlefield|day|hinata|determined|medium|Hinata in Gentle Fist stance
nr_1916|battlefield|day|hinata|sad_cry|closeup|Hinata close, worried
nr_2164|battlefield|day|hinata|gentle|closeup|Hinata close
nr_1738|battlefield|day|minato|determined|closeup|reanimated Minato close, cracked face
nr_1310|battlefield|day|minato|determined|medium|reanimated Minato in his Hokage cloak
nr_0805|battlefield|day|minato|determined|wide|reanimated Minato in Kurama mode
nr_0583|battlefield|day|minato,naruto|determined|wide|Minato and Naruto attack together
nr_0634|seal_mindscape|day|minato,naruto|gentle|medium|Minato's hand on teen Naruto's head
nr_0636|seal_mindscape|day|minato|gentle|closeup|Minato smiling
nr_2286|training_ground|day|minato|determined|medium|Minato with his marked kunai
nr_0590|training_ground|day|minato,naruto,jiraiya|determined|medium|Minato shows the Rasengan
nr_0711|seal_mindscape|day|kushina,naruto|gentle|medium|Kushina hugs teen Naruto, golden light
nr_0681|seal_mindscape|day|kushina,naruto|gentle|medium|Kushina holds teen Naruto
nr_1009|seal_mindscape|day|kushina,naruto|angry|medium|Kushina scolds teen Naruto (comic)
nr_0597|seal_mindscape|day|kushina,minato,naruto|gentle|wide|Kushina and Minato flank Naruto in a golden cloak
nr_0903|seal_mindscape|day|kushina,minato,naruto|gentle|wide|Kushina and Minato beside Naruto
nr_0658|object|day|-|neutral|closeup|a marked three-pronged kunai
nr_3112|battlefield|day|naruto,villagers|determined|wide|Naruto leads the Allied forces
nr_3121|battlefield|day|naruto,naruto_clones|determined|wide|clones strike at unseen shadows
nr_3133|battlefield|day|naruto,naruto_clones|shock|wide|clones blasted back
nr_2943|battlefield|day|-|thinking|medium|Shikaku's war map
nr_2061|forest|day|villagers|determined|wide|an Allied unit in the forest
nr_2946|battlefield|day|villagers|determined|wide|Allied shinobi charge
nr_2980|battlefield|day|villagers|determined|wide|Allied ranks on the plain
nr_0821|village_day|day|-|neutral|wide|a Leaf street of wooden houses
nr_0589|battlefield|day|-|neutral|wide|Gedo chains pulling a tailed beast
nr_2927|battlefield|day|-|neutral|wide|the Gedo statue's chains
"""
out = {"_note": "naruto-1000y-p4-s1: hand-verified frames (picture editor pass, plan/wl_s1.py); labels per copycat/whitelist.py"}
L = json.load(open(ROOT / "build/copycat" / P.name / "scratch/all_labels.json"))["labels"] if (ROOT / "build/copycat" / P.name / "scratch/all_labels.json").exists() else {}
LAB = json.load(open(P / "plan/labels_reuse.json")) if (P / "plan/labels_reuse.json").exists() else {}
for k in REUSE.split():
    lab = dict(LAB.get(k) or L[k])
    for x in ("only", "src", "flashback"):
        lab.pop(x, None)
    a = V[k]
    lab["w"], lab["h"] = a["width"], a["height"]
    out[k] = lab
for line in T.strip().splitlines():
    k, scene, time, who, ex, scale, note = line.split("|")
    a = V[k]
    out[k] = {"scene": scene, "time": time, "who": [] if who == "-" else who.split(","), "expression": ex, "scale": scale,
              "ok_as_night": time in ("night",), "note": note, "w": a["width"], "h": a["height"]}
EXTRA = {}
try:
    exec(open(Path(__file__).parent / "wl_extra_s1.py").read())
except FileNotFoundError:
    pass
for k, v in EXTRA.items():
    out.setdefault(k, {}).update(v)
json.dump(out, open(P / "whitelist.json", "w"), indent=1)
print(len(out) - 1, "frames")
