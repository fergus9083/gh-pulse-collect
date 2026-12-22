"""Atomic, case-insensitive deduplication state for reported repositories."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Iterable

from .models import TrendingItem, canonical_name

STATE_SCHEMA = 1


class StateError(ValueError):
    """Raised when the dedup state file is missing required structure."""


class DedupStore:
    """Persist reported repositories under `reported` in a versioned JSON file.

    Writes go through a temporary file in the same directory followed by
    `os.replace`, so an interrupted run never leaves a half-written state.
    """

    def __init__(self, path: Path):
        self.path = Path(path)

    def load(self) -> list[str]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise StateError(f"无法读取去重库 {self.path}: {exc}") from exc
        if not isinstance(data, dict):
            raise StateError(f"去重库格式错误（顶层须为对象）: {self.path}")
        version = data.get("schema_version", 1)
        if not isinstance(version, int) or version > STATE_SCHEMA:
            raise StateError(f"不支持的去重库版本: {version}")
        reported = data.get("reported", [])
        if not isinstance(reported, list) or not all(isinstance(x, str) for x in reported):
            raise StateError(f"去重库 reported 字段须为字符串数组: {self.path}")
        seen: set[str] = set()
        normalized: list[str] = []
        for name in reported:
            key = canonical_name(name)
            if key and key not in seen:
                seen.add(key)
                normalized.append(key)
        return normalized

    def select_new(self, items: list[TrendingItem], target: int) -> list[TrendingItem]:
        """Sort by rank and take up to `target` items not yet in `reported`."""
        if target < 0:
            raise ValueError("target 不能为负数")
        if target == 0:
            return []
        seen = set(self.load())
        chosen: list[TrendingItem] = []
        ranked = sorted(items, key=lambda i: (-i.monthly_new_stars, canonical_name(i.full_name)))
        for item in ranked:
            key = canonical_name(item.full_name)
            if key in seen:
                continue
            chosen.append(item)
            if len(chosen) >= target:
                break
        return chosen

    def commit(self, names: Iterable[str]) -> int:
        """Append canonical names in order; return how many were newly added."""
        reported = self.load()
        existing = set(reported)
        added = 0
        for name in names:
            key = canonical_name(name)
            if not key or key in existing:
                continue
            reported.append(key)
            existing.add(key)
            added += 1
        payload = {"schema_version": STATE_SCHEMA, "reported": reported}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".shown-", suffix=".json", dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        return added
