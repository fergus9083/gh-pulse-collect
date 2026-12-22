# gh-pulse-collect

**Deterministic, offline-testable incremental collection and deduplication for GitHub Trending monthly rankings.**

> Python 3.9+ · standard library only · MIT · no tokens, no telemetry, no private data

## The problem

If you publish a recurring "fastest-growing GitHub repos" report, three things break in practice:

1. The same repo keeps getting recommended because the dedup ledger lives next to hardcoded machine-specific paths.
2. Parsing and network calls are tangled together, so you cannot test ranking or dedup without live HTTP and `gh` CLI access.
3. A failed language page either kills the whole run or silently pollutes the "reported" state.

`gh-pulse-collect` extracts the deterministic core into a small library and CLI with a pluggable source layer, atomic state writes, per-page error isolation, and bundled synthetic fixtures. It was distilled from two real production scripts (monthly growth ranking + weekly public-repo collection) and preserves their ranking contract: pool across monthly trending pages, keep the highest `stars this month` per repo, exclude already-reported names case-insensitively, sort by `(-monthly_new_stars, canonical_name)`, and take the first N.

**Scope boundary:** this tool emits deterministic numbers and Markdown tables only. Subjective judgments ("usable?" / "worth watching?" / "easy to try?") and editorial observations remain the user's job.

## Install

No runtime dependencies:

```sh
python3 -m pip install .            # or: python3 -m pip install -e .
```

Offline / no build backend available (e.g. `setuptools` not installed): run directly from the checkout with `PYTHONPATH=src`; nothing needs to be installed:

```sh
PYTHONPATH=src python3 -m gh_pulse demo
```

## One command to run

```sh
gh-pulse demo
```

(or `PYTHONPATH=src python3 -m gh_pulse demo` without installing)

This runs **fully offline** against bundled synthetic fixtures, never writes state, prints the full JSON report to stdout, and prints a one-line summary to stderr. Example (first lines):

```json
{
  "generated_at": "2026-12-22T09:30:46.913106+00:00",
  "date": "20261222",
  "window_days": 30,
  "source": "fixtures",
  "window_note": "口径：候选池取 GitHub 官方 trending 月榜（?since=monthly，多语言页按最高月增 Star 去重合并，候选 15 个），使用页面公布的「stars this month」；不做 stars/存活天数推算。去重库 2 条（大小写不敏感）已排除历史项。 注意：本次数据来自合成夹具（离线演示），非真实 GitHub 数据。",
  "candidate_count": 15,
  "failed_pages": 0,
  "dry_run": true,
  "repos": [
    {
      "rank": 1,
      "full_name": "example-org/pulse-cli",
      "monthly_new_stars": 1240,
      "stars": 9800,
      "language": "Python",
      "source_page": "all"
    }
  ],
  "new_reported_count": 14
}
```

All fixture repositories (`example-org/*`, `example-lab/*`) are synthetic; the demo does not make network requests and does not represent real GitHub rankings.

## Real collection (online)

```sh
# Safe default: dry-run, prints report to stdout, does not touch state
gh-pulse collect --state state/shown-repos.json --output report.json --markdown report.md --summary

# Only after reviewing the report, commit newly selected repos to the dedup ledger
gh-pulse collect --state state/shown-repos.json --output report.json --commit

# Render a previously saved JSON report
gh-pulse render --input report.json --output report.md
```

Options:

| Flag | Meaning |
| --- | --- |
| `--source http\|fixtures`, `--offline`, `--fixtures DIR` | Choose public HTTPS trending pages or a local fixture directory |
| `--state FILE` | Dedup ledger (`{"schema_version": 1, "reported": [...]}`), default `state/shown-repos.json` |
| `--commit` / `--dry-run` | Dry-run is the default; `--commit` enables atomic state writes |
| `--target N` | Maximum newly selected repositories (default 30) |
| `--strict` | Fail instead of tolerating partial page errors |
| `--pages a,b,c` | Override the default 10 trending pages |
| `--enrich-from DIR` | Offline JSON metadata snapshots (`owner__repo.json`) |
| `--gh-enrich` | Optional read-only `gh api repos/<owner>/<repo>` metadata enrichment |
| `--markdown FILE` | Also render the production Markdown report layout |

### Offline degradation

When GitHub is unreachable or you want reproducible CI runs, pass `--offline --fixtures examples/fixtures`. The fixture layout is:

```text
examples/fixtures/
  trending/all.html, python.html, ...   # HTML matching GitHub Trending structure
  snapshots/owner__repo.json             # optional metadata (same shape as gh api repos/...)
```

With `--offline`, no network request is made and no `gh` binary is needed. If `pip install .` cannot fetch a build backend offline, use `PYTHONPATH=src python3 -m gh_pulse ...` as shown above.

## Privacy, safety and dependencies

- **Read-only public data:** HTTP access is restricted by an allowlist to `https://github.com/trending` (plus the same-host language pages, with redirect validation). No credentials, cookies, private repos, stars, follows, comments or other write actions.
- **No hardcoded host paths, secrets, real values or internal IPs:** paths default to CWD-relative locations; the lint script enforces this with synthetic self-tests.
- **Dependencies:** runtime — none (Python standard library). CI — none (stdlib `unittest` + `scripts/lint.py`). Optional `dev` extra declares `ruff` (MIT) for maintainers; `setuptools` (MIT/PSF) is used only as the packaging build backend when installing.
- **No bundled binaries:** the repository contains only source, Markdown, YAML and synthetic text fixtures.
- **State safety:** writes use a temporary file in the same directory plus `os.replace`, so an interrupted run cannot corrupt the ledger.

## Development

```sh
python3 -m compileall -q src tests scripts
python3 scripts/lint.py
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m gh_pulse demo --summary
```

`scripts/lint.py` is a zero-dependency linter and privacy guard (syntax, line length, whitespace, unused imports, `eval`/`exec`, credential shapes, host absolute paths, private IPs). GitHub Actions runs the same four commands on Python 3.10 / 3.12 / 3.13; see `.github/workflows/ci.yml`.

## License

MIT — see [LICENSE](LICENSE).
