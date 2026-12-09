# Picture plan, naruto-1000y-p4-s2 (exec'd by gen.py).  pin(key, asset, (cx, cy, zoom) = window CENTRE in source fractions, grade, power=...)
# duo(key, variant, (asset, (cx, cy, z), SPEAKER, grade), ...) ;  grid(g(kind, beats, [f0, f1])) ;  cn(beat=n) (0 = shares the previous shot)
# Look: the dream (clones with the imagined parents) is warm daylight / golden, no grade; the real world is red-moonlit night
# (grade night + red_glow); Kurama's seal space is its own look.  Memories the script names use `memory`.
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


def cuts(b, fr):
    grid(*[g("real", b, [fr[i], fr[i + 1]]) for i in range(len(fr) - 1)])


N = "night"
IMP = {"kind": "impact", "t": 0.0}
IMPW = {"kind": "impact", "t": 0.0, "hue": "white", "flash": 4}
def I(t=0.0, **kw): return dict(IMP, t=t, **kw)
def IW(t=0.0, **kw): return dict(IMPW, t=t, **kw)
def MEM(*t, **kw): return dict({"kind": "memory", "times": list(t) or [0.1]}, **kw)
def SG(t=0.0, **kw): return dict({"kind": "surge", "tone": "gold", "t": t}, **kw)
def SB(t=0.0, **kw): return dict({"kind": "surge", "tone": "blue", "t": t}, **kw)
def SH(t=0.0, **kw): return dict({"kind": "shake", "t": t}, **kw)
def SP(t=0.0, **kw): return dict({"kind": "speed_burst", "t": t}, **kw)
def CH(t=0.0, **kw): return dict({"kind": "chroma", "t": t}, **kw)
def RAY(t=0.2, **kw): return dict({"kind": "ray_sweep", "t": t}, **kw)
def SEAL(col="gold", **kw): return dict({"kind": "seal", "color": col}, **kw)
def TK(t=0.1): return [SG(t, ramp=0.25, glow=0.8), I(t + 0.4, k=0.6)]     # the counter tick treatment
RG = {"vfx": ["red_glow"]}                     # red moonlight (the real world)
D = {"grade": None}                            # frames that are already night / golden: no extra grade
NR = dict(grade=N, **RG)                       # real world, graded
DR = dict(D, **RG)                             # real world, already dark / golden source
HOLD = {"cam_amp": 0.3}                        # music drop: held, near-still

W_["extra_who"] = sorted(set(W_.get("extra_who", [])) | {"madara", "hagoromo", "zetsu", "villagers", "naruto_clones", "rin", "fukasaku"})
W_["speaker_who"].update({"SAKURA": ["sakura"], "SASUKE": ["sasuke"], "KAKASHI": ["kakashi"], "KURAMA": ["kurama"],
                          "CLONE": ["naruto_clones", "naruto"], "NARUTO": ["naruto", "naruto_clones"]})
W_["mention"].pop("pain", None)                # no Pain in this segment
W_["mention"].update({"madara": r"\bmadara\b", "hagoromo": r"\bhagoromo\b"})
W_["beats"] = {"b008..b012": {"time": "night"}, "b049..b051": {"time": "night"}, "b079..b081": {"time": "night"},
               "b083": {"time": "night"}, "b085..b086": {"time": "night"}, "b108..b116": {"time": "night"},
               "b138": {"time": "night"}, "b153..b163": {"time": "night"}, "b192..b195": {"time": "night"},
               "b210..b213": {"time": "night"}}

# ============================================================ V  HE FINALLY HAS A HOME (0 - 242): the dream home, golden; red night outside
# b001 follows the opening chapter card: equal cuts via cut_n (gen.py), not grid_plan (mapper._beat_spans starts beat 1 at 0.0 s, under the card)
pin("b001#0", "nr_2224", (0.5, 0.5, 1.05), power=RAY(0.2, k=0.45))
pin("b001#1", "nr_0711", (0.5, 0.45, 1.1), power=SG(0.3, ramp=0.5, glow=0.5))
pin("b002#0", "nr_2794", (0.5, 0.42, 1.25), power=SG(0.4, ramp=0.5, glow=0.3))
pin("b003#0", "nr_1515", (0.5, 0.42, 1.1), power=RAY(0.3, k=0.45))
pin("b004#0", "nr_0714", (0.62, 0.4, 1.3))
pin("b005#0", "nr_0597", (0.5, 0.45, 1.1), power=SG(0.3, ramp=0.5, glow=0.4))   # kept: nr_0637 shows Kushina pregnant (b053 and b197 use it on purpose)
pin("b006#0", "nr_1182", (0.5, 0.5, 1.0))   # zoom 1.0: Minato's mouth clears the caption band
pin("b007#0", "nr_2854", (0.7, 0.55, 2.3), power=SG(0.2, ramp=0.4, glow=0.5))   # fix H3: warm smiling teen face (Kakashi cropped out)
pin("b008#0", "nr_3116", (0.5, 0.5, 1.05), **NR, power=SB(0.3, ramp=0.4, glow=0.4))
pin("b009#0", "nr_1029", (0.42, 0.565, 1.15), **NR)   # fix H1: one whole Sakura face, dark (no war-flak close-up exists in the vault)
pin("b010#0", "nr_3010", (0.5, 0.5, 1.1), **NR)
cuts("b011", [0, .45, tickf("b011"), 1])
pin("b011#0", "sc_0302", **DR, power=CH(0.1, k=5))
pin("b011#1", "nr_0349", (0.5, 0.5, 1.1), **NR, power=[SP(0.0), I(0.3, k=0.6)])
pin("b011#2", "nr_2527", (0.5, 0.45, 1.15), **DR, power=TK())
duo("b012#0", "inset", ("nr_2529", (0.6, 0.615, 1.3), "NARUTO", N), ("nr_1430", (0.5, 0.4, 1.3), None), react=0.5)   # fix M1: face left of the inset, mouth up
pin("b013#0", "nr_0718", (0.5, 0.5, 1.12))
pin("b014#0", "nr_1009", (0.55, 0.45, 1.15), power=[IW(0.0), SH(0.0, k=12)])
pin("b015#0", "sc_0123", (0.5, 0.42, 1.1))
pin("b016#0", "nr_0681", (0.5, 0.45, 1.1))
pin("b017#0", "nr_0823", (0.5, 0.6, 1.1))   # fix M1: mouth and chin above the caption band
pin("b018#0", "nr_3014", (0.5, 0.5, 1.05), power=SP(0.1))
pin("b019#0", "nr_0635", (0.5, 0.5, 1.1))
pin("b020#0", "nr_1159", (0.5, 0.42, 1.0), power=SH(0.1, k=8))
pin("b021#0", "nr_3022", (0.5, 0.42, 1.15), power=[IW(0.0), SH(0.0, k=12)])
pin("b022#0", "nr_1923", (0.5, 0.5, 1.1), **DR, power=CH(0.1, k=5))
pin("b023#0", "nr_0749", (0.5, 0.67, 1.5))   # fix M1
cuts("b024", [0, .5, 1])
pin("b024#0", "nr_0892", (0.5, 0.55, 1.2), power=MEM(0.1))
pin("b024#1", "nr_0813", (0.5, 0.42, 1.1), power=SG(0.3, ramp=0.5, glow=0.4))
pin("b025#0", "nr_2534", (0.5, 0.42, 1.2))
pin("b026#0", "nr_2803", (0.5, 0.55, 1.1))
pin("b027#0", "nr_2726", (0.5, 0.5, 1.05), power=[IW(0.0), SP(0.1)])
pin("b028#0", "nr_0639", (0.3, 0.42, 1.3))
pin("b029#0", "nr_0921", (0.5, 0.45, 1.1), power=MEM(0.1))
pin("b030#0", "nr_0792", (0.5, 0.5, 1.15))
pin("b031#0", "nr_2999", (0.35, 0.5, 1.35))
cuts("b032", [0, .35, .7, 1])
pin("b032#0", "nr_0685", (0.45, 0.45, 1.2), power=SP(0.0))
pin("b032#1", "nr_2539", (0.5, 0.5, 1.1), power=[I(0.0), SH(0.0, k=14)])
pin("b032#2", "nr_2485", (0.5, 0.5, 1.1), power=[SP(0.0), SH(0.1, k=10)])
pin("b033#0", "nr_2543", (0.5, 0.45, 1.1), power=SH(0.0, k=12))
pin("b034#0", "nr_0797", (0.6, 0.35, 1.4))
pin("b035#0", "nr_2727", (0.5, 0.5, 1.05))
pin("b036#0", "nr_2525", (0.5, 0.45, 1.1), power=SP(0.2))
pin("b037#0", "nr_2224", (0.45, 0.45, 1.25))
pin("b038#0", "nr_0714", (0.55, 0.3, 1.1), power=SH(0.1, k=8))   # fix M1: nr_1515's chin cannot clear the band; Kushina calls from the kitchen
pin("b039#0", "nr_2803", (0.55, 0.5, 1.2))   # fix L5: the clone in the field (was Mount Myoboku)
pin("b040#0", "nr_1159", (0.52, 0.52, 1.08))   # fix M4: young Kushina as he asks what she was like at his age
pin("b041#0", "nr_0783", (0.5, 0.45, 1.1), power=MEM(0.1))
duo("b042#0", "side", ("nr_1515", (0.5, 0.5, 1.25), None), ("nr_2854", (0.64, 0.53, 1.6), None), react=0.45)   # fix M5: nr_0813 5->4; his knowing smile
pin("b043#0", "nr_0667", (0.5, 0.45, 1.15), power=MEM(0.1))
pin("b044#0", "nr_1182", (0.45, 0.35, 1.45))
pin("b045#0", "nr_0711", (0.55, 0.3, 1.9))
pin("b046#0", "nr_1009", (0.72, 0.35, 1.6), power=SH(0.1, k=10))
duo("b047#0", "side", ("nr_1749", (0.5, 0.55, 1.2), "CLONE"), ("nr_0823", (0.5, 0.6, 1.3), None), react=0.5)   # fix H3
pin("b048#0", "nr_0903", (0.5, 0.5, 1.05), power=SG(0.4, ramp=0.5, glow=0.3))
grid(g("real", "b049", [0, .4]), g("g9", "b049", [.4, tickf("b049")]), g("real", "b049", [tickf("b049"), 1]))
pin("b049#0", "nr_0598", (0.5, 0.45, 1.1), power=CH(0.1, k=5))
pin("b049#2", "nr_3023", (0.5, 0.4, 1.2), **NR, power=TK())
pin("b050#0", "nr_2992", (0.5, 0.42, 1.2), **NR)
duo("b051#0", "side", ("nr_2378", (0.5, 0.45, 1.15), "KURAMA"), ("nr_2528", (0.5, 0.5, 1.3), None, N), react=0.45)   # fix M5: nr_2534 5->3
pin("b052#0", "nr_2380", (0.5, 0.45, 1.05))
pin("b053#0", "nr_0637", (0.5, 0.45, 1.1), power=SG(0.4, ramp=0.6, glow=0.3))
pin("b054#0", "nr_0667", (0.45, 0.4, 1.4), power=MEM(0.1))   # fix M5: the familiar tale (nr_1515 5->3)
pin("b055#0", "nr_3034", (0.5, 0.6, 1.2))   # fix L6: mouth above the band

# ============================================================ VI  THE MOVE HE KEEPS GETTING WRONG (242 - 538): dream drills by day
pin("b056#0", "nr_0685", (0.5, 0.42, 1.4))
pin("b057#0", "nr_2999", (0.5, 0.45, 1.1), power=[I(0.0), SH(0.0, k=12)])
pin("b058#0", "nr_3133", (0.5, 0.5, 1.05), power=[I(0.2), SH(0.2, k=12)])
pin("b059#0", "nr_2463", (0.45, 0.66, 1.2))   # fix L6
cuts("b060", [0, .5, 1])
pin("b060#0", "nr_1250", (0.5, 0.5, 1.1), power=MEM(0.1))
pin("b060#1", "nr_3121", (0.5, 0.5, 1.05), power=MEM(0.1))
duo("b061#0", "side", ("nr_0925", (0.45, 0.45, 1.15), "SASUKE"), ("nr_2506", (0.34, 0.42, 1.05), None), react=0.45)   # fix M2: his war-era eye in use (the one Rinnegan frame, nr_1250, is 2 shots before: lock)
pin("b062#0", "nr_0669", (0.2, 0.4, 2.0))
cuts("b063", [0, .5, 1])
pin("b063#0", "nr_2405", (0.5, 0.45, 1.1), power=CH(0.1, k=5))
pin("b063#1", "nr_3155", (0.5, 0.45, 1.05), power=MEM(0.1))
pin("b064#0", "nr_2684", (0.5, 0.45, 1.05), power=[IW(0.0), SH(0.0, k=10)])
pin("b065#0", "nr_2533", (0.6, 0.4, 1.2))
pin("b066#0", "nr_2514", (0.5, 0.55, 1.1))
pin("b067#0", "nr_2513", (0.5, 0.6, 1.3), power=I(1.6, k=0.6))   # fix L6
duo("b068#0", "side", ("nr_0749", (0.5, 0.42, 1.3), "MINATO"), ("nr_2534", (0.5, 0.42, 1.3), None), react=0.5)
pin("b069#0", "nr_0639", (0.3, 0.3, 1.6))
pin("b070#0", "nr_2342", (0.5, 0.42, 1.15), power=SH(0.0, k=10))
pin("b071#0", "nr_0349", (0.5, 0.5, 1.25), power=[IW(0.0), SH(0.0, k=12)])
pin("b072#0", "nr_2731", (0.8, 0.35, 1.9), power=I(0.0, k=0.7))
pin("b073#0", "nr_0797", (0.57, 0.3, 1.8))   # fix M1: the hat brim hid nr_0696's face
pin("b074#0", "nr_2682", (0.45, 0.5, 1.15))
pin("b075#0", "nr_2506", (0.5, 0.45, 1.1))
pin("b076#0", "nr_2683", (0.5, 0.45, 1.05), power=I(0.0, k=0.7))
cuts("b077", [0, .33, .66, 1])
pin("b077#0", "nr_1082", (0.5, 0.5, 1.1), power=SP(0.0))   # fix L3: nr_0638 is child Kakashi
pin("b077#1", "nr_0706", (0.6, 0.5, 1.3), power=SP(0.0))
pin("b077#2", "nr_2909", (0.5, 0.5, 1.05), power=[IW(0.0), SH(0.0, k=14)])
pin("b078#0", "nr_3028", (0.5, 0.45, 1.05))
grid(g("g6", "b079", [0, tickf("b079")]), g("real", "b079", [tickf("b079"), 1]))
pin("b079#1", "nr_0654", (0.72, 0.45, 1.6), **DR, power=TK())
pin("b080#0", "nr_3025", (0.5, 0.45, 1.05))
pin("b081#0", "nr_3023", (0.47, 0.52, 1.3), **NR, power=[IW(0.0), SH(0.0, k=10)])   # fix H2: a real-world night face (was blown-out white)
pin("b082#0", "nr_2381", (0.5, 0.5, 1.05))
duo("b083#0", "inset", ("nr_2314", (0.5, 0.45, 1.1), None, N), ("nr_1250", (0.55, 0.45, 1.4), None, N), react=0.5)
pin("b084#0", "nr_2912", (0.5, 0.45, 1.05))
pin("b085#0", "nr_0445", (0.5, 0.5, 1.1), power=SEAL("gold"))
pin("b086#0", "nr_1421", (0.5, 0.45, 1.15), **NR)   # fix L4: no kana sign
pin("b087#0", "nr_2517", (0.5, 0.5, 1.05))
pin("b088#0", "nr_2485", (0.5, 0.45, 1.3), power=[SP(0.0), I(0.2, k=0.6)])
pin("b089#0", "nr_2286", (0.5, 0.45, 1.1))
pin("b090#0", "nr_2658", (0.5, 0.5, 1.05))
pin("b091#0", "nr_1183", (0.5, 0.38, 1.4))
pin("b092#0", "nr_0634", (0.5, 0.45, 1.05))
pin("b093#0", "nr_0983", (0.5, 0.4, 1.15), power=SG(0.2, ramp=0.4, glow=0.5))
pin("b094#0", "nr_2467", (0.5, 0.45, 1.05), power=[IW(0.0), SH(0.0, k=10)])
cuts("b095", [0, .35, .7, 1])
pin("b095#0", "nr_3133", (0.4, 0.5, 1.3), power=[IW(0.0), SH(0.0, k=14)])
pin("b095#1", "nr_0679", (0.5, 0.5, 1.1), power=SP(0.0))
pin("b095#2", "nr_2726", (0.5, 0.45, 1.3), power=[SP(0.0), I(0.2, k=0.6)])
cuts("b096", [0, .5, 1])
pin("b096#0", "nr_0600", (0.32, 0.45, 1.5))
pin("b096#1", "nr_1853", (0.5, 0.5, 1.05))
pin("b097#0", "nr_3026", (0.5, 0.42, 1.15))
pin("b098#0", "nr_0685", (0.4, 0.5, 1.15))
pin("b099#0", "nr_0636", (0.5, 0.6, 1.4))
cuts("b100", [0, .5, 1])
pin("b100#0", "nr_0639", (0.5, 0.45, 1.05))
pin("b100#1", "nr_2803", (0.45, 0.6, 1.3))
pin("b101#0", "nr_2681", (0.5, 0.55, 1.1))   # fix L6
pin("b102#0", "nr_3014", (0.45, 0.45, 1.25), power=SP(0.0))
cuts("b103", [0, .5, 1])
pin("b103#0", "nr_2558", (0.5, 0.45, 1.1))
pin("b103#1", "nr_0792", (0.55, 0.55, 1.35))
pin("b104#0", "nr_2969", (0.5, 0.42, 1.15), power=[IW(0.0), SH(0.0, k=12)])
pin("b105#0", "nr_3021", (0.5, 0.45, 1.05))
pin("b106#0", "nr_0797", (0.5, 0.4, 1.05))
pin("b107#0", "nr_2444", (0.5, 0.5, 1.05), power=[SP(0.0), I(0.2, k=0.6)])
pin("b108#0", "sc_0302", (0.5, 0.45, 1.15), **DR)
pin("b109#0", "nr_2992", (0.45, 0.35, 1.45), **NR)
pin("b110#0", "nr_2236", (0.5, 0.5, 1.05))
pin("b111#0", "nr_2378", (0.4, 0.5, 1.3))
cuts("b112", [0, .5, 1])
pin("b112#0", "nr_0445", (0.5, 0.45, 1.3), power=SEAL("gold"))
pin("b112#1", "nr_3146", (0.5, 0.45, 1.1), power=MEM(0.1))
pin("b113#0", "nr_1250", (0.47, 0.45, 1.15), **NR)   # fix M2/M1: his Rinnegan
pin("b114#0", "nr_2528", (0.5, 0.45, 1.1))
grid(g("g16z", "b115", [0, tickf("b115")]), g("real", "b115", [tickf("b115"), 1]))
pin("b115#1", "nr_2529", (0.5, 0.45, 1.3), **NR, power=TK())
pin("b116#0", "nr_3023", (0.5, 0.42, 1.4), **NR)
pin("b117#0", "nr_2533", (0.62, 0.722, 1.8))   # fix L6

# ============================================================ VII  THE DREAM LET HIM WIN (538 - 761)
pin("b118#0", "nr_2727", (0.5, 0.45, 1.25))
pin("b119#0", "nr_2485", (0.45, 0.5, 1.1), power=[SP(0.0), IW(0.6)])
pin("b120#0", "nr_2539", (0.35, 0.5, 1.4), power=[I(0.0), SH(0.0, k=10)])
pin("b121#0", "nr_2712", (0.25, 0.4, 1.6))
pin("b122#0", "nr_2682", (0.3, 0.4, 1.4))
duo("b123#0", "side", ("nr_0823", (0.5, 0.6, 1.2), "MINATO"), ("nr_2528", (0.5, 0.45, 1.3), None), react=0.5)   # fix M1 (+ M5 nr_3026)
pin("b124#0", "nr_2726", (0.5, 0.5, 1.15), power=SP(0.0))
pin("b125#0", "nr_2684", (0.4, 0.45, 1.3), power=[IW(0.0), SH(0.0, k=10)])
pin("b126#0", "nr_0583", (0.5, 0.45, 1.1), power=SP(0.0))   # fix L3: Minato and Naruto's Flying Thunder God relay
pin("b127#0", "nr_1749", (0.5, 0.4, 1.25), power=SG(0.2, ramp=0.4, glow=0.4))
pin("b128#0", "nr_2510", (0.5, 0.42, 1.3))
pin("b129#0", "nr_2999", (0.6, 0.4, 1.3), power=[I(0.0), SH(0.0, k=12)])
pin("b130#0", "nr_2027", (0.5, 0.5, 1.05))
duo("b131#0", "side", ("nr_2681", (0.5, 0.42, 1.35), "CLONE"), ("nr_0634", (0.61, 0.38, 1.6), None), react=0.55)   # fix M5: nr_0749 4->3
cuts("b132", [0, .33, .66, 1])
pin("b132#0", "nr_3121", (0.6, 0.5, 1.3), power=SP(0.0))
pin("b132#1", "nr_1988", (0.5, 0.5, 1.1), power=[I(0.0), SH(0.0, k=12)])
pin("b132#2", "nr_3014", (0.5, 0.5, 1.12), power=[SP(0.0), SH(0.1, k=12)])
pin("b133#0", "nr_3022", (0.5, 0.4, 1.35), power=[IW(0.0), SH(0.0, k=10)])
pin("b134#0", "nr_2660", (0.5, 0.5, 1.05))
pin("b135#0", "nr_1182", (0.5, 0.45, 1.05))
pin("b136#0", "nr_3028", (0.45, 0.5, 1.3), power=RAY(0.3, k=0.35))   # fix M5: nr_2794 4->3
pin("b137#0", "nr_2463", (0.52, 0.62, 1.25))   # fix L6 + M5 (nr_3034 4->3)
cuts("b138", [0, .5, 1])
pin("b138#0", "nr_2991", (0.5, 0.45, 1.05), power=CH(0.1, k=5))
pin("b138#1", "nr_3039", (0.6, 0.45, 1.35), **NR)
pin("b139#0", "nr_2712", (0.278, 0.45, 1.8), power=SH(0.0, k=8))   # fix L6 + M5 (nr_2342 4->3)
cuts("b140", [0, .5, 1])
pin("b140#0", "nr_3024", (0.5, 0.5, 1.05), power=SP(0.0))
pin("b140#1", "nr_2516", (0.5, 0.4, 1.3), power=[I(0.0, k=0.6), RAY(0.2, k=0.45)])
pin("b141#0", "nr_2558", (0.3, 0.42, 1.5), power=[IW(0.0), SH(0.0, k=10)])
pin("b142#0", "nr_1087", (0.5, 0.45, 1.05), power=MEM(0.1))
pin("b143#0", "nr_2969", (0.45, 0.4, 1.35), power=I(0.0, k=0.6))
pin("b144#0", "nr_2830", (0.5, 0.5, 1.05))
pin("b145#0", "nr_0669", (0.22, 0.6, 2.05))
pin("b146#0", "nr_2517", (0.5, 0.45, 1.3), power=SP(0.0))
pin("b147#0", "nr_0634", (0.62, 0.42, 1.35))   # fix M1: the hat brim hid nr_0696's face
grid(g("g6", "b148", [0, 1]))
pin("b149#0", "nr_2467", (0.3, 0.35, 1.6), power=[IW(0.0), SH(0.0, k=10)])
pin("b150#0", "nr_0602", (0.4, 0.45, 1.25))   # fix L5: the warm family light (was the Leaf from above)
pin("b151#0", "nr_1009", (0.5, 0.45, 1.05), power=SH(0.1, k=10))
pin("b152#0", "nr_1749", (0.5, 0.52, 1.15))   # fix H3
cuts("b153", [0, .5, 1])
pin("b153#0", "nr_3135", (0.5, 0.45, 1.05), **NR)
pin("b153#1", "nr_3160", (0.5, 0.5, 1.05), **NR)
cuts("b154", [0, .5, 1])
pin("b154#0", "nr_3163", (0.5, 0.5, 1.05), **DR)
pin("b154#1", "nr_3156", (0.55, 0.5, 1.15), **DR)
cuts("b155", [0, .5, 1])
pin("b155#0", "nr_0692", (0.808, 0.72, 2.6), **DR, power=RAY(0.2, k=0.45))   # fix M7: marked kunai in the dirt, night
pin("b155#1", "nr_3168", (0.5, 0.5, 1.05), **NR, power=I(0.0, k=0.6))
pin("b156#0", "nr_2649", (0.45, 0.65, 1.2), **NR)   # window lower: Sakura's mouth above the caption
pin("b157#0", "nr_1589", (0.5, 0.45, 1.35), **NR)
pin("b158#0", "nr_2342", (0.5, 0.7, 1.65), **NR)   # fix L6
duo("b159#0", "side", ("nr_2378", (0.55, 0.55, 1.15), "KURAMA"), ("nr_1029", (0.45, 0.5, 1.15), None, N), big=1, react=0.25)   # fix M6: calm Kurama, whole Sakura
pin("b160#0", "nr_2529", (0.5, 0.4, 1.1), **NR)
pin("b161#0", "nr_2382", (0.5, 0.5, 1.1))
grid(g("real", "b162", [0, .4]), g("g9", "b162", [.4, tickf("b162")]), g("real", "b162", [tickf("b162"), 1]))
pin("b162#0", "nr_0959", (0.5, 0.5, 1.1), power=CH(0.1, k=5))
pin("b162#2", "nr_0654", (0.7, 0.4, 1.9), **DR, power=TK())
pin("b163#0", "nr_2969", (0.6, 0.6, 1.25), **DR, power=[I(0.0), SH(0.0, k=10)])   # fix L2: his face
pin("b164#0", "nr_0681", (0.5, 0.4, 1.3))
pin("b165#0", "nr_1183", (0.5, 0.42, 1.15))
pin("b166#0", "nr_0813", (0.5, 0.45, 1.05))
pin("b167#0", "nr_2534", (0.5, 0.45, 1.1))

# ============================================================ VIII  SHE COULDN'T ANSWER HIM (761 - 979): the midpoint; drop at b208, closes on b215
pin("b168#0", "nr_0714", (0.4, 0.45, 1.15))
duo("b169#0", "side", ("nr_1430", (0.5, 0.67, 1.5), "KUSHINA"), ("nr_3026", (0.5, 0.45, 1.3), None), react=0.5)   # fix M1 (+ M5 nr_2681): his serious face
pin("b170#0", "nr_2794", (0.5, 0.62, 1.35))   # fix L6
pin("b171#0", "nr_1515", (0.5, 0.4, 1.2), power=RAY(0.3, k=0.3))
pin("b172#0", "nr_0783", (0.5, 0.4, 1.3), power=MEM(0.1))
pin("b173#0", "nr_1159", (0.5, 0.45, 1.05), power=SH(0.0, k=10))
pin("b174#0", "sc_0123", (0.45, 0.4, 1.3))
pin("b175#0", "nr_2377", (0.5, 0.5, 1.05), power=MEM(0.1))
pin("b176#0", "nr_2444", (0.5, 0.49, 1.0))   # "favourite place": Naruto above the Leaf (nr_1183 needs an eyes crop: later collar; nr_1749 freed for b152)
pin("b177#0", "nr_0602", (0.5, 0.45, 1.05), power=SG(0.3, ramp=0.6, glow=0.4))
pin("b178#0", "nr_0255", (0.5, 0.5, 1.05), power=MEM(0.1))
pin("b179#0", "nr_3026", (0.5, 0.45, 1.05))
pin("b180#0", "nr_1009", (0.64, 0.4, 1.35), power=SH(0.1, k=8))
pin("b181#0", "nr_2789", (0.48, 0.6, 1.25))   # fix L6
pin("b182#0", "nr_0597", (0.5, 0.5, 1.3))
pin("b183#0", "nr_1870", (0.5, 0.45, 1.05), power=RAY(0.2, k=0.35))
pin("b184#0", "nr_3022", (0.45, 0.45, 1.05), power=[IW(0.0), SH(0.0, k=10)])
pin("b185#0", "nr_1707", (0.5, 0.45, 1.1))
pin("b186#0", "nr_0322", (0.5, 0.45, 1.05), power=MEM(0.1))
pin("b187#0", "nr_0639", (0.75, 0.45, 1.3))
pin("b188#0", "nr_2463", (0.4, 0.58, 1.1), power=[IW(0.0), SH(0.0, k=12)])   # fix L6 + M5 (nr_2969 to b163)
cuts("b189", [0, .45, 1])
pin("b189#0", "nr_2682", (0.6, 0.45, 1.3))
pin("b189#1", "nr_0635", (0.5, 0.5, 1.05), power=RAY(0.3, k=0.45))
duo("b190#0", "side", ("nr_0749", (0.5, 0.67, 1.5), "MINATO"), ("nr_2533", (0.66, 0.55, 1.4), None), react=0.5)   # fix M1
pin("b191#0", "nr_3034", (0.45, 0.4, 1.3))
pin("b192#0", "nr_2529", (0.5, 0.45, 1.05), **NR)
pin("b193#0", "nr_0991", (0.5, 0.5, 1.15), power=[IW(0.0), SH(0.0, k=14)])
duo("b194#0", "side", ("nr_2918", (0.5, 0.42, 1.2), None, N), ("nr_2648", (0.5, 0.7, 1.3), None, N), react=0.5)
pin("b195#0", "nr_2992", (0.5, 0.45, 1.05), **NR, power=[I(0.0), SH(0.0, k=10)])
pin("b196#0", "nr_0903", (0.5, 0.45, 1.05))
pin("b197#0", "nr_0637", (0.45, 0.4, 1.3))
pin("b198#0", "nr_0667", (0.5, 0.4, 1.35), power=MEM(0.1))
pin("b199#0", "nr_1515", (0.5, 0.45, 1.05), power=MEM(0.1))
duo("b200#0", "side", ("nr_2681", (0.5, 0.42, 1.2), "CLONE"), ("nr_1430", (0.5, 0.4, 1.35), None), react=0.5)
pin("b201#0", "nr_0783", (0.5, 0.5, 1.05), power=MEM(0.1))
pin("b202#0", "nr_2789", (0.55, 0.6, 1.3))   # fix L6
pin("b203#0", "nr_0813", (0.5, 0.42, 1.2))
pin("b204#0", "nr_0711", (0.5, 0.45, 1.05), power=SG(0.3, ramp=0.6, glow=0.3))
pin("b205#0", "nr_2854", (0.7, 0.6, 2.3))   # fix M3: a quieter, knowing face
pin("b206#0", "nr_0597", (0.22, 0.4, 1.8))
pin("b207#0", "nr_0602", (0.62, 0.4, 1.5))
pin("b208#0", "nr_0681", (0.55, 0.42, 1.2), **HOLD, power=RAY(0.8, k=0.3))
pin("b209#0", "nr_2794", (0.5, 0.45, 1.05))
grid(g("real", "b210", [0, .35]), g("g16z", "b210", [.35, tickf("b210")]), g("real", "b210", [tickf("b210"), 1]))
pin("b210#0", "nr_3165", (0.5, 0.5, 1.05), **DR)
pin("b210#2", "nr_3039", (0.72, 0.35, 1.8), **DR, power=TK())   # fix L1: darker Six Paths frame, the counter reads
duo("b211#0", "side", ("nr_2342", (0.5, 0.42, 1.2), "NARUTO", N), ("nr_2236", (0.5, 0.5, 1.3), None), react=0.5)   # fix M5: nr_2378 to b159
pin("b212#0", "nr_3025", (0.5, 0.45, 1.2), power=[IW(0.0), SH(0.0, k=14)])
cuts("b213", [0, .5, 1])
pin("b213#0", "nr_3008", (0.35, 0.45, 1.5), power=MEM(0.1))
pin("b213#1", "nr_1589", (0.5, 0.5, 1.05), **NR, power=CH(0.2, k=5))
pin("b214#0", "nr_1430", (0.5, 0.4, 1.3))
duo("b215#0", "side", ("nr_3034", (0.5, 0.38, 1.35), "CLONE"), ("nr_0813", (0.5, 0.4, 1.35), None), react=0.6, **HOLD)
