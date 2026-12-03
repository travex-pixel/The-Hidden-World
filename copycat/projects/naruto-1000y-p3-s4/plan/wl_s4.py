"""Writes copycat/projects/naruto-1000y-p3-s4/whitelist.json: hand-verified frames (picture editor pass, Part 3 s4).
Every frame below was looked at on a contact sheet.  Fields: scene|time|who|expression|scale|note.
    python copycat/projects/naruto-1000y-p3-s4/plan/wl_s4.py"""
import json
from pathlib import Path
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
T = """
nr_1951|road_day|day|-|neutral|wide|a snowy forest road, small travellers (crop left)
nr_0073|classroom_academy|interior|naruto|determined|closeup|twelve-year-old Naruto gritting his teeth at an exam desk (memory only)
nr_3028|myoboku|day|naruto|calm|wide|teen Naruto meditating on a plank between stone spikes
sc_0161|cliff|night|masked_man|cold|medium|the masked man in the dark before a huge full moon (end scene, Part 4 hook)
nr_0072|hokage_office|interior|-|neutral|wide|the mission-assignment desk from above, two ninja before it
nr_0593|battlefield|night|naruto,kakashi,masked_man|intense|wide|Kurama-cloak Naruto leaps at the masked man, Kakashi below (war)
nr_0680|battlefield|night|naruto,masked_man|intense|wide|Kurama-cloak Naruto strikes the masked man (war)
nr_0761|forest|day|masked_man|cold|medium|the masked man in his cloak inside a Kamui swirl
nr_0794|battlefield|day|masked_man|cold|medium|the war-masked man, chains of purple chakra (crop to the mask)
nr_0839|establishing|day|-|neutral|wide|the samurai bridge in the Land of Iron
nr_1923|tsukuyomi|night|-|neutral|wide|a red moon with black tomoe in a dark sky
nr_2795|neutral_portrait|interior|raikage|angry|closeup|the Raikage in his hat, glaring
nr_2856|establishing|day|-|neutral|wide|a Kamui swirl twisting the blue sky
nr_2857|battlefield|day|zetsu|cold|medium|Zetsu splitting out of a plant shell
nr_2863|establishing|day|samurai|neutral|wide|samurai of the Land of Iron in the snow
nr_2865|summit_hall|interior|raikage,darui|neutral|medium|the Raikage on one knee, bodyguards standing
nr_2867|summit_hall|interior|kage|neutral|wide|the Kages' bodyguards gathered in the hall
nr_2868|summit_hall|interior|kage|neutral|wide|the Five Kage Summit hall, the round table
nr_2872|summit_hall|interior|raikage|angry|medium|the Raikage in lightning armour, speed lines
nr_2874|summit_hall|interior|raikage|angry|medium|the Raikage in lightning armour (crop top right only)
nr_2883|summit_hall|interior|onoki|shout|closeup|Onoki forming a Dust Release cube
nr_2884|summit_hall|interior|raikage,mei,gaara,onoki,darui|neutral|wide|the Kages standing together in the hall
nr_2885|summit_hall|interior|masked_man|cold|medium|the masked man seated, orange mask, low angle
nr_2886|neutral_portrait|interior|mifune|neutral|closeup|Mifune the samurai general
nr_2914|battlefield|day|zetsu|cold|wide|a White Zetsu standing in a plant shell, snowy forest
nr_2916|battlefield|day|zetsu|cold|wide|Black and White Zetsu rising out of the snowy ground
nr_2923|neutral_portrait|interior|onoki|angry|closeup|Onoki the Tsuchikage, frowning
nr_2925|summit_hall|interior|raikage|neutral|wide|the Cloud council hall, rows of ninja
nr_2930|battlefield|day|allied|neutral|wide|the Allied Shinobi Forces in ranks before their leaders
nr_2932|battlefield|day|allied,ino,kiba,shino|determined|medium|allied ninja in flak jackets with the shinobi headband
nr_2934|neutral_portrait|interior|raikage|neutral|closeup|the Raikage frontal portrait
nr_2935|neutral_portrait|interior|mei|calm|closeup|the Mizukage Mei frontal portrait
nr_2936|summit_hall|day|raikage,onoki|neutral|medium|the Raikage and Onoki (crop to the Raikage)
nr_2937|neutral_portrait|interior|mei|calm|closeup|Mei in her Kage hat
nr_2939|summit_hall|interior|-|neutral|wide|alliance headquarters, the sensor table
nr_2942|battlefield|day|kakashi,allied|determined|wide|Kakashi with a Chidori in the mist, allies behind
nr_2957|battlefield|day|allied|intense|wide|an allied squad crouched on an open plain
nr_2975|battlefield|day|allied,zetsu|neutral|wide|a defeated White Zetsu among allied ninja
nr_2978|battlefield|day|mei,allied,zetsu|intense|wide|Mei and her division face Zetsu tendrils
nr_3050|establishing|night|-|neutral|wide|a dark green canyon valley
nr_3051|road_day|day|allied|neutral|wide|columns of ninja crossing a sandy slope
nr_3052|object|interior|-|neutral|closeup|the five Kage hats laid together
nr_3099|forest|day|masked_man,zetsu|cold|wide|the war-masked man with a White Zetsu, forest
nr_3100|battlefield|dusk|masked_man|cold|medium|the war-masked man alone on rocky ground
nr_0090|hokage_office|interior|hiruzen|neutral|wide|ninja assembled before the Hokage dais
nr_0161|barrier_roof|day|hiruzen|determined|wide|the Third in battle armour with Enma's staff, clones
nr_0344|barrier_roof|day|hiruzen|determined|medium|the Third on the roof, an earth dragon
nr_0506|village_night|day|-|shock|wide|a floor smashed in, debris
nr_0540|establishing|day|-|neutral|wide|misty green hills
nr_0543|hospital|interior|tsunade,sakura|determined|wide|Tsunade and Sakura, a green-glowing scroll
nr_0606|village_day|day|-|neutral|wide|the academy exterior
nr_0610|hokage_office|interior|hiruzen|neutral|wide|the Third seated in his office
nr_0635|object|day|-|neutral|wide|a row of three-pronged kunai
nr_0654|battlefield|night|naruto|shout|closeup|Kurama-cloak Naruto close, glowing (crop right)
nr_0669|parents_flashback|interior|minato|neutral|wide|a three-pronged kunai stuck in a floor, Minato
nr_0685|object|day|-|neutral|closeup|a marked kunai in a blaze of yellow light
nr_0690|hokage_office|interior|hiruzen,elders|neutral|wide|the Third at the council bench, shinobi below
nr_0699|neutral_portrait|day|kakashi|smug|closeup|Kakashi lazy eye, paper in hand
nr_0702|neutral_portrait|day|hiruzen|neutral|closeup|the Third in his hat
nr_0706|object|day|-|neutral|closeup|a hand with a three-pronged kunai
nr_0719|training_ground|day|kakashi|neutral|medium|Kakashi standing, flak jacket, forest
nr_0749|parents_flashback|day|minato|gentle|closeup|Minato portrait
nr_0797|neutral_portrait|day|minato|determined|medium|Minato in the Hokage cloak
nr_0808|forest|day|masked_man|cold|medium|the masked man, orange mask, autumn trees
nr_0819|sand_village|interior|gaara|calm|medium|Gaara in white Kazekage robes writing at a desk
nr_0837|neutral_portrait|day|itachi|calm|closeup|Itachi in the Akatsuki cloak, forest
nr_0855|hokage_office|interior|hiruzen|thinking|medium|the Third with his pipe and crystal ball
nr_0891|village_day|day|kakashi|calm|medium|Kakashi reading his book
nr_0921|parents_flashback|night|minato|determined|wide|Minato's flash jump in the forest
nr_0952|village_night|night|-|calm|wide|campfire under a starry sky
nr_0983|battlefield|day|naruto,naruto_clones|shout|wide|Kurama-cloak clones with Rasengans (crop the top)
nr_0991|seal_mindscape|night|kurama|neutral|wide|Kurama behind the cage gate
nr_1054|object|interior|hiruzen|neutral|closeup|the old Third with his pipe draws with a brush
nr_1069|neutral_portrait|day|hiruzen|neutral|closeup|the Third in his hat (second angle)
nr_1170|neutral_portrait|day|sakura|shock|closeup|Sakura reaching out
nr_1183|neutral_portrait|day|naruto|determined|closeup|teen Naruto close (crop to the eyes)
nr_1189|seal_mindscape|night|kurama|angry|wide|the fox snarling in the dark
nr_1311|object|night|itachi|cold|closeup|Itachi's Sharingan, eye close-up
nr_1325|neutral_portrait|interior|sasuke|cold|closeup|Sasuke close, dark collar, calligraphy behind
nr_1330|forest|day|itachi|calm|medium|Itachi with a crow on his arm
nr_1338|neutral_portrait|day|kakashi|neutral|closeup|Kakashi close, sky
nr_1384|village_day|day|hiruzen|neutral|medium|the Third among chunin (crop to the Third)
nr_1421|neutral_portrait|night|sasuke|cold|closeup|Sasuke's eyes, dark
nr_1428|neutral_portrait|night|gaara|cold|closeup|Gaara close-up, light across his face
nr_1472|neutral_portrait|day|itachi|calm|closeup|Itachi portrait, sea
nr_1485|neutral_portrait|day|jiraiya|gentle|closeup|Jiraiya portrait
nr_1590|neutral_portrait|day|sakura|gentle|closeup|Sakura smiling
nr_1707|parents_flashback|day|minato|determined|medium|the Fourth's cloak, three-pronged kunai
nr_1749|neutral_portrait|day|naruto|happy|closeup|teen Naruto smiling, sky and trees
nr_1803|neutral_portrait|day|kakashi|neutral|closeup|Kakashi close, trees
nr_1853|myoboku|day|naruto|calm|wide|Sage Naruto meditating in summoning smoke
nr_1870|road_day|dusk|-|neutral|wide|the sun rising over the hills
nr_1874|object|night|-|sad|wide|a Leaf headband lying on the ground
nr_1898|village_night|night|-|neutral|wide|stars over silhouettes (crop the top)
nr_1899|village_night|night|-|neutral|wide|full moon, a small figure on a cliff
nr_1917|uchiha_flashback|night|itachi|cold|wide|white moon, red sky, a figure on a pole
nr_1955|uchiha_flashback|night|itachi|cold|wide|Itachi alone in the moonlit Uchiha district
nr_1988|object|day|-|neutral|wide|a wall of white smoke
nr_2224|establishing|dusk|-|neutral|wide|sunset over a river path
nr_2341|seal_mindscape|night|kurama|angry|wide|red fox chakra boiling
nr_2342|neutral_portrait|night|naruto|shock|closeup|teen Naruto stunned, black ground
nr_2348|uchiha_flashback|interior|itachi,sasuke|gentle|medium|young Itachi pokes little Sasuke's forehead
nr_2375|seal_mindscape|night|kurama|angry|medium|the fox's outline in red, one red eye
nr_2378|seal_mindscape|night|kurama|gentle|closeup|Kurama in profile behind red bars
nr_2380|seal_mindscape|night|kurama,naruto|angry|wide|Kurama gripping the bars, Naruto small below
nr_2381|seal_mindscape|night|kurama,naruto|neutral|wide|dark cage, eyes in the dark, Naruto tiny
nr_2402|tsukuyomi|night|-|neutral|wide|red moon over the post, red sky
nr_2413|akatsuki_cave|night|-|neutral|wide|the statue's hands, nine rings glowing
nr_2424|neutral_portrait|interior|tsunade|angry|closeup|Tsunade glare
nr_2433|neutral_portrait|day|tsunade|calm|closeup|Tsunade calm
nr_2444|village_day|day|naruto|determined|wide|teen Naruto on a pole above the Leaf, monument behind
nr_2452|sky_battle|night|gaara|determined|wide|Gaara on a sand ridge, a giant sand hand rising, a clay bird
nr_2454|neutral_portrait|dusk|gaara|calm|closeup|Gaara (Shippuden) calm close-up, orange sky
nr_2485|training_ground|day|naruto,naruto_clones|shout|medium|teen clones in a burst of speed lines
nr_2506|neutral_portrait|day|naruto|determined|closeup|Sage Mode eyes, extreme close-up
nr_2513|neutral_portrait|day|naruto|determined|closeup|Sage Mode close-up
nr_2514|myoboku|day|naruto,naruto_clones|calm|wide|two sage clones meditating
nr_2516|myoboku|day|naruto,naruto_clones|determined|wide|two Sage-mode Narutos hold big Rasengans
nr_2517|myoboku|day|naruto,naruto_clones|determined|wide|three Sage-mode Narutos form Rasengans
nr_2527|neutral_portrait|day|naruto|determined|closeup|Kurama-mode eyes, golden light
nr_2528|neutral_portrait|day|naruto|determined|closeup|Sage Mode portrait, sky
nr_2529|neutral_portrait|night|naruto|determined|closeup|serious, grey-toned, dark
nr_2533|myoboku|day|naruto|calm|closeup|teen Naruto, eyes shut (crop away Fukasaku)
nr_2534|neutral_portrait|day|naruto|calm|closeup|teen Naruto calm portrait, rock
nr_2546|neutral_portrait|day|jiraiya|calm|closeup|Jiraiya close, forest
nr_2602|valley|day|-|neutral|wide|Valley of the End: the two statues and the waterfall
nr_2639|village_day|day|-|neutral|wide|the Leaf's main gate
nr_2641|neutral_portrait|day|sasuke|determined|medium|Sasuke drives a Chidori blade down
nr_2648|hospital|day|naruto,sakura|gentle|medium|green chakra hands on a chest (crop to hands and glow)
nr_2649|neutral_portrait|day|sakura|sad_cry|closeup|Sakura in tears
nr_2664|neutral_portrait|day|kakashi|determined|closeup|Kakashi lifts his headband, Sharingan
nr_2666|training_ground|day|sakura|determined|closeup|Sakura pulls on her glove
nr_2670|neutral_portrait|day|gaara|calm|closeup|Gaara (Shippuden) close-up
nr_2681|neutral_portrait|day|naruto|calm|closeup|teen Naruto calm portrait (second angle)
nr_2682|training_ground|day|naruto|calm|medium|Naruto lying on grass, face at left
nr_2712|neutral_portrait|day|naruto,kakashi|shock|medium|teen Naruto and Kakashi waist-up
nr_2746|rain_village|night|jiraiya|determined|medium|Jiraiya writes on a scroll
nr_2781|neutral_portrait|night|sasuke|shout|medium|Sasuke charging a Chidori, dark rain
nr_2787|neutral_portrait|interior|sasuke|calm|closeup|Shippuden Sasuke close, blue-grey wall
nr_2789|neutral_portrait|day|naruto|sad_cry|closeup|teen Naruto crying
nr_2794|neutral_portrait|interior|naruto|sad|closeup|Naruto in warm low light, eyes lowered
nr_2802|hospital|day|sakura|calm|medium|Sakura heals a girl with green chakra
nr_2830|myoboku|day|naruto,naruto_clones|calm|wide|clones popping into smoke around a meditating Naruto
nr_2838|hospital|day|sakura|calm|wide|Sakura heals someone lying down, green glow
nr_2854|forest|day|kakashi,naruto|gentle|medium|Kakashi and Naruto side by side, smiling
nr_2861|neutral_portrait|day|shikamaru|cold|closeup|Shikamaru waist-up, white bg
nr_2912|neutral_portrait|day|sasuke,naruto|determined|closeup|split: Sasuke (left) and Naruto (right) faces
nr_2913|battlefield|day|zetsu|cold|closeup|White Zetsu grinning, close
nr_2918|neutral_portrait|night|kakashi|calm|closeup|Kakashi close, dark green
nr_2919|ichiraku|day|naruto,sakura|grin|medium|teen Naruto grinning at Ichiraku
nr_2922|neutral_portrait|night|masked_man|cold|closeup|the orange spiral mask, plain dark
nr_2929|battlefield|night|masked_man|cold|closeup|the masked man's pale war mask, one eye-hole (flash-forward war)
nr_2931|battlefield|night|zetsu|cold|wide|rows of White Zetsu in the dark
nr_2933|village_day|day|genin_crowd,shikamaru|neutral|wide|a crowd of ninja
nr_2938|battlefield|day|-|intense|wide|two armies charge across a dusty plain under rock spires
nr_2944|battlefield|day|zetsu|intense|wide|White Zetsu army clashing with shinobi, spikes
nr_2945|battlefield|day|zetsu|cold|closeup|a wall of identical white faces, yellow eyes
nr_2969|neutral_portrait|night|naruto|determined|closeup|teen Naruto, fist forward, dark
nr_2992|neutral_portrait|day|naruto|shock|closeup|Naruto wide-eyed, grey on white
nr_2995|battlefield|night|zetsu|cold|medium|White Zetsu bodies hanging in rows in a dark lair
nr_2999|training_ground|day|naruto,naruto_clones|shout|medium|a crowd of teen clones, the front one gritting his teeth
nr_3009|neutral_portrait|day|sasuke|calm|closeup|Sasuke eyes shut, white-grey glow
nr_3013|village_day|day|naruto,naruto_clones|grin|medium|a row of teen clones on a wall, signs
nr_3014|training_ground|day|naruto,naruto_clones|shout|wide|teen clones leaping, kunai flying
nr_3016|myoboku|day|naruto,jiraiya|grin|medium|teen Naruto laughing, Jiraiya behind
nr_3018|seal_mindscape|night|kurama,naruto|grin|closeup|Kurama's huge grin, Naruto tiny before it
nr_3022|neutral_portrait|day|naruto|shout|closeup|teen Naruto shout, kunai raised, sepia
nr_3023|crater|day|naruto|determined|closeup|Sage Mode Naruto frontal, toad eyes, grey storm sky
nr_3024|crater|day|naruto_clones|shout|wide|a long line of teen clones braced up a grey slope
nr_3025|seal_mindscape|night|kurama,naruto|angry|wide|Kurama glaring down at small Naruto
nr_3026|neutral_portrait|day|naruto|determined|closeup|teen Naruto serious, green hills
nr_3033|uchiha_hideout|night|itachi|cold|closeup|Itachi's Sharingan face, lightning streaks
nr_3034|neutral_portrait|day|naruto|sad_cry|closeup|teen Naruto weeping
nr_3042|object|day|-|neutral|closeup|Jiraiya's first book on a table
nr_3087|neutral_portrait|day|itachi|calm|closeup|Itachi portrait, blue sky and sea
nr_3092|uchiha_hideout|night|itachi|cold|medium|Itachi before a glowing genjutsu shape
nr_3093|uchiha_hideout|night|itachi|calm|closeup|Itachi close, calm, dark stone wall
nr_3095|object|night|itachi|cold|closeup|Itachi's Sharingan eye under black hair, extreme close
nr_3101|neutral_portrait|night|masked_man|cold|closeup|the spiral mask, Sharingan in the eye-hole (crop right: Kabuto behind)
sc_0006|battlefield|day|naruto,naruto_clones|determined|wide|fractal: one sage face -> a plain of a hundred thousand clones
"""
# face / focus points copied from the earlier segments' hand labels (grid crops)
EXTRA = {"nr_0073":{"faces":{"naruto":[0.5,0.25]},"focus":[0.5,0.4]},"nr_0316":{"faces":{"hiruzen":[0.3,0.35]}},"nr_0382":{"faces":{"hiruzen":[0.27,0.25]}},"nr_0654":{"faces":{"naruto":[0.72,0.45]}},"nr_0699":{"faces":{"kakashi":[0.55,0.45]}},"nr_0702":{"faces":{"hiruzen":[0.5,0.5]}},"nr_0837":{"faces":{"itachi":[0.5,0.35]}},"nr_0855":{"faces":{"hiruzen":[0.5,0.3]}},"nr_1054":{"faces":{"hiruzen":[0.68,0.35]}},"nr_1069":{"faces":{"hiruzen":[0.5,0.5]}},"nr_1170":{"faces":{"sakura":[0.45,0.3]}},"nr_1183":{"faces":{"naruto":[0.5,0.42]}},"nr_1325":{"faces":{"sasuke":[0.5,0.4]}},"nr_1338":{"faces":{"kakashi":[0.5,0.4]}},"nr_1421":{"faces":{"sasuke":[0.5,0.5]}},"nr_1472":{"faces":{"itachi":[0.5,0.4]}},"nr_1485":{"faces":{"jiraiya":[0.5,0.4]}},"nr_1590":{"faces":{"sakura":[0.5,0.4]}},"nr_1749":{"faces":{"naruto":[0.5,0.42]}},"nr_1803":{"faces":{"kakashi":[0.5,0.4]}},"nr_2342":{"faces":{"naruto":[0.5,0.4]}},"nr_2424":{"faces":{"tsunade":[0.5,0.4]}},"nr_2433":{"faces":{"tsunade":[0.5,0.35]}},"nr_2506":{"faces":{"naruto":[0.5,0.45]}},"nr_2513":{"faces":{"naruto":[0.5,0.4]}},"nr_2528":{"faces":{"naruto":[0.55,0.35]}},"nr_2533":{"faces":{"naruto":[0.62,0.45]}},"nr_2534":{"faces":{"naruto":[0.5,0.4]}},"nr_2546":{"faces":{"jiraiya":[0.5,0.4]}},"nr_2636":{"faces":{"sasuke":[0.5,0.4]}},"nr_2649":{"faces":{"sakura":[0.5,0.38]}},"nr_2681":{"faces":{"naruto":[0.5,0.4]}},"nr_2682":{"faces":{"naruto":[0.25,0.6]}},"nr_2712":{"faces":{"naruto":[0.3,0.35]}},"nr_2727":{"faces":{"naruto":[0.4,0.4]}},"nr_2787":{"faces":{"sasuke":[0.5,0.35]}},"nr_2789":{"faces":{"naruto":[0.5,0.4]}},"nr_2794":{"faces":{"naruto":[0.5,0.45]}},"nr_2912":{"faces":{"sasuke":[0.25,0.45]}},"nr_2918":{"faces":{"kakashi":[0.5,0.45]}},"nr_2919":{"faces":{"naruto":[0.83,0.62]}},"nr_2969":{"faces":{"naruto":[0.6,0.45]}},"nr_2992":{"faces":{"naruto":[0.55,0.4]}},"nr_2999":{"faces":{"naruto":[0.33,0.45]}},"nr_3009":{"faces":{"sasuke":[0.5,0.4]}},"nr_3013":{"faces":{"naruto":[0.42,0.45]}},"nr_3014":{"faces":{"naruto":[0.62,0.62]}},"nr_3016":{"faces":{"naruto":[0.35,0.6]}},"nr_3020":{"faces":{"naruto":[0.8,0.3]}},"nr_3022":{"faces":{"naruto":[0.55,0.35]}},"nr_3023":{"faces":{"naruto":[0.5,0.3]}},"nr_3026":{"faces":{"naruto":[0.5,0.4]}},"nr_3034":{"faces":{"naruto":[0.5,0.4]}},"nr_3087":{"faces":{"itachi":[0.5,0.4]}},"nr_3093":{"faces":{"itachi":[0.5,0.4]}}}
# beat ranges a frame may serve: war-era frames only on war beats, tears only where pinned
ONLY = {'nr_0593': ['b120..b178'], 'nr_0680': ['b120..b178'], 'nr_0654': ['b164'], 'nr_0983': ['b149', 'b164'], 'nr_2527': ['b153'], 'nr_0794': ['b120..b178'], 'nr_2929': ['b120..b178'], 'nr_3099': ['b120..b178'], 'nr_3100': ['b120..b178'], 'nr_2942': ['b120..b178'], 'nr_2957': ['b120..b178'], 'nr_2975': ['b120..b178'], 'nr_2978': ['b120..b178'], 'nr_2944': ['b120..b178'], 'nr_2938': ['b120..b178'], 'nr_2664': ['b120..b178'], 'nr_2930': ['b087..b178'], 'nr_2932': ['b087..b178'], 'nr_2939': ['b087..b178'], 'nr_3051': ['b087..b178'], 'nr_1874': ['b087..b178'], 'nr_0073':['b013'],'nr_2649': ['b160', 'b176'], 'nr_2789': ['b050'], 'nr_3034': ['b194'], 'nr_0344': ['b180'], 'nr_0161': ['b124'], 'nr_2348': ['b188'], 'nr_2874': ['b035'], 'nr_2936': ['b043', 'b086'], 'sc_0006': ['b153'], 'sc_0161': ['b197..b201'], 'nr_0952': ['b021', 'b179'], 'nr_1917': ['b093'], 'nr_1955': ['b091']}
# clean faces that take a night grade (night clone grids)
NIGHT_OK = set("nr_2794 nr_2534 nr_2681 nr_3026 nr_2513 nr_2528 nr_2506 nr_1183 nr_2999 nr_3014 nr_3022".split())
out = {"_note": "naruto-1000y-p3-s4: hand-verified frames (picture editor pass, plan/wl_s4.py)"}
for line in T.strip().splitlines():
    k, scene, time, who, ex, scale, note = line.split("|")
    a = V[k]
    out[k] = {"scene": scene, "time": time, "who": [] if who == "-" else who.split(","), "expression": ex, "scale": scale,
              "ok_as_night": time in ("night",) or k in NIGHT_OK, "note": note, "w": a["width"], "h": a["height"]}
    out[k].update(EXTRA.get(k, {}))
    if k in ONLY:
        out[k]["only"] = ONLY[k]
json.dump(out, open(P / "whitelist.json", "w"), indent=1)
print(len(out) - 1, "frames")
