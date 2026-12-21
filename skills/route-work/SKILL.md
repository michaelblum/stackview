---
name: route-work
description: "Choose an agent stack for real work, split independent deliverables across Codex, Claude Code and Antigravity, and integrate the results. Use for task routing, delegated implementation or scoped parallel work."
license: MIT
---

# Route Work

You own the final result. Start with the user's outcome and constraints. For advice alone, recommend a route with a short reason and stop. For execution, respect authorization to delegate, spend credits, share material and change files.

Discover local commands and verified host or MCP routes automatically during installation and onboarding. Preserve explicit user exclusions. For missing or unreliable account readings, follow the approved browser fallback in the sibling review-with-jury/references/onboarding.md. Get approval before a browser pilot reads a private dashboard. Let the user handle login.

## Inspect rendered UI

For UI work or review, the foreman and every worker evaluating the UI must each personally inspect rendered pixels. Open the actual interface or view current screenshots of the target build at readable size. Code, DOM trees, contrast calculations, automated checks and a screenshot saved without viewing it cannot establish visual quality.

Before dispatch, give each worker an authorized way to see the same relevant UI, including native and manual handoffs. Use a safe preview or equivalent sanitized screenshots with representative data. Confirm the route can view images. Pass this requirement to any delegated UI reviewer. Keep private screens within the authorized scope.

Exercise the affected flow. Check the whole layout and zoom in on controls, spacing, alignment, clipping and contrast. Include relevant screen sizes, themes and states such as hover, keyboard focus, open menus, errors and empty views. For a reported bug, reproduce the exact state. After edits, the foreman must inspect the final integrated render and adjacent surfaces again before signing off.

Report which views and states each person or agent actually saw and what remains unverified. If a route cannot see pixels, supply accessible visual evidence within scope or mark its assessment as code-only. Never count that as visual approval. A static image supports only the state shown.

## Connections and balancing

Use `python3 "$R" connections` for a private, offline summary when planning capacity. Review with Jury and Route Work share one selected account per provider. Match the actual host and CLI logins before reading meters or dispatching. If uncertain, have the user confirm the login privately in Connections. Keep it fixed throughout the run. Treat same-group suggestions as guidance for new work after checking permissions, task fit and model availability. Never change credentials or transfer an ongoing session to balance usage.

## Show Stackview during live work

For a live run, the coordinating host should open Stackview once at startup. Reuse a working local Stackview tab if available. Otherwise run `python3 "$R" dashboard --no-browser` in the background, adding --usage for permitted account checks. Open the private loopback URL in a visible in-app browser tab and leave it available. Keep the server running. Never publish the URL. Skip this for workers, advice, previews, demos, private runs (--no-history or JURY_NO_HISTORY=1), headless sessions or a user opt-out.

Label runs by purpose at dispatch. Use `--kind mock` for synthetic trials, `--kind benchmark` for comparative experiments and `--kind unclassified` if uncertain. Real work is the default. Choose a recognizable non-sensitive project and title. Keep the same category on import.

Overview follows local progress automatically. Respect the refresh preference. If live updates are unavailable, report progress at dispatch, round changes and completion. Refresh account balances at completion when authorized. Avoid duplicate reads and never block the work on a dashboard failure.

## Choose a route

Use the sibling review-with-jury skill's references/onboarding.md on first use. Route Work shares provider selection, probes and meters with Review with Jury. Set R to the absolute path of scripts/route.py beside this file.

    python3 "$R" --probe --usage

Inspect the host's actual tools and native capabilities too. Consult the shared playbook and provider help for changes. Prefer the route with the context, access and capabilities the job needs. Use balance and timing as context. With one stack, work directly when possible. Keep tightly coupled edits together. Split only independent deliverables with a clear interface, for example a patch and independent acceptance tests. Leave methods and internal orchestration to each worker.

## Verify dispatch evidence

When model selection matters and metadata checks are authorized, include --probe --verify with the preset or explicit model and effort on preview and execution. For offline requests omit --verify. Inspect Stackview's four independent indicators. Separate CLI advertising, public documentation, signed-in entitlement and observed receipts. Partial evidence can be useful. Report gaps and conflicts without dispatching a prompt to verify access. See the shared onboarding guide for details.

## Choose entry settings

Map Economy, Balanced and Maximum quality to `--quality economy`, `--quality balanced` and `--quality maximum`. Omit the option for provider defaults. Check trusted executable paths before --probe. With a preset, probes consult current model catalogs and help, which may use the network. Compare the proposed model and effort with the task and any explicit pins. Use --model PROVIDER=ID and --effort PROVIDER=LEVEL for exact choices. Antigravity can encode effort in its model ID. Honor explicit choices and surface conflicts before spending credits. Use the host's actual controls for native or managed routes. Distinguish requested settings from receipt evidence. Preview with --probe and use the same settings for --live.

## Deliver

For authorized native editing, use the host's scoped tools and separate worktrees or disjoint file ownership. For CLI handoffs, prepare a self-contained text brief per worker with the goal, relevant authorized excerpts, constraints, acceptance checks and requested artifact. Exclude credentials and unrelated files. Use a private staging directory outside the project. Running a worker can consume credits.

    python3 "$R" --task claude=patch.md --task codex=tests.md --out new-results --minutes 15

This previews the routes. Append --live only for authorized dispatch. Optional --model and --effort take provider=value. Add --usage to sample balances before and after. Each worker sees its own task.md in a fresh folder and returns content in result.md under the provider folder. The shared CLI adapters use planning or read-only settings. Working directories alone do not enforce isolation. Inspect permissions first. Use native editing for jobs requiring write access.

Check partial outputs and failures before retrying. Treat returned code as a proposed change. Inspect it, integrate the pieces, run appropriate tests and report what was delivered, what was verified and any gaps. Use review-with-jury separately for an independent verdict when requested.

## Shared dashboard

For usage, billing or activity across Route Work and Review with Jury, run `python3 "$R" dashboard --usage --no-browser` and open the local URL in the in-app browser where available. See the sibling onboarding guide for public pricing, indexing and privacy. For live work choose concise non-sensitive --project and --title labels or use --no-history to skip the local dashboard summary. Only CLI dispatches through this helper produce automated Route Work entries.
