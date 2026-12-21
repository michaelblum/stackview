"""Private provider selection and optional short-lived account observations."""
import json
import os
from datetime import datetime, timezone
import re
import tempfile

import billing
import connections
import clients
import meters
import settings
from scorecard import require

GUIDES = {
    "A": ("Claude Code /usage", "https://claude.ai/settings/usage"),
    "B": ("agy usage --json or interactive /usage", "https://antigravity.google/docs/cli/commands/usage/"),
    "C": ("Codex account/rateLimits/read or /status", "https://chatgpt.com/codex/settings/usage"),
}


def write(name, data):
    if name in connections.SCOPED:
        return connections.write(name,data)
    raw_write(name,data)


def raw_write(name, data):
    home = settings.HOME
    home.mkdir(parents=True, mode=0o700, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=home)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, allow_nan=False)
        os.replace(tmp, home/name)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def save(providers, keep_observations=False):
    seats = settings.selected(providers)
    write("providers.json", [settings.PROVIDERS[s] for s in seats])
    if not keep_observations:
        write("observations.json", {})


def use_auto(tools):
    seats = settings.candidates(tools)
    require(seats,"No provider detected. Verify the host tools and executable search path.")
    write("providers.json",dict(auto=True,host_tools=[settings.PROVIDERS[s] for s in tools]))
    return seats


def inventory():
    paths = settings.detected()
    native = settings.native_tools()
    return dict(auto=settings.automatic(),cli=[settings.PROVIDERS[s] for s in paths],
                host=[settings.PROVIDERS[s] for s in native])


CHARTS = ("grouped","line","stacked","table")


def preferences():
    path = settings.HOME/"dashboard.json"
    if path.is_file() and not path.is_symlink() and path.stat().st_size < 2048:
        try:
            value=json.loads(path.read_text())
            if isinstance(value,dict) and value.get("theme") in ("dark","light","system") and type(value.get("poll")) is bool:
                result = dict(theme=value["theme"],poll=value["poll"])
                if value.get("chart") in CHARTS:
                    result["chart"] = value["chart"]
                return result
        except (ValueError,OSError):
            pass
    return dict(theme="system",poll=True)


def recent():
    file = settings.HOME/"observations.json"
    if file.is_symlink() or (file.exists() and file.stat().st_size > 65536):
        return {}
    now = datetime.now(timezone.utc)
    valid = {}
    for seat, readings in connections.scoped("observations.json").items():
        for label, w in readings.items():
            if (0 <= (now-datetime.fromisoformat(w["at"])).total_seconds() < 900
                    and (not w["reset"] or datetime.fromisoformat(w["reset"]) > now)):
                valid.setdefault(seat,{})[label] = w
    return valid


def record(seat, label, remaining, reset, source):
    require(re.fullmatch(r"[a-zA-Z0-9 ()_.-]{1,64}",label) and label.strip(), "Use the window name only")
    require(source in ("dashboard","user"), "Identify the observation source")
    if reset:
        stamp = datetime.fromisoformat(reset.replace("Z","+00:00"))
        require(stamp.tzinfo is not None and stamp > datetime.now(timezone.utc),
                "Enter a future reset with explicit timezone")
        reset = stamp.isoformat()
    require(remaining is not None or reset, "Missing window reading")
    entry = dict(at=meters.now(), source=source, reset=reset)
    if remaining is not None:
        entry.update(meters.window(100-remaining,reset))
    values = recent()
    values.setdefault(seat,{})[label] = entry
    write("observations.json",values)


def trend(row, history):
    """Keep the uninterrupted segment for each exact window, never across a refill."""
    if not row.get("reader") or not row.get("at"):
        return {}
    at = datetime.fromisoformat(row["at"])
    result = {}
    for key, w in row["windows"].items():
        if w.get("source") or w.get("reset_source") or not w["reset"]:
            continue
        old = history.get(key, {})
        points = old.get("points", [])
        # Time-only labels can repeat on another day.
        horizon = 5 if re.search("session|five.hour|300min|5.hour", key, re.I) else 168
        if old.get("reader") != row["reader"] or old.get("reset") != w["reset"] or (
                points and points[-1][1] > w["used_pct"]):
            points = []
        points = [p for p in points if 0 < (at-datetime.fromisoformat(p[0])).total_seconds() < horizon*3600]
        points.append([row["at"],w["used_pct"]])
        result[key] = dict(reader=row["reader"],reset=w["reset"],points=points[-240:])
    return result


def load_balances():
    return connections.scoped("balances.json")


def plan_key(plan):
    # Comparison drafts never reach the saved profile.
    return [plan.get(k) for k in ("type","plan","reference","monthly_usd","weekly_usd")]


SCOPES = ("Unspecified","Full","Weekly","5-hour","Fable")


def record_bank(seat,count,scope,expiry):
    require(type(count) is int and 0 <= count <= 9999 and scope in SCOPES,"Invalid reset count or scope")
    end = None
    if expiry:
        stamp = datetime.fromisoformat(expiry.replace("Z","+00:00"))
        require(stamp.tzinfo is not None and stamp > datetime.now(timezone.utc) and count,
                "Use a future expiry with explicit timezone and positive count")
        end = int(stamp.timestamp())
    store = load_balances()
    entry = dict(at=meters.now(),count=count,scope=scope,expires=end,source="Dashboard observation")
    store.setdefault(seat,{})["_observation"] = entry
    write("balances.json",store)
    return entry


def mark(seat, window=None):
    """Explicitly close a meter segment. This never contacts a provider."""
    store = load_balances()
    previous = store.setdefault(seat,{})
    events = previous.get("_events",[])
    if window is None:
        previous.clear()
        reason = "Plan changed"
    else:
        require(window in previous and not window.startswith("_"),"Refresh the selected window first")
        previous.pop(window)
        reason = "Reset reported"
    previous.pop("_observation",None)
    previous["_events"] = [dict(at=meters.now(),window=window,reason=reason),*events][:24]
    write("balances.json",store)
    extra = recent()
    extra.pop(seat,None)
    write("observations.json",extra)


def remember(rows, include=False):
    import secrets
    try:
        store = load_balances()
        plans = connections.plans()
        for seat, row in rows.items():
            if not row.get("reader"):
                continue
            old = store.get(seat,{})
            events = old.get("_events",[])
            plan = plan_key(plans.get(settings.PROVIDERS[seat],{}))
            tier = row.get("tier") or old.get("_tier")
            # Removing a local price does not change the provider's quota window.
            plan_changed = settings.PROVIDERS[seat] in plans and old.get("_plan",plan) != plan
            changed = plan_changed or (old.get("_tier") and old["_tier"] != tier)
            version = old.get("_version") or secrets.token_hex(8)
            def event(reason, window=None):
                events.insert(0,dict(at=row["at"],reason=reason,window=window))
            if changed:
                event("Plan changed" if plan_changed else "Provider tier changed")
                version = secrets.token_hex(8)
                old = {}
            count = row.get("bank",{}).get("count",old.get("_bank"))
            if old.get("_bank") is not None and count is not None and count < old["_bank"]:
                # A lower count could also mean expiry. Avoid asserting redemption.
                event("Banked count decreased")
                old = {}
            row["plan_version"] = version
            current = trend(row,old)
            for name, item in current.items():
                prev = old.get(name,{})
                prior = prev.get("points",[])
                segment = prev.get("segment")
                if prior:
                    if prev["reader"] != item["reader"]:
                        event("Reader changed",name)
                    elif prev["reset"] != item["reset"]:
                        event("Reset time changed",name)
                    elif prior[-1][1] > item["points"][-1][1]:
                        event("Balance increased",name)
                    elif len(item["points"]) == 1 and prior[-1][0] != row["at"]:
                        event("Sampling gap",name)
                    else:
                        item["segment"] = segment or secrets.token_hex(8)
                item.setdefault("segment",secrets.token_hex(8))
                row["windows"][name]["segment"] = item["segment"]
            store[seat] = dict(current,_bank=count,_plan=plan,_tier=tier,_version=version,_events=events[:24])
            observation = old.get("_observation")
            if observation and not row.get("bank") and (
                    not observation["expires"] or observation["expires"] > datetime.now(timezone.utc).timestamp()):
                store[seat]["_observation"] = observation
                row["bank_observation"] = observation
            if include:
                row["forecast"] = {k:{str(h):forecast(k,v,h) for h in (1,6,24,168)} for k,v in current.items()}
                row["history"] = {k:v["points"] for k,v in current.items()}
                row["events"] = events[:24]
        if store:
            write("balances.json",store)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        for row in rows.values():
            row["history_error"] = True


def inspect(seats, include=True):
    accounts = connections.selection()
    rows = meters.capture(seats)
    connections.check(accounts,seats)
    for seat, row in rows.items():
        if accounts[settings.PROVIDERS[seat]] != "default":
            row["account"] = accounts[settings.PROVIDERS[seat]]
    extra = recent()
    for s, row in rows.items():
        row["command"], row["guide"] = GUIDES[s]
        values = row["windows"]
        for name,w in extra.get(s,{}).items():
            if name not in values and "used_pct" in w:
                values[name] = dict(w)
            elif name in values and not values[name]["reset"] and w["reset"]:
                values[name].update(reset=w["reset"],reset_source=w["source"],reset_at=w["at"])
        for w in values.values():
            w["remaining_pct"] = round(100-w["used_pct"],4)
        row["missing_resets"] = [k for k,w in values.items() if not w["reset"]]
        if not values:
            row["next"] = "Check account and official usage view. Ask for private sign-in if needed."
        elif row["missing_resets"]:
            row["next"] = "Check these windows independently. Leave unpublished reset times unknown."
        if not row.get("reader") and values:
            row["status"] = "supplemented"
    remember(rows,include)
    return rows


def arguments(p):
    p.add_argument("--auto",action="store_true",help="Enable automatic provider discovery")
    p.add_argument("--host-tool",action="append",default=[],help="Verified native or MCP route (repeatable with --auto)")
    p.add_argument("--providers", help="Comma-separated provider names, one to three")
    p.add_argument("--save",action="store_true",help="Save selection and clear temporary observations")
    p.add_argument("--usage",action="store_true",help="Read selected account windows")
    p.add_argument("--banked",type=int,help="Reset count verified in account settings")
    p.add_argument("--scope",choices=SCOPES)
    p.add_argument("--expires",help="Earliest banked expiry with timezone")
    p.add_argument("--window",help="Exact window label for a supplementary reading")
    p.add_argument("--remaining",type=float,help="Observed percent remaining")
    p.add_argument("--reset",help="ISO 8601 date & time with explicit UTC offset")
    p.add_argument("--source",choices=("dashboard","user"))
    p.add_argument("--clear-history",action="store_true",help="Forget selected accounts’ trends and observations")
    p.add_argument("--clear-observations",action="store_true")


def setup(args):
    saved = (settings.HOME/"providers.json").is_file()
    require(not args.host_tool or args.auto,"Use --host-tool with --auto")
    if args.auto:
        require(not (args.providers or args.save or args.clear_history or args.clear_observations or
                     any(x is not None for x in (args.window,args.remaining,args.reset,args.source,args.banked,args.scope,args.expires))),
                "Use automatic discovery separately from manual changes")
        seats = use_auto(settings.selected(args.host_tool) if args.host_tool else settings.native_tools())
    elif args.providers is not None:
        seats = settings.selected(args.providers.split(","))
    else:
        seats = settings.candidates() if settings.automatic() else settings.enabled()
    require(not args.save or args.providers, "Specify --providers before saving")
    if any(x is not None for x in (args.banked,args.scope,args.expires)):
        require(len(seats)==1 and seats[0] in settings.enabled() and not any((
            args.save,args.clear_history,args.clear_observations,args.window,args.source,args.reset,
            args.remaining is not None)), "Use a separate command for one active reset balance")
        record_bank(seats[0],args.banked,args.scope or "Unspecified",args.expires)
    if any(x is not None for x in (args.window,args.remaining,args.reset,args.source)):
        require(not args.save and not args.clear_observations and len(seats)==1 and args.window
                and args.source and seats[0] in settings.enabled(), "Select one enabled provider, window and source")
        record(seats[0],args.window,args.remaining,args.reset,args.source)
    if args.clear_history:
        write("balances.json",{})
        write("observations.json",{})
    if args.save:
        save(args.providers.split(","))
    elif args.clear_observations:
        write("observations.json",{})
        store = load_balances()
        for item in store.values():
            item.pop("_observation",None)
        write("balances.json",store)
    plans = connections.plans()
    result = {}
    for s in seats:
        name = settings.PROVIDERS[s]
        path = clients.discover(settings.BINARIES[s])
        profile = plans.get(name,{})
        result[name] = dict(executable=path, billing=profile.get("type","unknown"),
                            plan=profile.get("plan"),usage_view=GUIDES[s][0],guide=GUIDES[s][1])
    return dict(discovery=inventory(),configured=saved or args.save or args.auto,selection_saved=args.save or args.auto,providers=result,
                accounts=inspect(seats, False) if args.usage else {},
                next_step="Check active accounts and gaps in usage." if seats else
                "No provider found on PATH. Inspect native and MCP routes and register verified ones with --auto --host-tool.")


def reset_instant(value, at, horizon):
    """Normalize explicit offset timestamps or unambiguous zoned CLI labels."""
    from datetime import timedelta
    from zoneinfo import ZoneInfo
    if type(value) in (float,int):
        end = datetime.fromtimestamp(value,timezone.utc)
    elif isinstance(value,str) and re.match(r"^\d{4}-\d\d-\d\dT",value):
        end = datetime.fromisoformat(value.replace("Z","+00:00"))
    else:
        m = re.fullmatch(r"(?:(\w{3}) (\d{1,2}) at )?(\d{1,2})(?::(\d\d))?\s*([ap]m) \(([A-Za-z_/+-]+)\)",str(value),re.I)
        if not m:
            return None
        month,day,hour,minute,half,zone = m.groups()
        if not 1 <= int(hour) <= 12 or (not month and horizon > 5):
            return None
        local = at.astimezone(ZoneInfo(zone))
        date = local.date()
        if month:
            number = "jan feb mar apr may jun jul aug sep oct nov dec".split().index(month.lower())+1
            date = date.replace(year=date.year+int(number<date.month),month=number,day=int(day))
        end = datetime(date.year,date.month,date.day,int(hour)%12+12*(half.lower()=="pm"),
                       int(minute or 0),tzinfo=local.tzinfo)
        if not month and end <= local:
            end += timedelta(days=1)
        if end.utcoffset()!=end.replace(fold=1).utcoffset():
            return None
    if end.tzinfo and 0 < (end-at).total_seconds() <= horizon*3600:
        return end.astimezone(timezone.utc)


def forecast(name, series, lookback):
    """Extrapolate one uninterrupted segment from its last measurement."""
    try:
        points = series["points"]
        at = datetime.fromisoformat(points[-1][0])
        used = points[-1][1]
        horizon = 5 if re.search("session|five.hour|300min|5.hour",name,re.I) else 168
        end = reset_instant(series["reset"],at,horizon)
        if not end or not 0 <= used <= 100:
            return {}
        hours = (end-at).total_seconds()/3600
        result = dict(reset=end.isoformat(),pace=(100-used)/hours)
        recent = [(datetime.fromisoformat(t),v) for t,v in points
                  if 0 <= (at-datetime.fromisoformat(t)).total_seconds() <= lookback*3600]
        span = (at-recent[0][0]).total_seconds()/3600
        if len(recent)<3 or span<0.25 or any(a>=b or u>v for (a,u),(b,v) in zip(recent,recent[1:])):
            return result
        rate = (used-recent[0][1])/span
        result.update(rate=rate,minutes=round(span*60),samples=len(recent))
        if rate>0:
            from datetime import timedelta
            result["left"] = max(0,100-used-rate*hours)
            if rate > result["pace"]:
                result["empty"] = (at+timedelta(hours=(100-used)/rate)).isoformat()
        return result
    except (KeyError,ValueError,OverflowError,TypeError,IndexError,OSError):
        return {}
