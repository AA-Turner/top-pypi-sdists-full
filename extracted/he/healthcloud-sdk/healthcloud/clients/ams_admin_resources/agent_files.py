"""Typed AMS agent-file (attachment) operations: three reads plus upload and delete.

Every route here is agent-scoped. The agent is resolved tenant-scoped **before**
the attachment on all five routes, so a 404 from any of them is ambiguous
between the agent and the file.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import AbstractContextManager
from typing import TYPE_CHECKING

from ...models.ams_admin import AgentFile, AgentFileIndexStatus
from .sessions import DEFAULT_ATTACHMENT_CONTENT_TYPE, _filename

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient


class AgentFilesResource:
    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self, agent_id: str) -> list[AgentFile]:
        """``GET /agents/{agent_id}/files`` — every file row for one agent.

        The route takes **no** query parameters (no limit, offset or filter), so
        none are sent: the answer is whatever the server keeps for the agent, in
        the server's order. An unknown agent, and another tenant's agent, both
        answer 404 before this list exists.
        """
        from ..ams_admin import _path_id

        if not isinstance(agent_id, str):
            raise ValueError("agent_id must be a string")
        value = self._client.get(f"/agents/{_path_id(agent_id, 'agent_id')}/files")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of agent-file objects")
        return [AgentFile.model_validate(item) for item in value]

    def index_status(self, agent_id: str, file_id: str) -> AgentFileIndexStatus | None:
        """``GET /agents/{agent_id}/files/{file_id}/index-status``.

        The route declares no response model and always answers a bare object, so
        a body-less 2xx cannot be read as "this file has no index status": the
        transport returns ``None`` for it and that is returned here as ``None``
        for the caller to refuse, never invented into an empty status. A 404
        means the file is unknown, belongs to another agent, or belongs to
        another tenant.
        """
        from ..ams_admin import _path_id

        if not isinstance(file_id, str):
            raise ValueError("file_id must be a string")
        value = self._client.get(
            f"/agents/{_path_id(agent_id, 'agent_id')}/files/{_path_id(file_id, 'file_id')}/index-status"
        )
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("expected an agent-file index-status object")
        return AgentFileIndexStatus.model_validate(value)

    def upload(
        self,
        agent_id: str,
        *,
        filename: str,
        content: bytes,
        created_by_user_id: str,
        content_type: str | None = None,
    ) -> AgentFile:
        """``POST /agents/{agent_id}/files`` — upload one file (multipart, 201).

        Two multipart parts, both required by the route: the file (``file``) and
        ``created_by_user_id`` as a **form field** (``data=``), not JSON. Only the
        bare ``filename`` is sent — directories are stripped here as well as by the
        server, because a caller that sends ``../../x.txt`` is asking for the wrong
        file — and then the server applies its own ``safe_filename`` rules (NFKC,
        directory-stripped, unsafe characters replaced, 255-char cap) and derives
        the content type from the extension, so the part's content type is metadata
        the server may ignore on this path.

        The server refuses an unsupported extension, a file over 5 MiB and an
        unsafe filename with 422, and resolves the agent tenant-scoped first, so an
        unknown or foreign agent is a 404 naming the agent, not the file.

        The answer is the inserted row, and ``index_status`` on it is an
        **insert-time snapshot**: the service writes the real status with raw SQL
        and never refreshes the returned object, so read
        :meth:`index_status` for the authoritative value. Sent once: there is no
        idempotency key and no dedupe, so a retry after an unclear answer creates a
        second attachment.
        """
        from ..ams_admin import _path_id

        if not isinstance(agent_id, str):
            raise ValueError("agent_id must be a string")
        if not isinstance(created_by_user_id, str) or not created_by_user_id.strip():
            raise ValueError("created_by_user_id must be a nonblank string")
        name = _filename(filename)
        if not isinstance(content, (bytes, bytearray, memoryview)):
            raise ValueError("content must be bytes")
        value = self._client.post(
            f"/agents/{_path_id(agent_id, 'agent_id')}/files",
            files={"file": (name, bytes(content), content_type or DEFAULT_ATTACHMENT_CONTENT_TYPE)},
            data={"created_by_user_id": created_by_user_id},
        )
        if not isinstance(value, dict):
            raise ValueError("expected an agent-file object")
        return AgentFile.model_validate(value)

    def delete(self, agent_id: str, file_id: str) -> None:
        """``DELETE /agents/{agent_id}/files/{file_id}`` — 204, no body.

        The route resolves the agent tenant-scoped first (404 ``AIAgent``) and then
        the attachment with ``get_for_agent`` (404 ``AIAgentAttachment``), so an
        unknown agent, an unknown file, another agent's file and another tenant's
        file are the same 404. Only a no-content answer is accepted: the transport
        answers ``None`` for any body-less response before it looks at the status,
        so none is invented here. Sent once: a transport timeout leaves the outcome
        unknown, and the audit-log write runs *after* the delete.
        """
        from ..ams_admin import _path_id

        if not isinstance(agent_id, str):
            raise ValueError("agent_id must be a string")
        if not isinstance(file_id, str):
            raise ValueError("file_id must be a string")
        value = self._client.delete(f"/agents/{_path_id(agent_id, 'agent_id')}/files/{_path_id(file_id, 'file_id')}")
        if value is not None:
            raise ValueError("expected no response content for a deleted agent file")

    def download(self, agent_id: str, file_id: str) -> bytes:
        """``GET /agents/{agent_id}/files/{file_id}/content`` — the exact bytes.

        The route answers ``Response(content=<bytes>, media_type=<the file's own
        content type>)``, never JSON, so this read uses the transport's bytes
        mode: the body is never decoded, parsed or re-encoded. A zero-byte answer
        is ``b""`` (a legitimately empty file), which is why the return is typed
        ``bytes`` and the empty body is never collapsed into ``None``. A 404
        means the file is unknown, belongs to another agent, or belongs to
        another tenant; an S3 fault surfaces as the server's 5xx.
        """
        from ..ams_admin import _path_id

        if not isinstance(file_id, str):
            raise ValueError("file_id must be a string")
        value = self._client.get(
            f"/agents/{_path_id(agent_id, 'agent_id')}/files/{_path_id(file_id, 'file_id')}/content",
            binary=True,
        )
        if not isinstance(value, bytes):
            # Defensive: the bytes mode always answers bytes, so anything else is a
            # local fault and must never be written to disk as if it were content.
            raise ValueError("expected the file content as raw bytes")
        return value

    def stream_download(self, agent_id: str, file_id: str) -> AbstractContextManager[Iterator[bytes]]:
        """Stream the file's exact bytes inside a ``with`` block.

        The response closes when the block exits, including early exits and
        exceptions. Empty files yield no chunks. ``download`` remains available
        for callers that need a buffered ``bytes`` result.
        """
        from ..ams_admin import _path_id

        if not isinstance(file_id, str):
            raise ValueError("file_id must be a string")
        return self._client.stream_bytes(
            "GET",
            f"/agents/{_path_id(agent_id, 'agent_id')}/files/{_path_id(file_id, 'file_id')}/content",
        )
