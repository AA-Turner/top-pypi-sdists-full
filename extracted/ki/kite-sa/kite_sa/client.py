"""The Kite API client. Standard library only: nothing else to install."""

from __future__ import annotations

from datetime import timezone
from http.client import IncompleteRead
from email.utils import parsedate_to_datetime
import math
import json
import os
import random
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from ._generated import attach as _attach_endpoints, _Listings as _ListingsGenerated, _Reference
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Union

__all__ = ["Kite", "KiteError"]

JSON = Dict[str, Any]
QueryValue = Union[str, int, float, bool, Sequence[Union[str, int]], None]

DEFAULT_BASE_URL = "https://api.kite.sa/v1"


def _user_agent() -> str:
    """Read from the package rather than hardcoded, which drifted once already."""
    from . import __version__

    return f"kite-sa-python/{__version__}"
# Longest Retry-After worth sleeping through; longer (a monthly quota) raises.
MAX_RETRY_WAIT_S = 60


class KiteError(Exception):
    """A non-2xx response. Branch on ``code``; ``message`` is for humans."""

    def __init__(
        self,
        status: int,
        type: str,
        code: str,
        message: str,
        request_id: Optional[str] = None,
        param: Optional[str] = None,
        retry_after: Optional[float] = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.type = type
        self.code = code
        self.message = message
        self.request_id = request_id
        self.param = param
        self.retry_after = retry_after

    def __repr__(self) -> str:
        return f"KiteError(status={self.status}, code={self.code!r}, request_id={self.request_id!r})"


def encode_query(query: Mapping[str, QueryValue]) -> str:
    """Lists go comma-separated, as the API expects; None is dropped."""
    parts = []
    for key, value in query.items():
        if value is None:
            continue
        if isinstance(value, bool):
            value = "true" if value else "false"
        elif isinstance(value, (list, tuple)):
            value = ",".join(str(v) for v in value)
        parts.append((key, str(value)))
    return "?" + urllib.parse.urlencode(parts) if parts else ""


class _Response:
    def __init__(self, status: int, headers: Mapping[str, str], body: bytes) -> None:
        self.status = status
        self.headers = {k.lower(): v for k, v in headers.items()}
        self.body = body


Transport = Callable[[urllib.request.Request, float], _Response]


def _urllib_transport(request: urllib.request.Request, timeout: float) -> _Response:
    try:
        with urllib.request.urlopen(request, timeout=timeout) as res:  # noqa: S310 (https URL)
            return _Response(res.status, dict(res.headers), res.read())
    except urllib.error.HTTPError as err:
        return _Response(err.code, dict(err.headers or {}), err.read() or b"")


class Kite:
    """Client for the Kite API.

    Args:
        api_key: Defaults to the ``KITE_API_KEY`` environment variable.
        base_url: Defaults to https://api.kite.sa/v1.
        max_retries: Retries for 429, 5xx and network errors (default 2).
        timeout: Seconds per attempt (default 30).
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        max_retries: int = 2,
        timeout: float = 30.0,
        transport: Optional[Transport] = None,
    ) -> None:
        key = api_key or os.environ.get("KITE_API_KEY")
        if not key:
            raise ValueError("Pass api_key or set KITE_API_KEY. Get a key at https://platform.kite.sa.")
        self._api_key = key
        self.base_url = base_url.rstrip("/")
        self.max_retries = max_retries
        self.timeout = timeout
        self._transport = transport or _urllib_transport
        self._sleep = time.sleep
        # Every endpoint in the spec, generated. A new one appears here as
        # soon as it appears in the spec — the hand-written surface silently
        # covered nine of thirty-four and nothing failed to say so.
        _attach_endpoints(self)
        # `listings` gains search_all on top of the generated methods, and the
        # names the 0.1.0 client used keep working.
        self.listings = _Listings(self)
        self.cities = _Cities(self)

    # ── Low level ─────────────────────────────────────────────────────────

    def request(
        self,
        method: str,
        path: str,
        query: Optional[Mapping[str, QueryValue]] = None,
        body: Optional[Any] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> JSON:
        """Calls any endpoint; prefer the typed helpers.

        A POST without an ``Idempotency-Key`` header gets a fresh one, made once
        here and sent again on every retry, so a lost response can't run the
        write twice (a second API key whose secret the caller never saw).
        """
        url = f"{self.base_url}{path}{encode_query(query or {})}"
        data = json.dumps(body).encode() if body is not None else None
        merged: Dict[str, str] = dict(headers or {})
        # Ours win over the caller's, so optional headers can't replace the key.
        merged.update(
            {
                "Authorization": f"Bearer {self._api_key}",
                "Accept": "application/json",
                "User-Agent": _user_agent(),
            }
        )
        headers = merged
        if method.upper() == "POST" and not any(k.lower() == "idempotency-key" for k in headers):
            headers["Idempotency-Key"] = str(uuid.uuid4())
        if data is not None:
            headers["Content-Type"] = "application/json"

        attempt = 0
        while True:
            request = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                res = self._transport(request, self.timeout)
            except (urllib.error.URLError, TimeoutError, ConnectionError, IncompleteRead):
                if attempt < self.max_retries:
                    self._sleep(_backoff(attempt))
                    attempt += 1
                    continue
                raise
            if 200 <= res.status < 300:
                return json.loads(res.body or b"{}")

            error = _to_error(res)
            retryable = res.status == 429 or res.status >= 500
            wait = error.retry_after if error.retry_after is not None else _backoff(attempt)
            if retryable and attempt < self.max_retries and wait <= MAX_RETRY_WAIT_S:
                self._sleep(wait)
                attempt += 1
                continue
            raise error

    def paginate(self, fetch_page: Callable[..., JSON], **params: QueryValue) -> Iterator[JSON]:
        """Every item of any cursor-paginated list endpoint, fetching pages as you iterate.

            for t in kite.paginate(kite.transactions.search, city="riyadh"):
                ...

        ``fetch_page`` is the endpoint method; path arguments go in a ``lambda``
        (``lambda **p: kite.projects.units(42, **p)``). Stops at the end of the
        results or at your plan's paging depth.
        """
        params.pop("cursor", None)
        cursor: Optional[str] = None
        while True:
            page = fetch_page(**params, cursor=cursor)
            rows = page["data"]
            if isinstance(rows, dict):
                rows = rows["advertisers"]
            yield from rows
            pagination = page.get("pagination") or {}
            cursor = pagination.get("next_cursor") if pagination.get("has_more") else None
            if not cursor:
                return

    # ── Reference data ────────────────────────────────────────────────────

    def enums(self) -> JSON:
        """Allowed values for enum parameters (sources, property types, …)."""
        return self.request("GET", "/enums")



class _Listings(_ListingsGenerated):
    """The generated listing methods, plus paging that follows the cursor."""

    def sync(self, **params: QueryValue) -> Iterator[JSON]:
        """Yield updated listings in pages. Save each checkpoint after applying its page.
        Resume with listings.sync(**filters, **checkpoint), one checkpoint per filter set.
        """
        if params.get("cursor") is not None:
            raise ValueError("Use a listing checkpoint instead of a cursor")
        params["sort"] = "updated_asc"
        while True:
            page = self.search(**params)
            data = page["data"]
            if not data:
                return
            last = data[-1]
            if not last.get("updated_at"):
                raise ValueError("Missing listing update timestamp")
            checkpoint = {"updated_since": last["updated_at"], "updated_after_id": last["id"]}
            if all(params.get(k) == v for k, v in checkpoint.items()):
                raise ValueError("Listing sync did not advance")
            params.update(checkpoint)
            yield {"data": data, "checkpoint": checkpoint}
            paging = page["pagination"]
            if not (paging["has_more"] or paging.get("result_window_reached")):
                return

    def search_all(self, **params: QueryValue) -> Iterator[JSON]:
        """Every matching listing, fetching pages as you iterate. Stops at the
        end of the results or at your plan's paging depth."""
        return self._c.paginate(self.search, **params)


class _Cities(_Reference):
    """Kept from 0.1.0. The generated names live on `client.reference`."""

    def list(self) -> JSON:
        return self.cities()

    def neighborhoods(self, city: str) -> JSON:  # type: ignore[override]
        return _Reference.neighborhoods(self, city)

    def directions(self, city: str) -> JSON:  # type: ignore[override]
        return _Reference.directions(self, city)


def _backoff(attempt: int) -> float:
    """~0.5s, 1s, 2s … with jitter."""
    return min(8.0, 0.5 * 2**attempt) * (0.75 + random.random() * 0.5)


def _to_error(res: _Response) -> KiteError:
    try:
        parsed = json.loads(res.body or b"{}")
    except ValueError:
        parsed = None
    # Valid JSON that isn't an object (null, [], "x") has no error to read.
    payload = parsed.get("error") if isinstance(parsed, dict) else None
    if not isinstance(payload, dict):
        payload = {}
    retry_after: Optional[float] = None
    if "retry-after" in res.headers:
        try:
            seconds = float(res.headers["retry-after"])
            if math.isfinite(seconds) and seconds >= 0:
                retry_after = seconds
        except ValueError:
            try:
                deadline = parsedate_to_datetime(res.headers["retry-after"])
                if deadline.tzinfo is None:
                    deadline = deadline.replace(tzinfo=timezone.utc)
                retry_after = max(0.0, deadline.timestamp() - time.time())
            except (TypeError, ValueError, OverflowError, OSError):
                pass
    return KiteError(
        status=res.status,
        type=payload.get("type", "api_error"),
        code=payload.get("code", f"http_{res.status}"),
        message=payload.get("message", f"The API returned HTTP {res.status}."),
        request_id=payload.get("request_id") or res.headers.get("x-request-id"),
        param=payload.get("param"),
        retry_after=retry_after,
    )
