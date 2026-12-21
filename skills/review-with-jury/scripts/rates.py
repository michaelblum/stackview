"""Local task history, account usage and billing. No model dispatch."""
import base64
import copy
import json
import os
from pathlib import Path
import secrets
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
import webbrowser

import settings
import connections
import activity
import analyst
import verification
import onboarding
import billing
import telemetry
from scorecard import require
from settings import PROVIDERS

# CodeBurn preset IDs and US prices adapted from src/plans.ts (MIT, notice in rates.html).
# The fourth entry maps to the local billing reader, independent of the preset name.
PRESETS = {
    "codex": [
        ("plus","ChatGPT Plus",20,"plus"), ("pro-100","ChatGPT Pro 100",100,"pro-100"),
        ("pro-200","ChatGPT Pro 200",200,"pro-200"), ("pro-500","ChatGPT Pro 500",500,"pro-500")],
    "claude": [
        ("claude-pro","Claude Pro",20,"claude-pro"), ("claude-max-5x","Claude Max 5x",100,"max-5x"),
        ("claude-max","Claude Ultra / Max 20x",200,"max-20x")],
    "antigravity": [
        ("google-ai-pro","Google AI Pro",19.99,None),
        ("google-ai-ultra-5x","Google AI Ultra 5x",99.99,None),
        ("google-ai-ultra-20x","Google AI Ultra 20x",199.99,None)]
}


def read_profile(path):
    require(not path.is_symlink(), "Choose a regular billing file")
    if path == settings.HOME/"billing.json":
        return connections.plans()
    return billing.profile(path) if path.exists() else {}


def persist(path, profile, expected):
    billing.validate(profile)
    require(read_profile(path) == expected, "Profile changed on disk. Restart the editor.")
    if path == settings.HOME/"billing.json":
        return connections.write("billing.json",profile)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        staged = Path(f.name)
        try:
            json.dump(profile, f, indent=2, allow_nan=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        except Exception:
            f.close()
            staged.unlink(missing_ok=True)
            raise
    try:
        os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)


def snapshot(args, access, status):
    root = args.run.expanduser().resolve() if args.run else None
    saved = {} if getattr(args,"index_only",False) else read_profile(args.billing.expanduser())
    sources, costs, turns = {}, {}, []
    calc = copy.copy(args)
    calc.command = "accounting"
    with tempfile.TemporaryDirectory() as temp:
        if root:
            folder = root/"private"
            if (folder/"usage-start.json").exists():
                sources = telemetry.load(folder/"usage-start.json").get("sources", {})
            calc.as_of = sources.get("rates", {}).get("as_of")
            if calc.as_of:
                calc.prices = folder/"prices.json"
        if args.refresh:
            current = billing.refresh(Path(temp), {}, comparisons=True)
            for k, v in current.items():
                if v["status"] != "unavailable" or k not in sources:
                    sources[k] = v
                else:
                    sources[k]["refresh_failed"] = True
            if current["rates"]["status"] == "snapshot":
                calc.prices, calc.as_of = Path(temp)/"prices.json", current["rates"]["as_of"]
        for key in billing.PLANS:
            row = sources.get(key, {})
            if row.get("status") == "community estimate" and not (
                    telemetry.fresh(row["updated"],21) and telemetry.fresh(row["week_ending"],28)):
                sources[key] = dict(status="expired")
        if root:
            with access(root) as (db, _):
                keys = {(s,p):k for s,p,k in db.execute("SELECT seat,step,key FROM tasks")}
            result = telemetry.benchmark(status(root),keys,calc)
            for row in result["tasks"]:
                turns.append(dict(provider=row["provider"],stage=row["step"],usd=row["estimated_usd"],
                                  peak_input=row.get("peak_input"),price_date=result.get("price_date"),
                                  verification=row.get("verification"),model=row["model"],basis=row.get("counter_source"),safe=not any(
                                      f!="no safe rate match" for f in row.get("warnings",[])),rates=row.get("per_million"),
                                  counts=row["counters"] if row["scope"]=="turn" else {}))
            for provider in PROVIDERS.values():
                rows = [r for r in result["tasks"] if r["provider"]==provider]
                values = [r["estimated_usd"] for r in rows if r["estimated_usd"] is not None]
                costs[provider] = dict(total=len(rows), priced=len(values),
                                       usd=sum(values) if values else None)
        if getattr(args,"index_only",False):
            return dict(turns=turns)
        history = activity.read() if not getattr(args,"out",None) or getattr(args,"include_history",False) else []
        if root:
            info = status(root)
            old = [r for r in history if r["run"]==info["run"]]
            if old:
                revised = activity.jury_rows(info,turns,old[0]["project"],old[0]["name"])
                for r in revised:
                    r["kind"] = old[0]["kind"]
                    earlier = next((o for o in old if o["provider"]==r["provider"] and o["stage"]==r["stage"]),{})
                    if earlier.get("tokens") is not None and r["tokens"] is None:
                        r.update(earlier)
                    elif earlier.get("recovered") and earlier.get("counts")==r["counts"]:
                        r["recovered"] = True
                history = [r for r in history if r["run"]!=info["run"]]+revised
        if getattr(calc,"prices",None) and telemetry.fresh(calc.as_of,30):
            try:
                catalog = telemetry.load(calc.prices)
                for r in history:
                    if r.get("safe") and r.get("usd") is None and r.get("tokens") is not None:
                        try:
                            r["usd"]=telemetry.estimate(catalog,r["provider"],r["model"],r["counts"])
                        except (KeyError,TypeError,ValueError):
                            pass
            except (OSError,ValueError):
                pass
    # Never embed prompts, session handles, provider identities or arbitrary URLs.
    fields = ("status","updated","week_ending","accounts","rechecking","weekly_equivalent_usd",
              "middle_half","as_of","refresh_failed")
    seats = settings.candidates() if settings.automatic() else settings.enabled()
    if not seats:
        seats = [s for s in PROVIDERS if PROVIDERS[s] in saved] or list(PROVIDERS)
    enabled = [PROVIDERS[s] for s in seats]
    saved = {name:v for name,v in saved.items() if name in enabled}
    if getattr(args,"out",None):
        turns = [row for row in turns if row["provider"] in enabled]
        costs = {name:v for name,v in costs.items() if name in enabled}
    windows = onboarding.inspect(seats) if getattr(args, "usage", False) else {}
    if getattr(args,"out",None):
        history = [r for r in history if r["provider"] in enabled]
    checks = {} if getattr(args,"out",None) else verification.latest(enabled)
    return dict(checks=checks,discovery=onboarding.inventory(),preferences=onboarding.preferences(),activity=history,enabled=enabled, saved=saved, presets=PRESETS, costs=costs, links=billing.PAGES, turns=turns, windows=windows,
                samples={k:{f:v[f] for f in fields if f in v} for k,v in sources.items() if k in billing.PAGES})


def render(data, token=""):
    refs = Path(__file__).resolve().parents[1]/"references"
    template = (refs/"rates.html").read_text(encoding="utf-8")
    # Bundle local assets into both the loopback editor and portable HTML.
    for filename in ("uPlot.LICENSE","uPlot.min.css","uPlot.iife.min.js","allowances.js","analyst.js","analyst.css"):
        template = template.replace("__"+filename+"__", (refs/filename).read_text(encoding="utf-8"))
    logo = (Path(__file__).resolve().parents[1]/"references/stackview.svg").read_bytes()
    template = template.replace("__STACKVIEW_ICON__","data:image/svg+xml;base64,"+base64.b64encode(logo).decode("ascii"))
    payload = json.dumps(dict(data,token=token),allow_nan=False).replace("<",r"\u003c")
    return template.replace("__JURY_DATA__",payload).encode()


def server(path, data):
    token = secrets.token_urlsafe(32)
    local = path == settings.HOME/"billing.json"

    def sync():
        if local:
            enabled = data.get("enabled",list(PROVIDERS.values()))
            state = connections.summary(enabled)
            if state["revision"] != data.get("connections",{}).get("revision",0):
                data.update(windows={},checks=verification.latest(enabled),
                            saved={k:v for k,v in read_profile(path).items() if k in enabled})
            data["connections"] = state
            if not data.get("windows"):
                data["windows"] = connections.cached(enabled)
    sync()
    class Editor(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, code, body=b"", mime="text/html; charset=utf-8"):
            self.send_response(code)
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Security-Policy",
                "default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host") != host or self.path != "/"+token:
                return self.reply(404)
            sync()
            return self.reply(200,render(data, token))

        def do_POST(self):
            with connections.pinned() as revision:
                self.post(revision)

        def post(self,revision):
            if (self.headers.get("Host") != host or self.path not in ("/analyst", "/connections", "/manage", "/save", "/remove-profile", "/usage", "/providers", "/boundary", "/bank", "/activity", "/preferences", "/scan", "/checks", "/active", "/category")
                    or self.headers.get("Origin") != "http://"+host
                    or self.headers.get("X-Editor") != token
                    or self.headers.get("Content-Type") != "application/json"):
                return self.reply(403)
            try:
                n = int(self.headers["Content-Length"])
                require(0 < n <= 16384, "Invalid size")
                body = json.loads(self.rfile.read(n))
                enabled = data.get("enabled", list(PROVIDERS.values()))
                if local and str(revision) != self.headers.get("X-Revision","0"):
                    return self.reply(409)
                if self.path == "/analyst":
                    require(local, "Use the default dashboard")
                    result = analyst.handle(body, enabled)
                    return self.reply(200,json.dumps(result,allow_nan=False).encode(),"application/json")
                if self.path in ("/manage","/connections"):
                    require(local, "Use the default dashboard")
                    if self.path == "/manage":
                        try:
                            connections.manage(body)
                        except ValueError as error:
                            return self.reply(400,str(error).encode(),"text/plain")
                    sync()
                    return self.reply(200,json.dumps(data["connections"]).encode(),"application/json")
                if self.path == "/preferences":
                    require(body["theme"] in ("dark","light","system") and type(body["poll"]) is bool,"Invalid preference")
                    chart = body.get("chart",onboarding.preferences().get("chart","grouped"))
                    require(chart in onboarding.CHARTS,"Invalid chart type")
                    data["preferences"]=dict(theme=body["theme"],poll=body["poll"],chart=chart)
                    onboarding.write("dashboard.json",data["preferences"])
                    return self.reply(204)
                if self.path == "/scan":
                    return self.reply(200,json.dumps(onboarding.inventory()).encode(),"application/json")
                if self.path == "/providers":
                    if "before" in body and (body["before"] != enabled or
                                             body.get("automatic") != settings.automatic()):
                        return self.reply(409)
                    if not settings.automatic() and settings.enabled() != settings.selected(enabled):
                        return self.reply(409)
                    if body.get("auto") is True:
                        seats = onboarding.use_auto(settings.native_tools())
                    else:
                        seats = settings.selected(body["providers"])
                        onboarding.save(body["providers"], keep_observations=True)
                    active = [PROVIDERS[s] for s in seats]
                    data.update(enabled=active,discovery=onboarding.inventory(),
                                windows={s:data["windows"].get(s,dict(source=PROVIDERS[s],windows={})) for s in seats},
                                saved={k:v for k,v in read_profile(path).items() if k in active})
                    return self.reply(204)
                if self.path == "/checks":
                    data["checks"] = verification.latest(enabled)
                    return self.reply(200,json.dumps(data["checks"]).encode(),"application/json")
                if self.path == "/category":
                    activity.classify(body["run"], body["kind"])
                    return self.reply(204)
                if self.path == "/active":
                    return self.reply(200,json.dumps(activity.active()).encode(),"application/json")
                if self.path == "/activity":
                    known = {(r["run"],r["stage"],r["provider"]):r for r in data.get("activity",[])}
                    latest = activity.read()
                    for r in latest:
                        old = known.get((r["run"],r["stage"],r["provider"]))
                        if old and old.get("usd") is not None and r.get("usd") is None:
                            r.update({k:old[k] for k in ("counts","tokens","usd","model","basis")})
                    data["activity"] = latest
                    return self.reply(200,json.dumps(latest).encode(),"application/json")
                if self.path == "/bank":
                    seat = settings.seat(body["provider"])
                    require(seat in settings.selected(enabled) and seat in settings.enabled(),"Inactive provider")
                    row = data["windows"][seat]
                    require(not row.get("bank"),"Use the provider reading")
                    entry = onboarding.record_bank(seat,body["count"],body["scope"],body["expiry"])
                    row["bank_observation"] = entry
                    return self.reply(200,json.dumps(entry).encode(),"application/json")
                if self.path == "/boundary":
                    seat = settings.seat(body["provider"])
                    require(seat in settings.selected(enabled) and seat in settings.enabled(),"Inactive provider")
                    window = body["window"]
                    require(window is None or (isinstance(window,str) and window in
                            data["windows"][seat].get("history",{})), "Unknown window")
                    onboarding.mark(seat,window)
                    data["windows"].pop(seat,None)
                    return self.reply(204)
                if self.path == "/usage":
                    seats = settings.selected(enabled)
                    if (settings.HOME/"providers.json").exists() and seats != settings.enabled():
                        return self.reply(409)
                    data["windows"] = onboarding.inspect(seats)
                    return self.reply(200,json.dumps(data["windows"]).encode(),"application/json")
                before = read_profile(path)
                if (body["before"] != data["saved"] or
                        {k:v for k,v in before.items() if k in enabled} != data["saved"]):
                    return self.reply(409)
                if self.path == "/remove-profile":
                    name = body["provider"]
                    require(name in enabled and name in data["saved"], "Unknown active profile")
                    remaining = {k:v for k,v in before.items() if k != name}
                    persist(path, remaining, before)
                    del data["saved"][name]
                    return self.reply(204)
                require(set(body["after"]) <= set(enabled), "Inactive provider")
                persist(path, {**before, **billing.validate(body["after"])}, before)
                if path.resolve() == (settings.HOME/"billing.json").resolve():
                    for name, profile in body["after"].items():
                        if onboarding.plan_key(before.get(name,{})) != onboarding.plan_key(profile):
                            seat = settings.seat(name)
                            data.get("windows",{}).pop(seat,None)
                            onboarding.mark(seat)
                data["saved"].update(body["after"])
            except (KeyError, ValueError, OSError, TypeError, RecursionError):
                return self.reply(400)
            return self.reply(204)

    class LocalServer(HTTPServer):
        def get_request(self):
            sock, addr = super().get_request()
            sock.settimeout(4)
            return sock, addr

    httpd = LocalServer(("127.0.0.1",0),Editor)
    host = "127.0.0.1:"+str(httpd.server_port)
    return httpd, "http://"+host+"/"+token


def launch(args, access, status):
    data = snapshot(args, access, status)
    if args.out:
        with open(args.out, "xb", opener=lambda path, flags: os.open(path,flags,0o600)) as f:
            f.write(render(data))
        return
    httpd, url = server(args.billing.expanduser(),data)
    with httpd:
        print("Local rates editor (Ctrl+C to stop)\n"+url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
