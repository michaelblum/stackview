"""Local task ledger. One atomic, replaceable summary per run. No prompt or result bodies."""
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
from types import SimpleNamespace
from datetime import datetime, timezone

import settings
import telemetry
from scorecard import require


def title(value):
    require(isinstance(value,str) and 0 < len(value.strip()) <= 100 and value.isprintable(),
            "Use a short printable activity label")
    return value.strip()


def flags(parser):
    parser.add_argument("--project",type=title,help="Local grouping label, default current folder")
    parser.add_argument("--title",type=title,help="Short activity label, omit sensitive details")
    parser.add_argument("--no-history",action="store_true",help="Skip the private dashboard index")


def project(value):
    return value or (Path.cwd().name or "Unassigned")[:100]


def save(key, rows):
    if os.environ.get("JURY_NO_HISTORY") == "1" or not rows:
        return
    require(telemetry.label(key) and "/" not in key,"Invalid run key")
    folder = settings.HOME/"activity"
    folder.mkdir(parents=True,mode=0o700,exist_ok=True)
    require(not folder.is_symlink(),"Invalid ledger folder")
    dest = folder/(key+".json")
    with tempfile.NamedTemporaryFile(mode="w",dir=folder,delete=False) as f:
        json.dump(rows,f,allow_nan=False)
    os.replace(f.name,dest)


def read():
    rows = []
    folder = settings.HOME/"activity"
    if folder.is_symlink():
        return rows
    for file in folder.glob("*.json"):
        try:
            if file.is_symlink() or file.stat().st_size > 1000000:
                continue
            value = json.loads(file.read_text())
            if isinstance(value,list):
                rows.extend(r for r in value if isinstance(r,dict) and
                            all(isinstance(r.get(k),str) for k in ("run","issued","project","name","provider","skill","stage","state")))
        except (OSError,ValueError,RecursionError):
            continue
    return rows


def tokens(provider, counts):
    if not all(k in counts for k in ("input_tokens","output_tokens")):
        return None
    # Codex includes cache hits in input, Claude and reconciled Gemini report them separately.
    return counts["input_tokens"]+counts["output_tokens"]+(
        0 if provider=="codex" else counts.get("cached_input_tokens",0)+counts.get("cache_write_tokens",0))


def task(run,skill,group,name,provider,stage,issued,seconds,state,model,counts,usd,basis):
    counts = telemetry.counters(counts)
    return dict(run=run,skill=skill,project=group,name=name,provider=provider,stage=stage,
                issued=issued,seconds=seconds,state=state,model=telemetry.label(model),counts=counts,
                tokens=tokens(provider,counts),usd=telemetry.money(usd),basis=basis)


def jury_rows(info, turns, group, name):
    by_key = {(r["provider"],r["stage"]):r for r in turns}
    rows = []
    for item in info["tasks"]:
        provider = settings.PROVIDERS[item["seat"]]
        stage = item["step"]
        data = by_key.get((provider,stage),{})
        rows.append(task(info["run"],"Review with Jury",group,name,provider,stage,
                         item["issued"],item["elapsed_s"],item["state"],data.get("model"),
                         data.get("counts"),data.get("usd"),data.get("basis")))
        rows[-1]["safe"] = data.get("safe",False)
    return rows


def index(root, access, status, group=None, name=None, codex_log=None, agy_db=None):
    import rates
    with access(root) as (_, run):
        if run.get("no_history") and not group:
            return
        group = group or run.get("project","Unassigned")
        name = name or run.get("title") or run["profile"].title()+" review"
    args = SimpleNamespace(run=root,refresh=False,billing=root/"private"/"unused-profile",
                           codex_log=codex_log,agy_db=agy_db,supplement=[],max_age=30,
                           prices=None,as_of=None,out=None,index_only=True)
    data = rates.snapshot(args,access,status)
    info = status(root)
    require(info["closed"],"Only index closed reviews")
    rows = jury_rows(info,data["turns"],group,name)
    save(info["run"],rows)
    return len(rows)


def routed(report,group,name):
    key = secrets.token_hex(8)
    rows = []
    for s, result in report["results"].items():
        provider = settings.PROVIDERS[s]
        counts = result.get("counts",{}) if provider!="antigravity" else {}
        rows.append(task(key,"Route Work",group,name,provider,"work",result["issued"],
                         result["seconds"],result["status"],result.get("model"),counts,None,
                         "Single CLI dispatch" if counts else None))
        rows[-1]["safe"] = bool(counts and result.get("model"))
    save(key,rows)


def best_effort(func,*args):
    try:
        func(*args)
    except Exception as exc:
        print("Dashboard summary unavailable ("+type(exc).__name__+").",file=sys.stderr)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
