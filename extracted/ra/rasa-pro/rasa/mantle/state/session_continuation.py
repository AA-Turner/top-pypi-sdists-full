"""Decide whether the engine may continue the loaded tracker session."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.events import (
    FlowCancelled,
    FlowCompleted,
    FlowInterrupted,
    FlowResumed,
    FlowStarted,
    SessionStarted,
)
from rasa.shared.core.trackers import DialogueStateTracker
from rasa.shared.engine_version import MANTLE_ENGINE_VERSION

RefusalReason = Literal["engine_version", "flow_events", "unsupported_frames"]

_FLOW_EVENTS = (
    FlowStarted,
    FlowInterrupted,
    FlowResumed,
    FlowCompleted,
    FlowCancelled,
)


class SessionRefusal(BaseModel):
    """Why the loaded session must not be continued, plus the values to log."""

    model_config = ConfigDict(frozen=True)

    reason: RefusalReason
    engine_version: Optional[str] = None
    frame_types: list[str] = Field(default_factory=list)


def refusal_for_tracker(tracker: DialogueStateTracker) -> Optional[SessionRefusal]:
    """Return why this tracker must not be continued, or ``None`` to proceed.

    Looks only at the latest session. A session this engine started is
    continued. A session another engine started is refused. A session with no
    recorded engine is refused when it holds flow events or frames this
    engine does not push, and continued otherwise.
    """
    if not tracker.events:
        return None

    session_engine: Optional[str] = None
    saw_session = False
    saw_flow_event = False
    for event in reversed(tracker.events):
        if isinstance(event, SessionStarted):
            session_engine = event.engine_version
            saw_session = True
            break
        if isinstance(event, _FLOW_EVENTS):
            saw_flow_event = True

    if saw_session and session_engine == MANTLE_ENGINE_VERSION:
        return None
    frame_types = TrackerHandle(tracker).unsupported_frame_types()
    if saw_session and session_engine is not None:
        return SessionRefusal(
            reason="engine_version",
            engine_version=session_engine,
            frame_types=frame_types,
        )
    if saw_flow_event:
        return SessionRefusal(reason="flow_events", frame_types=frame_types)
    if frame_types:
        return SessionRefusal(reason="unsupported_frames", frame_types=frame_types)
    return None
