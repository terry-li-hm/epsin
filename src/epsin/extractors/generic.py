from __future__ import annotations

import ipaddress
import logging
from datetime import UTC, datetime
from urllib.parse import urlparse

import feedparser
import httpx
import trafilatura

from epsin.models import Item, Source

log = logging.getLogger(__name__)

_HEADERS = {"User-Agent": "epsin/0.1 (AI content scraper; +https://github.com/terry-li-hm/epsin)"}


def _is_safe_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        if not hostname:
            return False
        addr = _resolve_hostname(hostname)
        return not _is_private(addr)
    except Exception:
        return False


def _resolve_hostname(hostname: str) -> str:
    import socket

    return socket.getaddrinfo(hostname, None, socket.AF_INET)[0][4][0]


def _is_private(addr: str) -> bool:
    try:
        return ipaddress.ip_address(addr).is_private
    except ValueError:
        return False


def _parse_date(entry: dict) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        tp = entry.get(key)
        if tp:
            try:
                from time import mktime

                return datetime.fromtimestamp(mktime(tp), tz=UTC)
            except Exception:
                continue
    return None


def _parse_summary(entry: dict) -> str:
    return entry.get("summary", "") or ""


class GenericExtractor:
    def fetch(self, source: Source, full: bool = False) -> list[Item]:
        items: list[Item] = []

        if source.rss:
            items = self._fetch_rss(source, full)
            if items:
                return items

        if source.url:
            items = self._fetch_web(source, full)
            if items:
                return items

        return items

    def _fetch_rss(self, source: Source, full: bool = False) -> list[Item]:
        if not source.rss or not _is_safe_url(source.rss):
            log.warning("Skipping unsafe or missing RSS URL for %s", source.name)
            return []

        try:
            resp = httpx.get(source.rss, headers=_HEADERS, follow_redirects=True, timeout=30)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            log.warning("RSS fetch failed for %s: %s", source.name, exc)
            return []

        feed = feedparser.parse(resp.text)
        if feed.bozo and not feed.entries:
            log.warning("RSS parse error for %s", source.name)
            return []

        items: list[Item] = []
        for entry in feed.entries:
            url = entry.get("link", "")
            title = entry.get("title", "")
            if not title and not url:
                continue
            items.append(
                Item(
                    source=source.name,
                    title=title,
                    url=url,
                    date=_parse_date(entry),
                    summary=_parse_summary(entry),
                    tags=source.tags,
                )
            )

        if full:
            for item in items:
                if item.url and _is_safe_url(item.url):
                    item.content_md = self._extract_content(item.url) or ""

        return items

    def _fetch_web(self, source: Source, full: bool = False) -> list[Item]:
        if not source.url or not _is_safe_url(source.url):
            return []

        try:
            resp = httpx.get(source.url, headers=_HEADERS, follow_redirects=True, timeout=30)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            log.warning("Web fetch failed for %s: %s", source.name, exc)
            return []

        content = self._extract_content(source.url) or resp.text
        if not content:
            return []

        return [
            Item(
                source=source.name,
                title=source.name,
                url=source.url,
                date=None,
                summary=content[:500],
                content_md=content if full else "",
                tags=source.tags,
            )
        ]

    def _extract_content(self, url: str) -> str | None:
        try:
            downloaded = trafilatura.fetch_url(url)
            if not downloaded:
                return None
            return trafilatura.extract(downloaded, include_formatting=True) or None
        except Exception:
            return None
