"""Best-effort local usage probes. Keep only named windows and reset markers."""
import json
import os
from pathlib import Path
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from clients import discover
from settings import BINARIES, PROVIDERS


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def window(used, reset):
    if type(used) not in (int, float) or not 0 <= used <= 100:
        raise ValueError("Invalid quota")
    return {"used_pct": used, "reset": reset or None}


def codex_details(data):
    result = {}
    tier = data["rateLimits"].get("planType")
    if isinstance(tier,str) and re.fullmatch(r"[a-z0-9_]{1,48}",tier) and tier != "unknown":
        result["tier"] = tier
    summary = data.get("rateLimitResetCredits")
    count = summary.get("availableCount") if isinstance(summary,dict) else None
    if type(count) is int and count >= 0:
        details = []
        credits = summary.get("credits")
        for item in credits if isinstance(credits,list) else []:
            if isinstance(item,dict) and item.get("status") == "available":
                expiry = item.get("expiresAt")
                details.append(dict(expires=expiry if type(expiry) is int else None))
        result["bank"] = dict(count=count,details=details[:count],source="Codex app-server")
    return result


def codex(binary, metadata=None):
    calls = [
        ("initialize", {"clientInfo": {"name": "jury_usage", "version": "1.0"}}),
        ("account/rateLimits/read", {"excludeResetCreditDetails": False}),
    ]
    import threading
    with subprocess.Popen([binary, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True) as proc:
        timeout = threading.Timer(12, proc.kill)
        timeout.start()
        try:
            for i, (method, params) in enumerate(calls, 1):
                proc.stdin.write(json.dumps(dict(id=i, method=method, params=params, jsonrpc="2.0"))+"\n")
                proc.stdin.flush()
                response = next(msg for msg in map(json.loads, proc.stdout) if msg.get("id")==i)
                data = response["result"]
            if metadata is not None:
                metadata.update(codex_details(data))
            data = data["rateLimits"]
        finally:
            timeout.cancel()
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
    return {{10080:"weekly",300:"five_hour"}.get(row["windowDurationMins"],str(row["windowDurationMins"])+"min"): window(row["usedPercent"], row.get("resetsAt"))
            for row in (data.get("primary"), data.get("secondary")) if row}


def agy(binary):
    def run(*args):
        return subprocess.check_output([binary, *args], stdin=subprocess.DEVNULL,
                                       stderr=subprocess.STDOUT, timeout=8, text=True)
    if not re.search(r"(?m)^\s*usage\s+", run("--help")) or "--json" not in run("usage", "--help"):
        return {}
    data = json.loads(run("usage", "--json"))
    result = {}
    for line in data["response"].splitlines():
        fields = line.split("\t")
        if len(fields) != 4:
            continue
        group, period, remaining, reset = fields
        if (period in ("Weekly Limit Remaining", "Five Hour Limit Remaining")
                and re.fullmatch(r"[A-Za-z0-9 ._-]{1,64}", group)
                and re.fullmatch(r"\d+(?:\.\d+)?%", remaining)
                and re.fullmatch(r"[0-9T:Z.+-]*", reset)):
            result[group+" "+period.split(" Limit")[0]] = window(100-float(remaining[:-1]), reset)
    return result


def screen(raw):
    """Render cursor-addressed plain text in our small, fixed terminal."""
    rows = [[" "]*140 for _ in range(60)]
    x = y = 0
    for part in re.findall(r"\033\][^\007]*\007|\033\[[0-?]*[ -/]*[@-~]|\033[78]|.",raw,re.S):
        if part.startswith("\033["):
            code, arg = part[-1], part[2:-1]
            if not re.fullmatch("[0-9;]*", arg):
                continue
            vals = [int(i or 1) for i in arg.split(";")]
            n = vals[0]
            if code == "H":
                x, y = (vals+[1])[1]-1, n-1
            elif code == "G":
                x = n-1
            elif code in "ABCD":
                y += n*((code=="B")-(code=="A"))
                x += n*((code=="C")-(code=="D"))
            elif code == "J" and n == 2:
                rows = [[" "]*140 for _ in range(60)]
            elif code == "K" and 0 <= y < 60 and 0 <= x < 140:
                rows[y][x:] = [" "]*(140-x)
        elif part == "\r":
            x = 0
        elif part == "\n":
            y += 1
        elif len(part)==1 and part.isprintable() and 0 <= y < 60 and 0 <= x < 140:
            rows[y][x] = part
            x += 1
    return "\n".join("".join(row).strip() for row in rows)


def claude_windows(text):
    out = {}
    rows = text.splitlines()
    for i, line in enumerate(rows):
        m = re.search(r"Current (session|week(?: \([a-zA-Z0-9 .-]+\))?)", line, re.I)
        if not m:
            continue
        area = " ".join(rows[i:i+3])
        value = re.search(r"(\d+(?:\.\d+)?)% used", area)
        reset = re.search(r"Resets (.{1,60}?)\s*(?:·|$)", area)
        if value:
            out[m[0]] = window(float(value[1]), reset[1] if reset else None)
    return out


def claude(binary):
    if os.name != "posix":
        return {}
    import pty
    import select
    import struct
    import fcntl
    import termios
    # Use only a pre-trusted Claude scratch workspace. Never accept a trust dialog.
    base = Path.home()/"Library/Application Support/Claude/scratch-workspaces"
    projects = json.loads((Path.home()/".claude.json").read_text(encoding="utf-8"))["projects"]
    cwd = next(p for key, item in reversed(list(projects.items()))
               if item.get("hasTrustDialogAccepted") and (p := Path(key)).is_relative_to(base)
               and p.is_dir() and p.resolve().is_relative_to(base.resolve()))
    master, slave = pty.openpty()
    proc = None
    try:
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH",60,140,0,0))
        proc = subprocess.Popen([binary,"--safe-mode","--strict-mcp-config","--tools",""],
                                cwd=cwd, env=dict(os.environ,TERM="xterm-256color"),
                                stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
        data = bytearray()
        def collect(seconds):
            end = time.monotonic()+seconds
            while time.monotonic()<end and len(data)<500000 and proc.poll() is None:
                if select.select([master],[],[],max(0,end-time.monotonic()))[0]:
                    data.extend(os.read(master,32768))
            return screen(data.decode("utf-8","replace"))
        start = collect(2.5)
        if "Safe mode" not in start or "❯" not in start or "trust" in start.lower():
            return {}
        os.write(master,b"/usage")
        options = collect(0.7)
        if not re.search(r"/usage\s+Show session cost, plan usage", options):
            return {}
        os.write(master,b"\r")
        view = collect(3.2)
        if "Refreshing usage" in view:
            view = collect(3)
        return claude_windows(view) if "Refreshing usage" not in view else {}
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        os.close(master)
        os.close(slave)


def codexbar(binary, provider):
    """Local CLI-only fallback. Project only fresh numeric windows from one account."""
    raw = subprocess.check_output(
        [str(binary), "usage", "--provider", provider, "--source", "cli",
         "--format", "json", "--no-credits"], timeout=12, stdin=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, cwd=binary.parent)
    rows = json.loads(raw)
    if not isinstance(rows, list) or len(rows) != 1:
        return {}
    row = rows[0]
    if row.get("provider") != provider or row.get("error"):
        return {}
    usage = row["usage"]
    stamp = datetime.fromisoformat(usage["updatedAt"].replace("Z", "+00:00"))
    if not 0 <= (datetime.now(timezone.utc)-stamp).total_seconds() <= 300:
        return {}
    values = {}
    for slot in ("primary", "secondary", "tertiary"):
        data = usage.get(slot)
        if not data:
            continue
        minutes = data.get("windowMinutes")
        if type(minutes) is not int or not 0 < minutes <= 525600:
            continue
        reset = data.get("resetsAt")
        if reset:
            parsed = datetime.fromisoformat(reset.replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed <= stamp:
                continue
            reset = parsed.astimezone(timezone.utc).isoformat()
        values[f"{slot} {minutes}min"] = window(data["usedPercent"], reset)
    return values


CODEXBAR = Path.home()/".config/review-with-jury/tools/codexbar"/(
    "codexbar.exe" if os.name == "nt" else "codexbar")


def capture(seats):
    def read(seat):
        metadata = {}
        try:
            binary = discover(BINARIES[seat])
            if seat == "A" and binary:
                try:
                    status = json.loads(subprocess.check_output([binary,"auth","status","--json"],
                        stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5))
                    tier = status.get("planTier")
                    if status.get("loggedIn") and isinstance(tier,str) and re.fullmatch(r"[a-z0-9_]{1,48}",tier):
                        metadata["tier"] = tier
                except (ValueError,AttributeError,OSError,subprocess.SubprocessError):
                    pass
            if binary and seat == "C":
                values = codex(binary,metadata)
            else:
                values = {"A":claude,"B":agy}[seat](binary) if binary else {}
        except Exception:
            values = {}
        reader = "provider"
        if not values and CODEXBAR.is_file():
            try:
                values = codexbar(CODEXBAR, PROVIDERS[seat])
                reader = "codexbar"
            except Exception:
                pass
        return {**metadata, "at":now(), "source":PROVIDERS[seat], "reader":reader if values else None,
                "scope":"account", "windows":values,
                "status":"observed" if values else "unavailable"}
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(zip(seats, pool.map(read, seats)))


def changes(start, end):
    rows = []
    for seat, result in start.items():
        for key, before in result["windows"].items():
            after = end.get(seat,{}).get("windows",{}).get(key)
            diff, reason = None, None
            if after and result.get("account","default") != end[seat].get("account","default"):
                reason = "account changed"
            elif result.get("reader") != end.get(seat, {}).get("reader") and after:
                reason = "reader changed"
            elif not after:
                reason = "missing end reading"
            elif any(result.get(k) != end[seat].get(k) for k in ("tier","plan_version")):
                reason = "plan changed or unverified"
            elif result.get("history_error") or end[seat].get("history_error"):
                reason = "history unavailable"
            elif before.get("segment") != after.get("segment"):
                reason = "window interrupted"
            elif any(w.get("source") or w.get("reset_source") for w in (before, after)):
                reason = "supplementary reading"
            elif not before["reset"] or before["reset"] != after["reset"]:
                reason = "reset changed or unavailable"
            elif after["used_pct"] < before["used_pct"]:
                reason = "meter decreased"
            else:
                diff = round(after["used_pct"] - before["used_pct"],4)
            rows.append(dict(seat=seat, window=key, used_points=diff, unavailable=reason))
    return rows
