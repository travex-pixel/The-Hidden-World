"""Fish Audio client: the parts that need no network. The key comes from the environment only and never leaves it."""
import inspect, os, unittest
from unittest import mock
from pipeline import tts_fish


class FishClient(unittest.TestCase):
    def test_cost_is_per_utf8_byte(self):
        self.assertAlmostEqual(tts_fish.cost_usd("a" * 1000), 0.015)
        self.assertGreater(tts_fish.cost_usd("€" * 10), tts_fish.cost_usd("e" * 10))   # bytes, not characters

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
            h = hashlib.sha1(f"fish|{tts_fish.DEFAULT_MODEL}|v1|1.0|{tts_fish.SR}|Hello.".encode()).hexdigest()[:16]
            buf = io.BytesIO()
            with wave.open(buf, "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(tts_fish.SR); w.writeframes((np.zeros(441, np.int16)).tobytes())
            (Path(d) / f"fish_{h}.wav").write_bytes(buf.getvalue())
            (Path(d) / f"fish_{h}.words.json").write_text(json.dumps([{"text": "Hello", "start": 0.0, "end": 0.01}]))
            x, sr, words = tts_fish.synth("Hello.", "v1")
            self.assertEqual((len(x), sr, words[0]["text"]), (441, tts_fish.SR, "Hello"))


if __name__ == "__main__":
    unittest.main()
