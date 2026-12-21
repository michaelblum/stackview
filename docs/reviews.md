# Running a review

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

[Configuration and CLI examples](configuration.md) · [How to evaluate the jury](../skills/review-with-jury/references/evaluation.md) · [Validation](../VALIDATION.md)

## What gets automated

Python handles the schedule, assignment packets, concurrent CLI processes, session continuity, receipt checks and scorecard math. The foreman chooses resources, owns handoffs and resolves consequential questions. Jurors choose how to investigate. See [usage and independent accounting](benchmark.md). A human or an independent test supplies ground truth. The program cannot establish truth from agreement. It will not launch a juror during installation, demo or preflight.

## Choose a panel without writing a prompt

```sh
J=skills/review-with-jury/scripts/jury.py
python3 "$J" discover
# After checking the paths, open the guided picker
python3 "$J" discover --probe --docs --choose panel.local.json
python3 "$J" plan --host codex --config panel.local.json --probe
```

The picker uses current CLI options and checks public provider references. Catalog and documentation lookups may contact providers. It sends no review prompt. Accept the defaults for any settings you prefer to leave to the reviewer. [How discovery works](configuration.md#guided-selection)

## Verify models and effort without submitting a task

After inspecting executable paths, add `--probe --verify` to a quality preview. Review with Jury and Route Work can check public references and signed-in account metadata. Open **Overview → Model verification** for the timestamped preflight. Expand a provider for evidence and inspect completed tasks for receipt-level results.

```sh
python3 skills/review-with-jury/scripts/jury.py plan --host codex --quality maximum --probe --verify
python3 skills/route-work/scripts/route.py --quality balanced --probe --verify
python3 skills/review-with-jury/scripts/jury.py dashboard
```

[How to read Advertised, Documented, Entitled and Observed](stackview.md#model-verification)

## Choose the quality for a run

Use **Economy** for quick exploration, **Balanced** for everyday work or **Maximum quality** for consequential decisions. Review with Jury and Route Work accept the same optional preset. After checking executable paths, preview the choices without starting model sessions.

```sh
python3 skills/review-with-jury/scripts/jury.py plan --host codex --quality maximum --probe
python3 skills/route-work/scripts/route.py --quality balanced --probe
```

The selector reads current CLI catalogs and help. Explicit model and effort choices take precedence. Omit the preset to retain existing behavior. See [quality presets and overrides](configuration.md#quality-presets) for selection rules, authority and limitations.

## Learn once, recheck what matters

```sh
J=skills/review-with-jury/scripts/jury.py
python3 "$J" discover
python3 "$J" playbook
# After checking executable paths and allowing online metadata lookups
python3 "$J" playbook --sync
```

The default refresh interval is seven days, checked when invoked. A fresh cache avoids repeating the online survey. New releases are signals for the foreman to investigate. The skill never installs updates from a web page. Keep local notes generic. Check permissions and tools in the actual session.

## What the scorecard reveals

In the **synthetic booking example**, all three reviewers incorrectly flag the same server check. Only one notices that simultaneous bookings can oversell. Independent testing clears the shared false alarm and confirms the minority concern.

| Stage | Confirmed | False alarms | Unresolved in selection |
| --- | ---: | ---: | ---: |
| Strongest solo A | 2 | 1 | 0 |
| Strongest solo C | 2 | 1 | 1 |
| Pooled independent findings | 4 | 2 | 1 |
| After verification | 4 | 0 | 0 |
| Final selection | 5 | 0 | 0 |

The identical totals in the middle hide a trade-off. Cross-checking found a timezone error and put the overselling bug on hold. A concurrency test brought that bug back. One UX question remains open outside the final selection. [Follow the evidence](../examples/booking.md).

## Credits and license

Chase AI's [Council](https://github.com/chaseai-yt/council) inspired host-aware routing and bounded challenges. [Jev Audit](https://github.com/chaseai-yt/jev-audit) inspired the example-first onboarding and validation notes. This independent project focuses on measuring the value of review stages. No affiliation or endorsement is implied.

[MIT](../LICENSE) · [Contributing](../CONTRIBUTING.md)

Stackview uses reporting ideas from [ccusage](https://github.com/ccusage/ccusage) and [CodexBar](https://github.com/steipete/CodexBar). Provider logos come from [Lobe Icons](https://github.com/lobehub/lobe-icons). The HTML includes license notices for the logos and [CodeBurn](https://github.com/getagentseal/codeburn) plan mappings. Brand marks belong to their respective owners.

Interactive charts use [uPlot 1.6.32](https://github.com/leeoniya/uPlot) under the [MIT license](../skills/review-with-jury/references/uPlot.LICENSE). Both packages include its code, styles and license.
