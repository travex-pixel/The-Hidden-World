"""The project's timebase switch (CONTRACT section 34) in a module of its own.

The audio engine reads it to decide whether to snap beats and cards to picture frames.  It used to import it from the
mapper, which pulled the mapper and, through it, the whole renderer into the audio stage's code fingerprint
(``pipeline._mod_code("audio_drama.py")`` is that module's import closure): every renderer or mapper change then marked
every project's audio stale.  Only json and pathlib here; ``mapper`` re-exports these names."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TIMEBASE_FPS = 30              # the picture frame rate the audio engine snaps beat and card starts to


def project_config(proj: Path, curation: dict, ov_all: dict) -> dict:
    """Optional per-project mapper knobs: curation.json['_config'] / shot_overrides.json['_config'] / mapper_config.json."""
    cfg = {}
    f = proj / "mapper_config.json"
    if f.exists():
        cfg.update(json.loads(f.read_text()))
    cfg.update(curation.get("_config", {}))
    cfg.update(ov_all.get("_config", {}))
    return cfg


def timebase_of(v) -> str:
    if v not in (None, "absolute", "shot"):
        raise ValueError(f"_config.timebase must be \"shot\" or \"absolute\" (got {v!r})")
    return v or "absolute"


def project_timebase(pid: str, root: Path | None = None) -> str:
    """"shot" or "absolute": the project's ``_config.timebase`` (shot_overrides.json / curation.json / mapper_config.json).
    THE switch: the audio engine and the mapper read it here; the compositor reads the mapper's copy, edit.json "timebase"."""
    proj = Path(root or ROOT) / "copycat/projects" / pid
    load = lambda n: json.loads((proj / n).read_text()) if (proj / n).exists() else {}
    ov = load("shot_overrides.json")
    cfg = project_config(proj, load("curation.json"), ov)
    v = cfg.get("timebase", ov.get("timebase"))
    if v is None:
        # CLAUDE.md rule 13 puts the switch in plan/cfg_base.json BEFORE voicing, when plan/gen.py may not have written
        # shot_overrides.json yet (gen.py copies cfg_base's _config there, so the two agree once it has run)
        v = load("plan/cfg_base.json").get("_config", {}).get("timebase")
    return timebase_of(v)
