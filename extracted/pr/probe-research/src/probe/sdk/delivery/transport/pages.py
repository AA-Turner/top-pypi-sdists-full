"""iter_pages: every item of a cursor-paged list route, following `X-Next-Cursor` (`Page`) until the
server sends none. The one cursor loop the SDK has (Reader, compare and `client.runs.iter` use it)."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any

from ... import errors
from .transport import Page, Transport


def iter_pages(
    transport: Transport, path: str, query: Mapping[str, Any] | None = None, *, first_page: Page | None = None
) -> Iterator[Any]:
    """Yield every item of `path`, one page per request; each request carries `query` plus the last
    page's cursor. Lazy: a caller that stops early sends no further request."""
    page_query = dict(query or {})
    seen: set[str] = set()
    while True:
        page = first_page if first_page is not None else transport.get_page(path, params=page_query)
        first_page = None
        yield from page.items
        if not page.next_cursor:
            return
        if page.next_cursor in seen or page.next_cursor == page_query.get("cursor"):
            # A page already read, again (A, B, A...): a server bug, never the end of the list.
            raise errors.ServerError(
                f"GET {path} answered a cursor it had already sent (a page read before), so paging stopped"
            )
        seen.add(page.next_cursor)
        page_query["cursor"] = page.next_cursor
