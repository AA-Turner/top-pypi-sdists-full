"""Typed wire models for the Mistral Search Index REST API.

These mirror the OpenAPI response schemas. The transport returns these instead
of raw dicts, so callers get field-level type safety and autocomplete.
"""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class MistralSearchIndexStatus(StrEnum):
    PROVISIONING = "provisioning"
    READY = "ready"
    FAILED = "failed"
    DELETING = "deleting"


class MistralSearchIndexInfo(BaseModel):
    """Public lifecycle result: the index's identity and state after an operation."""

    id: str
    name: str
    status: MistralSearchIndexStatus
    status_message: str | None = None


class MistralSearchIndexResponse(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str
    name: str
    status: MistralSearchIndexStatus
    status_message: str | None = None
    schema_: dict[str, Any] = Field(default={}, alias="schema")
    config: dict[str, Any] = {}
    created_at: str | None = None
    modified_at: str | None = None


class DeleteMistralSearchIndexResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    status: MistralSearchIndexStatus


class DocumentFieldErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    location: list[str | int]
    type: str
    message: str


class AcceptedDocumentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str = "accepted"
    position: int
    document_id: str
    chunk_count: int


class RejectedDocumentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str = "rejected"
    position: int
    errors: list[DocumentFieldErrorResponse]


class IngestDocumentsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    accepted: int
    rejected: int
    results: list[AcceptedDocumentResponse | RejectedDocumentResponse]


class DeleteDocumentsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    deleted_document_ids: list[str]
    missing: list[str]


class SearchChunkResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    source_id: str
    locator: str
    start_offset: int | None = None
    end_offset: int | None = None
    chunk_type: str
    parent_ref: str | None = None
    content: str
    metadata: dict[str, Any] = {}


class SearchHitResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    chunk: SearchChunkResponse
    score: float
    distance: float | None = None
    index_name: str


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hits: list[SearchHitResponse]


class NavigationChunkResponse(BaseModel):
    """Wire chunk for navigation: same atom fields as search, no rank fields."""

    model_config = ConfigDict(extra="allow")

    id: str
    source_id: str
    locator: str
    start_offset: int | None = None
    end_offset: int | None = None
    chunk_type: str
    parent_ref: str | None = None
    content: str
    metadata: dict[str, Any] = {}


class NavigationResponse(BaseModel):
    """Unranked chunk list in reading order (ascending start_offset)."""

    model_config = ConfigDict(extra="forbid")

    chunks: list[NavigationChunkResponse]
