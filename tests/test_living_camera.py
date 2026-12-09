"""Opt-in camera profile "living" (docs/CREATIVE_REVIEW.md item 3): absent = the default camera, bit for bit."""
import copy

from copycat import compositor as C, mapper as M, render_cache as RC


def test_default_path_is_unchanged_without_a_profile():
    for name in C.CAMERAS:
        for i in (0, 7, 59, 119):
            assert C.camera_path(name, i, 120, 30, 5, 1.0, None) == C.camera_path(name, i, 120, 30, 5, 1.0, None, None)
            assert C.cam_ease(name, i / 119) == C.ease_io(i / 119)


def test_living_amp_scales_with_the_hold():
    assert C.living_amp(3) == 1.0 and abs(C.living_amp(6) - 1.3) < 1e-9 and C.living_amp(8) == 1.5 and C.living_amp(20) == 1.5
    assert C.living_amp(0) == 0.7


def test_living_curves_keep_moving_at_the_cut_and_cover_the_whole_move():
    for name in ("slow_push_in", "pan_lr", "drift_up", "slow_pull_out"):
        assert C.cam_ease(name, 0.0, "living") == 0.0 and abs(C.cam_ease(name, 1.0, "living") - 1.0) < 1e-12
        vals = [C.cam_ease(name, k / 100, "living") for k in range(101)]
        assert all(b > a for a, b in zip(vals, vals[1:]))                  # never stops
    d = 1e-3
    push_start = C.cam_ease("slow_push_in", d, "living") / d
    pull_end = (1 - C.cam_ease("slow_pull_out", 1 - d, "living")) / d
    assert push_start > 1.3 and pull_end > 1.3                             # a push enters moving, a pull exits moving


def test_punch_zoom_ignores_the_profile():
    for i in (0, 5, 40):
        assert C.camera_path("impact_punch_zoom", i, 90, 30, 3, 1.0, 1.2, "living") == C.camera_path("impact_punch_zoom", i, 90, 30, 3, 1.0, 1.2)


def shots():
    return [dict(id="s1", type="still", camera="slow_push_in", start=0.0, end=7.2),
            dict(id="s2", type="still", camera="pan_lr", start=7.2, end=12.0),
            dict(id="s3", type="still", camera="impact_punch_zoom", start=12.0, end=20.0),
            dict(id="s4", type="duo", camera="slow_push_in", start=20.0, end=28.0),
            dict(id="s5", type="still", camera="drift_up", start=28.0, end=34.0),
            dict(id="s6", type="still", camera="slow_pull_out", start=34.0, end=41.0, cam_profile="none"),
            dict(id="s7", type="still", camera="slow_pull_out", start=41.0, end=49.3, asset_id="sc_0302"),
            dict(id="s8", type="still", camera="parallax", start=49.3, end=57.0, asset_id="nr_0001")]


def test_mapper_marks_only_long_still_holds_when_switched_on():
    sh = shots()
    assert M.living_profile(sh, {}) == 0 and all("cam_profile" not in s for s in sh[:5])
    assert M.living_profile(sh, {"camera_profile": "living"}) == 1
    assert [s.get("cam_profile") for s in sh] == ["living", None, None, None, None, "none", None, None]   # 6.0 s is not "exceeding six"
    sh = shots()
    assert M.living_profile(sh, {"camera_profile": "living", "camera_profile_min_s": 4.0}) == 3


def test_segment_key_changes_with_the_profile(monkeypatch):
    monkeypatch.setattr(RC, "shot_inputs", lambda shot: [])
    a = dict(id="s1", type="still", camera="slow_push_in", start=0.0, end=7.2, asset_id="nr_0001")
    ja = dict(shot=a, f0=0, f1=216, total=216, fps=30, W=1920, H=1080, caps=[])
    jb = dict(ja, shot=dict(a, cam_profile="living"))
    assert RC.segment_key(ja) != RC.segment_key(jb)
    assert RC.segment_key(ja) == RC.segment_key(dict(ja, shot=dict(a)))
