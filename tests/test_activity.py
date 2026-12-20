"""Private dashboard integration, no real provider or user data."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"skills/review-with-jury/scripts"))
import activity
import rates
import settings


class Activity(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        private=patch.object(settings,"HOME",self.home)
        private.start()
        self.addCleanup(private.stop)
        self.args=SimpleNamespace(run=None,out=None,refresh=False,billing=self.home/"billing.json")

    def test_dedup_and_export(self):
        info=dict(run="run1",tasks=[dict(seat="C",step="walk",issued="2026-01-02T10:00:00+00:00",
                  state="received",elapsed_s=5,meta={"secret":"PRIVATE"})])
        turns=[dict(provider="codex",stage="walk",counts=dict(input_tokens=100,cached_input_tokens=80,
                    output_tokens=20,reasoning_tokens=18),usd=1)]
        rows=activity.jury_rows(info,turns,"One","Review")
        for _ in range(2):
            activity.save("run1",rows)
        self.assertEqual(len(activity.read()),1)
        self.assertNotIn("PRIVATE",str(activity.read()))
        self.assertEqual(activity.read()[0]["tokens"],120)
        self.args.out="out.html"
        self.assertEqual(rates.snapshot(self.args,None,None)["activity"],[])
        self.args.include_history=True
        self.assertEqual(len(rates.snapshot(self.args,None,None)["activity"]),1)

    def test_route_coverage(self):
        result=dict(issued="2026-02-01T00:00:00+00:00",seconds=12,status="returned",
                    model="sample",counts=dict(input_tokens=30,output_tokens=5,cached_input_tokens=20,
                    cache_write_tokens=2),body="PRIVATE")
        activity.routed(dict(results={"A":result,"B":result}),"Two","Draft")
        rows=activity.read()
        self.assertEqual([r["tokens"] for r in rows],[57,None])
        self.assertNotIn("PRIVATE",str(rows))
        (self.home/"providers.json").write_text('["claude"]')
        self.args.out="snapshot"
        self.args.include_history=True
        self.assertEqual(len(rates.snapshot(self.args,None,None)["activity"]),1)

    def test_optout(self):
        with patch.dict(os.environ,JURY_NO_HISTORY="1"):
            activity.save("run1",[dict(name="Skip")])
        self.assertFalse((self.home/"activity").exists())

    def test_first_launch(self):
        self.args.usage=True
        with patch("clients.discover",side_effect=lambda cmd:cmd if cmd=="agy" else None),patch("onboarding.inspect",return_value={}) as inspect:
            data=rates.snapshot(self.args,None,None)
        inspect.assert_called_once_with(["B"])
        self.assertEqual(data["enabled"],["antigravity"])
