"""Synthetic generation boundaries, no provider sessions."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"skills/review-with-jury/scripts"))
import telemetry


def field(n,b):
    return bytes([8*n+2,len(b)])+b


def gen(i,model=b"gemini-4-helium",output=5):
    values=bytes([16,8,24,output,40,11,72,3,80,2])
    return i,field(1,field(4,values)+bytes([154,1,len(model)])+model)


def receipt(step,n):
    return dict(seat="B",state="received",step=step,
                meta=dict(reported_tokens=dict(input_tokens=n*8,output_tokens=n*5,
                                                reasoning_tokens=n*3,total_tokens=n*13)))


class Helium(unittest.TestCase):
    def test_reconcile(self):
        turns=telemetry.agy_turns([gen(0),gen(1),gen(2)],[receipt("walk",2),receipt("review",3)])
        self.assertEqual(turns["walk"]["cached_input_tokens"],22)
        self.assertEqual(turns["review"]["output_tokens"],5)
        data={"google":{"models":{"gemini-helium":{"cost":{"input":1,"cache_read":2,"output":3}}}}}
        self.assertAlmostEqual(telemetry.estimate(data,"antigravity","gemini-helium",turns["review"]),45e-6)

    def test_reject_gaps_mixed_extra_and_conflicts(self):
        for records in ([gen(1)], [gen(0,b"other")], [gen(0),gen(1)], [gen(0,output=6)]):
            with self.assertRaises(ValueError):
                telemetry.agy_turns(records,[receipt("walk",1)])
        with self.assertRaises(ValueError):
            telemetry.agy_turns([gen(0),gen(1)],[receipt("walk",3)])

    def test_neon_and_legacy_cache_receipts(self):
        task=receipt("walk",1)
        raw=task["meta"]["reported_tokens"]
        raw["cache_read_tokens"]=11
        data=[gen(0,b"gemini-4-neon")]
        self.assertEqual(telemetry.agy_turns(data,[task])["walk"]["cached_input_tokens"],11)
        multi=receipt("review",2)
        multi["meta"]["reported_tokens"]["cache_read_tokens"]=22
        self.assertEqual(telemetry.agy_turns([gen(0),gen(1)],[multi])["review"]["cached_input_tokens"],22)
        raw["cache_read_tokens"]=12
        with self.assertRaises(ValueError):
            telemetry.agy_turns(data,[task])
        with self.assertRaises(ValueError):
            telemetry.agy_turns(data+[gen(1)],[receipt("walk",2)])
