import datetime
import logging
import uuid
from inspect import iscoroutinefunction
from typing import Any, AsyncIterator, Dict, List, Optional, Set, Text

from tqdm import tqdm

import rasa.shared.utils.cli
import rasa.shared.utils.io
from rasa.api.brokers.v1 import PikaEventBroker
from rasa.api.tracker._exceptions import (
    UNDECODABLE_CONVERSATION_ERRORS,
    MissingMandatoryEventPropertiesError,
)
from rasa.api.tracker._storage_context import without_call_timeout
from rasa.core.brokers.broker import EventBroker
from rasa.core.constants import RASA_EXPORT_PROCESS_ID_HEADER_NAME
from rasa.core.tracker_stores.tracker_store import (
    TrackerStore,
    serialise_events_for_broker,
)
from rasa.events.v1.broker_event_mapper import MissingEventIdentityError
from rasa.exceptions import (
    ExportReadError,
    NoConversationsInTrackerStoreError,
    NoEventsToMigrateError,
    PublishingError,
    UndeliveredEventsError,
)
from rasa.shared.core.events import (
    BotUttered,
    MemorySet,
    SlotSet,
    UserUttered,
)
from rasa.shared.core.trackers import DialogueStateTracker, EventVerbosity
from rasa.shared.engine_version import MANTLE_ENGINE_VERSION

logger = logging.getLogger(__name__)

# Classic flat events carry PII on these ``event`` type names. Mantle ProtoJSON
# nests the same data under the matching payload key; ``memory_set`` replaces
# the legacy ``slot`` write, which has no ProtoJSON payload.
_CLASSIC_SENSITIVE_EVENT_TYPES = (
    UserUttered.type_name,
    BotUttered.type_name,
    SlotSet.type_name,
)
_PROTO_SENSITIVE_PAYLOADS = (
    UserUttered.type_name,
    BotUttered.type_name,
    MemorySet.type_name,
)
# Events a broker that publishes in the background may hold queued during an
# export before the exporter waits for it, which bounds the memory they take.
_MAX_PENDING_PUBLISHES_DURING_EXPORT = 10_000


class Exporter:
    """Manages the publishing of events in a tracker store to an event broker.

    Attributes:
        endpoints_path: Path to the endpoints file used to configure the event
            broker and tracker store. If `None`, the default path ('endpoints.yml')
            is used.
        tracker_store: `TrackerStore` to export conversations from.
        event_broker: `EventBroker` to export conversations to.
        requested_conversation_ids: List of conversation IDs requested to be
            processed.
        minimum_timestamp: Minimum timestamp of events that are published.
            If `None`, apply no such constraint.
        maximum_timestamp: Maximum timestamp of events that are published.
            If `None`, apply no such constraint.
        integrations_path: Path to the Mantle integrations file used to select
            the exported event contract. Included in the continuation command.
    """

    def __init__(
        self,
        tracker_store: TrackerStore,
        event_broker: EventBroker,
        endpoints_path: Text,
        is_pii_enabled: bool = False,
        requested_conversation_ids: Optional[Text] = None,
        minimum_timestamp: Optional[float] = None,
        maximum_timestamp: Optional[float] = None,
        offset_timestamps_by_seconds: Optional[int] = None,
        integrations_path: Optional[Text] = None,
    ) -> None:
        self.endpoints_path = endpoints_path
        self.integrations_path = integrations_path
        self.tracker_store = tracker_store

        self.event_broker = event_broker
        self.is_pii_enabled = is_pii_enabled
        self.requested_conversation_ids = requested_conversation_ids
        self.minimum_timestamp = minimum_timestamp
        self.maximum_timestamp = maximum_timestamp
        self.offset_timestamps_by_seconds = offset_timestamps_by_seconds
        # Kafka partitions by conversation_id only when the broker knows the
        # engine. The tracker store carries the loaded model's engine version.
        if self._publishes_proto_json():
            self.event_broker.engine_version = MANTLE_ENGINE_VERSION

    async def publish_events(self) -> int:
        """Publish events in a tracker store using an event broker.

        Exits if the publishing of events is interrupted due to an error. In that case,
        the CLI command to continue the export where it was interrupted is printed.

        Returns:
            The number of successfully published events.

        A broker that publishes in the background, such as the non-blocking
        Kafka broker, is waited for while it makes progress. When it stops
        making progress, the export stops reading events, closes the broker and
        fails, instead of queueing the rest of the tracker store in memory.

        Raises:
            PublishingError: If publishing an event fails, or if the broker
                stopped making progress after every published event was
                delivered; the error carries the timestamp to continue from.
            UndeliveredEventsError: If the broker reports, after closing,
                events it accepted but did not deliver.
            ExportReadError: If the tracker store failed to list the
                conversations or to read one of them. The export stops there:
                an export that skipped a conversation would look complete.
                What was published is flushed and the broker is closed first.
                A conversation whose stored events cannot be decoded is
                skipped with a warning instead: every later export would
                stop at it again.
        """
        self._print_offset_info()

        published_events = 0
        current_timestamp = None

        headers = self._get_message_headers()
        warned_sender_ids: Set[Text] = set()

        try:
            async for event in self._fetch_events_within_time_range():
                # noinspection PyBroadException
                try:
                    self._check_anonymization_status(event, warned_sender_ids)
                    self._publish_with_message_headers(event, headers)
                    published_events += 1
                    current_timestamp = event["timestamp"]
                except Exception as e:
                    logger.exception(e)
                    raise PublishingError(current_timestamp)
                if await self._wait_for_pending_publishes(
                    _MAX_PENDING_PUBLISHES_DURING_EXPORT
                ):
                    stopped_early = True
                    break
            else:
                stopped_early = False
        except ExportReadError as read_error:
            await self._wait_for_pending_publishes(0)
            await self.event_broker.close()
            read_error.published_events = published_events
            read_error.undelivered_events = self._undelivered_events()
            raise

        await self._wait_for_pending_publishes(0)
        await self.event_broker.close()
        self._raise_if_events_undelivered(published_events, stopped_early)
        if stopped_early:
            raise PublishingError(current_timestamp)

        return published_events

    async def _wait_for_pending_publishes(self, max_pending: int) -> bool:
        """Let a background-publishing broker catch up to ``max_pending`` events.

        Only brokers that define an async ``wait_for_pending_publishes``, such
        as the non-blocking Kafka broker, are waited for; they stop waiting on their
        own when publishing makes no progress. Waiting with ``0`` before
        closing means the broker's close bound applies to flushing, not to
        events still queued because the export published them faster than the
        broker could hand them to Kafka.

        Returns:
            Whether the broker reported that publishing stalled.
        """
        wait_for_pending_publishes = getattr(
            self.event_broker, "wait_for_pending_publishes", None
        )
        if iscoroutinefunction(wait_for_pending_publishes):
            return bool(await wait_for_pending_publishes(max_pending))
        return False

    def _raise_if_events_undelivered(
        self, published_events: int, stopped_early: bool = False
    ) -> None:
        """Fail the export when the broker reports events it did not deliver.

        Only brokers that expose an ``undelivered_message_count`` property, such
        as the non-blocking Kafka broker, report this. Other brokers are not
        checked. ``stopped_early`` says the export stopped reading events
        because the broker stopped making progress.

        Raises:
            UndeliveredEventsError: If the broker reported failed deliveries or
                still held events when it closed.
        """
        undelivered_events = self._undelivered_events()
        if undelivered_events:
            raise UndeliveredEventsError(
                undelivered_events, published_events, stopped_early
            )

    def _undelivered_events(self) -> int:
        """Return how many events the closed broker reports as not delivered.

        ``0`` for a broker that does not report it.
        """
        undelivered_events = getattr(
            self.event_broker, "undelivered_message_count", None
        )
        return undelivered_events if isinstance(undelivered_events, int) else 0

    def _print_offset_info(self) -> None:
        """Output information about the offset applied to event timestamps."""
        if self.offset_timestamps_by_seconds is None:
            return

        delta = datetime.timedelta(seconds=abs(self.offset_timestamps_by_seconds))
        operator = "-" if self.offset_timestamps_by_seconds > 0 else ""
        rasa.shared.utils.cli.print_info(
            f"All event timestamps will be offset by {operator}{delta}! ⏰"
        )

    def _get_message_headers(self) -> Optional[Dict[Text, Text]]:
        """Generate a message header for publishing events to a `PikaEventBroker`.

        Returns:
            Message headers with a randomly generated uuid under the
            `RASA_EXPORT_PROCESS_ID_HEADER_NAME` key if `self.event_broker` is a
            `PikaEventBroker`, else `None`.

        """
        if isinstance(self.event_broker, PikaEventBroker):
            return {RASA_EXPORT_PROCESS_ID_HEADER_NAME: uuid.uuid4().hex}

        return None

    def _publish_with_message_headers(
        self, original_event: Dict[Text, Any], headers: Optional[Dict[Text, Text]]
    ) -> None:
        """Publish `event` to a message broker with `headers`.

        Args:
            original_event: Serialized event to be published.
            headers: Message headers to be published if `self.event_broker` is a
                `PikaEventBroker`.

        """
        if self.offset_timestamps_by_seconds is not None:
            event = dict(original_event)
            event["timestamp"] += self.offset_timestamps_by_seconds
        else:
            event = original_event

        if isinstance(self.event_broker, PikaEventBroker):
            self.event_broker.publish(event=event, headers=headers)
        else:
            self.event_broker.publish(event)

    async def _get_conversation_ids_in_tracker(self) -> Set[Text]:
        """Fetch conversation IDs in `self.tracker_store`.

        Returns:
            A set of conversation IDs in `self.tracker_store`.

        Raises:
            `NoConversationsInTrackerStoreError` if
            `conversation_ids_in_tracker_store` is empty.
            `ExportReadError` if the tracker store failed to list them.

        """
        try:
            conversation_ids_in_tracker_store = set(await self.tracker_store.keys())
        except Exception as error:
            raise _read_error(None, error) from error

        if conversation_ids_in_tracker_store:
            return conversation_ids_in_tracker_store

        raise NoConversationsInTrackerStoreError(
            "Could not find any conversations in connected tracker store. "
            "Please validate your `endpoints.yml` and make sure the defined "
            "tracker store exists. Exiting."
        )

    def _validate_all_requested_ids_exist(
        self, conversation_ids_in_tracker_store: Set[Text]
    ) -> None:
        """Warn user if `self.requested_conversation_ids` contains IDs not found in
        `conversation_ids_in_tracker_store`.

        Args:
            conversation_ids_in_tracker_store: Set of conversation IDs contained in
            the tracker store.

        """
        missing_ids_in_tracker_store = (
            set(self.requested_conversation_ids) - conversation_ids_in_tracker_store
        )
        if missing_ids_in_tracker_store:
            rasa.shared.utils.cli.print_warning(
                f"Could not find the following requested "
                f"conversation IDs in connected tracker store: "
                f"{', '.join(sorted(missing_ids_in_tracker_store))}"
            )

    async def _get_conversation_ids_to_process(self) -> Set[Text]:
        """Get conversation IDs that are good for processing.

        Finds the intersection of events that are contained in the tracker store with
        those events requested as a command-line argument.

        Returns:
            Conversation IDs that are both requested and contained in the tracker
            store. If no conversation IDs are requested, all conversation IDs in the
            tracker store are returned.

        """
        conversation_ids_in_tracker_store = (
            await self._get_conversation_ids_in_tracker()
        )

        if not self.requested_conversation_ids:
            return conversation_ids_in_tracker_store

        self._validate_all_requested_ids_exist(conversation_ids_in_tracker_store)

        conversation_ids_to_process = conversation_ids_in_tracker_store & set(
            self.requested_conversation_ids
        )

        if not conversation_ids_to_process:
            raise NoEventsToMigrateError(
                "Could not find an overlap between the requested "
                "conversation IDs and those found in the tracker store. Exiting."
            )

        return conversation_ids_to_process

    async def _fetch_events_within_time_range(self) -> AsyncIterator[Dict[Text, Any]]:
        """Fetch all events for `conversation_ids` within the supplied time range.

        Returns:
            Serialized events. Classic events carry ``sender_id``; Mantle
            events use the ProtoJSON envelope (``conversation_id``).

        Raises:
            ExportReadError: If the tracker store failed to list the
                conversations or to read one of them. A conversation whose
                stored events cannot be decoded is skipped instead.
        """
        conversation_ids_to_process = await self._get_conversation_ids_to_process()

        rasa.shared.utils.cli.print_info(
            f"Fetching events for {len(conversation_ids_to_process)} "
            f"conversation IDs:"
        )
        for conversation_id in tqdm(conversation_ids_to_process, "conversation IDs"):
            # An export holds no conversation lock and reads conversations of
            # any length, so the store's call timeout does not apply.
            try:
                with without_call_timeout():
                    tracker = await self.tracker_store.retrieve_full_tracker(
                        conversation_id
                    )
            except MissingMandatoryEventPropertiesError as error:
                logger.warning(
                    f"Skipping the export of an unreadable conversation. {error}"
                )
                continue
            except UNDECODABLE_CONVERSATION_ERRORS as error:
                # The store answered and the stored events are the problem:
                # the next export would stop at this conversation again.
                logger.warning(
                    f"Skipping the export of conversation '{conversation_id}': "
                    f"its stored events cannot be decoded "
                    f"({type(error).__name__})."
                )
                logger.debug(
                    "Decoding a stored conversation failed during an export.",
                    exc_info=error,
                )
                continue
            except Exception as error:
                raise _read_error(conversation_id, error) from error
            if not tracker:
                logger.info(
                    f"Could not retrieve tracker for conversation ID "
                    f"'{conversation_id}'. Skipping."
                )
                continue

            events = self._events_to_publish(tracker, conversation_id)

            if not events:
                logger.info(
                    f"No events to migrate for conversation ID '{conversation_id}'."
                )
                continue

            # the order of events was changed after ATO-2192
            # more context: https://github.com/RasaHQ/rasa/pull/13019
            # we should sort the events by timestamp to keep the order
            events.sort(key=lambda x: x["timestamp"])

            for event in events:
                if (
                    self.minimum_timestamp is not None
                    and event["timestamp"] < self.minimum_timestamp
                ):
                    continue
                if (
                    self.maximum_timestamp is not None
                    and event["timestamp"] >= self.maximum_timestamp
                ):
                    continue
                yield event

    def _publishes_proto_json(self) -> bool:
        """Return whether this export publishes the Mantle ProtoJSON contract."""
        if not isinstance(self.tracker_store, TrackerStore):
            return False
        return self.tracker_store.uses_proto_json()

    def _events_to_publish(
        self, tracker: DialogueStateTracker, conversation_id: Text
    ) -> List[Dict[Text, Any]]:
        """Serialize one tracker's events in the contract this export publishes.

        Mantle exports use the broker ProtoJSON envelope. Events with no
        ProtoJSON mapping are omitted, matching live streaming, and so are
        events that lack identity. Classic exports stay flat ``as_dict()``
        bodies with ``sender_id``.
        """
        if self._publishes_proto_json():
            return self._identified_broker_events(tracker, conversation_id)
        flat_events = tracker.current_state(EventVerbosity.ALL)["events"] or []
        return self._get_events_for_conversation_id(flat_events, conversation_id)

    @staticmethod
    def _identified_broker_events(
        tracker: DialogueStateTracker, conversation_id: Text
    ) -> List[Dict[Text, Any]]:
        """Serialize the events that can be published, one by one.

        Stores that append to a conversation keep the identity-less rows of a
        restarted conversation next to the events written after the restart.
        Dropping the whole conversation would lose those later events too.
        """
        bodies: List[Dict[Text, Any]] = []
        skipped = 0
        for event in tracker.events:
            try:
                bodies.extend(
                    serialise_events_for_broker(
                        [event], conversation_id, tracker.user_id
                    )
                )
            except MissingEventIdentityError:
                skipped += 1
        if skipped:
            logger.info(
                f"Skipped {skipped} event(s) of conversation '{conversation_id}' "
                f"that lost their identity and cannot be exported."
            )
        return bodies

    @staticmethod
    def _get_events_for_conversation_id(
        events: List[Dict[Text, Any]], conversation_id: Text
    ) -> List[Dict[Text, Any]]:
        """Get serialised events with added `sender_id` key.

        Args:
            events: Events to modify.
            conversation_id: Conversation ID to add to events.

        Returns:
            Events with added `sender_id` key.

        """
        events_with_conversation_id = []

        for event in events:
            event["sender_id"] = conversation_id
            events_with_conversation_id.append(event)

        return events_with_conversation_id

    def _check_anonymization_status(
        self, event: Dict[Text, Any], warned_sender_ids: Set[Text]
    ) -> None:
        """Check if the tracker store contains unanonymized events.

        Which fields are read follows the tracker store's engine version, not
        the shape of this event. Classic events keep ``anonymized_at`` next to
        ``event``. Mantle ProtoJSON nests it under the ``user``, ``bot``, or
        ``memory_set`` payload. If an event is unanonymized, print a warning
        that it will be published as is.

        Args:
            event: The event to check for anonymization status
            warned_sender_ids: Set of sender IDs that have already been warned about
        """
        publishes_proto_json = self._publishes_proto_json()
        sender_id = _conversation_key(event, publishes_proto_json)
        if (
            self.is_pii_enabled
            and sender_id is not None
            and sender_id not in warned_sender_ids
            and _is_unanonymized_sensitive_event(event, publishes_proto_json)
        ):
            rasa.shared.utils.cli.print_warning(
                f"Retrieved un-anonymized event for sender_id {sender_id}. "
                f"All events after this timestamp {event['timestamp']} "
                "are not anonymized for this tracker. Proceeding with "
                "publishing plaintext values for all events following this.",
            )
            warned_sender_ids.add(sender_id)


def _read_error(conversation_id: Optional[Text], error: Exception) -> ExportReadError:
    """Return the export error for a tracker store call that failed.

    The store error is logged at debug level only: a driver message can hold
    a connection URL.
    """
    logger.debug(
        "Reading from the tracker store failed during an export.", exc_info=error
    )
    return ExportReadError(conversation_id, type(error).__name__)


def _conversation_key(
    event: Dict[Text, Any], publishes_proto_json: bool
) -> Optional[Text]:
    """Return the conversation id for the contract this export publishes."""
    key = "conversation_id" if publishes_proto_json else "sender_id"
    value = event.get(key)
    if isinstance(value, str):
        return value
    return None


def _is_unanonymized_sensitive_event(
    event: Dict[Text, Any], publishes_proto_json: bool
) -> bool:
    """Return whether a serialized event carries plaintext PII.

    ``publishes_proto_json`` selects the contract. Classic events store
    ``anonymized_at`` next to ``event``. ProtoJSON stores it inside the
    ``user``, ``bot``, or ``memory_set`` payload.
    """
    if not publishes_proto_json:
        return event.get("event") in _CLASSIC_SENSITIVE_EVENT_TYPES and not event.get(
            "anonymized_at"
        )

    for payload_name in _PROTO_SENSITIVE_PAYLOADS:
        payload = event.get(payload_name)
        if isinstance(payload, dict):
            return not payload.get("anonymized_at")
    return False
