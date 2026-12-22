"""Tests for pure trending HTML parsing and candidate merging."""

from __future__ import annotations

import unittest

from gh_pulse.parser import merge_items, merge_items_with_pages, parse_trending, rank_unique_items
from gh_pulse.models import TrendingItem

from helpers import article, trending_page


class ParseTrendingTests(unittest.TestCase):
    def test_parses_fields_and_comma_numbers(self) -> None:
        html = trending_page([
            article(
                "Example-Org/Cool_Tool",
                1240,
                stars=9800,
                language="TypeScript",
                description="A <b>synthetic</b> &amp; safe tool | demo",
            )
        ])
        items = parse_trending(html)
        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item.full_name, "Example-Org/Cool_Tool")
        self.assertEqual(item.monthly_new_stars, 1240)
        self.assertEqual(item.stars_hint, 9800)
        self.assertEqual(item.language_hint, "TypeScript")
        self.assertEqual(item.description, "A synthetic & safe tool | demo")

    def test_skips_malformed_rows_and_missing_growth(self) -> None:
        html = trending_page([
            '<article class="Box-row"><h2><a href="/org/no-growth"></a></h2></article>',
            article("org/too/many/slashes", 100),
            article("bad name/repo", 100),
            article("org/valid", 42),
        ])
        items = parse_trending(html)
        self.assertEqual([i.full_name for i in items], ["org/valid"])
        self.assertEqual(items[0].monthly_new_stars, 42)

    def test_empty_page_and_duplicate_within_page(self) -> None:
        self.assertEqual(parse_trending("<html><body>no rows</body></html>"), [])
        html = trending_page([
            article("Org/Repo", 100),
            article("ORG/REPO", 250),
        ])
        items = parse_trending(html)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].monthly_new_stars, 250)

    def test_merge_keeps_max_growth_and_records_page(self) -> None:
        pages = {
            "": trending_page([article("org/alpha", 100), article("org/beta", 300)]),
            "python": trending_page([article("ORG/ALPHA", 400)]),
            "rust": trending_page([article("org/beta", 300)]),
        }
        merged = merge_items_with_pages(pages)
        self.assertEqual(merged["org/alpha"][0].monthly_new_stars, 400)
        self.assertEqual(merged["org/alpha"][1], "python")
        # Equal growth keeps the first page ("all" precedes "rust").
        self.assertEqual(merged["org/beta"][1], "all")
        self.assertEqual(len(merge_items(pages)), 2)

    def test_rank_unique_items_is_deterministic_on_ties(self) -> None:
        items = [
            TrendingItem("org/zeta", 100),
            TrendingItem("org/Alpha", 100),
            TrendingItem("org/beta", 500),
        ]
        ranked = rank_unique_items(items)
        self.assertEqual([i.full_name for i in ranked], ["org/beta", "org/Alpha", "org/zeta"])


if __name__ == "__main__":
    unittest.main()
