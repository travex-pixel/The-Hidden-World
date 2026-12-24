"""Case File 110 (cinematic, premium look, ENGINE V11 "ONE SMUGGLER, TOLD AS TURNS", and the FIRST EPISODE IN REAL 3D:
every picture is a three.js diorama rendered by renderer/g3.js, with a moving perspective camera, soft shadows, fog and
depth of field; captions, labels and cards are the 2D engine's, unchanged). Beats hook -> gotcha -> person -> consequence
-> callback, sc["beat"] on every scene; a reveal/tense/curious line starting within every 7 s; name and age on a label,
never in the narration; a three-line end card; the half-reveal opening and the making-verb hook; the loop to frame 1;
Kokoro am_fenrir, directed. Series tag "THE HIDDEN WORLD · CASE FILE 110"; lane: smuggling. THE DOORS.

JAKUB JAN KONKEL, 40, a Polish lorry driver (named on a label only: he pleaded guilty and is named by the NCA, ITV, PA,
AP, Newsquest and Global News; drawn only as a dark faceless figure tagged NOT A LIKENESS). 5 September 2025, the Port of
Harwich, Essex: Border Force stopped his lorry off a ferry from the Hook of Holland and X-rayed it. The load was genuine:
28 pallets of Skims clothing (the exporter, the importer and the brand had no connection). The trailer had been specially
adapted: a hide in the skin of the rear trailer doors held 90 one-kilo packages of cocaine. He first denied knowing
anything; his tachograph showed a 16-minute stop he did not declare in interview (investigators think the drugs were
loaded then: attributed). He pleaded guilty and admitted agreeing to carry them for 4,500 euros; 13 years and 6 months,
Chelmsford Crown Court, 18 May 2026. Not narrated: the value (£7m/£7.2m), his home town, who built the hide, any detail
of the hide's construction, anything he said (research.md, "Not narrated").

Frame 0 = THE HALF-REVEAL: a floodlit quay at night, the back of a trailer, its doors open; a gloved officer has prised
the inner skin of the near door away at one corner and pale blocks show in the gap; the camera is already moving round
the door. The X-ray follows (the lorry passes a scanner; then the scan itself: the cargo ghost-clean, the doors solid);
his denial and the tachograph's 16 minutes; the cargo (a turn); the court; and the callback returns to frame 1.
Research ledger: episodes/tcv110-the-doors/research.md. Shots: renderer/scenes/tcv110-the-doors.js."""
import json

EP = "tcv110-the-doors"


def build(h):
    N, fx, fw, S = h.N, h.fx, h.fw, h.S
    VER = "2026-12-24"

    scenes = [
        # HOOK (frame 0, the half-reveal): the open rear doors on the quay; an officer prises the door's inner skin, pale
        #   blocks in the gap; on line 2 the skin comes further away and the rows of blocks catch the torch
        S("s01_hook", "sc110_hook", [N("A driver carried cocaine in his lorry's doors.", tone="hook", speed=1.12, pause_before=0.0),
                                     N("90 kilos of it.", tone="confident")],
          "tension", ["K_hook", "K_weight"],
          sfx=[fx(0.0, "sub", 0.36), fx(0.0, "rasp", 0.14), fw(1, 0, "thud", 0.24, -0.1), fw(1, 1, "sting", 0.2, 0.0)],
          emph=["driver", "carried", "cocaine", "doors.", "90", "kilos"], min_d=4.3, pad=0.06),
        # GOTCHA 1 (the stop): wide on the quay; the lorry rolls through the scanner's portal, the scan light sweeping
        #   along the trailer; the ferry and the cranes in the haze behind; an officer watches
        S("s02_xray", "sc110_xray", [N("At Harwich, Border Force X-rayed the lorry.", tone="tense")],
          "tension-rise", ["K_stop", "K_xray"],
          sfx=[fw(0, 0, "rumble", 0.26, -0.1), fw(0, 4, "whoosh", 0.2, 0.0), fw(0, 5, "tick", 0.2, 0.05)],
          emph=["harwich,", "border", "force", "x-rayed"], min_d=3.0, pad=0.08, tr="cut"),
        # GOTCHA 2 (the scan itself): the same lorry as a ghost; the cartons clear and empty of anything; on "doors" the
        #   camera has come round to the back and the doors burn solid amber with stacked blocks
        S("s03_scan", "sc110_scan", [N("The cargo was clean. But the doors were not.", tone="reveal", pause_before=0.2)],
          "revelation", ["K_clean", "K_hide"],
          sfx=[fw(0, 0, "tick", 0.2, 0.0), fw(0, 6, "hit", 0.36, 0.0), fw(0, 6, "sub", 0.3, 0.05)],
          emph=["cargo", "clean.", "doors", "not."], min_d=3.0, pad=0.1, tr="cut"),
        # PERSON (an action, by 12 s): beside the cab an officer faces his dark figure, which turns its palms out; on
        #   line 2 the cut is into the cab, onto the tachograph: its printout feeds out, a stop marked on our own typed strip
        S("s04_tacho", "sc110_tacho", [N("He said he knew nothing.", tone="tense"),
                                       N("But his lorry had logged a sixteen-minute stop he never mentioned.", tone="reveal", pause_before=0.2)],
          "tension", ["K_denied", "K_tacho", "K_person", "K_loaded"],
          sfx=[fw(0, 0, "step", 0.18, 0.0), fw(1, 0, "tick", 0.2, 0.0), fw(1, 5, "rasp", 0.2, 0.0), fw(1, 6, "sting", 0.22, 0.05)],
          emph=["knew", "nothing.", "lorry", "logged", "sixteen-minute", "stop", "never"], min_d=6.0, pad=0.08, tr="dissolve"),
        # CONSEQUENCE (a turn): into the trailer between the open doors; the pallets of plain cartons in a torch beam
        S("s05_cargo", "sc110_cargo", [N("The cargo? Kim Kardashian's clothing brand. Genuine, and no part of it.", tone="curious")],
          "tension-rise", ["K_cargo", "K_noconnection"],
          sfx=[fw(0, 0, "door", 0.16, -0.1), fw(0, 2, "sting", 0.2, 0.0), fw(0, 6, "tick", 0.18, 0.0)],
          emph=["cargo?", "kim", "kardashian's", "clothing", "brand.", "genuine,"], min_d=4.0, pad=0.08, tr="cut"),
        # CONSEQUENCE: the court; his dark figure in the dock; on "guilty" the head goes down; on "Thirteen" the counter
        S("s06_court", "sc110_court", [N("He pleaded guilty.", tone="confident"),
                                       N("Thirteen and a half years.", tone="reveal", pause_before=0.3)],
          "aftermath", ["K_plea", "K_years"],
          sfx=[fw(0, 1, "thud", 0.22, 0.0), fw(1, 0, "sub", 0.26, 0.0), fw(1, 3, "cuffs", 0.18, 0.05)],
          emph=["pleaded", "guilty.", "thirteen", "half", "years."], min_d=4.0, pad=0.08, tr="dissolve"),
        # CALLBACK (the loop): frame 1's quay and doors; the skin eases back to frame 1's gap; the fee on a callout
        S("s07_end", "sc110_end", [N("His fee: 4,500 euros.", tone="reveal", speed=1.08, pause_before=0.05)],
          "aftermath", ["K_fee"],
          sfx=[fw(0, 0, "rasp", 0.16, 0.0), fw(0, 2, "sub", 0.3, 0.05), fw(0, 2, "tick", 0.18, 0.0)],
          emph=["fee:", "4,500", "euros."], min_d=2.4, pad=0.1, tr="zoom"),
    ]
    sections = {"s01_hook": "A", "s02_xray": "A", "s03_scan": "A", "s04_tacho": "B", "s05_cargo": "C", "s06_court": "C", "s07_end": "D"}
    beats = {"s01_hook": "hook", "s02_xray": "gotcha", "s03_scan": "gotcha", "s04_tacho": "person", "s05_cargo": "consequence",
             "s06_court": "consequence", "s07_end": "callback"}
    for sc in scenes:
        sc["section"] = sections[sc["id"]]
        sc["case"] = "doors"
        sc["beat"] = beats[sc["id"]]
    by_id = {sc["id"]: sc for sc in scenes}
    by_id["s01_hook"]["music_gain_db"] = -4        # no full drop inside the first 15 s
    by_id["s06_court"]["music_drop"] = True        # the sentence (after 15 s)
    by_id["s07_end"]["music_drop"] = True          # the callback

    src = h.src
    A = "search-result extract only, " + VER
    sources = [
        src("nca", "National Crime Agency (release)", "£7m of cocaine found in lorry carrying Kim Kardashian underwear & clothing", "https://www.nationalcrimeagency.gov.uk/news/7m-of-cocaine-found-in-lorry-carrying-kim-kardashian-underwear-clothing", "2026-05-18", A),
        src("itv", "ITV News Anglia", "Driver smuggled £7m cocaine stash in Kim Kardashian underwear lorry", "https://www.itv.com/news/anglia/2026-05-18/driver-smuggled-7m-cocaine-stash-in-kim-kardashian-underwear-lorry", "2026-05-18", A),
        src("pa", "PA Media (via the Irish Examiner / Kent Online / AOL)", "Lorry driver jailed for hiding cocaine in HGV carrying Kim Kardashian underwear", "https://www.irishexaminer.com/news/courtandcrime/arid-41846934.html", "2026-05", A),
        src("ap", "Associated Press (via CBS News / CTV News)", "Shipment of Kim Kardashian brand underwear used to hide cocaine worth $9.4 million, U.K. police say", "https://www.cbsnews.com/news/cocaine-shipment-kim-kardashian-brand-underwear-uk/", "2026-05", A),
        src("eadt", "East Anglian Daily Times", "£7 million in cocaine smuggled in Skims into Port of Harwich", "https://www.eadt.co.uk/news/26116127.7-million-cocaine-smuggled-skims-port-harwich/", "2026-05", A),
        src("global", "Global News", "Driver jailed for hiding 90 kg of cocaine in vehicle carrying Skims shipment", "https://globalnews.ca/news/11855685/cocaine-skims-shipment-driver-jailed/", "2026-05", A),
        src("lbc", "LBC", "£7m cocaine bust in truck carrying Kim Kardashian pants", "https://www.lbc.co.uk/article/cocaine-bust-truck-kim-kardashian-underwear-arrest-5HjdZKd_2/", "2026-05", A),
        src("mt", "Motor Transport", "Lorry driver hid £7m worth of cocaine in truck carrying Kim Kardashian branded underwear", "https://motortransport.co.uk/lorry-driver-hid-7m-worth-of-cocaine-in-truck-carrying-kim-kardashian-branded-underwear/90363.article", "2026-05", A),
        src("fox", "Fox News", "Truck driver sentenced after nearly $10M in cocaine found hidden inside Kim Kardashian SKIMS shipment", "https://www.foxnews.com/entertainment/truck-driver-sentenced-cocaine-found-hidden-inside-kim-kardashian-skims-shipment", "2026-05", A),
        src("tmz", "TMZ", "Kim Kardashian's SKIMS Line Says They Have No Connection to Cocaine Smuggling Operation", "https://www.tmz.com/2026/05/19/skims-denies-involvement-in-cocaine-bust/", "2026-05-19", A),
        src("kutv", "KUTV", "Kim Kardashian's SKIMS brand has 'no connection' to cocaine bust", "https://kutv.com/news/entertainment/kim-kardashians-skims-brand-has-no-connection-to-cocaine-bust", "2026-05", A),
    ]
    C = h.claim
    claims = [
        C("K_hook", "A lorry driver carried cocaine hidden in a hide built into the skin of his trailer's rear doors; he pleaded guilty to smuggling it. Narration: 'A driver carried cocaine in his lorry's doors.' Headline 'THE DOORS / 90 KG OF COCAINE INSIDE'. 'Carried', never 'hid' or 'built': no source says who built or loaded the hide.",
          ["nca", "itv", "ap", "global"]),
        C("K_weight", "90 packages, each containing 1 kg of cocaine. Narration: '90 kilos of it.' Callout '90 PACKAGES · 1 KG EACH'. The value (£7m / £7.2m) is not narrated or shown.",
          ["nca", "itv", "global", "lbc"]),
        C("K_stop", "On 5 September 2025 Border Force officers stopped him at the Port of Harwich, Essex, as he arrived on a ferry from the Hook of Holland. Narration: 'At Harwich, Border Force ...'. Label 'PORT OF HARWICH · 5 SEPT 2025'. The lorry, the ferry and the port are drawn generic.",
          ["nca", "itv", "pa", "global"]),
        C("K_xray", "The lorry was X-rayed, and that is how the hide was found. Narration: '... X-rayed the lorry.' The scanner and the scan picture are our own generic drawing; no real scan image is copied.",
          ["nca", "global", "eadt", "ap"]),
        C("K_clean", "The load (28 pallets of clothing) was entirely legitimate. Narration: 'The cargo was clean.'",
          ["nca", "itv", "ap", "fox"]),
        C("K_hide", "The trailer had been specially adapted and a hide constructed in the skin of the rear trailer doors, holding the packages. Narration: 'But the doors were not.' Callout 'A HIDE IN THE SKIN OF THE DOORS'. How the packages were arranged or split between the doors is not reported: drawn generic.",
          ["nca", "itv", "ap", "global"]),
        C("K_denied", "He initially denied knowing anything about the drugs. Narration: 'He said he knew nothing.' (reported speech, not a quotation).",
          ["nca", "itv", "pa", "fox"]),
        C("K_tacho", "His tachograph showed a 16-minute stop that he failed to declare to the NCA in interview. Narration: 'But his lorry had logged a sixteen-minute stop he never mentioned.' Card 'TACHOGRAPH · STOP · 16 MIN' (our own typed graphic, not a copy of a printout).",
          ["nca", "itv", "eadt", "lbc", "mt"]),
        C("K_loaded", "FUN FACT (attributed): investigators think the drugs were loaded during that stop. Card 'INVESTIGATORS THINK / THE DRUGS WENT ON / DURING THAT STOP'.",
          ["nca", "itv", "eadt"]),
        C("K_person", "He is Jakub Jan Konkel, 40 at sentencing, a Polish lorry driver; he pleaded guilty and is named by the NCA and widely in the press. Named ON A LABEL ONLY: 'JAKUB JAN KONKEL, 40', sub 'Pleaded guilty · figure, not a likeness'. Drawn only as a dark faceless figure. His home town is not used (one unpinned source).",
          ["nca", "itv", "pa", "ap", "global"]),
        C("K_cargo", "The lorry was carrying 28 pallets of Skims clothing, Kim Kardashian's brand (the NCA's own headline names it). Narration: 'The cargo? Kim Kardashian's clothing brand.' Label '28 PALLETS OF SKIMS CLOTHING'. Drawn as plain cartons: no logo, no packaging design, no likeness.",
          ["nca", "itv", "global", "mt", "ap"]),
        C("K_noconnection", "The load was entirely legitimate and neither the exporter nor the importer was connected to the smuggled load (NCA); Skims said it had no knowledge of and no connection to the smuggling. Narration: 'Genuine, and no part of it.' Label sub 'The brand had no connection (NCA)'.",
          ["nca", "itv", "ap", "tmz", "kutv"]),
        C("K_plea", "He later pleaded guilty to drug smuggling. Narration: 'He pleaded guilty.' Label 'CHELMSFORD CROWN COURT', sub 'Sentenced 18 May 2026'.",
          ["nca", "itv", "pa", "ap"]),
        C("K_years", "STATISTIC (counter 13 YEARS, label 'AND 6 MONTHS'): he was sentenced at Chelmsford Crown Court on 18 May 2026 to 13 years and 6 months. Narration: 'Thirteen and a half years.'",
          ["nca", "itv", "pa", "eadt", "global"]),
        C("K_fee", "He admitted he had agreed to carry the cocaine for a payment of 4,500 euros. Narration: 'His fee: 4,500 euros.' Callout '€4,500'.",
          ["nca", "itv", "pa", "ap", "global"]),
    ]

    ep = h.base(EP, 110, "The Doors",
                "At Harwich in September 2025 Border Force X-rayed a lorry carrying 28 pallets of genuine Skims clothing. The cargo was clean; a hide in the skin of the rear trailer doors held 90 one-kilo packages of cocaine. The driver, Jakub Jan Konkel, said he knew nothing, but his tachograph showed a 16-minute stop he had not declared. He pleaded guilty, admitted a fee of 4,500 euros, and got 13 years and 6 months. Bad deal or worst deal?",
                [], scenes, claims, sources, "THE HIDDEN WORLD · CASE FILE 110", bpm=88)
    ep["format"] = "short40"
    ep["look"] = "premium"
    ep["quality"] = "final"
    ep["render"] = "3d"                    # the picture is renderer/g3.js (three.js); the 2D engine draws only type and cards
    ep["engagement_rules"] = True
    ep["engagement_version"] = 11
    ep["lane"] = "smuggling"
    ep["search_terms"] = ["cocaine doors", "lorry cocaine", "trailer doors"]
    ep["palette"] = {"shadow": "#0d151c", "mid": "#a8b2b6", "accent": "#e8a33a"}
    ep["target_duration_seconds"] = [27, 33]
    ep["music"]["beat_snap"] = 0.25
    ep["hook_title"] = {"lines": [{"text": "THE DOORS"}, {"text": "90 KG OF COCAINE INSIDE", "colour": "#e8a33a"}],
                        "until": 2.6, "y": 240}
    # the CASE chip, word-anchored from out/<id>/timeline.json when a build exists (narration is cached, so stable)
    anchors = [("s01_hook", 1, 0, 3.2, "THE DOORS"), ("s02_xray", 0, 2, 5.0, "THE X-RAY"),
               ("s04_tacho", 0, 0, 10.5, "THE DRIVER"), ("s05_cargo", 0, 1, 17.3, "THE CARGO"),
               ("s06_court", 0, 1, 21.0, "THE SENTENCE")]
    keys = []
    try:
        tl = json.loads((h.ROOT / "out" / EP / "timeline.json").read_text())
        by = {s["id"]: s for s in tl}
    except Exception:
        tl, by = [], {}
    for sid, li, wi, dflt, v in anchors:
        t = dflt
        sc = by.get(sid)
        if sc and sc.get("lines") and li < len(sc["lines"]):
            ln = sc["lines"][li]; ws = ln.get("words") or []
            t = round(ln["start"] + (ws[wi]["start"] if wi < len(ws) else 0.0), 2)
        keys.append({"t": max(t, 3.2), "v": v})
    end_start = by["s07_end"]["start"] if "s07_end" in by else None
    total = tl[-1]["end"] if tl else None
    ep["progress"] = {"label": "FILE 110 ·", "keys": keys, "y": 350, "fs": 44,
                      "until": round(end_start - 0.35, 2) if end_start else 25.0}   # gone before the end scene
    # the end card (v11: THREE lines) from ~0.2 s into the end scene (`from` counts back from the end of the video)
    ep["end_title"] = {"lines": [{"text": "BAD DEAL OR WORST DEAL? \U0001F447", "colour": "#e8a33a", "fs": 58},
                                 {"text": "SEND TO A MATE WHO DRIVES A LORRY", "fs": 32},
                                 {"text": "NEXT FILE: FOLLOW TO SEE IT", "fs": 38, "colour": "#e8a33a"}],
                       "from": round(total - end_start - 0.2, 2) if (total and end_start) else 2.4, "y": 300, "fs": 60}
    ep["narrator_profile"] = {"provider": "kokoro", "kokoro_voice": "am_fenrir", "energy": 0.6, "directed": True,
                              "pronounce": {"Harwich": "Harrich"}}
    ep["score"] = {"root_hz": 138.59, "bpm": 88,
                   "cliff": {"scene": "s03_scan", "word": [0, 6], "at": 0.0}}
    ep["content_notes"] = ("Tone: dry and quick; the joke is on the scheme (an innocent cargo, guilty doors, and a lorry that kept its own record of "
                           "the missing sixteen minutes), never on a person, a nationality or the brand. Jakub Jan Konkel pleaded guilty and was "
                           "sentenced (Chelmsford Crown Court, 18 May 2026) and is named by the NCA and the press, so he is named, but only on a "
                           "label (never in the narration); he is drawn ONLY as a dark faceless figure (NOT A LIKENESS). The narration says "
                           "'carried', never 'hid' or 'built': no source says who built or loaded the hide. The brand is named because the NCA's "
                           "own release names it, and the same line says the cargo was genuine and had no part in it; no logo, packaging design "
                           "or likeness of any real person is drawn; the cartons are plain. Border Force officers and the judge are generic "
                           "faceless figures with no badge, patch, crest, flag, agency name or insignia; no weapon; no force shown. The lorry, "
                           "the scanner, the ferry and the port are generic (no haulier, plate, ship name or signage); the hide's construction, "
                           "the packages' wrapping and how officers opened the door are not reported and are drawn generic; the scan picture is "
                           "our own and copies no real image. The time of day is not reported: the quay is drawn at night under floodlights; no "
                           "line or caption states a time. The belief that the drugs were loaded during the 16-minute stop is shown as the "
                           "investigators' belief. Every card is our own typed graphic; no court document is imitated; no dialogue is invented. "
                           "Facts verified " + VER + ".")
    ep["legal_status_verified"] = VER
    return ep
