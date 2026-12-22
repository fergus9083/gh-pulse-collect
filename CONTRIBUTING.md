# Contributing

Patches and bug reports are welcome. Runtime code stays on the Python 3.9+ standard library.

Before opening a PR, run:

```sh
python3 -m compileall -q src tests scripts
python3 scripts/lint.py
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m gh_pulse demo --summary
```

GitHub Trending HTML changes now and then. If you touch `src/gh_pulse/parser.py`, add a small fake HTML sample in `tests/` for the new markup and for the skip/error case, so tests don't need live HTTP.

For a bug report, include your Python version, the command you ran, and trimmed output with local paths removed. For behavior changes, open an issue first so we can agree on the ranking and dedup rules. Please don't add real repo data, credentials, personal paths or internal IPs to code, tests or fixtures — use made-up names like `example-org/*` in examples.
