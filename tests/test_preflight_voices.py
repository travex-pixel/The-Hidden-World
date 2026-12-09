"""preflight notes speakers that share a Fish voice; qa_verify's cast gate accepts a share that the cast config makes."""
from copycat import preflight as PF
from copycat import qa_verify as Q


def _run(cast, by):
    R = PF.Report.__new__(PF.Report)
    R.items = []
    R.add = lambda code, sev, stage, where, msg, rule, fix: R.items.append((code, sev, msg))
    PF._check_voice_count(R, "script.json", by, cast, {"id": "naruto"}, "config/naruto-cast.json")
    return R.items


def test_notes_shared_voices_as_info():
    cast = {r: {"_id": f"v{i}"} for i, r in enumerate(["NARRATOR", "NARUTO", "KUSHINA", "MINATO", "KURAMA", "SASUKE", "SAKURA"])}
    cast["CLONE"] = {"_id": "v1"}                                  # shares NARUTO's voice
    by = {sp: ["b001"] for sp in cast}
    items = _run(cast, by)
    assert [(c, s) for c, s, _ in items] == [("CAST_SHARED_VOICES", "info")]
    assert "7 distinct" in items[0][2] and "CLONE/NARUTO" in items[0][2]
    cast["CLONE"] = {"_id": "v9"}
    assert _run(cast, by) == []


def _cast_report(monkeypatch, counts, expect, fallbacks=()):
    monkeypatch.setattr(Q, "load_json", lambda p: {"per_voice_line_counts": counts, "fallbacks": list(fallbacks)}
                        if p.name == "voice_report.json" else None)
    monkeypatch.setattr(Q, "cast_expectation", lambda pid, roles: {r: expect[r] for r in roles if r in expect})
    return Q.audio_cast("x")


def test_qa_cast_requirement(monkeypatch):
    expect = {"NARRATOR": "a", "NARUTO": "b", "CLONE": "b"}
    ac = _cast_report(monkeypatch, {"NARRATOR:a": 3, "NARUTO:b": 2, "CLONE:b": 2}, expect)
    assert (ac["required_voices"], ac["distinct_voice_ids"], ac["off_cast_roles"], ac["fallbacks"]) == (2, 2, [], 0)
    ac = _cast_report(monkeypatch, {"NARRATOR:a": 3, "NARUTO:b": 2, "CLONE:c": 2}, expect)
    assert ac["off_cast_roles"] == ["CLONE"]                       # a role off its cast voice still fails the gate
    big = {f"R{i}": f"v{i}" for i in range(12)}
    ac = _cast_report(monkeypatch, {f"R{i}:v{i}": 1 for i in range(12)}, big, fallbacks=[{"beat": "b1"}])
    assert ac["required_voices"] == Q.QA_MAX_VOICES and ac["fallbacks"] == 1
