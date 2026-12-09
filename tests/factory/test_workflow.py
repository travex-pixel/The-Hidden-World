import json
import shutil
import zipfile
import pytest
from jsonschema import ValidationError, validate
from factory import workflow as w
from factory.common import FACTORY, read, sha
from factory.checks import live_chapters, spoken_numbers
from factory.index import search
from factory.providers.budget import Ledger

P = FACTORY / "packages/naruto-bell/silent-alarm"


def test_schema():
    s = read(P / "segments/s1/script.json")
    schema = read(FACTORY / "script.schema.json")
    validate(s, schema)
    del s["chapters"][0]["beats"][0]["visuals"]
    with pytest.raises(ValidationError):
        validate(s, schema)


def test_native_domain_and_filters():
    rows = search("sasuke rinnegan", story={"itachi_alive": True}, subject="sasuke")
    assert rows and all("sasuke" in r["who"] and r["id"] != "nr_1245" for r in rows)


def test_gates_and_tampering(tmp_path):
    p = tmp_path / "pilot"
    w.new(p, "What if the bell were silent?", "naruto-bell")
    with pytest.raises(ValueError):
        w.generate(p, FACTORY / "examples/answers.json")
    w.direction(p, FACTORY / "examples/direction.json")
    (p / "premise.md").write_text("changed")
    with pytest.raises(ValueError):
        w.generate(p, FACTORY / "examples/answers.json")


def test_export_install(tmp_path):
    p = tmp_path / "pilot"
    shutil.copytree(P, p)
    output = w.export(p)
    first = sha(output)
    assert sha(w.export(p)) == first
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        assert json.loads(z.read("package.json"))["hashes"] == w.files(p)
    projects = tmp_path / "projects"
    projects.mkdir()
    dirs = w.install(p, "naruto-scratch-p2", projects)
    assert len(dirs) == 4 and read(dirs[0] / "script.json")["part"] == 2
    with pytest.raises(FileExistsError):
        w.install(p, "naruto-scratch-p2", projects)
    (p / "segments/s4/script.json").write_text("{}")
    with pytest.raises(ValueError):
        w.export(p)


def test_budget_holds(tmp_path):
    ledger = Ledger(tmp_path / "cost.db")
    cfg = dict(enabled=True, run_budget=1, monthly_budget=1)
    token = ledger.reserve("test", "run1", 1, cfg)
    with pytest.raises(ValueError):
        ledger.reserve("test", "run2", 0.01, cfg)
    ledger.settle(token, 0.5)
    ledger.reserve("test", "run2", 0.5, cfg)


def test_spoken_counter_and_voiced_chapters():
    assert 32200 in spoken_numbers("They bring thirty-two thousand two hundred years.")
    assert [
        c["seconds"]
        for c in live_chapters(
            {
                "cards": [
                    {"start": 0.35, "title": "Bell"},
                    {"start": 40, "title": "Ward"},
                ]
            }
        )
    ] == [0, 40]
