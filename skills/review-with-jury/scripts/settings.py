"""Explicit, portable configuration. No searching parent directories or executing templates."""
import argparse
import json
import re
from pathlib import Path

from scorecard import SEATS, require

# Stable pseudonyms let the scorecard compare runs even when the host changes.
PROVIDERS = {"A": "claude", "B": "antigravity", "C": "codex"}
BINARIES = {"A": "claude", "B": "agy", "C": "codex"}
HOSTS = tuple(PROVIDERS.values())
PROFILES = ("general", "code", "product", "assessment", "critique")
MODES = {
    "quick": (10, {"review": 80}),
    "verify": (30, {"walk": 22, "review": 50, "check": 80}),
    "full": (60, {"walk": 20, "review": 45, "check": 65, "decide": 80}),
}
QUALITIES = ("economy","balanced","maximum")
ALLOWED = {"quality", "seats", "mode", "profile", "minutes", "models", "efforts", "harness"}
MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:+/-]{0,150}")
EFFORTS = ("none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra", "persistent")


def seat(name):
    for key, provider in PROVIDERS.items():
        if name in (key, provider, BINARIES[key]):
            return key
    raise ValueError("Use claude, antigravity (agy), codex, or A, B, C.")


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate configuration key.")
        result[key] = value
    return result


def assigned(values):
    pairs = []
    for value in values:
        name, sep, raw = value.partition("=")
        require(sep and raw.strip(), "Expected SEAT=value.")
        pairs.append((seat(name.strip()), raw.strip()))
    return unique(pairs)


def mapped(cfg, key, overrides):
    data = cfg.get(key, {})
    require(isinstance(data, dict), f"{key} must be a JSON object.")
    base = unique((seat(k), v) for k, v in data.items())
    base.update(assigned(overrides))
    return base


HOME = Path.home()/".config/review-with-jury"


def selected(names):
    require(isinstance(names, list) and 1 <= len(names) <= 3 and
            all(isinstance(n, str) for n in names), "Select one to three providers.")
    seats = [seat(n.strip()) for n in names]
    require(len(set(seats)) == len(seats), "Select each provider once.")
    return seats


def roster():
    path = HOME/"providers.json"
    if not path.exists():
        return None
    require(not path.is_symlink() and path.stat().st_size <= 4096, "Invalid provider file")
    return json.loads(path.read_text(encoding="utf-8"))


def detected():
    import clients
    found = {}
    for s,cmd in BINARIES.items():
        try:
            path = clients.discover(cmd)
        except (ValueError,OSError):
            continue
        if path:
            found[s] = path
    return found


def automatic():
    return not isinstance(roster(),list)


def native_tools():
    config = roster()
    if not isinstance(config,dict):
        return []
    require(config.get("auto") is True and isinstance(config.get("host_tools"),list),
            "Invalid detection settings")
    return selected(config["host_tools"]) if config["host_tools"] else []


def candidates(tools=None):
    tools = native_tools() if tools is None else tools
    paths = detected()
    return [s for s in PROVIDERS if s in paths or s in tools]


def enabled():
    config = roster()
    if isinstance(config,list):
        return selected(config)
    found = candidates()
    # Older offline planning workflows can still describe unavailable routes.
    if config is None and not found:
        return list(PROVIDERS)
    require(found,"No providers found. Check PATH or register a verified host route with setup --auto --host-tool.")
    return found


def quality_flag(parser):
    parser.add_argument("--verify",action="store_true",
                        help="With --probe, check public references and signed-in account metadata")
    parser.add_argument("--quality", choices=QUALITIES,
                        help="Choose entry model and effort from trusted catalogs with --probe")


def add_flags(parser):
    quality_flag(parser)
    parser.add_argument("--host", choices=HOSTS, required=True, help="Active foreman application")
    parser.add_argument("--config", type=Path, help="Explicit JSON file. CLI overrides its fields.")
    parser.add_argument("--seats", help="Comma-separated providers, e.g. claude,codex")
    parser.add_argument("--profile", choices=PROFILES)
    parser.add_argument("--mode", choices=MODES, help="Default verify, or quick for a saved single-provider setup.")
    parser.add_argument("--minutes", type=int, help="Total time including report, 5 to 90 minutes")
    parser.add_argument("--harness", choices=("adaptive", "solo"), help="Seat autonomy (default adaptive)")
    parser.add_argument("--handoff", action="append", default=[], metavar="SEAT=TRANSPORT",
                        help="Reserve a host-managed session, e.g. B=mcp")
    parser.add_argument("--native", action="store_true", help="Reserve the host seat for a verified child")
    parser.add_argument("--probe", action="store_true", help="Run local --help on trusted CLI paths")
    for flag, label in (("model", "ID"), ("effort", "LEVEL"), ("desktop", "REASON"), ("omit", "REASON")):
        parser.add_argument("--" + flag, action="append", default=[], metavar="SEAT=" + label)


def resolve(args):
    cfg = {}
    if args.config:
        require(args.config.stat().st_size <= 65536, "Config exceeds 64 KiB.")
        cfg = json.loads(args.config.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        require(isinstance(cfg, dict) and set(cfg) <= ALLOWED,
                "Invalid config. Allowed keys are " + ", ".join(sorted(ALLOWED)))
    names = args.seats.split(",") if args.seats is not None else cfg.get("seats")
    if names is None and "seats" not in cfg:
        names = enabled()
    require(isinstance(names, list) and names and all(isinstance(n, str) for n in names),
            "seats must be a non-empty list of providers.")
    seats = [seat(n.strip()) for n in names]
    require(len(set(seats)) == len(seats), "A provider may hold only one seat.")
    mode = args.mode or cfg.get("mode", "quick" if len(seats)==1 and args.seats is None and "seats" not in cfg else "verify")
    profile = args.profile or cfg.get("profile", "general")
    require(isinstance(mode, str) and mode in MODES and profile in PROFILES,
            "Unknown mode or profile. See --help.")
    default_minutes, schedule = MODES[mode]
    minutes = args.minutes if args.minutes is not None else cfg.get("minutes", default_minutes)
    require(type(minutes) is int and 5 <= minutes <= 90, "Minutes must be an integer from 5 to 90.")
    models = mapped(cfg, "models", args.model)
    efforts = mapped(cfg, "efforts", args.effort)
    desktop, omitted = assigned(args.desktop), assigned(args.omit)
    require(not (set(desktop) & set(omitted)), "A seat cannot be both desktop and omitted.")
    require(set(desktop) | set(omitted) <= set(seats), "Route requested for an inactive seat.")
    require(all(isinstance(v, str) and MODEL.fullmatch(v) and ".." not in v for v in models.values()),
            "Invalid model ID. Use a provider model name without spaces or flags.")
    require(all(v in EFFORTS for v in efforts.values()), "Unknown effort level.")
    quality = args.quality if args.quality is not None else cfg.get("quality")
    require(quality is None or quality in QUALITIES, "Invalid quality preset")
    harness = args.harness or cfg.get("harness", "adaptive")
    require(harness in ("adaptive","solo"), "Invalid harness")
    handoff = assigned(args.handoff)
    require(set(handoff) <= set(seats) - set(desktop) - set(omitted), "Conflicting handoff")
    require(all(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", v) for v in handoff.values()),
            "Give a short transport name, never a command")
    if args.native:
        s = seat(args.host)
        require(s in seats and s not in desktop and s not in omitted and s not in handoff,
                "Native routing requires the active host seat and cannot be combined with another route.")
    require(set(seats) - set(omitted), "Select at least one active provider.")
    for s in SEATS:
        if s not in seats:
            omitted[s] = "Outside selected panel"
    return argparse.Namespace(verify=args.verify, quality=quality, host=args.host, native=args.native, mode=mode, profile=profile,
                              models=models, efforts=efforts, harness=harness, handoff=handoff, desktop=desktop, omit=omitted,
                              minutes=minutes, probe=args.probe, steps=list(schedule),
                              offsets={k: round(minutes * 60 * n / 90) for k, n in schedule.items()})
