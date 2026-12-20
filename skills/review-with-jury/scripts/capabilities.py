"""Trusted local surface discovery and optional public documentation checks."""
import json
from pathlib import Path
import re
import subprocess
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

import clients
import settings
from scorecard import require

DOCS = {
    "claude": "https://code.claude.com/docs/en/cli-reference.md",
    "antigravity": "https://antigravity.google/docs/cli/reference/",
    "codex": "https://developers.openai.com/codex/cli/reference/",
}
HOSTS = {urlsplit(url).hostname for url in DOCS.values()} | {"learn.chatgpt.com", "platform.claude.com"}


class OfficialOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urlsplit(newurl)
        if u.scheme == "https" and u.hostname in HOSTS:
            return super().redirect_request(req, fp, code, msg, headers, newurl)
        return None


def documentation(provider):
    url = DOCS[provider]
    result = dict(url=url, status="unavailable", switches=[])
    try:
        client = urllib.request.build_opener(OfficialOnly)
        request = urllib.request.Request(url, headers={"User-Agent": "review-with-jury/0.3.0"})
        with client.open(request, timeout=6) as page:
            body = page.read(3000000).decode("utf-8", "replace")
            switches = ("--model", "--effort", "--sandbox", "model_reasoning_effort", "--permission-mode")
            result["slash_mentions"] = [name for name in ("/help", "/usage", "/agy-customizations")
                                        if re.search(r"(?<![\w/])"+re.escape(name)+r"(?![\w/-])",body)]
            result.update(status="read" if "--model" in body else "unrecognized",
                          switches=[flag for flag in switches if flag in body])
    except (OSError, ValueError, TimeoutError):
        pass
    return result


def read(binary, *args):
    try:
        proc = subprocess.run([binary, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=12, shell=False)
        if proc.returncode == 0 and len(proc.stdout) < 16000000:
            return proc.stdout.decode("utf-8", "replace")
    except (subprocess.TimeoutExpired, OSError):
        pass
    return ""


def parse(provider, help_text, catalog=""):
    models = {}
    match = re.search(r"--effort\s+(.{0,230})", help_text, re.S)
    efforts = []
    if match:
        values = re.search(r"\(([a-z]+(?:[,|]\s*[a-z]+)+)\)", match[1])
        if values:
            efforts = [v for v in re.split(r"[,|]\s*", values[1]) if v in settings.EFFORTS]
    if provider == "claude":
        section = re.search(r"--model\s+(.{0,300}?)\n\s*-[a-z-]", help_text, re.S)
        if section:
            for alias in re.findall(r"['\x60]([a-z][a-z0-9.-]+)['\x60]", section[1]):
                models[alias] = efforts
    elif provider == "antigravity":
        for line in catalog.splitlines():
            model, sep, _ = line.partition("\t")
            if sep and settings.MODEL.fullmatch(model) and ".." not in model:
                models[model] = efforts
    else:
        try:
            for m in json.loads(catalog)["models"]:
                if m.get("visibility") == "list" and settings.MODEL.fullmatch(m["slug"]) and ".." not in m["slug"]:
                    models[m["slug"]] = [r["effort"] for r in m["supported_reasoning_levels"]
                                         if r["effort"] in settings.EFFORTS]
        except (KeyError, TypeError, ValueError, AttributeError):
            models = {}
    return models, efforts


def mcp_inventory(binary, help_text):
    """Configuration is separate from runtime access. Never retain plugin details."""
    out = dict(configured="unknown", enabled_plugins=None, access="unverified",
               verify="Check /mcp in the intended workspace for any required server.")
    if re.search(r"(?m)^\s*mcp\s+", help_text) and "list" in read(binary, "help", "mcp"):
        listing = read(binary, "mcp", "list").strip()
        if listing == "No MCP servers configured.":
            out["configured"] = "none listed (plugins may still supply servers)"
        elif listing:
            out["configured"] = "inspect agy mcp list locally"
    if re.search(r"(?m)^\s*plugin\s+", help_text) and "--json" in read(binary, "help", "plugin"):
        try:
            plugins = json.loads(read(binary, "plugin", "list", "--json"))
            if isinstance(plugins, list) and all(isinstance(p, dict) and
                    isinstance(p.get("enabled"), bool) for p in plugins):
                out["enabled_plugins"] = sum(p["enabled"] for p in plugins)
        except ValueError:
            pass
    return out


def inspect(provider, binary, docs, *, selection=False):
    row = dict(provider=provider, path=binary, models={}, efforts=[], catalog="unavailable",
               documentation=documentation(provider) if docs else dict(url=DOCS[provider], status="offline"))
    if not binary:
        return row
    help_text = read(binary, "--help")
    row["shell_help"] = bool(help_text)
    row["usage_surface"] = {"claude": "interactive /usage", "codex": "app-server account/rateLimits/read",
                            "antigravity": "interactive /usage"}[provider]
    if provider == "antigravity" and not selection:
        if re.search(r"(?m)^\s*usage\s+", help_text) and "--json" in read(binary, "usage", "--help"):
            row["usage_surface"] = "agy usage --json"
        row["mcp"] = mcp_inventory(binary, help_text)
        guide = Path.home()/".gemini/antigravity-cli/builtin/skills/agy-customizations/SKILL.md"
        row["local_customization_guide"] = guide.is_file()
    raw = ""
    if provider == "codex":
        if re.search(r"(?m)^\s*debug\s+", help_text) and re.search(
                r"(?m)^\s*models\s+", read(binary, "debug", "--help")):
            raw = read(binary, "debug", "models")
            row["catalog"] = "codex debug models"
            if not parse(provider, help_text, raw)[0] and "--bundled" in read(binary, "debug", "models", "--help"):
                raw = read(binary, "debug", "models", "--bundled")
                row["catalog"] = "bundled fallback"
    elif provider == "antigravity" and re.search(r"(?m)^\s*models\s+", help_text):
        raw = read(binary, "models")
        row["catalog"] = "models"
    if provider == "claude":
        row["catalog"] = "help aliases"
    models, efforts = parse(provider, help_text, raw)
    if provider != "codex" and "--model" not in help_text:
        models = {}
    if not models:
        row["catalog"] = "unavailable"
    row.update(models=models, efforts=efforts)
    return row


def choose(prompt, values):
    for i, entry in enumerate(values, 1):
        print(f"  {i}. {entry}")
    while True:
        answer = input(prompt+" [1] ").strip() or "1"
        if len(answer) < 8 and answer.isdecimal() and 1 <= int(answer) <= len(values):
            return values[int(answer)-1]


def configure(rows):
    panel = choose("Panel", [g for g in ("ABC","AB","AC","BC","A","B","C") if set(g) <= set(rows)])
    mode = choose("Mode", ["quick", "verify", "full"] if len(panel)==1 else ["verify", "quick", "full"])
    profile = choose("Profile", list(settings.PROFILES))
    minutes = choose("Budget in minutes", list(dict.fromkeys([settings.MODES[mode][0], 5, 10, 20, 30, 45, 60, 90])))
    result = dict(seats=list(panel), mode=mode, minutes=minutes, profile=profile, models={}, efforts={})
    for seat in panel:
        row = rows[seat]
        print(seat, row["provider"], row["catalog"], "docs", row["documentation"]["status"])
        model = choose("Entry model", [None, *row["models"]])
        if model:
            result["models"][seat] = model
        levels = row["models"].get(model, row["efforts"])
        if levels:
            effort = choose("Effort", [None, *levels])
            if effort:
                result["efforts"][seat] = effort
    return result


def discover(args):
    paths = {s: clients.discover(cmd) for s, cmd in settings.BINARIES.items() if s in settings.enabled()}
    if not args.probe:
        require(not args.choose and not args.docs, "Inspect paths first, then add --probe.")
        return paths
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {s:pool.submit(inspect, provider, paths[s], args.docs)
                for s,provider in settings.PROVIDERS.items() if s in paths}
        rows = {s: job.result() for s, job in jobs.items()}
    if args.choose:
        require(not args.choose.exists(), "Choose a new config filename.")
        print("A Claude Code, B Antigravity, C Codex. None keeps the provider default.")
        try:
            config = configure(rows)
        except EOFError:
            raise ValueError("Selection cancelled. No settings saved.") from None
        with args.choose.open("x", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
        return config
    return rows


# Preference order within each live catalog. Never synthesize version numbers.
FAMILIES = {
    "claude": {"economy": ("haiku","sonnet"), "balanced": ("sonnet","opus"),
               "maximum": ("fable","opus","sonnet")},
    "codex": {"economy": ("mini","nano","luna"), "balanced": ("sol","codex","astra"),
              "maximum": ()},
    "antigravity": {"economy": ("helium","flash","lite"), "balanced": ("carbon","pro","neon"),
                    "maximum": ("neon","pro","carbon")},
}
LEVELS = {
    "economy": ("low","minimal","medium","high"),
    "balanced": ("medium","high","low","xhigh"),
    "maximum": ("ultra","max","xhigh","high","medium","low"),
}


def variant(name):
    base, sep, level = name.rpartition("-")
    return (base,level) if sep and level in settings.EFFORTS else (name,None)


def select_quality(spec, info):
    """Fill unpinned CLI fields. Preserve catalog order for equally ranked families."""
    provider, quality = spec["provider"], spec["quality"]
    models = info["models"]
    model, effort = spec["model"], spec["effort"]
    agy = provider == "antigravity"
    choices = LEVELS[quality]
    families = FAMILIES[provider][quality]
    if not model:
        candidates = list(models)
        if agy:
            candidates = [m for m in candidates if m.startswith("gemini-") and "orchestrator" not in m]
        if effort:
            candidates = [m for m in candidates if
                          (variant(m)[1]==effort if agy and variant(m)[1] else effort in models[m])]
        require(candidates,"No compatible catalog entry. Inspect discovery or pin the model and effort.")
        def rank(name):
            parts = name.split("-")
            return next((i for i,f in enumerate(families) if f in parts),len(families))
        model = min(candidates,key=rank)
        if agy and variant(model)[1]:
            base = variant(model)[0]
            variants = {variant(m)[1]:m for m in candidates if variant(m)[0]==base}
            model = next((variants[v] for v in choices if v in variants),model)
    if models and provider != "claude":
        require(model in models,"Pinned model missing from catalog. Check the provider before dispatch.")
    embedded = variant(model)[1] if agy else None
    levels = models.get(model,info["efforts"])
    if embedded:
        require(not effort or effort==embedded,"Effort conflicts with the selected model variant.")
        effort = embedded
        spec["effort_in_model"] = True
    elif effort:
        require(not levels or effort in levels,"Selected effort unavailable for this model.")
    else:
        effort = next((v for v in choices if v in levels),None)
    model_source = "explicit" if spec["model"] else "catalog"
    effort_source = ("model variant" if embedded else "explicit" if spec["effort"] else
                     "catalog" if effort else "provider default")
    spec.update(model=model,effort=effort,selection=info["catalog"],model_source=model_source,
                effort_source=effort_source)
