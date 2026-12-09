"""Package lifecycle. Approvals bind the exact direction and reviewed files."""
import contextlib
import datetime
import shutil
import subprocess
import sys
import tempfile
import zipfile

from factory.build import compile_segments
from factory.common import *
from factory.checks import *
from factory.providers import Manual
from factory.media import render
from copycat.script_tools import validate


def timestamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def new(path, premise, series):
    slug(series)
    path.mkdir(parents=True,exist_ok=False)
    (path/"premise.md").write_text(premise.strip()+"\n")
    prior = sorted(PROJECTS.glob(series+"-s*/handover.json"))
    write(path/"context.json",read(prior[-1]) if prior else {})
    (path/"direction.prompt.md").write_text("Expand this premise into a logline, stakes, ending, four-segment arc, cast, counter increments, three to five titles and two thumbnail concepts. See factory/examples/direction.json for the answer format. Use the supplied series continuity.\n")
    write(path/"package.json",dict(DOMAIN,version=1,series=series,stage="premise",approvals=[],provider_usage=[],cost=0))


def direction(path, answer, at=None, actor="operator"):
    m=read(path/"package.json")
    if m["stage"]!="premise": raise ValueError("Direction already frozen")
    d,usage=Manual().generate_text(answer)
    if d["series"]!=m["series"] or len(d["arc"])!=4 or len(d["increments"])!=4:
        raise ValueError("Direction must match the selected series and four segments")
    write(path/"direction.json",d)
    with (path/"premise.md").open("a") as f:
        f.write("\n"+d["logline"]+"\n"+"\n".join(d["arc"])+"\n"+d["ending"]+"\n")
    (path/"generation.prompt.md").write_text("Write four original segments matching direction.json and context.json. Each segment has a summary, three titled chapters with speaker/text/subject lines, spoken_values and the resulting state. Use the format of factory/examples/answers.json.\n")
    m["stage"]="direction"
    m["approvals"].append(dict(gate="direction",at=at or timestamp(),actor=actor,premise=sha(path/"premise.md"),direction=sha(path/"direction.json")))
    m["provider_usage"].append(usage)
    write(path/"package.json",m)


def frozen(p,m):
    a=m["approvals"][0]
    if any(sha(p/f)!=a[key] for f,key in [("premise.md","premise"),("direction.json","direction")]):
        raise ValueError("Approved premise or direction changed")


def generate(p,answer):
    m=read(p/"package.json")
    if m["stage"] not in ("direction","draft"): raise ValueError("Requires direction approval")
    frozen(p,m)
    answers,usage=Manual().generate_text(answer)
    compile_segments(p,read(p/"direction.json"),answers)
    write(p/"reports/media_hashes.json",render(p,review_dir(p)))
    m.update(stage="draft",provider_usage=[m["provider_usage"][0],usage])
    write(p/"package.json",m)


def review_dir(p):
    return ROOT/".cache/factory/review"/slug(p.name)


def native(p):
    # The production CLIs resolve their checkout relative to __file__.
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        shutil.copytree(ROOT/"copycat",root/"copycat",ignore=shutil.ignore_patterns("projects","__pycache__"))
        for name in ("assets","config","docs"):
            (root/name).symlink_to(ROOT/name,target_is_directory=True)
        reports={}
        for folder in sorted((p/"segments").iterdir()):
            pid=slug(read(folder/"script.json")["id"])
            shutil.copytree(folder,root/"copycat/projects"/pid)
        for folder in sorted((p/"segments").iterdir()):
            pid=read(folder/"script.json")["id"]
            cli=subprocess.run([sys.executable,"-m","copycat.preflight",pid,"--stage","all","--json"],cwd=root,capture_output=True,text=True)
            if not cli.stdout.strip(): raise ValueError(cli.stderr[-500:])
            report=json.loads(cli.stdout)
            continuity=subprocess.run([sys.executable,"-m","copycat.handover","check",pid],cwd=root,capture_output=True,text=True)
            reports[pid]=dict(counts=report["counts"],ok=report["ok"] and continuity.returncode==0,findings=[f for f in report["findings"] if f["severity"]=="error"],skipped=report["skipped"],handover_exit=continuity.returncode)
        return reports


def check(p):
    m=read(p/"package.json")
    frozen(p,m)
    issues=[]
    d=read(p/"direction.json")
    state=d["story"]
    packaging=read(p/"packaging/titles.json")
    from jsonschema import validate as schema_validate
    for i,folder in enumerate(sorted((p/"segments").iterdir())):
        script=read(folder/"script.json")
        schema_validate(script,read(FACTORY/"script.schema.json"))
        issues.extend(validate(script))
        issues.extend(config_checks(read(folder/"plan/cfg_base.json")["_config"]))
        history=[]
        for shot in read(folder/"picture_plan.json"):
            issues.extend(shot_checks(shot,state,history))
            history.append(shot)
        for ch in script["chapters"]:
            for b in ch["beats"]: issues.extend(spoken_checks(b,state))
        row=read(p/"reports/counter_proof.json")[i]
        if not counter_proof(row["start"],row["increments"],row["spoken"],row["ticks"])[1]: issues.append("C6")
        times=read(p/"packaging/chapters.json")[i]
        issues.extend(packaging_checks(packaging["titles"],times["chapters"],times["duration"],packaging["question"],packaging["concepts"]))
        state=read(p/"handover/series_state.json")[i]["story"]
    reports=native(p)
    return dict(ok=not issues and all(r["ok"] for r in reports.values()),issues=issues,native=reports)


def review(p,at=None,actor="operator"):
    m=read(p/"package.json")
    if m["stage"]!="draft": raise ValueError("Generate a draft first")
    report=check(p)
    write(p/"reports/validators.json",report)
    if not report["ok"]: raise ValueError("Review blocked; see reports/validators.json")
    m["approvals"].append(dict(gate="review",actor=actor,at=at or timestamp()))
    m.update(stage="approved",hashes=files(p),validator_results=report)
    write(p/"package.json",m)


def verified(p):
    m=read(p/"package.json")
    if m["stage"]!="approved" or m["hashes"]!=files(p): raise ValueError("Approved file hashes required")
    return m


def export(p):
    verified(p)
    output=p.with_suffix(".zip")
    with zipfile.ZipFile(output,"w") as z:
        for name in sorted([*files(p),"package.json"]):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            z.writestr(info,(p/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    return output


def install(p,prefix,projects=PROJECTS):
    verified(p)
    if not slug(prefix).startswith("naruto-"): raise ValueError("Expected Naruto project prefix")
    dirs=[projects/f"{prefix}-s{k}" for k in range(1,5)]
    if any(f.exists() or f.is_symlink() for f in dirs): raise FileExistsError("Project already exists")
    claimed=[]
    try:
        for k,dest in enumerate(dirs,1):
            dest.mkdir()
            claimed.append(dest)
            shutil.copytree(p/"segments"/f"s{k}",dest,dirs_exist_ok=True)
            script=read(dest/"script.json")
            script["id"]=dest.name
            write(dest/"script.json",script)
    except Exception:
        for f in claimed: shutil.rmtree(f)
        raise
    return dirs
