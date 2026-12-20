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


def profile(path):
    data = telemetry.load(path)
    require(isinstance(data, dict) and set(data) <= set(PROVIDERS.values()), "Invalid provider names")
    for name, row in data.items():
        require(isinstance(row, dict) and row.get("type") in ("subscription","api","mixed")
                and set(row) <= {"type","plan","monthly_usd","reference"}, "Invalid billing fields")
        require(isinstance(row.get("plan",""),str) and len(row.get("plan","")) <= 100, "Invalid plan")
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


def refresh(folder, plans):
    keys = {"rates",*plans}
    keys.update(p["reference"] for p in plans.values() if p.get("reference"))
    def read(key):
        result = dict(url=PAGES[key], checked=meters.now(), status="unavailable")
        try:
            req = urllib.request.Request(PAGES[key],headers={"User-Agent":"review-with-jury"})
            with urllib.request.build_opener(FixedHosts).open(req, timeout=6) as response:
                raw = response.read(16000001)
            require(0 < len(raw) <= 16000000, "Source size")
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
    with ThreadPoolExecutor(max_workers=6) as pool:
        return dict(pool.map(read,sorted(keys)))


def save(folder, name, data):
    with (folder/name).open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2)


def start(root, status, plans, online):
    folder = root/"private"
    seats = [s for s,r in status["routes"].items() if r["route"] != "omitted"]
    active = {PROVIDERS[s]:plans[PROVIDERS[s]] for s in seats if PROVIDERS[s] in plans}
    sources = refresh(folder,active) if online else {}
    save(folder, "usage-start.json", dict(plans=active,sources=sources,accounts=meters.capture(seats)))


def finish(root, status):
    folder = root/"private"
    if (folder/"usage-start.json").is_file():
        seats = [s for s,r in status["routes"].items() if r["route"] != "omitted"]
        save(folder, "usage-end.json", meters.capture(seats))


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
        ref = sources.get(config.get("reference"),{})
        if (not values or config["type"] != "subscription" or not ref.get("weekly_equivalent_usd")
                or ref.get("status") != "community estimate"):
            continue
        # Prorate only measured API-equivalent work, assuming full weekly utilization.
        price = config["monthly_usd"]
        def allocation(cap):
            return round(total*price*12/(52*cap),6)
        out.update(scenario="Full weekly utilization at community sample rates",
                   sample_accounts=ref.get("accounts"), week_ending=ref.get("week_ending"),
                   full_use_share_usd=allocation(ref["weekly_equivalent_usd"]),
                   sensitivity_usd=[allocation(v) for v in reversed(ref["middle_half"])],
                   provisional=ref["rechecking"])
    return summary
