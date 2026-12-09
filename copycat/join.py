"""Long-form join: several rendered segments -> one film.

    python -m copycat.join <out_dir> <project> <project> ... [--intro-title "The Promise"] [--no-verify] [--releases DIR]

For every project reads ``releases/copycat/<project>/master.mp4`` (+ ``captions.srt``, ``edit.json`` for the chapter cards) and writes

* ``<out_dir>/master.mp4``   stream-copied concat (no re-encode) of the masters, in the order given;
* ``<out_dir>/captions.srt`` every segment's captions, times shifted by the segments before it;
* ``<out_dir>/chapters.txt`` YouTube chapters (``0:00 ...``, ``m:ss`` / ``h:mm:ss``), one line per chapter card of every segment; a first
  ``0:00`` line names the cold open (``--intro-title``) when the first card does not start at 0;
* ``<out_dir>/join_report.json`` the verification below (exit code 1 when a check fails):
    - joined duration == sum of the segment durations (+-0.10 s);
    - video and audio stream of the joined file agree (+-0.05 s) and, at each join, there is no audio gap / overlap above one AAC frame
      (+-35 ms) and no video frame-time gap above 1.5 frames (A/V in sync across the cut);
    - no black frames within +-0.6 s of any join (the segments are rendered without fade-out / fade-in: ``edit.json`` ``fade``); black
      inside a chapter card of a segment rendered with fade 0 on that side is the card fading in / out: reported as ``info``, not a failure.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASES = ROOT / "releases/copycat"


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-of", "json", "-show_streams", "-show_format", str(path)])
    d = json.loads(r.stdout)
    vs = next(s for s in d["streams"] if s["codec_type"] == "video")
    au = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    return dict(duration=float(d["format"]["duration"]), vdur=float(vs.get("duration") or d["format"]["duration"]),
                adur=float(au.get("duration") or d["format"]["duration"]) if au else None, fps=eval(vs["r_frame_rate"]),
                vcodec=vs["codec_name"], size=(vs["width"], vs["height"]), acodec=au and au["codec_name"], ar=au and au.get("sample_rate"))


# ------------------------------------------------------------------ captions
_T = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)")


def _sec(s):
    h, m, sec, ms = _T.match(s.strip()).groups()
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms.ljust(3, "0")[:3]) / 1000.0


def srt_time(t):
    ms = int(round(float(t) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def parse_srt(text):
    cues = []
    for block in re.split(r"\n\s*\n", text.strip().replace("\r\n", "\n")):
        lines = block.split("\n")
        if len(lines) < 2:
            continue
        k = 1 if "-->" in lines[1] else 0
        if "-->" not in lines[k]:
            continue
        a, b = lines[k].split("-->")
        cues.append((_sec(a), _sec(b), "\n".join(lines[k + 1:])))
    return cues


def merge_srt(parts):
    """parts: [(offset_s, srt_text)] -> merged srt text (renumbered)."""
    rows = []
    for off, txt in parts:
        rows += [(a + off, b + off, t) for a, b, t in parse_srt(txt)]
    return "".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n\n" for i, (a, b, t) in enumerate(rows, 1))


# ------------------------------------------------------------------ chapters
def yt_time(t):
    t = int(round(t))
    h, m, s = t // 3600, t // 60 % 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def nice_title(t):
    small = {"a", "an", "and", "the", "of", "to", "in", "on", "for", "at", "by"}
    ws = (t or "").lower().split()
    return " ".join(w if (i and w in small) else w.capitalize() for i, w in enumerate(ws))


def segment_cards(pid, releases=None):
    """[(start_s, numeral, title)] of a segment's chapter cards: edit.json card shots, else build/.../audio/timing.json cards."""
    for p in (ROOT / f"copycat/projects/{pid}/edit.json", ROOT / f"build/copycat/{pid}/edit.json"):
        if p.exists():
            d = json.loads(p.read_text())
            cs = [(s["start"], (s.get("card") or {}).get("numeral"), (s.get("card") or {}).get("title")) for s in d["shots"] if s.get("type") == "card"]
            if cs:
                return cs
    p = ROOT / f"build/copycat/{pid}/audio/timing.json"
    if p.exists():
        return [(c["start"], c.get("numeral"), c.get("title")) for c in json.loads(p.read_text()).get("cards", [])]
    return []


def chapters_text(segments, intro_title="The Promise"):
    """segments: [(offset_s, cards)] -> YouTube chapter text.  First line is always 0:00."""
    rows = []
    for off, cards in segments:
        for st, num, title in cards:
            rows.append((off + float(st), f"{num}. {nice_title(title)}" if num else nice_title(title)))
    rows.sort()
    if not rows or rows[0][0] > 0.5:
        rows.insert(0, (0.0, intro_title))
    else:
        rows[0] = (0.0, rows[0][1])
    return "\n".join(f"{yt_time(t)} {name}" for t, name in rows) + "\n"


# ------------------------------------------------------------------ verification
def packets(path, stream, t0, t1):
    r = run(["ffprobe", "-v", "error", "-select_streams", stream, "-read_intervals", f"{max(t0, 0):.3f}%{t1:.3f}",
             "-show_entries", "packet=pts_time,duration_time", "-of", "csv=p=0", str(path)])
    out = []
    for ln in r.stdout.strip().splitlines():
        a = ln.split(",")
        try:
            out.append((float(a[0]), float(a[1]) if len(a) > 1 and a[1] else None))
        except ValueError:
            pass
    return sorted(out)


def black_in(path, t0, t1):
    """blackdetect intervals [(start, end)] as strings, relative to max(t0, 0)."""
    r = run(["ffmpeg", "-nostats", "-ss", f"{max(t0, 0):.3f}", "-t", f"{t1 - max(t0, 0):.3f}", "-i", str(path), "-an", "-vf",
             "blackdetect=d=0.04:pix_th=0.08", "-f", "null", "-"])
    return re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)


def segment_card_spans(pid):
    """([(start, end)] of the segment's chapter-card shots, edit.json `fade` ({} when absent))."""
    for p in (ROOT / f"copycat/projects/{pid}/edit.json", ROOT / f"build/copycat/{pid}/edit.json"):
        if p.exists():
            d = json.loads(p.read_text())
            return [(float(s["start"]), float(s["end"])) for s in d["shots"] if s.get("type") == "card"], d.get("fade") or {}
    return [], {}


def card_excuses(segments, edge=1.0):
    """segments [(offset, duration, card spans, fade)] -> merged absolute [(t0, t1)] in which black frames belong to a chapter card
    (a dark plate that fades in 0.3 s / out 0.35 s by design).  A card at a segment's start counts only when the segment was rendered
    without a fade-in (edit.json fade.in == 0), one at its end only without a fade-out: an automatic segment fade is never excused."""
    out = []
    for off, dur, spans, fade in segments:
        no_in = fade.get("in") is not None and float(fade["in"]) == 0.0
        no_out = fade.get("out") is not None and float(fade["out"]) == 0.0
        for a, b in spans:
            if (a < edge and not no_in) or (b > dur - edge and not no_out):
                continue
            out.append((off + a, off + b))
    merged = []
    for a, b in sorted(out):
        if merged and a <= merged[-1][1] + 0.07:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def verify(out_master, seg_durations, fps=30.0, card_spans=None):
    """-> dict(ok, checks=[{name, ok, value[, info]}], joins=[t...]).  `card_spans`: absolute [(t0, t1)] of chapter cards (card_excuses):
    black frames inside them are the card fading in / out, reported as info instead of a failure."""
    info = probe(out_master)
    checks = []

    def chk(name, ok, val, note=None):
        checks.append(dict(name=name, ok=bool(ok), value=val, **({"info": note} if note else {})))
    total = sum(seg_durations)
    chk("duration == sum of segments (+-0.10 s)", abs(info["duration"] - total) <= 0.10, f"{info['duration']:.3f} vs {total:.3f}")
    if info["adur"] is not None:
        chk("video / audio stream durations agree (+-0.05 s)", abs(info["vdur"] - info["adur"]) <= 0.05, f"{info['vdur']:.3f} / {info['adur']:.3f}")
    joins, acc = [], 0.0
    for d in seg_durations[:-1]:
        acc += d
        joins.append(acc)
    frame = 1.0 / fps
    for k, J in enumerate(joins, 1):
        ap = packets(out_master, "a:0", J - 0.6, J + 0.6)
        gap = 0.0
        for (t_a, d_a), (t_b, _) in zip(ap, ap[1:]):
            gap = max(gap, abs(t_b - (t_a + (d_a or 0.02133))))
        chk(f"join {k} @ {J:.2f}s: audio continuous (+-35 ms)", gap <= 0.035, f"max packet gap {gap * 1000:.1f} ms")
        vp = packets(out_master, "v:0", J - 0.6, J + 0.6)
        vgap = max((b[0] - a[0] for a, b in zip(vp, vp[1:])), default=0.0)
        chk(f"join {k}: video frame times continuous (<= 1.5 frames)", vgap <= 1.5 * frame + 1e-3, f"max frame gap {vgap * 1000:.1f} ms")
        nxt = next((t for t, _ in vp if t >= J - 0.5 * frame), None)
        a_nxt = next((t for t, _ in ap if t >= J - 0.02), None)
        if nxt is not None and a_nxt is not None:
            chk(f"join {k}: next segment's picture and sound start together (+-50 ms)", abs(nxt - a_nxt) <= 0.05, f"video {nxt:.3f}s audio {a_nxt:.3f}s")
        bl = black_in(out_master, J - 0.6, J + 0.6)
        tol = 2.0 / fps                                  # blackdetect's end is one frame late; allow two
        on_card = [b for b in bl if any(a0 - tol <= max(J - 0.6, 0) + float(b[0]) and max(J - 0.6, 0) + float(b[1]) <= a1 + tol
                                        for a0, a1 in (card_spans or []))]
        real = [b for b in bl if b not in on_card]
        note = None
        if on_card:
            note = "chapter card fading in/out (not a failure): " + ", ".join(
                f"{max(J - 0.6, 0) + float(a):.2f}-{max(J - 0.6, 0) + float(b):.2f} s" for a, b in on_card[:3])
        chk(f"join {k}: no black frames within +-0.6 s", not real, real[:3], note)
    return dict(ok=all(c["ok"] for c in checks), checks=checks, joins=[round(j, 3) for j in joins], duration=info["duration"])


# ------------------------------------------------------------------ main
def join(out_dir, projects, intro_title="The Promise", do_verify=True, releases=None):
    releases = Path(releases) if releases else RELEASES
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    masters = [releases / p / "master.mp4" for p in projects]
    missing = [str(m) for m in masters if not m.exists()]
    if missing:
        raise FileNotFoundError(f"missing master.mp4: {missing}")
    infos = [probe(m) for m in masters]
    ref = infos[0]
    for p, i in zip(projects, infos):
        if (i["vcodec"], i["size"], i["acodec"], i["ar"], round(i["fps"], 2)) != (ref["vcodec"], ref["size"], ref["acodec"], ref["ar"], round(ref["fps"], 2)):
            raise ValueError(f"{p}: stream parameters differ from {projects[0]} - segments cannot be stream-copied together")
    lst = out / "_concat.txt"
    lst.write_text("".join(f"file '{m.resolve()}'\n" for m in masters))
    dest = out / "master.mp4"
    tmp = out / "master.tmp.mp4"                                         # an existing delivered master is replaced only by a finished join
    r = run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-map", "0:v:0", "-map", "0:a:0",
             "-movflags", "+faststart", str(tmp)])
    lst.unlink(missing_ok=True)
    if r.returncode:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(r.stderr[-400:])
    os.replace(tmp, dest)
    durs = [i["duration"] for i in infos]
    offs, acc = [], 0.0
    for d in durs:
        offs.append(acc)
        acc += d
    parts = []
    for p, off in zip(projects, offs):
        f = releases / p / "captions.srt"
        parts.append((off, f.read_text(encoding="utf-8") if f.exists() else ""))
    (out / "captions.srt").write_text(merge_srt(parts), encoding="utf-8")
    (out / "chapters.txt").write_text(chapters_text([(o, segment_cards(p)) for p, o in zip(projects, offs)], intro_title))
    rep = dict(projects=projects, offsets=[round(o, 3) for o in offs], segment_durations=[round(d, 3) for d in durs], master=str(dest))
    if do_verify:
        cards = card_excuses([(o, d, *segment_card_spans(p)) for p, o, d in zip(projects, offs, durs)])
        rep["verify"] = verify(dest, durs, ref["fps"], cards)
    (out / "join_report.json").write_text(json.dumps(rep, indent=1))
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.join")
    ap.add_argument("out_dir")
    ap.add_argument("projects", nargs="+")
    ap.add_argument("--intro-title", default="The Promise", help="name of the 0:00 chapter (the cold open before the first card)")
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--releases", help="directory holding <project>/master.mp4 (default releases/copycat)")
    a = ap.parse_args(argv)
    rep = join(a.out_dir, a.projects, a.intro_title, not a.no_verify, a.releases)
    print(f"[join] {len(a.projects)} segments -> {rep['master']}  ({sum(rep['segment_durations']):.2f} s)")
    ok = True
    if "verify" in rep:
        for c in rep["verify"]["checks"]:
            print(f"  {'PASS' if c['ok'] else 'FAIL'}  {c['name']}  {c['value']}" + (f"  (info: {c['info']})" if c.get("info") else ""))
        ok = rep["verify"]["ok"]
        print("JOIN:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
