from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import Field, field_validator

from agent_server.api.v1.common import (
    BackendResponse,
    StrictModel,
    UsageResponse,
)
from agent_server.api.v1.session.schemas import ID_PATTERN
from agent_server.harnesses.attachments import MAX_IMAGES, image_kind
from model_proxy.protocols.input_content import remote_url


class PathAttachment(StrictModel):
    type: Literal["image"]
    path: str

    @field_validator("path")
    @classmethod
    def image_path(cls, value: str) -> str:
        image_kind(value)
        return value


class UrlAttachment(StrictModel):
    type: Literal["image"]
    url: str

    @field_validator("url")
    @classmethod
    def image_url(cls, value: str) -> str:
        return remote_url(value)


class SubmitTurnRequest(StrictModel):
    session_id: str = Field(pattern=ID_PATTERN)
    turn_id: Optional[str] = Field(default=None, pattern=ID_PATTERN)
    prompt: str
    attachments: list[PathAttachment | UrlAttachment] = Field(default_factory=list, max_length=MAX_IMAGES)
    metadata: dict[str, Any] = Field(default_factory=dict)
    mode: Literal["sync", "async"] = "async"

    @field_validator("prompt")
    @classmethod
    def nonempty_prompt(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("prompt must not be empty")
        return value


class TurnIdentityRequest(StrictModel):
    session_id: str = Field(pattern=ID_PATTERN)
    turn_id: str = Field(pattern=ID_PATTERN)


class SubmitTurnResponse(StrictModel):
    request_id: str
    session_id: str
    turn_id: str
    status: str
    idempotent_replay: bool


class GetTurnResponse(StrictModel):
    request_id: str
    session_id: str
    turn_id: str
    status: str
    outputs: Optional[list[dict[str, Any]]] = None
    usage: Optional[UsageResponse] = None
    backend: Optional[BackendResponse] = None
    error: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime


class AbortTurnResponse(StrictModel):
    request_id: str
    session_id: str
    turn_id: str
    status: str
