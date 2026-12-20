# Stackview

[Install the skills](../README.md#install) with Python 3.10 or newer. Both entry points open the same dashboard. Run one of them from the source root.

```sh
python3 skills/review-with-jury/scripts/jury.py dashboard --usage
python3 skills/route-work/scripts/route.py dashboard --usage
```

Add --no-browser to open the private URL in the host's in-app browser. Keep the process running. Use --refresh for public prices and plan samples. Pass a saved review directory after dashboard for stage costs and billing scenarios. The local editor works without a model call.

## Choose a view

The sliders at top right open Settings. System follows the device appearance. Dark and Light override it. Select Chart style here or beside a chart. Local preferences persist across launches.

| View | Useful for |
| --- | --- |
| Grouped bars | Compare providers side by side within a period or stage |
| Line chart | Follow provider changes across periods. Markers stand alone across gaps |
| Stacked bars | Inspect provider contributions to measured totals |
| Table | Inspect individual values and totals without comparing heights |

On Overview select a metric to redraw the chart and skill comparison. Dates use local dispatch time. Only active periods appear. Click a period or breakdown row for task details. In Run costs, select a stage to filter the receipt list. Compare plans uses saved and draft scenarios on the same workload. Lines across stages or scenarios show ordered comparisons, not elapsed time.

## Interpret insights

Expand an insight for a suggested check. Select its evidence link to see the underlying tasks. The rules run locally on the filtered rows.

- Missing returns merit a status check before retrying. A task may already have consumed usage.
- Pricing coverage counts tasks with a usable estimate. A partial total cannot establish the cheapest provider. Dashes indicate missing values. An asterisk marks partial coverage.
- A project lead uses the selected metric and requires a unique leader among at least two measured projects.
- A stage accounting for at least 40% of returned jury worker time can suggest repeated work. This check needs at least six timed returns across multiple stages.
- A long task is flagged at twice the median or more across at least four timed returns. Parallel durations add together. Different task scope, quality or tooling can explain the difference.

## History and privacy

Closing a jury or finishing a routed CLI batch writes summaries to ~/.config/review-with-jury/activity. Use --project and --title for generic labels. Pass --no-history at jury initialization or routed dispatch to skip indexing. JURY_NO_HISTORY=1 disables writes for that process. Direct host edits are outside the index. Reimporting a closed review replaces that run's summary.

```sh
python3 skills/review-with-jury/scripts/jury.py dashboard --index "$RUN" --project Demo --title "Release review"
```

The activity refresh switch reads local files every 30 seconds while Overview is visible. Provider meters refresh separately on demand. A snapshot created with --out omits activity history unless --include-history is supplied. Keep all rendered snapshots private.

See [provider discovery, approved browser fallback and reset handling](../skills/review-with-jury/references/onboarding.md) and [pricing assumptions](benchmark.md#billing-editor).
