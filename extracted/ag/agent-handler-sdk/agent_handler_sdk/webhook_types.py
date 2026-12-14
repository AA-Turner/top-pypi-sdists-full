"""Strongly-typed webhook input/output types for connector webhooks."""

from datetime import datetime
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from .auth import AuthContext


class RegistrationStatus(str, Enum):
    """Status of webhook subscription registration with external system."""

    # Webhook is registered but awaiting automatic confirmation from the external service.
    # Use when the external service will send a verification/handshake request to confirm
    # (e.g., Google Calendar which sends a "sync" notification after watch creation).
    AWAITING_CONFIRMATION_AUTO = "AWAITING_CONFIRMATION_AUTO"

    # Webhook is immediately active and ready to receive events.
    # Use when the external service confirms the webhook during registration
    # (e.g., GitHub, GitLab where webhooks are active immediately after API call).
    ACTIVE = "ACTIVE"

    # Webhook subscription has been disabled by the user.
    # This is typically set by the backend when a user disables webhooks, not by connectors.
    DISABLED = "DISABLED"

    # Webhook requires manual configuration by the user in the external service's UI.
    # Use when the external service doesn't support programmatic webhook creation
    # (e.g., Slack where the user must configure Event Subscriptions manually).
    AWAITING_CONFIRMATION_MANUAL = "AWAITING_CONFIRMATION_MANUAL"


class RegisterWebhooksInput(BaseModel):
    """Input for register_webhooks function.

    Connector-specific fields (e.g., signing_secret, channel_id, ttl, selected_event_types)
    are passed as extra fields and accessible via model_extra:
        context.model_extra.get("signing_secret")
        context.model_extra.get("channel_id")
    """

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    callback_url: str = Field(..., description="Webhook endpoint URL to register")
    verification_key: str = Field(..., description="Secret for signature verification")
    auth_context: AuthContext = Field(..., description="Auth context for API calls")


class RegisterWebhooksOutput(BaseModel):
    """Output from register_webhooks function.

    For errors, connectors should raise an exception rather than returning an error status.
    """

    model_config = ConfigDict(extra="allow")

    status: RegistrationStatus = Field(..., description="Registration result status")
    verification_key: Optional[str] = Field(None, description="Override verification key")
    source_metadata: Optional[dict[str, Any]] = Field(None, description="Connector-specific metadata for teardown")
    subscription_expires_at: Optional[datetime] = Field(None, description="When subscription expires")


class VerifyWebhooksInput(BaseModel):
    """Input for verify_webhooks function."""

    model_config = ConfigDict(extra="allow")

    payload: dict[str, Any] = Field(..., description="Parsed JSON request body")
    headers: dict[str, str] = Field(..., description="HTTP request headers")
    verification_key: str = Field(..., description="Secret for signature verification")
    raw_body: str = Field(..., description="Raw request body for signature verification")
    app_credentials: Optional[dict[str, str]] = Field(
        None,
        description="OAuth app credentials (e.g. client_id, client_secret) when the connector is OAuth-registered",
        repr=False,
    )
    source_metadata: Optional[dict[str, Any]] = Field(
        None, description="Connector-specific metadata returned by register_webhooks for this subscription"
    )


class VerifyWebhooksOutput(BaseModel):
    """Output from verify_webhooks function.

    Connector-specific response fields (e.g., Slack's "challenge") are allowed
    via extra="allow" configuration.
    """

    model_config = ConfigDict(extra="allow")

    valid: bool = Field(..., description="Whether signature verification passed")
    error: Optional[str] = Field(None, description="Error message if validation failed")
    confirmed: Optional[bool] = Field(None, description="True if webhook handshake confirmed")


class TransformWebhooksInput(BaseModel):
    """Input for transform_webhooks function."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    auth_context: AuthContext = Field(..., description="Auth context for API calls")
    method: str = Field(..., description="HTTP method")
    url: str = Field(..., description="Request URL")
    headers: dict[str, str] = Field(..., description="HTTP headers")
    body: dict[str, Any] = Field(..., description="Request body")
    cursor: Optional[str] = Field(
        None, description="Where the last successful transform for this subscription left off; None when there is none"
    )


class WebhookEvent(BaseModel):
    """One event a transform returns; the backend filters, dedupes and delivers each separately."""

    # Validation errors would otherwise quote the event's content, which is customer data.
    model_config = ConfigDict(extra="allow", hide_input_in_errors=True)

    event_type: str = Field(..., description="The event's type, one of the connector's declared event types")
    input: dict[str, Any] = Field(
        ..., description="The notification this event came from; input filters and dedup read it"
    )
    output: dict[str, Any] = Field(..., description="One record; output filters and dedup read it")
    data: Optional[Any] = Field(
        None, description="What the customer receives as the webhook's data; None delivers output"
    )


class TransformWebhooksOutput(BaseModel):
    """Output from transform_webhooks function."""

    # Validation errors would otherwise quote the payload or events, which are customer data.
    # A numeric cursor (Gmail's historyId) is stored as a string instead of failing the transform.
    model_config = ConfigDict(extra="allow", hide_input_in_errors=True, coerce_numbers_to_str=True)

    valid: bool = Field(..., description="Whether transformation succeeded")
    data: Optional[Any] = Field(None, description="Transformed payload")
    error: Optional[str] = Field(None, description="Error message if transformation failed")
    events: Optional[list[WebhookEvent]] = Field(
        None, description="Events to deliver one by one; None means deliver data as one webhook"
    )
    cursor: Optional[str] = Field(
        None,
        description="Where this call left off. Leave unset to keep the saved cursor; set None to clear it",
    )


class TeardownWebhooksInput(BaseModel):
    """Input for teardown_webhooks function."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    listener_token: str = Field(..., description="Webhook listener token")
    verification_key: str = Field(..., description="Verification key")
    source_metadata: dict[str, Any] = Field(..., description="Metadata from registration for cleanup")
    auth_context: AuthContext = Field(..., description="Auth context for API calls")


class RefreshWebhooksInput(BaseModel):
    """Input for refresh_webhooks function."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    source_metadata: Optional[dict[str, Any]] = Field(None, description="Metadata from registration for refresh")
    auth_context: AuthContext = Field(..., description="Auth context for API calls")


class TeardownWebhooksOutput(BaseModel):
    """Output from teardown_webhooks function."""

    model_config = ConfigDict(extra="allow")

    status: Literal["success", "error"] = Field(..., description="Teardown result")
    error: Optional[str] = Field(None, description="Error message if teardown failed")
