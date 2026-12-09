"""Rebuild using the two recorded demo approval events as explicit inputs."""

import argparse
from factory.common import FACTORY, read
from factory.workflow import new, direction, generate, review


def replay(path, events):
    new(
        path,
        "What if Naruto rang an alarm that only the birds could hear?",
        "naruto-bell",
    )
    direction(
        path,
        FACTORY / "examples/direction.json",
        at=events[0]["at"],
        actor=events[0]["actor"],
    )
    generate(path, FACTORY / "examples/answers.json")
    review(path, at=events[1]["at"], actor=events[1]["actor"])


if __name__ == "__main__":
    from pathlib import Path

    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    replay(
        args.output,
        read(FACTORY / "packages/naruto-bell/silent-alarm/package.json")["approvals"],
    )
