from __future__ import annotations

import json
import random
import time
import uuid
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from typing import Any, cast
from urllib.parse import quote, urljoin

import httpx
from pydantic import TypeAdapter
from pydantic_core import to_jsonable_python

from ..errors import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    IdempotencyInProgressError,
    SailforkError,
    UnexpectedHeldError,
    error_for,
)
from .ops import Done, Held, OpMeta, RequestOptions, SSEEvent

API_VERSION = "2026-12-01"
MAX_RETRY_AFTER = 60.0
MAX_IN_PROGRESS_POLLS = 30
RETRY_STATUSES = frozenset({408, 429, 500, 502, 503, 504})
# The server reads a file name from this header percent-decoded, so any name travels in plain ASCII.
PERCENT_ENCODED_HEADERS = frozenset({"x-filename"})


@dataclass(frozen=True)
class Prepared:
    method: str
    url: str
    query: httpx.QueryParams
    body: Any
    has_body: bool
    key: str | None
    timeout: float | None
    headers: dict[str, str]
    content: bytes | None = None


def _scalar(value: Any) -> str:
    value = to_jsonable_python(value)
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


_ANY: TypeAdapter[Any] = TypeAdapter(Any)


def _body_value(value: Any) -> Any:
    return _ANY.dump_python(value, mode="json", by_alias=True, exclude_unset=True)


def prepare(op: OpMeta, params: dict[str, Any], opts: RequestOptions, host: str) -> Prepared:
    known = {*op.path_params, *op.query_params, *op.body_params, *(name for name, _ in op.header_params)}
    if op.raw_body_media is not None:
        known.add("body")
    unknown = sorted(set(params) - known)
    if unknown:
        raise TypeError(f"{op.id} does not take {', '.join(unknown)}")
    path = op.path
    for name in op.path_params:
        if params.get(name) is None:
            raise TypeError(f"{op.id} needs {name}")
        value = quote(_scalar(params[name]), safe="")
        path = path.replace("{" + name + "}", value).replace("{*" + name + "}", value)
    query: list[tuple[str, str | int | float | bool | None]] = []
    for name in op.query_params:
        value = params.get(name)
        if value is None:
            continue
        if isinstance(value, (list, tuple, set, frozenset)):
            query.extend((name, _scalar(item)) for item in value)  # pyright: ignore[reportUnknownVariableType]
        else:
            query.append((name, _scalar(value)))
    body: Any = None
    has_body = bool(op.body_params)
    if has_body:
        body = {n: _body_value(params[n]) for n in op.body_params if params.get(n) is not None}
    content: bytes | None = None
    headers: dict[str, str] = {}
    if op.raw_body_media is not None:
        raw = params.get("body")
        if raw is None:
            raise TypeError(f"{op.id} needs body")
        content = raw.encode() if isinstance(raw, str) else bytes(raw)
        headers["content-type"] = op.raw_body_media
    if op.raw_output:
        headers["accept"] = "*/*"
    for name, header in op.header_params:
        value = params.get(name)
        if value is not None:
            text = _scalar(value)
            headers[header] = quote(text, safe="") if header in PERCENT_ENCODED_HEADERS else text
    headers.update({name.lower(): value for name, value in (opts.headers or {}).items()})
    key = None
    if op.effect != "read" and op.raw_body_media is None:
        key = opts.idempotency_key or uuid.uuid4().hex
    return Prepared(op.method.upper(), urljoin(host + "/", path.lstrip("/")), httpx.QueryParams(query), body, has_body, key, opts.timeout, headers, content)


def retry_after_seconds(response: httpx.Response) -> float | None:
    raw = response.headers.get("retry-after")
    if raw is None:
        return None
    raw = raw.strip()
    try:
        return max(0.0, float(raw))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        return None
    return max(0.0, when.timestamp() - time.time())


def status_error(response: httpx.Response) -> APIStatusError:
    try:
        body: Any = response.json()
    except ValueError:
        body = None
    return error_for(
        response.status_code,
        body,
        request_id=response.headers.get("sailfork-request-id"),
        retry_after=retry_after_seconds(response),
        text=response.text if body is None else "",
    )


def connection_error(exc: httpx.TransportError) -> APIConnectionError:
    if isinstance(exc, httpx.TimeoutException):
        return APITimeoutError(f"request timed out ({type(exc).__name__})", cause=exc)
    return APIConnectionError(f"could not reach the server: {exc or type(exc).__name__}", cause=exc)


def backoff(attempt: int) -> float:
    """Full-range jitter between half and all of an exponential step: 0.5 s, 1 s, 2 s, ... up to 8 s."""
    step = min(0.5 * 2 ** (attempt - 1), 8.0)
    return step * (0.5 + random.random() / 2)


def retry_delay(
    op: OpMeta, err: SailforkError, attempt: int, polls: int, max_retries: int
) -> tuple[float, bool] | None:
    """Seconds to wait and whether this spends a retry, or None when the error is final."""
    if op.retry not in ("safe", "idempotent") or op.raw_body_media is not None:
        return None
    if isinstance(err, IdempotencyInProgressError):
        if op.retry != "idempotent" or polls >= MAX_IN_PROGRESS_POLLS:
            return None
        return min(err.retry_after if err.retry_after is not None else 1.0, MAX_RETRY_AFTER), False
    if attempt >= max_retries:
        return None
    if isinstance(err, APIConnectionError):
        return backoff(attempt + 1), True
    if isinstance(err, APIStatusError) and err.status in RETRY_STATUSES:
        if err.retry_after is not None:
            return min(err.retry_after, MAX_RETRY_AFTER), True
        return backoff(attempt + 1), True
    return None


_adapters: dict[Any, TypeAdapter[Any]] = {}


def parse(model: Any, data: Any) -> Any:
    if model is None:
        return data
    if isinstance(data, dict) and "caissons" not in data:
        from .._generated.models import HeldListing

        if model is HeldListing:
            data = {**data, "caissons": []}
    try:
        adapter = _adapters.get(model)
    except TypeError:
        return TypeAdapter(model).validate_python(data)
    if adapter is None:
        adapter = _adapters[model] = TypeAdapter(model)
    return adapter.validate_python(data)


def decode(response: httpx.Response) -> Any:
    if response.status_code == 204 or not response.content:
        return None
    try:
        return response.json()
    except ValueError as exc:
        raise SailforkError(f"expected JSON, got {response.headers.get('content-type', 'no content type')}") from exc


def held_from(body: Any, host: str) -> Held | None:
    if not isinstance(body, dict):
        return None
    fields = cast("dict[str, Any]", body)
    if "held" not in fields or not isinstance(fields.get("message"), str):
        return None
    url = str(fields.get("url") or "")
    return Held(
        held=str(fields["held"]),
        url=urljoin(host + "/", url.lstrip("/")) if url else host,
        message=fields["message"],
        kind=fields["kind"] if isinstance(fields.get("kind"), str) else None,
        summary=fields["summary"] if isinstance(fields.get("summary"), str) else None,
    )


def finish(op: OpMeta, response: httpx.Response, model: Any, host: str) -> Any:
    if response.status_code in (204, 205):
        return None
    if op.raw_output:
        return response.content
    data = decode(response)
    if response.status_code == 202:
        held = held_from(data, host)
        if held is not None:
            if op.held:
                return held
            raise UnexpectedHeldError(
                held.message,
                status=202,
                code="held",
                request_id=response.headers.get("sailfork-request-id"),
                body=data,
            )
    value = parse(model, data)
    return Done(value) if op.held else value


class SSEDecoder:
    """Feeds lines, returns an event at each blank line. Remembers the last ended event's id for resuming."""

    def __init__(self, last_id: str | None = None) -> None:
        self.last_id = last_id
        self.retry: float | None = None
        self._data: list[str] = []
        self._event = ""
        self._id: str | None = None

    def restart(self) -> None:
        """Drops the event a lost connection cut off: the next one sends it again, whole."""
        self._data, self._event, self._id = [], "", None

    def feed(self, line: str) -> SSEEvent | None:
        if line == "":
            if self._id is not None:
                self.last_id, self._id = self._id, None
            if not self._data:
                self._event = ""
                return None
            event = SSEEvent(data="\n".join(self._data), event=self._event or "message", id=self.last_id)
            self._data, self._event = [], ""
            return event
        if line.startswith(":"):
            return None
        name, _, value = line.partition(":")
        value = value.removeprefix(" ")
        if name == "data":
            self._data.append(value)
        elif name == "event":
            self._event = value
        elif name == "id" and "\0" not in value:
            self._id = value
        elif name == "retry" and value.isdigit():
            self.retry = int(value) / 1000
        return None


def json_line(line: str) -> Any | None:
    line = line.strip()
    return json.loads(line) if line else None
