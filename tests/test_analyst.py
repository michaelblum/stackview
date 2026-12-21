"""Offline analyst regression checks with invented activity and transcript events."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "skills/review-with-jury"
sys.path.insert(0, str(CORE / "scripts"))
import analyst
import settings


class Analyst(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        for override in (patch.object(settings, "HOME", self.home), patch.dict(os.environ, JURY_NO_HISTORY="0")):
            override.start()
            self.addCleanup(override.stop)
        self.row = dict(issued="2026-01-01T00:00:00Z", run="test", kind="work", project="private",
                        name="secret", provider="codex", stage="review", skill="Test",
                        state="received", usd=0, seconds=15, tokens=20)

    def test_scope_and_partial_prices(self):
        r = self.row
        rows = [r, dict(r, usd=None, state="returned"), dict(r, state="failed", seconds=None),
                dict(r, kind="mock"), dict(r, kind="unclassified"), dict(r, provider="claude"),
                dict(r, issued="2025-12-01T00:00:00Z"), dict(r, issued="invalid")]
        result = analyst.report(rows, ["codex"], 7, datetime(2026,1,2,tzinfo=timezone.utc))
        self.assertEqual(result["total"], dict(tasks=3, returned=2, priced=1, usd=0,
                                               timed=2, seconds=30, missingTokens=0))
        self.assertEqual(len(result["findings"]), 3)
        self.assertNotIn("private", json.dumps(result))
        self.assertIsNone(analyst.metrics([dict(r, usd=None)])["usd"])

    def test_private_daily_checkpoint(self):
        with patch.object(analyst.activity, "read", return_value=[self.row]):
            for action in ["daily","daily","read"]:
                result = analyst.handle(dict(action=action), ["codex"])
                self.assertEqual(len(result["history"]), 1)
            self.assertNotIn("secret", (self.home/analyst.FILE).read_text())
            self.assertFalse(analyst.handle(dict(action="clear"), ["codex"])["history"])
            with patch.dict(os.environ, JURY_NO_HISTORY="1"), self.assertRaises(ValueError):
                analyst.handle(dict(action="pin"), ["codex"])

    def test_preferences_and_no_file_api(self):
        route = dict(analyst.DEFAULT, provider="codex", effort="low", model="example-1")
        analyst.handle(dict(action="save", route=route), ["codex"])
        self.assertEqual(analyst.load()["route"], route)
        for change in [dict(provider="claude"), dict(minutes=True), dict(model="bad\ncommand")]:
            with self.assertRaises(ValueError):
                analyst.handle(dict(action="save", route=dict(route, **change)), ["codex"])
        with self.assertRaises(ValueError):
            analyst.handle(dict(action="read", path="private"), ["codex"])

    def test_install_and_run(self):
        dest = self.home/"skills"
        subprocess.run([sys.executable,"-B",str(ROOT/"tools/install.py"),"--directory",str(dest),
                        "--with-router","--with-analyst"], check=True, capture_output=True)
        result = subprocess.check_output([sys.executable,"-B",str(dest/"stackview-analyst/scripts/analyze.py")],
                                         env=dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home)))
        self.assertEqual(json.loads(result)["current"]["runs"], 0)

    @unittest.skipUnless(shutil.which("node"), "Node required to execute dashboard JS")
    def test_transcript_signals(self):
        js = (CORE/"references/analyst.js").read_text()
        subprocess.run(["node"],input=js+"""
const assert = require('assert').strict;
const event = {type:'response_item',payload:{type:'function_call',name:'private',arguments:'secret'}};
const rows = [event,event,{type:'event_msg',payload:{type:'context_compacted'}},
 {message:{content:[{type:'thinking',text:'secret'},{type:'tool_use',name:'read',input:{}},
 {type:'tool_result',content:'x'.repeat(10000),is_error:true}]}}];
const a = inspectEvents(JSON.stringify(rows));
assert.deepEqual(a.counts,{repeats:1,compactions:1,large:1,errors:1});
assert.equal(a.calls,3);
assert(!JSON.stringify(a).includes('secret'));
assert.deepEqual(a.evidence.repeats,[2]);
assert.equal(inspectEvents(rows.map(x=>JSON.stringify(x)).join('\\n')+'\\nbad').skipped,1);
""", text=True, check=True)


class SkillScope(unittest.TestCase):
    def test_current_guidance_names_execution_skills(self):
        import re
        pattern = re.compile(r"\b(?:both|either|two)\s+(?:agent\s+)?skills?\b", re.I)
        current = [ROOT/"README.md", ROOT/"VALIDATION.md", CORE/"scripts/jury.py",
                   CORE/"references/rates.html", *ROOT.glob("docs/**/*.md"),
                   *ROOT.glob("skills/**/*.md")]
        for path in current:
            with self.subTest(path=path):
                self.assertIsNone(pattern.search(path.read_text(encoding="utf-8")))
        readme = (ROOT/"README.md").read_text(encoding="utf-8")
        for name in ("review-with-jury", "route-work", "stackview-analyst"):
            self.assertIn("$"+name, readme)

    def test_filter_only_offers_execution_skills(self):
        import re
        html = (CORE/"references/rates.html").read_text(encoding="utf-8")
        control = html.split('id="hbskill"', 1)[1].split("</select>", 1)[0]
        self.assertIn('aria-label="Execution skill"', control)
        self.assertEqual(re.findall(r"<option[^>]*>([^<]*)</option>", control),
                         ["All activity", "Review with Jury", "Route Work"])
        self.assertIn("for future tasks and Analyst reports", html)
