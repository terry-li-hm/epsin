from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from epsin.config import _parse_sources, load_sources
from epsin.models import Source


def test_parse_sources_basic(tmp_path: Path):
    cfg = tmp_path / "sources.yaml"
    cfg.write_text(
        textwrap.dedent("""\
        sources:
          - name: Test Source
            url: https://example.com
            rss: https://example.com/feed
            tags: [ai, test]
        """)
    )
    sources = _parse_sources(cfg)
    assert len(sources) == 1
    assert sources[0] == Source(
        name="Test Source",
        url="https://example.com",
        rss="https://example.com/feed",
        tags=["ai", "test"],
    )


def test_parse_sources_multiple(tmp_path: Path):
    cfg = tmp_path / "sources.yaml"
    cfg.write_text(
        textwrap.dedent("""\
        sources:
          - name: Alpha
            url: https://alpha.com
            tags: [ai]
          - name: Beta
            url: https://beta.com
            rss: https://beta.com/rss
            tags: [tech]
        """)
    )
    sources = _parse_sources(cfg)
    assert len(sources) == 2
    assert sources[0].name == "Alpha"
    assert sources[1].rss == "https://beta.com/rss"


def test_parse_sources_empty_file(tmp_path: Path):
    cfg = tmp_path / "sources.yaml"
    cfg.write_text("")
    sources = _parse_sources(cfg)
    assert sources == []


def test_load_sources_explicit_path(tmp_path: Path):
    cfg = tmp_path / "custom.yaml"
    cfg.write_text(
        textwrap.dedent("""\
        sources:
          - name: Custom
            url: https://custom.com
            tags: []
        """)
    )
    sources = load_sources(str(cfg))
    assert len(sources) == 1
    assert sources[0].name == "Custom"


def test_load_sources_missing_file(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_sources(str(tmp_path / "nonexistent.yaml"))


def test_source_optional_fields(tmp_path: Path):
    cfg = tmp_path / "sources.yaml"
    cfg.write_text(
        textwrap.dedent("""\
        sources:
          - name: Minimal
            url: https://minimal.com
        """)
    )
    sources = _parse_sources(cfg)
    assert sources[0].rss is None
    assert sources[0].extractor is None
    assert sources[0].tags == []
