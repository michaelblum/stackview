"""No real tools, credentials, prompts or network calls."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"skills/review-with-jury/scripts"))
import activity
import capabilities
import clients
import settings
import verification as v


class Evidence(unittest.TestCase):
    def setUp(self):
        self.spec = dict(provider="codex",model="gpt-9-example",effort="high",executable="cli",route="cli")
        self.info = dict(catalog="models",models={"gpt-9-example":["high"]},efforts=[])
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home=patch.object(settings,"HOME",Path(tmp.name))
        home.start()
        self.addCleanup(home.stop)

    def test_advertised_is_independent(self):
        with patch.object(v,"page") as page,patch.object(v,"entitled") as account:
            checks=v.check(self.spec,self.info,False)
            page.assert_not_called()
            account.assert_not_called()
        self.assertEqual(checks["advertised"]["state"],"yes")
        for key in ("documented","entitled","observed"):
            self.assertEqual(checks[key]["state"],"unknown")
        self.info["catalog"]="bundled fallback"
        self.assertEqual(v.advertised(self.spec,self.info)["state"],"partial")

    def test_model_specific_docs(self):
        for provider,model,body in [
                ("codex","gpt-9-example","gpt-9-example for a fixed reasoning effort, choose low , high , or max ."),
                ("claude","claude-fable-9-2","fable 9.2 fable models low , medium , high , max"),
                ("antigravity","gemini-9-example-high","gemini example new low medium high extra")]:
            spec=dict(self.spec,model=model,provider=provider)
            with patch.object(v,"page",return_value=body):
                self.assertEqual(v.documented(spec)["state"],"yes")
                self.assertNotEqual(v.documented(dict(spec,effort="ultra"))["state"],"yes")
            with patch.object(v,"page",return_value="general --effort high"):
                self.assertNotEqual(v.documented(spec)["state"],"yes")
            with patch.object(v,"page",return_value=""):
                self.assertEqual(v.documented(spec)["state"],"unknown")

    def test_account_requires_pair(self):
        row=dict(model=self.spec["model"],supportedReasoningEfforts=[dict(reasoningEffort="high")])
        with patch.object(v,"codex_account",return_value=[row]):
            self.assertEqual(v.entitled(self.spec)["state"],"yes")
            self.assertEqual(v.entitled(dict(self.spec,effort="max"))["state"],"partial")
            row["hidden"]=True
            self.assertEqual(v.entitled(self.spec)["state"],"unknown")
        with patch.object(v,"codex_account",side_effect=OSError):
            self.assertEqual(v.entitled(self.spec)["state"],"unknown")

    def test_plan_is_partial(self):
        spec=dict(self.spec,provider="claude",model="claude-fable-9-2")
        auth=dict(loggedIn=True,apiProvider="firstParty",authMethod="claude.ai",subscriptionType="max",email="PRIVATE")
        with patch.object(capabilities,"read",side_effect=["--json",json.dumps(auth)]), \
             patch.object(v,"page",return_value="fable 9.2 on max plans, ultra plans standard part of your plan"):
            result=v.entitled(spec)
            self.assertNotIn("PRIVATE",str(result))
            self.assertEqual(result["state"],"partial")
        for status,state in [("Signed in","partial"),("Not signed in","unknown")]:
            with patch.object(capabilities,"read",side_effect=["--status",status]):
                self.assertEqual(v.entitled(dict(self.spec,provider="antigravity",advertised_ok=True))["state"],state)

    def test_receipt_provenance(self):
        for source,effort,done,state in [("cli","high",True,"yes"),("child-turn","low",True,"conflict"),
                ("cli",None,True,"partial"),("single-usage-label","high",True,"partial"),
                ("agy-generations","high",True,"partial"),("cli","high",False,"unknown")]:
            check=v.completed(self.spec,self.spec["model"],effort,source,done)
            self.assertEqual(check["observed"]["state"],state)

    def test_codex_completed_effort(self):
        events=[dict(type="thread.started",thread_id="thread"),dict(type="item.completed",
                item=dict(type="agent_message",text="example")),dict(type="turn.completed",
                model=self.spec["model"],reasoning_effort="high")]
        meta=clients.decode(self.spec,"\n".join(map(json.dumps,events)))[2]
        self.assertEqual(meta["reported_effort"],"high")

    def test_ledger_and_private_preview(self):
        self.spec["verification"]=v.check(self.spec,self.info,False)
        with patch.dict(os.environ,JURY_NO_HISTORY="1"):
            v.save({"C":self.spec})
        self.assertFalse(v.latest(["codex"]))
        v.save({"C":self.spec})
        self.assertFalse(v.latest(["claude"]))
        self.assertNotIn("executable",str(v.latest(["codex"])))
        result=dict(status="returned",seconds=1,issued=activity.now(),verification=v.completed(
            self.spec,self.spec["model"],"high","cli",True))
        activity.routed(dict(results={"C":result}),"Sample","Work")
        self.assertEqual(activity.read()[0]["verification"]["observed"]["state"],"yes")
        self.assertEqual(v.latest(["codex"])["codex"]["observed"]["state"],"unknown")

    def test_untrusted_paths_and_probe_failure(self):
        from types import SimpleNamespace
        with self.assertRaises(ValueError):
            clients.plan(SimpleNamespace(verify=True,probe=False))
        with patch.object(capabilities,"inspect",return_value=self.info), \
             patch.object(clients,"probe",return_value="Missing flags"),patch.object(v,"entitled") as entitled:
            self.assertEqual(clients.probe_selection(dict(self.spec,_verify=True)),"Missing flags")
            entitled.assert_not_called()

    def test_no_promotion_from_preflight_to_receipt(self):
        info=dict(run="r",tasks=[dict(seat="C",step="review",state="received",issued=activity.now(),elapsed_s=2)])
        verified=v.check(self.spec,self.info,False)
        self.spec["verification"]=verified
        check=v.completed(self.spec,None,None,None,True)
        turns=[dict(provider="codex",stage="review",verification=check)]
        row=activity.jury_rows(info,turns,"Demo","Walk")[0]
        self.assertEqual(row["verification"]["observed"]["state"],"unknown")
        self.assertEqual(row["verification"]["advertised"]["state"],"yes")
        self.assertIsNone(row["model"])
