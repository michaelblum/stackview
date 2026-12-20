"""Synthetic catalogs and CLI plans. Never dispatch work."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILLS = Path(__file__).resolve().parents[1]/"skills"
sys.path.insert(0,str(SKILLS/"review-with-jury/scripts"))
import capabilities
import clients
import settings

loader = importlib.util.spec_from_file_location("router",SKILLS/"route-work/scripts/route.py")
router = importlib.util.module_from_spec(loader)
loader.loader.exec_module(router)


def choose(provider, models, quality="maximum", model=None, effort=None):
    spec = dict(provider=provider,quality=quality,model=model,effort=effort,executable="cli")
    capabilities.select_quality(spec,dict(models=models,catalog="fixture",efforts=["medium","high"]))
    return spec


class Quality(unittest.TestCase):
    def test_dynamic_catalog_and_effort(self):
        for version in ("7","8"):
            models = {"gpt-"+version:["high","ultra","persistent"],"gpt-mini":["low","medium"],
                      "gpt-sol":["medium","high"]}
            for quality,expected in [("economy",("gpt-mini","low")),("balanced",("gpt-sol","medium")),
                                     ("maximum",("gpt-"+version,"ultra"))]:
                spec = choose("codex",models,quality)
                self.assertEqual((spec["model"],spec["effort"]),expected)
                for handle in (None,"id"):
                    self.assertIn('model_reasoning_effort="'+expected[1]+'"',clients.argv(spec,"review",handle))

    def test_model_variants(self):
        models = {name:[] for name in ("claude-opus-high","gemini-pro-orchestrator",
                  "gemini-next-low","gemini-next-high","gemini-next-medium")}
        for quality,level in zip(settings.QUALITIES,("low","medium","high")):
            spec=choose("antigravity",models,quality)
            self.assertEqual(spec["model"],"gemini-next-"+level)
            self.assertEqual(spec["effort"],level)
            self.assertNotIn("--effort",clients.argv(spec,"walk"))
        with self.assertRaises(ValueError):
            choose("antigravity",models,model="gemini-next-high",effort="low")
        self.assertEqual(choose("antigravity",models,effort="low")["model"],"gemini-next-low")

    def test_aliases_and_overrides(self):
        models={name:["low","medium","high","max"] for name in ("sonnet","opus","haiku")}
        self.assertEqual(choose("claude",models)["model"],"opus")
        self.assertEqual(choose("claude",models,"economy")["model"],"haiku")
        spec=choose("claude",models,model="claude-other-9",effort="high")
        self.assertEqual(clients.argv(spec,"review")[3:7],["--model","claude-other-9","--effort","high"])
        self.assertEqual(spec["model_source"],"explicit")
        self.assertEqual(choose("codex",{"a":["medium"],"b":["low"]},effort="low")["model"],"b")

    def test_missing_unknown_and_incompatible(self):
        for args in [("codex",{}),("antigravity",{"claude-future":[]})]:
            with self.assertRaises(ValueError):
                choose(*args)
        with self.assertRaises(ValueError):
            choose("codex",{"new":["low"]},model="gone")
        with self.assertRaises(ValueError):
            choose("codex",{"new":["low"]},model="new",effort="high")
        self.assertEqual(choose("codex",{"future":[]})["effort_source"],"provider default")

    def test_settings_offline_and_host(self):
        parser=argparse.ArgumentParser()
        settings.add_flags(parser)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"choices.json"
            args=["--host","codex","--config",str(f)]
            f.write_text(json.dumps(dict(seats=["codex"],mode="quick",quality="invalid")))
            with self.assertRaises(ValueError):
                settings.resolve(parser.parse_args(args))
            f.write_text(json.dumps(dict(seats=["codex"],mode="quick",quality="balanced")))
            cfg=settings.resolve(parser.parse_args(args))
            self.assertEqual(cfg.quality,"balanced")
            with patch.object(clients,"discover",return_value="cli"), patch.object(capabilities,"inspect") as inspect:
                self.assertIn("Pending",clients.plan(cfg)["C"]["selection"])
                cfg=settings.resolve(parser.parse_args(args+["--native","--quality","maximum","--probe"]))
                self.assertEqual(cfg.quality,"maximum")
                self.assertIn("Host-managed",clients.plan(cfg)["C"]["selection"])
                inspect.assert_not_called()

    def test_both_entry_points_and_no_implicit_probe(self):
        parser=argparse.ArgumentParser()
        settings.add_flags(parser)
        info=dict(models={"gpt-next":["low","medium","high"]},efforts=[],catalog="fixture")
        with patch.object(settings,"enabled",return_value=["C"]), patch.object(clients,"discover",return_value="cli"), \
             patch.object(capabilities,"inspect",return_value=info) as inspect, patch.object(clients,"probe",return_value=""), \
             patch.object(clients.subprocess,"run") as run:
            run.return_value.stdout=b"1.2.3"
            args=["--host","codex","--probe"]
            clients.plan(settings.resolve(parser.parse_args(args)))
            inspect.assert_not_called()
            for q in settings.QUALITIES:
                flags=["--quality",q]
                jury=clients.plan(settings.resolve(parser.parse_args(args+flags)))["C"]
                routed=router.run(["--probe",*flags])
                self.assertFalse(routed["live"])
                self.assertEqual(jury,routed["routes"]["C"])
            info["models"]={}
            self.assertEqual(router.run(["--probe",*flags])["routes"]["C"]["route"],"unavailable")
