"""The calls by which a Session's worker tells the Agents API that its Runtime started a Turn on its own,
or that a child Session's run ended at its idle or lifetime limit.

The Agents API reads a Session's events after each command it sends, and stops reading a Session that
waits. A Turn no command started, such as one a background process end starts, would stay unread until
the next command. The worker sends this call after such a Turn starts, so its events show while it runs.
A child's run that ends on its own would stay unread too, and its parent would not learn of the end: its
worker sends the run-end call before the run completes.
"""

from uuid import UUID

from pydantic import BaseModel, ConfigDict

WAKE_SESSION_EVENTS_PROCEDURE = "wake_session_events"
WAKE_SESSION_EVENTS_AT_RUN_END_PROCEDURE = "wake_session_events_at_run_end"


class WakeSessionEventsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    """The Session the calling Workflow runs: a root or a child."""
    turn_id: str
    """The Turn the Runtime started, for the logs."""


class WakeSessionEventsAtRunEndRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    """The child Session the calling Workflow runs, whose run ends at its idle or lifetime limit."""


__all__ = [
    "WAKE_SESSION_EVENTS_AT_RUN_END_PROCEDURE",
    "WAKE_SESSION_EVENTS_PROCEDURE",
    "WakeSessionEventsAtRunEndRequest",
    "WakeSessionEventsRequest",
]
