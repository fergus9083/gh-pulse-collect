"""Pluggable data sources: local fixtures, public HTTPS, optional `gh api` enrich."""

from __future__ import annotations

import json
import re
import subprocess
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Protocol

from .models import canonical_name
from .parser import is_valid_repo_name

USER_AGENT = "gh-pulse-collect/0.1.0 (public trending; offline-testable)"
ALLOWED_HOST = "github.com"
_ALLOWED_SEGMENT_RE = re.compile(r"^[a-z0-9.+-]+$")


class FetchError(RuntimeError):
    """A single trending page or metadata lookup failed."""


class Fetcher(Protocol):
    def fetch_trending_pages(self, pages: Sequence[str]) -> dict[str, str]: ...


def fixture_filename(page: str) -> str:
    """Map a trending path (e.g. `python`, `c%2B%2B`) to a fixture filename."""
    if not page:
        return "all.html"
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", page)
    return f"{safe}.html"


class FixtureFetcher:
    """Read trending HTML and metadata snapshots from a local directory.

    Layout:
        <root>/trending/all.html, python.html, ...
        <root>/snapshots/owner__repo.json   (optional metadata)
    """

    def __init__(self, root: Path):
        self.root = Path(root)

    def fetch_trending_pages(self, pages: Sequence[str]) -> dict[str, str]:
        result: dict[str, str] = {}
        for page in pages:
            path = self.root / "trending" / fixture_filename(page)
            try:
                result[page] = path.read_text(encoding="utf-8")
            except OSError as exc:
                raise FetchError(f"{page or 'all'}: 夹具缺失或不可读 ({exc.__class__.__name__})") from exc
        return result

    def fetch_snapshot(self, full_name: str) -> dict[str, Any] | None:
        name = canonical_name(full_name).replace("/", "__")
        path = self.root / "snapshots" / f"{name}.json"
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise FetchError(f"快照解析失败 {name}: {exc}") from exc
        if not isinstance(data, dict):
            raise FetchError(f"快照顶层须为对象: {name}")
        return data


def validate_trending_url(page: str) -> str:
    """Build a trending URL, refusing anything outside public GitHub trending."""
    if page:
        if not _ALLOWED_SEGMENT_RE.match(page):
            raise FetchError(f"不允许的 trending 语言页: {page!r}")
        return f"https://{ALLOWED_HOST}/trending/{page}?since=monthly"
    return f"https://{ALLOWED_HOST}/trending?since=monthly"


def _validate_response_url(url: str) -> None:
    from urllib.parse import urlparse

    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
        raise FetchError(f"重定向越出允许的公开页面: {url}")


class _AllowlistedRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        _validate_response_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class HTTPFetcher:
    """Fetch public GitHub Trending pages with stdlib urllib and a strict host allowlist.

    No credentials, cookies or private endpoints are used. Prefer `--offline`
    with local fixtures for tests and reproducible demonstrations.
    """

    def __init__(self, timeout: int = 30, opener: Any | None = None):
        self.timeout = timeout
        self.opener = opener or urllib.request.build_opener(_AllowlistedRedirectHandler())

    def fetch_trending_pages(self, pages: Sequence[str]) -> dict[str, str]:
        result: dict[str, str] = {}
        errors: list[str] = []
        for page in pages:
            try:
                url = validate_trending_url(page)
                request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with self.opener.open(request, timeout=self.timeout) as response:
                    result[page] = response.read().decode("utf-8", errors="replace")
            except (urllib.error.URLError, OSError, FetchError) as exc:
                errors.append(f"{page or 'all'}: {str(exc)[:80]}")
        if not result and errors:
            raise FetchError(errors[0])
        return result


SnapshotProvider = Callable[[str], dict[str, Any] | None]


class SnapshotEnricher:
    """Enrich selected items from structured JSON snapshots (offline by default)."""

    def __init__(self, provider: SnapshotProvider):
        self.provider = provider

    def enrich(self, full_name: str) -> dict[str, Any]:
        data = self.provider(full_name) or {}
        return {
            "url": data.get("html_url") or f"https://github.com/{full_name}",
            "stargazers_count": data.get("stargazers_count"),
            "forks_count": data.get("forks_count"),
            "open_issues_count": data.get("open_issues_count"),
            "created_at": data.get("created_at"),
            "pushed_at": data.get("pushed_at"),
            "language": data.get("language"),
            "description": data.get("description"),
        }


class GHEnricher:
    """Optional read-only `gh api repos/<owner>/<repo>` metadata lookup.

    Uses the same public REST call as the original production scripts. Inject a
    custom `runner` to test without invoking the `gh` binary.
    """

    def __init__(self, runner: Callable[[list[str]], str] | None = None, timeout: int = 30):
        self.timeout = timeout
        self.runner = runner or self._gh_json

    def _gh_json(self, args: list[str]) -> str:
        proc = subprocess.run(
            ["gh", *args],
            capture_output=True,
            text=True,
            timeout=self.timeout,
            check=False,
        )
        if proc.returncode != 0:
            raise FetchError(proc.stderr.strip()[:120] or "gh api 失败")
        return proc.stdout

    def enrich(self, full_name: str) -> dict[str, Any]:
        if not is_valid_repo_name(full_name):
            raise FetchError(f"非法仓库名: {full_name!r}")
        try:
            return json.loads(self.runner(["api", f"repos/{full_name}"]))
        except (ValueError, OSError, FetchError) as exc:
            raise FetchError(f"{full_name}: {str(exc)[:80]}") from exc


def load_snapshot_index(directory: Path) -> SnapshotProvider:
    """Load all `<owner>__<repo>.json` snapshots from a directory up front."""
    index: dict[str, dict[str, Any]] = {}
    if not directory.exists():
        return lambda full_name: None
    for path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            key = path.stem.lower()
            index[key] = data
            if isinstance(data.get("full_name"), str):
                index[canonical_name(data["full_name"])] = data
    return lambda full_name: index.get(canonical_name(full_name).replace("/", "__"))
