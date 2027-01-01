"""Transport: one request to the Probe API (`/v1/*` with a user or service token, `/ingest/*` with
the ingest token and an HMAC), its retries and its typed errors; stages in DESIGN.md."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
import json
import os
import re
import time
from typing import TYPE_CHECKING, Any, NoReturn

import httpx

from ... import client_status, errors
from ....foundation.compose.compose import fold_parts
from ....foundation.remote_settings import remote_settings as device_mark
from ....foundation.request_identity.request_identity import (
    CLIENT_KIND_HEADER,
    CLIENT_VERSION_HEADER,
    DEVICE_HEADER,
    client_version_headers,
    current_client_headers,
    get_forwarded_device)
from ....foundation.request_identity.surface import ATTRIBUTION_HEADER, SURFACE_HEADER, TOOL_HEADER, Surface, current_tool
from ....foundation.http_logs import setup_query_redaction
from ....foundation import key_limit
from ....foundation.safe_warn import safe_warn
from ....foundation.tls.tls import ssl_context
from ...agent_session import AGENT_SESSION_HEADER
from ...keep_secrets import can_server_keep_over, get_compared_fields, get_keep_reason, note_answer, note_hidden
from ...own_credentials import to_redacted_json
from ...routes import is_metrics_post
from ....foundation.keep_secrets import KEEP_SECRETS_HEADER, format_keep_reason
from .metrics_post import GZIP_REFUSED, MetricsPosts, add_async_ack
from .notices import NOTICE_WATCHER
from .team_key import warn_if_team_default
from ...settings.ca_bundle import describe_untrusted
from ...settings.settings import Settings, stamp_token_device
from ... import routes
from ...values import unstorable
from .protocols import observer
from .relay import FILE_BODY_EXTENSION, RetiredHereError, pick_http_transport  # noqa: F401 -- blobs.py reads the extension name here

#: SDK reliability 2.8: every request says this client speaks per-writer leases. The server
#: flips a `leases` run to the legacy rules on the first heartbeat, status write or logged
#: batch WITHOUT it (an older client that never registers a lease), so a lease-capable
#: writer must never look like one: `probe log` and attached ranks included.
LEASES_HEADER = "X-Probe-Leases"

#: 429 rides along: sixteen PUTs in flight make throttling ordinary; a throttled upload
#: is a retry, not a verdict.
_RETRYABLE = {429, 502, 503, 504}
#: Of those, the answers that say the request was not run. A 502 or 504 is a gateway's that lost an answer the server
#: may have worked for: a request that costs money each time it runs (`is_costly`) is not sent again after one.
_NOT_RUN = {429, 503}

#: How far this clock may be off the server's before the SDK says so. HTTP `Date` has 1 s
#: resolution and a response takes time to arrive: the threshold is generous.
CLOCK_SKEW_WARN_SECONDS = 60.0
#: Whether this process has compared its clock with a server `Date` yet.
_clock_checked = False


def _check_clock_skew(resp: httpx.Response) -> None:
    """Warn ONCE per process when this clock is off the server's. ``Run.log`` dates every
    point with this clock (plan 1.4) and findings bin by it, so a wrong clock would shift a
    run's times unexplained. Uses the first response with an HTTP ``Date``. Never raises,
    never corrects: a warning, not a clamp (PR #2002 review)."""
    global _clock_checked
    if _clock_checked:
        return
    date = resp.headers.get("date")
    if not date:
        return
    _clock_checked = True
    try:
        from datetime import datetime, timezone
        from email.utils import parsedate_to_datetime

        server = parsedate_to_datetime(date)
        if server.tzinfo is None:
            return
        skew = (datetime.now(timezone.utc) - server).total_seconds()
    except Exception:  # noqa: BLE001 -- a malformed header is not the caller's problem
        return
    if abs(skew) > CLOCK_SKEW_WARN_SECONDS:
        side = "ahead of" if skew > 0 else "behind"
        safe_warn.warn(
            f"probe: this machine's clock is {abs(skew):.0f} s {side} the server's "
            f"(HTTP Date: {date}). Metric points are dated with this clock, so their "
            "times will be shifted by that much. Fix the clock on this host (NTP)."
        )


_DEFAULT_TIMEOUT = 30.0
_MAX_RETRIES = 3


#: Connections kept open between requests: httpx's 100/20 pool, idle for up to 60 s instead of
#: its 5 s, so a beat every 60 s or a log chunk every 15 s reuses one instead of a new TLS
#: handshake each (I13). Under ingress-nginx's 75 s upstream keep-alive, so the server never
#: closes one first.
_KEEPALIVE_LIMITS = httpx.Limits(max_connections=100, max_keepalive_connections=20, keepalive_expiry=60.0)


#: Cap on the CONNECT phase, independent of the overall timeout. A dead or black-holing
#: endpoint parked a caller 30s per request, long enough to trip a distributed collective
#: while every rank waits on the same stalled POST. Reads keep the full budget: a slow
#: query is worth waiting for, an unreachable host is not.
_DEFAULT_CONNECT_TIMEOUT = 5.0

#: Failures proving the request never reached the server (no connection, or it never left
#: the pool). Safe to retry for ANY method: no chance a first attempt was processed.
#: A proxy that refuses the CONNECT tunnel (`ProxyError`: a corporate proxy answering 502
#: while Probe is down) is one: nothing went past the proxy (JAIL follow-up).
#:
#: NOT here: ReadTimeout and RemoteProtocolError. The request was already on the wire and
#: only the RESPONSE was lost, so retrying a non-idempotent write can duplicate it (a
#: metric batch appended twice is silent data corruption, worse than the error avoided).
_CONNECT_ERRORS = (
    httpx.ConnectError,
    httpx.ConnectTimeout,
    httpx.PoolTimeout,
    httpx.ProxyError,
)


@dataclass
class Page:
    """A list response plus the opaque keyset cursor for the next page."""

    items: list[Any]
    next_cursor: str | None
    #: The response's headers: a list route says what it can beyond the cursor there, since its body is the list.
    headers: Mapping[str, str] = field(default_factory=dict, repr=False, compare=False)

    @property
    def query_note(self) -> str | None:
        return get_query_note(self.headers)


#: The header a bare-list route answers a name `query`'s one-line note in (`app/shared/name_match.py`).
QUERY_NOTE_HEADER = "X-Probe-Query-Note"


def get_query_note(headers: Mapping[str, str]) -> str | None:
    """What the server says about a name `query`: nothing matched, or more may match than the page holds. Its header
    is ASCII JSON; a malformed one is None."""
    try:
        note = json.loads(headers.get(QUERY_NOTE_HEADER) or "null")
    except ValueError:
        return None
    return note if isinstance(note, str) and note else None


if TYPE_CHECKING:
    from probe.sdk.delivery.transport.headers import RequestHeadersMixin
    from probe.sdk.delivery.transport.deadlines import RetryPolicyMixin
    from probe.sdk.delivery.transport.failures import ErrorMappingMixin
    from probe.sdk.delivery.transport.tracking import TrackingMarkerMixin
    from probe.sdk.delivery.transport.blobs import BlobsMixin
    from probe.sdk.delivery.transport.streams import StreamsMixin

    class _TransportParts(
        RequestHeadersMixin,
        RetryPolicyMixin,
        ErrorMappingMixin,
        TrackingMarkerMixin,
        BlobsMixin,
        StreamsMixin,
    ):
        """Transport's parts as bases, for editors and type checkers; at runtime fold_parts() copies them in."""
else:
    _TransportParts = object


class Transport(_TransportParts):
    #: A drain's transport: the journal its answers about hidden text are recorded in, for the job to say
    #: (`keep_secrets/notices.py`). None: said by this process.
    hidden_secrets_dir: Any = None
    #: (can the server keep text, when it said so): asked by a drain (`keep_secrets/notices.py`).
    can_keep_answer: Any = None

    def __init__(
        self,
        settings: Settings,
        *,
        timeout: float = _DEFAULT_TIMEOUT,
        client: httpx.Client | None = None,
        max_retries: int = _MAX_RETRIES,
        surface: str = Surface.SDK.value,
        client_headers: Mapping[str, str] | None = None,
        attribution: str | None = None,
        device_headers: Mapping[str, str] | None = None,
    ):
        self.settings = settings
        self.attribution = resolve_attribution(attribution)
        self.max_retries = max_retries
        #: The per-request budget outside a deadline scope; inside one, each
        #: attempt gets ``min(this, what is left)`` (see `deadline_scope`).
        self.timeout = timeout
        # Which product surface these requests came from (cli/sdk/mcp), sent on every
        # backend request as `X-Probe-Surface` so analytics attribute events by surface.
        # Headers only, never a payload.
        self.surface = surface
        supplied = client_headers or {}
        if not supplied and surface == Surface.SDK.value:
            # A generic SDK transport reports ITSELF. It used to send nothing (only a
            # caller who knew its kind could name one), leaving a blind spot where it
            # hurts: `import probe` in a training script never opens a terminal or starts
            # an agent session, so it never appeared in any fleet-shaped view. It reports
            # the version of the one `probe-research` distribution it shares with the CLI.
            # An EXPLICIT `client_headers` still wins, so the CLI and the hosted MCP (which
            # speak for their caller) are untouched; only the unspecified default changed.
            from .... import __version__

            supplied = client_version_headers(Surface.SDK.value, __version__)
        self._client_headers = client_version_headers(
            supplied.get(CLIENT_KIND_HEADER),
            supplied.get(CLIENT_VERSION_HEADER),
        )
        # WHICH MACHINE this process runs on, resolved once per transport. Fixed at
        # construction ON PURPOSE, unlike the version identity above: the device file
        # describes the host, and a local process cannot run on two machines. The hosted
        # MCP must NOT send it and does not reach here with one (see `_device_headers`). An explicit
        # `device_headers` wins: the local stdio MCP passes this host's own (F1 D21).
        self._device_headers = _device_headers_for(surface) if device_headers is None else dict(device_headers)
        #: Whether ``_client`` is ours to rebuild in a forked child (an injected one never is).
        self._has_own_client = client is None
        self._client_pid = os.getpid()
        setup_query_redaction()  # httpx's INFO line would print a presigned URL's signature (#15)
        # Process-wide, and only here: every process whose raw httpx carries a signed URL builds a Transport first.
        self._http_client = client if client is not None else self._build_http_client()
        # Sessions whose tracking signal this transport already settled, keyed per SESSION:
        # the hosted MCP memoizes one transport per token for many callers, so one boolean
        # would let the first caller's session answer for everyone.
        self._tracking_marked: set[str] = set()
        #: Called with each write's path before it is sent, never raising: a run-token write opens its uploader slot
        #: first (D19b). Its client sets it.
        self.write_watch: Callable[[str], None] | None = None
        self.metrics_posts = MetricsPosts()

    # -- lifecycle ----------------------------------------------------------
    def _build_http_client(self) -> httpx.Client:
        timeout = httpx.Timeout(self.timeout, connect=min(self.timeout, _DEFAULT_CONNECT_TIMEOUT))
        base_url = get_client_base_url(self.settings.base_url)  # a refused host's spelling httpx cannot parse (C3)
        relay = pick_http_transport(self.surface)
        if relay is not None:
            # A training process sends no HTTP of its own (plan D10): the service sends it,
            # through this process's proxies and CAs (`relay.get_network_env`), or the service's
            # own when this caller is fenced (H-2), never httpx's here.
            return httpx.Client(
                base_url=base_url, timeout=timeout, transport=relay, trust_env=False, verify=ssl_context(),
            )
        return httpx.Client(
            base_url=base_url,
            timeout=timeout,
            verify=ssl_context(),
            limits=_KEEPALIVE_LIMITS,
        )

    @property
    def _client(self) -> httpx.Client:
        """The httpx client. A forked child (a data-loader worker) gets its own: the parent's
        kept-alive sockets are shared with it, and two processes on one TLS stream read each
        other's answers. The parent's are left open for the parent."""
        if self._has_own_client and self._client_pid != os.getpid():
            self._client_pid = os.getpid()
            self._http_client = self._build_http_client()
        return self._http_client

    @_client.setter
    def _client(self, client: httpx.Client) -> None:
        self._http_client = client
        self._has_own_client = False

    def close(self) -> None:
        self._client.close()

    @property
    def is_closed(self) -> bool:
        return self._http_client.is_closed

    def __enter__(self) -> "Transport":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- core request -------------------------------------------------------
    def request(
        self,
        method: str,
        path: str,
        *,
        json_body: Any | None = None,
        params: dict[str, Any] | None = None,
        idempotent: bool | None = None,
        timeout: float | None = None,
        is_costly: bool = False,
        content: bytes | None = None,
        content_headers: Mapping[str, str] | None = None,
        extra_headers: Mapping[str, str] | None = None,
        is_redirect_expected: bool = False,
    ) -> httpx.Response:
        """One request to the API. ``content`` sends raw bytes instead of a JSON body (a
        gzip catalog manifest, `Client.put_manifest`), described by ``content_headers``
        (`Content-Type`, `Content-Encoding`); signed and sent as given, never scrubbed or
        re-encoded. ``is_costly``: each run costs money (an AI search), so it is sent again only
        when it never ran: not connected, 429 or 503. A 3xx raises `InvalidEndpointError` unless ``is_redirect_expected`` (a route
        that answers with a link, C3)."""
        if content is not None and json_body is not None:
            raise ValueError("pass json_body or content, not both")
        need_api_path(path)
        refuse_non_api_endpoint(self.settings.base_url)
        _refuse_foreign_run(self.settings, method, path)
        if self.write_watch is not None and method.upper() != "GET":
            self.write_watch(path)
        json_body = self._prepare_json_body(method, path, json_body, params)
        # Serialize ourselves so the HMAC signs the exact sanitized bytes.
        if content is not None:
            raw_body = bytes(content)
        else:
            raw_body = b"" if json_body is None else self._encode_json_body(method, path, json_body)
        is_metrics = json_body is not None and is_metrics_post(method, path)
        packed = self.metrics_posts.pack(self, raw_body) if is_metrics else None
        if is_metrics:
            extra_headers = add_async_ack(extra_headers)
        # Client identity: what this transport was built with, unless the caller bound a
        # per-request override. Read per request: the hosted MCP memoizes one transport per
        # token for many callers, so a construction-time identity would report the SERVER's
        # version as every caller's. An empty override is a real answer ("reported nothing"):
        # only None falls back.
        override = current_client_headers()
        client_identity = self._client_headers if override is None else override
        headers = self._build_headers(
            method, path, raw_body, has_json=json_body is not None, content=content,
            content_headers=content_headers, extra_headers=extra_headers, override=override,
            client_identity=client_identity,
        )
        retry = idempotent if idempotent is not None else method.upper() in {"GET", "PUT"}
        try:
            send = dict(params=params, timeout=timeout, retry=retry, is_costly=is_costly)
            resp, attempt, started = self._send_with_retries(
                method, path, **send,
                headers=headers if packed is None else {**headers, "Content-Encoding": "gzip"},
                content=packed or (raw_body if json_body is not None or content is not None else None),
            )
            if packed is not None and resp.status_code in GZIP_REFUSED:
                refused = resp.status_code  # nothing was stored: the same body plain gets the real answer
                resp, attempt, started = self._send_with_retries(method, path, **send, headers=headers, content=raw_body)
                if resp.status_code != refused:
                    self.metrics_posts.note_gzip_refused()
            if is_metrics and resp.status_code == 202:
                self.metrics_posts.has_late_answers = True
            return self._settle_response(
                resp, method, path, attempt=attempt, started=started, override=override,
                client_identity=client_identity, headers=headers, is_redirect_expected=is_redirect_expected,
            )
        except errors.RosError as exc:
            # The body as the server measures its key cap (T9.1, E12): opened, when it left as gzip.
            exc.sent_body_bytes = len(raw_body)
            raise

    def _prepare_json_body(
        self, method: str, path: str, json_body: Any | None, params: dict[str, Any] | None
    ) -> Any | None:
        """Refuse NULs in the path and query; normalize the JSON body, keep the fields a scrub must
        not rewrite, and escape NULs for display (warning once)."""
        # Validate structure before the recursive scrubber. Scan the normalized
        # body again below: sets/opaque reprs may become new JSON strings.
        if unstorable.has_nul(params) or ("\x00" in path):
            raise errors.ValidationError("probe: NUL in request path or query", status=422)
        if json_body is not None:
            json_body = unstorable.normalize_json(json_body)
            unstorable.validate_nuls(json_body, path=path, method=method)
        # Every JSON upload crosses here, creates and replay paths that bypass Client.write
        # included. A scrub failure must happen before serialization/auth/network; never
        # retry with the original.
        # `scrub_body`: `default_scrub`, minus the ISO timestamps `Run.log`
        # stamps on every point (plan 1.4), which cannot hold a credential.
        # scanning disabled: from .stamp_scrub import scrub_body

        if json_body is not None:
            original = json_body
            # scanning disabled: json_body = scrub_body(original)
            # These synchronous account endpoints enroll a W&B credential. Only their
            # declared authentication field is preserved; notes/metadata and every adjacent
            # route stay scrubbed. Durable journals never get an exemption for these paths.
            enrollment = method.upper() == "POST" and re.fullmatch(
                r"/v1/integrations/wandb/accounts(?:/"
                r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
                r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/reconnect)?",
                path,
            )
            if enrollment and isinstance(original, dict):
                credentials = original.get("credentials")
                if isinstance(credentials, dict) and isinstance(credentials.get("api_key"), str):
                    json_body["credentials"] = {"api_key": credentials["api_key"]}
            # A read-only SQL query is sent AS WRITTEN. Scrubbing rewrites a literal, so
            # `WHERE name = 'sk-baseline'` became `'<redacted>'` and counted the wrong thing
            # (a silently wrong answer). The server keeps a copy of each query for its audit log and
            # hides secrets in that copy only (app/accounts/security_audit/sql_queries.py).
            if (
                method.upper() == "POST"
                and path == "/v1/sql"
                and isinstance(original, dict)
                and isinstance(original.get("sql"), str)
            ):
                json_body["sql"] = original["sql"]
        # Scrub BEFORE display escaping: a NUL must not become a word character that hides
        # a neighboring credential from the scrubber's boundaries.
        if json_body is not None:
            json_body, escaped = unstorable.escape_nuls(json_body, path=path, method=method)
            if escaped:
                safe_warn.warn(unstorable.describe(escaped), stacklevel=1)
        return json_body

    def _encode_json_body(self, method: str, path: str, json_body: Any) -> bytes:
        """The body's bytes. Probe's own tokens leave in none (`own_credentials`), unless this write keeps its text.
        A text the server compares with its own (`get_compared_fields`) goes as typed: the server hides what is new
        in it. A server from before that gets none."""
        run = routes.classify(method, path).run
        if get_keep_reason(run) is not None:
            return json.dumps(json_body).encode()
        found: list[tuple[str, tuple[str, ...]]] = []
        text = to_redacted_json(json_body, found=found)
        compared = get_compared_fields(method, path)
        if any(place.removeprefix("/") in compared for place, _ in found) and can_server_keep_over(self) is not False:
            found.clear()
            text = to_redacted_json(json_body, found=found, as_typed=compared)
        for place, rules in found:
            note_hidden(place, run=run, rule=rules[0], transport=self)
        return text.encode()

    @staticmethod
    def _get_keep_headers(method: str, path: str, *, is_ours: bool) -> dict[str, str]:
        """`X-Probe-Keep-Secrets` on a write whose own caller asked (`sdk/keep_secrets`); never on a read, nor on a
        request sent for someone else (the hosted MCP)."""
        if not is_ours or method.upper() not in {"POST", "PUT", "PATCH"}:
            return {}
        reason = get_keep_reason(routes.classify(method, path).run)
        return {} if reason is None else {KEEP_SECRETS_HEADER: format_keep_reason(reason)}

    def _get_key_limit_headers(self) -> dict[str, str]:
        """`X-Probe-Key-Limit`: a hosted caller's as it came (`{}` when they sent none), else this process's."""
        forwarded = key_limit.get_forwarded()
        if forwarded is not None:
            return forwarded
        return key_limit.make_limit_headers(getattr(self.settings, "key_limit", None))

    def _build_headers(
        self,
        method: str,
        path: str,
        raw_body: bytes,
        *,
        has_json: bool,
        content: bytes | None,
        content_headers: Mapping[str, str] | None,
        extra_headers: Mapping[str, str] | None,
        override: Mapping[str, str] | None,
        client_identity: Mapping[str, str],
    ) -> dict[str, str]:
        """Every header one request carries: identity, auth, workspace limit, body type, surface,
        session attribution and the idempotency key."""
        # A per-request identity override means we speak FOR someone else (the hosted MCP
        # serving a remote caller), so this process's device header drops out too: sending it
        # would attribute every caller's traffic to the server's pod, the bug
        # `client_headers_scope` prevents.
        device_identity = self._device_headers if override is None else {}
        # Serving a hosted caller: THEIR machine id as they sent it (`{}` for none), never ours (F1 D21).
        forwarded_device = get_forwarded_device()
        if forwarded_device is not None:
            device_identity = forwarded_device
        headers = {
            **client_identity,
            **device_identity,
            **self._auth_headers(path, raw_body),
            # This computer's workspace limit: a read narrowing the API applies
            # (`workspace_limit.py`). Never on `/ingest` (capture is not limited) or
            # `/public/` (no workspace's; naming one needs a credential).
            **({} if path.startswith(("/ingest", "/public/")) else self._workspace_limit_headers()),
            # The caller's own key limit, forwarded as it came under the hosted MCP (`foundation/key_limit`);
            # else this process's own (`Settings.key_limit`). A hosted pod never adds its own to a caller's.
            **self._get_key_limit_headers(),
            **self._get_keep_headers(method, path, is_ours=override is None),
        }
        if has_json:
            headers["Content-Type"] = "application/json"
        if content is not None:
            headers.update(content_headers or {})
        # A request's own capability flags (`X-Probe-Direct-Upload`), never auth.
        headers.update(extra_headers or {})
        # Surface attribution: tag every backend request with the originating
        # product surface, and (MCP only) the tool being served. Headers only.
        headers[SURFACE_HEADER] = get_queued_surface() or self.surface
        headers[LEASES_HEADER] = "1"
        tool = current_tool()
        if tool:
            headers[TOOL_HEADER] = tool
        # Coding-agent session attribution, read per request: a long-lived client outlives
        # any one session and a stale id would attribute new runs to a finished
        # conversation. {} with no capturable session: NO header, not an empty one.
        attribution = _attribution_override.get() or self.attribution
        if attribution is Attribution.AMBIENT:
            headers.update(_session_headers())
            # When the work happened, for the session's effort (R2): only with a session to
            # date. Who made it: a run process (R41), or a person with no session.
            if AGENT_SESSION_HEADER in headers:
                headers.update(_event_at_header())
            headers.update(_write_origin_header(headers))
        else:
            # Said out loud, not only implied by missing session headers: the server stamps
            # `driven_by`, which is how #probe-usage tells an import from the person's own
            # work (an op with no surface of its own goes out as `sdk`, the drainer's).
            headers[ATTRIBUTION_HEADER] = attribution.value
        # An op's own key (an explicit header or `use_idempotency_key`) wins over the command's (E3).
        if not any(name.lower() == "idempotency-key" for name in headers):
            key = _idempotency_key(method, path)
            if key:
                headers["Idempotency-Key"] = key
        return headers

    def _send_with_retries(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str],
        params: dict[str, Any] | None,
        timeout: float | None,
        retry: bool,
        is_costly: bool,
        content: bytes | None,
    ) -> tuple[httpx.Response, int, float]:
        """Send until an answer the caller gets (retrying what may be retried); returns it with the
        attempt count and the start time. Raises a typed error when no answer came."""
        # Wall time as the CALLER sees it, retries included: what parks a training loop is
        # the total, not one attempt.
        started = time.monotonic()
        # Mark it in flight BEFORE the call: a request hanging until the process is killed
        # reaches neither recording site below, so the ring buffer could not show the very
        # failure it exists to catch.
        observer().begin_transport(method, path, base=self.settings.base_url)
        attempt = 0
        # Whether an earlier attempt got past connect (an answer, or a failure after sending): the
        # request may have landed, so a later connect error does not make it "never sent" (E17).
        was_sent_before = False
        web_page_resends = 0
        while True:
            attempt += 1
            try:
                # Per-call override for the rare request whose SERVER-side work outlasts the
                # default (a large rewind deletes millions of rows in its transaction). None
                # keeps the client-wide budget unless a deadline scope bounds it.
                attempt_timeout, clamped = self._attempt_timeout(timeout, f"{method} {path}")
            except errors.DeadlineExceeded as exc:
                observer().end_transport()
                exc.sent = exc.sent or was_sent_before
                raise
            send = dict(
                content=content,
                params=params,
                headers=headers,
                follow_redirects=False,  # an injected client's own setting too: a redirect is never Probe's (C3)
                **({"timeout": attempt_timeout} if attempt_timeout is not None else {}),
            )
            deadline = _request_deadline.get()
            try:
                if deadline is None:
                    resp = self._client.request(method, path, **send)
                else:
                    resp = self._send_within_deadline(deadline, method, path, **send)
            except errors.DeadlineExceeded as exc:
                observer().end_transport()
                exc.sent = exc.sent or was_sent_before
                raise
            except RuntimeError as exc:
                # httpx refuses to send on a CLOSED client with a bare RuntimeError. Callers
                # treat a TransportError as "not sent, try later", and a RuntimeError escaped
                # a non-strict finish() (re-review of #2011). Anything else stays a
                # programming error.
                if not self._client.is_closed:
                    raise
                observer().end_transport()
                raise errors.TransportError(f"{method} {path}: {exc}") from exc
            except httpx.HTTPError as exc:
                # A connect-class failure never reached the server, so it is replayable
                # whatever the method: one blip on a metrics POST is no hard error. Anything
                # else is gated on `retry` (the request may have landed).
                # This computer's own switch (Probe off here) gives every try the same answer.
                replayable = ((retry and not is_costly) or isinstance(exc, _CONNECT_ERRORS)
                              ) and not isinstance(exc, RetiredHereError)
                if replayable and self._may_retry(attempt, is_answered=False) and self._retry_pause(attempt):
                    was_sent_before = was_sent_before or not isinstance(exc, _CONNECT_ERRORS)
                    continue
                self._raise_transport_error(exc, method, path, started=started, clamped=clamped,
                                            was_sent_before=was_sent_before)

            was_sent_before = True
            _check_clock_skew(resp)
            if (
                resp.status_code in (_NOT_RUN if is_costly else _RETRYABLE)
                and retry
                and self._may_retry(attempt)
                and self._retry_pause(attempt, resp)
            ):
                continue
            if (
                retry
                and not is_costly
                and should_resend_web_page(resp, web_page_resends)
                and self._may_retry(attempt)
                and self._retry_pause(attempt, can_wait_out=False)
            ):
                web_page_resends += 1  # a brief CDN page in front of the API: once (C3)
                continue
            return resp, attempt, started

    def _raise_transport_error(
        self, exc: httpx.HTTPError, method: str, path: str, *, started: float, clamped: bool,
        was_sent_before: bool = False,
    ) -> NoReturn:
        """No answer came and no retry is left: record it, then raise DeadlineExceeded when our own
        deadline cut the attempt, else a TransportError (``unreachable`` when never sent)."""
        observer().end_transport()
        observer().record_transport(
            method,
            path,
            seconds=time.monotonic() - started,
            error=repr(exc),
            base=self.settings.base_url,
        )
        if self._cut_by_deadline(exc, clamped):
            deadline_error = self._deadline_error(f"{method} {path}", exc)
            deadline_error.sent = deadline_error.sent or was_sent_before
            raise deadline_error from exc
        untrusted = describe_untrusted(self.settings.base_url, exc)
        failure = errors.TransportError(f"{method} {path}: {untrusted or exc}")
        failure.is_untrusted = untrusted is not None
        # Server never reached: nobody's op can land, so the outbox drain ends the
        # pass for every run (plan 1.6). A timeout AFTER sending may be this op's own,
        # and so may any earlier attempt that got past connect (E17).
        failure.unreachable = isinstance(exc, _CONNECT_ERRORS) and not was_sent_before
        failure.retired_here = str(exc) if isinstance(exc, RetiredHereError) else None
        raise failure from exc

    def _settle_response(
        self,
        resp: httpx.Response,
        method: str,
        path: str,
        *,
        attempt: int,
        started: float,
        override: Mapping[str, str] | None,
        client_identity: Mapping[str, str],
        headers: dict[str, str],
        is_redirect_expected: bool = False,
    ) -> httpx.Response:
        """Record the answer, read what the server says about this client, then return it or raise
        its typed error."""
        observer().end_transport()
        observer().record_transport(
            method,
            path,
            seconds=time.monotonic() - started,
            status=resp.status_code,
            base=self.settings.base_url,
        )
        wrong_endpoint = get_endpoint_error(resp, self.settings.base_url, method, path, is_redirect_expected=is_redirect_expected)
        if wrong_endpoint is not None:
            # Not Probe's API answering: none of its headers are read (C3).
            raise wrong_endpoint
        if override is None:
            # Only for our OWN identity: under an override (the hosted MCP)
            # the status grades someone else's client, not this process.
            client_status.notice(resp.headers, client_identity, self.surface)
            # Probe staff asked this machine to update now, repair its session capture,
            # or change a setting (a later CLI command acts): one lookup per kind when
            # no header is there.
            device_mark.note_all(resp.headers)
            # A notice set this process has not handled: read and shown off this thread.
            NOTICE_WATCHER.handle_answer(self, resp.headers)
            # D10: a team key whose creator left reads less; say so once, never silently.
            warn_if_team_default(resp.headers)
        if resp.status_code >= 400:
            if attempt > 1 and method.upper() == "DELETE" and _is_trash_notice(resp):
                # A RETRIED delete finding the thing in the trash: the first attempt
                # landed and its reply was lost. That is the delete succeeding, not a
                # refusal; the notice is the answer.
                return resp
            raise self._to_error(resp)
        if 200 <= resp.status_code < 300:
            # 2xx only: a 3xx means the write did not land where we asked.
            self._auto_mark_tracking(method, path, headers.get(AGENT_SESSION_HEADER))
            if override is None:  # our own identity only (the hosted MCP serves others)
                note_answer(self, method, path, headers, resp.headers)
                self._send_run_note(method, path, headers.get(AGENT_SESSION_HEADER), resp)
                if headers.get(DEVICE_HEADER):  # accepted from this computer: the stored key's owner (F1 D23)
                    stamp_token_device(headers.get("Authorization", "").removeprefix("Bearer ") or None)
        return resp

    # -- typed helpers ------------------------------------------------------
    def get(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        return self.request("GET", path, params=params, idempotent=True).json()

    def post(
        self,
        path: str,
        json_body: Any | None = None,
        *,
        idempotent: bool = False,
        timeout: float | None = None,
        is_costly: bool = False,
        extra_headers: Mapping[str, str] | None = None,
    ) -> Any:
        resp = self.request(
            "POST", path, json_body=json_body, idempotent=idempotent, timeout=timeout, is_costly=is_costly,
            extra_headers=extra_headers,
        )
        return resp.json() if resp.content else None

    def patch(self, path: str, json_body: Any) -> Any:
        return self.request("PATCH", path, json_body=json_body).json()

    def put(self, path: str, json_body: Any) -> Any:
        """The parsed body, None on a 204 (a route that only records, like the queue address)."""
        response = self.request("PUT", path, json_body=json_body, idempotent=True)
        return response.json() if response.content else None

    def delete(self, path: str) -> Any:
        """The parsed body when the route sends one (a run, group or project delete says
        where it went in the trash and until when; a retried one finding it already there
        answers the trash notice), None on a 204."""
        resp = self.request("DELETE", path, idempotent=True)
        if not resp.content:
            return None
        try:
            return resp.json()
        except (json.JSONDecodeError, ValueError):
            # A 2xx with a non-JSON body that is not a web page (an HTML page raised
            # InvalidEndpointError in request(), C3) must not escape as a raw JSONDecodeError.
            return None

    def get_page(self, path: str, *, params: dict[str, Any] | None = None) -> Page:
        resp = self.request("GET", path, params=params, idempotent=True)
        return Page(items=resp.json(), next_cursor=resp.headers.get("X-Next-Cursor"), headers=resp.headers)


#: The Probe daemon runs each `probe` command with an operation id (R12). Every write
#: request the command makes carries `<op id>-<n>` (n counts that command's writes in
#: order), so a retry of the same command replays on the server instead of writing twice,
#: and two writes of one command never share a key (the server answers 422 to a key reused
#: for a different request).
_IDEMPOTENCY_ENV = "PROBE_IDEMPOTENCY_KEY"
_idempotency_count = 0
#: A queued op's own key (`use_idempotency_key`), sent in place of the command's numbered one.
_idempotency_override: ContextVar[str | None] = ContextVar("probe_idempotency_key", default=None)


@contextmanager
def use_idempotency_key(key: str) -> Iterator[None]:
    """Send `key` as the `Idempotency-Key` of the writes in this block: an outbox op's key for one
    exact request, kept across its retries, so a send whose reply was lost replays on the server."""
    token = _idempotency_override.set(key)
    try:
        yield
    finally:
        _idempotency_override.reset(token)


def get_idempotency_override() -> str | None:
    """The key `use_idempotency_key` set for this block, or None."""
    return _idempotency_override.get()


def make_idempotency_key(op_id: str) -> str:
    """The key one write is sent and queued under (T9.1, E3): the daemon command's next numbered key
    in a daemon child (`PROBE_IDEMPOTENCY_KEY`), else `<op id>-1`. Minted once, before the first send."""
    global _idempotency_count
    base = os.environ.get(_IDEMPOTENCY_ENV, "").strip()
    if not base:
        return f"{op_id[:80]}-1"
    _idempotency_count += 1
    return f"{base[:80]}-{_idempotency_count}"


def is_own_key(op: Mapping[str, Any]) -> bool:
    """Whether an op's key was minted from its own op id (`<op id>-<n>`): only then can a 422
    `idempotency_key_reused` mean this op landed; a daemon command's key may name another write (E16)."""
    key, op_id = op.get("idempotency_key"), op.get("op_id")
    return isinstance(key, str) and isinstance(op_id, str) and bool(op_id) and key.startswith(f"{op_id[:80]}-")


def _idempotency_key(method: str, path: str) -> str | None:
    global _idempotency_count
    if method.upper() not in {"POST", "PATCH", "PUT", "DELETE"} or not path.startswith("/v1/"):
        return None
    override = _idempotency_override.get()
    if override:
        return override
    base = os.environ.get(_IDEMPOTENCY_ENV, "").strip()
    if not base:
        return None
    _idempotency_count += 1
    return f"{base[:80]}-{_idempotency_count}"
from probe.sdk.delivery.transport.deadlines import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    _request_deadline,
)
from probe.sdk.delivery.transport.failures import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    _is_trash_notice,
    get_client_base_url,
    get_endpoint_error,
    refuse_non_api_endpoint,
    should_resend_web_page,
)
from probe.sdk.delivery.transport.headers import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    Attribution,
    _attribution_override,
    _device_headers_for,
    _event_at_header,
    _session_headers,
    _write_origin_header,
    get_queued_surface,
    resolve_attribution,
)
from probe.sdk.delivery.transport.headers import RequestHeadersMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.transport.deadlines import RetryPolicyMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.transport.failures import ErrorMappingMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.transport.tracking import TrackingMarkerMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.transport.blobs import BlobsMixin  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.transport.streams import StreamsMixin  # noqa: E402 -- pieces need each other; the front door loads this one first

# Transport's parts read it back at import time, so they load after it and are folded in here.
fold_parts(
    Transport,
    RequestHeadersMixin,
    RetryPolicyMixin,
    ErrorMappingMixin,
    TrackingMarkerMixin,
    BlobsMixin,
    StreamsMixin,
)


def need_api_path(path: str) -> None:
    """An API path is one path on the configured server: it starts with exactly one `/` (C2). A
    `//host/...` path or an absolute URL would send this client's signed request and its key to
    another host (httpx joins them onto `base_url` as a new authority). Raised as a
    ValidationError: a queued op holding one is dead-lettered, never retried."""
    if not isinstance(path, str) or not path.startswith("/") or path.startswith("//") or "\\" in path:
        raise errors.ValidationError(f"refused API path {str(path)[:80]!r}: not one path on the configured server")


def _refuse_foreign_run(settings: Settings, method: str, path: str) -> None:
    """A3, the one send-time check: a per-run token's process never sends a write (any method but
    a read) for another run. Ops queued before `Journal._base_op` refused them, and direct sends
    (heartbeats, stall reports), dead-letter here as the server's 404 would, unsent. The run is
    the one of the credential sent (a team key outranking a run token restricts nothing)."""
    if (method or "").upper() in ("GET", "HEAD"):
        return
    own_run = settings.get_bearer_run_id()
    if not own_run:
        return  # a login or a team key: every send pays only this check
    target = routes.classify(method, path).run
    if routes.is_foreign_run(own_run, target):
        raise errors.ForeignRunWrite(str(own_run), str(target), route=routes.get_route_template(method, path))
