"""Fish Audio client: the parts that need no network. The key comes from the environment only and never leaves it."""
import inspect, os, unittest
from unittest import mock
from pipeline import tts_fish


class FishClient(unittest.TestCase):
    def test_cost_is_per_utf8_byte(self):
        self.assertAlmostEqual(tts_fish.cost_usd("a" * 1000, "s2.1-pro"), 0.015)
        self.assertGreater(tts_fish.cost_usd("€" * 10, "s2.1-pro"), tts_fish.cost_usd("e" * 10, "s2.1-pro"))   # bytes, not characters
        self.assertEqual(tts_fish.cost_usd("a" * 1000, tts_fish.FREE_MODEL), 0.0)

    def test_pace_limits_are_the_measured_ones(self):
        self.assertEqual((tts_fish.PACE_MIN, tts_fish.PACE_MAX), (0.94, 1.08))

    def test_key_comes_from_the_environment_only(self):
        with mock.patch.dict(os.environ, {tts_fish.KEY_ENV: "k-test"}):
            self.assertEqual(tts_fish._headers("s2.1-pro")["Authorization"], "Bearer k-test")
        with mock.patch.dict(os.environ, {}, clear=True):
            h = tts_fish._headers()
            self.assertNotIn("model", h); self.assertTrue(h["Authorization"].startswith("Bearer "))

    def test_nothing_prints_or_writes_the_key(self):
        src = inspect.getsource(tts_fish)
        self.assertNotIn("print(", src)
        self.assertEqual(src.count("os.environ.get(KEY_ENV"), 1)   # read once, in _headers, and only sent as a header

    def test_synth_uses_the_cache_without_a_request(self):
        import hashlib, io, json, tempfile, wave
        from pathlib import Path
        import numpy as np
        with tempfile.TemporaryDirectory() as d, mock.patch.object(tts_fish, "CACHE", Path(d)), \
                mock.patch.object(tts_fish, "_call", side_effect=AssertionError("network used")):
            sent = "[excited] Hello."
            h = hashlib.sha1(f"fish|{tts_fish.DEFAULT_MODEL}|v1|1.0|{tts_fish.SR}|{json.dumps(tts_fish.SAMPLING, sort_keys=True)}|{sent}".encode()).hexdigest()[:16]
            buf = io.BytesIO()
            with wave.open(buf, "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(tts_fish.SR); w.writeframes((np.zeros(441, np.int16)).tobytes())
            (Path(d) / f"fish_{h}.wav").write_bytes(buf.getvalue())
            (Path(d) / f"fish_{h}.words.json").write_text(json.dumps([{"text": "excited", "start": 0.0, "end": 0.0}, {"text": "Hello", "start": 0.0, "end": 0.01}]))
            x, sr, words = tts_fish.synth("Hello.", "v1", cue="excited")
            self.assertEqual((len(x), sr, [w["text"] for w in words]), (441, tts_fish.SR, ["Hello"]))   # the cue never reaches the captions


if __name__ == "__main__":
    unittest.main()


class FishNarrator(unittest.TestCase):
    """The provider in pipeline/narrate.py: voice, pace limits, word timings repaired against the audio, the hook take."""

    def test_default_voice_is_alex_with_the_excited_cue_on_the_free_model(self):
        from pipeline import narrate
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("FISH_VOICE_ID", None)
            c = narrate.fish_config({"provider": "kokoro", "kokoro_voice": "am_fenrir"})   # a Kokoro profile built with --tts fish
        self.assertEqual((c["voice_id"], c["cue"], c["pace"]), (narrate.FISH_ALEX, "excited", 1.08))
        self.assertTrue(c["model"].endswith("-free") or os.environ.get("FISH_MODEL"))
        self.assertEqual(narrate.fish_config({"fish_cue": "", "fish_voice_id": "v9", "fish_pace": 1.0})["cue"], "")

    def test_pace_never_leaves_the_measured_range(self):
        from pipeline import narrate
        self.assertEqual(narrate.fish_pace(1.02, 1.08), 1.08)    # a brisk tone cannot push past 1.08 (pitch flattens at 1.12)
        self.assertEqual(narrate.fish_pace(0.80, 1.08), 0.94)
        self.assertEqual(narrate.fish_pace(0.94, 1.08), 1.015)

    def test_alignment_repair_keeps_ends_and_fixes_late_and_collapsed_starts(self):
        from pipeline import narrate
        raw = [{"text": "A", "start": 0.56, "end": 0.72}, {"text": "smuggler", "start": 0.72, "end": 0.72},
               {"text": "carried", "start": 0.72, "end": 1.04}, {"text": "cocaine", "start": 1.04, "end": 1.6}]
        out, collapsed = narrate.repair_fish_alignment(raw, onset=0.11, dur=1.7)
        self.assertEqual(out[0]["start"], 0.11)                               # the first word starts where the voice does
        self.assertGreater(out[1]["end"] - out[1]["start"], 0.3)              # "smuggler" is no longer zero-length
        self.assertEqual([w["end"] for w in out[1:]], [0.72, 1.04, 1.6])      # measured ends are kept
        self.assertTrue(all(a["end"] <= b["start"] + 1e-6 for a, b in zip(out, out[1:])))
        self.assertEqual(collapsed, 0.5)
        self.assertEqual(narrate.repair_fish_alignment([], 0.0, 1.0), ([], 1.0))

    def test_words_map_one_to_one_and_apostrophes_are_one_token(self):
        from pipeline import narrate
        al = [{"text": t, "start": i * 0.3, "end": i * 0.3 + 0.3} for i, t in enumerate(["beneath", "a", "boat's", "tarp"])]
        words, exact = narrate.map_words_fish("beneath a boat's tarp.", "beneath a boat's tarp.", al)
        self.assertTrue(exact); self.assertEqual([w["w"] for w in words], ["beneath", "a", "boat's", "tarp."])
        _, exact2 = narrate.map_words_fish("125 mph today", "125 mph today", al)   # counts disagree: the caller estimates from audio
        self.assertFalse(exact2)

    def test_best_take_is_the_one_that_survives_masking_and_is_remembered(self):
        import tempfile
        from pathlib import Path
        import numpy as np
        from pipeline import narrate, kokoro
        calls = []

        def fake_synth(text, vid, pace, model, cue, take=0):
            calls.append(take); return np.full(4410, 0.1 * (take + 1), np.float32), 44100, []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(tts_fish, "CACHE", Path(d)), mock.patch.object(tts_fish, "synth", fake_synth), \
                mock.patch.object(kokoro, "process", lambda x, sr, v="": x), mock.patch.object(kokoro, "trim", lambda x, sr: x):
            cfg = {"voice_id": "v", "cue": "excited", "pace": 1.08, "model": "m"}
            hear = lambda x, sr: 0.0 if abs(float(np.sqrt(np.mean(x ** 2)))) > 0.3 else 0.5   # only the loudest fake take survives
            best = narrate.fish_best_take("A hook.", cfg, 1.08, hear=hear)
            self.assertEqual(best, 2); self.assertEqual(sorted(set(calls)), [0, 1, 2])
            calls.clear()
            self.assertEqual(narrate.fish_best_take("A hook.", cfg, 1.08, hear=hear), 2); self.assertEqual(calls, [])   # remembered: no new requests
