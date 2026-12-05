"""Upload a caller's file through the Agents API for deployment-backed Sessions.

The API reserves an upload, then receives the bytes in a streamed content PUT and
returns the confirmed ``upload://agents/<id>`` resource link. An upload belongs to
the caller until a message attaches it to a Session; an unattached draft expires
in 24 hours. Authentication and connection pools use the normal Sessions client.

The source is snapshotted once. Retryable content PUT failures replay those same
bytes under the same upload id; a completed upload is not overwritten. An explicit
``media_type=`` overrides shared filename and UTF-8 sample inference.
"""

import asyncio
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import UUID, uuid4

import httpx

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.app_server.session.file_metadata import (
    MAX_UPLOAD_BYTES,
    UploadContentInvalidError,
    UploadRefusedError,
    infer_mime_type,
    normalize_mime_type,
    upload_source_name,
)
from mistralai.vibe.harness.app_server.session.file_sources import (
    FileSourceSnapshot,
    sanitize_filename,
    snapshot_file_source,
)
from mistralai.vibe.harness.app_server.session.transport import SessionMessageRejectedCode
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe_agents.sdk.authoring.errors import FileUploadError
from mistralai.vibe_agents.sessions_client import SessionsAPIError, SessionsClient
from mistralai.vibe_agents.sessions_client.api_models import (
    RequestUploadResponse,
    UploadContentResponse,
    UploadScanStatus,
)

logger = get_logger(__name__)

_METHOD = "upload_file"
_BACKEND = "vibe_agents"
# The 403 `detail.code` of a caller whose workspace has file uploads turned off.
_FILE_UPLOAD_DISABLED = "file_upload_disabled"
_UPLOAD_NOT_RECEIVED = "upload_not_received"
_UPLOAD_NOT_FOUND = "upload_not_found"
_UPLOAD_STORAGE_UNAVAILABLE = "upload_storage_unavailable"
_UNSUPPORTED_MEDIA_TYPE = "unsupported_media_type"
_UPLOAD_CONTENT_INVALID = "upload_content_invalid"
_CONTENT_ATTEMPTS = 3
_RETRY_INITIAL_SECONDS = 0.25
_RETRYABLE_CONTENT_STATUSES = frozenset({408, 429, 500, 502, 503, 504})
# The code message admission would refuse the upload with, for each blocking scan status.
_REFUSED_SCAN_CODES: dict[UploadScanStatus, SessionMessageRejectedCode] = {
    UploadScanStatus.FLAGGED: "upload_blocked",
    UploadScanStatus.ERROR: "upload_scan_failed",
}


async def upload_remote_file(
    sessions: SessionsClient,
    source: str | Path | bytes | AsyncIterator[bytes],
    *,
    name: str | None = None,
    media_type: str | None = None,
) -> harness_session.ResourceLinkContentBlock:
    """Upload one file through a control plane, as its caller, and return its ``upload://agents/<id>`` link.

    One call is one upload, with one idempotency key that each retry of the reservation reuses.
    Sources are read with the Harness file-source rules: a path is a regular file, and bytes and
    streams need ``name=``. A file holds at most 100 MiB.
    """
    filename = sanitize_filename(upload_source_name(source, name))
    async with snapshot_file_source(source, MAX_UPLOAD_BYTES) as body:
        # The reservation names the declared type `mime_type`, the Agents API field.
        mime_type = normalize_mime_type(media_type or infer_mime_type(filename, body.sample))
        reservation = await _reserve(
            sessions, name=filename, mime_type=mime_type, size_bytes=body.size, idempotency_key=str(uuid4())
        )
        confirmed = await _send_content(sessions, reservation, body, mime_type)
    refused_code = _REFUSED_SCAN_CODES.get(confirmed.scan_status)
    if refused_code is not None:
        raise FileUploadError(
            f"Upload {confirmed.upload_id} was refused by the content scan ({confirmed.scan_status.value}); "
            "a message cannot send it",
            code=refused_code,
            upload_id=confirmed.upload_id,
        )
    return confirmed.resource_link


async def _reserve(
    sessions: SessionsClient, *, name: str, mime_type: str, size_bytes: int, idempotency_key: str
) -> RequestUploadResponse:
    try:
        return await sessions.request_upload(
            name=name, mime_type=mime_type, size_bytes=size_bytes, idempotency_key=idempotency_key
        )
    except SessionsAPIError as error:
        refusal = _refusal(error, upload_id=None, mime_type=mime_type)
        if refusal is None and _code(error) == "idempotency_conflict":
            # The key is one this upload generated, not one the caller passed.
            refusal = FileUploadError(
                f"The Agents API refused the upload reservation ({_message(error, 'idempotency_conflict')}); "
                "upload the file again",
                code="idempotency_conflict",
            )
        if refusal is not None:
            raise refusal from error
        raise


async def _send_content(
    sessions: SessionsClient, reservation: RequestUploadResponse, body: FileSourceSnapshot, mime_type: str
) -> UploadContentResponse:
    for attempt in range(_CONTENT_ATTEMPTS):
        try:
            return await sessions.upload_content(
                upload_id=reservation.upload_id,
                content=body.chunks(),
                mime_type=mime_type,
                size_bytes=body.size,
            )
        except SessionsAPIError as error:
            failure = f"HTTP {error.response.status_code}"
            failure_code = _code(error)
            if error.response.status_code not in _RETRYABLE_CONTENT_STATUSES:
                refusal = _refusal(error, upload_id=reservation.upload_id, mime_type=mime_type)
                if refusal is not None:
                    raise refusal from error
                raise
        except httpx.TransportError as error:
            failure = type(error).__name__
            failure_code = None
        if attempt == _CONTENT_ATTEMPTS - 1:
            raise FileUploadError(
                f"The Agents API did not confirm upload {reservation.upload_id} after "
                f"{_CONTENT_ATTEMPTS} attempts: {failure}; retry the upload later",
                code=failure_code,
                upload_id=reservation.upload_id,
            ) from None
        logger.debug(
            "remote_file_upload_content_retry",
            upload_id=str(reservation.upload_id),
            attempt=attempt,
            failure=failure,
        )
        await asyncio.sleep(_retry_delay(attempt))
    raise AssertionError("unreachable")


def _too_large_message() -> str:
    return f"File byte limit exceeded: a remote upload takes files of at most {MAX_UPLOAD_BYTES // (1024 * 1024)} MiB"


def _retry_delay(attempt: int) -> float:
    return _RETRY_INITIAL_SECONDS * (2**attempt)


def _code(error: SessionsAPIError) -> str | None:
    detail = error.detail
    code = detail.get("code") if isinstance(detail, dict) else None
    return code if isinstance(code, str) else None


def _message(error: SessionsAPIError, default: str) -> str:
    detail = error.detail
    if isinstance(detail, dict):
        detail = detail.get("message")
    return str(detail) if detail else default


def _refusal(error: SessionsAPIError, *, upload_id: UUID | None, mime_type: str | None) -> Exception | None:
    """Return the typed error for an upload the control plane refused, or None to keep the HTTP error.

    ``upload_id`` is None for the reservation, which has no upload yet.
    """

    status_code = error.response.status_code
    code = _code(error)
    if status_code == httpx.codes.FORBIDDEN and code == _FILE_UPLOAD_DISABLED:
        return harness_session.UnsupportedSessionProcedureError(
            method=_METHOD,
            backend=_BACKEND,
            reason="file uploads are not enabled for this workspace",
        )
    if status_code == httpx.codes.FORBIDDEN and code == "upload_caller_unsupported":
        return harness_session.UnsupportedSessionProcedureError(
            method=_METHOD,
            backend=_BACKEND,
            reason=_message(error, "file uploads require a user API key"),
        )
    if status_code == httpx.codes.CONFLICT and code == _UPLOAD_NOT_RECEIVED:
        return FileUploadError(
            f"Upload {upload_id} has no complete content ({_message(error, _UPLOAD_NOT_RECEIVED)}); "
            "upload the file again",
            code=_UPLOAD_NOT_RECEIVED,
            upload_id=upload_id,
        )
    if status_code == httpx.codes.NOT_FOUND and code == _UPLOAD_NOT_FOUND:
        return FileUploadError(
            f"The control plane no longer knows upload {upload_id}: an upload no message sent expires "
            "24 hours after it starts. Upload the file again",
            code=_UPLOAD_NOT_FOUND,
            upload_id=upload_id,
        )
    # The framework's bare 404 or 405 for an unknown route.
    if status_code == httpx.codes.METHOD_NOT_ALLOWED or (
        status_code == httpx.codes.NOT_FOUND and error.detail == "Not Found"
    ):
        return harness_session.UnsupportedSessionProcedureError(
            method=_METHOD,
            backend=_BACKEND,
            reason="the control plane predates file uploads; upgrade it",
        )
    if status_code == httpx.codes.SERVICE_UNAVAILABLE and code == _UPLOAD_STORAGE_UNAVAILABLE:
        # The client already resent the request; the caller decides when to try again.
        return FileUploadError(
            f"Mistral file storage is unavailable ({_message(error, _UPLOAD_STORAGE_UNAVAILABLE)}); "
            "upload the file again later",
            code=_UPLOAD_STORAGE_UNAVAILABLE,
            upload_id=upload_id,
        )
    # The upload input refusals: the classes local staging raises for the same file.
    if status_code == httpx.codes.REQUEST_ENTITY_TOO_LARGE:
        return UploadRefusedError(f"{_too_large_message()} ({_message(error, 'upload_too_large')})")
    if status_code == httpx.codes.UNPROCESSABLE_ENTITY and code == _UNSUPPORTED_MEDIA_TYPE:
        return UploadRefusedError(
            f"Remote uploads do not take files of type {mime_type!r}; pass another media_type= "
            f"or convert the file ({_message(error, _UNSUPPORTED_MEDIA_TYPE)})"
        )
    if status_code == httpx.codes.UNPROCESSABLE_ENTITY and code == _UPLOAD_CONTENT_INVALID:
        return UploadContentInvalidError(
            f"Upload {upload_id} content does not match its type {mime_type!r}; pass the right media_type= "
            f"or convert the file ({_message(error, _UPLOAD_CONTENT_INVALID)})"
        )
    return None


__all__ = ["upload_remote_file"]
