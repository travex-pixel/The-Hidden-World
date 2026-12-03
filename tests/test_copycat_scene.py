"""Scene builder (copycat/scene.py) + motion-polish power kinds (copycat/vfx_motion.py)."""
import json

import numpy as np
import pytest
from PIL import Image, ImageDraw

from copycat import scene as S
from copycat import vfx

W, H = 320, 180


@pytest.fixture()
def env(tmp_path, monkeypatch):
    """Private matte cache, projects dir and vault; two synthetic 'frames' (a background and a character on flat colour)."""
    monkeypatch.setattr(S, "MATTE_DIR", tmp_path / "mattes")
    monkeypatch.setattr(S, "PROJECTS", tmp_path / "projects")
    vault = tmp_path / "vault.json"
    vault.write_text(json.dumps({"assets": [{"id": "nr_0001", "path": "x.jpg", "edit": None}]}))
    monkeypatch.setattr(S, "VAULT", vault)
    S._VI.clear()
    S._IMG.clear()
    bg = np.zeros((360, 640, 3), np.uint8)
    bg[..., 0] = np.linspace(40, 200, 640)[None, :].astype(np.uint8)
    bg[..., 1] = np.linspace(60, 160, 360)[:, None].astype(np.uint8)
    bg[..., 2] = 90
    bg[150:170, ::40] = 255                                        # vertical ticks: features to track
    bgp = tmp_path / "bg.png"
    Image.fromarray(bg).save(bgp)
    ch = Image.new("RGB", (400, 400), (40, 200, 60))               # green screen-ish plate
    d = ImageDraw.Draw(ch)
    d.ellipse((140, 60, 260, 360), fill=(240, 120, 30), outline=(10, 10, 10), width=5)
    chp = tmp_path / "char.png"
    ch.save(chp)
    return dict(tmp=tmp_path, bg=str(bgp), ch=str(chp))


POLY = [[[0.33, 0.13], [0.67, 0.13], [0.67, 0.92], [0.33, 0.92]]]


def spec(env, **kw):
    s = {"id": "sc_0001", "name": "t", "bg": {"path": env["bg"], "z": 8},
         "layers": [{"path": env["ch"], "matte": {"method": "poly", "keep": POLY}, "x": 0.5, "y": 0.95, "h": 0.6, "z": 1.0,
                     "shadow": {"k": 0.5}}],
         "light": {"dir": [-1, -0.5], "color": [1, 0.9, 0.8], "k": 0.6},
         "camera": {"move": "pan_lr", "amp": 1.0}}
    s.update(kw)
    return s


def test_matte_cache_is_written_and_reused(env, monkeypatch):
    a = S.get_matte(env["ch"], {"method": "poly", "keep": POLY})
    files = list((env["tmp"] / "mattes").glob("*.png"))
    assert len(files) == 1 and a.shape == (400, 400)
    assert a[200, 200] > 0.99 and a[5, 5] < 0.01

    def boom(*a, **k):
        raise AssertionError("cache miss")
    monkeypatch.setattr(S, "poly_mask", boom)
    b = S.get_matte(env["ch"], {"method": "poly", "keep": POLY})   # same spec -> read back from the PNG
    assert np.abs(a - b).max() < 1 / 255 + 1e-6


def test_grabcut_matte_separates_flat_colours(env, monkeypatch):
    monkeypatch.setattr(S, "isnet_available", lambda: False)
    a = S.get_matte(env["ch"], {"method": "grabcut", "box": [0.2, 0.05, 0.8, 0.98],
                                "keep": [[[0.3, 0.1], [0.7, 0.1], [0.7, 0.95], [0.3, 0.95]]]})
    assert a[210, 200] > 0.9                                       # inside the ellipse
    assert a[60, 130] < 0.1 and a[380, 300] < 0.1                  # the green plate is gone


def test_defringe_replaces_edge_colour_with_foreground():
    rgb = np.zeros((20, 20, 3), np.float32)
    rgb[:, :10] = [1, 0, 0]                                        # foreground red
    rgb[:, 10:] = [0, 1, 0]                                        # background green
    a = np.zeros((20, 20), np.float32)
    a[:, :10] = 1
    a[:, 10] = 0.5                                                 # a soft edge column carrying green
    rgb[:, 10] = [0.5, 0.5, 0]
    out = S.defringe(rgb, a)
    assert out[5, 10, 1] < 0.2 and out[5, 10, 0] > 0.8


def test_spec_round_trip_and_cli_add(env):
    S.main(["add", "film-x", "hero", "--bg", env["bg"], "--note", "n"])
    d = S.load_spec("film-x")
    assert [s["id"] for s in d["scenes"]] == ["sc_0001"]
    s = d["scenes"][0]
    s["layers"] = spec(env)["layers"]
    S.save_spec("film-x", d)
    assert S.find_scene("sc_0001")["layers"][0]["h"] == 0.6
    S.main(["add", "film-x", "second", "--bg", env["bg"]])
    assert [s["id"] for s in S.load_spec("film-x")["scenes"]] == ["sc_0001", "sc_0002"]


def test_render_is_deterministic_and_moves_with_parallax(env):
    sp = spec(env, atmosphere={"rain": {"z": 0.5, "k": 0.4}, "mist": {"z": 3, "k": 0.2}}, grade="rain")
    a = S.Scene(sp, W, H).render_u8(0.3, t=1.0)
    b = S.Scene(sp, W, H).render_u8(0.3, t=1.0)
    assert a.shape == (H, W, 3) and np.array_equal(a, b)
    # parallax: the subject (z 1) travels much further than the background (z 8) over a pan
    sp2 = spec(env)
    sc = S.Scene(sp2, W, H)
    f0, f1 = sc.render(0.0), sc.render(1.0)

    def orange_x(f):
        m = (f[..., 0] > 0.7) & (f[..., 1] < 0.65) & (f[..., 2] < 0.35)
        return np.nonzero(m)[1].mean()

    def tick_x(f):
        row = f[int(H * 160 / 360)] if False else f[int(H * 0.44)]
        return np.nonzero(row.sum(-1) > 2.6)[0]
    sub = abs(orange_x(f1) - orange_x(f0))
    cam = sc.camera
    bg_move = abs(cam.matrix(cam.at(1.0), 8)[0, 2] - cam.matrix(cam.at(0.0), 8)[0, 2])
    assert sub > 3 * bg_move > 0


def test_crowd_and_fractal_camera(env):
    sp = spec(env, layers=[{"type": "crowd", "sources": [{"path": env["ch"], "matte": {"method": "poly", "keep": POLY}}],
                            "count": 60, "horizon": 0.4, "near_y": 1.0, "near_h": 0.3, "depth": [1, 10], "carpet": 6, "seed": 3,
                            "hero": {"x": 0.5, "y": 0.95, "h": 0.35}}],
              camera={"move": "fractal", "z0": 6, "target": [0.5, 0.75]})
    sc = S.Scene(sp, W, H)
    crowd = sc.layers[-1] if isinstance(sc.layers[-1], S.CrowdLayer) else [L for L in sc.layers if isinstance(L, S.CrowdLayer)][0]
    assert any(it.get("hero") for it in crowd.items) and len(crowd.items) > 10
    hs = sorted(it["h"] for it in crowd.items if not it.get("hero"))
    assert hs[0] < hs[-1] / 3                                      # scale by distance
    near, far = sc.render_u8(0.0), sc.render_u8(1.0)
    assert not np.array_equal(near, far)
    assert sc.camera.at(0.0)["Z"] == pytest.approx(6.0) and sc.camera.at(1.0)["Z"] == pytest.approx(1.0)


def test_write_vault_is_additive(env):
    img = np.zeros((H, W, 3), np.uint8)
    e = S.vault_entry(dict(spec(env), _film="film-x", subjects=["naruto"]), img)
    assert e["edit"] == "scene_composite" and "[edit: composite of real frames" in e["caption"]
    S.write_vault([e])
    v = json.loads(S.VAULT.read_text())["assets"]
    assert [a["id"] for a in v] == ["nr_0001", "sc_0001"] and v[0] == {"id": "nr_0001", "path": "x.jpg", "edit": None}
    with pytest.raises(RuntimeError):
        S.write_vault([dict(e, id="nr_0001")])                     # never touches a non-scene entry


def test_compositor_hook_is_opt_in(env, monkeypatch):
    from copycat import compositor as C
    vig = C.make_vignette(W, H)
    still = {"id": "s001", "type": "still", "asset_id": "nr_0001", "_abs_path": env["bg"], "camera": "slow_push_in"}
    assert isinstance(C.make_scene(still, W, H, 30, vig), C.StillScene)
    monkeypatch.setattr(S, "find_scene", lambda sid: spec(env))
    sh = {"id": "s002", "type": "still", "asset_id": "sc_0001", "_abs_path": env["bg"], "camera": "slow_push_in"}
    sc = C.make_scene(sh, W, H, 30, vig)
    assert isinstance(sc, S.SceneShot)
    a, b = sc.frame(0, 30), sc.frame(29, 30)
    assert a.shape == (H, W, 3) and a.dtype == np.uint8 and not np.array_equal(a, b)
    # camera "parallax" on an ordinary still: automatic matte (patched: no model in tests)
    monkeypatch.setattr(S, "get_matte", lambda ref, spec=None, cache=True: S.poly_mask(S.load_rgb(ref).shape, POLY))
    px = C.make_scene(dict(still, _abs_path=env["ch"], camera="parallax"), W, H, 30, vig)
    assert isinstance(px, S.SceneShot)
    assert not np.array_equal(px.frame(0, 30), px.frame(29, 30))


def test_motion_power_kinds_are_registered_and_deterministic():
    for k in ("shake", "speed_burst", "chroma", "ray_sweep"):
        assert k in vfx.POWER_KINDS
    fr = (np.random.default_rng(0).random((H, W, 3)) * 255).astype(np.uint8)
    specs = [{"kind": "shake", "t": 0}, {"kind": "speed_burst", "t": 0}, {"kind": "chroma", "t": 0}, {"kind": "ray_sweep", "t": 0}]
    a = vfx.Power(specs, "s1", W, H, 30).apply(fr.copy(), 3, 30)
    b = vfx.Power(specs, "s1", W, H, 30).apply(fr.copy(), 3, 30)
    assert np.array_equal(a, b) and not np.array_equal(a, fr)
    late = vfx.Power([{"kind": "chroma", "t": 0, "dur": 0.2}], "s1", W, H, 30).apply(fr.copy(), 25, 30)
    assert np.array_equal(late, fr)                                # outside its window: untouched
    assert not vfx.Power(None, "s1", W, H, 30)                     # nothing asked, nothing applied
