"""Tests for the atomic, case-insensitive dedup store."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from gh_pulse.models import TrendingItem
from gh_pulse.state import STATE_SCHEMA, DedupStore, StateError


class DedupStoreTests(unittest.TestCase):
    def test_missing_state_loads_empty_and_commit_is_atomic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "shown-repos.json"
            store = DedupStore(path)
            self.assertEqual(store.load(), [])
            self.assertEqual(store.commit(["Org/Alpha", "org/alpha", "ORG/BETA"]), 2)
            self.assertEqual(store.load(), ["org/alpha", "org/beta"])
            self.assertEqual(store.commit(["ORG/ALPHA"]), 0)
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["schema_version"], STATE_SCHEMA)
            self.assertEqual(data["reported"], ["org/alpha", "org/beta"])
            # No temporary files left behind.
            self.assertEqual([p.name for p in path.parent.iterdir()], ["shown-repos.json"])

    def test_select_new_respects_ranking_and_exclusion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = DedupStore(Path(tmp) / "shown.json")
            store.commit(["ORG/OLD"])
            items = [
                TrendingItem("org/old", 9999),
                TrendingItem("org/zeta", 200),
                TrendingItem("org/beta", 500),
                TrendingItem("org/alpha", 500),
            ]
            chosen = store.select_new(items, target=2)
            self.assertEqual([i.full_name for i in chosen], ["org/alpha", "org/beta"])
            self.assertEqual(store.select_new(items, target=0), [])
            with self.assertRaises(ValueError):
                store.select_new(items, target=-1)

    def test_invalid_state_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "shown.json"
            path.write_text("{bad json", encoding="utf-8")
            with self.assertRaises(StateError):
                DedupStore(path).load()
            path.write_text('{"schema_version": 99, "reported": []}', encoding="utf-8")
            with self.assertRaises(StateError):
                DedupStore(path).load()
            path.write_text('{"reported": "not-a-list"}', encoding="utf-8")
            with self.assertRaises(StateError):
                DedupStore(path).load()


if __name__ == "__main__":
    unittest.main()
