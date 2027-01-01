from __future__ import annotations

import json
import time
from contextlib import suppress
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional

import redis
import structlog
from pydantic import ValidationError

import rasa.shared
from rasa.api.tracker._exceptions import TrackerDeserialisationException
from rasa.api.tracker._serialisation import SerializedTrackerAsText
from rasa.api.tracker._storage_context import (
    index_of_persisted_event,
    require_stored_event_identity,
    slices_at_session_started,
    start_session_after_expiry,
    tracker_slots,
)
from rasa.api.tracker.v1.base import BaseTrackerStore
from rasa.api.tracker.v1.types import TrackerStoreSettings
from rasa.constants import USER_ID
from rasa.shared.core.trackers import DialogueStateTracker
from rasa.shared.exceptions import RasaException
from rasa.shared.infrastructure.iam.credentials_provider_protocol import (
    SupportedServiceType,
)
from rasa.shared.infrastructure.redis_connection_factory import (
    DeploymentMode,
    RedisConfig,
    RedisConnectionFactory,
)

structlogger = structlog.get_logger(__name__)

# default value for key prefix in RedisTrackerStore
DEFAULT_REDIS_TRACKER_STORE_KEY_PREFIX = "tracker:"

UNREADABLE_CONVERSATION_KEY_PREFIX = "unreadable:"
UNREADABLE_ARCHIVE_INDEX_PREFIX = "unreadable_index:"


def _hash_tag(key: str) -> str:
    """Return the part of ``key`` that Redis Cluster hashes to pick its slot."""
    start = key.find("{")
    if start != -1:
        end = key.find("}", start + 1)
        if end > start + 1:
            return key[start + 1 : end]
    return key


def _archive_key_prefix(key: str) -> str:
    """Return the prefix of the keys that archive ``key``.

    Redis Cluster refuses a RENAME across slots, so the archive is tagged with
    what ``key`` is hashed by and lands in the same slot. A key holding a ``}``
    without a usable tag is hashed whole and cannot be matched this way.
    """
    return f"{UNREADABLE_CONVERSATION_KEY_PREFIX}{{{_hash_tag(key)}}}:{key}:"


def _archive_index_key(key: str) -> str:
    """Return the set that lists the archived copies of ``key``.

    It shares the archive's hash tag, so it lands in the same Redis Cluster slot
    as the copies it lists.
    """
    return f"{UNREADABLE_ARCHIVE_INDEX_PREFIX}{{{_hash_tag(key)}}}:{key}"


def _extend_stored_conversation(
    stored_tracker: DialogueStateTracker, tracker: DialogueStateTracker
) -> Optional[DialogueStateTracker]:
    """Append the events of ``tracker`` that are not stored yet to ``stored_tracker``.

    A Mantle read returns the latest session, so ``tracker`` starts at an event
    partway through the stored conversation and continues past its end. The
    new events are then everything after the part both trackers share, and
    the stored history does not have to be replayed or compared event by event.

    Args:
        stored_tracker: The whole stored conversation. Extended in place.
        tracker: The tracker being saved.

    Returns:
        ``stored_tracker`` with the new events appended, or ``None`` when
        ``tracker`` does not continue the stored conversation, for example
        because another writer saved since ``tracker`` was read.
    """
    if not tracker.events:
        return None
    start_index = index_of_persisted_event(stored_tracker, tracker.events[0])
    if start_index is None:
        return None
    stored_tail = list(stored_tracker.events)[start_index:]
    tracker_events = list(tracker.events)
    if tracker_events[: len(stored_tail)] != stored_tail:
        return None
    stored_tracker.user_id = tracker.user_id
    # Replayed, so the events are stored with the identity they already carry.
    stored_tracker.update_with_events(
        tracker_events[len(stored_tail) :], override_timestamp=False, is_replay=True
    )
    return stored_tracker


class RedisTrackerStore(BaseTrackerStore, SerializedTrackerAsText):
    """Stores conversation history in Redis."""

    def connect(self, settings: TrackerStoreSettings) -> None:
        """Configure the Redis connection using Mantle settings."""
        params = dict(settings.params)
        host = params.pop("host", None) or params.pop("url", None) or "localhost"
        self._configure(
            host=host,
            port=params.pop("port", 6379),
            db=params.pop("db", 0),
            username=params.pop("username", None),
            password=params.pop("password", None),
            record_exp=params.pop("record_exp", None),
            key_prefix=params.pop("key_prefix", None),
            use_ssl=params.pop("use_ssl", False),
            ssl_keyfile=params.pop("ssl_keyfile", None),
            ssl_certfile=params.pop("ssl_certfile", None),
            ssl_ca_certs=params.pop("ssl_ca_certs", None),
            deployment_mode=params.pop(
                "deployment_mode", DeploymentMode.STANDARD.value
            ),
            endpoints=params.pop("endpoints", None),
            sentinel_service=params.pop("sentinel_service", None),
            **params,
        )

    async def save_tracker(self, tracker: DialogueStateTracker) -> None:
        """Saves the current conversation state."""
        from rasa.api.tracker._storage_context import pending_save_timeout

        timeout = pending_save_timeout()
        if not timeout and self.record_exp:
            timeout = self.record_exp

        # Normalize sender_id by removing key prefix if present
        sender_id = self._normalize_sender_id(tracker.sender_id)

        stored = self.red.get(self.key_prefix + sender_id)

        if stored is not None:
            try:
                prior_tracker = self.deserialise_tracker(sender_id, stored)
            except TrackerDeserialisationException as e:
                structlogger.error(
                    "redis_tracker_store.save.deserialization_failed",
                    event_info=f"Failed to deserialize prior tracker for "
                    f"'{sender_id}': {e}. Overwriting with new tracker.",
                )
                prior_tracker = DialogueStateTracker(sender_id, tracker_slots(self))

            extended_tracker = (
                _extend_stored_conversation(prior_tracker, tracker)
                if slices_at_session_started(self)
                else None
            )
            if extended_tracker is None:
                tracker = self._merge_trackers(prior_tracker, tracker)
            else:
                tracker = extended_tracker

        # Ensure conversation_started_timestamp is set (for backward compatibility)
        tracker.ensure_conversation_started_timestamp()

        serialised_tracker = self.serialise_tracker(
            tracker, use_proto_json=self.uses_proto_json()
        )
        self.red.set(self.key_prefix + sender_id, serialised_tracker, ex=timeout)

        # Maintain secondary index: add sender_id to user's tracker sorted set
        # A key assumption is that user_id is immutable for a given sender_id
        # i.e. a conversation ID is always associated with the same user ID.
        # Therefore, the index does not become stale.
        if tracker.user_id:
            ttl_to_use = timeout if timeout else self.record_exp
            self._add_to_sorted_set_index(tracker.user_id, sender_id, ttl_to_use)

    async def tracker_exists(self, conversation_id: str) -> bool:
        """Return whether Redis holds a key for ``conversation_id``."""
        sender_id = self._normalize_sender_id(conversation_id)
        return bool(self.red.exists(self.key_prefix + sender_id))

    async def restart_unreadable_conversation(
        self,
        conversation_id: str,
        *,
        archive_retention_seconds: Optional[int] = None,
    ) -> None:
        """Move the stored conversation aside so a new tracker starts at its key.

        A save rewrites the whole history through the strict mapper, which
        rejects events that lost their identity, so the old document cannot be
        extended. It is renamed as it is to a key outside ``key_prefix``:
        listing, counting and license checks never see it. ``delete`` removes
        it with the conversation. The privacy jobs only find conversations
        under ``key_prefix``, so a copy whose conversation is gone would never
        be deleted by them; ``archive_retention_seconds`` makes it expire
        instead. The rename keeps the TTL the conversation had, and a shorter
        one is not extended.

        The copy is indexed before it is renamed. Redis Cluster does not run a
        pipeline as one transaction, so a failure between the two commands
        must leave an index entry rather than a copy that ``delete`` cannot
        find. The entry is removed again when the pipeline fails.
        """
        sender_id = self._normalize_sender_id(conversation_id)
        key = self.key_prefix + sender_id
        if not self.red.exists(key):
            return
        archive_key = f"{_archive_key_prefix(key)}{time.time_ns()}"
        index_key = _archive_index_key(key)
        pipeline = self.red.pipeline()
        pipeline.sadd(index_key, archive_key)
        pipeline.rename(key, archive_key)
        try:
            pipeline.execute()
        except Exception:
            # The conversation key can expire between the existence check and
            # the rename. The entry must go: the index has no expiry yet.
            with suppress(redis.RedisError):
                self.red.srem(index_key, archive_key)
            raise
        archive_ttl = self._bound_archive_ttl(archive_key, archive_retention_seconds)
        self._match_index_ttl_to_archive(index_key, archive_ttl)
        structlogger.warning(
            "redis_tracker_store.restart.archived_unreadable_conversation",
            sender_id=sender_id,
        )
        if archive_ttl < 0:
            structlogger.warning(
                "redis_tracker_store.restart.archived_copy_never_expires",
                sender_id=sender_id,
                event_info=(
                    "The archived copy keeps the conversation's raw events, has "
                    "no expiry, and is not reached by the anonymization job. Set "
                    "`record_exp` on the Redis tracker store or a privacy "
                    "deletion policy to expire it."
                ),
            )

    def _bound_archive_ttl(
        self, archive_key: str, archive_retention_seconds: Optional[int]
    ) -> int:
        """Expire the archive after the retention unless it expires sooner.

        Returns:
            The archive's TTL in seconds, or -1 if it does not expire.
        """
        ttl = int(self.red.ttl(archive_key))
        if archive_retention_seconds is not None and (
            ttl < 0 or archive_retention_seconds < ttl
        ):
            self.red.expire(archive_key, archive_retention_seconds)
            return archive_retention_seconds
        return ttl

    def _match_index_ttl_to_archive(self, index_key: str, archive_ttl: int) -> None:
        """Keep the index for as long as the longest-lived archive it lists.

        The index name holds the conversation ID, so it must not outlive its
        archives. One archive that never expires keeps the index too.
        """
        if archive_ttl < 0:
            self.red.persist(index_key)
            return
        index_ttl = int(self.red.ttl(index_key))
        if index_ttl >= 0:
            self.red.expire(index_key, max(index_ttl, archive_ttl))
        elif self.red.scard(index_key) == 1:
            self.red.expire(index_key, archive_ttl)

    async def delete(self, sender_id: str) -> None:
        """Delete tracker for the given sender_id.

        Also deletes the copies ``restart_unreadable_conversation`` set aside,
        even when no live conversation remains.

        Args:
            sender_id: Sender id of the tracker to be deleted.
        """
        self._delete_archived_conversations(self._normalize_sender_id(sender_id))
        if not await self.exists(sender_id):
            structlogger.info(
                "redis_tracker_store.delete.no_tracker_for_sender_id",
                event_info=f"Could not find tracker for conversation ID '{sender_id}'.",
            )
            return None

        sender_id = self._normalize_sender_id(sender_id)

        # Before deleting, get the tracker to find user_id for index cleanup
        stored = self.red.get(self.key_prefix + sender_id)
        if stored:
            try:
                tracker = self.deserialise_tracker(sender_id, stored)
                # Remove sender_id from user's tracker sorted set
                if tracker and tracker.user_id:
                    user_trackers_key = self._get_user_trackers_key(tracker.user_id)
                    self.red.zrem(user_trackers_key, sender_id)
            except TrackerDeserialisationException:
                structlogger.error(
                    "redis_tracker_store.delete.deserialization_failed",
                    event_info=(
                        f"Failed to deserialize tracker for '{sender_id}'. "
                        f"Skipping index cleanup."
                    ),
                )

        self.red.delete(self.key_prefix + sender_id)
        structlogger.info(
            "redis_tracker_store.delete.deleted_tracker",
            sender_id=sender_id,
        )

    def _archived_conversation_keys(self, sender_id: str) -> List[str]:
        """Return the archived copies of ``sender_id``'s conversation that still exist.

        Reads only this conversation's index, so the cost does not grow with the
        keyspace. An index entry whose copy expired is dropped here.
        """
        index_key = _archive_index_key(self.key_prefix + sender_id)
        indexed = list(self.red.smembers(index_key))
        if not indexed:
            return []
        pipeline = self.red.pipeline(transaction=False)
        for archive_key in indexed:
            pipeline.exists(archive_key)
        present = pipeline.execute()
        expired = [key for key, found in zip(indexed, present) if not found]
        if expired:
            self.red.srem(index_key, *expired)
        return [key for key, found in zip(indexed, present) if found]

    async def archived_conversation_exists(self, conversation_id: str) -> bool:
        """Return whether Redis holds an archived copy of ``conversation_id``."""
        sender_id = self._normalize_sender_id(conversation_id)
        return bool(self._archived_conversation_keys(sender_id))

    def _delete_archived_conversations(self, sender_id: str) -> None:
        """Delete every archived copy of ``sender_id``'s conversation."""
        archive_keys = self._archived_conversation_keys(sender_id)
        if not archive_keys:
            return
        self.red.delete(*archive_keys, _archive_index_key(self.key_prefix + sender_id))
        structlogger.info(
            "redis_tracker_store.delete.deleted_archived_conversations",
            sender_id=sender_id,
            archived_copies=len(archive_keys),
        )

    async def retrieve_tracker(
        self, conversation_id: str
    ) -> Optional[DialogueStateTracker]:
        """Retrieves tracker for all conversation sessions.

        The Redis key is formed by appending a prefix to sender_id.

        Args:
            conversation_id: Conversation ID to fetch the tracker for.

        Returns:
            Tracker containing events from all conversation sessions.
        """
        return await self._retrieve(conversation_id, fetch_all_sessions=True)

    async def tracker_keys(self) -> Iterable[str]:
        """Returns keys of the Redis Tracker Store."""
        return self.red.keys(self.key_prefix + "*")

    async def update(
        self, tracker: DialogueStateTracker, apply_deletion_only: bool = True
    ) -> None:
        """Overwrites the tracker for the given sender_id."""
        # Ensure conversation_started_timestamp is set (for backward compatibility)
        tracker.clear_persisted_events_mark()
        tracker.ensure_conversation_started_timestamp()

        serialised_tracker = self.serialise_tracker(
            tracker, use_proto_json=self.uses_proto_json()
        )

        # Normalize sender_id by removing key prefix if present
        sender_id = self._normalize_sender_id(tracker.sender_id)

        self.red.set(
            self.key_prefix + sender_id, serialised_tracker, ex=self.record_exp
        )

        # Maintain secondary index: add sender_id to user's tracker sorted set
        if tracker.user_id:
            self._add_to_sorted_set_index(tracker.user_id, sender_id, self.record_exp)

        first_event_timestamp = str(datetime.fromtimestamp(tracker.events[0].timestamp))

        structlogger.info(
            "redis_tracker_store.update.updated_tracker",
            sender_id=tracker.sender_id,
            first_event_timestamp=first_event_timestamp,
        )

    async def get_serialized_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Returns serialized tracker dicts for a given user_id without event replay.

        Looks up the ``user_trackers:{user_id}`` sorted set to find all non-expired
        sender_ids, fetches their raw JSON blobs in a single ``MGET``, parses each
        blob with ``json.loads`` (skipping ``DialogueStateTracker.from_dict`` and
        ``current_state()`` entirely), removes orphaned index entries in batch, and
        returns the 5 endpoint fields sorted by conversation start timestamp then
        sender_id.

        Args:
            user_id: User ID to fetch trackers for.
            limit: Maximum number of trackers to return. ``None`` returns all.
            skip: Number of trackers to skip before returning results. ``None``
                starts from the beginning.

        Returns:
            List of dicts, each containing ``sender_id``, ``events``,
            ``user_id``, ``conversation_started_timestamp``, and
            ``current_session_id``.
        """
        user_trackers_key = self._get_user_trackers_key(user_id)
        current_time = time.time()

        # Eagerly remove members whose TTL has elapsed
        expired_count = self.red.zremrangebyscore(
            user_trackers_key, min="-inf", max=current_time
        )
        if expired_count > 0:
            structlogger.debug(
                "redis_tracker_store.get_serialized_trackers_by_user_id.cleaned_expired_members",
                event_info=(
                    f"Cleaned up {expired_count} expired sender_ids from index "
                    f"for user_id '{user_id}'."
                ),
            )

        # Get all members with score > current_time (not expired)
        # ZRANGEBYSCORE returns members with scores in the range (current_time, +inf]
        sender_ids = self.red.zrangebyscore(
            user_trackers_key, min=current_time, max="+inf"
        )

        if not sender_ids:
            structlogger.debug(
                "redis_tracker_store.get_serialized_trackers_by_user_id.no_senders_for_user_id",
                event_info=f"No sender_ids found for user_id '{user_id}'.",
            )
            return []

        conversation_ids = self._decode_sender_ids(sender_ids)
        keys = [self.key_prefix + sid for sid in conversation_ids]
        if not keys:
            return []

        # Single round-trip to fetch all raw JSON blobs
        if isinstance(self.red, redis.RedisCluster):
            # Background context: https://redis.readthedocs.io/en/stable/clustering.html#multi-key-commands
            values = self.red.mget_nonatomic(keys)  # type: ignore[no-untyped-call]
        else:
            values = self.red.mget(keys)

        trackers = self._deserialize_raw_values(
            conversation_ids, user_trackers_key, values, user_id
        )

        trackers.sort(key=self._sort_key_serialized)
        return self._apply_pagination_serialized(trackers, skip, limit)

    def _configure(
        self,
        host: str = "localhost",
        port: int = 6379,
        db: int = 0,
        username: Optional[str] = None,
        password: Optional[str] = None,
        record_exp: Optional[float] = None,
        key_prefix: Optional[str] = None,
        use_ssl: bool = False,
        ssl_keyfile: Optional[str] = None,
        ssl_certfile: Optional[str] = None,
        ssl_ca_certs: Optional[str] = None,
        deployment_mode: str = DeploymentMode.STANDARD.value,
        endpoints: Optional[list] = None,
        sentinel_service: Optional[str] = None,
        **kwargs: Dict[str, Any],
    ) -> None:
        """Initializes the tracker store."""
        # Create Redis connection using the factory directly
        try:
            config = RedisConfig(
                host=host,
                port=port,
                service_type=SupportedServiceType.TRACKER_STORE,
                db=db,
                username=username,
                password=password,
                use_ssl=use_ssl,
                ssl_keyfile=ssl_keyfile,
                ssl_certfile=ssl_certfile,
                ssl_ca_certs=ssl_ca_certs,
                deployment_mode=deployment_mode,
                endpoints=endpoints,
                sentinel_service=sentinel_service,
                decode_responses=True,
            )
            self.red = RedisConnectionFactory.create_connection(config)
        except ValidationError as e:
            raise RasaException(f"Invalid Redis configuration: {e}")

        self.record_exp = record_exp

        self.key_prefix = DEFAULT_REDIS_TRACKER_STORE_KEY_PREFIX
        if key_prefix:
            structlogger.debug(
                "redis_tracker_store.init.custom_key_prefix",
                event_info=f"Setting non-default redis key prefix: '{key_prefix}'.",
            )
            self._set_key_prefix(key_prefix)

    def close(self) -> None:
        """Close the Redis client opened by the last ``connect`` / ``_configure``."""
        client = getattr(self, "red", None)
        if client is None:
            return
        closer = getattr(client, "close", None)
        if callable(closer):
            closer()
        del self.red

    def _set_key_prefix(self, key_prefix: str) -> None:
        if isinstance(key_prefix, str) and key_prefix.isalnum():
            self.key_prefix = key_prefix + ":" + DEFAULT_REDIS_TRACKER_STORE_KEY_PREFIX
        else:
            structlogger.warning(
                "redis_tracker_store.init.invalid_key_prefix",
                event_info=(
                    f"Omitting provided non-alphanumeric "
                    f"redis key prefix: '{key_prefix}'. "
                    f"Using default '{self.key_prefix}' instead."
                ),
            )

    def _get_key_prefix(self) -> str:
        return self.key_prefix

    def _get_user_trackers_key(self, user_id: str) -> str:
        """Get the Redis key for storing sender_ids for a given user_id.

        Args:
            user_id: The user ID.

        Returns:
            Redis key for the user's tracker sorted set.
        """
        # When key_prefix is in use, use same key_prefix for the index
        # so all keys can be isolated by the prefix.
        if DEFAULT_REDIS_TRACKER_STORE_KEY_PREFIX in self.key_prefix:
            namespace = self.key_prefix.split(DEFAULT_REDIS_TRACKER_STORE_KEY_PREFIX)[0]
            return f"{namespace}user_trackers:{user_id}"
        return f"user_trackers:{user_id}"

    def _get_expiration_timestamp(self, ttl: Optional[float]) -> Optional[float]:
        """Calculate expiration timestamp from TTL.

        Args:
            ttl: Time-to-live in seconds.

        Returns:
            Expiration timestamp (current time + ttl) or None if ttl is None/0.
        """
        if ttl and ttl > 0:
            return time.time() + ttl
        return None

    def _normalize_sender_id(self, sender_id: str) -> str:
        """Normalize sender_id by removing key prefix if present.

        Args:
            sender_id: The sender ID to normalize.

        Returns:
            Normalized sender ID without key prefix.
        """
        if sender_id.startswith(self.key_prefix):
            return sender_id[len(self.key_prefix) :]
        return sender_id

    def _add_to_sorted_set_index(
        self, user_id: str, sender_id: str, ttl: Optional[float]
    ) -> None:
        """Add sender_id to the sorted set index with appropriate expiration.

        Args:
            user_id: The user ID.
            sender_id: The sender ID to add.
            ttl: Time-to-live in seconds, or None for no expiration.
        """
        user_trackers_key = self._get_user_trackers_key(user_id)
        expiration_timestamp = self._get_expiration_timestamp(ttl)
        if expiration_timestamp:
            # Use sorted set with expiration timestamp as score for per-member TTL
            self.red.zadd(user_trackers_key, {sender_id: expiration_timestamp})
        else:
            # No TTL: use a score of +inf to keep it indefinitely
            self.red.zadd(user_trackers_key, {sender_id: float("inf")})

    def _decode_sender_ids(self, sender_ids: List[Any]) -> List[str]:
        """Convert sender_ids from bytes to strings if needed.

        Args:
            sender_ids: List of sender IDs (may be bytes or strings).

        Returns:
            List of sender IDs as strings.
        """
        return [
            sid.decode("utf-8") if isinstance(sid, bytes) else sid for sid in sender_ids
        ]

    async def _retrieve_latest_session(
        self, sender_id: str
    ) -> Optional[DialogueStateTracker]:
        """Retrieves tracker for the latest conversation session.

        The Redis key is formed by appending a prefix to sender_id.

        Args:
            sender_id: Conversation ID to fetch the tracker for.

        Returns:
            Tracker containing events from the latest conversation sessions.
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
        sender_id = self._normalize_sender_id(sender_id)

        stored = self.red.get(self.key_prefix + sender_id)
        if stored is None:
            structlogger.debug(
                "redis_tracker_store.retrieve.no_tracker_for_sender_id",
                event_info=f"Could not find tracker for conversation ID '{sender_id}'.",
            )
            return None

        try:
            tracker = self.deserialise_tracker(sender_id, stored)
        except TrackerDeserialisationException as e:
            structlogger.error(
                "redis_tracker_store.retrieve.deserialization_failed",
                event_info=f"Failed to deserialize tracker for '{sender_id}': {e}",
            )
            return None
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

    @staticmethod
    def _merge_trackers(
        prior_tracker: DialogueStateTracker, tracker: DialogueStateTracker
    ) -> DialogueStateTracker:
        """Merges two trackers.

        Args:
            prior_tracker: Tracker containing events from the previous conversation
                sessions.
            tracker: Tracker containing events from the current conversation session.
        """
        if not prior_tracker.events:
            return tracker

        last_event_timestamp = prior_tracker.events[-1].timestamp
        past_tracker = tracker.travel_back_in_time(target_time=last_event_timestamp)

        if past_tracker.events == prior_tracker.events:
            return tracker

        merged = tracker.init_copy()
        merged.update_with_events(
            list(prior_tracker.events),
            override_timestamp=False,
            is_replay=True,
        )

        for new_event in tracker.events:
            # Event subclasses implement `__eq__` method that make it difficult
            # to compare events. We use `as_dict` to compare events.
            if all(
                [
                    new_event.as_dict() != existing_event.as_dict()
                    for existing_event in merged.events
                ]
            ):
                merged.update(new_event)

        return merged

    def _deserialize_raw_values(
        self,
        conversation_ids: List[str],
        user_trackers_key: str,
        values: List[Optional[str]],
        user_id: str,
    ) -> List[Dict[str, Any]]:
        """Parse raw Redis JSON blobs into serialized tracker dicts.

        Orphaned index entries (value is ``None`` — key was deleted without
        cleaning the sorted set) are removed from the index in a single
        ``ZREM`` call. Blobs whose ``user_id`` field does not match are
        silently skipped. Malformed JSON is logged and skipped.

        Args:
            conversation_ids: Ordered list of sender_ids matching ``values``.
            user_trackers_key: Redis key of the user's sorted-set index, used
                for orphan cleanup.
            values: Raw Redis values returned by ``MGET``, one per sender_id.
            user_id: Expected user_id; blobs that don't match are dropped.

        Returns:
            List of serialized tracker dicts with the 5 endpoint fields.
        """
        result = []
        orphaned = []

        for sender_id, value in zip(conversation_ids, values):
            if value is None:
                # Key was deleted without cleaning the sorted-set index
                orphaned.append(sender_id)
                continue

            try:
                raw = json.loads(value)
            except (json.JSONDecodeError, TypeError):
                structlogger.error(
                    "redis_tracker_store.get_serialized_trackers_by_user_id.deserialization_failed",
                    event_info=(
                        f"Failed to parse JSON for sender_id '{sender_id}'. Skipping."
                    ),
                )
                continue

            # Guard against index entries that belong to a different user
            if raw.get(USER_ID) != user_id:
                continue

            raw_ts = raw.get("conversation_started_timestamp")
            events = raw.get("events") or []
            result.append(
                {
                    "sender_id": sender_id,
                    "events": events,
                    USER_ID: raw.get(USER_ID),
                    "conversation_started_timestamp": float(raw_ts)
                    if raw_ts is not None
                    else None,
                    "current_session_id": self._current_session_id_from_events(events),
                }
            )

        # Batch-remove orphaned entries in one ZREM call
        if orphaned:
            self.red.zrem(user_trackers_key, *orphaned)

        return result
