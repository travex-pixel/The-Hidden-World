# Picture plan, naruto-sharingan-p3-s1 (1,000 IZANAGI, segment 1; exec'd by gen.py).
# pin(key, asset, (cx, cy, zoom) = window CENTRE in source fractions, grade, power=...) ; duo(key, variant, (asset, (cx, cy, z), SPEAKER, grade), ...)
# grid(g(kind, beats, [f0, f1])) ; CUTS(beat, [fractions]) = real cuts ; cn(beat=n) (0 = shares the previous shot)
# THE EYE: Shisui's Sharingan in Naruto's LEFT eye (viewer's right).  Count 3,400..3,600 jutsu (eye at full red), flip at b119 to 1,000
# IZANAGI LEFT -> 999 (b147) -> 990 (b188): every count of this segment rounds to the 1,000 step = dim 0 (base ns_ frames).  The
# flash-forward (b002-b006, count 1) uses the 0.95 steps.  The price is drawn with the `dim` power where the script names it.
import json as _j
_TM = _j.load(open(P.parents[2] / "build/copycat" / P.name / "audio/timing.json"))
_SC = _j.load(open(P / "script.json"))
_ORD = [b["id"] for ch in _SC["chapters"] for b in ch["beats"]]
_TB = {b["id"]: b for b in _TM["beats"]}
_CARD = {c["chapter"]: c for c in _TM["cards"]}
_CHOF = {b["id"]: ch["id"] for ch in _SC["chapters"] for b in ch["beats"]}


def span(b):
    i = _ORD.index(b)
    s = 0.0 if i == 0 else _TB[b]["start"]
    if i + 1 < len(_ORD):
        nb = _ORD[i + 1]
        e = _CARD[_CHOF[nb]]["start"] if _CHOF[nb] != _CHOF[b] else _TB[nb]["start"]
    else:
        e = _TM["duration"]
    return s, e


def frac(b, t):
    s, e = span(b)
    return round(min(0.97, max(0.03, (t - s) / (e - s))), 4)


TICK = {c["beat"]: c for c in _TM["counters"]}


def tickf(b):                       # cut 0.15 s before the drums start to roll
    return frac(b, TICK[b]["roll_start"] - 0.15)


_WD = {x["id"]: x["words"] for x in _j.load(open(P.parents[2] / "build/copycat" / P.name / "audio/words.json"))["beats"]}


def wf(b, i):                       # fraction of beat b where word i starts
    return frac(b, _WD[b][i]["start"] - 0.05)


def cuts(b, fr):
    grid(*[g("real", b, [fr[i], fr[i + 1]]) for i in range(len(fr) - 1)])


def CUTS(b, fr):
    cn(**{b: len(fr) - 1})
    cuts(b, fr)


def ONE(*bs):
    for b in bs:
        cn(**{b: 1})


def JOIN(*bs):                      # these beats share the previous shot
    for b in bs:
        cn(**{b: 0})


N = "night"
L_ = "interior_lamp"
def I(t=0.0, **kw): return dict({"kind": "impact", "t": t}, **kw)
def IW(t=0.0, **kw): return dict({"kind": "impact", "t": t, "hue": "white", "flash": 4}, **kw)
def MEM(*t, **kw): return dict({"kind": "memory", "times": list(t) or [0.1]}, **kw)
def SG(t=0.0, **kw): return dict({"kind": "surge", "tone": "gold", "t": t}, **kw)
def SB(t=0.0, **kw): return dict({"kind": "surge", "tone": "blue", "t": t}, **kw)
def SH(t=0.0, **kw): return dict({"kind": "shake", "t": t}, **kw)
def SP(t=0.0, **kw): return dict({"kind": "speed_burst", "t": t}, **kw)
def CH(t=0.0, **kw): return dict({"kind": "chroma", "t": t}, **kw)
def RAY(t=0.2, **kw): return dict({"kind": "ray_sweep", "t": t}, **kw)
def IZ(t=0.3, **kw): return dict({"kind": "izanagi", "t": t, "dur": 0.17, "k": 1.0}, **kw)
def DIM(v=0.25, t=0.0, **kw): return dict({"kind": "dim", "v": v, "t": t}, **kw)


# eye centres (source fractions) and iris radius (source px) of each base; dim steps share their base's eye
EYE = {"ns_0201": (.5836, .4065, 75), "ns_0202": (.5604, .3833, 31), "ns_0203": (.5875, .475, 30), "ns_0204": (.5573, .3157, 30),
       "ns_0205": (.5736, .367, 30), "ns_0206": (.4957, .4811, 14), "ns_0207": (.468, .4265, 37), "ns_0209": (.6822, .298, 16),
       "ns_0210": (.2686, .5408, 12), "ns_0211": (.641, .416, 21.5), "ns_0212": (.54, .4785, 19.5), "ns_0213": (.7395, .258, 27)}
DIMOF = {"ns_0305": "ns_0201", "ns_0311": "ns_0202", "ns_0317": "ns_0203", "ns_0329": "ns_0204", "ns_0335": "ns_0205",
         "ns_0323": "ns_0207", "ns_0353": "ns_0209", "ns_0218": "ns_0211", "ns_0224": "ns_0212", "ns_0230": "ns_0213"}


def EO(a, t=0.0, z=1.3, **kw):      # the eye flares open (red flare + ring) on the left eye of an ns_ frame
    x, y, r = EYE[DIMOF.get(a, a)]
    return dict({"kind": "eye_open", "src_at": [x, y], "r": int(max(24, min(90, r * z * 1.1))), "t": t, "dur": 0.5}, **kw)


W_["extra_who"] = sorted(set(W_.get("extra_who", [])) | {"masked_man", "akatsuki", "shisui", "teuchi", "ayame", "sasuke", "kurama",
                                                         "sakura", "naruto_clones"})
W_["speaker_who"].update({"TSUNADE": ["tsunade"], "KAKASHI": ["kakashi"], "SAKURA": ["sakura"], "KURAMA": ["kurama"],
                          "MASKED_MAN": ["masked_man"], "CLONE": ["naruto", "naruto_clones"]})
W_["beats"] = {"b033..b036": {"time": "lamp"}, "b037..b110": {"time": "night"}, "b111..b128": {"time": "lamp"},
               "b129..b182": {"time": "night"}}

# ============================================================ COLD OPEN (0 - 50.3): title, flash-forward b002-b006 (count 1 = dim .95), ladder
CUTS("b001", [0, wf("b001", 7), 1])                                  # slam: the eye ... "Watch him spend them"
pin("b001#0", "ns_0201", (0.57, 0.40, 1.55), power=[IW(0.0), SH(0.0, k=14), EO("ns_0201", 0.15, 1.55)], cam_amp=0.6)
pin("b001#1", "ns_0329", (0.55, 0.36, 1.35), power=[CH(0.0, k=8), DIM(0.15, 0.0, v1=0.4)])
CUTS("b002", [0, .34, .64, 1])                                       # fight: a blade goes through his heart (fast stand-in cuts)
pin("b002#0", "nr_2922", (0.5, 0.42, 1.25), power=[I(0.0), SH(0.0, k=12)])
pin("b002#1", "nr_0706", (0.5, 0.5, 1.15), power=[SP(0.0, dur=0.6), I(0.15)])
pin("b002#2", "nr_3022", (0.5, 0.40, 1.2), power=[IW(0.0), SH(0.0, k=20), CH(0.05, k=10)])
CUTS("b003", [0, wf("b003", 2), 1])                                  # reveal: he blinks (the rewind) ... three steps back
pin("b003#0", "ns_0317", (0.57, 0.44, 1.35), power=[IZ(0.45, k=1.2), EO("ns_0317", 0.05)])
pin("b003#1", "nr_2803", (0.5, 0.5, 1.12), power=[IZ(0.0, dur=0.12), RAY(0.6, k=0.4)], camera="slow_pull_out")
CUTS("b004", [0, .58, 1])                                            # the masked man: "How many do you have left, boy?"
pin("b004#0", "nr_3101", (0.72, 0.42, 1.8), power=CH(0.2, k=5))
pin("b004#1", "nr_0808", (0.5, 0.40, 1.3), power=SH(0.1, k=6))
pin("b005#0", "ns_0311", (0.56, 0.40, 1.3), cam_amp=0.18)            # drop: "One."  held
CUTS("b006", [0, wf("b006", 11), wf("b006", 18), 1])
pin("b006#0", "nr_2024", (0.5, 0.5, 1.1), power=SG(0.3, ramp=0.4, glow=0.4))
pin("b006#1", "da_0001", (0.45, 0.45, 1.15), power=[I(0.0), SH(0.0, k=8)])
pin("b006#2", "nr_2680", (0.5, 0.42, 1.3), power=CH(0.8, k=5))
CUTS("b007", [0, .45, 1])                                            # reveal: the one jutsu that cheats death
pin("b007#0", "nr_2896", (0.5, 0.5, 1.1), power=IZ(0.5))
pin("b007#1", "ns_0205", (0.56, 0.38, 1.4), power=[EO("ns_0205", 0.05, 1.4), RAY(0.3, k=0.45)])
CUTS("b008", [0, .45, 1])                                            # "Eyes OPEN! All of you!"
pin("b008#0", "ns_0211", (0.6, 0.42, 1.2), power=[IW(0.0), SH(0.0, k=14), EO("ns_0211", 0.1, 1.2)])
pin("b008#1", "nr_0604", (0.5, 0.5, 1.1), grade=None,
    power={"kind": "eyes", "auto": 22, "region": [0.05, 0.1, 0.95, 0.7], "r": 5, "stagger": 1.6, "t": 0.1, "glow": 0.8})
CUTS("b009", [0, wf("b009", 9), wf("b009", 13), 1])                  # he dies ... every single time ... he gets back up
pin("b009#0", "nr_2964", (0.5, 0.45, 1.15), power=SH(0.2, k=8))
pin("b009#1", "nr_3035", (0.5, 0.45, 1.1), power=[IW(0.0), SH(0.0, k=16)])
pin("b009#2", "ns_0209", (0.62, 0.38, 1.3), power=[IZ(0.05), EO("ns_0209", 0.3, 1.3), SG(0.4, ramp=0.3)])
duo("b010#0", "side", ("nr_2649", (0.5, 0.40, 1.15), "SAKURA"), ("ns_0213", (0.74, 0.34, 1.9), None), react=0.4, power=I(0.0, k=0.6))
CUTS("b011", [0, .45, 1])                                            # Itachi
pin("b011#0", "nr_2349", (0.5, 0.5, 1.1), power=SP(0.0, dur=0.5))
pin("b011#1", "nr_3019", (0.5, 0.40, 1.25), power=CH(0.3, k=6))
pin("b012#0", "ns_0323", (0.47, 0.42, 1.35), power=[EO("ns_0323", 0.1, 1.35), DIM(0.15, 0.3, v1=0.35)])   # one left


# ============================================================ CH1 HOME WITH 3,400 JUTSU (52.4 - 219.5)
CUTS("b013", [0, .45, 1])
pin("b013#0", "nr_0540", (0.5, 0.5, 1.05), power=RAY(0.2, k=0.4))
pin("b013#1", "nr_1183", (0.5, 0.42, 1.35))
CUTS("b014", [0, wf("b014", 4), wf("b014", 15), tickf("b014"), 1])   # tick 3,460
pin("b014#0", "nr_0775", (0.5, 0.5, 1.1), power=[SP(0.0), SH(0.1, k=10)])
pin("b014#1", "nr_1625", (0.5, 0.5, 1.15), power=[I(0.0), SH(0.0, k=12), I(1.4, k=0.7)])
pin("b014#2", "nr_2726", (0.55, 0.5, 1.2), power=SP(0.0, dur=0.6))
pin("b014#3", "ns_0204", (0.56, 0.34, 1.45), power=[EO("ns_0204", 0.0, 1.45), SG(0.1, ramp=0.25, glow=0.8), I(0.4, k=0.6)])
pin("b015#0", "nr_2999", (0.5, 0.42, 1.1), power=[I(0.2), SH(0.2, k=10)])
grid(g("g4", "b016", [0, wf("b016", 9)]), g("real", "b016", [wf("b016", 9), 1]))   # fight: all sixty back; Jiraiya never looks up
pin("b016#1", "nr_3016", (0.5, 0.45, 1.1))
pin("b017#0", "nr_2546", (0.5, 0.40, 1.15))
duo("b018#0", "side", ("nr_1749", (0.5, 0.42, 1.3), "NARUTO"), ("nr_0574", (0.5, 0.40, 1.3), None), react=0.4)
CUTS("b019", [0, .5, 1])                                             # Shisui's eye; its deepest shape burned out on Kakashi
pin("b019#0", "nr_2533", (0.7, 0.5, 1.3), camera="slow_push_in")
pin("b019#1", "nr_2363", (0.5, 0.42, 1.2), grade=None, power=MEM(0.1, 1.2, 2.6))
pin("b020#0", "nr_2639", (0.5, 0.5, 1.05), power=RAY(0.2, k=0.35), camera="slow_push_in")
pin("b021#0", "nr_2444", (0.5, 0.45, 1.1), camera="parallax", power=SG(0.4, ramp=0.4, glow=0.5))
pin("b022#0", "nr_2667", (0.5, 0.4, 1.1), power=[I(0.6), SH(0.6, k=8)])
duo("b023#0", "side", ("nr_1590", (0.5, 0.42, 1.1), "SAKURA"), ("nr_2681", (0.5, 0.42, 1.3), None), react=0.4)
pin("b024#0", "nr_3013", (0.5, 0.45, 1.1))
pin("b025#0", "nr_0699", (0.5, 0.42, 1.2), camera="slow_push_in")
CUTS("b026", [0, .4, 1])                                             # fight: two bells
pin("b026#0", "nr_2663", (0.5, 0.5, 1.2), power=[I(0.0), SH(0.0, k=8)])
pin("b026#1", "nr_2662", (0.5, 0.45, 1.1), power=SP(0.2, dur=0.6))
pin("b027#0", "nr_2668", (0.5, 0.45, 1.1), power=[IW(0.3), SH(0.3, k=16), SP(0.0, dur=0.5)])
pin("b028#0", "nr_2450", (0.5, 0.5, 1.1), power=[I(0.0), SH(0.0, k=14)], camera="slow_pull_out")
pin("b029#0", "ns_0202", (0.56, 0.38, 1.35), power=EO("ns_0202", 0.6, 1.35))
pin("b030#0", "nr_0376", (0.5, 0.42, 1.2), power=SH(0.4, k=8))
CUTS("b031", [0, .5, 1])                                             # turn: hands over his ears; Sakura takes both bells
pin("b031#0", "nr_1338", (0.5, 0.40, 1.25), power=[I(0.0), SH(0.0, k=8)])
pin("b031#1", "nr_2661", (0.5, 0.45, 1.15))
pin("b032#0", "nr_2854", (0.5, 0.42, 1.1))
pin("b033#0", "nr_2678", (0.5, 0.5, 1.05), grade=None, camera="slow_push_in")   # evening, the hospital
CUTS("b034", [0, .45, 1])                                            # reveal: the eye has grown roots in you
pin("b034#0", "ns_0206", (0.48, 0.45, 1.5), power=EO("ns_0206", 0.3, 1.5), camera="slow_push_in")
pin("b034#1", "nr_2424", (0.5, 0.40, 1.2), camera="slow_push_in", power=RAY(1.0, k=0.3))
pin("b035#0", "nr_1054", (0.5, 0.45, 1.15))
CUTS("b036", [0, .5, 1])                                             # Danzo has not left his house ... two ANBU
pin("b036#0", "nr_0702", (0.5, 0.40, 1.2))
pin("b036#1", "nr_0814", (0.5, 0.45, 1.2))
CUTS("b037", [0, .48, 1])                                            # reveal: asleep at their post; the house is empty
pin("b037#0", "nr_1137", (0.5, 0.45, 1.15))
pin("b037#1", "nr_2815", (0.5, 0.5, 1.1), camera="slow_push_in", power=RAY(0.4, k=0.3))
CUTS("b038", [0, .45, 1])                                            # midnight, the empty Uchiha district, clones in the trees
pin("b038#0", "nr_1627", (0.5, 0.25, 1.9), camera="slow_push_in")
pin("b038#1", "nr_0604", (0.4, 0.4, 1.4), grade=None,
    power={"kind": "eyes", "auto": 14, "region": [0.05, 0.05, 0.95, 0.65], "r": 4, "stagger": 1.8, "t": 0.2, "glow": 0.7})
pin("b039#0", "nr_2794", (0.5, 0.42, 1.2), camera="slow_push_in")
pin("b040#0", "nr_2362", (0.3, 0.45, 1.6), camera="slow_push_in")
pin("b041#0", "nr_2650", (0.5, 0.40, 1.15))
CUTS("b042", [0, .45, 1])                                            # fight: wind slices the gate
pin("b042#0", "nr_0775", (0.5, 0.45, 1.3), power=[SP(0.0), SH(0.1, k=12)])
pin("b042#1", "nr_2899", (0.55, 0.5, 1.25), power=[IW(0.0), SH(0.0, k=16), CH(0.1)])
ONE("b043")
duo("b043#0", "side", ("ns_0212", (0.54, 0.44, 1.3), "NARUTO", N), ("nr_2680", (0.5, 0.40, 1.4), "DANZO"), react=0.3,
    power=[I(0.0), SH(0.0, k=12), EO("ns_0212", 0.1, 1.3)])
JOIN("b044")

# ============================================================ CH2 TEN EYES, TEN DEATHS (221.6 - 414.9)
pin("b045#0", "nr_3088", (0.5, 0.42, 1.2), camera="parallax")
pin("b046#0", "nr_2887", (0.5, 0.45, 1.15), power=[I(0.5), SH(0.5, k=10)])
CUTS("b047", [0, .3, 1])                                             # reveal: ten red eyes; the First's face
pin("b047#0", "nr_2358", (0.5, 0.45, 1.15), power=[IW(0.0), SH(0.0, k=12)])
pin("b047#1", "da_0001", (0.5, 0.45, 1.05), camera="slow_push_in", power=RAY(1.0, k=0.5))
pin("b048#0", "ns_0203", (0.58, 0.45, 1.3), power=[I(0.0), EO("ns_0203", 0.1, 1.3), SH(0.1, k=8)])
duo("b049#0", "side", ("nr_2894", (0.5, 0.42, 1.3), "DANZO", N), ("nr_3022", (0.5, 0.42, 1.3), None, N), react=0.45)
ONE("b050")
pin("b050#0", "ns_0207", (0.47, 0.42, 1.3), power=[IW(0.0), SH(0.0, k=16), EO("ns_0207", 0.1, 1.3)])
pin("b051#0", "nr_2901", (0.5, 0.45, 1.15), camera="slow_push_in")
ONE("b052")
pin("b052#0", "ns_0211", (0.62, 0.44, 1.45), power=[IW(0.0), SH(0.0, k=18), SP(0.0, dur=0.5)])
CUTS("b053", [0, wf("b053", 4), 1])                                  # fight: wind, vacuum blades, a vacuum sphere
pin("b053#0", "nr_2897", (0.5, 0.45, 1.15), power=SH(0.2, k=10))
pin("b053#1", "nr_2899", (0.5, 0.5, 1.1), power=[I(0.0), SH(0.0, k=14), SP(1.6, dur=0.6)])
grid(g("real", "b054", [0, .36]), g("g6", "b054", [.36, tickf("b054")]), g("real", "b054", [tickf("b054"), 1]))   # tick 3,520
pin("b054#0", "nr_2727", (0.5, 0.5, 1.05),
    power={"kind": "eyes", "auto": 8, "region": [0.05, 0.1, 0.95, 0.75], "r": 6, "stagger": 1.2, "t": 0.2, "glow": 0.8})
pin("b054#2", "ns_0205", (0.57, 0.38, 1.5), power=[EO("ns_0205", 0.0, 1.5), SG(0.1, ramp=0.25, glow=0.8), I(0.4, k=0.6)])
CUTS("b055", [0, .45, 1])                                            # fight: a Rasengan into Danzo's chest
pin("b055#0", "ns_0209", (0.6, 0.4, 1.2), power=[SP(0.0), I(0.3)])
pin("b055#1", "nr_2557", (0.5, 0.5, 1.2), power=[IW(0.2), SH(0.2, k=18), CH(0.3)])
ONE("b056")
pin("b056#0", "nr_1627", (0.6, 0.28, 2.1), camera="slow_pull_out", cam_amp=0.5)
pin("b057#0", "nr_2992", (0.52, 0.46, 1.3), camera="slow_push_in")
pin("b058#0", "nr_2238", (0.5, 0.5, 1.25), cam_amp=0.2,               # drop: the world flickers, colour drains
    power=[IZ(0.55, dur=0.2, k=0.6), DIM(0.1, 1.5, v1=0.45)])
CUTS("b059", [0, wf("b059", 14), 1])                                  # reveal: Danzo behind him, untouched ... one eye closed
pin("b059#0", "nr_2896", (0.4, 0.45, 1.4), power=[IZ(0.0, dur=0.15), SH(0.4, k=6)], camera="slow_push_in")
pin("b059#1", "nr_2358", (0.45, 0.4, 1.5), power=DIM(0.2, 0.3, v1=0.35))
duo("b060#0", "side", ("nr_2650", (0.5, 0.42, 1.45), "DANZO", N), ("nr_2342", (0.5, 0.45, 1.3), None), react=0.45)
pin("b061#0", "nr_0556", (0.5, 0.5, 1.1), power=[SP(0.0, dur=0.6), IW(frac("b061", 307.5) * 5.1), SH(frac("b061", 307.5) * 5.1, k=10)])
CUTS("b062", [0, wf("b062", 9), 1])                                  # reveal: this is Izanagi
pin("b062#0", "nr_2363", (0.5, 0.40, 1.35), grade=None, power=MEM(0.2, 1.4, 2.6))
pin("b062#1", "nr_2901", (0.45, 0.4, 1.4), power=[RAY(0.2, k=0.35), IZ(3.4), SH(3.6, k=6)])
pin("b063#0", "nr_2654", (0.5, 0.45, 1.3), power=DIM(0.15, 0.5, v1=0.4), camera="slow_push_in")   # the price
pin("b064#0", "nr_2359", (0.38, 0.62, 1.8), camera="slow_push_in", power=MEM(0.2))   # Kurama: Senju cells in his shoulder
duo("b065#0", "side", ("ns_0204", (0.55, 0.36, 1.3), "NARUTO", N), ("nr_3088", (0.55, 0.38, 1.6), "DANZO"), react=0.45)
JOIN("b066")
grid(g("real", "b067", [0, .45]), g("g4", "b067", [.45, 1]))        # "Eyes OPEN! All of you!" (second time)
pin("b067#0", "nr_2999", (0.5, 0.42, 1.3), power=[IW(0.0), SH(0.0, k=14)])
CUTS("b068", [0, .5, 1])                                             # the chakra keeps slipping past
pin("b068#0", "ns_0201", (0.58, 0.41, 1.9), power=EO("ns_0201", 0.4, 1.9), camera="slow_push_in")
pin("b068#1", "nr_2897", (0.45, 0.4, 1.5), power=[CH(0.2, k=8), SP(1.5, dur=0.5), CH(3.5, k=6)])
CUTS("b069", [0, wf("b069", 10), 1])                                 # death two: Fire Dragon; steps out of the smoke
pin("b069#0", "nr_2745", (0.5, 0.5, 1.1), power=[I(0.0), SH(0.0, k=14), CH(2.2)])
pin("b069#1", "nr_2362", (0.3, 0.45, 1.45), power=[IZ(0.0, dur=0.15), SH(0.3, k=6)])
duo("b070#0", "side", ("nr_2894", (0.5, 0.40, 1.6), "DANZO", N), ("nr_2463", (0.5, 0.42, 1.25), None), react=0.45)
CUTS("b071", [0, wf("b071", 10), 1])                                 # deaths three and four; two more eyes shut
pin("b071#0", "nr_2900", (0.45, 0.5, 1.2), power=[SP(0.0), SH(0.1, k=12), IZ(1.6)])
pin("b071#1", "nr_2557", (0.4, 0.5, 1.5), power=[I(0.0), SH(0.0, k=12), IZ(1.3), DIM(0.15, 2.4, v1=0.35)])
pin("b072#0", "nr_3022", (0.5, 0.42, 1.35), power=SH(0.6, k=10))
CUTS("b073", [0, .4, 1])                                             # fight: Baku (stand-in: smoke + clones sucked away)
pin("b073#0", "nr_1988", (0.5, 0.5, 1.15), power=[IW(0.0), SH(0.0, k=18)])
pin("b073#1", "nr_0349", (0.5, 0.5, 1.15), power=[SP(0.0, dur=0.9), SH(0.1, k=12)])
CUTS("b074", [0, .5, 1])
pin("b074#0", "ns_0212", (0.55, 0.46, 1.5), power=[I(0.0), SH(0.0, k=10)])
pin("b074#1", "nr_2533", (0.68, 0.5, 1.35), camera="slow_push_in")
CUTS("b075", [0, wf("b075", 7), 1])                                  # deaths five and six
pin("b075#0", "nr_2558", (0.55, 0.45, 1.2), power=[SP(0.0), I(0.4), IZ(1.9)])
pin("b075#1", "nr_0506", (0.5, 0.5, 1.15), power=[IW(0.0), SH(0.0, k=16), IZ(1.6)])
pin("b076#0", "nr_2358", (0.6, 0.5, 1.3), power=DIM(0.15, 0.5, v1=0.3), camera="slow_push_in")
duo("b077#0", "side", ("nr_2375", (0.5, 0.45, 1.15), "KURAMA"), ("ns_0213", (0.75, 0.30, 2.1), "NARUTO", N), react=0.45)
JOIN("b078")
pin("b079#0", "nr_2897", (0.5, 0.5, 1.1), power=SG(0.5, ramp=0.4, glow=0.4))

# ============================================================ CH3 HE COPIED IZANAGI (417.0 - 576.4)
pin("b080#0", "nr_2803", (0.5, 0.45, 1.25), camera="parallax")
pin("b081#0", "ns_0205", (0.55, 0.36, 1.35), power=EO("ns_0205", 0.4, 1.35))
grid(g("real", "b082", [0, wf("b082", 2)]), g("g9", "b082", [wf("b082", 2), wf("b082", 11)]), g("real", "b082", [wf("b082", 11), 1]))
pin("b082#0", "nr_2362", (0.28, 0.4, 1.9), power=[I(0.0), SH(0.0, k=10)])
pin("b082#2", "nr_2887", (0.45, 0.4, 1.5), power=[IZ(0.2), IZ(0.75), SH(0.9, k=8)])
pin("b083#0", "ns_0201", (0.585, 0.41, 2.4), camera="slow_push_in",    # reveal: this time the eye sees it
    power=[EO("ns_0201", 0.2, 2.4), RAY(0.8, at=[0.5836, 0.4065], k=0.5)])
pin("b084#0", "nr_2359", (0.42, 0.52, 2.2), camera="slow_push_in", power=CH(1.5, k=5))
pin("b085#0", "nr_2650", (0.5, 0.38, 1.8), power=[I(0.0), SH(0.0, k=12)])
CUTS("b086", [0, wf("b086", 8), 1])                                  # death nine
pin("b086#0", "ns_0209", (0.66, 0.34, 1.6), power=[SP(0.0), I(0.6)])
pin("b086#1", "nr_0506", (0.45, 0.45, 1.5), power=[IW(0.2), SH(0.2, k=18), IZ(1.6)])
duo("b087#0", "side", ("ns_0207", (0.47, 0.40, 1.6), "NARUTO"), ("nr_2899", (0.5, 0.4, 1.25), "DANZO", N), react=0.45, power=[I(0.0), SH(0.0, k=10)])
JOIN("b088")
CUTS("b089", [0, wf("b089", 10), 1])                                 # death ten: throws himself onto the Rasengan
pin("b089#0", "nr_2557", (0.45, 0.45, 1.5), power=[IW(1.9), SH(1.9, k=16)])
pin("b089#1", "nr_2358", (0.5, 0.45, 1.1), power=[IZ(0.4, k=1.2), DIM(0.1, 0.8, v1=0.35)])
CUTS("b090", [0, wf("b090", 5), tickf("b090"), 1])                   # slam + tick 3,600: the eye drinks it in
pin("b090#0", "ns_0202", (0.56, 0.38, 1.6), power=[IW(0.0), SH(0.0, k=18), EO("ns_0202", 0.05, 1.6)])
pin("b090#1", "nr_2896", (0.55, 0.5, 1.2), power=[IZ(0.8), SP(1.4, dur=0.6)])
pin("b090#2", "ns_0203", (0.58, 0.46, 1.6), power=[EO("ns_0203", 0.0, 1.6), SG(0.1, ramp=0.25, glow=0.8), I(0.4, k=0.6)])
duo("b091#0", "side", ("nr_2680", (0.5, 0.40, 1.3), "DANZO"), ("nr_2992", (0.5, 0.46, 1.35), None, N), react=0.45)
CUTS("b092", [0, wf("b092", 4), 1])                                  # turn: his arm splits open, branches burst
pin("b092#0", "nr_2898", (0.65, 0.4, 1.3), power=[IW(0.0), SH(0.0, k=18)])
pin("b092#1", "nr_0740", (0.5, 0.55, 1.25), power=[SP(0.0), SH(0.2, k=12)])
pin("b093#0", "nr_2894", (0.55, 0.45, 1.0), power=CH(0.5, k=6), camera="slow_push_in")
pin("b094#0", "ns_0211", (0.6, 0.42, 1.25), power=[I(0.0), SH(0.0, k=10), SP(0.2, dur=0.5)])
pin("b095#0", "nr_2683", (0.5, 0.55, 1.6), power=[SH(0.2, k=6), CH(3.0, k=6)])   # SCENE stand-in: the grip
pin("b096#0", "nr_3088", (0.48, 0.40, 1.3), cam_amp=0.2)               # drop: "I gave the order he couldn't"
pin("b097#0", "ns_0207", (0.47, 0.42, 1.4), power=SH(1.8, k=8))
pin("b098#0", "nr_0604", (0.55, 0.55, 1.3), grade=None, camera="slow_pull_out", power=RAY(1.0, k=0.35))
duo("b099#0", "side", ("nr_2665", (0.5, 0.42, 1.2), "KAKASHI", N), ("nr_2474", (0.5, 0.40, 1.3), None), react=0.45)
JOIN("b100")
pin("b101#0", "nr_3034", (0.5, 0.42, 1.2), camera="slow_push_in")
CUTS("b102", [0, .45, 1])                                            # the bandage, Shisui's right eye, the jar
pin("b102#0", "nr_2654", (0.55, 0.42, 1.7), camera="slow_push_in")
pin("b102#1", "nr_1063", (0.5, 0.5, 1.4), power=RAY(0.4, k=0.4))
duo("b103#0", "side", ("nr_1590", (0.5, 0.45, 1.25), "SAKURA", N), ("ns_0213", (0.75, 0.28, 2.2), None, N), react=0.4)
duo("b104#0", "side", ("nr_1803", (0.5, 0.40, 1.2), "KAKASHI", N), ("nr_2363", (0.5, 0.45, 1.15), None), react=0.45, power=MEM(1.0))
pin("b105#0", "ns_0204", (0.56, 0.33, 1.6), camera="slow_push_in")
duo("b106#0", "side", ("nr_1189", (0.5, 0.45, 1.1), "KURAMA"), ("ns_0212", (0.53, 0.46, 1.7), "NARUTO", N), react=0.45)
JOIN("b107")
pin("b108#0", "nr_0598", (0.5, 0.42, 1.4), camera="slow_push_in", power=[RAY(0.6, k=0.4), SG(4.0, ramp=0.4, glow=0.5)])
pin("b109#0", "nr_2557", (0.55, 0.55, 1.3))
pin("b110#0", "nr_2382", (0.5, 0.45, 1.1), camera="slow_push_in")

# ============================================================ CH4 HE DIED ON PURPOSE (578.5 - 1030.3)
pin("b111#0", "nr_0090", (0.5, 0.45, 1.15), camera="slow_push_in")   # two in the morning, Tsunade's office
pin("b112#0", "nr_2433", (0.5, 0.42, 1.4), camera="slow_push_in")
ONE("b113")
duo("b113#0", "side", ("nr_2236", (0.5, 0.5, 1.1), "KURAMA"), ("nr_1749", (0.45, 0.45, 1.5), "NARUTO", L_), react=0.45)
JOIN("b114")
ONE("b115")
pin("b115#0", "nr_2418", (0.5, 0.42, 1.2), power=[I(0.0), SH(0.0, k=12)])
CUTS("b116", [0, .5, 1])                                             # reveal: it will not go blind once
pin("b116#0", "nr_3025", (0.5, 0.5, 1.1), camera="slow_push_in")
pin("b116#1", "nr_2379", (0.5, 0.40, 1.9), power=RAY(0.5, k=0.4))
pin("b117#0", "nr_2378", (0.45, 0.45, 1.4), camera="slow_pull_out")
pin("b118#0", "ns_0201", (0.57, 0.40, 1.25), cam_amp=0.15)             # drop: "A thousand."
grid(g("real", "b119", [0, wf("b119", 11)]), g("g9", "b119", [wf("b119", 11), wf("b119", 14)]),
     g("real", "b119", [wf("b119", 14), tickf("b119")]), g("real", "b119", [tickf("b119"), 1]))   # slam + the flip
pin("b119#0", "nr_3013", (0.5, 0.45, 1.25), power=[IW(0.0), SH(0.0, k=18), DIM(0.1, 2.0, v1=0.35)])
pin("b119#2", "ns_0209", (0.66, 0.32, 1.7), power=[SG(0.0, ramp=0.4, glow=0.5)])
pin("b119#3", "ns_0204", (0.56, 0.32, 1.6), power=[EO("ns_0204", 0.0, 1.6), SG(0.1, ramp=0.25, glow=0.9), IW(0.4)])
duo("b120#0", "side", ("ns_0202", (0.56, 0.40, 1.35), "NARUTO", L_), ("nr_1485", (0.5, 0.40, 1.2), "JIRAIYA", L_), react=0.5, power=SG(0.5, ramp=0.4, glow=0.4))
JOIN("b121")
duo("b122#0", "side", ("nr_1338", (0.5, 0.40, 1.4), "KAKASHI", L_), ("nr_2731", (0.82, 0.22, 2.0), None, L_), react=0.45)
grid(g("g2", "b123", [0, .5]), g("real", "b123", [.5, 1]))          # "my clones can do the dying for me"
pin("b123#1", "nr_2683", (0.5, 0.45, 1.1))
pin("b124#0", "nr_2685", (0.55, 0.55, 1.3), power=[I(frac("b124", 643.0) * 6.3), SH(frac("b124", 643.0) * 6.3, k=6)], camera="slow_push_in")
pin("b125#0", "nr_3018", (0.5, 0.45, 1.1), camera="slow_push_in")
ONE("b127")
pin("b126#0", "ns_0203", (0.58, 0.45, 1.8), power=[EO("ns_0203", 0.2, 1.8), RAY(1.0, k=0.3)], camera="slow_push_in")   # reveal
pin("b127#0", "nr_2424", (0.5, 0.42, 1.45), power=[I(0.0), SH(0.0, k=14)])
pin("b128#0", "nr_2712", (0.5, 0.40, 1.15))
CUTS("b129", [0, wf("b129", 6), 1])                                  # slam + reveal: the tree over the Uchiha district
pin("b129#0", "nr_2238", (0.45, 0.55, 1.4), power=[IW(0.0), SH(0.0, k=20)])
pin("b129#1", "nr_0604", (0.5, 0.42, 1.15), grade=None, camera="slow_pull_out", power=RAY(0.8, k=0.35))
pin("b130#0", "nr_2433", (0.5, 0.40, 1.7), grade=N, camera="slow_push_in")
pin("b131#0", "nr_0368", (0.72, 0.62, 1.8), power=[SH(0.3, k=8), SH(4.0, k=10)])   # coming for the houses
CUTS("b132", [0, wf("b132", 4), 1])                                  # fight: roots split the street; a branch through the roof
pin("b132#0", "sc_0201", power=[I(0.0), SH(0.0, k=14)])
pin("b132#1", "nr_0506", (0.5, 0.5, 1.2), power=[IW(1.6), SH(1.6, k=16), SP(1.3)])
duo("b133#0", "side", ("ns_0211", (0.62, 0.42, 1.35), "NARUTO"), ("nr_2669", (0.5, 0.42, 1.2), "SAKURA", N), react=0.5,
    power=[IW(0.0), SH(0.0, k=14)])
JOIN("b134")
pin("b135#0", "nr_0556", (0.45, 0.45, 1.4), power=[IW(0.0), SH(0.0, k=8)], camera="slow_pull_out")   # substitution
CUTS("b136", [0, wf("b136", 12), 1])                                 # turn: the branch goes through his chest (stand-in)
pin("b136#0", "nr_3035", (0.5, 0.5, 1.3), power=[IW(0.0), SH(0.0, k=22), CH(0.1, k=10)])
pin("b136#1", "nr_2474", (0.5, 0.42, 1.5), power=SH(0.0, k=6))
pin("b137#0", "nr_2918", (0.5, 0.38, 1.5), camera="slow_push_in")
pin("b138#0", "nr_2677", (0.5, 0.5, 1.1), cam_amp=0.2,               # drop: grey and silent; two seconds fold back
    power=[DIM(0.2, 0.0, v1=0.45), IZ(3.3, dur=0.2, k=1.3)])
CUTS("b139", [0, wf("b139", 8), 1])                                  # reveal: standing in the doorway, three steps back
pin("b139#0", "ns_0203", (0.58, 0.46, 1.4), power=[IZ(0.0, dur=0.12), EO("ns_0203", 0.25, 1.4)], camera="slow_push_in")
pin("b139#1", "nr_1988", (0.5, 0.5, 1.25), power=RAY(0.3, k=0.3))
duo("b140#0", "side", ("nr_2649", (0.5, 0.45, 1.6), "SAKURA", N), ("ns_0202", (0.56, 0.40, 1.5), None, N), react=0.4)
pin("b141#0", "nr_2860", (0.5, 0.45, 1.4))
duo("b142#0", "side", ("nr_0574", (0.48, 0.42, 1.45), "JIRAIYA", N), ("nr_1183", (0.5, 0.42, 1.6), "NARUTO", N), react=0.45)
JOIN("b143")
pin("b144#0", "nr_2418", (0.5, 0.45, 1.4), power=[I(0.0), SH(0.0, k=12)])
pin("b145#0", "ns_0207", (0.47, 0.42, 1.5), grade=L_, camera="slow_push_in",   # the lamp; one shade darker
    power=[EO("ns_0207", 0.3, 1.5), DIM(0.1, 2.5, v1=0.3)])
pin("b146#0", "nr_2424", (0.45, 0.5, 1.35), grade=L_)
CUTS("b147", [0, tickf("b147"), 1])                                  # tick 999: a baker's little girl
pin("b147#0", "nr_2802", (0.3, 0.5, 1.6), camera="slow_push_in")
pin("b147#1", "ns_0212", (0.54, 0.46, 1.4), power=[EO("ns_0212", 0.0, 1.4), SG(0.1, ramp=0.25, glow=0.7), I(0.3, k=0.6)])
CUTS("b148", [0, .5, 1])                                             # fight: all night the roots crawl
pin("b148#0", "nr_0740", (0.4, 0.5, 1.3), power=[SH(0.0, k=12), SP(0.2, dur=0.6)])
pin("b148#1", "nr_2024", (0.5, 0.5, 1.15), power=SH(0.3, k=8))
pin("b149#0", "nr_3022", (0.5, 0.42, 1.25), power=[I(0.0), SH(0.0, k=10), I(3.5, k=0.6)])
CUTS("b150", [0, wf("b150", 8), wf("b150", 20), 1])                  # 998, 997: each one an Izanagi
pin("b150#0", "nr_0368", (0.4, 0.6, 1.3), power=[I(0.6), SH(0.6, k=14)])
pin("b150#1", "nr_2726", (0.5, 0.5, 1.4), power=[IZ(0.1), SP(0.3), SH(1.6, k=10)])
pin("b150#2", "ns_0213", (0.77, 0.30, 2.2), power=[IZ(0.05), EO("ns_0213", 0.3, 1.7)])
grid(g("g6", "b151", [0, .5]), g("real", "b151", [.5, 1]))          # every swap is a race
pin("b151#1", "ns_0204", (0.56, 0.34, 1.9), power=[EO("ns_0204", 0.1, 1.9), CH(0.6, k=6)])
pin("b152#0", "nr_0518", (0.5, 0.45, 1.2), camera="slow_push_in")   # Jiraiya marks the bark
pin("b153#0", "nr_2375", (0.5, 0.5, 1.35), camera="slow_push_in")
ONE("b154")
pin("b154#0", "ns_0207", (0.46, 0.43, 1.25), power=[IW(0.0), SH(0.0, k=14), IZ(1.9)])
pin("b155#0", "nr_2474", (0.45, 0.45, 1.5), power=[SP(0.0, dur=0.6), DIM(0.1, 4.0, v1=0.25)])
pin("b156#0", "nr_2649", (0.5, 0.40, 1.25), camera="slow_push_in")
pin("b157#0", "nr_2794", (0.5, 0.40, 1.4), power=DIM(0.15, 0.0, v1=0.3))
CUTS("b158", [0, wf("b158", 13), 1])                                # roots through Ichiraku; 996, 995, 994
pin("b158#0", "nr_0718", (0.5, 0.5, 1.15), power=[I(0.5), SH(0.5, k=14)], camera="slow_push_in")
pin("b158#1", "sc_0201", scene_camera={"move": "pull_out", "amp": 1.0}, power=[IZ(0.1), IZ(1.0), IZ(1.9), SH(0.2, k=8)])
pin("b159#0", "nr_2960", (0.5, 0.5, 1.15))
pin("b160#0", "nr_3022", (0.45, 0.45, 1.6), power=[I(0.4), SH(0.4, k=12)])
pin("b161#0", "nr_2647", (0.5, 0.40, 1.9))
pin("b162#0", "nr_2854", (0.75, 0.45, 2.0), grade=N, camera="slow_push_in")
pin("b163#0", "nr_2669", (0.5, 0.45, 1.4), power=SH(0.3, k=8))
pin("b164#0", "nr_1063", (0.5, 0.5, 1.15), camera="slow_push_in")
duo("b165#0", "side", ("nr_2649", (0.5, 0.42, 1.2), "SAKURA", N), ("nr_2860", (0.5, 0.42, 1.3), None, N), react=0.4)
JOIN("b166")
duo("b167#0", "side", ("ns_0212", (0.54, 0.44, 1.45), "NARUTO", N), ("nr_1735", (0.85, 0.35, 1.8), None, N), react=0.45)
JOIN("b168")
pin("b169#0", "nr_2533", (0.7, 0.45, 1.5))
JOIN("b170")
duo("b171#0", "side", ("nr_1590", (0.5, 0.45, 1.4), "SAKURA", N), ("nr_1183", (0.5, 0.40, 1.9), None, N), react=0.4)
pin("b172#0", "nr_2238", (0.5, 0.5, 1.05), camera="slow_pull_out")
pin("b173#0", "nr_2712", (0.5, 0.42, 1.25))
duo("b174#0", "side", ("nr_0376", (0.5, 0.42, 1.3), "KAKASHI", N), ("nr_2682", (0.22, 0.55, 1.8), "NARUTO", N), react=0.45)
JOIN("b175")
pin("b176#0", "nr_0168", (0.5, 0.5, 1.3), grade=None, power=MEM(0.2, 1.5))
pin("b177#0", "nr_2665", (0.5, 0.40, 1.6))
JOIN("b178")
duo("b179#0", "side", ("ns_0210", (0.3, 0.52, 2.2), "NARUTO", N), ("nr_2918", (0.5, 0.40, 1.4), None), react=0.4, power=DIM(0.12, 0.3, v1=0.3))
pin("b180#0", "nr_1803", (0.5, 0.40, 1.5))
duo("b181#0", "side", ("ns_0202", (0.56, 0.40, 1.3), "NARUTO", N), ("nr_0719", (0.47, 0.22, 1.4), None, N), react=0.4)
pin("b182#0", "nr_2854", (0.4, 0.42, 1.5))
pin("b183#0", "nr_2203", (0.5, 0.5, 1.2), power=[SP(0.0, dur=0.5), RAY(2.0, k=0.35)])   # the Third at a run
CUTS("b184", [0, wf("b184", 7), 1])                                  # fight: the wood's last grab at sunrise
pin("b184#0", "nr_1870", (0.5, 0.5, 1.15), power=[RAY(0.0, k=0.5), SH(0.8, k=10)])
pin("b184#1", "nr_0368", (0.6, 0.5, 1.4), power=[IW(0.0), SH(0.0, k=18), SP(0.2)])
CUTS("b185", [0, wf("b185", 8), wf("b185", 15), 1])                  # turn: four swaps, four roots, the last unseen
pin("b185#0", "nr_2726", (0.45, 0.5, 1.15), power=[SP(0.0), IZ(1.3)])
pin("b185#1", "nr_2683", (0.45, 0.5, 1.4), power=[IZ(0.2), IZ(0.9), IZ(1.5), SH(0.2, k=12)])
pin("b185#2", "ns_0209", (0.64, 0.33, 1.5), power=[IZ(0.6), EO("ns_0209", 0.9, 1.5), SH(0.6, k=14)])
pin("b186#0", "nr_2557", (0.5, 0.45, 1.15), camera="slow_push_in")
pin("b187#0", "nr_2236", (0.5, 0.45, 1.3), camera="slow_push_in")
CUTS("b188", [0, .45, tickf("b188"), 1])                             # tick 990: the wood stops; ten lines in the bark
pin("b188#0", "ns_0205", (0.57, 0.37, 1.9), power=[DIM(0.15, 0.2, v1=0.35)], camera="slow_push_in")
pin("b188#1", "nr_0740", (0.55, 0.45, 1.6), camera="slow_pull_out")
pin("b188#2", "ns_0213", (0.77, 0.29, 2.35), power=[SG(0.1, ramp=0.25, glow=0.7), I(0.3, k=0.6), DIM(0.15, 0.4)])
CUTS("b189", [0, .5, 1])                                             # reveal: Chiriku; Asuma took his team at first light
pin("b189#0", "nr_0702", (0.5, 0.40, 1.4), power=[I(0.0, k=0.6), SH(0.0, k=6)], camera="slow_push_in")
pin("b189#1", "nr_2688", (0.5, 0.5, 1.15), power=RAY(0.4, k=0.3))
pin("b190#0", "nr_2342", (0.5, 0.46, 1.4), power=[I(0.0), SH(0.0, k=8)])
pin("b191#0", "nr_0719", (0.45, 0.18, 1.6))
duo("b192#0", "side", ("nr_0855", (0.5, 0.42, 1.3), "HIRUZEN"), ("nr_2964", (0.5, 0.42, 1.4), None), react=0.45)
CUTS("b193", [0, .45, 1])                                            # two men who can't be killed
pin("b193#0", "nr_2692", (0.5, 0.45, 1.15))
pin("b193#1", "nr_2977", (0.5, 0.5, 1.0), power=CH(1.5, k=5), camera="slow_push_in")
pin("b194#0", "ns_0211", (0.62, 0.42, 1.3), grade=None, power=[IW(0.0), SH(0.0, k=16), EO("ns_0211", 0.1, 1.3)])
duo("b195#0", "side", ("nr_1054", (0.75, 0.42, 1.6), "HIRUZEN"), ("nr_2665", (0.55, 0.45, 1.25), "KAKASHI"), react=0.5)
JOIN("b196")
ONE("b197")
pin("b197#0", "nr_2666", (0.5, 0.45, 1.15))
pin("b198#0", "nr_0610", (0.5, 0.5, 1.1), camera="slow_push_in")
pin("b199#0", "nr_1189", (0.5, 0.42, 1.4), camera="slow_push_in")
pin("b200#0", "ns_0201", (0.58, 0.41, 1.5), camera="slow_push_in", power=[DIM(0.12, 0.5, v1=0.3), EO("ns_0201", 5.2, 1.5)])
