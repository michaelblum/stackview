"""Separate CLI, publication, account and completed-turn evidence. Never dispatch a prompt."""
from datetime import datetime, timezone
import html
import json
import os
import re
import subprocess
import threading
import urllib.request

import settings

DOCS = {
    "claude": "https://code.claude.com/docs/en/model-config",
    "antigravity": "https://antigravity.google/docs/models/",
}
PLANS = "https://support.claude.com/en/articles/15424964-claude-fable-models-on-your-plan"
OPENAI = "https://developers.openai.com/api/docs/models/"


def evidence(state, detail, url=None):
    return dict(state=state,detail=detail,url=url)


def page(url):
    """Only fixed public sources. No credentials, selected prompts or account data."""
    if not url:
        return ""
    class Direct(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args):
            return None
    try:
        req = urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; Stackview)"})
        with urllib.request.build_opener(Direct).open(req,timeout=7) as response:
            raw = response.read(3000000).decode("utf-8","replace")
        raw = re.sub(r"<(script|style)\b.*?</\1>"," ",raw,flags=re.I|re.S)
        return " ".join(html.unescape(re.sub(r"<[^>]*>"," ",raw)).split()).lower()
    except (OSError,ValueError):
        return ""


def advertised(spec,info):
    model,level = spec["model"],spec["effort"]
    models = info["models"]
    exact = model in models and (level in models[model] or spec.get("effort_in_model"))
    if exact and info["catalog"]!="bundled fallback" and spec["provider"]!="claude":
        return evidence("yes",info["catalog"]+" lists the requested pair.")
    if model in models or level in info["efforts"] or info["catalog"]=="bundled fallback":
        return evidence("partial",info["catalog"]+" gives limited evidence. Check the exact pairing.")
    return evidence("unknown","No matching catalog entry.")


def documented(spec):
    provider,model,effort = spec["provider"],spec["model"] or "",spec["effort"]
    url = DOCS.get(provider)
    if provider=="codex" and re.fullmatch(r"gpt-\d+(?:\.\d+)?-[a-z]+",model):
        url = OPENAI+model
    text = page(url)
    if not model or not text:
        return evidence("unknown","No readable model reference.",url)
    matched,levels = False,""
    if provider=="codex":
        matched = model in text or model.replace("-"," ") in text or model.replace("-", " ", 2).replace("gpt ", "gpt-") in text
        row = re.search(r"for a fixed reasoning effort\s*,?\s*choose ([a-z, ]{2,100})\.",text)
        if row:
            levels = row[1]
    elif provider=="claude":
        family = re.fullmatch(r"(?:claude-)?(fable|opus|sonnet|haiku)(?:-\d+-\d+)?",model)
        if family:
            title = model.removeprefix("claude-").replace("-"," ",1).replace("-",".")
            matched = model in text or title in text
            row = re.search(r"\b"+re.escape(family[1])+r" models ((?:low|medium|high|xhigh|max)(?:\s*,\s*(?:low|medium|high|xhigh|max))*)",text)
            if not row and " " in title:
                row = re.search(r"\b"+re.escape(title)+r"\b[^.:]{0,120}?\b(low\s*,\s*medium\s*,\s*high(?:\s*,\s*(?:xhigh|max))*)",text)
            if row:
                levels = row[1]
    else:
        family = re.fullmatch(r"gemini-(?:\d+-)?([a-z]+)(?:-(low|medium|high|xhigh|max))?",model)
        if family:
            title = "gemini "+family[1]
            matched = title in text
            row = re.search(r"\b"+re.escape(title)+r"\b[^.]{0,28}?\b(low medium high(?: extra)?)\b",text)
            if row:
                levels = row[1].replace("extra","xhigh")
    if matched and effort and effort in re.findall("[a-z]+",levels):
        label = {"codex":"OpenAI model reference (API)", "claude":"Claude Code effort table",
                 "antigravity":"Antigravity model table"}[provider]
        return evidence("yes",label+" lists this level.",url)
    return evidence("partial" if matched else "unknown","Exact model and effort pairing unresolved.",url)


def codex_account(binary):
    with subprocess.Popen([binary,"app-server"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL,text=True) as proc:
        timer = threading.Timer(12,proc.kill)
        timer.start()
        try:
            for i,(method,params) in enumerate([
                    ("initialize",{"clientInfo":{"name":"stackview","version":"1.0"}}),
                    ("account/read",{"refreshToken":False}),("model/list",{"includeHidden":False})],1):
                proc.stdin.write(json.dumps(dict(id=i,method=method,params=params,jsonrpc="2.0"))+"\n")
                proc.stdin.flush()
                reply = next(m for m in map(json.loads,proc.stdout) if m.get("id")==i)["result"]
                if i==2 and (reply.get("account") or {}).get("type")!="chatgpt":
                    return []
            return reply["data"]
        finally:
            timer.cancel()
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()


def entitled(spec):
    from capabilities import read
    provider,binary = spec["provider"],spec["executable"]
    try:
        if provider=="codex":
            for row in codex_account(binary):
                if row.get("model")==spec["model"] and not row.get("hidden"):
                    levels = [v.get("reasoningEffort") for v in row["supportedReasoningEfforts"]]
                    ok = bool(spec["effort"] and spec["effort"] in levels)
                    return evidence("yes" if ok else "partial","Signed-in Codex model/list shows "+
                                    ("this pair." if ok else "the model only."))
        elif provider=="claude" and "--json" in read(binary,"auth","status","--help"):
            auth = json.loads(read(binary,"auth","status","--json"))
            if auth.get("loggedIn") and auth.get("apiProvider")=="firstParty" and auth.get("authMethod")=="claude.ai":
                if auth.get("subscriptionType") in ("max","ultra") and re.fullmatch(
                        r"(?:claude-)?fable(?:-\d+-\d+)?",spec["model"] or ""):
                    text = page(PLANS)
                    name = spec["model"].removeprefix("claude-").replace("-"," ",1).replace("-",".")
                    if name in text and "on max plans, ultra plans" in text and "standard part of your plan" in text:
                        return evidence("partial","Signed-in plan includes Fable. No account-specific effort list.",PLANS)
                return evidence("unknown","Signed in. No account-specific model and effort list.")
        elif provider=="antigravity" and "--status" in read(binary,"login","--help"):
            if re.match(r"(?i)^signed in\b",read(binary,"login","--status").strip()) and spec.get("advertised_ok"):
                return evidence("partial","Signed in and listed by agy models. No independent entitlement response.")
    except (ValueError,TypeError,KeyError,AttributeError,OSError,StopIteration,subprocess.SubprocessError):
        pass
    return evidence("unknown","Account-specific access unconfirmed.")


def check(spec,info,online):
    local = advertised(spec,info)
    skipped = evidence("unknown","Use --probe --verify for this check.")
    return dict(model=spec["model"],effort=spec["effort"],at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                advertised=local,documented=documented(spec) if online else skipped,
                entitled=entitled(dict(spec,advertised_ok=local["state"]=="yes")) if online else skipped,
                observed=evidence("unknown","Preflight only. Inspect completed tasks for receipts."))


def completed(spec,model,effort,source,success):
    record = dict(spec.get("verification") or {})
    record.update(model=spec.get("model"),effort=spec.get("effort"))
    actual = " · ".join(x for x in (model,effort) if x)
    expected = spec.get("model")
    alias = (spec.get("provider")=="claude" and expected in ("opus","sonnet","haiku","fable")
             and model and model.startswith("claude-"+expected+"-"))
    if not success or not actual:
        result = evidence("unknown","No completed receipt with model or effort.")
    elif source not in ("cli","cli-turn","child-turn"):
        result = evidence("partial","Indirect evidence only · "+actual)
    elif (expected and model and model!=expected and not alias) or (
            spec.get("effort") and effort and spec["effort"]!=effort):
        result = evidence("conflict","Receipt differs · "+actual)
    else:
        result = evidence("yes" if model and effort else "partial","Receipt · "+actual)
    record["observed"] = result
    return record


def save(routes):
    import onboarding
    if os.environ.get("JURY_NO_HISTORY")!="1":
        data = {}
        for v in routes.values():
            if v["route"]=="omitted":
                continue
            if v.get("verification"):
                data[v["provider"]] = v["verification"]
            else:
                data[v["provider"]] = dict(model=v.get("model"),effort=v.get("effort"),
                    at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    advertised=evidence("unknown","Host-managed or unavailable route. Check the active host."))
        onboarding.write("verification.json",data)


def latest(enabled):
    file = settings.HOME/"verification.json"
    try:
        if file.is_symlink() or file.stat().st_size>65536:
            return {}
        data = json.loads(file.read_text(encoding="utf-8"))
        return {k:data[k] for k in enabled if isinstance(data.get(k),dict)}
    except (OSError,ValueError,TypeError,AttributeError,RecursionError):
        return {}
