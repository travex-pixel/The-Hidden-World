"""The fast per-frame paths of the scene stage against the plain reference maths they replace: every one must give the
same bytes.  Synthetic frames, no vault needed."""
import math

import cv2
import numpy as np
import pytest
from PIL import Image

from copycat import scene as S
from copycat import vfx, vfx_motion
from copycat.cards import CardScene
from copycat.duo import DuoScene

FPS = 30
SIZES = ((320, 180), (486, 270))


def picture(W, H, seed=0):
    rng = np.random.default_rng(seed)
    base = cv2.resize(rng.integers(0, 256, (H // 12 + 2, W // 12 + 2, 3), dtype=np.uint8), (W, H), interpolation=cv2.INTER_CUBIC)
    fr = np.clip(base.astype(np.int16) + rng.integers(-30, 31, (H, W, 3)), 0, 255).astype(np.uint8)
    fr[: H // 9, : W // 7] = 255
    fr[-H // 9:, -W // 7:] = 0
    return fr


def test_screen_and_add_kernels_match_their_expressions():
    rng = np.random.default_rng(1)
    for W, H in SIZES:
        fr = picture(W, H)
        gl = (rng.random((H, W), dtype=np.float32) * 1.4 - 0.2).astype(np.float32)
        gl[: H // 3] *= 0.001                                     # rows the screen leaves alone
        mask = vfx.safe_mask(W, H)
        for col in ((255, 180, 60), (300, -40, 0), (0.4, 0.2, 0.1)):
            col = np.array(col, np.float32)
            for muls in ((), (0.8,), (1.7, 0.55)):
                g = gl
                for m in muls:
                    g = g * m
                ref = np.clip(vfx._screen(fr.astype(np.float32), (g * mask)[..., None] * col), 0, 255).astype(np.uint8)
                out = fr.copy()
                vfx._screen_mono(out, gl, col, muls, mask)
                assert np.array_equal(out, ref)
                lo = np.full(H, W // 5)
                hi = np.full(H, W - W // 7)
                lo[::7], hi[::7] = 3, 3                              # empty rows
                gl2 = np.zeros_like(gl)                              # spans are a promise: no glow outside them
                for y in range(H):
                    gl2[y, lo[y]:hi[y]] = gl[y, lo[y]:hi[y]]
                g = gl2
                for m in muls:
                    g = g * m
                ref2 = np.clip(vfx._screen(fr.astype(np.float32), (g * mask)[..., None] * col), 0, 255).astype(np.uint8)
                out = fr.copy()
                vfx._screen_mono(out, gl2, col, muls, mask, (lo, hi))
                assert np.array_equal(out, ref2)
        layer = picture(W, H, 5)
        for s in (0.0, 0.31, 0.78, 2.5):
            ref = np.clip(fr.astype(np.float32) + layer.astype(np.float32) * s * mask[..., None], 0, 255).astype(np.uint8)
            assert np.array_equal(vfx._add_scaled(fr.copy(), layer, s, mask), ref)


def test_screen_identity_threshold_holds_for_every_base_value():
    b = np.arange(256, dtype=np.uint8).reshape(1, 256, 1).repeat(3, 2)
    for g in np.linspace(0, vfx._SCREEN_ID, 257, dtype=np.float32)[:-1]:
        out = np.clip(vfx._screen(b.astype(np.float32), np.full((1, 256, 3), g, np.float32)), 0, 255).astype(np.uint8)
        assert np.array_equal(out, b)


SPECS = [
    {"kind": "surge", "tone": "gold", "t": 0.1, "ramp": 0.3, "glow": 0.5}, {"kind": "surge", "src_at": [0.3, 0.6], "glow": 1.0, "k": 3.0},
    {"kind": "surge", "glow": 0}, {"kind": "impact", "t": 0.0}, {"kind": "impact", "t": 0.1, "k": 1.4, "flash": 2, "hue": "white"},
    {"kind": "memory", "times": [0.0, 0.6]}, {"kind": "memory", "t": 0.2, "len": 0.4, "echoes": 6, "spread": 80, "tint": False, "k": 1.5},
    {"kind": "speed_burst", "t": 0.0}, {"kind": "speed_burst", "t": 0.2, "dur": 0.6, "count": 60, "color": [255, 200, 120]},
    {"kind": "ray_sweep", "t": 0.0, "k": 0.55}, {"kind": "ray_sweep", "src_at": [0.2, 0.1], "color": [120, 200, 255], "k": 1.0},
    {"kind": "ray_sweep", "t": 0.1, "dur": 0.8, "from": -170, "to": 200, "width": 20, "rays": 9, "k": 2.5},
    [{"kind": "ray_sweep", "t": 0.0}, {"kind": "surge"}, {"kind": "memory", "times": [0.5]}],
    [{"kind": "speed_burst", "t": 0.0}, {"kind": "impact", "t": 0.3}],
]


def _np_map(W, H, i, n):
    z = np.float64(1.0 + 0.08 * i / n)
    return lambda sx, sy: (z * sx * W + np.float64(3.5), z * sy * H - np.float64(1.25))


@pytest.mark.parametrize("si", range(len(SPECS)))
def test_power_fast_paths_match_the_reference_paths(si, monkeypatch):
    """With _plain_u8 forced off every strip kernel takes its reference expression (_apply_ref / the docstring formula)."""
    spec, n = SPECS[si], 36
    for W, H in SIZES:
        pic = picture(W, H, si)
        uses_map = any("src_at" in x for x in (spec if isinstance(spec, list) else [spec]))
        for mk in ((lambda i: None), (lambda i: _np_map(W, H, i, n))) if uses_map else ((lambda i: None),):
            fast = vfx.Power(spec, "sX", W, H, FPS, (0.52, 0.41))
            outs = [fast.apply(pic.copy(), i, n, mk(i)) for i in range(n)]
            late = vfx.Power(spec, "sX", W, H, FPS, (0.52, 0.41)).apply(pic.copy(), n - 5, n, mk(n - 5))
            assert np.array_equal(late, outs[n - 5])               # pure in the frame index
            with monkeypatch.context() as mp:
                mp.setattr(vfx, "_plain_u8", lambda fr: False)
                mp.setattr(vfx_motion, "_plain_u8", lambda fr: False)
                ref = vfx.Power(spec, "sX", W, H, FPS, (0.52, 0.41))
                for i in range(n):
                    assert np.array_equal(ref.apply(pic.copy(), i, n, mk(i)), outs[i]), (spec, W, i)


def test_ray_sweep_matches_the_plain_formula():
    for W, H in SIZES:
        pic = picture(W, H, 2)
        for spec in ({"kind": "ray_sweep", "t": 0.0, "dur": 1.0, "k": 0.9}, {"kind": "ray_sweep", "from": -170, "to": 200, "rays": 7, "k": 2.0}):
            fx, n = vfx.Power(spec, "sX", W, H, FPS, (0.52, 0.41)), 30
            rs = fx.fx[0]
            assert isinstance(rs, vfx_motion.RaySweep)
            for i in range(n):
                out = fx.apply(pic.copy(), i, n, None)
                tt = i / FPS - rs.t0
                if tt < 0 or tt > rs.dur_:
                    assert np.array_equal(out, pic)
                    continue
                p = tt / rs.dur_
                env = math.sin(math.pi * p) ** 0.8 * rs.k
                cx, cy = rs.centre(None)
                ang, radial = rs._fields(cx, cy)
                base = rs.a0 + (rs.a1 - rs.a0) * (p * p * (3 - 2 * p))
                f = np.zeros_like(ang)
                for o, am in zip(rs.offs, rs.amps):
                    d = (ang - (base + o) + 180) % 360 - 180
                    f += am * np.exp(-(d / (rs.wid * 0.5)) ** 2)
                f *= radial
                f = cv2.resize(np.clip(f, 0, 1.2), (W, H), interpolation=cv2.INTER_CUBIC)
                g = (f * env * 0.55 * vfx.safe_mask(W, H))[..., None] * rs.col
                ref = np.clip(vfx._screen(pic.astype(np.float32), g), 0, 255).astype(np.uint8)
                assert np.array_equal(out, ref), (W, i)


def test_flash_forward_matches_reference():
    spans = [[0.2, 0.9], [1.2, 1.4]]
    for W, H in SIZES:
        pic = picture(W, H, 3)
        hit = 0
        for i in range(50):
            t = i / FPS
            out = vfx.flash_forward(pic.copy(), t, spans)
            k, skip = vfx.flash_forward_k(t, spans)
            hit += not np.array_equal(out, pic)
            if k > 0.002 or skip > 0.002:
                assert np.array_equal(out, vfx._flash_forward_ref(pic.copy(), t, k, skip))
            else:
                assert np.array_equal(out, pic)
        assert hit > 10


def test_duo_frame_matches_reference(tmp_path):
    paths = []
    for j in range(3):
        p = tmp_path / f"{j}.png"
        Image.fromarray(picture(500 + 60 * j, 300 + 20 * j, j)).save(p)
        paths.append(str(p))
    for W, H in SIZES:
        vig = np.random.default_rng(1).integers(150, 256, (H, W, 3), dtype=np.uint8)
        for variant, npan, big, tilt, speakers in (("side", 2, 0, -3.0, [dict(t0=0, t1=0.5, panel=0), dict(t0=0.6, t1=1.0, panel=1)]),
                                                   ("diag", 2, 1, -3.0, [dict(t0=0.2, t1=0.9, panel=1)]),
                                                   ("inset", 2, 0, 4.5, [dict(t0=0, t1=0.6, panel=1)]),
                                                   ("trio", 3, 0, -3.0, [dict(t0=0, t1=0.3, panel=2), dict(t0=0.4, t1=1.0, panel=0)])):
            panels = [dict(asset_id=str(j), _abs_path=paths[j], crop=dict(x=.45 + .05 * j, y=.5, zoom=1.0 + 0.3 * j),
                           speaker=("IRUKA", "NARUTO", "X")[j]) for j in range(npan)]
            shot = dict(id=f"d{variant}", start=0, end=1.0, type="duo", panels=panels,
                        duo=dict(variant=variant, big=big, react=0.3, tilt=tilt, speakers=speakers), power=None)
            sc = DuoScene(shot, W, H, FPS, vig, {"IRUKA": (217, 180, 138), "NARUTO": (255, 140, 30)})
            n = 30
            for i in list(range(0, n, 2)) + [n - 1, 5]:
                assert np.array_equal(sc.frame(i, n), sc._frame_ref(i, n)), (W, variant, i)


def test_card_frame_matches_reference():
    for W, H in SIZES:
        for ci, card in enumerate(({"numeral": "IV", "title": "The Thousand Year Shadow of the Leaf"}, {"title": "Dawn"}, {"numeral": "I", "title": ""})):
            a = CardScene({"id": f"c{ci}", "card": card}, W, H, 24)
            b = CardScene({"id": f"c{ci}", "card": card}, W, H, 24)
            n = 60
            for i in list(range(0, n, 3)) + [n - 1, 4]:
                assert np.array_equal(a.frame(i, n), b._frame_ref(i, n)), (W, ci, i)


def test_camera_matrices_match_matrix():
    cam = S.Camera({"move": "fractal", "z0": 6, "target": [0.5, 0.75]}, 320, 180)
    zs = np.array([0.4, 1.0, 2.5, 7.0, 40.0])
    for p in (0.0, 0.37, 1.0):
        c = cam.at(p)
        Ms = cam.matrices(c, zs)
        for z, M in zip(zs, Ms):
            assert np.array_equal(M, cam.matrix(c, float(z)))


def test_crowd_scene_matches_reference_draw(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "MATTE_DIR", tmp_path / "mattes")
    S._VI.clear()
    S._IMG.clear()
    W, H = 320, 180
    bg = picture(640, 360, 7)
    Image.fromarray(bg).save(tmp_path / "bg.png")
    ch = picture(400, 400, 8)
    Image.fromarray(ch).save(tmp_path / "ch.png")
    poly = [[[0.33, 0.13], [0.67, 0.13], [0.67, 0.92], [0.33, 0.92]]]
    for grade in (None, "night", "rain"):
        sp = {"id": "sc_0001", "name": "t", "bg": {"path": str(tmp_path / "bg.png"), "z": 8},
              "layers": [{"type": "crowd", "sources": [{"path": str(tmp_path / "ch.png"), "matte": {"method": "poly", "keep": poly}}],
                          "count": 90, "horizon": 0.4, "near_y": 1.0, "near_h": 0.3, "depth": [1, 10], "carpet": 6, "seed": 3,
                          "hero": {"x": 0.5, "y": 0.95, "h": 0.35}}],
              "light": {"dir": [-1, -0.5], "color": [1, 0.9, 0.8], "k": 0.6},
              "camera": {"move": "fractal", "z0": 6, "target": [0.5, 0.75]}}
        if grade:
            sp["grade"] = grade
        sc = S.Scene(sp, W, H)
        fast = [sc.render_u8(p, t=p * 2) for p in (0.0, 0.3, 0.71, 1.0, 0.3)]
        assert np.array_equal(fast[1], fast[4])
        monkeypatch.setenv("COPYCAT_CROWD_REFERENCE", "1")
        ref = [S.Scene(sp, W, H).render_u8(p, t=p * 2) for p in (0.0, 0.3, 0.71, 1.0)]
        monkeypatch.delenv("COPYCAT_CROWD_REFERENCE")
        for a, b in zip(fast, ref):
            assert np.array_equal(a, b), grade
