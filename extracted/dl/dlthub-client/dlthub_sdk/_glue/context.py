"""The context threaded through every entity and collection.

The only mode-aware code in the SDK: ``run``, ``count``, ``page``, ``stream`` and
``poll`` return a value, a coroutine or an async iterable depending on the
transport, so a domain method has one body for both modes.
"""

from __future__ import annotations

# Python internals
import asyncio
import time
from dataclasses import dataclass, replace
from functools import cached_property
from typing import (
    TYPE_CHECKING,
    Any,
    AsyncIterable,
    AsyncIterator,
    Awaitable,
    Callable,
    Generic,
    Iterable,
    Iterator,
    Literal,
    Protocol,
    Sequence,
    TypeVar,
    cast,
)

# Current package
from dlthub_sdk._glue.enums import EntityKind
from dlthub_sdk._glue.urls import DEFAULT_BASE_URL
from dlthub_sdk.errors import ScopeMissing, WaitTimeout

if TYPE_CHECKING:
    # Typing only: a runtime import of the transport pulls every generated
    # operation that it wraps into `import dlthub_sdk`.
    # Current package
    from dlthub_sdk._gen.api.types import Unset
    from dlthub_sdk._glue.transport import AnyTransport, AsyncTransport, Transport

Sync = Literal["sync"]
"""Mode of a client from :func:`connect`, as in `Runtime[Sync]`.

Calls return values and listings return iterables.
"""

Async = Literal["async"]
"""Mode of a client from :func:`connect_async`, as in `Runtime[Async]`.

Calls return awaitables and listings return async iterables.
"""

M = TypeVar("M", Sync, Async)
R = TypeVar("R")
P = TypeVar("P")
P_co = TypeVar("P_co", covariant=True)

PAGE_SIZE = 100

#: The runtime caps a count here, so a count equal to it means "at least this
#: many", not exactly this many.
COUNT_CEILING = 10_001

#: A poll starts fast and backs off to a ceiling: a short job run returns at once,
#: and a long one costs few requests.
POLL_FIRST_DELAY = 1.0
POLL_GROWTH = 1.5
POLL_MAX_DELAY = 10.0


#: One page of rows, given a transport, a limit and an offset. A collection
#: declares this once and both ``count`` and ``page`` consume it.
Listing = Callable[["AnyTransport", int, int], "_PageOf[P] | Awaitable[_PageOf[P]]"]


def _total(_ctx: _Ctx[Any], page: _PageOf[object]) -> int:
    # Shaped like a parse so `run` can drive it. The context goes unused.
    return int(page.total or 0)


@dataclass
class _Cursor:
    """The position of a walk, so both modes share the arithmetic.

    Attributes:
        at: The next row to ask the server for.
        remaining: Rows the caller still wants, or ``None`` for all of them.
    """

    at: int
    remaining: int | None

    @property
    def wants_more(self) -> bool:
        """Whether another page is worth fetching.

        Returns:
            False when the limit of the caller is satisfied, so ``limit=0``
            fetches nothing at all.
        """
        return self.remaining is None or self.remaining > 0

    @property
    def take(self) -> int:
        """How many rows to ask for next.

        Returns:
            A full page, or only what is left of the limit.
        """
        return PAGE_SIZE if self.remaining is None else min(PAGE_SIZE, self.remaining)

    def advance(self, rows: int, total: int) -> bool:
        """Account for a page just yielded.

        Args:
            rows: How many rows it held.
            total: How many rows the server says match.

        Returns:
            True when the walk is over. An empty page ends it, so a server that
            reports more rows than it returns cannot loop forever.
        """
        self.at += rows
        if self.remaining is not None:
            self.remaining -= rows
        # The runtime rejects an offset at or past the ceiling, so a saturated total
        # ends the walk there. The rows beyond it need a narrower filter.
        return not rows or self.at >= min(total, COUNT_CEILING)


@dataclass
class _Backoff:
    """When to poll next, so both modes share the arithmetic.

    Attributes:
        deadline: Monotonic time when the wait of the caller ends, or ``None``.
        delay: The next sleep, before the deadline clamps it.
    """

    deadline: float | None
    delay: float

    @property
    def expired(self) -> bool:
        """Whether the deadline has passed.

        Returns:
            True once there is no point asking again.
        """
        return self.deadline is not None and time.monotonic() >= self.deadline

    def sleep_for(self) -> float:
        """Take the next sleep and grow the one after it.

        Returns:
            Seconds to wait, never past the deadline, so a wait does not
            overshoot a timeout by most of an interval.
        """
        wait = self.delay
        self.delay = min(self.delay * POLL_GROWTH, POLL_MAX_DELAY)
        if self.deadline is None:
            return wait
        return max(0.0, min(wait, self.deadline - time.monotonic()))


class _PageOf(Protocol[P_co]):
    """One page of a generated list response, whatever it lists."""

    @property
    def items(self) -> Sequence[P_co] | Unset:
        """The rows on this page."""

    @property
    def total(self) -> int | Unset:
        """How many rows match, capped at :data:`COUNT_CEILING`."""


@dataclass(frozen=True, repr=False)
class _Ctx(Generic[M]):
    """Transport plus the scope resolved so far.

    :meth:`narrow` copies the scope and keeps the transport, so navigation never
    rebuilds a client.
    """

    transport: AnyTransport
    base_url: str = DEFAULT_BASE_URL
    organization_id: str | None = None
    workspace_id: str | None = None
    dataplane_url: str | None = None
    job_id: str | None = None

    @cached_property
    def is_async(self) -> bool:
        """Whether the transport of this context awaits.

        The SDK reads it from the lifecycle method, the only name that the two
        protocols spell differently. So a renamed operation cannot break the
        detection.

        Returns:
            True for an async transport.
        """
        return hasattr(self.transport, "aclose")

    def narrow(
        self,
        *,
        organization_id: str | None = None,
        workspace_id: str | None = None,
        dataplane_url: str | None = None,
        job_id: str | None = None,
    ) -> _Ctx[M]:
        """Return a context with the given scope applied on top of this one.

        Omitted values are inherited. Scope values only accumulate: ``None`` keeps
        the current value.

        Args:
            organization_id: Organization to scope to, if any.
            workspace_id: Workspace to scope to, if any.
            dataplane_url: Data plane of the workspace, if known.
            job_id: Job to scope to, if any.

        Returns:
            A narrowed context that shares the transport of this one.
        """
        return replace(
            self,
            organization_id=(
                self.organization_id if organization_id is None else organization_id
            ),
            workspace_id=self.workspace_id if workspace_id is None else workspace_id,
            dataplane_url=(
                self.dataplane_url if dataplane_url is None else dataplane_url
            ),
            job_id=self.job_id if job_id is None else job_id,
        )

    def run(
        self,
        call: Callable[[AnyTransport], P | Awaitable[P]],
        parse: Callable[[_Ctx[Any], P], R],
    ) -> R | Awaitable[R]:
        """Perform one transport call and parse its payload.

        Args:
            call: Receives the transport, returns its payload (or an awaitable).
            parse: An entity's ``_from_payload``, which this context is passed to.

        Returns:
            The domain object, or a coroutine yielding it when async.
        """
        if self.is_async:

            async def _awaited() -> R:
                payload = await cast("Awaitable[P]", call(self.transport))
                return parse(self, payload)

            return _awaited()
        return parse(self, cast("P", call(self.transport)))

    def count(self, listing: Listing[object]) -> int | Awaitable[int]:
        """Ask how many rows a listing yields, without reading them.

        Args:
            listing: The collection's listing, as passed to :meth:`page`.

        Returns:
            The row count, or a coroutine yielding it when async. Saturates at
            :data:`COUNT_CEILING`.
        """
        # One row, because only the page's `total` is read.
        return self.run(lambda t: listing(t, 1, 0), _total)

    def page(
        self,
        listing: Listing[P],
        parse: Callable[[_Ctx[Any], P], R],
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Iterable[R] | AsyncIterable[R]:
        """Walk limit/offset pages lazily, and parse each row when it is yielded.

        Args:
            listing: The collection's listing.
            parse: An entity's ``_from_payload``, which this context is passed to.
            limit: The most rows to return. ``None`` returns every row up to row
                10,100, where the runtime stops paging.
            offset: The number of rows that the runtime skips first.

        Returns:
            An ``Iterable`` of entities, or an ``AsyncIterable`` when async.

        Raises:
            ValueError: ``limit`` or ``offset`` is negative.
        """
        # Validated here, not in the generators: a generator body runs only when
        # the iteration starts.
        if limit is not None and limit < 0:
            raise ValueError(f"limit must not be negative, got {limit}")
        if offset < 0:
            raise ValueError(f"offset must not be negative, got {offset}")
        if self.is_async:
            return self._awalk(listing, parse, _Cursor(offset, limit))
        return self._walk(listing, parse, _Cursor(offset, limit))

    def _take_page(
        self,
        page: _PageOf[P],
        parse: Callable[[_Ctx[Any], P], R],
        cursor: _Cursor,
    ) -> tuple[list[R], bool]:
        """Parse one page and account for it, so both walks share the arithmetic.

        Args:
            page: What the listing returned.
            parse: An entity's ``_from_payload``, which this context is passed to.
            cursor: Advanced by the number of rows the page held.

        Returns:
            The entities of the page, and whether the walk is over.
        """
        rows = list(page.items or [])
        parsed = [parse(self, row) for row in rows]
        return parsed, cursor.advance(len(rows), int(page.total or 0))

    def _walk(
        self,
        listing: Listing[P],
        parse: Callable[[_Ctx[Any], P], R],
        cursor: _Cursor,
    ) -> Iterator[R]:
        while cursor.wants_more:
            page = cast("_PageOf[P]", listing(self.transport, cursor.take, cursor.at))
            parsed, done = self._take_page(page, parse, cursor)
            yield from parsed
            if done:
                return

    async def _awalk(
        self,
        listing: Listing[P],
        parse: Callable[[_Ctx[Any], P], R],
        cursor: _Cursor,
    ) -> AsyncIterator[R]:
        while cursor.wants_more:
            page = await cast(
                "Awaitable[_PageOf[P]]",
                listing(self.transport, cursor.take, cursor.at),
            )
            parsed, done = self._take_page(page, parse, cursor)
            for row in parsed:
                yield row
            if done:
                return

    def stream(
        self,
        open_: Callable[[AnyTransport], Iterator[P] | AsyncIterator[P]],
        parse: Callable[[_Ctx[Any], P], R],
    ) -> Iterable[R] | AsyncIterable[R]:
        """Walk an open response body lazily, and parse each row when it arrives.

        Unlike :meth:`page` there is no cursor: the server decides when the body
        ends, so nothing is asked for twice.

        Args:
            open_: Opens the stream on the transport and yields its rows.
            parse: An entity's ``_from_payload``, which this context is passed to.

        Returns:
            An ``Iterable`` of entities, or an ``AsyncIterable`` when async.
        """
        if self.is_async:
            return self._aflow(open_, parse)
        return self._flow(open_, parse)

    def _flow(
        self,
        open_: Callable[[AnyTransport], Iterator[P] | AsyncIterator[P]],
        parse: Callable[[_Ctx[Any], P], R],
    ) -> Iterator[R]:
        for row in cast("Iterator[P]", open_(self.transport)):
            yield parse(self, row)

    async def _aflow(
        self,
        open_: Callable[[AnyTransport], Iterator[P] | AsyncIterator[P]],
        parse: Callable[[_Ctx[Any], P], R],
    ) -> AsyncIterator[R]:
        async for row in cast("AsyncIterator[P]", open_(self.transport)):
            yield parse(self, row)

    def poll(
        self,
        call: Callable[[AnyTransport], P | Awaitable[P]],
        parse: Callable[[_Ctx[Any], P], R],
        settled: Callable[[R], bool],
        *,
        timeout: float | None,
        subject: str,
    ) -> R | Awaitable[R]:
        """Read something repeatedly until it settles.

        It always reads once before it sleeps, so the answer is fresh even when
        the caller already knew that it settled.

        Args:
            call: Receives the transport, returns its payload (or an awaitable).
            parse: An entity's ``_from_payload``, which this context is passed to.
            settled: Whether a parsed value is the final one.
            timeout: The most seconds to wait. ``None`` waits indefinitely.
            subject: What is being waited on, for the timeout message.

        Returns:
            The settled value, or a coroutine yielding it when async.

        Raises:
            WaitTimeout: The deadline passed while it was still unsettled.
            ValueError: ``timeout`` is negative.
        """
        # Validated here, not in the coroutine, which runs only when awaited.
        if timeout is not None and timeout < 0:
            raise ValueError(f"timeout must not be negative, got {timeout}")
        backoff = _Backoff(
            None if timeout is None else time.monotonic() + timeout, POLL_FIRST_DELAY
        )
        if self.is_async:

            async def _awaited() -> R:
                while True:
                    value = parse(
                        self, await cast("Awaitable[P]", call(self.transport))
                    )
                    if settled(value):
                        return value
                    if backoff.expired:
                        raise WaitTimeout(f"{subject} after {timeout}s")
                    await asyncio.sleep(backoff.sleep_for())

            return _awaited()
        while True:
            value = parse(self, cast("P", call(self.transport)))
            if settled(value):
                return value
            if backoff.expired:
                raise WaitTimeout(f"{subject} after {timeout}s")
            time.sleep(backoff.sleep_for())

    def close(self) -> None | Awaitable[None]:
        """Close the connections of the transport.

        Returns:
            ``None``, or a coroutine to await when async.
        """
        if self.is_async:
            return cast("AsyncTransport", self.transport).aclose()
        cast("Transport", self.transport).close()
        return None

    def require_workspace(self) -> str:
        """Return the workspace in scope.

        Returns:
            The workspace ID.

        Raises:
            ScopeMissing: No workspace in scope.
        """
        if self.workspace_id is None:
            raise ScopeMissing(
                "no workspace in scope. Reach this object through a workspace."
            )
        return self.workspace_id

    def require_dataplane(self) -> str:
        """Return the data plane URL of the workspace in scope.

        Returns:
            The base URL of the data plane.

        Raises:
            ScopeMissing: No workspace in scope, so no data plane is known.
        """
        if self.dataplane_url is None:
            raise ScopeMissing(
                "no data plane in scope. Reach this object through a workspace."
            )
        return self.dataplane_url

    def require_organization(self) -> str:
        """Return the organization in scope.

        Returns:
            The organization ID.

        Raises:
            ScopeMissing: No organization in scope.
        """
        if self.organization_id is None:
            raise ScopeMissing("no organization in scope. Pass organization_id.")
        return self.organization_id

    def scope_repr(self) -> str:
        """Render the scope set so far.

        Returns:
            Space-separated ``kind=value`` pairs. Never includes the transport.
        """
        return " ".join(
            f"{label}={value!r}"
            for label, value in (
                (EntityKind.ORGANIZATION, self.organization_id),
                (EntityKind.WORKSPACE, self.workspace_id),
                (EntityKind.JOB, self.job_id),
            )
            if value is not None
        )

    def __repr__(self) -> str:
        scope = self.scope_repr()
        mode = "async" if self.is_async else "sync"
        return f"<_Ctx {mode} {scope}>" if scope else f"<_Ctx {mode} unscoped>"
