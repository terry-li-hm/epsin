from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol


@dataclass(slots=True)
class Source:
    name: str
    url: str
    tags: list[str] = field(default_factory=list)
    rss: str | None = None
    extractor: str | None = None
    cadence: str = "weekly"


@dataclass(slots=True)
class Item:
    source: str
    title: str
    url: str
    date: datetime | None = None
    summary: str = ""
    content_md: str = ""
    tags: list[str] = field(default_factory=list)

    def to_dict(self, full: bool = False) -> dict:
        d = {
            "source": self.source,
            "title": self.title,
            "url": self.url,
            "date": self.date.isoformat() if self.date else None,
            "summary": self.summary,
            "tags": self.tags,
        }
        if full:
            d["content_md"] = self.content_md
        return d


class Extractor(Protocol):
    def fetch(self, source: Source, full: bool = False) -> list[Item]: ...
