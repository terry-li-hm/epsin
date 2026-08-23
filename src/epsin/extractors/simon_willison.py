from __future__ import annotations

import logging

import feedparser
import httpx

from epsin.extractors.generic import _HEADERS, GenericExtractor, _is_safe_url, _parse_date
from epsin.models import Item, Source

log = logging.getLogger(__name__)


class SimonWillisonExtractor(GenericExtractor):
    def fetch(self, source: Source, full: bool = False) -> list[Item]:
        if not source.rss or not _is_safe_url(source.rss):
            return super().fetch(source, full)

        try:
            resp = httpx.get(source.rss, headers=_HEADERS, follow_redirects=True, timeout=30)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            log.warning("RSS fetch failed for %s: %s", source.name, exc)
            return []

        feed = feedparser.parse(resp.text)
        items: list[Item] = []
        for entry in feed.entries:
            url = entry.get("link", "")
            title = entry.get("title", "")
            summary = self._extract_summary(entry)
            tags = self._extract_tags(entry, source)

            items.append(
                Item(
                    source=source.name,
                    title=title,
                    url=url,
                    date=_parse_date(entry),
                    summary=summary,
                    tags=tags,
                )
            )

        if full:
            for item in items:
                if item.url and _is_safe_url(item.url):
                    item.content_md = self._extract_content(item.url) or ""

        return items

    def _extract_summary(self, entry: dict) -> str:
        summary = entry.get("summary", "") or ""
        if len(summary) > 500:
            summary = summary[:497] + "..."
        return summary

    def _extract_tags(self, entry: dict, source: Source) -> list[str]:
        tags = list(source.tags)
        for term in entry.get("tags", []):
            label = term.get("term", "").lower()
            if label and label not in tags:
                tags.append(label)
        return tags
