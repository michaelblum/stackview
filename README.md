# Review with Jury

Give each reviewer the same decision and let them choose how to investigate it. Claude Code, Antigravity and Codex can each use their own tools and internal teams. One seat contributes one independent judgment. The host coordinates the review, verifies claims and preserves dissent without voting.

[Demo](#try-the-demo) · [Install](#install) · [Playbook](skills/review-with-jury/references/routing.md) · [Configure](docs/configuration.md) · [Privacy](SECURITY.md)

## New in v0.4.0 · Billing editor

[Install the skill](#install) and launch the editor in a browser. Compare a saved setup with a draft for Claude Code, Antigravity and Codex. Choose a subscription, API pricing or a mix for each provider. Adjust monthly fees, discounts and workload, or import a [CodeBurn](https://github.com/getagentseal/codeburn) plan. The editor runs locally with Python 3.10+ and JavaScript enabled. No provider login, model call or separate UI package is needed.

- **Save setup** asks before writing a private billing profile. It never changes your provider subscriptions.
- **Reset** restores the saved setup. **Export JSON** downloads the draft.
- **Refresh** with the optional `--refresh` flag to fetch public API prices and community samples. Plan fees are editable snapshots. Missing usage stays unknown unless you supply an assumption.

[Editor guide, examples and pricing sources](docs/benchmark.md#billing-editor) · [Download v0.4.0](https://github.com/michaelblum/review-with-jury/releases/download/v0.4.0/review-with-jury.zip)

## What changed in v0.3.2

[Codex accounting](docs/benchmark.md#resumed-codex-sessions) now handles cumulative CLI receipts and checks optional local session logs. Recalculate earlier reports from saved runs without dispatching a jury. Keep original receipts intact.

## What changed in v0.3.1

Discovery distinguishes Antigravity plugin configuration from runtime access. See [MCP troubleshooting](skills/review-with-jury/references/routing.md#antigravity-plugin-access). Usage capture supports an [optional CodexBar fallback](docs/benchmark.md#existing-tools-and-evidence). Accounting labels estimate coverage and sample assumptions.

## What changed in v0.3.0

- **Adaptive reviews.** Give reviewers room for original approaches, experiments and internal helpers. Use `--harness solo` for an individual comparison. The same evidence boundary, deadline and privacy rules apply to every participant.
- **Host-managed handoffs.** Reserve a seat for an authorized MCP session, application or custom adapter with `--handoff B=mcp`. The host supplies the actual transport and keeps a stable handle.
- **Reusable playbook.** Inspect trusted CLI capabilities, current official references, model catalogs and upstream releases. Store local observations and learn from closed runs. Refresh on demand when stale or when an executable changes.
- **Account windows.** Check available provider meters at both ends of live work. Keep accounting, factual evaluation and subjective judgment separate. Only rounds and elapsed time govern a review.

```text
Use $review-with-jury to decide whether this checkout is ready for a pilot.
Use all three seats. Let them choose their own methods within this test environment.
Check the most consequential disagreement against the terms. Preserve good design
ideas even if only one reviewer notices them. Leave the checkout unchanged.
```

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

**Standalone ZIP.** Download [review-with-jury.zip for v0.4.0](https://github.com/michaelblum/review-with-jury/releases/download/v0.4.0/review-with-jury.zip). Extract it into the directory for your host below. Check that `review-with-jury/SKILL.md` sits directly under that directory. The archive includes the editor and MIT license. It does not include the repository installer.

**Source checkout.** Clone the release tag and run the installer from the repository root. Replace `codex` with the host you use. The installer copies only the listed skill files and refuses to overwrite a different version.

```sh
git clone --branch v0.4.0 --depth 1 https://github.com/michaelblum/review-with-jury.git
cd review-with-jury
python3 tools/install.py --host codex --dry-run
python3 tools/install.py --host codex
```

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
python3 "$J" rates
```

For Windows PowerShell, use the equivalent commands.

```powershell
$J = Join-Path $HOME ".agents/skills/review-with-jury/scripts/jury.py"
py -3 $J demo
py -3 $J rates
```

The demo uses synthetic data. The editor opens a private local URL in the default browser. Keep the terminal open and press Ctrl+C to stop. Use `rates --no-browser` to print the URL without opening it. From a source checkout, use `python3 skills/review-with-jury/scripts/jury.py rates`. Open the editor through this command because Python supplies data to the HTML template.

### Upgrade from a previous version

Stop any running editor. Move the old `review-with-jury` folder outside all skills directories for rollback, then install the new version and repeat the checks above. Keep your existing `~/.config/review-with-jury/` directory in place. The upgrade leaves profiles, playbook notes and private runs alone. Save to a separate `--billing FILE` if you need a profile compatible with an older reader that lacks the new rate fields.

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
