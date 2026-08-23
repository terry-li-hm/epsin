# epsin

AI newsletter and blog scraper CLI. Fetches configured sources into structured JSON lines output.

Named after [epsins](https://en.wikipedia.org/wiki/Epsin) — membrane proteins that sense cell-surface cargo and pull it into the cell via endocytosis.

## Install

```bash
uv tool install epsin
# or
pip install epsin
```

## Usage

```bash
epsin fetch                        # fetch all sources, output JSON lines
epsin fetch --source "Simon Willison"  # single source
epsin fetch --tag ai               # filter by tag
epsin fetch --since 2026-04-01     # only items after date
epsin fetch --full                 # include full article content as markdown
epsin sources list                 # list configured sources
epsin sources check                # health-check all sources
```

## Output

JSON lines to stdout (one item per line):

```json
{"source": "Simon Willison", "title": "...", "url": "https://...", "date": "2026-04-07T10:00:00Z", "summary": "...", "tags": ["ai"]}
```

With `--full`, each item also includes `content_md` with the full article as markdown.

## Configuration

Sources are loaded from `~/.config/epsin/sources.yaml` (XDG), or via `--config path`. A bundled default config ships with ~20 AI sources.

```yaml
sources:
  - name: Simon Willison
    url: https://simonwillison.net/
    rss: https://simonwillison.net/atom/everything/
    tags: [ai]
```

## Extraction

Each source is resolved to an extractor:

1. Explicit `extractor` field in config → use that module
2. Source name matches a registered extractor (snake_case)
3. Generic extractor: RSS → trafilatura web scrape → fail

## Development

```bash
cd epsin
uv sync
uv run pytest
```
