"""Writes copycat/projects/naruto-sharingan-p2-s1/whitelist.json (picture editor pass, segment 1 of Part 2).

    python copycat/projects/naruto-sharingan-p2-s1/plan/gen_wl.py

Every frame below was looked at on contact sheets (build/copycat/naruto-sharingan-p2-s1/review/).  Framing hints (faces, clone_points,
focus, maxz) are carried over from the earlier whitelists when a frame was already labelled there; beat ranges from other projects
("only") are not.  Labels: scene | time | who | expression | scale | note.
"""
import json
from pathlib import Path

PLAN = Path(__file__).resolve().parent
P = PLAN.parent
ROOT = P.parents[2]
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
OLD = {}
for prj in sorted((ROOT / "copycat/projects").iterdir()):
    f = prj / "whitelist.json"
    if prj.name != P.name and f.exists() and prj.name.startswith("naruto-"):
        for k, v in json.load(open(f)).items():
            if not k.startswith("_"):
                OLD.setdefault(k, v)

T = """
# ---- the eye (edits of real frames, ns_) ------------------------------------------------------------------------------
ns_0004|neutral_portrait|day|naruto|determined|closeup|ECU serious, left eye red
ns_0003|neutral_portrait|day|naruto|shout|closeup|shouting, left eye red (crop away the fruit)
ns_0006|neutral_portrait|night|naruto,demon_brothers|shock|closeup|shocked, dark, left eye red (crop the brothers out)
ns_0007|neutral_portrait|day|naruto|shout|closeup|shouting, cold light, left eye red (crop the glow at left out)
ns_0012|neutral_portrait|interior|naruto|angry|closeup|gritting teeth, left eye red
ns_0023|training_ground|day|naruto,naruto_clones|determined|wide|face among the clones, forest, left eye red
ns_0024|neutral_portrait|day|naruto|gentle|closeup|calm, left eye red
ns_0001|neutral_portrait|day|naruto,sakura|angry|closeup|furious, left eye red (crop to Naruto)
ns_0009|neutral_portrait|day|naruto,sasuke|determined|closeup|calm, left eye red (crop to Naruto)
ns_0014|training_ground|dusk|naruto|determined|medium|focused, warm light, left eye red (crop to the face)
ns_0013|neutral_portrait|day|naruto,sasuke|shock|medium|shocked, left eye red (crop to Naruto)
# ---- Naruto (12), eye shut / blue --------------------------------------------------------------------------------------
nr_1187|neutral_portrait|day|naruto|determined|closeup|serious, eyes wide
nr_0389|neutral_portrait|day|naruto|gentle|closeup|soft, plain wall
nr_1535|neutral_portrait|day|naruto|grin|closeup|thumbs-up grin
nr_0240|neutral_portrait|night|naruto,sasuke|grin|closeup|grin, LEFT eye winked shut, night sky (crop to Naruto)
nr_1409|ichiraku|day|naruto|grin|closeup|chopsticks, ramen counter
nr_1186|training_ground|day|naruto|grin|closeup|grin (crop away the fruit)
nr_1550|neutral_portrait|day|naruto|angry|closeup|gritting teeth, eyes shut
nr_1552|neutral_portrait|day|naruto|angry|medium|eyes squeezed shut, vines
nr_0913|neutral_portrait|day|naruto,villagers|sad_cry|closeup|crying, eyes shut (crop his face)
nr_0073|neutral_portrait|interior|naruto|angry|closeup|gritting teeth
nr_1480|neutral_portrait|night|naruto|shock|closeup|wide-eyed shock, dark
nr_1380|training_ground|day|naruto|thinking|medium|sitting, scratching his head
nr_1482|exam_hall|interior|naruto|tired_sick|wide|flat on a wooden floor
nr_1467|forest_of_death|day|naruto|tired_sick|wide|walking away, muddy ground
nr_0892|village_day|day|naruto,villagers|sad_cry|wide|alone on the swing, the others look away (memory)
nr_0340|neutral_portrait|interior|naruto|tired_sick|medium|bound by chakra threads against a pillar
nr_1378|neutral_portrait|day|naruto,kakashi|determined|medium|eyes shut, hands in a seal (crop the hands)
nr_0060|training_ground|day|naruto,naruto_clones|shout|wide|clones in the forest trees
nr_0065|training_ground|day|naruto_clones|shout|wide|clone crowd, bright forest
nr_0029|village_night|night|naruto_clones|shout|wide|clone crowd, dark forest
nr_1109|forest_night|night|naruto_clones|shout|wide|clone crowd in the dark forest (the thousand eyes)
nr_0349|object|night|naruto_clones|shout|wide|a heap of clones bursting into smoke
nr_0084|training_ground|day|naruto_clones|shout|medium|clone pile impact
nr_0148|hospital|interior|naruto,sakura|sad|medium|Naruto at the hospital window, a patient in bed beyond
# ---- Itachi / Kisame / the river -----------------------------------------------------------------------------------
nr_0427|road_day|day|itachi,kisame|neutral|medium|straw hats with bells
nr_0471|river|day|itachi,kisame,asuma,kurenai|neutral|medium|Asuma and Kurenai stop the two cloaks
nr_2349|river|day|itachi,kisame|neutral|wide|two straw hats standing on a lake in the rain
nr_2400|river|day|itachi|neutral|medium|Itachi on the riverside walk by a railing
nr_0837|neutral_portrait|day|itachi|neutral|closeup|Itachi close, calm, forest
nr_1472|neutral_portrait|day|itachi|neutral|closeup|Itachi portrait, sea behind
nr_2186|neutral_portrait|day|itachi,kisame|neutral|closeup|Itachi and Kisame close
nr_0145|river|day|itachi,kurenai|determined|medium|Kurenai's tree binds Itachi
nr_0173|river|day|itachi,kurenai|determined|medium|Itachi turns the genjutsu: Kurenai bound
nr_0383|river|day|itachi,kurenai|determined|medium|Itachi over Kurenai with the kunai
nr_0139|river|day|itachi|shock|wide|water clone bursting on the river
nr_0140|river|day|itachi|neutral|wide|Itachi standing on the river
nr_0425|river|day||neutral|wide|water rising from the river
nr_0603|river|day|kisame|shout|wide|Kisame's wall of water (crop the top: the figures below stay out)
nr_1435|river|day|asuma,itachi,kisame|determined|wide|Asuma faces Itachi and Kisame
nr_2391|river|day|asuma,kisame|shout|medium|Asuma blocks the bandaged Samehada
nr_0743|river|day|kakashi,kisame|shout|wide|two water jutsu clash over the river
nr_2390|road_day|day|kisame|neutral|medium|Kisame from behind, Samehada on his shoulder
nr_2392|neutral_portrait|night|kisame|smug|closeup|Kisame close, dark sky
nr_2393|neutral_portrait|night|kisame|grin|closeup|shark grin in the dark
nr_2394|object|day|kisame|neutral|medium|Samehada unwrapped (crop to the sword)
nr_2395|object|day||neutral|closeup|Samehada spikes (crop away the hand)
nr_1142|neutral_portrait|day|itachi,kakashi|determined|closeup|Itachi's clone and Kakashi face to face, both Sharingan
nr_1311|object|day|itachi|neutral|closeup|Itachi's Sharingan, eye close-up
nr_2409|object|day|itachi|neutral|closeup|Itachi's Mangekyo, eye close-up
nr_2388|object|day||neutral|closeup|three-tomoe Sharingan, eye close-up
nr_2389|object|night||neutral|closeup|three-tomoe Sharingan, dark eye close-up
nr_1265|object|day|sasuke|angry|closeup|three-tomoe Sharingan, eye close-up
nr_0211|neutral_portrait|interior|itachi,naruto|neutral|closeup|Itachi's Sharingan above Naruto's hair
nr_2401|neutral_portrait|night|itachi|sad_cry|closeup|Itachi at night, a tear
nr_1955|village_night|night|itachi|neutral|wide|a lone cloaked figure under the moon
nr_2356|road_day|day|itachi|neutral|medium|Itachi's body breaking into crows
nr_2357|object|day||neutral|closeup|a crow with a red Sharingan eye
nr_2384|establishing|day||neutral|wide|crows filling the sky (crop above the figures)
nr_2386|tsukuyomi|day||neutral|wide|crows on a pink genjutsu sky (crop past the small figure)
nr_1047|object|day||neutral|wide|leaves swirling (crop to the leaves, top right)
# ---- Tsukuyomi / the red world / memory ----------------------------------------------------------------------------------
nr_0112|tsukuyomi|night|itachi,kakashi|neutral|wide|Kakashi tied to the cross, Itachis around him
nr_1641|tsukuyomi|night|itachi,kakashi|neutral|wide|a field of Itachis under the red sky
nr_1111|tsukuyomi|night|itachi,kakashi|neutral|wide|negative world: the cross and one Itachi
nr_2402|tsukuyomi|night||neutral|wide|red moon over the post, red sky
nr_1917|tsukuyomi|night||neutral|wide|white moon, red sky, a pole
nr_0977|uchiha_flashback|night|itachi,sasuke|sad|wide|the massacre night
nr_0944|uchiha_flashback|night|itachi|angry|medium|the massacre: a sword through a door
nr_1627|uchiha_flashback|night||sad|wide|the Uchiha street after the massacre
nr_1316|uchiha_flashback|night|itachi,shisui|sad|wide|Itachi receives Shisui's eye from a crow at night
nr_2367|uchiha_flashback|interior|shisui|determined|closeup|Shisui, both eyes red
nr_2354|uchiha_flashback|day|itachi,shisui|neutral|medium|young Itachi and Shisui on a mission
nr_0776|uchiha_flashback|night|shisui|determined|medium|Shisui before a glowing moon (Kotoamatsukami)
# ---- the corridor ---------------------------------------------------------------------------------------------------------
nr_2655|corridor|day|itachi,kisame,sasuke,naruto|shout|wide|Itachi catches Sasuke's Chidori wrist by the broken wall
nr_0209|corridor|day|itachi,sasuke|shock|medium|Itachi holds Sasuke against the wall
nr_1006|corridor|day|itachi,sasuke|neutral|medium|Itachi and Sasuke face to face
nr_1074|corridor|day|itachi,sasuke|shock|medium|Itachi pins Sasuke to the wall
nr_1103|corridor|interior|itachi,sasuke|shout|medium|Itachi kicks Sasuke into the broken wall
nr_0512|corridor|day|kisame,naruto|shout|medium|Kisame's Samehada in the corridor (crop right: Kisame only)
nr_0404|corridor|interior|sasuke|tired_sick|medium|Sasuke down on the wooden floor
nr_0138|training_ground|day|sasuke|shout|medium|Sasuke charging with the Chidori
nr_0618|object|day|sasuke|shout|medium|Chidori lightning (crop the lightning)
nr_1625|object|day||shout|wide|a great fireball
nr_0940|toad_mouth|interior|itachi,kisame,naruto,jiraiya|shock|wide|Toad Mouth: the corridor turns to flesh
nr_2410|object|night||neutral|wide|black flames over orange fire
nr_2411|object|night||neutral|closeup|black flames, close
nr_0414|exam_hall|interior|sasuke,rock_lee|shout|medium|Lee's kick lands on Sasuke (memory)
# ---- Sasuke / Sakura --------------------------------------------------------------------------------------------------
nr_2325|neutral_portrait|day|sasuke,naruto|angry|closeup|Sasuke cold, one red eye (crop to Sasuke)
nr_1376|neutral_portrait|day|sasuke|smug|closeup|Sasuke, hands clasped
nr_0874|neutral_portrait|day|sasuke,naruto|neutral|closeup|Sasuke profile (crop to Sasuke)
nr_0220|neutral_portrait|day|naruto,sasuke|angry|medium|Sasuke's eyes red (crop the right half)
nr_0172|training_ground|day|sasuke|determined|closeup|Sasuke, dark, windmill shuriken
nr_1028|road_day|night|sasuke,sakura|sad|wide|Sasuke and Sakura on the night road (the leaving)
nr_0483|neutral_portrait|day|sakura|gentle|medium|Sakura with a flower, eyes shut
nr_1090|neutral_portrait|night|sakura,sasuke|sad_cry|closeup|Sakura in tears (crop to Sakura)
nr_1348|neutral_portrait|day|sakura|neutral|closeup|Sakura, quiet
nr_1589|object|day||gentle|closeup|two hands holding
# ---- Kakashi --------------------------------------------------------------------------------------------------------------
nr_0168|object|day|kakashi|determined|closeup|Kakashi's Sharingan, eye close-up
nr_0376|neutral_portrait|dusk|kakashi|sad|closeup|Kakashi, hand at his mask
nr_0699|neutral_portrait|day|kakashi|smug|closeup|Kakashi, lazy eye
nr_0719|training_ground|day|kakashi|determined|medium|Kakashi in the flak jacket, forest
nr_1338|neutral_portrait|day|kakashi|determined|closeup|Kakashi portrait, sky
nr_1803|neutral_portrait|day|kakashi|neutral|closeup|Kakashi portrait, trees
nr_2664|neutral_portrait|day|kakashi|determined|closeup|Kakashi lifts his headband, Sharingan (crop away the jonin behind)
nr_2383|hospital|interior|kakashi,jiraiya|tired_sick|wide|Kakashi in a hospital bed (crop to the bed)
# ---- Jiraiya / the Third / Danzo / council ------------------------------------------------------------------------------
nr_1485|neutral_portrait|day|jiraiya|determined|closeup|Jiraiya portrait
nr_0518|neutral_portrait|day|jiraiya|grin|medium|Jiraiya's pose
nr_0574|neutral_portrait|day|jiraiya|determined|closeup|Jiraiya close, looking up
nr_0167|road_day|day|jiraiya,naruto|grin|medium|Jiraiya smirking (crop to his face, bottom right)
nr_1145|village_day|day|jiraiya,toads|grin|medium|Jiraiya on a toad (the Toad Mouth line)
nr_2546|neutral_portrait|day|jiraiya|grin|closeup|Jiraiya smiling
nr_2560|neutral_portrait|day|jiraiya|determined|closeup|Jiraiya, the elders behind him
nr_0560|object|day|jiraiya|determined|closeup|Jiraiya's fingers glowing with seal script
nr_0806|object|night||neutral|medium|a glowing sealing scroll (crop to the paper)
nr_0702|neutral_portrait|day|hiruzen|determined|closeup|the Third Hokage
nr_0855|hokage_office|interior|hiruzen|determined|medium|the Third with the crystal ball
nr_1054|hokage_office|interior|hiruzen|determined|closeup|the Third with his pipe
nr_0610|hokage_office|interior|hiruzen|neutral|wide|the Third's office from above, visitors before him
nr_0382|village_day|day|hiruzen,kurenai|neutral|medium|the Third with his pipe, Kurenai kneeling
nr_0316|hokage_office|night|hiruzen,danzo|angry|medium|Hiruzen and Danzo at night
nr_0594|hokage_office|interior|hiruzen,danzo,elders|neutral|wide|the council room: Koharu, Danzo, Homura, the Third
nr_2442|hokage_office|interior|elders,tsunade,shizune|neutral|wide|the elders on a couch (crop right to the elders)
nr_2443|hokage_office|interior|elders,tsunade|angry|medium|Homura and Koharu (crop to one of them)
nr_2653|neutral_portrait|day|elders|neutral|closeup|Homura Mitokado
nr_2650|neutral_portrait|interior|danzo|angry|closeup|Danzo, bandaged
nr_2651|root_base|night|danzo|neutral|wide|Danzo in a dark hall
nr_2652|village_day|dusk|danzo,root|neutral|medium|Danzo at dusk (crop to Danzo)
nr_2654|object|day|danzo|neutral|closeup|Danzo's right eye: Shisui's Sharingan (cutaway)
nr_2362|root_base|day|danzo,root|angry|medium|Danzo with a Root agent
nr_2368|root_base|day|danzo,root|angry|medium|Danzo flanked by two masked Root agents
nr_1235|root_base|interior|danzo,root|angry|wide|Danzo seated before the Root agents
nr_1594|village_day|day||neutral|wide|the Hokage tower dome
nr_0690|hokage_office|interior|hiruzen,elders|neutral|wide|the Third before the seated council (crop the top)
nr_1384|village_day|day|hiruzen|neutral|medium|the Third among chunin (crop to the Third)
# ---- places / Kurama / ANBU / Root -----------------------------------------------------------------------------------------
nr_0540|establishing|day||neutral|wide|forest hills, morning light
nr_1870|establishing|day||neutral|wide|dawn sun
nr_2238|village_night|night||neutral|wide|the Leaf's roofs at night
nr_1899|village_night|night||neutral|wide|full moon over the trees
nr_0034|ichiraku|dusk|naruto|neutral|wide|Ichiraku from the street
nr_0222|hospital|day||neutral|wide|Konoha hospital
nr_2677|hospital|interior||neutral|wide|a ward with two beds (crop left)
nr_0598|seal_mindscape|interior|kurama|angry|closeup|the fox's red eyes in the dark
nr_0959|seal_mindscape|interior|kurama|angry|closeup|teeth behind the bars
nr_2378|seal_mindscape|interior|kurama|neutral|closeup|the fox in profile in the red cage
nr_0950|seal_mindscape|night|kurama|angry|wide|the fox in chains
nr_2375|seal_mindscape|night|kurama|angry|medium|the fox's outline in red, one red eye
nr_1137|village_day|day|anbu|neutral|medium|four ANBU
nr_0814|village_day|day|anbu|neutral|closeup|an ANBU mask
nr_2371|root_base|night|root|neutral|wide|the Root hall, masked agents
nr_1528|root_base|night|root|neutral|wide|Root agents, dim
"""

FLASH = {"nr_0977", "nr_0944", "nr_1627", "nr_1316", "nr_2367", "nr_2354", "nr_0776", "nr_0414", "nr_0892"}
KEEP = ("faces", "clone_points", "focus", "crops", "maxz")
out = {"_note": "naruto-sharingan-p2-s1: hand-verified frames (picture editor pass, Part 2 segment 1). Every frame looked at on contact "
                "sheets; framing hints carried over from earlier whitelists; plan/gen_wl.py writes this file."}
for line in T.strip().splitlines():
    if not line.strip() or line.startswith("#"):
        continue
    aid, scene, time, who, expr, scale, note = line.split("|")
    a = V[aid]
    L = {"scene": scene, "time": time, "who": [w for w in who.split(",") if w], "expression": expr, "scale": scale,
         "ok_as_night": time in ("night", "interior") or scale == "closeup", "note": note, "w": a["width"], "h": a["height"]}
    for k in KEEP:
        if k in OLD.get(aid, {}):
            L[k] = OLD[aid][k]
    if aid in FLASH:
        L["flashback"] = True
    out[aid] = L
json.dump(out, open(P / "whitelist.json", "w"), indent=1)
print(len(out) - 1, "frames")
