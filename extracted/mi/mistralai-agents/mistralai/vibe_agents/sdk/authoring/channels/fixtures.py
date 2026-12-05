"""Mock events for tests: one webhook event, as the control plane reads it from Triggers' delivery.

Experimental: ``mistralai.agents.experimental.channels.fixtures`` is the public name.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from mistralai.vibe_agents.channel_routing import filterable_body
from mistralai.vibe_agents.session_workflow.commands import JsonObject, JsonValue
from mistralai.vibe_agents.session_workflow.inbound import InboundDedupKey, InboundEventType

from .inbound import Webhook

# The provider and event type Triggers gives a custom webhook with no event type pattern.
_CUSTOM = "custom"
# The default dedup key's prefix: a new key on each call, so each mock event is a new event.
_TEST_DEDUP_KEY_PREFIX = "test:"


class WebhookEvent(BaseModel):
    """One webhook event, as the control plane reads it from Triggers' delivery, before any inbound matched it.

    The fixtures build it: ``channels.fixtures.webhook(...)`` for a custom inbound, and the Slack and GitHub
    fixtures for theirs. A test then delivers it to the agent's inbounds in-process.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    webhook_id: UUID | None = None
    """The webhook the event arrived on, or None for any webhook: the event then reaches every inbound whose
    ``match`` selects it, whichever webhook it subscribes to. When those inbounds are on more than one webhook,
    the testing hub refuses the event: give it its webhook."""
    provider: str = Field(default=_CUSTOM, min_length=1)
    """The webhook's provider, as Triggers names it: ``"slack"``, ``"github"`` or ``"custom"``. Some events
    reach a trigger only when it opts in to them, depending on the provider, such as Slack's slash commands."""
    event_type: InboundEventType | None = None
    """Triggers' event type, which ``match`` reads as ``event_type``: a kind from the provider contracts, such
    as Slack's ``app_mentioned`` or GitHub's ``pull_request``, or ``"custom"`` for a custom webhook."""
    dedup_key: InboundDedupKey
    """The provider event's dedup key: two deliveries with the same key are one event delivered twice, which
    each inbound handles once."""
    body: JsonObject
    """The provider's payload as the handler, ``match`` and the session key get it: decoded as Triggers decodes it
    (from JSON, or from the form Slack posts for its slash commands, view submissions and block actions), with
    ``event_type`` added at its top level when it has none, as Triggers does."""

    @model_validator(mode="before")
    @classmethod
    def _add_the_event_type_to_the_body(cls, data: Any) -> Any:  # noqa: ANN401 - pydantic's raw input
        if not isinstance(data, Mapping):
            return data
        body, event_type = data.get("body"), data.get("event_type")
        if not isinstance(body, Mapping) or not isinstance(event_type, str):
            return data
        # The same object the testing hub's match and key read, so the handler sees what they saw.
        return {**data, "body": filterable_body(body, event_type)}


def webhook(
    *,
    body: Mapping[str, JsonValue],
    webhook: Webhook | UUID | str | None,
    provider: str = _CUSTOM,
    event_type: str | None = _CUSTOM,
    dedup_key: str | None = None,
) -> WebhookEvent:
    """A mock event for a custom inbound: any payload, on the webhook the inbound subscribes to.

    ```python
    event = channels.fixtures.webhook(
        webhook=channels.Webhook(id=MATTERMOST_WEBHOOK_ID),
        event_type="posted",
        body={"post": {"id": "p1", "message": "hello"}},
    )
    ```

    Args:
        body: The provider's payload, as JSON values. The event gets ``event_type`` added at its top level
            when it has none, as Triggers does.
        webhook: The webhook the event arrives on, or its ID: it reaches only the inbounds of that webhook, as
            when served. None for any webhook: it reaches every inbound whose ``match`` selects it.
        provider: The webhook's provider, as Triggers names it: ``"custom"`` by default.
        event_type: Triggers' event type for the event. ``"custom"`` by default, as Triggers names the
            events of a custom webhook with no event type pattern.
        dedup_key: The provider event's dedup key. A new one on each call by default: pass the same key twice
            to deliver one event twice.
    """
    webhook_id = webhook.id if isinstance(webhook, Webhook) else webhook
    return WebhookEvent.model_validate(
        {
            "webhook_id": webhook_id,
            "provider": provider,
            "event_type": event_type,
            "dedup_key": dedup_key if dedup_key is not None else f"{_TEST_DEDUP_KEY_PREFIX}{uuid4()}",
            "body": body,
        }
    )


__all__ = ["WebhookEvent", "webhook"]
