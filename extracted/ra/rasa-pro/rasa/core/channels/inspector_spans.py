"""Tracker payloads and the engine span feed shared by the Inspector channels.

Both the Socket.IO Inspector channel (:mod:`rasa.core.channels.inspector`)
and the development inspector proxy
(:mod:`rasa.core.channels.development_inspector`) send the same tracker
payloads and stream engine spans the same way; this module holds that shared
code so neither channel imports the other.
"""

from __future__ import annotations

import asyncio
import copy
import os
from typing import TYPE_CHECKING, Any, Dict, List, Optional

import structlog

from rasa.shared.core.trackers import EventVerbosity
from rasa.tracing.genai import inspector_stream
from rasa.tracing.genai.inspector_stream import SpanSink
from rasa.tracing.genai.span_store import (
    SPAN_HISTORY_ENV_VAR,
    SpanHistory,
    SpanHistoryMode,
    shared_in_memory_span_history_store,
    span_history_mode_from_env,
    span_history_store_from_config,
)

if TYPE_CHECKING:
    from rasa.core.processor import MessageProcessor
    from rasa.shared.core.trackers import DialogueStateTracker

structlogger = structlog.get_logger()

SPANS_KEY = "spans"
"""Key of the span history list added to tracker payloads that replay it."""


def tracker_state(
    tracker: "DialogueStateTracker",
    processor: Optional["MessageProcessor"] = None,
) -> Dict[str, Any]:
    """Tracker state dict for Inspector clients.

    Mantle engines serialize ``events`` as ProtoJSON, the same shape as tracker
    persistence; the ProtoJSON envelope carries each event's ``event_id`` and
    ``sequence``, which is how the Inspector joins streamed engine spans
    (``rasa.event.ids``) to the events they produced. Classic engines keep
    flat ``as_dict()`` events; they emit no engine spans, so they need no
    identity. An event that lost its identity is shown with those fields
    ``None``. Engine state (active skill, block statuses, conditions,
    tool gates) travels on the ``advance_steps`` spans, not in this payload.
    """
    state = tracker.current_state(EventVerbosity.AFTER_RESTART)
    if _inspector_uses_proto_json(processor):
        from rasa.events.v1.broker_event_mapper import (
            event_to_dict_allowing_missing_identity,
        )

        rasa_environment = os.environ.get("RASA_ENVIRONMENT")
        bodies: List[Dict[str, Any]] = []
        for event in tracker.events_after_latest_restart():
            body = event_to_dict_allowing_missing_identity(
                event, tracker.sender_id, tracker.user_id, rasa_environment
            )
            if body is not None:
                bodies.append(body)
        state["events"] = bodies
    return state


def _inspector_uses_proto_json(
    processor: Optional["MessageProcessor"],
) -> bool:
    """Return whether this inspector dump should emit Mantle ProtoJSON events."""
    from rasa.shared.engine_version import MANTLE_ENGINE_VERSION

    if processor is None:
        return False
    engine_version = getattr(processor, "engine_version", None)
    return isinstance(engine_version, str) and engine_version == MANTLE_ENGINE_VERSION


def tracker_as_dump(
    tracker: "DialogueStateTracker",
    processor: Optional["MessageProcessor"] = None,
) -> Dict[str, Any]:
    """Create a dump of the latest conversation session's tracker state."""
    from rasa.shared.core.trackers import get_latest_replay_safe_session_tracker

    # Mantle sessions are bounded by SessionStarted; classic engines by
    # action_session_start (same split the deprecated multi-session helper used).
    uses_mantle_session = _inspector_uses_proto_json(processor)
    last_tracker = get_latest_replay_safe_session_tracker(
        tracker,
        start_session_after_expiry=not uses_mantle_session,
        session_started_is_boundary=uses_mantle_session,
    )
    return tracker_state(last_tracker, processor)


def span_history_store_for(
    span_history_dir: Optional[str] = None,
    max_age_days: Optional[float] = None,
    *,
    inspect_mode: bool = False,
) -> Optional[SpanHistory]:
    """Build a channel's span history store, ``None`` when history is off.

    ``RASA_INSPECTOR_SPAN_HISTORY`` alone decides whether and where history
    is kept: ``off``, ``disk`` or ``memory``. Unset, history is on disk under
    ``rasa inspect`` and off otherwise. Studio's model service sets
    ``memory`` for the agents it starts. The channel settings only configure
    the disk store.

    Args:
        span_history_dir: Directory of the disk store; ``None`` selects the
            default ``.rasa/inspector/spans``.
        max_age_days: Age in days after which history files are pruned;
            ``None`` selects the default.
        inspect_mode: Whether the server runs under ``rasa inspect``.

    Raises:
        ValueError: If the environment variable holds an unknown value, or
            *span_history_dir* is not a non-empty string.
    """
    _validate_span_history_dir(span_history_dir)
    mode = span_history_mode_from_env()
    if mode is not None and mode is not SpanHistoryMode.DISK:
        _warn_if_disk_settings_ignored(mode, span_history_dir, max_age_days)
    if mode is None:
        mode = SpanHistoryMode.DISK if inspect_mode else SpanHistoryMode.OFF
    if mode is SpanHistoryMode.OFF:
        return None
    if mode is SpanHistoryMode.MEMORY:
        return shared_in_memory_span_history_store()
    return span_history_store_from_config(span_history_dir, max_age_days)


def _validate_span_history_dir(span_history_dir: Optional[str]) -> None:
    """Reject a ``span_history_dir`` that is not a usable directory string.

    Checked in every mode, so a broken setting fails at start rather than when
    history first moves to disk.
    """
    if span_history_dir is None:
        return
    if not isinstance(span_history_dir, str):
        raise ValueError(
            "span_history_dir must be a directory. Span history is turned on "
            f"or off with {SPAN_HISTORY_ENV_VAR} ('off', 'disk' or 'memory')."
        )
    if not span_history_dir.strip():
        raise ValueError(
            "The span history directory must not be empty. Set a directory, "
            f"or {SPAN_HISTORY_ENV_VAR}=off to turn span history off."
        )


def _warn_if_disk_settings_ignored(
    mode: SpanHistoryMode,
    span_history_dir: Optional[str],
    max_age_days: Optional[float],
) -> None:
    """Warn when the channel configures a disk store the environment overrides."""
    if span_history_dir is None and max_age_days is None:
        return
    structlogger.warning(
        "inspector.span_history.disk_settings_ignored",
        env_var=SPAN_HISTORY_ENV_VAR,
        mode=mode.value,
        event_info=(
            "span_history_dir and span_history_max_age_days only apply when "
            "span history is kept on disk."
        ),
    )


async def read_span_history(
    store: Optional[SpanHistory], conversation_id: str
) -> List[Dict[str, Any]]:
    """Read a conversation's kept ``span_ended`` messages off the loop.

    The read runs on the default executor so a large history file does not
    block the event loop.

    Returns:
        The messages in the order the spans ended; empty when *store* is
        ``None`` or the conversation has no history.
    """
    if store is None:
        return []
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, store.read, conversation_id)


async def read_active_span_history(conversation_id: str) -> List[Dict[str, Any]]:
    """Read a conversation's span history from every running Inspector channel.

    For callers without a channel reference (the REST tracker endpoint).
    Channels can share one store (one directory, or the process's in-memory
    store), so messages are de-duplicated by ``span_id``.

    Returns:
        The messages in the order the spans ended, empty when no channel keeps
        span history.
    """
    messages: List[Dict[str, Any]] = []
    seen_span_ids = set()
    for store in inspector_stream.active_span_history_stores():
        for message in await read_span_history(store, conversation_id):
            span_id = message.get("span_id")
            if span_id in seen_span_ids:
                continue
            seen_span_ids.add(span_id)
            messages.append(message)
    return messages


class InspectorSpanFeed:
    """One channel's subscription to the engine span stream and its history.

    Streams every engine span lifecycle message to *sink* and keeps ended
    spans in its history store for replay (see :func:`span_history_store_for`
    for when history is on). Both Inspector channels own one.
    """

    def __init__(
        self,
        sink: SpanSink,
        span_history_dir: Optional[str] = None,
        span_history_max_age_days: Optional[float] = None,
        *,
        inspect_mode: bool = False,
    ) -> None:
        """Create a stopped feed.

        Args:
            sink: Coroutine function called with ``(conversation_id, message)``.
            span_history_dir: The channel's ``span_history_dir`` setting.
            span_history_max_age_days: The channel's
                ``span_history_max_age_days`` setting.
            inspect_mode: Whether the server runs under ``rasa inspect``.
        """
        self._sink = sink
        self._span_history_dir = span_history_dir
        self._span_history_max_age_days = span_history_max_age_days
        self.history_store = span_history_store_for(
            span_history_dir, span_history_max_age_days, inspect_mode=inspect_mode
        )
        self._subscription: Optional[inspector_stream.SpanSubscription] = None
        self._stopped_subscription: Optional[inspector_stream.SpanSubscription] = None

    def enable_inspect_mode(self) -> None:
        """Apply the inspect-mode default: history on disk unless the env says else.

        Called when the development inspector wraps the channel, which only
        happens under ``rasa inspect``. Must run before :meth:`start`.
        """
        if self.history_store is None and span_history_mode_from_env() is None:
            self.history_store = span_history_store_for(
                self._span_history_dir,
                self._span_history_max_age_days,
                inspect_mode=True,
            )

    def with_sink(self, sink: SpanSink) -> "InspectorSpanFeed":
        """Return a stopped feed for *sink* that shares this feed's history store.

        Lets the development inspector stream to its own clients while keeping
        history in the same store as the channel it wraps. Call it after
        :meth:`enable_inspect_mode`.
        """
        feed = copy.copy(self)
        feed._sink = sink
        feed._subscription = None
        feed._stopped_subscription = None
        return feed

    @property
    def is_started(self) -> bool:
        """Whether the feed is subscribed to the span stream."""
        return self._subscription is not None

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        """Subscribe to the span stream; a second call is a no-op.

        Args:
            loop: The server event loop sink deliveries and history writes
                run on.
        """
        if self._subscription is not None:
            return
        self._subscription = inspector_stream.subscribe(
            self._sink, loop, self.history_store
        )

    def stop(self) -> None:
        """Unsubscribe; history already queued is still written.

        Await :meth:`drain` afterwards where the loop is about to go away
        (server stop) so the queued history reaches the disk first.
        """
        if self._subscription is not None:
            self._subscription.unsubscribe()
            self._stopped_subscription = self._subscription
            self._subscription = None

    async def drain(self) -> None:
        """Wait, bounded, for the history writer this feed stopped to finish."""
        stopped, self._stopped_subscription = self._stopped_subscription, None
        if stopped is not None:
            await stopped.wait_history_closed()

    async def history(self, conversation_id: str) -> List[Dict[str, Any]]:
        """Return the conversation's persisted ``span_ended`` messages."""
        return await read_span_history(self.history_store, conversation_id)
