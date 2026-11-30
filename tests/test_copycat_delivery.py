"""Energy/delivery layer (Naruto only). No synthesis, no network."""
import json
import unittest
from pathlib import Path

from copycat import audio_drama as AD, audio_profile as AP, delivery as DL, fish_audio as FA, voicecast as VC
from copycat.pronunciation import build_spoken

ROOT = Path(__file__).resolve().parent.parent
CAST = json.loads((ROOT / "config" / "naruto-cast.json").read_text())["cast"]
PINNED = {"NARRATOR": "1d52151a55eb4878a997bd06e816b5f6", "NARUTO": "c658e20af0364df6b73bdcef998b6a8b", "CLONE": "c658e20af0364df6b73bdcef998b6a8b",
          "KAKASHI": "6fb91544d42b4d57a5b408c398459237", "HIRUZEN": "9b81059ed90444c2b747433f38b78e69", "IRUKA": "a7c4015df2164ef58c1e2d09841fd9b3",
          "SASUKE": "e5feefedc15f416caca37523c949e6c5", "SAKURA": "1c8f6398d0314aad9e568ed188d67db6", "KURAMA": "70f2d129460b445d8ec5abb8d906e640",
          "MIZUKI": "447a128641e5439f9cde00dcb834218d"}


class Locked(unittest.TestCase):
    def test_voices_stay_pinned(self):
        for r, vid in PINNED.items():
            self.assertEqual(CAST[r]["_id"], vid)
            self.assertTrue(CAST[r]["pinned"])

    def test_energy_settings_present(self):
        for r in PINNED:
            e = CAST[r]
            self.assertTrue(0.9 <= e["speed"] <= 1.1 and 0.6 <= e["temperature"] <= 1.0, r)
            self.assertIn("delivery", e)
        self.assertEqual(CAST["CLONE"]["speed"], CAST["NARUTO"]["speed"])
        self.assertNotIn("aecho", CAST["KURAMA"]["post_fx"])          # no growl/echo chain on Kurama
        # the delivery layer is switched OFF for Naruto: the owner preferred the plain booth delivery
        self.assertFalse(AP.profile_for("naruto")["delivery"])
        self.assertFalse(AP.profile_for("black-clover")["delivery"])


class Builder(unittest.TestCase):
    def test_black_clover_prompt_unchanged(self):
        b = {"text": "Hello there.", "direction": "[quiet, intense]"}
        self.assertEqual(build_spoken(b, "black-clover"), "[quiet, intense] Hello there.")
        self.assertEqual(FA.cache_key("m", "r", "t", 1.0, 0.7), FA.cache_key("m", "r", "t", 1.0, 0.7, None))
        self.assertNotEqual(FA.cache_key("m", "r", "t", 1.0, 0.7), FA.cache_key("m", "r", "t", 1.0, 0.7, {"top_p": 0.85}))

    def test_request_body_defaults_unchanged(self):
        c = FA.FishClient.__new__(FA.FishClient)
        b = FA.FishClient.body(c, "x", "r", 1.0, 0.7)
        self.assertEqual((b["top_p"], b["repetition_penalty"], b["prosody"]), (0.7, 1.2, {"speed": 1.0, "volume": 0}))
        b2 = FA.FishClient.body(c, "x", "r", 1.0, 0.7, {"top_p": 0.85, "volume": 3})
        self.assertEqual((b2["top_p"], b2["prosody"]["volume"]), (0.85, 3))

    def test_default_cue_only_when_safe_and_no_direction(self):
        nar, sas = CAST["NARRATOR"], CAST["SASUKE"]
        self.assertEqual(DL.build_spoken({"text": "x"}, nar, "Go."), "[excited] Go.")
        self.assertEqual(DL.build_spoken({"text": "x"}, sas, "Go."), "Go.")            # no proven default for Sasuke
        self.assertEqual(DL.build_spoken({"text": "x", "direction": "[hushed]"}, nar, "Go."), "[hushed] Go.")
        self.assertEqual(DL.build_spoken({"text": "x", "direction": "[flat, deadpan]"}, nar, "Go."), "[excited] Go.")
        self.assertEqual(DL.build_spoken({"text": "x", "direction": "[flat, deadpan]"}, sas, "Go."), "[flat, deadpan] Go.")

    def test_inline_cue(self):
        s = DL.build_spoken({"text": "x", "direction": "[excited]", "direction2": "[shouting]"}, CAST["NARUTO"], "I did it! I really did it!")
        self.assertEqual(s, "[excited] I did it! [shouting] I really did it!")

    def test_long_direction_is_capped(self):
        d = "one two three four five six seven eight nine"
        self.assertEqual(len(DL.clean_cue(d).split()), DL.MAX_CUE_WORDS)

    def test_dynamics_clamped_and_scaled(self):
        e = CAST["NARUTO"]
        self.assertEqual(DL.dynamics_db({"text": "x"}, e, 0.0), 0.0)
        self.assertLessEqual(DL.dynamics_db({"text": "STOP!"}, e, 2.5), DL.ENERGY_DB_MAX)
        self.assertGreater(DL.dynamics_db({"text": "STOP!"}, e, 2.0), 2.0)
        self.assertLess(DL.dynamics_db({"text": "hush"}, e, -2.0), -2.0)
        self.assertEqual(DL.dynamics_db({"text": "STOP!"}, {}, 2.0), 2.0)               # no delivery block: untouched

    def test_read_aloud_guard(self):
        self.assertFalse(DL.cue_read_aloud_suspect(6.2, 6.0, "excited"))
        self.assertTrue(DL.cue_read_aloud_suspect(8.9, 6.0, "excited and shouting at the top of his lungs"))

    def test_synth_fish_black_clover_path_has_no_delivery(self):
        self.assertFalse(DL.enabled(AP.profile_for("black-clover")))
        self.assertFalse(DL.enabled(None))
        self.assertIsNone(DL.sampling_extra({"speed": 1.0}))


if __name__ == "__main__":
    unittest.main()
