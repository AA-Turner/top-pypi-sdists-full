"""Materialize files uploaded to a deployed Session (``upload://agents/<id>``) into its sandbox.

The tool call reads upload metadata from the Agents API once, as the session user, so a missing,
unscanned or blocked file becomes a clear message for the model. The sandbox write then resolves the
bytes inside the same activity: the resolver GETs the controller content route, which checks again
that the Session may read the file before it sends a byte. Only the upload id enters the write
request, never bytes or credentials.

The sandbox copy is keyed on the upload alone, so a root agent and its subagents, which share one
sandbox, share one copy. What the resolver downloads with is not part of that key: the tool sets the
upload it read and the client it read it with (``copying_upload``) around the write, which runs in its
own task, and the resolver reads them from there. Every call, a cached one too, first reads the upload
as its own Session, so a Session reaches only the copies of uploads attached to its tree.
"""

import functools
import posixpath
from collections.abc import AsyncIterator, Callable, Iterator, Mapping
from contextlib import AbstractAsyncContextManager, asynccontextmanager, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import override
from uuid import UUID

import httpx
from pydantic import BaseModel, ConfigDict, JsonValue, ValidationError

from mistralai.vibe.harness.runtime.http import build_ssl_context
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.sandbox import (
    FileSource,
    ResolvedFile,
    ResolvedFiles,
    register_file_resolver,
)
from mistralai.vibe_agents.sdk.authoring.contracts import ToolCallbackContext
from mistralai.vibe_agents.sdk.resources.handler import RETRY_LATER, ResourceHandler
from mistralai.vibe_agents.sdk.resources.models import (
    MountMode,
    Mountpoint,
    ResourceError,
    ResourceMaterializeResult,
)
from mistralai.vibe_agents.sdk.sandbox.file_names import sandbox_file_name
from mistralai.vibe_agents.sessions_client import SessionsAPIError, SessionsClient
from mistralai.vibe_agents.sessions_client.api_models import ReadUploadResponse
from mistralai.vibe_agents.uploads import MAX_UPLOAD_BYTES, is_upload_uri, parse_upload_uri
from mistralai.workflows.core.auth import get_token_provider
from mistralai.workflows.core.config.config import config as workflow_config
from mistralai.workflows.exceptions import WorkflowError
from mistralai.workflows.hooks.executor_credentials_hook import AsyncExecutorCredentialsHook
from mistralai.workflows.worker_client.errors import SDKError

logger = get_logger(__name__)

UPLOADS_ROOT = "/session-uploads"
"""The sandbox namespace uploads are written under, ``<root>/<upload_id>/<name>``; drivers may relocate it."""
UPLOAD_FILE_RESOLVER = "agents-sdk-uploads"

# The Agents API answers metadata reads quickly. The content GET has its own, longer read timeout in
# SessionsClient, which applies to each read, not to the whole file.
_AGENTS_API_TIMEOUT = httpx.Timeout(60.0)

_UNREACHABLE = "This agent cannot reach the uploaded files of its session."
_ERROR_MESSAGES: Mapping[str, str] = {
    "upload_not_found": (
        "No file sent in a message of this session has this URI. Use the URI from the message as it is; "
        "a file the user uploaded must be sent in a message of this session first."
    ),
    "upload_not_uploaded": (
        "This upload was never completed, so there is no file to copy. Ask the user to upload it again."
    ),
    "upload_scan_pending": f"The file is still being checked, so it cannot be copied yet. {RETRY_LATER}",
    "upload_blocked": "This file was blocked by a content check and cannot be used.",
    "upload_scan_failed": "This file could not be checked, so it cannot be used. Ask the user to upload it again.",
    # The upload may be fine: the Agents API does not know this Session for the user it acts for.
    "session_not_found": "The file service does not know this session, so it cannot read its files. Tell the user.",
}

type SessionsClientFactory = Callable[[], AbstractAsyncContextManager[SessionsClient]]
"""Opens the client one ``materialize_resource`` call reads and downloads its upload with."""


class UploadResourceHandler(ResourceHandler):
    """Copy ``upload://agents/<id>`` files, read-only, under ``/session-uploads/<id>/<name>``."""

    name = "upload"
    resource = "a file the user uploaded to this session"
    example_uri = "upload://agents/<id>"
    item = "file"

    def __init__(self, sessions: SessionsClientFactory | None = None) -> None:
        self._sessions = sessions

    @override
    def register_file_resolver(self) -> None:
        register_upload_file_resolver()

    @override
    def match(self, uri: str) -> bool:
        return is_upload_uri(uri)

    @override
    async def materialize_resource(self, uri: str, ctx: ToolCallbackContext) -> ResourceMaterializeResult:
        upload_id = _upload_id(uri)
        session_id = _session_id(ctx)
        sandbox = self._sandbox(ctx)
        # One client per call: one credential exchange for the read and, on a cache miss, the download.
        async with _open_sessions(self._sessions) as sessions:
            upload = await read_session_upload(sessions, session_id, upload_id)
            with copying_upload(upload):
                copy = await self._copy(
                    sandbox, upload_file_source(upload_id), root=UPLOADS_ROOT, cache_key=str(upload_id)
                )
        return ResourceMaterializeResult(
            uri=uri,
            path=posixpath.join(copy.root, sandbox_file_name(upload.metadata.name)),
            mountpoint=Mountpoint(mode=MountMode.READ_ONLY),
        )


@dataclass(frozen=True, slots=True)
class AuthorizedUpload:
    """An upload a Session may read, as the Agents API described it, and the client that read it."""

    session_id: UUID
    metadata: ReadUploadResponse
    sessions: SessionsClient


@asynccontextmanager
async def executor_sessions_client(
    base_url: str,
    credentials: AsyncExecutorCredentialsHook,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> AsyncIterator[SessionsClient]:
    """A ``SessionsClient`` for the Agents API at ``base_url`` that calls it as the session user.

    ``credentials`` exchanges the execution token for the user's short-lived credential through
    Workflows, and sets it on each request after the client's own headers: the client has no API key,
    so that credential is the only one sent. Redirects are never followed, so it reaches only
    ``base_url``; storage URLs never reach the worker.
    """

    async with httpx.AsyncClient(
        transport=transport,
        verify=build_ssl_context() if transport is None else True,
        timeout=_AGENTS_API_TIMEOUT,
        event_hooks={"request": [credentials]},
        follow_redirects=False,
    ) as http_client:
        yield SessionsClient(base_url=base_url, http_client=http_client)


def worker_sessions_client() -> AbstractAsyncContextManager[SessionsClient]:
    """This worker's ``executor_sessions_client``, with Workflows verifying the worker's deployment.

    Raises when the worker has no Agents API URL or credential.
    """

    from mistralai.vibe_agents.sdk.app.worker import control_plane  # noqa: PLC0415

    return executor_sessions_client(control_plane.worker_agents_api_url(), _executor_credentials())


@functools.cache
def _executor_credentials() -> AsyncExecutorCredentialsHook:
    """The worker's one exchange of execution tokens for user credentials, shared by every call.

    The hook opens its own client to Workflows and has no close, so one per call would leak that client.
    Sharing it is safe: it caches each user credential under the execution token of the activity's
    context, so a call only ever sends the credential of its own execution.
    """

    return AsyncExecutorCredentialsHook(workflow_config.worker.server_url, token_provider=get_token_provider())


async def read_session_upload(sessions: SessionsClient, session_id: UUID, upload_id: UUID) -> AuthorizedUpload:
    """Read the metadata of an upload as ``session_id``; raise ``ResourceError`` for the model.

    Logs only status codes and error types: an error's text can carry a URL or the server's detail.
    """

    try:
        metadata = await sessions.read_upload(session_id=session_id, upload_id=upload_id)
    except SessionsAPIError as error:
        status = error.response.status_code
        code = _error_code(error.detail)
        logger.warning("Upload read refused", upload_id=str(upload_id), status=status, code=code)
        raise ResourceError(_refusal_message(status, code)) from None
    except (httpx.HTTPError, WorkflowError, SDKError) as error:
        logger.warning("Upload read failed", upload_id=str(upload_id), reason=type(error).__name__)
        # Workflows refused the credential exchange, or this execution acts for no user: retrying cannot help.
        if isinstance(error, WorkflowError) and error.non_retryable:
            raise ResourceError(_UNREACHABLE) from None
        raise ResourceError(f"The file service is unavailable. {RETRY_LATER}") from None
    except (ValueError, ValidationError):
        metadata = None
    if metadata is None or metadata.upload_id != upload_id:
        logger.warning("Upload read returned an unreadable answer", upload_id=str(upload_id))
        raise ResourceError(f"The file service gave an unexpected answer. {RETRY_LATER}")
    return AuthorizedUpload(session_id=session_id, metadata=metadata, sessions=sessions)


async def download_session_upload(upload: AuthorizedUpload) -> bytearray:
    """Download an authorized upload through the controller; reject an incorrect byte count.

    The bytes land in one buffer of the announced size, which the sandbox write takes as it is:
    a worker holds one copy of the file, not the chunks and their join. The write still holds the
    whole file; streaming it into the sandbox is a follow-up.
    """

    size = upload.metadata.size_bytes
    # The upload API refuses larger files; a larger download is not the file it announced.
    if size > MAX_UPLOAD_BYTES:
        raise ValueError("the uploaded file is larger than an upload may be")
    content = bytearray(size)
    received = 0
    # Errors name the status or type only, as an httpx error's text would carry a URL.
    try:
        async with upload.sessions.download_upload(
            session_id=upload.session_id, upload_id=upload.metadata.upload_id
        ) as chunks:
            async for chunk in chunks:
                end = received + len(chunk)
                if end > size:
                    raise ValueError("the uploaded file is larger than announced")
                content[received:end] = chunk
                received = end
    except SessionsAPIError as error:
        raise ValueError(f"the upload download failed with HTTP {error.response.status_code}") from None
    except (httpx.HTTPError, WorkflowError, SDKError) as error:
        raise ValueError(f"the upload download failed: {type(error).__name__}") from None
    if received != size:
        raise ValueError("the uploaded file is smaller than announced")
    return content


class UploadFileResolver:
    """Resolve one upload's bytes inside the sandbox write activity.

    The references name the upload; ``copying_upload`` around the write holds its metadata, already
    read as the calling Session, and the client to download it with. The controller checks again
    that the Session may read the file before it sends the content.
    """

    async def __call__(self, refs: JsonValue) -> ResolvedFiles:
        reference = _UploadReference.model_validate(refs)
        upload = _copying.get()
        if upload is None:
            raise ResourceError("An upload is copied only by materialize_resource, which names its session.")
        if upload.metadata.upload_id != reference.upload_id:
            raise ResourceError("This upload is not the one materialize_resource read.")
        content = await download_session_upload(upload)
        return ResolvedFiles(
            # The buffer as downloaded, not a copy: nothing changes it once the download returns.
            files=(ResolvedFile(path=sandbox_file_name(upload.metadata.name), content=content, read_only=True),)
        )


class _UploadReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    upload_id: UUID


# The upload a sandbox write copies. Not in the write's references, which key the sandbox copy: every
# Session of a tree shares the sandbox, and so the copy.
_copying: ContextVar[AuthorizedUpload | None] = ContextVar("agents_sdk_upload_copying", default=None)


@contextmanager
def copying_upload(upload: AuthorizedUpload) -> Iterator[None]:
    """Resolve ``upload``'s file source with its client in this context and the tasks it starts."""

    token = _copying.set(upload)
    try:
        yield
    finally:
        _copying.reset(token)


_upload_file_resolver = UploadFileResolver()


def register_upload_file_resolver() -> None:
    """Let every sandbox driver in this worker resolve uploads; registering again does nothing."""

    register_file_resolver(UPLOAD_FILE_RESOLVER, _upload_file_resolver)


def upload_file_source(upload_id: UUID) -> FileSource:
    """The write references of one upload: its id only, so every Session of a sandbox shares the copy."""

    return FileSource(resolver=UPLOAD_FILE_RESOLVER, refs=_UploadReference(upload_id=upload_id).model_dump(mode="json"))


def _open_sessions(factory: SessionsClientFactory | None) -> AbstractAsyncContextManager[SessionsClient]:
    try:
        return factory() if factory is not None else worker_sessions_client()
    except Exception as error:
        # A worker without its Agents API URL or credential: a deployment problem the model cannot fix,
        # and whose text may name configuration.
        logger.warning("Upload reads are not configured on this worker", reason=type(error).__name__)
        raise ResourceError(_UNREACHABLE) from None


def _upload_id(uri: str) -> UUID:
    try:
        upload_id = parse_upload_uri(uri)
    except ValueError:
        upload_id = None
    if upload_id is None:
        raise ResourceError(
            f"{uri!r} is not an upload URI. Use the URI from the message, such as upload://agents/<id>."
        )
    return upload_id


def _session_id(ctx: ToolCallbackContext) -> UUID:
    try:
        return UUID(ctx.session.id)
    except ValueError:
        # A local run has no upload API: its Session ids are not the deployed ones.
        raise ResourceError("Uploaded files can be copied only in a deployed session.") from None


def _error_code(detail: object) -> str | None:
    code = detail.get("code") if isinstance(detail, dict) else None
    return code if isinstance(code, str) else None


def _refusal_message(status: int, code: str | None) -> str:
    if code is not None and code in _ERROR_MESSAGES:
        return _ERROR_MESSAGES[code]
    if status == 404:
        return _ERROR_MESSAGES["upload_not_found"]
    if status in (401, 403):
        return "This agent is not allowed to read the uploaded files of its session."
    if status >= 500:
        return f"The file service is unavailable. {RETRY_LATER}"
    return f"The file service refused to read this upload ({code or status})."


__all__ = [
    "UPLOADS_ROOT",
    "UPLOAD_FILE_RESOLVER",
    "AuthorizedUpload",
    "SessionsClientFactory",
    "UploadFileResolver",
    "UploadResourceHandler",
    "copying_upload",
    "download_session_upload",
    "executor_sessions_client",
    "read_session_upload",
    "register_upload_file_resolver",
    "upload_file_source",
    "worker_sessions_client",
]
