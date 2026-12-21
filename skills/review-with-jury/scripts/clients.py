"""Provider-specific plans, commands and result decoders. No model requests on discovery."""
import json
import telemetry
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

from scorecard import require
from settings import BINARIES, PROVIDERS, seat

HANDLE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,190}")
OUTPUT_LIMIT = 64 * 1024 * 1024
HELP = {
    "claude": [((), ("-p", "--permission-mode", "--output-format", "--tools", "--strict-mcp-config",
                     "--disallowedTools", "--resume"))],
    "antigravity": [((), ("-p", "--mode", "--sandbox", "--output-format", "--conversation"))],
    "codex": [(("exec",), ("--json", "--model", "-c", "--skip-git-repo-check", "--sandbox")),
              (("exec", "resume"), ("--json", "--model", "-c", "--skip-git-repo-check"))],
}


def probe(spec):
    """Check advertised switches only. A positive result cannot establish account access."""
    missing = []
    for prefix, flags in HELP[spec["provider"]]:
        try:
            result = subprocess.run([spec["executable"], *prefix, "--help"], timeout=8,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, shell=False)
        except (OSError, subprocess.TimeoutExpired):
            return "Help check failed or timed out."
        if result.returncode:
            return "Help exited unsuccessfully."
        content = result.stdout.decode("utf-8", errors="replace")
        if spec["provider"] != "codex":
            flags += tuple("--" + k for k in ("model", "effort") if spec[k] and not (k == "effort" and spec.get("effort_in_model")))
        for flag in flags:
            if not re.search(r"(?<![\w-])" + re.escape(flag) + r"(?![\w-])", content):
                alias = {"-p": "--print", "--conversation": "--resume"}.get(flag)
                if alias and re.search(r"(?<![\w-])" + alias + r"(?![\w-])", content):
                    spec.setdefault("aliases", {})[flag] = alias
                else:
                    missing.append(" ".join((*prefix, flag)))
    return "Help did not advertise " + ", ".join(missing) if missing else ""


def discover(cmd):
    path = shutil.which(cmd)
    if not path:
        return None
    binary = Path(path).absolute()
    require(binary.parent.resolve() != Path.cwd().resolve()
            and binary.resolve().parent != Path.cwd().resolve(),
            f"Refusing a working-directory executable for {cmd}.")
    return str(binary)


def probe_selection(spec):
    import verification
    online = spec.pop("_verify",False)
    if spec.get("quality") or online:
        import capabilities
        info = capabilities.inspect(spec["provider"],spec["executable"],False,selection=True)
        try:
            if spec.get("quality"):
                capabilities.select_quality(spec,info)
            elif spec["provider"]=="antigravity" and spec["model"] in info["models"]:
                level = capabilities.variant(spec["model"])[1]
                if level:
                    require(spec["effort"] in (None,level),"Inconsistent variant effort")
                    spec.update(effort=level,effort_in_model=True)
        except ValueError as error:
            return str(error)
        problem = probe(spec)
        if not problem:
            spec["verification"] = verification.check(spec,info,online)
        return problem
    return probe(spec)


def plan(cfg):
    """Resolve each provider once. A native seat is handled by the foreman."""
    online = getattr(cfg,"verify",False)
    require(not online or cfg.probe,"Use --verify with --probe on trusted CLI paths")
    seats = {}
    for s, provider in PROVIDERS.items():
        binary = None
        reason = ""
        if s in cfg.omit:
            route, reason = "omitted", cfg.omit[s]
        elif s in cfg.handoff:
            route, reason = "handoff", cfg.handoff[s]
        elif s in cfg.desktop:
            route, reason = "desktop", cfg.desktop[s]
        elif cfg.native and provider == cfg.host:
            route = "native"
        else:
            binary = discover(BINARIES[s])
            route = "cli" if binary else "unavailable"
            if not binary:
                reason = f"{BINARIES[s]} missing from this PATH"
        seats[s] = dict(provider=provider, route=route, executable=binary, reason=reason, harness=cfg.harness,
                        model=cfg.models.get(s), effort=cfg.efforts.get(s))
    quality = getattr(cfg,"quality",None)
    if quality:
        for spec in seats.values():
            if spec["route"] in ("omitted","unavailable"):
                continue
            spec["quality"] = quality
            if spec["route"] != "cli":
                spec["selection"] = "Host-managed. Resolve against the active host controls."
            elif not cfg.probe:
                spec["selection"] = "Pending trusted --probe"
    if cfg.probe:
        cli = [item for item in seats.values() if item["route"] == "cli"]
        for item in cli:
            item["_verify"] = online
        with ThreadPoolExecutor(max_workers=3) as pool:
            for spec, problem in zip(cli, pool.map(probe_selection, cli)):
                spec["help_checked"] = True
                if not problem:
                    try:
                        info = subprocess.run([spec["executable"], "--version"], timeout=4,
                                              stdin=subprocess.DEVNULL, capture_output=True)
                        version = re.search(rb"\b\d+\.\d+\.\d+(?:-[\w.-]+)?", info.stdout[:256])
                        if version and not info.returncode:
                            spec["version"] = version.group().decode("ascii")
                    except (OSError, subprocess.TimeoutExpired):
                        pass
                if problem:
                    spec.update(route="unavailable", reason=problem)
    return seats


def argv(spec, phase, handle=None):
    provider = spec["provider"]
    model, effort = spec["model"], spec["effort"]
    message = (f"Open {phase}.md in your current directory. Complete that one assignment. "
               "Respond only with the full report and its required final line. Stop.")
    if spec.get("purpose") == "work":
        message = (
            "Read task.md here. Complete the assignment and return the finished deliverable in your response. "
            "For UI work or review, personally inspect rendered pixels in the authorized interface or current "
            "screenshots. Check layout and control details across relevant sizes, themes and interaction states. "
            "Recheck the result after changes. Require the same of UI helpers. Report what you saw and any gaps. "
            "If you cannot view pixels, mark the result code-only and withhold visual approval."
        )
    if handle:
        require(HANDLE.fullmatch(handle), "Unexpected conversation handle.")
    cmd = [spec["executable"]]
    opts = ["--model", model] if model else []
    if effort and provider != "codex" and not spec.get("effort_in_model"):
        opts += ["--effort", effort]
    aliases = spec.get("aliases", {})
    prompt = "--print" if aliases.get("-p") == "--print" else "-p"
    if provider == "claude":
        tools = "default" if spec.get("harness") == "adaptive" else "Read,Glob,Grep"
        return cmd + [prompt, message, *opts, "--tools", tools,
                      "--permission-mode", "plan", "--output-format", "json",
                      "--strict-mcp-config", "--disallowedTools", "mcp__*"] + (
                          ["--resume", handle] if handle else [])
    if provider == "antigravity":
        resume = "--resume" if aliases.get("--conversation") == "--resume" else "--conversation"
        return cmd + [prompt, message, *opts, "--mode", "plan", "--sandbox",
                      "--output-format", "json"] + ([resume, handle] if handle else [])
    require(provider == "codex", "Unknown provider.")
    opts += ["--json", "--skip-git-repo-check", "-c", 'sandbox_mode="read-only"']
    if effort:
        opts += ["-c", f'model_reasoning_effort="{effort}"']
    if handle:
        return cmd + ["exec", "resume", *opts, handle, message]
    return cmd + ["exec", *opts, "--sandbox", "read-only", message]


def decode(spec, payload, previous=None):
    provider = spec["provider"]
    source = "cli"
    reported, usage, result, handle, effort = None, {}, None, None, None
    if provider == "codex":
        completed = False
        for line in payload.splitlines():
            if not line.strip():
                continue
            event = json.loads(line)
            kind = event["type"]
            if kind == "thread.started":
                require(not handle, "Multiple thread starts.")
                handle = event["thread_id"]
                reported = event.get("model") or reported
                effort = event.get("reasoning_effort") or event.get("effort") or effort
            if kind in ("turn.failed", "error"):
                raise ValueError("Codex reported an error.")
            if kind == "item.completed":
                item = event["item"]
                if item.get("type") == "agent_message":
                    result = item.get("text")
            if kind == "turn.completed":
                completed = True
                usage = event.get("usage", {})
                reported = event.get("model") or reported
                effort = event.get("reasoning_effort") or event.get("effort") or effort
        require(completed, "Missing completed Codex turn.")
    else:
        doc = json.loads(payload)
        usage = doc.get("usage") or doc.get("usageMetadata") or {}
        reported = doc.get("model") or doc.get("modelId") or doc.get("modelVersion")
        effort = doc.get("effort")
        if provider == "claude":
            require(doc.get("is_error") is False and doc.get("subtype", "success") == "success",
                    "Claude reported a failed turn.")
            require(not doc.get("permission_denials"), "Claude reported a tool denial.")
            result, handle = doc.get("result"), doc.get("session_id")
            used = doc.get("modelUsage", {})
            if not reported and isinstance(used, dict) and len(used) == 1:
                reported = next(iter(used))
                source = "single-usage-label"
        else:
            require(doc.get("status") == "SUCCESS", "Antigravity reported a failed turn.")
            result, handle = doc.get("response"), doc.get("conversation_id")
    require(isinstance(handle, str) and HANDLE.fullmatch(handle), "Missing or invalid session ID.")
    require(not previous or handle == previous, "Provider returned a different session ID.")
    require(isinstance(result, str) and result.strip(), "Empty final report.")
    if isinstance(reported, dict):
        effort = reported.get("effort", effort)
        reported = reported.get("id") or reported.get("name")
    alias = provider == "claude" and spec["model"] in ("opus", "sonnet", "haiku", "fable")
    resolved = alias and isinstance(reported, str) and reported.startswith("claude-" + spec["model"] + "-")
    require(not reported or not spec["model"] or reported == spec["model"] or resolved,
            "Returned model differs from selected model.")
    require(not effort or not spec["effort"] or effort == spec["effort"],
            "Returned effort differs from selected effort.")
    # Only retain counters. Do not persist tool traces, environment data or raw CLI output.
    cost = telemetry.money(doc.get("total_cost_usd")) if provider == "claude" else None
    return handle, result, dict(model_source=source, reported_model=telemetry.label(reported),
                                reported_effort=telemetry.label(effort),
                                reported_usd=cost, reported_tokens=telemetry.counters(usage))


def terminate_owned(proc):
    if os.name == "posix":
        try:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                pass
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    elif os.name == "nt":
        tool = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "taskkill.exe"
        if tool.is_file():
            try:
                subprocess.run([str(tool), "/PID", str(proc.pid), "/T", "/F"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
            except (OSError, subprocess.TimeoutExpired):
                pass
    if proc.poll() is None:
        proc.kill()
    proc.wait(timeout=4)


def check_warnings(provider, warnings):
    # agy 1.6.1 can normalize its own default config directory on startup.
    # Match only this diagnostic. A second warning must still block the turn.
    if provider == "antigravity":
        warnings = warnings.replace(
            b'Failed to resolve GeminiDir ".gemini": .gemini must be an absolute path: '
            b'path is not absolute, falling back to default', b'')
    require(not re.search(rb"(denied|permission required|permission blocked|not authorized|"
                          rb"fallback model|falling back to|requires authentication|quota exceeded)",
                          warnings, re.I), "CLI reported a denial, fallback or authorization issue.")


def run_cli(spec, phase, folder, handle, until, active):
    """Supervise only the exact CLI process created for this assignment."""
    require(discover(BINARIES[seat(spec["provider"])])
            == spec["executable"], "CLI path changed. Stop and check the installation.")
    cmd = argv(spec, phase, handle)
    left = until - time.time()
    require(left > 0 and active(), "Slot has expired or was cancelled.")
    timeout = time.monotonic() + left
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(cmd, cwd=folder, stdin=subprocess.DEVNULL,
                                stdout=out, stderr=err, shell=False,
                                start_new_session=(os.name == "posix"))
        try:
            while proc.poll() is None:
                require(time.time() < until and time.monotonic() < timeout, "CLI deadline reached.")
                require(active(), "Cancelled by foreman.")
                require(os.fstat(out.fileno()).st_size + os.fstat(err.fileno()).st_size < OUTPUT_LIMIT,
                        "CLI output size exceeded the cap.")
                try:
                    proc.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if proc.poll() is None:
                terminate_owned(proc)
        require(proc.returncode == 0, f"CLI exited {proc.returncode}. Check provider setup.")
        err.seek(0)
        warnings = err.read(OUTPUT_LIMIT)
        check_warnings(spec["provider"], warnings)
        out.seek(0)
        data = out.read(OUTPUT_LIMIT + 1)
        require(len(data) <= OUTPUT_LIMIT, "CLI output too large.")
        sid, answer, meta = decode(spec, data.decode("utf-8-sig"), handle)
        meta["stderr_present"] = bool(warnings.strip())
        return sid, answer, meta
