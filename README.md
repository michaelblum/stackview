# Review with Jury

**Did a panel catch anything the strongest solo reviewer missed?**

Ask Claude Code, Antigravity and Codex to review the same work independently. Check the findings that matter, keep dissent visible, and measure which observations survived. Your current agent is the non-voting foreman. Pick one, two or three reviewers.

[Try a demo](#try-the-demo) · [Install](#install) · [Configure](docs/configuration.md) · [Sample scorecard](examples/scorecard.md) · [Privacy](SECURITY.md)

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

With Python 3.10 or newer, clone [michaelblum/review-with-jury](https://github.com/michaelblum/review-with-jury) and enter the project directory.

```sh
git clone https://github.com/michaelblum/review-with-jury.git
cd review-with-jury
```

Choose the host where you want to invoke the skill. The installer copies a fixed set of files, needs no network connection and refuses to overwrite a different version.

```sh
python3 tools/install.py --host codex --dry-run
python3 tools/install.py --host codex
```

| Foreman app | Installer flag | Personal skills directory |
| --- | --- | --- |
| Codex | `--host codex` | `~/.agents/skills/` |
| Antigravity | `--host antigravity` | `~/.agents/skills/` |
| Claude Code | `--host claude` | `~/.claude/skills/` |

For a manual install, extract the [standalone skill ZIP](https://github.com/michaelblum/review-with-jury/releases/latest/download/review-with-jury.zip) into the personal skills directory above, or copy the complete [skill folder](skills/review-with-jury/) into the appropriate directory. Reload skill discovery if necessary. [Try without installing](PROMPT.md).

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

Select **general**, **code**, **product** or **assessment**. Add a private Markdown rubric, set a budget of 5–90 minutes and pin model IDs and effort per provider if desired. The default uses each provider's configured model. CLI jobs run concurrently. The host can manage its own fresh, isolated juror. An approved desktop handoff is a last resort.

[Configuration and CLI examples](docs/configuration.md) · [How to evaluate the jury](skills/review-with-jury/references/evaluation.md) · [Validation](VALIDATION.md)

## What gets automated

Python handles the schedule, assignment packets, concurrent CLI processes, session continuity, receipt checks and scorecard math. The foreman handles native sessions, redaction, evidence review, decisions and the final narrative. A human or an independent test supplies ground truth. The program cannot establish truth from agreement. It will not launch a juror during installation, demo or preflight.

## Credits and license

Chase AI's [Council](https://github.com/chaseai-yt/council) inspired host-aware routing and bounded challenges. [Jev Audit](https://github.com/chaseai-yt/jev-audit) inspired the example-first onboarding and validation notes. This independent project focuses on measuring the value of review stages. No affiliation or endorsement is implied.

[MIT](LICENSE) · [Contributing](CONTRIBUTING.md)
