"""Local, single-user billing editor. No agent or authentication commands."""
import copy
import json
import os
from pathlib import Path
import secrets
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
import webbrowser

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
    return billing.profile(path) if path.exists() else {}


def persist(path, profile, expected):
    billing.validate(profile)
    require(read_profile(path) == expected, "Profile changed on disk. Restart the editor.")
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
    saved = read_profile(args.billing.expanduser())
    sources, costs = {}, {}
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
            for provider in PROVIDERS.values():
                rows = [r for r in result["tasks"] if r["provider"]==provider]
                values = [r["estimated_usd"] for r in rows if r["estimated_usd"] is not None]
                costs[provider] = dict(total=len(rows), priced=len(values),
                                       usd=sum(values) if values else None)
    # Never embed prompts, session handles, provider identities or arbitrary URLs.
    fields = ("status","updated","week_ending","accounts","rechecking","weekly_equivalent_usd",
              "middle_half","as_of","refresh_failed")
    return dict(saved=saved, presets=PRESETS, costs=costs, links=billing.PAGES,
                samples={k:{f:v[f] for f in fields if f in v} for k,v in sources.items() if k in billing.PAGES})


def render(data, token=""):
    template = (Path(__file__).resolve().parents[1]/"references/rates.html").read_text(encoding="utf-8")
    payload = json.dumps(dict(data,token=token),allow_nan=False).replace("<",r"\u003c")
    return template.replace("__JURY_DATA__",payload).encode()


def server(path, data):
    token = secrets.token_urlsafe(32)
    class Editor(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, code, body=b""):
            self.send_response(code)
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host") != host or self.path != "/"+token:
                return self.reply(404)
            return self.reply(200,render(data, token))

        def do_POST(self):
            if (self.headers.get("Host") != host or self.path != "/save"
                    or self.headers.get("Origin") != "http://"+host
                    or self.headers.get("X-Editor") != token
                    or self.headers.get("Content-Type") != "application/json"):
                return self.reply(403)
            try:
                n = int(self.headers["Content-Length"])
                require(0 < n <= 16384, "Invalid size")
                body = json.loads(self.rfile.read(n))
                if body["before"] != data["saved"]:
                    return self.reply(409)
                persist(path, body["after"], data["saved"])
                data["saved"] = body["after"]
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
