# Routing and privacy

Identify the host from the session's actual tools. Keep the host separate from its juror. A matching model name does not prove which app is running.

| Seat | Provider | CLI | Resume by |
| --- | --- | --- | --- |
| A | Claude Code | `claude` | `--resume` and session ID |
| B | Antigravity | `agy` | `--conversation` and conversation ID |
| C | Codex | `codex` | `exec resume` and thread ID |

Use `--seats claude,codex` for a smaller panel. Keep provider letters stable. A single seat is a solo control. Never substitute another provider for a missing one. Use `--omit B=reason` for an authorized omission. Start with CLI defaults unless the user specifies a model or effort. A setting of null in plan means the CLI selects it. Report requested and observed values separately.

## Native host seat

Use `--native` only for the matching seat when a clean context without prior answers, approved tools, required model and effort, stable identifier, follow-up, monitoring and cancellation are available. Otherwise use that provider's CLI. Do not fork the parent history. Do not use a tool that automatically forms another team.

- Codex can use a fresh child with no inherited turns. Retain its ID and use an operation that wakes that same child on subsequent steps.
- Claude Code can use a clean Agent session and its supported messaging and task controls.
- Antigravity can use a fresh subagent when the host exposes a reusable conversation and lifecycle controls.

The Python CLI never creates native children. The foreman sends only the message returned by prepare. On the first step run `bind RUN STEP C ID` with the actual seat and returned child ID. On later steps check the bound ID. Use `collect RUN STEP` to freeze completed files. If the agent cannot write, save its exact full reply as `RUN/C/STEP.done.md`, adjusting seat and step. Never synthesize a missing completion marker. Check again without resending.

## External CLIs

Confirm executable paths, installed versions, sign-in, effective tools, model options and billing authorization locally. Use read-only metadata. Do not print authentication data or send a test prompt. The helper uses per-seat folders and refuses duplicate dispatch. Include sanitized source excerpts in the brief if access outside the seat is uncertain.

- Claude uses a restricted built-in tool list for reading, plan permissions and strict MCP configuration.
- Antigravity requests plan mode and terminal sandboxing. It leaves slash commands enabled because plan mode uses them. Check the installed version's protection and plugin settings.
- Codex requests read-only shell sandboxing. External tools and connectors can have separate permissions.

These controls do not provide complete isolation. Tool policies, hooks, memory, network access and browser capabilities vary by host. Use trusted profiles with unnecessary connectors and hooks disabled. Do not disable existing protections or change global settings. If live interaction is necessary and unavailable, report the gap or use the approved fallback. Provider CLIs can retain prompts and charge for usage.

## Desktop fallback

Only before dispatch, where approved and necessary, add `--desktop "B=requires the browser in the prepared session"`. Remove conflicting native flags. Confirm an empty composer with the right identity, permissions and model. Preserve drafts. Send the packet path once, bind the unique window or session identifier, and collect as above. Use Computer Use only for that handoff and lifecycle. Never restart a lost turn via another route. A blocked seat should remain clearly marked.
