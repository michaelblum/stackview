# Measuring a jury without another model call

From the repository root, with RUN pointing at your own private run, execute the following commands.

```sh
J=skills/review-with-jury/scripts/jury.py
python3 "$J" benchmark "$RUN"
python3 "$J" accounting "$RUN" --prices /path/to/api.json --as-of YYYY-MM-DD --out "$RUN/private/accounting.json"
```

Replace the date with the verified snapshot date. A new output file is required. Standard Python is sufficient. The foreman can use the same command with the installed script. See [local inputs and accounting](../skills/review-with-jury/references/benchmark.md).

## Free sources and integration boundaries

| Project | What the skill uses | What to verify |
| --- | --- | --- |
| [models.dev](https://github.com/anomalyco/models.dev) | Pass a local copy of [api.json](https://models.dev/api.json) to the built-in price reader. No remote lookup occurs in the skill. | Verify the model key, current rates, units and effective date. Unsupported tiers stay unpriced. |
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
