"""Read-only, offline telemetry. A missing measurement never triggers a model call."""
import json
import math
import re
import sqlite3
import verification
from datetime import date, datetime
from pathlib import Path

from settings import MODEL, unique
from scorecard import require

FIELDS = {
    "input_tokens": ("input_tokens", "inputTokens", "prompt_tokens", "promptTokenCount"),
    "output_tokens": ("output_tokens", "outputTokens", "completion_tokens", "candidatesTokenCount"),
    "cached_input_tokens": ("cached_input_tokens", "cache_read_tokens", "cache_read_input_tokens", "cacheReadTokens", "cachedContentTokenCount"),
    "cache_write_tokens": ("cache_write_tokens", "cache_creation_input_tokens", "cache_write_input_tokens", "cacheCreationTokens"),
    "reasoning_tokens": ("reasoning_tokens", "reasoning_output_tokens", "thinking_tokens", "thoughtsTokenCount"),
    "total_tokens": ("total_tokens", "totalTokens", "totalTokenCount"),
}


def label(value):
    return value if isinstance(value, str) and MODEL.fullmatch(value) else None


def money(value):
    return value if type(value) in (int, float) and 0 <= value <= 1e9 and math.isfinite(value) else None


def counters(raw):
    result = {}
    if isinstance(raw, dict):
        for key, names in FIELDS.items():
            values = {raw[n] for n in names if type(raw.get(n)) is int and 0 <= raw[n] < 2**63}
            if len(values) == 1:
                result[key] = values.pop()
    return result


def load(file):
    require(file.is_file() and not file.is_symlink() and file.stat().st_size <= 64*1024**2,
            "Expected a local data file up to 64 MiB.")
    return json.loads(file.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def wire(data, scalars=False):
    """Read length-delimited fields and optionally unsigned integer counters."""
    i = 0

    def number():
        nonlocal i
        value = 0
        for shift in range(0, 70, 7):
            byte = data[i]
            i += 1
            value |= (byte & 127) << shift
            if byte < 128:
                return value
        raise ValueError("Invalid varint")

    while i < len(data):
        field, kind = divmod(number(), 8)
        if kind == 0:
            value = number()
            if scalars:
                yield field, value
        elif kind in (1, 5):
            i += 8 if kind == 1 else 4
        elif kind == 2:
            size = number()
            require(size <= len(data)-i, "Truncated field")
            yield field, data[i:i+size]
            i += size
        else:
            raise ValueError("Unsupported wire type")
        require(i <= len(data), "Truncated scalar")


def agy_models(file, handle, generations=None):
    # Field layout documented by Sethu-madhav/antigravity-usage. No enum guessing.
    require(file.name == handle + ".db" and file.is_file() and not file.is_symlink()
            and not Path(str(file)+"-wal").exists(), "Need a matching, checkpointed database.")
    db = sqlite3.connect(file.resolve().as_uri()+"?mode=ro&immutable=1", uri=True)
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        require(db.execute("SELECT type FROM sqlite_master WHERE name='gen_metadata'").fetchone()
                == ("table",), "No generation table")
        names = set()
        require(db.execute("SELECT count(*) <= 4096 AND coalesce(sum(length(data)),0) <= 67108864 "
                           "AND coalesce(max(length(data)),0) <= 1048576 FROM gen_metadata").fetchone()[0],
                "Generation table too large")
        for idx, blob in db.execute("SELECT idx,data FROM gen_metadata ORDER BY idx"):
            if generations is not None:
                generations.append((idx,blob))
            require(isinstance(blob, bytes) and len(blob) <= 1048576, "Unknown generation data")
            for key, nested in wire(blob):
                if key == 1:
                    for n, raw in wire(nested):
                        if n == 19:
                            model = label(raw.decode())
                            if model and not re.fullmatch(r"(MODEL_PLACEHOLDER_)?[Mm]?\d+", model):
                                names.add(model)
        return sorted(names)
    finally:
        db.close()


def agy_turns(generations, tasks):
    """Reconcile generation boundaries with each cumulative CLI receipt, in order.

    Field meanings from CodeBurn src/providers/antigravity.ts and CodexBar
    AntigravityProtoReader.swift. Cache reads are additional, reasoning is included.
    """
    stages = [r for r in tasks if r["seat"] == "B"]
    require(stages and generations, "Missing Antigravity data")
    output = {}
    fields = {2:"input_tokens", 3:"output_tokens", 5:"cached_input_tokens", 9:"reasoning_tokens"}
    total = dict.fromkeys(fields.values(), 0)
    previous = total.copy()
    observed = None
    for expected, (idx, blob) in enumerate(generations):
        require(idx == expected and len(output) < len(stages), "Unexpected generation")
        chats = [v for k,v in wire(blob) if k == 1]
        require(len(chats)==1, "Ambiguous chat")
        chat = list(wire(chats[0]))
        models = [v for k,v in chat if k==19]
        packets = [v for k,v in chat if k==4]
        require(models in ([b"gemini-4-helium"], [b"gemini-helium"], [b"gemini-4-neon"]) and observed in (None, models) and len(packets)==1,
                "Unverified model or usage")
        observed = models
        counts = {}
        for k,v in wire(packets[0], scalars=True):
            if k in (2,3,4,5,9,10):
                require(k not in counts and type(v) is int and v < 2**63, "Invalid field")
                counts[k] = v
        require(not counts.get(4) and counts.get(3,0) == counts.get(9,0)+counts.get(10,0)
                and counts.get(2,0)+counts.get(3,0)>0, "Unknown usage layout")
        for k,key in fields.items():
            total[key] += counts.get(k,0)
        task = stages[len(output)]
        require(task["state"]=="received", "Incomplete receipt")
        receipt = task["meta"]["reported_tokens"]
        raw = counters(receipt)
        if all(raw.get(k)==total[k] for k in ("input_tokens","output_tokens","reasoning_tokens")):
            for alias in FIELDS["cached_input_tokens"]:
                if alias in receipt:
                    require(type(receipt[alias]) is int and receipt[alias]==total["cached_input_tokens"],
                            "Conflicting cache receipt")
            require(raw.get("total_tokens")==total["input_tokens"]+total["output_tokens"]
                    and raw.get("cached_input_tokens",total["cached_input_tokens"])==total["cached_input_tokens"],
                    "Inconsistent CLI usage")
            output[task["step"]] = dict({k:v-previous[k] for k,v in total.items()},cache_write_tokens=0)
            previous = total.copy()
    require(len(output)==len(stages), "Unmatched receipt")
    return output


def codex_delta(total, previous):
    """An empty baseline means a fresh thread. None means a gap."""
    if not total or previous is None or (previous and previous.keys() != total.keys()):
        return {}
    delta = {k: v-previous.get(k, 0) for k, v in total.items()}
    if any(v < 0 for v in delta.values()):
        return {}
    for subset, parent in (("cached_input_tokens", "input_tokens"),
                           ("reasoning_tokens", "output_tokens")):
        if subset in delta and delta[subset] > delta.get(parent, -1):
            return {}
    if {"input_tokens", "output_tokens", "total_tokens"} <= delta.keys():
        if delta["input_tokens"] + delta["output_tokens"] != delta["total_tokens"]:
            return {}
    return delta


def codex_turns(file, handle, keys, *, cli=False):
    """Bind a completed turn by thread identity and an exact assignment marker."""
    require(file.is_file() and not file.is_symlink() and file.stat().st_size <= 128*1024**2,
            "Expected a local Codex rollout up to 128 MiB.")
    output, previous, current = {}, {}, None
    with file.open(encoding="utf-8") as stream:
        first = json.loads(next(stream))
        meta = first["payload"]
        require(first["type"] == "session_meta" and handle, "Missing session identity")
        if cli:
            require(meta.get("id") == handle and meta.get("source") == "exec",
                    "Wrong Codex CLI thread")
        else:
            require(meta.get("agent_path") == handle and meta.get("parent_thread_id"),
                    "Wrong native child")
        for line in stream:
            event = json.loads(line)
            body = event["payload"]
            kind = body.get("type")
            if event["type"] == "turn_context":
                if current is not None:
                    previous = None  # an unfinished turn can contain unaccounted work
                current = dict(model=label(body.get("model")), effort=label(body.get("effort")))
                seen, total = set(), {}
                baseline, peak = previous, 0
            elif current is not None:
                if event["type"] == "response_item" and kind in ("custom_tool_call_output", "function_call_output"):
                    seen.update(k for k in keys if re.search(
                        r"END " + re.escape(k) + r"(?![A-Za-z0-9_-])", line))
                if event["type"] == "event_msg" and kind == "token_count" and body.get("info"):
                    total = counters(body["info"].get("total_token_usage"))
                    # Repeated notifications are common. A missing request makes
                    # the maximum unsafe even if the final turn total is intact.
                    if total != baseline:
                        part = codex_delta(total, baseline)
                        if not part or part != counters(body["info"].get("last_token_usage")):
                            peak = None
                        elif peak is not None:
                            peak = max(peak, part.get("input_tokens", 0))
                        baseline = total
                if event["type"] == "event_msg" and kind == "task_complete":
                    if len(seen) == 1:
                        key = seen.pop()
                        require(key not in output, "Duplicate Codex turn")
                        delta = codex_delta(total, previous)
                        if delta:
                            current["tokens"] = delta
                            if peak and peak <= delta.get("input_tokens", 0):
                                current["peak_input"] = peak
                        if cli:
                            current["total"] = total
                        output[key] = current
                    previous, current = total or None, None
    return output


def fresh(stamp, days):
    age = (date.today() - date.fromisoformat(stamp)).days
    return 0 <= age <= days


def estimate(catalog, provider, model, usage, *, peak_input=None):
    """Linear USD per million. Codex cached input is a subset of input."""
    if provider not in ("claude", "codex", "antigravity") or not model:
        return None
    if provider == "antigravity" and model not in ("gemini-helium","gemini-4-neon"):
        return None
    key = {"claude": "anthropic", "codex": "openai", "antigravity": "google"}[provider]
    rates = catalog[key]["models"][model]["cost"]
    if not isinstance(rates, dict):
        return None
    # Only a fully reconciled sequence can tighten the conservative bound.
    bound = usage["input_tokens"]
    if provider == "codex" and type(peak_input) is int and 0 < peak_input <= bound:
        bound = peak_input
    if "tiers" in rates:
        tiers = rates["tiers"]
        if not tiers or not isinstance(tiers, list) or provider != "codex":
            return None
        for entry in tiers:
            tier = entry["tier"]
            if tier["type"] != "context" or bound >= tier["size"]:
                return None
    if "context_over_200k" in rates and bound >= 200000:
        return None
    if set(rates) - {"input", "output", "cache_read", "cache_write", "input_audio",
                     "tiers", "context_over_200k"}:
        return None
    cached = usage["cached_input_tokens"]
    written = usage.get("cache_write_tokens", 0) if provider == "codex" else usage["cache_write_tokens"]
    raw = usage["input_tokens"] - (cached if provider == "codex" else 0)
    if raw < 0 or provider == "codex" and written:
        return None
    buckets = dict(input=raw, output=usage["output_tokens"], cache_read=cached, cache_write=written)
    if any(money(rates.get(k)) is None for k, n in buckets.items() if n):
        return None
    return round(sum(n*rates[k] for k, n in buckets.items() if n)/1e6, 9)


def cli_usage(spec, raw, previous, match, log_requested):
    """Return turn counts and provenance, never ambiguous session totals."""
    if log_requested:
        if not match or not match.get("tokens"):
            return {}, "missing or invalid Codex log delta"
        delta = match["tokens"]
        # CLI envelopes may expose a subset of the rollout fields.
        if raw and not any(all(values.get(k) == v for k, v in raw.items())
                           for values in (match["total"], delta)):
            return {}, "Codex receipt disagrees with log"
        return delta, "cli-log-delta"
    if not raw:
        return {}, "missing Codex counters"
    if previous == {}:
        return codex_delta(raw, previous), "cli-first-turn"
    # Counter scope is not part of the CLI JSON schema. Do not infer it from
    # rising numbers alone when a different CLI build is in use.
    if spec.get("version") != "0.179.0":
        return {}, "unknown resumed Codex scope, supply --codex-log"
    return codex_delta(raw, previous), "cli-receipt-delta"


def benchmark(status, keys, args):
    warnings, supplements, turns, agy = [], {}, {}, []
    errors = (OSError, ValueError, TypeError, AttributeError, KeyError, IndexError, StopIteration,
              OverflowError, sqlite3.Error, RecursionError)
    if args.codex_log:
        try:
            route = status["routes"]["C"]["route"]
            require(route in ("native", "cli"), "Unsupported Codex route")
            turns = codex_turns(args.codex_log, status["sessions"]["C"],
                                [k for (seat, _), k in keys.items() if seat == "C"],
                                cli=route == "cli")
            require(turns, "No matches")
        except errors:
            warnings.append("Codex log unavailable or unmatched")
    agy_usage = {}
    generations = []
    if args.agy_db:
        try:
            require(status["routes"]["B"]["route"] == "cli", "Not CLI")
            agy = agy_models(args.agy_db, status["sessions"]["B"], generations)
            require(len(agy) == 1, "Unknown or mixed")
        except errors:
            warnings.append("Antigravity session model missing, mixed or unsupported")
    if len(agy)==1 and getattr(args,"command",None)=="accounting":
        try:
            requested = status["routes"]["B"].get("model")
            neon = agy[0] == "gemini-4-neon"
            api_model = "gemini-4-neon" if neon else "gemini-helium"
            pattern = r"gemini-4-neon" if neon else r"gemini-(4-)?helium"
            require(not requested or re.fullmatch(pattern + r"(-(low|medium|high|xhigh))?", requested),
                    "Dispatch mismatch")
            agy_usage = agy_turns(generations,status["tasks"])
        except errors:
            warnings.append("Antigravity counters could not be reconciled with a supported model")
    accepted = {t["digest"] for t in status["tasks"] if t["state"] == "received"}
    for file in args.supplement or []:
        try:
            doc = load(file)
            require(doc["version"] == 1 and label(doc["source"]) and
                    fresh(doc["as_of"], args.max_age), "Unsupported source")
            additions = []
            for item in doc["records"]:
                digest = item["digest"]
                require(digest in accepted and item["scope"] == "turn", "Unmatched receipt")
                additions.append((digest, item))
            for digest, item in additions:
                supplements.setdefault(digest, []).append((doc["source"], item))
        except errors:
            warnings.append("Supplement stale, unmatched or unsupported")
    accounting = getattr(args, "command", None) == "accounting"
    catalog = {}
    if accounting and args.prices:
        try:
            require(fresh(args.as_of, args.max_age), "Stale")
            catalog = load(args.prices)
            require(isinstance(catalog, dict) and catalog, "Invalid")
        except errors:
            catalog = {}
            warnings.append("Price snapshot stale, missing date or unsupported")
    rows, last = [], {}
    previous = {}  # first CLI assignment starts a fresh thread
    for task in status["tasks"]:
        s, phase = task["seat"], task["step"]
        spec = status["routes"][s]
        meta = task["meta"] or {}
        provider = spec["provider"]
        model = label(meta.get("reported_model"))
        effort = label(meta.get("reported_effort"))
        source = meta.get("model_source", "cli") if model else None
        hints, flags, sources, match = [], [], [], None
        if task["state"] == "received":
            if s == "B" and phase in agy_usage and model in (None, agy[0], api_model):
                model, source = api_model, "agy-generations"
            if s == "C" and turns:
                match = turns.get(keys.get((s, phase)))
                if match:
                    if ((model and match["model"] and model != match["model"]) or
                            (effort and match["effort"] and effort != match["effort"])):
                        flags.append("conflicting Codex context")
                    if match["model"]:
                        model = match["model"]
                        source = "cli-turn" if spec["route"] == "cli" else "child-turn"
                    effort = match["effort"] or effort
                else:
                    flags.append("unmatched Codex turn")
            sources = supplements.get(task["digest"], [])
            for name, item in sources:
                if label(item.get("model")):
                    hints.append(("external/"+name, item["model"]))
            if len(sources) > 1:
                flags.append("multiple external readings")
        if not model and hints:
            source, model = hints[0]
        if any(value != model for _, value in hints):
            flags.append("conflicting model evidence")
        alias = (provider == "claude" and spec["model"] in ("sonnet","opus","haiku","fable")
                 and model and model.startswith("claude-"+spec["model"]+"-"))
        if model and spec["model"] and spec["model"] != model and not alias and source != "agy-generations":
            flags.append("requested ID differs from observed label")
        if effort and spec["effort"] and effort != spec["effort"]:
            flags.append("effort differs")
        if effort and s in last and last[s][1] and last[s][1] != effort:
            flags.append("effort changed")
        if model and s in last and last[s][0] != model:
            flags.append("model label changed")
        if model:
            last[s] = (model, effort)
        else:
            flags.append("model unverified")
        confidence = ("unverified" if not model else "conflicting" if "conflicting model evidence" in flags
                      else "direct" if source in ("cli", "cli-turn", "child-turn") else "indirect")
        verified = verification.completed(spec,model,effort,source,task["state"]=="received")
        if accounting:
            usage = counters(meta.get("reported_tokens"))
            basis = None
            if provider == "codex" and spec["route"] == "cli":
                raw = usage if task["state"] == "received" else {}
                usage, reason = cli_usage(spec, raw, previous, match, args.codex_log)
                previous = raw or None
                if usage:
                    basis = reason
                else:
                    flags.append("invalid Codex delta or baseline" if reason.startswith("cli-") else reason)
            elif match:
                basis = "child-turn"
                usage = match.get("tokens", {})
            scope = "unknown" if provider == "antigravity" or not usage else "turn"
            if source == "agy-generations":
                usage, scope, basis = agy_usage[phase], "turn", "agy-generations"
            estimate_source = estimated = None
            if catalog and scope == "turn" and source in ("cli", "cli-turn", "child-turn", "single-usage-label", "agy-generations") and not flags:
                try:
                    estimated = estimate(catalog, provider, model, usage,
                                         peak_input=match.get("peak_input") if match else None)
                    if estimated is not None:
                        estimate_source = "models.dev"
                except errors:
                    pass
            if len(sources) == 1 and confidence != "conflicting":
                name, item = sources[0]
                if not usage and counters(item.get("usage")):
                    usage, scope = counters(item["usage"]), "turn"
                    flags.append("external usage/"+name)
                if estimated is None and money(item.get("estimated_usd")) is not None:
                    estimated, estimate_source = item["estimated_usd"], "external/"+name
            if args.prices and estimated is None:
                flags.append("no safe rate match")
            rows.append(dict(seat=s, step=phase, provider=provider, model=model,
                             verification=verified,counters=usage, scope=scope, reported_usd=money(meta.get("reported_usd")),
                             reported_usd_scope="unspecified", estimated_usd=estimated,
                             estimate_source=estimate_source, warnings=flags))
            if match and match.get("peak_input") and scope=="turn":
                rows[-1]["peak_input"] = match["peak_input"]
            if basis:
                rows[-1]["counter_source"] = basis
            if basis == "agy-generations" and estimate_source == "models.dev":
                rows[-1]["pricing_assumption"] = model+" text API equivalent, including thinking"
                rates = catalog["google"]["models"][model]["cost"]
                rows[-1]["per_million"] = {key:money(rates.get(key)) for key in ("input","cache_read","output")}
            continue
        rows.append(dict(seat=s, step=phase, state=task["state"], elapsed_s=task["elapsed_s"],
                         provider=provider, route=spec["route"], cli_version=spec.get("version"),
                         requested_model=spec["model"], requested_effort=spec["effort"],
                         observed_model=model, observed_effort=effort, model_source=source,
                         confidence=confidence, verification=verified,warnings=flags))
    if accounting:
        return dict(schema=1, warnings=warnings, price_date=args.as_of if catalog else None,
                    tasks=rows, note="Never sum overlapping counters or unspecified USD. Estimates are not invoices.")
    end = next((a[0] for a in status["audit"] if a[1] == "close"), None)
    wall = (datetime.fromisoformat(end)-datetime.fromisoformat(status["started"])).total_seconds() if end else None
    stages = {}
    for row in rows:
        phase = stages.setdefault(row["step"], {"issued": 0, "received": 0})
        phase["issued"] += 1
        phase["received"] += int(row["state"] == "received")
    return dict(schema=1, wall_seconds=wall, stages=stages, warnings=warnings,
                tasks=rows, antigravity_session_labels=agy)
