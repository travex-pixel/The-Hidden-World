"""Reddit Anime mode: mouth cues, cue track, talking sprite, captions. Self-contained (synthetic audio / tiny synthetic rigs), so
these run without the episode kit; the last test renders real frames only when the potato-001 kit is present locally."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from copycat.reddit_anime import captions as CAP
from copycat.reddit_anime import mouth as M
from copycat.reddit_anime.mouth import CLOSED, HALF, WIDE, CueTrack

SR, FPS = 48000, 30


def tone(dur, amp, f=180.0):
    t = np.arange(int(dur * SR)) / SR
    # voiced-ish: harmonic stack with a syllable-rate envelope
    x = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 6))
    return (amp * x / np.abs(x).max()).astype(np.float32)


def speech_like():
    """0.5 s silence, 1.0 s loud 'speech' with 4 Hz syllables, 0.5 s silence."""
    t = np.arange(int(1.0 * SR)) / SR
    syl = 0.15 + 0.85 * np.abs(np.sin(2 * np.pi * 2.0 * t))
    return np.concatenate([np.zeros(SR // 2, np.float32), tone(1.0, 0.6) * syl.astype(np.float32), np.zeros(SR // 2, np.float32)])


# ------------------------------------------------------------------------------------------- cues from audio

def test_silence_is_closed():
    st = M.cues_from_audio(np.zeros(SR * 2, np.float32), SR, FPS)
    assert len(st) == 60 and set(st) == {CLOSED}


def test_low_noise_floor_is_gated_closed():
    rng = np.random.default_rng(0)
    st = M.cues_from_audio((rng.standard_normal(SR * 2) * 10 ** (-60 / 20)).astype(np.float32), SR, FPS)
    assert set(st) == {CLOSED}


def test_speech_opens_and_quiet_parts_close():
    st = M.cues_from_audio(speech_like(), SR, FPS)
    assert len(st) == 60
    assert set(st[:12]) == {CLOSED}                         # leading silence
    assert set(st[-12:]) == {CLOSED}                        # trailing silence; last frame always closed
    body = st[16:44]
    assert WIDE in body and HALF in st                     # both open states are used
    assert st[-1] == CLOSED


def test_dwell_has_no_single_frame_flicker():
    st = M.cues_from_audio(speech_like(), SR, FPS)
    runs, cur, n = [], st[0], 0
    for s in st:
        if s == cur:
            n += 1
        else:
            runs.append(n)
            cur, n = s, 1
    runs.append(n)
    assert min(runs[1:-1] or [2]) >= 2


def test_cues_are_deterministic():
    x = speech_like()
    assert M.cues_from_audio(x, SR, FPS) == M.cues_from_audio(x.copy(), SR, FPS)


def test_shout_reaches_wide():
    st = M.cues_from_audio(tone(1.0, 0.9), SR, FPS, shout=True)
    assert st.count(WIDE) > len(st) // 2


def test_overrides_apply():
    st = [CLOSED] * 10
    out = M.apply_overrides(st, [{"from": 2, "to": 4, "state": "WIDE"}, {"from": 8, "to": 20, "state": 1}])
    assert out == [0, 0, 2, 2, 2, 0, 0, 0, 1, 1]
    assert st == [CLOSED] * 10                              # input untouched


# ------------------------------------------------------------------------------------------- cue track

TRACK = {"fps": 30, "lines": {
    "a": {"speaker": "boy", "pose": "boy_nervous", "start_frame": 10, "states": "0122210"},
    "b": {"speaker": "dad", "pose": "dad_angry", "start_frame": 30, "states": "02220"},
}}


def test_only_active_speaker_moves():
    c = CueTrack(TRACK)
    for f in range(0, 50):
        moving = [s for s in ("boy", "girl", "dad", "mum") if c.state(s, f) != CLOSED]
        assert len(moving) <= 1
    assert c.state("boy", 13) == WIDE and c.state("dad", 13) == CLOSED and c.state("girl", 13) == CLOSED
    assert c.state("dad", 32) == WIDE and c.state("boy", 32) == CLOSED


def test_missing_cues_fall_back_to_closed():
    assert CueTrack(None).state("boy", 5) == CLOSED
    assert CueTrack({}).state("boy", 5) == CLOSED
    c = CueTrack(TRACK)
    assert c.state("boy", 9) == CLOSED and c.state("boy", 17) == CLOSED       # outside the line
    assert c.state("narrator", 12) == CLOSED                                  # speaker with no cues
    assert c.state("boy", 12, pose="boy_panic") == CLOSED                     # cue belongs to another pose


# ------------------------------------------------------------------------------------------- talking sprite (synthetic rig)

def _fake_rig(tmp: Path):
    """A 40x40 grey 'face' whose three mouth overlays are flat colours, so the chosen state is readable from one pixel."""
    pose = tmp / "generated" / "rig" / "boy_nervous"
    pose.mkdir(parents=True)
    base = np.zeros((40, 40, 4), np.uint8)
    base[..., :3], base[..., 3] = 128, 255
    Image.fromarray(base).save(pose / "base.png")
    for name, col in (("closed", (255, 0, 0)), ("half", (0, 255, 0)), ("wide", (0, 0, 255))):
        ov = np.zeros((40, 40, 4), np.uint8)
        ov[18:22, 18:22, :3], ov[18:22, 18:22, 3] = col, 255
        Image.fromarray(ov).save(pose / f"{name}.png")
    (pose / "rig.json").write_text("{}")
    src = tmp / "boy.png"
    Image.fromarray(base).save(src)
    return SimpleNamespace(gen=tmp / "generated", asset=lambda k: src)


def _mouth_rgb(asset):
    lvl = asset.spr.levels[0]
    return tuple(np.round(lvl[20, 20, :3] / max(lvl[20, 20, 3], 1e-6), 2))


def test_talking_sprite_follows_cues_and_rests_closed(tmp_path):
    from copycat.reddit_anime.render import TalkingSprite
    ep = _fake_rig(tmp_path)
    ts = TalkingSprite(ep, "boy_nervous", "boy", CueTrack(TRACK))
    red, green, blue = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
    assert _mouth_rgb(ts.asset(13)) == blue                     # WIDE on the line
    assert _mouth_rgb(ts.asset(11)) == green                    # HALF
    assert _mouth_rgb(ts.asset(5)) == red                       # off the line -> rest CLOSED
    assert _mouth_rgb(ts.asset(13, talking=False)) == red       # listener / inner monologue never animates
    assert _mouth_rgb(ts.asset(5, rest=WIDE)) == blue           # explicit rest pose (e.g. a frozen gasp)
    assert _mouth_rgb(ts.asset(13, override=CLOSED)) == red     # manual override wins
    other = TalkingSprite(ep, "boy_nervous", "girl", CueTrack(TRACK))
    assert _mouth_rgb(other.asset(13)) == red                   # a non-speaker on the same frame stays closed


# ------------------------------------------------------------------------------------------- captions

def _shot(words, sid="s01"):
    return {"id": sid, "words": [{"w": w, "start": i * 0.3, "end": i * 0.3 + 0.25} for i, w in enumerate(words)]}


def test_caption_pages_max_two_lines_and_accent():
    shot = _shot("He tried to impress his girlfriend’s parents. His opponent? A potato.".split())
    pages = CAP.pages_for(shot, {"caption_accent": {"s01": ["potato"]}})
    assert pages and all(len(p["words"]) <= 6 for p in pages)
    for p in pages:
        assert 1 <= len(CAP.layout(p)) <= 2
    acc = [w["w"] for p in pages for w in p["words"] if w["accent"]]
    assert acc == ["potato."]


def test_caption_export_srt_vtt(tmp_path):
    pages = CAP.pages_for(_shot(["Babe.", "Please", "tell", "me"], "s06"), {"caption_label": {"s06": "inner voice"}})
    CAP.export(pages, tmp_path / "a.srt", tmp_path / "a.vtt")
    srt, vtt = (tmp_path / "a.srt").read_text(), (tmp_path / "a.vtt").read_text()
    assert srt.startswith("1\n00:00:00,") and "-->" in srt and "[inner voice]" in srt
    assert vtt.startswith("WEBVTT") and "00:00:00." in vtt


# ------------------------------------------------------------------------------------------- real kit (local only)

KIT = Path(__file__).resolve().parents[1] / "reddit-anime" / "episodes" / "potato-001"


@pytest.mark.skipif(not (KIT / "generated" / "render_manifest.json").exists(), reason="potato-001 kit not present")
def test_potato_frames_render_and_listeners_stay_closed():
    from copycat.reddit_anime import render as R
    R._init("potato-001", False, 270, 480, True)
    man, A = R._G["man"], R._G["A"]
    for t in (0.0, 4.2, 16.4, 33.3, 35.8, 45.0):
        img = R.render_frame(int(t * 30))
        assert img.shape == (480, 270, 3) and img.mean() > 8          # never a black frame
    assert R.render_frame(0).mean() > 40                              # frame 0 is the lit key art + hook
    S = {s["id"]: s for s in man["shots"]}
    f = int((S["s06"]["audio_start"] + 0.5) * 30)                     # girl talking: boy and dad must be closed
    for pose, spk in (("boy_nervous", "boy"), ("dad_angry", "dad")):
        assert A.cues.state(spk, f) == CLOSED
