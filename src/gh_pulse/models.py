"""Data models shared by the parser, dedup state and collector."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


def canonical_name(full_name: str) -> str:
    """Normalize a GitHub `owner/repo` identifier for deduplication."""
    return full_name.strip().lower()


@dataclass(frozen=True)
class TrendingItem:
    """One repository row parsed from a GitHub Trending page."""

    full_name: str
    monthly_new_stars: int
    stars_hint: int = 0
    description: str = ""
    language_hint: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RepoRecord:
    """Final selected repository, ranked and optionally enriched."""

    rank: int
    full_name: str
    url: str
    monthly_new_stars: int
    stars: int
    forks: int
    open_issues: int
    created_at: str | None
    age_days: int | None
    pushed_at: str | None
    language: str | None
    description: str
    source_page: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
