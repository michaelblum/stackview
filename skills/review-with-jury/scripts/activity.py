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


KINDS = ("work", "mock", "benchmark", "unclassified")


def classify(key, kind):
    """Keep manual labels separate so recovery and reindexing preserve them."""
    require(os.environ.get("JURY_NO_HISTORY") != "1", "History disabled")
    require(isinstance(key, str) and key.isascii() and key.isalnum() and kind in KINDS,
            "Invalid run or category")
    require(any(r["run"] == key for r in read()), "Unknown run")
    folder = settings.HOME / "categories"
    require(not folder.is_symlink(), "Invalid category folder")
    folder.mkdir(parents=True, mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False) as f:
        f.write(kind)
    os.replace(f.name, folder / key)


def category(key, default):
    folder = settings.HOME / "categories"
    if key.isascii() and key.isalnum() and not folder.is_symlink():
        path = folder / key
        try:
            if path.is_file() and not path.is_symlink() and path.stat().st_size <= 32:
                value = path.read_text()
                if value in KINDS:
                    return value
        except (ValueError, OSError):
            pass
    return default if default in KINDS else "unclassified"


def flags(parser):
    parser.add_argument("--kind", choices=KINDS, default="work", help="Activity category")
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
                kind = category(file.stem, value[0].get("kind") if value and isinstance(value[0],dict) else None)
                rows.extend(dict(r,kind=kind) for r in value if isinstance(r,dict) and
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
        rows[-1]["account"] = info.get("accounts",{}).get(provider,"default")
        rows[-1]["verification"] = data.get("verification")
        rows[-1]["safe"] = data.get("safe",False)
    return rows


def index(root, access, status, group=None, name=None, codex_log=None, agy_db=None, kind=None):
    import rates
    with access(root) as (_, run):
        if run.get("no_history") and not group:
            return
        kind = kind or run.get("kind","unclassified")
        group = group or run.get("project","Unassigned")
        name = name or run.get("title") or run["profile"].title()+" review"
    args = index_args(root,codex_log,agy_db)
    data = rates.snapshot(args,access,status)
    info = status(root)
    require(info["closed"],"Only index closed reviews")
    rows = jury_rows(info,data["turns"],group,name)
    save(info["run"],[dict(r,kind=kind) for r in rows])
    return len(rows)


def routed(report,group,name,kind="work"):
    key = secrets.token_hex(8)
    rows = []
    for s, result in report["results"].items():
        provider = settings.PROVIDERS[s]
        counts = result.get("counts",{}) if provider!="antigravity" else {}
        rows.append(task(key,"Route Work",group,name,provider,"work",result["issued"],
                         result["seconds"],result["status"],result.get("model"),counts,None,
                         "Single CLI dispatch" if counts else None))
        rows[-1]["account"] = report.get("accounts",{}).get(provider,"default")
        rows[-1]["verification"] = result.get("verification")
        rows[-1]["safe"] = bool(counts and result.get("model"))
    save(key,[dict(r,kind=kind) for r in rows])


def best_effort(func,*args):
    try:
        func(*args)
    except Exception as exc:
        print("Dashboard summary unavailable ("+type(exc).__name__+").",file=sys.stderr)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def find_rollout(info, keys, sessions):
    """Only inspect candidate headers on dispatch dates. Require unique assignment evidence."""
    from datetime import timedelta
    handle = info["sessions"].get("C")
    if not handle:
        return None
    cli = info["routes"]["C"]["route"] == "cli"
    days = set()
    for task in info["tasks"]:
        if task["seat"] == "C":
            at = datetime.fromisoformat(task["issued"].replace("Z","+00:00"))
            for offset in (-1,0,1):
                days.add((at + timedelta(days=offset)).strftime("%Y/%m/%d"))
    found = []
    for day in days:
        for file in (sessions/day).glob("*.jsonl"):
            try:
                if file.is_symlink() or not file.is_file() or file.stat().st_size > 128*1024**2:
                    continue
                with file.open(encoding="utf8") as stream:
                    meta = json.loads(stream.readline(2**20))["payload"]
                if meta.get("id" if cli else "agent_path") != handle:
                    continue
                if telemetry.codex_turns(file,handle,keys,cli=cli):
                    found.append(file)
            except (ValueError,KeyError,TypeError,AttributeError,OSError,StopIteration,RecursionError):
                continue
    return found[0] if len(found)==1 else None


def recover(root, access, status, apply=False, codex_log=None, agy_db=None, price_run=None):
    """Replay trusted closed runs locally. Never replace existing measurements."""
    import rates
    info = status(root)
    key = info["run"]
    require(info["closed"] and telemetry.label(key) and "/" not in key,"Expected closed review")
    ledger = settings.HOME/"activity"/(key+".json")
    require(not ledger.is_symlink() and not ledger.parent.is_symlink() and ledger.is_file(),
            "Index this run first")
    original = ledger.read_bytes()
    rows = json.loads(original)
    expected = {(settings.PROVIDERS[t["seat"]],t["step"],t["issued"],t["state"]) for t in info["tasks"]}
    require(len(rows)==len(expected) and all(r["run"]==key and r["skill"]=="Review with Jury" for r in rows)
            and {(r["provider"],r["stage"],r["issued"],r["state"]) for r in rows}==expected,
            "Activity differs from run")
    if price_run:
        folder = price_run/"private"
        stamp = telemetry.load(folder/"usage-start.json")["sources"]["rates"]["as_of"]
        require(telemetry.fresh(stamp,30),"Price snapshot expired")
        catalog = telemetry.load(folder/"prices.json")
    pending = [r for r in rows if r.get("tokens") is None and r["state"]=="received"]
    # A CLI receipt can supply counts without identifying the model.
    enrich = [r for r in rows if r["provider"]=="codex" and r["state"]=="received"
              and r.get("tokens") is not None and r.get("usd") is None]
    if pending or enrich:
        if not codex_log and any(r["provider"]=="codex" for r in pending+enrich):
            with access(root) as (db,_):
                keys = [k for k, in db.execute("SELECT key FROM tasks WHERE seat='C'")]
            sessions = Path(os.environ.get("CODEX_HOME",Path.home()/".codex"))/"sessions"
            codex_log = find_rollout(info,keys,sessions)
        handle = info["sessions"].get("B")
        if not agy_db and handle and telemetry.label(handle) and "/" not in handle:
            agy_db = Path.home()/".gemini/antigravity-cli/conversations"/(handle+".db")
        turns = rates.snapshot(index_args(root,codex_log,agy_db),access,status)["turns"]
    recovered = {}
    priced = 0
    for r in pending+enrich:
        t = next(x for x in turns if (x["provider"],x["stage"])==(r["provider"],r["stage"]))
        n = tokens(r["provider"],t["counts"])
        if n is None or not t["safe"] or not t["model"] or r.get("model") not in (None,t["model"]):
            continue
        if r.get("tokens") not in (None,n) or any(t["counts"].get(k)!=v for k,v in r["counts"].items()):
            continue
        if r["tokens"] is not None and (t.get("basis") not in ("cli-log-delta","child-turn") or
                            (r.get("safe") and r.get("model") and t.get("peak_input")==r.get("peak_input") and t["usd"] is None)):
            continue
        r.update(counts=t["counts"],tokens=n,model=t["model"],basis=t["basis"] or "receipt",
                 safe=True,recovered=True,verification=t.get("verification"))
        if t.get("peak_input"):
            r["peak_input"] = t["peak_input"]
        if r.get("usd") is None and t["usd"] is not None:
            r.update(usd=t["usd"],price_date=t.get("price_date"),price_recovered=True)
            priced += 1
        provider = r["provider"]
        recovered[provider] = recovered.get(provider,0)+1
    if price_run:
        for r in rows:
            if r.get("usd") is not None or not r.get("safe") or r.get("tokens") is None:
                continue
            try:
                usd = telemetry.estimate(catalog,r["provider"],r["model"],r["counts"],peak_input=r.get("peak_input"))
            except (KeyError,ValueError,TypeError):
                continue
            if usd is not None:
                r.update(usd=usd,price_date=stamp,price_recovered=True)
                priced += 1
    if apply and (recovered or priced):
        require(os.environ.get("JURY_NO_HISTORY")!="1" and ledger.read_bytes()==original,
                "History disabled or changed")
        save(key,rows)
    return dict(project=rows[0]["project"],mode="apply" if apply else "preview",recovered=recovered,priced=priced,
                missing=sum(r.get("tokens") is None for r in rows),
                added_tokens=sum(r.get("tokens") or 0 for r in pending))


def index_args(root,codex_log,agy_db):
    return SimpleNamespace(run=root,refresh=False,billing=root/"private"/"unused-profile",
                           codex_log=codex_log,agy_db=agy_db,supplement=[],max_age=30,
                           prices=None,as_of=None,out=None,index_only=True)


def progress(key, skill, group, name, stage, states, deadline, kind="work"):
    """Atomic, short-lived status. Never pass packets, provider metadata or handles."""
    if os.environ.get("JURY_NO_HISTORY") == "1":
        return
    require(key.isalnum() and key.isascii(), "Invalid progress key")
    folder = settings.HOME / "active"
    require(not folder.is_symlink(), "Invalid progress folder")
    path = folder / (key + ".json")
    if not states:
        path.unlink(missing_ok=True)
        return
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    row = dict(kind=kind, skill=skill, project=group, name=name, stage=stage, updated=now(),
               states={settings.PROVIDERS[s]: v for s, v in states.items()}, expires=deadline)
    with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False) as f:
        json.dump(row, f, allow_nan=False)
    os.replace(f.name, path)


def active():
    import time
    folder = settings.HOME / "active"
    result = []
    if folder.is_symlink():
        return result
    for path in sorted(folder.glob("*.json")):
        try:
            if path.is_symlink() or path.stat().st_size > 8192:
                continue
            row = json.loads(path.read_text())
            if row["expires"] <= time.time():
                continue
            fields = ("skill", "project", "name", "stage", "updated")
            states = row["states"]
            if isinstance(states, dict) and all(isinstance(row[k], str) for k in fields):
                result.append(dict({k: row[k] for k in fields}, kind=row.get("kind","unclassified"), states={
                    k:v for k,v in states.items() if k in settings.PROVIDERS.values() and isinstance(v,str)}))
        except (OSError, KeyError, ValueError, TypeError, RecursionError):
            continue
    return result
