# Contributing

Start with a small example of the behavior you want to change. Include expected and actual results, then add an offline test. Keep the runtime dependency-free and document any new flags or provider assumptions.

Run `python3 -B -m unittest discover -s tests -v` and `python3 skills/review-with-jury/scripts/jury.py demo` before opening a pull request. Use synthetic fixtures. Never include accounts, real run directories, provider transcripts, credentials or machine paths. Keep the offline demo, plan and installer free of model calls.

If you change the bundled files, update the installer's allowlist. Explain trade-offs affecting evidence quality, permissions or cost.
