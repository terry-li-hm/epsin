from __future__ import annotations

import os
from pathlib import Path

import yaml

from epsin.models import Source


def _xdg_config_home() -> Path:
    raw = os.getenv("XDG_CONFIG_HOME")
    if raw:
        return Path(raw).expanduser()
    return Path.home() / ".config"


def default_config_path() -> Path:
    return _xdg_config_home() / "epsin" / "sources.yaml"


def bundled_sources_path() -> Path:
    return Path(__file__).with_name("sources") / "default.yaml"


def load_sources(config_path: str | Path | None = None) -> list[Source]:
    if config_path is not None:
        path = Path(config_path).expanduser()
        if not path.exists():
            raise FileNotFoundError(f"Config not found: {path}")
        return _parse_sources(path)

    user_path = default_config_path()
    if user_path.exists():
        return _parse_sources(user_path)

    bundled = bundled_sources_path()
    if bundled.exists():
        return _parse_sources(bundled)

    raise FileNotFoundError(f"No sources config found. Create {user_path} or pass --config.")


def _parse_sources(path: Path) -> list[Source]:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}

    sources: list[Source] = []
    for entry in data.get("sources", []):
        if not isinstance(entry, dict):
            continue
        sources.append(
            Source(
                name=entry.get("name", ""),
                url=entry.get("url", ""),
                tags=entry.get("tags", []),
                rss=entry.get("rss"),
                extractor=entry.get("extractor"),
                cadence=entry.get("cadence", "weekly"),
            )
        )
    return sources
