# Picture plan, naruto-1000y-p4-s3 (exec'd by gen.py).  pin(key, asset, (cx, cy, zoom) = window CENTRE in source fractions, grade, power=...)
# duo(key, variant, (asset, (cx, cy, z), SPEAKER, grade), ...) ;  grid(g(kind, beats, [f0, f1])) ;  cn(beat=n) (0 = shares the previous shot)
# Look (as S1/S2): the dream (clones with the imagined parents) is warm daylight / golden, no grade; the real world is red-moonlit night
# (grade night + red_glow); Kurama's seal space is its own look.  Real memories (Iruka, Jiraiya, Neji, the lunch argument, the real fight) use `memory`.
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

W_["extra_who"] = sorted(set(W_.get("extra_who", [])) | {"madara", "hagoromo", "zetsu", "villagers", "naruto_clones", "rin", "fukasaku",
                                                           "iruka", "mizuki"})
W_["speaker_who"].update({"SAKURA": ["sakura"], "SASUKE": ["sasuke"], "KAKASHI": ["kakashi"], "KURAMA": ["kurama"],
                          "CLONE": ["naruto_clones", "naruto"], "NARUTO": ["naruto", "naruto_clones"]})
W_["mention"].pop("pain", None)                # no Pain in this segment
W_["mention"].update({"madara": r"\bmadara\b", "hagoromo": r"\bhagoromo\b", "iruka": r"\biruka\b"})
W_["beats"] = {"b003..b007": {"time": "night"}, "b025..b030": {"time": "night"}, "b039..b040": {"time": "night"},
               "b103": {"time": "night"}, "b107..b109": {"time": "night"}, "b129..b132": {"time": "night"},
               "b135..b137": {"time": "night"}, "b139": {"time": "night"}, "b142": {"time": "night"}, "b162": {"time": "night"},
               "b166..b167": {"time": "night"}, "b192": {"time": "night"}, "b196..b200": {"time": "night"},
               "b210..b213": {"time": "night"}}

# ============================================================ IX  WHICH LIFE IS MINE? (0 - 250): the dream fades; the real Naruto under the Susanoo
# b001 follows the opening chapter card: equal cuts via cut_n (gen.py), not grid_plan
cn(b001=2)
pin("b001#0", "nr_0681", (0.5, 0.45, 1.1), power=RAY(0.2, k=0.45))
pin("b001#1", "nr_1515", (0.5, 0.45, 1.1), power=SG(0.3, ramp=0.5, glow=0.4))
pin("b002#0", "nr_0711", (0.5, 0.45, 1.15), power=SG(0.4, ramp=0.5, glow=0.3))
cuts("b003", [0, .5, 1])                                                     # spike: turn
pin("b003#0", "nr_3116", (0.5, 0.5, 1.05), **NR, power=[IW(0.0), SH(0.0, k=10)])
pin("b003#1", "nr_2506", (0.5, 0.45, 1.1), **NR, power=RAY(0.2, k=0.4))
pin("b004#0", "nr_2380", (0.5, 0.45, 1.05))
pin("b005#0", "nr_3175", (0.5, 0.5, 1.05), **DR)
pin("b006#0", "nr_1250", (0.47, 0.45, 1.15), **NR)                           # his Rinnegan (1/4)
pin("b007#0", "nr_3039", (0.5, 0.48, 1.12), **NR)                          # fix S4: both of them in frame (s078 framing)
pin("b008#0", "nr_2342", (0.5, 0.72, 1.7), **DR, power=SH(0.1, k=8))
duo("b009#0", "side", ("nr_2382", (0.5, 0.5, 1.1), None), ("nr_2513", (0.5, 0.6, 1.3), None, N), react=0.45)
pin("b010#0", "nr_2381", (0.5, 0.5, 1.05))
cuts("b011", [0, .3, tickf("b011"), 1])                                      # tick 582,200
pin("b011#0", "nr_1853", (0.5, 0.5, 1.05), **NR, power=CH(0.1, k=5))
pin("b011#1", "nr_0349", (0.5, 0.5, 1.1), **NR, power=[SP(0.0), I(0.3, k=0.6)])
pin("b011#2", "sc_0301", **DR, power=TK())
pin("b012#0", "sc_0340", **D, power=SB(0.4, ramp=0.6, glow=0.3))           # SCENE A05: Kurama and Naruto in the seal
cuts("b013", [0, .55, 1])
pin("b013#0", "nr_2463", (0.5, 0.64, 1.25), **DR, power=SH(0.1, k=8))
pin("b013#1", "nr_0959", (0.5, 0.5, 1.1), power=MEM(0.1))
pin("b014#0", "nr_3018", (0.5, 0.45, 1.1))
pin("b015#0", "nr_2236", (0.5, 0.5, 1.1), power=MEM(0.1))
pin("b016#0", "nr_2992", (0.45, 0.9, 1.55), **NR)                           # fix L2: chin above the caption band
cuts("b017", [0, .5, 1])
pin("b017#0", "nr_0623", (0.5, 0.5, 1.05), power=MEM(0.1))
pin("b017#1", "nr_1818", (0.5, 0.45, 1.1), power=MEM(0.1))
duo("b018#0", "side", ("nr_3025", (0.5, 0.45, 1.1), "KURAMA"), ("nr_2534", (0.5, 0.45, 1.0), None, N), react=0.45)
cuts("b019", [0, .55, 1])
pin("b019#0", "nr_0869", (0.5, 0.5, 1.05), power=MEM(0.1))
pin("b019#1", "nr_0949", (0.5, 0.5, 1.05), power=MEM(0.1))
pin("b020#0", "nr_3022", (0.5, 0.42, 1.15), **NR, power=SH(0.0, k=10))
pin("b021#0", "nr_0846", (0.5, 0.45, 1.1), power=MEM(0.1))
pin("b022#0", "nr_2379", (0.5, 0.28, 1.9))                                   # face only
cuts("b023", [0, .5, 1])
pin("b023#0", "nr_0714", (0.3, 0.4, 1.7), power=SG(0.3, ramp=0.5, glow=0.4))   # Minato only
pin("b023#1", "nr_0718", (0.5, 0.5, 1.12))
pin("b024#0", "nr_2969", (0.6, 0.6, 1.25), **NR, power=[IW(0.0), SH(0.0, k=12)])
pin("b025#0", "nr_1589", (0.5, 0.45, 1.35), **NR)
pin("b026#0", "nr_2474", (0.62, 0.38, 1.3), **DR)
pin("b027#0", "nr_2648", (0.52, 0.7, 2.5), **NR)                              # her hands and the green glow only
duo("b028#0", "side", ("nr_2513", (0.5, 0.5, 1.2), "NARUTO", N), ("nr_2649", (0.45, 0.6, 1.2), None, N), react=0.5)
pin("b029#0", "nr_2912", (0.5, 0.45, 1.05), **NR)
pin("b030#0", "nr_3009", (0.5, 0.45, 1.15), **NR)                          # fix S1: war-era Sasuke, eyes shut
pin("b031#0", "nr_2380", (0.45, 0.4, 1.3))
pin("b032#0", "nr_2919", (0.82, 0.5, 1.6), power=MEM(0.1))                 # the lunch argument: teen Naruto at Ichiraku
cuts("b033", [0, .45, 1])                                                    # spike: reveal
pin("b033#0", "nr_1923", (0.5, 0.5, 1.1), **DR, power=CH(0.1, k=5))
pin("b033#1", "sc_0301", (0.5, 0.45, 1.25), **DR, power=RAY(0.2, k=0.45))
pin("b034#0", "nr_2382", (0.5, 0.45, 1.2), power=SG(0.4, ramp=0.5, glow=0.3))
cuts("b035", [0, .5, 1])
pin("b035#0", "nr_0267", (0.5, 0.5, 1.05), power=MEM(0.1))
pin("b035#1", "nr_0560", (0.5, 0.5, 1.1), power=MEM(0.1))
pin("b036#0", "nr_1485", (0.5, 0.45, 1.1), power=MEM(0.1))                  # Jiraiya alive
pin("b037#0", "nr_0952", (0.5, 0.28, 1.05), power=MEM(0.1))
pin("b038#0", "nr_1189", (0.5, 0.45, 1.2))
cuts("b039", [0, .5, 1])
pin("b039#0", "nr_3160", (0.5, 0.5, 1.05), **NR)
pin("b039#1", "nr_3162", (0.5, 0.5, 1.05), **NR)
pin("b040#0", "nr_0549", (0.5, 0.45, 1.1), power=MEM(0.1))                  # Neji alive
pin("b041#0", "nr_2992", (0.5, 0.9, 1.55), **NR, power=[IW(0.0), SH(0.0, k=12)])   # fix L2
pin("b042#0", "nr_0681", (0.45, 0.4, 1.35))
duo("b043#0", "side", ("nr_2534", (0.5, 0.45, 1.25), "CLONE"), ("nr_0813", (0.5, 0.42, 1.2), None), react=0.5)
pin("b044#0", "nr_0711", (0.55, 0.3, 1.9), power=SG(0.3, ramp=0.6, glow=0.3))
grid(g("real", "b045", [0, .35]), g("g9", "b045", [.35, tickf("b045")]), g("real", "b045", [tickf("b045"), 1]))   # tick 615,800
pin("b045#0", "nr_0991", (0.5, 0.45, 1.2), power=CH(0.1, k=5))
pin("b045#2", "nr_3021", (0.45, 0.4, 1.4), **NR, power=TK())
pin("b046#0", "nr_3010", (0.5, 0.5, 1.05), **NR)
duo("b047#0", "side", ("nr_3023", (0.5, 0.45, 1.2), "NARUTO", N), ("nr_3018", (0.5, 0.45, 1.1), None), react=0.5)
pin("b048#0", "nr_0303", (0.5, 0.5, 1.1), power=MEM(0.1))
duo("b049#0", "side", ("nr_0598", (0.5, 0.45, 1.2), "KURAMA"), ("nr_2314", (0.5, 0.45, 1.1), None, N), react=0.45)
pin("b050#0", "nr_3121", (0.5, 0.5, 1.05), power=[SP(0.0), I(0.3, k=0.6)])
cuts("b051", [0, .5, 1])
pin("b051#0", "nr_0685", (0.5, 0.5, 1.1), power=RAY(0.2, k=0.4))
pin("b051#1", "nr_0639", (0.3, 0.42, 1.3))
pin("b052#0", "nr_2854", (0.7, 0.5, 2.3))

# ============================================================ X  THE SHADOW MOVES FIRST (250 - 525): the dream drill by day; the real fight as memory
pin("b053#0", "nr_3028", (0.5, 0.5, 1.05))
pin("b054#0", "nr_1182", (0.5, 0.6, 1.15))
cuts("b055", [0, .5, 1])
pin("b055#0", "nr_3153", (0.5, 0.45, 1.1), power=MEM(0.1))
pin("b055#1", "nr_0445", (0.5, 0.45, 1.3), **DR, power=SEAL("gold"))
pin("b056#0", "nr_2731", (0.8, 0.35, 1.9), power=SH(0.1, k=8))
pin("b057#0", "nr_0635", (0.45, 0.5, 1.15), power=RAY(0.2, k=0.4))
pin("b058#0", "nr_0823", (0.5, 0.6, 1.1))
pin("b059#0", "nr_1250", (0.5, 0.5, 1.1), power=MEM(0.1))                   # his Rinnegan (2/4)
pin("b060#0", "nr_0925", (0.45, 0.5, 1.2), **NR, power=MEM(0.1))            # fix M2: his own Mangekyo (S1 b064); NOT the Eternal one (Itachi lives)
cuts("b061", [0, .5, 1])
pin("b061#0", "nr_3039", (0.5, 0.5, 1.1), **DR, power=MEM(0.1))
pin("b061#1", "nr_3021", (0.4, 0.45, 1.3), power=[SP(0.0), MEM(0.1)])
pin("b062#0", "nr_2726", (0.5, 0.5, 1.05), power=[IW(0.0), SP(0.1)])
cuts("b063", [0, .5, 1])                                                     # spike: fight
pin("b063#0", "nr_3133", (0.5, 0.5, 1.05), power=[I(0.0), SH(0.0, k=14)])
pin("b063#1", "nr_3121", (0.3, 0.6, 1.25), power=[I(0.0), SH(0.0, k=12)])   # fix S2: a Limbo shadow knocks a clone back
pin("b064#0", "nr_2999", (0.42, 0.75, 1.55), power=[I(0.0), SH(0.0, k=10)])  # fix S2: frustrated teen clone
pin("b065#0", "nr_0669", (0.2, 0.4, 2.0))
pin("b066#0", "nr_0749", (0.5, 0.85, 1.4))                                  # fix S3: Minato facing us, mouth above the band
pin("b067#0", "nr_0692", (0.5, 0.5, 1.1))
pin("b068#0", "nr_2534", (0.5, 0.42, 1.2))
cuts("b069", [0, .5, 1])
pin("b069#0", "nr_0797", (0.57, 0.3, 1.8))
pin("b069#1", "nr_2533", (0.62, 0.45, 1.3))
pin("b070#0", "nr_2485", (0.5, 0.45, 1.3), power=[SP(0.0), IW(0.2)])
cuts("b071", [0, .5, 1])
pin("b071#0", "nr_3014", (0.5, 0.5, 1.05), power=SP(0.0))
pin("b071#1", "nr_0921", (0.5, 0.45, 1.1), power=SP(0.0))
pin("b072#0", "nr_1182", (0.45, 0.6, 1.18))
pin("b073#0", "nr_0792", (0.5, 0.5, 1.15))
pin("b074#0", "nr_1749", (0.5, 0.5, 1.15))
pin("b075#0", "nr_2727", (0.5, 0.5, 1.05))
pin("b076#0", "nr_0679", (0.5, 0.5, 1.1), power=SP(0.0))
pin("b077#0", "nr_0583", (0.5, 0.45, 1.1), power=SP(0.0))
pin("b078#0", "nr_2712", (0.278, 0.45, 1.8), power=SH(0.0, k=8))
pin("b079#0", "nr_2557", (0.5, 0.5, 1.1), power=RAY(0.3, k=0.35))
pin("b080#0", "nr_0636", (0.5, 0.6, 1.4))
pin("b081#0", "nr_0706", (0.6, 0.5, 1.3), power=SP(0.0))
grid(g("real", "b082", [0, .35]), g("g6", "b082", [.35, tickf("b082")]), g("real", "b082", [tickf("b082"), 1]))   # tick 650,800
pin("b082#0", "sc_0302", **DR, power=CH(0.1, k=5))
pin("b082#2", "nr_3039", (0.72, 0.3, 1.8), **DR, power=TK())   # the counter reads on the dark rocks
pin("b083#0", "nr_2969", (0.45, 0.55, 1.2), **NR, power=I(0.0, k=0.6))
pin("b084#0", "nr_2490", (0.5, 0.5, 1.05))
pin("b085#0", "nr_3026", (0.5, 0.45, 1.15))
pin("b086#0", "nr_0983", (0.5, 0.4, 1.15), power=SP(0.1))
pin("b087#0", "nr_0639", (0.5, 0.45, 1.05), power=SP(0.0))
pin("b088#0", "nr_1082", (0.5, 0.5, 1.1), power=[I(0.0), SH(0.0, k=10)])
pin("b089#0", "nr_2999", (0.5, 0.7, 1.3), power=SH(0.0, k=12))
cuts("b090", [0, .35, .7, 1])                                                # spike: fight
pin("b090#0", "nr_2684", (0.5, 0.45, 1.05), power=[IW(0.0), SH(0.0, k=12)])
pin("b090#1", "nr_3024", (0.5, 0.5, 1.05), power=SP(0.0))
pin("b090#2", "nr_0685", (0.45, 0.5, 1.15), power=I(0.0, k=0.7))
duo("b091#0", "side", ("nr_0634", (0.7, 0.4, 1.3), "MINATO"), ("nr_2485", (0.45, 0.5, 1.2), None), react=0.5)
pin("b092#0", "nr_0445", (0.45, 0.5, 1.25), power=SEAL("gold"))
pin("b093#0", "nr_2528", (0.5, 0.45, 1.1))
pin("b094#0", "nr_2912", (0.5, 0.5, 1.1), power=MEM(0.1))
pin("b095#0", "nr_1331", (0.55, 0.62, 1.0), power=MEM(0.1))                # fix S1: Sharingan + Rinnegan Sasuke
cuts("b096", [0, .5, 1])
pin("b096#0", "nr_0792", (0.45, 0.45, 1.25))                                # fix S6: the drill ground, not a second Rasengan pair
pin("b096#1", "nr_2516", (0.5, 0.45, 1.2))
pin("b097#0", "nr_2683", (0.5, 0.35, 1.15), power=SH(0.1, k=8))            # fix S6: gritting teeth, not a smile
pin("b098#0", "nr_2803", (0.45, 0.6, 1.3))
pin("b099#0", "nr_1182", (0.5, 0.6, 1.25))
pin("b100#0", "nr_2830", (0.5, 0.5, 1.05), power=SP(0.0))
pin("b101#0", "sc_0123", (0.42, 0.38, 1.3), power=SG(0.2, ramp=0.4, glow=0.4))
pin("b102#0", "nr_2510", (0.5, 0.42, 1.3))
pin("b103#0", "nr_3163", (0.5, 0.5, 1.05), **DR, power=CH(0.1, k=5))
cuts("b104", [0, .45, tickf("b104"), 1])                                     # tick 689,800
pin("b104#0", "nr_2375", (0.5, 0.45, 1.1), power=CH(0.1, k=5))
pin("b104#1", "nr_0349", (0.45, 0.5, 1.3), **NR, power=[SP(0.0), I(0.3, k=0.6)])
pin("b104#2", "nr_2529", (0.5, 0.45, 1.3), **NR, power=TK())
pin("b105#0", "nr_2314", (0.5, 0.5, 1.2), **DR)
pin("b106#0", "nr_3022", (0.45, 0.45, 1.05), **NR)
pin("b107#0", "nr_3156", (0.5, 0.5, 1.05), **DR)
pin("b108#0", "nr_1331", (0.45, 0.45, 1.0), **NR)                          # fix M2: his Rinnegan under the bangs
pin("b109#0", "nr_3175", (0.5, 0.5, 1.1), **DR)                            # fix S1: "Ready." over his Susanoo (no Eternal Mangekyo)
pin("b110#0", "nr_0669", (0.5, 0.5, 1.3), **DR)
pin("b111#0", "nr_2681", (0.5, 0.5, 1.25))

# ============================================================ XI  TOO MANY HOMECOMINGS (525 - 773): the dream homes; drops at b133 and b155
cuts("b112", [0, .5, 1])
pin("b112#0", "nr_3112", (0.5, 0.45, 1.25), **DR, power=SG(0.3, ramp=0.6, glow=0.4))   # fix M1: the battlefield
pin("b112#1", "nr_2402", (0.5, 0.5, 1.05), **DR)
pin("b113#0", "nr_0821", (0.45, 0.45, 1.3))
duo("b114#0", "side", ("nr_1515", (0.5, 0.5, 1.1), "KUSHINA"), ("nr_2854", (0.64, 0.53, 1.6), None), react=0.5)
pin("b115#0", "nr_0681", (0.5, 0.45, 1.2))
duo("b116#0", "side", ("nr_2528", (0.5, 0.5, 1.3), "CLONE"), ("nr_1430", (0.55, 0.45, 1.0), None), react=0.5)
pin("b117#0", "nr_1870", (0.55, 0.42, 1.3), power=RAY(0.2, k=0.35))       # fix S5: the bright bar at the bottom stays out
pin("b118#0", "nr_1009", (0.55, 0.45, 1.15), power=[IW(0.0), SH(0.0, k=12)])
pin("b119#0", "nr_0813", (0.5, 0.45, 1.05))
pin("b120#0", "sc_0123", (0.42, 0.4, 1.2), power=SH(0.1, k=8))
pin("b121#0", "nr_3034", (0.5, 0.5, 1.2), **NR)
pin("b122#0", "nr_3023", (0.5, 0.42, 1.25), **NR)
pin("b123#0", "nr_0598", (0.4, 0.4, 1.4))
duo("b124#0", "side", ("nr_2378", (0.5, 0.45, 1.15), "KURAMA"), ("nr_2513", (0.5, 0.45, 1.0), None, N), react=0.45)
pin("b125#0", "nr_0714", (0.28, 0.45, 1.8))                                 # fix S7: the kitchen (Minato only)
pin("b126#0", "nr_2712", (0.25, 0.42, 1.7))
cuts("b127", [0, .5, 1])
pin("b127#0", "nr_0797", (0.6, 0.35, 1.4))
pin("b127#1", "nr_0903", (0.5, 0.45, 1.05))
pin("b128#0", "nr_0823", (0.5, 0.6, 1.2))
pin("b129#0", "nr_3116", (0.5, 0.45, 1.2), **NR)
duo("b130#0", "side", ("nr_2342", (0.5, 0.68, 1.6), "NARUTO", None), ("nr_0634", (0.72, 0.38, 1.5), None), react=0.5, vfx=["red_glow"])
pin("b131#0", "nr_1250", (0.55, 0.45, 1.3), **NR)                           # his Rinnegan (3/4)
pin("b132#0", "nr_1331", (0.6, 0.6, 1.05), **NR)                         # fix S1
pin("b133#0", "sc_0341", layout="fill", crop={"x": 0.5, "y": 0.45, "zoom": 1.0}, **D, **dict(HOLD, cam_amp=1.0), power=RAY(0.4, k=0.3))   # SCENE A06 + drop; fix Q1: cam_amp 1.0 (0.5 still read as frozen after x264 on this soft composite) (an sc_ shot ignores crop: the original framing, stated so the sticky map keeps it)
pin("b134#0", "nr_3025", (0.5, 0.45, 1.2), power=[IW(0.0), SH(0.0, k=14)])
cuts("b135", [0, .5, 1])
pin("b135#0", "nr_2314", (0.5, 0.5, 1.05), **DR)
pin("b135#1", "nr_2909", (0.5, 0.5, 1.05), power=MEM(0.1))
duo("b136#0", "side", ("nr_3022", (0.5, 0.42, 1.2), "NARUTO", N), ("nr_1325", (0.5, 0.45, 1.15), None, N), react=0.5)
pin("b137#0", "nr_3034", (0.5, 0.45, 1.15), **NR)
cuts("b138", [0, .5, 1])
pin("b138#0", "nr_2382", (0.55, 0.5, 1.2))
pin("b138#1", "nr_3010", (0.5, 0.45, 1.2), **NR)
pin("b139#0", "nr_1923", (0.5, 0.45, 1.2), **DR, power=CH(0.1, k=5))
pin("b140#0", "nr_2463", (0.45, 0.62, 1.2), **DR, power=[IW(0.0), SH(0.0, k=12)])
grid(g("g6", "b141", [0, 1]))
pin("b142#0", "nr_1589", (0.5, 0.5, 1.1), **NR)
pin("b143#0", "nr_2992", (0.55, 0.9, 1.6), **NR, power=SH(0.1, k=10))      # fix L2
grid(g("real", "b144", [0, .35]), g("g16z", "b144", [.35, tickf("b144")]), g("real", "b144", [tickf("b144"), 1]))   # tick 733,000
pin("b144#0", "nr_0255", (0.5, 0.5, 1.05), **DR, power=CH(0.1, k=5))
pin("b144#2", "nr_3021", (0.5, 0.45, 1.1), **NR, power=TK())
duo("b145#0", "side", ("nr_2380", (0.5, 0.45, 1.2), "KURAMA"), ("nr_3010", (0.5, 0.45, 1.2), None, N), react=0.45)
pin("b146#0", "nr_1870", (0.4, 0.45, 1.3), power=RAY(0.2, k=0.35))
pin("b147#0", "nr_2854", (0.7, 0.45, 2.0))
pin("b148#0", "nr_0696", (0.45, 0.5, 1.1))                                  # fix S3: Minato's face, looking down
duo("b149#0", "side", ("nr_0749", (0.5, 0.67, 1.5), "MINATO"), ("nr_3026", (0.5, 0.45, 1.3), None), react=0.5)
pin("b150#0", "nr_0903", (0.5, 0.5, 1.2))
pin("b151#0", "nr_2528", (0.5, 0.6, 1.1))
pin("b152#0", "nr_0634", (0.61, 0.38, 1.6))
pin("b153#0", "nr_1182", (0.5, 0.6, 1.1), power=SG(0.4, ramp=0.6, glow=0.3))   # "I'm proud of you, son."
pin("b154#0", "nr_2027", (0.5, 0.5, 1.1))
pin("b155#0", "nr_2681", (0.5, 0.48, 1.15), **HOLD, power=RAY(0.8, k=0.3))   # spike quote + music drop, held
pin("b156#0", "nr_3034", (0.45, 0.4, 1.3), **NR)
pin("b157#0", "nr_2379", (0.5, 0.3, 1.8))
pin("b158#0", "nr_2803", (0.5, 0.5, 1.05))
pin("b159#0", "nr_3026", (0.5, 0.42, 1.15))
pin("b160#0", "nr_3038", (0.5, 0.5, 1.05))
pin("b161#0", "nr_0636", (0.5, 0.6, 1.35))
pin("b162#0", "nr_3161", (0.5, 0.5, 1.05), **NR)
pin("b163#0", "nr_3022", (0.5, 0.45, 1.2), **NR)

# ============================================================ XII  HE HAS ONE CHANCE LEFT (773 - 998): last drills; drop and close at b213
pin("b164#0", "sc_0301", (0.5, 0.45, 1.15), **DR)
pin("b165#0", "nr_3018", (0.45, 0.4, 1.3))
pin("b166#0", "nr_3135", (0.5, 0.5, 1.05), **NR)
pin("b167#0", "nr_3179", (0.5, 0.5, 1.05), **NR)
pin("b168#0", "nr_3023", (0.5, 0.42, 1.2), **NR, power=SH(0.1, k=8))
cuts("b169", [0, .5, 1])
pin("b169#0", "nr_3146", (0.5, 0.45, 1.1), power=MEM(0.1))
pin("b169#1", "nr_3141", (0.5, 0.5, 1.05), power=[I(0.0, k=0.6), MEM(0.1)])
cuts("b170", [0, .5, 1])
pin("b170#0", "nr_0925", (0.45, 0.45, 1.3), **NR, power=MEM(0.1))
pin("b170#1", "nr_3055", (0.5, 0.5, 1.05), **DR, power=MEM(0.1))
pin("b171#0", "nr_2731", (0.8, 0.4, 1.7), power=SH(0.1, k=8))
pin("b172#0", "nr_0669", (0.22, 0.6, 2.05))
pin("b173#0", "nr_0797", (0.55, 0.3, 1.6))
pin("b174#0", "nr_2682", (0.3, 0.4, 1.4))
pin("b175#0", "nr_2528", (0.5, 0.55, 1.2))
cuts("b176", [0, .5, 1])
pin("b176#0", "nr_3013", (0.5, 0.5, 1.1))
pin("b176#1", "nr_0635", (0.5, 0.45, 1.3))
pin("b177#0", "nr_0639", (0.4, 0.45, 1.3))
cuts("b178", [0, .45, 1])
pin("b178#0", "nr_0921", (0.5, 0.5, 1.2), power=SP(0.0))
pin("b178#1", "nr_3133", (0.4, 0.5, 1.3), power=[I(0.0), SH(0.0, k=12)])
pin("b179#0", "nr_3014", (0.45, 0.45, 1.25), power=[IW(0.0), SH(0.0, k=12)])
cuts("b180", [0, .35, .7, 1])                                                # spike: fight
pin("b180#0", "nr_3121", (0.6, 0.5, 1.3), power=[IW(0.0), SH(0.0, k=14)])
pin("b180#1", "nr_2684", (0.4, 0.45, 1.3), power=[I(0.0), SH(0.0, k=10)])
pin("b180#2", "nr_2557", (0.5, 0.45, 1.3), power=SP(0.0))
pin("b181#0", "nr_2683", (0.72, 0.3, 1.7))                                  # fix L4: the gritting partner, not a smile
pin("b182#0", "nr_0792", (0.55, 0.55, 1.35))
pin("b183#0", "nr_0636", (0.4, 0.55, 1.4))
pin("b184#0", "nr_3028", (0.45, 0.5, 1.3))
pin("b185#0", "nr_2999", (0.45, 0.7, 1.4), power=[I(0.0), SH(0.0, k=12)])
grid(g("real", "b186", [0, .35]), g("g9", "b186", [.35, tickf("b186")]), g("real", "b186", [tickf("b186"), 1]))   # tick 775,000
pin("b186#0", "nr_0959", (0.5, 0.5, 1.2), power=CH(0.1, k=5))
pin("b186#2", "nr_3023", (0.5, 0.4, 1.3), **NR, power=TK())
pin("b187#0", "nr_2712", (0.3, 0.5, 1.4), power=SH(0.0, k=10))
cuts("b188", [0, .5, 1])
pin("b188#0", "nr_0583", (0.5, 0.5, 1.2), power=SP(0.0))
pin("b188#1", "nr_2516", (0.5, 0.4, 1.3), power=I(0.0, k=0.6))
duo("b189#0", "side", ("nr_0823", (0.5, 0.6, 1.3), "MINATO"), ("nr_2681", (0.5, 0.42, 1.3), None), react=0.5)
pin("b190#0", "nr_2236", (0.5, 0.5, 1.2))
pin("b191#0", "nr_2969", (0.55, 0.62, 1.2), **NR, power=[IW(0.0), SH(0.0, k=12)])
pin("b192#0", "nr_3132", (0.5, 0.45, 1.1), **NR)
pin("b193#0", "nr_2378", (0.4, 0.5, 1.3))
cuts("b194", [0, .5, 1])
pin("b194#0", "nr_3024", (0.5, 0.5, 1.2), power=SP(0.0))
pin("b194#1", "nr_0445", (0.5, 0.55, 1.2), **DR, power=SEAL("gold"))
pin("b195#0", "nr_2342", (0.5, 0.7, 1.65), **DR, power=SH(0.1, k=10))
pin("b196#0", "nr_1250", (0.5, 0.45, 1.25), **NR)                           # his Rinnegan (4/4)
pin("b197#0", "nr_0925", (0.5, 0.5, 1.15), **NR)                           # fix M2: his own Mangekyo; NOT the Eternal one
pin("b198#0", "nr_2474", (0.6, 0.4, 1.2), **DR)
pin("b199#0", "nr_1029", (0.42, 0.7, 1.4), **NR)
pin("b200#0", "nr_2506", (0.5, 0.6, 1.3), **NR)
pin("b201#0", "nr_1189", (0.45, 0.5, 1.3))
pin("b202#0", "sc_0302", (0.5, 0.45, 1.2), **DR)
pin("b203#0", "nr_2463", (0.52, 0.62, 1.25), **DR, power=[IW(0.0), SH(0.0, k=14)])
cuts("b204", [0, .5, 1])
pin("b204#0", "sc_0340", (0.5, 0.45, 1.15), **D, power=MEM(0.1))
pin("b204#1", "nr_0959", (0.5, 0.45, 1.3))
pin("b205#0", "nr_3025", (0.5, 0.5, 1.05), power=[IW(0.0), SH(0.0, k=14)])
grid(g("real", "b206", [0, .45]), g("g16z", "b206", [.45, 1]))
pin("b206#0", "nr_2467", (0.4, 0.45, 1.3))
pin("b207#0", "nr_2534", (0.5, 0.45, 1.1))
pin("b208#0", "nr_0255", (0.5, 0.45, 1.2), **D)
cuts("b209", [0, .5, 1])
pin("b209#0", "nr_0813", (0.45, 0.42, 1.12), power=RAY(0.3, k=0.4))        # fix M1: Kushina in the warm doorway light
pin("b209#1", "nr_3038", (0.45, 0.45, 1.3))
cuts("b210", [0, .5, 1])
pin("b210#0", "nr_3175", (0.45, 0.45, 1.2), **DR)
pin("b210#1", "nr_3156", (0.5, 0.45, 1.2), **DR)
duo("b211#0", "side", ("nr_2992", (0.5, 0.74, 1.35), "NARUTO", N), ("nr_2378", (0.5, 0.45, 1.2), None), react=0.5)
pin("b212#0", "nr_2506", (0.5, 0.42, 1.2), **DR, power=SG(0.2, ramp=0.4, glow=0.5))   # fix L3: Naruto alone, Sage eyes
pin("b213#0", "nr_2529", (0.5, 0.42, 1.2), **NR, **HOLD, power=RAY(0.8, k=0.3))   # spike quote + music drop: closes, held
