"""Preview routes or collect independent work products with the shared CLI adapters."""
import argparse
import secrets
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import threading
import time

shared = Path(__file__).resolve().parents[2]/"review-with-jury"/"scripts"
if not (shared/"activity.py").is_file():
    sys.exit("Install the matching review-with-jury folder beside route-work.")
sys.path.insert(0, str(shared))
import clients
import connections
import verification
import activity
import onboarding
import settings
from scorecard import require


def run(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("probe", "usage", "live"):
        p.add_argument("--"+flag, action="store_true")
    for flag in ("task", "model", "effort"):
        p.add_argument("--"+flag, action="append", default=[], metavar="PROVIDER=VALUE")
    p.add_argument("--minutes", type=int, default=15)
    p.add_argument("--out", type=Path)
    settings.quality_flag(p)
    activity.flags(p)
    a = p.parse_args(argv)
    tasks = settings.assigned(a.task)
    active = settings.enabled()
    seats = list(tasks) or active
    require(set(seats) <= set(active), "Select enabled providers only")
    require(1 <= a.minutes <= 90, "Choose 1 to 90 minutes")
    require(not a.live or (tasks and a.out), "Live work needs tasks and a new output folder")
    briefs = {}
    for seat, path in tasks.items():
        f = Path(path)
        require(f.is_file() and not f.is_symlink() and f.stat().st_size <= 524288, "Invalid brief")
        briefs[seat] = f.read_text(encoding="utf-8")
        require(briefs[seat].strip(), "Empty assignment")
    models, efforts = settings.assigned(a.model), settings.assigned(a.effort)
    require(set(models) | set(efforts) <= set(seats), "Override outside assignment")
    require(all(settings.MODEL.fullmatch(v) and ".." not in v for v in models.values()), "Invalid model")
    require(all(v in settings.EFFORTS for v in efforts.values()), "Invalid effort")
    cfg = argparse.Namespace(verify=a.verify,quality=a.quality, native=False, handoff={}, desktop={}, harness="adaptive",
                             models=models, efforts=efforts, probe=a.probe or a.live,
                             omit={s:"Inactive" for s in settings.PROVIDERS if s not in seats})
    accounts = connections.selection()
    specs = clients.plan(cfg)
    connections.check(accounts,seats)
    if a.verify and not a.no_history:
        verification.save(specs)
    report = dict(accounts=accounts, live=a.live, routes={s:specs[s] for s in seats})
    if a.usage:
        report["before"] = onboarding.inspect(seats,False)
    if not a.live:
        return report
    require(all(specs[s]["route"]=="cli" for s in seats), "Check --probe before dispatch")
    a.out.mkdir(mode=0o700)
    for s in seats:
        folder = a.out/settings.PROVIDERS[s]
        folder.mkdir(mode=0o700)
        (folder/"task.md").write_text(briefs[s],encoding="utf-8")
    deadline = time.time() + a.minutes*60
    stop = threading.Event()

    key = secrets.token_hex(8)
    lock = threading.Lock()
    states = dict.fromkeys(seats, "running")

    def publish():
        if not a.no_history:
            activity.best_effort(activity.progress, key, "Route Work", activity.project(a.project),
                                 a.title or "Work assignment", "work", states, deadline, a.kind)

    publish()

    def work(s):
        folder = a.out/settings.PROVIDERS[s]
        issued = activity.now()
        start = time.monotonic()
        try:
            _, answer, meta = clients.run_cli(dict(specs[s],purpose="work"), "task", folder,
                                           None, deadline, lambda: not stop.is_set())
            require(answer.strip(), "Empty result")
            with (folder/"result.md").open("x",encoding="utf-8") as output:
                output.write(answer)
            result = dict(status="returned",effort=meta.get("reported_effort"),model=meta.get("reported_model"),counts=meta.get("reported_tokens",{}))
        except Exception as error:
            result = dict(status="check before retry",error=type(error).__name__)
        result["verification"] = verification.completed(specs[s],result.get("model"),result.get("effort"),
            meta.get("model_source") if result["status"]=="returned" else None,result["status"]=="returned")
        with lock:
            states[s] = result["status"]
            publish()
        return dict(result,issued=issued,seconds=round(time.monotonic()-start,3))

    with ThreadPoolExecutor(max_workers=len(seats)) as pool:
        try:
            report["results"] = dict(zip(seats,pool.map(work,seats)))
        finally:
            stop.set()
    if not a.no_history:
        activity.best_effort(activity.routed,report,activity.project(a.project),a.title or "Work assignment",a.kind)
    states.clear()
    publish()
    if a.usage:
        report["after"] = onboarding.inspect(seats,False)
    with (a.out/"manifest.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2)
    return report


if __name__ == "__main__":
    if sys.argv[1:2] in (["dashboard"],["connections"]):
        import subprocess
        sys.exit(subprocess.call([sys.executable,"-B",str(shared/"jury.py"),sys.argv[1],*sys.argv[2:]]))
    try:
        with connections.pinned():
            result = run()
        print(json.dumps(result,indent=2))
        if any(r["status"]!="returned" for r in result.get("results",{}).values()):
            sys.exit(1)
    except (ValueError,OSError) as e:
        sys.exit(str(e))
