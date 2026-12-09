"""Independent regression review of the shot timebase / memo caches (2026-12): cache-key holes and history dependence.

Tests that hold assert correct behaviour.  ``xfail(strict=True)`` tests demonstrate a real defect: fix the code, the test
turns XPASS (an error under strict), then drop the marker.
"""
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from copycat import compositor as C
from copycat import render_cache as RC
from copycat import scoreboard as SB

from test_timebase import S, TB, _vault, fixed  # noqa: F401  (fixed: a fixture)


# --------------------------------------------------------------------------- helpers
def _still(k, f0, f1, **kw):
    return dict(dict(id=f"s{k:03d}", key=f"b{k:03d}#0", start=S(f0 * 100), end=S(f1 * 100), type="still", asset_id=f"t_{k % 3}", asset_path=None,
                     layout="fill", focus=[0.5, 0.4], camera="slow_push_in", vfx=[], transition_in="cut", treatment="anime", accent=None,
                     beat_id=f"b{k:03d}", speaker="NARRATOR", chapter="ch1", card=None), **kw)


def _grid(k, f0, f1):
    """A 2-panel clone grid whose first panel reaches the badge corner: scoreboard.badge_mode == 1.0 (compact badge)."""
    panels = [dict(asset_id=f"t_{j}", crop=dict(x=0.5, y=0.4, hf=0.5), kind="face", expr="calm", flip=False, hue=0.0, bright=0.0, sat=0.0,
                   grade=None, rect=[70.0 + 900 * j, 118.0, 860.0, 600.0], pop=0.0) for j in range(2)]
    return dict(_still(k, f0, f1), type="clone_grid", asset_id=None, layout="clone_grid", grid=dict(mode="grid", n=2, tilt=1.3, hl=[], naruto_panel=0),
                panels=panels)


def _edit(shots, **kw):
    e = dict(id="_review", width=480, height=270, fps=30, timebase="shot", duration=shots[-1]["end"], shots=shots, captions=[],
             anchors=sorted({s["start"] for s in shots}), fade={"in": 0.0, "out": 0.0})
    e.update(kw)
    return e


def _farm(edit, tmp, vault):
    jobs, _ = C.build_jobs(edit, 480, 270, Path(tmp), vault)
    return {j["skey"]: j for j in jobs}, {f["skey"]: f["key"] for f in C.segment_jobs(jobs)}


# --------------------------------------------------------------------------- DEFECT 1: stale reuse, the first shot's badge blend
# Fixed 2026-12 (was xfail): segment_jobs keyed badge_mode(prev) (0.0 without a previous shot) while SegmentContext drew the first
# shot with (mode, mode).  Both now take the pair from scoreboard.badge_modes (compositor._badge_key).
def test_first_shot_badge_mode_is_in_the_key(fixed, tmp_path):
    """naruto-1000y-s4 is this case in absolute time (fade.in 0, first shot an insert, scoreboard from frame 0).  In the shot
    timebase nothing else tells the two jobs apart: f0 is 0, abs_f0 is keyed only where a fade reaches, prev only for a dissolve."""
    vault = _vault(tmp_path, real=True)
    sb = dict(start_years=10, events=[], moment_years=1000)
    ja, ka = _farm(_edit([_grid(2, 0, 60), _still(3, 60, 120)], scoreboard=sb), tmp_path, vault)
    jb, kb = _farm(_edit([_still(1, 0, 45), _grid(2, 45, 105), _still(3, 105, 165)], scoreboard=sb), tmp_path, vault)   # a beat added in front
    assert SB.badge_mode(ja["b002#0"]["shot"]) == 1.0
    assert ka["b003#0"] == kb["b003#0"]                                # the untouched still is reused, as intended
    a, b = C.SegmentContext(ja["b002#0"]), C.SegmentContext(jb["b002#0"])
    same = all(np.array_equal(a.frame(i), b.frame(i)) for i in (0, 2, 5))
    assert not same                                                    # the correct pictures differ: (1, 1) against the 0 -> 1 blend
    assert ka["b002#0"] != kb["b002#0"]                                # ... so the keys must differ too


def test_first_shot_place_is_keyed_when_a_fade_in_reaches_it(fixed, tmp_path):
    """Held: with a fade-in (the default 12 frames, or any fade.in > 0) the first shot's key carries its place."""
    vault = _vault(tmp_path, real=True)
    sb = dict(start_years=10, events=[], moment_years=1000)
    _ja, ka = _farm(_edit([_grid(2, 0, 60), _still(3, 60, 120)], scoreboard=sb, fade={"in": 0.4, "out": 0.0}), tmp_path, vault)
    _jb, kb = _farm(_edit([_still(1, 0, 45), _grid(2, 45, 105), _still(3, 105, 165)], scoreboard=sb, fade={"in": 0.4, "out": 0.0}), tmp_path, vault)
    assert ka["b002#0"] != kb["b002#0"] and ka["b003#0"] == kb["b003#0"]


# --------------------------------------------------------------------------- DEFECT 2: the glow memo is keyed by id() of an evictable plate
class _RecycledNS(SimpleNamespace):
    """A SimpleNamespace whose storage is handed out again after it is freed, most recently freed first: what CPython's allocator
    does at its discretion (measured here with the stock allocator: a stale kernel in 5 of 7 processes, e.g. 1080p frame 0.633 s
    into a seven-digit moment off by 4 levels on 70,848 pixels).  The stub only makes the address reuse certain."""
    pool = []

    def __new__(cls, **kw):
        if cls.pool:
            o = cls.pool.pop()
            o.__dict__.clear()
            return o
        return super().__new__(cls)

    def __del__(self):
        type(self).pool.append(self)


# Fixed 2026-12 (was xfail): the glow memo was keyed by (id(P), f); it is keyed by (K, P.pw, f), the values the kernel is made of.
def test_badge_frame_does_not_depend_on_frames_drawn_before(monkeypatch):
    monkeypatch.setattr(SB, "SimpleNamespace", _RecycledNS)
    monkeypatch.setattr(_RecycledNS, "pool", [])
    SB._SPR.clear()
    W, H = 960, 540
    spec = dict(start_years=100000, gold_from_start=True, moment_years=1000000, moment_text="1,000,000 YEARS", progress={"from": 100000, "to": 1000000},
                preview=dict(years=1000000, spans=[[2.0, 5.0]]), events=[dict(t=8.0, years=999999, beat="a"), dict(t=12.0, years=1000000, beat="b")])
    yy, xx = np.mgrid[0:H, 0:W]
    bg = np.dstack([(xx // 3 + yy // 5) % 256, (xx // 7 * 3 + 40) % 256, (yy // 2 + xx // 11) % 256]).astype(np.uint8)
    worker = SB.ScoreboardPainter(W, H, spec)                          # one painter per worker: it has drawn the preview before the moment
    bad = []
    try:
        for edge, frames in ((2.0, range(0, 30)), (5.0, range(0, 30)), (12.0, range(14, 40))):
            for i in frames:
                t = round(edge * 30) / 30 + i / 30
                got = worker.draw(bg.copy(), t)
                if edge == 12.0:                                       # the same frame from a painter with no history (another chunk / process)
                    want = SB.ScoreboardPainter(W, H, spec).draw(bg.copy(), t)
                    if not np.array_equal(got, want):
                        bad.append((round(t, 3), int(np.abs(got.astype(int) - want).max())))
    finally:
        SB._SPR.clear()                                                # no recycled plates left for other tests
    assert not bad, bad


# --------------------------------------------------------------------------- held: scoreboard rebase with flips, count-down, event moments
def _true_local(spec, org):
    out = dict(spec, events=[dict(e, t=S(TB.units(e["t"]) - org)) for e in spec["events"]])
    if spec.get("preview"):
        out["preview"] = dict(spec["preview"], spans=[[S(TB.units(a) - org), S(TB.units(b) - org)] for a, b in spec["preview"]["spans"]])
    return out


_BG = []


def _draw(spec, t, compact=0.0, W=480, H=270):
    if not _BG:
        yy, xx = np.mgrid[0:H, 0:W]
        _BG.append(np.dstack([(xx // 3 + yy // 5) % 256, (xx // 7 * 3 + 40) % 256, (yy // 2 + xx // 11) % 256]).astype(np.uint8))
    fr = _BG[0].copy()
    SB.ScoreboardPainter(W, H, spec).draw(fr, t, compact)
    return fr


FLIP = dict(mode="down", label="IZANAGI LEFT")
REBASE_SPECS = {
    # Counter 2.0: preview with another face, a flip, a count-down, the event moment ("1 LEFT"), a repeated value, a tie
    "izanagi": dict(start_years=3400, gold_from_start=True, moment_years=None, moment_beat="b6", moment_text="1 LEFT", label="JUTSU COPIED",
                    preview=dict(years=1, label="IZANAGI LEFT", style="blood", spans=[[S(1800), S(7200)]]),
                    events=[dict(t=S(9000), years=3600, beat="b0"), dict(t=S(13800), years=1000, beat="b1", flip=FLIP), dict(t=S(120000), years=999, beat="b2"),
                            dict(t=S(120000), years=999, beat="b2x"), dict(t=S(123600), years=400, beat="b3"), dict(t=S(220500), years=10, beat="b5"),
                            dict(t=S(224100), years=1, beat="b6"), dict(t=S(330000), years=0, beat="b7")]),
    # a preview span whose edges are 60 s apart with real events inside it (folded into the snap back), progress bar, 6 -> 7 digits
    "long_preview": dict(start_years=100000, gold_from_start=True, style="gold", moment_years=1000000, progress={"from": 100000, "to": 1000000},
                         preview=dict(years=1000000, spans=[[S(12600), S(192600)], [S(400000), S(400900)]]),
                         events=[dict(t=S(60000), years=100025, beat="a"), dict(t=S(150000), years=100250, beat="b"), dict(t=S(193000), years=325000, beat="c"),
                                 dict(t=S(310000), years=999999, beat="d"), dict(t=S(402000), years=1000000, beat="e")]),
    # no start value: the badge is hidden until the first event; the moment by number
    "from_nothing": dict(moment_years=1000, events=[dict(t=S(30000), years=0, beat="a"), dict(t=S(60300), years=999, beat="b"),
                                                    dict(t=S(160000), years=1000, beat="c"), dict(t=S(170000), years=1000, beat="d")]),
}


@pytest.mark.parametrize("name", sorted(REBASE_SPECS))
def test_rebased_scoreboard_equals_true_local_times_for_every_counter_feature(name):
    """Held: the SETTLE / FUTURE clamps of rebase_scoreboard change no pixel, seen from shots just before, on, just after and
    exactly SETTLE after every event and span edge (the clamp boundaries), full and compact."""
    spec = REBASE_SPECS[name]
    pts = sorted({TB.units(e["t"]) for e in spec["events"]} | {TB.units(x) for ab in (spec.get("preview") or {}).get("spans", []) for x in ab})
    lo = TB.units(C.SETTLE_S)
    starts = set()
    for u in pts:
        f = u // 100
        starts |= {f - 45, f - 31, f - 1, f, f + 1, f + 20, f + 120, f + lo // 100 - 1, f + lo // 100, f + lo // 100 + 1}
    for f0 in sorted(x for x in starts if x >= 0):
        for n in (1, 40):
            org = f0 * 100
            true, reb = _true_local(spec, org), C.rebase_scoreboard(spec, TB, org, n)
            for i in sorted({0, n - 1}):
                compact = 1.0 if (f0 + i) % 3 == 0 else 0.0
                assert np.array_equal(_draw(true, i / 30, compact), _draw(reb, i / 30, compact)), (name, f0, n, i)


# --------------------------------------------------------------------------- held: the grid away from the tested corner
@pytest.mark.parametrize("fps", [1, 7, 24, 25, 30, 48, 50, 59, 60, 120, 125, 144, 240])
def test_timebase_round_trips_at_any_integer_rate_far_out_and_before_zero(fps):
    tb = RC.Timebase(fps)
    assert tb.U % 1000 == 0 and tb.U % fps == 0 and tb.fu * fps == tb.U
    far = 400 * 3600 * tb.U                                            # 400 hours
    for u in list(range(-3 * tb.fu, 3 * tb.fu + 1)) + [far - 1, far, far + 1, -far - 1, far + tb.fu // 2]:
        assert tb.units(tb.seconds(u)) == u
        assert tb.frame(u) == (u + tb.fu // 2) // tb.fu
    for k in (-7, -1, 0, 1, 2, 12345, 400 * 3600 * fps):               # a written frame boundary acts on that frame, also before zero
        s = tb.seconds(k * tb.fu)
        assert s <= k / fps and tb.units(s) == k * tb.fu and tb.frame(tb.units(s)) == k
    if tb.fu % 2 == 0:
        assert tb.frame(tb.fu // 2) == 1 and tb.frame(-tb.fu // 2) == 0 and tb.frame(tb.fu // 2 - 1) == 0      # ties up, on both sides of zero


def test_timebase_refuses_a_rate_whose_grid_six_decimals_cannot_carry():
    """Was recorded as a limit ("nothing refuses such a rate"): seconds() / units() stop being inverse once
    U = lcm(1000, fps) exceeds 500,000 (fps 999, 1001 ...).  Timebase now refuses those rates instead of drifting."""
    assert RC.Timebase(240).U == 6000 and RC.Timebase(144).U == 18000
    U = 1_001_000                                                      # 1001 fps: the arithmetic of seconds() / units() on that grid
    assert int(round(((-3000 * 1_000_000 // U) / 1e6) * U)) != -3000
    for fps in (501, 999, 1001, 1009, 1_000_000):
        with pytest.raises(ValueError, match="cannot carry .* fps exactly"):
            RC.Timebase(fps)
    for fps in list(range(1, 501)) + [600, 1000, 2000, 4000, 8000, 500_000]:      # every rate it accepts round-trips, also at the limit
        tb = RC.Timebase(fps)
        assert tb.U <= RC.Timebase.MAX_U
        if fps in (1, 30, 240, 331, 487, 499, 500, 4000, 500_000) or tb.U > 400_000:
            far = 400 * 3600 * tb.U
            assert all(tb.units(tb.seconds(u)) == u for u in list(range(-250, 251)) + [far - 1, far, far + 1, -far - 1, far + tb.fu // 2, 987_654_321])


def test_localise_is_a_pure_function_and_leaves_the_job_alone(fixed, tmp_path):
    """Held: localise() neither mutates its job (the farm hands the same dict to the key and to the worker) nor shares mutable
    parts with it that a renderer could change."""
    from test_timebase import grid_edit
    jobs, _ = C.build_jobs(grid_edit(3, "kinetic"), 480, 270, Path(tmp_path), _vault(tmp_path))
    for j in jobs:
        before = json.dumps(j, sort_keys=True, default=str)
        a, b = C.localise(j), C.localise(j)
        assert json.dumps(j, sort_keys=True, default=str) == before
        assert json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
        assert a["shot"] is not j["shot"] and all(x is not y for x, y in zip(a["caps"], j["caps"]))


# --------------------------------------------------------------------------- DEFECT (older than this sprint): effects that freeze a moving centre
# Fixed 2026-12 (was xfail, older than f219a81): with "src_at" and a moving camera, Impact built its SpeedLines at the centre of the
# first frame it was ASKED for and SpeedBurst drew a line layer at the first centre SEEN in its 8 px cell.  Both now compute that
# anchor frame's centre from the scene's camera (Power.apply(..., map_at): frame index -> src_map), which reproduces a whole-shot
# render exactly and makes a frame the same picture alone or in a chunk.  The call below passes map_at, as compositor.StillScene
# and scene.SceneShot do; the assertion is the reviewer's.  (A caller that only hands over the current frame's map cannot be told
# where the centre was when the treatment began: for it the first frame asked for still decides.)
@pytest.mark.parametrize("kind", ["impact", "speed_burst"])
def test_power_frame_with_a_tracked_centre_is_pure_in_the_frame_index(kind):
    from copycat import vfx
    from test_copycat_fastpaths import _np_map, picture
    W, H, n = 486, 270, 36
    pic = picture(W, H, 3)
    spec = {"kind": kind, "t": 0.0, "src_at": [0.3, 0.6]}
    cam = lambda j: _np_map(W, H, j, n)                                # the scene's camera on any frame of the shot
    seq = vfx.Power(spec, "sX", W, H, 30, (0.52, 0.41))
    whole = [seq.apply(pic.copy(), i, n, cam(i), cam).copy() for i in range(n)]
    bad = []
    for i in range(n):                                                 # the same frame from a context that starts at frame i
        alone = vfx.Power(spec, "sX", W, H, 30, (0.52, 0.41)).apply(pic.copy(), i, n, cam(i), cam)
        if not np.array_equal(alone, whole[i]):
            bad.append(i)
    assert not bad, bad
    # ... and the look did not change: a render in frame order without map_at takes the path the code had before the fix
    old = vfx.Power(spec, "sX", W, H, 30, (0.52, 0.41))
    assert all(np.array_equal(old.apply(pic.copy(), i, n, cam(i)), whole[i]) for i in range(n))
    assert len({whole[i].tobytes() for i in range(8)}) == 8            # the treatment is on screen and moving


@pytest.mark.parametrize("t0", [0.0, 0.2, 0.3333, 0.5])
def test_tracked_power_anchor_frames_are_the_ones_a_whole_shot_render_uses(t0):
    """Late starts and starts between frames: the anchor frame found from the camera is the frame a render in frame order
    builds its lines on, for both kinds stacked (the impact also zooms the burst's picture)."""
    from copycat import vfx
    from test_copycat_fastpaths import _np_map, picture
    W, H, n = 486, 270, 48
    pic = picture(W, H, 5)
    spec = [{"kind": "speed_burst", "t": t0, "src_at": [0.7, 0.3], "dur": 0.9}, {"kind": "impact", "t": t0, "src_at": [0.3, 0.6]}]
    cam = lambda j: (lambda sx, sy, z=1.0 + 0.5 * j / n: (z * sx * W + 3.5 - 2.0 * j, z * sy * H - 1.25 + 1.5 * j))     # a fast move: many 8 px cells
    old, seq = vfx.Power(spec, "sX", W, H, 30, (0.52, 0.41)), vfx.Power(spec, "sX", W, H, 30, (0.52, 0.41))
    whole = [seq.apply(pic.copy(), i, n, cam(i), cam).copy() for i in range(n)]
    assert all(np.array_equal(old.apply(pic.copy(), i, n, cam(i)), whole[i]) for i in range(n))
    for i in range(n):
        assert np.array_equal(vfx.Power(spec, "sX", W, H, 30, (0.52, 0.41)).apply(pic.copy(), i, n, cam(i), cam), whole[i]), i
    assert len(seq.fx[0].cache) > 6                                    # the burst did cross cells (several layers per variant)


@pytest.mark.parametrize("layout", ["fill_force", "depth_frame"])        # (the test pictures are small: plain "fill" would switch)
@pytest.mark.parametrize("timebase", ["shot", "absolute"])
def test_a_chunk_that_starts_inside_a_tracked_power_draws_the_whole_shot_frames(fixed, tmp_path, monkeypatch, layout, timebase):
    """The production path: StillScene hands Power its camera (map_at), so a SegmentContext that starts anywhere in the shot
    (a farm chunk, `produce frames`, the last frame a dissolve reads) draws what the whole-shot render draws."""
    monkeypatch.setenv("COPYCAT_NOGRAIN", "1")
    vault = _vault(tmp_path, real=True)
    power = [{"kind": "impact", "t": 0.1, "src_at": [0.3, 0.6]}, {"kind": "speed_burst", "t": 0.2, "src_at": [0.6, 0.4]}]
    edit = _edit([_still(1, 0, 40), _still(2, 40, 100, camera="pan_lr", cam_amp=1.6, layout=layout, power=power), _still(3, 100, 130)])
    if timebase == "absolute":
        edit.pop("timebase")
    jobs, _ = C.build_jobs(edit, 480, 270, Path(tmp_path), vault)
    job = jobs[1]
    scene = C.SegmentContext(job).scene
    assert scene.layout == layout.split("_force")[0]
    for i in (0, 7, 31, 59):                                           # map_at is the map the frame itself leaves behind
        scene.frame(i, 60)
        assert scene.map_at(i, 60)(0.3, 0.6) == scene._map(0.3, 0.6)
    assert scene.map_at(3, 60)(0.3, 0.6) != scene.map_at(20, 60)(0.3, 0.6)                    # the camera does move
    whole_ctx = C.SegmentContext(job)
    whole = [whole_ctx.frame(i).copy() for i in range(30)]
    assert len({w.tobytes() for w in whole[3:20]}) == 17
    for i0 in (5, 9, 14, 22):                                          # a context that starts inside the treatments
        part = C.SegmentContext(dict(job, i0=i0, i1=60))
        for i in (i0, i0 + 1, i0 + 4):
            assert np.array_equal(part.frame(i), whole[i]), (i0, i)


@pytest.mark.parametrize("kind", ["rasengan", "eyes", "seal", "chroma", "izanagi", "eye_open", "surge", "ray_sweep", "memory", "shake", "dim"])
def test_other_power_kinds_are_pure_in_the_frame_index_with_a_tracked_centre(kind):
    """Held: every other kind gives the same frame alone and after the frames before it (fast paths and per-shot caches included)."""
    from copycat import vfx
    from test_copycat_fastpaths import _np_map, picture
    W, H, n = 486, 270, 24
    pic = picture(W, H, 4)
    spec = {"kind": kind, "src_at": [0.3, 0.6]}
    seq = vfx.Power(spec, "sX", W, H, 30, (0.52, 0.41))
    whole = [seq.apply(pic.copy(), i, n, _np_map(W, H, i, n)).copy() for i in range(n)]
    for i in (n - 1, 13, 5, 0):
        alone = vfx.Power(spec, "sX", W, H, 30, (0.52, 0.41)).apply(pic.copy(), i, n, _np_map(W, H, i, n))
        assert np.array_equal(alone, whole[i]), (kind, i)


# --------------------------------------------------------------------------- held: the caption blend memo under eviction pressure
def test_kinetic_blend_memo_evicting_inside_a_page_changes_no_pixel(fixed, tmp_path, monkeypatch):
    """Held: with a cap so small that every word evicts every other word's memo while its page is being drawn, and with the
    painter's sprite cache cleared between frames, frames equal the uncached blend (COPYCAT_NO_OVERLAY_CACHE)."""
    from copycat import captions_kinetic as CK
    from copycat import words as Wm
    from test_timebase import grid_edit
    monkeypatch.setattr(Wm, "load", lambda pid: None)
    monkeypatch.setenv("COPYCAT_NOGRAIN", "1")
    jobs, _ = C.build_jobs(grid_edit(0, "kinetic", sb=False), 480, 270, Path(tmp_path), _vault(tmp_path, real=True))
    by = {j["skey"]: j for j in jobs}
    picks = (("b005#0", (20, 45, 46, 200, 300)), ("b003#0", (3, 30, 60)), ("b010#0", (10, 40)))

    def run(order):
        out = {}
        for key, frames in order:
            ctx = C.SegmentContext(by[key])
            for i in frames:
                out[(key, i)] = ctx.frame(i).copy()
        return out
    monkeypatch.setattr(CK, "_NO_CACHE", True)
    ref = run(picks)
    monkeypatch.setattr(CK, "_NO_CACHE", False)
    warm = run(picks)
    monkeypatch.setattr(CK, "_MEMO_CAP", 1)
    CK._MEMO_LRU.clear()
    tight = run(tuple(reversed(picks)))
    assert len(CK._MEMO_LRU) <= 1
    CK.painter(480, 270)._spr.clear()                                  # sprites rebuilt: new objects, the LRU still names old ones
    again = run(picks)
    for k in ref:
        assert np.array_equal(ref[k], warm[k]) and np.array_equal(ref[k], tight[k]) and np.array_equal(ref[k], again[k]), k
    assert any(not np.array_equal(ref[("b005#0", 20)], ref[("b005#0", i)]) for i in (45, 200))            # the words do light up


# --------------------------------------------------------------------------- hardening: the words cache knows its take
def test_same_take_reads_unknown_as_unknown():
    from copycat import words as Wm
    row = dict(clip="a.mp3", clip_sha="1111")
    assert Wm.same_take(row, "a.mp3", "1111") is True and Wm.same_take(row, "a.mp3", "2222") is False       # re-voiced into the same file name
    assert Wm.same_take(row, "b.mp3", "1111") is True                 # the content decides (a renamed cache file is the same take)
    assert Wm.same_take(row, "b.mp3", None) is False and Wm.same_take(row, "a.mp3", None) is True            # cleaned cache: the name is all there is
    assert Wm.same_take(dict(clip="a.mp3"), "a.mp3", "1111") is None  # a row from before the digest, its file here: not taken on trust
    assert Wm.same_take({}, "a.mp3", "1111") is None and Wm.same_take({}, None, None) is None and Wm.same_take(row, None, None) is None


def test_words_cache_never_reuses_timings_across_takes_or_on_an_unknown_take(tmp_path, monkeypatch):
    """build() end to end on a two-beat project with a stub aligner whose answer depends on the audio (so a wrong reuse shows)."""
    from copycat import words as Wm
    monkeypatch.setattr(Wm, "ROOT", tmp_path)
    pid, calls, logs = "p", [], []
    aud, proj, fish = tmp_path / "build/copycat/p/audio", tmp_path / "copycat/projects/p", tmp_path / "assets/cache/fish-audio"
    for d in (aud, proj, fish):
        d.mkdir(parents=True)

    def voice(bid, level, ms):                                         # one take: the Fish file + the processed clip beside it
        (fish / f"{bid}~t1.mp3").write_bytes(b"mp3 %d" % level)
        n = ms * 48
        np.savez(fish / f"{bid}~t1_48k_x.npz", x=np.full(n, level / 100, np.float32), dry=n)

    def stage(starts, export=True):
        beats = [dict(id=f"b{k}", speaker="NARRATOR", start=st, end=round(st + 2.0, 3), text="Then stand up now.") for k, st in enumerate(starts)]
        (aud / "timing.json").write_text(json.dumps(dict(duration=20.0, beats=beats)))
        ex = [dict(id=b["id"], cache_file=f"assets/cache/fish-audio/{b['id']}~t1.mp3", start=b["start"], end=b["end"]) for b in beats]
        (proj / "episode1_beats.json").write_text(json.dumps(dict(beats=ex if export else [])))

    def fake_align(text, al, x, start, end):
        calls.append(round(float(x[0]) * 100))
        d = round(float(x[0]), 3)                                      # the take decides where its words start
        return [dict(w=w["w"], start=round(w["start"] + d, 3), end=w["end"]) for w in Wm.estimate_words(text, start, end)], -0.1
    monkeypatch.setattr(Wm, "aligner", lambda: object())
    monkeypatch.setattr(Wm, "align_words", fake_align)
    build = lambda: {r["id"]: r for r in Wm.build(pid, log=logs.append)["beats"]}
    off = lambda r: round(r["words"][0]["start"] - r["start"], 3)

    voice("b0", 5, 2000), voice("b1", 7, 2000)
    stage([1.0, 4.0])
    a = build()
    assert calls == [5, 7] and all(r["method"] == "align" and r["clip"] == f"{k}~t1.mp3" and len(r["clip_sha"]) == 16 for k, r in a.items())
    assert build() == a and calls == [5, 7]                            # the same takes: cached, words.json rewritten the same
    stage([1.0, 4.6])                                                  # b1 moved by a dialogue edit: the same take, re-timed, not aligned again
    b = build()
    assert calls == [5, 7] and off(b["b1"]) == off(a["b1"]) == 0.07 and b["b1"]["start"] == 4.6 and b["b1"]["clip_sha"] == a["b1"]["clip_sha"]
    voice("b1", 30, 2000)                                              # b1 re-voiced: the same file name, the same length to the ms
    c = build()
    assert calls == [5, 7, 30] and off(c["b1"]) == 0.3 and c["b1"]["clip_sha"] != a["b1"]["clip_sha"] and c["b0"] == a["b0"]
    # rows written before the take was recorded: aligned again while the clip is there (then they carry the digest) ...
    w = json.loads((aud / "words.json").read_text())
    legacy = [{k: v for k, v in r.items() if k not in ("clip", "clip_sha")} for r in w["beats"]]
    (aud / "words.json").write_text(json.dumps(dict(w, beats=legacy)))
    d = build()
    assert calls == [5, 7, 30, 5, 30] and d == c and any("did not say which take" in x for x in logs)
    # ... and kept, loudly, when there is nothing to align them with (a cleaned Fish cache): never replaced by an estimate
    (aud / "words.json").write_text(json.dumps(dict(w, beats=legacy)))
    for f in fish.iterdir():
        f.unlink()
    logs.clear()
    e = build()
    assert calls == [5, 7, 30, 5, 30] and list(e.values()) == legacy and any("WARNING 2 aligned rows reused without knowing their take" in x for x in logs)
    (aud / "words.json").write_text(json.dumps(w))                     # rows that do know their take: the name stands in for the file that is gone
    logs.clear()
    assert build() == c and not any("WARNING" in x for x in logs)
    voice("b0", 5, 2000), voice("b1", 30, 2000)
    stage([1.0, 4.6], export=False)                                    # no beats export for this audio build: no take, no clip, nothing to align
    logs.clear()
    assert build() == c and calls == [5, 7, 30, 5, 30] and any("WARNING 2 aligned rows" in x for x in logs)
