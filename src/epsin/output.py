from __future__ import annotations

import json

from epsin.models import Item


def format_jsonlines(items: list[Item], full: bool = False) -> None:
    for item in items:
        line = json.dumps(item.to_dict(full=full), ensure_ascii=False)
        print(line)


def format_table(items: list[Item]) -> None:
    if not items:
        print("No items found.")
        return

    source_w = max(len("Source"), *(len(it.source) for it in items))
    title_w = max(len("Title"), *(len(it.title) for it in items))
    date_w = len("Date")

    header = f"{'Source':<{source_w}}  {'Title':<{title_w}}  {'Date':<{date_w}}  Tags"
    print(header)
    print("-" * len(header))

    for item in items:
        date_str = item.date.strftime("%Y-%m-%d") if item.date else "-"
        tags_str = ",".join(item.tags)
        print(
            f"{item.source:<{source_w}}  {item.title[:title_w]:<{title_w}}  {date_str:<{date_w}}  {tags_str}"
        )


def format_sources_table(sources) -> None:
    if not sources:
        print("No sources configured.")
        return

    name_w = max(len("Name"), *(len(s.name) for s in sources))
    rss_w = len("RSS")

    header = f"{'Name':<{name_w}}  {'RSS':<{rss_w}}  Tags"
    print(header)
    print("-" * len(header))

    for s in sources:
        rss_str = "yes" if s.rss else "no"
        tags_str = ",".join(s.tags)
        print(f"{s.name:<{name_w}}  {rss_str:<{rss_w}}  {tags_str}")
