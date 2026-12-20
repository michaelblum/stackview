"""Local billing editor and accounting tests. No live provider calls."""
import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/review-with-jury/scripts"))
import billing
import rates
import telemetry


class Rates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name)/"test.json"
        self.profile = {"codex":dict(type="mixed", monthly_usd=100, reference="pro-100",
                                     api_share_pct=25, api_rate_pct=80, weekly_usd=200)}

    def test_private_round_trip_and_stale_save(self):
        rates.persist(self.file, self.profile, {})
        self.assertEqual(billing.profile(self.file), self.profile)
        if os.name=="posix":
            self.assertEqual(self.file.stat().st_mode & 0o077, 0)
        with self.assertRaises(ValueError):
            rates.persist(self.file, {}, {})
        self.assertEqual(billing.profile(self.file), self.profile)

    def test_invalid_overrides_and_unsupported_keys(self):
        for field,value in [("weekly_usd",0), ("api_share_pct",101), ("api_rate_pct",-1),
                            ("monthly_usd",True), ("api_rate_pct",float("inf")),("token","hidden")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                billing.validate({"codex":dict(self.profile["codex"], **{field:value})})

    def test_partial_mixed_coverage(self):
        rows=[dict(provider="codex", estimated_usd=n) for n in (20,None)]
        result=billing.summarize(rows,self.profile,{})["codex"]
        self.assertEqual(result["scenario_api_usd"],4)
        self.assertAlmostEqual(result["full_use_share_usd"],15*100*12/(52*200),places=6)
        self.assertEqual(result["coverage"],"partial")
        self.assertIsNone(result["invoice_usd"])

    def test_safe_portable_snapshot(self):
        self.profile["codex"]["plan"]="</script><script>PRIVATE</script>"
        rates.persist(self.file,self.profile,{})
        args=SimpleNamespace(run=None,billing=self.file,refresh=False)
        with patch.object(billing,"refresh",side_effect=AssertionError):
            data=rates.snapshot(args,None,None)
        self.assertEqual(data["costs"],{})
        rendered=rates.render(data)
        self.assertNotIn(b"<script>PRIVATE",rendered)
        self.assertNotIn(b"__JURY_DATA__",rendered)
        self.assertIn(b"PRIVATE",rendered)

    def test_local_save_requires_matching_origin_token_and_snapshot(self):
        server,url=rates.server(self.file,dict(saved={}))
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        u=urlsplit(url)
        def save(origin,token):
            c=http.client.HTTPConnection(u.netloc,timeout=5)
            try:
                c.request("POST","/save",json.dumps(dict(before={},after=self.profile)),
                          {"Content-Type":"application/json","Origin":origin,"X-Editor":token})
                return c.getresponse().status
            finally:
                c.close()
        token=u.path[1:]
        origin="http://"+u.netloc
        self.assertEqual(save("https://example.invalid",token),403)
        self.assertEqual(save(origin,"wrong"),403)
        self.assertFalse(self.file.exists())
        self.assertEqual(save(origin,token),204)
        self.assertEqual(save(origin,token),409)
        self.assertEqual(billing.profile(self.file),self.profile)

    def test_resolved_sonnet_price(self):
        from datetime import date
        self.file.write_text(json.dumps({"anthropic":{"models":{"claude-sonnet-5-5":{
            "cost":{"input":2,"output":10}}}}}))
        args=SimpleNamespace(command="accounting",codex_log=None,agy_db=None,prices=self.file,
                             supplement=[],max_age=30,as_of=date.today().isoformat())
        meta=dict(reported_model="claude-sonnet-5-5",model_source="single-usage-label",
                  reported_tokens=dict(input_tokens=100,output_tokens=10,cached_input_tokens=0,
                                       cache_write_tokens=0))
        status=dict(routes={"A":dict(provider="claude",route="cli",model="sonnet",effort=None)},
                    tasks=[dict(seat="A",step="review",state="received",digest="receipt",meta=meta)])
        self.assertAlmostEqual(telemetry.benchmark(status,{},args)["tasks"][0]["estimated_usd"],.0003)
        status["routes"]["A"]["model"]="opus"
        self.assertIsNone(telemetry.benchmark(status,{},args)["tasks"][0]["estimated_usd"])

    def test_dashboard_is_self_contained(self):
        html=rates.render(dict(saved={},enabled=["claude"])).decode()
        self.assertNotIn("__STACKVIEW_ICON__",html)
        self.assertIn('rel="icon" href="data:image/svg+xml;base64,',html)
        self.assertIn('id="insights"',html)
        self.assertIn('id="summaryPlot"',html)
