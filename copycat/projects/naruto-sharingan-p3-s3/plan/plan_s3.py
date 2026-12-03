# Picture plan, naruto-sharingan-p3-s3 (1,000 IZANAGI, segment 3; exec'd by gen_s3.py).
#   S(frame, u, v, zoom, grade, power=..)   u, v = CENTRE of the window (source fractions)
#   NS(ns_frame, zoom, grade, ..)  a face shot centred on the Sharingan (left eye, viewer's right)   E(..)  the eye itself, close
#   B(beat, shot, shot..)  one beat = n equal cuts     D(key, variant, a, b, c, react=, absorb=[..])   duo / trio
#   G(beat, ('g9', f0, f1), ('real', f0, f1, S(..)))   grid / real-cut run on one beat;  CUTS(beat, [fractions], shots..)
# THE EYE: Shisui's Sharingan in Naruto's LEFT eye.  760 / 700 (b001-b066) = dim 0.2 frames; 640 / 580 (b067-b115) = dim 0.4;
# 520 / 460 / 400 (b116-b206) = dim 0.6.  One step of each base series per segment.  Plain nr_ Naruto frames only with the eyes
# shut or hidden (clones in the distance, hands, eyes closed).  izanagi on every rewind; dim where the script names the price.
import json as _j
_SC = _j.load(open(P / "script.json"))
_ORD = [b["id"] for ch in _SC["chapters"] for b in ch["beats"]]
_TB = {b["id"]: b for b in TIM["beats"]}
_CARD = {c["chapter"]: c for c in TIM["cards"]}
_CHOF = {b["id"]: ch["id"] for ch in _SC["chapters"] for b in ch["beats"]}
_TICK = {c["beat"]: c for c in TIM["counters"]}
M = "mist"


def span(b):
    i = _ORD.index(b)
    s = 0.0 if i == 0 else _TB[b]["start"]
    if i + 1 < len(_ORD):
        nb = _ORD[i + 1]
        e = _CARD[_CHOF[nb]]["start"] if _CHOF[nb] != _CHOF[b] else _TB[nb]["start"]
    else:
        e = TIM["duration"]
    return s, e


def frac(b, t):
    s, e = span(b)
    return round(min(0.97, max(0.03, (t - s) / (e - s))), 4)


def tickf(b):                       # cut 0.15 s before the drums start to roll
    return frac(b, _TICK[b]["roll_start"] - 0.15)


def CUTS(b, fr, *shots):
    assert len(fr) == len(shots) + 1, b
    G(b, *[("real", fr[i], fr[i + 1], s) for i, s in enumerate(shots)])


EYE = {"ns_0201": (.5836, .4065, 75), "ns_0202": (.5604, .3833, 31), "ns_0203": (.5875, .475, 30), "ns_0204": (.5573, .3157, 30),
       "ns_0205": (.5736, .367, 30), "ns_0206": (.4957, .4811, 10.5), "ns_0207": (.468, .4265, 37), "ns_0208": (.7455, .349, 10),
       "ns_0209": (.6822, .298, 16), "ns_0210": (.2686, .5408, 12), "ns_0211": (.641, .416, 21.5), "ns_0212": (.54, .4785, 19.5),
       "ns_0213": (.7395, .258, 27), "ns_0232": (.5005, .251, 24), "ns_0239": (.574, .343, 30), "ns_0240": (.659, .383, 31),
       "ns_0254": (.675, .375, 31)}
DIMOF = {"ns_0313": "ns_0203", "ns_0301": "ns_0201", "ns_0319": "ns_0207", "ns_0233": "ns_0232", "ns_0214": "ns_0211",
         "ns_0307": "ns_0202", "ns_0325": "ns_0204",                                                         # 0.2
         "ns_0332": "ns_0205", "ns_0221": "ns_0212", "ns_0350": "ns_0209", "ns_0356": "ns_0210", "ns_0338": "ns_0206",  # 0.4
         "ns_0243": "ns_0239", "ns_0249": "ns_0240", "ns_0228": "ns_0213", "ns_0345": "ns_0208", "ns_0257": "ns_0254",        # 0.6
         "ns_0244": "ns_0239", "ns_0250": "ns_0240", "ns_0229": "ns_0213", "ns_0258": "ns_0254"}        # 0.8 (after Kirin, matches s4 at 400)


def _win_h(a, z):
    w, h = VD[a]
    return min(1.0, (9 / 16) / (h / w)) / z


def NSc(a, z=1.4, du=0.0, ey=0.38):
    """window centre that puts the left eye at output height ey (chin clear of the caption band)."""
    x, y, _ = EYE[DIMOF[a]]
    return round(x + du, 4), round(y + (0.5 - ey) * _win_h(a, z), 4)


def NS(a, z=1.4, g=None, du=0.0, ey=0.38, **kw):
    u, v = NSc(a, z, du, ey)
    return S(a, u, v, z, g, **kw)


def E(a, z=2.3, g=None, **kw):      # the eye itself, big
    return NS(a, z, g, du=-0.02, ey=0.36, **kw)


def DP(a, z=1.4, sp=None, g=None, du=0.0, ey=0.38):   # duo panel tuple for an ns_ frame
    u, v = NSc(a, z, du, ey)
    return (a, u, v, z, sp, g)


def EO2(a, t=0.0, z=1.3, **kw):     # the eye flares open (red flare + ring) on the left eye of an ns_ frame
    x, y, r = EYE[DIMOF.get(a, a)]
    return dict({"kind": "eye_open", "src_at": [x, y], "r": int(max(24, min(90, r * z * 1.1))), "t": t, "dur": 0.5}, **kw)


def IZE(a, t=0.3, **kw):            # izanagi centred on the eye of an ns_ frame
    x, y, _ = EYE[DIMOF.get(a, a)]
    return IZ(t, at=(x, y), **kw)


def TICKF():                        # the counter moment after Kirin: surge + impact, the grey eye dims, no red flare
    return [GOLD(0.05, glow=0.6), IMP(0.3, k=0.6), DIM(0.1, 0.4, v1=0.3, dur=1.6)]


def TICKP(a):                       # the counter moment: surge + the eye dims a shade
    return [GOLD(0.05, glow=0.6), IMP(0.3, k=0.6), DIM(0.1, 0.4, v1=0.3, dur=1.6), EO2(a, 0.6)]


# ============================================================== CH9  IX. WHAT THE THIRD CARRIED (b001-b037), night, the Third's office
B("b001", S("0855", .5, .42, 1.15, L, camera="slow_push_in", power=RAY(0.3)), S("1054", .5, .4, 1.3, L))
B("b002", S("1265", .5, .45, 1.2, None, power=SPD(0.0)), S("0610", .5, .45, 1.1, L))
B("b003", S("0702", .5, .6, 1.35, L, camera="slow_push_in", power=RAY(0.4)), S("2351", .5, .45, 1.1, None, power=MEM(0.3)))
B("b004", NS("ns_0313", 1.45, camera="slow_push_in"))
B("b005", S("0629", .5, .45, 1.1, L), S("3053", .5, .4, 1.3, None, power=MEM(0.3)))
B("b006", S("2367", .5, .45, 1.2, None, power=RAY(0.2)), S("0776", .5, .45, 1.15, None, power=MEM(0.3)), S("2363", .5, .45, 1.3, None, power=MEM(0.2)))
CUTS("b007", [0, .3, 1], S("0690", .5, .45, 1.15, L),
     E("ns_0214", 2.0, None, power=[EO2("ns_0214", 0.4, 2.0), GOLD(0.5, glow=0.3)], camera="slow_push_in", cam_amp=0.35))
B("b008", NS("ns_0319", 1.45, power=SHK(0.4, k=4)))
B("b009", S("2650", .5, .4, 1.3, N), S("2361", .5, .4, 1.3, None, power=MEM(0.2)), S("3006", .5, .5, 1.1, None, power=MEM(0.2)), S("2364", .5, .45, 1.15, None, power=MEM(0.2)))
B("b010", S("2967", .5, .45, 1.1, L, camera="slow_push_in"))
B("b011", S("0316", .3, .45, 1.6, N, camera="slow_push_in", power=RAY(0.2)))
B("b012", S("2353", .5, .42, 1.3, None, power=MEM(0.2)), S("1627", .5, .25, 1.8, N, power=RAY(0.2)), S("1899", .5, .5, 1.1, None, camera="slow_push_in"))
B("b013", NS("ns_0233", 1.35, L, power=[IMP(0.0, k=0.5), SHK(0.1, k=8)]))
D("b014#0", "side", ("0702", .5, .62, 1.4, "HIRUZEN", L), DP("ns_0313", 1.4), react=0.5)
B("b015", S("3007", .5, .45, 1.1, None, power=MEM(0.3)), S("0626", .5, .45, 1.1, None, power=MEM(0.2)))
B("b016", S("0977", .5, .45, 1.1, None, power=MEM(0.2)), S("0944", .5, .45, 1.15, None, power=MEM(0.2, echoes=2)))
B("b017", NS("ns_0325", 1.4, L, camera="slow_push_in"))
B("b018", S("0855", .5, .4, 1.35, L, camera="slow_push_in", power=RAY(0.4)))
D("b019#0", "side", ("1054", .5, .42, 1.35, "HIRUZEN", L), ("2401", .5, .42, 1.3, None), react=0.5, power=MEM(0.4))
B("b020", S("3008", .35, .45, 1.5, None, camera="pan_rl"), S("1955", .5, .45, 1.15, None, power=MEM(0.2)), S("0653", .5, .45, 1.15, None, power=MEM(0.3)))
B("b021", E("ns_0313", 2.0, L, power=DIM(0.15, 0.5, v1=0.4), camera="slow_push_in", cam_amp=0.4))
B("b022", NS("ns_0319", 1.55))
B("b023", NS("ns_0214", 1.3, power=[IMP(0.0), SHK(0.0, k=14)]))
B("b024", S("3040", .5, .4, 1.1, N, power=SPD(0.0)))
B("b025", S("0610", .5, .45, 1.2, L), S("2238", .5, .5, 1.1, None, camera="pan_lr"))
G("b026", ("g6", 0, .6), ("real", .6, 1, S("3024", .5, .45, 1.1, None, power=SPD(0.0))))
B("b027", S("2095", .5, .45, 1.1, None, camera="pan_lr"), S("0710", .5, .5, 1.1, M, camera="slow_push_in", cam_amp=0.35))
B("b028", S("2787", .5, .4, 1.3, None, power=SHK(0.0, k=10)), S("2772", .5, .5, 1.1, N, power=[SPD(0.0), IMP(0.2)]),
  S("3090", .5, .45, 1.4, None, power=[IMP(0.0, hue="red"), CHR(0.2)]))
B("b029", S("3091", .5, .5, 1.1, None, power=CHR(0.1)), S("2410", .5, .5, 1.15, None, power=SPD(0.1)))
B("b030", NS("ns_0233", 1.45, power=SHK(0.0, k=8)))
CUTS("b031", [0, .3, 1], S("2683", .5, .45, 1.2, None, power=[IMP(0.0), SEAL(t=0.2)]),
     S("sc_0241", .5, .5, 1.0, None, power=[FL(0.0), SHK(0.0, k=16), IZ(2.6)]))
B("b032", S("sc_0241", .5, .42, 1.3, None, power=IZ(1.4)), S("sc_0241", .5, .4, 1.7, None, power=[IZ(0.6), DIM(0.1, 1.5, v1=0.25)]))
G("b033", ("real", 0, .3, S("2411", .5, .5, 1.15, None, power=IZ(0.5))), ("g9", .3, 1))
CUTS("b034", [0, tickf("b034"), 1], NS("ns_0313", 1.5),
     NS("ns_0301", 1.6, camera="slow_push_in", power=TICKP("ns_0301")))
B("b035", S("1421", .5, .45, 1.4, N, power=IMP(0.0, k=0.5)))
B("b036", NS("ns_0307", 1.35))
D("b037#0", "side", ("0837", .5, .4, 1.4, "ITACHI"), DP("ns_0319", 1.5), react=0.45)

# ============================================================== CH10  X. THE UCHIHA HIDEOUT (b038-b096), morning in the ruins
B("b038", S("3085", .5, .5, 1.05, None, power=RAY(0.0)), S("2770", .5, .5, 1.1, N, power=[SPD(0.0), IMP(0.3), SHK(0.5, k=10)]))
B("b039", S("2641", .5, .28, 1.9, None, power=SHK(0.2, k=6)))
B("b040", NS("ns_0325", 1.35))
D("b041#0", "side", ("1325", .5, .42, 1.45, "SASUKE", N), ("2860", .5, .42, 1.35, "NARUTO"), react=0.5, absorb=["b042"])
B("b043", S("3095", .5, .45, 1.3, N, power=RAY(0.2)), S("3093", .5, .42, 1.3, N, camera="slow_push_in"))
D("b044#0", "side", ("2787", .5, .38, 1.35, "SASUKE"), DP("ns_0233", 1.45, "NARUTO"), react=0.5, absorb=["b045"])
G("b046", ("g16z", 0, .6), ("real", .6, 1, S("3014", .5, .45, 1.15, None, power=SPD(0.0))))
B("b047", S("1311", .5, .5, 1.5, None, camera="slow_push_in", cam_amp=0.3))
D("b048#0", "side", ("3019", .5, .3, 1.4, "ITACHI"), DP("ns_0214", 1.35), react=0.5)
G("b049", ("real", 0, .3, S("3033", .5, .45, 1.3, N, power=[SPD(0.0), IMP(0.2)])), ("g9", .3, .75),
  ("real", .75, 1, S("2485", .5, .5, 1.1, None, power=[FL(0.0), SHK(0.0, k=10)])))
B("b050", NS("ns_0313", 1.4, power=SHK(0.0, k=6)))
B("b051", S("0837", .5, .4, 1.3, None), S("3092", .5, .45, 1.15, N, camera="slow_pull_out"))
B("b052", NS("ns_0325", 1.5, camera="slow_push_in"))
B("b053", S("2380", .5, .45, 1.15, None, camera="slow_push_in"))
B("b054", S("2781", .5, .45, 1.3, N, power=[SPD(0.0), IMP(0.3)]))
B("b055", S("2771", .5, .5, 1.1, N, power=IMP(0.1)), S("0613", .5, .5, 1.2, N, power=[SHK(0.0, k=10), CHR(0.1)]))
D("b056#0", "side", DP("ns_0319", 1.4, "NARUTO"), ("0211", .5, .3, 1.5, "ITACHI"), react=0.5, absorb=["b057"])
B("b058", S("1625", .6, .45, 2.0, None, power=IMP(0.2, hue="red")), S("2410", .5, .5, 1.3, None, power=SPD(0.0)))
B("b059", NS("ns_0233", 1.4, power=IMP(0.0)))
D("b060#0", "side", ("1311", .5, .5, 1.4, "ITACHI"), ("2912", .25, .45, 1.6, "SASUKE"), react=0.5, absorb=["b061"])
B("b062", S("3092", .5, .42, 1.3, N, camera="slow_push_in", power=SHK(3.5, k=10)))
B("b063", S("2773", .5, .5, 1.2, None, power=[IMP(0.0), SHK(0.0, k=16)]),
  NS("ns_0214", 1.4, power=[IZE("ns_0214", 0.3), IMP(0.6, k=0.6)]))
G("b064", ("g4", 0, .55), ("real", .55, 1, NS("ns_0301", 1.5, power=IZE("ns_0301", 0.4))))
B("b065", S("2641", .5, .28, 1.9, None, power=[SPD(0.0), IMP(0.2)]), S("2338", .5, .5, 1.2, None, power=FL(0.0)))
B("b066", S("2785", .5, .45, 1.5, None, power=SHK(0.0, k=5)))
CUTS("b067", [0, tickf("b067"), 1], S("3085", .5, .5, 1.1, M, camera="slow_push_in"),
     NS("ns_0332", 1.5, power=TICKP("ns_0332")))
B("b068", S("2860", .5, .42, 1.4, None))
D("b069#0", "side", ("1325", .5, .42, 1.45, "SASUKE"), DP("ns_0350", 1.4, "NARUTO"), react=0.5, absorb=["b070"])
B("b071", S("3093", .5, .42, 1.35, None, camera="slow_push_in"))
B("b072", S("1265", .5, .5, 1.3, None, camera="slow_push_in"))
B("b073", S("3087", .5, .42, 1.85, None, camera="slow_push_in", power=RAY(0.3)), S("3095", .5, .45, 1.4, N, power=CHR(0.2)))
B("b074", S("3025", .5, .45, 1.15, None, camera="slow_push_in"))
B("b075", NS("ns_0221", 1.35))
B("b076", S("0985", .5, .5, 1.3, None, power=RAY(0.2)), S("1072", .85, .45, 2.0, None, power=SPD(0.0)))
B("b077", S("2777", .5, .45, 1.05, None, power=[IMP(0.0), SHK(0.0, k=16)]), S("3033", .5, .45, 1.35, N, power=[SPD(0.0), CHR(0.3)]))
B("b078", S("1421", .5, .45, 1.4, N))
B("b079", NS("ns_0332", 1.4, camera="slow_push_in"))
B("b080", S("2781", .5, .45, 1.2, N, power=[SPD(0.0), FL(1.5)]), S("2778", .5, .5, 1.1, None, power=IMP(0.2)))
D("b081#0", "side", ("3093", .5, .42, 1.4, "ITACHI", N), ("1265", .5, .45, 1.3, "SASUKE"), react=0.5, absorb=["b082"], power=SHK(3.0, k=8))
B("b083", S("3009", .5, .45, 1.3, None, camera="slow_push_in"))
B("b084", S("2776", .85, .45, 2.0, None, camera="slow_push_in", cam_amp=0.3))
B("b085", S("2683", .5, .45, 1.3, None, power=SEAL(t=0.3)))
B("b086", S("sc_0242", .5, .5, 1.0, None, power=[IMP(0.0), SHK(0.2, k=10)]))
B("b087", S("sc_0242", .5, .42, 1.3, None, power=IZ(1.0)), S("sc_0242", .5, .4, 1.6, None, power=[IZ(0.5), DIM(0.1, 1.2, v1=0.3)]))
B("b088", NS("ns_0350", 1.3, power=SHK(0.3, k=5)))
B("b089", S("2912", .22, .45, 2.2, None, power=IMP(0.0)))
B("b090", S("0211", .5, .3, 1.5, None))
B("b091", S("2787", .5, .4, 1.35, None), S("2621", .5, .5, 1.1, None, power=MEM(0.3)))
CUTS("b092", [0, tickf("b092"), 1], S("2778", .5, .5, 1.25, None, camera="slow_push_in"),
     NS("ns_0221", 1.5, power=TICKP("ns_0221")))
D("b093#0", "side", ("0933", .5, .4, 1.4, "SASUKE"), DP("ns_0356", 1.5, "NARUTO", du=0.03, ey=0.5), react=0.5, absorb=["b094"])
B("b095", S("2777", .5, .45, 1.15, None, power=MEM(0.3, echoes=3), camera="slow_pull_out"))
D("b096#0", "side", ("0837", .5, .4, 1.4, "ITACHI"), ("1421", .5, .45, 1.4, None, N), react=0.45)

# ============================================================== CH11  XI. IZANAMI (b097-b147)
B("b097", S("3085", .55, .5, 1.1, None, camera="slow_push_in"), S("3092", .5, .45, 1.2, N))
D("b098#0", "side", ("0211", .5, .3, 1.5, "ITACHI"), DP("ns_0332", 1.35, "NARUTO"), react=0.5, absorb=["b099"])
B("b100", S("3087", .5, .42, 1.85, None, camera="slow_push_in"))
D("b101#0", "side", DP("ns_0350", 1.4, "NARUTO"), ("2912", .25, .45, 1.5, None), react=0.5)
B("b102", S("1325", .5, .42, 1.4, N))
B("b103", S("2654", .5, .45, 1.35, N, camera="slow_push_in"))
B("b104", S("2860", .5, .42, 1.35, None))
B("b105", S("2356", .5, .45, 1.25, None, camera="slow_push_in"))
B("b106", S("2372", .5, .4, 1.15, None, power=MEM(0.3), camera="pan_lr"), S("0494", .5, .45, 1.15, None, power=MEM(0.3), camera="slow_push_in"))
B("b107", S("1311", .5, .5, 1.6, None, camera="slow_push_in", power=RAY(0.2)))
B("b108", S("2409", .5, .5, 1.3, None, camera="slow_push_in", power=DIM(0.1, 3.0, v1=0.3)))
B("b109", S("1421", .5, .45, 1.4, N))
B("b110", S("0985", .5, .5, 1.3, None, camera="slow_push_in", power=[RAY(0.2), DIM(0.1, 1.5, v1=0.3)]))
B("b111", S("sc_0242", .5, .45, 1.15, None, cam_amp=0.3, power=[MEM(0.2), IZ(1.2)]))
B("b112", S("2912", .22, .45, 2.2, None), S("2683", .5, .45, 1.2, None, power=SEAL(t=0.3)))
G("b113", ("real", 0, .35, S("2776", .85, .45, 2.0, None, power=IZ(0.4))), ("g9", .35, 1))
B("b114", NS("ns_0221", 1.4, power=SHK(0.2, k=5)))
B("b115", S("3089", .5, .42, 1.3, None, camera="slow_push_in", power=RAY(0.3)), S("3019", .5, .3, 1.5, None))
CUTS("b116", [0, tickf("b116"), 1], NS("ns_0350", 1.35), NS("ns_0243", 1.5, power=TICKP("ns_0243")))
B("b117", S("0959", .5, .5, 1.2, None, power=[IMP(0.0), SHK(0.0, k=10)]))
B("b118", NS("ns_0257", 1.4, power=SHK(0.0, k=6)))
G("b119", ("g4", 0, .7), ("real", .7, 1, S("2777", .5, .45, 1.25, None, power=IZ(0.3))))
B("b120", S("2787", .5, .4, 1.35, None), NS("ns_0228", 2.0, du=-0.04))
D("b121#0", "side", ("1265", .5, .5, 1.35, "SASUKE"), ("1472", .5, .4, 1.4, "ITACHI"), react=0.5, absorb=["b122"], power=IMP(0.0, k=0.5))
B("b123", S("0837", .5, .4, 1.3, None, camera="slow_push_in"), S("3093", .5, .42, 1.3, N))
B("b124", S("0985", .5, .5, 1.45, None, camera="slow_push_in", power=DIM(0.1, 0.0, v1=0.3)), S("2360", .5, .45, 1.3, None, power=MEM(0.2)))
B("b125", S("2382", .5, .45, 1.3, None, camera="slow_push_in", power=DIM(0.1, 3.0, v1=0.35)))
B("b126", S("2533", .62, .5, 2.2, M))
B("b127", S("3089", .5, .42, 1.35, None, camera="slow_push_in", cam_amp=0.3, power=RAY(0.4)))
B("b128", S("3090", .5, .45, 1.35, None, camera="slow_push_in"))
D("b129#0", "side", DP("ns_0249", 1.4, "NARUTO"), ("2409", .5, .5, 1.3, None), react=0.5)
B("b130", S("3019", .5, .3, 1.5, None, camera="slow_push_in", power=RAY(0.3)))
D("b131#0", "side", ("3095", .5, .45, 1.4, "ITACHI", N), ("2860", .5, .42, 1.35, "NARUTO"), react=0.6, absorb=["b132"])
B("b133", S("1472", .5, .42, 1.85, None, camera="slow_push_in"), S("3086", .5, .45, 1.1, None, power=MEM(0.3)))
B("b134", S("2778", .5, .5, 1.3, None, camera="slow_push_in"))
B("b135", S("3038", .7, .45, 1.7, None, camera="slow_push_in"))
B("b136", S("ns_0228", .5, .45, 1.05, None, power=[FL(0.0), IMP(0.1)]), S("3085", .5, .5, 1.15, M))
D("b137#0", "side", ("3093", .5, .42, 1.4, "ITACHI", N), DP("ns_0243", 1.4, "NARUTO"), react=0.4, absorb=["b138"])
B("b139", S("0936", .5, .45, 1.15, None, power=[MEM(0.2), RAY(0.3)], camera="slow_push_in"))
B("b140", S("1325", .5, .42, 1.5, N))
B("b141", NS("ns_0249", 1.45, power=IMP(0.0, k=0.5)), S("0576", .55, .5, 1.15, None, power=MEM(0.2), camera="slow_push_in"), S("0594", .5, .45, 1.15, None, power=[MEM(0.2), RAY(0.3)]))
B("b142", S("2785", .5, .42, 1.35, None))
B("b143", S("1917", .5, .5, 1.1, None, power=MEM(0.2)), S("1208", .5, .42, 1.35, None, power=MEM(0.2)))
B("b144", S("3009", .5, .45, 1.4, None, camera="slow_push_in", cam_amp=0.3))
D("b145#0", "side", ("0933", .5, .4, 1.4, "SASUKE"), ("3089", .5, .42, 1.4, None, N), react=0.5, absorb=["b146"])
B("b147", S("0211", .5, .3, 1.55, None, power=IMP(0.0, k=0.6)), S("3095", .5, .45, 1.5, N, camera="slow_push_in"))

# ============================================================== CH12  XII. THE ONE DEATH HE COULDN'T TAKE (b148-b206), storm
B("b148", S("1238", .5, .5, 1.1, N, power=FL(1.0)), S("2773", .5, .5, 1.2, N, power=FL(0.8)))
D("b149#0", "side", ("2533", .65, .45, 1.5, "NARUTO", N), ("2781", .5, .45, 1.35, "SASUKE", N), react=0.4, absorb=["b150"], power=SPD(2.6))
B("b151", S("1511", .5, .5, 1.05, N, power=[IMP(0.0), SHK(0.0, k=16)]), S("3033", .5, .45, 1.3, N, power=[SPD(0.0), FL(0.4)]))
B("b152", S("3087", .5, .42, 1.85, N, camera="slow_push_in"))
B("b153", S("sc_0243", .5, .5, 1.0, None, camera="slow_push_in", cam_amp=0.35))
B("b154", S("2683", .5, .45, 1.35, N, power=SEAL(t=0.1)))
CUTS("b155", [0, .45, 1], S("sc_0243", .8, .5, 1.6, None, camera="slow_push_in", cam_amp=0.3),
     S("2338", .5, .5, 1.15, None, power=[FL(0.0), IZ(0.6), GOLD(1.2, glow=0.6)]))
G("b156", ("g4", 0, .65), ("real", .65, 1, S("0613", .5, .5, 1.2, N, power=[IZ(0.3), SHK(0.0, k=10)])))
B("b157", S("1265", .5, .5, 1.4, N, power=FL(0.0)))
CUTS("b158", [0, tickf("b158"), 1], S("0710", .5, .5, 1.15, M, camera="slow_push_in"),
     NS("ns_0258", 1.4, power=TICKF()))
D("b159#0", "side", ("1421", .5, .45, 1.4, "SASUKE", N), ("3089", .5, .42, 1.35, "ITACHI", N), react=0.5, absorb=["b160"])
D("b161#0", "side", ("2860", .5, .42, 1.35, "NARUTO"), ("0985", .5, .5, 1.4, None, N), react=0.5)
B("b162", S("3090", .5, .45, 1.4, N, camera="slow_push_in", power=RAY(0.3)))
B("b163", S("3009", .5, .45, 1.4, N))
B("b164", S("1443", .5, .42, 1.3, N, camera="slow_push_in", power=RAY(0.3)))
B("b165", S("0739", .5, .42, 1.3, N))
B("b166", NS("ns_0229", 2.0, N, du=-0.04, power=[IMP(0.9, k=0.5), SHK(1.0, k=8), DIM(0.15, 1.2, v1=0.35)]))
B("b167", E("ns_0244", 2.2, N, cam_amp=0.3, power=DIM(0.2, 0.0, v1=0.45)))
B("b168", S("2533", .62, .5, 2.2, N, power=SHK(0.0, k=5)))
B("b169", S("2378", .5, .45, 1.25, None, camera="slow_push_in"), S("0991", .5, .45, 1.15, None, camera="slow_pull_out"))
B("b170", S("2785", .5, .42, 1.35, N, power=SPD(0.0)), S("sc_0243", .55, .5, 1.2, None))
B("b171", S("0933", .5, .4, 1.4, N, camera="slow_push_in"))
B("b172", S("1443", .5, .42, 1.4, N, camera="slow_push_in", power=RAY(0.3)))
D("b173#0", "side", ("3009", .5, .45, 1.45, "SASUKE", N), ("0739", .5, .42, 1.4, "ITACHI", N), react=0.5, absorb=["b174"])
B("b175", S("2787", .5, .4, 1.4, N))
B("b176", S("1311", .5, .5, 1.5, N, camera="slow_push_in"))
B("b177", S("3087", .5, .42, 1.85, N, camera="slow_pull_out"))
D("b178#0", "side", ("0985", .5, .5, 1.4, "ITACHI", N), DP("ns_0250", 1.4, None, N), react=0.5)
OV["b178#1"] = S("2352", .5, .45, 1.15, None, power=MEM(0.3))
cn(b178=2)
B("b179", NS("ns_0229", 2.0, N, du=-0.04, power=DIM(0.1, 0.0)))
D("b180#0", "side", ("0837", .5, .4, 1.4, "ITACHI", N), ("2785", .5, .42, 1.4, "SASUKE", N), react=0.5, absorb=["b181"])
B("b182", S("0627", .5, .45, 1.15, None, camera="slow_push_in"), S("0945", .5, .45, 1.15, None, power=MEM(0.3)))
B("b183", S("1443", .5, .42, 1.5, N, camera="slow_push_in", cam_amp=0.3))
CUTS("b184", [0, .55, 1], S("2784", .5, .45, 1.15, None, camera="slow_push_in", cam_amp=0.3),
     S("sc_0243", .55, .5, 1.1, None, power=GOLD(0.6, glow=0.4)))
B("b185", S("0933", .5, .4, 1.45, N, power=SHK(0.1, k=8)))
B("b186", S("2773", .5, .5, 1.15, M, camera="slow_pull_out"))
B("b187", S("1245", .5, .5, 1.2, None, power=[IMP(0.0), SHK(0.0, k=14)]), S("2783", .5, .42, 1.4, None, power=RAY(0.2)))
B("b188", S("0925", .5, .5, 1.3, None, camera="slow_push_in"), S("1207", .5, .45, 1.15, None, power=MEM(0.3)))
B("b189", S("2381", .5, .45, 1.2, None, camera="slow_push_in"))
B("b190", NS("ns_0258", 1.5, N, camera="slow_push_in", power=DIM(0.1, 0.0)))
D("b191#0", "side", ("1325", .5, .42, 1.45, "SASUKE", N), DP("ns_0244", 1.45, "NARUTO", N), react=0.5, absorb=["b192"])
B("b193", S("3009", .5, .45, 1.5, N, camera="slow_push_in"))
B("b194", S("2781", .47, .33, 2.0, N, camera="slow_push_in"))
B("b195", S("2856", .5, .5, 1.1, None, power=RAY(0.2)), S("3085", .5, .5, 1.25, N, camera="slow_push_in"))
B("b196", S("0598", .5, .45, 1.3, None, power=[IMP(0.0, k=0.5), EO((.5, .45), r=60, t=0.2)]))
B("b197", S("2788", .8, .5, 2.2, N, power=RAY(0.2)), S("3101", .72, .4, 1.8, N, camera="slow_push_in"))
B("b198", S("0925", .5, .5, 1.4, None, power=SHK(0.0, k=6)))
B("b199", S("2922", .5, .4, 1.3, N, power=RAY(0.3)), S("0653", .5, .45, 1.2, None, power=MEM(0.3)))
B("b200", S("1245", .5, .5, 1.5, None, power=IMP(0.0)))
B("b201", S("2321", .6, .62, 1.15, None, power=[SPD(0.0), IMP(0.1), SHK(0.2, k=8)]), S("2783", .5, .42, 1.5, None, power=[FL(0.0), SHK(0.1, k=10), IZ(1.6)]))
G("b202", ("g4", 0, tickf("b202")), ("real", tickf("b202"), 1, NS("ns_0229", 2.0, N, du=-0.04, power=TICKF())))
D("b203#0", "side", DP("ns_0244", 1.45, "NARUTO", N), ("0808", .45, .4, 1.3, None, N), react=0.4, absorb=["b204"])
CUTS("b205", [0, .5, 1], S("2921", .88, .42, 2.5, N, camera="slow_push_in"), E("ns_0258", 2.0, None, camera="slow_push_in", cam_amp=0.4, power=DIM(0.1, 0.0)))
B("b206", S("0761", .5, .45, 1.15, None, camera="slow_push_in", cam_amp=0.4))

_A = ["ns_0313", "ns_0301", "ns_0319", "ns_0233", "ns_0214", "ns_0325", "ns_0307"]
_Bp = ["ns_0332", "ns_0221", "ns_0350", "ns_0356"]
_C = ["ns_0243", "ns_0249", "ns_0257"]
_F = ["ns_0244", "ns_0250", "ns_0258"]   # after Kirin: the colour is gone
_CL = ["nr_2485", "nr_3014", "nr_3024", "nr_2727", "nr_2999", "nr_3040"]
GRID_SETS_PLAN = {
    "b026": _CL,
    "b033": _A,
    "b046": _A + ["nr_2999", "nr_3014", "nr_3024"],
    "b049": _CL,
    "b064": ["ns_0301", "ns_0325", "ns_0233", "ns_0307"],
    "b113": _Bp,
    "b119": _C,
    "b156": _F,
    "b202": _F,
}


# frames that are already night-dark keep their own look (a night grade on top crushes them)
_NIGHTLAB = {a for a, L_ in WLJ.items() if not a.startswith('_') and L_.get('time') == 'night'}
for _v in OV.values():
    if _v.get('grade') == N and _v.get('asset_id') in _NIGHTLAB:
        _v['grade'] = None
    for _q in 'abc':
        _p = (_v.get('duo') or {}).get(_q)
        if _p and _p.get('grade') == N and _p['asset_id'] in _NIGHTLAB:
            _p.pop('grade')


# QA "never the same crop twice": a frame used again gets a tighter recrop of itself (+10 % zoom per earlier use of
# that exact window), in story order, so no two shots share asset + window.
def _bkey(k):
    b, _, i = k.partition('#')
    return (b, int(i or 0))


_seen = {}
for _k in sorted(OV, key=_bkey):
    _v = OV[_k]
    _items = [_v] if 'asset_id' in _v and _v.get('crop') else [(_v.get('duo') or {}).get(q) for q in 'abc']
    for _it in _items:
        if not _it or not _it.get('crop'):
            continue
        _c = _it['crop']
        _ck = (_it['asset_id'], _c['x'], _c['y'], _c['zoom'])
        _n = _seen.get(_ck, 0)
        _seen[_ck] = _n + 1
        if _n:
            _it['crop'] = dict(_c, zoom=round(_c['zoom'] * (1 + 0.1 * _n), 3))
