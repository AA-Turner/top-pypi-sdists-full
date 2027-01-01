"""Strict read models for the AMS agent-file (attachment) routes."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictInt, StrictStr, field_validator

__all__ = ["AgentFile", "AgentFileIndexStatus"]


class AgentFile(BaseModel):
    """One row of ``GET /agents/{agent_id}/files`` (the server's ``AIAgentAttachment``).

    Grounded in ``app/models/ai_agent_attachment.py`` at
    ``healthcloud-ams-services@cb94918``: the row is the queryable pointer to an
    object in Wasabi plus the metadata needed to render it without touching S3.

    ``storage_key`` (the opaque Wasabi object pointer) and ``content_hash`` (an
    opaque digest) are part of the served shape and are deliberately **not**
    modelled: they are infrastructure identifiers with no operator meaning, so
    the CLI cannot print them by accident. ``index_status`` is a plain ``TEXT``
    column with no database constraint (``migrations/015``), so it is never
    validated against a closed set — the reachable values this build writes are
    ``pending``, ``ready`` and ``failed``, but a future value must not fail the
    whole list.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    agent_id: StrictStr
    tenant_id: StrictStr
    created_by_user_id: StrictStr
    created_at: StrictStr
    updated_at: StrictStr
    filename: StrictStr
    content_type: StrictStr
    size_bytes: StrictInt
    index_status: StrictStr
    index_error: StrictStr | None = None
    indexed_at: StrictStr | None = None
    chunk_count: StrictInt

    @field_validator(
        "id",
        "agent_id",
        "tenant_id",
        "created_by_user_id",
        "created_at",
        "updated_at",
        "filename",
        "content_type",
        "index_status",
    )
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required agent-file fields must be nonblank strings")
        return value

    @field_validator("id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("agent-file ID must not be a dot segment")
        return value

    @field_validator("size_bytes", "chunk_count")
    @classmethod
    def _non_negative_counts(cls, value: int) -> int:
        if value < 0:
            raise ValueError("agent-file sizes and chunk counts must not be negative")
        return value


class AgentFileIndexStatus(BaseModel):
    """The bare ``dict`` answered by ``GET /agents/{agent_id}/files/{file_id}/index-status``.

    The route declares no ``response_model`` and returns exactly
    ``{attachment_id, agent_id, status, error, chunk_count, indexed_at}``. Note
    the key is ``attachment_id``, not ``id``. ``error`` is the server's own
    constant reason string (only ``.txt``/``.md`` are indexed; anything else
    records ``failed`` with a fixed message), so the CLI projects its presence,
    never its text.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    attachment_id: StrictStr
    agent_id: StrictStr
    status: StrictStr
    error: StrictStr | None = None
    chunk_count: StrictInt | None = None
    indexed_at: StrictStr | None = None

    @field_validator("attachment_id", "agent_id", "status")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required index-status fields must be nonblank strings")
        return value

    @field_validator("attachment_id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("agent-file ID must not be a dot segment")
        return value

    @field_validator("chunk_count")
    @classmethod
    def _non_negative_chunks(cls, value: int | None) -> int | None:
        if value is not None and value < 0:
            raise ValueError("an index-status chunk count must not be negative")
        return value
