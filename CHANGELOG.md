# Changelog

All notable changes to this project will be documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-22

### Added

- Pure `parse_trending` / `merge_items_with_pages` HTML parser with deterministic max-growth merging across trending pages.
- `DedupStore` with case-insensitive `reported` ledger, versioned JSON schema and atomic `os.replace` writes.
- `collect` pipeline preserving the production ranking contract (`-monthly_new_stars`, canonical name tie-break), per-page error isolation, `--strict`, `--dry-run` / `--commit`, and optional metadata enrichment from offline snapshots or read-only `gh api`.
- `FixtureFetcher`, `HTTPFetcher` with public GitHub Trending allowlist and redirect validation, `demo` command, `render` Markdown output.
- Zero-dependency stdlib linter/privacy guard (`scripts/lint.py`) with synthetic self-tests and GitHub Actions CI (lint + 19 unit tests + offline smoke test).
- Synthetic offline fixtures, MIT license, contributing guide, issue/PR templates and publication checklist.
