"""Fetch logic for epsin sources.

This module provides the ``fetch_source`` function that retrieves items from
a configured source.  RSS and scrape implementations will be fleshed out by
other tasks; the version here is a functional stub that returns an empty
list so the CLI can be wired up and tested end-to-end.
"""

from __future__ import annotations

from epsin.models import Item, Source


def fetch_source(source: Source, *, include_content: bool = False) -> list[Item]:
    """Fetch items from *source*.

    Parameters
    ----------
    source:
        A configured source to fetch from.
    include_content:
        When True, populate ``content_md`` on returned items.

    Returns
    -------
    list[Item]
        Scraped items (empty list for this stub).
    """
    _ = include_content  # acknowledged; stubs ignore it
    return []
