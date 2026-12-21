# Stackview

[Install the skills](../README.md#install) with Python 3.10 or newer. Review with Jury and Route Work open the same dashboard. Run one of them from the source root.

```sh
python3 skills/review-with-jury/scripts/jury.py dashboard --usage
python3 skills/route-work/scripts/route.py dashboard --usage
```

Add --no-browser to open the private URL in the host's in-app browser. Keep the process running. Use --refresh for public prices and plan samples. Pass a saved review directory after dashboard for stage costs and billing scenarios. The local editor works without a model call.

## Analyst · v0.9.1

[Review recorded work](analyst.md), compare local checkpoints and optionally inspect a selected transcript in your browser.


## Connections

Open **Connections** on the local dashboard. Existing provider records appear as **Default**. Older tasks have no account identifier, so Stackview groups them under Default without changing the original files. Rename Default if you know which account it represents. If your earlier usage mixed logins, the dashboard cannot separate it retroactively.

1. Choose **Add account** under a provider. Give it a short alias and a balancing group. Use different groups for personal and work data. Turn off advice for any account you want to exclude. New accounts start unselected.
2. Finish current work. Sign in through the provider's own tool, verify the login in the environment used for dispatch, then **Select** the matching account and confirm. Selection is shared across local sessions. Keep it fixed through completion, including for private work that has no live status.
3. Use **Edit plans** to configure the selected account. Save any comparison drafts before managing connections. Refresh usage after switching and recheck model access. Other accounts retain their last readings. Expand the lowest recorded window for individual reset times.
4. Use **Overview → By account** for historical activity. Archive unused accounts after selecting another one. Restore them to use their settings again. Provider enablement remains in Settings. A second alias never adds another jury seat.

The Review with Jury and Route Work commands also accept `connections` to print local summaries without starting models or refreshing the meters. Management requires the local default dashboard. An exported page or a custom billing file has no account editor. Close older dashboard processes before switching accounts. A pre-v0.7 editor cannot detect a changed selection.

### How balancing works

Stackview checks enabled, selected, opted-in accounts within the same group. It uses the lowest remaining percentage across saved CLI windows, including model-specific limits. All considered windows need readings no more than an hour old with future, interpretable resets. API-only profiles are excluded. Missing windows and model entitlements can limit comparisons. A percentage describes a share of each provider’s own allowance.

A warning appears at 20% remaining or below, or when the 24-hour trend projects exhaustion before reset. An alternative needs at least 30% remaining, a 20 percentage point advantage and no projected depletion. These are advisory thresholds. Check task suitability, data permissions, access and session continuity before acting. Prices and token totals never determine assignment or quality.

## Separate real work from experiments

The category menu shows the number of runs across all dates. **Real work** opens by default. **Filters** narrows the selected category by skill, project and provider. Account balances include all activity on a subscription, including mock trials and other sessions. Active runs show their own category independently of completed history.

Use `--kind work` (default), `--kind mock`, `--kind benchmark` or `--kind unclassified` on jury init and Route Work. A closed jury import accepts the same flag. Legacy summaries without a category appear under **Unclassified**. To move a run, use **Breakdown → By run**, open its title and change the category. This moves the whole run immediately. Repeat to undo. The local editor saves manual labels under `~/.config/review-with-jury/categories/` by run ID. They take priority over imports and leave receipts intact. Portable reports are read-only.

## Manage providers

Open **Compare plans → What if I change plans?** or **Usage** and select **•••** on a provider. These actions have different scopes.

| Action | Effect | How to reverse it |
| --- | --- | --- |
| Exclude from comparison | Temporarily omit the provider from both comparison totals, charts, workload estimates and draft exports. Its rates stay saved. Other tabs and routing are unaffected. | **Include again** restores the draft. **Reset** or reload restores all providers and discards draft edits. |
| Disable provider | Choose a fixed provider list for Stackview. Analyst includes only enabled providers in new reports. The dashboard reloads and discards unsaved drafts. The provider’s billing profile, readings and history remain on disk. | Open **Settings → Providers** and reselect it or enable automatic detection, then **Apply providers**. |
| Remove billing profile | Confirm deletion of this provider’s saved plan and rates in the current billing file. Its draft resets. The provider remains available, with usage history intact. | Choose a billing mode and save again, or import a previously exported profile. |

Keep at least one provider enabled and one included in a comparison. **Save setup** applies only changed, included profiles. An unconfigured provider starts with an API example. Choose a mode explicitly to save the default. A portable HTML snapshot supports temporary comparisons only. None of these actions change subscriptions, credentials or historical receipts.

## Choose a view

The sliders at top right open Settings. System follows the device appearance. Dark and Light override it. Select Chart style here or beside a chart. Local preferences persist across launches.

| View | Useful for |
| --- | --- |
| Grouped bars | Compare providers side by side within a period or stage |
| Line chart | Follow provider changes across periods. Markers stand alone across gaps |
| Stacked bars | Inspect provider contributions to measured totals |
| Table | Inspect individual values and totals without comparing heights |

Start with the provider gauges. Select one for its limits and reset details. Forecast opens Trends. The alert strip highlights low windows or potential depletion based on recent account activity. Expand the alert strip to see additional warnings. Check the sample period before acting. Expand model verification for preflight details. Mismatches open automatically.

Overview starts with worker time, which adds parallel durations. Select a metric to compare stages within one jury, runs in one time bucket or multiple active periods. A single group gets a provider comparison. Equal values can collapse to one sentence. Disconnected observations fall back to a table when the selected line chart cannot draw a segment. Select any stage or point for receipts. The execution skill filter covers Review with Jury and Route Work. A comparison appears when each has activity. Analyst reads these receipts without adding a third task series. Token and price totals include measured tasks only. Missing measurements are identified below the selected chart. Dates use local dispatch time. Only active periods appear. Click a period or breakdown row for task details. In Run costs, select a stage to filter the receipt list. Compare plans uses saved and draft scenarios on the same workload. Lines across stages or scenarios show ordered comparisons, not elapsed time.

![Worker time by provider across four stages of a fictional accessibility review](images/stages.png)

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

Overview checks local progress every five seconds and completed summaries every 30 seconds while visible. Settings can pause these checks. Provider meters refresh separately on demand. A snapshot created with --out omits activity history unless --include-history is supplied. Keep all rendered snapshots private.

See [provider discovery, approved browser fallback and reset handling](../skills/review-with-jury/references/onboarding.md) and [pricing assumptions](benchmark.md#billing-editor).

## Recover missing measurements

Available in v0.5.1. Set `J` to the reviewer’s `scripts/jury.py` and `RUN` to a trusted, closed review directory. If the review is missing from Overview, index it once with `python3 "$J" dashboard --index "$RUN" --project "$PROJECT"` using a short project label. Preview before applying.

```sh
python3 "$J" dashboard --recover "$RUN"
python3 "$J" dashboard --recover "$RUN" --apply
```

Repeat --recover for multiple directories. Add --price-run "$PRICED_RUN" to fill eligible estimates from a saved run's dated catalog up to 30 days old. Preserve your original run folders. Recovery updates the local activity index only. Re-indexing a run replaces its summary. Apply recovery again if needed.

Recovery reads local files without calling a provider. It checks Codex rollout headers for the dispatch dates and adjacent days. A unique matching file, child path or CLI thread, exact assignment marker and completed turn are required. For Antigravity it checks the saved conversation ID and reconciles generation totals with every receipt. For custom locations specify --codex-log FILE or --agy-db FILE for one run. Unmatched and failed tasks remain unknown. Existing measurements stay in place. Inspect recovered tasks in Overview → Insights. The browser never receives the log paths or prompt text.

## Run costs and comparisons

Open **Run costs** with a saved jury run to see estimates by provider and stage. Without a saved run, **View API equivalent** opens the corresponding metric in Overview for the current activity filters.

In **Compare plans**, **Reset** asks for confirmation before discarding draft rates and estimates. It restores saved profiles and includes all enabled providers. If **Connections** cannot refresh, the last saved accounts stay visible with editing disabled. Use **Retry** or reload after a change in another tab.

For a single stage, **Run costs** shows a total and provider breakdown. With multiple stages, select one to inspect its receipts. The share chart appears only when every receipt is priced and at least two providers have positive costs. **Compare plans** hides the comparison chart until the scenario changes the projected costs.

## Compare plans

Choose **Recovered runs** to inspect all real work in runs with newly recovered prices on selected accounts, across all dates. The recovered subtotal opens just those tasks. The full comparison includes previously priced and unresolved tasks from the same runs. Failed attempts without usage stay unpriced.

Offline recovery also checks Codex tasks with counters but missing model or price evidence. The model must match a completed turn in a unique rollout. Existing counters must agree. For tiered pricing, Stackview uses the largest request input only if each distinct counter increase matches the request usage and the turn reconciles. Otherwise it keeps the conservative total-input bound. A request reaching an unsupported tier stays unpriced.

Compare current monthly fees with the estimated API list price of recorded real work on the selected accounts. Choose the last 30 local calendar days including today, or the previous calendar month. The period uses dispatch time. Mock trials, benchmarks and unclassified runs are excluded. **Refresh history** rereads local activity without launching agents or contacting providers. Portable pages only include history when exported with `--include-history`. When account metadata is absent, the comparison uses Default.

- **Monthly fees** sums saved fixed fees, excluding variable API charges. Changing the dates keeps today’s plan prices.
- **API subtotal** covers priced tasks only. Click a task count to inspect the receipts. A missing price stays unknown. Look for missing counts or an unverified model before attempting [receipt recovery](#recover-missing-measurements).
- **Cost difference** compares the saved setup, including variable charges, with API list pricing. It requires a saved profile and fully priced work for every included provider. It describes only the recorded tasks. Work outside Stackview, taxes, overages and future usage are excluded. A single active day stays a single day.
- **Break-even** shows the additional API list value needed for the saved plan to match API pricing. For mixed billing the threshold is the fee divided by one minus the fraction of list cost paid through the API. With partial pricing, the remaining gap is an upper bound.

Open **What if I change plans?** to try a different workload or billing mode. Start with 1× the selected work or choose an attached run. **Advanced assumptions** accepts temporary provider totals for both sides of the preview. Saving a profile requires confirmation and only updates local settings. No provider subscription changes.

## Forecast to reset

![Synthetic weekly balances with a crosshair and a draggable time window](images/trends.png)

Open **Trends** after collecting usage readings with `python3 "$J" dashboard --usage` and refreshing the dashboard over time. Each provider window uses its own verified reset and uninterrupted history. Each row pairs remaining balance with average burn and a forecast. Choose a lookback period, then click a row or press Enter on it to see the reset time and sample history. Compare average burn in percentage points per hour with the pace available until reset. A dash means the window lacks two comparable readings at least five minutes apart. The estimate extends the observed average from the most recent reading. It requires three readings spanning at least 15 minutes. A change below two points gives low confidence. Flat readings, unknown reset times and readings older than one hour do not yield a depletion prediction. A named time zone requires local time zone data.

The dashboard embeds [uPlot 1.6.32](https://github.com/leeoniya/uPlot) and its MIT license locally. No chart service receives readings. The first allowance with two readings opens automatically.

- **1H, 6H, 24H and 7D** set the average and forecast lookback ending at the latest sample. Drag the navigator edges to zoom or slide its shaded middle to pan. The caption reports usage over the selected measurements for the primary provider. Zoom leaves the forecast lookback alone. **Full history** restores the available range, up to 240 readings in the current uninterrupted window.
- Select another provider to overlay a matching weekly or five-hour allowance. Each uses its own timestamps and reset. The vertical scale adapts to visible percentages. Hover, touch or focus the graph and use arrow keys to inspect samples. The tooltip uses the closest preceding sample at least five minutes earlier for local burn. Points between readings are visual guides. **Raw readings** lists individual timestamps. Both handles support arrows, Home and End.
- **To reset** appears when an estimate is available. Dashed slopes extend the average to depletion or reset. Vertical markers show resets. Forecasts are estimates of account activity, including unrelated work. Use **Refresh usage** in the live dashboard for a fresh sample.

Allowances are shared across account activity. A plan change, unexpected refill, changed reset or reader can restart the sample period. Unused banked resets are excluded. No reset is redeemed automatically.

## Model verification

Use `--probe --verify` with a quality preset or explicit model and effort. Inspect and trust the CLI paths first. Both the jury plan and Route Work preview can check metadata without sending a model prompt. Use the same options at jury initialization or on authorized routed work to capture that dispatch's own evidence. The check does not change your account settings.

| Indicator | What counts as confirmation |
| --- | --- |
| Advertised | The installed CLI lists the model and effort together. An alias, generic switch list or bundled fallback gives partial evidence. |
| Documented | An official model reference lists the effort for the matching model or family. API documentation establishes a model capability only. |
| Entitled | A signed-in account returns the pair. A plan description or signed-in CLI catalog alone gives partial evidence. Even confirmed catalog access can change with quota or policy. |
| Observed | A completed dispatch reports the model and effort directly, including a matched Codex turn. Usage labels, generation records and incomplete receipts give partial evidence. |

Stackview shows ✓ confirmed, ◐ partial, ? unknown and ! mismatch. These are independent checks. One cannot substitute for another. **Overview → Model verification** shows the latest explicit preflight, with Observed pending. Expand a provider for sources and check the timestamp. Recheck after changing accounts, upgrading tools or seeing stale results. **Overview → Breakdown** opens individual tasks. **Run costs** shows evidence for the selected review. Earlier tasks can lack these records. Opening Stackview never runs an inference to complete a check.

Public checks use the [OpenAI model reference](https://developers.openai.com/api/docs/models/), [Claude Code effort table](https://code.claude.com/docs/en/model-config), [Fable plan guide](https://support.claude.com/en/articles/15424964-claude-fable-models-on-your-plan) and [Antigravity model table](https://antigravity.google/docs/models/). Unsupported formats or missing account interfaces can leave gaps. Native or managed routes require their host's own controls. Never infer hidden internal model routing.

The latest local preflight is stored in `~/.config/review-with-jury/verification.json`. Delete that file to forget it. Use `--no-history` or `JURY_NO_HISTORY=1` to skip saving a preview. Portable reports omit the separate preflight. Explicitly exported run or task evidence stays with its report. Keep reports private.
