"""Feed a tracker store's saves to the live anonymizer.

A tracker store with ``stream_pii: false`` hands each save's new events here
instead of to its broker. This module adds what the anonymizer needs but the
store does not know: the privacy filter of the model now serving, and the
conversation's earlier writes to PII fields.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Dict, Iterable, List, Optional

import structlog

from rasa.api.brokers.v1.http import HttpEventBroker
from rasa.privacy.live_anonymizer import LiveEventAnonymizer
from rasa.privacy.privacy_filter import PrivacyFilter
from rasa.shared.core.events import Event, MemorySet, SlotSet
from rasa.shared.core.trackers import DialogueStateTracker
from rasa.shared.exceptions import RasaException

if TYPE_CHECKING:
    from rasa.privacy.privacy_manager import BackgroundPrivacyManager

structlogger = structlog.get_logger(__name__)


class AnonymizedEventStream:
    """Submit each save to a ``LiveEventAnonymizer`` with its PII context.

    Satisfies the tracker store's ``EventAnonymizer`` protocol.
    """

    def __init__(
        self,
        anonymizer: LiveEventAnonymizer,
        current_privacy_filter: Callable[[], Optional[PrivacyFilter]],
    ) -> None:
        """Create the stream.

        Args:
            anonymizer: Anonymizes each save and publishes it.
            current_privacy_filter: Returns the filter of the model now
                serving, or ``None`` when no field is marked as PII. Called
                once per save, so a model reload applies from the next save.
        """
        self._anonymizer = anonymizer
        self._current_privacy_filter = current_privacy_filter

    def submit(self, tracker: DialogueStateTracker, new_events: List[Event]) -> None:
        """Schedule *new_events* of *tracker* to be anonymized and published.

        Returns without waiting. The filter is read now, so the save is
        anonymized with the rules that were live when its events were
        produced, even if a reload swaps them before a worker picks it up.
        """
        if not new_events:
            return None
        privacy_filter = self._current_privacy_filter()
        # The whole loaded history, new events included: a narrower scan that
        # got the boundary wrong would miss an earlier write and leak its
        # value, while an extra write only repeats what the filter masks
        # anyway. The store loads the latest session only, so writes from
        # earlier sessions are not seen.
        prior_pii_writes = pii_writes(tracker.events, privacy_filter)
        self._anonymizer.submit(
            new_events,
            prior_pii_writes,
            tracker.sender_id,
            tracker.user_id,
            privacy_filter,
        )
        return None

    async def close(self, grace_period_in_seconds: Optional[float] = None) -> None:
        """Close the anonymizer. Call it before the broker is closed.

        Args:
            grace_period_in_seconds: How long pending saves may take before
                the rest are dropped. Pass less than the time left before the
                broker closes, so a save finishing late is dropped and counted,
                not handed to a closed broker. ``None`` keeps the
                anonymizer's default.
        """
        if grace_period_in_seconds is None:
            await self._anonymizer.close()
        else:
            await self._anonymizer.close(
                grace_period_in_seconds=grace_period_in_seconds
            )
        return None


def attach_live_anonymization(
    tracker_store: Any,
    event_broker: Any,
    privacy_manager: Optional["BackgroundPrivacyManager"],
) -> Optional[AnonymizedEventStream]:
    """Send *tracker_store*'s saves anonymized when its broker holds PII back.

    Only an HTTP broker with ``stream_pii: false`` qualifies. Kafka and Pika
    send anonymized events to their own topics and queues, and a broker with
    ``stream_pii: true`` sends raw events, both as before.

    Call it before the store is wrapped, so the store that streams holds the
    anonymizer, and before a model is loaded, so the first load is logged.

    Args:
        tracker_store: The store whose saves stream to *event_broker*.
        event_broker: The store's event broker.
        privacy_manager: Supplies the PII rules of the model now serving.

    Returns:
        The attached stream, to be closed before the broker on shutdown, or
        ``None`` when nothing was attached.

    Raises:
        RasaException: If the broker holds PII back but there is no privacy
            manager, so no events could ever be sent.
    """
    if not _holds_pii_back(event_broker):
        return None
    if not isinstance(event_broker, HttpEventBroker):
        structlogger.info(
            "anonymized_stream.no_events_from_the_tracker_store",
            event_broker=type(event_broker).__name__,
            event_info=(
                "The event broker has `stream_pii: false`, so the tracker "
                "store sends it no events. Only the HTTP event broker gets "
                "anonymized events from the tracker store; Kafka and Pika get "
                "them through their anonymization topics and queues."
            ),
        )
        return None
    if privacy_manager is None:
        raise RasaException(
            "The event broker has `stream_pii: false`, but there are no PII "
            "rules to anonymize events with, so it would send nothing. Set "
            "`stream_pii: true`, or remove the event broker."
        )

    anonymizer = LiveEventAnonymizer(event_broker, **_anonymizer_settings(event_broker))
    stream = AnonymizedEventStream(
        anonymizer, current_privacy_filter=lambda: privacy_manager.privacy_filter
    )
    tracker_store.event_anonymizer = stream
    privacy_manager.enable_live_anonymization()
    return stream


def _holds_pii_back(event_broker: Any) -> bool:
    """Return whether the tracker store withholds raw events from *event_broker*.

    Reads ``stream_pii`` the way the save path does, so the answer matches
    what is streamed.
    """
    return not getattr(event_broker, "stream_pii", True)


def _anonymizer_settings(event_broker: HttpEventBroker) -> Dict[str, Any]:
    """Return the limits the broker sets, leaving the rest at their defaults."""
    settings = {
        "max_pending_saves": event_broker.anonymization_max_pending_saves,
        "timeout_in_seconds": event_broker.anonymization_timeout_in_seconds,
    }
    return {name: value for name, value in settings.items() if value is not None}


def pii_writes(
    events: Iterable[Event], privacy_filter: Optional[PrivacyFilter]
) -> List[Event]:
    """Return the slot and memory writes to fields *privacy_filter* covers.

    One pass over the events, without replaying them into a tracker, so it
    stays cheap and has no side effects on long conversations.
    """
    if privacy_filter is None:
        return []
    rules = privacy_filter.anonymization_rules
    return [
        event
        for event in events
        if isinstance(event, (SlotSet, MemorySet)) and event.key in rules
    ]
