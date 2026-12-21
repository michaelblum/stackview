import argparse
import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

skills = Path(__file__).resolve().parents[1]/"skills"
sys.path.insert(0,str(skills/"route-work/scripts"))
import route
import clients
import onboarding
import settings


class Setup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        home = patch.object(settings,"HOME",self.root)
        home.start()
        self.addCleanup(home.stop)

    def test_panels(self):
        for count in range(1,4):
            for panel in itertools.combinations(settings.PROVIDERS,count):
                onboarding.save([settings.PROVIDERS[s] for s in panel])
                self.assertEqual(settings.enabled(),list(panel))
                with patch.object(clients,"discover",return_value=None) as lookup:
                    self.assertEqual(list(route.run([])["routes"]),list(panel))
                    self.assertEqual(lookup.call_count,count)
                p=argparse.ArgumentParser()
                settings.add_flags(p)
                cfg=settings.resolve(p.parse_args(["--host","codex"]))
                self.assertEqual(set(cfg.omit),set("ABC")-set(panel))
                self.assertEqual(cfg.mode,"quick" if count==1 else "verify")
        for bad in ([],["a"],["claude","A"],["codex","other"]):
            with self.assertRaises(ValueError):
                onboarding.save(bad)

    def test_independent_resets(self):
        onboarding.record("C","weekly",12,"2099-01-01T05:00:00+00:00","user")
        onboarding.record("A","weekly",22,"2099-01-02T05:00:00+00:00","dashboard")
        rows={k:dict(windows={"weekly":dict(reset=t,used_pct=40)}) for k,t in
              zip("ABC",(None,None,12345))}
        with patch.object(onboarding.meters,"capture",return_value=rows):
            out=onboarding.inspect("ABC")
        self.assertEqual(out["A"]["windows"]["weekly"]["remaining_pct"],60)
        self.assertEqual(out["A"]["windows"]["weekly"]["reset_source"],"dashboard")
        self.assertEqual(out["B"]["missing_resets"],["weekly"])
        self.assertEqual(out["C"]["windows"]["weekly"]["reset"],12345)
        onboarding.save(["claude"])
        self.assertFalse(onboarding.recent())

    def test_history_breaks(self):
        def sample(hour,value,reset=2000000000,reader="provider",**kwargs):
            return dict(at=f"2026-01-01T0{hour}:00:00+00:00",reader=reader,
                        windows={"weekly":dict(used_pct=value,reset=reset,**kwargs)})
        first=onboarding.trend(sample(1,12),{})
        self.assertEqual(len(onboarding.trend(sample(2,20),first)["weekly"]["points"]),2)
        for later in [sample(2,5),sample(2,14,2000000100),sample(2,14,reader="codexbar")]:
            self.assertEqual(len(onboarding.trend(later,first)["weekly"]["points"]),1)
        for later in [sample(2,18,None), sample(2,14,source="user")]:
            self.assertEqual(onboarding.trend(later,first),{})

    def test_routing(self):
        onboarding.save(["claude","codex"])
        with self.assertRaises(ValueError):
            route.run(["--task","antigravity=x"])
        task=self.root/"task"
        out=self.root/"out"
        task.write_text("fixture")
        args=["--task","claude="+str(task),"--task","codex="+str(task),"--out",str(out)]
        def worker(spec,step,folder,handle,until,active):
            self.assertTrue(active())
            self.assertEqual(route.activity.active()[0]["states"][spec["provider"]], "running")
            self.assertIn("task.md"," ".join(clients.argv(spec,step)))
            self.assertNotIn("required final line"," ".join(clients.argv(spec,step)))
            return "ignored",spec["provider"]+(folder/"task.md").read_text(),{}
        with patch.object(clients,"discover",return_value="/mock"),patch.object(clients,"probe",return_value=""),patch.object(clients.subprocess,"run",side_effect=OSError),patch.object(clients,"run_cli",side_effect=worker) as dispatch:
            self.assertFalse(route.run(args)["live"])
            dispatch.assert_not_called()
            route.run(args+["--live", "--kind", "benchmark"])
            self.assertEqual({r["kind"] for r in route.activity.read()}, {"benchmark"})
            self.assertFalse(route.activity.active())
            for name in ("codex","claude"):
                self.assertEqual((out/name/"result.md").read_text(),name+"fixture")
            with self.assertRaises(FileExistsError):
                route.run(args+["--live"])
            self.assertEqual(dispatch.call_count,2)

    def sample(self, minute, used, tier="pro", bank=0):
        row = dict(at=f"2026-01-01T01:{minute:02}:00+00:00", reader="provider",
                   tier=tier,bank={"count":bank},windows={
                       "weekly":dict(used_pct=used,reset=2000000000),
                       "five_hour":dict(used_pct=minute,reset=1999990000)})
        onboarding.remember({"C":row},True)
        return row

    def test_hidden_refill_breaks_only_affected_counter(self):
        first=self.sample(1,30)
        middle=self.sample(2,0)
        last=self.sample(3,35)
        self.assertEqual(middle["events"][0]["reason"],"Balance increased")
        delta=onboarding.meters.changes({"C":first},{"C":last})
        self.assertIsNone(delta[0]["used_points"])
        self.assertEqual(delta[1]["used_points"],2)
        self.assertEqual(len(last["history"]["weekly"]),2)
        onboarding.mark("C","weekly")
        later=self.sample(4,38)
        self.assertEqual(len(later["history"]["weekly"]),1)
        self.assertEqual(len(later["history"]["five_hour"]),4)

    def test_tier_change_invalidates_allocation_not_receipts(self):
        first=self.sample(1,12)
        end=self.sample(2,23,"promax")
        self.assertNotEqual(first["plan_version"],end["plan_version"])
        self.assertTrue(all(len(p)==1 for p in end["history"].values()))
        changes=onboarding.meters.changes({"C":first},{"C":end})
        summary={"codex":dict(priced_equivalent_usd=2,full_use_share_usd=1)}
        onboarding.billing.check_intervals(summary,dict(account_changes=changes))
        self.assertNotIn("full_use_share_usd",summary["codex"])
        self.assertEqual(summary["codex"]["priced_equivalent_usd"],2)

    def test_removing_billing_keeps_meter_continuity(self):
        path = self.root/"billing.json"
        path.write_text(json.dumps({"codex":dict(type="subscription",monthly_usd=31)}))
        first = self.sample(1,10)
        path.write_text("{}")
        second = self.sample(2,14)
        self.assertEqual(first["plan_version"],second["plan_version"])
        self.assertEqual(len(second["history"]["weekly"]),2)
        self.assertEqual(second["events"],[])
        self.assertEqual(self.sample(3,18,tier="new")["events"][0]["reason"],"Provider tier changed")

    def test_saved_upgrade_even_with_same_generic_provider_tier(self):
        self.sample(1,10)
        (self.root/"billing.json").write_text(json.dumps({"codex":dict(
            type="subscription",plan="Different plan",monthly_usd=123)}))
        row=self.sample(2,20)
        self.assertEqual(row["events"][0]["reason"],"Plan changed")
        self.assertEqual(len(row["history"]["weekly"]),1)

    def test_grant_is_distinct_from_usage_and_expiry(self):
        self.sample(1,20)
        award=self.sample(2,23,bank=2)
        self.assertEqual(len(award["history"]["weekly"]),2)
        lost=self.sample(3,28,bank=1)
        self.assertEqual(len(lost["history"]["weekly"]),1)
        self.assertEqual(lost["events"][0]["reason"],"Banked count decreased")

    def test_bank_zero_unknown_partial_and_private_fields(self):
        read=onboarding.meters.codex_details
        data={"rateLimits":{"planType":"pro"}}
        self.assertNotIn("bank",read(data))
        data["rateLimitResetCredits"]=dict(availableCount=0,credits=None)
        self.assertEqual(read(data)["bank"]["count"],0)
        data["rateLimitResetCredits"]=dict(availableCount=3,credits=[
            dict(status="available",id="PRIVATE",expiresAt=1999999999),
            dict(status="redeemed",expiresAt=123)])
        bank=read(data)["bank"]
        self.assertEqual(bank["count"],3)
        self.assertEqual(bank["details"],[{"expires":1999999999}])
        self.assertNotIn("PRIVATE",str(bank))

    def test_dashboard_bank_persists_until_invalidated(self):
        onboarding.record_bank("C",2,"Full","2099-03-09T02:59:00-05:00")
        with self.assertRaises(ValueError):
            onboarding.record_bank("C",1,"Full","2001-03-09T02:59:00-05:00")
        row=dict(at="2026-12-20T00:00:00+00:00",windows={},reader="provider")
        onboarding.remember({"C":row})
        self.assertEqual(row["bank_observation"]["count"],2)
        onboarding.mark("C")
        self.assertNotIn("_observation",onboarding.load_balances()["C"])

    def test_auto_tracks_path_and_host_routes(self):
        with patch.object(clients,"discover",side_effect=lambda cmd:"/ok" if cmd=="agy" else None):
            self.assertEqual(settings.enabled(),["B"])
            self.assertEqual(onboarding.use_auto(["C"]),["B","C"])
            self.assertEqual(onboarding.inventory(),dict(auto=True,cli=["antigravity"],host=["codex"]))
        with patch.object(clients,"discover",return_value=None):
            self.assertEqual(settings.enabled(),["C"])
        with patch.object(clients,"discover",return_value="/new"):
            self.assertEqual(settings.enabled(),list("ABC"))
            onboarding.save(["claude"])
            self.assertEqual(settings.enabled(),["A"])
            self.assertFalse(settings.automatic())

    def test_missing_routes_and_invalid_preferences(self):
        with patch.object(clients,"discover",return_value=None):
            self.assertRaises(ValueError,onboarding.use_auto,[])
            self.assertFalse((self.root/"providers.json").exists())
        onboarding.write("dashboard.json",dict(theme="bad",poll="yes"))
        self.assertEqual(onboarding.preferences(),dict(theme="system",poll=True))
        onboarding.write("dashboard.json",dict(theme="dark",poll=False))
        self.assertEqual(onboarding.preferences(),dict(theme="dark",poll=False))

    def test_chart_preferences_and_backward_compatibility(self):
        for chart in onboarding.CHARTS:
            onboarding.write("dashboard.json",dict(theme="light",poll=True,chart=chart))
            self.assertEqual(onboarding.preferences()["chart"],chart)
        onboarding.write("dashboard.json",dict(theme="dark",poll=False,chart="invalid"))
        self.assertEqual(onboarding.preferences(),dict(theme="dark",poll=False))
