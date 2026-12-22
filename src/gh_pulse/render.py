"""Render a collected report as Markdown using the production report layout.

Only deterministic fields are emitted. Subjective judgments ("能不能用" /
"有没有搞头" / "能不能玩") and daily observations stay explicitly unassessed,
matching the separation of concerns in the original workflow.
"""

from __future__ import annotations

from typing import Any

_UNASSESSED = "未评估（由使用者填写）"


def cell(text: Any) -> str:
    """Escape characters that would break a Markdown table cell."""
    return str(text if text is not None else "未公开").replace("|", "\\|").replace("\n", " ")


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = [
        f"# GitHub 增速最快 Top 30 · {report.get('date', 'YYYY-MM-DD')}",
        "",
        f"> {report.get('window_note', '')}",
        ">",
        f"> {report.get('dedup_note', '')}",
        "",
    ]
    repos = report.get("repos") or []
    if not repos:
        lines.append("本期无新增入选项目（候选池已全部去重或不足目标数）。")
        lines.append("")
    for repo in repos:
        full_name = repo.get("full_name", "")
        lines.extend([
            f"## {repo.get('rank', '?')}. {full_name}",
            "",
            "| 字段 | 值 |",
            "| --- | --- |",
            f"| 链接 | {cell(repo.get('url') or 'https://github.com/' + full_name)} |",
            f"| 数据（近30天新增 Star / Stars / Forks / Open Issues / 存活天数） | "
            f"{cell(repo.get('monthly_new_stars'))} / {cell(repo.get('stars'))} / "
            f"{cell(repo.get('forks'))} / {cell(repo.get('open_issues'))} / "
            f"{cell(repo.get('age_days'))} |",
            f"| 技术 | {cell(repo.get('language'))} |",
            f"| 活跃（最后推送） | {cell(repo.get('pushed_at'))} |",
            f"| 定位 | {cell(repo.get('description'))} |",
            f"| 能不能用 | {_UNASSESSED} |",
            f"| 有没有搞头 | {_UNASSESSED} |",
            f"| 能不能玩 | {_UNASSESSED} |",
            "",
        ])
    lines.extend([
        "## 今日观察",
        "",
        "无（本工具只做确定性取数，不生成主观判断）。",
        "",
    ])
    return "\n".join(lines)
