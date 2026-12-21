# Measuring a jury without another model call

From the repository root, with RUN pointing at your own private run, execute the following commands.

```sh
J=skills/review-with-jury/scripts/jury.py
python3 "$J" benchmark "$RUN"
python3 "$J" accounting "$RUN" --prices /path/to/api.json --as-of YYYY-MM-DD --out "$RUN/private/accounting.json"
```

Replace the date with the verified snapshot date. A new output file is required. Standard Python is sufficient. The foreman can use the same command with the installed script. See [local inputs and accounting](../skills/review-with-jury/references/benchmark.md).

## Billing editor

```sh
python3 "$J" rates
python3 "$J" rates --refresh
python3 "$J" rates "$RUN" --codex-log "$ROLLOUT" --refresh
python3 "$J" rates "$RUN" --out "$RUN/private/comparison.html"
```

The first command starts the editor offline. The second fetches public data. For the last two commands set RUN to your private run directory and ROLLOUT to the matching completed Codex JSONL file when available. Use a new filename for each portable export. The editor works without a run. Choose **Plan**, **API** or **Mixed** independently for each provider. Select a plan, change its fee, and open **Adjust rates** to override a weekly sample or enter a hypothetical list-price value per run. For API and mixed billing, 80% of list models a 20% discount. A mixed scenario starts at a 50% API share unless configured. Specify your own share before saving. **Try all API** changes the draft. **Reset** returns to the saved setup and clears workload overrides.

The workload starts at 100 identical runs per month as an editable example. Projected monthly spend equals the applicable fixed fees plus the number of runs times the API value per run, API share and price factor. It excludes overages, taxes and ancillary services. Missing or partial receipts require a manual value to price the entire provider. Estimates of weekly API-equivalent capacity do not pay the bill or change the rate. They flag workloads above an estimated allowance. The editor converts weeks to months using 52/12. See below for the separate full-utilization scenario in accounting.

[Provider options](stackview.md#manage-providers) let you exclude a provider for this tab, disable its route for both skills or remove its saved rates. **Try all API** and draft exports include only providers in this comparison. **Save setup** merges edited, included profiles into `~/.config/review-with-jury/billing.json`. Pass `--billing FILE` to work with an alternate file. Workload and per-run assumptions are temporary. A standalone HTML copy includes your plan settings and aggregate cost estimates. It downloads a JSON file instead of modifying the computer. To use an exported profile, import it into the local editor or pass `--billing FILE` to init or accounting. Treat exports as private. Stop the local editor with Ctrl+C. No provider settings are modified.

**Import** reads either billing.json or supported per-provider entries in a CodeBurn config.json locally. Only mapped preset IDs and monthly USD fees are imported. Unmatched providers retain their draft settings. The app does not read unrelated provider histories or require CodeBurn. Preset identifiers and Claude/Google US fees are adapted from [CodeBurn's MIT-licensed plan table](https://github.com/getagentseal/codeburn/blob/0609682cb9bf25e893a1bd54d09bce682b8af29e/src/plans.ts). Check [OpenAI tiers](https://help.openai.com/en/articles/9793128-about-chatgpt-pro-tiers), [Claude plans](https://claude.com/pricing) and [Google AI plans](https://one.google.com/about/google-ai-plans/) for current offers. Preset fees are editable snapshots, not live quotes.

`--refresh` fetches public model rates and available plan samples using fixed public URLs, without sending private receipts or profiles. Without it, only local data is used. Plan capacity uses dated [Codex](https://wokey.ai/codex-usage-limits) and [Claude](https://wokey.ai/claude-pro-vs-max) measurements where supported. For Pro 100 the optional 10× Plus button multiplies a Plus sample as a hypothetical assumption. It does not establish an official multiplier. Missing or expired samples stay unknown. Sample sizes and middle-half ranges are available in the sources panel.

New optional profile keys are `weekly_usd` (positive personal capacity estimate), `api_rate_pct` (percentage of API list rates) and `api_share_pct` (0 to 100 for mixed usage). A personal capacity overrides a community estimate. Reported list estimates remain unchanged. Accounting shows the configured API portion in `scenario_api_usd` for priced assignments only.

## Usage and run charts

```sh
python3 "$J" rates "$RUN" --usage --agy-db "$CONVERSATION" --codex-log "$ROLLOUT"
```

Use a trusted, closed run. Each log argument is optional. Set CONVERSATION to the matching Antigravity CLI conversation database and ROLLOUT to the completed Codex JSONL. Usage shows the latest account-wide remaining percentages and local reset times. The editor reads provider meters only on explicit refresh or with --usage. Missing windows stay unavailable. A portable export with --usage includes a private snapshot without a live refresh button.

Run costs charts show saved workload, separate from current quota or comparison overrides. Select a stage bar for the token and price breakdown. [Priors](https://mypriors.com/subsidies) provides independent subscription comparisons. No account data goes to Priors.

The local Antigravity reader follows the generation counter layouts in [CodeBurn](https://github.com/getagentseal/codeburn/blob/main/src/providers/antigravity.ts) and [CodexBar](https://github.com/steipete/CodexBar/blob/main/Sources/CodexBarCore/Providers/Antigravity/AntigravityProtoReader.swift). A single Helium or Gemini 4 Neon label, matching conversation ID, consistent output split, contiguous generation records and matching cumulative receipts at every stage are required. Neon uses the exact gemini-4-neon catalog entry. The text-only estimate maps gemini-4-helium to the [Gemini Helium API](https://ai.google.dev/gemini-api/docs/pricing#gemini-helium). Count new input, cache reads and total output once. Verify the mapping and rate snapshot before comparing providers. This estimates list value, never the subscription cost or remaining capacity.

## Resumed Codex sessions

Recalculate an existing private run offline. The first command needs only the saved run. The other two read a completed local rollout you select. Keep outputs private.

```sh
python3 "$J" accounting "$RUN"
python3 "$J" accounting "$RUN" --codex-log "$ROLLOUT"
python3 "$J" benchmark "$RUN" --codex-log "$ROLLOUT"
```

Codex CLI 0.179.0 reports cumulative token counts on resume. A fresh thread starts at zero. If successive input readings are 30, 70 and 90, the assignments used 30, 40 and 20. Sum the corrected accounting rows once. Raw status receipts preserve the original readings. The same subtraction applies independently to output, cache and reasoning counters. Cache reads are included in input and reasoning is included in output.

The Codex CLI accounting field `counter_source` identifies the first reading (`cli-first-turn`), a difference between adjacent receipts (`cli-receipt-delta`) or verified local evidence (`cli-log-delta`). Without a log, a missing baseline, changing field set or decreasing counter prevents a reliable difference. The affected turn stays unknown. Other CLI versions need a matching log for resumed counters because increasing values alone cannot establish cumulative scope.

With a log, the reader matches the bound exec thread ID, an assignment marker in tool output and a completed turn. It uses the final cumulative sample for each completed turn. CLI receipt fields must agree with that sample or the derived turn values. An unmatched or conflicting log withholds the affected CLI counts. A matching turn context also supplies model and effort for the benchmark. Pricing still requires reliable model evidence and dated rates. Raw logs, session identifiers and prompts stay local.

## Free sources and integration boundaries

| Project | What the skill uses | What to verify |
| --- | --- | --- |
| [models.dev](https://github.com/anomalyco/models.dev) | Pass a local copy of [api.json](https://models.dev/api.json) to the built-in price reader. The accounting command works offline. Live initialization can fetch rates with --refresh. | Verify the model key, current rates, units and effective date. Unsupported tiers stay unpriced. |
| [Antigravity Usage](https://github.com/Sethu-madhav/antigravity-usage) | Its [parser](https://github.com/Sethu-madhav/antigravity-usage/blob/master/agy_usage/parser.py) documents the generation field layout. Our independent optional reader uses actual blob length, including zero-size metadata counters. | Session labels are context only. A default, enum, quota or session summary cannot prove which model handled a dispatch. |
| [ccusage](https://github.com/ccusage/ccusage) | Optional independent comparison for Claude Code and Codex. Convert only isolated assignment measurements to the supplement format below. | Do not attach a day or an entire resumed session to one turn. The skill does not execute ccusage or ingest its raw session exports. |

These MIT-licensed projects are optional. No third-party code or remote updater is installed. Keep each integration replaceable. Review the tool and pin the version before using it with sensitive data. Local CLI logs can contain prompts and account information. Never publish them.

## Add or replace a measurement source

A converter can emit a small JSON file. Obtain the receipt digest from `status` locally. Replace the example values with the actual capture date and a digest that identifies the exact assignment. Document any cost basis in your accounting notes.

```json
{
  "version": 1,
  "source": "meter-v2",
  "as_of": "2026-01-01",
  "records": [
    {
      "digest": "REPLACE_WITH_RECEIPT_DIGEST",
      "scope": "turn",
      "model": "observed-entry-model",
      "estimated_usd": 0.013
    }
  ]
}
```

Use `benchmark "$RUN" --supplement meter.json` for model labels or `accounting "$RUN" --supplement meter.json` for separate estimates. The converter runs separately under your control. The reader rejects unmatched or stale files, accepts only allowlisted measurements and never overwrites a receipt. Multiple conflicting labels are flagged. Reported dollars remain separate from third-party estimates. Review source names and model IDs before sharing.

## When a provider changes

Probe trusted local binaries before a run. Missing mandatory switches block that route. New model IDs need no built-in catalog. If a CLI changes its envelope the reader recognizes several common spellings. Missing optional telemetry leaves the review available. If an essential receipt or session identifier breaks, the assignment fails closed. Never reissue it to obtain better measurements.

For a new reader, capture a minimal synthetic fixture, test an unknown schema and counter reset, then compare against an independent source on the same assignment. Replace an outdated converter by passing a different file. No automatic software downloads, credential discovery, provider switching or billable retries occur.

## Compare fairly

Use identical briefs, versions, route policies and clocks. Keep requested and observed settings separate. Only rounds and time govern the run. Keep quality scores independent of billing and distinguish wall time from overlapping seat durations.

## Optional accounting

Download a dated price snapshot separately, for example with `curl -fsSL https://models.dev/api.json -o api.json`. Use the accounting command above with its actual date. Claude input excludes cache reads and writes. Codex cached reads are a subset of input. For text-only Codex data, base pricing applies only below all recognized context thresholds. Skip unsupported rate structures. Antigravity counters with unknown scope are left unpriced. Claude’s reported USD may include prior turns. It is never summed automatically. Never add cached tokens to an inclusive input count or thinking tokens to an inclusive output count. Subscription usage, equivalent API value and actual charges are different quantities. Publish the number of assignments covered alongside any subtotal.

## Personal plans and account usage

Keep billing data outside the repository. For example, save the following as `~/.config/review-with-jury/billing.json`. These are illustrative inputs. Replace them with your own terms and keep the file private.

```json
{
  "claude": {"type":"subscription","plan":"Max 5x","monthly_usd":100,"reference":"max-5x"},
  "codex": {"type":"api"},
  "antigravity": {"type":"mixed","plan":"Example plan","monthly_usd":25}
}
```

Pass --capture-usage to live init. A --billing FILE override implies capture. Add --refresh on large reviews to check public plan pages, retrieve a [models.dev catalog](https://models.dev/api.json), and read matching [Claude](https://wokey.ai/claude-pro-vs-max) and [Codex](https://wokey.ai/claude-vs-codex-limits) weekly observations. No prompt, plan file, usage, or identifier is sent to a price site. The pages requested reveal which comparisons you are looking up. Allow network time inside the original review clock. Demo, plan and plain init do not trigger these readers.

After close, use `usage RUN` for account changes and `accounting RUN` for private scenarios. See [reader coverage and host fallbacks](../skills/review-with-jury/references/benchmark.md#live-account-snapshots). Reviewers never get billing tasks. A quota probe does not guarantee that the signed-in account is the one paying for a given request. Verify your authentication setup separately.

For subscription work the optional full-use allocation is the monthly fee multiplied by 12/52 and by the ratio of measured API-equivalent work to the sampled weekly API equivalent. It assumes full use throughout the year. The sensitivity range substitutes the sample's middle-half endpoints. A third-party sample with a different model mix, small cohort, or price revision is especially uncertain. Wokey sells a competing service. The reader rejects stale publication and sample dates. No cash cost or remaining quota can be inferred from this allocation. Missing rows stay unpriced. Provider-reported usage, API values, subscription allocation and overages must never be summed together.

For Google AI Ultra, use reported quota windows and any actual overage record. Storage size, subscription fee and model group percentages alone do not determine token value. For API and mixed plans verify actual expenses with the relevant provider invoice.

## Existing tools and evidence

Use [CodexBar](https://github.com/steipete/CodexBar/releases) as an optional local fallback. See [setup and measurement boundaries](../skills/review-with-jury/references/benchmark.md#external-account-reader). A provider reader can expose more windows than a normalized report. For privacy, inspect only the projected output from `usage RUN`. Raw third-party JSON can include account identities. The release ZIP contains no third-party binaries.

Accounting reports tag complete, partial or absent price coverage. Community scenarios include the sample size and observation week where available. The invoice field stays empty because no invoice reader is connected.
