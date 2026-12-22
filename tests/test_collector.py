"""End-to-end collector tests against local fixtures and injectable sources."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from gh_pulse.collector import CollectionError, CollectOptions, collect
from gh_pulse.sources import (
    FetchError,
    FixtureFetcher,
    GHEnricher,
    SnapshotEnricher,
    load_snapshot_index,
)
from gh_pulse.state import DedupStore

from helpers import article, make_fixture_tree, trending_page

NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)


class CollectorTests(unittest.TestCase):
    def test_dry_run_dedup_rank_and_snapshot_enrichment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_fixture_tree(
                root / "fixtures",
                {
                    "": trending_page([
                        article("org/alpha", 500),
                        article("org/seen", 9000),
                    ]),
                    "python": trending_page([article("org/beta", 300)]),
                },
                snapshots={
                    "org/alpha": {
                        "stargazers_count": 4200,
                        "forks_count": 180,
                        "open_issues_count": 7,
                        "created_at": "2026-06-01T00:00:00Z",
                        "pushed_at": "2026-12-20T00:00:00Z",
                        "language": "Python",
                        "description": "synthetic alpha",
                    }
                },
            )
            state_path = root / "state.json"
            state_path.write_text(
                json.dumps({"schema_version": 1, "reported": ["ORG/SEEN"]}), encoding="utf-8"
            )
            store = DedupStore(state_path)
            options = CollectOptions(
                target=30,
                date="20261222",
                pages=("", "python"),
                dry_run=True,
                source_label="fixtures",
                now=NOW,
            )
            report = collect(
                FixtureFetcher(root / "fixtures"),
                store,
                enricher=SnapshotEnricher(load_snapshot_index(root / "fixtures" / "snapshots")),
                options=options,
            )
            self.assertEqual(report["candidate_count"], 3)
            self.assertEqual(report["failed_pages"], 0)
            self.assertEqual([r["full_name"] for r in report["repos"]], ["org/alpha", "org/beta"])
            self.assertEqual(report["repos"][0]["stars"], 4200)
            self.assertEqual(report["repos"][0]["forks"], 180)
            self.assertEqual(report["repos"][0]["age_days"], 204)
            self.assertEqual(report["repos"][0]["source_page"], "all")
            self.assertIsNone(report["repos"][1]["created_at"])
            self.assertEqual(report["repos"][1]["stars"], 100)
            self.assertIn("合成夹具", report["window_note"])
            self.assertEqual(
                json.loads(state_path.read_text(encoding="utf-8"))["reported"], ["ORG/SEEN"]
            )

            # Commit writes state exactly once; second run dedups everything.
            report2 = collect(
                FixtureFetcher(root / "fixtures"),
                store,
                options=CollectOptions(
                    target=30,
                    pages=("", "python"),
                    dry_run=False,
                    source_label="fixtures",
                    now=NOW,
                ),
            )
            self.assertEqual(report2["new_reported_count"], 2)
            self.assertEqual(store.load(), ["org/seen", "org/alpha", "org/beta"])
            report3 = collect(
                FixtureFetcher(root / "fixtures"),
                DedupStore(state_path),
                options=CollectOptions(target=30, pages=("", "python"), dry_run=True, now=NOW),
            )
            self.assertEqual(report3["repos"], [])
            self.assertEqual(report3["top_increment"], None)

    def test_partial_page_failure_and_strict_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_fixture_tree(root / "fixtures", {"": trending_page([article("org/only", 50)])})
            store = DedupStore(root / "state.json")
            report = collect(
                FixtureFetcher(root / "fixtures"),
                store,
                options=CollectOptions(pages=("", "python", "rust"), dry_run=True, now=NOW),
            )
            self.assertEqual(report["failed_pages"], 2)
            self.assertEqual(len(report["repos"]), 1)
            self.assertEqual(len(report["failures"]), 2)
            self.assertIn("部分页面采集失败", report["window_note"])
            with self.assertRaises(CollectionError):
                collect(
                    FixtureFetcher(root / "fixtures"),
                    store,
                    options=CollectOptions(
                        pages=("", "python"), strict=True, dry_run=True, now=NOW
                    ),
                )
            with self.assertRaises(CollectionError):
                collect(
                    FixtureFetcher(root / "fixtures"),
                    store,
                    options=CollectOptions(pages=("python",), dry_run=True, now=NOW),
                )

    def test_gh_enricher_uses_injected_runner_and_isolates_errors(self) -> None:
        enricher = GHEnricher(runner=lambda args: json.dumps({"stargazers_count": 77}))
        self.assertEqual(enricher.enrich("org/repo")["stargazers_count"], 77)
        with self.assertRaises(FetchError):
            enricher.enrich("../invalid-name")
        with self.assertRaises(FetchError):
            GHEnricher(runner=lambda args: "not json").enrich("org/repo")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_fixture_tree(root / "fixtures", {"": trending_page([article("org/only", 50)])})
            def fail(_args: list[str]) -> str:
                raise FetchError("offline")

            bad = SnapshotEnricher(GHEnricher(runner=fail).enrich)
            report = collect(
                FixtureFetcher(root / "fixtures"),
                DedupStore(root / "state.json"),
                enricher=bad,
                options=CollectOptions(pages=("",), dry_run=True, now=NOW),
            )
            self.assertEqual(report["repos"][0]["stars"], 100)
            self.assertEqual(len(report["enrich_failures"]), 1)
            self.assertIn("部分元数据补全失败", report["window_note"])


if __name__ == "__main__":
    unittest.main()
