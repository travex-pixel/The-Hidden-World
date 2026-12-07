"""Reddit Anime end-to-end build: timing -> soundtrack -> picture -> mux -> deliverables -> verification.

    python -m copycat.reddit_anime.build <episode> --qa            # 4 s mouth QA clip only (540x960, with audio)
    python -m copycat.reddit_anime.build <episode> --draft         # full 540x960 draft (build/reddit-anime/<id>/draft.mp4)
    python -m copycat.reddit_anime.build <episode>                 # final 1080x1920 + every deliverable in out/

Deliverables (final): out/<id>.mp4 (captioned), out/<id>-clean.mp4 (no burnt-in captions), out/<id>-preview.mp4 (540x960),
out/<id>-cover.jpg, out/<id>.srt / .vtt, out/<id>-contact.jpg, out/<id>-mouth-qa.mp4, out/<id>-delivery.json (ffprobe, loudness,
QA checks, source links + rights status, kit hashes).
Voices are NOT synthesized here (that needs the network and is cached): run ``python -m copycat.reddit_anime.voice <id> synth``
and ``python -m copycat.reddit_anime.timing <id>`` first when the script changes.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from . import audio as AU
from . import captions as CAP
from . import render as R
from .episode import FPS, Episode


def ff(*args, capture=False):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *map(str, args)], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("ffmpeg: " + p.stderr[-600:])
    return p.stderr


def mux(picture: Path, wav: Path, out: Path, start: float = 0.0, dur: float | None = None):
    a = ["-i", picture]
    b = (["-ss", f"{start:.3f}"] if start else []) + (["-t", f"{dur:.3f}"] if dur else []) + ["-i", wav]
    ff(*a, *b, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
       "-movflags", "+faststart", "-t", f"{dur or probe_dur(picture):.3f}", out)


def probe_dur(path: Path) -> float:
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(p.stdout.strip())


def probe(path: Path) -> dict:
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration,size,bit_rate:stream=index,codec_name,profile,pix_fmt,width,height,r_frame_rate,"
                        "sample_rate,channels,bit_rate,nb_frames", "-of", "json", str(path)], capture_output=True, text=True)
    d = json.loads(p.stdout)
    # faststart: the moov atom must precede mdat
    head = path.read_bytes()[:1 << 20]
    d["faststart"] = 0 <= head.find(b"moov") < (head.find(b"mdat") if b"mdat" in head else 1 << 30)
    return d


def qa_checks(path: Path) -> dict:
    """Decode the whole file; report black frames, silences and loudness."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vf", "blackdetect=d=0.1:pix_th=0.06",
                        "-af", "silencedetect=n=-50dB:d=0.25,ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    err = p.stderr
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)
    sil = re.findall(r"silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+)", err)
    tail = err[err.rindex("Summary:"):]
    return {"decode_ok": p.returncode == 0 and "error" not in err.lower().replace("error_", ""),
            "black_segments": [(float(a), float(b)) for a, b in blacks],
            "silences_over_250ms": [(float(a), float(b)) for a, b in sil],
            "integrated_lufs": float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1)),
            "true_peak_dbtp": float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))}


def contact_sheet(video: Path, out: Path, every: float = 1.5, cols: int = 8):
    ff("-i", video, "-vf", f"fps=1/{every},scale=270:480,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
       f"text='%{{pts\\:hms}}':x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6,tile={cols}x4:padding=4:color=black",
       "-frames:v", "1", "-q:v", "3", out)


def rights(ep: Episode) -> dict:
    src = ep.data.get("source", {})
    return {
        "source_links": {k: v for k, v in src.items() if k != "status"},
        "source_status": src.get("status"),
        "adaptation": "original comedic dramatization of an unverified Reddit account; no Reddit text is shown or read verbatim; "
                      "the breakup in some retellings is NOT depicted",
        "images": "the seven kit PNGs supplied with the brief (originals untouched; mouth states, clean bases, bitten potato and "
                  "silhouette are derived in generated/)",
        "voices": "Fish Audio public library voices on the free s2.1-pro-free model, chosen for being original (no character / "
                  "actor / celebrity clones; checked with cast_director.is_original_voice); see generated/audio/voice_report.json",
        "music_sfx": "synthesized in code (copycat.sfx, copycat.score_jp, copycat.reddit_anime.audio); no samples, no anime "
                     "soundtrack",
        "names": "no official anime characters, names, logos or footage; characters are unnamed (the boyfriend, the dad)",
        "publication": "PRIVATE PROTOTYPE. Not cleared for publication until adaptation permission from the original poster is "
                       "obtained and the Fish Audio voice licence terms are confirmed for the intended use.",
    }


def build(eid: str, mode: str):
    ep = Episode(eid)
    ep.build.mkdir(parents=True, exist_ok=True)
    ep.out.mkdir(parents=True, exist_ok=True)
    man = json.loads((ep.gen / "render_manifest.json").read_text())
    wav = ep.gen / "audio" / "mix.wav"
    if mode != "mux-only":
        AU.build(ep)
    if mode == "qa":
        s = next(x for x in man["shots"] if x["id"] == "s05")
        t0, t1 = s["start"] - 0.1, s["start"] + 3.9
        pic = R.render(eid, ep.build / "qa_picture.mp4", True, (t0, t1), True)
        out = ep.out / f"{eid}-mouth-qa.mp4"
        mux(pic, wav, out, start=round(t0 * FPS) / FPS, dur=t1 - t0)
        print(out)
        return
    if mode == "draft":
        pic = R.render(eid, ep.build / "picture_draft.mp4", True, None, True)
        out = ep.build / "draft.mp4"
        mux(pic, wav, out)
        contact_sheet(out, ep.build / "draft-contact.jpg")
        print(json.dumps({"draft": str(out), "probe": probe(out), "qa": qa_checks(out)}, indent=1))
        return
    # ---- final
    pic = R.render(eid, ep.build / "picture.mp4", False, None, True)
    clean = R.render(eid, ep.build / "picture_clean.mp4", False, None, False)
    final = ep.out / f"{eid}.mp4"
    mux(pic, wav, final)
    mux(clean, wav, ep.out / f"{eid}-clean.mp4")
    ff("-i", final, "-vf", "scale=540:960:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", ep.out / f"{eid}-preview.mp4")
    ff("-ss", "0.5", "-i", final, "-frames:v", "1", "-q:v", "2", ep.out / f"{eid}-cover.jpg")
    pages = CAP.all_pages(man, ep.production)
    CAP.export(pages, ep.out / f"{eid}.srt", ep.out / f"{eid}.vtt")
    contact_sheet(final, ep.out / f"{eid}-contact.jpg")
    report = {"episode": eid, "title": ep.data.get("title"), "duration_s": man["duration"],
              "files": {p.name: probe(p) for p in [final, ep.out / f"{eid}-clean.mp4", ep.out / f"{eid}-preview.mp4"]},
              "qa": qa_checks(final), "mix": json.loads((ep.gen / "audio" / "mix_report.json").read_text())["verify"],
              "rights": rights(ep), "kit_sha256": ep.kit_hashes()}
    (ep.out / f"{eid}-delivery.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: report[k] for k in ("files", "qa", "mix")}, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--qa", action="store_true")
    g.add_argument("--draft", action="store_true")
    a = ap.parse_args(argv)
    build(a.episode, "qa" if a.qa else "draft" if a.draft else "final")


if __name__ == "__main__":
    main()
