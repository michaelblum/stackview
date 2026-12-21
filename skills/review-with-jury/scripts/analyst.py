"""Offline operations review. Never reads transcripts or dispatches a worker."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone, timedelta
import json
import math
import os
import re

import activity
import connections
import onboarding
import settings
from scorecard import require

DEFAULT = dict(provider="host", model="", effort="", minutes=5)
FILE = "analyst.json"


def validate(route, enabled):
    require(isinstance(route, dict) and route.keys() == DEFAULT.keys(), "Invalid analyst settings")
    require(route["provider"] in ["host", *enabled], "Choose an enabled provider")
    for key in ("model", "effort"):
        require(isinstance(route[key], str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/+-]{0,95}|", route[key]),
                "Use a model or effort identifier")
    require(type(route["minutes"]) is int and 1 <= route["minutes"] <= 60, "Choose 1–60 minutes")


def load():
    path = settings.HOME / FILE
    require(not path.is_symlink(), "Linked notebook")
    if not path.exists():
        return dict(route=DEFAULT, history=[])
    require(path.stat().st_size <= 500000, "Notebook too large")
    state = json.loads(path.read_text())
    require(isinstance(state, dict) and isinstance(state.get("history"), list), "Invalid notebook")
    validate(state["route"], settings.HOSTS)
    return state


def number(value):
    return type(value) in (float, int) and 0 <= value < 1e20 and math.isfinite(value)


def metrics(rows):
    returned = [r for r in rows if r.get("state") in ("received", "returned")]
    costs = [r["usd"] for r in returned if number(r.get("usd"))]
    durations = [r["seconds"] for r in rows if number(r.get("seconds"))]
    return dict(tasks=len(rows), returned=len(returned), priced=len(costs),
                usd=round(sum(costs), 6) if costs else None, timed=len(durations),
                seconds=round(sum(durations), 1) if durations else None,
                missingTokens=sum(not number(r.get("tokens")) for r in returned))


def report(rows, enabled, days=0, now=None):
    require(type(days) is int and days in (0, 7, 30), "Invalid interval")
    now = now or datetime.now(timezone.utc)
    work, groups, stages = [], defaultdict(list), defaultdict(list)
    for row in rows:
        if row.get("kind") != "work" or row["provider"] not in enabled:
            continue
        if days:
            try:
                issued = datetime.fromisoformat(row["issued"].replace("Z", "+00:00"))
                if not now - timedelta(days=days) <= issued <= now:
                    continue
            except (ValueError, TypeError):
                continue
        work.append(row)
        groups[row["provider"]].append(row)
        stages[row["skill"], row["stage"]].append(row)
    total = metrics(work)
    findings = []
    missing = total["returned"] - total["priced"]
    if missing:
        findings.append(["1 returned task lacks a price" if missing == 1 else f"{missing} returned tasks lack a price",
                         f'Token totals missing on {total["missingTokens"]} returns. Check recovered runs in Compare plans before estimating savings.'])
    gaps = len(work) - total["returned"]
    if gaps:
        findings.append(["1 task has no recorded return" if gaps == 1 else f"{gaps} tasks have no recorded return",
                         "Check interruptions and pending receipts before retrying. A missing return alone cannot establish failure."])
    ranked = sorted((dict(skill=k[0], stage=k[1], **metrics(v)) for k,v in stages.items()),
                    key=lambda x: (-(x["seconds"] or 0), x["skill"], x["stage"]))
    if ranked and total["seconds"]:
        first = ranked[0]
        share = round(first["seconds"] / total["seconds"] * 100)
        findings.append([f'{first["skill"]} · {first["stage"]} accounts for {share}% of measured worker time',
                         f'Timed tasks in this stage · {first["timed"]}. Check what changed in the output before shortening a review. Parallel work overlaps.'])
    return dict(at=now.isoformat(), days=days, enabled=sorted(enabled), runs=len({r["run"] for r in work}),
                total=total, providers={k:metrics(v) for k,v in groups.items()}, stages=ranked, findings=findings)


def handle(body, enabled):
    require(isinstance(body, dict), "Invalid request")
    op = body.get("action")
    require(op in ("read", "save", "pin", "clear", "daily") and
            set(body) <= {"action", "days", "route"}, "Unknown action")
    if op == "read":
        return update(body, enabled, op)
    with connections.locked():
        return update(body, enabled, op)


def update(body, enabled, op):
    state = load()
    current = report(activity.read(), enabled, body.get("days", 0))
    if op == "save":
        validate(body["route"], enabled)
        state["route"] = body["route"]
    if op == "clear":
        state["history"] = []
    if op in ("pin", "daily"):
        require(os.getenv("JURY_NO_HISTORY") != "1", "History disabled")
        entry = {k:current[k] for k in ("at", "enabled", "days", "runs", "total", "providers")}
        if op == "daily" and any(all(p[k] == entry[k] for k in ("days", "enabled"))
                                 and p["at"][:10] == entry["at"][:10] for p in state["history"]):
            op = "read"
        else:
            state["history"] = [entry, *state["history"][:29]]
    if op != "read":
        onboarding.raw_write(FILE, state)
    return dict(current=current, **state)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--days", type=int, choices=(0,7,30), default=0)
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--pin", action="store_true", help="Save a local aggregate checkpoint")
    group.add_argument("--daily", action="store_true", help="Pin at most once per UTC date and scope")
    args = cli.parse_args()
    enabled = [settings.PROVIDERS[k] for k in settings.enabled()]
    action = "daily" if args.daily else "pin" if args.pin else "read"
    print(json.dumps(handle(dict(action=action, days=args.days), enabled), indent=2))
