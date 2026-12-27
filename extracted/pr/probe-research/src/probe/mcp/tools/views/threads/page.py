"""One page of a board: its columns read one after another, and the cursor that says where the next page starts."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from probe.generated.threads.threads import STATUS_ORDER, ThreadStatus
from probe.mcp.delivery.context import source_changed
from probe.sdk import errors


@dataclass(frozen=True)
class ThreadPlace:
    """Where a page of rows starts: one column's cursor, or the whole board's first cards."""

    status: str | None = None
    cursor: str | None = None

    def to_text(self, shown: str | None = None) -> str:
        """`shown` (`ThreadPage.shown`): the rows this place answered, for a cursor that stops inside the page."""
        return json.dumps({"s": self.status, "c": self.cursor, **({"h": shown} if shown else {})})


def read_place(text: str | None) -> tuple[ThreadPlace, str | None]:
    """`ThreadPlace.to_text`'s place and `shown`."""
    if not text:
        return ThreadPlace(), None
    try:
        place = json.loads(text)
        status, cursor, shown = place["s"], place["c"], place.get("h")
        if any(value is not None and not isinstance(value, str) for value in (status, cursor, shown)):
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        raise errors.ValidationError(
            "malformed cursor: pass the next_cursor value from a previous call with the same arguments", status=422
        ) from None
    return ThreadPlace(status, cursor), shown


@dataclass(frozen=True)
class ThreadPage:
    """`threads` as the board orders them. `next_place` is None once every column is read."""

    threads: list[dict[str, Any]] = field(default_factory=list)
    totals: dict[str, int] = field(default_factory=dict)
    next_place: ThreadPlace | None = None

    @property
    def shown(self) -> str:
        return hashlib.sha256("|".join(str(thread.get("id")) for thread in self.threads).encode()).hexdigest()[:16]

    def check_unmoved(self, shown: str | None) -> None:
        """Refuse to go on inside a page someone reordered: a thread would be skipped with nothing saying so."""
        if shown != self.shown:
            raise source_changed("the threads changed order since that page")


def fetch_thread_page(
    source: Any, place: ThreadPlace, *, project: str | None, status: str | None = None, **filters: Any
) -> ThreadPage:
    """The board's columns one after another: open, in progress, resolved. A column with more ends the page."""
    while True:
        columns = source.fetch_threads(
            project, status=place.status or status, cursor=place.cursor, **filters
        ).get("columns") or []
        threads: list[dict[str, Any]] = []
        next_place = None
        for column in columns:
            threads += [row for row in column.get("threads") or [] if isinstance(row, dict)]
            if column.get("next_cursor"):
                next_place = ThreadPlace(column.get("status"), column["next_cursor"])
                break
        if next_place is None and place.status and status is None:
            next_place = _get_next_column(place.status)
        if threads or next_place is None:
            totals = {str(column.get("status")): column.get("total") or 0 for column in columns}
            return ThreadPage(threads, totals, next_place)
        place = next_place


def _get_next_column(status: str) -> ThreadPlace | None:
    index = STATUS_ORDER.index(ThreadStatus(status)) + 1
    return ThreadPlace(STATUS_ORDER[index].value) if index < len(STATUS_ORDER) else None
