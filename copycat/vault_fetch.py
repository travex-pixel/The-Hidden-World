"""Restore the vault images a project needs (fresh session / fresh container setup).

    python -m copycat.vault_fetch <project> [<project> ...]   # images of these projects' edit.json (+ scene / eye-edit sources)
    python -m copycat.vault_fetch --ids nr_0001,nr_0002        # explicit ids
    python -m copycat.vault_fetch <project> --check            # report what is missing, download nothing

Vault images (``assets/cache/<franchise>/images/``) are git-ignored, so a new Claude Code container starts without them.
Re-running the full harvester re-ranks and re-numbers; this tool instead re-downloads exactly the ids a project uses from the
``source_url`` recorded in ``vault.json``, saves them the way the harvester does (``imgutil.save_jpeg``) and verifies the
image's dHash against the vault entry (a changed upstream file is reported, never silently used).  Derived frames are
rebuilt from their sources afterwards: ``sc_`` scene composites (``copycat.scene build``) and ``ns_`` / ``da_`` eye edits
(``copycat.sharingan_edit build``).  Downloads are polite (the harvester's rate limit and User-Agent) and resumable: files
already on disk are skipped.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _vault(franchise="naruto"):
    from . import franchise as fr
    vd = ROOT / fr.load(franchise)["vault_dir"]
    return {a["id"]: a for a in json.loads((Path(vd) / "vault.json").read_text())["assets"]}, Path(vd)


def edit_asset_ids(edit):
    """Every vault id an edit.json shot can read (stills, insert backdrops, grid / duo panels)."""
    ids = set()
    for s in edit.get("shots", []):
        for k in ("asset_id", "bg_asset_id"):
            if s.get(k):
                ids.add(s[k])
        for p in s.get("panels") or []:
            if p.get("asset_id"):
                ids.add(p["asset_id"])
        duo = s.get("duo") or {}
        for k in ("a", "b", "c"):
            if isinstance(duo.get(k), dict) and duo[k].get("asset_id"):
                ids.add(duo[k]["asset_id"])
    return ids


def _scene_specs():
    out = {}
    for p in sorted((ROOT / "copycat/projects").glob("*/scenes.json")):
        try:
            for s in json.loads(p.read_text()).get("scenes", []):
                out[s["id"]] = s
        except (OSError, ValueError):
            continue
    return out


def _eye_specs():
    out = {}
    for p in sorted((ROOT / "copycat/projects").glob("*/sharingan_frames.json")):
        try:
            for e in json.loads(p.read_text()).get("frames", []):
                out[e["id"]] = e
        except (OSError, ValueError):
            continue
    return out


def _asset_refs(obj):
    """Every vault id named by an "asset" / "src" key anywhere in a spec (bg, layers, crowd sources, plates ...)."""
    out = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("asset", "src", "asset_id") and isinstance(v, str) and "_" in v:
                out.add(v)
            else:
                out |= _asset_refs(v)
    elif isinstance(obj, list):
        for v in obj:
            out |= _asset_refs(v)
    return out


def expand(ids):
    """ids + the source frames derived ids are built from -> (base ids to download, scene ids, eye-edit ids)."""
    scenes, eyes = _scene_specs(), _eye_specs()
    base, sc, ns, stack = set(), set(), set(), list(ids)
    while stack:
        i = stack.pop()
        if i in scenes:
            if i in sc:
                continue
            sc.add(i)
            stack += sorted(_asset_refs(scenes[i]))
        elif i in eyes:
            if i in ns:
                continue
            ns.add(i)
            stack.append(eyes[i]["src"])
        else:
            base.add(i)
    return base, sc, ns


def fetch(ids, vault, check_only=False):
    from .visuals import harvester as H, imgutil
    missing, bad, got = [], [], 0
    for i in sorted(ids):
        a = vault.get(i)
        if not a:
            bad.append((i, "not in vault.json"))
            continue
        p = ROOT / a["path"]
        if p.exists() and p.stat().st_size > 0:
            continue
        missing.append(i)
        if check_only:
            continue
        url = a.get("source_url")
        if not url:
            bad.append((i, "no source_url"))
            continue
        try:
            img = imgutil.open_image(H.download(url))
        except Exception as ex:                                       # noqa: BLE001
            bad.append((i, f"download failed: {type(ex).__name__}"))
            continue
        if a.get("dhash") and imgutil.hamming(imgutil.dhash(img), a["dhash"]) > 6:
            bad.append((i, "upstream image changed (dHash mismatch)"))
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".part.jpg")
        imgutil.save_jpeg(img, tmp)
        os.replace(tmp, p)
        got += 1
        if got % 20 == 0:
            print(f"[vault_fetch] {got} downloaded", flush=True)
    return missing, bad, got


def scene_mattes(spec: dict) -> list:
    """Matte files (repo-relative) a scene build reads, derived from the spec alone (no images, no model): the background plate
    and plate layers with a ``matte``, every cut-out layer (matte spec or {}), every crowd source.  Same key as scene.get_matte."""
    from . import scene as S

    def ref_of(d):
        return d.get("path") or d.get("asset")

    out = []

    def add(d, mspec):
        r = ref_of(d)
        if r:
            p = S.MATTE_DIR / f"{S.matte_key(r, dict(mspec or {}))}.png"
            rel = str(p.relative_to(ROOT))
            if rel not in out:
                out.append(rel)
    bg = spec.get("bg") or {}
    if bg.get("matte"):
        add(bg, bg["matte"])
    for L in spec.get("layers") or []:
        typ = L.get("type", "cutout")
        if typ == "cutout":
            add(L, L.get("matte"))
        elif typ == "plate" and L.get("matte"):
            add(L, L["matte"])
        elif typ == "crowd":
            for src in L.get("sources") or []:
                add(src, src.get("matte"))
    return out


def untracked_mattes(spec: dict) -> list:
    """[(matte path, present on disk)] for mattes a scene needs that are not committed: a fresh container cannot rebuild the
    scene without them (the model that makes them is not installed everywhere)."""
    import subprocess
    need = scene_mattes(spec)
    if not need:
        return []
    r = subprocess.run(["git", "ls-files", "--", *need], cwd=ROOT, capture_output=True, text=True)
    tracked = set(r.stdout.split()) if r.returncode == 0 else set(need)
    return [(p, (ROOT / p).exists()) for p in need if p not in tracked]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.vault_fetch", description=__doc__.split("\n")[0])
    ap.add_argument("projects", nargs="*")
    ap.add_argument("--ids", default="")
    ap.add_argument("--franchise", default="naruto")
    ap.add_argument("--check", action="store_true", help="report missing images only")
    a = ap.parse_args(argv)
    ids = {x for x in a.ids.split(",") if x}
    for pid in a.projects:
        for c in (ROOT / f"copycat/projects/{pid}/edit.json", ROOT / f"build/copycat/{pid}/edit.json"):
            if c.exists():
                ids |= edit_asset_ids(json.loads(c.read_text()))
                break
        else:
            print(f"[vault_fetch] {pid}: no edit.json", file=sys.stderr)
    vault, _ = _vault(a.franchise)
    base, sc, ns = expand(ids)
    missing, bad, got = fetch(base, vault, a.check)
    print(f"[vault_fetch] {len(base)} source frames ({len(missing)} were missing, {got} downloaded), "
          f"{len(sc)} scene composites, {len(ns)} eye edits")
    for i, why in bad:
        print(f"  ! {i}: {why}")
    failed, regen = [], []
    if not a.check:
        need_sc = [i for i in sorted(sc) if not (ROOT / vault.get(i, {}).get("path", f"assets/cache/naruto/images/{i}.jpg")).exists()]
        need_ns = [i for i in sorted(ns) if not (ROOT / vault.get(i, {}).get("path", f"assets/cache/naruto/images/{i}.jpg")).exists()]
        if need_ns:
            print(f"[vault_fetch] eye edits to rebuild: {' '.join(need_ns)}  (python -m copycat.sharingan_edit [--spec P] build)")
        if need_sc:
            from . import scene
            vp = ROOT / "assets/cache/naruto/vault.json"
            before = vp.read_bytes()
            real_get, wanted = scene.get_matte, []

            def get_matte(ref, spec=None, cache=True):                 # note which cached matte a build asks for
                mp = scene.MATTE_DIR / f"{scene.matte_key(ref, spec)}.png"
                wanted.append(mp)
                fresh = not mp.exists()
                a = real_get(ref, spec, cache)
                if fresh and mp.exists() and mp not in regen:          # computed here (rembg / grabcut), not restored
                    regen.append(mp)
                return a
            scene.get_matte = get_matte
            try:
                for sid in need_sc:                                    # one by one: a scene that cannot be rebuilt here
                    del wanted[:]                                      # must not stop the others (or crash the restore)
                    try:
                        scene.build([sid])                             # writes the composite image (and a vault entry) ...
                    except scene.MatteUnavailable as e:
                        lost = [str(w.relative_to(ROOT)) for w in wanted if not w.exists()][-1:]
                        failed.append((sid, lost[0] if lost else "?", str(e)))
            finally:
                scene.get_matte = real_get
                vp.write_bytes(before)                                 # ... but a restore never edits tracked project data
    if regen:
        print(f"[vault_fetch] {len(regen)} cut-out matte(s) were not in git and were recomputed here:")
        for mp in regen:
            print(f"  ~ {mp.relative_to(ROOT)}")
        print("  isnet mattes recompute near-exactly; grabcut / poly ones may differ from the original. LOOK at the\n"
              "  rebuilt scenes, then commit the mattes so every container gets the same cut-out (preflight: SCENE_MATTE_UNTRACKED).")
    if failed:
        print(f"[vault_fetch] {len(failed)} scene composite(s) could NOT be rebuilt in this container:")
        for sid, matte, why in failed:
            print(f"  ! {sid}: needs the cut-out matte {matte}  ({why})")
        print("  Final mattes are project data: the session that built these scenes must commit them\n"
              "  (git add -f assets/cache/naruto/mattes/<file>.png), or install rembg here to recompute isnet mattes\n"
              "  (pip install 'rembg[cpu]': free, local; the isnet-anime model downloads once on first use).\n"
              "  Shots that use these scenes cannot render until then; every other shot can.")
    return 1 if (bad or failed) else 0


if __name__ == "__main__":
    sys.exit(main())
