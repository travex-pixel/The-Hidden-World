"""Writes copycat/projects/naruto-1000y-p4-s2/whitelist.json: hand-verified frames (picture editor pass, Part 4 s2).
Every frame below was looked at on a contact sheet (build/copycat/naruto-1000y-p4-s2/scratch/cs/).
REUSE = frames already hand-labelled for this film by segment 1 (labels copied from its whitelist.json, `only` dropped);
REUSE_OLD = frames labelled by an earlier Part (labels copied from that project's whitelist.json);
T = new labels, scene|time|who|expression|scale|note.
    python copycat/projects/naruto-1000y-p4-s2/plan/wl_s2.py"""
import glob
import json
from pathlib import Path
P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
S1 = json.load(open(ROOT / "copycat/projects/naruto-1000y-p4-s1/whitelist.json"))
REUSE = """
nr_3163 nr_3156 nr_3165 nr_1923 nr_2402 nr_3160 nr_3161 nr_3162 nr_3168 nr_3179 nr_3135 sc_0302 sc_0301
nr_2314 nr_2326 nr_1597 nr_3116 nr_3123 nr_3175 nr_2907 nr_2892 nr_3049
nr_3146 nr_2991 nr_3132 nr_3128 nr_3153 nr_2404 nr_2405 nr_3185 nr_3141 nr_3121 nr_3133 nr_3176 nr_3155 nr_3151
nr_1250 nr_2787 nr_3009 nr_1325 nr_1421 nr_2912 nr_2968 nr_2909 nr_2641
nr_2918 nr_1803 nr_1338 nr_2665 nr_2664
nr_2474 nr_1590 nr_2802 nr_2838 nr_2648 nr_1170 nr_2649 nr_2669
nr_2378 nr_2379 nr_2380 nr_2382 nr_2236 nr_3018 nr_3025 nr_1189 nr_0959 nr_0598 nr_2375
nr_1183 nr_1749 nr_2342 nr_2463 nr_2534 nr_2681 nr_2712 nr_2789 nr_2794 nr_2969 nr_2992 nr_3022 nr_3026 nr_3034 nr_2860
nr_2527 nr_0654 nr_2506 nr_2513 nr_2528 nr_3023
nr_2444 nr_2467 nr_2485 nr_2557 nr_2558 nr_2683 nr_2684 nr_2726 nr_2727 nr_2731 nr_2803 nr_3028 nr_3038 nr_2999 nr_3013
nr_3014 nr_3021 nr_3024 nr_2514 nr_2516 nr_2517 nr_2830 nr_1853 nr_0349 nr_0593 nr_0680 nr_0983 nr_2533 nr_2682 nr_2657
nr_2510 nr_3112 nr_1988
nr_0718 nr_0267 nr_0914 nr_3041 nr_0656 nr_1594 nr_1615 nr_2238 nr_0255 nr_3008 nr_2639 nr_2224 nr_1870 nr_0952 nr_0792
nr_2490 nr_2525 nr_2027 nr_2660 nr_2658 nr_0821 sc_0123 nr_3050
nr_0445 nr_1589 nr_0560 nr_2203
nr_0679 nr_0685 nr_1182 nr_0823 nr_0749 nr_0797 nr_0696 nr_1707 nr_0669 nr_0813 nr_1515 nr_1430 nr_0714 nr_0637 nr_0602
nr_0635 nr_0706 nr_0692 nr_0921 nr_1087 nr_0678 nr_3098 nr_0634 nr_0636 nr_2286 nr_0590 nr_0711 nr_0681 nr_1009 nr_0597
nr_0903 nr_0658 nr_0583
nr_0925
"""
REUSE_OLD = {   # frame: project whose label is copied
    "nr_0600": "naruto-1000y-p2-s4", "nr_0892": "naruto-1000y-p2-s2", "nr_0034": "naruto-1000y-p2-s4",
    "nr_2919": "naruto-1000y-p3-s1", "nr_2381": "naruto-1000y-p2-s1", "nr_0991": "naruto-1000y-p2-s1",
    "nr_2539": "naruto-1000y-p2-s3", "nr_2543": "naruto-1000y-p2-s3", "nr_2666": "naruto-1000y-p2-s4",
    "nr_0638": "naruto-1000y-p2-s1", "nr_1082": "naruto-1000y-s1",
    "nr_1029": "naruto-1000y-p2-s4",                         # fix pass: whole-face Sakura in tears, dark (b009, b159)
}
T = """
nr_2529|neutral_portrait|night|naruto|determined|closeup|Six Paths Sage Mode Naruto: orange eyes, cross pupils, war grey
nr_3039|battlefield|night|naruto,sasuke|determined|wide|Six Paths Naruto (gold cloak, staff) beside war-era Sasuke on dark rocks
nr_3055|battlefield|night|naruto,sasuke|shout|wide|Kurama cloak and purple Susanoo strike together (war)
nr_3010|battlefield|night|naruto,sasuke,sakura|determined|wide|Team 7 reunited at the war: Sakura in her flak jacket, Naruto, Sasuke, smoke
nr_0639|parents_flashback|day|minato|determined|medium|young Minato in his jonin vest raises two fingers (shadow clone sign), forest
nr_0667|parents_flashback|night|minato,kushina|gentle|medium|young Minato carries young Kushina home through the forest (the rescue story; memory)
nr_0783|memory|day|kushina|angry|medium|child Kushina's silhouette, red hair flying, fighting the kids who teased her (memory)
nr_1159|parents_flashback|day|kushina|gentle|closeup|young Kushina in the Leaf flak vest, soft smile (low-res: keep zoom low)
nr_2377|parents_flashback|day|minato,kushina,kakashi,obito,rin|gentle|wide|Team Minato rests in the forest over Kushina's cooking
nr_0322|parents_flashback|day|minato,kakashi,obito,rin|grin|medium|Team Minato's official photo (memory)
nr_2730|ichiraku|interior|naruto|calm|closeup|teen Naruto's hand with chopsticks over a ramen bowl at Ichiraku (crop LEFT-LOW to the bowl and hand; Sakura out of frame)
nr_2854|forest|dusk|naruto,kakashi|gentle|closeup|teen Naruto's soft knowing smile, warm dusk; Kakashi beside him at LEFT (crop tight RIGHT to Naruto, zoom >= 2; a duo side panel at x 0.64 shows Naruto alone)
"""
out = {"_note": "naruto-1000y-p4-s2: hand-verified frames (picture editor pass, plan/wl_s2.py); labels per copycat/whitelist.py"}
for k in REUSE.split():
    lab = dict(S1[k])
    for x in ("only", "src", "flashback"):
        lab.pop(x, None)
    out[k] = lab
for k, pid in REUSE_OLD.items():
    lab = dict(json.load(open(ROOT / "copycat/projects" / pid / "whitelist.json"))[k])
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
# notes for this segment's purpose (labels unchanged otherwise)
NOTE = {
    "nr_0892": "child Naruto alone on the academy swing (memory: 'when he was small')",
    "nr_0034": "Ichiraku Ramen from the street at sunset (Part 1, low-res): tiny child Naruto and Iruka at the counter, bottom left, "
               "backs turned; the upper half is only empty rooftops and a tower (no person, no house interior)",
    "nr_2919": "teen Naruto grinning at Ichiraku (crop RIGHT to Naruto; low-res)",
    "nr_0600": "two teen Narutos form a Rasengan (crop LEFT to the two; Sakura at right)",
    "nr_2539": "Fukasaku's kick knocks teen Naruto back (sage training)",
    "nr_2543": "Fukasaku's staff swats teen Naruto (training hit)",
}
for k, n in NOTE.items():
    out[k]["note"] = n
out["nr_0034"].update(who=["naruto", "iruka"], expression="neutral")   # fix pass: the old label said no one / gentle
json.dump(out, open(P / "whitelist.json", "w"), indent=1)
print(len(out) - 1, "frames")
