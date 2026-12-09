"""Engine-side intake of a production package from the pre-production factory (docs/FACTORY_INTEGRATION.md).

    python -m copycat.intake check <package_dir>                       # validate only; writes nothing
    python -m copycat.intake install <package_dir> --as <id-prefix>    # copy segments/sN -> copycat/projects/<prefix>-sN, then preflight

The factory owns story, packaging and picture planning; the engine owns voicing, rendering and QA.  This is the one door between
them.  `check` verifies, without touching anything:
  * package.json manifest: every listed file exists and matches its sha256; approvals recorded (direction + package)
  * each segments/sN/script.json: domain / franchise match the engine's franchise registry (anime_naruto / naruto, ...), segment
    numbers 1..N, unique beat ids, and the counter (if any) increases across segments
  * plan/cfg_base.json `_config`: "timebase": "shot" and "camera_profile": "living" (CLAUDE.md rule 13)
  * every asset id the package references (whitelist.json, picture_plan.json, shot_overrides.json) is in the vault or in the package's
    assets/vault_additions.json (with source_url + dhash); additions are reported for review, never merged silently
`install` refuses to overwrite an existing project, copies the segment directories, then runs `copycat.preflight --stage script` on
each new project and reports.  Nothing is voiced or rendered: that is `copycat.ship` after the owner's go-ahead.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSET_RE = re.compile(r"\b(?:nr|ns|da|sc|bc|bcs)_\d{3,5}\b")


def _j(p):
    return json.loads(Path(p).read_text())


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _segments(pkg: Path):
    d = pkg / "segments"
    return sorted((p for p in d.iterdir() if p.is_dir() and re.fullmatch(r"s\d+", p.name)), key=lambda p: int(p.name[1:])) if d.exists() else []


def _vault_ids(franchise: str) -> set[str]:
    from . import franchise as fr
    vd = ROOT / fr.load(franchise)["vault_dir"] / "vault.json"
    return {a["id"] for a in _j(vd)["assets"]} if vd.exists() else set()


def check(pkg: Path) -> dict:
    pkg = Path(pkg)
    errors, warnings, info = [], [], []
    man_p = pkg / "package.json"
    man = _j(man_p) if man_p.exists() else None
    if man is None:
        errors.append("package.json missing")
    else:
        for rel, digest in (man.get("files") or {}).items():
            f = pkg / rel
            if not f.exists():
                errors.append(f"manifest lists {rel} but it is missing")
            elif digest and _sha(f) != digest:
                errors.append(f"{rel}: sha256 does not match the manifest")
        appr = man.get("approvals") or {}
        for gate in ("direction", "package"):
            if not appr.get(gate):
                errors.append(f"approval '{gate}' not recorded in package.json (the owner approves before the engine spends anything)")
    segs = _segments(pkg)
    if not segs:
        errors.append("no segments/sN directories")
    from . import franchise as fr
    adds_p = pkg / "assets" / "vault_additions.json"
    adds = _j(adds_p) if adds_p.exists() else {}
    adds = adds.get("assets", adds) if isinstance(adds, dict) else {a["id"]: a for a in adds}
    for k, a in (adds.items() if isinstance(adds, dict) else []):
        if not (a.get("source_url") and a.get("dhash")):
            errors.append(f"vault addition {k}: needs source_url and dhash (provenance)")
    last_years, vault = None, None
    for i, sd in enumerate(segs, 1):
        tag = f"segments/{sd.name}"
        sp = sd / "script.json"
        if not sp.exists():
            errors.append(f"{tag}: script.json missing")
            continue
        s = _j(sp)
        try:
            f = fr.load(s.get("franchise", ""))
        except Exception as e:                                       # unknown franchise
            errors.append(f"{tag}: franchise {s.get('franchise')!r} is not registered in the engine ({type(e).__name__})")
            continue
        if s.get("domain") != f.get("domain", s.get("domain")):
            errors.append(f"{tag}: domain {s.get('domain')!r} != engine domain {f.get('domain')!r} for franchise {s.get('franchise')!r}")
        if s.get("segment") != i:
            errors.append(f"{tag}: segment field is {s.get('segment')!r}, expected {i}")
        ids = [b.get("id") for c in s.get("chapters", []) for b in c.get("beats", [])]
        if len(ids) != len(set(ids)):
            errors.append(f"{tag}: duplicate beat ids")
        years = [b["counter"]["years"] for c in s.get("chapters", []) for b in c.get("beats", []) if isinstance(b.get("counter"), dict)]
        if years and years != sorted(years):
            errors.append(f"{tag}: counter goes backwards inside the segment")
        if years and last_years is not None and years[0] <= last_years:
            errors.append(f"{tag}: counter starts at {years[0]} but the previous segment ended at {last_years}")
        last_years = years[-1] if years else last_years
        cfg_p = sd / "plan" / "cfg_base.json"
        cfg = (_j(cfg_p).get("_config") or {}) if cfg_p.exists() else {}
        if cfg.get("timebase") != "shot":
            errors.append(f"{tag}: plan/cfg_base.json _config.timebase must be \"shot\" before voicing (rule 13)")
        if cfg.get("camera_profile") != "living":
            warnings.append(f"{tag}: _config.camera_profile is not \"living\" (rule 13 default for new segments)")
        if vault is None:
            vault = _vault_ids(f["id"])
        refs = set()
        for n in ("whitelist.json", "picture_plan.json", "shot_overrides.json", "scenes.json"):
            if (sd / n).exists():
                refs |= set(ASSET_RE.findall((sd / n).read_text()))
        unknown = sorted(r for r in refs if r not in vault and r not in (adds or {}))
        if unknown:
            errors.append(f"{tag}: {len(unknown)} asset ids neither in the vault nor in vault_additions: {unknown[:8]}")
        new = sorted(r for r in refs if r in (adds or {}))
        if new:
            info.append(f"{tag}: uses {len(new)} new vault additions (review + merge before render): {new[:8]}")
        info.append(f"{tag}: {len(ids)} beats, {len(refs)} asset refs")
    return {"package": str(pkg), "ok": not errors, "errors": errors, "warnings": warnings, "info": info}


def install(pkg: Path, prefix: str) -> int:
    r = check(pkg)
    if not r["ok"]:
        print(json.dumps(r, indent=1))
        print("[intake] not installed: fix the package (the factory owns it)")
        return 2
    targets = [(sd, ROOT / "copycat/projects" / f"{prefix}-{sd.name}") for sd in _segments(Path(pkg))]
    clash = [str(t) for _, t in targets if t.exists()]
    if clash:
        print(f"[intake] refusing to overwrite existing projects: {clash}")
        return 2
    rc = 0
    for sd, t in targets:
        shutil.copytree(sd, t)
        s = _j(t / "script.json")
        if s.get("id") != t.name:
            s["id"] = t.name
            (t / "script.json").write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n")
        p = subprocess.run([sys.executable, "-m", "copycat.preflight", t.name, "--stage", "script", "--json"], cwd=ROOT,
                           capture_output=True, text=True)
        try:
            res = json.loads(p.stdout)
        except ValueError:
            res = {"ok": False, "counts": {"errors": "?"}}
        print(f"[intake] installed {t.relative_to(ROOT)}: preflight(script) ok={res.get('ok')} counts={res.get('counts')}")
        rc = rc or (0 if res.get("ok") else 2)
    print("[intake] next: python -m copycat.ship <id> --audio   (voices, renders, QA-repairs, delivers; Fish calls capped)")
    return rc


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.intake")
    ap.add_argument("action", choices=("check", "install"))
    ap.add_argument("package")
    ap.add_argument("--as", dest="prefix", help="project id prefix for install, e.g. naruto-10m-p1")
    a = ap.parse_args(argv)
    if a.action == "check":
        r = check(Path(a.package))
        print(json.dumps(r, indent=1))
        return 0 if r["ok"] else 2
    if not a.prefix:
        ap.error("install needs --as <prefix>")
    return install(Path(a.package), a.prefix)


if __name__ == "__main__":
    sys.exit(main())
