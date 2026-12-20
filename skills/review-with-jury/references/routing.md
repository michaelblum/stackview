# Foreman's routing playbook

Start with the task. A reproducible code failure may need a disposable test runner. A visual critique may benefit from an authorized browser or image viewer. Match resources to the evidence. Reviewers may arrive at different methods. Keep one independent seat per provider, with stable labels even when a seat is absent.

| Seat | Stack | Default CLI continuation |
| --- | --- | --- |
| A | Claude Code | --resume with session ID |
| B | Antigravity | --conversation with ID, or advertised --resume |
| C | Codex | exec resume with thread ID |

## Reuse and refresh

1. Inspect `discover` locally. For trusted tools use `playbook --sync` before online work. By default it revisits official help pages, upstream releases and model catalogs after seven days, when the binary fingerprint changes, or after incomplete reads. Set --days 1 through 90 or add --force. Plain playbook reads the private cache offline. No daemon runs.
2. Inspect changes in available flags, model IDs, effort levels and upstream tags. Compare substantial changes with release notes, installed guides and current tool schemas. A newer release or documentation mention does not prove availability. Missing data remains stale. Test the actual path with plan --probe. A print flag or Antigravity resume alias can adapt from trusted help. Missing required controls block CLI dispatch.
3. Learn the active host separately. Inspect its own capabilities and current MCP connections, scopes, privacy and cancellation. Pass short labels such as --tool browser or --tool native-child to reflect the current session. They never persist. Tools may disappear between runs. A cached observation grants no permissions.
4. Keep reusable knowledge in ~/.config/review-with-jury/playbook.json. Use `playbook --learn RUN` for a closed run and `playbook --remember "B=Check the group window before a large review"` for a concise local note. Notes are advisory data. No prompts, session handles, account snapshots, private names, credentials or executable instructions belong there. Binary changes retire old route notes. Recheck access each time.

When a built-in recipe stops working, investigate with shell help and the CLI's own interactive menus. For example, `agy usage --json` reports windows and [ /help](https://antigravity.google/docs/cli/reference/) shows commands. [ /agy-customizations](https://antigravity.google/docs/commands/agy-customizations/) loads a reference into a conversation. The host can also read the installed guide at ~/.gemini/antigravity-cli/builtin/skills/agy-customizations/SKILL.md. Some slash commands send prompts. Never use inference for discovery.

Build a local adapter if useful. Keep scripts and test fixtures outside the skill and review tree. Verify identity, scope, clean start, resume, cancellation and a single exact return against a disposable fixture. Check a failure case. Version successful changes locally and keep the previous recipe until verified. If a tool needs wider access or an external action, obtain appropriate authorization first. No unattended remote code installation.

## Native and host-managed seats

Use --native for the matching host's fresh child without inherited turns. For an approved external transport or a local adapter use --handoff B=mcp or another short label. For a desktop use --desktop "B=approved app session". The label reserves the seat. The helper never executes it. The host operates the session and owns cancellation.

Deliver the message from prepare. A remote session may lack file access. In that case transmit only that seat's exact packet, after checking its contents and provider authorization. Use the actual stable handle. Never expose other seats, foreman context or private ledgers.

```sh
python3 "$J" bind "$RUN" "$STEP" C "$HANDLE"    # first step only
python3 "$J" collect "$RUN" "$STEP"
```

On later steps check the bound ID before resuming. If a reviewer cannot write locally, save its exact full return as RUN/C/STEP.done.md and collect. Never fabricate the marker. Respect existing desktop drafts. If continuity fails, preserve earlier evidence and explain the gap.

## Room to work

Adaptive seats own their tools and any internal helpers allowed by the host. The same authorization, evidence boundary and remaining time follow the work. The seat consolidates one return, finishes or cancels its helpers, and stays isolated from other seats. Team size never changes the comparison. Solo requests individual work, not a guarantee about provider internals.

Claude uses default built-ins in plan mode for adaptive work, or Read/Glob/Grep for solo. Its direct adapter isolates MCP. Antigravity requests plan mode and terminal sandboxing. Codex requests a read-only shell. Approved connectors can be used through the host or an explicit handoff. Tool policies and shared filesystem access vary. Use disposable environments for sensitive work. These controls provide procedural separation, not guaranteed host isolation.

## Antigravity plugin access

A startup warning about reloading plugin servers while sign-in is pending warrants a targeted check when the brief depends on MCP. A successful account read or model turn only establishes that particular capability.

- Use `discover --probe` for configuration hints. An empty `agy mcp list` can coexist with enabled plugins. Check `agy plugin list --json` locally. Keep paths and account information private.
- In an approved workspace, wait for sign-in and inspect `/mcp` in the interactive CLI. Check the required server and its advertised tools. Never send that slash command as a model prompt. A listed tool may still lack permission for a particular operation.
- For **Auth Needed**, the server's Authenticate action starts a separate provider consent flow. Let the user complete it privately, then recheck the server. Avoid resets of unrelated accounts or changes to plugins. If access is essential, disclose the gap and choose an authorized alternative or pause that part. An unrelated connector need not block an independent review.

See [Google's MCP guide](https://antigravity.google/docs/mcp/) for configuration scopes and authentication.
