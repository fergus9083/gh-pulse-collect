"""Deterministic, incremental GitHub Trending collection pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Sequence

from .models import RepoRecord, TrendingItem, canonical_name
from .parser import merge_items_with_pages, rank_unique_items
from .sources import Fetcher, FetchError, SnapshotEnricher
from .state import DedupStore

TRENDING_PATHS: tuple[str, ...] = (
    "",
    "python",
    "javascript",
    "typescript",
    "rust",
    "go",
    "c%2B%2B",
    "java",
    "shell",
    "jupyter-notebook",
)


class CollectionError(RuntimeError):
    """Fatal collection error (no candidates, or strict mode with page failures)."""


@dataclass
class CollectOptions:
    target: int = 30
    date: str | None = None
    pages: Sequence[str] = field(default_factory=lambda: TRENDING_PATHS)
    strict: bool = False
    dry_run: bool = True
    source_label: str = "http"
    now: datetime | None = None


def _age_days(created_at: str | None, now: datetime) -> int | None:
    if not created_at:
        return None
    try:
        created = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        return max((now - created).days, 1)
    except ValueError:
        return None


def _int_or(value: Any, fallback: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def _enrich_item(item: TrendingItem, rank: int, data: dict[str, Any], now: datetime) -> RepoRecord:
    full_name = item.full_name
    return RepoRecord(
        rank=rank,
        full_name=full_name,
        url=str(data.get("url") or f"https://github.com/{full_name}"),
        monthly_new_stars=item.monthly_new_stars,
        stars=_int_or(data.get("stargazers_count"), item.stars_hint),
        forks=_int_or(data.get("forks_count"), 0),
        open_issues=_int_or(data.get("open_issues_count"), 0),
        created_at=data.get("created_at"),
        age_days=_age_days(data.get("created_at"), now),
        pushed_at=data.get("pushed_at"),
        language=data.get("language") or item.language_hint,
        description=str(data.get("description") or item.description or "").strip(),
        source_page=str(data.get("source_page") or ""),
    )


def collect(
    fetcher: Fetcher,
    store: DedupStore,
    *,
    enricher: SnapshotEnricher | None = None,
    options: CollectOptions | None = None,
) -> dict[str, Any]:
    """Fetch, merge, dedup, rank, enrich and optionally commit new repositories.

    The ranking contract mirrors the production scripts: candidate pool from
    monthly trending pages (max growth wins across pages), case-insensitive
    exclusion via `shown-repos.json`, sort by `(-monthly_new_stars, name)` and
    take the first `target`.
    """
    opts = options or CollectOptions()
    if opts.target < 0:
        raise ValueError("target 不能为负数")
    now = opts.now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    date = opts.date or now.astimezone().strftime("%Y%m%d")

    pages_map: dict[str, str] = {}
    failures: list[str] = []
    for page in opts.pages:
        try:
            single = fetcher.fetch_trending_pages([page])
            pages_map.update(single)
        except FetchError as exc:
            failures.append(str(exc)[:120])

    merged = merge_items_with_pages(pages_map)
    pool = rank_unique_items(item for item, _ in merged.values())
    if not pool:
        raise CollectionError("trending 月榜采集为空（失败：" + "; ".join(failures) + "）")
    if opts.strict and failures:
        raise CollectionError("严格模式下存在失败的 trending 页面：" + "; ".join(failures))

    shown_before = store.load()
    selected = store.select_new(pool, opts.target)
    enrich_failures: list[str] = []
    repos: list[dict[str, Any]] = []
    for rank, item in enumerate(selected, start=1):
        data: dict[str, Any] = {}
        if enricher is not None:
            try:
                data = enricher.enrich(item.full_name)
            except FetchError as exc:
                enrich_failures.append(str(exc)[:120])
                data = {}
        page_of = merged.get(canonical_name(item.full_name))
        data["source_page"] = page_of[1] if page_of else ""
        record = _enrich_item(item, rank, data, now)
        repos.append(record.to_dict())

    synthetic = opts.source_label == "fixtures"
    note = (
        "口径：候选池取 GitHub 官方 trending 月榜（?since=monthly，多语言页按最高月增 Star 去重合并，"
        "候选 %d 个），使用页面公布的「stars this month」；不做 stars/存活天数推算。"
        "去重库 %d 条（大小写不敏感）已排除历史项。"
        % (len(pool), len(shown_before))
    )
    if synthetic:
        note += " 注意：本次数据来自合成夹具（离线演示），非真实 GitHub 数据。"
    if failures:
        note += " 部分页面采集失败：" + "; ".join(failures) + "。"
    if enrich_failures:
        note += " 部分元数据补全失败：" + "; ".join(enrich_failures) + "。"

    new_reported = [canonical_name(r["full_name"]) for r in repos]
    added = 0
    if not opts.dry_run:
        added = store.commit(new_reported)

    return {
        "generated_at": now.isoformat(),
        "date": date,
        "window_days": 30,
        "source": opts.source_label,
        "window_note": note,
        "dedup_note": "已按去重库 reported（大小写不敏感）排除历史项目",
        "candidate_count": len(pool),
        "failed_pages": len(failures),
        "failures": failures,
        "enrich_failures": enrich_failures,
        "dry_run": opts.dry_run,
        "repos": repos,
        "new_reported": new_reported,
        "new_reported_count": added if not opts.dry_run else len(new_reported),
        "top_increment": repos[0]["monthly_new_stars"] if repos else None,
    }
