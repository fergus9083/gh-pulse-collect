"""Tests for source validation and URL allowlisting."""

from __future__ import annotations

import io
import unittest
from urllib.error import URLError

from gh_pulse.sources import FetchError, FixtureFetcher, HTTPFetcher, validate_trending_url


class _FakeOpener:
    def __init__(self, payload: bytes):
        self.payload = payload

    def open(self, request, timeout):  # type: ignore[no-untyped-def]
        if "python" in request.full_url:
            raise URLError("503 unavailable")
        return io.BytesIO(self.payload)


class SourceTests(unittest.TestCase):
    def test_validate_trending_url_allowlist(self) -> None:
        self.assertEqual(
            validate_trending_url(""),
            "https://github.com/trending?since=monthly",
        )
        self.assertEqual(
            validate_trending_url("python"),
            "https://github.com/trending/python?since=monthly",
        )
        for bad in ("../evil", "python/../../other", "https://example.com", "c%2B%2B"):
            with self.assertRaises(FetchError):
                validate_trending_url(bad)

    def test_http_fetcher_error_isolation(self) -> None:
        fetcher = HTTPFetcher(timeout=1, opener=_FakeOpener(b"<html></html>"))
        pages = fetcher.fetch_trending_pages(["", "python"])
        self.assertEqual(pages, {"": "<html></html>"})

    def test_fixture_fetcher_missing_page_raises(self) -> None:
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FetchError):
                FixtureFetcher(Path(tmp)).fetch_trending_pages(["python"])


if __name__ == "__main__":
    unittest.main()
