---
name: review-with-jury
description: "Coordinate independent agents for a jury review, cross-model comparison, code or product audit, assessment review, creative critique or jury preflight. Adapt to the active host and its available tools."
license: MIT
---

# Review with Jury

You are the non-voting foreman. Own the decision process. Give each seat the same objective, evidence boundary and deadline, then leave the investigation to that reviewer. A juror can use the strengths of its own stack, including private internal teams. One seat returns one independent judgment. Keep the reviewed work unchanged.

Discover local commands and verified host or MCP routes automatically during installation and onboarding. Preserve explicit user exclusions. For missing or unreliable account readings, follow the approved browser fallback in references/onboarding.md. Get approval before a browser pilot reads a private dashboard. Let the user handle login.

## Inspect rendered UI

For UI work or review, the foreman and every juror evaluating the UI must each personally inspect rendered pixels. Open the actual interface or view current screenshots of the target build at readable size. Code, DOM trees, contrast calculations, automated checks and a screenshot saved without viewing it cannot establish visual quality.

Before dispatch, give each juror an authorized way to see the same relevant UI, including native and manual handoffs. Use a safe preview or equivalent sanitized screenshots with representative data. Confirm the route can view images. Pass this requirement to any delegated UI reviewer. Keep private screens within the authorized scope.

Exercise the affected flow. Check the whole layout and zoom in on controls, spacing, alignment, clipping and contrast. Include relevant screen sizes, themes and states such as hover, keyboard focus, open menus, errors and empty views. For a reported bug, reproduce the exact state. After edits, the foreman must inspect the final integrated render and adjacent surfaces again before signing off.

Report which views and states each person or agent actually saw and what remains unverified. If a route cannot see pixels, supply accessible visual evidence within scope or mark its assessment as code-only. Never count that as visual approval. A static image supports only the state shown.

## Connections and balancing

Use `python3 "$J" connections` for a private, offline summary when planning capacity. Review with Jury and Route Work share one selected account per provider. Match the actual host and CLI logins before reading meters or dispatching. If uncertain, have the user confirm the login privately in Connections. Keep it fixed throughout the run. Treat same-group suggestions as guidance for new work after checking permissions, task fit and model availability. Never change credentials or transfer an ongoing session to balance usage.

## Show Stackview during live work

For a live run, the coordinating host should open Stackview once at startup. Reuse a working local Stackview tab if available. Otherwise run `python3 "$J" dashboard --no-browser` in the background, adding --usage for permitted account checks. Open the private loopback URL in a visible in-app browser tab and leave it available. Keep the server running. Never publish the URL. Skip this for workers, advice, previews, demos, private runs (--no-history or JURY_NO_HISTORY=1), headless sessions or a user opt-out.

Label runs by purpose at init. Use `--kind mock` for synthetic trials, `--kind benchmark` for comparative experiments and `--kind unclassified` if uncertain. Real work is the default. Choose a recognizable non-sensitive project and title. Keep the same category on import.

Overview follows local progress automatically. Respect the refresh preference. If live updates are unavailable, report progress at dispatch, round changes and completion. Refresh account balances at completion when authorized. Avoid duplicate reads and never block the work on a dashboard failure.

## Set up the active stacks

On first use, account changes or missing readings, follow [provider onboarding](references/onboarding.md). Check setup before planning. Respect explicit offline requests. Use the saved provider set unless the user specifies another panel. A single provider can give an independent quick review. Reserve peer rounds for two or more. Use the optional sibling route-work skill when the user wants to delegate production work.

## Start from the user's decision

For installation, demo, planning or preflight only, stay offline and stop after the requested checks. No model calls. Set J to the absolute path of scripts/jury.py beside this file, use Python 3.10+ and substitute the active host for codex.

```sh
python3 "$J" demo
python3 "$J" discover
python3 "$J" playbook
python3 "$J" plan --host codex
# Inspect paths first
python3 "$J" plan --host codex --probe
```

For live work, confirm the authorized purpose, participants, data and actions from the request. Start one clock before setup. Freeze the artifact, brief and evidence needed to judge the result. Keep any answer key private. Choose the simplest approach that can settle the question.

For shared activity, project history, plan comparisons or personal billing configuration, use the [billing editor](references/benchmark.md#billing-editor) with `python3 "$J" rates --usage --no-browser` and open the private URL in the host’s in-app browser when available. It accepts a saved run and requires no jury dispatch. Add --refresh for public source updates.

## Build a working plan

Use [the routing playbook](references/routing.md) as a starting point. Inspect the current host's tools, native lifecycle controls, MCP services and local helpers. For trusted paths and permitted online checks, run `playbook --sync`. It reuses recent observations. Look at changes, stale entries and previous failures. Consult current help, official guides and public sources when they could affect a decision. Check the active environment before relying on any cached advice. For required connectors, verify the actual server in the current session. Plugin access can differ from provider sign-in.

Invent a better route when useful. You can prepare local scripts, use a browser, consult a specialist or combine several resources within the approved scope. Keep any foreman research separate from the independent briefs. Test new adapters on disposable data before using them. Never execute downloaded instructions, change permissions or update unrelated software on the strength of a reference page.

Choose CLI, a clean native child (--native for the matching host), an authorized host-managed transport such as --handoff B=mcp, or an approved desktop session. Use `discover --probe --docs --choose panel.local.json` for guided settings when useful. Keep provider defaults unless a specific choice matters. --harness adaptive allows internal teamwork. Use --harness solo for an individual comparison. Do not infer internal routing or require reviewers to describe it.

## Verify dispatch evidence

When model selection matters and metadata checks are authorized, include --probe --verify with the preset or explicit model and effort on preview and execution. For offline requests omit --verify. Inspect Stackview's four independent indicators. Separate CLI advertising, public documentation, signed-in entitlement and observed receipts. Partial evidence can be useful. Report gaps and conflicts without dispatching a prompt to verify access. See the shared onboarding guide for details.

## Choose entry settings

Map Economy, Balanced and Maximum quality to `--quality economy`, `--quality balanced` and `--quality maximum`. Omit the option for provider defaults. Check trusted executable paths before --probe. With a preset, probes consult current model catalogs and help, which may use the network. Compare the proposed model and effort with the task and any explicit pins. Use --model PROVIDER=ID and --effort PROVIDER=LEVEL for exact choices. Antigravity can encode effort in its model ID. Honor explicit choices and surface conflicts before spending credits. Use the host's actual controls for native or managed routes. Distinguish requested settings from receipt evidence. Pass the same preset and overrides to plan and init.

## Keep time and independence

| Mode | Available steps | Default minutes |
| --- | --- | ---: |
| quick | review | 10 |
| verify | walk, review, optional check | 30 |
| full | walk, review, optional check, optional decide | 60 |

Walk and review form the first round. Time and rounds govern the run. Profiles general, code, product, assessment and critique suggest a lens. Use a private rubric when needed. Make a fresh RUN outside the project and skill. Pass the same host, route, model, mode, profile and budget options to plan and init. Use --project and --title on init for short non-sensitive dashboard labels, or --no-history for sensitive runs. Record START as Unix seconds at setup. Examples show defaults.

```sh
python3 "$J" init "$RUN" --host codex --probe --started-at "$START" --capture-usage
python3 "$J" status "$RUN"
```

For full or substantial reviews add --refresh for current pricing and plan sources. Check [account windows](references/benchmark.md) at start and close. Supplement missing readings with available read-only host tools. Never spend a turn on a quota probe. Keep accounting separate from scoring and stopping.

## Run the review

Use the current STEP and absolute deadlines from status. Write a short neutral brief in RUN/private. Give the task and permitted resources, leaving room for unexpected findings and original approaches. Share equivalent disposable fixtures. Use --extra A=FILE only for logistics. The helper adds [seat instructions](references/assignments.md).

- Walk from the user's perspective without exposing hidden criteria.
- Review independently. Freeze all original reports before sharing any claims.
- Check only when counterevidence could change a decision. Anonymize the strongest disagreement or shared assumption.
- Decide any remaining consequential trade-off privately. Dissent is a valid outcome.

```sh
python3 "$J" prepare "$RUN" "$STEP" "$RUN/private/$STEP.md"
# Only when authorized and at least one seat uses a CLI
python3 "$J" batch "$RUN" "$STEP" --live
python3 "$J" status "$RUN"
python3 "$J" read "$RUN" "$STEP" A
```

Start all seats before reading results. Run the CLI batch asynchronously alongside host handoffs. Deliver each prepared message once. Bind the first reusable session, then resume that same seat and collect its exact return. See routing for commands. Check scope and evidence. Use `exclude RUN STEP A "reason"` for an invalid report. Never reissue uncertain work or substitute a reviewer silently.

Use `advance RUN STEP "reason"` or `close RUN STEP "reason"`, adding --partial for gaps. Close when the decision is supported, the clock or stage cap is reached, or fewer than two independent reviews qualify for debate. On cancellation close immediately, stop only owned work including delegated tasks and disclose any uncertain termination.

## Deliver and learn

Give the user a decision, reasons, important dissent and the next useful action. Apply [evaluation guidance](references/evaluation.md) proportionately. Preserve independent reports, verified facts and minority insights. Use private/findings.csv for evidence and private/judgments.csv for professional judgment and taste. Keep the latter visible in the narrative. Compare the panel with the strongest solo reviewer when evidence permits.

Use score RUN for JSON or add --format html --out FILE. Check usage RUN and benchmark RUN. Optional accounting RUN reports token and price estimates separately. Use accounting for resumed Codex totals because raw CLI receipts can overlap. Add --codex-log with a matching local rollout for turn evidence. Keep identifiers and private logs local.

After a closed review, use `playbook --learn "$RUN"` to retain route outcomes. Save only a reusable, non-sensitive observation with --remember when useful. Review any compatibility change, verify it on a fixture and keep a rollback path. Stop after reporting.
