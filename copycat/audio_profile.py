"""Per-franchise audio settings (pace, pauses, loudness, music palette, pronunciation).

The Black Clover profile reproduces the original constants exactly; the Naruto series runs tighter (~160 wpm).
Pick with `profile_for(franchise_id)`; unknown ids fall back to Black Clover.
"""
from __future__ import annotations
import copy

BLACK_CLOVER = {
    "id": "black-clover",
    "pause_classes": {"banter": (160, 220), "turn": (260, 340), "reveal": (550, 750)},
    "pause_min_ms": 150, "pause_max_ms": 700, "pause_default_ms": 240,
    "card_gap_s": None,          # None = use the script's card_seconds as written
    "lead_in_s": 0.35, "tail_s": 2.5,
    "music_below_speech_db": -18.5,
    "loud_i": -14.0, "loud_tp": -1.0, "loud_lra": 9.0,
    "edge_keep_s": 0.030, "silence_long_ms": 650.0, "silence_to_ms": 480.0,
    "overlap_pairs": (), "overlap_ms": 0,
    "stamp_sfx": False, "stamp_offset_s": 0.25,
    "role_fallback": {},
    "pronunciation": "black-clover",
    "delivery": False,           # Naruto-only cue/temperature/loudness layer (copycat/delivery.py)
    "counter_pause_ms": 0,       # >0: minimum pause after a beat carrying a "counter" (YEARS TRAINED odometer)
    "counter_big_pause_ms": 0,   # same, for the 1,000-year roll
    "join_safe": False,          # True: segment masters are concatenated (clean start, music/ambience faded over the tail)
    "music_fade_in_s": 1.2,
    "end_fade_s": 2.4,
}

NARUTO = {
    **BLACK_CLOVER,
    "id": "naruto",
    # tightened 2026-11-30 (join-safe pass): only turn pauses, reveal pauses and the card gap; banter and voices untouched
    "pause_classes": {"banter": (110, 150), "turn": (160, 210), "reveal": (400, 520)},
    "pause_min_ms": 100, "pause_max_ms": 650, "pause_default_ms": 170,
    "card_gap_s": 2.1,
    "lead_in_s": 0.2, "tail_s": 0.9,      # segments are joined: last line + 0.9 s, music/ambience faded over the last 0.65 s
    "counter_pause_ms": 900, "counter_big_pause_ms": 1500,
    "join_safe": True, "music_fade_in_s": 0.12, "end_fade_s": 0.65,
    "music_below_speech_db": -19.0,       # measured ~-17 dB under speech after the bus compressor
    "loud_tp": -1.5,
    "edge_keep_s": 0.012, "silence_long_ms": 420.0, "silence_to_ms": 300.0,
    "overlap_pairs": (("CLONE", "CLONE"),), "overlap_ms": 70,
    "stamp_sfx": True, "stamp_offset_s": 0.25,
    "role_fallback": {"CLONE": "NARUTO"},
    "pronunciation": "naruto",
    "delivery": False,          # off: the owner preferred the plain booth delivery (2026-11-30)
}

PROFILES = {"black-clover": BLACK_CLOVER, "naruto": NARUTO}


def profile_for(franchise_id: str | None) -> dict:
    return copy.deepcopy(PROFILES.get(franchise_id or "black-clover", BLACK_CLOVER))
