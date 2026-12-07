"""Episode kit loader: reddit-anime/episodes/<id>/ (immutable kit) + production.json (direction) + generated/ (derived)."""
from __future__ import annotations

import hashlib
import json
from functools import cached_property
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EPISODES = ROOT / "reddit-anime" / "episodes"
SR = 48000
W, H, FPS = 1080, 1920, 30
SPEAKERS = ("narrator", "boy", "girl", "dad", "mum")


class Episode:
    def __init__(self, eid: str):
        self.id = eid
        self.root = EPISODES / eid
        if not (self.root / "episode.json").exists():
            have = sorted(p.name for p in EPISODES.iterdir()) if EPISODES.exists() else []
            raise SystemExit(f"no Reddit Anime episode {eid!r} under {EPISODES} (have {have})")
        self.gen = self.root / "generated"
        self.build = ROOT / "build" / "reddit-anime" / eid
        self.out = ROOT / "out"
        self.production_path = self.root / "production.json"

    @cached_property
    def data(self) -> dict:
        return json.loads((self.root / "episode.json").read_text())

    @property
    def production(self) -> dict:
        return json.loads(self.production_path.read_text())

    @property
    def shots(self) -> list[dict]:
        return self.data["shots"]

    def asset(self, key: str) -> Path:
        return self.root / self.data["assets"][key]

    def kit_hashes(self) -> dict:
        files = sorted([*self.root.glob("assets/*.png"), self.root / "episode.json", self.root / "SCRIPT.md",
                        self.root / "rig" / "mouth_calibration.json"])
        return {str(f.relative_to(self.root)): hashlib.sha256(f.read_bytes()).hexdigest() for f in files if f.exists()}
