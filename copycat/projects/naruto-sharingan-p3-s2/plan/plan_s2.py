# Picture plan, naruto-sharingan-p3-s2 (1,000 IZANAGI, segment 2; exec'd by gen_s2.py).
#   S(frame, u, v, zoom, grade, power=..)   u, v = CENTRE of the window (source fractions)
#   B(beat, shot, shot..)  one beat = n equal cuts     D(key, variant, a, b, c, react=, absorb=[..])   duo / trio
#   G(beat, ('g9', f0, f1), ('real', f0, f1, S(..)))   grid / real-cut run on one beat
# THE EYE: Shisui's Sharingan in Naruto's LEFT eye (viewer's right).  Count 990 -> 920 (b001-b078) = dim 0 (base ns_ frames);
# 880 (b079) onward = the 0.2 steps (ns_0307, ns_0331, ns_0214, ns_0226, ns_0355), each of a different base.  Plain nr_ Naruto
# frames (blue eyes) = the eye shut, calm beats only.  izanagi on every death / rewind; dim where the script names the price.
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
       "ns_0205": (.5736, .367, 30), "ns_0207": (.468, .4265, 37), "ns_0209": (.6822, .298, 16), "ns_0210": (.2686, .5408, 12),
       "ns_0211": (.641, .416, 21.5), "ns_0212": (.54, .4785, 19.5), "ns_0213": (.7395, .258, 27), "ns_0232": (.5005, .251, 24)}
DIMOF = {"ns_0307": "ns_0202", "ns_0331": "ns_0205", "ns_0214": "ns_0211", "ns_0226": "ns_0213", "ns_0355": "ns_0210"}


def EO2(a, t=0.0, z=1.3, **kw):     # the eye flares open (red flare + ring) on the left eye of an ns_ frame
    x, y, r = EYE[DIMOF.get(a, a)]
    return dict({"kind": "eye_open", "src_at": [x, y], "r": int(max(24, min(90, r * z * 1.1))), "t": t, "dur": 0.5}, **kw)


def IZE(a, t=0.3, **kw):            # izanagi centred on the eye of an ns_ frame
    x, y, _ = EYE[DIMOF.get(a, a)]
    return IZ(t, at=(x, y), **kw)


# ============================================================== CH5  V. TWO MEN WHO CAN'T DIE (b001-b024)
B("b001", S("ns_0204", .56, .34, 1.4, None, power=GOLD(0.4, glow=0.4)), S("2692", .5, .42, 1.1, None))
B("b002", S("3083", .5, .5, 1.1, None, camera="slow_push_in"), S("2700", .5, .5, 1.15, None, power=RAY(0.2)))
B("b003", S("2701", .5, .5, 1.05, None, power=[FL(0.0), SHK(0.0, k=18)]), S("2964", .5, .42, 1.15, None, power=SPD(0.0)),
  S("1649", .5, .5, 1.1, None))
B("b004", S("2694", .5, .45, 1.1, None))
B("b005", S("3072", .5, .42, 1.25, None))
B("b006", S("3066", .5, .38, 1.3, None))
B("b007", S("3057", .78, .42, 1.6, None))
B("b008", S("2977", .5, .45, 1.1, None))
B("b009", S("1811", .5, .4, 1.3, None))
B("b010", S("3081", .5, .42, 1.2, None))
B("b011", S("3030", .5, .5, 1.05, None, power=[SPD(0.0), IMP(0.5)]), S("3082", .5, .42, 1.25, None, power=SHK(0.1, k=12)))
B("b012", S("2700", .6, .45, 2.0, None, power=RAY(0.3)))
D("b013#0", "side", ("3059", .5, .42, 1.35, "HIDAN"), ("3076", .5, .4, 1.35, None), react=0.5)
B("b014", S("2699", .5, .62, 1.35, None))
B("b015", S("ns_0201", .58, .42, 1.25, None, power=EO2("ns_0201", 0.8, 1.25), camera="slow_push_in"))
B("b016", S("2683", .5, .45, 1.1, None), S("ns_0232", .5, .3, 1.35, None, power=SPD(0.0)))
B("b017", S("0556", .5, .5, 1.1, None, power=[FL(0.0), SHK(0.0)]), S("1988", .5, .5, 1.1, None, power=CHR(0.1)))
B("b018", S("ns_0204", .56, .32, 1.6, None, camera="parallax"))
B("b019", S("2700", .45, .42, 1.4, None, power=CHR(0.0)), S("2699", .5, .45, 1.05, None, power=IMP(0.2, hue="red")))
D("b020#0", "side", ("3060", .5, .38, 1.6, "HIDAN"), ("2964", .5, .4, 1.35, None), react=0.45)
B("b021", S("2704", .5, .5, 1.05, None, power=[FL(0.0), SHK(0.0, k=20)]))
B("b022", S("3076", .5, .4, 1.3, None))
B("b023", S("2692", .5, .42, 1.25, None, cam_amp=0.3, power=BLUE(3.9, glow=0.4)))
B("b024", S("2682", .2, .6, 2.3, None, camera="slow_push_in", cam_amp=0.4))

# ============================================================== CH6  VI. HE DIED 70 TIMES (b025-b062)
B("b025", S("ns_0203", .59, .45, 1.3, None, power=[IZE("ns_0203", 0.25), EO2("ns_0203", 0.9, 1.3)], camera="slow_push_in"),
  S("ns_0207", .47, .42, 1.6, None, power=DIM(0.1, 0.3, v1=0.2)))
B("b026", S("2704", .3, .5, 1.5, None))
B("b027", S("3060", .5, .36, 1.75, None))
B("b028", S("ns_0232", .5, .28, 1.5, None))
D("b029#0", "side", ("3059", .5, .43, 1.3, "HIDAN"), ("ns_0212", .54, .45, 1.4, None), react=0.45)
B("b030", S("2699", .5, .5, 1.25, None, power=IMP(0.1, punch=0.05)))
G("b031", ("real", 0, .3, S("2704", .5, .45, 1.3, None, power=[IMP(0.0), SHK(0.05, k=12)])), ("g9", .3, tickf("b031")),
  ("real", tickf("b031"), 1, S("ns_0203", .58, .47, 1.8, None, power=[IZE("ns_0203", 0.0), GOLD(0.15, glow=0.6), IMP(0.4, k=0.6)])))
B("b032", S("3082", .5, .4, 1.35, None))
D("b033#0", "side", ("3060", .5, .42, 1.3, "HIDAN"), ("3081", .5, .42, 1.3, None), react=0.4, absorb=["b034"])
B("b035", S("2699", .5, .4, 1.45, None), S("ns_0212", .54, .47, 1.6, None, power=IZE("ns_0212", 0.3)))
D("b036#0", "side", ("ns_0201", .55, .4, 1.7, "NARUTO"), ("3072", .75, .35, 1.3, "HIDAN"), react=0.5, absorb=["b037"])
B("b038", S("3064", .5, .5, 1.1, None))
B("b039", S("0719", .5, .25, 1.25, None, power=SPD(0.0)), S("1170", .5, .45, 1.2, None))
D("b040#0", "side", ("2649", .5, .4, 1.35, "SAKURA"), ("ns_0212", .54, .45, 1.45, None), react=0.45)
B("b041", S("1803", .5, .38, 1.3, None))
B("b042", S("ns_0209", .62, .35, 1.35, None))
B("b043", S("ns_0207", .5, .42, 1.8, None, power=IZE("ns_0207", 0.4)))
D("b044#0", "side", ("ns_0232", .48, .3, 1.7, "NARUTO"), ("1434", .5, .38, 1.3, "SHIKAMARU"), react=0.55, absorb=["b045"])
D("b046#0", "side", ("ns_0204", .56, .3, 1.75, "NARUTO"), ("0758", .5, .4, 1.3, None), react=0.4)
B("b047", S("1413", .5, .5, 1.1, None, power=[SPD(0.0), SHK(0.1)]), S("2725", .5, .45, 1.05, None, power=[IMP(0.1), CHR(0.6)]))
B("b048", S("0660", .5, .5, 1.1, None, power=[IMP(0.0), CHR(0.1)]), S("0345", .5, .5, 1.1, None, power=SPD(0.0)))
B("b049", S("3067", .5, .42, 1.2, None))
B("b050", S("0706", .5, .5, 1.1, None, power=SPD(0.0)))
B("b051", S("2721", .5, .3, 1.4, None))
D("b052#0", "side", ("2694", .5, .45, 1.25, "HIDAN"), ("3066", .5, .35, 1.55, "KAKUZU"), react=0.6, absorb=["b053"])
B("b054", S("3073", .5, .45, 1.3, None, power=IMP(0.4, punch=0.04)))
B("b055", S("2666", .5, .4, 1.3, None))
B("b056", S("3081", .55, .4, 1.5, None))
D("b057#0", "side", ("ns_0201", .57, .4, 1.4, "NARUTO"), ("3076", .52, .38, 1.45, None), react=0.5)
G("b058", ("real", 0, tickf("b058"), S("ns_0212", .54, .47, 1.25, None, cam_amp=0.2)),
  ("real", tickf("b058"), 1, S("ns_0209", .66, .32, 1.6, None, power=[GOLD(0.1, glow=0.6), IMP(0.4, k=0.6)])))
B("b059", S("0758", .5, .36, 1.4, None))
D("b060#0", "side", ("ns_0232", .5, .28, 1.4, "NARUTO"), ("1811", .5, .38, 1.45, "SHIKAMARU"), react=0.3, absorb=["b061"])
B("b062", S("ns_0204", .55, .33, 1.5, None, power=IMP(0.3, punch=0.05)))

# ============================================================== CH7  VII. SHIKAMARU'S 40-CLONE TRAP (b063-b168)
B("b063", S("2704", .6, .45, 1.4, None, power=IMP(0.2)), S("ns_0207", .45, .45, 1.5, None, power=IZE("ns_0207", 0.2)))
B("b064", S("2965", .5, .5, 1.05, None, power=MEM(0.3, 1.8, echoes=4)), S("0758", .45, .4, 1.6, None))
B("b065", S("1811", .5, .4, 1.6, None, power=[IMP(0.0, hue="white", flash=3), RAY(0.3)]))
D("b066#0", "side", ("1434", .5, .36, 1.6, "SHIKAMARU"), ("3073", .5, .4, 1.4, None), react=0.4)
B("b067", S("2955", .83, .45, 2.3, None, camera="slow_push_in", power=RAY(0.3)), S("3024", .5, .5, 1.1, None, power=SPD(0.0)))
B("b068", S("2665", .5, .4, 1.3, None))
B("b069", S("0758", .5, .38, 1.45, None))
D("b070#0", "side", ("ns_0212", .54, .45, 1.6, "NARUTO"), ("1811", .5, .38, 1.4, "SHIKAMARU"), react=0.5, absorb=["b071", "b072"])
D("b073#0", "side", ("1434", .5, .36, 1.55, "SHIKAMARU"), ("0706", .5, .5, 1.3, None), react=0.4)
G("b074", ("real", 0, .3, S("2485", .5, .5, 1.05, None, power=[SPD(0.0), SHK(0.1)])), ("g16z", .3, 1.0))
B("b075", S("2686", .5, .42, 1.2, None))
B("b076", S("0146", .5, .5, 1.1, None, power=IMP(0.0)), S("2727", .5, .5, 1.1, None, power=CHR(0.1)))
G("b077", ("g9", 0, .6), ("real", .6, 1, S("2698", .62, .62, 1.7, None, power=SPD(0.0))))
B("b078", S("3072", .5, .4, 1.5, None))
G("b079", ("real", 0, tickf("b079"), S("2699", .5, .42, 1.6, None, power=IMP(0.3))),
  ("real", tickf("b079"), 1, S("ns_0331", .57, .36, 1.6, None, power=[GOLD(0.05, glow=0.6), DIM(0.15, 0.2)])))
B("b080", S("2710", .5, .4, 1.45, None))
B("b081", S("2709", .5, .45, 1.1, None, power=[FL(0.0), SHK(0.0, k=20)]), S("3035", .5, .45, 1.15, None, power=CHR(0.0)),
  S("2948", .75, .5, 1.5, None, power=IMP(0.2)))
B("b082", S("2649", .5, .36, 1.55, None))
B("b083", S("ns_0214", .64, .42, 1.35, None, power=[IZE("ns_0214", 0.3), EO2("ns_0214", 0.9, 1.35)]), S("2686", .45, .45, 1.5, None))
D("b084#0", "side", ("3066", .5, .38, 1.45, "KAKUZU"), ("0647", .5, .5, 1.2, None), react=0.4)
B("b085", S("2860", .5, .4, 1.3, None))
B("b086", S("3067", .5, .38, 1.5, None))
B("b087", S("2698", .5, .55, 1.1, None, power=[SPD(0.0), RAY(0.5)]))
B("b088", S("3014", .5, .5, 1.3, None, power=IMP(0.0, hue="white", flash=3)), S("3065", .5, .42, 1.2, None, power=SHK(0.1)))
B("b089", S("0758", .5, .36, 1.7, None, power=[IMP(0.0), SHK(0.0)]))
B("b090", S("1798", .5, .4, 1.4, None))
B("b091", S("0311", .5, .5, 1.05, None))
B("b092", S("2698", .6, .55, 1.4, None))
B("b093", S("2533", .72, .45, 2.0, None))
D("b094#0", "side", ("3059", .5, .42, 1.4, "HIDAN"), ("ns_0307", .56, .38, 1.5, None), react=0.4)
B("b095", S("3072", .5, .45, 1.2, None, power=SPD(0.0)), S("2700", .5, .5, 1.3, None, power=IMP(0.2)))
B("b096", S("3030", .45, .5, 1.3, None))
B("b097", S("2712", .5, .45, 1.2, None))
B("b098", S("0706", .45, .5, 1.6, None), S("ns_0226", .74, .3, 1.6, None, power=EO2("ns_0226", 0.4, 1.6)))
B("b099", S("3060", .5, .4, 1.3, None, power=CHR(0.2)))
B("b100", S("2977", .5, .45, 1.3, None))
B("b101", S("3057", .8, .33, 2.3, None))
B("b102", S("3073", .5, .45, 1.15, None, power=IMP(0.0)), S("2721", .5, .25, 1.3, None, power=[RAY(0.1), IMP(0.3, hue="red")]))
D("b103#0", "side", ("3067", .48, .3, 1.6, "KAKUZU"), ("3059", .52, .42, 1.3, "HIDAN"), react=0.5, absorb=["b104"])
B("b105", S("2694", .5, .45, 1.4, None))
B("b106", S("3072", .55, .4, 1.55, None))
B("b107", S("2704", .5, .45, 1.25, None, power=[FL(0.0), SHK(0.0)]), S("0647", .5, .5, 1.3, None, power=IMP(0.1, hue="red")))
B("b108", S("3066", .45, .4, 1.5, None))
B("b109", S("2718", .5, .45, 1.05, None, power=[SHK(0.2), CHR(1.5)]))
B("b110", S("0775", .5, .5, 1.1, None, power=[SPD(0.0), SHK(0.0)]), S("0660", .5, .5, 1.25, None, power=IMP(0.0)))
B("b111", S("2691", .5, .4, 1.3, None), S("2690", .5, .4, 1.3, None), S("ns_0331", .57, .36, 1.4, None, power=EO2("ns_0331", 0.2, 1.4)))
G("b112", ("real", 0, .25, S("2745", .5, .5, 1.1, None, power=IMP(0.0))), ("g6", .25, .75),
  ("real", .75, 1, S("0345", .5, .5, 1.15, None, power=SPD(0.0))))
G("b113", ("real", 0, tickf("b113"), S("ns_0214", .64, .42, 1.5, None, power=IZE("ns_0214", 0.3))),
  ("real", tickf("b113"), 1, S("ns_0307", .56, .38, 1.7, None, power=[GOLD(0.05, glow=0.6), IMP(0.3, k=0.7)])))
D("b114#0", "side", ("3082", .5, .38, 1.5, "ASUMA"), ("ns_0226", .74, .28, 1.8, "NARUTO"), react=0.55, absorb=["b115"])
B("b116", S("2702", .5, .45, 1.15, None))
B("b117", S("2684", .5, .45, 1.1, None), S("2557", .5, .5, 1.2, None, power=BLUE(0.0, glow=0.5)))
B("b118", S("2726", .5, .5, 1.1, None, power=[IMP(0.0, flash=5), SHK(0.0, k=20), SPD(0.1)]))
B("b119", S("3081", .5, .38, 1.55, None))
B("b120", S("3070", .5, .5, 1.1, None, power=[IMP(0.0), CHR(2.5)]))
B("b121", S("1803", .5, .36, 1.5, None))
B("b122", S("0544", .5, .5, 1.1, None, power=[SPD(0.0), CHR(0.1)]), S("2729", .5, .5, 1.1, None, power=[IMP(0.0), SHK(0.0)]),
  S("0168", .5, .5, 1.3, None))
B("b123", S("2695", .5, .5, 1.15, None))
B("b124", S("2728", .5, .5, 1.05, None))
B("b125", S("3060", .5, .38, 1.5, None))
D("b126#0", "side", ("2964", .5, .4, 1.4, "ASUMA"), ("1434", .5, .38, 1.5, "SHIKAMARU"), react=0.45, absorb=["b127"])
B("b128", S("3062", .5, .5, 1.05, None))
B("b129", S("2343", .5, .5, 1.2, None), S("2723", .5, .5, 1.1, None))
B("b130", S("3065", .5, .4, 1.5, None))
D("b131#0", "side", ("2722", .5, .38, 1.4, "SHIKAMARU"), ("1798", .45, .25, 1.4, None), react=0.4)
B("b132", S("3079", .5, .5, 1.2, None, power=GOLD(0.3)))
B("b133", S("2673", .5, .5, 1.05, None, power=[FL(0.0), SHK(0.0, k=22)]), S("2724", .5, .5, 1.15, None, power=CHR(0.2)))
B("b134", S("3062", .4, .5, 1.5, None))
B("b135", S("2723", .3, .5, 1.4, None), S("3078", .5, .45, 1.1, None))
# ---- the forest fire (dusk)
B("b136", S("1811", .48, .36, 1.5, M))
D("b137#0", "side", ("2861", .5, .38, 1.5, "SHIKAMARU", M), ("0376", .5, .4, 1.35, "KAKASHI", M), react=0.65, absorb=["b138"])
B("b139", S("2762", .5, .5, 1.05, None, power=CHR(0.3)))
B("b140", S("2722", .5, .38, 1.5, None))
B("b141", S("2918", .5, .38, 1.45, None))
B("b142", S("0660", .5, .5, 1.3, None, power=[IMP(0.0), SHK(0.0)]), S("0146", .5, .5, 1.2, None, power=[SPD(0.0), CHR(1.2)]))
B("b143", S("ns_0214", .64, .4, 1.6, None))
B("b144", S("2762", .4, .5, 1.4, None, power=[IMP(0.0, hue="red"), SHK(0.0)]),
  S("ns_0355", .27, .55, 1.6, None, power=IZE("ns_0355", 0.2)))
B("b145", S("0825", .5, .45, 1.2, None, power=MEM(0.3, 1.6, echoes=4)), S("0700", .5, .5, 1.1, None, power=MEM(0.2, echoes=3)))
B("b146", S("2854", .5, .45, 1.3, M))
B("b147", S("0168", .5, .5, 1.5, None, power=RAY(0.2)))
B("b148", S("2673", .5, .5, 1.2, None, power=SHK(0.0)))
B("b149", S("2665", .5, .38, 1.4, M))
D("b150#0", "side", ("ns_0307", .58, .36, 1.6, "NARUTO", M), ("1338", .5, .36, 1.4, None, M), react=0.45)
G("b151", ("real", 0, tickf("b151"), S("0604", .5, .5, 1.2, None)),
  ("real", tickf("b151"), 1, S("ns_0214", .6, .45, 1.35, None, power=[GOLD(0.05, glow=0.6), IMP(0.3, k=0.7)])))
# ---- the river: Asuma lives
B("b152", S("3076", .5, .38, 1.55, None))
B("b153", S("1434", .5, .38, 1.6, None))
B("b154", S("2956", .5, .38, 1.4, None))
B("b155", S("3075", .5, .5, 1.35, None, camera="slow_push_in", power=[GOLD(3.6, glow=0.5), RAY(4.6, k=0.6)]))
D("b156#0", "side", ("3082", .52, .36, 1.6, "ASUMA"), ("2533", .6, .42, 1.4, None), react=0.45)
B("b157", S("2860", .5, .4, 1.45, None))
B("b158", S("1803", .5, .36, 1.7, None, power=RAY(0.0)))
B("b159", S("3081", .5, .38, 1.6, None))
B("b160", S("ns_0307", .5, .4, 1.4, None))
B("b161", S("3076", .5, .38, 1.45, None))
B("b162", S("2648", .5, .5, 1.1, None))
D("b163#0", "side", ("2649", .5, .38, 1.45, "SAKURA"), ("ns_0331", .57, .36, 1.7, None), react=0.5, power=DIM(0.15, 2.0, v1=0.3))
B("b164", S("ns_0226", .74, .26, 2.0, None, power=[DIM(0.2, 0.0, v1=0.4), RAY(0.5)], camera="slow_push_in"),
  S("ns_0355", .27, .55, 1.8, None, power=DIM(0.3)))
B("b165", S("2794", .5, .4, 1.3, None), S("2803", .5, .5, 1.1, None))
B("b166", S("2712", .3, .4, 1.5, None), S("3093", .5, .4, 1.35, None))
B("b167", S("2665", .5, .36, 1.6, None))
B("b168", S("ns_0331", .57, .36, 1.9, None, cam_amp=0.25))

# ============================================================== CH8  VIII. SASUKE KILLS OROCHIMARU (b169-b200)
B("b169", S("1899", .5, .4, 1.15, None), S("2732", .5, .42, 1.25, None))
D("b170#0", "side", ("1392", .5, .4, 1.4, "OROCHIMARU"), ("2787", .5, .36, 1.4, None), react=0.45)
B("b171", S("3009", .5, .38, 1.5, None))
B("b172", S("2779", .25, .5, 1.45, None, power=[FL(0.0), SHK(0.0, k=20)]), S("1100", .5, .5, 1.1, None, power=SPD(0.0)),
  S("0984", .5, .5, 1.1, None, power=IMP(0.0)))
B("b173", S("1265", .5, .5, 1.2, None, power=[RAY(0.2), IMP(0.4, hue="red")]), S("2733", .2, .5, 1.7, None))
D("b174#0", "side", ("2787", .5, .33, 1.55, "SASUKE"), ("1469", .5, .4, 1.3, "OROCHIMARU"), react=0.6, absorb=["b175"])
B("b176", S("sc_0221", .5, .5, 1.0, None, power=[IMP(0.0, hue="white", flash=4), RAY(0.6)]))
B("b177", S("2644", .7, .5, 1.6, None), S("3009", .5, .36, 1.6, None))
D("b178#0", "side", ("2787", .5, .36, 1.6, "SASUKE"), ("3087", .5, .4, 1.35, None), react=0.45)
# ---- the Leaf: Tsunade's desk
B("b179", S("2637", .5, .45, 1.1, None))
B("b180", S("2424", .5, .38, 1.35, None, camera="slow_push_in", power=RAY(0.2)))
B("b181", S("ns_0226", .74, .28, 1.7, None))
B("b182", S("2418", .5, .4, 1.25, None))
B("b183", S("2433", .5, .38, 1.3, None))
D("b184#0", "side", ("ns_0214", .62, .42, 1.4, None), ("2772", .5, .5, 1.1, None), react=0.5)
B("b185", S("ns_0331", .57, .34, 1.8, None, power=[IMP(0.0, flash=4), SHK(0.0)]))
B("b186", S("ns_0307", .56, .4, 1.4, None, camera="parallax"), S("3087", .5, .4, 1.3, None))
B("b187", S("2424", .5, .35, 1.6, None))
# ---- night: the Third's house
B("b188", S("2238", .5, .45, 1.2, None), S("2956", .45, .38, 1.4, L))
B("b189", S("0855", .5, .42, 1.2, L))
B("b190", S("0702", .5, .45, 1.3, None))
B("b191", S("2794", .5, .42, 1.45, L))
B("b192", S("1054", .5, .4, 1.3, L))
B("b193", S("0505", .5, .5, 1.05, None, power=[FL(0.0), SHK(0.0, k=22)]), S("1490", .5, .5, 1.15, None, power=SPD(0.0)),
  S("3045", .5, .4, 1.3, None, power=CHR(0.0)))
D("b194#0", "side", ("ns_0226", .72, .3, 1.7, "NARUTO"), ("1138", .5, .5, 1.1, None), react=0.4)
B("b195", S("3082", .5, .4, 1.6, None, power=SHK(0.0, k=8)))
G("b196", ("real", 0, .35, S("0596", .5, .5, 1.1, None, power=[SPD(0.0), SHK(0.1)])), ("g4", .35, tickf("b196")),
  ("real", tickf("b196"), 1, S("0702", .5, .42, 1.6, None, power=[GOLD(0.05, glow=0.6), IMP(0.3, k=0.7)])))
B("b197", S("3032", .82, .5, 1.8, None))
B("b198", S("0855", .5, .38, 1.5, L, camera="slow_push_in", power=RAY(0.3)))
B("b199", S("1054", .5, .38, 1.6, L, cam_amp=0.2))
B("b200", S("0702", .45, .38, 1.9, None), S("1627", .5, .27, 1.9, None, power=MEM(0.3, echoes=3)), S("1955", .5, .3, 1.2, None, power=RAY(0.2)))

GRID_SETS_PLAN = {
    "b031": ["ns_0201", "ns_0212", "ns_0232", "ns_0209", "nr_2789", "nr_3034", "nr_2860"],
    "b074": ["nr_2999", "nr_2467", "nr_2684", "nr_3024"],
    "b077": ["nr_3024", "nr_2683", "ns_0209", "nr_2999"],
    "b112": ["nr_2789", "nr_3034", "nr_2794", "nr_2860", "nr_2803"],
    "b196": ["nr_2789", "nr_3034", "nr_2860", "nr_2794"],
}
