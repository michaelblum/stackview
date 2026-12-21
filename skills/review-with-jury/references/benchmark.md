# Entry-point measurements

Run `python3 "$J" benchmark "$RUN"` after close. This local JSON report contains assignment timing, model and effort requests, observed labels, sources, changes and stage completion. Timing starts at packet issue, ends at receipt, and includes launch or collection delay. Run wall time spans init's original clock through close, rounded to seconds. Parallel durations overlap. Never infer the work of internal agents or ask reviewers to identify themselves.

Optional flags read only files you deliberately select. Use trusted snapshots, outside the review, with no active writers. A failed optional reader leaves a warning. Explicit Codex CLI log checks withhold unverified counts. Never retry a paid call for telemetry.

- `--codex-log ROLLOUT.jsonl` reads a completed Codex CLI or native child rollout. Match the bound exec thread ID or native child path and an exact assignment marker in tool output. Use a fresh session for each run.
- `--agy-db CONVERSATION.db` reads a matching checkpointed Antigravity database. Session labels are hints only, never attributed to dispatches. Skip this optional input if the CLI no longer uses that storage layout.
- Repeat `--supplement FILE` for trusted local converters. Provide a JSON object with version 1, source slug, as_of date and records list. Each record needs digest from the matching accepted status task and scope "turn". Only supply measurements tied to that exact turn. Benchmark reads model labels only. Accounting also understands estimated_usd and usage with input_tokens, output_tokens, cached_input_tokens and cache_write_tokens. The default freshness window for supplements is 30 days, adjustable with --max-age. Protect the private inputs, review exported model labels before sharing.

Direct means the CLI or matching turn context reported a label. A single usage label or supplemental source is indirect. Missing fields stay unknown. If a provider changes its format, use an updated converter, rerun benchmark against saved receipts, and test on a synthetic record. Do not install remote code, substitute a reviewer, or weaken permission checks to recover metrics.

## Discovery

Use `discover` to see local paths. After trusting them, `discover --probe --docs` queries CLI help, current model catalogs where supported and fixed public provider references. No prompt is sent. Catalog commands may contact providers. The reference check looks for known switches and reports coverage. It does not execute web content. Prefer provider defaults when support is uncertain. With a terminal, add `--choose panel.local.json` to select seats, mode, profile, budget, model and effort. Pass the saved JSON to plan and init with --config. The host and native route are chosen separately. A native model and effort must be available from the host’s own selector. For offline setup use plain plan with an existing config.

## Billing editor

Use `rates --usage` or **Refresh usage** for a read-only account snapshot. Current account windows are separate from historical run costs. Use `rates RUN --agy-db FILE --codex-log FILE` for turn comparisons. Antigravity accounting can reconcile a matching single-model Helium or Gemini 4 Neon conversation against every receipt before estimating text API prices. Thinking is included in output. Cache reads are additional to new input. Keep exports private.

Run `python3 "$J" rates --refresh` to edit the private plan configuration. Optionally add a saved RUN and `--codex-log FILE` for receipt pricing. Omit --refresh to stay offline. The loopback editor saves only after confirmation. Stop it with Ctrl+C. Use --billing FILE for an alternate profile or --out FILE for a portable private HTML comparison with a billing.json download. Import supports per-provider CodeBurn plans and the skill’s billing profiles.

See [Manage providers](onboarding.md#manage-providers) for temporary exclusions, disabling a provider and removing its saved rates. Save merges edited, included profiles only. A removed profile stays unset until configured again.

Compare fixed fees and API shares with the same workload. Start with the active accounts’ indexed real work. The preview defaults to 1× that workload per month. Mixed mode starts at 50% API share unless configured. Inspect missing prices before drawing conclusions. The editable list-price percentage models discounts. Optional weekly API-equivalent capacity is a personal or community estimate. Treat a 10× scenario as a hypothesis. Receipt coverage, samples and price dates matter. Leave unpriced providers unknown unless the user supplies an assumption. Never use these settings to change provider logins or select jurors.

## Optional accounting

Use `python3 "$J" accounting "$RUN"` separately. Add `--codex-log ROLLOUT.jsonl` for completed turn deltas or `--prices api.json --as-of YYYY-MM-DD` for an explicitly dated local copy of [models.dev](https://models.dev/api.json). Use this for text assignments only. Unsupported tiers, stale rates or unknown counter scope leave prices empty. Cache and reasoning counters may overlap totals. Never sum resumed dollar fields of unknown scope. Equivalent API prices do not establish charges. Only time and rounds govern review. Accounting never influences grading or dispatch.

For Codex CLI 0.179.0, accounting converts cumulative receipts to per-turn differences. Raw status readings still overlap. A missing baseline, reset or changing counter fields can leave a turn unknown. For other CLI versions provide a matching rollout to verify resumed counts. Compare the final sample from each completed turn against the receipt. Use the accounting output once. Never subtract the deltas again or add cache reads to Codex input.

## Live account snapshots

The host takes readings before dispatch and after the last response. For live reviews add --capture-usage at init. The matching close collects end readings. Use `usage RUN` to compare. The host can supplement unavailable readings from authorized usage panels. Account windows can include unrelated work, delayed refreshes and host activity. Do not add overlapping windows. A percentage change is in points, never a dollar charge. Keep screenshots, IDs and account details private.

- Google [agy usage --json](https://antigravity.google/docs/cli/commands/usage/) reports model-group windows. API credentials may need Google AI Studio instead.
- Claude Code [/usage](https://code.claude.com/docs/en/commands) shows session, weekly and model-specific limits. The optional automated reader uses an already trusted Claude scratch workspace on macOS and only confirms the built-in command when advertised. Elsewhere use the host UI or an existing [status line](https://code.claude.com/docs/en/statusline) with current rate limits.
- Codex uses the local app-server account/rateLimits/read method. /status or an authorized usage dashboard is a fallback. Confirm the correct account and authentication mode separately, especially with API billing.

For a large live review add --refresh to init. Check credible current plan information and independent measurements for the actual tier. If a source is absent, disputed or stale, compare against another published measurement when available. Do not invent a conversion. The local reader checks provider page availability and collects models.dev rates and matching Wokey samples. Before dispatch, a comparable prior review can inform a rough scenario. State differences and missing coverage. Recompute after close with the current run's receipts.

Optional private profile at ~/.config/review-with-jury/billing.json or --billing PATH. Use provider keys codex, claude and antigravity, with type subscription, api or mixed, an optional plan label and monthly_usd for subscription or mixed. Optional reference pro-200 or max-5x maps to the corresponding Wokey cohort. No credentials. API-only usage uses measured units and prices. A mixed plan needs billing evidence to split spend. Account meters and plan inputs never change a provider login.

## External account reader

If a native reader returns no windows, the host can use a trusted [CodexBar CLI](https://github.com/steipete/CodexBar) installed at `~/.config/review-with-jury/tools/codexbar/codexbar` (codexbar.exe on Windows). Keep the release bundle together or link a verified installation there. This optional location opts in to execution. No automatic downloads. The helper requests CLI sources only, discards identity fields, rejects multiple accounts and ignores readings older than five minutes. Window positions are provider-specific. Check the selected account separately. Compare the same reader and reset window across both readings.

Report recorded task duration and receipt counters with their scope, account observations separately, and estimated prices with source date, coverage and assumptions. A partial estimate covers only priced tasks. A community plan sample describes other accounts. Use an invoice for actual charges. No account or plan estimate affects scoring.
