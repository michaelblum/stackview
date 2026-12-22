# <img src="skills/review-with-jury/references/stackview.svg" width="40" alt=""> Stackview

Coordinate AI agents and track remaining usage in one local dashboard. Use **Codex**, **Claude Code**, and **Antigravity** individually or together.

## Install

Paste this into Codex, Claude Code, or Antigravity with access to your computer.

```text
Install Stackview from https://github.com/michaelblum/stackview
```

The [setup guide](docs/install.md) tells your agent how to install all three skills, check the setup offline, and open the dashboard. You may need a fresh chat to use the skills.

[Manual install](docs/install.md#manual-install) · [Upgrade](docs/install.md#upgrade-from-a-previous-version) · [Offline demo](docs/install.md#try-the-demo)

<a href="docs/images/workspace.png"><img src="docs/images/balances.png" width="560" alt="Weekly balances and reset times for three fictional accounts. Open the full dashboard view."></a>

## Three skills

Review with Jury and Route Work run tasks. Analyst examines the receipts they leave behind.

**Review with Jury** asks reviewers to examine the same work independently. Your lead agent checks disputed findings and explains which ones held up.

> Use $review-with-jury to review this checkout flow. Where could a customer be charged twice? Test the strongest claims before recommending changes.

**Route Work** divides a job into separate assignments. Your lead agent brings the results back together.

> Use $route-work to draft release notes and check the installation instructions in parallel. Flag anything we should fix before shipping.

**[Stackview Analyst](docs/analyst.md)** shows where worker time went and which receipts lack prices. Optionally check one transcript for repeated calls, errors and large outputs inside your browser.

> Use $stackview-analyst to review the last seven days of work. Suggest one change I could test without sacrificing quality.

Live tasks share the assigned material with the selected providers and may incur charges.

## Will my usage last until reset?

In **Trends**, select providers to compare their balances. Drag either handle to zoom, slide the shaded range to pan, or hover for exact readings. **To reset** projects how long your allowance could last.

<a href="docs/images/compare-usage.gif"><img src="docs/images/compare-usage.gif" width="560" alt="Stackview compares three weekly balances, narrows the time range, pans to a later period and shows each provider’s reading at the cursor."></a>

[Still image](docs/images/range.png) · [Full dashboard view](docs/images/trends.png)

## Where did the extra calls come from?

Open **Analyst** and choose **Enable for this visit**. Load the [fictional checkout transcript](examples/checkout-demo.json) to see a repeated search at event 3 and a timeout at event 4. The file stays in your browser.

<a href="docs/images/analyst.png"><img src="docs/images/transcript.png" width="480" alt="Analyst flags a repeated call at event 3 and an error at event 4. Open the full Analyst dashboard."></a>

[Full Analyst view](docs/images/analyst.png) · [Try the demo](docs/analyst.md#try-the-checkout-demo)

## Are my subscriptions worth it?

[Compare plans](docs/stackview.md#compare-plans) shows your monthly fees alongside the estimated API cost of recorded work. Select a task count to check the receipts. If prices are missing, Stackview shows what it could price and holds off on a savings estimate. [Recover missing prices](docs/stackview.md#recover-missing-measurements) from saved runs without another model call.

*All examples use fictional data. Available readings vary by account. Forecasts include activity outside Stackview.*

[Dashboard guide](docs/stackview.md) · [Running reviews](docs/reviews.md) · [Privacy](SECURITY.md) · [Release notes](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Credits](docs/reviews.md#credits-and-license) · [MIT license](LICENSE)
