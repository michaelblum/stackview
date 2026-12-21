# First use and account changes

Set J to the absolute scripts/jury.py in review-with-jury. On first use or when the environment changes, guide the user through the gaps. Reuse saved choices on later runs.

1. As installer, onboarding agent or active host, run `python3 "$J" setup` in the actual host environment. Discover codex, agy and claude on PATH. Check native capabilities and connected MCP tools separately. A command on PATH is a candidate. Inspect trusted paths and use `discover --probe` for CLI compatibility. Confirm access with read-only status or usage data. Never start a model just to discover it.
2. Automatic detection is the default. No checklist is needed. Keep an existing fixed selection unless asked to change it. For an additional verified native or MCP route use `python3 "$J" setup --auto --host-tool codex` with the appropriate provider, repeating --host-tool for the complete set of verified host routes. Recheck access when hosts change. Registering a route makes it visible. Use the actual native or handoff transport for dispatch. A fixed subset is optional through Settings or `setup --providers codex,claude --save`. Use --auto to return to discovery. If nothing is detected, check the host PATH, installed apps and native tools before asking about missing access. Do not silently add billable work. A single saved seat defaults to quick review.
3. Run `python3 "$J" setup --usage` to read selected accounts without dispatching a model. Use `python3 "$J" rates --usage` to inspect and save billing details under Compare plans. Verify subscription versus API, tier, currency and actual monthly price with the user as needed. Never request API keys, login codes or cookies. Keep unknown values unset. A subscription meter may belong to a different identity than the CLI's API credentials.
4. For gaps, check available read-only host tools, MCP and the actual CLI help. Try Codex /status or its usage page, Claude Code /usage or its usage page, and Antigravity agy usage --json or interactive /usage. Follow the approved browser fallback below before opening a private web dashboard. If blocked, ask the user to sign in privately to the specific account and resume. If necessary ask only for the missing window, remaining percentage or reset with timezone. Some full windows have no published reset. Leave those unknown.
5. For a verified gap use the exact label and source, e.g. `python3 "$J" setup --providers claude --window "Current session" --remaining 84 --reset "$RESET" --source dashboard` where RESET is the observed future ISO timestamp including offset. Use --source user for user readings. Omit missing fields. This fills gaps for up to 15 minutes without overriding published values. Keep each plan, model group and time window independent. Never copy another reset or infer one from a plan label.

## Approved browser fallback

Use this during setup and at relevant review boundaries if readings are absent, stale, contradictory or less detailed than the provider's account page.

- First try current CLI help, documented status and usage commands, available read-only MCP tools and receipts. Check official public documentation and rate schedules for plan terms and prices. Public prices cannot establish an individual balance.
- Identify the providers and missing fields. Obtain the user's approval for a read-only dashboard check and any delegated browser worker unless already covered by their authorization. Name the pages, purpose and scope. No approval means leave gaps visible. Never infer permission from a signed-in tab.
- Use a fast, capable browser pilot with access to the authorized browser, suitable for dynamic content, account selection and timezone interpretation. Prefer a lightweight worker when it can reliably do the job. If delegation is unavailable, the host can pilot the browser within the approved scope. Let the user handle sign-in, MFA and account selection privately when needed. Never collect cookies, credentials, codes, storage contents or authentication headers.
- Inspect only official account usage and billing views. Start with Codex Usage settings, Claude Settings → Usage including Limit resets, or the Google account's Antigravity quota view when available. Read visible labels and values using accessibility or DOM tools. Expand details only as necessary. Check the intended plan and workspace without retaining identifiers. Avoid unrelated pages, messages, checkout, reset redemption and settings changes.
- Return only relevant structured observations such as provider, tier, allowance or model group, used versus remaining, units, reset with timezone, banked count, scope and expiry, visible credits, source and check time. Distinguish overage credits from subscription balances. Verify unexpected readings against the labeled window and account. Flag unresolved conflicts and withhold affected estimates. Use step 5 or --banked below for supported gaps. Report other observations separately. Never store raw pages or screenshots in a skill or shared project. Browser observations do not authorize unattended access later.

## Trend data

Refresh usage, setup --usage and tracked run boundaries sample account balances. Trends compares observed percentage points per hour across like windows. Select a lookback and inspect the actual interval. Samples are irregular and may include simultaneous work, reporting lag or rounding. Missing reset markers, reader or reset changes, refills and manual readings break comparisons. A flat reading can hide small changes. Provider account checks run on demand. Plan rates and token prices are separate from balances.

Private files under ~/.config/review-with-jury include providers.json, billing.json, observations.json and balances.json (up to 240 comparable readings per window). Use **Connections** to add an alias, assign a group and select the matching account after checking the provider login. Existing records belong to Default. Additional profiles live in private connections.json. Archive and restore inactive accounts without clearing history. Reserve `setup --clear-history` for intentionally clearing the selected accounts’ trends and observations. Keep older dashboard versions closed. Standalone HTML exports include personal readings and plans. Keep them private.

## Resets and plan changes

Use the host's in-app browser for the dashboard when available. Run rates --usage --no-browser and open the printed loopback URL privately there. Keep the process running. Never publish the editor URL.

In a provider's options choose **Resets & plan**. Distinguish scheduled renewals, observed increases in balance, and one-time benefits. Inspect [Codex resets](https://help.openai.com/en/articles/20001498-how-resets-work-in-codex), [Claude limit resets](https://support.claude.com/en/articles/17007452-what-is-a-limit-reset) and [Antigravity plans](https://antigravity.google/docs/plans) for current rules. Overage credits are separate. Never redeem anything during inspection.

Codex reads the reported available count independently of the potentially partial expiry list. A missing count is unknown. For other gaps inspect the signed-in dashboard's Limit resets section, particularly Claude. Record a verified count and scope through the menu or use, for example, `python3 "$J" setup --providers claude --banked 1 --scope Fable --expires "$EXPIRY"`. Supply an observed ISO timestamp with timezone or omit --expires. For mixed grants use the total, Unspecified and the earliest expiry. A dashboard observation is dated and can go stale. Recheck before major work and after grant use. It persists locally until superseded, cleared, marked changed or expired. Use --clear-observations to forget it.

A change in the reported tier, saved plan or a manually marked plan change starts fresh provider trends. Save current prices under Compare plans after an upgrade. Draft comparisons have no effect. Generic tier names can mask upgrades. If the provider silently refills a meter between samples and usage catches up, only a manual mark may reveal the interruption. Use Mark a change for each affected window. A lower bank count can reflect expiry or redemption and starts a conservative new baseline. A grant alone does not refill a window. Recent changes keeps up to 24 observations per stack. A new baseline replaces the prior chart segment. Private run receipts keep their original measurements.

## Manage providers

Open **Compare plans → What if I change plans?** or **Usage** and select **•••** on a provider. These actions have different scopes.

| Action | Effect | How to reverse it |
| --- | --- | --- |
| Exclude from comparison | Temporarily omit the provider from both comparison totals, charts, workload estimates and draft exports. Its rates stay saved. Other tabs and routing are unaffected. | **Include again** restores the draft. **Reset** or reload restores all providers and discards draft edits. |
| Disable provider | Choose a fixed provider list for Stackview. Analyst includes only enabled providers in new reports. The dashboard reloads and discards unsaved drafts. The provider’s billing profile, readings and history remain on disk. | Open **Settings → Providers** and reselect it or enable automatic detection, then **Apply providers**. |
| Remove billing profile | Confirm deletion of this provider’s saved plan and rates in the current billing file. Its draft resets. The provider remains available, with usage history intact. | Choose a billing mode and save again, or import a previously exported profile. |

Keep at least one provider enabled and one included in a comparison. **Save setup** applies only changed, included profiles. An unconfigured provider starts with an API example. Choose a mode explicitly to save the default. A portable HTML snapshot supports temporary comparisons only. None of these actions change subscriptions, credentials or historical receipts.

## Stackview shared dashboard

Open with `python3 "$J" dashboard --usage --no-browser` and show the printed local URL in the in-app browser. Route Work exposes the same dashboard with `python3 "$R" dashboard --usage --no-browser`. Add --refresh for public prices and plan samples. Pass one closed jury run for the Run costs and Compare plans tabs. Overview shows indexed tasks from Review with Jury and Route Work. Analyst reads the work receipts for enabled providers. Select any total to chart it, choose a breakdown and click a row for individual tasks. Dates use local dispatch time. Bars show active periods. Worker seconds add parallel durations. API equivalents cover priced tasks only and exclude monthly fees.

The saved roster takes priority. New environments detect local CLIs and host-registered tools. The Settings drawer offers system, light and dark appearance, activity refresh, a route rescan and optional manual selection. Use observed tiers as hints and confirm actual prices before saving. While visible, Overview checks active stages every five seconds and completed tasks every 30 seconds. Returning to the tab checks progress immediately. Settings can pause polling. Local polling never dispatches a model or queries a provider. The coordinating host opens or reuses the in-app tab for live work and can refresh usage at completion. Browser opening depends on host capabilities. A bare CLI dispatch does not open a browser.

The active area shows all concurrent runs independently of history filters. The private active/ folder holds brief progress summaries with labels, provider states and timing. Closing removes them. Interrupted runs drop out of view at the deadline but can leave a file you can remove. No prompts, session handles or answers are copied. Use --no-history to omit progress and task summaries. Provider readings update at opening with --usage, on manual refresh and at explicitly tracked run boundaries.

The category menu shows the number of runs across all dates. **Real work** opens by default. **Filters** narrows the selected category by skill, project and provider. Account balances include all activity on a subscription, including mock trials and other sessions. Active runs show their own category independently of completed history.

Use `--kind work` (default), `--kind mock`, `--kind benchmark` or `--kind unclassified` on jury init and Route Work. A closed jury import accepts the same flag. Legacy summaries without a category appear under **Unclassified**. To move a run, use **Breakdown → By run**, open its title and change the category. This moves the whole run immediately. Repeat to undo. The local editor saves manual labels under `~/.config/review-with-jury/categories/` by run ID. They take priority over imports and leave receipts intact. Portable reports are read-only.

On jury init or route dispatch, use --project and --title for recognizable short labels. The defaults are the current folder name and a generic title. Closing a jury or finishing a live routed batch writes a private task summary under ~/.config/review-with-jury/activity. Each assignment is a task, including failed attempts. Only identifiable per-turn counters contribute. Direct host edits and earlier routed work without receipts are outside this history.

Use --no-history when starting sensitive work or JURY_NO_HISTORY=1 for the entire process. Labels, timing, status and aggregate measurement fields are stored locally. Leave sensitive details out of labels. Remove an individual summary file to forget that run. To import or relabel a closed jury, run `python3 "$J" dashboard --index "$RUN" --project "$PROJECT" --title "$TITLE"`. Reimport replaces the summary. Supply matching --codex-log and --agy-db again when you need those counters. HTML exports omit indexed activity unless --include-history is explicit. Even a single-run export can contain personal account data.

### Charts and insights

Select a chart style on Overview, Run costs or in Settings. Grouped bars are the default. Lines connect adjacent observed periods, stacked bars compare composition and Table shows per-provider values. The selection also applies to Compare plans. Local changes persist in dashboard.json and portable snapshots keep changes in memory.

Open Insights on Overview after filtering. Expand a heading for the reasoning and inspect the linked tasks. Suggestions use local measurements. Check incomplete pricing and scope before inferring speed, quality or savings. No model session starts when viewing insights.

## Recover missing measurements

Available in v0.5.1. Set `J` to the reviewer’s `scripts/jury.py` and `RUN` to a trusted, closed review directory. If the review is missing from Overview, index it once with `python3 "$J" dashboard --index "$RUN" --project "$PROJECT"` using a short project label. Preview before applying.

```sh
python3 "$J" dashboard --recover "$RUN"
python3 "$J" dashboard --recover "$RUN" --apply
```

Repeat --recover for multiple directories. Add --price-run "$PRICED_RUN" to fill eligible estimates from a saved run's dated catalog up to 30 days old. Preserve your original run folders. Recovery updates the local activity index only. Re-indexing a run replaces its summary. Apply recovery again if needed.

Recovery reads local files without calling a provider. It checks Codex rollout headers for the dispatch dates and adjacent days. A unique matching file, child path or CLI thread, exact assignment marker and completed turn are required. For Antigravity it checks the saved conversation ID and reconciles generation totals with every receipt. For custom locations specify --codex-log FILE or --agy-db FILE for one run. Unmatched and failed tasks remain unknown. Existing measurements stay in place. Inspect recovered tasks in Overview → Insights. The browser never receives the log paths or prompt text.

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
