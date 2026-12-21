"""Private billing profiles, optional online source refresh and account snapshots."""
import html
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import meters
import telemetry
from scorecard import require
from settings import PROVIDERS

DEFAULT = Path.home()/".config/review-with-jury/billing.json"
PAGES = {
    "codex": "https://help.openai.com/en/articles/9793128-about-chatgpt-pro-tiers",
    "claude": "https://support.claude.com/en/articles/11049741-what-is-the-max-plan",
    "antigravity": "https://antigravity.google/docs/plans/",
    "rates": "https://models.dev/api.json",
    "max-5x": "https://wokey.ai/claude-pro-vs-max",
    "pro-200": "https://wokey.ai/claude-vs-codex-limits",
}
PLANS = {"max-5x":("claude","Claude Max (Max 5x)"), "pro-200":("codex","ChatGPT Pro $200 (Codex)")}


PLANS.update({
    "claude-pro": ("claude", "Claude Pro"),
    "max-20x": ("claude", "Claude Ultra (Max 20x)"),
    "plus": ("codex", "ChatGPT Plus (Codex)"),
    "pro-100": ("codex", "ChatGPT Pro $100 (Codex)"),
    "pro-500": ("codex", "ChatGPT Pro $500 (Codex)"),
})
for ref, (provider, _) in PLANS.items():
    PAGES.setdefault(ref, PAGES["max-5x"] if provider == "claude"
                     else "https://wokey.ai/codex-usage-limits")


def profile(path):
    return validate(telemetry.load(path))


def validate(data):
    require(isinstance(data, dict) and set(data) <= set(PROVIDERS.values()), "Invalid provider names")
    for name, row in data.items():
        require(isinstance(row, dict) and row.get("type") in ("subscription","api","mixed")
                and set(row) <= {"type","plan","monthly_usd","reference","weekly_usd","api_rate_pct","api_share_pct"}, "Invalid billing fields")
        require(isinstance(row.get("plan",""),str) and len(row.get("plan","")) <= 100, "Invalid plan")
        for key, limit in (("monthly_usd", 1e9), ("api_rate_pct", 10000),
                           ("api_share_pct", 100), ("weekly_usd", 1e9)):
            if key in row:
                require(telemetry.money(row[key]) is not None and row[key] <= limit,
                        "Invalid rate or amount")
        require(row.get("weekly_usd", 1) > 0, "Weekly capacity must be positive")
        if row["type"] != "api":
            require(telemetry.money(row.get("monthly_usd")) is not None, "Missing monthly USD price")
        if "reference" in row:
            require(isinstance(row["reference"],str) and PLANS.get(row["reference"],(None,))[0] == name,
                    "Reference does not match provider")
    return data


class FixedHosts(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, url):
        target = urlsplit(url)
        if target.scheme == "https" and target.hostname == urlsplit(request.full_url).hostname:
            return super().redirect_request(request,fp,code,msg,headers,url)
        return None


def weekly(page, ref):
    plain = re.sub(r"<(script|style).*?</\1>", " ", page, flags=re.S|re.I)
    text = " ".join(html.unescape(re.sub("<[^>]+>", " ", plain)).split())
    stamp = re.search(r"Data updated (\d{4}-\d{2}-\d{2})",text)[1]
    require(telemetry.fresh(stamp,21), "Stale weekly comparison")
    pattern = re.escape(PLANS[ref][1]) + r" \$[\d,]+/mo \$([\d,]+) \(\$([\d,]+)[–-]\$([\d,]+)\)"
    match = re.search(pattern,text)
    mid, low, high = [int(v.replace(",","")) for v in match.groups()]
    require(0 < low <= mid <= high, "Invalid range")
    end = re.search(r"(.{0,200}?) (\d+) (\d{4}) (\d\d/\d\d) – (\d\d/\d\d)",text[match.end():])
    measured = date.fromisoformat(end[3]+"-"+end[5].replace("/","-")).isoformat()
    require(telemetry.fresh(measured,28), "Old sample")
    return dict(updated=stamp, week_ending=measured, accounts=int(end[2]),
                rechecking="rechecking" in end[1].lower(), weekly_equivalent_usd=mid, middle_half=[low,high])


def refresh(folder, plans, *, comparisons=False):
    keys = {"rates",*plans}
    if comparisons:
        keys.update(PLANS)
        keys.update(PROVIDERS.values())
    keys.update(p["reference"] for p in plans.values() if p.get("reference"))
    def fetch(url):
        try:
            req = urllib.request.Request(url, headers={"User-Agent":"review-with-jury"})
            with urllib.request.build_opener(FixedHosts).open(req, timeout=6) as response:
                raw = response.read(16000001)
            require(0 < len(raw) <= 16000000, "Source size")
            return raw
        except (OSError, ValueError):
            return b""

    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = {url:pool.submit(fetch,url) for url in {PAGES[k] for k in keys}}

    def read(key):
        result = dict(url=PAGES[key], checked=meters.now(), status="unavailable")
        try:
            raw = jobs[PAGES[key]].result()
            if key == "rates":
                data = json.loads(raw)
                require(isinstance(data.get("openai",{}).get("models"),dict), "Unknown rates")
                with (folder/"prices.json").open("xb") as f:
                    f.write(raw)
                result.update(status="snapshot",as_of=date.today().isoformat())
            elif key in PLANS:
                result.update(weekly(raw.decode("utf-8"),key),status="community estimate")
            else:
                markers = {"codex":"Pro 200","claude":"Max","antigravity":"Ultra"}
                if markers[key] in raw.decode("utf-8","replace"):
                    result.update(status="reference reachable")
        except Exception:
            pass
        return key,result
    return dict(read(k) for k in sorted(keys))


def save(folder, name, data):
    with (folder/name).open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2)


def account_sample(seats):
    import onboarding
    import connections
    accounts = connections.selection()
    rows = meters.capture(seats)
    connections.check(accounts,seats)
    for seat,row in rows.items():
        if accounts[PROVIDERS[seat]] != "default":
            row["account"] = accounts[PROVIDERS[seat]]
    onboarding.remember(rows)
    return rows


def start(root, status, plans, online):
    folder = root/"private"
    seats = [s for s,r in status["routes"].items() if r["route"] != "omitted"]
    active = {PROVIDERS[s]:plans[PROVIDERS[s]] for s in seats if PROVIDERS[s] in plans}
    sources = refresh(folder,active) if online else {}
    save(folder, "usage-start.json", dict(plans=active,sources=sources,accounts=account_sample(seats)))


def finish(root, status):
    folder = root/"private"
    if (folder/"usage-start.json").is_file():
        seats = [s for s,r in status["routes"].items() if r["route"] != "omitted"]
        save(folder, "usage-end.json", account_sample(seats))


def usage(root):
    folder = root/"private"
    begin = telemetry.load(folder/"usage-start.json")
    end = telemetry.load(folder/"usage-end.json") if (folder/"usage-end.json").exists() else {}
    return dict(start=begin["accounts"],end=end,
                account_changes=meters.changes(begin["accounts"],end) if end else [],
                note="Account percentage points can include unrelated activity. Do not attribute a delta to the review alone.")


def summarize(rows, plans, sources):
    summary = {}
    for name, config in plans.items():
        group = [r for r in rows if r["provider"] == name]
        values = [r["estimated_usd"] for r in group if r.get("estimated_usd") is not None]
        total = sum(values)
        out = dict(config, assignments=len(group), priced=len(values),
                   coverage="complete" if group and len(group)==len(values) else "partial" if values else "none",
                   basis="API-equivalent estimate for priced assignments only",
                   invoice_usd=None,
                   priced_equivalent_usd=round(total,8) if values else None)
        summary[name] = out
        share = {"subscription":0, "api":100}.get(config["type"], config.get("api_share_pct"))
        if values and share is not None:
            out["scenario_api_usd"] = round(total*share*config.get("api_rate_pct",100)/10000, 9)
        ref = sources.get(config.get("reference"),{})
        if "weekly_usd" in config:
            cap = config["weekly_usd"]
            ref = dict(weekly_equivalent_usd=cap, middle_half=[cap,cap], rechecking=False,
                       status="user assumption")
        if (not values or share is None or share == 100 or not ref.get("weekly_equivalent_usd")
                or ref.get("status") not in ("community estimate","user assumption")):
            continue
        # Prorate only measured API-equivalent work, assuming full weekly utilization.
        price = config["monthly_usd"]
        def allocation(cap):
            return round(total*(1-share/100)*price*12/(52*cap),6)
        out.update(scenario="Full weekly utilization, "+ref["status"],
                   sample_accounts=ref.get("accounts"), week_ending=ref.get("week_ending"),
                   full_use_share_usd=allocation(ref["weekly_equivalent_usd"]),
                   sensitivity_usd=[allocation(v) for v in reversed(ref["middle_half"])],
                   provisional=ref["rechecking"])
    return summary


def check_intervals(summary, usage):
    """Retain receipt pricing, suppress ambiguous single-plan allocations."""
    for change in usage["account_changes"]:
        reason = change["unavailable"]
        name = PROVIDERS[change["seat"]]
        if not reason or name not in summary:
            continue
        out = summary[name]
        out.setdefault("meter_gaps",{})[change["window"]] = reason
        if reason == "plan changed or unverified":
            for key in ("full_use_share_usd","sensitivity_usd","scenario","scenario_api_usd",
                        "sample_accounts","week_ending","provisional"):
                out.pop(key,None)
            out["allocation_status"] = "Plan changed or unverified during run"
