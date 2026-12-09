import json
from pathlib import Path

"""Package lifecycle. Approvals bind the exact direction and reviewed files."""

import datetime
import shutil
import subprocess
import sys
import tempfile
import zipfile

from factory.build import compile_segments
from factory.common import (
    DOMAIN,
    FACTORY,
    PROJECTS,
    ROOT,
    files,
    read,
    sha,
    slug,
    write,
)
from factory.checks import (
    config_checks,
    counter_proof,
    packaging_checks,
    shot_checks,
    spoken_checks,
    spoken_numbers,
    state_checks,
)
from factory.providers import Manual
from factory.media import render
from copycat.script_tools import validate


def timestamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def new(path, premise, series):
    slug(series)
    path.mkdir(parents=True, exist_ok=False)
    (path / "premise.md").write_text(premise.strip() + "\n")
    prior = sorted(PROJECTS.glob(series + "-s*/handover.json"))
    write(path / "context.json", read(prior[-1]) if prior else {})
    (path / "direction.prompt.md").write_text(
        "Expand this premise into a logline, stakes, ending, four-segment arc, cast, counter increments, three to five titles and two thumbnail concepts. See factory/examples/direction.json for the answer format. Use the supplied series continuity.\n"
    )
    write(
        path / "package.json",
        dict(
            DOMAIN,
            version=1,
            runtime=dict(
                python=sys.version.split()[0],
                engine_contract_sha256=sha(ROOT / "copycat/CONTRACT.md"),
            ),
            series=series,
            stage="premise",
            approvals=[],
            provider_usage=[],
            cost=0,
        ),
    )


def direction(path, answer, at=None, actor="operator"):
    m = read(path / "package.json")
    if m["stage"] != "premise":
        raise ValueError("Direction already frozen")
    d, usage = Manual().generate_text(answer, run=str(path))
    if d["series"] != m["series"] or len(d["arc"]) != 4 or len(d["increments"]) != 4:
        raise ValueError("Direction must match the selected series and four segments")
    write(path / "direction.json", d)
    with (path / "premise.md").open("a") as f:
        f.write(
            "\n" + d["logline"] + "\n" + "\n".join(d["arc"]) + "\n" + d["ending"] + "\n"
        )
    (path / "generation.prompt.md").write_text(
        "Write four original segments matching direction.json and context.json. Each segment has a summary, three titled chapters with speaker/text/subject lines, spoken_values and the resulting state. Use the format of factory/examples/answers.json.\n"
    )
    m["stage"] = "direction"
    m["approvals"].append(
        dict(
            gate="direction",
            at=at or timestamp(),
            actor=actor,
            premise=sha(path / "premise.md"),
            direction=sha(path / "direction.json"),
        )
    )
    m["provider_usage"].append(usage)
    write(path / "package.json", m)


def frozen(p, m):
    a = m["approvals"][0]
    if any(
        sha(p / f) != a[key]
        for f, key in [("premise.md", "premise"), ("direction.json", "direction")]
    ):
        raise ValueError("Approved premise or direction changed")


def generate(p, answer):
    m = read(p / "package.json")
    if m["stage"] not in ("direction", "draft"):
        raise ValueError("Requires direction approval")
    frozen(p, m)
    answers, usage = Manual().generate_text(answer, run=str(p))
    # Revoke draft readiness before a retry can write any partial outputs.
    m["stage"] = "direction"
    write(p / "package.json", m)
    compile_segments(p, read(p / "direction.json"), answers)
    from factory.checks.measure import measure

    write(p / "reports/motion.json", measure(p))
    native(p, save_handovers=True)
    write(p / "reports/media_hashes.json", render(p, review_dir(p)))
    m.update(stage="draft", provider_usage=[m["provider_usage"][0], usage])
    write(p / "package.json", m)


def review_dir(p):
    import hashlib

    key = hashlib.sha256(str(p.resolve()).encode()).hexdigest()[:12]
    return ROOT / ".cache/factory/review" / (slug(p.name) + "-" + key)


def native(p, *, save_handovers=False):
    # The production CLIs resolve their checkout relative to __file__.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(
            ROOT / "copycat",
            root / "copycat",
            ignore=shutil.ignore_patterns("projects", "__pycache__"),
        )
        for name in ("assets", "config", "docs"):
            (root / name).symlink_to(ROOT / name, target_is_directory=True)
        reports = {}
        for folder in sorted((p / "segments").iterdir()):
            pid = slug(read(folder / "script.json")["id"])
            shutil.copytree(folder, root / "copycat/projects" / pid)
        for folder in sorted((p / "segments").iterdir()):
            pid = read(folder / "script.json")["id"]
            story = read(p / "handover/series_state.json")[int(folder.name[1:]) - 1][
                "story"
            ]
            dest = root / "copycat/projects" / pid / "handover.json"
            write(dest, dict(story=dict(story, curated=True)))
            subprocess.run(
                [sys.executable, "-m", "copycat.handover", "build", pid],
                cwd=root,
                capture_output=True,
                check=True,
            )
            if save_handovers:
                shutil.copyfile(dest, folder / "handover.json")
            cli = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "copycat.preflight",
                    pid,
                    "--stage",
                    "all",
                    "--json",
                ],
                cwd=root,
                capture_output=True,
                text=True,
            )
            if not cli.stdout.strip():
                raise ValueError(cli.stderr[-500:])
            report = json.loads(cli.stdout)
            continuity = subprocess.run(
                [sys.executable, "-m", "copycat.handover", "check", pid],
                cwd=root,
                capture_output=True,
                text=True,
            )
            mapper = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "copycat.mapper",
                    pid,
                    "--estimate-timing",
                    "--dry-run",
                ],
                cwd=root,
                capture_output=True,
                text=True,
            )
            reports[pid] = dict(
                mapper_exit=mapper.returncode,
                counts=report["counts"],
                ok=report["ok"]
                and continuity.returncode == 0
                and mapper.returncode == 0,
                findings=[f for f in report["findings"] if f["severity"] == "error"],
                skipped=report["skipped"],
                handover_exit=continuity.returncode,
            )
        return reports


def check(p):
    m = read(p / "package.json")
    frozen(p, m)
    issues = ["C4" for sample in read(p / "reports/motion.json") if sample["frozen"]]
    if m["stage"] not in ("draft", "approved"):
        raise ValueError("Finish generation before validating")
    with tempfile.TemporaryDirectory() as media_dir:
        if render(p, Path(media_dir)) != read(p / "reports/media_hashes.json"):
            issues.append("C10")
    d = read(p / "direction.json")
    waived = []
    state = d["story"]
    imported = read(p / "context.json").get("story", {})
    issues.extend(state_checks(imported, state))
    packaging = read(p / "packaging/titles.json")
    from jsonschema import validate as schema_validate

    for i, folder in enumerate(sorted((p / "segments").iterdir())):
        from factory.checks.waivers import evaluate

        waiver_file = folder / "preflight_waivers.json"
        waivers = read(waiver_file)["waivers"] if waiver_file.exists() else []

        def record(codes, where):
            outstanding, applied = evaluate(codes, where, waivers)
            issues.extend(outstanding)
            waived.extend(applied)

        script = read(folder / "script.json")
        schema_validate(script, read(FACTORY / "script.schema.json"))
        issues.extend(validate(script))
        record(
            config_checks(read(folder / "plan/cfg_base.json")["_config"]),
            "plan/cfg_base.json",
        )
        history = []
        for shot in read(folder / "picture_plan.json"):
            record(shot_checks(shot, state, history), shot["beat"])
            history.append(shot)
        for ch in script["chapters"]:
            for b in ch["beats"]:
                record(spoken_checks(b, state), b["id"])
        row = read(p / "reports/counter_proof.json")[i]
        beats = [b for ch in script["chapters"] for b in ch["beats"] if "counter" in b]
        values = [b["counter"]["years"] for b in beats]
        if values != row["ticks"] or any(
            y not in spoken_numbers(b["text"]) for b, y in zip(beats, values)
        ):
            record(["C6"], "counter_proof.json")
        if not counter_proof(
            row["start"], row["increments"], row["spoken"], row["ticks"]
        )[1]:
            record(["C6"], "counter_proof.json")
        times = read(p / "packaging/chapters.json")[i]
        issues.extend(
            packaging_checks(
                packaging["titles"],
                times["chapters"],
                times["duration"],
                packaging["question"],
                packaging["concepts"],
            )
        )
        next_state = read(p / "handover/series_state.json")[i]["story"]
        record(state_checks(state, next_state), "handover.json")
        state = next_state
    reports = native(p)
    return dict(
        ok=not issues and all(r["ok"] for r in reports.values()),
        issues=issues,
        native=reports,
        **({"waived": waived} if waived else {}),
    )


def review(p, at=None, actor="operator"):
    m = read(p / "package.json")
    if m["stage"] != "draft":
        raise ValueError("Generate a draft first")
    report = check(p)
    write(p / "reports/validators.json", report)
    if not report["ok"]:
        raise ValueError("Review blocked; see reports/validators.json")
    m["approvals"].append(dict(gate="review", actor=actor, at=at or timestamp()))
    m.update(stage="approved", hashes=files(p), validator_results=report)
    write(p / "package.json", m)


def verified(p):
    m = read(p / "package.json")
    if m["stage"] != "approved" or m["hashes"] != files(p):
        raise ValueError("Approved file hashes required")
    return m


def export(p):
    verified(p)
    output = p.with_suffix(".zip")
    with zipfile.ZipFile(output, "w") as z:
        for name in sorted([*files(p), "package.json"]):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            z.writestr(
                info, (p / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED
            )
    return output


def install(p, prefix, projects=PROJECTS):
    verified(p)
    if not slug(prefix).startswith("naruto-"):
        raise ValueError("Expected Naruto project prefix")
    from copycat.handover import parse_pid

    parsed = parse_pid(prefix + "-s1")
    if parsed is None:
        raise ValueError("Project prefix does not follow the engine naming convention")
    dirs = [projects / f"{prefix}-s{k}" for k in range(1, 5)]
    if any(f.exists() or f.is_symlink() for f in dirs):
        raise FileExistsError("Project already exists")
    claimed = []
    try:
        for k, dest in enumerate(dirs, 1):
            dest.mkdir()
            claimed.append(dest)
            shutil.copytree(p / "segments" / f"s{k}", dest, dirs_exist_ok=True)
            script = read(dest / "script.json")
            script.update(id=dest.name, part=parsed[1])
            write(dest / "script.json", script)
            from copycat.handover import script_hash

            hand = read(dest / "handover.json")
            hand["auto"].update(
                id=dest.name,
                film=prefix,
                part=parsed[1],
                script_hash=script_hash(script),
            )
            write(dest / "handover.json", hand)
    except Exception:
        for f in claimed:
            shutil.rmtree(f)
        raise
    return dirs
