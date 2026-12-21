"""Offline black-box checks. No sign-in, CLI installation or API keys required."""
import concurrent.futures
import csv
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "review-with-jury"
JURY = SKILL / "scripts" / "jury.py"
FAKE = Path(__file__).with_name("fake_cli.py")
sys.path.insert(0, str(JURY.parent))

import clients
import scorecard
import report


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="jury test ")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.run_dir = self.base / "run"
        self.events = self.base / "events"
        self.bin = self.base / "bin"
        self.events.mkdir()
        self.bin.mkdir()
        self.brief = self.base / "brief.md"
        self.brief.write_text("private fixture \u2728 $() &\n", encoding="utf-8")
        self.env = dict(os.environ, HOME=str(self.base), USERPROFILE=str(self.base),
                        PATH=str(self.bin), TEST_EVENTS=str(self.events),
                        PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")

    def spawn(self, command, *args, case=""):
        argv = [sys.executable, "-B", str(JURY), command]
        if command not in ("plan", "demo"):
            argv.append(str(self.run_dir))
        return subprocess.Popen([*argv, *map(str, args)], cwd=self.base, text=True, encoding="utf-8",
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env=dict(self.env, TEST_CASE=case))

    def call(self, *args, fail=False, case="", raw=False):
        process = self.spawn(*args, case=case)
        try:
            out, err = process.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise
        self.assertEqual(process.returncode != 0, fail, (args, out, err))
        if fail:
            self.assertNotIn("Traceback", err)
            return err
        return out if raw else json.loads(out)

    def issue(self, phase="walk"):
        return self.call("prepare", phase, self.brief)

    def init(self, *args, **kw):
        return self.call("init", "--host", "codex", "--probe", *args, **kw)


class Configuration(Fixture):
    def test_progress_lifecycle(self):
        info = self.init("--native", "--seats", "codex", "--project", "Sample", "--kind", "mock")
        path = self.base/".config/review-with-jury/active"/(info["run"]+".json")
        self.assertEqual(json.loads(path.read_text())["states"], {"codex":"waiting"})
        self.assertEqual(json.loads(path.read_text())["kind"], "mock")
        self.issue()
        self.assertEqual(json.loads(path.read_text())["states"], {"codex":"issued"})
        self.assertNotIn("private fixture",path.read_text())
        self.call("close","walk","done","--partial")
        self.assertFalse(path.exists())

    def test_private_progress(self):
        self.init("--native", "--seats", "codex", "--no-history")
        self.issue()
        self.assertFalse((self.base/".config/review-with-jury/active").exists())

    def test_each_host_can_reserve_only_its_own_seat(self):
        for host, seat in (("claude", "A"), ("antigravity", "B"), ("codex", "C")):
            plan = self.call("plan", "--host", host, "--native")
            self.assertEqual(plan["routes"][seat]["route"], "native")
            self.assertEqual(plan["live_calls"], 0)
            self.assertFalse(plan["routes_available"])
        self.assertFalse(self.run_dir.exists())

    def test_distinct_modes_and_limits(self):
        for mode, count, minutes in (("quick", 3, 10), ("verify", 9, 30), ("full", 12, 60)):
            plan = self.call("plan", "--host", "codex", "--mode", mode)
            self.assertEqual((plan["max_assignments"], plan["minutes"]), (count, minutes))
            self.assertIsNone(plan["routes"]["A"]["model"])

    def test_config_and_overrides(self):
        path = self.base / "settings.json"
        path.write_text(json.dumps(dict(mode="quick", profile="code", minutes=25,
                                        seats=["claude", "codex"], models={"codex": "chosen"},
                                        efforts={"C": "high"})))
        plan = self.call("plan", "--host", "codex", "--native", "--config", path,
                         "--minutes", "12", "--model", "C=override")
        self.assertEqual(plan["max_assignments"], 2)
        self.assertEqual(plan["routes"]["B"]["route"], "omitted")
        self.assertEqual(plan["routes"]["C"]["model"], "override")
        self.assertEqual(plan["routes"]["C"]["effort"], "high")
        self.assertEqual(plan["minutes"], 12)

    def test_reject_unsafe_or_ambiguous_settings(self):
        for flags in (("--minutes", "91"), ("--seats", "C,codex"), ("--effort", "B=unknown"),
                      ("--native", "--desktop", "C=conflict"), ("--model", "A=oops;foo"),
                      ("--seats", "codex", "--desktop", "A=unexpected")):
            self.call("plan", "--host", "codex", *flags, fail=True)
        path = self.base / "bad.json"
        for content in ('{"mode":"quick","mode":"verify"}', '{"executable":"override"}',
                        '{"models":[]}', '{"minutes":true}', '{"mode":[]}'):
            path.write_text(content)
            self.call("plan", "--host", "codex", "--config", path, fail=True)

    def test_missing_route_never_substitutes(self):
        self.init(fail=True)
        self.assertFalse(self.run_dir.exists())

    def test_past_clock(self):
        self.init("--seats", "codex", "--native", "--started-at", int(time.time()) - 2400, fail=True)

    def test_profile_isolation(self):
        for profile in ("code", "general", "product", "assessment"):
            self.run_dir = self.base / profile
            rubric = self.base / "rubric.md"
            rubric.write_text("PRIVATE CRITERIA")
            self.init("--native", "--seats", "codex", "--profile", profile, "--rubric", rubric)
            for step in ("walk", "review"):
                packet = self.issue(step)
                text = (self.run_dir / "C" / (step + ".md")).read_text(encoding="utf-8")
                self.assertEqual("PRIVATE CRITERIA" in text, step == "review")
                if step == "walk":
                    self.call("bind", step, "C", "fixture")
                    (self.run_dir / "C" / "walk.done.md").write_text("Report\n" + text.splitlines()[-1])
                    self.call("collect", step)
                    self.call("advance", step, "done")
                else:
                    self.assertEqual(packet["C"]["handle"], "fixture")
                    self.assertEqual("deterministic scoring" in text, profile == "assessment")
                    self.assertEqual("regressions" in text, profile == "code")

    def test_manual_quick_and_duplicate_receipt(self):
        self.init("--native", "--mode", "quick", "--seats", "codex,agy", "--desktop", "B=browser")
        self.issue("review")
        for seat in "BC":
            folder = self.run_dir / seat
            end = (folder / "review.md").read_text(encoding="utf-8").splitlines()[-1]
            out = folder / "review.done.md"
            out.write_text("report\nEND wrong")
            self.call("bind", "review", seat, seat + "-id")
            self.call("bind", "review", seat, "another", fail=True)
            self.assertIn(seat, self.call("collect", "review")["pending"])
            out.write_text("report\n" + end)
            self.assertIn(seat, self.call("collect", "review")["received"])
            out.write_text("overwritten")
            self.assertTrue(self.call("read", "review", seat, raw=True).startswith("report"))
        self.assertFalse(self.call("collect", "review")["received"])
        self.call("advance", "review", "extra", fail=True)
        self.call("close", "review", "finished")
        self.call("close", "review", "again", fail=True)

    def test_fabricated_success_is_rejected(self):
        for provider in ("claude", "antigravity", "codex"):
            spec = {"provider": provider, "model": None, "effort": None}
            with self.assertRaises(ValueError):
                clients.decode(spec, '{"type":"turn.failed","is_error":true,"status":"ERROR"}')


@unittest.skipUnless(os.name == "posix", "Fake CLI launchers require POSIX")
class ProcessChecks(Fixture):
    def setUp(self):
        super().setUp()
        for name in ("claude", "agy", "codex"):
            path = self.bin / name
            path.write_bytes(b"#!" + os.fsencode(sys.executable) + b"\n" + FAKE.read_bytes())
            path.chmod(0o700)

    def batch(self, phase="walk", **kw):
        return self.call("batch", phase, "--live", **kw)

    def test_help_and_live_gate(self):
        self.call("plan", "--host", "codex", "--probe")
        self.init(case="old", fail=True)
        self.init()
        self.issue()
        self.call("batch", "walk", fail=True)
        self.call("batch", "walk", "--li", fail=True)
        self.assertEqual(list(self.events.iterdir()), [])

    def test_all_phases_parallel_and_resume(self):
        self.init("--mode", "full")
        for phase in scorecard.STEPS:
            self.issue(phase)
            for seat in ("A","B","C"):
                packet = (self.run_dir/seat/(phase+".md")).read_text(encoding="utf-8")
                self.assertIn("personally inspect rendered pixels",packet)
                self.assertIn("withhold visual approval",packet)
            self.call("prepare", phase, self.brief, fail=True)
            values = self.batch(phase, case="barrier" if phase == "walk" else "fenced")
            self.assertEqual(set(values.values()), {"received"})
            self.batch(phase, fail=True)
            if phase != "decide":
                self.call("advance", phase, "done")
        self.call("advance", "decide", "extra", fail=True)
        self.call("close", "decide", "cap")
        status = self.call("status")
        self.assertEqual(len(status["tasks"]), 12)
        self.assertEqual(status["sessions"]["C"], "thread-C")
        path = self.run_dir / "private" / "findings.csv"
        path.write_bytes((SKILL / "references" / "demo.csv").read_bytes())
        self.assertEqual(self.call("score")["final"]["confirmed"], 5)

    def test_claim_race(self):
        self.init()
        self.issue()
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            jobs = list(pool.map(lambda _: self.spawn("batch", "walk", "--live"), range(2)))
            for p in jobs:
                p.communicate(timeout=12)
        self.assertEqual([p.returncode for p in jobs].count(0), 1)
        self.assertEqual([x.read_text() for x in self.events.iterdir()], ["walk\n"] * 3)

    def test_wrong_conversation(self):
        self.init()
        self.issue()
        self.batch()
        self.call("advance", "walk", "done")
        self.issue("review")
        self.batch("review", case="bad-session", fail=True)
        self.assertEqual(sum(t["state"] == "failed" for t in self.call("status")["tasks"]), 3)

    def test_partial_panel_and_quorum(self):
        self.init("--seats", "claude,codex")
        self.issue()
        self.batch()
        self.call("exclude", "walk", "A", "coverage")
        self.call("advance", "walk", "missing", fail=True)
        self.call("advance", "walk", "missing", "--partial")
        self.issue("review")
        self.assertEqual(self.batch("review"), {"C": "received"})
        self.call("advance", "review", "insufficient", fail=True)
        self.call("close", "review", "solo")

    def test_changed_packet(self):
        self.init("--seats", "codex")
        self.issue()
        (self.run_dir / "C" / "walk.md").write_text("changed")
        self.batch(fail=True)
        self.assertFalse(list(self.events.iterdir()))

    def test_failure_consumes_slot(self):
        for case in ("exit", "denied", "malformed", "truncated", "wrong-model"):
            self.run_dir = self.base / case
            self.init("--model", "A=example", "--mode", "quick", "--seats", "claude")
            self.issue("review")
            self.batch("review", case=case, fail=True)
            self.batch("review", fail=True)
            self.assertEqual(self.call("status")["tasks"][0]["state"], "failed")

    def test_stop_running(self):
        self.init()
        self.issue()
        p = self.spawn("batch", "walk", "--live", case="delay")
        deadline = time.monotonic() + 5
        while len(list(self.events.iterdir())) < 3 and time.monotonic() < deadline:
            time.sleep(.03)
        self.call("close", "walk", "cancelled", "--partial")
        p.communicate(timeout=6)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual({t["state"] for t in self.call("status")["tasks"]}, {"missing"})

    def test_expired(self):
        self.init()
        self.issue()
        with sqlite3.connect(self.run_dir / "private" / "run.db") as db:
            db.execute("UPDATE run SET start=start-7200")
        db.close()
        self.batch(fail=True)
        self.assertFalse(list(self.events.iterdir()))


class Scorecard(Fixture):
    def test_deltas_and_tied_benchmark(self):
        c = report.demo()
        self.assertEqual(c["provisional_best_solo"], ["A", "C"])
        self.assertEqual(c["check_effect"]["confirmed_no_longer_retained"], ["F05"])
        self.assertEqual(c["decision_effect"]["confirmed_added"], ["F05"])
        self.assertEqual(c["total_effect"]["confirmed_added"], ["F06"])
        self.assertEqual(c["confirmed_false_alarms_dropped"], ["F04", "F08"])
        self.assertEqual(c["open_items"], ["F07"])

    def test_offline_no_overwrite(self):
        out = self.base / "card.html"
        self.call("demo", "--format", "html", "--out", out, raw=True)
        text = out.read_text(encoding="utf-8")
        self.assertIn("Synthetic example", text)
        self.assertNotIn("<script", text)
        self.assertNotIn("Repeating a request", text)
        self.call("demo", "--out", out, fail=True)
        self.assertFalse(list(self.events.iterdir()))

    def test_ledger_validation_and_privacy(self):
        path = self.base / "ledger.csv"
        def write(key="F01", truth="unknown", proof=""):
            with path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(scorecard.COLUMNS)
                writer.writerow([key, "review", "A", "low", truth, proof, "open", "open",
                                 "private quote", "pending"])
        write()
        card = scorecard.scores(path)
        self.assertIsNone(card["solo"]["A"]["precision_among_resolved"])
        self.assertNotIn("private quote", json.dumps(card))
        with self.assertRaises(ValueError):
            scorecard.scores(path, ["B"])
        write(truth="true")
        with self.assertRaises(ValueError):
            scorecard.scores(path)
        write(key="<tag>")
        with self.assertRaises(ValueError):
            scorecard.scores(path)


if __name__ == "__main__":
    unittest.main()
