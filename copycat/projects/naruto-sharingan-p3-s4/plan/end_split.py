"""End scene, split (work-around): the mapper folds every `end_scene` beat into ONE held shot (mapper.end_scene_shots).  The brief
wants the 22 s end scene kept alive with slow pushes and a few cuts, so this rewrites edit.json's last (held) shot into the shots
below, each carrying the same `end_scene` block (the compositor wraps every shot that has one; the darkening ramp is shot-local, so
only the first ramps in).  Run after every `python -m copycat.mapper naruto-sharingan-p3-s4`.
    (asset, centre u, centre v, zoom, end time, beat, speaker)   faces / eyes stay in the left 60 %: the end cards sit at the right."""
import json
import sys
from pathlib import Path

P = Path(__file__).resolve().parent.parent
ROOT = P.parents[2]
sys.path.insert(0, str(ROOT))
from copycat.compositor import fill_window   # noqa: E402

SHOTS = [("sc_0266", 0.45, 0.5, 1.08, 1080.0, "b202", "NARRATOR"),     # the ward at night
         ("nr_1063", 0.6, 0.4, 1.5, 1084.1, "b202", "NARRATOR"),       # the jar: a red Sharingan in glass
         ("sc_0261", 0.5, 0.5, 1.0, 1090.8, "b203", "NARRATOR"),       # far away, a figure on a cliff in the rain
         ("nr_2921", 0.773, 0.35, 2.2, 1094.0, "b204", "MASKED_MAN"),  # the mask's one red eye
         ("nr_2832", 0.6, 0.357, 1.4, None, "b204", "MASKED_MAN")]     # what grows back: the ringed eyes


def _pan(asp, c, z, horiz):
    cam = dict(z=1.0, px=0, py=0, sx=0, sy=0, amp=1)

    def centre(f):
        l, t, ww, wh = fill_window(asp, 16 / 9, (f, 0.5) if horiz else (0.5, f), cam, 'slow_push_in', (0, 0), z)
        return (l + ww / 2) if horiz else (t + wh / 2)
    lo, hi = 0.0, 1.0
    if c <= centre(lo):
        return 0.0
    if c >= centre(hi):
        return 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        if centre(m) < c:
            lo = m
        else:
            hi = m
    return round((lo + hi) / 2, 3)


def main():
    ep = P / "edit.json"
    E = json.loads(ep.read_text())
    V = {a["id"]: a for a in json.load(open(ROOT / "assets/cache/naruto/vault.json"))["assets"]}
    shots = E["shots"]
    held = shots[-1]
    if not held.get("end_scene"):
        print("end_split: last shot has no end_scene (already split?)")
        return
    if any("#end" in (s.get("key") or "") for s in shots):
        print("end_split: already split")
        return
    t0, out = held["start"], []
    for k, (aid, u, v, z, t1, bid, spk) in enumerate(SHOTS):
        a = V[aid]
        asp = a["width"] / a["height"]
        x, y = _pan(asp, u, z, True), _pan(asp, v, z, False)
        s = dict(held)
        s.update(id=f"{held['id']}{'abcde'[k]}", start=round(t0, 3), end=round(t1 if t1 else held["end"], 3), asset_id=aid,
                 asset_path=a["path"], focus=[x, y], crop={"x": x, "y": y, "zoom": z}, crop_kind="manual", beat_id=bid,
                 speaker=spk, key=f"{bid}#end{k}", camera="slow_push_in", cam_amp=0.9 if k < 4 else 0.7, vfx=[])
        s.pop("power", None)
        es = dict(held["end_scene"])
        if k:
            es["ramp"] = 0.01                  # already dark: only the first shot ramps the end-scene darkening in
        s["end_scene"] = es
        out.append(s)
        t0 = s["end"]
    E["shots"] = shots[:-1] + out
    ep.write_text(json.dumps(E, indent=1))
    print("end_split:", len(out), "end-scene shots", [(s["asset_id"], s["start"], s["end"]) for s in out])


if __name__ == "__main__":
    main()
