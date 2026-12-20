# Evaluate the review and the reviewers

## Before the first pass

Freeze the exact target, test data, authorized user resources and viewport. Use matched independent fixtures or clean restore points. Pick a representative complete task and one consequential decision. Record privately any known issues and subject matter expert (SME) approved alternative solutions supplied by the user or existing reference material. Keep these hidden during the first pass. Avoid seeding defects in real projects.

## Resolve findings

- Freeze each initial review before sharing any findings. Merge only claims with the same underlying behavior and impact. Preserve stable IDs, proof, coverage, evidence contrary to the claim, initial discoverers, later endorsements, changes in position and their reasons. Archive copies of important evidence separately from editable working notes.
- Distinguish unanimous, majority and minority views from independently corroborated facts. Missing mentions and abstentions count as neither votes nor objections. Never let a 2–1 vote erase a demonstrable issue. Agreement can still be wrong.
- Choose targeted checks only for claims where investigation could alter a consequential decision. Use one neutral batch per step. Hide ranks, counts, author clues and the foreman's preferences. Keep original judgments when a juror is not asked about a finding. Preserve unresolved overflow and the smallest test or SME decision that would settle each question.
- Use reproducible behavior, a directly applicable specification, credible primary evidence or SME adjudication to label factual claims. Keep design preferences or unvalidated user behavior predictions unknown. Separate factual status from remedy selection. Freeze the original, post-check and final selections before applying held-out human labels. Log later corrections separately.

## Compare the same claims across phases

Fill the generated `RUN/private/findings.csv` with one row per claim using a proper CSV writer. Protect against spreadsheet formulas in external text. Do not change the header.

| Field | Entry |
| --- | --- |
| `id` | F followed by 1–6 digits, e.g. F07 |
| `first_seen` | `walk`, `review`, `check` or `decide` |
| `initial_by` | A, B or C joined by +, e.g. `A+C`. Use only accepted independent audits. Leave empty for later discoveries. |
| `impact` | `critical`, `high`, `medium` or `low` |
| `truth` | `true`, `false` or `unknown` based on verification independent of votes |
| `evidence` | Evidence reference, required for true and false |
| `after_check` and `final` | `keep`, `drop` or `open` for the finding itself. Carry the previous selection through a skipped phase. Use open before a decision-stage discovery. |
| `reason` | Evidence or trade-off explaining the disposition |
| `sme` | `pending` until validated, then `accepted`, `revised` or `rejected` for the recommendation |

Run `python3 "$J" score "$RUN"`. Compare each juror, the deduplicated pool before discussion, the verified set and the final set against the same evidence. Mark unrun stages explicitly. The provisional strongest solo baseline uses confirmed critical/high count, total confirmed, then fewer false alarms. Report ties, missing jurors and differing coverage. State the selection is retrospective. Cover the following measures.

- Confirmed distinct findings, high-impact findings, unique discoveries, false alarms and unknowns. Compute precision over resolved claims only. Report recall only for a known independent issue set.
- Confirmed gains and losses, mistaken dismissals, false alarms removed or introduced, and material changes to remedies during each additional step.
- Per-seat elapsed time, overall wall time, foreman overhead, interruptions and route issues. Budget only rounds and elapsed time. Do not add overlapping durations as wall time. Use unavailable when data is missing.
- Human decisions received and remaining validation work. For a blind human comparison, use similarly sized anonymized recommendations with order randomized. Never claim SME acceptance without evidence.
- A recommendation to keep, simplify or remove each phase. State which conclusions remain tentative after one run. Increased agreement or higher scores alone cannot establish improvement.

## Deliver and stop

Lead with the most important decision, blockers and at most three priority actions. Save supporting evidence, scope and coverage gaps, independent versus final judgments, minority views, source references, a sequenced plan with effort and acceptance tests, the jury scorecard, and reasons for stopping. Mark procedural isolation and any unconfirmed cancellation honestly.

For simulations, state Ready for pilot, Revise before pilot, or Insufficient evidence using the governing criteria. Include strengths worth protecting, requirement-level compliance, 1–10 dimension ratings with supporting checks, and the mapping from each competency to behavior, captured data, deterministic scoring, defensible alternatives, partial credit, misconception-based distractors, answer cues, cognitive load and verification tests. Require human evidence before claiming actual assessment reliability or validity. For a general review, use the supplied acceptance criteria and relevant outcomes instead.

## Critique

Record judgment and taste in private/judgments.csv with a CSV writer. Leave predictions about untested user behavior unverified. Do not count preferences as defects, false alarms or votes for truth. For each recommendation use a J followed by 1–6 digits, kind judgment or taste, initial_by and opposed_by as disjoint sets of independent review seats joined by + (opposition may be blank), final adopt/decline/test/open, audience, rationale and strongest alternative. Avoid spreadsheet formula prefixes. Never count silence as disagreement. Keep new deliberation-only ideas in the narrative. The export shows IDs, kinds, decisions and counts only. In the human report explain the actual ideas, include minority views, and distinguish a foreman recommendation from stakeholder approval. Compare original and final options blind with target users before claiming an improvement in taste. For a taste-only review leave the factual ledger empty.
