"""Shared HTTP transport for the cmpnd backend API.

Two surfaces reach the backend: the CLI (``cmpnd.cli.api_client``) and the
programmatic library client (``cmpnd.Client``). Both send every request through
the one transport here, so they cannot drift on base-URL handling, the API-key
header, the timeout, or the error ladder. The CLI keeps its own credential
resolution and argparse glue on top; the library client keeps its own config
resolution; this module is only the wire.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import httpx

from cmpnd_ingest import client_floor, network, retry, user_agent
from cmpnd_ingest.endpoints import (
    Endpoints,
    PlatformAddressesRefused,
    PlatformAddressesUnavailable,
    answers_a_missing_route,
)

from . import kernel_lines

# QueryParams is a request's query: each name's value, or its values when the
# route takes the parameter once per value.
QueryParams = Mapping[str, str | Sequence[str]]

_STEP_FIELDS = ("command", "language", "snippet", "method", "path", "body", "url")


@dataclass(frozen=True)
class RemedyStep:
    """One step that clears a refusal or a caller notice.

    ``kind`` is ``"command"`` (a ``command`` to run), ``"code"`` (a ``snippet`` of
    code to add), ``"request"`` (an HTTP API call: ``method``, ``path`` and the JSON
    ``body`` as text) or ``"link"`` (a ``url`` for a person to open, for a step only
    they can take, such as reading the Terms of Service). A ``<name>`` in a step is a
    value the user chooses.
    """

    kind: str
    command: str | None = None
    language: str | None = None
    snippet: str | None = None
    method: str | None = None
    path: str | None = None
    body: str | None = None
    url: str | None = None

    def __str__(self) -> str:
        if self.kind == "request" and self.method and self.path:
            return f"{self.method} {self.path}"
        return self.command or self.snippet or self.url or ""

    def as_json(self) -> dict[str, str]:
        out = {"kind": self.kind}
        for key in _STEP_FIELDS:
            if (value := getattr(self, key)) is not None:
                out[key] = value
        return out


@dataclass(frozen=True)
class Remedy:
    """The steps that clear a refusal or a caller notice."""

    steps: tuple[RemedyStep, ...]

    @classmethod
    def from_body(cls, body: object) -> Remedy | None:
        """The ``remedy`` of a refusal's JSON body, or None when it has none."""
        raw = body.get("remedy") if isinstance(body, dict) else None
        if not isinstance(raw, dict):
            return None
        steps: list[RemedyStep] = []
        for step in raw.get("steps") or []:
            if not isinstance(step, dict) or not isinstance(step.get("kind"), str):
                continue
            fields = {k: step[k] for k in _STEP_FIELDS if isinstance(step.get(k), str)}
            steps.append(RemedyStep(kind=step["kind"], **fields))
        return cls(steps=tuple(steps))

    def as_json(self) -> dict[str, Any]:
        """The remedy in the shape serve sends it."""
        return {"steps": [s.as_json() for s in self.steps]}

    def describe(self) -> str:
        """The steps as lines to copy. A request step is for a caller of the HTTP API,
        and the CLI user takes the command beside it, so the lines leave it out."""
        return "\n".join(f"  {s}" for s in self.steps if str(s) and s.kind != "request")


#: The fields of serve's error body that belong to the body itself. Every other
#: field is a value the message names, such as ``trace_id`` or ``limit_bytes``.
RESERVED_ERROR_FIELDS: frozenset[str] = frozenset({"error", "error_code", "remedy", "retryable", "retry_after"})


def refusal_values(body: dict[str, Any]) -> dict[str, Any]:
    """The values a refusal's message names: every field of ``body`` outside
    ``RESERVED_ERROR_FIELDS``."""
    return {name: value for name, value in body.items() if name not in RESERVED_ERROR_FIELDS}


class ApiError(Exception):
    """An error from a cmpnd backend request.

    ``status_code`` is the HTTP status when the server answered one, or ``None``
    for a transport-level failure (could not connect, timed out). ``error_code``
    is the code serve sent with a refusal, such as ``unknown_tag``, for a caller to
    branch on, and ``values`` maps the names of the values its message names,
    such as ``trace_id``, to what serve sent. ``remedy`` holds the steps that
    clear a versioning refusal, and ``detail`` is the refusal's whole JSON body.
    ``retry_after`` is the wait in seconds
    the refusal asked for, from its ``Retry-After`` header or body, or ``None``.
    ``exit_code`` is the process exit the CLI maps the error to; the library
    client ignores it.
    """

    def __init__(
        self,
        message: str,
        exit_code: int = 1,
        *,
        status_code: int | None = None,
        deployment_run_id: str | None = None,
        error_code: str | None = None,
        detail: dict[str, Any] | None = None,
        remedy: Remedy | None = None,
        retry_after: float | None = None,
    ):
        super().__init__(message)
        self.retry_after = retry_after
        self.exit_code = exit_code
        self.status_code = status_code
        self.error_code = error_code
        self.detail = detail or {}
        self.values = refusal_values(self.detail)
        self.remedy = remedy if remedy is not None else Remedy.from_body(self.detail)
        # Set once a CLI command printed this error as its JSON answer, so the
        # top-level handler prints no second document.
        self._cmpnd_json_reported = False
        self._cmpnd_deployment_run_id = deployment_run_id


class PlatformDowntimeError(ApiError):
    """The cmpnd platform is in scheduled downtime.

    An operator has put the platform down for a time, and every request answers
    503 with their message and a ``Retry-After``. The message is in the error's
    text, and ``retry_after`` holds the wait serve asked for. Try the call again
    once downtime ends. The SDK's trace exporter waits on its own and loses no
    traces. Work already running on the platform, such as an optimization, goes
    on during downtime.
    """


def downtime_error(response: httpx.Response) -> PlatformDowntimeError:
    """The error for a scheduled-downtime answer, with the operator's message."""
    wait = retry.retry_after_seconds(response)
    message = f"The cmpnd platform is in scheduled downtime: {retry.downtime_message(response)}"
    if wait is not None:
        message += f"\n  Try again in {wait:.0f} seconds or later."
    return PlatformDowntimeError(
        message,
        2,
        status_code=response.status_code,
        error_code=retry.DOWNTIME_ERROR_CODE,
        detail=_json_object(response),
        retry_after=wait,
    )


def _raise_on_downtime(response: httpx.Response) -> None:
    """Stop any call that meets scheduled downtime with its message. A call's own
    retries, such as the optimize poll's, would otherwise wait the downtime out
    until their deadline and end without it."""
    if response.status_code != 503:
        return
    response.read()
    if retry.is_downtime(response):
        raise downtime_error(response)


def response_deployment_run_id(response: httpx.Response) -> str | None:
    """Read serve's deployment run id from a JSON response body."""
    try:
        body = response.json()
    except ValueError:
        return None
    return _body_deployment_run_id(body)


def _body_deployment_run_id(body: object) -> str | None:
    run_id = body.get("deployment_run_id") if isinstance(body, dict) else None
    if isinstance(run_id, str) and re.fullmatch(r"dr_[A-Za-z0-9]{12}", run_id):
        return run_id
    return None


def _json_object(response: httpx.Response) -> dict[str, Any]:
    """A response's JSON body when it is an object, else an empty dict."""
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def response_request_id(response: httpx.Response) -> str | None:
    """The id serve minted for a server fault (a 5xx): the body's ``request_id``,
    else the ``X-Request-Id`` header. ``None`` for any other status."""
    if response.status_code < 500:
        return None
    request_id = _json_object(response).get("request_id") or response.headers.get("X-Request-Id")
    return request_id if isinstance(request_id, str) and request_id else None


def quote_request_id(request_id: str | None) -> str:
    """The sentence that gives a request id to quote to support, or "" for none."""
    return f"Request id: {request_id}. Include it if you contact support." if request_id else ""


def request_id_sentence(response: httpx.Response) -> str:
    """:func:`quote_request_id` for a server fault's response."""
    return quote_request_id(response_request_id(response))


def server_detail(response: httpx.Response) -> str:
    """The server's own message for a failed request, for the error text.

    Both shapes the platform emits: ``{"error": {"message": …}}`` (a worker's
    refusal, passed through by serve) and ``{"error": "…"}`` (serve's own
    ``writeError``). Falls back to the raw text, trimmed, because an unparseable
    body still beats no body — and returns "" rather than guessing when there is
    nothing, so the caller can supply its own wording.
    """
    try:
        data = response.json()
    except ValueError:
        return (response.text or "").strip()[:2000]
    error = data.get("error") if isinstance(data, dict) else None
    if isinstance(error, dict):
        return str(error.get("message") or error).strip()[:2000]
    if error:
        return str(error).strip()[:2000]
    return (response.text or "").strip()[:2000]


def new_client(**kwargs: Any) -> httpx.Client:
    """An ``httpx.Client`` that names this release to the server and warns when
    the server no longer supports it (:mod:`cmpnd_ingest.client_floor`), when an
    answer names a deployment's deprecated kernel line (:mod:`cmpnd.kernel_lines`),
    or when an answer asks something of the caller (:mod:`cmpnd.caller_notices`).
    A scheduled-downtime answer raises :class:`PlatformDowntimeError` from the
    request itself, so every call stops with the operator's message.

    Every client the SDK builds comes from here, so every request carries the
    release's ``User-Agent`` (:mod:`cmpnd_ingest.user_agent`) and every answer
    the platform sends gets the check. A caller's own ``headers`` override the
    ``User-Agent``, and its own ``event_hooks`` run after the check.

    It routes by the proxy and CA settings :mod:`cmpnd_ingest.network` resolved
    once, with ``trust_env=False``, as the sender's clients do. httpx would read the
    system proxy settings for each client, which on macOS goes through
    CoreFoundation and can crash the forked child of a multi-threaded parent.
    """
    from . import caller_notices  # imports this module for Remedy

    hooks = client_floor.event_hooks()
    # Report once per process each thing an answer asks of the caller.
    for event, callers in caller_notices.event_hooks().items():
        hooks.setdefault(event, []).extend(callers)
    # Warn once per deprecated kernel line an answer about a deployment names.
    for event, callers in kernel_lines.event_hooks().items():
        hooks.setdefault(event, []).extend(callers)
    hooks.setdefault("response", []).append(_raise_on_downtime)
    for event, callers in (kwargs.pop("event_hooks", None) or {}).items():
        hooks.setdefault(event, []).extend(callers)
    # httpx.Headers matches names without regard to case, so a caller's `user-agent`
    # replaces the default rather than travelling beside it.
    headers = httpx.Headers(user_agent.headers())
    headers.update(kwargs.pop("headers", None) or {})
    routing = network.client_kwargs(asynchronous=False, transport=kwargs.pop("transport", None))
    routing.update(kwargs)
    return httpx.Client(event_hooks=hooks, headers=headers, **routing)


_DEFAULT_PORTS = {"http": 80, "https": 443}


def _origin(url: str) -> tuple[str, str, int] | None:
    """A URL's (scheme, host, port), or None when it cannot be read as one."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    if scheme not in _DEFAULT_PORTS or not parts.hostname:
        return None
    return scheme, parts.hostname.lower(), port if port is not None else _DEFAULT_PORTS[scheme]


def upload_auth_headers(upload_url: str, endpoints: Endpoints, api_key: str) -> dict[str, str]:
    """The authentication header for a PUT to an ``upload_url`` serve advertised.

    Serve authenticates its upload routes with the API key and names them on the
    address the request that asked for them arrived on, the API address. The SDK
    sends the URL as given, so the key goes only to a URL on the API address's
    origin: the same scheme, host and port. Any other origin gets no key.
    """
    own = _origin(endpoints.with_key(api_key).addresses().api)
    if not api_key or own is None or _origin(upload_url) != own:
        return {}
    return {"X-API-Key": api_key}


class ApiClient:
    """Thin HTTP client for the cmpnd backend API."""

    def __init__(self, api_key: str, endpoint: str | Endpoints, *, timeout: float | None = None):
        """``endpoint`` is the platform, or its address.

        Each request goes to the address that answers its route (:meth:`Endpoints.url`).
        ``_endpoint`` stays the platform's address, which names stored logins and
        the web pages the CLI links to.
        """
        self._api_key = api_key
        self._endpoints = (endpoint if isinstance(endpoint, Endpoints) else Endpoints(endpoint)).with_key(api_key)
        self._endpoint = self._endpoints.app
        self._timeout = timeout

    @property
    def endpoints(self) -> Endpoints:
        """The platform's addresses this client sends to."""
        return self._endpoints

    def configured_timeout(self) -> float:
        """The request timeout in seconds: the constructor's, else ``CMPND_HTTP_TIMEOUT``.

        180s by default: deploy, optimize and run wait in-band on an LM round-trip
        (sometimes a chain of them), and 30s trips on anything non-trivial. It
        matches the dev supervisor's default request timeout. The CLI's run verbs
        use it as their local wait budget too.
        """
        if self._timeout is not None:
            return self._timeout
        raw_timeout = os.environ.get("CMPND_HTTP_TIMEOUT", "180")
        try:
            return float(raw_timeout)
        except ValueError:
            raise ApiError(f"Invalid CMPND_HTTP_TIMEOUT={raw_timeout!r}; expected a number of seconds.")

    def get(self, path: str, params: QueryParams | None = None) -> Any:
        return self._request("GET", path, params=params)

    def get_text(self, path: str, params: QueryParams | None = None) -> str:
        """GET a route that does not answer JSON, returning its decoded text.

        Most of this API is JSON and `get` is right for it; a handful of routes
        serve another media type (a deployment's OpenAPI document is YAML), and
        decoding those would fail before the caller ever saw the body. Routing
        them through the same request path keeps one error ladder — a 401 or an
        unreachable endpoint has to read identically whichever kind of route
        produced it.
        """
        return self._request("GET", path, params=params, decode=False)

    def get_bytes(self, path: str, params: QueryParams | None = None) -> bytes:
        """GET a route whose response bytes must survive unchanged."""
        return self._request("GET", path, params=params, decode=None)

    def post(self, path: str, json: dict[str, Any] | None = None) -> Any:
        return self._request("POST", path, json=json)

    def post_response(self, path: str, json: dict[str, Any] | None = None) -> httpx.Response:
        """POST through the shared error ladder and return the complete response."""
        return self._request("POST", path, json=json, return_response=True)

    def patch(self, path: str, json: dict[str, Any] | None = None) -> Any:
        return self._request("PATCH", path, json=json)

    def put(self, path: str, json: dict[str, Any] | None = None) -> Any:
        return self._request("PUT", path, json=json)

    def delete(self, path: str, json: dict[str, Any] | None = None) -> Any:
        # A body on DELETE, because two routes identify what to remove by a composite
        # key rather than by a path id: an org credential is `(kind, target)` or
        # `(kind, server, name)`, and neither spells safely into a URL segment.
        return self._request("DELETE", path, json=json)

    def _moved_base(self, method: str, path: str, base: str) -> str | None:
        """The route's address after asking the platform again, or None when it did not move."""
        moved = self._endpoints.rediscover(method, path, base)
        return None if moved is None else moved.base_for(method, path)

    def _send_or_raise(
        self,
        method: str,
        url: str,
        params: QueryParams | None,
        json: dict[str, Any] | None,
        timeout: float,
        base: str,
    ) -> httpx.Response:
        try:
            return self._send(method, url, params, json, timeout)
        except httpx.ConnectError:
            raise ApiError(f"Could not connect to {base}. Check CMPND_ENDPOINT.")
        except httpx.TimeoutException:
            raise ApiError(f"Request timed out connecting to {base}.")

    def _send(
        self, method: str, url: str, params: QueryParams | None, json: dict[str, Any] | None, timeout: float
    ) -> httpx.Response:
        with new_client(
            headers={"X-API-Key": self._api_key, "Content-Type": "application/json"},
            timeout=timeout,
        ) as client:
            if method == "GET":
                return client.get(url, params=params)
            if method == "DELETE":
                # `request` rather than `client.delete`, which takes no body: httpx
                # omits the parameter on the verbs RFC 9110 gives no defined body
                # semantics. Two routes here identify what to remove by a composite
                # key, so dropping the body silently revokes nothing.
                return client.request("DELETE", url, json=json)
            if method == "PATCH":
                return client.patch(url, json=json)
            if method == "PUT":
                return client.put(url, json=json)
            return client.post(url, json=json)

    def _request(
        self,
        method: str,
        path: str,
        params: QueryParams | None = None,
        json: dict[str, Any] | None = None,
        decode: bool | None = True,
        return_response: bool = False,
    ) -> Any:
        timeout = self.configured_timeout()
        try:
            base = self._endpoints.base_for(method, path)
        except PlatformAddressesRefused as exc:
            raise ApiError(f"Invalid or missing API key: {exc}", status_code=401) from exc
        except PlatformAddressesUnavailable as exc:
            raise ApiError(f"Cmpnd: {exc}") from exc
        try:
            response = self._send(method, base + path, params, json, timeout)
        except httpx.ConnectError:
            # A kept address that does not connect may have moved: ask the platform again.
            moved = self._moved_base(method, path, base)
            if moved is None:
                raise ApiError(f"Could not connect to {base}. Check CMPND_ENDPOINT.")
            base = moved
            response = self._send_or_raise(method, base + path, params, json, timeout, base)
        except httpx.TimeoutException:
            raise ApiError(f"Request timed out connecting to {base}.")
        if answers_a_missing_route(response):
            # This address does not serve the route: it may have moved.
            moved = self._moved_base(method, path, base)
            if moved is not None:
                base = moved
                response = self._send_or_raise(method, base + path, params, json, timeout, base)

        run_id = response_deployment_run_id(response) if response.status_code >= 400 else None

        def error(message: str, exit_code: int = 1) -> ApiError:
            if run_id:
                message += f"\nDeployment run: {run_id}"
            detail = _json_object(response)
            code = detail.get("error_code")
            return ApiError(
                message,
                exit_code,
                status_code=response.status_code,
                deployment_run_id=run_id,
                error_code=code if isinstance(code, str) else None,
                detail=detail,
                retry_after=retry.retry_after_seconds(response),
            )

        if response.status_code == 401:
            if self._api_key.startswith("cs_"):
                raise error("Organization support access was refused. Run `cmpnd admin org leave` before continuing.")
            raise error("Invalid or missing API key. Check CMPND_API_KEY or --api-key.")
        if response.status_code == 404:
            # The server's own words, not a generic stand-in. Every route here 404s
            # for a reason it already states — "signature not found", "deployment
            # not found", "no such organization" — and flattening them into one
            # sentence makes a missing record and a mistyped URL read identically,
            # which is the difference a user needs most and had the least of.
            raise error(server_detail(response) or "Resource not found.")
        if response.status_code >= 500:
            # 5xx means the cmpnd platform failed to handle the request — a
            # database hiccup, an unhandled exception, a hop between its own
            # services. A failure at something the user runs (their tool
            # server, their provider) answers 4xx with a sentence naming it,
            # so this hint names the platform and nothing of theirs. The cause
            # lives in the platform's logs, which we can't reach from here.
            body_excerpt = (response.text or "").strip()[:200]
            msg = f"Server error ({response.status_code}) for {method} {path}"
            if body_excerpt:
                msg += f": {body_excerpt}"
            msg += (
                "\n  The cmpnd platform failed to handle this request. If you run this cmpnd "
                "instance yourself, its logs hold the cause."
            )
            if sentence := request_id_sentence(response):
                msg += f"\n  {sentence}"
            raise error(msg, exit_code=2)
        if response.status_code >= 400:
            # The server's own sentence: a 4xx says what to change, and the
            # JSON envelope around it is noise.
            raise error(f"Request failed ({response.status_code}): {server_detail(response)}")

        if return_response:
            return response

        # A bytes route hands the raw body back before httpx decodes it.
        if decode is None:
            return response.content

        # A non-JSON text route hands its decoded body back. Checked before the
        # empty-body arm so such a route answers "" rather than None, which is
        # what lets a caller print it without a None guard.
        if not decode:
            return response.text

        # 204 No Content (and any empty 2xx body) carries nothing to decode —
        # the owner approve/reject and admin set-owner endpoints answer this
        # way. Return None so callers don't trip over an empty-body JSON parse.
        if response.status_code == 204 or not response.content:
            return None
        return response.json()
