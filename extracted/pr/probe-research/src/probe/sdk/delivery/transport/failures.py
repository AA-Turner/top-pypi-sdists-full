"""map a failed response or connection error to the SDK's typed errors, and say whether it may still have landed."""

from __future__ import annotations

import json

import httpx

from probe.foundation.server_messages import parse_server_message
from probe.sdk.settings import workspace_limit as _workspace_limit

from ... import errors, routes
from .team_key import explain_key_refusal
from ...settings.key_refusal import record_ended_login


#: Answers a gateway gives IN PLACE of the app's: the request may have been
#: processed and only its response lost.
_AMBIGUOUS_STATUSES = frozenset({502, 503, 504})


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
        try:
            body = resp.json()
            detail = body.get("detail")
            if body.get("code") == errors.CLIENT_TOO_OLD:
                message = parse_server_message(resp.status_code, body)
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
            message = parse_server_message(resp.status_code, {**body, "detail": detail})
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
        if resp.status_code == 401:
            # This machine's login ended for good: the service stops and stays down until a sign-in (T6).
            record_ended_login(*_get_sent_bearer(resp), message)
        _add_refusal_cause(error, resp)
        return _with_retry_after(error, resp)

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
