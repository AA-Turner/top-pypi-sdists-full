from __future__ import annotations

import asyncio
import threading
import time
from collections.abc import AsyncIterator, Iterator, Mapping
from typing import Any, Generic, TypeVar

import httpx

from .._version import __version__
from ..errors import APIConnectionError, APIStatusError, SailforkError
from .agent import agent_headers
from .auth import env_host, normalize_host, resolve_token, resolve_token_async
from .http import (
    API_VERSION,
    Prepared,
    SSEDecoder,
    backoff,
    connection_error,
    decode,
    finish,
    json_line,
    parse,
    prepare,
    retry_delay,
    status_error,
)
from .ops import Done, Held, Model, OpMeta, Page, RequestOptions, Result, SSEEvent, WaitAnswer

__all__ = [
    "AsyncCore",
    "AsyncPaginator",
    "Core",
    "Done",
    "Held",
    "Model",
    "OpMeta",
    "Page",
    "Paginator",
    "RequestOptions",
    "Result",
    "SSEEvent",
    "WaitAnswer",
]

T = TypeVar("T")

WAIT_WINDOW = 55
DEFAULT_WAIT_TIMEOUT = 600
USER_AGENT = f"sailfork-python/{__version__}"
WAIT_OP = OpMeta(
    id="waits.wait",
    method="POST",
    path="/api/waits",
    body_params=("target", "until", "timeout", "waited", "baseline"),
    effect="read",
    retry="safe",
    long=True,
)
_TIMEOUT = httpx.Timeout(60.0, connect=10.0)
_STREAM_TIMEOUT = httpx.Timeout(10.0, read=120.0)


def _host(option: str | None) -> str:
    if option:
        found = normalize_host(option)
        if found is None:
            raise ValueError(f"not a host: {option!r}")
        return found
    return env_host()


class _Shared:
    def __init__(
        self,
        token: str | None,
        host: str | None,
        max_retries: int,
        headers: Mapping[str, str] | None,
        timeout: float | httpx.Timeout | None = None,
    ) -> None:
        self.host = _host(host)
        self.timeout = None if timeout is None else httpx.Timeout(timeout)
        self.max_retries = max_retries
        self._option_token = token
        self._token: str | None = None
        self._token_known = False
        self._lock = threading.Lock()
        self._extra = dict(headers or {})
        self._agent = agent_headers()

    def _headers(self, prepared: Prepared | None, token: str | None, accept: str = "application/json") -> dict[str, str]:
        headers = {
            "accept": accept,
            "sailfork-version": API_VERSION,
            "user-agent": USER_AGENT,
            **self._agent,
            **self._extra,
        }
        if token:
            headers["authorization"] = f"Bearer {token}"
        if prepared is not None:
            if prepared.key:
                headers["idempotency-key"] = prepared.key
            headers.update(prepared.headers)
        return headers

    def _timeout(self, op: OpMeta, prepared: Prepared) -> httpx.Timeout | None:
        if prepared.timeout is not None:
            return httpx.Timeout(prepared.timeout, connect=10.0)
        if op.long:
            return httpx.Timeout(WAIT_WINDOW + 30.0, connect=10.0)
        return self.timeout

    def _retries(self, opts: RequestOptions) -> int:
        return self.max_retries if opts.max_retries is None else opts.max_retries


class Core(_Shared):
    """Synchronous transport. The generated resources call `request` and `paginate`."""

    def __init__(
        self,
        *,
        token: str | None = None,
        host: str | None = None,
        max_retries: int = 2,
        timeout: float | httpx.Timeout | None = None,
        headers: Mapping[str, str] | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        super().__init__(token, host, max_retries, headers, timeout)
        self._owns = http_client is None
        self._http = http_client or httpx.Client(
            timeout=_TIMEOUT if timeout is None else timeout
        )

    def close(self) -> None:
        if self._owns:
            self._http.close()

    def __enter__(self) -> Core:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def token(self) -> str | None:
        with self._lock:
            if not self._token_known:
                self._token = resolve_token(self.host, self._option_token)
                self._token_known = True
            return self._token

    def request(
        self,
        op: OpMeta,
        params: dict[str, Any],
        *,
        model: Any,
        options: RequestOptions | None = None,
    ) -> Any:
        """Run one operation. Returns the parsed model, or `Done[T]` / `Held` when `op.held`."""
        opts = options or RequestOptions()
        prepared = prepare(op, params, opts, self.host)
        response = self._send(op, prepared, opts)
        return finish(op, response, model, self.host)

    def _send(self, op: OpMeta, prepared: Prepared, opts: RequestOptions) -> httpx.Response:
        headers = self._headers(prepared, self.token())
        timeout = self._timeout(op, prepared)
        attempt = polls = 0
        while True:
            err: SailforkError
            try:
                kwargs: dict[str, Any] = {} if timeout is None else {"timeout": timeout}
                response = self._http.request(
                    prepared.method,
                    prepared.url,
                    params=prepared.query,
                    json=prepared.body if prepared.has_body else None,
                    content=prepared.content,
                    headers=headers,
                    **kwargs,
                )
            except httpx.TransportError as exc:
                err = connection_error(exc)
            else:
                if response.status_code < 400:
                    return response
                err = status_error(response)
            step = retry_delay(op, err, attempt, polls, self._retries(opts))
            if step is None:
                raise err
            delay, spends = step
            attempt += spends
            polls += not spends
            time.sleep(delay)

    def paginate(
        self,
        op: OpMeta,
        params: dict[str, Any],
        *,
        model: Any,
        options: RequestOptions | None = None,
        cursor_param: str = "after",
    ) -> Paginator[Any]:
        return Paginator(self, op, params, model, options, cursor_param)

    def wait(
        self,
        target: dict[str, Any],
        *,
        until: str | None = None,
        timeout: float = DEFAULT_WAIT_TIMEOUT,
    ) -> WaitAnswer:
        """Long-poll `POST /api/waits` window after window until `met`, `failed`, `none` or `timeout` seconds pass."""
        started = time.monotonic()
        baseline: Any = None
        while True:
            elapsed = time.monotonic() - started
            window = max(1, min(WAIT_WINDOW, int(timeout - elapsed)))
            answer = self.request(
                WAIT_OP,
                _wait_params(target, until, window, elapsed, baseline),
                model=WaitAnswer,
            )
            if answer.state != "pending" or time.monotonic() - started >= timeout:
                return answer
            baseline = answer.baseline

    def sse(
        self,
        path: str,
        query: Mapping[str, Any] | None = None,
        *,
        last_event_id: str | None = None,
        options: RequestOptions | None = None,
    ) -> Iterator[SSEEvent]:
        """Server-sent events, reconnecting with `Last-Event-ID` when the connection drops."""
        opts = options or RequestOptions()
        decoder = SSEDecoder(last_event_id)
        token = self.token()
        failures = 0
        while True:
            headers = self._headers(None, token, "text/event-stream") | (opts.headers or {})
            if decoder.last_id:
                headers["last-event-id"] = decoder.last_id
            got = False
            err: SailforkError | None = None
            try:
                with self._http.stream(
                    "GET",
                    _url(self.host, path),
                    params=_query(query),
                    headers=headers,
                    timeout=_STREAM_TIMEOUT,
                ) as response:
                    if response.status_code >= 400:
                        response.read()
                        err = status_error(response)
                    else:
                        decoder.restart()
                        for line in response.iter_lines():
                            event = decoder.feed(line)
                            if event is not None:
                                got = True
                                yield event
            except httpx.TransportError as exc:
                err = connection_error(exc)
            if got:
                failures = 0
            else:
                failures += 1
            if err is not None and not _resumable(err):
                raise err
            if failures > self._retries(opts):
                raise err or APIConnectionError("the event stream ended without an event")
            time.sleep(_pause(decoder, failures))

    def ndjson(
        self,
        method: str,
        path: str,
        query: Mapping[str, Any] | None = None,
        body: Any = None,
        *,
        options: RequestOptions | None = None,
    ) -> Iterator[Any]:
        """A newline-delimited JSON response, one parsed value per line. A dropped stream is not resumed."""
        opts = options or RequestOptions()
        headers = self._headers(None, self.token(), "application/x-ndjson") | (opts.headers or {})
        try:
            with self._http.stream(
                method.upper(),
                _url(self.host, path),
                params=_query(query),
                json=body,
                headers=headers,
                timeout=_STREAM_TIMEOUT,
            ) as response:
                if response.status_code >= 400:
                    response.read()
                    raise status_error(response)
                for line in response.iter_lines():
                    value = json_line(line)
                    if value is not None:
                        yield value
        except httpx.TransportError as exc:
            raise connection_error(exc) from exc


class AsyncCore(_Shared):
    """Asynchronous transport; the same surface as `Core`."""

    def __init__(
        self,
        *,
        token: str | None = None,
        host: str | None = None,
        max_retries: int = 2,
        timeout: float | httpx.Timeout | None = None,
        headers: Mapping[str, str] | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        super().__init__(token, host, max_retries, headers, timeout)
        self._owns = http_client is None
        self._http = http_client or httpx.AsyncClient(
            timeout=_TIMEOUT if timeout is None else timeout
        )
        self._token_task: asyncio.Task[str | None] | None = None

    async def aclose(self) -> None:
        if self._owns:
            await self._http.aclose()

    async def __aenter__(self) -> AsyncCore:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    async def token(self) -> str | None:
        if self._token_known:
            return self._token
        if self._token_task is None:
            self._token_task = asyncio.ensure_future(resolve_token_async(self.host, self._option_token))
        self._token = await asyncio.shield(self._token_task)
        self._token_known = True
        return self._token

    async def request(
        self,
        op: OpMeta,
        params: dict[str, Any],
        *,
        model: Any,
        options: RequestOptions | None = None,
    ) -> Any:
        opts = options or RequestOptions()
        prepared = prepare(op, params, opts, self.host)
        response = await self._send(op, prepared, opts)
        return finish(op, response, model, self.host)

    async def _send(self, op: OpMeta, prepared: Prepared, opts: RequestOptions) -> httpx.Response:
        headers = self._headers(prepared, await self.token())
        timeout = self._timeout(op, prepared)
        attempt = polls = 0
        while True:
            err: SailforkError
            try:
                kwargs: dict[str, Any] = {} if timeout is None else {"timeout": timeout}
                response = await self._http.request(
                    prepared.method,
                    prepared.url,
                    params=prepared.query,
                    json=prepared.body if prepared.has_body else None,
                    content=prepared.content,
                    headers=headers,
                    **kwargs,
                )
            except httpx.TransportError as exc:
                err = connection_error(exc)
            else:
                if response.status_code < 400:
                    return response
                err = status_error(response)
            step = retry_delay(op, err, attempt, polls, self._retries(opts))
            if step is None:
                raise err
            delay, spends = step
            attempt += spends
            polls += not spends
            await asyncio.sleep(delay)

    def paginate(
        self,
        op: OpMeta,
        params: dict[str, Any],
        *,
        model: Any,
        options: RequestOptions | None = None,
        cursor_param: str = "after",
    ) -> AsyncPaginator[Any]:
        return AsyncPaginator(self, op, params, model, options, cursor_param)

    async def wait(
        self,
        target: dict[str, Any],
        *,
        until: str | None = None,
        timeout: float = DEFAULT_WAIT_TIMEOUT,
    ) -> WaitAnswer:
        started = time.monotonic()
        baseline: Any = None
        while True:
            elapsed = time.monotonic() - started
            window = max(1, min(WAIT_WINDOW, int(timeout - elapsed)))
            answer = await self.request(
                WAIT_OP,
                _wait_params(target, until, window, elapsed, baseline),
                model=WaitAnswer,
            )
            if answer.state != "pending" or time.monotonic() - started >= timeout:
                return answer
            baseline = answer.baseline

    async def sse(
        self,
        path: str,
        query: Mapping[str, Any] | None = None,
        *,
        last_event_id: str | None = None,
        options: RequestOptions | None = None,
    ) -> AsyncIterator[SSEEvent]:
        opts = options or RequestOptions()
        decoder = SSEDecoder(last_event_id)
        token = await self.token()
        failures = 0
        while True:
            headers = self._headers(None, token, "text/event-stream") | (opts.headers or {})
            if decoder.last_id:
                headers["last-event-id"] = decoder.last_id
            got = False
            err: SailforkError | None = None
            try:
                async with self._http.stream(
                    "GET",
                    _url(self.host, path),
                    params=_query(query),
                    headers=headers,
                    timeout=_STREAM_TIMEOUT,
                ) as response:
                    if response.status_code >= 400:
                        await response.aread()
                        err = status_error(response)
                    else:
                        decoder.restart()
                        async for line in response.aiter_lines():
                            event = decoder.feed(line)
                            if event is not None:
                                got = True
                                yield event
            except httpx.TransportError as exc:
                err = connection_error(exc)
            if got:
                failures = 0
            else:
                failures += 1
            if err is not None and not _resumable(err):
                raise err
            if failures > self._retries(opts):
                raise err or APIConnectionError("the event stream ended without an event")
            await asyncio.sleep(_pause(decoder, failures))

    async def ndjson(
        self,
        method: str,
        path: str,
        query: Mapping[str, Any] | None = None,
        body: Any = None,
        *,
        options: RequestOptions | None = None,
    ) -> AsyncIterator[Any]:
        opts = options or RequestOptions()
        headers = self._headers(None, await self.token(), "application/x-ndjson") | (opts.headers or {})
        try:
            async with self._http.stream(
                method.upper(),
                _url(self.host, path),
                params=_query(query),
                json=body,
                headers=headers,
                timeout=_STREAM_TIMEOUT,
            ) as response:
                if response.status_code >= 400:
                    await response.aread()
                    raise status_error(response)
                async for line in response.aiter_lines():
                    value = json_line(line)
                    if value is not None:
                        yield value
        except httpx.TransportError as exc:
            raise connection_error(exc) from exc


def _url(host: str, path: str) -> str:
    return host + "/" + path.lstrip("/")


def _query(query: Mapping[str, Any] | None) -> httpx.QueryParams:
    return httpx.QueryParams([(k, "true" if v is True else "false" if v is False else str(v)) for k, v in (query or {}).items() if v is not None])


def _pause(decoder: SSEDecoder, failures: int) -> float:
    if decoder.retry is not None:
        return decoder.retry
    return backoff(failures) if failures else 0.2


def _resumable(err: SailforkError) -> bool:
    return isinstance(err, APIConnectionError) or (isinstance(err, APIStatusError) and err.status in {408, 429, 500, 502, 503, 504})


def _wait_params(
    target: dict[str, Any], until: str | None, window: int, elapsed: float, baseline: Any
) -> dict[str, Any]:
    return {
        "target": target,
        "until": until,
        "timeout": window,
        "waited": int(elapsed) if elapsed else None,
        "baseline": baseline,
    }


def _split(data: Any, cursor_param: str) -> tuple[list[Any], str | None, bool]:
    if isinstance(data, list):
        return list(data), None, False  # pyright: ignore[reportUnknownArgumentType]
    if not isinstance(data, dict):
        raise SailforkError("a paginated response must be an object or a list")
    fields: dict[str, Any] = data  # pyright: ignore[reportUnknownVariableType]
    lists = [k for k, v in fields.items() if isinstance(v, list)]
    key = "items" if "items" in lists else lists[0] if len(lists) == 1 else None
    if key is None:
        raise SailforkError(f"cannot tell which field of the page holds the items (lists: {lists or 'none'})")
    raw = fields.get("cursor") or fields.get("nextCursor")
    cursor = str(raw) if raw not in (None, "") else None
    more = fields.get("more")
    return list(fields[key]), cursor, cursor is not None and more is not False


class _PaginatorBase(Generic[T]):
    def __init__(
        self, op: OpMeta, params: dict[str, Any], model: Any, options: RequestOptions | None, cursor_param: str
    ) -> None:
        if cursor_param not in (*op.query_params, *op.body_params):
            raise TypeError(f"{op.id} cannot page: it takes no {cursor_param}")
        self._op = op
        self._params = dict(params)
        self._model = model
        self._options = options
        self._cursor_param = cursor_param
        self._cursor: str | None = self._params.get(cursor_param)
        self._more = True
        self._buffer: list[T] = []

    def _call_params(self) -> dict[str, Any]:
        return {**self._params, self._cursor_param: self._cursor}

    def _absorb(self, data: Any) -> Page[T]:
        items, cursor, more = _split(data, self._cursor_param)
        parsed: list[T] = [parse(self._model, item) for item in items]
        self._more = more and cursor != self._cursor
        self._cursor = cursor
        return Page(parsed, cursor, self._more)


class Paginator(_PaginatorBase[T]):
    """Iterates every item lazily; `.page()` reads one page at a time instead."""

    def __init__(self, core: Core, *args: Any) -> None:
        super().__init__(*args)
        self._core = core

    def _fetch(self) -> Page[T]:
        opts = self._options or RequestOptions()
        prepared = prepare(self._op, self._call_params(), opts, self._core.host)
        response = self._core._send(self._op, prepared, opts)  # pyright: ignore[reportPrivateUsage]
        return self._absorb(decode(response))

    def page(self) -> Page[T]:
        """The next page: items buffered by iteration first, else one request. Empty once exhausted."""
        if self._buffer:
            items, self._buffer = self._buffer, []
            return Page(items, self._cursor, self._more)
        if not self._more:
            return Page([], self._cursor, False)
        return self._fetch()

    def __iter__(self) -> Iterator[T]:
        while True:
            if self._buffer:
                yield self._buffer.pop(0)
                continue
            if not self._more:
                return
            self._buffer = self._fetch().items


class AsyncPaginator(_PaginatorBase[T]):
    def __init__(self, core: AsyncCore, *args: Any) -> None:
        super().__init__(*args)
        self._core = core

    async def _fetch(self) -> Page[T]:
        opts = self._options or RequestOptions()
        prepared = prepare(self._op, self._call_params(), opts, self._core.host)
        response = await self._core._send(self._op, prepared, opts)  # pyright: ignore[reportPrivateUsage]
        return self._absorb(decode(response))

    async def page(self) -> Page[T]:
        if self._buffer:
            items, self._buffer = self._buffer, []
            return Page(items, self._cursor, self._more)
        if not self._more:
            return Page([], self._cursor, False)
        return await self._fetch()

    def __aiter__(self) -> AsyncIterator[T]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[T]:
        while True:
            if self._buffer:
                yield self._buffer.pop(0)
                continue
            if not self._more:
                return
            self._buffer = (await self._fetch()).items
