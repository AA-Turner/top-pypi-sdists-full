from __future__ import annotations

import json
import os
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Callable, Dict, Iterable, List, Optional

import structlog
from boto3.dynamodb.conditions import Attr, Key
from botocore.config import Config
from botocore.exceptions import ClientError

import rasa.utils
from rasa.api.tracker._serialisation import SerializedTrackerAsDict, serialise_events
from rasa.api.tracker._storage_context import (
    require_stored_event_identity,
    slices_at_session_started,
    start_session_after_expiry,
    tracker_slots,
    without_identity_guard,
)
from rasa.api.tracker.v1.base import BaseTrackerStore
from rasa.api.tracker.v1.types import TrackerStoreSettings
from rasa.constants import DEFAULT_SANIC_WORKERS, ENV_SANIC_WORKERS, USER_ID
from rasa.events.v1.broker_event_mapper import MissingEventIdentityError
from rasa.shared.core.events import SessionStarted, UserUttered
from rasa.shared.core.trackers import DialogueStateTracker, EventVerbosity
from rasa.shared.engine_version import MANTLE_ENGINE_VERSION
from rasa.shared.exceptions import RasaException
from rasa.utils.json_utils import (
    replace_floats_with_decimals,
)

structlogger = structlog.get_logger(__name__)

if TYPE_CHECKING:
    import boto3.resources.factory.dynamodb.Table


def _deduplicate_events(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Remove duplicate events that may have been appended more than once.

    Duplicate events arise when ``save()`` is called more than once for the
    same tracker turn (e.g. due to a retry or a race condition during load
    testing).  Replaying such events causes ``jsonpatch`` to attempt
    operations on fields that were already mutated by the first replay
    (e.g. removing ``frame_type`` that was already removed), which raises a
    ``JsonPatchConflict``.

    Each event is uniquely identified by its full serialised form.  Using the
    complete dict — rather than just ``(event_type, timestamp)`` — is
    necessary because multiple events can legitimately share the same
    timestamp (e.g. several slot-reset events emitted in the same batch each
    have distinct ``name`` fields).

    Args:
        events: Ordered list of event dicts as returned by DynamoDB after
            float conversion.

    Returns:
        The same list with consecutive or non-consecutive duplicate entries
        removed, preserving the original order of first occurrence.
    """
    seen: set = set()
    deduped: List[Dict[str, Any]] = []
    for event in events:
        try:
            key = json.dumps(event, sort_keys=True, default=str)
        except (TypeError, ValueError):
            # Unserializable event — keep it to avoid silently dropping data.
            deduped.append(event)
            continue
        if key not in seen:
            seen.add(key)
            deduped.append(event)
    return deduped


class DynamoTrackerStore(BaseTrackerStore, SerializedTrackerAsDict):
    """Stores conversation history in DynamoDB."""

    # ``save_tracker`` skips conflicting or duplicate writes without raising.
    _save_tracker_may_skip_writes = True

    def connect(self, settings: TrackerStoreSettings) -> None:
        """Configure the DynamoDB connection using Mantle settings."""
        params = dict(settings.params)
        self._configure(
            table_name=params.pop("table_name", "states"),
            region=params.pop("region", "us-east-1"),
            **params,
        )

    def get_or_create_table(
        self, table_name: str
    ) -> "boto3.resources.factory.dynamodb.Table":
        """Returns table or creates one if the table name is not in the table list.

        Note: This method only creates the base table with the primary key (sender_id).
        Global Secondary Indexes (GSIs) must be created manually. See
        `get_trackers_by_user_id` docstring for GSI creation instructions.
        """
        try:
            self.client.describe_table(TableName=table_name)
        except self.client.exceptions.ResourceNotFoundException:
            sanic_workers_count = int(
                os.environ.get(ENV_SANIC_WORKERS, DEFAULT_SANIC_WORKERS)
            )

            if sanic_workers_count > 1:
                structlogger.error(
                    "dynamo_tracker_store.table_creation_not_supported_in_multi_worker_mode",
                    event_info=(
                        "DynamoDB table creation is not "
                        "supported in multi-worker mode. "
                        "Table should already exist.",
                    ),
                )
                raise RasaException(
                    "DynamoDB table creation is not supported in "
                    "case of multiple sanic workers. To create the table either "
                    "run Rasa with a single worker or create the table manually."
                    "Here are the defaults which can be used to "
                    "create the table manually: "
                    f"Table name: {table_name}, Primary key: sender_id, "
                    f"key type `HASH`, attribute type `S` (String), "
                    "Provisioned throughput: Read capacity units: 5, "
                    "Write capacity units: 5"
                )

            table = self._dynamo.create_table(
                TableName=self.table_name,
                KeySchema=[{"AttributeName": "sender_id", "KeyType": "HASH"}],
                AttributeDefinitions=[
                    {"AttributeName": "sender_id", "AttributeType": "S"}
                ],
                ProvisionedThroughput={"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
            )

            # Wait until the table exists.
            table.meta.client.get_waiter("table_exists").wait(TableName=table_name)
        else:
            table = self._dynamo.Table(table_name)

        return table

    async def tracker_exists(self, conversation_id: str) -> bool:
        """Return whether DynamoDB has an item for ``conversation_id``."""
        item = self.db.get_item(
            Key={"sender_id": conversation_id},
            ProjectionExpression="sender_id",
        ).get("Item")
        return item is not None

    async def save_tracker(self, tracker: DialogueStateTracker) -> None:
        """Saves the current conversation state.

        ``TrackerStore.create_tracker()`` saves a placeholder tracker (no
        ``UserUttered`` yet) before the real conversation starts (see the
        empty-turn branch below). That placeholder is marked with a
        ``placeholder`` attribute so it can be safely superseded once the
        first real turn is saved.

        On the first save of a real turn for a given ``sender_id`` — i.e. when
        the item doesn't exist yet, or exists only as that ``placeholder`` —
        the full tracker is written via ``put_item`` so that all events,
        including those before the latest ``UserUttered``, are persisted. A
        ``last_event_timestamp`` attribute is included so that any duplicate
        first-save call is rejected by the idempotent ``update_item`` path
        below.

        Any other pre-existing item (one with stored history but no
        ``last_event_timestamp`` — e.g. rewritten by ``update()`` for privacy
        anonymization, or a legacy item from before ``last_event_timestamp``
        existed) is deliberately **not** treated as safe to fully overwrite:
        ``retrieve()`` only reconstructs the latest session in memory, so a
        full write from it would silently drop earlier sessions that such an
        item may hold. Those items fall through to the append-only path below
        instead, which only ever adds events and never destroys history.

        On subsequent saves, events not yet in the store (from the lifecycle
        ``events_not_yet_persisted`` helper, i.e. after the stored
        latest-session offset) are appended via a conditional ``update_item``.
        Broker streaming is owned by the lifecycle ``save`` path before this
        method runs. The condition rejects duplicates atomically: the append
        is allowed only when the stored ``last_event_timestamp`` precedes the
        first event being appended.

        If the tracker has no ``UserUttered`` yet (empty turn), the full
        tracker is stored via ``put_item``, marked as a ``placeholder`` —
        but only when no item exists yet or the existing item is already our
        own placeholder. An in-memory tracker with no ``UserUttered`` can
        still be a latest-session-only view of an item that holds earlier
        sessions, so this write must not unconditionally clobber it.

        When the tracker already has a ``UserUttered`` but
        ``events_not_yet_persisted`` is empty, there is nothing to append —
        a duplicate ``save`` of an already-persisted turn, or an in-memory
        tracker shorter than the stored latest session (e.g. another writer
        got ahead). Either way this is a no-op (not a placeholder write).
        """
        # Ensure conversation_started_timestamp is set (for backward compatibility)
        tracker.ensure_conversation_started_timestamp()

        from rasa.api.tracker._storage_context import pending_new_events

        bound_events = pending_new_events()
        if bound_events is not None:
            new_events = bound_events
        else:
            new_events = await self.events_not_yet_persisted(tracker)

        serialized = self._serialise_tracker_for_full_write(tracker)
        has_user_uttered = (
            tracker.get_last_event_for(UserUttered, event_verbosity=EventVerbosity.ALL)
            is not None
        )

        # Empty turn (no UserUttered yet): placeholder put when safe. Do not
        # treat "already persisted" (empty new_events with a UserUttered) as
        # an empty turn — that is a no-op append skip, not a placeholder write.
        # Keep the historical CALM log event names so alerts and tests that
        # match ``rasa.core.tracker_stores.dynamo_tracker_store.save.*`` continue
        # to work after the builtin moved under ``rasa.api.tracker.v1``.
        if not has_user_uttered:
            if serialized is not None:
                self._put_full_tracker_if_no_conflicting_history(
                    item={**serialized, "placeholder": True},
                    sender_id=tracker.sender_id,
                    log_method=structlogger.warning,
                    event_key=(
                        "rasa.core.tracker_stores.dynamo_tracker_store.save."
                        "empty_turn_skipped"
                    ),
                    conflict_message=(
                        "Tracker item already holds earlier history this "
                        "empty-turn save() call can't see (e.g. a "
                        "latest-session-only tracker). Skipping this "
                        "write to avoid destroying that history."
                    ),
                )
            return None

        if not new_events:
            structlogger.warning(
                "rasa.core.tracker_stores.dynamo_tracker_store.save."
                "no_new_events_skipped",
                sender_id=tracker.sender_id,
                event_info=(
                    "Skipped event append: no events on this tracker beyond "
                    "the stored latest-session offset (duplicate save of an "
                    "already-persisted turn, or an in-memory tracker shorter "
                    "than what is already stored)."
                ),
            )
            return None

        new_serialized_events = replace_floats_with_decimals(
            serialise_events(
                new_events,
                tracker.sender_id,
                tracker.user_id,
                use_proto_json=self.uses_proto_json(),
            )
        )
        if not new_serialized_events:
            return None
        last_new_timestamp = new_serialized_events[-1]["timestamp"]

        # Write the complete tracker (all events) so that events before the
        # first UserUttered are persisted, but only when it's safe: either no
        # item exists yet, or the existing item is our own empty placeholder
        # (see the save() docstring). Any other existing item — even one
        # lacking last_event_timestamp — must not be blindly replaced, since
        # `serialized` here only reflects the latest session and could drop
        # earlier sessions held by that item. last_event_timestamp is included
        # to enable idempotency on duplicate first-save calls.
        if serialized is not None:
            full_item = {**serialized, "last_event_timestamp": last_new_timestamp}
            write_succeeded = self._put_full_tracker_if_no_conflicting_history(
                item=full_item,
                sender_id=tracker.sender_id,
                log_method=structlogger.debug,
                event_key=(
                    "rasa.core.tracker_stores.dynamo_tracker_store.save."
                    "item_already_exists"
                ),
                conflict_message=(
                    "Tracker item already exists and is not our own "
                    "empty placeholder: another process has saved this "
                    "tracker since it was last read, or it holds history "
                    "this save() call can't see. Attempting to append "
                    "only events not yet persisted."
                ),
            )
            if write_succeeded:
                return None

        await self._append_serialized_events(tracker, new_serialized_events)
        return None

    def _serialise_tracker_for_full_write(
        self, tracker: DialogueStateTracker
    ) -> Optional[Dict[str, Any]]:
        """Serialise the whole tracker, or return ``None`` if it cannot be.

        A tracker keeps the events of earlier sessions for replay. After a
        restart these can be stored events that lost their identity, which the
        strict mapper rejects. Such a tracker was loaded from an existing item,
        so a full write is never valid and the append path is the only write.
        """
        try:
            return self.serialise_tracker(
                tracker, use_proto_json=self.uses_proto_json()
            )
        except MissingEventIdentityError:
            return None

    async def restart_unreadable_conversation(
        self,
        conversation_id: str,
        *,
        archive_retention_seconds: Optional[int] = None,
    ) -> None:
        """Append a ``SessionStarted`` to the stored item on its own.

        ``save_tracker`` serialises the whole tracker through the strict mapper,
        which rejects the stored events that lost their identity. Appending the
        marker alone keeps the old history.
        """
        with without_identity_guard():
            tracker = await self.retrieve(conversation_id)
        if tracker is None:
            return
        tracker.update(SessionStarted(engine_version=MANTLE_ENGINE_VERSION))
        marker = tracker.events[-1]
        await self.stream_events(tracker, [marker])
        await self._append_serialized_events(
            tracker,
            replace_floats_with_decimals(
                serialise_events(
                    [marker],
                    tracker.sender_id,
                    tracker.user_id,
                    use_proto_json=True,
                )
            ),
        )

    async def _append_serialized_events(
        self,
        tracker: DialogueStateTracker,
        new_serialized_events: List[Dict[str, Any]],
    ) -> None:
        """Append serialised events to the stored item, idempotently."""
        first_new_timestamp = new_serialized_events[0]["timestamp"]
        last_new_timestamp = new_serialized_events[-1]["timestamp"]

        # Item exists: append only events not yet persisted, idempotently.
        # The events were computed from an earlier retrieve; another writer may
        # have appended in the meantime. DynamoDB evaluates the condition
        # atomically on this update, so concurrent / retry duplicates are still
        # rejected even though that earlier read is not the write gate. The
        # condition allows the write only when:
        #  - the item has no last_event_timestamp yet (legacy item without it), OR
        #  - the stored last_event_timestamp precedes the first new event
        #    (i.e. these events belong to a later turn than what is stored).
        # A duplicate save for the same turn is rejected because last_event_timestamp
        # would already be >= first_new_timestamp (or new_events is empty above).
        update_expression = (
            "SET events = list_append(if_not_exists(events, :empty_list), :events)"
            ", last_event_timestamp = :last_event_timestamp"
        )
        expression_attribute_values: Dict[str, Any] = {
            ":events": new_serialized_events,
            ":empty_list": [],
            ":last_event_timestamp": last_new_timestamp,
            ":first_new_timestamp": first_new_timestamp,
        }

        # If user_id exists on tracker, ensure it's set in DynamoDB for GSI queries
        # Using if_not_exists to only write user_id if it's missing. This optimizes
        # performance for long-running trackers with frequent updates where user_id
        # doesn't change. This assumes old conversations are migrated offline to set
        # user_id, so missing user_id should not occur after migration.
        if tracker.user_id is not None:
            update_expression += ", user_id = if_not_exists(user_id, :user_id)"
            expression_attribute_values[":user_id"] = tracker.user_id

        # Store conversation_started_timestamp for efficient sorting
        # Using if_not_exists to only write if it's missing (for backward compatibility)
        if tracker.conversation_started_timestamp is not None:
            update_expression += (
                ", conversation_started_timestamp = "
                "if_not_exists(conversation_started_timestamp, "
                ":conversation_started_timestamp)"
            )
            # DynamoDB requires Decimal types, not float
            expression_attribute_values[":conversation_started_timestamp"] = Decimal(
                str(tracker.conversation_started_timestamp)
            )

        condition_expression = (
            "attribute_not_exists(last_event_timestamp) OR "
            "last_event_timestamp < :first_new_timestamp"
        )

        try:
            self.db.update_item(
                Key={"sender_id": tracker.sender_id},
                UpdateExpression=update_expression,
                ExpressionAttributeValues=expression_attribute_values,
                ConditionExpression=condition_expression,
                ReturnValues="UPDATED_NEW",
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
                structlogger.warning(
                    "rasa.core.tracker_stores.dynamo_tracker_store.save."
                    "duplicate_events_skipped",
                    sender_id=tracker.sender_id,
                    first_new_timestamp=float(first_new_timestamp),
                    event_info=(
                        "Skipped duplicate event append: these events are "
                        "already stored (duplicate save call detected)."
                    ),
                )
            else:
                raise error
        return None

    async def delete(self, sender_id: str) -> None:
        """Delete tracker for the given sender_id."""
        if not await self.exists(sender_id):
            structlogger.info(
                "dynamo_tracker_store.delete.no_tracker_for_sender_id",
                event_info=f"Could not find tracker for conversation ID '{sender_id}'.",
            )
            return None

        self.db.delete_item(
            Key={"sender_id": sender_id},
            ConditionExpression="attribute_exists(sender_id)",
        )
        structlogger.info(
            "dynamo_tracker_store.delete.deleted_tracker",
            sender_id=sender_id,
        )

    @staticmethod
    def serialise_tracker(
        tracker: "DialogueStateTracker",
        use_proto_json: Optional[bool] = None,
    ) -> Dict:
        """Serializes the tracker, returns object with decimal types.

        DynamoDB cannot store `float`s, so we'll convert them to `Decimal`s.
        """
        return replace_floats_with_decimals(
            SerializedTrackerAsDict.serialise_tracker(
                tracker, use_proto_json=use_proto_json
            )
        )

    async def retrieve_tracker(
        self, conversation_id: str
    ) -> Optional[DialogueStateTracker]:
        """Retrieves tracker for all conversation sessions.

        Args:
            conversation_id: Conversation ID to fetch the tracker for.
        """
        return await self._retrieve(conversation_id, fetch_all_sessions=True)

    async def tracker_keys(self) -> Iterable[str]:
        """Returns sender_ids of the `DynamoTrackerStore`."""
        response = self.db.scan(ProjectionExpression="sender_id")
        sender_ids = [i["sender_id"] for i in response["Items"]]

        while response.get("LastEvaluatedKey"):
            response = self.db.scan(
                ProjectionExpression="sender_id",
                ExclusiveStartKey=response["LastEvaluatedKey"],
            )
            sender_ids.extend([i["sender_id"] for i in response["Items"]])

        return sender_ids

    async def update(
        self, tracker: DialogueStateTracker, apply_deletion_only: bool = True
    ) -> None:
        """Overwrites the tracker for the given sender_id."""
        # Ensure conversation_started_timestamp is set (for backward compatibility)
        tracker.clear_persisted_events_mark()
        tracker.ensure_conversation_started_timestamp()

        serialized = self.serialise_tracker(
            tracker, use_proto_json=self.uses_proto_json()
        )
        self.db.put_item(Item=serialized)

        structlogger.info(
            "dynamo_tracker_store.replace.replaced_tracker",
            sender_id=tracker.sender_id,
        )

    async def get_serialized_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieves serialized trackers for a given user_id without event replay.

        Uses the same GSI path as :meth:`get_trackers_by_user_id` but returns
        raw event-centric dicts instead of reconstructed
        :class:`~rasa.shared.core.trackers.DialogueStateTracker` objects.
        Falls back to a full-table scan when the GSI is unavailable.

        Args:
            user_id: User ID to fetch trackers for.
            limit: Optional maximum number of trackers to return.
            skip: Optional number of trackers to skip before returning results.

        Returns:
            List of serialized tracker dicts sorted by
            ``(conversation_started_timestamp, sender_id)``.
        """
        try:
            gsi_name = "user_id-index"
            query_kwargs: Dict[str, Any] = {
                "IndexName": gsi_name,
                "KeyConditionExpression": Key(USER_ID).eq(user_id),
                "ScanIndexForward": True,
            }

            response = self.db.query(**query_kwargs)
            serialized: List[Dict[str, Any]] = self._items_to_serialized(
                response.get("Items", [])
            )

            while "LastEvaluatedKey" in response:
                query_kwargs["ExclusiveStartKey"] = response["LastEvaluatedKey"]
                response = self.db.query(**query_kwargs)
                serialized.extend(self._items_to_serialized(response.get("Items", [])))

            serialized.sort(key=self._sort_key_serialized)
            return self._apply_pagination_serialized(serialized, skip, limit)

        except self.client.exceptions.ResourceNotFoundException:
            structlogger.debug(
                "dynamo_tracker_store.get_serialized_trackers_by_user_id.gsi_not_found",
                event_info=(
                    "GSI 'user_id-index' not found. "
                    "Falling back to scanning all trackers."
                ),
            )
        except Exception as exc:
            structlogger.debug(
                "dynamo_tracker_store.get_serialized_trackers_by_user_id.gsi_query_failed",
                event_info=f"Failed to query GSI: {exc}. Falling back to scan.",
            )

        return await self._fallback_get_serialized_trackers_by_user_id(
            user_id, limit, skip
        )

    def _configure(
        self,
        table_name: str = "states",
        region: str = "us-east-1",
        **kwargs: Dict[str, Any],
    ) -> None:
        """Initialize `DynamoTrackerStore`.

        Args:
            table_name: The name of the DynamoDB table, does not need to be present a
                priori.
            region: The name of the region associated with the client.
                A client is associated with a single region.
            kwargs: Additional kwargs.
        """
        import boto3

        self.client = boto3.client("dynamodb", region_name=region)
        max_pool_connections = kwargs.pop("max_pool_connections", 50)
        self._dynamo = boto3.resource(
            "dynamodb",
            region_name=region,
            config=Config(max_pool_connections=max_pool_connections),
        )
        self.region = region
        self.table_name = table_name
        self.db = self.get_or_create_table(table_name)

    def close(self) -> None:
        """Drop references to the boto clients from the last ``connect``."""
        # boto3 clients do not require an explicit close; clear refs so a
        # reconnect does not keep the previous session/pool reachable.
        for attr in ("client", "_dynamo", "db"):
            if hasattr(self, attr):
                delattr(self, attr)

    def _put_full_tracker_if_no_conflicting_history(
        self,
        item: Dict[str, Any],
        sender_id: str,
        log_method: Callable[..., None],
        event_key: str,
        conflict_message: str,
    ) -> bool:
        """Writes a full-tracker ``item`` only when it's safe to do so.

        Safe means: no item exists yet for ``sender_id``, or the existing
        item is our own empty placeholder (see the ``save()`` docstring).
        Any other existing item is left untouched, since ``item`` here may
        only reflect the latest session and could otherwise drop earlier
        sessions that item holds.

        Args:
            item: The full tracker item to write.
            sender_id: Conversation ID the item belongs to.
            log_method: Structlog method to call when the write is skipped
                (e.g. ``structlogger.debug`` or ``structlogger.warning`` —
                callers use different levels depending on whether skipping
                is an expected race or a call that can't make progress).
            event_key: Structlog event key to log when the write is skipped.
            conflict_message: Human-readable explanation to log when the
                write is skipped.

        Returns:
            ``True`` if the write succeeded, ``False`` if it was skipped
            because the existing item holds history this write doesn't
            reflect.
        """
        try:
            self.db.put_item(
                Item=item,
                ConditionExpression=(
                    "attribute_not_exists(sender_id) OR placeholder = :true"
                ),
                ExpressionAttributeValues={":true": True},
            )
            return True
        except ClientError as error:
            if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
                log_method(
                    event_key,
                    sender_id=sender_id,
                    event_info=conflict_message,
                )
                return False
            raise error

    async def _retrieve_latest_session(
        self, sender_id: str
    ) -> Optional[DialogueStateTracker]:
        """Retrieve dialogues for a sender_id in reverse-chronological order.

        Based on the session_date sort key.
        """
        return await self._retrieve(sender_id, fetch_all_sessions=False)

    async def _retrieve(
        self, sender_id: str, fetch_all_sessions: bool
    ) -> Optional[DialogueStateTracker]:
        """Returns tracker matching sender_id.

        Args:
            sender_id: Conversation ID to fetch the tracker for.
            fetch_all_sessions: Whether to fetch all sessions or only the last one.
        """
        dialogues = self.db.query(
            KeyConditionExpression=Key("sender_id").eq(sender_id),
            ScanIndexForward=False,
        )["Items"]

        if not dialogues:
            return None

        events_with_floats = []
        # Extract user_id from the first dialogue that has it
        user_id = dialogues[0].get(USER_ID) if dialogues else None

        for dialogue in dialogues:
            if dialogue.get("events"):
                events = rasa.utils.json_utils.replace_decimals_with_floats(
                    dialogue["events"]
                )
                events_with_floats.extend(events)

        events_with_floats = _deduplicate_events(events_with_floats)

        tracker = DialogueStateTracker.from_dict(
            sender_id, events_with_floats, tracker_slots(self), user_id=user_id
        )

        if fetch_all_sessions:
            return tracker

        latest_session = (
            rasa.shared.core.trackers.get_latest_replay_safe_session_tracker(
                tracker,
                start_session_after_expiry=(start_session_after_expiry(self)),
                session_started_is_boundary=slices_at_session_started(self),
            )
        )
        require_stored_event_identity(self, latest_session)
        return latest_session

    def _items_to_serialized(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert DynamoDB items to serialized tracker dicts without event replay.

        Applies Decimal-to-float conversion on the events list and deduplication,
        then assembles the target events-centric dict format. No
        ``DialogueStateTracker.from_dict()`` call is made.

        Args:
            items: DynamoDB item dicts as returned by a query or scan.

        Returns:
            List of serialized tracker dicts ready to be returned by the API.
        """
        result = []
        for item in items:
            sender_id = item.get("sender_id")
            if not sender_id:
                continue
            raw_events = item.get("events") or []
            events = _deduplicate_events(
                rasa.utils.json_utils.replace_decimals_with_floats(raw_events)
            )
            raw_ts = item.get("conversation_started_timestamp")
            result.append(
                {
                    "sender_id": sender_id,
                    "events": events,
                    USER_ID: item.get(USER_ID),
                    "conversation_started_timestamp": float(raw_ts)
                    if raw_ts is not None
                    else None,
                    "current_session_id": self._current_session_id_from_events(events),
                }
            )
        return result

    async def _fallback_get_serialized_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Scan-based fallback for :meth:`get_serialized_trackers_by_user_id`.

        Used when the GSI is unavailable. Scans all items and filters by
        ``user_id`` in Python.

        Args:
            user_id: User ID to filter by.
            limit: Optional maximum number of trackers to return.
            skip: Optional number of trackers to skip.

        Returns:
            List of serialized tracker dicts for the given user_id.
        """
        scan_kwargs: Dict[str, Any] = {
            "FilterExpression": Attr(USER_ID).eq(user_id),
        }
        response = self.db.scan(**scan_kwargs)
        all_items = response.get("Items", [])
        while "LastEvaluatedKey" in response:
            scan_kwargs["ExclusiveStartKey"] = response["LastEvaluatedKey"]
            response = self.db.scan(**scan_kwargs)
            all_items.extend(response.get("Items", []))

        serialized = self._items_to_serialized(all_items)
        serialized.sort(key=self._sort_key_serialized)
        return self._apply_pagination_serialized(serialized, skip, limit)
