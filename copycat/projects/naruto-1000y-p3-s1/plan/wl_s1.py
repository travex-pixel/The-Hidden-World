"""Writes copycat/projects/naruto-1000y-p3-s1/whitelist.json: hand-verified frames (picture editor pass, Part 3 s1).
Every frame below was looked at on a contact sheet.  Fields: scene|time|who|expression|scale|note.
    python copycat/projects/naruto-1000y-p3-s1/plan/wl_s1.py"""
import json
from pathlib import Path
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
T = """
sc_0006|battlefield|day|naruto,naruto_clones|determined|wide|fractal: one sage face -> a plain of a hundred thousand clones
sc_0002|village_day|dusk|itachi,sasuke|calm|medium|the brothers walk home through the Leaf at sunset
sc_0001|village_day|day|pain|cold|wide|six Paths on high ground above the Leaf
sc_0101|forest|night|pain,konan|cold|medium|the six Paths and Konan march toward the forest in the rain (composite of nr_2679 + rain)
nr_2931|battlefield|night|zetsu|cold|wide|rows of White Zetsu in the dark
nr_2945|battlefield|day|zetsu|cold|closeup|a wall of identical white faces, yellow eyes
nr_2944|battlefield|day|zetsu|intense|wide|White Zetsu army clashing with shinobi, spikes
nr_2926|battlefield|night|zetsu|cold|wide|White Zetsu army growing, green glow
nr_2999|training_ground|day|naruto,naruto_clones|shout|medium|a crowd of teen clones gritting teeth (Shippuden)
nr_3024|battlefield|day|naruto,naruto_clones|determined|wide|a river of teen clones charging up a slope
nr_2921|akatsuki|night|masked_man|cold|closeup|the orange spiral mask, one red eye (crop away the hooded figure at left)
nr_2922|akatsuki|night|masked_man|cold|closeup|the orange spiral mask, plain dark
nr_2738|rain_village|night|masked_man|cold|wide|the masked man under the arch in the Rain, purple rain
nr_2513|neutral_portrait|day|naruto|determined|closeup|Sage Mode Naruto close, toad eyes
nr_2528|neutral_portrait|day|naruto|determined|closeup|Sage Mode Naruto close, grey sky
nr_3023|neutral_portrait|day|naruto|determined|closeup|Sage Mode Naruto, storm clouds
nr_2506|object|day|naruto|determined|closeup|Sage eyes, extreme close
nr_2514|myoboku|day|naruto,naruto_clones|calm|wide|two sage clones meditating at Myoboku
nr_2516|battlefield|day|naruto,naruto_clones|shout|wide|two sage clones raise Big Ball Rasengans
nr_2517|battlefield|day|naruto,naruto_clones|determined|medium|three sage Narutos with Rasengans
nr_3021|battlefield|day|naruto,naruto_clones|determined|medium|three sage Narutos in the wind, dark sky
nr_2510|battlefield|day|naruto|determined|wide|Sage Naruto on Gamabunta's head arriving
nr_2512|rain_village|day|pain|cold|closeup|Deva Path portrait, ringed eyes
nr_2509|object|day|pain|cold|closeup|Rinnegan eye close, blurred
nr_3029|rain_village|night|pain|cold|closeup|a Path's silhouette, ringed eyes glowing white
nr_2499|rain_village|night|pain|cold|wide|the Six Paths together under a dark dome
nr_2503|object|day|pain|cold|wide|the Six Paths line-up, purple
nr_2950|object|day|pain|cold|wide|the Six Paths line-up, red clouds
nr_2679|forest|day|pain,konan|cold|wide|the Six Paths and Konan walking through a forest, paper
nr_2497|rain_village|day|pain|cold|closeup|Animal Path close
nr_2500|object|day|pain|cold|closeup|Asura Path close
nr_2501|object|day|pain|cold|closeup|Naraka Path close
nr_2502|object|day|pain|cold|closeup|Preta Path close
nr_2507|rain_village|night|pain|cold|closeup|Human Path close, pipes
nr_2508|rain_village|night|pain|cold|closeup|a Path in shadow, ringed eyes
nr_2753|rain_village|night|pain|cold|wide|a Path standing on the Rain's pipes
nr_2494|rain_village|night|pain|cold|wide|a cloak walks into the dark tower tunnel
nr_2496|rain_village|night|pain|cold|wide|the Rain village, a figure on a statue, rain
nr_2532|rain_village|night|-|neutral|wide|the Rain village towers under storm
nr_2536|rain_village|night|-|neutral|wide|the Rain village gate, a cloaked figure, rain
nr_2741|rain_village|night|-|neutral|wide|a lone hut in pouring rain
nr_2489|rain_village|day|pain,konan|cold|medium|Konan and the Deva Path under an arch, spires
nr_2828|battlefield|day|pain|cold|wide|the King of Hell, crowned head with purple flames
nr_2768|battlefield|day|pain|intense|closeup|Asura Path launching his arm, explosion
nr_2769|battlefield|day|pain|intense|medium|Asura Path firing finger rockets
nr_2798|battlefield|day|pain|intense|medium|Asura Path firing a laser from his head
nr_2805|battlefield|day|pain|intense|medium|Asura Path six arms
nr_2797|battlefield|day|pain|cold|medium|Human Path pulling out a soul
nr_2758|rain_village|night|jiraiya,pain|intense|wide|a Rasengan absorbed by the Preta Path's seal
nr_2747|rain_village|night|jiraiya,pain|intense|wide|Lion's Mane at a Path, pipes
nr_2751|rain_village|night|jiraiya|intense|wide|a giant summoned crab broken
nr_3044|rain_village|day|pain|intense|wide|a giant many-headed dog summoned among the Rain towers
nr_2760|rain_village|night|jiraiya,pain|intense|wide|Jiraiya runs three Paths through
nr_2762|rain_village|night|jiraiya,pain|intense|wide|a wave of burning oil
nr_2759|rain_village|night|jiraiya,shima|intense|medium|Sage Jiraiya launches hair needles
nr_2757|rain_village|night|jiraiya,fukasaku,shima|determined|medium|Jiraiya entering Sage Mode in rubble
nr_3011|rain_village|interior|jiraiya,fukasaku,shima|determined|closeup|Sage Jiraiya with the two toads on his shoulders
nr_2540|rain_village|night|jiraiya,fukasaku,shima|determined|closeup|Sage Jiraiya, toads with glowing eyes, dark
nr_2761|rain_village|night|jiraiya,fukasaku,shima|shout|medium|Jiraiya breathes a huge flame bullet
nr_1712|rain_village|night|jiraiya|shout|medium|Jiraiya and a toad breathe fire
nr_2547|neutral_portrait|day|jiraiya|shout|closeup|Jiraiya breathing fire, close
nr_2750|rain_village|night|jiraiya|intense|wide|Jiraiya spews toad oil
nr_2754|rain_village|night|jiraiya|determined|wide|Jiraiya crouched, a barrier rising, pipes
nr_2746|rain_village|night|jiraiya|determined|medium|Jiraiya writes on a scroll
nr_2495|rain_village|day|jiraiya|neutral|wide|Jiraiya alone in the rain on a lake, the Rain's towers
nr_2498|rain_village|night|konan,jiraiya|intense|wide|Konan's paper drizzle over the lake in the rain
nr_2493|rain_village|night|konan|cold|wide|Konan on the water, paper shuriken, rain
nr_2742|object|day|konan|calm|closeup|a paper rose folded in two hands
nr_2744|rain_village|night|konan|cold|medium|Konan's body coming apart into paper sheets
nr_2748|rain_village|night|konan|cold|wide|Konan on paper wings above the pipes
nr_2749|rain_village|night|konan,jiraiya|intense|wide|fire floods a hall, paper flying
nr_2745|rain_village|night|konan,jiraiya|intense|wide|a fire bullet bursts on paper
nr_2752|rain_village|night|konan,jiraiya|intense|wide|Jiraiya on the ground, a paper figure, sheets flying
nr_2974|rain_village|day|konan|cold|closeup|Konan close in the rain, paper sheets
nr_2826|forest|day|konan|cold|medium|Konan in her cloak, forest
nr_3012|rain_village|night|konan|cold|wide|Konan on paper wings, rain
nr_2973|rain_village|day|-|neutral|wide|a paper road across the Rain's lake
nr_2972|rain_village|day|konan|intense|wide|a whirl of paper over the lake, rain
nr_1538|rain_flashback|day|jiraiya,rain_orphans|neutral|wide|the Sannin with the Rain orphans in the rain (flashback)
nr_2743|rain_flashback|day|jiraiya,rain_orphans|neutral|wide|the Rain orphans approach the Sannin, rain (flashback)
nr_2523|rain_flashback|night|yahiko,konan,nagato|sad|wide|Yahiko's group in the rain (flashback)
nr_0995|rain_flashback|day|jiraiya,orochimaru,tsunade|neutral|wide|the young Sannin in the rain (war)
nr_3003|rain_village|night|pain,konan,nagato|cold|wide|a dark room: a figure in a machine, cloaks
nr_2849|rain_village|night|nagato|cold|closeup|Nagato in the machine, dark
nr_1485|neutral_portrait|day|jiraiya|gentle|closeup|Jiraiya portrait, blue sky
nr_2546|forest|day|jiraiya|calm|closeup|Jiraiya close, forest
nr_0574|neutral_portrait|interior|jiraiya|sad|closeup|Jiraiya close, warm, looking up
nr_1163|neutral_portrait|day|jiraiya|determined|closeup|Jiraiya close, hard look
nr_0518|village_day|day|jiraiya|grin|medium|Jiraiya posing on a toad
nr_2685|village_day|day|jiraiya,kakashi|neutral|wide|Jiraiya and Kakashi in a Leaf street
nr_2427|bar_interior|night|jiraiya,tsunade|neutral|wide|Jiraiya drinking at a bar table
nr_1477|bar_interior|interior|jiraiya|grin|medium|Jiraiya laughing between two women in a bar
nr_3000|bar_interior|interior|jiraiya|grin|medium|Jiraiya drunk and laughing, sake
nr_2423|village_day|dusk|jiraiya,tsunade|neutral|wide|Jiraiya walking away at sunset (Tsunade on a bench)
nr_2537|rain_village|day|jiraiya,fukasaku|determined|medium|Jiraiya with Fukasaku on his shoulder, rubble
nr_2755|myoboku|day|jiraiya|calm|wide|Jiraiya meditating on a plank at Myoboku
nr_3016|myoboku|day|naruto,jiraiya|grin|medium|teen Naruto laughing, Jiraiya writing on a rock behind
nr_3042|object|day|-|neutral|closeup|Jiraiya's first book on a table
nr_2767|underwater|night|jiraiya|calm|closeup|Jiraiya sinking, eyes half shut, a faint smile
nr_1329|rain_village|night|jiraiya|hurt|closeup|Jiraiya bloodied, grinning (hurt beats only)
nr_1257|rain_village|night|jiraiya,pain|shock|closeup|black rods driven into Jiraiya (the hurt beat only)
nr_2515|neutral_portrait|day|fukasaku|neutral|closeup|Fukasaku headshot
nr_2524|myoboku|day|fukasaku|sad|medium|Fukasaku sitting, eyes down
nr_2542|myoboku|day|fukasaku|determined|closeup|Fukasaku close, staff
nr_2544|myoboku|day|fukasaku|neutral|medium|Fukasaku with a raised hand
nr_2518|battlefield|day|fukasaku,shima|determined|wide|Fukasaku and Shima singing, sound rings
nr_2526|neutral_portrait|day|shima|gentle|closeup|Shima close
nr_2533|myoboku|day|naruto,fukasaku|calm|closeup|teen Naruto eyes shut, Fukasaku on his shoulder
nr_2702|object|day|-|neutral|closeup|placeholder
nr_2444|village_day|day|naruto|determined|wide|teen Naruto on a roof over the Leaf
nr_2852|village_day|day|naruto,villagers|happy|wide|the Leaf lifts teen Naruto up, a celebrating crowd
nr_2534|neutral_portrait|day|naruto|calm|closeup|teen Naruto close, rock behind
nr_1749|neutral_portrait|day|naruto|happy|closeup|teen Naruto smiling, sky and trees
nr_1183|neutral_portrait|day|naruto|determined|closeup|teen Naruto close, forest (crop to the eyes)
nr_3026|neutral_portrait|day|naruto|determined|closeup|teen Naruto serious, green hills
nr_2463|neutral_portrait|night|naruto|shout|closeup|teen Naruto gritting his teeth, grey
nr_2342|neutral_portrait|night|naruto|shock|closeup|teen Naruto shocked, black background
nr_2992|neutral_portrait|day|naruto|shock|closeup|Naruto wide-eyed (crop to the face)
nr_2969|neutral_portrait|night|naruto|determined|closeup|Naruto with a fist forward, dark
nr_2794|neutral_portrait|dusk|naruto|calm|closeup|Naruto calm in golden light
nr_3034|neutral_portrait|day|naruto|sad_cry|closeup|teen Naruto crying, close
nr_3022|neutral_portrait|day|naruto|shout|closeup|teen Naruto gripping a kunai, sepia
nr_2919|ichiraku|interior|naruto,sakura|grin|medium|teen Naruto grinning at Ichiraku, Sakura
nr_2712|neutral_portrait|day|naruto,kakashi|shock|medium|teen Naruto and Kakashi
nr_3017|hospital|interior|naruto|neutral|wide|teen Naruto bandaged on a hospital bed, visitors
nr_3020|neutral_portrait|interior|naruto,konohamaru|shock|medium|teen Naruto (crop away Konohamaru)
nr_3038|establishing|day|naruto|calm|wide|teen Naruto from behind on a cliff, green hills
nr_2803|training_ground|day|naruto|calm|wide|teen Naruto from behind in a misty field
nr_2963|road_day|day|naruto,sakura|neutral|wide|a road and a bridge, the team (crop to the road)
nr_2909|training_ground|day|naruto,sasuke|intense|wide|Chidori meets Rasengan, Naruto and Sasuke
nr_2912|neutral_portrait|day|naruto,sasuke|determined|closeup|split: Sasuke (left) and Naruto (right) faces
nr_2727|training_ground|day|naruto,naruto_clones|determined|wide|teen clones forming the Rasenshuriken
nr_2485|training_ground|day|naruto,naruto_clones|shout|medium|teen clones in a burst of speed lines
nr_2467|training_ground|day|naruto,naruto_clones|shout|medium|teen Naruto and a clone push a big Rasengan
nr_2684|training_ground|day|naruto,naruto_clones|shout|medium|Naruto and a clone push a Rasengan
nr_3014|training_ground|day|naruto,naruto_clones|shout|wide|teen clones leaping, kunai flying
nr_2830|myoboku|day|naruto,naruto_clones|calm|wide|sage clones popping into smoke around a meditating Naruto
nr_1853|myoboku|day|naruto|calm|wide|a sage clone appears in a cloud of smoke
nr_3015|battlefield|day|naruto,fukasaku,shima|determined|wide|Sage Naruto pulling someone up, toads on his shoulders
nr_2781|training_ground|night|sasuke|determined|medium|Sasuke charging a Chidori, dark
nr_2641|training_ground|day|sasuke|determined|medium|Sasuke drives a Chidori blade down
nr_2787|neutral_portrait|day|sasuke|calm|closeup|Shippuden Sasuke calm close-up
nr_1325|neutral_portrait|interior|sasuke|calm|closeup|Sasuke close, dark collar, calligraphy behind
nr_1421|neutral_portrait|night|sasuke|determined|closeup|Sasuke's eyes, dark
nr_3009|neutral_portrait|day|sasuke|calm|closeup|Sasuke eyes shut, light
nr_1590|training_ground|day|sakura|gentle|closeup|Shippuden Sakura smiling, a wooden fence behind
nr_1191|neutral_portrait|day|sakura|smug|closeup|Sakura smirking (crop away the Inner Sakura drawing)
nr_2666|training_ground|day|sakura|determined|closeup|Sakura pulls on her glove
nr_2667|training_ground|day|sakura|shout|medium|Sakura lifts a boulder over her head
nr_2668|training_ground|day|sakura|shout|closeup|Sakura throws a chakra punch
nr_2649|neutral_portrait|day|sakura|sad_cry|closeup|Sakura in tears
nr_2802|hospital|day|sakura|calm|medium|Sakura heals with green chakra (crop to Sakura and the glow)
nr_2838|hospital|day|sakura|calm|wide|Sakura heals someone lying down, green glow
nr_2648|hospital|day|naruto,sakura|gentle|medium|Sakura heals Naruto with green chakra (crop to hands and glow)
nr_2461|hokage_office|interior|naruto,sakura,kakashi|neutral|medium|Sakura, Naruto, Kakashi three-shot
nr_1140|neutral_portrait|day|kakashi|calm|medium|Kakashi reading his orange book, light
nr_2918|neutral_portrait|night|kakashi|calm|closeup|Kakashi close, dark green
nr_2665|neutral_portrait|day|kakashi|calm|closeup|Kakashi close, rock behind
nr_0699|neutral_portrait|day|kakashi|smug|closeup|Kakashi lazy eye, paper in hand
nr_1338|neutral_portrait|day|kakashi|neutral|closeup|Kakashi close, sky
nr_1803|neutral_portrait|day|kakashi|neutral|closeup|Kakashi close, trees
nr_0376|neutral_portrait|day|kakashi|neutral|closeup|Kakashi, autumn leaves, hand at mask
nr_2662|training_ground|day|kakashi|calm|medium|Kakashi holds up two bells
nr_0719|training_ground|day|kakashi|neutral|medium|Kakashi standing, flak jacket, forest
nr_0702|hokage_office|day|hiruzen|neutral|closeup|the Third in the Hokage hat
nr_1069|neutral_portrait|day|hiruzen|neutral|closeup|the Third close
nr_0855|hokage_office|interior|hiruzen|thinking|medium|the Third at his crystal ball, pipe
nr_1054|hokage_office|interior|hiruzen|determined|closeup|the Third writing with a brush, pipe
nr_0610|hokage_office|interior|hiruzen|neutral|wide|the Third seated in his office, three visitors
nr_0090|hokage_office|interior|hiruzen|neutral|wide|the Third before a hall of jonin
nr_0382|village_day|day|hiruzen|neutral|medium|the Third with his pipe on a walkway
nr_2424|neutral_portrait|interior|tsunade|angry|closeup|Tsunade glare
nr_2433|neutral_portrait|day|tsunade|calm|closeup|Tsunade calm
nr_2418|neutral_portrait|day|tsunade|angry|closeup|Tsunade close, chakra fist
nr_2561|hospital|day|tsunade|calm|medium|green healing palm on a chest (crop to the hands and glow)
nr_2814|hospital|day|tsunade|determined|wide|Tsunade in a ring of seals, chakra rising
nr_2917|hospital|night|tsunade|sad|medium|Tsunade lying in a bed, Shizune's embrace
nr_2442|hokage_office|interior|tsunade|neutral|wide|an office: Tsunade and the elders on sofas
nr_2637|village_day|day|tsunade|calm|wide|Tsunade from behind over the Leaf rooftops
nr_2383|hospital|interior|kakashi,tsunade,jiraiya|calm|wide|a hospital room: a bed, Tsunade and Jiraiya standing
nr_2677|hospital|interior|-|neutral|wide|a hospital ward, beds
nr_2678|hospital|dusk|-|neutral|wide|Konoha hospital at dusk
nr_0712|hospital|day|-|neutral|wide|Konoha hospital exterior
nr_2378|seal_mindscape|interior|kurama|angry|closeup|Kurama's face in the red-bar cage, profile
nr_2382|seal_mindscape|interior|kurama|angry|medium|Kurama behind red bars, tails
nr_0959|seal_mindscape|interior|kurama|angry|closeup|Kurama's eyes and teeth behind the bars
nr_0991|seal_mindscape|interior|kurama|angry|wide|the cage gate, Kurama
nr_2236|seal_mindscape|interior|kurama|angry|wide|the cage with ripples
nr_2380|seal_mindscape|interior|kurama,naruto|angry|wide|Kurama gripping the bars, Naruto small below
nr_2381|seal_mindscape|interior|kurama|neutral|wide|the red cage dark, eyes in the dark
nr_3025|seal_mindscape|interior|kurama,naruto|angry|wide|Kurama glaring down at small Naruto, green floor
nr_3018|seal_mindscape|interior|kurama,naruto|grin|closeup|Kurama's huge grin, Naruto tiny before it
nr_1189|seal_mindscape|night|kurama|grin|wide|Kurama grinning in the dark
nr_0255|village_night|night|-|neutral|wide|houses at night
nr_2238|village_night|night|-|neutral|wide|the Hokage residence roofs at night
nr_0053|village_night|night|-|neutral|closeup|the Hokage faces on the mountain, dark
nr_1899|village_night|night|-|neutral|wide|full moon, a small figure on a cliff
nr_1898|village_night|night|-|neutral|wide|stars over figures
nr_0914|village_day|day|-|neutral|wide|the Leaf village rooftops, bright aerial
nr_3041|village_day|day|-|neutral|wide|the Leaf village from above
nr_0792|training_ground|day|-|neutral|wide|training ground three from above
nr_2639|gate|day|-|neutral|wide|the Leaf's main gate, empty
nr_0685|object|day|minato|neutral|closeup|a three-pronged kunai with the formula on the grip
nr_0635|object|day|-|neutral|closeup|a row of three-pronged kunai
nr_0669|parents_flashback|interior|minato|neutral|wide|a three-pronged kunai stuck in a floor, Minato
nr_0706|object|day|-|neutral|closeup|a kunai thrown, speed lines
nr_0546|object|interior|-|neutral|closeup|a blue sealing array
nr_0806|object|night|-|neutral|medium|a glowing sealing scroll
nr_2148|object|night|-|neutral|closeup|a scroll pressed flat, dark
nr_1146|object|night|-|neutral|closeup|a page of writing held flat by a hand
nr_2203|object|interior|-|neutral|closeup|hands holding a tied scroll
nr_2793|hokage_office|interior|naruto,shikamaru|neutral|wide|teen Naruto at a table of papers in an archive
nr_1472|neutral_portrait|day|itachi|calm|closeup|Itachi portrait, sea
nr_2349|rain_village|day|itachi,kisame|neutral|wide|Itachi and Kisame in straw hats, rain
nr_0837|neutral_portrait|day|itachi|calm|closeup|Itachi close, forest
nr_0607|memorial|day|-|sad|wide|the memorial stone
nr_0695|memorial|day|jiraiya|sad|wide|a small grave in a forest clearing
nr_2819|village_day|day|-|neutral|wide|the Leaf flattened into a crater, from above
nr_2820|village_day|day|pain|cold|wide|Pain floating above the village, the Push
nr_1611|village_day|day|-|neutral|wide|a vast crater ring
nr_3043|rain_village|night|-|neutral|wide|a toad shop summoned in the rain
nr_2756|rain_village|night|jiraiya|intense|wide|a jet of water through a dark hall of pipes
nr_0445|object|night|-|neutral|closeup|an open palm in black rain
nr_2929|battlefield|night|masked_man|cold|closeup|the masked man's pale war mask, one eye-hole (flash-forward war)
nr_2938|battlefield|day|-|intense|wide|two armies charge across a dusty plain under rock spires
nr_2995|battlefield|night|zetsu|cold|medium|White Zetsu bodies hanging in rows in a dark lair
nr_2913|battlefield|day|zetsu|cold|closeup|White Zetsu grinning, close
nr_2840|rain_village|day|nagato,yahiko,konan|sad|closeup|young Nagato, Yahiko and Konan in profile (memory)
nr_2531|rain_village|day|nagato,yahiko,konan|calm|medium|the three Rain orphans, young (memory)
nr_2848|forest|day|nagato|cold|medium|adult Nagato, red hair, ringed eye, cloak
nr_2851|rain_village|night|nagato|cold|closeup|Nagato in his throne of black rods, dark
nr_3004|rain_village|night|pain|cold|wide|the Deva Path between two water pillars in a stone hall
nr_2490|myoboku|day|-|neutral|wide|Mount Myoboku, giant mushrooms, green sun
nr_3028|myoboku|day|naruto|calm|wide|teen Naruto meditating on a plank between stone spikes
nr_0713|village_day|day|-|neutral|wide|the Leaf as a vast crater ringed by forest, aerial
nr_1870|landscape|day|-|neutral|wide|the sun rising over hills, rays
nr_0195|bar_interior|interior|jiraiya,tsunade|neutral|medium|Jiraiya drinking sake at a bar (crop right, away from Tsunade)
nr_0560|object|interior|jiraiya|neutral|closeup|fingers glowing with blue seal kanji
nr_2530|myoboku|day|jiraiya,fukasaku|shout|wide|Sage Art: a huge stream of fire and wind
nr_0186|parents_flashback|day|jiraiya,minato|calm|medium|young Minato with his teacher Jiraiya (memory)
nr_2525|myoboku|day|-|neutral|wide|Mount Myoboku stone spikes, bright sky
nr_2789|neutral_portrait|day|naruto|sad|closeup|teen Naruto crying, close
nr_2860|hospital|day|naruto|grin|closeup|teen Naruto laughing with tears, bandaged
"""
out = {"_note": "naruto-1000y-p3-s1: hand-verified frames (picture editor pass, plan/wl_s1.py); labels per copycat/whitelist.py"}
for line in T.strip().splitlines():
    k, scene, time, who, ex, scale, note = line.split("|")
    if note == "placeholder":
        continue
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
