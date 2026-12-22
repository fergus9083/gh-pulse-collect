"""Tests for deterministic Markdown rendering."""

from __future__ import annotations

import unittest

from gh_pulse.render import cell, render_markdown


class RenderTests(unittest.TestCase):
    def test_escapes_cells_and_emits_unassessed_judgments(self) -> None:
        self.assertEqual(cell("a | b\nc"), "a \\| b c")
        self.assertEqual(cell(None), "未公开")
        report = {
            "date": "20261222",
            "window_note": "合成夹具演示",
            "dedup_note": "已排除历史项",
            "repos": [{
                "rank": 1,
                "full_name": "org/tool",
                "url": "https://github.com/org/tool",
                "monthly_new_stars": 120,
                "stars": 900,
                "forks": 12,
                "open_issues": 3,
                "age_days": 90,
                "language": "Python",
                "pushed_at": "2026-12-20T00:00:00Z",
                "description": "fast | offline",
            }],
        }
        md = render_markdown(report)
        self.assertIn("# GitHub 增速最快 Top 30 · 20261222", md)
        self.assertIn("## 1. org/tool", md)
        self.assertIn("fast \\| offline", md)
        self.assertEqual(md.count("未评估（由使用者填写）"), 3)
        self.assertIn("## 今日观察", md)

    def test_empty_report(self) -> None:
        md = render_markdown({"date": "20261222", "repos": []})
        self.assertIn("本期无新增入选项目", md)


if __name__ == "__main__":
    unittest.main()
