"""The Session ids a Session's model calls carry, for deployed workers and local Sessions alike.

They go in a completion request's ``metadata`` so the Mistral API can attribute the call's tokens
to its Session. They also travel to a worker's completion activity in the Harness
``ObservationContext``, which is why every value is a short string. Kept outside ``app.worker`` so a
local Session can build them without importing the worker.
"""

from dataclasses import dataclass
from uuid import UUID

from mistralai.vibe.harness.runtime.observability import ObservationContext
from mistralai.vibe_agents import session_workflow as wire

__all__ = ["CompletionAttribution", "completion_attribution"]

# The gateway stores a request's metadata as `metadata.*` on its usage event; these are the keys its
# readers already join on.
_COMPLETION_METADATA_KEYS = ("session_id", "parent_session_id")


@dataclass(frozen=True, slots=True)
class CompletionAttribution:
    """Who a Session's model calls are made for, in both shapes the Harness Host accepts."""

    metadata: dict[str, str]
    observation_context: ObservationContext


def completion_attribution(
    *,
    session_id: str,
    principal: wire.Principal | None,
    parent_session_id: UUID | str | None = None,
    root_session_id: UUID | None = None,
    agent_id: UUID | None = None,
    application_id: UUID | None = None,
    correlation_id: str | None = None,
) -> CompletionAttribution:
    """`principal` is the attested caller; a Session that runs for no user, or a local one, has none."""
    attributes = {"session_id": session_id}
    if principal is not None:
        attributes.update(
            customer_id=str(principal.customer_id),
            organization_id=str(principal.organization_id),
            workspace_id=str(principal.workspace_id),
        )
    optional = {
        "parent_session_id": parent_session_id,
        "root_session_id": root_session_id,
        "user_id": principal.user_id if principal is not None else None,
        "agent_id": agent_id,
        "application_id": application_id,
        "correlation_id": wire.known_correlation_id(correlation_id),
    }
    attributes.update({key: str(value) for key, value in optional.items() if value is not None})
    return CompletionAttribution(
        metadata={key: attributes[key] for key in _COMPLETION_METADATA_KEYS if key in attributes},
        observation_context=ObservationContext(attributes=attributes),
    )
