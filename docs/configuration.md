# Configuration and operation

Run commands from a checkout or use the absolute path to the installed `scripts/jury.py`. Python 3.10+ is the only runtime dependency. The foreman is the session receiving the request. Choose its actual application with `--host codex`, `--host claude` or `--host antigravity`.

## Billing configuration

Run `python3 skills/review-with-jury/scripts/jury.py rates` from the repository or follow the [installed editor instructions](install.md#verify-and-open-the-editor). The panel configuration selects participants and tools. Billing settings live separately in `~/.config/review-with-jury/billing.json` or the file selected with `--billing FILE`. A new installation has no personal profile. See the [billing editor guide](benchmark.md#billing-editor) for imports, private exports and assumptions.

## Preview

```sh
python3 skills/review-with-jury/scripts/jury.py plan --host codex --config examples/code.json
python3 skills/review-with-jury/scripts/jury.py plan --host codex --config examples/code.json --probe
```

Check paths before the second command. Plain plan performs local discovery. Probe checks help and versions. When a quality preset is requested, it also queries model catalogs, which may contact providers. Neither submits a task. Inspect `routes_available` and each route's reason. A plan can be printed even when a route is unavailable. Login, native capabilities and tool access require separate verification.

## Verification

Use --probe --verify with Review with Jury or Route Work to check CLI, public documentation and account evidence. Set a preset or pin model and effort. Repeat the options on init or authorized live work. Verification is independent of the jury's --mode verify. [Read the indicators and privacy controls](stackview.md#model-verification).

## Quality presets

Pass `--quality economy`, `--quality balanced` or `--quality maximum` to Review with Jury or Route Work. Jury JSON also accepts a top-level `"quality": "balanced"`. A preset affects entry dispatch only. It leaves the panel, mode, timing, permissions and harness unchanged. Without a preset the provider supplies any unspecified defaults.

| Preference | Model selection heuristic | Effort preference |
| --- | --- | --- |
| Economy | Compact families such as Mini, Haiku or Helium | Low |
| Balanced | General families such as Sol, Sonnet or Carbon | Medium |
| Maximum quality | First listed visible Codex model, Fable or Opus, Gemini Neon or Pro | Highest recognized finite level, excluding persistent |

These are routing preferences. They cannot establish cost, capability or subscription entitlement. The helper chooses advertised IDs at runtime using family preferences and catalog order. New versions in a known family need no pinned release number. If no family matches, inspect the first eligible catalog choice. Antigravity automatic selection uses Gemini entries and excludes orchestrators. Use an explicit ID for another available model.

Inspect trusted paths before probing. A plain preview leaves selection pending. With `--probe`, review each route’s model, effort and source. Catalog reads may use the network. CLI help can expose aliases and global effort switches without confirming model-specific access. Codex can expose a bundled fallback. A missing compatible model blocks automatic CLI selection. If no recognized effort is advertised the plan indicates provider default. Native, desktop and handoff routes rely on the foreman to inspect the active host and apply its controls.

```sh
python3 skills/review-with-jury/scripts/jury.py plan --host codex --mode full --quality maximum --effort claude=high --probe
python3 skills/route-work/scripts/route.py --quality economy --probe
```

Use the same settings for jury init and include --probe. Route Work checks again at --live. To preserve an exact choice, pin both fields using --model PROVIDER=ID and --effort PROVIDER=LEVEL. An Antigravity variant with an effort suffix carries its level via --model alone. Conflicting levels are rejected. Review explicit selections on the actual host before dispatch. Keep observed receipt fields separate from requested settings.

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
| `--quality balanced` | Optional dynamic entry settings for trusted CLI probes. |
| `--model codex=MODEL_ID` | Substitute an exact installed ID. Repeat per provider or use the models map. |
| `--effort claude=medium` | Use an effort level advertised by the selected provider and model. Omit for defaults. |
| `--profile code` | Choose general, code, product, assessment or critique. |
| `--mode full --minutes 45` | Choose quick, verify or full with a total wall-clock budget. |
| `--harness adaptive` | Default. Allow seat-local organization and tools. Use solo for individual work. |
| `--handoff B=mcp` | Reserve a host-managed session. Supply a short identifying label, never a shell command. |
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
python3 "$J" init "$RUN" --host codex --mode quick --seats claude,codex --probe --capture-usage --rubric examples/booking-rubric.md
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

For verify and full, begin with walk. At each step prepare once, dispatch once, collect, inspect, then advance or close. Never reissue an uncertain dispatch. Use `--partial` when closing with missing reports. To cancel use close from another terminal, then stop owned sessions and their internal work. Keep the local supervisor running until its jobs have exited.

The clock allocates 20/90 of the budget to finishing walk, 45/90 to finishing review, 65/90 to finishing checks and 80/90 to finishing decisions. Quick gives review 80/90. Verify gives checks 80/90. These are cumulative deadlines. The foreman reports by the overall cutoff.

## Score the run

Fill `RUN/private/findings.csv` using [the evidence rules](../skills/review-with-jury/references/evaluation.md). Use neutral IDs such as F01. The [demo ledger](../skills/review-with-jury/references/demo.csv) illustrates the format. If checks are skipped, carry the pool forward. Keep unknowns distinct from refuted claims.

```sh
python3 "$J" score "$RUN"
python3 "$J" score "$RUN" --format markdown
python3 "$J" score "$RUN" --format html --out "$RUN/report.html"
```

Outputs never overwrite an existing file. HTML is self-contained and has no external resources. Review before publishing. The JSON includes claim IDs and dispositions. Never post the private ledger or session metadata.

## Critique workflow

Use `--profile critique --mode full` in both plan and init. Freeze the audience, brief and hard requirements. For the walk, give each juror the same artifact and a realistic situation. In review, reveal the criteria and ask for a personal choice as well as a professional recommendation. Cross-check a minority preference and the most consequential assumption. Decide only unresolved questions.

Use the private [judgment ledger](../skills/review-with-jury/references/evaluation.md#critique) alongside findings.csv. For example, `J1,taste,A+C,B,test,solo visitors,Concrete sound evokes place,Use a direct headline`. The private rationale stays local. Pair the scorecard with an editorial memo explaining each choice. See [measurement options](benchmark.md).

## Guided selection

`discover` prints executable paths. After trusting those paths, use `discover --probe --docs` to obtain JSON for a host picker, or add `--choose panel.local.json` for an interactive terminal menu. The menu stores choices only, never credentials. Run plan with --config and --probe before init. To refresh a panel, choose a new filename. The discovery command makes no inference requests, though model catalogs can contact providers. Installation and offline demo never fetch documentation.

| Provider | Installed surface | Official reference |
| --- | --- | --- |
| Claude Code | Alias examples and effort choices in local help | [Anthropic CLI reference](https://code.claude.com/docs/en/cli-reference) |
| Antigravity | agy models and help, including effort-qualified IDs | [Google CLI commands](https://antigravity.google/docs/cli/reference/) |
| Codex | codex debug models, with bundled catalog fallback when advertised | [OpenAI CLI reference](https://developers.openai.com/codex/cli/reference/) |

Docs checks report known switch mentions, not entitlement. A missing reference or model list leaves usable local choices intact. Help-derived effort levels are CLI-wide suggestions. Leave effort at the default if the model already encodes it or if support is unclear. Verify native options with the active host separately. Select the host and --native flag at plan and init time. The configuration does not change provider defaults globally.


## Let the host adapt

Use the [routing playbook](../skills/review-with-jury/references/routing.md) to choose the simplest suitable resource. The host can write local helpers, use approved MCPs or call an existing workflow. No server registry or hard-coded role assignment is required.

For example, a foreman might independently calculate invoice totals with a local script. A CLI reviewer might use internal agents for separate customer journeys. A third reviewer might find a counterexample by inspection. All return one assessment each. Give each the same material and preserve the original reports. A model’s private implementation details are outside the comparison.

```sh
python3 "$J" playbook --sync --days 7 --tool browser
python3 "$J" plan --host codex --native --handoff B=mcp --harness adaptive --probe
# After closing an actual run
python3 "$J" playbook --learn "$RUN"
python3 "$J" playbook --remember 'B=Recheck the relevant quota group before long sessions'
```

The handoff flag reserves the seat even if its CLI is missing. It does not assert that an MCP server exists or that the host can use it. Confirm actual access and continuation before dispatch. CLI alias selection is based on installed help. No alias can remove required permission, sandbox, structured output or resume checks.
