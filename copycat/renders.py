"""Which projects are rendering right now (the editors' render-slot rule).

    python -m copycat.renders            # one line per project: "<project>  <processes>"; "none" when idle
    python -m copycat.renders --count    # just the number of distinct projects

`pgrep -fc copycat.compositor` also counts shell wait loops that merely mention the module (`until ! pgrep -f ...`).  This counts
DISTINCT project names, from real render processes only: a Python interpreter running `-m copycat.compositor <project>` (not
`--plan`; its pool workers share the command line) or `-m copycat.produce [preview] <project>`, or an ffmpeg writing into `build/copycat/<project>/video/`.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

_SEG = re.compile(r"build/copycat/([^/\s]+)/video/")


def _cmdlines():
    """[(pid, argv list)] of every readable process (Linux /proc)."""
    out = []
    for d in Path("/proc").iterdir():
        if not d.name.isdigit() or int(d.name) == os.getpid():
            continue
        try:
            raw = (d / "cmdline").read_bytes()
        except OSError:
            continue
        argv = [a.decode("utf-8", "replace") for a in raw.split(b"\0") if a]
        if argv:
            out.append((int(d.name), argv))
    return out


def project_of(argv):
    """The project a process renders, or None (shells, editors, wait loops, --plan runs)."""
    exe = os.path.basename(argv[0])
    if exe.startswith("python"):
        try:
            k = argv.index("-m")
        except ValueError:
            return None
        if k + 2 < len(argv) and argv[k + 1] == "copycat.compositor" and "--plan" not in argv:
            pid = argv[k + 2]
            return None if pid.startswith("-") else pid
        if k + 2 < len(argv) and argv[k + 1] == "copycat.produce":           # the one-command pipeline (final or preview)
            rest = argv[k + 2:]
            if rest[0] in ("status", "setup", "frames", "selftest",
                           # scheduler front ends (pipeline.py): they start the compositor as a child, which is counted itself
                           "plan", "run", "film", "verify", "clean", "disk", "recover", "adopt"):
                return None
            if rest[0] in ("preview", "final"):
                rest = rest[1:]
            return rest[0] if rest and not rest[0].startswith("-") else None
        return None
    if exe == "ffmpeg":
        for a in argv[1:]:
            m = _SEG.search(a)
            if m:
                return m.group(1)
    return None


def rendering(procs=None):
    """{project: number of processes} of the renders running now."""
    out = {}
    for _pid, argv in (procs if procs is not None else _cmdlines()):
        p = project_of(argv)
        if p:
            out[p] = out.get(p, 0) + 1
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copycat.renders", description=__doc__.split("\n")[0])
    ap.add_argument("--count", action="store_true", help="print only the number of projects rendering")
    a = ap.parse_args(argv)
    r = rendering()
    if a.count:
        print(len(r))
    elif not r:
        print("none")
    else:
        for p in sorted(r):
            print(f"{p}  {r[p]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
