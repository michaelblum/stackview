import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"skills/review-with-jury/scripts"))
import activity
import onboarding
import rates
import settings


class Recovery(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        private=patch.object(settings,"HOME",self.root)
        private.start()
        self.addCleanup(private.stop)
        self.info=dict(run="key",closed=True,routes={"C":{"route":"native"}},sessions={"C":"/root/a"},
                       tasks=[dict(seat="C",step="review",state="received",elapsed_s=2,
                                   issued="2026-01-01T12:00:00+00:00")])
        activity.save("key",activity.jury_rows(self.info,[],"Example","A"))

    def test_unique_native_evidence(self):
        day=self.root/"2026/01/01"
        day.mkdir(parents=True)
        events=[("session_meta",dict(agent_path="/root/a",parent_thread_id="parent")),
                ("turn_context",dict(model="sample")),
                ("response_item",dict(type="function_call_output",output="END exact")),
                ("event_msg",dict(type="task_complete"))]
        path=day/"one.jsonl"
        path.write_text("".join(json.dumps(dict(type=t,payload=p))+"\n" for t,p in events))
        self.assertIsNone(activity.find_rollout(self.info,["ex"],self.root))
        self.assertEqual(activity.find_rollout(self.info,["exact"],self.root),path)
        (day/"two.jsonl").write_bytes(path.read_bytes())
        self.assertIsNone(activity.find_rollout(self.info,["exact"],self.root))

    def test_preview_apply_replay(self):
        row=dict(provider="codex",stage="review",counts=dict(input_tokens=10,output_tokens=3),
                 basis="child-turn",model="test",safe=True,usd=None)
        def replay(apply):
            return activity.recover(self.root,None,lambda r:self.info,apply,self.root/"file")
        with patch.object(rates,"snapshot",return_value=dict(turns=[row])):
            self.assertEqual(replay(False)["added_tokens"],13)
            self.assertIsNone(activity.read()[0]["tokens"])
            row["safe"]=False
            self.assertEqual(replay(True)["missing"],1)
            row["safe"]=True
            replay(True)
            self.assertEqual(replay(True)["added_tokens"],0)
            self.assertEqual(activity.read()[0]["tokens"],13)
            self.info["tasks"][0]["state"]="failed"
            with self.assertRaises(ValueError):
                replay(True)


    def test_recover_price_for_existing_counts(self):
        old=activity.read()[0]
        old.update(counts=dict(input_tokens=30,output_tokens=2),tokens=32)
        activity.save("key",[old])
        receipt=dict(provider="codex",stage="review",counts=dict(input_tokens=31,output_tokens=1),
                     model="sample",safe=True,usd=.15,basis="child-turn",peak_input=20)
        def replay():
            return activity.recover(self.root,None,lambda r:self.info,True,self.root/"file")
        with patch.object(rates,"snapshot",return_value=dict(turns=[receipt])):
            self.assertEqual(replay()["priced"],0)
            receipt["counts"]=old["counts"]
            result=replay()
            self.assertEqual((result["priced"],result["added_tokens"]),(1,0))
            self.assertTrue(activity.read()[0]["price_recovered"])
            self.assertEqual(replay()["priced"],0)


class Forecast(unittest.TestCase):
    def project(self,used,reset="2026-01-01T14:00:00Z"):
        points=[[f"2026-01-01T12:{10*i:02}:00+00:00",v] for i,v in enumerate(used)]
        return onboarding.forecast("weekly",dict(points=points,reset=reset),24)

    def test_early_limit_and_headroom(self):
        f=self.project([80,85,90])
        self.assertEqual(f["empty"],"2026-01-01T12:40:00+00:00")
        self.assertAlmostEqual(f["pace"],6)
        self.assertAlmostEqual(self.project([10,11,12])["left"],78)

    def test_insufficient_history_flat_refill_and_expiry(self):
        for values in ([10,11],[10,8,12],[10,10,10]):
            self.assertNotIn("empty",self.project(values))
            self.assertNotIn("left",self.project(values))
        for value in (None,0,"invalid","2026-01-01T12:05:00Z","9am (UTC)"):
            self.assertFalse(self.project([10,11,12],value))
