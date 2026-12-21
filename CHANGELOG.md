# Release notes

## v0.9.1 · 2026-12-21

- Clarify which skills run tasks and how Analyst uses their receipts. Update provider controls, the activity filter, CLI help and setup guides.

## v0.9.0 · 2026-12-21

- Add Stackview Analyst, an optional third skill, and a live local dashboard tab for receipt coverage, stage time and checkpoints.
- Inspect selected transcript events inside the browser. Prepare an optional aggregate brief for a user-approved model review.

## v0.8.2 · 2026-12-21

**Recover missing prices from saved runs without starting a model session.** Open Compare plans and select **Recovered runs** to see the original work, the recovered subtotal and any remaining gaps.

- Match Codex turns even when a receipt already has token totals. Require matching counts and a unique completed assignment.
- Check individual request sizes against pricing tiers when every counter increase reconciles. Keep ambiguous costs unknown.
- Preserve existing measurements and separate failed attempts from missing price evidence.

## v0.8.1 · 2026-12-21

**Compare plans** now starts with your saved fees and recorded work. Choose the last 30 days or the previous calendar month. Click a provider’s task count to inspect the receipts behind the estimate.

- See how much more API usage would bring each subscription to break-even.
- Check which tasks lack prices. Stackview shows the priced subtotal and withholds the overall savings estimate when coverage is incomplete.
- Try a different plan, API rate or workload under **What if I change plans?** The preview starts with one copy of your selected work. Temporary cost overrides stay in the preview.
- Keep mock trials, benchmarks, unclassified tasks and other accounts out of the comparison.

## v0.8.0 · 2026-12-20

**Explore your usage over time.** Drag the range handles in Trends, pan across readings and compare providers with matching allowance windows. Hover or use the arrow keys to inspect a sample. **To reset** shows estimates as dashed lines and marks each provider’s reset separately.

- Bundle uPlot locally so charts work offline, including in exported HTML.
- Simplify single-stage runs and unchanged plan comparisons. Use the same receipts for cost totals and chart labels. Hide the cost-share ring when prices are incomplete.
- Require both skills to inspect rendered UI work and report any gaps in visual verification.
- Shorten the README and add installation and review guides with dashboard screenshots.

## v0.7.1 · 2026-12-20

- Fix low-contrast hover states in Trends, Compare plans and Run costs. Inset dropdown chevrons and improve chart colors, keyboard focus and dialog contrast in both themes.
- Group balance, burn rate and forecast by allowance. Expand a row to see its reset time and sample history.
- Simplify usage warnings and empty Run costs views. Keep navigation visible on narrow screens.
- Keep saved connections visible during refresh failures, with a retry action. Ask before resetting comparison drafts.
- Support priced runs that omit Antigravity. Add regression tests for theme contrast and trend disclosures.

## v0.7.0 · 2026-12-20

- Add Connections to both skills and the local dashboard. Each provider can have multiple aliases with one selected for work.
- Keep plan settings, CLI trends, supplementary readings and verification evidence separate. Group historical activity by account.
- Offer optional balancing suggestions based on fresh saved readings and projected exhaustion. No automatic rerouting or authentication changes.
- Guard against stale dashboard writes, switches during visible runs and mixing accounts in usage deltas.
- Track proposed milestones in [ROADMAP.md](ROADMAP.md).

## v0.6.1 · 2026-12-20

- Open the provider menu in Compare plans or Usage to exclude a provider temporarily, disable it for both skills or remove its local billing profile.
- Confirm persistent changes before applying them. Billing profile removal preserves provider access and usage history.
- Save only edited profiles in the comparison. Excluded profiles retain their saved settings. Clearing a local price no longer resets a usage trend.

## v0.6.0 · 2026-12-20

- Follow active reviews and routed assignments across sessions. The host can open or reuse an in-app tab. Overview polls local progress every five seconds while visible.
- Check remaining allowances, resets and potential depletion first. Expand model verification for evidence. Conflicts open automatically.
- Compare stages within a review, runs within one time period or activity over time. Tied values get a concise summary. Partial totals identify gaps by provider.
- Keep real work, mock trials and benchmarks separate with `--kind`. Previous entries without a label appear under Unclassified. Change the category in the local editor without rewriting receipts.
- Upgrade both skill folders together if you use Route Work. Restart the dashboard to load the new view.

## v0.5.3 · 2026-12-20

- Stackview is now the repository name and shared dashboard for Review with Jury and Route Work. Existing skill folder names stay the same.
- Both skills can check model and effort evidence with --probe --verify. Inspect Advertised, Documented and Entitled before dispatch. Observed requires a completed receipt.
- Expand the new dashboard indicators for source details, partial evidence and mismatches. Personal verification snapshots remain local.

## v0.5.2 · 2026-12-20

- Both skills share optional Economy, Balanced and Maximum quality presets. Trusted probes consult current CLI catalogs and help to select an entry model and effort.
- Plans show the selection source. Pin individual settings to override a preset. Antigravity model variants carry their own effort level.
- Existing runs without a preset keep their previous behavior. No provider settings or personal preferences are installed.

## v0.5.1 · 2026-12-20

- Preview and apply offline receipt recovery for indexed reviews. Inspect recovered tasks in Overview → Insights. Existing measurements and original run files stay intact.
- Match native Codex rollouts by child identity and assignment markers. Reconcile Gemini 4 Neon generations and older cache counters alongside Helium.
- Forecast each quota window independently in Trends. Expand a forecast to compare recent usage with the pace available until reset.
- Both ZIPs include the updated dashboard. Upgrade the skill folders together if you use Route Work.

## v0.5.0 · 2026-12-20

- Stackview brings review and routed activity into a shared local dashboard. Compare tasks, worker time, tokens and priced API equivalents. Explore filtered insights and inspect the supporting records.
- Grouped bars are the default. Switch to a line chart, stacked bars or a table. Settings also control appearance, local refresh and provider discovery.
- Route Work is an optional companion for scoped work across eligible providers. Install both sibling directories together.
- Automatic discovery checks installed commands and host-registered routes. A browser pilot can check account details with user approval. Independent quota windows, banked benefits and observed plan changes are handled separately.
- Privacy change. Completed runs can now write a local activity summary with project and task labels. See [history controls](docs/stackview.md#history-and-privacy) before using sensitive labels.
- Upgrade by preserving both previous skill folders outside the host discovery path. Existing billing profiles remain in place. The older rates command is still supported.

## v0.4.0

Added local billing profiles, plan comparisons, API-equivalent scenarios and portable reports.

## v0.3 series

Introduced host-managed handoffs, capability refresh, usage tracking, optional CodexBar support and cumulative Codex counter reconciliation.
