from __future__ import annotations

import textwrap
from unittest.mock import patch

import httpx
import pytest

from epsin.extractors.the_batch import TheBatchExtractor
from epsin.models import Source

BATCH_HTML = textwrap.dedent("""\
<html><body>
  <a href="/the-batch/issue-100">
    <h3>Issue 100: AI Breakthroughs This Week</h3>
    <p>Summary of the latest AI developments.</p>
  </a>
  <a href="https://www.deeplearning.ai/the-batch/issue-99">
    <h2>Issue 99: GPT-5 Arrives</h2>
    <p>OpenAI releases GPT-5 with major improvements.</p>
  </a>
  <a href="/irrelevant-link">
    <span>No heading here</span>
  </a>
</body></html>
""")


@pytest.fixture
def batch_source():
    return Source(
        name="The Batch",
        url="https://www.deeplearning.ai/the-batch/",
        tags=["ai"],
    )


def test_the_batch_extracts_cards(batch_source):
    mock_resp = httpx.Response(200, text=BATCH_HTML, request=httpx.Request("GET", "http://x"))
    with patch("epsin.extractors.the_batch.httpx.get", return_value=mock_resp):
        extractor = TheBatchExtractor()
        items = extractor.fetch(batch_source)

    assert len(items) == 2
    assert items[0].title == "Issue 100: AI Breakthroughs This Week"
    assert items[0].url == "https://www.deeplearning.ai/the-batch/issue-100"
    assert items[1].title == "Issue 99: GPT-5 Arrives"


def test_the_batch_extracts_summaries(batch_source):
    mock_resp = httpx.Response(200, text=BATCH_HTML, request=httpx.Request("GET", "http://x"))
    with patch("epsin.extractors.the_batch.httpx.get", return_value=mock_resp):
        extractor = TheBatchExtractor()
        items = extractor.fetch(batch_source)

    assert "latest AI developments" in items[0].summary


def test_the_batch_failure_returns_empty(batch_source):
    with patch("epsin.extractors.the_batch.httpx.get", side_effect=httpx.ConnectError("fail")):
        extractor = TheBatchExtractor()
        items = extractor.fetch(batch_source)
    assert items == []
