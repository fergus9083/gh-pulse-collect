# gh-pulse-collect

A small Python tool for incremental collection and deduplication of GitHub Trending monthly rankings. Python 3.9+, standard library only, MIT.

I pulled the core out of two scripts I was running: parse the monthly Trending pages, keep the highest "stars this month" for each repo, skip anything already reported, sort, and take the first N. Fetching and parsing are separate, so ranking and dedup can be tested offline with local fixtures.

Install if you want the `gh-pulse` command:

```sh
python3 -m pip install .
```

Or just try it from a checkout, offline, without installing:

```sh
PYTHONPATH=src python3 -m gh_pulse demo
```

`demo` runs against the sample files in `examples/fixtures`, doesn't write state, and prints a JSON report to stdout. Names like `example-org/*` and `example-lab/*` are made up, so this output isn't real GitHub data.

For real collection:

```sh
# dry run by default; nothing is written
gh-pulse collect --state state/shown-repos.json --output report.json --markdown report.md --summary

# after checking the report, record the new repos in the dedup ledger
gh-pulse collect --state state/shown-repos.json --output report.json --commit

# render a saved JSON report
gh-pulse render --input report.json --output report.md
```

`gh-pulse collect --help` lists the rest of the flags (`--offline`, `--fixtures`, `--target`, `--strict`, `--pages`, `--gh-enrich`, etc.). Online mode only reads public `https://github.com/trending` pages and validates redirects; no API token is needed and it never writes anything on GitHub. The state file is written via a temp file and `os.replace`, so an interrupted run won't corrupt it.

For CI or offline use, pass `--offline --fixtures examples/fixtures`. If `pip` can't fetch a build backend, skip installing and run `PYTHONPATH=src python3 -m gh_pulse ...` directly.

Lint and tests:

```sh
python3 -m compileall -q src tests scripts
python3 scripts/lint.py
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

GitHub Actions runs the same commands on Python 3.10 / 3.12 / 3.13 (`.github/workflows/ci.yml`).

MIT — see [LICENSE](LICENSE).
