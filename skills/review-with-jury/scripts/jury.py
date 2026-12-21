#!/usr/bin/env python3
"""Orchestrate independent reviews. Only batch --live submits prompts to provider CLIs."""
import argparse
import csv
import os
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone

import billing
import activity
import connections
import verification
import clients
import playbook
import capabilities
import telemetry
import judgments
import settings
import report
from scorecard import COLUMNS, SEATS, STEPS, require, scores

HERE = Path(__file__).resolve().parent.parent
REPORT_LIMIT = 4 * 1024 * 1024


def utc(at):
    return datetime.fromtimestamp(at, timezone.utc).isoformat(timespec="seconds")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def emit(value):
    print(json.dumps(value, ensure_ascii=True, indent=2), flush=True)


def load_prompts(profile, rubric=None):
    text = (HERE / "references" / "assignments.md").read_text(encoding="utf-8")
    sections = {}
    for block in text.split("\n## ")[1:]:
        name, body = block.split("\n", 1)
        sections[name.strip()] = body.strip()
    if profile != "general":
        sections["review"] += "\n\n" + sections[profile]
    if rubric:
        require(rubric.stat().st_size <= 131072, "Rubric exceeds 128 KiB.")
        extra = rubric.read_text(encoding="utf-8-sig").strip()
        require(extra, "Empty rubric.")
        sections["review"] += "\n\n## Additional criteria\n\n" + extra
    return {name: sections[name] for name in ("common", "adaptive", "solo", *STEPS)}


def init(root, args, cfg, seats):
    require(all(s["route"] != "unavailable" for s in seats.values()),
            "Resolve unavailable routes with an approved handoff or omission before init.")
    require(any(s["route"] != "omitted" for s in seats.values()), "All seats omitted.")
    require(all(s.get("help_checked") for s in seats.values() if s["route"] == "cli"),
            "Inspect plan first, then use init --probe for the trusted executable paths.")
    now = time.time()
    t = now if args.started_at is None else args.started_at
    require(0 <= now - t < cfg.offsets[cfg.steps[0]] - 30,
            "Check start time. The first assignment needs a valid, unexpired original clock.")
    prompts = load_prompts(cfg.profile, args.rubric)
    limits = json.dumps(dict(accounts=connections.selection(), project=activity.project(args.project), title=args.title, kind=args.kind,
                             no_history=args.no_history or os.environ.get("JURY_NO_HISTORY") == "1",mode=cfg.mode, minutes=cfg.minutes, steps=cfg.steps, offsets=cfg.offsets))
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    private = root / "private"
    private.mkdir(mode=0o700)
    for s in SEATS:
        (root / s).mkdir(mode=0o700)
    with sqlite3.connect(private / "run.db") as db:
        db.executescript("""
            CREATE TABLE run(id TEXT, host TEXT, profile TEXT, start REAL, stage INTEGER,
                             seats TEXT, prompts TEXT, limits TEXT, closed TEXT);
            CREATE TABLE sessions(seat TEXT PRIMARY KEY, handle TEXT UNIQUE);
            CREATE TABLE tasks(seat TEXT, step TEXT, key TEXT UNIQUE, issued REAL, packet TEXT,
                               state TEXT, ended REAL, receipt BLOB, meta TEXT, PRIMARY KEY(seat,step));
            CREATE TABLE audit(at REAL, event TEXT, info TEXT);
        """)
        db.execute("INSERT INTO run VALUES(?,?,?,?,0,?,?,?,NULL)",
                   (uuid.uuid4().hex[:12], cfg.host, cfg.profile, t,
                    json.dumps(seats), json.dumps(prompts), limits))
        audit(db, "init", args.host)
    with (private / "findings.csv").open("x", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(COLUMNS)
    with (private / "judgments.csv").open("x", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(judgments.COLUMNS)
    db.close()
    activity.best_effort(publish_progress, root)
    return status(root)


def audit(db, event, info):
    db.execute("INSERT INTO audit VALUES(?,?,?)", (time.time(), event, info))


@contextmanager
def access(root, write=False):
    file = root / "private" / "run.db"
    require(file.is_file() and not file.is_symlink(), "Unknown run directory.")
    db = sqlite3.connect(file, timeout=6)
    db.row_factory = sqlite3.Row
    try:
        with db:
            if write:
                db.execute("BEGIN IMMEDIATE")
            r = dict(db.execute("SELECT * FROM run").fetchone())
            r.update(json.loads(r.pop("limits")))
            r["step"] = r["steps"][r["stage"]]
            r["due"] = r["start"] + r["offsets"][r["step"]]
            r["seats"] = json.loads(r["seats"])
            r["sessions"] = dict(db.execute("SELECT seat,handle FROM sessions"))
            if write:
                require(not r["closed"], "Run already closed.")
                require(time.time() >= db.execute("SELECT MAX(at) FROM audit").fetchone()[0],
                        "Clock moved backwards. Check the run.")
            yield db, r
            changed = db.total_changes
        if changed and not r.get("no_history"):
            activity.best_effort(publish_progress, root)
    finally:
        db.close()


def publish_progress(root):
    with access(root) as (db, _):
        # Hold a read snapshot while publishing so concurrent completions stay ordered.
        db.execute("BEGIN")
        row = db.execute("SELECT * FROM run").fetchone()
        limits = json.loads(row["limits"])
        if limits.get("no_history"):
            return
        stage = row["stage"]
        step = limits["steps"][stage]
        seats = json.loads(row["seats"])
        eligible = participants(db, dict(stage=stage, seats=seats, steps=limits["steps"]))
        states = {s: "waiting" for s in sorted(eligible)}
        states.update(db.execute("SELECT seat,state FROM tasks WHERE step=?", (step,)))
        activity.progress(row["id"], "Review with Jury", limits.get("project","Unassigned"),
                          limits.get("title") or row["profile"].title()+" review", step,
                          {} if row["closed"] else states, row["start"]+60*limits["minutes"], limits.get("kind","unclassified"))


def responses(db, step):
    return {s for (s,) in db.execute("SELECT seat FROM tasks WHERE step=? AND state='received'", (step,))}


def participants(db, r):
    if not r["stage"]:
        return {s for s in SEATS if r["seats"][s]["route"] != "omitted"}
    return responses(db, r["steps"][r["stage"]-1])


def status(root):
    with access(root) as (db, r):
        return dict(run=r["id"], accounts=r.get("accounts",{}), host=r["host"], profile=r["profile"], routes=r["seats"],
                    mode=r["mode"], step=r["step"], closed=r["closed"], sessions=r["sessions"],
                    eligible=sorted(participants(db, r)), started=utc(r["start"]),
                    deadlines={s: utc(r["start"] + deadline) for s, deadline in r["offsets"].items()},
                    seconds_left=max(0, int(r["due"]-time.time())), report_due=utc(r["start"]+60*r["minutes"]),
                    tasks=[dict(seat=s, step=p, state=v, issued=utc(t),
                                elapsed_s=round(end-t, 1) if end else None,
                                digest=sha(b) if b else None, meta=json.loads(meta) if meta else None)
                           for s,p,v,t,end,b,meta in db.execute(
                               "SELECT seat,step,state,issued,ended,receipt,meta FROM tasks ORDER BY issued")],
                    audit=[[utc(t), a, info] for t,a,info in db.execute("SELECT * FROM audit")])


def check_step(r, step):
    require(step == r["step"], "Step mismatch. Use status before continuing.")
    require(time.time() < r["due"], "Step expired. Advance or close, with omissions if necessary.")


def folder(root, seat):
    directory = root / seat
    require(directory.is_dir() and directory.resolve() == directory, "Invalid seat directory.")
    return directory


def prepare(root, args):
    extra = settings.assigned(args.extra)
    base = Path(args.brief).read_text(encoding="utf-8-sig").strip()
    require(base, "Empty brief.")
    step, result = args.step, {}
    with access(root, True) as (db, r):
        check_step(r, step)
        require(not db.execute("SELECT 1 FROM tasks WHERE step=?", (step,)).fetchone(),
                "Batch already issued. Do not resend.")
        prompts = json.loads(r["prompts"])
        require(set(extra) <= participants(db, r), "Extra input for an inactive seat.")
        batch = []
        for s in sorted(participants(db, r)):
            spec = r["seats"][s]
            route = spec["route"]
            home = folder(root, s)
            packet, out = home / (step+".md"), home / (step+".done.md")
            require(all(not p.exists() and not p.is_symlink() for p in (packet, out)), "Stale files.")
            key = f"{r['id']}-{s}-{step}-{uuid.uuid4().hex[:8]}"
            facts = base
            if s in extra:
                facts += "\n\n" + Path(extra[s]).read_text(encoding="utf-8-sig").strip()
            delivery = ("Return the entire report in your final message." if route == "cli" else
                        f"Save the entire report with a temporary file and rename to {out}. "
                        "If you cannot write, return the exact full report in your final message.")
            autonomy = prompts.get(spec.get("harness", "solo"), "")
            text = (f"# Assignment {key}\n\nFinish before {utc(r['due']-30)}. "
                    f"Your private folder is {home}.\n\n" + prompts["common"] + "\n\n"
                    + autonomy + "\n\n" + prompts[step] + "\n\n## Authorized material\n\n" + facts
                    + "\n\n## Delivery\n\n" + delivery
                    + f" End the report with this exact line and stop.\n\nEND {key}\n")
            batch.append((s, key, packet, text))
            result[s] = dict(route=route, deadline=utc(r["due"]), handle=r["sessions"].get(s))
            if route != "cli":
                result[s]["message"] = f"Read your assignment at {packet}. Complete it once and stop."
        for s, key, packet, text in batch:
            with packet.open("x", encoding="utf-8", newline="\n") as file:
                file.write(text)
            db.execute("INSERT INTO tasks VALUES(?,?,?,?,?,'issued',NULL,NULL,NULL)",
                       (s, step, key, time.time(), text))
        audit(db, "prepare", step)
    return result


def accept(db, r, row, data, meta):
    check_step(r, row["step"])
    require(0 < len(data) <= REPORT_LIMIT, "Missing or oversized report.")
    lines = data.decode("utf-8-sig").strip().splitlines()
    if len(lines) >= 4 and lines[0].startswith("```") and lines[-1].strip() == "```":
        lines = lines[1:-1]
    require(len(lines)>1 and any(l.strip() for l in lines[:-1]) and lines[-1].strip() == "END " + row["key"], "Wrong or missing end marker.")
    require(db.execute("UPDATE tasks SET state='received',ended=?,receipt=?,meta=? "
                       "WHERE key=? AND state IN ('issued','running')",
                       (time.time(), data, json.dumps(meta), row["key"])).rowcount == 1,
            "Already finalized.")
    audit(db, "receive", row["key"])


def manual(root, args):
    with access(root, True) as (db, r):
        check_step(r, args.step)
        if args.command == "bind":
            seat = args.seat
            require(r["seats"][seat]["route"] in ("native", "desktop", "handoff"), "Only external handoffs need bind.")
            require(r["stage"] == 0 and args.handle.strip() and len(args.handle)<250,
                    "Bind once during the first step, by actual child/session ID or unique window anchor.")
            require(db.execute("SELECT 1 FROM tasks WHERE step=? AND seat=?", (args.step,seat)).fetchone(),
                    "Prepare the first step first.")
            db.execute("INSERT INTO sessions VALUES(?,?)", (seat, args.handle))
            audit(db, "bind", seat)
            return {"bound": seat}
        received, pending = [], {}
        for row in db.execute("SELECT * FROM tasks WHERE step=? AND state='issued'", (args.step,)).fetchall():
            s = row["seat"]
            if r["seats"][s]["route"] == "cli":
                continue
            file = folder(root,s) / (args.step + ".done.md")
            if s not in r["sessions"]:
                pending[s] = "Unbound session"
            elif not file.is_file() or file.is_symlink() or file.stat().st_size > REPORT_LIMIT:
                pending[s] = "No usable return"
            else:
                try:
                    accept(db, r, row, file.read_bytes(), {"source": r["seats"][s]["route"]})
                    received.append(s)
                except (ValueError, UnicodeError) as ex:
                    pending[s] = str(ex)
        return {"received": received, "pending": pending}


def live(root, key):
    with access(root) as (db, r):
        return not r["closed"] and bool(db.execute(
            "SELECT 1 FROM tasks WHERE key=? AND state='running' AND step=?", (key,r["step"])).fetchone())


def supervise(root, row, spec, handle, due):
    s, step, key = row["seat"], row["step"], row["key"]
    try:
        home = folder(root,s)
        path = home / (step + ".md")
        require(not path.is_symlink() and path.read_text(encoding="utf-8") == row["packet"],
                "Assignment changed after issue.")
        sid, report, meta = clients.run_cli(spec, step, home, handle, due,
                                             lambda: live(root, key))
        with access(root, True) as (db, r):
            if not handle:
                db.execute("INSERT INTO sessions VALUES(?,?)", (s, sid))
            accept(db, r, row, report.encode("utf-8"), meta)
        return s, "received"
    except Exception as error:
        # Don't echo provider stderr, customer content or decoded event data.
        msg = str(error)[:240] if type(error) is ValueError else type(error).__name__
        with access(root) as (db, _):
            if db.execute("UPDATE tasks SET state='failed',ended=?,meta=? WHERE key=? AND state='running'",
                          (time.time(), json.dumps({"error":msg}), key)).rowcount:
                audit(db, "failed", s+" "+step)
        return s, "failed: "+msg


def batch(root, args):
    step = args.step
    with access(root, True) as (db, r):
        check_step(r, step)
        jobs = []
        for row in db.execute("SELECT * FROM tasks WHERE step=? AND state='issued'", (step,)).fetchall():
            s = row["seat"]
            spec = r["seats"][s]
            if spec["route"] != "cli":
                continue
            handle = r["sessions"].get(s)
            require(bool(handle) == bool(r["stage"]), "Invalid session continuity.")
            db.execute("UPDATE tasks SET state='running' WHERE key=?", (row["key"],))
            jobs.append((root, dict(row), spec, handle, r["due"]-5))
        require(jobs, "No unclaimed CLI assignments. Never duplicate a dispatch.")
        audit(db, "dispatch", step+" "+"".join(job[1]["seat"] for job in jobs))
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(pool.map(lambda job: supervise(*job), jobs))


def change(root, args):
    with access(root, True) as (db, r):
        step = r["step"]
        require(args.step == step and args.reason.strip(), "Specify current step and reason.")
        if args.command == "exclude":
            require(db.execute("UPDATE tasks SET state='excluded' WHERE step=? AND seat=? AND state='received'",
                               (step,args.seat)).rowcount, "No current receipt to exclude.")
            audit(db, "exclude", args.seat+" "+step+" "+args.reason)
            return {"excluded": args.seat}
        accepted = responses(db,step)
        missing = sorted(participants(db,r) - accepted)
        require(not missing or args.partial, "Explain omissions and add --partial.")
        if args.command == "advance":
            i = r["stage"]+1
            require(i < len(r["steps"]), "Final step reached. Close the run.")
            next_step = r["steps"][i]
            require(time.time() < r["start"] + r["offsets"][next_step], "Next step expired. Close the run.")
            require(len(accepted) >= (1 if next_step == "review" else 2), "Too few returns. Close instead.")
            db.execute("UPDATE run SET stage=?", (i,))
        else:
            db.execute("UPDATE run SET closed=?", (args.reason,))
            next_step = "closed"
        db.execute("UPDATE tasks SET state='missing',ended=? WHERE step=? AND state IN ('issued','running')",
                   (time.time(), step))
        audit(db, args.command, step+" missing="+",".join(missing)+" "+args.reason)
        return {"next":next_step,"omitted":missing}


def main():
    if sys.argv[1:2] == ["dashboard"]:
        sys.argv[1] = "rates"
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command, help_text in [
        ("setup", "Inspect providers, save the active set and check account meters"),
        ("playbook", "View or refresh local provider recipes and capabilities"),
        ("discover", "List local paths, optional CLI choices and official reference coverage"),
        ("demo", "See a synthetic example without contacting providers"),
        ("connections", "Read local connections and advisory balancing"),
        ("plan", "Inspect the proposed routes without sending prompts"),
        ("init", "Create a private ledger without sending prompts"),
        ("prepare", "Create one packet per eligible juror"),
        ("bind", "Record a native or desktop conversation ID"),
        ("collect", "Freeze approved manual reports"),
        ("batch", "Dispatch each pending CLI seat once, only with --live"),
        ("read", "Read a frozen report"),
        ("status", "Show session and routing metadata"),
        ("exclude", "Mark a receipt unusable"),
        ("advance", "Seal this step and move to the next one"),
        ("close", "Stop accepting work and signal owned CLI jobs to exit"),
        ("usage", "Show private account windows and start/end changes"),
        ("rates", "Open Stackview for both skills (alias dashboard)"),
        ("accounting", "Inspect usage and prices separately from the benchmark"),
        ("benchmark", "Read local timing and model evidence without dispatch"),
        ("score", "Compare independently adjudicated claims"),
    ]:
        sub = commands.add_parser(command, help=help_text, allow_abbrev=False)
        if command == "connections":
            continue
        if command == "setup":
            import onboarding
            onboarding.arguments(sub)
            continue
        if command == "playbook":
            sub.add_argument("--sync", action="store_true",help="Refresh stale catalogs and public docs")
            sub.add_argument("--days",type=int,default=7)
            sub.add_argument("--force",action="store_true")
            sub.add_argument("--tool",action="append",default=[],help="Current host capability label only")
            sub.add_argument("--remember", action="append", default=[], metavar="SEAT=NOTE", help="Store a local, advisory routing observation")
            sub.add_argument("--learn",type=Path,help="Record a closed run's route outcomes")
            continue
        if command == "discover":
            sub.add_argument("--probe", action="store_true", help="Query trusted CLI help and catalogs")
            sub.add_argument("--docs", action="store_true", help="Check public provider reference pages")
            sub.add_argument("--choose", type=Path, help="Interactively save a new JSON configuration")
            continue
        if command == "init":
            activity.flags(sub)
        if command == "plan":
            sub.add_argument("--no-history",action="store_true",help="Do not save verification for Stackview")
        if command == "rates":
            sub.add_argument("--recover",type=Path,action="append",help="Preview offline recovery for an indexed run (repeatable)")
            sub.add_argument("--price-run",type=Path,help="Use a saved run’s dated price snapshot during recovery")
            sub.add_argument("--apply",action="store_true",help="Fill missing measurements in the private activity ledger")
            sub.add_argument("--kind",choices=activity.KINDS,help="Category for imported history")
            sub.add_argument("--index",type=Path,help="Import one closed review into private history")
            sub.add_argument("--project",type=activity.title)
            sub.add_argument("--title",type=activity.title)
            sub.add_argument("--include-history",action="store_true",help="Include private history in portable HTML")
            sub.add_argument("run", nargs="?", type=Path)
            sub.add_argument("--refresh", action="store_true", help="Fetch public prices and plan samples")
            sub.add_argument("--out", type=Path, help="Write portable HTML instead of serving locally")
            sub.add_argument("--no-browser", action="store_true")
            sub.add_argument("--billing", type=Path, default=billing.DEFAULT)
            sub.add_argument("--codex-log", type=Path)
            sub.add_argument("--agy-db", type=Path, help="Matching checkpointed Antigravity conversation")
            sub.add_argument("--usage", action="store_true", help="Read provider quota windows on opening")
            sub.set_defaults(supplement=[], max_age=30, prices=None, as_of=None)
            continue
        if command not in ("plan", "demo"):
            sub.add_argument("run", type=Path)
        if command in ("plan", "init"):
            settings.add_flags(sub)
        if command in ("accounting", "benchmark"):
            if command == "accounting":
                sub.add_argument("--billing", type=Path, help="Explicit profile for earlier runs")
                sub.add_argument("--prices", type=Path)
                sub.add_argument("--as-of", help="Snapshot date YYYY-MM-DD")
            for name in ("codex-log", "agy-db", "out"):
                sub.add_argument("--" + name, type=Path)
            sub.add_argument("--supplement", type=Path, action="append")
            sub.add_argument("--max-age", type=int, default=30)
            sub.set_defaults(format="json")
        if command in ("demo", "score"):
            sub.add_argument("--format", choices=["json", "markdown", "html"],
                             default="markdown" if command == "demo" else "json")
            sub.add_argument("--out", type=Path, help="Write a new file instead of stdout")
        if command == "batch":
            sub.add_argument("--live", action="store_true", required=True,
                             help="Authorize this step's billable CLI calls")
        if command == "init":
            sub.add_argument("--capture-usage", action="store_true", help="Read current account windows at init and close")
            sub.add_argument("--billing", type=Path, help="Private plan configuration, implies --capture-usage")
            sub.add_argument("--refresh", action="store_true", help="Fetch public rates and plan references at init")
            sub.add_argument("--rubric", type=Path, help="Add Markdown criteria after the blind pass")
            sub.add_argument("--started-at", type=int, help="Unix seconds at the start of preflight.")
        if command not in ("plan", "init", "status", "score", "demo", "benchmark", "accounting", "usage"):
            sub.add_argument("step", choices=STEPS)
        if command in ("bind","read","exclude"):
            sub.add_argument("seat",choices=SEATS)
        if command == "bind":
            sub.add_argument("handle")
        if command == "prepare":
            sub.add_argument("brief",type=Path)
            sub.add_argument("--extra",action="append",default=[],metavar="SEAT=FILE")
        if command in ("advance","close","exclude"):
            sub.add_argument("reason")
        if command in ("advance","close"):
            sub.add_argument("--partial",action="store_true")
    args = parser.parse_args()
    cmd = args.command
    if cmd == "connections":
        return emit(connections.summary())
    if cmd == "setup":
        return emit(onboarding.setup(args))
    if cmd == "playbook":
        return emit(playbook.play(args, status(args.learn.resolve()) if args.learn else None))
    if cmd == "discover":
        return emit(capabilities.discover(args))
    if cmd == "demo":
        return report.output(report.demo(), args, demo=True)
    if cmd in ("plan", "init"):
        cfg = settings.resolve(args)
        accounts = connections.selection()
        routes = clients.plan(cfg)
        connections.check(accounts, [s for s,v in routes.items() if v["route"]!="omitted"])
        count = sum(v["route"] != "omitted" for v in routes.values())
        if args.verify and not getattr(args,"no_history",False):
            verification.save(routes)
        if cmd == "plan":
            return emit(dict(host=cfg.host, mode=cfg.mode, profile=cfg.profile, routes=routes,
                             minutes=cfg.minutes, steps=cfg.steps, live_calls=0,
                             max_assignments=count * len(cfg.steps),
                             routes_available=bool(count) and all(
                                 v["route"] != "unavailable" for v in routes.values())))
    if cmd == "rates":
        import rates
        if args.apply or args.recover or args.price_run:
            require(args.recover and not any((args.run,args.index,args.refresh,args.usage,args.out)),
                    "Use rates --recover RUN [--apply] separately")
            require(len(args.recover)==1 or not (args.codex_log or args.agy_db),
                    "Explicit log paths require a single run")
            return emit([activity.recover(path.resolve(),access,status,args.apply,args.codex_log,args.agy_db,args.price_run)
                         for path in dict.fromkeys(args.recover)])
        if args.index:
            require(args.project,"Supply a project label for import")
            return emit(dict(indexed=activity.index(args.index.resolve(),access,status,args.project,
                                                     args.title,args.codex_log,args.agy_db,args.kind)))
        return rates.launch(args, access, status)
    root = args.run.expanduser().resolve()
    if cmd == "init":
        measured = args.capture_usage or args.billing or args.refresh
        plans = {}
        if measured:
            plans = billing.profile(args.billing) if args.billing else connections.plans()
        result = init(root, args, cfg, routes)
        if measured:
            billing.start(root, result, plans, args.refresh)
            result = status(root)
            result["usage"] = billing.usage(root)
        return emit(result)
    if cmd == "status":
        return emit(status(root))
    if cmd == "usage":
        return emit(billing.usage(root))
    if cmd in ("benchmark", "accounting"):
        with access(root) as (db, _):
            keys = {(s, p): key for s, p, key in db.execute("SELECT seat,step,key FROM tasks")}
        plans, sources = {}, {}
        if cmd == "accounting":
            folder = root/"private"
            if (folder/"usage-start.json").exists():
                saved = telemetry.load(folder/"usage-start.json")
                plans, sources = saved["plans"], saved["sources"]
                rates = sources.get("rates",{})
                if not args.prices and rates.get("as_of"):
                    args.prices, args.as_of = folder/"prices.json", rates["as_of"]
            if args.billing:
                plans = billing.profile(args.billing)
        emit_data = telemetry.benchmark(status(root), keys, args)
        if cmd == "accounting" and (plans or sources):
            emit_data.update(plans=billing.summarize(emit_data["tasks"], plans, sources),
                             sources=sources, allocation_note="Full-utilization scenarios only. No inferred overage or invoice.")
            if (folder/"usage-start.json").exists() and (folder/"usage-end.json").exists():
                usage = billing.usage(root)
                billing.check_intervals(emit_data["plans"],usage)
        return report.output(emit_data, args)
    if cmd in ("prepare","batch","bind","collect","advance"):
        run = status(root)
        connections.check(run["accounts"], [s for s,v in run["routes"].items() if v["route"]!="omitted"])
    if cmd == "prepare":
        return emit(prepare(root,args))
    if cmd == "batch":
        results = batch(root,args)
        emit(results)
        if any(v!="received" for v in results.values()):
            sys.exit(2)
        return
    if cmd in ("bind","collect"):
        return emit(manual(root,args))
    if cmd in ("advance","close","exclude"):
        result = change(root,args)
        if cmd == "close":
            activity.best_effort(activity.index,root,access,status)
        if cmd == "close" and (root/"private"/"usage-start.json").is_file():
            billing.finish(root,status(root))
            result["usage"] = billing.usage(root)
        return emit(result)
    with access(root) as (db, r):
        if cmd == "read":
            row = db.execute("SELECT receipt FROM tasks WHERE step=? AND seat=?",
                             (args.step,args.seat)).fetchone()
            require(row and row[0], "No receipt for this assignment.")
            sys.stdout.buffer.write(row[0])
        else:
            stages = {step: len(responses(db,step)) for step in STEPS}
            card = scores(root / "private" / "findings.csv", responses(db,"review"), stages)
            subjective = judgments.summarize(root / "private" / "judgments.csv", responses(db, "review"))
            if subjective:
                card["judgments"] = subjective
            return report.output(card, args)


if __name__ == "__main__":
    try:
        if sys.argv[1:2] in (["dashboard"],["rates"]):
            main()
        else:
            with connections.pinned():
                main()
    except (ValueError, OSError, sqlite3.Error, csv.Error) as exc:
        sys.exit(str(exc))
