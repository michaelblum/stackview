from datetime import datetime, timedelta, timezone
import http.client
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"skills/review-with-jury/scripts"))
import activity
import connections as accounts
import meters
import onboarding
import rates
import settings
import verification


class Connections(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        home = patch.object(settings,"HOME",self.root)
        home.start()
        self.addCleanup(home.stop)
        self.now = datetime.now(timezone.utc).replace(microsecond=0)
        self.add = dict(revision=0, action="add", provider="codex", label="Studio",
                        group="Work",advisory=True)

    def select(self, uid):
        accounts.manage(dict(action="select",provider="codex",id=uid,confirmed=True,
                             revision=accounts.registry()["revision"]))

    def window(self,used,age=0,reset=90):
        return dict(points=[[(self.now-timedelta(minutes=age)).isoformat(),used]],
                    reset=(self.now+timedelta(minutes=reset)).isoformat(),reader="cli")

    def test_lazy_defaults_and_isolated_history(self):
        data = {"billing.json":{"codex":dict(type="api")},
                "balances.json":{"C":{"weekly":self.window(20)}},
                "observations.json":{"C":{"first":{}}},
                "verification.json":{"codex":{"model":"first"}}}
        for name,v in data.items():
            onboarding.raw_write(name,v)
        originals = {f:f.read_bytes() for f in self.root.iterdir()}
        self.assertEqual(len(accounts.summary(["codex"])["profiles"]),3)
        self.assertFalse((self.root/accounts.FILE).exists())
        accounts.manage(self.add)
        uid=accounts.selection()
        studio=accounts.registry()["profiles"][-1]["id"]
        self.select(studio)
        with self.assertRaises(ValueError):
            accounts.check(uid,["C"])
        self.assertEqual(accounts.cached(["codex"]),{})
        for name in data:
            self.assertEqual(accounts.scoped(name),{})
        rates.persist(self.root/"billing.json",{"codex":dict(type="subscription",monthly_usd=11)}, {})
        onboarding.write("balances.json",{"C":{"weekly":self.window(75)}})
        onboarding.write("verification.json",{"codex":{"model":"second"}})
        self.assertEqual(verification.latest(["codex"])["codex"]["model"],"second")
        self.select("default")
        for f,value in originals.items():
            self.assertEqual(f.read_bytes(),value)
        self.assertEqual(accounts.plans(),data["billing.json"])
        self.assertEqual(accounts.cached(["codex"])["C"]["windows"]["weekly"]["used_pct"],20)
        self.select(studio)
        self.assertEqual(accounts.plans()["codex"]["monthly_usd"],11)
        self.assertEqual(onboarding.load_balances()["C"]["weekly"]["points"][-1][1],75)

    def test_guardrails(self):
        with self.assertRaises(ValueError):
            accounts.manage(dict(self.add,label="invalid@example.com"))
        with accounts.pinned():
            accounts.manage(self.add)
            with self.assertRaises(ValueError):
                onboarding.write("balances.json",{})
        uid=accounts.registry()["profiles"][-1]["id"]
        for invalid in [self.add,dict(self.add,revision=1),dict(self.add,revision=1,
                        action="select",id=uid),dict(self.add,revision=1,action="archive",id="default")]:
            with self.assertRaises(ValueError):
                accounts.manage(invalid)
        with patch.object(activity,"active",return_value=[dict(states={"codex":"running"})]):
            with self.assertRaises(ValueError):
                self.select(uid)
        accounts.manage(dict(self.add,revision=1,id=uid,action="archive"))
        with self.assertRaises(ValueError):
            self.select(uid)
        accounts.manage(dict(self.add,revision=2,id=uid,action="restore"))
        self.select(uid)

    def test_history_and_bookends(self):
        sample=dict(windows={"weekly":dict(used_pct=10,reset="later")})
        change=meters.changes({"C":sample},{"C":dict(sample,account="other")})[0]
        self.assertEqual(change["unavailable"],"account changed")
        self.assertIsNone(change["used_points"])
        info=dict(run="sample",tasks=[dict(seat="C",step="review",issued="now",elapsed_s=2,state="received")])
        self.assertEqual(activity.jury_rows(info,[],"Lab","Test")[0]["account"],"default")
        info["accounts"]={"codex":"studio"}
        self.assertEqual(activity.jury_rows(info,[],"Lab","Test")[0]["account"],"studio")
        with patch.object(activity,"save") as save:
            activity.routed(dict(accounts=info["accounts"],results={"C":dict(issued="now",seconds=1,status="returned")}),"Lab","Test")
            self.assertEqual(save.call_args.args[1][0]["account"],"studio")

    def test_advice_is_conservative(self):
        def tip(**opts):
            onboarding.raw_write("balances.json",{"C":{"weekly":self.window(90)},
                                                  "A":{"weekly":self.window(15,**opts)}})
            return " ".join(accounts.summary(["codex","claude"],self.now)["advice"])
        self.assertIn("Consider Claude",tip())
        self.assertNotIn("Consider",tip(age=61))
        self.assertNotIn("Consider",tip(reset=-1))
        self.assertNotIn("Consider",tip(age=-5))
        onboarding.raw_write("billing.json",{"claude":{"type":"api"}})
        self.assertNotIn("Consider",tip())
        onboarding.raw_write("billing.json",{})
        accounts.manage(dict(self.add,action="edit",id="default"))
        self.assertNotIn("Consider",tip())
        accounts.manage(dict(self.add,revision=1,action="edit",id="default",advisory=False))
        self.assertFalse(tip())

    def test_local_editor_stale_revision(self):
        server,url=rates.server(self.root/"billing.json",dict(saved={},enabled=["codex"],windows={}))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        u=urlsplit(url)
        def post(path,rev,body,token=u.path[1:]):
            conn=http.client.HTTPConnection(u.netloc,timeout=4)
            try:
                conn.request("POST","/"+path,json.dumps(body),{"Origin":"http://"+u.netloc,
                    "Content-Type":"application/json","X-Editor":token,"X-Revision":str(rev)})
                return conn.getresponse().status
            finally:
                conn.close()
        self.assertEqual(post("manage",0,self.add,"bad"),403)
        self.assertEqual(post("manage",0,self.add),200)
        self.assertEqual(post("usage",0,{}),409)
        self.assertEqual(post("save",0,dict(before={},after={})),409)
        self.assertEqual(post("connections",1,{}),200)
        self.assertFalse((self.root/"billing.json").exists())
