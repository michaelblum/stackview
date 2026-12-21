# <img src="skills/review-with-jury/references/stackview.svg" width="40" alt=""> Stackview

Coordinate AI agents and track your remaining usage in one local dashboard. Use **Codex**, **Claude Code**, or **Antigravity** on its own, or combine any two or all three.

[Download Stackview v0.8.0](https://github.com/michaelblum/stackview/releases/download/v0.8.0/stackview.zip) · [Upgrade](docs/install.md#upgrade-from-a-previous-version) · [Try the offline demo](docs/install.md#try-the-demo)

<a href="docs/images/workspace.png"><img src="docs/images/balances.png" width="560" alt="Weekly balances and reset times for three fictional accounts. Open the full dashboard view."></a>

## Two ways to work

**Review with Jury** asks reviewers to examine the same work independently. Your lead agent checks disputed findings and explains which ones held up.

> Use $review-with-jury to review this checkout flow. Where could a customer be charged twice? Test the strongest claims before recommending changes.

**Route Work** divides a job into separate assignments. Your lead agent brings the results back together.

> Use $route-work to draft release notes and check the installation instructions in parallel. Flag anything we should fix before shipping.

Live tasks share the assigned material with the selected providers and may incur charges.

## Install

You’ll need Python 3.10+ and an agent that supports skills.

1. Download [both skills](https://github.com/michaelblum/stackview/releases/download/v0.8.0/stackview.zip) or [Review with Jury alone](https://github.com/michaelblum/stackview/releases/download/v0.8.0/review-with-jury.zip). Both include the dashboard.
2. Extract the skill folders directly into `~/.agents/skills/` for Codex or Antigravity, or `~/.claude/skills/` for Claude Code.
3. Start a new chat and ask your agent to check the setup.

> Use $review-with-jury to show me which providers are available and open Stackview. Stop before sending any review tasks.

[Windows, source installs and upgrades](docs/install.md) · [Download checksums](https://github.com/michaelblum/stackview/releases/download/v0.8.0/SHA256SUMS)

## Will my usage last until reset?

In **Trends**, select providers to compare their balances. Drag either handle to zoom, slide the shaded range to pan, or hover for exact readings. **To reset** projects how long your allowance could last.

<a href="docs/images/compare-usage.gif"><img src="docs/images/compare-usage.gif" width="560" alt="Stackview compares three weekly balances, narrows the time range, pans to a later period and shows each provider’s reading at the cursor."></a>

[Still image](docs/images/range.png) · [Full dashboard view](docs/images/trends.png)

*All examples use fictional data. Available readings vary by account. Forecasts include activity outside Stackview.*

[Dashboard guide](docs/stackview.md) · [Running reviews](docs/reviews.md) · [Privacy](SECURITY.md) · [Release notes](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Credits](docs/reviews.md#credits-and-license) · [MIT license](LICENSE)
