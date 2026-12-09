"""preflight warns at script time when the cast cannot reach qa_verify's distinct-voice gate."""
import re
from pathlib import Path

from copycat import preflight as PF


def test_threshold_matches_qa_verify():
    src = (Path(PF.__file__).parent / "qa_verify.py").read_text()
    m = re.search(r'distinct Fish voices >= (\d+)", AC\.get\("available"\) and AC\["distinct_voice_ids"\] >= (\d+)', src)
    assert m and int(m.group(1)) == int(m.group(2)) == PF.QA_MIN_VOICES


def test_warns_below_gate_and_names_shared_voices(monkeypatch):
    cast = {r: {"_id": f"v{i}"} for i, r in enumerate(["NARRATOR", "NARUTO", "KUSHINA", "MINATO", "KURAMA", "SASUKE", "SAKURA"])}
    cast["CLONE"] = {"_id": "v1"}                                  # shares NARUTO's voice
    by = {sp: ["b001"] for sp in cast}
    R = PF.Report.__new__(PF.Report)
    R.items = []
    R.add = lambda code, sev, stage, where, msg, rule, fix: R.items.append((code, sev, msg))
    PF._check_voice_count(R, "script.json", by, cast, {"id": "naruto"}, "config/naruto-cast.json")
    assert [(c, s) for c, s, _ in R.items] == [("CAST_FEWER_VOICES_THAN_QA", "warning")]
    assert "7 distinct" in R.items[0][2] and "CLONE/NARUTO" in R.items[0][2]

    cast["MADARA"] = {"_id": "v8"}
    by["MADARA"] = ["b002"]
    R.items = []
    PF._check_voice_count(R, "script.json", by, cast, {"id": "naruto"}, "config/naruto-cast.json")
    assert R.items == []
