#!/usr/bin/env python3
"""Long-form YouTube cut (16:9) built from finished Case File Reels.

    python3 series/true-crime-cinematic/longform/build_doc.py doc01 [--cards-only] [--force]

Each Reel must already be rendered to out/yt/<episode-id>/ (python3 -m pipeline.build <id> --out out/yt/<id>).
The Reels are used as rendered (picture, voice, music); this adds a cold open, act cards, chapter cards, a
source panel beside each Reel and an outro. Bridge narration is the Reels' own narrator engine (Kokoro, offline).
Nothing is uploaded. Output: out/yt/<doc-id>/<doc-id>.mp4, youtube.md (title, description, chapters), thumb.png.
"""
import glob, html, json, re, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from pipeline import kokoro  # noqa: E402

W, H, FPS = 1920, 1080, 30
REEL_X, REEL_W = 96, 608
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", "60",
       "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]
VO_LUFS, BED_UNDER_VO, BED_ALONE = -15.0, -31.0, -23.0
AMBER, INK, MID = "#e2a13b", "#f3efe6", "#bab4a6"


def run(cmd):
    subprocess.run([str(c) for c in cmd], check=True)


def probe(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "csv=p=0", str(p)], capture_output=True, text=True, check=True).stdout.strip())


def lufs(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-map", "0:a", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])


def case(n, src):
    d = Path(glob.glob(str(ROOT / f"episodes/tcv{n}-*"))[0])
    e = json.loads((d / "episode.json").read_text())
    pubs = []
    for s in e.get("sources") or []:
        name = (s.get("publisher") or s.get("name") or s.get("title") or "") if isinstance(s, dict) else str(s)
        name = re.sub(r"\s*\(.*$", "", name).strip()
        name = re.sub(r"\s+(release|appeal|statement)$", "", name, flags=re.I).replace("NCA", "National Crime Agency")
        if name and name not in pubs:
            pubs.append(name)
    return {"n": n, "id": e["id"], "title": e["title"], "sources": pubs[:5],
            "mp4": src / e["id"] / f"{e['id']}.mp4", "music": src / e["id"] / "music_only.wav"}


# ---------------------------------------------------------------- cards (HTML -> PNG, transparent)
def css():
    f = (ROOT / "assets" / "fonts").as_uri()
    faces = [("Fraunces", 800, "Fraunces-ExtraBold"), ("Fraunces", 600, "Fraunces-SemiBold"), ("Nunito", 500, "Nunito-Medium"),
             ("Nunito", 700, "Nunito-Bold"), ("Nunito", 800, "Nunito-ExtraBold"), ("Courier Prime", 700, "CourierPrime-Bold")]
    return "".join(f"@font-face{{font-family:'{a}';font-weight:{w};src:url('{f}/{n}.ttf')}}" for a, w, n in faces) + f"""
html,body{{margin:0;background:transparent}}body{{position:relative;overflow:hidden;color:{INK}}}
.mono{{font-family:'Courier Prime';font-weight:700;letter-spacing:.22em;text-transform:uppercase}}
.serif{{font-family:Fraunces;font-weight:800;line-height:1.04}}.sans{{font-family:Nunito}}
.sh{{text-shadow:0 4px 24px rgba(0,0,0,.9),0 1px 2px rgba(0,0,0,.9)}}.amber{{color:{AMBER}}}.mid{{color:{MID}}}
.c{{position:absolute;left:0;right:0;text-align:center}}.rule{{height:3px;background:{AMBER};width:120px;margin:34px auto}}
.brand{{position:absolute;left:96px;top:64px;font-size:24px;color:{AMBER}}}"""


def page(body, w=W, h=H):
    return f"<!doctype html><meta charset=utf-8><style>{css()}body{{width:{w}px;height:{h}px}}</style><body data-w=\"{w}\" data-h=\"{h}\">{body}</body>"


BRAND = '<div class="brand mono sh">THE HIDDEN WORLD · CASE FILES</div>'
esc = html.escape


def line_card(show):
    a, _, b = show.partition("|")
    return page(f'{BRAND}<div class="c serif sh" style="top:340px;font-size:128px">{esc(a)}<br><span class="amber">{esc(b)}</span></div>')


def title_card(cfg):
    return page(f'{BRAND}<div class="c serif sh" style="top:350px;font-size:170px">{esc(cfg["title"])}</div>'
                f'<div class="c" style="top:590px"><div class="rule"></div><div class="mono sh amber" style="font-size:30px">{esc(cfg["subtitle"])}</div></div>')


def act_card(act, first, last, total):
    return page(f'{BRAND}<div class="c mono sh amber" style="top:330px;font-size:44px">ACT {esc(act["numeral"])}</div>'
                f'<div class="c serif sh" style="top:410px;font-size:176px">{esc(act["name"])}</div>'
                f'<div class="c" style="top:650px"><div class="rule"></div><div class="mono sh mid" style="font-size:28px">CASE FILES {first}–{last} OF {total}</div></div>')


def chapter_card(c, k, total, act):
    return page(f'{BRAND}<div class="c mono sh amber" style="top:350px;font-size:34px">CASE FILE {k} OF {total} · {esc(act["name"])}</div>'
                f'<div class="c serif sh" style="top:430px;font-size:92px;padding:0 210px">{esc(c["title"])}</div>')


def panel(c, k, total, act):
    ticks = "".join(f'<span style="display:inline-block;width:44px;height:7px;margin-right:9px;border-radius:2px;background:'
                    f'{AMBER if i == k else ("rgba(226,161,59,.45)" if i < k else "rgba(255,255,255,.16)")}"></span>' for i in range(1, total + 1))
    srcs = "".join(f"<div>{esc(s)}</div>" for s in c["sources"])
    return page(f'<div style="position:absolute;left:{REEL_X}px;top:0;width:{REEL_W}px;height:{H}px;box-shadow:0 0 0 2px rgba(255,255,255,.12),0 0 70px 10px rgba(0,0,0,.6)"></div>'
                f'<div style="position:absolute;left:790px;top:96px;width:930px;height:776px;padding:56px 60px;background:rgba(7,11,17,.82);'
                f'border:1px solid rgba(255,255,255,.10);border-radius:12px">'
                f'<div class="mono" style="font-size:25px;display:flex;justify-content:space-between"><span class="amber">ACT {esc(act["numeral"])} · {esc(act["name"])}</span>'
                f'<span class="mid">CASE {k} / {total}</span></div>'
                f'<div class="serif" style="font-size:70px;margin-top:40px">{esc(c["title"])}</div>'
                f'<div style="height:3px;width:120px;background:{AMBER};margin:40px 0 34px"></div>'
                f'<div class="mono amber" style="font-size:22px">REPORTED BY</div>'
                f'<div class="sans" style="font-weight:700;font-size:33px;line-height:1.5;margin-top:14px;color:#ddd7c8">{srcs}</div>'
                f'<div style="position:absolute;left:60px;right:60px;bottom:52px">{ticks}'
                f'<div class="sans mid" style="font-weight:500;font-size:22px;margin-top:24px;line-height:1.4">Illustrated reconstruction. Real people are shown only as '
                f'silhouettes, never likenesses. Narration is a synthetic voice.</div></div></div>'
                f'<div class="mono sh amber" style="position:absolute;left:790px;top:1010px;font-size:22px">THE HIDDEN WORLD · HOW THEY HID IT</div>')


def outro_card(cfg):
    lines = "".join(f'<div class="serif sh" style="font-size:84px;margin-top:10px">{esc(t)}</div>' for t in cfg["outro_show"][:2])
    return page(f'{BRAND}<div class="c" style="top:170px">{lines}<div class="rule"></div>'
                f'<div class="mono sh amber" style="font-size:28px">{esc(cfg["outro_show"][2])} · SUBSCRIBE FOR THE NEXT CASE FILE</div></div>')


def thumb_card(img_uri):
    return page(f'<div style="position:absolute;inset:0;background:#0a0e15"></div>'
                f'<img src="{img_uri}" style="position:absolute;right:0;top:-215px;width:760px;filter:saturate(1.15) contrast(1.05)">'
                f'<div style="position:absolute;inset:0;background:linear-gradient(90deg,#0a0e15 41%,rgba(10,14,21,0) 58%)"></div>'
                f'<div class="serif" style="position:absolute;left:52px;top:170px;font-size:112px;line-height:1">HOW THEY<br><span class="amber">HID IT</span></div>'
                f'<div class="sans" style="position:absolute;left:56px;top:450px;font-weight:800;font-size:48px;background:{AMBER};color:#0a0e15;padding:6px 26px;border-radius:8px">16 REAL CASES</div>',
                1280, 720)


# ---------------------------------------------------------------- narration
def narrate(lines, voice, out):
    """-> (marks [(start, end)] per line, seconds). Same chain as the Reels' narration (pipeline.kokoro)."""
    sr, chunks, marks, t = 24000, [], [], 0.0
    for text, tone in lines:
        d = kokoro.DELIVERY[tone]
        x, sr = kokoro.read_wav(kokoro.say(text, voice, d["speed"]))
        x = kokoro.trim(x, sr).astype(np.float32)
        pre, aft = np.zeros(int(d["pre"] * sr), np.float32), np.zeros(int(d["after"] * sr), np.float32)
        start = t + len(pre) / sr
        t += (len(pre) + len(x) + len(aft)) / sr
        marks.append((start, t)); chunks += [pre, x, aft]
    y = kokoro.process(np.concatenate(chunks), sr, voice)
    kokoro.write_wav(out, y, sr)
    return marks, len(y) / sr


# ---------------------------------------------------------------- segments
def card_segment(out, pieces, overlays, dur, bed, bed_ss, bed_gain, vo=None, vo_at=0.5, vo_gain=0.0):
    """pieces [(mp4, ss, d)] blurred as the moving background; overlays [(png, t_in, t_out)] full-frame."""
    cmd, fc = ["ffmpeg", "-v", "error", "-y"], []
    for i, (p, ss, d) in enumerate(pieces):
        cmd += ["-ss", f"{ss:.3f}", "-t", f"{d:.3f}", "-i", p]
        fc.append(f"[{i}:v]fps={FPS},crop=1080:608:0:560,scale=480:270,boxblur=8:2,scale={W}:{H}:flags=bicubic,"
                  f"eq=brightness=-0.17:saturation=0.8,setsar=1[bg{i}]")
    n = len(pieces)
    fc.append("".join(f"[bg{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,tpad=stop_mode=clone:stop_duration=2[v0]")
    for j, (png, a, b) in enumerate(overlays):
        cmd += ["-loop", "1", "-t", f"{dur:.3f}", "-i", png]
        fc.append(f"[{n + j}:v]format=rgba,fade=t=in:st={a:.3f}:d=0.2:alpha=1[o{j}]")
        fc.append(f"[v{j}][o{j}]overlay=0:0:enable='between(t,{a:.3f},{b:.3f})'[v{j + 1}]")
    k = n + len(overlays)
    fc.append(f"[v{len(overlays)}]fade=t=in:d=0.25,fade=t=out:st={dur - 0.3:.3f}:d=0.3,trim=0:{dur:.3f},setpts=PTS-STARTPTS[v]")
    cmd += ["-ss", f"{bed_ss:.3f}", "-t", f"{dur:.3f}", "-i", bed]
    fc.append(f"[{k}:a]aresample=48000,volume={bed_gain:.2f}dB,afade=t=in:d=0.4,afade=t=out:st={dur - 0.6:.3f}:d=0.6[b]")
    if vo:
        cmd += ["-i", vo]
        fc.append(f"[{k + 1}:a]aresample=48000,volume={vo_gain:.2f}dB,adelay={int(vo_at * 1000)}:all=1[n]")
        fc.append(f"[b][n]amix=inputs=2:normalize=0:duration=first,apad,atrim=0:{dur:.3f}[a]")
    else:
        fc.append(f"[b]apad,atrim=0:{dur:.3f}[a]")
    run(cmd + ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}", *ENC, out])


def reel_segment(out, c, panel_png):
    d = probe(c["mp4"])
    fc = (f"[0:v]fps={FPS},split[x][y];[x]scale=480:854,crop=480:270:0:250,boxblur=10:2,scale={W}:{H}:flags=bicubic,"
          f"eq=saturation=0.7,lutyuv=y=val*0.5[bg];[y]scale={REEL_W}:{H}:flags=lanczos[fg];[bg][fg]overlay={REEL_X}:0[v1];"
          f"[v1][1:v]overlay=0:0,fade=t=in:d=0.2,fade=t=out:st={d - 0.25:.3f}:d=0.25,setsar=1[v];"
          f"[0:a]aresample=48000,afade=t=out:st={d - 0.3:.3f}:d=0.3,apad,atrim=0:{d:.3f}[a]")
    run(["ffmpeg", "-v", "error", "-y", "-i", c["mp4"], "-loop", "1", "-t", f"{d:.3f}", "-i", panel_png,
         "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{d:.3f}", *ENC, out])


def ts(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def main():
    name = sys.argv[1]; force = "--force" in sys.argv; cards_only = "--cards-only" in sys.argv
    cfg = json.loads((HERE / f"{name}.json").read_text())
    src = ROOT / "out" / "yt"; out = src / cfg["id"]; cards = out / "cards"; seg = out / "seg"
    for d in (cards, seg):
        d.mkdir(parents=True, exist_ok=True)
    acts = cfg["acts"]; order = [(a, case(n, src)) for a in acts for n in a["cases"]]; total = len(order)
    by_n = {c["n"]: c for _, c in order}

    # cards
    (cards / "title.html").write_text(title_card(cfg)); (cards / "outro.html").write_text(outro_card(cfg))
    for i, ln in enumerate(cfg["cold_open"]):
        if ln["show"] != "@title":
            (cards / f"open{i}.html").write_text(line_card(ln["show"]))
    k = 0
    for ai, a in enumerate(acts):
        (cards / f"act{ai}.html").write_text(act_card(a, k + 1, k + len(a["cases"]), total))
        for n in a["cases"]:
            k += 1; c = by_n[n]
            (cards / f"chap{k:02d}.html").write_text(chapter_card(c, k, total, a))
            (cards / f"panel{k:02d}.html").write_text(panel(c, k, total, a))
    hero = by_n[order[0][1]["n"]]["mp4"]
    if Path(hero).exists():
        run(["ffmpeg", "-v", "error", "-y", "-ss", "3.2", "-i", hero, "-frames:v", "1", cards / "hero.jpg"])
        (cards / "thumb.html").write_text(thumb_card((cards / "hero.jpg").as_uri()))
    run(["node", HERE / "cards.mjs", cards])
    if cards_only:
        print("cards ->", cards); return 0

    missing = [c["id"] for _, c in order if not Path(c["mp4"]).exists()]
    if missing:
        print("not rendered yet:", ", ".join(missing)); return 2
    bed = by_n[cfg["bed_case"]]["music"]; bed_l = lufs(bed)
    segs, chapters, t = [], [], 0.0   # (path, seconds)

    def add(p, d):
        nonlocal t
        segs.append(p); t += d

    def narrated(tag, lines):
        wav = seg / f"{tag}.wav"
        marks, d = narrate([(l[0], l[1]) for l in lines], cfg["voice"], wav)
        return wav, marks, d, VO_LUFS - lufs(wav)

    # cold open
    co = cfg["cold_open"]; wav, marks, d, g = narrated("open", [(l["say"], l["tone"]) for l in co]); at = 0.5
    dur = at + d + 1.6; pieces, overlays = [], []
    for i, (ln, (a, b)) in enumerate(zip(co, marks)):
        s0 = 0.0 if i == 0 else at + a - 0.08
        s1 = dur if i == len(co) - 1 else at + marks[i + 1][0] - 0.08
        if ln["show"] == "@title":
            if not overlays or overlays[-1][0] != cards / "title.png":
                overlays.append((cards / "title.png", s0, dur))
        else:
            overlays.append((cards / f"open{i}.png", max(s0, at + a - 0.08), s1))
        pieces.append((by_n[ln["bg"]]["mp4"], 3.0, s1 - s0))
    p = seg / "00_open.mkv"
    if force or not p.exists():
        card_segment(p, pieces, overlays, dur, bed, 0.0, BED_UNDER_VO + 5 - bed_l, wav, at, g)
    chapters.append((0.0, "How they hid it")); add(p, dur)

    k = 0
    for ai, a in enumerate(acts):
        wav, marks, d, g = narrated(f"act{ai}", a["lines"]); dur = 0.5 + d + 0.5
        p = seg / f"a{ai}_act.mkv"; first = by_n[a["cases"][0]]
        if force or not p.exists():
            card_segment(p, [(first["mp4"], 6.0, dur)], [(cards / f"act{ai}.png", 0.15, dur)], dur, bed, 8.0 + 5 * ai, BED_UNDER_VO - bed_l, wav, 0.5, g)
        act_t = t; add(p, dur)
        for j, n in enumerate(a["cases"]):
            k += 1; c = by_n[n]; cd = 2.6
            p = seg / f"c{k:02d}_card.mkv"
            if force or not p.exists():
                card_segment(p, [(c["mp4"], 1.0, cd)], [(cards / f"chap{k:02d}.png", 0.1, cd)], cd, bed, 20.0 if k % 2 else 14.0, BED_ALONE - bed_l)
            chapters.append((act_t if j == 0 else t, f"Case {k}: {c['title']}")); add(p, cd)
            p = seg / f"c{k:02d}_reel.mkv"
            if force or not p.exists():
                reel_segment(p, c, cards / f"panel{k:02d}.png")
            add(p, probe(c["mp4"]))
            print(f"  case {k}/{total} {c['id']} done", flush=True)

    wav, marks, d, g = narrated("outro", cfg["outro"]); dur = 0.5 + d + 9.0
    p = seg / "zz_outro.mkv"
    if force or not p.exists():
        card_segment(p, [(order[0][1]["mp4"], 8.0, 10.0), (order[4][1]["mp4"], 8.0, 10.0), (order[9][1]["mp4"], 8.0, max(1.0, dur - 19.5))],
                     [(cards / "outro.png", 0.15, dur)], dur, bed, 2.0, BED_UNDER_VO + 4 - bed_l, wav, 0.5, g)
    chapters.append((t, "Which was the smartest?")); add(p, dur)

    lst = out / "concat.txt"; lst.write_text("".join(f"file '{s}'\n" for s in segs))
    final = out / f"{cfg['id']}.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-af", "alimiter=limit=0.66:attack=3:release=60:level=0",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
    got = probe(final); loud = lufs(final)
    desc = ["# " + cfg["title"].title() + " (YouTube upload sheet)", "", f"File: `{final.relative_to(ROOT)}` · {ts(got)} · {loud:.1f} LUFS", "",
            "## Chapters (paste into the description)", "", "```"] + [f"{ts(c)} {n}" for c, n in chapters] + ["```", "", "## Reported by (paste under the chapters)", "", "```"]
    desc += [f"Case {i}: {c['title']}: {', '.join(c['sources'])}" for i, (_, c) in enumerate(order, 1)] + ["```", ""]
    yt = cfg.get("youtube")
    if yt:
        head = desc[:4] + ["## Title (pick one)", ""] + [f"- {x}" for x in yt["titles"]] + ["", "## Description, top part (paste first)", "", "```"]
        head += ["\n\n".join(yt["description"]), "", yt["ask"], "", " ".join(yt["hashtags"]), "```", ""]
        tail = ["## Tags", "", "```", ", ".join(yt["tags"]), "```", "", "## Thumbnail", "", f"`{(cards / 'thumb.png').relative_to(ROOT)}` (1280x720)", "",
                "## Upload settings", "", "- Audience: not made for kids.",
                "- Altered or synthetic content: the picture is illustration and the narration is a synthetic voice (both are stated on screen and in the description). Read YouTube's question at upload and answer it as worded that day; \"Yes\" is the cautious answer.",
                "- End screen: the last 9 seconds are left clear for a subscribe button and a suggested video.", ""]
        desc = head + desc[4:] + tail
    (out / "youtube.md").write_text("\n".join(desc))
    print(json.dumps({"file": str(final), "seconds": round(got, 2), "planned": round(t, 2), "lufs": loud, "segments": len(segs)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
