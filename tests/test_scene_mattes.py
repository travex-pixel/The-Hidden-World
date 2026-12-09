"""Scene cut-out mattes are project data: a fresh container rebuilds scene composites from them.

vault_fetch.scene_mattes derives, from a scene spec alone, the final matte files a build reads; untracked_mattes says
which of them are not committed; preflight reports those (SCENE_MATTE_UNTRACKED / SCENE_MATTE_MISSING)."""
import subprocess

from copycat import preflight as P
from copycat import scene as S
from copycat import vault_fetch as VF


def _m(ref, spec):
    return str((S.MATTE_DIR / f"{S.matte_key(ref, spec)}.png").relative_to(VF.ROOT))


SPEC = {
    "id": "sc_9999",
    "bg": {"path": "assets/cache/naruto/images/nr_0001.jpg"},                         # no matte: not listed
    "layers": [
        {"path": "assets/cache/naruto/images/nr_0002.jpg", "matte": {"method": "isnet"}},  # cutout (default type)
        {"type": "plate", "path": "assets/cache/naruto/images/nr_0003.jpg"},               # plate without matte
        {"type": "plate", "asset": "nr_0004", "matte": {"method": "full"}},
        {"type": "crowd", "sources": [{"path": "assets/cache/naruto/images/nr_0005.jpg", "matte": {"method": "isnet"}},
                                      {"path": "assets/cache/naruto/images/nr_0002.jpg", "matte": {"method": "isnet"}}]},
        {"type": "cutout", "path": "assets/cache/naruto/images/nr_0006.jpg"},              # cutout, default spec
    ],
}


def test_scene_mattes_follow_the_spec():
    got = VF.scene_mattes(SPEC)
    assert got == [_m("assets/cache/naruto/images/nr_0002.jpg", {"method": "isnet"}),
                   _m("nr_0004", {"method": "full"}),
                   _m("assets/cache/naruto/images/nr_0005.jpg", {"method": "isnet"}),
                   _m("assets/cache/naruto/images/nr_0006.jpg", {})]               # duplicates listed once


def test_bg_matte_is_listed():
    spec = {"bg": {"path": "x/nr_0007.jpg", "matte": {"method": "isnet"}}, "layers": []}
    assert VF.scene_mattes(spec) == [_m("x/nr_0007.jpg", {"method": "isnet"})]


def test_untracked_mattes_uses_git(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    md = tmp_path / "assets/cache/naruto/mattes"
    md.mkdir(parents=True)
    monkeypatch.setattr(VF, "ROOT", tmp_path)
    monkeypatch.setattr(S, "MATTE_DIR", md)
    need = VF.scene_mattes(SPEC)
    (tmp_path / need[0]).write_bytes(b"committed")
    (tmp_path / need[1]).write_bytes(b"only here")
    subprocess.run(["git", "add", "-f", need[0]], cwd=tmp_path, check=True)
    assert VF.untracked_mattes(SPEC) == [(need[1], True), (need[2], False), (need[3], False)]
    assert VF.untracked_mattes({"layers": [{"type": "plate", "path": "a.jpg"}]}) == []


class _R:
    def __init__(self):
        self.findings, self.skipped = [], []

    def add(self, code, severity, stage, where, message, rule, fix):
        self.findings.append({"code": code, "severity": severity, "where": where, "message": message, "fix": fix})

    def skip(self, check, stage, reason):
        self.skipped.append(check)


def test_preflight_reports_untracked_and_missing_mattes_once(monkeypatch):
    monkeypatch.setattr(S, "all_specs", lambda: {"sc_0001": ("p", {"id": "sc_0001"}), "sc_0002": ("p", {"id": "sc_0002"})})
    miss = {"sc_0001": [("assets/cache/naruto/mattes/a.png", True), ("assets/cache/naruto/mattes/b.png", False)],
            "sc_0002": [("assets/cache/naruto/mattes/a.png", True)]}
    monkeypatch.setattr(VF, "untracked_mattes", lambda spec: miss[spec["id"]])
    uses = {"sc_0001": [("edit.json", "s001"), ("edit.json", "s001"), ("edit.json", "s004")],
            "sc_0002": [("shot_overrides.json", "b010#0")], "nr_0001": [("edit.json", "s002")],
            "sc_0404": [("edit.json", "s009")]}                                     # not defined anywhere: not this check's job
    R = _R()
    P.check_scene_mattes(R, "p", uses)
    f = {x["where"]["file"]: x for x in R.findings}
    assert set(f) == {"assets/cache/naruto/mattes/a.png", "assets/cache/naruto/mattes/b.png"}
    a, b = f["assets/cache/naruto/mattes/a.png"], f["assets/cache/naruto/mattes/b.png"]
    assert a["code"] == "SCENE_MATTE_UNTRACKED" and a["severity"] == "warning"
    assert "sc_0001, sc_0002" in a["message"] and "s001, s004, b010#0" in a["message"]
    assert a["fix"].startswith("git add -f assets/cache/naruto/mattes/a.png")
    assert b["code"] == "SCENE_MATTE_MISSING" and "rembg" in b["fix"]
    assert not R.skipped


def test_preflight_without_scenes_does_nothing(monkeypatch):
    monkeypatch.setattr(S, "all_specs", lambda: (_ for _ in ()).throw(AssertionError("should not load scenes")))
    R = _R()
    P.check_scene_mattes(R, "p", {"nr_0001": [("edit.json", "s001")]})
    assert R.findings == [] and R.skipped == []
