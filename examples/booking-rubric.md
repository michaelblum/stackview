# Event booking acceptance criteria

- An event with ten free seats accepts a request for exactly ten. Larger requests fail without changing inventory.
- Repeating a successful request with the same request ID must return the same reservation.
- A cancellation restores the seats exactly once. Two concurrent bookings must never oversell.
- A hold expires at the published UTC timestamp regardless of viewer location.
- Reject zero or negative quantities on the server. A refresh must preserve a confirmed reservation.

For each finding supply the preconditions, request sequence, expected inventory, observed inventory and the smallest test that would catch the error. Distinguish a demonstrated violation from a UX hypothesis.
