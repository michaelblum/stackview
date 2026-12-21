"""Local billing editor and accounting tests. No live provider calls."""
import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/review-with-jury/scripts"))
import billing
import settings
import rates
import telemetry


class Rates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name)/"test.json"
        self.profile = {"codex":dict(type="mixed", monthly_usd=100, reference="pro-100",
                                     api_share_pct=25, api_rate_pct=80, weekly_usd=200)}

    def test_private_round_trip_and_stale_save(self):
        rates.persist(self.file, self.profile, {})
        self.assertEqual(billing.profile(self.file), self.profile)
        if os.name=="posix":
            self.assertEqual(self.file.stat().st_mode & 0o077, 0)
        with self.assertRaises(ValueError):
            rates.persist(self.file, {}, {})
        self.assertEqual(billing.profile(self.file), self.profile)

    def test_invalid_overrides_and_unsupported_keys(self):
        for field,value in [("weekly_usd",0), ("api_share_pct",101), ("api_rate_pct",-1),
                            ("monthly_usd",True), ("api_rate_pct",float("inf")),("token","hidden")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                billing.validate({"codex":dict(self.profile["codex"], **{field:value})})

    def test_partial_mixed_coverage(self):
        rows=[dict(provider="codex", estimated_usd=n) for n in (20,None)]
        result=billing.summarize(rows,self.profile,{})["codex"]
        self.assertEqual(result["scenario_api_usd"],4)
        self.assertAlmostEqual(result["full_use_share_usd"],15*100*12/(52*200),places=6)
        self.assertEqual(result["coverage"],"partial")
        self.assertIsNone(result["invoice_usd"])

    def test_safe_portable_snapshot(self):
        self.profile["codex"]["plan"]="</script><script>PRIVATE</script>"
        rates.persist(self.file,self.profile,{})
        args=SimpleNamespace(run=None,billing=self.file,refresh=False)
        roster = self.file.parent/"providers.json"
        roster.write_text('["codex"]')
        with patch.object(settings,"HOME",self.file.parent), patch.object(billing,"refresh",side_effect=AssertionError):
            data=rates.snapshot(args,None,None)
        self.assertEqual(data["costs"],{})
        rendered=rates.render(data)
        self.assertNotIn(b"<script>PRIVATE",rendered)
        self.assertNotIn(b"__JURY_DATA__",rendered)
        self.assertIn(b"PRIVATE",rendered)

    def test_local_save_requires_matching_origin_token_and_snapshot(self):
        server,url=rates.server(self.file,dict(saved={}))
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        u=urlsplit(url)
        def save(origin,token):
            c=http.client.HTTPConnection(u.netloc,timeout=5)
            try:
                c.request("POST","/save",json.dumps(dict(before={},after=self.profile)),
                          {"Content-Type":"application/json","Origin":origin,"X-Editor":token})
                return c.getresponse().status
            finally:
                c.close()
        token=u.path[1:]
        origin="http://"+u.netloc
        self.assertEqual(save("https://example.invalid",token),403)
        self.assertEqual(save(origin,"wrong"),403)
        self.assertFalse(self.file.exists())
        self.assertEqual(save(origin,token),204)
        self.assertEqual(save(origin,token),409)
        self.assertEqual(billing.profile(self.file),self.profile)

    def test_provider_actions_preserve_independent_state(self):
        root = self.file.parent
        with patch.object(settings, "HOME", root):
            profiles = dict(self.profile, claude={"type":"api"}, antigravity={"type":"api"})
            path = root/"billing.json"
            rates.persist(path, profiles, {})
            enabled = ["codex", "claude"]
            (root/"providers.json").write_text(json.dumps(enabled))
            history = [root/"balances.json", root/"observations.json", root/"activity"/"sample.json"]
            history[-1].parent.mkdir()
            for file in history:
                file.write_text('{"sample":1}')
            before = {k:profiles[k] for k in enabled}
            data = dict(saved=before.copy(), enabled=enabled, windows={})
            server, url = rates.server(path, data)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            u = urlsplit(url)

            def post(endpoint, token=u.path[1:], **body):
                conn = http.client.HTTPConnection(u.netloc, timeout=5)
                try:
                    conn.request("POST", "/"+endpoint, json.dumps(body),
                                 {"Content-Type":"application/json", "Origin":"http://"+u.netloc, "X-Editor":token})
                    return conn.getresponse().status
                finally:
                    conn.close()

            self.assertEqual(post("analyst",token="wrong",action="pin"),403)
            self.assertEqual(post("analyst",action="read",path="private"),400)
            self.assertEqual(post("analyst",action="read"),200)
            self.assertEqual(post("remove-profile",token="wrong",provider="codex",before=before),403)
            self.assertEqual(post("remove-profile",provider="codex",before={}),409)
            self.assertEqual(post("remove-profile",provider="antigravity",before=before),400)
            self.assertEqual(post("providers",before=enabled,automatic=False,providers=[]),400)
            self.assertEqual(billing.profile(path),profiles)
            self.assertEqual(post("remove-profile",provider="claude",before=before),204)
            self.assertEqual(settings.enabled(),settings.selected(enabled))
            self.assertEqual(post("save",before=before,after=before),409)
            del profiles["claude"]
            self.assertEqual(billing.profile(path),profiles)
            self.assertEqual(post("providers",before=enabled,automatic=False,providers=["codex"]),204)
            self.assertEqual(post("providers",before=enabled,automatic=False,providers=["claude"]),409)
            self.assertEqual(settings.enabled(),settings.selected(["codex"]))
            self.assertEqual(billing.profile(path),profiles)
            self.assertEqual(post("remove-profile",provider="codex",before=self.profile),204)
            self.assertEqual(billing.profile(path),{"antigravity":{"type":"api"}})
            for file in history:
                self.assertEqual(file.read_text(),'{"sample":1}')

    def test_comparison_exclusions_are_temporary(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("Node required for dashboard JavaScript checks")
        html = (Path(rates.__file__).parents[1]/"references/rates.html").read_text(encoding="utf-8")
        def block(start,end):
            return html[html.index(start):html.index(end,html.index(start))]
        js = block("const excluded =","function providerActions") + block("function total(obj)", "const prefs =")
        subprocess.run([node, "-"],input=js+"""
const assert = require("node:assert/strict");
const ids = ["claude","codex","antigravity"], defaults=()=>({type:"api"});
const D={saved:{claude:{fee:20},codex:{fee:40}}},saved=D.saved;
const draft={claude:{fee:30},codex:{fee:60},antigravity:defaults()};
const amount=(_,p)=>({usd:p?.fee||0});
excluded.add("claude");
assert.equal(total(saved).usd,40);
assert.equal(total(draft).usd,60);
assert.deepEqual(edits(),{codex:{fee:60}});
excluded.clear();
assert.equal(total(draft).usd,90);
assert.deepEqual(Object.keys(edits()),["claude","codex"]);
assert.deepEqual(D.saved,{claude:{fee:20},codex:{fee:40}});
""", encoding="utf-8",check=True)

    def test_resolved_sonnet_price(self):
        from datetime import date
        self.file.write_text(json.dumps({"anthropic":{"models":{"claude-sonnet-5-5":{
            "cost":{"input":2,"output":10}}}}}))
        args=SimpleNamespace(command="accounting",codex_log=None,agy_db=None,prices=self.file,
                             supplement=[],max_age=30,as_of=date.today().isoformat())
        meta=dict(reported_model="claude-sonnet-5-5",model_source="single-usage-label",
                  reported_tokens=dict(input_tokens=100,output_tokens=10,cached_input_tokens=0,
                                       cache_write_tokens=0))
        status=dict(routes={"A":dict(provider="claude",route="cli",model="sonnet",effort=None)},
                    tasks=[dict(seat="A",step="review",state="received",digest="receipt",meta=meta)])
        self.assertAlmostEqual(telemetry.benchmark(status,{},args)["tasks"][0]["estimated_usd"],.0003)
        status["routes"]["A"]["model"]="opus"
        self.assertIsNone(telemetry.benchmark(status,{},args)["tasks"][0]["estimated_usd"])

    def test_dashboard_is_self_contained(self):
        html=rates.render(dict(saved={},enabled=["claude"])).decode()
        self.assertNotIn("__STACKVIEW_ICON__",html)
        self.assertIn('rel="icon" href="data:image/svg+xml;base64,',html)
        self.assertIn('id="insights"',html)
        self.assertIn('id="summaryPlot"',html)

    def test_theme_states_and_chart_contrast(self):
        import re
        page = rates.render({}).decode()
        self.assertNotIn("color: black;", page)
        self.assertNotIn(".stat:hover", page)
        self.assertIn(".trendGroup > details > summary:is(:hover,:focus-visible)",page)
        self.assertIn('#themes button:not([aria-pressed="true"])',page)
        self.assertNotIn('document.querySelector("input:invalid")',page)
        def luminance(color):
            if len(color)==4:
                color = "#"+"".join(c*2 for c in color[1:])
            channels = [int(color[n:n+2],16)/255 for n in (1,3,5)]
            return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4)
                       for w,x in zip((.2126,.7152,.0722),channels))
        for selector in (":root",':root[data-scheme="dark"]'):
            tokens = {}
            for block in re.findall(re.escape(selector)+r"\s*\{([^}]*)\}",page):
                tokens.update(re.findall(r"--([\w-]+):\s*(#[\da-fA-F]{3}(?:[\da-fA-F]{3})?)",block))
            for fg in ("ink","quiet","accent","codex","claude","antigravity"):
                text=fg in ("ink","quiet","accent")
                for bg in (("paper","layer") if text else ("paper","track")):
                    x,y=sorted(luminance(tokens[k]) for k in (fg,bg))
                    self.assertGreaterEqual((y+.05)/(x+.05),4.5 if text else 3,(selector,fg,bg))

    def test_trend_disclosure(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("Node required for browser logic")
        page = rates.render({}).decode()
        logic = page[page.index("function trends()"):page.index('$("range").value="24"')]
        subprocess.run([node,"-"],input=logic+"""
const assert=require("node:assert/strict"), ids=["codex"], names={codex:"Codex"},
  colors={codex:"var(--codex)"}, pretty=String, percent=w=>100-w.used_pct,
  esc=String, icon=()=>"", time=String, resetTime=String;
const nodes={period:{value:""},range:{value:"24"},trendRows:{querySelectorAll:()=>[]}}, $=id=>nodes[id], allowances={clear(){}};
const now=Date.now(), at=new Date(now).toISOString(), getRow=()=>({
  at, windows:{weekly:{used_pct:25},session:{used_pct:11}},
  history:{weekly:[[new Date(now-3600000).toISOString(),21],[at,25]]}
});
trends();
assert.equal(nodes.trendRows.innerHTML.match(/<details data-window=/g).length,2);
assert.match(nodes.trendRows.innerHTML,/75% left/);
assert.ok(nodes.trendRows.innerHTML.includes("4 pt/h"));
assert.match(nodes.trendRows.innerHTML,/trendSamples/);
nodes.period.value="weekly";
trends();
assert.doesNotMatch(nodes.trendRows.innerHTML,/89% left/);
""", encoding="utf-8",check=True)

    def test_offline_allowance_assets(self):
        page = rates.render({"example":"__allowances.js__"}).decode()
        self.assertIn('The MIT License (MIT)', page)
        self.assertIn('const allowances =', page)
        self.assertNotIn('__uPlot.', page)
        self.assertEqual(page.count('__allowances.js__'), 1)
        self.assertNotRegex(page, r'<script[^>]+src=')
        self.assertIn('const showPlot=changed && !partial && !baselineMissing', page)
        self.assertIn('priced===turns.length', page)

    def test_allowance_chart_math(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("Node required for browser logic")
        source = Path(rates.__file__).resolve().parents[1]/"references/allowances.js"
        subprocess.run([node,"-"],input=source.read_text()+"""
const assert=require('node:assert/strict');
const {duration,nearest,burn,bounds,projection,estimate}=allowances;
assert.equal(duration("Current session"),5);
assert.equal(duration("Gemini Models Five Hour"),5);
assert.equal(duration("weekly"),168);
assert.equal(duration("monthly"),null);
assert.equal(nearest([1,2,90],51),2);
assert.equal(nearest([1,2,90],-1),0);
assert.equal(nearest([1,2,90],98),2);
assert.deepEqual(bounds([69,69]),[68,70]);
assert.deepEqual(bounds([0,100]),[0,100]);
const points=[[0,80],[120,79],[3600,70]];
assert.equal(burn(points,1),null);
assert.equal(burn(points,2).seconds,3480);
const f={reset:new Date(7200000).toISOString(),rate:10,minutes:60,samples:3};
const line=projection(points,f,3600);
assert.deepEqual(line,[[3600,70],[7200,60]]);
assert.equal(estimate(line,5400),65);
assert.equal(estimate(line,7300),null);
assert.deepEqual(projection(points,{...f,rate:140},3600).at(-1),[5400,0]);
for(const override of [{samples:2},{minutes:14},{rate:0},{reset:null}])
  assert.deepEqual(projection(points,{...f,...override},3600),[]);
assert.deepEqual(projection(points,{...f,reset:new Date(9000000).toISOString()},7201),[]);
""",encoding="utf-8",check=True)

    def test_run_cost_chart_uses_receipts(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("Node required for browser logic")
        page = rates.render({}).decode()
        logic = page[page.index("function overview()"):page.index("let byToken =")]
        subprocess.run([node,"-"],input=logic+"""
const assert=require('node:assert/strict'), ids=['codex','claude'], stages=['review'],
  turns=[{provider:'codex',stage:'review',usd:1},{provider:'claude',stage:'review',usd:2}],
  price=String, title=String, dot=String, tint={}, sum=rows=>rows.reduce((n,r)=>n+r.usd,0),
  hbValue=sum, drawSeries=()=>{}, nodes={}, $=id=>nodes[id]??={};
overview();
assert.ok(nodes.stagefilter.hidden && nodes.runCharts.hidden);
assert.match(nodes.runHeadline.textContent,/2 of 2 priced/);
stages.push('check');
turns.push({provider:'codex',stage:'check',usd:3});
overview();
assert.match(nodes.share.innerHTML,/donut/);
assert.match(nodes.share.innerHTML,/<b>4<.b>/);
turns[2].usd=null;
overview();
assert.doesNotMatch(nodes.share.innerHTML,/donut/);
assert.match(nodes.share.innerHTML,/Unknown/);
""",encoding="utf-8",check=True)

    def test_history_billing_and_scenarios(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("Node required for dashboard logic")
        page = rates.render({}).decode()
        self.assertNotIn("Try all API",page)
        self.assertNotIn("volume = 100",page)
        logic = page[page.index("function billingHistory("):page.index("let bill;")]
        logic += page[page.index("function group(k)"):page.index("function input(k,")]
        subprocess.run([node,"-"],input=logic+"""
const assert=require("node:assert/strict"), now=new Date(2026,2,10,12);
const at=(m,d)=>new Date(2026,m,d,10).toISOString();
const task={provider:"codex",kind:"work",issued:at(2,5),usd:12};
const rows=[task,{...task,usd:0},{...task,usd:null},{...task,account:"other"},
  ...["mock","benchmark","unclassified",null].map(kind=>({...task,kind})),
  {...task,issued:at(2,11)},{...task,issued:at(1,1),usd:5},
  {...task,provider:"claude",account:"other",usd:80},{...task,provider:"claude",usd:7}];
const profiles=[{provider:"claude",id:"other",active:true}];
const ids=["codex","claude","antigravity"];
const bill=billingHistory(rows,profiles,ids,"recent",now), groups=bill.groups;
assert.equal(groups.codex.total,3);
assert.equal(groups.codex.priced,2);
assert.equal(groups.codex.usd,12);
assert.equal(groups.claude.usd,80);
assert.equal(groups.antigravity.usd,null);
assert.equal(billingHistory(rows,profiles,ids,"previous",now).groups.codex.usd,5);
const replay=billingHistory([{...task,run:"a",price_recovered:true},{...task,run:"a",usd:null},
  {...task,run:"b"},{...task,run:"c",price_recovered:true,kind:"mock"}],profiles,ids,"recovered",now);
assert.equal(replay.groups.codex.total,2);
assert.equal(replay.groups.codex.priced,1);
const plan={type:"subscription",monthly_usd:20}, mixed={...plan,type:"mixed",api_share_pct:50,api_rate_pct:80};
assert.equal(evaluateBill(plan,groups.codex).difference,null);
assert.equal(evaluateBill(plan,groups.antigravity).difference,null);
assert.equal(evaluateBill(null,groups.claude).difference,null);
assert.equal(evaluateBill(plan,groups.claude).difference,60);
assert.equal(evaluateBill(mixed,groups.claude).difference,28);
assert.equal(evaluateBill(mixed,groups.claude).threshold,20/.6);
assert.equal(evaluateBill({type:"api"},groups.claude).difference,0);
const source={value:"history"}, $=()=>source, manual={}, cap=()=>null;
const D={costs:{codex:{total:1,priced:1,usd:8}}};
let volume=1;
assert.equal(amount("codex",{type:"api"}).unknown,true);
assert.equal(amount("claude",mixed).usd,52);
volume=2;
assert.equal(amount("claude",mixed).usd,84);
manual.codex=30;
assert.equal(amount("codex",{type:"api"}).usd,60);
assert.equal(groups.codex.usd,12);
delete manual.codex;
source.value="run";
assert.equal(base("codex"),8);
""",encoding="utf-8",check=True)
