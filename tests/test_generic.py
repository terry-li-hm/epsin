from __future__ import annotations

import textwrap
from unittest.mock import patch

import httpx
import pytest

from epsin.extractors.generic import GenericExtractor
from epsin.models import Source

RSS_XML = textwrap.dedent("""\
<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Test Feed</title>
  <entry>
    <title>First Post</title>
    <link href="https://example.com/first" />
    <updated>2026-04-01T10:00:00Z</updated>
    <summary>Summary of first post.</summary>
  </entry>
  <entry>
    <title>Second Post</title>
    <link href="https://example.com/second" />
    <updated>2026-04-02T12:00:00Z</updated>
    <summary>Summary of second post.</summary>
  </entry>
</feed>
""")


@pytest.fixture
def rss_source():
    return Source(
        name="Test Feed",
        url="https://example.com",
        rss="https://example.com/feed",
        tags=["ai"],
    )


@pytest.fixture
def web_only_source():
    return Source(
        name="Web Only",
        url="https://example.com/page",
        tags=["ai"],
    )


def test_fetch_rss_parses_entries(rss_source):
    mock_resp = httpx.Response(200, text=RSS_XML, request=httpx.Request("GET", "http://x"))
    with patch("epsin.extractors.generic.httpx.get", return_value=mock_resp):
        extractor = GenericExtractor()
        items = extractor.fetch(rss_source)

    assert len(items) == 2
    assert items[0].title == "First Post"
    assert items[0].url == "https://example.com/first"
    assert items[0].source == "Test Feed"
    assert items[0].tags == ["ai"]
    assert items[1].title == "Second Post"


def test_fetch_rss_includes_dates(rss_source):
    mock_resp = httpx.Response(200, text=RSS_XML, request=httpx.Request("GET", "http://x"))
    with patch("epsin.extractors.generic.httpx.get", return_value=mock_resp):
        extractor = GenericExtractor()
        items = extractor.fetch(rss_source)

    assert items[0].date is not None
    assert items[0].date.year == 2026
    assert items[0].date.month == 4


def test_fetch_rss_failure_falls_back_empty(rss_source):
    with patch("epsin.extractors.generic.httpx.get", side_effect=httpx.ConnectError("fail")):
        extractor = GenericExtractor()
        items = extractor.fetch(rss_source)
    assert items == []


def test_fetch_rss_with_full_tries_content_extraction(rss_source):
    mock_rss = httpx.Response(200, text=RSS_XML, request=httpx.Request("GET", "http://x"))
    with (
        patch("epsin.extractors.generic.httpx.get", return_value=mock_rss),
        patch(
            "epsin.extractors.generic.GenericExtractor._extract_content", return_value="# Content"
        ),
    ):
        extractor = GenericExtractor()
        items = extractor.fetch(rss_source, full=True)

    assert len(items) == 2
    assert items[0].content_md == "# Content"


def test_fetch_web_only_source(web_only_source):
    html = "<html><body><p>Some article content here.</p></body></html>"
    mock_resp = httpx.Response(200, text=html, request=httpx.Request("GET", "http://x"))
    with (
        patch("epsin.extractors.generic.httpx.get", return_value=mock_resp),
        patch(
            "epsin.extractors.generic.GenericExtractor._extract_content",
            return_value="Article text",
        ),
    ):
        extractor = GenericExtractor()
        items = extractor.fetch(web_only_source)

    assert len(items) >= 1
    assert items[0].source == "Web Only"
