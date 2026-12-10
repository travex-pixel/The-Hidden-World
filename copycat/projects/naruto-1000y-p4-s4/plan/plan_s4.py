# Picture plan, naruto-1000y-p4-s4 (the finale; exec'd by gen.py).  pin(key, asset, (cx, cy, zoom) = window CENTRE in source fractions,
# grade, power=...) ; duo(key, variant, (asset, (cx, cy, z), SPEAKER, grade), ...) ; grid(g(kind, beats, [f0, f1])) ; cn(beat=n)
# Look (as S1-S3): the dream (clones with the imagined parents) is warm daylight / golden, no grade; the real world is red-moonlit night
# (grade night + red_glow); Kurama's seal space is its own look.  Memories of the real pre-moon fight use `memory`.
# THE RELAY RHYME: the pre-moon failure is replayed in b015-b018 with segment 1's own failure frames in segment 1's order
# (S1 b081-b087: kunai nr_0706 -> Sasuke nr_2968 -> finger nr_2641 -> the jump nr_0635 / nr_3153 -> knocked away nr_3133 -> the unused
# sun palm nr_0445); the payoff b200-b206 cuts the SAME frames in the same order, faster, gold surge/impact, and lands on A08 (sc_0361).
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
GOLD = [SG(0.0, ramp=0.2, glow=0.7), I(0.05, k=0.8)]                         # the relay payoff: gold surge + impact on every landing cut
RG = {"vfx": ["red_glow"]}                     # red moonlight (the real world)
D = {"grade": None}                            # frames that are already night / golden: no extra grade
NR = dict(grade=N, **RG)                       # real world, graded
DR = dict(D, **RG)                             # real world, already dark / golden source
HOLD = {"cam_amp": 0.45}                       # music drop: held, near-still (real frames)
SOFT = {"cam_amp": 1.0}                        # sc_ composites (soft): never below 1.0 (S3 froze at 0.3 / 0.5)

W_["extra_who"] = sorted(set(W_.get("extra_who", [])) | {"madara", "hagoromo", "zetsu", "villagers", "naruto_clones", "fukasaku",
                                                           "hiruzen", "hinata"})
W_["speaker_who"].update({"SAKURA": ["sakura"], "SASUKE": ["sasuke"], "KAKASHI": ["kakashi"], "KURAMA": ["kurama"],
                          "CLONE": ["naruto_clones", "naruto"], "NARUTO": ["naruto", "naruto_clones"], "MADARA": ["madara"],
                          "HAGOROMO": ["hagoromo"]})
W_["mention"].pop("pain", None)                # no Pain in this segment
W_["mention"].update({"madara": r"\bmadara\b", "hagoromo": r"\bhagoromo\b", "zetsu": r"\bzetsu\b", "hinata": r"\bhinata\b",
                      "hiruzen": r"\bthird hokage\b"})
C["end_scene"] = {"layout": "right"}           # end cards on the right: Black Zetsu sinks into the ground on the left (b212-b214)

# ============================================================ XIII  HE FINDS THE MISSING BEAT: the failure replayed; the missing beat found
cn(b001=2)                                                                   # follows the chapter card
pin("b001#0", "nr_3163", (0.5, 0.5, 1.15), **DR, power=RAY(0.2, k=0.4))
pin("b001#1", "nr_3175", (0.5, 0.5, 1.05), **DR, power=SH(0.1, k=8))
pin("b002#0", "nr_2992", (0.5, 0.9, 1.55), **NR, power=SH(0.0, k=10))      # chin above the caption band (S3 fix L2)
pin("b003#0", "nr_2380", (0.5, 0.45, 1.05))
duo("b004#0", "side", ("nr_3034", (0.5, 0.45, 1.2), "NARUTO", N), ("nr_2649", (0.45, 0.6, 1.2), None, N), react=0.5)
cuts("b005", [0, .5, 1])                                                     # spike: turn
pin("b005#0", "nr_2506", (0.5, 0.45, 1.1), **NR, power=[IW(0.0), SH(0.0, k=10)])
pin("b005#1", "nr_3112", (0.5, 0.45, 1.25), **DR, power=MEM(0.1))          # the jump that cost them Madara: the real war
pin("b006#0", "nr_2787", (0.5, 0.42, 1.15), **NR)                          # "Tch." (no eye line: plain eyes)
cn(b007=2)
pin("b007#0", "nr_0669", (0.2, 0.4, 2.0), power=MEM(0.1))                   # the marked kunai in the floor
pin("b007#1", "nr_3120", (0.5, 0.45, 1.05), **DR)                            # Six Paths Madara
pin("b008#0", "nr_0959", (0.5, 0.5, 1.1))
pin("b009#0", "nr_0349", (0.5, 0.5, 1.1), **NR, power=SP(0.0))
cuts("b010", [0, tickf("b010"), 1])                                          # tick 806,900 (Kurama)
pin("b010#0", "nr_2375", (0.5, 0.45, 1.1), power=CH(0.1, k=5))
pin("b010#1", "nr_2830", (0.5, 0.5, 1.1), **NR, power=TK())
pin("b011#0", "nr_2513", (0.5, 0.5, 1.2), **NR, power=SG(0.4, ramp=0.6, glow=0.3))
pin("b012#0", "nr_2789", (0.5, 0.4, 1.25), **NR)
cuts("b013", [0, .5, 1])
pin("b013#0", "nr_2727", (0.5, 0.5, 1.05))
pin("b013#1", "nr_2517", (0.5, 0.45, 1.2))
pin("b014#0", "nr_3039", (0.5, 0.5, 1.1), **DR, power=MEM(0.1))            # the real fight, before the moon
# --- the failure, replayed (S1's frames, S1's order) ---
pin("b015#0", "nr_0706", (0.5, 0.5, 1.1), power=[SP(0.0), MEM(0.1)])       # kunai to Madara's right
pin("b015#1", "nr_2968", (0.5, 0.5, 1.05), power=MEM(0.1))                 # Sasuke takes the left
pin("b016#0", "nr_2641", (0.5, 0.4, 1.1), power=[I(0.0), SH(0.0, k=10), MEM(0.1)])   # WATCH MY FINGER!
cuts("b017", [0, .33, .66, 1])
pin("b017#0", "nr_0635", (0.5, 0.5, 1.2), power=[SP(0.0), MEM(0.1)])       # he jumps to his mark ...
pin("b017#1", "nr_3153", (0.3, 0.4, 1.3), power=[I(0.0), MEM(0.1)])        # ... at Madara ...
pin("b017#2", "nr_0445", (0.45, 0.5, 1.25), **DR, power=[SEAL("gold"), MEM(0.1)])   # ... the palm brushes the cloak
pin("b018#0", "nr_3133", (0.5, 0.5, 1.05), power=[IW(0.0), SH(0.0, k=14), MEM(0.2)])   # spike: fight (knocked away)
pin("b019#0", "nr_3026", (0.5, 0.45, 1.15), power=SH(0.0, k=10))
pin("b020#0", "nr_2803", (0.5, 0.5, 1.05))
pin("b021#0", "nr_1182", (0.5, 0.6, 1.15))
pin("b022#0", "nr_2731", (0.8, 0.35, 1.9))
pin("b023#0", "nr_0749", (0.5, 0.85, 1.4))
pin("b024#0", "nr_3022", (0.5, 0.42, 1.15))
cn(b025=2)
pin("b025#0", "nr_0792", (0.5, 0.5, 1.1))
pin("b025#1", "nr_0679", (0.5, 0.5, 1.1), power=SP(0.0))
pin("b026#0", "nr_0685", (0.45, 0.5, 1.15), power=RAY(0.2, k=0.4))
cn(b027=2)
pin("b027#0", "nr_0921", (0.5, 0.5, 1.1), power=SP(0.0))
pin("b027#1", "nr_0658", (0.45, 0.5, 1.15))
pin("b028#0", "nr_2463", (0.5, 0.64, 1.25), power=SH(0.1, k=8))
cuts("b029", [0, .5, 1])                                                     # spike: fight
pin("b029#0", "nr_1082", (0.5, 0.5, 1.1), power=[I(0.0), SH(0.0, k=10)])
pin("b029#1", "nr_2684", (0.5, 0.45, 1.1), power=I(0.0, k=0.7))
pin("b030#0", "nr_2683", (0.5, 0.35, 1.15), power=SH(0.0, k=10))
pin("b031#0", "nr_0639", (0.3, 0.42, 1.3))
pin("b032#0", "nr_1589", (0.5, 0.5, 1.1), power=SG(0.3, ramp=0.5, glow=0.4))
pin("b033#0", "nr_1749", (0.5, 0.45, 1.15), power=SG(0.2, ramp=0.4, glow=0.4))
cuts("b034", [0, .5, 1])                                                     # spike: reveal (the mark)
pin("b034#0", "nr_0669", (0.5, 0.5, 1.1), power=RAY(0.3, k=0.4))
pin("b034#1", "nr_0636", (0.45, 0.55, 1.2), power=SG(0.3, ramp=0.5, glow=0.3))
pin("b035#0", "nr_0823", (0.5, 0.6, 1.1))
pin("b036#0", "nr_3010", (0.5, 0.5, 1.05), **DR)
pin("b037#0", "nr_3023", (0.5, 0.42, 1.2), **NR)
pin("b038#0", "nr_2378", (0.4, 0.5, 1.3))
pin("b039#0", "nr_2969", (0.6, 0.6, 1.25), **NR, power=SH(0.0, k=10))
pin("b040#0", "nr_3014", (0.5, 0.5, 1.05), power=SP(0.0))
duo("b041#0", "side", ("nr_2534", (0.5, 0.45, 1.25), "CLONE"), ("nr_0797", (0.57, 0.3, 1.8), None), react=0.5)
cuts("b042", [0, .5, 1])
pin("b042#0", "nr_0678", (0.5, 0.5, 1.1), power=SP(0.0))
pin("b042#1", "nr_1087", (0.5, 0.5, 1.1), power=I(0.0, k=0.6))
pin("b043#0", "nr_1182", (0.45, 0.6, 1.18), power=SG(0.2, ramp=0.4, glow=0.3))
cn(b044=2)
pin("b044#0", "nr_2516", (0.5, 0.45, 1.2))
pin("b044#1", "nr_3024", (0.5, 0.5, 1.1), power=CH(0.1, k=5))
pin("b045#0", "nr_2528", (0.5, 0.55, 1.2))
cuts("b046", [0, .33, .66, 1])
pin("b046#0", "nr_2467", (0.4, 0.45, 1.3), power=SP(0.0))
pin("b046#1", "nr_2726", (0.5, 0.5, 1.05), power=SP(0.0))
pin("b046#2", "nr_2027", (0.5, 0.5, 1.1))
pin("b047#0", "nr_2999", (0.5, 0.7, 1.3), power=SH(0.0, k=12))
pin("b048#0", "nr_2485", (0.5, 0.45, 1.3), power=SP(0.0))
pin("b049#0", "nr_3025", (0.5, 0.45, 1.2), power=[IW(0.0), SH(0.0, k=12)])
grid(g("real", "b050", [0, .35]), g("g9", "b050", [.35, tickf("b050")]), g("real", "b050", [tickf("b050"), 1]))   # tick 839,900
pin("b050#0", "nr_1853", (0.5, 0.5, 1.05), **NR, power=CH(0.1, k=5))
pin("b050#2", "nr_3023", (0.5, 0.4, 1.3), **NR, power=TK())
pin("b051#0", "nr_2513", (0.5, 0.45, 1.3), **NR, power=SH(0.1, k=10))
pin("b052#0", "nr_3039", (0.5, 0.48, 1.12), **DR)
pin("b053#0", "nr_1250", (0.47, 0.45, 1.15), **NR)                         # his Rinnegan (1/3)
duo("b054#0", "side", ("nr_2794", (0.5, 0.42, 1.2), "NARUTO", N), ("nr_3009", (0.5, 0.45, 1.15), None, N), react=0.5)
pin("b055#0", "nr_0925", (0.45, 0.5, 1.2), **NR)                           # his own Mangekyo (never the Eternal one)
cuts("b056", [0, .5, 1])
pin("b056#0", "nr_3132", (0.5, 0.5, 1.1), **DR)
pin("b056#1", "nr_3121", (0.6, 0.5, 1.3), **DR, power=CH(0.1, k=5))
pin("b057#0", "nr_1029", (0.5, 0.42, 1.2), **NR)
pin("b058#0", "nr_1331", (0.45, 0.45, 1.0), **NR, **HOLD, power=RAY(0.8, k=0.3))   # spike quote + music drop: held

# ============================================================ XIV  THE MAN BEHIND THE MOON: Madara awake, Black Zetsu shown (never voiced)
pin("b059#0", "nr_3156", (0.5, 0.5, 1.15), **DR, power=RAY(0.3, k=0.4))
cuts("b060", [0, .5, 1])
pin("b060#0", "nr_3160", (0.5, 0.5, 1.05), **NR)
pin("b060#1", "nr_3116", (0.5, 0.5, 1.05), **NR)
pin("b061#0", "nr_2991", (0.5, 0.5, 1.1), **DR, power=CH(0.1, k=4))      # his Rinnegan looks at them
pin("b062#0", "nr_2912", (0.25, 0.45, 1.6), **NR)                          # Sasuke's half of the frame
cuts("b063", [0, .5, 1])
pin("b063#0", "nr_3120", (0.5, 0.5, 1.1), **DR)                            # Six Paths Madara on the roots
pin("b063#1", "nr_3161", (0.5, 0.5, 1.05), **NR)
cuts("b064", [0, .5, 1])
pin("b064#0", "nr_3135", (0.5, 0.5, 1.05), **NR)
pin("b064#1", "nr_3168", (0.5, 0.5, 1.05), **NR)
pin("b065#0", "nr_2918", (0.5, 0.45, 1.1), **DR)
cuts("b066", [0, .5, 1])                                                     # spike: reveal
pin("b066#0", "nr_0925", (0.5, 0.5, 1.15), **NR, power=RAY(0.2, k=0.35))
pin("b066#1", "nr_2915", (0.22, 0.45, 1.7), **DR, power=CH(0.1, k=5))     # the black shape (Zetsu's black half only)
pin("b067#0", "nr_2787", (0.5, 0.42, 1.25), **NR)
pin("b068#0", "nr_3118", (0.5, 0.5, 1.05), **DR, power=MEM(0.1))          # it forced Obito to bring Madara back
pin("b069#0", "nr_3132", (0.45, 0.55, 1.3), **DR)
pin("b070#0", "nr_2992", (0.45, 0.9, 1.55), **NR, power=SH(0.0, k=10))
duo("b071#0", "side", ("nr_2381", (0.5, 0.5, 1.1), "KURAMA"), ("nr_3112", (0.45, 0.5, 1.6), None, N), react=0.45)
pin("b072#0", "nr_3151", (0.5, 0.5, 1.05), power=MEM(0.1))
pin("b073#0", "nr_3176", (0.5, 0.42, 1.05), power=MEM(0.1))
pin("b074#0", "nr_3155", (0.5, 0.5, 1.05), power=MEM(0.1))
pin("b075#0", "nr_2529", (0.5, 0.42, 1.2), **NR)
cuts("b076", [0, .5, 1])                                                     # spike: turn
pin("b076#0", "nr_2915", (0.2, 0.4, 2.0), **DR, power=CH(0.1, k=6))
pin("b076#1", "nr_3050", (0.5, 0.6, 1.2), **DR, power=SH(0.1, k=6))
pin("b077#0", "nr_1331", (0.45, 0.45, 1.05), **NR)
pin("b078#0", "nr_2463", (0.45, 0.62, 1.2), **DR, power=[IW(0.0), SH(0.0, k=12)])
pin("b079#0", "nr_2236", (0.5, 0.5, 1.1))
pin("b080#0", "nr_2682", (0.3, 0.4, 1.4))
pin("b081#0", "nr_2712", (0.278, 0.45, 1.8), power=SH(0.0, k=8))
duo("b082#0", "side", ("nr_0634", (0.72, 0.38, 1.5), "MINATO"), ("nr_2533", (0.62, 0.45, 1.3), None), react=0.5)
cuts("b083", [0, .5, 1])
pin("b083#0", "nr_0679", (0.5, 0.5, 1.2), power=SP(0.0))
pin("b083#1", "nr_0692", (0.5, 0.5, 1.1))
pin("b084#0", "nr_0921", (0.45, 0.45, 1.2), power=SP(0.0))
pin("b085#0", "nr_2683", (0.72, 0.3, 1.7), power=SH(0.0, k=10))
cuts("b086", [0, .5, 1])                                                     # spike: fight
pin("b086#0", "nr_2684", (0.4, 0.45, 1.3), power=[I(0.0), SH(0.0, k=12)])
pin("b086#1", "nr_2516", (0.5, 0.4, 1.3), power=I(0.0, k=0.6))
pin("b087#0", "nr_0598", (0.5, 0.45, 1.2), power=SH(0.1, k=8))
grid(g("real", "b088", [0, .35]), g("g9", "b088", [.35, tickf("b088")]), g("real", "b088", [tickf("b088"), 1]))   # tick 874,000
pin("b088#0", "nr_2830", (0.45, 0.5, 1.2), **NR, power=CH(0.1, k=5))
pin("b088#2", "nr_3021", (0.45, 0.4, 1.4), **NR, power=TK())
pin("b089#0", "nr_3034", (0.45, 0.4, 1.3), **NR)
pin("b090#0", "nr_3153", (0.28, 0.38, 1.7), **NR)                          # Six Paths Madara's face (left of the frame)
pin("b091#0", "nr_3141", (0.5, 0.5, 1.1), **DR)
pin("b092#0", "nr_2969", (0.55, 0.6, 1.2), **NR, power=[IW(0.0), SH(0.0, k=12)])
pin("b093#0", "nr_3185", (0.5, 0.5, 1.1), **DR)                            # "out of a fire"
pin("b094#0", "nr_2794", (0.5, 0.42, 1.15), **NR)
cuts("b095", [0, .5, 1])
pin("b095#0", "nr_2991", (0.5, 0.5, 1.25), **DR)
pin("b095#1", "nr_3121", (0.5, 0.5, 1.05), **DR, power=CH(0.1, k=5))
pin("b096#0", "nr_0925", (0.5, 0.45, 1.3), **NR)
pin("b097#0", "nr_1250", (0.55, 0.45, 1.3), **NR, power=SH(0.2, k=5))     # his Rinnegan (2/3): the strain
duo("b098#0", "side", ("nr_2666", (0.4, 0.45, 1.3), "SAKURA", N), ("nr_3009", (0.5, 0.4, 1.3), None, N), react=0.5)
pin("b099#0", "nr_1325", (0.5, 0.45, 1.15), **NR)                          # "Leave it." (no eye line)
cuts("b100", [0, .5, 1])
pin("b100#0", "nr_3175", (0.45, 0.45, 1.2), **DR)
pin("b100#1", "nr_0635", (0.5, 0.5, 1.3), power=MEM(0.1))
pin("b101#0", "nr_3026", (0.5, 0.42, 1.25), **NR, power=[IW(0.0), SH(0.0, k=12)])
pin("b102#0", "nr_0991", (0.5, 0.45, 1.2), power=SG(0.3, ramp=0.6, glow=0.3))
pin("b103#0", "nr_2382", (0.5, 0.45, 1.2))
pin("b104#0", "nr_3118", (0.65, 0.65, 1.6), **DR)                          # the black coat and hands (its host's face out of frame)
pin("b105#0", "nr_2649", (0.45, 0.6, 1.2), **NR, power=SH(0.0, k=8))
pin("b106#0", "nr_2342", (0.5, 0.72, 1.7), **DR, power=SH(0.1, k=10))
grid(g("g6", "b107", [0, 1]))
pin("b108#0", "nr_2517", (0.4, 0.45, 1.35), power=SP(0.0))
cuts("b109", [0, .33, .66, 1])
pin("b109#0", "nr_3014", (0.45, 0.45, 1.25), power=SP(0.0))
pin("b109#1", "nr_2727", (0.5, 0.5, 1.2), power=I(0.0, k=0.6))
pin("b109#2", "nr_0792", (0.55, 0.55, 1.35))                                # the fourth one never moves
pin("b110#0", "nr_2528", (0.5, 0.5, 1.3), **HOLD)
cuts("b111", [0, .3, .62, 1])                                                # the four-shadow drill FAILS
pin("b111#0", "nr_2726", (0.55, 0.45, 1.3), power=SP(0.0))
pin("b111#1", "nr_3133", (0.4, 0.5, 1.3), power=[IW(0.0), SH(0.0, k=16), CH(0.1, k=8)])   # the waiting shadow turns: knocked away
pin("b111#2", "nr_2999", (0.45, 0.7, 1.4), power=SH(0.0, k=12))
pin("b112#0", "nr_0696", (0.45, 0.5, 1.1))
pin("b113#0", "nr_2533", (0.62, 0.45, 1.3))
cuts("b114", [0, tickf("b114"), 1])                                          # tick 912,400 (Kurama)
pin("b114#0", "nr_1189", (0.5, 0.5, 1.1), **D, power=CH(0.1, k=5))
pin("b114#1", "sc_0302", **DR, **SOFT, power=TK())
pin("b115#0", "nr_2648", (0.5, 0.68, 2.2), **NR)
pin("b116#0", "nr_2513", (0.5, 0.42, 1.35), **NR, power=SH(0.1, k=8))
duo("b117#0", "side", ("nr_2379", (0.5, 0.28, 1.9), "KURAMA"), ("nr_2912", (0.25, 0.45, 1.6), None, N), react=0.45)
cuts("b118", [0, .5, 1])
pin("b118#0", "nr_2991", (0.5, 0.5, 1.15), **DR, power=CH(0.1, k=4))
pin("b118#1", "nr_1988", (0.5, 0.5, 1.1), **NR)
pin("b119#0", "nr_3156", (0.62, 0.5, 1.6), **DR, power=SH(0.2, k=6))
cuts("b120", [0, .5, 1])
pin("b120#0", "nr_3135", (0.55, 0.5, 1.25), **NR, power=SH(0.0, k=6))
pin("b120#1", "nr_3160", (0.5, 0.5, 1.2), **NR)
duo("b121#0", "side", ("nr_2665", (0.6, 0.45, 1.2), "KAKASHI", N), ("nr_3026", (0.5, 0.45, 1.3), None, N), react=0.5)
pin("b122#0", "nr_3118", (0.55, 0.7, 1.7), **DR, power=CH(0.1, k=4))
pin("b123#0", "nr_1331", (0.5, 0.5, 1.1), **NR)
pin("b124#0", "nr_3116", (0.55, 0.5, 1.15), **NR, **HOLD, power=RAY(0.8, k=0.3))   # spike quote + music drop: held

# ============================================================ XV  DINNER'S GETTING COLD: the sleepers; the last dinner; A07
cuts("b125", [0, .5, 1])
pin("b125#0", "nr_3162", (0.5, 0.5, 1.05), **NR)
pin("b125#1", "nr_3179", (0.5, 0.45, 1.1), **NR)                           # Hinata in her cocoon
pin("b126#0", "nr_1307", (0.5, 0.45, 1.1), **NR, power=SG(0.4, ramp=0.6, glow=0.3))   # Neji alive beside Hinata
pin("b127#0", "nr_2546", (0.5, 0.45, 1.1), **NR)                           # Jiraiya alive, smiling
cuts("b128", [0, .5, 1])
pin("b128#0", "nr_3093", (0.5, 0.45, 1.1), **DR)                           # Itachi alive, calm
pin("b128#1", "nr_0702", (0.5, 0.4, 1.1), **NR)                            # the Third in his robes
pin("b129#0", "nr_2407", (0.5, 0.45, 1.1), **NR)                           # Obito, white hair
pin("b130#0", "nr_2794", (0.5, 0.42, 1.2), **NR)
duo("b131#0", "side", ("nr_2382", (0.5, 0.45, 1.15), "KURAMA"), ("nr_3010", (0.5, 0.45, 1.5), None, N), react=0.45)
pin("b132#0", "sc_0302", **DR, **SOFT, power=SG(0.3, ramp=0.6, glow=0.4))
cuts("b133", [0, .5, 1])
pin("b133#0", "nr_2224", (0.5, 0.5, 1.1))
pin("b133#1", "nr_2803", (0.45, 0.6, 1.3))
pin("b134#0", "nr_2681", (0.5, 0.48, 1.15))
pin("b135#0", "nr_3008", (0.5, 0.5, 1.1), power=RAY(0.3, k=0.35))
pin("b136#0", "nr_0714", (0.28, 0.45, 1.8))                                 # the kitchen (Minato only: Kushina at right is cropped out)
pin("b137#0", "nr_1430", (0.5, 0.4, 1.2))
pin("b138#0", "nr_1749", (0.5, 0.42, 1.3), power=SG(0.2, ramp=0.4, glow=0.3))
pin("b139#0", "nr_0749", (0.5, 0.8, 1.35))
pin("b140#0", "nr_0634", (0.6, 0.42, 1.2))                                   # Minato beside him (dream)
pin("b141#0", "nr_1515", (0.5, 0.5, 1.1), power=RAY(0.3, k=0.3))
pin("b142#0", "sc_0341", **D, **SOFT)                                        # S3's A06: his face before the warm light
pin("b143#0", "nr_0681", (0.6, 0.45, 1.3))                                  # Kushina's arms around him
pin("b144#0", "nr_0711", (0.5, 0.45, 1.15), power=SG(0.4, ramp=0.6, glow=0.3))
pin("b145#0", "nr_2789", (0.48, 0.4, 1.35))
pin("b146#0", "nr_1009", (0.6, 0.45, 1.2))
pin("b147#0", "nr_0903", (0.25, 0.45, 1.6))                                 # Kushina (left of the frame)
duo("b148#0", "side", ("nr_2534", (0.5, 0.42, 1.4), "CLONE"), ("nr_1325", (0.5, 0.4, 1.3), None), react=0.5)
pin("b149#0", "nr_1159", (0.5, 0.45, 1.1), power=SH(0.1, k=6))
pin("b150#0", "nr_2854", (0.7, 0.45, 2.0))
pin("b151#0", "nr_0914", (0.5, 0.5, 1.1))
pin("b152#0", "nr_3163", (0.5, 0.5, 1.25), **DR)
grid(g("g9", "b153", [0, 1]))
cuts("b154", [0, tickf("b154"), 1])                                          # tick 953,200 (Kurama)
pin("b154#0", "nr_2375", (0.5, 0.5, 1.2), power=CH(0.1, k=5))
pin("b154#1", "nr_2529", (0.5, 0.45, 1.3), **NR, power=TK())
pin("b155#0", "nr_2342", (0.5, 0.7, 1.65), **DR, power=SH(0.1, k=10))
duo("b156#0", "side", ("nr_2380", (0.45, 0.4, 1.3), "KURAMA"), ("nr_2474", (0.6, 0.4, 1.2), None, N), react=0.45)
pin("b157#0", "nr_1029", (0.5, 0.42, 1.25), **NR)
pin("b158#0", "nr_2648", (0.52, 0.7, 2.5), **NR)                            # her hands and the green glow only
cuts("b159", [0, .5, 1])
pin("b159#0", "nr_1870", (0.55, 0.42, 1.3), power=RAY(0.2, k=0.35))
pin("b159#1", "nr_0636", (0.5, 0.6, 1.3))
pin("b160#0", "nr_0823", (0.5, 0.6, 1.2))
pin("b161#0", "nr_3022", (0.5, 0.45, 1.2))
cuts("b162", [0, .6, 1])
pin("b162#0", "nr_0797", (0.6, 0.35, 1.4))
pin("b162#1", "nr_0679", (0.6, 0.5, 1.3), power=[SP(0.0), I(0.1, k=0.6)])
cuts("b163", [0, .33, .66, 1])                                               # spike: fight (the last drill works)
pin("b163#0", "nr_2485", (0.5, 0.45, 1.2), power=I(0.0, k=0.7))
pin("b163#1", "nr_0639", (0.3, 0.4, 1.5))
pin("b163#2", "nr_0445", (0.5, 0.45, 1.4), power=SEAL("gold"))
pin("b164#0", "nr_2528", (0.5, 0.5, 1.25), power=[SG(0.0, ramp=0.3, glow=0.5), SH(0.0, k=10)])
duo("b165#0", "side", ("nr_1182", (0.5, 0.6, 1.2), "MINATO"), ("nr_2681", (0.5, 0.48, 1.2), None), react=0.5)
cuts("b166", [0, .55, 1])
pin("b166#0", "nr_2224", (0.4, 0.5, 1.2))
pin("b166#1", "nr_3008", (0.6, 0.5, 1.3))
pin("b167#0", "nr_0813", (0.45, 0.42, 1.12), power=RAY(0.3, k=0.4))        # spike quote: "Dinner's getting cold."
pin("b168#0", "nr_0696", (0.45, 0.5, 1.15))
pin("b169#0", "sc_0360", **D, **SOFT, power=RAY(0.4, k=0.3))                # SCENE A07: the warm doorway (spike reveal)
pin("b170#0", "nr_3034", (0.5, 0.4, 1.2))
pin("b171#0", "nr_0903", (0.25, 0.42, 1.7))
pin("b172#0", "sc_0341", **D, **SOFT)                                        # S3's A06: his face before the warm light
pin("b173#0", "nr_3038", (0.5, 0.5, 1.1))
pin("b174#0", "nr_0634", (0.7, 0.4, 1.4), cam_amp=0.6)
pin("b175#0", "nr_0255", (0.5, 0.5, 1.1))
pin("b176#0", "nr_2378", (0.5, 0.45, 1.15))
pin("b177#0", "nr_3023", (0.48, 0.38, 1.35), **NR, power=SG(0.6, ramp=0.6, glow=0.4))   # spike quote

# ============================================================ XVI  ONE MILLION YEARS: the last cohort, the relay lands, the world wakes
grid(g("real", "b178", [0, .45]), g("g16z", "b178", [.45, 1]))
pin("b178#0", "nr_3163", (0.5, 0.5, 1.1), **DR, power=RAY(0.3, k=0.35))
cuts("b179", [0, .5, 1])
pin("b179#0", "nr_3121", (0.4, 0.5, 1.3), **DR, power=CH(0.1, k=5))
pin("b179#1", "nr_0658", (0.45, 0.5, 1.3), **NR)                           # the marked kunai in his hand
pin("b180#0", "nr_3120", (0.5, 0.5, 1.2), **DR, power=CH(0.1, k=4))
pin("b181#0", "nr_2915", (0.2, 0.42, 1.8), **DR)                           # it goes still, reads the danger
pin("b182#0", "nr_2916", (0.3, 0.5, 1.6), **DR)                            # it pours down into the roots
cuts("b184", [0, .5, 1])                                                     # spike: turn (six worlds)
pin("b184#0", "nr_3176", (0.5, 0.42, 1.1), power=MEM(0.1))
pin("b184#1", "nr_3135", (0.5, 0.6, 1.3), **NR, power=SH(0.1, k=6))
pin("b183#0", "nr_2787", (0.5, 0.42, 1.2), **NR)
pin("b185#0", "nr_2506", (0.5, 0.45, 1.15), **NR, power=[IW(0.0), SH(0.0, k=12)])
pin("b186#0", "nr_1803", (0.5, 0.45, 1.15), **NR, power=SH(0.0, k=8))
cuts("b187", [0, .5, 1])
pin("b187#0", "nr_3024", (0.45, 0.45, 1.3), **NR, power=SP(0.0))
pin("b187#1", "nr_2648", (0.55, 0.65, 2.2), **NR)
duo("b188#0", "side", ("nr_1029", (0.5, 0.42, 1.25), "SAKURA", N), ("nr_2463", (0.45, 0.62, 1.2), None, N), react=0.5)
pin("b189#0", "nr_2912", (0.22, 0.4, 1.8), **NR, power=SH(0.0, k=8))
pin("b190#0", "nr_2992", (0.55, 0.9, 1.6), **NR, power=[IW(0.0), SH(0.0, k=14)])
pin("b191#0", "nr_2803", (0.45, 0.55, 1.25))                                  # the dark field (dream)
pin("b192#0", "nr_2534", (0.5, 0.42, 1.2))
duo("b193#0", "side", ("nr_3025", (0.5, 0.45, 1.15), "KURAMA"), ("nr_2342", (0.5, 0.7, 1.6), None), react=0.45)
pin("b194#0", "nr_2529", (0.5, 0.45, 1.35), **NR)
cuts("b195", [0, .5, 1])                                                     # music drop: held, near-still
pin("b195#0", "nr_2969", (0.6, 0.62, 1.3), **NR, **HOLD)                  # he closes his hand
pin("b195#1", "nr_2830", (0.5, 0.5, 1.3), **NR, **HOLD)                   # twenty-six hundred clones coming home
cuts("b196", [0, tickf("b196"), 1])                                          # THE tick: 1,000,000 (slam on the cut)
pin("b196#0", "nr_1853", (0.5, 0.5, 1.1), **NR, transition_in="cut", power=[I(0.0, k=0.9, flash=0), SH(0.0, k=16)])   # no white frame on the final tick (brief)
pin("b196#1", "sc_0301", **DR, **SOFT, power=[SG(0.1, ramp=0.2, glow=1.0), I(0.5, k=0.8), SH(0.5, k=10)])
pin("b197#0", "nr_2533", (0.6, 0.4, 1.45))
duo("b198#0", "side", ("nr_2789", (0.5, 0.4, 1.25), "NARUTO", N), ("nr_1325", (0.5, 0.42, 1.25), None, N), react=0.5)
pin("b199#0", "nr_3009", (0.5, 0.45, 1.15), **NR)                           # "Same signal." eyes shut ... (they open at b204)
# --- the payoff: the same frames, the same order, faster, gold ---
cuts("b200", [0, .33, .66, 1])                                               # SCENE (relay mirror) in real frames
pin("b200#0", "nr_0706", (0.5, 0.5, 1.15), **NR, power=[SP(0.0)] + GOLD)    # same kunai to the right
pin("b200#1", "nr_2968", (0.5, 0.5, 1.1), **NR, power=GOLD)                 # Sasuke to the left
pin("b200#2", "nr_2683", (0.5, 0.35, 1.2), **NR, power=GOLD)                # three copies catch them
cuts("b201", [0, .45, 1])
pin("b201#0", "nr_3153", (0.32, 0.35, 1.5), **NR, power=MEM(0.1))             # "Before the moon, Naruto jumped right here."
pin("b201#1", "nr_3022", (0.5, 0.42, 1.2), **NR, **HOLD)                    # his feet stay still
pin("b202#0", "nr_2506", (0.5, 0.45, 1.35), **NR, **HOLD)                   # "Not yet."
cuts("b203", [0, .5, 1])                                                     # spike: fight (the commit, pinned)
pin("b203#0", "nr_3133", (0.5, 0.5, 1.1), **NR, power=[I(0.0), SH(0.0, k=14)])
pin("b203#1", "nr_2684", (0.5, 0.45, 1.15), **NR, power=GOLD)
pin("b204#0", "nr_1250", (0.47, 0.45, 1.2), **NR, power=SG(0.1, ramp=0.3, glow=0.5))   # his Rinnegan (3/3): the same opening
pin("b204#1", "nr_2641", (0.5, 0.4, 1.15), **NR, power=GOLD)                 # the finger goes up
pin("b205#0", "nr_0635", (0.5, 0.5, 1.25), **NR, power=[SP(0.0)] + GOLD)     # Naruto flashes to his mark
pin("b205#1", "nr_3039", (0.5, 0.5, 1.15), **DR, power=[SP(0.0)] + GOLD)     # Sasuke swaps to his
pin("b206#0", "sc_0361", **D, **SOFT, transition_in="cut", vfx=["red_glow"], power=[SG(0.0, ramp=0.15, glow=0.75), I(0.1, k=0.8, flash=1), SH(0.1, k=12)])   # SCENE A08 (spike reveal)
pin("b206#1", "nr_0445", (0.4, 0.55, 1.15), **DR, power=[SEAL("gold"), I(0.0, k=0.9)])   # sun palm (the one that stayed unused)
pin("b206#2", "nr_1589", (0.5, 0.5, 1.2), **NR, power=[SG(0.0, ramp=0.2, glow=0.6), I(0.0, k=0.8)])   # both palms: no gap
cuts("b207", [0, .5, 1])
pin("b207#0", "nr_3156", (0.5, 0.5, 1.2), **DR, power=[I(0.0, k=0.9), SH(0.0, k=14)])
pin("b207#1", "nr_0983", (0.5, 0.5, 1.1), power=SG(0.1, ramp=0.4, glow=0.6))
pin("b208#0", "nr_1175", (0.5, 0.5, 1.1), power=[SG(0.0, ramp=0.4, glow=0.6), SH(0.1, k=8)])
cuts("b209", [0, .5, 1])                                                     # spike: reveal (the rat sign; the moon goes dark)
pin("b209#0", "nr_3055", (0.5, 0.5, 1.1), **DR, power=[SG(0.1, ramp=0.4, glow=0.7), RAY(0.2, k=0.4)])
pin("b209#1", "nr_1923", (0.5, 0.5, 1.2), **DR, power=CH(0.1, k=4))
pin("b210#0", "nr_3162", (0.5, 0.5, 1.1), **NR, power=RAY(0.2, k=0.35))     # the cocoons split
pin("b210#1", "nr_0549", (0.5, 0.45, 1.1), power=SG(0.1, ramp=0.5, glow=0.4))   # Neji wakes (alive)
pin("b210#2", "nr_1328", (0.5, 0.45, 1.1), **NR)                           # Obito breathes
cuts("b211", [0, .5, 1])
pin("b211#0", "nr_1870", (0.5, 0.45, 1.15), power=SG(0.2, ramp=0.6, glow=0.4))   # sunrise: the world is awake
pin("b211#1", "nr_1749", (0.5, 0.45, 1.2))
pin("b212#0", "nr_2916", (0.28, 0.48, 1.7), **DR)                            # END SCENE (held to the end): Black Zetsu still free
