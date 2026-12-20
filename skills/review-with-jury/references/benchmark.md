# Entry-point measurements

Run `python3 "$J" benchmark "$RUN"` after close. This local JSON report contains assignment timing, model and effort requests, observed labels, sources, changes and stage completion. Timing starts at packet issue, ends at receipt, and includes launch or collection delay. Run wall time spans init's original clock through close, rounded to seconds. Parallel durations overlap. Never infer the work of internal agents or ask reviewers to identify themselves.

Optional flags read only files you deliberately select. Use trusted snapshots, outside the review, with no active writers. A failed optional reader leaves a warning and available receipt data. Never retry a paid call for telemetry.

- `--codex-log CHILD.jsonl` reads a native Codex child rollout. Match its bound agent path and task marker in tool output, then use the completed turn's context for model and effort. Use a fresh child for this run only.
- `--agy-db CONVERSATION.db` reads a matching checkpointed Antigravity database. Session labels are hints only, never attributed to dispatches. Skip this optional input if the CLI no longer uses that storage layout.
- Repeat `--supplement FILE` for trusted local converters. Provide a JSON object with version 1, source slug, as_of date and records list. Each record needs digest from the matching accepted status task and scope "turn". Only supply measurements tied to that exact turn. Benchmark reads model labels only. Accounting also understands estimated_usd and usage with input_tokens, output_tokens, cached_input_tokens and cache_write_tokens. The default freshness window for supplements is 30 days, adjustable with --max-age. Protect the private inputs, review exported model labels before sharing.

Direct means the CLI or matching child context reported a label. A single usage label or supplemental source is indirect. Missing fields stay unknown. If a provider changes its format, use an updated converter, rerun benchmark against saved receipts, and test on a synthetic record. Do not install remote code, substitute a reviewer, or weaken permission checks to recover metrics.

## Discovery

Use `discover` to see local paths. After trusting them, `discover --probe --docs` queries CLI help, current model catalogs where supported and fixed public provider references. No prompt is sent. Catalog commands may contact providers. The reference check looks for known switches and reports coverage. It does not execute web content. Prefer provider defaults when support is uncertain. With a terminal, add `--choose panel.local.json` to select seats, mode, profile, budget, model and effort. Pass the saved JSON to plan and init with --config. The host and native route are chosen separately. A native model and effort must be available from the host’s own selector. For offline setup use plain plan with an existing config.

## Optional accounting

Use `python3 "$J" accounting "$RUN"` separately. Add `--codex-log CHILD.jsonl` for completed child turn deltas or `--prices api.json --as-of YYYY-MM-DD` for an explicitly dated local copy of [models.dev](https://models.dev/api.json). Use this for text assignments only. Unsupported tiers, stale rates or unknown counter scope leave prices empty. Cache and reasoning counters may overlap totals. Never sum resumed dollar fields of unknown scope. Equivalent API prices do not establish charges. Only time and rounds govern review. Accounting never influences grading or dispatch.
