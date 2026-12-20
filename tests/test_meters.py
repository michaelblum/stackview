"""No provider sessions, private profiles or live website requests."""
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"skills/review-with-jury/scripts"))
import billing
import meters


class Meters(unittest.TestCase):
    def test_changes_require_matching_windows(self):
        def snap(value, reset):
            return {"A":{"windows":{"all":meters.window(value,reset)}}}
        start = snap(25,10)
        self.assertEqual(meters.changes(start,snap(27,10))[0]["used_points"],2)
        for end in [snap(12,10),snap(45,20),snap(45,None),{}]:
            self.assertIsNone(meters.changes(start,end)[0]["used_points"])

    def test_unsupported_meter_is_nonfatal(self):
        with patch.object(meters,"discover",side_effect=ValueError("PRIVATE")):
            results=meters.capture("ABC")
        self.assertNotIn("PRIVATE",str(results))
        self.assertTrue(all(v["status"]=="unavailable" for v in results.values()))

    def test_gy_usage(self):
        response="Gemini Models\tWeekly Limit Remaining\t78%\t2026-12-26T01:37:15Z\nPRIVATE"
        with patch.object(meters.subprocess,"check_output",side_effect=[
                "  usage   Show quota", "--json",json.dumps(dict(response=response))]):
            out=meters.agy("agy")
        self.assertEqual(out["Gemini Models Weekly"]["used_pct"],22)
        self.assertNotIn("PRIVATE",str(out))

    def test_claude_view(self):
        display="\033[2J\033[1;1HCurrent week (all models)\r\n██ 19% used\r\nResets Dec 24 at 9am · day 3"
        self.assertEqual(meters.claude_windows(meters.screen(display))["Current week (all models)"],
                         {"used_pct":19,"reset":"Dec 24 at 9am"})

    def test_private_bookends(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"private").mkdir()
            status={"routes":{"A":{"route":"native"},"B":{"route":"omitted"}}}
            with patch.object(meters,"capture",return_value={"A":{"windows":{}}}) as capture:
                billing.start(root,status,{},False)
                billing.finish(root,status)
            self.assertEqual(capture.call_count,2)
            capture.assert_called_with(["A"])
            self.assertEqual(billing.usage(root)["end"],{"A":{"windows":{}}})

    def test_rate_source_freshness_and_modes(self):
        today=date.today()
        page=("Data updated "+today.isoformat()+" Claude Max (Max 5x) $100/mo $500 ($400–$600), "
              "≈ $2100/mo 10 "+today.strftime("%Y %m/%d – %m/%d"))
        ref=billing.weekly(page,"max-5x")
        self.assertEqual(ref["accounts"],10)
        with self.assertRaises(ValueError):
            billing.weekly(page.replace(today.isoformat(),"2000-01-01"),"max-5x")
        for kind in ("api","mixed","subscription"):
            plans={"claude":dict(type=kind,monthly_usd=100,reference="max-5x")}
            rows=[dict(provider="claude",estimated_usd=1),dict(provider="claude",estimated_usd=None)]
            result=billing.summarize(rows,plans,{"max-5x":dict(ref,status="community estimate")})["claude"]
            self.assertEqual(result["priced"],1)
            self.assertEqual("full_use_share_usd" in result,kind=="subscription")

    def test_reject_secrets_and_cross_provider_references(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"settings.json"
            for bad in ({"api_key":"secret"},{"reference":"max-5x"}):
                path.write_text(json.dumps(dict(codex=dict(type="api",**bad))))
                with self.assertRaises(ValueError):
                    billing.profile(path)
