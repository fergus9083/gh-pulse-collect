"""Command-line interface for gh-pulse-collect."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from .collector import CollectOptions, CollectionError, TRENDING_PATHS, collect
from .render import render_markdown
from .sources import (
    FetchError,
    FixtureFetcher,
    GHEnricher,
    HTTPFetcher,
    SnapshotEnricher,
    load_snapshot_index,
)
from .state import DedupStore, StateError


def _bundled_examples() -> Path:
    """Locate the `examples/` directory without hardcoding any host path."""
    candidates = [
        Path(__file__).resolve().parents[2] / "examples",
        Path.cwd() / "examples",
    ]
    for path in candidates:
        if (path / "fixtures" / "trending").is_dir():
            return path
    raise FetchError("找不到 examples/fixtures; 请显式传入 --fixtures <目录>")


def _summary(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "ok": True,
        "dry_run": report["dry_run"],
        "source": report["source"],
        "candidate_count": report["candidate_count"],
        "count": len(report["repos"]),
        "new_reported_count": report["new_reported_count"],
        "top_increment": report["top_increment"],
        "failed_pages": report["failed_pages"],
    }


def _write_text(text: str, destination: str | None) -> None:
    if destination and destination != "-":
        path = Path(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text if text.endswith("\n") else text + "\n")


def _emit(
    report: dict[str, Any], *, output: str | None, markdown: str | None, summary: bool
) -> None:
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if output and output != "-":
        _write_text(payload, output)
    else:
        sys.stdout.write(payload + "\n")
    if markdown:
        _write_text(render_markdown(report), markdown)
    if summary:
        print(json.dumps(_summary(report), ensure_ascii=False), file=sys.stderr)


def _build_enricher(args: argparse.Namespace, fixtures_dir: Path | None) -> SnapshotEnricher | None:
    if args.gh_enrich:
        return SnapshotEnricher(GHEnricher(timeout=args.timeout).enrich)
    snapshot_dir = Path(args.enrich_from) if args.enrich_from else (
        fixtures_dir / "snapshots" if fixtures_dir else None
    )
    if snapshot_dir is not None:
        return SnapshotEnricher(load_snapshot_index(snapshot_dir))
    return None


def _parse_pages(raw: str | None) -> Sequence[str]:
    if not raw:
        return TRENDING_PATHS
    return tuple(p.strip() for p in raw.split(",") if p.strip())


def _add_common_collect_args(
    parser: argparse.ArgumentParser, *, include_state: bool = True
) -> None:
    parser.add_argument("--target", type=int, default=30, help="最多入选多少个新项目")
    parser.add_argument("--date", default=None, help="报告日期 YYYYMMDD（默认取本地当天）")
    if include_state:
        parser.add_argument("--state", default="state/shown-repos.json", help="去重库 JSON 路径")
    parser.add_argument("--output", default=None, help="完整报告 JSON 输出路径（默认写 stdout）")
    parser.add_argument("--markdown", default=None, help="同时渲染 Markdown 到该路径")
    parser.add_argument("--strict", action="store_true", help="任一 trending 页失败即报错退出")
    parser.add_argument("--pages", default=None, help="覆盖 trending 语言页列表，逗号分隔")
    parser.add_argument("--summary", action="store_true", help="向 stderr 输出一行 JSON 摘要")


def _cmd_collect(args: argparse.Namespace) -> int:
    if args.dry_run and args.commit:
        raise FetchError("--dry-run 与 --commit 不能同时使用")
    if args.source == "http" and args.offline:
        raise FetchError("--offline 不能与 --source http 同时使用；离线请用默认 --source 或 --fixtures")

    source = "fixtures" if args.offline or args.fixtures or args.source == "fixtures" else "http"
    fixtures_dir = Path(args.fixtures) if args.fixtures else (
        Path("examples/fixtures") if source == "fixtures" else None
    )
    if source == "fixtures" and fixtures_dir is None:
        raise FetchError("离线采集需要 --fixtures <目录>")
    if source == "fixtures" and fixtures_dir is not None and not fixtures_dir.is_dir():
        raise FetchError(f"夹具目录不存在: {fixtures_dir}")

    fetcher = (
        FixtureFetcher(fixtures_dir) if source == "fixtures" else HTTPFetcher(timeout=args.timeout)
    )
    store = DedupStore(Path(args.state))
    enricher = _build_enricher(args, fixtures_dir)
    options = CollectOptions(
        target=args.target,
        date=args.date,
        pages=_parse_pages(args.pages),
        strict=args.strict,
        dry_run=not args.commit,
        source_label=source,
    )
    report = collect(fetcher, store, enricher=enricher, options=options)
    _emit(report, output=args.output, markdown=args.markdown, summary=args.summary)
    return 0


def _cmd_demo(args: argparse.Namespace) -> int:
    examples = _bundled_examples()
    fetcher = FixtureFetcher(examples / "fixtures")
    store = DedupStore(examples / "state" / "shown-repos.json")
    enricher = SnapshotEnricher(load_snapshot_index(examples / "fixtures" / "snapshots"))
    options = CollectOptions(
        target=args.target,
        date=args.date,
        strict=True,
        dry_run=True,
        source_label="fixtures",
    )
    report = collect(fetcher, store, enricher=enricher, options=options)
    _emit(report, output=args.output, markdown=args.markdown, summary=args.summary)
    return 0


def _cmd_render(args: argparse.Namespace) -> int:
    if args.input and args.input != "-":
        raw = Path(args.input).read_text(encoding="utf-8")
    else:
        raw = sys.stdin.read()
    try:
        report = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise FetchError(f"报告 JSON 解析失败: {exc}") from exc
    if not isinstance(report, dict):
        raise FetchError("报告 JSON 顶层须为对象")
    _write_text(render_markdown(report), args.output)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gh-pulse",
        description="Deterministic, offline-testable incremental collector for GitHub Trending.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="一条命令离线跑通（合成夹具、不写状态）")
    _add_common_collect_args(demo, include_state=False)
    demo.set_defaults(func=_cmd_demo)

    collect_p = sub.add_parser("collect", help="采集并去重；默认 dry-run，加 --commit 才写回状态")
    _add_common_collect_args(collect_p)
    collect_p.add_argument("--source", choices=("http", "fixtures"), default=None)
    collect_p.add_argument("--offline", action="store_true", help="等价于 --source fixtures")
    collect_p.add_argument("--fixtures", default=None, help="离线夹具根目录")
    collect_p.add_argument("--enrich-from", default=None, help="JSON 元数据快照目录")
    collect_p.add_argument("--gh-enrich", action="store_true", help="用只读 `gh api` 补元数据")
    collect_p.add_argument("--timeout", type=int, default=30, help="HTTP / gh 超时秒数")
    collect_p.add_argument("--commit", action="store_true", help="将本次入选项目写入去重库")
    collect_p.add_argument("--dry-run", action="store_true", help="只读不写（默认行为）")
    collect_p.set_defaults(func=_cmd_collect)

    render = sub.add_parser("render", help="把报告 JSON 渲染为 Markdown")
    render.add_argument("--input", default="-", help="报告 JSON 路径（默认 stdin）")
    render.add_argument("--output", default="-", help="Markdown 输出路径（默认 stdout）")
    render.set_defaults(func=_cmd_render)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (CollectionError, StateError, FetchError, ValueError, OSError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
