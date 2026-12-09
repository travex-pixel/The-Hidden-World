"""Read real card timing when voiced, or label the engine estimates."""

from copycat.mapper import estimate_timing
from factory.common import ROOT, PROJECTS, read, slug
from factory.checks import live_chapters


def for_project(pid):
    pid = slug(pid)
    script = read(PROJECTS / pid / "script.json")
    timing_file = ROOT / "build/copycat" / pid / "audio/timing.json"
    timing = read(timing_file) if timing_file.exists() else estimate_timing(script)
    chapters = live_chapters(timing)
    if not timing_file.exists():
        for chapter in chapters:
            chapter["source"] = "estimated"
    starts = [c["seconds"] for c in chapters]
    if len(starts) < 3 or any(
        b - a < 10 for a, b in zip(starts, starts[1:] + [timing["duration"]])
    ):
        raise ValueError("C10: chapter count or spacing")
    return chapters
