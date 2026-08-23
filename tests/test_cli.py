from __future__ import annotations

import json
import textwrap
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from click.testing import CliRunner

from epsin.cli import cli

RSS_XML = textwrap.dedent("""\
<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Test</title>
  <entry>
    <title>CLI Test Post</title>
    <link href="https://example.com/post" />
    <updated>2026-04-10T10:00:00Z</updated>
    <summary>A test post.</summary>
  </entry>
</feed>
""")


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def config_file(tmp_path: Path):
    cfg = tmp_path / "sources.yaml"
    cfg.write_text(
        textwrap.dedent("""\
        sources:
          - name: Test Feed
            url: https://example.com
            rss: https://example.com/feed
            tags: [ai]
          - name: Tech Feed
            url: https://tech.com
            tags: [tech]
        """)
    )
    return cfg


def test_fetch_outputs_jsonlines(runner, config_file):
    mock_resp = httpx.Response(200, text=RSS_XML, request=httpx.Request("GET", "http://x"))
    with patch("epsin.extractors.generic.httpx.get", return_value=mock_resp):
        result = runner.invoke(cli, ["fetch", "--config", str(config_file)])

    assert result.exit_code == 0, result.output
    lines = [line for line in result.output.strip().split("\n") if line.strip()]
    assert len(lines) >= 1
    data = json.loads(lines[0])
    assert data["title"] == "CLI Test Post"
    assert data["source"] == "Test Feed"
    assert data["tags"] == ["ai"]


def test_fetch_source_filter(runner, config_file):
    mock_resp = httpx.Response(200, text=RSS_XML, request=httpx.Request("GET", "http://x"))
    with patch("epsin.extractors.generic.httpx.get", return_value=mock_resp):
        result = runner.invoke(
            cli, ["fetch", "--config", str(config_file), "--source", "Test Feed"]
        )

    assert result.exit_code == 0
    lines = [line for line in result.output.strip().split("\n") if line.strip()]
    for line in lines:
        data = json.loads(line)
        assert data["source"] == "Test Feed"


def test_fetch_tag_filter(runner, config_file):
    mock_resp = httpx.Response(200, text=RSS_XML, request=httpx.Request("GET", "http://x"))
    with patch("epsin.extractors.generic.httpx.get", return_value=mock_resp):
        result = runner.invoke(cli, ["fetch", "--config", str(config_file), "--tag", "ai"])

    assert result.exit_code == 0


def test_fetch_since_filter(runner, config_file):
    mock_resp = httpx.Response(200, text=RSS_XML, request=httpx.Request("GET", "http://x"))
    with patch("epsin.extractors.generic.httpx.get", return_value=mock_resp):
        result = runner.invoke(
            cli, ["fetch", "--config", str(config_file), "--since", "2026-04-15"]
        )

    assert result.exit_code == 0
    lines = [line for line in result.output.strip().split("\n") if line.strip()]
    assert len(lines) == 0


def test_sources_list(runner, config_file):
    result = runner.invoke(cli, ["sources", "list", "--config", str(config_file)])
    assert result.exit_code == 0
    assert "Test Feed" in result.output
    assert "Tech Feed" in result.output


def test_fetch_missing_config(runner, tmp_path):
    result = runner.invoke(cli, ["fetch", "--config", str(tmp_path / "missing.yaml")])
    assert result.exit_code != 0


def test_version(runner):
    result = runner.invoke(cli, ["--version"])
    assert "0.2.0" in result.output
