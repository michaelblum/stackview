"""Local account aliases. A selection is an attribution choice, never a login."""
from contextlib import contextmanager
from datetime import datetime, timezone
from contextvars import ContextVar
import json
import os
import secrets
import re
import settings
from scorecard import require

FILE = "connections.json"
SCOPED = {"billing.json", "verification.json", "observations.json", "balances.json"}


@contextmanager
def locked():
    home = settings.HOME
    home.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (home/".connections.lock").open("a") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def registry():
    path = settings.HOME/FILE
    require(not path.is_symlink(), "Unsafe connections file")
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        require(data["version"] == 1, "Unsupported connections version")
        return data
    return dict(version=1, revision=0, profiles=[
        dict(provider=p, id="default", label="Default", group="General", active=True,
             advisory=True, archived=False) for p in settings.PROVIDERS.values()])


_revision = ContextVar("connection_revision", default=None)


@contextmanager
def pinned():
    """Reject writes if another dashboard changed attribution during an operation."""
    token = _revision.set(registry()["revision"])
    try:
        yield _revision.get()
    finally:
        _revision.reset(token)


def selection(data=None):
    return {p["provider"]:p["id"] for p in (data or registry())["profiles"] if p["active"]}


def check(expected, seats):
    current = selection()
    for seat in seats:
        name = settings.PROVIDERS[seat]
        require(expected.get(name,"default") == current[name], "Connection changed. Restore the run's original login and selection.")


def manage(body):
    import activity
    import onboarding
    with locked():
        data = registry()
        require(body["revision"] == data["revision"], "Reload Connections before editing")
        name, action = body["provider"], body["action"]
        require(name in settings.PROVIDERS.values(), "Unknown provider")
        profiles = [p for p in data["profiles"] if p["provider"] == name]
        item = next((p for p in profiles if p["id"] == body.get("id")),None)
        if action == "add":
            item = dict(provider=name,id=secrets.token_hex(8),active=False,archived=False)
            data["profiles"].append(item)
        require(item is not None, "Unknown connection")
        if action in ("add","edit"):
            label, group = body["label"].strip(), body["group"].strip()
            for value in (label,group):
                require(re.fullmatch(r"[\w][\w .-]{0,31}",value), "Use a short alias or group without contact details")
            require(type(body["advisory"]) is bool, "Invalid preference")
            require(all(p is item or label.casefold()!=p["label"].casefold() for p in profiles), "Alias already used")
            item.update(label=label, group=group, advisory=body["advisory"])
        elif action == "select":
            require(body.get("confirmed") is True and not item["archived"], "Confirm provider login first")
            require(not any(name in row["states"] for row in activity.active()), "Finish active work before switching")
            for p in profiles:
                p["active"] = p is item
        elif action in ("archive","restore"):
            require(not item["active"], "Select another account first")
            item["archived"] = action == "archive"
        else:
            raise ValueError("Unknown action")
        data["revision"] += 1
        onboarding.raw_write(FILE,data)


def key(name, provider):
    return settings.seat(provider) if name in ("observations.json","balances.json") else provider


def read(name):
    path = settings.HOME/name
    require(name in SCOPED and not path.is_symlink(), "Unsafe profile file")
    if not path.exists():
        return {}
    limit = (2**20 if name=="balances.json" else 65536)
    require(path.stat().st_size <= limit, "Profile too large")
    result = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(result,dict), "Invalid profile")
    return result


def scoped(name):
    result = read(name)
    for p in registry()["profiles"]:
        if p["active"] and p["id"] != "default":
            k = key(name,p["provider"])
            result.pop(k,None)
            if name in p:
                result[k] = p[name]
    return result


def write(name, values):
    import onboarding
    with locked():
        data = registry()
        require(_revision.get() in (None,data["revision"]), "Connections changed during capture")
        base = read(name)
        updated = dict(base)
        dirty = False
        for p in data["profiles"]:
            if not p["active"]:
                continue
            k = key(name,p["provider"])
            if p["id"] == "default":
                updated.pop(k,None)
                if k in values:
                    updated[k] = values[k]
            elif p.get(name) != values.get(k):
                dirty = True
                p.pop(name,None)
                if k in values:
                    p[name] = values[k]
        if dirty:
            onboarding.raw_write(FILE,data)
        if updated != base or (not (settings.HOME/name).exists() and all(v=="default" for v in selection(data).values())):
            onboarding.raw_write(name,updated)


def plans():
    import billing
    return billing.validate(scoped("billing.json"))


def summary(enabled=None, now=None):
    import onboarding
    if enabled is None:
        enabled = [settings.PROVIDERS[s] for s in settings.enabled()]
    now = now or datetime.now(timezone.utc)
    data = registry()
    default = read("balances.json")
    rates = read("billing.json")
    rows, groups, tips = [], {}, []
    for p in data["profiles"]:
        name = p["provider"]
        base = p["id"] == "default"
        saved = default.get(settings.seat(name),{}) if base else p.get("balances.json",{})
        plan = rates.get(name,{}) if base else p.get("billing.json",{})
        row = {k:p[k] for k in ("provider","label","id","group","advisory","active","archived")}
        rows.append(row)
        windows = []
        row.update(plan=plan.get("plan") or plan.get("type") or saved.get("_tier"),windows=windows, enabled=name in enabled)
        for title, series in saved.items():
            if title.startswith("_") or not series.get("points"):
                continue
            at, used = series["points"][-1]
            forecast = onboarding.forecast(title,series,24)
            reset = forecast.get("reset")
            age = (now-datetime.fromisoformat(at)).total_seconds()
            fresh = bool(0 <= age <= 3600 and reset and datetime.fromisoformat(reset)>now)
            windows.append(dict(name=title, left=round(100-used,1), at=at, reset=reset,
                                fresh=fresh, risk=bool(fresh and forecast.get("empty")),
                                empty=forecast.get("empty") if fresh else None))
        windows.sort(key=lambda w:w["left"])
        if not (row["enabled"] and p["active"] and p["advisory"]) or plan.get("type")=="api":
            continue
        if not windows or not all(w["fresh"] for w in windows):
            continue
        groups.setdefault(p["group"].casefold(),[]).append(row)
    for group in groups.values():
        def headroom(r):
            return r["windows"][0]["left"]
        def risk(r):
            return any(w["risk"] for w in r["windows"])
        def title(r):
            label = "Claude Code" if r["provider"]=="claude" else r["provider"].capitalize()
            return label if r["label"]=="Default" else label+" · "+r["label"]
        high = max((r for r in group if not risk(r) and headroom(r)>=30),key=headroom,default=None)
        for low in group:
            if headroom(low)>20 and not risk(low):
                continue
            meter = low["windows"][0]
            msg = f'{title(low)} has {headroom(low):g}% left ({meter["name"]}).'
            if risk(low):
                pressured = next(w for w in low["windows"] if w["risk"])
                if pressured is meter:
                    msg += " At the recent pace, this allowance may run out before it resets."
                else:
                    msg += " Recent usage suggests a shortfall before reset ("+pressured["name"]+")."
            if high and headroom(high)-headroom(low)>=20:
                msg += f" Consider {title(high)} for compatible new work ({headroom(high):g}% minimum remaining)."
            tips.append(msg)
    return dict(revision=data["revision"], profiles=rows, advice=tips)


def cached(enabled):
    """Rebuild the dashboard from saved CLI windows without recording a sample."""
    import onboarding
    result = {}
    for seat, stored in scoped("balances.json").items():
        provider = settings.PROVIDERS.get(seat)
        if provider not in enabled or not isinstance(stored,dict):
            continue
        series = {k:v for k,v in stored.items() if not k.startswith("_") and v.get("points")}
        if not series:
            continue
        latest = max(v["points"][-1][0] for v in series.values())
        windows = {k:dict(used_pct=v["points"][-1][1],reset=v["reset"],at=v["points"][-1][0])
                   for k,v in series.items()}
        result[seat] = dict(source=provider,windows=windows,cached=True,at=latest,
                            reader=next(iter(series.values()))["reader"],tier=stored.get("_tier"),
                            history={k:v["points"] for k,v in series.items()},events=stored.get("_events",[]),
                            forecast={k:{str(h):onboarding.forecast(k,v,h) for h in (1,6,24,168)}
                                      for k,v in series.items()})
    return result
