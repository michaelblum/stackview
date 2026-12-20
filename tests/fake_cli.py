"""Offline provider double launched by the integration tests in an empty PATH."""
import json
import os
import sys
import time
from pathlib import Path

args = sys.argv[1:]
events = Path(os.environ["TEST_EVENTS"])
mode = os.environ.get("TEST_CASE", "")
if "--help" in args:
    if mode != "old":
        print("-p --effort --permission-mode --output-format --tools --strict-mcp-config "
              "--disallowedTools --resume --conversation --json --model -c --skip-git-repo-check "
              "--sandbox --mode")
    sys.exit(0)

seat = Path.cwd().name
assert Path(sys.argv[0]).name == dict(A="claude", B="agy", C="codex")[seat]
phase = next(s for s in ("walk", "review", "check", "decide") if any(s + ".md" in a for a in args))
packet = Path(phase + ".md").read_text(encoding="utf-8")
assert "private fixture" in packet and "private fixture" not in str(args)
assert not any("dangerous" in a or a in ("--last", "--continue") for a in args)
with (events / seat).open("a", encoding="utf-8") as log:
    log.write(phase + "\n")
thread = "thread-" + seat
if (events / seat).read_text().count("\n") > 1:
    assert thread in args
    assert dict(A="--resume", B="--conversation", C="resume")[seat] in args
if mode == "delay":
    time.sleep(20)
if mode == "barrier":
    until = time.monotonic() + 4
    while len(list(events.iterdir())) < 3 and time.monotonic() < until:
        time.sleep(0.02)
    assert len(list(events.iterdir())) == 3
if mode == "bad-session":
    thread = "unrelated"
if mode == "denied":
    print("Tool denied", file=sys.stderr)
if mode == "exit":
    sys.exit(8)
if mode == "malformed":
    print("{")
    sys.exit(0)

response = "Test report\n" + packet.splitlines()[-1]
if mode == "truncated":
    response = "Incomplete"
if mode == "fenced":
    response = "\x60\x60\x60markdown\n" + response + "\n\x60\x60\x60"
model = "different" if mode == "wrong-model" else "example"
if seat == "A":
    assert "--strict-mcp-config" in args and args[args.index("--tools")+1] in ("default", "Read,Glob,Grep")
    print(json.dumps(dict(session_id=thread, result=response, subtype="success",
                          is_error=False, model=model)))
elif seat == "B":
    assert "--mode" in args and "plan" in args and "--sandbox" in args
    assert "--disable-slash-commands" not in args
    print(json.dumps(dict(conversation_id=thread, status="SUCCESS", response=response, model=model)))
else:
    assert 'sandbox_mode="read-only"' in args
    print(json.dumps(dict(type="thread.started", thread_id=thread, model=model)))
    print(json.dumps(dict(type="item.completed", item=dict(type="agent_message", text=response))))
    print(json.dumps(dict(type="turn.completed", usage=dict(output_tokens=24))))
