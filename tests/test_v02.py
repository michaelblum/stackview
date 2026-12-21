"""Offline acceptance checks for separate judgment and measurement channels."""
import csv
import json
import sqlite3
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/review-with-jury/scripts"))
import clients
import judgments
import jury
import report
import telemetry as t


class Features(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.args = SimpleNamespace(codex_log=None, agy_db=None,
                                    max_age=30, supplement=[])
        self.state = dict(routes={"B":dict(route="cli", provider="antigravity", model="requested", effort=None)},
                          tasks=[dict(seat="B", step="walk", state="received", digest="digest",
                                      elapsed_s=4, meta={"reported_tokens":{"total_tokens":42}})],
                          sessions={"B":"session"}, audit=[])

    def test_ui_instructions_reach_hosts_and_all_routes(self):
        skills = Path(__file__).resolve().parents[1]/"skills"
        for name in ("review-with-jury","route-work"):
            host = (skills/name/"SKILL.md").read_text(encoding="utf-8")
            self.assertIn("personally inspect rendered pixels",host)
            self.assertIn("final integrated render",host)
        for profile in jury.settings.PROFILES:
            common = jury.load_prompts(profile)["common"]
            self.assertIn("personally inspect rendered pixels",common)
            self.assertIn("withhold visual approval",common)
        for provider in ("codex","claude","antigravity"):
            spec = dict(provider=provider, executable=provider, model=None, effort=None, purpose="work")
            prompt = clients.argv(spec,"task")[-1 if provider=="codex" else 2]
            self.assertIn("personally inspect rendered pixels",prompt)
            self.assertIn("withhold visual approval",prompt)

    def test_critique_prompts(self):
        p = jury.load_prompts("critique")
        self.assertIn("personal taste", p["review"])
        self.assertNotIn("personal taste", p["walk"])
        self.assertIn("different priorities", p["check"])
        self.assertIn("final call", p["decide"])
        self.assertNotIn("personal taste", jury.load_prompts("code")["review"])

    def test_judgment_only_and_privacy(self):
        p = self.root/"judgments.csv"
        with p.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(judgments.COLUMNS)
            w.writerow(["J1","taste","A+C","B","test","readers","PRIVATE","second"])
        data = judgments.summarize(p, set("ABC"))
        self.assertEqual(data["J1"]["dissenters"], 1)
        card = dict(status="No facts", judgments=data)
        for text in (report.markdown(card, False), report.html(card, False)):
            self.assertIn("J1", text)
            self.assertNotIn("PRIVATE", text)
        with self.assertRaises(ValueError):
            judgments.summarize(p, set("AC"))
        p.write_text(p.read_text().replace("A+C","A+B"))
        with self.assertRaises(ValueError):
            judgments.summarize(p, set("ABC"))

    def test_turn_correlation_and_wrong_child(self):
        p = self.root/"rollout"
        events = [("session_meta",dict(agent_path="/child",parent_thread_id="parent"))]
        for key, value in zip(["one","two","three"],[25,41,1]):
            events.extend([("turn_context",dict(model="fresh",effort="high")),
                           ("response_item",dict(type="function_call_output",output="END "+key)),
                           ("event_msg",dict(type="token_count",info=dict(total_token_usage=dict(input_tokens=value)))),
                           ("event_msg",dict(type="task_complete"))])
        p.write_text("\n".join(json.dumps(dict(type=k,payload=v)) for k,v in events))
        turns = t.codex_turns(p,"/child",["one","two","three"])
        self.assertEqual(turns["two"]["tokens"]["input_tokens"],16)
        self.assertNotIn("tokens",turns["three"])
        with self.assertRaises(ValueError):
            t.codex_turns(p,"/other",["one"])

    def test_generation_zero_size_and_mixed_models(self):
        p = self.root/"session.db"
        db = sqlite3.connect(p)
        db.execute("CREATE TABLE gen_metadata(idx INTEGER, size INTEGER, data BLOB)")
        for name in (b"model-a",b"model-b",b"M532"):
            sub = bytes([154,1,len(name)])+name
            db.execute("INSERT INTO gen_metadata VALUES(0,0,?)",(bytes([10,len(sub)])+sub,))
        db.commit()
        db.close()
        self.assertEqual(t.agy_models(p,"session"), ["model-a","model-b"])
        self.args.agy_db = p
        b = t.benchmark(self.state,{},self.args)
        self.assertTrue(b["warnings"])
        self.assertIsNone(b["tasks"][0]["observed_model"])
        self.assertNotIn("tokens", json.dumps(b))
        self.assertNotIn("digest",json.dumps(b))

    def test_alias_resolution_and_mismatch(self):
        spec = dict(provider="claude", model="sonnet", effort=None)
        doc = dict(session_id="a", result="ok", is_error=False, modelUsage={"claude-sonnet-12":{}})
        self.assertEqual(clients.decode(spec,json.dumps(doc))[2]["reported_model"], "claude-sonnet-12")
        spec["model"]="opus"
        with self.assertRaises(ValueError):
            clients.decode(spec, json.dumps(doc))

    def test_changed_cli_envelope(self):
        doc = dict(status="SUCCESS",conversation_id="x",response="text",
                   modelId="next",usageMetadata=dict(promptTokenCount=23,output_tokens=True,secret="PRIVATE"))
        _,_,m = clients.decode(dict(provider="antigravity",model=None,effort=None),json.dumps(doc))
        self.assertEqual(m["reported_tokens"],{"input_tokens":23})
        self.assertEqual(m["reported_model"],"next")
        self.assertNotIn("PRIVATE",str(m))

    def test_supplement_fallback_drift_and_staleness(self):
        p = self.root/"addon"
        self.args.supplement = [p]
        doc = dict(source="local",version=1,as_of=str(date.today()),
                   records=[dict(digest="digest",scope="turn",model="alt",estimated_usd=0.25)])
        p.write_text(json.dumps(doc))
        b = t.benchmark(self.state,{},self.args)
        self.assertEqual(b["tasks"][0]["observed_model"],"alt")
        self.assertNotIn("estimated_usd",json.dumps(b))
        self.state["tasks"][0]["meta"]["reported_model"]="direct"
        r = t.benchmark(self.state,{},self.args)["tasks"][0]
        self.assertEqual(r["confidence"],"conflicting")
        self.assertEqual(r["observed_model"],"direct")
        doc["as_of"]="2001-01-01"
        p.write_text(json.dumps(doc))
        self.assertEqual(t.benchmark(self.state,{},self.args)["tasks"][0]["confidence"],"direct")
        p.write_text("{")
        self.assertTrue(t.benchmark(self.state,{},self.args)["warnings"])

    def test_accounting_separate_from_benchmark(self):
        self.args.command="accounting"
        self.args.prices=self.root/"rates"
        self.args.as_of=str(date.today())
        rate = dict(input=10,output=20,cache_read=1,cache_write=11)
        catalog = {"openai":dict(models={"m":dict(cost=rate)}),"anthropic":dict(models={"m":dict(cost=rate)})}
        self.args.prices.write_text(json.dumps(catalog))
        u = dict(input_tokens=100,output_tokens=10,cached_input_tokens=60,cache_write_tokens=0)
        self.state["routes"]["B"].update(provider="claude",model="m")
        self.state["tasks"][0]["meta"].update(reported_model="m", reported_tokens=u,reported_usd=3.5)
        row = t.benchmark(self.state,{},self.args)["tasks"][0]
        self.assertEqual(row["estimated_usd"],0.00126)
        self.assertEqual(row["reported_usd"],3.5)
        self.args.as_of="2000-01-01"
        self.assertIsNone(t.benchmark(self.state,{},self.args)["tasks"][0]["estimated_usd"])
        self.args.command="benchmark"
        raw=json.dumps(t.benchmark(self.state,{},self.args))
        self.assertNotIn("usd",raw)
        self.assertNotIn("tokens",raw)
        self.assertEqual(t.counters(t.counters(u)), u)
        rate["tiers"] = [{"tier":{"type":"context","size":200000}}]
        self.assertEqual(t.estimate(catalog,"codex","m",u),0.00066)
        u["input_tokens"] = 200000
        self.assertIsNone(t.estimate(catalog,"codex","m",u))
        self.assertIsNone(t.money(float("nan")))

    def test_model_change_and_clock(self):
        self.state.update(started="2026-01-01T00:00:00+00:00",audit=[["2026-01-01T00:00:11+00:00","close",""]])
        first = self.state["tasks"][0]
        first["meta"].update(reported_model="m",reported_effort="low")
        self.state["tasks"].append(dict(first,step="review",meta=dict(reported_model="y",reported_effort="high")))
        b = t.benchmark(self.state,{},self.args)
        self.assertEqual(b["wall_seconds"],11)
        self.assertIn("model label changed",b["tasks"][1]["warnings"])
        self.assertIn("effort changed",b["tasks"][1]["warnings"])

class Discovery(unittest.TestCase):
    def test_local_surfaces(self):
        import capabilities as c
        help_text = "--model <model> choose 'opus' or 'sonnet'\n  --effort <level> (low, medium, high)\n  --next"
        models, efforts = c.parse("claude",help_text)
        self.assertEqual(list(models),["opus","sonnet"])
        self.assertEqual(efforts,["low","medium","high"])
        self.assertEqual(c.parse("antigravity","--effort (none|low|max)","new-id\tNew model\n")[0],
                         {"new-id":["none","low","max"]})
        data = dict(models=[dict(visibility="list",slug="new-model",supported_reasoning_levels=[dict(effort="ultra")])])
        self.assertEqual(c.parse("codex","",json.dumps(data))[0],{"new-model":["ultra"]})
        self.assertEqual(c.parse("codex","","unknown")[0],{})

    def test_reference_offline_and_unsupported(self):
        import capabilities as c
        from unittest.mock import patch
        with patch.object(c.urllib.request,"build_opener",side_effect=OSError):
            self.assertEqual(c.documentation("codex")["status"],"unavailable")
        with patch.object(c,"read",return_value="no matches") as read:
            row = c.inspect("codex","example",False)
            self.assertEqual(row["models"],{})
            read.assert_called_once_with("example","--help")

    def test_picker(self):
        import capabilities as c
        from unittest.mock import patch
        row = dict(provider="codex",catalog="local",documentation={"status":"read"},
                   models={"new":["high"]},efforts=[])
        with patch("builtins.input",side_effect=["1","3","5","1","2","2"]), patch("builtins.print"):
            result = c.configure({"C":row})
        self.assertEqual(result,dict(seats=["C"],mode="full",profile="critique",minutes=60,
                                     models={"C":"new"},efforts={"C":"high"}))
