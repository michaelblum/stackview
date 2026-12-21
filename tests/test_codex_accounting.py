"""Synthetic CLI sessions only. No provider commands or network access."""
import copy
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/review-with-jury/scripts"))
import telemetry


def counts(n):
    return dict(input_tokens=n*10, cached_input_tokens=n*4, output_tokens=n,
                reasoning_tokens=0, cache_write_tokens=0)


class CodexAccounting(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.log = root/"session.jsonl"
        rates = root/"rates.json"
        rates.write_text(json.dumps({"openai":{"models":{"small":{"cost":{
            "input":2, "output":4, "cache_read":1}}}}}))
        self.args = SimpleNamespace(command="accounting", codex_log=None, agy_db=None,
                                    prices=rates, as_of=date.today().isoformat(),
                                    max_age=30, supplement=[])
        self.route = dict(provider="codex", route="cli", version="0.179.0",
                          model="small", effort="low")
        self.tasks = []
        self.keys = {}
        self.state = dict(routes={"C":self.route}, sessions={"C":"bound-thread"},
                          tasks=self.tasks, audit=[])
        for stage, n in zip(("walk","review","check","decide"), (3,7,9,14)):
            self.keys["C",stage] = "key-"+stage
            self.tasks.append(dict(seat="C", step=stage, state="received", digest=stage,
                                   elapsed_s=1, meta=dict(reported_model="small",reported_tokens=counts(n))))

    def run_report(self):
        return telemetry.benchmark(self.state, self.keys, self.args)["tasks"]

    def write_log(self, thread="bound-thread", suffix=""):
        self.args.codex_log = self.log
        events = [("session_meta",dict(id=thread,source="exec"))]
        for (_, stage), n in zip(self.keys, (3,7,9,14)):
            events.extend([
                ("turn_context",dict(model="small",effort="low")),
                ("response_item",dict(type="function_call_output",output="END key-"+stage+suffix)),
                ("event_msg",dict(type="token_count",info=dict(total_token_usage=counts(n-1)))),
                ("event_msg",dict(type="token_count",info=dict(total_token_usage=counts(n)))),
                ("event_msg",dict(type="task_complete"))])
        self.log.write_text("\n".join(json.dumps(dict(type=k,payload=v)) for k,v in events))

    def test_four_turns_delta_price_and_idempotence(self):
        before = copy.deepcopy(self.state)
        rows = self.run_report()
        self.assertEqual([r["counters"] for r in rows], list(map(counts,[3,4,2,5])))
        self.assertAlmostEqual(sum(r["estimated_usd"] for r in rows), 14*20/1e6)
        self.assertEqual(rows,self.run_report())
        self.assertEqual(before,self.state)

    def test_missing_baseline_and_recovery(self):
        self.tasks[1].update(state="failed",meta=None)
        rows = self.run_report()
        for r in rows[1:3]:
            self.assertEqual((r["scope"],r["counters"],r["estimated_usd"]),("unknown",{},None))
        self.assertEqual(rows[3]["counters"],counts(5))

    def test_reset_subset_and_shape(self):
        for change in (dict(input_tokens=1),dict(cached_input_tokens=60),
                       dict(reasoning_tokens=5),dict(total_tokens=77)):
            self.tasks[1]["meta"]["reported_tokens"] = dict(counts(7),**change)
            row = self.run_report()[1]
            self.assertFalse(row["counters"])
            self.assertIsNone(row["estimated_usd"])

    def test_unrecognized_version_needs_turn_evidence(self):
        self.route["version"] = "future"
        rows = self.run_report()
        self.assertEqual(rows[0]["counters"],counts(3))
        self.assertTrue(all(r["scope"]=="unknown" for r in rows[1:]))
        self.write_log()
        self.tasks[1]["meta"]["reported_tokens"] = counts(4)  # already per turn
        self.assertEqual(self.run_report()[1]["counters"],counts(4))

    def test_only_matching_log_with_completed_markers(self):
        self.write_log(thread="different")
        self.assertFalse(any(r["counters"] for r in self.run_report()))
        self.write_log(suffix="-wrong")
        self.assertFalse(any(r["counters"] for r in self.run_report()))
        self.write_log()
        self.log.write_text("\n".join(self.log.read_text().splitlines()[:-1]))
        self.assertEqual(self.run_report()[-1]["scope"],"unknown")

    def test_receipt_disagreement_and_model_evidence(self):
        self.write_log()
        self.tasks[1]["meta"]["reported_tokens"] = counts(8)
        self.assertIsNone(self.run_report()[1]["estimated_usd"])
        self.args.command = "benchmark"
        self.state.update(started="2026-01-01T00:00:00")
        rows = self.run_report()
        self.assertEqual(rows[0]["observed_effort"],"low")
        self.assertEqual(rows[0]["model_source"],"cli-turn")
        self.assertNotIn("counters",json.dumps(rows))
        self.assertNotIn("bound-thread",json.dumps(rows))

    def test_reconciled_peak_for_tiered_prices(self):
        events = [("session_meta",dict(id="bound-thread",source="exec")),
                  ("turn_context",dict(model="small")),
                  ("response_item",dict(type="function_call_output",output="END key-walk"))]
        def read(second):
            stream = list(events)
            for n,part in [(11000,11000),(11000,11000),(23000,second)]:
                stream.append(("event_msg",dict(type="token_count",info=dict(
                    total_token_usage=counts(n),last_token_usage=counts(part)))))
            stream.append(("event_msg",dict(type="task_complete")))
            self.log.write_text("".join(json.dumps(dict(type=t,payload=p))+"\n" for t,p in stream))
            return telemetry.codex_turns(self.log,"bound-thread",["key-walk"],cli=True)["key-walk"]
        row=read(12000)
        self.assertEqual(row["peak_input"],120000)
        self.assertNotIn("peak_input",read(11000))
        catalog=json.loads(self.args.prices.read_text())
        catalog["openai"]["models"]["small"]["cost"]["context_over_200k"]={"input":4}
        args=(catalog,"codex","small",row["tokens"])
        self.assertIsNone(telemetry.estimate(*args))
        self.assertIsNone(telemetry.estimate(*args,peak_input=200000))
        self.assertAlmostEqual(telemetry.estimate(*args,peak_input=row["peak_input"]),.46)
