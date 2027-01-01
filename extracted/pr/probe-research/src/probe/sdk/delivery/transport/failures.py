"""map a failed response or connection error to the SDK's typed errors, and say whether it may still have landed."""

from __future__ import annotations

import json
from urllib.parse import urlsplit

import httpx

from probe.foundation.server_messages import parse_server_message
from probe.sdk.settings import workspace_limit as _workspace_limit

from ... import errors, routes
from ...settings.deployment import get_docs_prefix
from ...settings.hosted import HOSTED_API_URLS, get_non_api_name, is_hosted_api
from .team_key import explain_key_refusal
from ...settings.key_refusal import get_sign_in_again_line, record_ended_login
from ...settings.read_only_seat import record_refusal
from ...settings.sign_in_here import read_other_machine_key, save_refused_key


#: Answers a gateway gives IN PLACE of the app's: the request may have been
#: processed and only its response lost.
_AMBIGUOUS_STATUSES = frozenset({502, 503, 504})


#: Times a 2xx web page is sent again before it is the address's fault (C3, Decision 31): once, so a brief CDN or
#: ingress page in front of the real API does not trip a run. Probe's API never answers HTML (PRB-013).
WEB_PAGE_RESENDS = 1
_WEB_PAGE_TYPES = frozenset({"text/html", "application/xhtml+xml"})
#: Methods that change nothing: a page answering one means nothing reached Probe.
_READ_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def is_web_page(response: httpx.Response) -> bool:
    """Whether ``response`` is an HTML page: what a dashboard, website or CDN answers, never Probe's API. A file
    Probe hands over as an attachment to a GET (a Benchling attachment keeps its own media type) is not a page."""
    if _is_file_download(response):
        return False
    kind = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    return kind in _WEB_PAGE_TYPES


def _is_file_download(response: httpx.Response) -> bool:
    """A GET answered with a file handed over as an attachment; a write is never answered with one."""
    try:
        method = response.request.method
    except RuntimeError:  # a response built without its request
        return False
    disposition = response.headers.get("content-disposition", "").strip().lower()
    return method == "GET" and disposition.startswith("attachment")


def should_resend_web_page(response: httpx.Response, resends: int) -> bool:
    """Whether a replay-safe request answered with a 2xx web page is sent again (``resends`` so far)."""
    return 200 <= response.status_code < 300 and is_web_page(response) and resends < WEB_PAGE_RESENDS


def _get_printable_url(url: str) -> str:
    """``url`` without a user:password part, query or fragment: it goes into a warning."""
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
        port = f":{parts.port}" if parts.port else ""
    except ValueError:
        return "(unreadable address)"
    return f"{parts.scheme}://{host}{port}{parts.path}" if parts.scheme else parts.path


def _get_fix(setting: str | None, target: str) -> str:
    """The sentence telling the user to point the setting that chose the address at ``target``: ``setting``, or
    PROBE_BASE_URL (which `base_url` in Probe's config also sets) when None. Naming another would leave it broken."""
    if setting is None:
        return f"Set PROBE_BASE_URL, or `base_url` in Probe's config, to {target}."
    return f"Set {setting} to {target}, or unset it."


def get_client_base_url(base_url: str) -> str:
    """``base_url`` for an httpx client, "" for one of Probe's hosts that is not its API: nothing is ever sent there
    (`refuse_non_api_endpoint` refuses each request first), and httpx cannot parse some spellings of those hosts
    (fullwidth letters), so building a client must not fail before that typed refusal."""
    return "" if get_non_api_name(base_url) else base_url


def refuse_non_api_endpoint(base_url: str, *, setting: str | None = None) -> None:
    """Raise `InvalidEndpointError` before sending when ``base_url`` is one of Probe's own hosts that is not its API
    (its dashboard, website, docs or MCP): nothing there records, and no key goes to it from this transport.
    ``setting`` names what chose ``base_url`` when it is not PROBE_BASE_URL (the MCP's PROBE_LIVE_BASE_URL)."""
    name = get_non_api_name(base_url)
    if name is None:
        return
    shown, right = _get_printable_url(base_url), HOSTED_API_URLS[0]
    raise errors.InvalidEndpointError(
        f"{shown} is {name}, not Probe's API, so nothing reaches Probe from here (nothing was sent). "
        f"{_get_fix(setting, right)}",
        base_url=base_url,
        suggested_url=right,
    )


def get_endpoint_error(
    response: httpx.Response,
    base_url: str,
    method: str,
    path: str,
    *,
    is_redirect_expected: bool = False,
    setting: str | None = None,
) -> errors.InvalidEndpointError | None:
    """The error for an answer Probe's API never gives: a redirect (unless the caller asked for one) or a 2xx web
    page (after `WEB_PAGE_RESENDS`). None for any other answer. ``setting`` as in `refuse_non_api_endpoint`."""
    status = response.status_code
    if 300 <= status < 400 and not is_redirect_expected:
        location = response.headers.get("location")
        what = f"a redirect ({status} to {_get_printable_url(location)})" if location else f"a redirect ({status})"
    elif 200 <= status < 300 and is_web_page(response):
        what = f"a web page ({status} HTML)"
    else:
        return None
    shown = _get_printable_url(base_url)
    chosen = f" ({setting} chose this address)" if setting else ""
    # A read reached nothing; a write may have, if what answered sits in front of Probe and passed it on
    # (`is_possibly_landed`): it never says the write was not recorded, which invites sending it twice.
    is_read = method in _READ_METHODS
    if is_hosted_api(base_url):
        outcome = ("this request was not recorded" if is_read else
                   "it may have passed this write on: read before sending it again")
        message = (f"Probe's API at {shown}{chosen} answered {method} {path} with {what}, not its JSON answer "
                   f"(a page in front of it, or a path it moved); {outcome}.")
        right = None
    else:
        right = HOSTED_API_URLS[0]
        fix = _get_fix(setting, "your Probe API's address")
        reach = ("so nothing reaches Probe from here" if is_read else
                 "though if it sits in front of Probe it may have passed this write on: read before sending it again")
        message = (f"{shown} answered {method} {path} with {what}, which Probe's API never sends: it is not "
                   f"Probe's API, {reach}. {fix} Probe's hosted API is {right}.")
    error = errors.InvalidEndpointError(message, base_url=base_url, suggested_url=right, status=status)
    _add_refusal_cause(error, response)
    return error


def outcome_unknown(exc: BaseException) -> bool:
    """Whether a failed request may still have been PROCESSED by the server.

    A read timeout, dropped connection or protocol error after the request left, a
    deadline that cut only the response, or a 502/503/504 from in front of the app: the
    write may have landed and only the answer was lost. A connect-class failure is not
    unknown (never left), nor is any answer the app gave. Only a request safe to send
    twice (a run create with its `creation_key` on a server declaring
    `run_creation_key`, plan 2.5) may be re-sent after one."""
    if isinstance(exc, errors.DeadlineExceeded):
        return exc.sent
    if isinstance(exc, errors.TransportError):
        cause = exc.__cause__
        return isinstance(cause, httpx.HTTPError) and not isinstance(cause, _CONNECT_ERRORS)
    if isinstance(exc, errors.InvalidEndpointError):
        return exc.status is not None  # a page or redirect answered in the app's place: it may have passed it on (C3)
    return isinstance(exc, errors.RosError) and exc.status in _AMBIGUOUS_STATUSES


def is_possibly_landed(exc: BaseException) -> bool:
    """Whether a failed write may have been stored (T9.1, D1): a 5xx, a 409 `idempotency_in_progress`
    (the same key still running), or no answer after any attempt got past connect (E17). A 4xx answer
    (408 and 429 included) is not stored; a request that never got past connect never arrived, nor did
    one an offline run's transport refused (`offline`): it was never sent."""
    if getattr(exc, "offline", False):
        return False
    if isinstance(exc, errors.DeadlineExceeded):
        return exc.sent
    if isinstance(exc, errors.TransportError):
        return not exc.unreachable
    if not isinstance(exc, errors.RosError) or exc.status is None:
        return False
    if isinstance(exc, errors.InvalidEndpointError):
        return True  # something answered for Probe's API (C3): a page or proxy in front may have passed it on
    return exc.status >= 500 or (exc.status == 409 and errors.get_idempotency_code(exc) == errors.IDEMPOTENCY_IN_PROGRESS)


def _presigned_put_error(resp: httpx.Response, url: str) -> errors.RosError:
    """The error for a presigned PUT's failed answer. 401/403 is the upload's own
    capability refused, not the credential (none sent): `UploadRefused` (#2073). Else as
    on any request."""
    if resp.status_code in (401, 403):
        detail = resp.text
        try:
            parsed = resp.json()
            if isinstance(parsed, dict) and parsed.get("detail") is not None:
                detail = parsed["detail"]
        except ValueError:
            pass
        message = (
            f"upload to {_blob_label(url)} refused ({resp.status_code}): "
            f"{errors._detail_message(detail)[:300]}. A presigned upload carries no "
            "credential, so this refuses the upload's signed URL, not your login; a "
            "self-hosted server must set public_base_url to its own address"
        )
        error = errors.UploadRefused(message, status=resp.status_code, detail=detail)
    else:
        error = errors.error_for(resp.status_code, resp.text)
    # The upload's bytes step: its signed URL is a capability, so only the step is named.
    error.route = PRESIGNED_PUT_ROUTE
    return _with_retry_after(error, resp)


def _is_trash_notice(resp: httpx.Response) -> bool:
    """The server's 410 for a run, group, experiment or project in its TRASH."""
    if resp.status_code != 410:
        return False
    try:
        body = resp.json()
    except (json.JSONDecodeError, ValueError):
        return False
    return isinstance(body, dict) and body.get("detail") == "in_trash"


#: The server's one-word reason for a refusal (research-os PR1). Kept only in this shape: a
#: self-hosted or hostile server's long or odd value becomes `UNRECOGNISED_REFUSAL`.
REFUSAL_HEADER = "X-Probe-Refusal"
UNRECOGNISED_REFUSAL = "unrecognised"
#: A presigned upload's failed PUT, as a route: never its URL.
PRESIGNED_PUT_ROUTE = "PUT {upload_url}"


def _add_refusal_cause(error: errors.RosError, response: httpx.Response) -> None:
    """Put on ``error`` the server's reason (absent: none) and the shape of the request that
    failed, so a dead letter names both (B1)."""
    header = response.headers.get(REFUSAL_HEADER)
    if header is not None:
        error.reason = header if errors.is_refusal_code(header) else UNRECOGNISED_REFUSAL
    try:
        request = response.request
    except RuntimeError:  # a Response built without a request (tests)
        return
    error.route = routes.get_route_template(request.method, request.url.path)
    # The key the refused write went under (`reads.report_error` names it for a reused one).
    error.idempotency_key = request.headers.get("Idempotency-Key")


class ErrorMappingMixin:
    """Part of Transport: its methods run with `self` the Transport; fold_parts() copies them into Transport."""

    def _to_error(self, resp: httpx.Response) -> errors.RosError:
        body: object = None
        docs_prefix = get_docs_prefix(self.settings.base_url)
        try:
            body = resp.json()
            detail = body.get("detail")
            if body.get("code") == errors.CLIENT_TOO_OLD:
                message = parse_server_message(resp.status_code, body, docs_prefix)
                too_old = errors.ClientTooOldError(
                    errors.upgrade_message(message.text, message.min_version),
                    status=resp.status_code,
                    detail=detail,
                    min_version=message.min_version,
                )
                too_old.server_message = message
                return too_old
            # A run, group, experiment or project in the TRASH answers 410 with a fixed token
            # plus the notice ("in the trash since ..., Probe can restore it until ...").
            # The sentence is what a person or agent needs; the token alone says nothing.
            in_trash = detail == "in_trash"
            trashed = (body.get("kind"), body.get("id")) if in_trash else (None, None)
            if in_trash and isinstance(body.get("message"), str):
                detail = body["message"]
            # The flat shape's typed keys sit beside `detail`; the sentence is `detail` as read here.
            message = parse_server_message(resp.status_code, {**body, "detail": detail}, docs_prefix)
        except (json.JSONDecodeError, ValueError, AttributeError):
            detail, in_trash, trashed = resp.text, False, (None, None)
            message = parse_server_message(resp.status_code, resp.text)
        error = errors.error_for(resp.status_code, detail, server_message=message)
        if in_trash:
            error.in_trash = True
            error.in_trash_kind, error.in_trash_id = (str(v) if v is not None else None for v in trashed)
        applied = resp.headers.get(_workspace_limit.APPLIED_HEADER)
        if applied and resp.status_code == 404:
            # The API answered under this computer's workspace limit: what was asked for may
            # exist outside it. Said, never left to read as gone (agents have filed
            # data-loss reports off a silent miss).
            error.workspace_limit_applied = applied
            _workspace_limit.annotate_not_found(
                error,
                _workspace_limit.hidden_hint(applied, getattr(self.settings, "workspace_limit", None)),
            )
        if resp.status_code == 403:  # only a refusal names its route; a bare test Response has no request
            error = explain_key_refusal(error, resp.request.method, resp.request.url.path)
            record_refusal(*_get_sent_bearer(resp), detail)
        if resp.status_code == 401:
            bearer, base_url = _get_sent_bearer(resp)
            # This machine's login ended for good: the service stops and stays down until a sign-in (T6). A key
            # refused as another computer's never did (`wrong_machine` is no ended reason, F1 D19).
            record_ended_login(bearer, base_url, message)
            error.other_machine_key = read_other_machine_key(resp.status_code, body, bearer)
            if error.other_machine_key is not None:
                save_refused_key(error.other_machine_key)
            else:
                error.sign_in_again = get_sign_in_again_line(bearer, base_url)
        _add_refusal_cause(error, resp)
        if resp.status_code == 401 and resp.headers.get(RUN_TOKEN_ENDED_HEADER) == "ended":
            error.is_run_token_ended = True
            error.reason = error.reason or RUN_TOKEN_ENDED_REASON
        if isinstance(error, errors.ValidationError):
            error.series_limit_run = resp.headers.get(SERIES_LIMIT_RUN_HEADER)
        return _with_retry_after(error, resp)

#: On the 401 of a run token whose generation ended (its job's last writer ended, 24 h after a quiet one, or
#: `--revoke-all`; twin: app/accounts/auth/tokens/run_tokens.py `ENDED_TOKEN_HEADERS`).
RUN_TOKEN_ENDED_HEADER = "X-Probe-Run-Token"
#: On a refused `/v1/series/latest` (twin: app/runs/telemetry/series/router.py).
SERIES_LIMIT_RUN_HEADER = "X-Series-Limit-Run"
#: The refusal reason its dead letter is filed under when the server named none.
RUN_TOKEN_ENDED_REASON = "run_token_ended"


def _get_sent_bearer(response: httpx.Response) -> tuple[str | None, str]:
    """The bearer the refused request carried and the server it went to: an ingest door's key or a team key
    is not the login, whatever the settings hold. (None, "") for a bare test Response, which has no request."""
    try:
        request = response.request
    except RuntimeError:
        return None, ""
    scheme, _, token = (request.headers.get("Authorization") or "").partition(" ")
    base_url = f"{request.url.scheme}://{request.url.netloc.decode('ascii', 'replace')}"
    return (token.strip() or None) if scheme.lower() == "bearer" else None, base_url


from probe.sdk.delivery.transport.blobs import _blob_label  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.transport.deadlines import _with_retry_after  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.transport.transport import _CONNECT_ERRORS  # noqa: E402 -- pieces need each other; the front door loads this one first
