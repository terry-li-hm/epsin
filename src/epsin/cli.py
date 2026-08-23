from __future__ import annotations

import datetime as dt
import logging

import click

from epsin import __version__
from epsin.config import load_sources
from epsin.extractors import resolve
from epsin.models import Source
from epsin.output import format_jsonlines, format_sources_table

log = logging.getLogger(__name__)


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(level=level, format="%(levelname)s: %(message)s")


def _filter_sources(
    sources: list[Source],
    name: str | None = None,
    tag: str | None = None,
) -> list[Source]:
    result = sources
    if name:
        result = [s for s in result if name.lower() in s.name.lower()]
    if tag:
        result = [s for s in result if tag.lower() in [t.lower() for t in s.tags]]
    return result


def _filter_items_by_date(items, since):
    if not since:
        return items
    cutoff = dt.datetime.fromisoformat(since).replace(tzinfo=dt.UTC)
    return [it for it in items if it.date and it.date >= cutoff]


@click.group()
@click.version_option(__version__)
def cli():
    """epsin — AI content scraper CLI."""


@cli.command()
@click.option("--source", "source_name", help="Fetch a single source by name.")
@click.option("--tag", help="Filter sources by tag.")
@click.option("--since", help="Only items after ISO date (e.g. 2026-04-01).")
@click.option("--full", is_flag=True, help="Include full article content as markdown.")
@click.option("--config", "config_path", help="Path to sources YAML config.")
@click.option("-v", "--verbose", is_flag=True, help="Enable debug logging.")
def fetch(source_name, tag, since, full, config_path, verbose):
    """Fetch items from configured sources."""
    _setup_logging(verbose)
    try:
        sources = load_sources(config_path)
    except FileNotFoundError as exc:
        click.echo(str(exc), err=True)
        raise SystemExit(1) from exc

    sources = _filter_sources(sources, name=source_name, tag=tag)

    all_items = []
    for source in sources:
        try:
            extractor = resolve(source)
            items = extractor.fetch(source, full=full)
            items = _filter_items_by_date(items, since)
            all_items.extend(items)
        except Exception as exc:
            log.warning("Extractor failed for %s: %s", source.name, exc)

    format_jsonlines(all_items, full=full)


@cli.group()
def sources():
    """Manage source configurations."""


@sources.command("list")
@click.option("--config", "config_path", help="Path to sources YAML config.")
def sources_list(config_path):
    """List configured sources."""
    try:
        loaded = load_sources(config_path)
    except FileNotFoundError as exc:
        click.echo(str(exc), err=True)
        raise SystemExit(1) from exc
    format_sources_table(loaded)


@sources.command("check")
@click.option("--config", "config_path", help="Path to sources YAML config.")
@click.option("-v", "--verbose", is_flag=True)
def sources_check(config_path, verbose):
    """Health-check all sources."""
    _setup_logging(verbose)
    try:
        loaded = load_sources(config_path)
    except FileNotFoundError as exc:
        click.echo(str(exc), err=True)
        raise SystemExit(1) from exc

    import httpx

    for s in loaded:
        url = s.rss or s.url
        try:
            resp = httpx.head(url, follow_redirects=True, timeout=15)
            status = resp.status_code
            ok = "OK" if 200 <= status < 400 else "FAIL"
        except httpx.HTTPError as exc:
            status = "-"
            ok = "FAIL"
            log.debug("Health check failed for %s: %s", s.name, exc)
        click.echo(f"  {ok:>4}  {status:>3}  {s.name}")


if __name__ == "__main__":
    cli()
