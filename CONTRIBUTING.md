# Contributing

Thanks for helping improve `gh-pulse-collect`. This project is small and deliberately dependency-free.

## Ground rules

- Keep runtime code standard-library only and compatible with Python 3.9+.
- Never add real repository data, personal paths, credentials, tokens, internal IPs or private hostnames to code, tests or fixtures. All fixtures must be synthetic (`example-org/*`, `example-lab/*`).
- Keep network access read-only and limited to public GitHub Trending; no stars, follows, comments, issues or other write actions.
- Do not fabricate popularity metrics or claim the tool produces subjective judgments.

## Local workflow

```sh
python3 -m compileall -q src tests scripts
python3 scripts/lint.py
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m gh_pulse demo --summary
```

All four must pass before opening a pull request. CI runs the same commands; no third-party packages are needed.

## Adding a fixture or changing the parser

GitHub Trending HTML is not a stable API. If you update selectors in `src/gh_pulse/parser.py`, add a matching synthetic HTML sample in `tests/` that demonstrates both the new markup and the failure/skip behavior. Prefer `FixtureFetcher` over live HTTP in tests.

## Proposals and patches

- For bugs, use the bug report template and include Python version, command, redacted output and a minimal synthetic reproducer.
- For behavior changes, open an issue first so the ranking/dedup contract stays stable.
- Pull requests should describe the real problem solved, list the verification commands and results, and fill in the PR template's privacy checklist.
