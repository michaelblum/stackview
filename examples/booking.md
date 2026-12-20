# Why the final count changed

This is a fictional reservation system. The supplied [brief](booking-brief.md) demonstrates a single boundary case. The wider demonstration uses a scripted [ledger](../skills/review-with-jury/references/demo.csv) with the following imagined test results. It is a teaching example, not a benchmark.

| Claim | Test | What happened | Disposition |
| --- | --- | --- | --- |
| F01 | T01 | A group of ten cannot book ten available seats. | Keep |
| F02 | T02 | Replaying the same request deducts inventory twice. | Keep |
| F03 | T03 | A cancelled reservation still consumes capacity. | Keep |
| F04 | T04 | All three reviewers expected the server to accept zero. The server rejected it. | Drop |
| F05 | T05 | A sequential replay looked safe. Two simultaneous requests later oversold the event. | Restore |
| F06 | T06 | Testing the cancellation claim exposed a UTC conversion error. | Add |
| F07 | User study pending | A warning may confuse users. No observational evidence yet. | Open |
| F08 | T08 | A refresh restored the reservation correctly. | Drop |

A and C tie for the strongest solo result. Pooling adds two verified findings beyond either one. Checking exchanges F05 for F06. The final challenge recovers F05. Treating the earlier failure to reproduce F05 as a reason to close it would have lost a critical finding.

[Generated scorecard](scorecard.md) · [Acceptance criteria](booking-rubric.md)
