from __future__ import annotations

import logging

import httpx
from bs4 import BeautifulSoup

from epsin.extractors.generic import _HEADERS, GenericExtractor, _is_safe_url
from epsin.models import Item, Source

log = logging.getLogger(__name__)


class TheBatchExtractor(GenericExtractor):
    def fetch(self, source: Source, full: bool = False) -> list[Item]:
        if not source.url or not _is_safe_url(source.url):
            return []

        try:
            resp = httpx.get(source.url, headers=_HEADERS, follow_redirects=True, timeout=30)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            log.warning("Fetch failed for %s: %s", source.name, exc)
            return []

        soup = BeautifulSoup(resp.text, "html.parser")
        items: list[Item] = []

        for card in soup.select("a[href]"):
            href = card.get("href", "")
            title_el = card.select_one("h2, h3, h4, [class*='title'], [class*='heading']")
            if not title_el:
                continue
            title = title_el.get_text(strip=True)
            if not title:
                continue

            url = href if href.startswith("http") else f"https://www.deeplearning.ai{href}"

            summary_el = card.select_one("p, [class*='summary'], [class*='description']")
            summary = summary_el.get_text(strip=True) if summary_el else ""

            items.append(
                Item(
                    source=source.name,
                    title=title,
                    url=url,
                    summary=summary,
                    tags=source.tags,
                )
            )

        if full:
            for item in items:
                if item.url and _is_safe_url(item.url):
                    item.content_md = self._extract_content(item.url) or ""

        return items
