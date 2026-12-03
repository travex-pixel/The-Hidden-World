# Picture plan, naruto-sharingan-p3-s4 (1,000 IZANAGI, segment 4, the finale; exec'd by gen_s4.py).
#   S(frame, u, v, zoom, grade, power=..)   u, v = CENTRE of the window (source fractions); pan=True = raw pan values
#   NS(ns_frame, zoom, grade, ..)  a face shot centred on the Sharingan (left eye, viewer's right)   E(..)  the eye itself, close
#   B(beat, shot, shot..)  one beat = n equal cuts     D(key, variant, a, b, c, react=, absorb=[..])   duo / trio
#   G(beat, ('g9', f0, f1), ('real', f0, f1, S(..)))   grid / real-cut run on one beat;  CUTS(beat, [fractions], shots..)
# THE EYE, nearly spent: Shisui's Sharingan in Naruto's LEFT eye.  400 / 300 (b001-b080) = dim 0.6; 200 / 100 (b081-b128) = dim 0.8;
# 10 / 1 (b129-b158) = dim 0.95; 0 (b159-) = WHITE (dim 1).  Plain nr_ Naruto frames only with the eyes shut or hidden; after zero
# only the white-eye edits or the bandaged hospital frames.  izanagi on every rewind; dim where the script names the price.
# ch1-ch3: night in the ruined Uchiha hideout (day frames get the night grade); ch4: two days of rain, the hospital, the end at night.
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
DIMOF = {"ns_0321": "ns_0207", "ns_0216": "ns_0211", "ns_0235": "ns_0232", "ns_0327": "ns_0204", "ns_0351": "ns_0209",
         "ns_0228": "ns_0213",                                                                                  # 0.6
         "ns_0334": "ns_0205", "ns_0223": "ns_0212", "ns_0244": "ns_0239", "ns_0358": "ns_0210", "ns_0340": "ns_0206",  # 0.8
         "ns_0305": "ns_0201", "ns_0317": "ns_0203", "ns_0311": "ns_0202", "ns_0259": "ns_0254",                # 0.95
         "ns_0306": "ns_0201", "ns_0252": "ns_0240"}                                                            # white


def _win_h(a, z):
    w, h = VD[a]
    return min(1.0, (9 / 16) / (h / w)) / z


def NSc(a, z=1.4, du=0.0, ey=0.38):
    """window centre that puts the left eye at output height ey (chin clear of the caption band)."""
    x, y, _ = EYE[DIMOF[a]]
    return round(x + du, 4), round(y + (0.5 - ey) * _win_h(a, z), 4)


_ZMIN = {"ns_0228": 1.8, "ns_0340": 2.8}      # Sasuke at the edge of 0228; Sakura + Kakashi in 0340 (tight eye only)


def NS(a, z=1.4, g=None, du=0.0, ey=0.38, **kw):
    z = max(z, _ZMIN.get(a, 0))
    u, v = NSc(a, z, du, ey)
    return S(a, u, v, z, g, **kw)


def E(a, z=2.3, g=None, **kw):      # the eye itself, big
    return NS(a, z, g, du=-0.02, ey=0.36, **kw)


def DP(a, z=1.4, sp=None, g=None, du=0.0, ey=0.38):   # duo panel tuple for an ns_ frame
    z = max(z, _ZMIN.get(a, 0))
    u, v = NSc(a, z, du, ey)
    return (a, u, v, z, sp, g)


def EO2(a, t=0.0, z=1.3, **kw):     # the eye flares open (red flare + ring) on the left eye of an ns_ frame
    x, y, r = EYE[DIMOF.get(a, a)]
    return dict({"kind": "eye_open", "src_at": [x, y], "r": int(max(24, min(90, r * z * 1.1))), "t": t, "dur": 0.5}, **kw)


def IZE(a, t=0.3, **kw):            # izanagi centred on the eye of an ns_ frame
    x, y, _ = EYE[DIMOF.get(a, a)]
    return IZ(t, at=(x, y), **kw)


def TICKP(a, v0=0.15, v1=0.4):      # the counter moment: surge + impact + the eye dims a shade
    return [GOLD(0.05, glow=0.6), IMP(0.6, k=0.7), DIM(v0, 0.5, v1=v1, dur=1.4), EO2(a, 0.6)]


def PRICE(a, t=0.4, v0=0.1, v1=0.35):   # the script names the price: the eye loses a little light
    return [DIM(v0, t, v1=v1, dur=1.8), EO2(a, t + 0.2)]


# ============================================================== alternatives + allocator
# A(shot, alt, alt..): the first that keeps the reuse rules (cap, 3 shots / 20 s lock, 10 shots between near-duplicates) wins;
# by default the least-used candidate is taken (`strict=True`: the first feasible in the given order).
_NEAR = _j.load(open(PLAN / "near_s4.json"))
_CAP = 5


def A(*c, strict=False):
    d = dict(c[0])
    d["_alts"] = [dict(x) for x in c]
    d["_strict"] = strict
    return d


def SP(t, **kw):                     # pool tuple -> shot
    return S(t[0], t[1], t[2], t[3], t[4] if len(t) > 4 else None, **kw)


def AL(pool, strict=False, **kw):
    return A(*[SP(t, **kw) for t in pool], strict=strict)


def NA(pool, z=1.4, g=None, pw=None, eye=False, strict=False, **kw):
    """an ns_ face from a dim pool; pw(asset) -> its power (eye coordinates differ per frame)."""
    out = []
    for a in pool:
        if a == "ns_0340" and not eye:
            continue
        k = dict(kw)
        if pw:
            k["power"] = pw(a)
        out.append(E(a, z, g, **k) if eye else NS(a, z, g, **k))
    return A(*out, strict=strict)


N6 = ["ns_0321", "ns_0235", "ns_0216", "ns_0327", "ns_0351", "ns_0228"]      # 400 / 300: dim 0.6
N8 = ["ns_0334", "ns_0223", "ns_0244"]       # 200 / 100: dim 0.8 (0340: Sakura + Kakashi crowd the face; 0358: lying in grass)
N95 = ["ns_0259", "ns_0317", "ns_0305", "ns_0311"]                            # 10 / 1: dim 0.95
NW = ["ns_0252", "ns_0306"]                                                   # 0: white
MK_EYE = [("3101", .8, .36, 2.5), ("2921", .8, .33, 2.5), ("2885", .6, .3, 1.7), ("2922", .5, .36, 1.7), ("0808", .5, .3, 2.0, N),
          ("2966", .8, .3, 2.5, N)]       # 3101 / 2921: Kabuto + Orochimaru at the left; 2966: Deidara at the left
MK_STAND = [("1425", .38, .45, 1.5, N), ("2971", .4, .45, 1.5, N), ("0808", .5, .4, 1.3, N),
            ("0767", .5, .45, 1.2), ("2922", .5, .42, 1.2)]
MK_SWIRL = [("0761", .5, .45, 1.2), ("2856", .5, .5, 1.15, N), ("0693", .5, .5, 1.15, N)]
MK_THRU = [("0693", .5, .5, 1.2, N), ("0761", .5, .45, 1.3), ("2856", .5, .5, 1.25, N)]
MK_BLADE = [("0706", .5, .5, 1.25, N), ("0693", .5, .5, 1.25, N)]
SF = [("2783", .5, .42, 1.35, N), ("2787", .5, .4, 1.35), ("1421", .5, .45, 1.35), ("2775", .5, .42, 1.35, N),
      ("3031", .3, .42, 1.6), ("2912", .25, .42, 1.7, N)]
SM = [("2321", .5, .42, 1.35, N), ("0925", .5, .45, 1.25), ("1245", .5, .5, 1.25), ("3031", .3, .42, 1.6), ("2775", .5, .42, 1.35, N),
      ("2783", .5, .42, 1.4, N)]
SM_LATE = SM + [("2876", .5, .45, 1.3), ("1421", .5, .45, 1.4)]
SCRY = [("0933", .5, .42, 1.35, N), ("2785", .5, .42, 1.4, N), ("2321", .5, .42, 1.3, N)]
AMA = [("2411", .5, .5, 1.2), ("3091", .35, .45, 1.6), ("1444", .5, .5, 1.2, N), ("2410", .5, .5, 1.2, N)]
KUR = [("0959", .5, .45, 1.3), ("2378", .5, .45, 1.15), ("2380", .5, .45, 1.15), ("2382", .5, .45, 1.15), ("3025", .5, .45, 1.15),
       ("0598", .5, .45, 1.2), ("2375", .5, .45, 1.2), ("1189", .5, .45, 1.15)]
CL = [("2485", .5, .45, 1.15, N), ("3014", .5, .45, 1.15, N), ("3024", .5, .45, 1.15, N), ("2727", .5, .45, 1.15, N),
      ("3040", .5, .42, 1.2, N), ("3013", .5, .45, 1.15, N), ("0349", .5, .45, 1.15, N)]
SMOKE = [("0556", .5, .5, 1.2, N), ("1988", .5, .5, 1.2, N)]
# ============================================================== CH1  XIII. SASUKE SHOULD HAVE DIED 100 TIMES (b001-b046), night
# b001 as equal cuts, not a grid_plan run: the engine starts the first beat's run at 0.0 under the chapter card (reported)
B("b001", S("sc_0003", .5, .45, 1.05, None, camera="slow_push_in", power=RAY(0.6)),
     AL(MK_SWIRL, power=SPD(0.0, dur=0.6)),
     AL(MK_THRU, power=[CHR(0.1, k=8), IMP(0.15, k=0.6)]))
B("b002", NS("ns_0235", 1.35, N, power=SHK(0.0, k=8)))
CUTS("b003", [0, .5, 1], S("2922", .5, .42, 1.25, None, camera="slow_pull_out"), S("3101", .8, .36, 2.5, None, power=CHR(0.3, k=5)))
CUTS("b004", [0, .5, 1], S("2784", .5, .45, 1.2, N), S("2775", .5, .42, 1.3, N, power=SHK(0.2, k=4)))
B("b005", S("2783", .5, .42, 1.3, N))
CUTS("b006", [0, .5, 1], S("1425", .38, .45, 1.5, N), S("2885", .6, .3, 1.7, None, camera="slow_push_in"))
CUTS("b007", [0, .4, 1], S("2773", .5, .5, 1.1, N, camera="slow_push_in"), E("ns_0321", 2.4, None, power=PRICE("ns_0321", 0.6)))
B("b008", S("3101", .8, .36, 2.5, None, camera="slow_push_in", power=RAY(0.3)))
B("b009", NS("ns_0228", 1.45, N))
CUTS("b010", [0, .42, 1], S("0808", .5, .4, 1.35, N), S("2358", .5, .45, 1.2, None, power=MEM(0.2)))
B("b011", AL(MK_EYE[2:] + MK_EYE[:2], strict=True, camera="slow_push_in"))
CUTS("b012", [0, .45, 1], S("2692", .3, .45, 1.4, None, power=MEM(0.2)), S("0767", .5, .45, 1.2, None, camera="slow_push_in"))
CUTS("b013", [0, .45, 1], S("0919", .5, .45, 1.15, None, camera="slow_push_in", power=[MEM(0.2), RAY(0.6)]), S("0598", .5, .45, 1.2, None))
D("b014#0", "side", DP("ns_0327", 1.4, "NARUTO", N), ("0959", .5, .45, 1.3, None), react=0.5)
B("b015", S("2485", .5, .45, 1.15, N, camera="impact_punch_zoom", power=[IMP(0.0), SHK(0.0, k=10), SPD(0.0, dur=0.6)]))
G("b016", ("real", 0, .3, S("3040", .5, .42, 1.2, N, power=SPD(0.0))), ("g9", .3, .72),
  ("real", .72, 1, AL(MK_THRU, power=[CHR(0.0, k=10), IMP(0.1)])))
CUTS("b017", [0, .5, 1], S("3014", .5, .45, 1.15, N, power=SHK(0.0, k=6)), S("3013", .5, .45, 1.2, N, power=SPD(0.0)))
CUTS("b018", [0, .33, .62, 1], S("3024", .5, .45, 1.15, N), S("0706", .5, .5, 1.3, N, power=SPD(0.0, dur=0.5)),
     S("2966", .8, .3, 2.5, N, camera="slow_push_in", power=RAY(0.4)))
B("b019", NA(N6, 1.4, N, pw=lambda a: SHK(0.0, k=8)))
B("b020", AL(MK_EYE, strict=True, camera="slow_push_in"))
D("b021#0", "side", ("2922", .5, .42, 1.35, None), DP("ns_0216", 1.4, None, N), react=0.5, power=SHK(0.5, k=3))
B("b022", E("ns_0327", 2.3, N, camera="slow_push_in", power=PRICE("ns_0327", 1.2)))
CUTS("b023", [0, .5, 1], AL(MK_STAND), S("2896", .5, .45, 1.15, None, power=[MEM(0.2), IZ(1.0)]))
B("b024", NA(N6, 1.3, N, pw=lambda a: IMP(0.0, k=0.6)))
CUTS("b025", [0, .5, 1], AL(MK_STAND, camera="slow_pull_out"), AL(SF))
CUTS("b026", [0, .55, 1], AL(MK_EYE, strict=True, camera="slow_push_in", power=CHR(0.4, k=5)), S("0627", .5, .45, 1.2, N))
B("b027", AL(SF))
CUTS("b028", [0, .5, 1], S("2781", .5, .45, 1.3, None, power=SPD(0.0)), S("2683", .5, .42, 1.55, N, power=SEAL(t=0.2)))
CUTS("b029", [0, .35, 1], S("0556", .5, .5, 1.15, N, power=IMP(0.0)), NA(N6, 1.35, N, pw=lambda a: [IMP(0.4), SHK(0.4, k=8)]))
B("b030", AL(SM, camera="slow_push_in", power=GOLD(1.8, glow=0.5)))
CUTS("b031", [0, .4, .72, 1], NA(N6, 1.4, N, pw=lambda a: IZE(a, 0.3)), NA(N6, 2.3, N, eye=True, pw=lambda a: PRICE(a, 0.3)),
     AL(MK_THRU, power=CHR(0.1, k=6)))
CUTS("b032", [0, .33, .66, 1], AL(MK_SWIRL, power=SPD(0.0)), S("3085", .5, .45, 1.3, None, power=[CHR(0.0, k=6), SPD(0.1)]),
     AL(MK_BLADE, power=SPD(0.0, dur=0.5)))
G("b033", ("real", 0, .3, S("2683", .5, .42, 1.55, N, power=[SEAL(t=0.1), IZ(1.2)])), ("g9", .3, .75),
  ("real", .75, 1, AL(SMOKE, power=[IMP(0.0), IZ(0.3)])))
D("b034#0", "side", DP("ns_0351", 1.4, "NARUTO", N), ("2775", .5, .42, 1.35, None, N), react=0.45, power=SHK(0.0, k=5))
CUTS("b035", [0, .45, 1], S("2639", .5, .5, 1.1, None, power=MEM(0.2)), S("2649", .5, .42, 1.3, None, power=MEM(0.2)))
CUTS("b036", [0, .5, 1], AL(MK_STAND, power=IZ(0.4)), S("2683", .5, .42, 1.55, N, power=[SEAL(t=0.0), IZ(0.6)]))
B("b037", AL(SCRY))
D("b038#0", "side", DP("ns_0327", 1.45, "NARUTO", N), ("1421", .5, .45, 1.3, None), react=0.5, power=IMP(0.0, k=0.5))
G("b039", ("real", 0, .25, S("3024", .5, .45, 1.2, N, power=SPD(0.0))), ("g9", .25, .72),
  ("real", .72, 1, NA(N6, 1.4, N, pw=lambda a: [IZE(a, 0.2), IMP(0.3)])))
CUTS("b040", [0, .45, tickf("b040"), 1], S("2803", .5, .5, 1.15, N, camera="slow_push_in"), AL(SF),
     NA(N6, 2.4, None, eye=True, pw=lambda a: TICKP(a)))
D("b041#0", "side", ("2785", .5, .42, 1.4, "SASUKE", N), DP("ns_0216", 1.4, None, N), react=0.5)
B("b042", NS("ns_0235", 1.6, N, camera="slow_push_in"))
B("b043", AL(MK_STAND, camera="slow_push_in"))
CUTS("b044", [0, .35, .68, 1], S("2784", .5, .45, 1.3, N), S("3009", .5, .45, 1.25, None), S("2644", .7, .45, 1.5, N))
CUTS("b045", [0, .45, 1], AL(SF), S("0925", .5, .45, 1.2, None, camera="slow_push_in", power=IMP(0.4, k=0.5)))
D("b046#0", "side", ("2321", .5, .42, 1.35, "SASUKE", N), DP("ns_0228", 1.4, None, N), react=0.45, power=SHK(0.0, k=6))

# ============================================================== CH2  XIV. SIDE BY SIDE AGAIN (b047-b108), night
CUTS("b047", [0, .5, 1], S("0022", .5, .45, 1.1, None, power=MEM(0.3)), S("0023", .5, .45, 1.15, None, power=MEM(0.2)))
CUTS("b048", [0, .45, .72, 1], S("sc_0003", .44, .35, 1.4, None, camera="slow_push_in"),
     E("ns_0351", 2.2, N, power=EO2("ns_0351", 0.2)), S("1245", .5, .5, 1.15, None, power=IMP(0.2, k=0.5)))
B("b049", NS("ns_0216", 1.4, N))
D("b050#0", "side", ("2641", .5, .42, 1.3, "SASUKE", N), ("0706", .5, .5, 1.3, None, N), react=0.5)
CUTS("b051", [0, .5, 1], AL(SM, camera="slow_push_in", power=RAY(0.3)), AL(MK_THRU, power=CHR(0.2, k=6)))
B("b052", NA(N6))
B("b053", AL(SM, camera="slow_push_in", power=IMP(0.5, k=0.5)))
CUTS("b054", [0, .55, 1], NS("ns_0351", 1.35, N, power=SHK(0.2, k=6)), AL(CL, power=SPD(0.0)))
CUTS("b055", [0, .36, .66, 1], S("2644", .7, .45, 1.5, N), AL(MK_BLADE, power=SPD(0.0, dur=0.6)), AL(SMOKE, power=IMP(0.0)))
B("b056", S("2411", .5, .5, 1.2, None, power=[IMP(0.0), SHK(0.0, k=12)]))
CUTS("b057", [0, .35, .66, 1], AL(AMA), AL(MK_SWIRL, power=CHR(0.0, k=6)), NA(N6, 1.4, N, pw=lambda a: IZE(a, 0.3)))
B("b058", AL(SF))
B("b059", NA(N6))
CUTS("b060", [0, .25, .5, .75, 1], AL(MK_THRU, power=CHR(0.0, k=8)), AL(AMA, power=IMP(0.0)),
     NA(N6, 1.5, N, pw=lambda a: IZE(a, 0.2)), AL(AMA, power=SPD(0.0)))
CUTS("b061", [0, .5, 1], NA(N6, 2.3, N, eye=True, pw=lambda a: PRICE(a, 0.4)), AL(SF))
CUTS("b062", [0, .5, 1], AL(SF), AL(SM, camera="slow_push_in"))
D("b063#0", "side", DP("ns_0351", 1.4, "NARUTO", N), ("2781", .5, .42, 1.35, None), react=0.5)
B("b064", AL(SF))
B("b065", AL(CL, power=SHK(0.0, k=6)))
CUTS("b066", [0, .2, .4, .62, 1], AL(MK_SWIRL, power=SPD(0.0)), AL(SMOKE, power=IMP(0.0)),
     NA(N6, 1.45, N, pw=lambda a: [IZE(a, 0.1), SHK(0.0, k=8)]),
     AL(AMA, power=[IMP(0.0), SHK(0.0, k=12), SPD(0.1)]))
CUTS("b067", [0, .5, 1], AL(MK_STAND, power=CHR(0.5, k=6)), AL(AMA))
B("b068", AL(MK_EYE, camera="slow_push_in"))
CUTS("b069", [0, .55, 1], AL(CL), S("0660", .5, .5, 1.15, N, power=SPD(0.0)))
B("b070", S("2641", .5, .42, 1.4, N, camera="slow_push_in"))
CUTS("b071", [0, .28, .52, .76, 1], S("0824", .2, .28, 2.2, N, power=SPD(0.0)),
     S("2338", .5, .5, 1.2, N, power=IMP(0.0, hue="blue")), S("1625", .5, .5, 1.15, N, power=IMP(0.0)),
     S("0146", .5, .5, 1.15, N, power=SHK(0.0, k=8)))
B("b072", AL(MK_STAND, camera="slow_pull_out"))
B("b073", NA(N6, 1.4, N, pw=lambda a: IMP(0.0)))
CUTS("b074", [0, .33, .66, 1], S("2745", .5, .5, 1.15, None, power=SPD(0.0)), S("2673", .5, .5, 1.15, N, power=SHK(0.0, k=8)),
     AL(MK_STAND))
B("b075", AL(SM, camera="slow_push_in", power=RAY(0.4)))
CUTS("b076", [0, .25, .5, .75, 1], AL(AMA, power=IMP(0.0)), AL(MK_BLADE, power=SPD(0.0)),
     AL(AMA, power=SHK(0.0, k=10)), AL(AMA, power=[CHR(0.0, k=8), IMP(0.1)]))
B("b077", AL(MK_STAND, camera="slow_pull_out"))
B("b078", AL(SM, camera="slow_push_in", power=GOLD(1.0, glow=0.4)))
B("b079", NS("ns_0351", 1.3, N, power=SHK(0.0, k=8)))
B("b080", AL(SF))
CUTS("b081", [0, .45, tickf("b081"), 1], S("2968", .55, .45, 1.2, N, power=MEM(0.2)),
     AL(SF, power=MEM(0.2)), NA(N8, 2.3, None, eye=True, pw=lambda a: TICKP(a, 0.2, 0.45)))
CUTS("b082", [0, .55, 1], NA(N8), AL(KUR))
B("b083", AL(MK_EYE, camera="slow_push_in"))
B("b084", NA(N8, 1.6, N, pw=lambda a: SHK(0.0, k=8)))
B("b085", AL(MK_EYE, camera="slow_push_in"))
CUTS("b086", [0, .2, .4, .6, .8, 1], AL(MK_SWIRL, power=SPD(0.0)), S("2644", .7, .45, 1.6, N, power=CHR(0.0, k=6)),
     AL(MK_BLADE, power=SPD(0.0)), AL(SMOKE, power=IMP(0.0)),
     NA(N8, 1.5, N, pw=lambda a: [IMP(0.0), SHK(0.0, k=12), CHR(0.1, k=8)]))
B("b087", NA(N8, 1.6, N, pw=lambda a: [SHK(0.0, k=12), CHR(0.0, k=6)]))
CUTS("b088", [0, .5, 1], NA(N8, 2.3, None, eye=True, camera="slow_push_in", pw=lambda a: [IZE(a, 0.3)] + PRICE(a, 1.0, 0.2, 0.45)),
     AL(MK_EYE, power=RAY(0.3)))
CUTS("b089", [0, .55, 1], AL(SF, camera="slow_push_in"), AL(SF))
B("b090", NA(N8))
B("b091", AL(MK_STAND, camera="slow_push_in"))
B("b092", S("2781", .5, .42, 1.4, None, power=[SHK(0.0, k=10), IMP(0.0, k=0.6)]))
CUTS("b093", [0, .5, 1], AL(AMA, power=IMP(0.0)), AL(MK_THRU, power=CHR(0.0, k=8)))
CUTS("b094", [0, .5, 1], AL(SM), AL(SF))
CUTS("b095", [0, .5, 1], AL(MK_STAND, camera="slow_pull_out"), S("0627", .5, .45, 1.15, N))
G("b096", ("real", 0, .22, AL(CL, power=SPD(0.0))), ("real", .22, .42, S("1238", .5, .5, 1.15, N, power=IMP(0.0, hue="blue"))),
  ("g9", .42, .8), ("real", .8, 1, NA(N8, 1.4, N, pw=lambda a: [IZE(a, 0.2), IMP(0.3)])))
CUTS("b097", [0, .5, 1], S("3025", .5, .45, 1.15, None, camera="slow_push_in"), AL(KUR, camera="slow_push_in", power=DIM(0.0, 0.5, v1=0.35, dur=2.0)))
B("b098", S("1189", .5, .45, 1.2, None, camera="slow_push_in"))
CUTS("b099", [0, .45, 1], S("1265", .55, .5, 1.1, N, camera="slow_push_in"), NA(N8, 2.4, None, eye=True, pw=lambda a: PRICE(a, 0.6, 0.25, 0.5)))
B("b100", S("2785", .5, .42, 1.4, N, camera="slow_push_in"))
B("b101", S("2803", .5, .5, 1.15, N, camera="slow_push_in"))
CUTS("b102", [0, .5, 1], AL(SCRY), AL(SM, power=SHK(0.0, k=6)))
CUTS("b103", [0, .55, 1], NA(N8, camera="slow_push_in"), S("0646", .4, .45, 1.3, None, power=MEM(0.2)))   # the promise: Sakura in the snow
D("b104#0", "side", DP("ns_0244", 1.5, "NARUTO"), ("2783", .5, .42, 1.4, None, N), react=0.45, power=IMP(0.0, k=0.5))
CUTS("b105", [0, .45, 1], AL(SF), AL(SM[1:3], camera="slow_push_in", power=GOLD(0.8, glow=0.5)))
CUTS("b106", [0, .2, .4, .6, .8, 1], AL(MK_SWIRL, power=SPD(0.0)), AL(MK_THRU, power=CHR(0.0, k=8)),
     AL(MK_BLADE, power=SPD(0.0)), AL(SMOKE, power=IMP(0.0)),
     AL(SMOKE, power=[IZ(0.1), SHK(0.0, k=10)]))
CUTS("b107", [0, tickf("b107"), 1], AL(SMOKE, camera="slow_push_in"), NA(N8, 2.4, N, eye=True, pw=lambda a: TICKP(a, 0.25, 0.5)))
CUTS("b108", [0, .55, 1], AL(MK_EYE, camera="slow_push_in", power=CHR(0.5, k=5)), S("2773", .5, .5, 1.15, N, camera="slow_pull_out"))

# ============================================================== CH3  XV. 1 LEFT (b109-b172), night
CUTS("b109", [0, .5, 1], S("3085", .5, .45, 1.1, None, camera="slow_push_in"), AL(MK_STAND))
CUTS("b110", [0, .5, 1], AL(MK_STAND), NA(N8, 2.3, None, eye=True, pw=lambda a: RAY(0.4)))
B("b111", AL(MK_EYE[2:] + MK_EYE[:2], strict=True, camera="slow_push_in", power=RAY(0.4)))
CUTS("b112", [0, .5, 1], S("0168", .5, .45, 1.2, None, power=MEM(0.3)), NA(N8, 2.4, N, eye=True, pw=lambda a: PRICE(a, 0.5, 0.25, 0.55)))
B("b113", NA(N8, camera="slow_push_in"))
CUTS("b114", [0, .55, 1], AL(MK_STAND), S("2784", .5, .45, 1.25, N))
CUTS("b115", [0, .5, 1], S("0627", .5, .45, 1.25, N), AL(MK_STAND, power=CHR(0.3, k=6)))
B("b116", S("2803", .5, .5, 1.2, N, camera="slow_push_in"))
B("b117", S("2781", .5, .42, 1.3, None))
B("b118", NA(N8, 1.5, None, pw=lambda a: SHK(0.0, k=8)))
B("b119", AL(SF, camera="slow_push_in"))
CUTS("b120", [0, .5, 1], AL(SF), AL(SM))
CUTS("b121", [0, .25, .5, .75, 1], S("2673", .5, .5, 1.2, N, power=[SPD(0.0), SHK(0.0, k=6)]), NA(N8, 1.4, N, pw=lambda a: IZE(a, 0.2)),
     AL(MK_THRU, power=[CHR(0.0, k=8), IMP(0.1), IZ(0.5)]), NA(N8, 2.0, N, eye=True, pw=lambda a: IZE(a, 0.2)))
CUTS("b122", [0, .45, 1], NA(N8, 1.4, M), NA(N8, 2.0, M, eye=True, pw=lambda a: [DIM(0.3, 0.3, v1=0.7, dur=2.5)]))
B("b123", AL(CL, power=SHK(0.0, k=8)))
CUTS("b124", [0, .33, .66, 1], S("3008", .4, .5, 1.2, None), S("1735", .72, .4, 1.6, N), S("2665", .5, .42, 1.3, N))
CUTS("b125", [0, .6, 1], NA(N8), S("0023", .5, .45, 1.2, None, power=MEM(0.1)))
G("b126", ("real", 0, .25, AL(CL, power=SPD(0.0))), ("g9", .25, .65),
  ("real", .65, .82, S("0613", .5, .45, 1.2, None, power=[IMP(0.0, hue="blue"), SPD(0.0)])), ("real", .82, 1, S("0660", .5, .5, 1.2, N, power=IMP(0.0))))
CUTS("b127", [0, .5, 1], AL(CL, power=SHK(0.0, k=8)), AL(CL, power=IMP(0.0)))
B("b128", AL(MK_EYE, camera="slow_push_in"))
CUTS("b129", [0, .45, tickf("b129"), 1], AL(CL), S("2803", .5, .5, 1.15, N),
     E("ns_0259", 2.3, N, power=TICKP("ns_0259", 0.3, 0.6)))
B("b130", AL(MK_STAND, camera="slow_push_in"))
D("b131#0", "side", DP("ns_0317", 1.4, "NARUTO"), ("2885", .64, .3, 1.7, None), react=0.5, power=SHK(0.0, k=6))
B("b132", AL(MK_STAND, camera="slow_push_in"))
G("b133", ("real", 0, .28, AL(CL, power=IMP(0.0))), ("g6", .28, .64),
  ("real", .64, .82, AL(MK_THRU, power=CHR(0.0, k=8))), ("real", .82, 1, AL(AMA, power=SPD(0.0))))
B("b134", S("2380", .5, .45, 1.15, None, camera="slow_push_in"))
B("b135", S("2533", .65, .45, 1.5, N, camera="slow_push_in"))
CUTS("b136", [0, .5, 1], AL(SF), AL(MK_SWIRL, power=SPD(0.3)))
B("b137", AL(SF, power=SHK(0.0, k=5)))
B("b138", AL(CL, power=SHK(0.0, k=10)))
CUTS("b139", [0, .3, .54, .72, .87, 1], AL(MK_BLADE + MK_SWIRL + MK_THRU, power=SPD(0.0)),
     S("2683", .5, .42, 1.55, N, power=[SEAL(t=0.1), IZ(0.9)]), AL(SMOKE, power=[IMP(0.0), IZ(0.5)]),
     S("2968", .55, .45, 1.3, N, power=[SHK(0.0, k=10), IZ(0.4)]), AL(CL, power=[CHR(0.0, k=10), IZ(0.2)]))
G("b140", ("g4", 0, .62), ("real", .62, 1, AL(SMOKE, power=[IZ(0.1, k=1.2), IMP(0.15, k=0.6)])))
CUTS("b141", [0, .55, 1], AL(SCRY), AL(SCRY, power=SHK(0.0, k=5)))
B("b142", AL(MK_STAND, camera="slow_push_in"))
# --- THE MOMENT: drop (held, near-still: the s1 flash-forward frame), then the blink-back and "1 LEFT" on the huge hit
B("b143", S("2922", .5, .42, 1.25, None, pan=True, camera="slow_push_in", cam_amp=0.15, power=[IMP(0.0, k=0.8), SHK(0.0, k=6)]))
_T144 = round(_TICK["b144"]["time"] - (_TICK["b144"]["roll_start"] - 0.15), 2)      # the landing, inside shot B
CUTS("b144", [0, tickf("b144"), 1],
     S("ns_0317", .77, .269, 1.35, None, pan=True, camera="slow_push_in", cam_amp=0.3,
       power=[IZE("ns_0317", 0.45, k=1.2), EO2("ns_0317", 0.05)]),
     E("ns_0305", 2.4, None, camera="slow_push_in", cam_amp=0.12,
       power=[FL(_T144, k=1.0), SHK(_T144, k=16), EO2("ns_0305", _T144 - 0.05), DIM(0.3, _T144 + 0.1, v1=0.6, dur=0.6)]))
CUTS("b145", [0, .55, 1], S("3101", .8, .36, 2.5, None, power=CHR(0.2, k=5)),
     S("0808", .5, .4, 1.3, N, pan=True, power=SHK(0.1, k=6)))
B("b146", S("ns_0311", .76, .4, 1.3, None, pan=True, cam_amp=0.18))
CUTS("b147", [0, .5, 1], S("da_0001", .117, .117, 1.15, None, pan=True, power=MEM(0.2)), S("2680", .5, .292, 1.3, None, pan=True, power=MEM(0.2)))
CUTS("b148", [0, .45, 1], S("2901", .5, .45, 1.2, None, power=[MEM(0.2), DIM(0.0, 1.0, v1=0.4, dur=2.0)]),
     NS("ns_0259", 1.5, N, camera="slow_push_in"))
CUTS("b149", [0, .55, 1], AL(MK_EYE[1:], camera="slow_push_in"), AL(SM))
B("b150", S("2375", .5, .45, 1.2, None, camera="slow_push_in"))
D("b151#0", "side", DP("ns_0311", 1.4, "NARUTO", N), ("2787", .5, .4, 1.35, None), react=0.5)
D("b152#0", "side", ("2912", .25, .42, 1.7, "SASUKE", N), DP("ns_0259", 1.45, None, N), react=0.5)
B("b153", S("2533", .65, .45, 1.6, N))
B("b154", S("3085", .3, .5, 1.7, None, camera="slow_push_in"))      # the ruins go quiet: the dark hall (crop left: Itachi on the throne)
CUTS("b155", [0, .5, 1], AL(MK_BLADE + MK_SWIRL + MK_STAND, power=SPD(0.0)), S("2644", .7, .45, 1.6, N, camera="slow_push_in"))
B("b156", E("ns_0305", 2.2, N, camera="slow_push_in", cam_amp=0.25, power=[EO2("ns_0305", 4.8), RAY(5.0, k=0.4)]))
B("b157", S("2683", .5, .42, 1.55, N, power=SEAL(t=0.2)))
CUTS("b158", [0, .62, 1], S("sc_0003", .33, .3, 1.9, None, camera="slow_push_in", power=[IMP(0.0, k=1.0), SHK(0.0, k=14)]),
     NS("ns_0317", 1.5, None, power=[IZE("ns_0317", 0.3, k=1.3), GOLD(1.2, glow=0.6)]))
CUTS("b159", [0, .45, tickf("b159"), 1], NS("ns_0252", 1.4, N, camera="slow_push_in"), AL(SF),
     E("ns_0306", 2.5, N, power=[GOLD(0.05, glow=0.5), FL(0.6, k=0.8), DIM(0.6, 0.5, v1=1.0, dur=1.2)]))
D("b160#0", "side", ("2533", .65, .45, 1.6, "NARUTO", N), ("2785", .5, .42, 1.4, None, N), react=0.5)
CUTS("b161", [0, .5, 1], AL(MK_STAND), AL(MK_EYE, camera="slow_push_in"))
CUTS("b162", [0, .5, 1], AL(MK_BLADE + MK_EYE + MK_STAND, power=SPD(0.0)), NS("ns_0252", 1.45, N))
CUTS("b163", [0, .5, 1], AL(SM_LATE, power=[IMP(0.0), SHK(0.0, k=14), SPD(0.0)]), S("2892", .5, .45, 1.15, None, power=[IMP(0.0), CHR(0.0, k=8)]))
CUTS("b164", [0, .35, .68, 1], AL(AMA, power=IMP(0.0)), S("3049", .5, .45, 1.15, None, power=BLUE(0.3, glow=0.5)),
     S("2892", .5, .45, 1.15, None, power=SHK(0.0, k=8)))
CUTS("b165", [0, .55, 1], S("2907", .5, .45, 1.2, None, camera="slow_push_in"), AL(SM_LATE))
CUTS("b166", [0, .33, .66, 1], AL(MK_EYE, strict=True), AL(AMA), E("ns_0306", 2.3, N))
B("b167", AL([MK_STAND[1], ("0767", .5, .45, 1.2)], camera="slow_push_in", power=CHR(0.5, k=5)))     # the mask frames are spent by here
CUTS("b168", [0, .5, 1], AL(MK_SWIRL + MK_STAND, power=CHR(0.2, k=6)), S("2533", .65, .45, 1.45, N, camera="slow_pull_out"))
B("b169", S("2876", .5, .45, 1.2, None, power=SHK(0.0, k=6)))
B("b170", NS("ns_0306", 1.6, N, camera="slow_push_in", power=IMP(0.4, k=0.4)))
D("b171#0", "side", DP("ns_0252", 1.45, "NARUTO", N), ("0933", .5, .42, 1.4, None, N), react=0.5)
CUTS("b172", [0, .45, 1], S("2784", .5, .45, 1.2, N), S("2533", .65, .45, 1.3, N, camera="slow_pull_out"))

# ============================================================== CH4  XVI. WHAT GROWS BACK (b173-b204): rain, then the hospital
B("b173", S("sc_0262", .5, .5, 1.0, None))
B("b174", S("sc_0263", .5, .45, 1.05, None, camera="slow_push_in"))
B("b175", S("3009", .5, .45, 1.3, None, camera="slow_push_in"))
B("b176", S("0540", .5, .5, 1.1, M, camera="pan_lr"))
B("b177", S("sc_0264", .5, .45, 1.05, None))
D("b178#0", "side", ("2912", .25, .42, 1.7, "SASUKE", M), ("1803", .5, .42, 1.3, None, M), react=0.5)
CUTS("b179", [0, .5, 1], S("0376", .5, .42, 1.3, M), S("2775", .5, .42, 1.3, M))
B("b180", S("0719", .45, .42, 1.4, M, camera="slow_pull_out"))
CUTS("b181", [0, .45, 1], S("2854", .5, .45, 1.15, None, power=MEM(0.2)), S("sc_0265", .5, .5, 1.05, None, power=GOLD(2.0, glow=0.5)))
B("b182", S("1170", .5, .42, 1.2, M, power=SHK(0.0, k=4)))
D("b183#0", "side", ("sc_0263", .5, .42, 1.3, "SASUKE"), ("2666", .5, .42, 1.4, None, M), react=0.5)
B("b184", S("2649", .5, .42, 1.25, None, camera="slow_push_in"))
CUTS("b185", [0, .5, 1], S("2433", .5, .42, 1.3, None), S("2648", .62, .45, 1.5, None))
CUTS("b186", [0, .55, 1], S("2424", .5, .42, 1.3, None, camera="slow_push_in", power=RAY(0.5)), S("2637", .5, .45, 1.1, None, camera="slow_pull_out"))
CUTS("b187", [0, .45, 1], S("1870", .5, .5, 1.1, None), S("0222", .5, .5, 1.1, None))
CUTS("b188", [0, .2, .4, .6, .8, 1], S("1338", .5, .42, 1.3, None), S("1485", .5, .42, 1.3, None), S("0855", .5, .45, 1.2, None),
     S("2956", .5, .42, 1.3, None), S("1590", .5, .42, 1.3, None))
CUTS("b189", [0, .5, 1], S("2383", .5, .45, 1.1, None), S("1811", .5, .42, 1.3, None, camera="slow_push_in"))
B("b190", S("3017", .5, .35, 2.0, None))
D("b191#0", "side", ("2787", .5, .4, 1.3, "SASUKE"), ("2860", .5, .42, 1.3, "NARUTO"), react=0.45, absorb=["b192"])
B("b193", S("0699", .5, .42, 1.3, None))
B("b194", S("2546", .5, .42, 1.3, None))
CUTS("b195", [0, .5, 1], S("0702", .5, .5, 1.3, None, camera="slow_push_in", power=RAY(0.4)), S("1443", .5, .45, 1.2, None, power=MEM(0.2)))
B("b196", S("2785", .5, .42, 1.4, None))
B("b197", S("1590", .5, .42, 1.4, None))
B("b198", S("2912", .25, .42, 1.6, None))
CUTS("b199", [0, .5, 1], S("1054", .5, .45, 1.25, None), S("3041", .5, .5, 1.1, None, power=RAY(0.6)))
B("b200", S("2860", .5, .42, 1.25, None, camera="slow_push_in"))
CUTS("b201", [0, .45, 1], S("2678", .5, .5, 1.1, None), E("ns_0306", 2.5, None, camera="slow_push_in", power=[EO2("ns_0306", 2.6)]))
# END SCENE (b202-b204): the mapper folds these into one held shot; plan/end_split.py splits it again (sc_0266, the jar, sc_0261,
# the mask's eye, the ringed eyes)
B("b202", S("sc_0266", .45, .5, 1.05, None, camera="slow_push_in"))
B("b203", S("sc_0261", .5, .5, 1.0, None, camera="slow_push_in"))
B("b204", S("2921", .8, .33, 2.5, None, camera="slow_push_in"))

# ============================================================== THIN: fewer, longer shots (Part 2 standard ~4 s a shot)
# beat -> indices of the pieces to keep (a removed piece is covered by the kept piece before it, so tick cuts stay where they are)
KEEP = {"b164": [0, 1], "b136": [1], "b122": [1], "b095": [0], "b029": [1], "b003": [0], "b004": [1], "b006": [1], "b012": [1], "b013": [0], "b016": [1, 2], "b017": [0], "b018": [2], "b023": [1],
        "b025": [0], "b026": [0], "b028": [1], "b031": [1], "b032": [0], "b033": [0, 1], "b035": [1], "b036": [0],
        "b039": [1, 2], "b040": [0, 2], "b044": [0], "b045": [1], "b047": [0], "b048": [0, 1], "b051": [0], "b054": [0],
        "b055": [0, 1], "b057": [0, 2], "b060": [0, 2], "b061": [0], "b062": [1], "b066": [0, 2, 3], "b067": [0], "b069": [0],
        "b071": [0, 1, 2, 3], "b074": [0, 2], "b076": [0, 1], "b081": [0, 2], "b082": [1], "b086": [0, 2, 3], "b089": [0],
        "b093": [1], "b094": [0], "b096": [0, 1, 2, 3], "b097": [0], "b102": [0], "b105": [1], "b106": [0, 2, 4],
        "b108": [0], "b109": [1], "b110": [0], "b114": [0], "b115": [1], "b120": [0], "b121": [0, 2], "b124": [0, 1, 2],
        "b125": [1], "b126": [1, 2, 3], "b127": [0], "b129": [0, 2], "b133": [1, 2], "b141": [0], "b149": [0], "b155": [0],
        "b159": [0, 2], "b161": [1], "b162": [0], "b165": [0], "b166": [0, 1], "b168": [1], "b172": [1], "b179": [0],
        "b185": [0, 1], "b189": [0, 1], "b199": [0, 1]}


def _thin(b, keep):
    runs = [r for r in C["grid_plan"] if all(e["b"] == b for e in r["cuts"])]
    if runs:
        run = runs[0]
        cuts = run["cuts"]
        fr = [(e.get("f") or [0, 1]) for e in cuts]
        kept = sorted(keep)
        new, shots = [], {}
        for n, k in enumerate(kept):
            f0 = 0.0 if n == 0 else fr[k][0]
            f1 = fr[kept[n + 1]][0] if n + 1 < len(kept) else 1.0
            e = dict(cuts[k])
            e.pop("f", None)
            if (f0, f1) != (0.0, 1.0):
                e["f"] = [round(f0, 4), round(f1, 4)]
            new.append(e)
            if e["k"] == "real":
                shots[n] = OV[f"{b}#{k}"]
        for k in range(len(cuts)):
            OV.pop(f"{b}#{k}", None)
        if len(new) == 1 and new[0]["k"] == "real":
            C["grid_plan"].remove(run)
            OV[f"{b}#0"] = shots[0]
            C["cut_n"][b] = 1
            return
        run["cuts"] = new
        for n, sh in shots.items():
            OV[f"{b}#{n}"] = sh
        C["cut_n"][b] = max(1, len(shots))
    else:
        n = C["cut_n"].get(b, 1)
        sh = [OV.pop(f"{b}#{k}") for k in range(n)]
        for m, k in enumerate(sorted(keep)):
            OV[f"{b}#{m}"] = sh[k]
        C["cut_n"][b] = len(keep)


for _b, _k in KEEP.items():
    _thin(_b, _k)

# ============================================================== allocate the A(..) shots
_EXR = []
for _r in C.get("gap_exempt", []):
    _a, _, _z = _r.partition("..")
    _EXR.append((_ORD.index(_a), _ORD.index(_z or _a)))


def _exempt(b):
    i = _ORD.index(b)
    return any(a <= i <= z for a, z in _EXR)


_slots = []                                # (t0, beat, key or None)
_seen = set()
for _run in C["grid_plan"]:
    for _k, _e in enumerate(_run["cuts"]):
        _b = _e["b"]
        _seen.add(_b)
        _s, _e2 = span(_b)
        f0 = (_e.get("f") or [0, 1])[0]
        _slots.append((_s + f0 * (_e2 - _s), _b, f"{_b}#{_k}" if _e["k"] == "real" else None))
for _b in _ORD:
    if _b in _seen or C["cut_n"].get(_b, 1) == 0:
        continue
    _n = C["cut_n"].get(_b, 1)
    _s, _e2 = span(_b)
    for _k in range(_n):
        _slots.append((_s + _k * (_e2 - _s) / _n, _b, f"{_b}#{_k}" if f"{_b}#{_k}" in OV else None))
_slots.sort()


def _assets(v):
    if "asset_id" in v:
        return [v["asset_id"]]
    return [v["duo"][q]["asset_id"] for q in "abc" if q in v.get("duo", {})]


_uses = {}                                 # asset -> [(slot index, t, exempt)]
for _i, (_t, _b, _key) in enumerate(_slots):
    if _key and "_alts" not in OV[_key]:
        for _a in _assets(OV[_key]):
            _uses.setdefault(_a, []).append((_i, _t, _exempt(_b)))


def _ok(a, i, t, ex):
    us = _uses.get(a, [])
    if len(us) >= _CAP:
        return False
    for j, tj, exj in us:
        if not (ex and exj) and (abs(i - j) < 3 or abs(t - tj) < 20):
            return False
    for nb in _NEAR.get(a, []):
        for j, tj, exj in _uses.get(nb, []):
            if not (ex and exj) and abs(i - j) < 10:
                return False
    return True


_FAILS = []
for _i, (_t, _b, _key) in enumerate(_slots):
    if not _key or "_alts" not in OV[_key]:
        continue
    _v = OV[_key]
    _ex = _exempt(_b)
    _cands = list(enumerate(_v["_alts"]))
    if not _v["_strict"]:
        _cands.sort(key=lambda q: (len(_uses.get(q[1]["asset_id"], [])), q[0]))
    _pick = next((c for _, c in _cands if _ok(c["asset_id"], _i, _t, _ex)), None)
    if _pick is None:
        _pick = _v["_alts"][0]
        _FAILS.append((_key, [c["asset_id"] for c in _v["_alts"]]))
    OV[_key] = _pick
    _uses.setdefault(_pick["asset_id"], []).append((_i, _t, _ex))
if _FAILS:
    print("ALLOC: no candidate keeps the rules:", _FAILS)

_CLn = ["nr_2485", "nr_3014", "nr_3024", "nr_2727", "nr_2999", "nr_3040", "nr_3013", "nr_0349"]
GRID_SETS_PLAN = {
    "b016": _CLn,
    "b033": _CLn,
    "b039": N6 + _CLn,
    "b096": _CLn,
    "b126": _CLn,
    "b133": _CLn,
    "b140": N95,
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


# ch1-ch3 are night in the hideout: every ns_ face gets the night grade (the eye edits are all lit grey-to-day), the eye close-ups mist;
# ns_0351 (dusk) goes too dark under it and keeps its own look
_CH4 = _ORD.index("b173")
for _k, _v in OV.items():
    _b = _k.split("#")[0]
    if _b not in _ORD or _ORD.index(_b) >= _CH4:
        continue
    for _p in ([_v] + [(_v.get('duo') or {}).get(_q) for _q in 'abc']):
        if not _p or not str(_p.get('asset_id', '')).startswith('ns_'):
            continue
        if _p['asset_id'] == 'ns_0351':
            if _p is _v:
                _v['grade'] = None
            else:
                _p.pop('grade', None)
        elif _p is _v and (_p.get('crop') or {}).get('zoom', 1) >= 2.0:
            _p['grade'] = M                # eye close-ups: the night grade kills the last red; mist keeps it readable
        elif not _p.get('grade'):
            _p['grade'] = N

# never the same crop twice (qa gate): a repeated (frame, crop) gets a slightly tighter window, nudged sideways, each time
_SEENC = {}
for _t, _b, _key in _slots:
    _v = OV.get(_key) if _key else None
    if not _v:
        continue
    for _p in ([_v] if "asset_id" in _v else [(_v.get("duo") or {}).get(_q) for _q in "abc"]):   # stills and duo panels alike
        if not _p or not _p.get("crop"):
            continue
        _c = _p["crop"]
        _ck = (_p["asset_id"], _c["x"], _c["y"], _c["zoom"])
        _n = _SEENC.get(_ck, 0)
        _SEENC[_ck] = _n + 1
        if _n:
            _sx = 0.03 * _n * (1 if _c["x"] < 0.5 else -1)
            _p["crop"] = dict(_c, x=round(min(1.0, max(0.0, _c["x"] + _sx)), 3), zoom=round(_c["zoom"] * (1 + 0.06 * _n), 3))
