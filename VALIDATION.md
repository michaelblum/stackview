# Validation

Run from the root with Python 3.10 or newer.

```sh
python3 -B -m unittest discover -s tests -v
python3 skills/review-with-jury/scripts/jury.py demo
python3 tools/install.py --dry-run
```

The suite uses temporary folders, synthetic evidence and isolated process doubles. It covers config precedence, budgets, native reservations, manual receipts, rubric timing, concurrency, session reuse, duplicate dispatch, failed turns, cancellation, reporting and installer behavior. POSIX executable fixtures are skipped on Windows. No credentials are required.

These checks do not establish provider authentication, pricing, support for a particular model, permission enforcement or live browser behavior. Use plan with trusted help probes on the target machine. Never use a real prompt as a preflight. Live trials are separate, may incur costs and require explicit authorization.

To evaluate the method, predefine a task and independent truth labels, retain each solo judgment before debate, and use the same labels for every stage. Measure confirmed gains, lost issues, remaining uncertainty, and wall time across several runs. Report inconclusive results.

The v0.2 tests also exercise critic independence, dissent and privacy, native turn correlation, changes in provider schemas and counters, zero-size metadata records, stale or conflicting supplements, tiered pricing boundaries, documentation outages and guided selection. CI uses local fixtures. For an optional online smoke test run discover first, inspect paths, then run discover --probe --docs. Check model and effort choices against the host before authorizing dispatch.

Version 0.3 adds cache expiry, executable replacement, offline degradation, model and effort changes, private route learning, handoffs, adaptive and solo assignments, meter parsing and accounting fixtures. A regression test distinguishes the specific Antigravity default directory warning from model fallback and permission failures.

For live validation, freeze a synthetic answer key, capture start and end readings and compare receipt handles across steps. Record excluded seats and elapsed time. Validate adapter fixes in a fresh run with a different fixture. Do not replay an uncertain dispatch. Internal teams count as a single seat and their composition may be unknown.

Version 0.4 tests billing profile validation, stale saves, local request checks, mixed pricing, portable template rendering and installation. For a manual smoke test, use a new temporary directory and pass `rates --billing FILE` with a nonexistent file there. Try different scenarios and cancel a save. Verify that no profile exists until you confirm. Reload after saving, then export to a new private HTML file with `--out`. No live provider session is needed.

### Public visual assets

- [ ] Compare the release candidate with every image in `docs/images/`, including linked full views, README crops and the chart GIF. Regenerate affected assets when tabs, labels, layout, controls or behavior change.
- [ ] Render the candidate with an isolated home and fictional receipts, meters and activity. Use only `examples/checkout-demo.json` for the transcript demo. Confirm the repeat and error appear at events 3 and 4.
- [ ] Personally inspect the rendered pixels at README size and full size. Check the navigation includes Analyst, text is legible, controls are complete and no private data or paths appear. Check image metadata before staging.
- [ ] Watch the GIF loop through provider selection, range dragging, panning, hover and reset. Check the cursor stays aligned, tooltips fit and the still alternative is current.
- [ ] After pushing, verify the rendered GitHub README, linked full views and example download. Record the revision and the views checked.

### Stackview release checks

Install all three skills under a temporary directory with `--with-router --with-analyst`. Run the installed Analyst against an isolated home. Test transcript consent with synthetic events and verify that no raw text enters the brief, notebook or network requests. Compare the Review with Jury and Route Work exports using `dashboard --out` with an isolated home. Check grouped, line, stacked and table settings across reloads, dark and light appearance, narrow screens, a single active period, missing counters and filters with no tasks. Open an insight and verify the selected evidence against the underlying records. Confirm the ZIPs include the SVG, the unrendered template and the license notices, and exclude generated activity and preferences.

For receipt recovery, check preview isolation, duplicate rollout rejection, cumulative cache totals, unchanged existing measurements and a second apply with no additions. For forecasts, test early depletion, positive headroom, flat samples, partial history, refills and expired resets. Use synthetic data for tests and packaging.

Version 0.6 tests cover concurrent progress, expiry, private runs, category overrides and preserving receipts. Install Node.js to include the JavaScript checks for chart selection, missing measurements, gaps and category filtering. The runtime uses the browser’s built-in JavaScript engine. For a manual check, open the local dashboard with a disposable home, watch a synthetic assignment change state, then verify that closing removes it from active work. Use only synthetic fixtures for public screenshots.

Version 0.6.1 adds checks for provider selection, stale billing updates, comparison totals, profile removal and usage continuity. To exercise the browser controls, use an isolated home with fictional billing profiles and usage readings. Verify that including a provider again restores its draft, cancelling a removal leaves the profile intact and disabling a provider preserves its billing and history files.

Version 0.7.0 covers account isolation, legacy history, stale edits, login confirmation, active work and balancing eligibility. With a disposable home, add a second account, select it, save separate rates and switch back. Verify that the original billing and usage files remain byte-for-byte identical. Archive and restore the second account. Check that Review with Jury and Route Work report the same selections with their `connections` commands. Use synthetic meter readings to test reset boundaries and group exclusions.

Version 0.7.1 adds theme contrast and Trends regression tests. Use Node.js to run the disclosure test. In the browser, check hover and keyboard focus for allowance rows, billing modes and the Run costs toggle in both themes. Expand a window, verify its reset and history, and check navigation on a narrow screen. Test Run costs with and without a saved run.

Before releasing visual changes, inspect rendered screenshots from the packaged dashboard with synthetic data. Check both themes at 375, 730 and 1100 pixels, including expanded filters, narrow plan fields and Settings. Inspect the space on both sides of dropdown labels and between chevrons and borders. Exercise hover, keyboard focus, selection, empty and populated views. Record which views were inspected visually and which received only code review. Use the browser’s native controls in forced-colors mode.

### Interactive allowance history

Run the Node-backed tests in test_rates.py. Render synthetic readings in both themes and inspect desktop and narrow screenshots. Try sparse, flat and changing histories. Drag both handles and pan the selection, then check arrow keys, Home, End and full history. Compare uneven timestamps and distinct provider resets. Confirm that the tooltip identifies estimates and prior samples. Check for clipped labels and horizontal overflow after resizing. Verify that unchanged scenarios have no comparison chart, single-stage runs have no stage selector and incomplete receipts have no cost-share ring.
