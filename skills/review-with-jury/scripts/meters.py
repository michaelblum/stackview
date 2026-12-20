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


def codex(binary):
    calls = [
        ("initialize", {"clientInfo": {"name": "jury_usage", "version": "1.0"}}),
        ("account/rateLimits/read", {"excludeResetCreditDetails": True}),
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


def capture(seats):
    def read(seat):
        try:
            binary = discover(BINARIES[seat])
            values = {"A":claude,"B":agy,"C":codex}[seat](binary) if binary else {}
        except Exception:
            values = {}
        return {"at":now(), "source":PROVIDERS[seat], "windows":values,
                "status":"observed" if values else "unavailable"}
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(zip(seats, pool.map(read, seats)))


def changes(start, end):
    rows = []
    for seat, result in start.items():
        for key, before in result["windows"].items():
            after = end.get(seat,{}).get("windows",{}).get(key)
            diff, reason = None, None
            if not after:
                reason = "missing end reading"
            elif not before["reset"] or before["reset"] != after["reset"]:
                reason = "reset changed or unavailable"
            elif after["used_pct"] < before["used_pct"]:
                reason = "meter decreased"
            else:
                diff = round(after["used_pct"] - before["used_pct"],4)
            rows.append(dict(seat=seat, window=key, used_points=diff, unavailable=reason))
    return rows
