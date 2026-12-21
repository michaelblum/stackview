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

    def test_parallel_progress_and_expiry(self):
        import time
        def update(key, states, seconds=60):
            activity.progress(key, "Route Work", "Sample", "Task", "work", states, time.time()+seconds)
        update("one", {"A":"running"})
        update("two", {"B":"running"})
        update("old", {"C":"running"}, -1)
        self.assertEqual(len(activity.active()), 2)
        self.assertFalse(activity.read())
        update("one", {"A":"returned"})
        update("two", {})
        self.assertEqual(activity.active()[0]["states"], {"claude":"returned"})
        with patch.dict(os.environ,JURY_NO_HISTORY="1"):
            update("hidden", {"B":"running"})
        self.assertEqual(len(activity.active()), 1)
        update("one", {})
        self.assertFalse(activity.active())

    def test_classify_legacy_without_changing_receipts(self):
        row=dict(run="legacy",issued="2025-01-02",skill="Review with Jury",project="Example",
                 name="Task",provider="codex",stage="walk",state="received")
        activity.save("legacy",[row])
        receipt=self.home/"activity/legacy.json"
        original=receipt.read_bytes()
        self.assertEqual(activity.read()[0]["kind"],"unclassified")
        for kind in ("mock","benchmark","work"):
            activity.classify("legacy",kind)
            self.assertEqual(activity.read()[0]["kind"],kind)
            self.assertEqual(receipt.read_bytes(),original)
        for key,kind in (("../legacy","work"),("missing","mock"),("legacy","invalid")):
            with self.assertRaises(ValueError):
                activity.classify(key,kind)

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


class AdaptiveCharts(unittest.TestCase):
    def test_activity_series(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("Node required for dashboard JavaScript checks")
        page = (Path(rates.__file__).parents[1]/"references/rates.html").read_text(encoding="utf-8")
        def block(start, end):
            return page[page.index(start):page.index(end,page.index(start))]
        js = block("const hbDate =", "const hbFormat") + block("const hbValue =", "const hbTotal")
        js += block("function accountName", "function drawConnections")
        js += block("function connectedSeries", "function drawSeries")
        js += block("function activitySeries", "function hbRender")
        subprocess.run([node, "-"],check=True,input=js+"""
const assert = require("node:assert/strict");
const names = {codex:"Codex",claude:"Claude Code"};
const ids = ["claude","codex"], title = s=>s, $ = ()=>({value:"work"});
const first={run:"one",project:"Alpha",kind:"work",provider:"codex",stage:"walk",
             issued:"2025-03-05T12:01:00Z",seconds:20,tokens:null};
const D={activity:[first,{...first,kind:"mock"},{...first,kind:undefined},
                   {...first,kind:"benchmark"},{...first,stage:"review",seconds:10,
                   issued:"2025-03-05T12:02:00Z"}]};
const rows=hbTasks();
assert.equal(rows.length,2);
assert.equal(rows[0].account,"Codex · Default");
D.connections={profiles:[{provider:"codex",id:"studio",label:"Lab"}]};
assert.equal(accountName({...first,account:"studio"}),"Codex · Lab");
const view=(r,key="seconds")=>activitySeries(r,"hour","today",key);
assert.deepEqual(view(rows).bins,["walk","review"]);
assert.equal(view(rows).compact,false);
assert.equal(view(rows,"tokens").compact,true);
assert.equal(view(rows,"tasks").tied,true);
assert.equal(view([rows[0]]).compact,true);
assert.equal(view([rows[0],{...rows[1],run:"two"}]).axis,"run");
const distant=view([{...rows[0],hour:"2025-03-05 20"},{...rows[1],run:"two",hour:"2025-03-05 10"}]);
assert.equal(distant.axis,"hour");
assert.equal(distant.hasSeries,false);
assert.equal(view([{...rows[0],seconds:null},rows[1]]).points[1].partial,true);
""",encoding="utf-8")
