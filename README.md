# <img src="skills/review-with-jury/references/stackview.svg" width="40" alt=""> Stackview

**Run a review across Codex, Claude Code and Antigravity. Watch it unfold in one local dashboard.**

Stackview gives your agent two skills. **Review with Jury** gets independent opinions and tests the disagreements. **Route Work** hands off separate tasks and brings the results back together. Use one provider or combine the ones you already have.

[Download both skills](https://github.com/michaelblum/stackview/releases/download/v0.7.1/stackview.zip) · [Install](#install) · [Open Stackview](#verify-and-open-the-editor) · [Release notes](CHANGELOG.md) · [Privacy](SECURITY.md) · [Roadmap](ROADMAP.md)

![Stackview in dark mode showing three provider balances, a live assignment and completed work](docs/images/workspace.png)

*Screenshots use fictional projects, balances and receipts. Provider coverage depends on your setup.*

### Balance and burn in v0.7.1

Open [Trends](docs/stackview.md#forecast-to-reset) to see each allowance’s remaining balance, average usage per hour and forecast in one row. Expand it for the reset time and recorded readings. This update also improves hover contrast, keyboard focus and navigation on narrow screens.

### Multiple accounts

Open [Connections](docs/stackview.md#connections) to keep personal and work accounts separate. Check each allowance, compare reset times and get suggestions for compatible new tasks. You choose the login and where work goes. Existing setups appear as **Default**.

### See who’s working and what’s left

Check available allowances and reset times before a long review. Follow each worker as results arrive. If your recent pace could exhaust a limit before it resets, open **Forecast** to see the readings behind the estimate.

### Find out where the time went

In this sample accessibility review, Codex spent the most time on the initial walkthrough. Claude Code took the longest in the review stage. Select a stage to inspect the underlying tasks, or switch to tokens and API-equivalent estimates to see where the evidence is incomplete.

![Light mode comparison of worker time for the walk, review, check and decide stages](docs/images/stages.png)

**Try it offline** with [the included demo](#try-the-demo). The dashboard runs locally. Live assignments use the provider accounts you authorize and may incur charges.

## Getting started · v0.7.1

1. [Install](#install) one or both skills and check the detected providers.
2. Open [Stackview](#verify-and-open-the-editor). In **Connections**, verify the selected account matches each provider login before refreshing usage. Expand a reading to check its reset time. **Real work** opens by default. Switch to **Mock trials**, **Benchmarks** or **Unclassified** for other runs. **Filters** narrows the selection by project, provider or skill.
   For a simulated run, pass `--kind mock` to jury init or Route Work dispatch. Use `--kind benchmark` for benchmarks. To correct a label, open the run in **Breakdown** and change its category.
   Select worker time, tokens, API equivalent or tasks. A single jury compares stages. A tie gets a short summary.
3. Compare providers side by side with grouped bars, follow changes with lines, check composition with stacked bars or read exact values in a table. Choose a style beside the chart or in Settings.
4. Expand **Insights** for observations about your filtered tasks. Follow a link to inspect the evidence before acting on a suggestion.

[Dashboard guide](docs/stackview.md) · [Release notes](CHANGELOG.md) · [Provider onboarding](skills/review-with-jury/references/onboarding.md)

### Follow live work

For live runs, both skills ask the coordinating host to open or reuse a private Stackview tab in the in-app browser. Overview shows the current stage and each provider’s latest status across sessions. Progress refreshes locally every five seconds while visible. Finished runs move into history. Provider balances refresh separately. Pause automatic updates in Settings or use `--no-history` to keep a run off the dashboard. See [dashboard setup](skills/review-with-jury/references/onboarding.md#stackview-shared-dashboard) for manual launch and privacy details.

### Manage providers

In **Compare plans** or **Usage**, open **•••** on a provider to exclude it from this comparison, disable it for both skills or remove its saved billing profile. See [scope and recovery](docs/stackview.md#manage-providers).

### Verify models and effort without submitting a task

After inspecting executable paths, add `--probe --verify` to a quality preview. Both tools can check public references and signed-in account metadata. Open **Overview → Model verification** for the timestamped preflight. Expand a provider for evidence and inspect completed tasks for receipt-level results.

```sh
python3 skills/review-with-jury/scripts/jury.py plan --host codex --quality maximum --probe --verify
python3 skills/route-work/scripts/route.py --quality balanced --probe --verify
python3 skills/review-with-jury/scripts/jury.py dashboard
```

[How to read Advertised, Documented, Entitled and Observed](docs/stackview.md#model-verification)

### Choose the quality for a run

Use **Economy** for quick exploration, **Balanced** for everyday work or **Maximum quality** for consequential decisions. Both skills accept the same optional preset. After checking executable paths, preview the choices without starting model sessions.

```sh
python3 skills/review-with-jury/scripts/jury.py plan --host codex --quality maximum --probe
python3 skills/route-work/scripts/route.py --quality balanced --probe
```

The selector reads current CLI catalogs and help. Explicit model and effort choices take precedence. Omit the preset to retain existing behavior. See [quality presets and overrides](docs/configuration.md#quality-presets) for selection rules, authority and limitations.

### Receipt recovery and usage forecasting

- [Recover missing measurements](docs/stackview.md#recover-missing-measurements) from saved reviews without starting a model session. Preview matches with `python3 "$J" dashboard --recover "$RUN"`. Add `--apply` to fill gaps in local history. Set `J` to the reviewer’s `scripts/jury.py` and `RUN` to an indexed, closed review directory.
- [Forecast to reset](docs/stackview.md#forecast-to-reset) in **Trends** compares recent account usage with the pace available until each allowance resets. Expand a window to check the sample size, time span and reset time.

## Learn once, recheck what matters

```sh
J=skills/review-with-jury/scripts/jury.py
python3 "$J" discover
python3 "$J" playbook
# After checking executable paths and allowing online metadata lookups
python3 "$J" playbook --sync
```

The default refresh interval is seven days, checked when invoked. A fresh cache avoids repeating the online survey. New releases are signals for the foreman to investigate. The skill never installs updates from a web page. Keep local notes generic. Check permissions and tools in the actual session.

## Try the demo

From the extracted repository, with Python 3.10 or newer, run either command. No dependencies, account, network connection or model calls are needed for the demo.

```sh
python3 skills/review-with-jury/scripts/jury.py demo
python3 skills/review-with-jury/scripts/jury.py demo --format html --out report.html
```

Open `report.html` locally. On Windows, use `py -3` in place of `python3`.

### What the scorecard reveals

In the **synthetic booking example**, all three reviewers incorrectly flag the same server check. Only one notices that simultaneous bookings can oversell. Independent testing clears the shared false alarm and confirms the minority concern.

| Stage | Confirmed | False alarms | Unresolved in selection |
| --- | ---: | ---: | ---: |
| Strongest solo A | 2 | 1 | 0 |
| Strongest solo C | 2 | 1 | 1 |
| Pooled independent findings | 4 | 2 | 1 |
| After verification | 4 | 0 | 0 |
| Final selection | 5 | 0 | 0 |

The identical totals in the middle hide a trade-off. Cross-checking found a timezone error and put the overselling bug on hold. A concurrency test brought that bug back. One UX question remains open outside the final selection. [Follow the evidence](examples/booking.md).

## Install

Use Python 3.10 or newer. Choose **one** installation method. If you already have a copy, see [Upgrade](#upgrade-from-a-previous-version) first.

**ZIP installation**

- [Both skills with Stackview](https://github.com/michaelblum/stackview/releases/download/v0.7.1/stackview.zip) includes Review with Jury and Route Work.
- [Review with Jury + Stackview](https://github.com/michaelblum/stackview/releases/download/v0.7.1/review-with-jury.zip) is the standalone reviewer.

Check the download against [SHA256SUMS](https://github.com/michaelblum/stackview/releases/download/v0.7.1/SHA256SUMS) and extract one ZIP into the host directory below. Keep `review-with-jury` and `route-work` side by side. Each directory must directly contain its own `SKILL.md`. Route Work uses the matching reviewer's shared scripts. ZIPs contain the skills and their licenses. The repository installer ships in the source tree.

**Source installation** — From a checkout containing this version, preview the destinations and install. Omit `--with-router` for the standalone reviewer. The installer reports CLI candidates and refuses to overwrite different files.

```sh
python3 tools/install.py --host codex --with-router --dry-run
python3 tools/install.py --host codex --with-router
```

[Repository](https://github.com/michaelblum/stackview) · [Published releases](https://github.com/michaelblum/stackview/releases). [v0.7.1 source](https://github.com/michaelblum/stackview/archive/refs/tags/v0.7.1.zip) includes the installer, tests and documentation.

| Foreman app | Installer flag | Personal skills directory |
| --- | --- | --- |
| Codex | `--host codex` | `~/.agents/skills/` |
| Antigravity | `--host antigravity` | `~/.agents/skills/` |
| Claude Code | `--host claude` | `~/.claude/skills/` |

Codex and Antigravity share the same installation directory. Reload skill discovery or start a fresh conversation. [Try without installing](PROMPT.md).

### Verify and open the editor

For Codex or Antigravity on macOS or Linux, run these commands from any directory. For Claude Code, replace `.agents` with `.claude`.

```sh
J="$HOME/.agents/skills/review-with-jury/scripts/jury.py"
python3 "$J" demo
python3 "$J" setup
python3 "$J" dashboard --usage
```

For Windows PowerShell, use the equivalent commands.

```powershell
$J = Join-Path $HOME ".agents/skills/review-with-jury/scripts/jury.py"
py -3 $J demo
py -3 $J setup
py -3 $J dashboard --usage
```

The demo uses synthetic data. Inspect the detected paths before using `--usage`, which reads available provider account windows. Omit it for a local history view. The editor opens a private local URL in the default browser. Keep the terminal open and press Ctrl+C to stop. Use `rates --no-browser` to print the URL without opening it. From a source checkout, use `python3 skills/review-with-jury/scripts/jury.py rates`. Open the editor through this command because Python supplies data to the HTML template.

### Upgrade from a previous version

The repository moved from `review-with-jury` to [`michaelblum/stackview`](https://github.com/michaelblum/stackview). The skill names and installation folders remain unchanged. In an existing clone, update the remote with `git remote set-url origin https://github.com/michaelblum/stackview.git`.

Older summaries without a category appear under **Unclassified**. Open a run in **Breakdown** to move it into Real work, Mock trials or Benchmarks. Your receipts stay intact.

Stop any running editor. Move the old `review-with-jury` folder and any matching `route-work` folder outside all skills directories for rollback, then install the new version and repeat the checks above. Keep your existing `~/.config/review-with-jury/` directory in place. The upgrade leaves profiles, playbook notes and private runs alone. Save to a separate `--billing FILE` if you need a profile compatible with an older reader that lacks the new rate fields.

## Choose a panel without writing a prompt

```sh
J=skills/review-with-jury/scripts/jury.py
python3 "$J" discover
# After checking the paths, open the guided picker
python3 "$J" discover --probe --docs --choose panel.local.json
python3 "$J" plan --host codex --config panel.local.json --probe
```

The picker uses current CLI options and checks public provider references. Catalog and documentation lookups may contact providers. It sends no review prompt. Accept the defaults for any settings you prefer to leave to the reviewer. [How discovery works](docs/configuration.md#guided-selection)

## First conversation

Start with a preflight. The script checks paths and, when requested, local help. It cannot prove that an account has access to a model.

```text
Use $review-with-jury for a preflight only. Identify available reviewers,
show the proposed routes and maximum assignments, then stop. No live calls.
```

For a live review, sign in to the selected providers beforehand. Your provider may bill these requests. Only share material those providers are authorized to see.

```text
Use $review-with-jury to review the attached sanitized diff with Claude and
Codex. Use the code profile, verify mode and a 20-minute budget. Check the
cancellation and retry behavior. Test the strongest counterexample, preserve
any disagreement and give me a scorecard. Do not change the code.
```

## Choose the amount of review

| Mode | Workflow | Max assignments per seat | Default budget |
| --- | --- | ---: | ---: |
| quick | One independent review | 1 | 10 min |
| verify | Blind inspection, independent review, targeted checks | 3 | 30 min |
| full | Verify plus one final challenge | 4 | 60 min |

Select **general**, **code**, **product**, **assessment** or **critique**. Add a private Markdown rubric, set a budget of 5–90 minutes and pin model IDs and effort per provider if desired. The default uses each provider's configured model. CLI jobs run concurrently. The host can manage its own fresh, isolated juror. An approved desktop handoff is a last resort.

[Configuration and CLI examples](docs/configuration.md) · [How to evaluate the jury](skills/review-with-jury/references/evaluation.md) · [Validation](VALIDATION.md)

## What gets automated

Python handles the schedule, assignment packets, concurrent CLI processes, session continuity, receipt checks and scorecard math. The foreman chooses resources, owns handoffs and resolves consequential questions. Jurors choose how to investigate. See [usage and independent accounting](docs/benchmark.md). A human or an independent test supplies ground truth. The program cannot establish truth from agreement. It will not launch a juror during installation, demo or preflight.

## Credits and license

Chase AI's [Council](https://github.com/chaseai-yt/council) inspired host-aware routing and bounded challenges. [Jev Audit](https://github.com/chaseai-yt/jev-audit) inspired the example-first onboarding and validation notes. This independent project focuses on measuring the value of review stages. No affiliation or endorsement is implied.

[MIT](LICENSE) · [Contributing](CONTRIBUTING.md)

Stackview uses reporting ideas from [ccusage](https://github.com/ccusage/ccusage) and [CodexBar](https://github.com/steipete/CodexBar). Provider logos come from [Lobe Icons](https://github.com/lobehub/lobe-icons). The HTML includes license notices for the logos and [CodeBurn](https://github.com/getagentseal/codeburn) plan mappings. Brand marks belong to their respective owners.
