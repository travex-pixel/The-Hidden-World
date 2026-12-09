"""Writes copycat/projects/naruto-1000y-p4-s3/whitelist.json: hand-verified frames (picture editor pass, Part 4 s3).
Every frame below was looked at on a contact sheet (build/copycat/naruto-1000y-p4-s3/scratch/cs/).
REUSE = frames already hand-labelled for this film by segment 2 (labels copied from its whitelist.json, as segment 2 reused segment 1's);
DROP  = segment-2 frames left out here on purpose (wrong for this segment's lines or risky in a clone grid);
T     = new labels (this segment's memories: Iruka, Jiraiya on the Tsunade search, Neji, the academy), scene|time|who|expression|scale|note.
    python copycat/projects/naruto-1000y-p4-s3/plan/wl_s3.py"""
import json
from pathlib import Path
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
S2 = json.load(open(ROOT / "copycat/projects/naruto-1000y-p4-s2/whitelist.json"))
DROP = {
    "nr_2860",   # bandaged hospital Naruto (S2 review: never on a cheerful line; not needed here)
    "nr_2527",   # blown-out white (tick flashes only; S3 does not need it)
    "nr_0638",   # child Kakashi
    "nr_0892",   # child Naruto on the swing (no memory line in S3 for it; keeps it out of the clone grids)
    "nr_0034",   # child Naruto and Iruka at Ichiraku (backs turned, tiny)
    "nr_0637",   # Kushina pregnant: only for a line about before Naruto was born (none in S3)
    "nr_1183",   # later collar (eyes-only crop needed): not needed
    "nr_2558",   # bandaged teen Naruto
    "nr_2730",   # bandaged Naruto with an arm sling at Ichiraku
    "nr_2907", "nr_2892", "nr_3049",   # Susanoo frames from Sasuke's villain arc (tiny Taka-era Sasuke)
    "nr_3123",   # S1 inventory: armoured purple Susanoo is Madara's
}
T = """
nr_0623|forest_night_ep1|night|iruka,naruto|hurt|wide|Iruka shields child Naruto, Mizuki's giant shuriken in his back (Part 1 memory, HD; memory beats only)
nr_0869|forest_night_ep1|night|mizuki|smug|medium|Mizuki lifts the giant shuriken in the night forest (Part 1 memory)
nr_0954|forest_night_ep1|night|mizuki|smug|closeup|Mizuki's sneer, close (Part 1 memory)
nr_0949|forest_night_ep1|night|iruka|hurt|medium|Iruka hurt against a tree in the night forest (Part 1 memory)
nr_1818|neutral_portrait|day|iruka|gentle|closeup|Iruka smiling, the scar across his nose, blue sky
nr_0846|neutral_portrait|interior|iruka|gentle|closeup|Iruka smiling, the scar across his nose, classroom window
nr_1042|classroom_academy|day|iruka|gentle|closeup|Iruka touches his forehead protector (Part 1)
nr_0303|forest_night_ep1|night|iruka,naruto|gentle|wide|Iruka hands Naruto the headband in the night forest (Shippuden retelling: Naruto drawn teen)
nr_0900|village_day|day|jiraiya,naruto|neutral|wide|Jiraiya and child Naruto walk out of the Leaf gate, backs turned (the Tsunade search; Part 1 memory)
nr_0831|bar_interior|interior|jiraiya,naruto,tsunade|neutral|wide|overhead: Jiraiya, child Naruto, Tsunade and Shizune at a bar table (the Tsunade search; Part 1 memory)
nr_0167|road_day|day|jiraiya,naruto|smug|medium|Jiraiya smirks in the forest, child Naruto and Shizune tumbling top-left (the Tsunade search; Part 1 memory)
nr_2546|neutral_portrait|day|jiraiya|gentle|closeup|Jiraiya smiling, forest (alive, warm)
nr_1485|neutral_portrait|day|jiraiya|determined|closeup|Jiraiya portrait, pale sky (alive)
nr_3016|myoboku|day|naruto,jiraiya|grin|medium|teen Naruto laughing and winking, Jiraiya writing on a rock behind (alive)
nr_0549|neutral_portrait|day|neji|determined|closeup|Neji's Byakugan close-up, Leaf headband, war era (alive)
nr_1307|battlefield|day|neji,hinata|determined|medium|Neji and Hinata side by side in war vests, green chakra (before any impact)
nr_0008|classroom_academy|day|naruto,sasuke,sakura,iruka|intense|wide|academy spar: child Sasuke pins child Naruto, classmates and Iruka watch (Part 1 memory)
sc_0340|seal_mindscape|night|kurama,naruto|calm|closeup|A05 composite: mirrored real Kurama profile (nr_2378) faces the real teen Naruto face (nr_2794), cool seal light
sc_0341|neutral_portrait|dusk|naruto|calm|closeup|A06 composite: real teen Naruto face (nr_2794) before warm light, faint Sage-face echoes (nr_3023), cold blue seal edge
"""
out = {"_note": "naruto-1000y-p4-s3: hand-verified frames (picture editor pass, plan/wl_s3.py); labels per copycat/whitelist.py"}
for k, lab in S2.items():
    if k.startswith("_") or k in DROP:
        continue
    lab = dict(lab)
    for x in ("only", "src", "flashback"):
        lab.pop(x, None)
    out[k] = lab
for line in T.strip().splitlines():
    k, scene, time, who, ex, scale, note = line.split("|")
    a = V[k]
    out[k] = {"scene": scene, "time": time, "who": [] if who == "-" else who.split(","), "expression": ex, "scale": scale,
              "ok_as_night": time in ("night",), "note": note, "w": a["width"], "h": a["height"]}
# child frames serve only their memory beats (CONTRACT section 8 `only`)
ONLY = {"nr_0623": ["b017..b022"], "nr_0869": ["b017..b022"], "nr_0954": ["b017..b022"], "nr_0949": ["b017..b022", "b048"],
        "nr_0303": ["b048"], "nr_0900": ["b035..b038"], "nr_0831": ["b035..b038"], "nr_0167": ["b035..b038"], "nr_0008": ["b135"]}
for k, r in ONLY.items():
    out[k]["only"] = r
json.dump(out, open(P / "whitelist.json", "w"), indent=1)
print(len(out) - 1, "frames")
