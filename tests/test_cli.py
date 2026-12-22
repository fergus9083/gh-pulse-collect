"""CLI subprocess tests, exercising the exact commands documented in README."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "gh_pulse", *args],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


class CliTests(unittest.TestCase):
    def test_demo_is_offline_deterministic_and_never_writes_state(self) -> None:
        state = ROOT / "examples" / "state" / "shown-repos.json"
        before = state.read_bytes()
        proc = run_cli("demo", "--summary", "--date", "20261222")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["source"], "fixtures")
        self.assertTrue(report["dry_run"])
        self.assertEqual(report["candidate_count"], 15)
        self.assertEqual(len(report["repos"]), 14)
        self.assertEqual(report["repos"][0]["full_name"], "example-org/pulse-cli")
        self.assertEqual(report["failed_pages"], 0)
        summary = json.loads(proc.stderr.strip().splitlines()[-1])
        self.assertEqual(summary["count"], 14)
        self.assertEqual(state.read_bytes(), before)

    def test_collect_commit_and_dedup_and_render(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "shown.json"
            state.write_bytes((ROOT / "examples" / "state" / "shown-repos.json").read_bytes())
            report_path = Path(tmp) / "report.json"
            md_path = Path(tmp) / "report.md"
            base = [
                "collect", "--offline", "--fixtures", "examples/fixtures",
                "--state", str(state), "--output", str(report_path), "--markdown", str(md_path),
                "--date", "20261222",
            ]
            first = run_cli(*base, "--commit")
            self.assertEqual(first.returncode, 0, first.stderr)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["new_reported_count"], 14)
            self.assertIn("# GitHub 增速最快 Top 30 · 20261222", md_path.read_text(encoding="utf-8"))
            self.assertEqual(len(json.loads(state.read_text(encoding="utf-8"))["reported"]), 16)

            second = run_cli(*base, "--dry-run")
            self.assertEqual(second.returncode, 0, second.stderr)
            second_report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(second_report["repos"], [])

            rendered = run_cli("render", "--input", str(report_path))
            self.assertEqual(rendered.returncode, 0, rendered.stderr)
            self.assertIn("## 今日观察", rendered.stdout)

    def test_invalid_flag_combinations_fail_cleanly(self) -> None:
        self.assertEqual(run_cli("collect", "--dry-run", "--commit").returncode, 1)
        self.assertEqual(run_cli("collect", "--offline", "--source", "http").returncode, 1)
        bad = run_cli("collect", "--offline", "--fixtures", "does-not-exist")
        self.assertEqual(bad.returncode, 1)
        self.assertIn('"ok": false', bad.stderr)


if __name__ == "__main__":
    unittest.main()
