"""Writes copycat/projects/naruto-1000y-p4-s4/whitelist.json: hand-verified frames (picture editor pass, Part 4 s4, the finale).
Every frame below was looked at on a contact sheet (build/copycat/naruto-1000y-p4-s4/scratch/cs/).
REUSE = frames already hand-labelled for this film by segment 3 (labels copied from its whitelist.json, as segment 3 reused segment 2's);
DROP  = segment-3 frames left out here on purpose (wrong for this segment's lines, or `only` ranges that point at S3's beat ids);
S1    = war-arc frames segment 1 labelled and S2/S3 did not carry (Black Zetsu, Six Paths Madara, Obito, the sleepers), labels re-checked;
T     = new labels (scene|time|who|expression|scale|note) and this segment's composites sc_0360 (A07) and sc_0361 (A08).
    python copycat/projects/naruto-1000y-p4-s4/plan/wl_s4.py"""
import json
from pathlib import Path
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
S3 = json.load(open(ROOT / "copycat/projects/naruto-1000y-p4-s3/whitelist.json"))
DROP = {
    "nr_0623", "nr_0869", "nr_0954", "nr_0949", "nr_0303",   # S3's Iruka memory (child Naruto; `only` S3 beat ids): no such line here
    "nr_0602",   # baby Naruto: no birth or infancy line in S4
    "nr_1421",   # plain-eyed Sasuke close-up (S3 review: never on an eye line; S4's Sasuke lines are almost all eye lines)
    "nr_0783",   # Kushina's dark chained silhouette (the Nine-Tails night): wrong for the warm dream
    "nr_2402",   # S3 battlefield moon (S4 has the red moon frames)
    "nr_0322", "nr_2377",   # child Kakashi / Obito / Rin with Minato (Team Minato memory): no such line here
}
S1_KEEP = {   # war-arc frames from segment 1's whitelist (looked at again for S4)
    "nr_3118": "Black Zetsu's black body coating its host; crop the HANDS and the black coat (the face is Obito's: keep it out of frame)",
    "nr_3120": "Six Paths Madara from behind, white hair, standing on the God Tree's roots",
    "nr_2407": "Obito's eye under his white hair (Ten-Tails jinchuriki era), close",
    "nr_1328": "Obito unmasked, scarred face, calm (alive)",
    "nr_3093": "Itachi close, calm, eyes lowered, dark stone wall (alive; stands in for the sleeper)",
    "nr_0702": "the Third Hokage in his Hokage hat and robes (alive)",
}
T = """
nr_2915|forest|night|zetsu|cold|closeup|Black Zetsu's half face with its yellow eye (crop to the BLACK half: x <= 0.35)
nr_2916|forest|day|zetsu|cold|wide|Black Zetsu half sunk into the ground among its leaves (crop LEFT to the black figure; the white figure right stays out)
nr_1175|spirit_space|night|kurama|calm|wide|the nine tailed beasts gathered together in a ring (stand-in for 'all nine of us')
nr_1916|battlefield|night|hinata|calm|medium|Hinata calm on the dark battlefield, war era (alive)
nr_1236|battlefield|night|sakura|determined|wide|Sakura in her war flak jacket on the dark rocky battlefield
sc_0360|konoha_village|dusk|naruto|calm|closeup|A07 composite: the real teen Naruto face (nr_2794) before a warm lit doorway (real warm light nr_1870) in a dark Konoha street (nr_0255); parents out of frame
sc_0361|battlefield|night|naruto,sasuke|determined|closeup|A08 composite: the real Sage Mode Naruto face (nr_3023) and the real war-era Sasuke face (nr_3009, eyes shut) in parallel before the red ringed moon (nr_3163), gold and violet rims
"""
out = {"_note": "naruto-1000y-p4-s4: hand-verified frames (picture editor pass, plan/wl_s4.py); labels per copycat/whitelist.py"}
for k, lab in S3.items():
    if k.startswith("_") or k in DROP:
        continue
    lab = dict(lab)
    for x in ("only", "src", "flashback"):
        lab.pop(x, None)
    out[k] = lab
S1 = json.load(open(ROOT / "copycat/projects/naruto-1000y-p4-s1/whitelist.json"))
for k, note in S1_KEEP.items():
    lab = dict(S1[k])
    for x in ("only", "src", "flashback"):
        lab.pop(x, None)
    lab["note"] = note
    out[k] = lab
out["nr_3118"].update(time="night", ok_as_night=True)
out["nr_3120"].update(ok_as_night=True)
for line in T.strip().splitlines():
    k, scene, time, who, ex, scale, note = line.split("|")
    a = V[k]
    out[k] = {"scene": scene, "time": time, "who": [] if who == "-" else who.split(","), "expression": ex, "scale": scale,
              "ok_as_night": time in ("night",), "note": note, "w": a["width"], "h": a["height"]}
out["nr_0714"]["note"] = "the kitchen: Minato at left; Kushina at right is PREGNANT: crop to Minato only (cx <= 0.3, zoom >= 1.8)"
out["nr_2731"]["who"] = ["naruto", "yamato", "kakashi"]   # Yamato and Kakashi stand behind: keeps it out of the clone grids
json.dump(out, open(P / "whitelist.json", "w"), indent=1)
print(len(out) - 1, "frames")
