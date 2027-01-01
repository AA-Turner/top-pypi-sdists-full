"""Typed request and response models for the Sendgrid connector."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

from ...models.base import ApiModel, JsonValue
from ..models import ConnectorListResponse, ConnectorResponse
from .vendor_models import SendGridSendResult as SendGridSendResultPayload

# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------


@dataclass
class SendgridSendEmailRequest(ApiModel):
    """Request model for POST /connectors/sendgrid/send-email.

    ``mode`` defaults to ``"sandbox"``; backend defaults to sandbox when omitted.
    """

    to: str = ""
    subject: str = ""
    from_email: str | None = None
    html_content: str | None = None
    text_content: str | None = None
    template_id: str | None = None
    dynamic_template_data: dict[str, JsonValue] | None = None
    cc: list[JsonValue] | None = None
    bcc: list[JsonValue] | None = None


@dataclass
class SendgridListTemplatesRequest(ApiModel):
    """Request model for POST /connectors/sendgrid/list-templates."""

    generations: str | None = None
    page_size: int | None = None
    page_token: str | None = None


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


@dataclass
class SendgridSendEmailResponse(ConnectorResponse):
    """Response envelope for POST /connectors/sendgrid/send-email."""

    payload_type: ClassVar[type[ApiModel]] = SendGridSendResultPayload
    data: SendGridSendResultPayload | None = None

    @classmethod
    def from_dict(cls, data: JsonValue) -> SendgridSendEmailResponse:
        return cls(data=data)


@dataclass
class SendgridListTemplatesResponse(ConnectorListResponse):
    """Response envelope for POST /connectors/sendgrid/list-templates."""

    items: list[JsonValue] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: JsonValue) -> SendgridListTemplatesResponse:
        if isinstance(data, list):
            return cls(items=data)
        if isinstance(data, dict):
            for key in ("templates", "result", "items", "data"):
                if key in data and isinstance(data[key], list):
                    return cls(items=data[key])
        return cls(items=[data] if data is not None else [])
