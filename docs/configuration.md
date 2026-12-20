# Configuration and operation

Run commands from a checkout or use the absolute path to the installed `scripts/jury.py`. Python 3.10+ is the only runtime dependency. The foreman is the session receiving the request. Choose its actual application with `--host codex`, `--host claude` or `--host antigravity`.

## Preview

```sh
python3 skills/review-with-jury/scripts/jury.py plan --host codex --config examples/code.json
python3 skills/review-with-jury/scripts/jury.py plan --host codex --config examples/code.json --probe
```

Check paths before the second command. Plain plan performs local discovery. Probe calls trusted binaries with help flags. Neither submits a task. Inspect `routes_available` and each route's reason. A plan can be printed even when a route is unavailable. Login, native capabilities and tool access require separate verification.

## Settings

Only an explicit `--config FILE` is loaded. Command-line options take precedence. Unknown keys, duplicates and extra providers are rejected. Keep personal choices in a private file such as `jury.local.json`. Do not include credentials. The example uses provider defaults.

```json
{
  "seats": ["claude", "antigravity", "codex"],
  "profile": "general",
  "mode": "verify",
  "minutes": 30,
  "models": {},
  "efforts": {}
}
```

| Option | Example or meaning |
| --- | --- |
| `--seats claude,codex` | Select one to three. A is Claude, B is Antigravity and C is Codex. |
| `--model codex=MODEL_ID` | Substitute an exact installed ID. Repeat per provider or use the models map. |
| `--effort claude=medium` | Use a supported low, medium, high, xhigh or max tier. Omit for defaults. |
| `--profile code` | Choose general, code, product or assessment. |
| `--mode full --minutes 45` | Choose quick, verify or full with a total wall-clock budget. |
| `--native` | Reserve the host's matching seat. The agent performs the native handoff. |
| `--desktop "B=requires a browser"` | Explicitly reserve a manual route for that seat. |
| `--omit "B=no available session"` | Omit a seat with a documented reason. |
| `--rubric FILE` | For init only. Add criteria at the review step. |

Use [a two-seat code review](../examples/code.json) or [a full assessment](../examples/assessment.json) as a starting point. Check the [provider guide](../skills/review-with-jury/references/routing.md) before any dispatch.

## Manual example

This example uses a quick Claude and Codex review. Adapt shell variables and paths as needed. RUN must be a new private folder outside both the source tree and the installed skill. Inspect all paths and the packet before sending. Use the same flags on plan and init.

```sh
J=skills/review-with-jury/scripts/jury.py
RUN="$HOME/.jury/runs/booking-01"
python3 "$J" plan --host codex --mode quick --seats claude,codex
python3 "$J" init "$RUN" --host codex --mode quick --seats claude,codex --probe --rubric examples/booking-rubric.md
python3 "$J" prepare "$RUN" review examples/booking-brief.md
python3 "$J" status "$RUN"
```

**The following dispatch can spend credits.** Run only for an authorized live review.

```sh
python3 "$J" batch "$RUN" review --live
python3 "$J" read "$RUN" review A
python3 "$J" read "$RUN" review C
python3 "$J" close "$RUN" review "Independent reviews complete"
```

For verify and full, begin with walk. At each step prepare once, dispatch once, collect, inspect, then advance or close. Never reissue an uncertain dispatch. Use `--partial` when closing with missing reports. To cancel use close from another terminal, then stop only the run's native or desktop sessions. Keep the local supervisor running until its jobs have exited.

The clock allocates 20/90 of the budget to finishing walk, 45/90 to finishing review, 65/90 to finishing checks and 80/90 to finishing decisions. Quick gives review 80/90. Verify gives checks 80/90. These are cumulative deadlines. The foreman reports by the overall cutoff.

## Score the run

Fill `RUN/private/findings.csv` using [the evidence rules](../skills/review-with-jury/references/evaluation.md). Use neutral IDs such as F01. The [demo ledger](../skills/review-with-jury/references/demo.csv) illustrates the format. If checks are skipped, carry the pool forward. Keep unknowns distinct from refuted claims.

```sh
python3 "$J" score "$RUN"
python3 "$J" score "$RUN" --format markdown
python3 "$J" score "$RUN" --format html --out "$RUN/report.html"
```

Outputs never overwrite an existing file. HTML is self-contained and has no external resources. Review before publishing. The JSON includes claim IDs and dispositions. Never post the private ledger or session metadata.
