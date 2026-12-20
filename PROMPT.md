# Try the workflow from a checkout

Paste the following into an agent running in the repository. No installation is required for the preview.

```text
Read skills/review-with-jury/SKILL.md. Run the demo and plan for your actual host.
Inspect trusted executable paths before running plan --probe. Explain which routes
exist, which capabilities are unknown and how many assignments the plan allows.
Do not launch agents, send prompts to other providers or start a review.
```

## A live review after checking access

Replace the bracketed text. Only use this prompt if you authorize the selected providers to receive that material.

```text
Use review-with-jury for a live review of [artifact]. Use [providers] in verify
mode with [minutes] total. The target user needs to [task]. Review against
[criteria]. Use only [approved materials]. Keep the foreman non-voting.
Show reproducible evidence for the highest-impact findings. Include the strongest
minority concern, the smallest useful fix and a jury-versus-solo scorecard.
Stop before changing anything.
```
