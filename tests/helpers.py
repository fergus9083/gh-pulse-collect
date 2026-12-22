"""Shared fixture builders for unit tests (no external dependencies)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def article(
    full_name: str,
    growth: int,
    *,
    stars: int = 100,
    language: str = "Python",
    description: str = "synthetic fixture repository",
) -> str:
    return (
        '<article class="Box-row">\n'
        f'  <h2 class="h3 lh-condensed"><a href="/{full_name}">{full_name}</a></h2>\n'
        f'  <p class="col-9 color-fg-muted my-1 pr-4">{description}</p>\n'
        f'  <span itemprop="programmingLanguage">{language}</span>\n'
        f'  <a href="/{full_name}/stargazers"><svg></svg> {stars:,}</a>\n'
        f'  <span class="d-inline-block float-sm-right">{growth:,} stars this month</span>\n'
        '</article>'
    )


def trending_page(items: list[str]) -> str:
    body = "\n".join(items)
    return f'<!doctype html><html><body><div class="Box">{body}</div></body></html>'


def make_fixture_tree(
    root: Path,
    pages: dict[str, str],
    *,
    snapshots: dict[str, dict[str, Any]] | None = None,
    state: dict[str, Any] | None = None,
) -> Path:
    from gh_pulse.sources import fixture_filename

    trending_dir = root / "trending"
    trending_dir.mkdir(parents=True, exist_ok=True)
    for page, html in pages.items():
        (trending_dir / fixture_filename(page)).write_text(html, encoding="utf-8")
    snap_dir = root / "snapshots"
    snap_dir.mkdir(parents=True, exist_ok=True)
    for full_name, data in (snapshots or {}).items():
        (snap_dir / f"{full_name.replace('/', '__')}.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8"
        )
    if state is not None:
        state_path = root / "shown-repos.json"
        state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    return root
