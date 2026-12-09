"""The mux pass rewrites picture_render_report.json with an all-reused report; the render stage keeps the last real one."""
import json
from types import SimpleNamespace

from copycat import pipeline as PL


def _write(p, **kw):
    p.write_text(json.dumps(kw))


def test_render_stage_keeps_last_real_report(tmp_path):
    ctx = SimpleNamespace(video=tmp_path)
    main = tmp_path / "picture_render_report.json"
    _write(main, rendered_frames=29376, render_fps=35.1, workers=4)
    rec = {}
    PL._render_on_ok(ctx, None, rec)
    assert rec == {"units": 29376, "unit": "frames"}
    assert json.loads((tmp_path / PL.LAST_RENDER_REPORT).read_text())["render_fps"] == 35.1

    _write(main, rendered_frames=0, render_fps=None, reused=266)          # the mux pass
    PL._render_on_ok(ctx, None, {})                                       # a re-concat-only render stage
    assert PL.last_render_report(tmp_path)["render_fps"] == 35.1
    assert PL._render_eta(ctx, {"units": 351}) == 351 / 35.1


def test_last_report_falls_back_to_main(tmp_path):
    assert PL.last_render_report(tmp_path) == {}
    _write(tmp_path / "picture_render_report.json", rendered_frames=10, render_fps=20.0)
    assert PL.last_render_report(tmp_path)["render_fps"] == 20.0
