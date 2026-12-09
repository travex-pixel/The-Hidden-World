"""copycat.intake: a factory package built from the released S3 passes check; broken packages are refused with reasons."""
import hashlib
import json
import shutil
from pathlib import Path

from copycat import intake

ROOT = Path(__file__).resolve().parent.parent
S3 = ROOT / "copycat/projects/naruto-1000y-p4-s3"


def make_pkg(tmp, approvals=("direction", "package"), domain=None, timebase="shot"):
    pkg = tmp / "pkg"
    sd = pkg / "segments" / "s1"
    (sd / "plan").mkdir(parents=True)
    s = json.loads((S3 / "script.json").read_text())
    s["segment"] = 1
    if domain:
        s["domain"] = domain
    (sd / "script.json").write_text(json.dumps(s))
    cfg = json.loads((S3 / "plan/cfg_base.json").read_text())
    cfg["_config"]["timebase"] = timebase
    cfg["_config"]["camera_profile"] = "living"
    (sd / "plan/cfg_base.json").write_text(json.dumps(cfg))
    shutil.copy(S3 / "whitelist.json", sd / "whitelist.json")
    files = {str(p.relative_to(pkg)): hashlib.sha256(p.read_bytes()).hexdigest() for p in pkg.rglob("*") if p.is_file()}
    (pkg / "package.json").write_text(json.dumps({"files": files, "approvals": {a: "2026-12-09" for a in approvals}}))
    return pkg


def test_released_s3_as_a_package_passes(tmp_path):
    r = intake.check(make_pkg(tmp_path))
    assert r["ok"], r["errors"]
    assert any("beats" in i for i in r["info"])


def test_refusals(tmp_path):
    for kw, needle in ((dict(approvals=("direction",)), "approval 'package'"),
                       (dict(domain="anime_whatif"), "engine domain"),
                       (dict(timebase=None), "timebase")):
        d = tmp_path / needle.replace(" ", "_").replace("'", "")
        d.mkdir()
        r = intake.check(make_pkg(d, **kw))
        assert not r["ok"] and any(needle in e for e in r["errors"]), (needle, r["errors"])


def test_tampered_file_and_unknown_asset(tmp_path):
    pkg = make_pkg(tmp_path)
    wl = pkg / "segments/s1/whitelist.json"
    wl.write_text(wl.read_text().replace("nr_3163", "nr_99999", 1))
    errs = intake.check(pkg)["errors"]
    assert any("sha256" in e for e in errs) and any("nr_99999" in e for e in errs)


def test_install_refuses_to_overwrite(tmp_path, capsys):
    assert intake.install(make_pkg(tmp_path), "naruto-1000y-p4") == 2            # -> naruto-1000y-p4-s1 exists (released)
    assert "refusing to overwrite" in capsys.readouterr().out
