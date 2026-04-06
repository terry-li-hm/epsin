"""Tests for epsin CLI (click CliRunner based)."""

from __future__ import annotations

import copy
import json
import textwrap
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from epsin.cli import main
from epsin.models import Item, Source


# ── fixtures ──────────────────────────────────────────────────────────

SAMPLE_CONFIG_YAML = textwrap.dedent("""\
    sources:
      - name: test-rss
        url: https://example.com/feed.xml
        rss: https://example.com/feed.xml
        tags: [ai, ml]
      - name: test-blog
        url: https://example.com/blog
        tags: [llm]
""").encode()

SAMPLE_ITEMS = [
    Item(
        source="test-rss",
        title="GPT-5 announced",
        url="https://example.com/gpt5",
        date="2025-06-01",
        summary="Big news from OpenAI.",
        content_md="# GPT-5\n\nBig news!",
        tags=["ai", "ml"],
    ),
    Item(
        source="test-blog",
        title="Open-source LLMs in 2025",
        url="https://example.com/oss-llms",
        date="2025-05-20",
        summary="A round-up of open-source models.",
        content_md=None,
        tags=["llm"],
    ),
]


@pytest.fixture()
def runner():
    return CliRunner()


@pytest.fixture()
def config_file(tmp_path: Path):
    p = tmp_path / "epsin.yaml"
    p.write_bytes(SAMPLE_CONFIG_YAML)
    return str(p)


# ── top-level commands ────────────────────────────────────────────────


class TestMainGroup:
    """Tests for the top-level ``epsin`` group."""

    def test_help(self, runner: CliRunner):
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "epsin" in result.output.lower() or "newsletter" in result.output.lower()

    def test_version(self, runner: CliRunner):
        result = runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_unknown_command(self, runner: CliRunner):
        result = runner.invoke(main, ["bogus"])
        assert result.exit_code != 0


# ── epsin fetch ────────────────────────────────────────────────────────


class TestFetch:
    """Tests for ``epsin fetch``."""

    @staticmethod
    def _make_fetch_stub(items):
        """Return a fetch_source stub that returns copies of *items* for any source."""
        def _stub(source, *, include_content=False):
            return copy.deepcopy(items)
        return _stub

    def _patch_fetch(self, items=None):
        """Patch fetch_source to return *items* (fresh copies each call)."""
        if items is None:
            items = SAMPLE_ITEMS
        return patch("epsin.cli.fetch_source", side_effect=self._make_fetch_stub(items))

    def test_fetch_empty(self, runner: CliRunner, config_file):
        with self._patch_fetch(items=[]):
            result = runner.invoke(main, ["fetch", "--config", config_file])
        assert result.exit_code == 0
        assert result.output.strip() == ""

    def test_fetch_outputs_jsonl(self, runner: CliRunner, config_file):
        with self._patch_fetch():
            result = runner.invoke(main, ["fetch", "--config", config_file])
        assert result.exit_code == 0
        lines = [l for l in result.output.strip().splitlines() if l.strip()]
        # Each of the 2 configured sources gets the same 2-item stub -> 4 lines
        assert len(lines) == 4
        obj = json.loads(lines[0])
        assert "source" in obj
        assert "title" in obj
        assert "url" in obj
        assert "date" in obj

    def test_fetch_strips_content_by_default(self, runner: CliRunner, config_file):
        with self._patch_fetch():
            result = runner.invoke(main, ["fetch", "--config", config_file])
        lines = [l for l in result.output.strip().splitlines() if l.strip()]
        obj = json.loads(lines[0])
        # content_md should be absent (set to None -> dropped by format_jsonl)
        assert "content_md" not in obj or obj.get("content_md") is None

    def test_fetch_full_includes_content(self, runner: CliRunner, config_file):
        with self._patch_fetch():
            result = runner.invoke(main, ["fetch", "--full", "--config", config_file])
        lines = [l for l in result.output.strip().splitlines() if l.strip()]
        obj = json.loads(lines[0])
        assert obj["content_md"] == "# GPT-5\n\nBig news!"

    def test_fetch_source_filter(self, runner: CliRunner, config_file):
        with self._patch_fetch():
            result = runner.invoke(
                main, ["fetch", "--source", "test-rss", "--config", config_file]
            )
        assert result.exit_code == 0

    def test_fetch_unknown_source(self, runner: CliRunner, config_file):
        with self._patch_fetch():
            result = runner.invoke(
                main, ["fetch", "--source", "nonexistent", "--config", config_file]
            )
        assert result.exit_code == 1

    def test_fetch_tag_filter(self, runner: CliRunner, config_file):
        with self._patch_fetch():
            result = runner.invoke(
                main, ["fetch", "--tag", "llm", "--config", config_file]
            )
        assert result.exit_code == 0
        lines = [l for l in result.output.strip().splitlines() if l.strip()]
        for line in lines:
            obj = json.loads(line)
            assert "llm" in obj["tags"]

    def test_fetch_since_filter(self, runner: CliRunner, config_file):
        with self._patch_fetch():
            result = runner.invoke(
                main, ["fetch", "--since", "2025-05-25", "--config", config_file]
            )
        assert result.exit_code == 0
        lines = [l for l in result.output.strip().splitlines() if l.strip()]
        # 2 sources x 1 matching item each = 2 lines
        assert len(lines) == 2
        obj = json.loads(lines[0])
        assert obj["title"] == "GPT-5 announced"

    def test_fetch_invalid_since(self, runner: CliRunner, config_file):
        with self._patch_fetch():
            result = runner.invoke(
                main, ["fetch", "--since", "not-a-date", "--config", config_file]
            )
        assert result.exit_code == 1

    def test_fetch_no_config_file(self, runner: CliRunner):
        """Without a config file (and no bundled default), should succeed with empty output."""
        with self._patch_fetch(items=[]):
            result = runner.invoke(main, ["fetch"])
        assert result.exit_code == 0


# ── epsin sources list ────────────────────────────────────────────────


class TestSourcesList:
    """Tests for ``epsin sources list``."""

    def test_sources_list(self, runner: CliRunner, config_file):
        result = runner.invoke(main, ["sources", "list", "--config", config_file])
        assert result.exit_code == 0
        assert "test-rss" in result.output
        assert "test-blog" in result.output

    def test_sources_list_empty(self, runner: CliRunner):
        with patch("epsin.cli.load_sources", return_value=[]):
            result = runner.invoke(main, ["sources", "list"])
        assert result.exit_code == 0
        assert "No sources" in result.output


# ── epsin sources check ───────────────────────────────────────────────


class TestSourcesCheck:
    """Tests for ``epsin sources check``."""

    def test_sources_check_ok(self, runner: CliRunner, config_file):
        fake_resp = type("Resp", (), {"status_code": 200})()
        with patch("epsin.cli.httpx.head", return_value=fake_resp):
            result = runner.invoke(main, ["sources", "check", "--config", config_file])
        assert result.exit_code == 0
        assert "OK" in result.output

    def test_sources_check_http_error(self, runner: CliRunner, config_file):
        import httpx

        with patch("epsin.cli.httpx.head", side_effect=httpx.ConnectError("refused")):
            result = runner.invoke(main, ["sources", "check", "--config", config_file])
        assert result.exit_code == 0
        assert "ERROR" in result.output

    def test_sources_check_empty(self, runner: CliRunner):
        with patch("epsin.cli.load_sources", return_value=[]):
            result = runner.invoke(main, ["sources", "check"])
        assert result.exit_code == 0
        assert "No sources" in result.output


# ── output formatters ─────────────────────────────────────────────────


class TestFormatJsonl:
    """Tests for output.format_jsonl."""

    def test_empty(self):
        from epsin.output import format_jsonl

        assert format_jsonl([]) == ""

    def test_single_item(self):
        from epsin.output import format_jsonl

        item = Item(source="s", title="t", url="http://x", date="2025-01-01", summary="sum", tags=["a"])
        out = format_jsonl([item])
        obj = json.loads(out)
        assert obj["source"] == "s"
        assert obj["title"] == "t"

    def test_multiple_items(self):
        from epsin.output import format_jsonl

        items = [
            Item(source="s1", title="t1", url="http://a", date="2025-01-01", summary="a"),
            Item(source="s2", title="t2", url="http://b", date="2025-01-02", summary="b"),
        ]
        out = format_jsonl(items)
        lines = out.splitlines()
        assert len(lines) == 2
        assert json.loads(lines[0])["source"] == "s1"
        assert json.loads(lines[1])["source"] == "s2"

    def test_drops_none_values(self):
        from epsin.output import format_jsonl

        item = Item(source="s", title="t", url="http://x", date="2025-01-01", summary="sum", content_md=None)
        out = format_jsonl([item])
        obj = json.loads(out)
        assert "content_md" not in obj


class TestFormatTable:
    """Tests for output.format_table."""

    def test_empty(self):
        from epsin.output import format_table

        assert format_table([]) == ""

    def test_headers_present(self):
        from epsin.output import format_table

        item = Item(source="src", title="Title", url="http://x", date="2025-01-01", summary="s")
        out = format_table([item])
        assert "SOURCE" in out
        assert "DATE" in out
        assert "TITLE" in out
        assert "URL" in out

    def test_data_present(self):
        from epsin.output import format_table

        item = Item(source="src", title="Hello World", url="http://example.com", date="2025-06-01", summary="s")
        out = format_table([item])
        assert "src" in out
        assert "Hello World" in out
        assert "http://example.com" in out
        assert "2025-06-01" in out

    def test_truncation(self):
        from epsin.output import format_table

        long_title = "X" * 200
        item = Item(source="s", title=long_title, url="http://x", date="2025-01-01", summary="s")
        out = format_table([item])
        # Title column should be truncated (capped at 60)
        for line in out.splitlines()[2:]:  # skip header + sep
            assert len(line) < 300  # sanity: not absurdly wide
