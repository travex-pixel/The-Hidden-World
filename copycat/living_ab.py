"""Living-camera A/B preview (separate from production; nothing here touches a master or a release).

    python -m copycat.living_ab <project> [--shots s031,s058,...] [--out DIR]

A = the project's edit as is; B = the same edit with `cam_profile: "living"` on the chosen shots (default: every shot that
`_config.camera_profile: "living"` would mark, i.e. ``mapper.living_profile`` on a copy of the edit).  Both are rendered as
partial 960x540 previews through the normal compositor (content-addressed: B's shots have their own cache keys), then
stacked side by side (A left, B right) with the programme audio of the same shots.  Output (default
``build/copycat/<p>/review/living_ab/``, which ``produce clean`` does not touch): living_ab_<project>.mp4 and
ab_frames_<shot>.jpg (first / middle / last frame of each shot, A|B)."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(prog="python -m copycat.living_ab")
ap.add_argument("project")
ap.add_argument("--shots", default="", help="comma-separated shot ids (default: the shots the living profile would mark)")
ap.add_argument("--out", default="", help="output dir (default build/copycat/<p>/review/living_ab)")
args = ap.parse_args()
pid = args.project
out = Path(args.out or ROOT / "build/copycat" / pid / "review/living_ab").resolve()
out.mkdir(parents=True, exist_ok=True)
proj = ROOT / "copycat/projects" / pid
video = ROOT / "build/copycat" / pid / "video"
edit = json.loads((proj / "edit.json").read_text())
by = {s["id"]: s for s in edit["shots"]}
if args.shots:
    ids = args.shots.split(",")
else:
    from copycat import mapper
    trial = json.loads(json.dumps(edit["shots"]))
    mapper.living_profile(trial, dict(edit.get("config") or {}, camera_profile="living"))
    ids = [s["id"] for s in trial if s.get("cam_profile") == "living"]
    assert ids, "no shot qualifies for the living profile"
order = [s["id"] for s in edit["shots"] if s["id"] in ids]
assert len(order) == len(ids), set(ids) - set(order)

edit_b = json.loads(json.dumps(edit))
for s in edit_b["shots"]:
    if s["id"] in ids:
        s["cam_profile"] = "living"
eb = out / "edit_B.json"
eb.write_text(json.dumps(edit_b))


def render(edit_path, tag):
    cmd = [sys.executable, "-m", "copycat.compositor", pid, "--shots", ",".join(order), "--preview"]
    if edit_path:
        cmd += ["--edit", str(edit_path)]
    log = out / f"render_{tag}.log"
    with open(log, "w") as f:
        r = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    assert r.returncode == 0, f"render {tag} failed, see {log}"
    dst = out / f"{tag}.mp4"
    shutil.copy(video / "picture_partial_preview.mp4", dst)
    return dst


a = render(None, "A")
b = render(eb, "B")

# programme audio of the same shots, in the same order (the partial render concatenates the shots in edit order)
master = ROOT / "releases/copycat" / pid / "master.mp4"
src = master if master.exists() else ROOT / "build/copycat" / pid / "audio/master.wav"
parts = []
for k, sid in enumerate(order):
    s = by[sid]
    p = out / f"aud_{k:02d}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s['start']:.3f}", "-t", f"{s['end'] - s['start']:.3f}", "-i", str(src),
                    "-vn", "-ac", "2", "-ar", "48000", str(p)], check=True)
    parts.append(p)
lst = out / "aud.txt"
lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
aud = out / "aud.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(aud)], check=True, cwd=out)

font = ROOT / "assets/fonts/copycat"
ff = next((str(p) for p in sorted(Path(font).rglob("*.ttf"))), None)
lab = lambda t: (f"drawtext=fontfile='{ff}':" if ff else "drawtext=") + \
    f"text='{t}':x=w-tw-24:y=20:fontsize=30:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=10"
vf = (f"[0:v]{lab('A  current camera')}[a];[1:v]{lab('B  living camera (holds over 6 s)')}[b];"
      f"[a][b]hstack=inputs=2[v]")
final = out / f"living_ab_{pid}.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a), "-i", str(b), "-i", str(aud), "-filter_complex", vf,
                "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(final)], check=True)

# first / middle / last frame of each shot, A over B, for a still comparison
t = 0.0
for sid in order:
    s = by[sid]
    d = s["end"] - s["start"]
    tiles = []
    for j, f in enumerate((0.02, 0.5, 0.98)):
        tt = t + d * f
        p = out / f"_t{j}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tt:.3f}", "-i", str(final), "-frames:v", "1", "-vf", "scale=960:-1",
                        str(p)], check=True)
        tiles.append(p)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tiles[0]), "-i", str(tiles[1]), "-i", str(tiles[2]), "-filter_complex",
                    "vstack=inputs=3", "-q:v", "4", str(out / f"ab_frames_{sid}.jpg")], check=True)
    t += d
for p in list(out.glob("aud_*.wav")) + list(out.glob("_t*.png")) + [lst]:
    p.unlink()
print(json.dumps(dict(video=str(final), shots=order, seconds=round(t, 2), a=str(a), b=str(b))))
