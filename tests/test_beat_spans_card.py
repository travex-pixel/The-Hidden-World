"""mapper._beat_spans (grid planning) agrees with build_skeleton when a segment opens on a chapter card."""
from copycat import mapper as M


def _script(chs):
    return {"chapters": [{"id": c, "beats": [{"id": b} for b in bs]} for c, bs in chs]}


def test_first_beat_starts_after_an_opening_card():
    script = _script([("ch1", ["b001", "b002"]), ("ch2", ["b003"])])
    timing = {"duration": 20.0, "cards": [{"chapter": "ch1", "start": 0.2, "end": 2.3}, {"chapter": "ch2", "start": 9.0, "end": 11.1}],
              "beats": [{"id": "b001", "start": 2.3}, {"id": "b002", "start": 5.0}, {"id": "b003", "start": 11.1}]}
    sp = M._beat_spans(script, timing)
    assert sp == {"b001": (2.3, 5.0), "b002": (5.0, 9.0), "b003": (11.1, 20.0)}


def test_cold_open_without_card_still_starts_at_zero():
    script = _script([("ch0", ["b001"]), ("ch1", ["b002"])])
    timing = {"duration": 12.0, "cards": [{"chapter": "ch1", "start": 4.0, "end": 6.1}],
              "beats": [{"id": "b001", "start": 0.4}, {"id": "b002", "start": 6.1}]}
    assert M._beat_spans(script, timing) == {"b001": (0.0, 4.0), "b002": (6.1, 12.0)}
