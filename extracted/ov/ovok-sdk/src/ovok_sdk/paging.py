"""Paged results and the loaders for each list format Ovok returns."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from functools import partial
from typing import Any, Generic, TypeVar

from ovok_sdk.http.url import QueryValue, to_query_string

T = TypeVar("T")
K = TypeVar("K")

Json = Mapping[str, Any]

NON_MATCH_SEARCH_MODES = frozenset({"include", "outcome"})
NEXT_RELATION = "next"
QUERY_START = "?"
FIRST_NUMBERED_PAGE = 0


@dataclass(frozen=True)
class Page(Generic[T]):
    """One page of a list, able to load the pages after it.

    Attributes:
        data: Items on this page.
        total: Total number of items across all pages, when the API reports it.

    Examples:
        >>> for patient in ovok.fhir.search("Patient").auto_paging_iter():
        ...     print(patient["id"])
    """

    data: list[T]
    total: int | None
    _load_next: NextPage[T] | None = field(default=None, repr=False, compare=False)

    @property
    def has_more(self) -> bool:
        """Whether a later page exists."""
        return self._load_next is not None

    def next_page(self) -> Page[T] | None:
        """Load the next page.

        Returns:
            The next page, or None when this is the last one.
        """
        return None if self._load_next is None else self._load_next()

    def auto_paging_iter(self) -> Iterator[T]:
        """Every item from this page on, loading each later page as the walk reaches it.

        Yields:
            Each item, in order.
        """
        page: Page[T] | None = self
        while page is not None:
            yield from page.data
            page = page.next_page()


NextPage = Callable[[], Page[T]]


def bundle_page(bundle: Json, load_next: Callable[[str], Page[Any]]) -> Page[Any]:
    """Follows the next link by its query only: Medplum writes its own host there, and Ovok is the only door."""
    next_url = _next_url_of(bundle)
    next_query = None if next_url is None else _query_of(next_url)
    return Page(_matches_of(bundle), bundle.get("total"), _follow(next_query, load_next))


def numbered_pages(load: Callable[[int], Json], first_page: int = FIRST_NUMBERED_PAGE) -> Page[Any]:
    """Ovok's page-numbered lists: `{total, page, count, resources}` with `page` 0-based."""
    return _numbered_page(load, first_page)


def numbered_route_pages(read: Callable[[str], Json], path: str, query: Mapping[str, QueryValue]) -> Page[Any]:
    """Lists a page-numbered route with Ovok's query encoding; `query["page"]` is the first page loaded."""

    def load(page: int) -> Json:
        return read(f"{path}{to_query_string({**query, 'page': page})}")

    first_page = query.get("page")
    return numbered_pages(load, first_page if isinstance(first_page, int) else FIRST_NUMBERED_PAGE)


def cursor_pages(load: Callable[[str | None], Json]) -> Page[Any]:
    """Ovok's cursor lists: `{items, nextCursor}`, with the cursor passed back unchanged."""
    return _cursor_page(load, None)


def payload_pages(load: Callable[[int | None], Json], first_page: int | None = None) -> Page[Any]:
    """Payload CMS lists: `{docs, totalDocs, nextPage}` with 1-based pages."""
    return _payload_page(load, first_page)


def _numbered_page(load: Callable[[int], Json], page_number: int) -> Page[Any]:
    result = load(page_number)
    resources = result["resources"]
    reached = (result["page"] + 1) * result["count"]
    # An empty page ends the walk, so a zero `count` cannot loop forever.
    has_more = bool(resources) and reached < result["total"]
    next_number = result["page"] + 1 if has_more else None
    return Page(resources, result["total"], _follow(next_number, partial(_numbered_page, load)))


def _cursor_page(load: Callable[[str | None], Json], cursor: str | None) -> Page[Any]:
    result = load(cursor)
    return Page(result["items"], None, _follow(result.get("nextCursor"), partial(_cursor_page, load)))


def _payload_page(load: Callable[[int | None], Json], page_number: int | None) -> Page[Any]:
    result = load(page_number)
    return Page(result["docs"], result.get("totalDocs"), _follow(result.get("nextPage"), partial(_payload_page, load)))


def _follow(next_key: K | None, load_page: Callable[[K], Page[T]]) -> NextPage[T] | None:
    return None if next_key is None else partial(load_page, next_key)


def _next_url_of(bundle: Json) -> str | None:
    links = bundle.get("link") or []
    return next((link.get("url") for link in links if link.get("relation") == NEXT_RELATION), None)


def _matches_of(bundle: Json) -> list[Any]:
    entries = bundle.get("entry") or []
    return [entry["resource"] for entry in entries if _is_match(entry) and "resource" in entry]


def _is_match(entry: Json) -> bool:
    return (entry.get("search") or {}).get("mode") not in NON_MATCH_SEARCH_MODES


def _query_of(url: str) -> str:
    start = url.find(QUERY_START)
    return "" if start == -1 else url[start:]
