"""Pure HTML parsing and candidate merging for GitHub Trending pages.

The regular expressions follow the field names used on GitHub's public
`https://github.com/trending?since=monthly` pages. Parsing is isolated from
network I/O so every behavior can be verified with local fixtures.
"""

from __future__ import annotations

import html
import re
from typing import Iterable

from .models import TrendingItem, canonical_name

_ARTICLE_RE = re.compile(r'<article class="Box-row".*?</article>', re.S)
_REPO_RE = re.compile(r'<h2[^>]*>\s*<a[^>]*href="/([^"]+)"')
_GROWTH_RE = re.compile(r"([\d,]+)\s+stars this month")
_STARS_RE = re.compile(r'href="/[^"]+/stargazers"(.*?)</a>', re.S)
_DESC_RE = re.compile(r'<p class="col-9 color-fg-muted my-1 pr-4">(.*?)</p>', re.S)
_LANG_RE = re.compile(r'itemprop="programmingLanguage"[^>]*>(.*?)</span>', re.S)
_TAG_RE = re.compile(r"<[^>]+>")
_VALID_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def is_valid_repo_name(full_name: str) -> bool:
    """Reject anything that is not exactly `owner/repo` with safe segments."""
    if full_name.count("/") != 1 or not _VALID_NAME_RE.match(full_name):
        return False
    return all(segment not in (".", "..") for segment in full_name.split("/"))


def _text(raw: str) -> str:
    return " ".join(html.unescape(_TAG_RE.sub(" ", raw)).split())


def parse_trending(page_html: str) -> list[TrendingItem]:
    """Parse trending articles into items; skip malformed rows silently.

    GitHub's markup is not a stable public API. A page that fails to yield any
    recognizable row produces an empty list, which the collector treats as a
    failed page instead of silently accepting a broken snapshot.
    """
    rows: dict[str, TrendingItem] = {}
    for article in _ARTICLE_RE.findall(page_html):
        repo_match = _REPO_RE.search(article)
        growth_match = _GROWTH_RE.search(article)
        if not repo_match or not growth_match:
            continue
        full_name = html.unescape(repo_match.group(1)).strip().strip("/")
        if not is_valid_repo_name(full_name):
            continue

        stars = 0
        stars_match = _STARS_RE.search(article)
        if stars_match:
            after_svg = stars_match.group(1).rsplit("</svg>", 1)[-1]
            nums = re.findall(r"([\d,]+)", after_svg)
            if nums:
                stars = int(nums[0].replace(",", ""))

        desc_match = _DESC_RE.search(article)
        lang_match = _LANG_RE.search(article)
        item = TrendingItem(
            full_name=full_name,
            monthly_new_stars=int(growth_match.group(1).replace(",", "")),
            stars_hint=stars,
            description=_text(desc_match.group(1)) if desc_match else "",
            language_hint=_text(lang_match.group(1)) if lang_match else None,
        )
        key = canonical_name(full_name)
        if key not in rows or item.monthly_new_stars > rows[key].monthly_new_stars:
            rows[key] = item
    return list(rows.values())


def merge_items_with_pages(pages: dict[str, str]) -> dict[str, tuple[TrendingItem, str]]:
    """Merge parsed pages, keeping the highest monthly growth per repository.

    Returns canonical name -> (item, winning page). Page iteration order is
    explicit (caller supplies an ordered mapping), and ties keep the first
    occurrence, so results are deterministic offline.
    """
    pool: dict[str, tuple[TrendingItem, str]] = {}
    for page, page_html in pages.items():
        for item in parse_trending(page_html):
            key = canonical_name(item.full_name)
            if key not in pool or item.monthly_new_stars > pool[key][0].monthly_new_stars:
                pool[key] = (item, page or "all")
    return pool


def merge_items(pages: dict[str, str]) -> list[TrendingItem]:
    return [item for item, _ in merge_items_with_pages(pages).values()]


def item_sort_key(item: TrendingItem) -> tuple[int, str]:
    """Rank by monthly new stars descending, then canonical name ascending."""
    return (-item.monthly_new_stars, canonical_name(item.full_name))


def rank_unique_items(items: Iterable[TrendingItem]) -> list[TrendingItem]:
    return sorted(items, key=item_sort_key)
