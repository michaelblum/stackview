"""No live provider, network, home-directory writes or cached user data."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"skills/review-with-jury/scripts"))
import clients
import playbook
from test_jury import Fixture


def sample(provider, binary):
    return dict(version="1.0.0",release="v1.0.0",features=["--print"],
                models={"new":["low"]},documentation={"status":"read"})


class Learning(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.exe = self.home/"test"
        self.exe.write_text("binary")
        self.args = SimpleNamespace(sync=True,force=False,days=7,tool=["browser"],remember=[])

    def test_reuse_expire_and_retire(self):
        with patch.object(playbook,"survey",side_effect=sample) as survey:
            row, action = playbook.update("A",{},self.exe,100,7,False)
            self.assertEqual(action,"refreshed")
            row["recipe"]={"note":"old"}
            self.assertEqual(playbook.update("A",row,self.exe,105,7,False)[1],"cached")
            self.assertEqual(survey.call_count,1)
            self.assertEqual(playbook.update("A",row,self.exe,100+7*86400,7,False)[1],"refreshed")
            self.exe.write_text("updated binary")
            new, action = playbook.update("A",row,self.exe,106,7,False)
            self.assertEqual(action,"refreshed")
            self.assertIsNone(new["recipe"])

    def test_failure_preserves_advisory_observations(self):
        with patch.object(playbook,"survey",side_effect=sample):
            row,_=playbook.update("A",{},self.exe,100,7,False)
        with patch.object(playbook,"survey",side_effect=OSError):
            new, action=playbook.update("A",row,self.exe,101,7,True)
        self.assertEqual(action,"partial")
        self.assertIn("models",new["stale"])
        self.assertEqual(new["data"]["models"],row["data"]["models"])

    def test_model_and_effort_diff(self):
        x=playbook.changes({"models":{"a":["low"],"b":[]}},{"models":{"a":["high"],"c":[]}})
        self.assertEqual(x["models"],dict(added=["c"],removed=["b"],levels_changed=["a"]))

    def test_remember_only_closed_route_results(self):
        with patch.object(clients,"discover",return_value=self.exe),patch.object(playbook,"survey",side_effect=sample):
            playbook.play(self.args,directory=self.home)
        self.args.sync=False
        self.args.remember=["A=Check help before using this feature"]
        history=dict(host="codex",closed="PRIVATE",routes={"A":dict(route="cli",version="1.0.0")},
                     tasks=[dict(seat="A",state="failed",meta="PRIVATE")])
        result=playbook.play(self.args,history,self.home)
        self.assertEqual(result["providers"]["A"]["experience"]["codex/cli/legacy"]["result"],"inspect before reuse")
        raw=(self.home/"playbook.json").read_text()
        for secret in ["PRIVATE","browser",str(self.exe)]:
            self.assertNotIn(secret,raw)
        history["closed"]=None
        with self.assertRaises(ValueError):
            playbook.play(self.args,history,self.home)

    def test_aliases_do_not_drop_controls(self):
        spec=dict(executable="agy",provider="antigravity",model=None,effort=None)
        process=SimpleNamespace(returncode=0,stdout=b"--print --resume --sandbox --mode --output-format")
        with patch.object(clients.subprocess,"run",return_value=process):
            self.assertEqual(clients.probe(spec),"")
            cmd=clients.argv(spec,"review","test")
            for arg in ["--print","--resume","--sandbox","plan","test"]:
                self.assertIn(arg,cmd)
            process.stdout=b"--print --resume --mode --output-format"
            self.assertIn("--sandbox",clients.probe(spec))


class SeatContract(Fixture):
    def test_handoff_route_across_rounds(self):
        self.init("--seats","B","--handoff","B=mcp")
        for phase in ["walk","review","check"]:
            spec=self.issue(phase)["B"]
            self.assertEqual(spec["route"],"handoff")
            packet=(self.run_dir/"B"/(phase+".md")).read_text()
            self.assertIn("internal helpers",packet)
            if phase=="walk":
                self.call("bind",phase,"B","test_handle")
            else:
                self.assertEqual(spec["handle"],"test_handle")
            (self.run_dir/"B"/(phase+".done.md")).write_text("OK\n"+packet.splitlines()[-1])
            self.assertEqual(self.call("collect",phase)["received"],["B"])
            if phase=="review":
                self.call("advance",phase,"one seat",fail=True)
                self.call("close",phase,"done")
                break
            self.call("advance",phase,"continue")

    def test_reject_conflicting_or_command_handoffs(self):
        for flags in [("--handoff","A=sh;bad"),("--handoff","C=tool","--native"),
                      ("--handoff","B=tool","--desktop","B=app")]:
            self.call("plan","--host","codex",*flags,fail=True)

    def test_solo_and_adaptive(self):
        self.init("--harness","solo","--native","--seats","C")
        self.issue()
        packet=(self.run_dir/"C/walk.md").read_text()
        self.assertIn("without delegating",packet)
        self.assertNotIn("internal helpers",packet)
        for mode,tools in [("adaptive","default"),("solo","Read,Glob,Grep")]:
            cmd=clients.argv(dict(provider="claude",model=None,effort=None,executable="claude",harness=mode),"walk")
            self.assertIn(tools,cmd)
            self.assertIn("--strict-mcp-config",cmd)
            self.assertIn("plan",cmd)


class DiagnosticScope(unittest.TestCase):
    def test_default_directory_is_not_a_model_change(self):
        warning = (b'Failed to resolve GeminiDir ".gemini": .gemini must be an absolute path: '
                   b'path is not absolute, falling back to default')
        clients.check_warnings("antigravity", warning)
        for provider, data in [("claude", warning), ("antigravity", warning+b"\nPermission denied"),
                               ("antigravity", warning+b"\nfalling back to another model")]:
            with self.assertRaises(ValueError):
                clients.check_warnings(provider, data)
