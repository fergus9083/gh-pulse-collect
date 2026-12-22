# Changelog

## 0.1.0 - 2026-12-22

First release.

- Parser and ranking merge for GitHub Trending monthly pages (`parse_trending`, `merge_items_with_pages`).
- `DedupStore` with a versioned JSON ledger and atomic writes.
- `collect` with `--dry-run` / `--commit`, `--strict`, per-page error isolation, and optional metadata from local snapshots or read-only `gh api`.
- `demo` and `render` commands, local fixtures, and a dependency-free lint/test script.
- CI, MIT license, contributing guide, and issue/PR templates.
