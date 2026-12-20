"""Private, advisory capability snapshots. Only built-in readers can issue commands."""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import capabilities
import clients
import settings
from scorecard import require

HOME = Path.home()/".config/review-with-jury"
REPOS = {"claude":"anthropics/claude-code", "codex":"openai/codex",
         "antigravity":"google-antigravity/antigravity-cli"}


def release(provider):
    repo = REPOS[provider]
    try:
        url = "https://api.github.com/repos/"+repo+"/releases/latest"
        request = urllib.request.Request(url, headers={"User-Agent":"review-with-jury"})
        with urllib.request.build_opener(capabilities.OfficialOnly).open(request, timeout=6) as res:
            tag = json.loads(res.read(2_000_000))["tag_name"]
        if re.fullmatch(r"[A-Za-z0-9_.+-]{1,96}", tag):
            return tag
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def fingerprint(binary):
    if not binary:
        return None
    file = Path(binary).resolve()
    info = file.stat()
    return hashlib.sha256(f"{file}:{info.st_size}:{info.st_mtime_ns}".encode()).hexdigest()


def survey(provider, binary):
    row = capabilities.inspect(provider, binary, True)
    row.pop("path", None)
    row["release"] = release(provider)
    row["release_url"] = "https://github.com/"+REPOS[provider]+"/releases"
    if binary:
        version = re.search(r"\b\d+\.\d+\.\d+(?:-[\w.-]+)?", capabilities.read(binary, "--version"))
        row["version"] = version[0] if version else None
        help_text = capabilities.read(binary, "exec", "--help") if provider=="codex" else capabilities.read(binary,"--help")
        row["features"] = sorted(set(re.findall(r"(?<![\w-])--[A-Za-z][\w-]{0,60}", help_text)))
    return row


def changes(old, new):
    diff = {}
    for key in ("version","release","features","models","efforts","documentation","usage_surface"):
        if old.get(key) != new.get(key):
            if key in ("features","models"):
                before, after = old.get(key,{}), new.get(key,{})
                diff[key] = dict(added=sorted(set(after)-set(before)), removed=sorted(set(before)-set(after)))
                if key == "models":
                    diff[key]["levels_changed"] = sorted(k for k in set(before)&set(after) if before[k]!=after[k])
            else:
                diff[key] = {"before":old.get(key),"after":new.get(key)}
    return diff


def read_cache(path):
    try:
        if path.is_file() and not path.is_symlink() and path.stat().st_size <= 4_000_000:
            state = json.loads(path.read_text(encoding="utf-8"))
            rows = state.get("providers")
            if (state.get("schema")==1 and isinstance(rows,dict) and set(rows)<=set(settings.PROVIDERS)
                    and all(isinstance(v,dict) and isinstance(v.get("checked"),int)
                            and isinstance(v.get("data"),dict) and isinstance(v.get("experience"),dict)
                            for v in rows.values())):
                return state
    except (OSError, ValueError, AttributeError):
        pass
    return {"schema":1, "providers":{}}


def store(path, state):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile("w",dir=path.parent,delete=False,encoding="utf-8") as temp:
        json.dump(state,temp,indent=2)
    try:
        os.replace(temp.name,path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def update(seat, old, binary, now, days, force):
    provider = settings.PROVIDERS[seat]
    identity = fingerprint(binary)
    same = old.get("fingerprint") == identity
    age = now-old.get("checked",0)
    if not force and same and old and 0 <= age < days*86400 and not old.get("stale"):
        return old, "cached"
    try:
        data = survey(provider,binary)
    except (OSError, ValueError, TypeError):
        data = {}
    prior = old.get("data",{})
    stale = []
    for key in ("release","documentation","models","features","version"):
        valid = data.get(key)
        if key=="documentation":
            valid = valid and valid.get("status")=="read"
        if not valid and (binary or key in ("documentation","release")):
            stale.append(key)
            if prior.get(key) and (same or key in ("documentation","release")):
                data[key] = prior[key]
    row = dict(data=data, recipe=old.get("recipe") if same else None, fingerprint=identity, checked=now, stale=stale,
               changes=changes(prior,data) if prior else {}, experience=old.get("experience",{}) if same else {})
    return row, "partial" if stale else "refreshed"


def play(args, history=None, directory=HOME):
    require(1 <= args.days <= 90, "Use a refresh period from 1 to 90 days")
    require(not args.force or args.sync, "Use --sync with --force")
    require(all(re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,60}",x) for x in args.tool),
            "Use short, non-sensitive host capability labels")
    file = directory/"playbook.json"
    state = read_cache(file)
    rows = state["providers"]
    now = int(time.time())
    actions = {}
    if args.sync:
        paths = {s:clients.discover(cmd) for s,cmd in settings.BINARIES.items() if s in settings.enabled()}
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = {s:pool.submit(update,s,rows.get(s,{}),path,now,args.days,args.force)
                    for s,path in paths.items()}
            for s,job in jobs.items():
                rows[s],actions[s] = job.result()
    if history:
        require(history["closed"], "Learn only from a closed review")
        for s, route in history["routes"].items():
            tasks = [t for t in history["tasks"] if t["seat"]==s]
            if not tasks or route["route"]=="omitted":
                continue
            require(s in rows, "Sync before recording experience")
            if route["route"]=="cli" and route.get("version") != rows[s]["data"].get("version"):
                actions[s]="version mismatch, ignored"
                continue
            outcome = "complete" if all(t["state"]=="received" for t in tasks) else "inspect before reuse"
            key = "/".join([history["host"],route["route"],route.get("harness","legacy")])
            rows[s]["experience"][key] = dict(result=outcome, steps=len(tasks), recorded=now)
    if args.remember:
        for seat, advice in settings.assigned(args.remember).items():
            require(seat in rows and len(advice)<=320 and advice.isprintable(),
                    "Sync first. Supply a short, non-sensitive observation.")
            rows[seat]["recipe"] = dict(note=advice, updated=now)
    if args.sync or history or args.remember:
        store(file,state)
    return dict(actions=actions, providers=rows, host_tools=sorted(set(args.tool)),
                guidance="Recheck live access. Review changes and stale fields before adapting a recipe.")
