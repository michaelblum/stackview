# Stackview roadmap

This file tracks product direction across sessions. Update it alongside the changelog when a milestone lands. Future milestones are proposals, with scope driven by field experience.

## v0.7.0 · Connections

- [x] Multiple local accounts per provider with separate billing, usage windows, forecasts and model checks.
- [x] Add, rename, select, archive and restore accounts. Keep existing data under Default without rewriting history.
- [x] Group activity by account across both skills. Require explicit login confirmation before selection.
- [x] Explain quota pressure and suggest eligible alternatives within one group. Keep all decisions with the user and host.

## v0.8.0 · Interactive usage charts

- [x] Compare matching allowance windows, zoom in on measurements and see forecasts to each reset.
- [x] Simplify cost comparisons and require rendered UI inspection in both skills.

## v0.8.2 · Receipt recovery

- [x] Reconcile matching Codex turns and pricing tiers offline. Preserve uncertain prices as unknown.

## v0.9.0 · Stackview Analyst

- [x] Review real work, stage timing and receipt gaps offline. Save scoped aggregate checkpoints.
- [x] Inspect one selected transcript locally with separate consent to include counts in a model brief.
- [x] Configure provider, model, effort and time for a manual host handoff.

## Proposed · Analyst follow-ups

- [ ] Evaluate recurring reviews with measured analyst overhead and outcome tracking before automating dispatch.

## Proposed · Provider adapters

- [ ] Separate provider discovery, account evidence, receipts, model controls and dispatch into independently testable capabilities.
- [ ] Evaluate GitHub Copilot CLI and OpenCode first. Support read-only meters where dispatch is unavailable.
- [ ] Detect shared billing pools across tools to avoid double counting. Investigate reliable identity hints without storing credentials.
- [ ] Test adapter drift against redacted fixtures and document supported platforms.

## Proposed · Local and adaptive routing

- [ ] Evaluate local inference and more providers based on demand and reliable telemetry.
- [ ] Compare recommendations with actual outcomes in a preview. Explore explicit opt-in routing within approved groups and permission boundaries.
- [ ] Retain manual overrides, pinned sessions, model diversity and clear explanations for every suggestion.

## v1.0 · Validated orchestration

- [ ] Exercise onboarding, upgrades, rollback and recovery on clean machines and mixed-account setups.
- [ ] Validate continuity, quality and reliability across supported stacks using reproducible fixtures.
- [ ] Improve longitudinal analysis by project, account, task and skill. Keep mock and benchmark runs separate from real work.
- [ ] Explore local, user-controlled learning from adjudicated outcomes. Track time and cost separately from quality.
