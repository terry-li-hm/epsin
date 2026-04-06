"""epsin CLI — fetch and inspect AI newsletter sources.

Entry point declared in ``pyproject.toml`` as ``epsin = epsin.cli:main``.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import click
import httpx

from epsin import __version__
from epsin.config import load_sources
from epsin.fetch import fetch_source
from epsin.models import Item, Source
from epsin.output import format_jsonl, format_table


@click.group()
@click.version_option(version=__version__, prog_name="epsin")
def main() -> None:
    """epsin — AI newsletter/blog scraper."""


# ── epsin fetch ───────────────────────────────────────────────────────


@main.command()
@click.option("--source", "source_name", help="Only fetch this source by name.")
@click.option("--tag", "tag_filter", help="Only include items with this tag.")
@click.option("--since", "since_date", help="Only items on or after DATE (ISO 8601, e.g. 2025-01-01).")
@click.option("--full", is_flag=True, default=False, help="Include full content_md in output.")
@click.option("--config", "config_path", type=click.Path(exists=True), help="Path to epsin YAML config file.")
def fetch(
    source_name: str | None,
    tag_filter: str | None,
    since_date: str | None,
    full: bool,
    config_path: str | None,
) -> None:
    """Fetch items from configured sources and output JSON lines to stdout."""
    sources = load_sources(config_path)

    # Filter which sources to fetch
    if source_name:
        sources = [s for s in sources if s.name == source_name]
        if not sources:
            click.echo(f"No source named '{source_name}' found in config.", err=True)
            raise SystemExit(1)

    # Fetch
    all_items: list[Item] = []
    for src in sources:
        items = fetch_source(src, include_content=full)
        all_items.extend(items)

    # Tag filter
    if tag_filter:
        all_items = [it for it in all_items if tag_filter in it.tags]

    # Date filter
    if since_date:
        try:
            cutoff = datetime.fromisoformat(since_date)
        except ValueError:
            click.echo(f"Invalid --since date: {since_date!r} (expected ISO 8601).", err=True)
            raise SystemExit(1)
        filtered: list[Item] = []
        for it in all_items:
            try:
                item_dt = datetime.fromisoformat(it.date)
            except (ValueError, TypeError):
                continue
            if item_dt >= cutoff:
                filtered.append(it)
        all_items = filtered

    # Strip content_md unless --full
    if not full:
        for it in all_items:
            it.content_md = None

    # Output
    output = format_jsonl(all_items)
    if output:
        click.echo(output)


# ── epsin sources ─────────────────────────────────────────────────────


@main.group("sources")
def sources_group() -> None:
    """List and inspect configured sources."""


@sources_group.command("list")
@click.option("--config", "config_path", type=click.Path(exists=True), help="Path to epsin YAML config file.")
def sources_list(config_path: str | None) -> None:
    """List configured sources in a table."""
    srcs = load_sources(config_path)
    if not srcs:
        click.echo("No sources configured.")
        return
    click.echo(_sources_table(srcs))


@sources_group.command("check")
@click.option("--config", "config_path", type=click.Path(exists=True), help="Path to epsin YAML config file.")
def sources_check(config_path: str | None) -> None:
    """Health-check all configured sources (try fetching their URL)."""
    srcs = load_sources(config_path)
    if not srcs:
        click.echo("No sources configured.")
        return

    for src in srcs:
        try:
            resp = httpx.head(src.url, timeout=10, follow_redirects=True)
            status = "OK" if 200 <= resp.status_code < 400 else f"HTTP {resp.status_code}"
        except httpx.HTTPError as exc:
            status = f"ERROR: {exc}"
        click.echo(f"{src.name:<25} {status}")


# ── helpers ───────────────────────────────────────────────────────────


def _sources_table(sources: list[Source]) -> str:
    """Format source configs as a plain-text table."""
    headers = ("NAME", "RSS", "TAGS", "URL")
    rows = [
        (s.name, s.rss or "-", ", ".join(s.tags) if s.tags else "-", s.url) for s in sources
    ]
    all_rows = [headers] + rows

    widths = [max(len(str(row[i])) for row in all_rows) for i in range(4)]
    caps = (25, 30, 30, 60)
    widths = [min(w, c) for w, c in zip(widths, caps)]

    def fmt(row: tuple[str, ...]) -> str:
        parts: list[str] = []
        for i in range(4):
            val = str(row[i]) if i < len(row) else ""
            w = widths[i]
            if len(val) > w:
                val = val[: w - 1] + "\u2026"
            parts.append(val.ljust(w))
        return "  ".join(parts)

    header_line = fmt(headers)
    sep_line = "  ".join("\u2500" * w for w in widths)
    data_lines = [fmt(r) for r in rows]
    return "\n".join([header_line, sep_line, *data_lines])
