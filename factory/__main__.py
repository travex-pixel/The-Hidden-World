import argparse
import json
from pathlib import Path
import sys

# The dependency is the sibling engine in this checkout (editable installation).
checkout = Path(__file__).resolve().parents[1]
if str(checkout) not in sys.path:
    sys.path.insert(0, str(checkout))
from factory import workflow as w
from factory.index import build, search
from factory.media import render


def main():
    parser = argparse.ArgumentParser(prog="factory")
    commands = parser.add_subparsers(dest="cmd", required=True)
    for cmd in (
        "new",
        "direction",
        "generate",
        "check",
        "review",
        "export",
        "install",
        "serve",
    ):
        p = commands.add_parser(cmd)
        p.add_argument("package", type=Path)
        if cmd == "new":
            p.add_argument("--premise", required=True)
            p.add_argument("--series", required=True)
        if cmd in ("direction", "generate"):
            p.add_argument("--answer", type=Path, required=True)
        if cmd in ("direction", "review"):
            p.add_argument("--approve", action="store_true")
        if cmd == "install":
            p.add_argument("--as", dest="prefix", required=True)
        if cmd == "serve":
            p.add_argument("--port", type=int, default=3027)
    p = commands.add_parser("images")
    p.add_argument("operation", choices=["index", "search", "sheet"])
    p.add_argument("value", nargs="?")
    p = commands.add_parser("chapters")
    p.add_argument("project")
    p = commands.add_parser("vault")
    p.add_argument("merge", choices=["merge"])
    p.add_argument("--dry-run", action="store_true", required=True)
    a = parser.parse_args()
    if a.cmd == "chapters":
        from factory.chapters import for_project

        print(json.dumps(for_project(a.project), indent=2))
        return
    if a.cmd == "images":
        if a.operation == "index":
            build()
        elif a.operation == "search":
            for r in search(a.value)[:10]:
                print(r["id"], r["reason"])
        else:
            segment = Path(a.value)
            render(segment.parents[1], w.review_dir(segment.parents[1]))
        return
    if a.cmd == "vault":
        from factory.vault import dry_run

        print(json.dumps(dry_run()))
        return
    p = a.package.resolve()
    if a.cmd == "new":
        w.new(p, a.premise, a.series)
    elif a.cmd == "direction":
        if a.approve:
            w.direction(p, a.answer)
        else:
            print(a.answer.read_text())
    elif a.cmd == "generate":
        w.generate(p, a.answer)
    elif a.cmd == "check":
        result = w.check(p)
        print(json.dumps(result, indent=2))
        return int(not result["ok"])
    elif a.cmd == "review":
        if a.approve:
            w.review(p)
        else:
            print(json.dumps(w.check(p), indent=2))
    elif a.cmd == "install":
        print(*w.install(p, a.prefix), sep="\n")
    elif a.cmd == "export":
        print(w.export(p))
    elif a.cmd == "serve":
        from factory.web import serve

        serve(p, a.port)


if __name__ == "__main__":
    raise SystemExit(main())
