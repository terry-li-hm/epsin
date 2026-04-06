"""epsin CLI — Click-based command group."""

from __future__ import annotations

import click


@click.group()
@click.option(
    "--config",
    "config_path",
    default=None,
    type=click.Path(),
    help="Path to sources YAML config (default: ~/.config/epsin/sources.yaml)",
)
@click.pass_context
def main(ctx: click.Context, config_path: str | None) -> None:
    """epsin — AI newsletter/blog scraper."""
    ctx.ensure_object(dict)
    ctx.obj["config_path"] = config_path


@main.command()
@click.pass_context
def scrape(ctx: click.Context) -> None:
    """Scrape all configured sources."""
    click.echo("Scraping… (not yet implemented)")


@main.command("list")
@click.pass_context
def list_sources(ctx: click.Context) -> None:
    """List configured sources."""
    from epsin.config import load_sources

    sources = load_sources(ctx.obj.get("config_path"))
    if not sources:
        click.echo("No sources configured.")
        return
    for src in sources:
        tag_str = ", ".join(src.tags) if src.tags else "-"
        click.echo(f"  {src.name}  [{tag_str}]  {src.url}")


if __name__ == "__main__":
    main()
