"""Atomic Redis lock store."""

from __future__ import annotations

import json
import math
import os
import time
from collections import deque
from typing import Any, Dict, List, Optional, Text

import structlog
from pydantic import ValidationError, model_validator

from rasa.api.locks._ticket_lock import (
    LOCK_LIFETIME,
    log_deletion,
    raising_as_lock_error,
)
from rasa.api.locks.v1._redis_transaction import (
    QueueWrites,
    WatchedKey,
    run_command,
    run_watched,
)
from rasa.api.locks.v1.base import BaseLockStore
from rasa.api.locks.v1.exceptions import LockError
from rasa.api.locks.v1.redis import RedisLockStoreConfig
from rasa.api.locks.v1.types import LockStoreSettings, Ticket, TicketLock
from rasa.core.constants import IAM_CLOUD_PROVIDER_ENV_VAR_NAME
from rasa.core.iam_credentials_providers.credentials_provider_protocol import (
    SupportedServiceType,
)
from rasa.core.redis_connection_factory import RedisConfig, RedisConnectionFactory
from rasa.shared.exceptions import RasaException

# Differs from the keys of the `redis` ("lock:") and `concurrent_redis`
# ("concurrent_lock:") stores, so this store never reads or writes theirs.
DEFAULT_ATOMIC_REDIS_LOCK_STORE_KEY_PREFIX = "atomic_lock:"
# The hash field that holds the conversation's ticket counter.
LAST_ISSUED_TICKET_NUMBER_FIELD = "last_issued_ticket_number"
# How long a conversation's hash, and with it the ticket counter, outlives its
# longest-lived ticket. See AtomicRedisLockStore.
COUNTER_RETENTION_SECONDS = 60 * 60

structlogger = structlog.get_logger()


class AtomicRedisLockStoreConfig(RedisLockStoreConfig):
    """Settings of the atomic Redis lock store.

    The same as :class:`~rasa.api.locks.v1.redis.RedisLockStoreConfig`,
    except that a password without a username is accepted. It authenticates
    as Redis' default user, as plain ``requirepass`` expects.
    """

    @model_validator(mode="after")
    def verify_username_password(self) -> AtomicRedisLockStoreConfig:
        """Reject a username without a password, unless IAM supplies one."""
        if (
            os.getenv(IAM_CLOUD_PROVIDER_ENV_VAR_NAME) is None
            and self.username
            and not self.password
        ):
            raise ValueError(
                "Expected a password with the username. A password alone "
                "authenticates as Redis' default user."
            )
        return self


class AtomicRedisLockStore(BaseLockStore):
    """Redis lock store whose ticket changes are atomic across workers.

    A conversation's lock is one Redis hash under
    ``<key_prefix>:atomic_lock:<conversation_id>`` (``atomic_lock:`` without a
    prefix): ticket number to ticket, plus the ticket counter. Every command
    touches only that key, so standard, Sentinel, and cluster deployments
    handle it alike. In a cluster every command goes straight to the key's
    node and follows the key to its new node while its slot migrates, also
    to a node that owns no slot yet. Redis errors from reading, polling,
    and releasing a lock surface as ``LockError``.

    A ticket is issued in one ``WATCH``/``MULTI`` transaction that advances
    the counter, stores the ticket, and extends the hash's expiry, so no
    worker sees a number without its ticket. Expired tickets are ignored on
    read and removed on the next issue or poll.

    The hash expires ``COUNTER_RETENTION_SECONDS`` (one hour) after its
    longest-lived ticket, and that expiry never shrinks. Until then the
    counter keeps counting, so a ticket issued after an earlier one expired
    gets a higher number, and a holder that outlived its ticket and releases
    it late removes nothing. A holder that runs more than the retention
    period past its ticket's expiry can find its number reused and release a
    newer ticket. An hour is far beyond any turn, while an idle conversation
    costs only one small hash for that hour.

    Releasing a ticket only removes that ticket, so a worker that issues a
    ticket while another releases one never loses its ticket or sees the
    counter restart.

    Each worker judges ticket expiry by its own clock and removes tickets it
    considers expired, so workers need synchronised clocks.

    Issuing does not call ``get_lock``, ``get_or_create_lock``,
    ``create_lock``, or ``save_lock``; polling does not call ``get_lock`` or
    ``save_lock``; cleanup does not call ``is_someone_waiting`` or
    ``delete_lock``. To customise the store, override ``issue_ticket``,
    ``update_lock``, ``finish_serving``, or ``cleanup``. Waiting comes from
    :class:`~rasa.api.locks.v1.base.BaseLockStore`; a waiter whose ticket
    expired or was lost raises ``LockError`` at its next check instead of
    waiting for the conversation's other tickets.

    Connection settings are those of the ``redis`` lock store
    (:class:`~rasa.api.locks.v1.redis.RedisLockStoreConfig`).
    """

    lock_error = LockError

    def __init__(self) -> None:
        """Create an unconnected atomic Redis lock store."""
        super().__init__()

    def connect(self, settings: LockStoreSettings) -> None:
        """Configure the Redis connection using Mantle settings."""
        self._configure(
            AtomicRedisLockStoreConfig.model_validate(dict(settings.params))
        )

    def _configure(self, config: RedisLockStoreConfig) -> None:
        try:
            redis_config = RedisConfig(
                host=str(config.host),
                port=config.port,
                service_type=SupportedServiceType.LOCK_STORE,
                db=config.db,
                username=config.username,
                password=config.password,
                use_ssl=config.use_ssl,
                ssl_keyfile=config.ssl_keyfile,
                ssl_certfile=config.ssl_certfile,
                ssl_ca_certs=config.ssl_ca_certs,
                deployment_mode=config.deployment_mode.value,
                endpoints=config.endpoints,
                sentinel_service=config.sentinel_service,
                socket_timeout=config.socket_timeout,
            )
            red = RedisConnectionFactory.create_connection(redis_config)
        except ValidationError as error:
            raise RasaException(f"Invalid Redis configuration: {error}") from error
        self._configure_keys(red, config.key_prefix)

    def _configure_keys(self, red: Any, key_prefix: Optional[Text]) -> None:
        self.red = red
        self.key_prefix = DEFAULT_ATOMIC_REDIS_LOCK_STORE_KEY_PREFIX
        if not key_prefix:
            return
        if isinstance(key_prefix, str) and key_prefix.isalnum():
            self.key_prefix = (
                key_prefix + ":" + DEFAULT_ATOMIC_REDIS_LOCK_STORE_KEY_PREFIX
            )
        else:
            structlogger.warning(
                "atomic_redis_lock_store.default_instead_of_invalid_key_prefix",
                event_info=(
                    f"Omitting provided non-alphanumeric redis key prefix: "
                    f"'{key_prefix}'. Using default '{self.key_prefix}' instead."
                ),
            )

    def get_lock(self, conversation_id: Text) -> Optional[TicketLock]:
        """Retrieve a lock, or None if no ticket is stored."""
        tickets = {
            ticket.number: ticket
            for ticket in self._stored_tickets(self._lock_key(conversation_id)).values()
        }
        if not tickets:
            structlogger.debug(
                "atomic_redis_lock_store.get_lock_key_not_found",
                event_info=(
                    f"The lock store does not contain any tickets for "
                    f"conversation '{conversation_id}'."
                ),
            )
            return None
        return TicketLock(
            conversation_id, deque(tickets[number] for number in sorted(tickets))
        )

    def delete_lock(self, conversation_id: Text) -> None:
        """Delete every ticket of a lock.

        The counter stays until the hash expires, so numbers are not reused
        while a holder of a deleted ticket may still release it.
        """
        key = self._lock_key(conversation_id)
        tickets = list(self._stored_tickets(key))
        if not tickets or not self._hdel(key, tickets):
            structlogger.debug(
                "atomic_redis_lock_store.delete_lock_key_not_found",
                event_info=(
                    f"The lock store does not contain any tickets for "
                    f"conversation '{conversation_id}'."
                ),
            )
            return None
        log_deletion(conversation_id, deletion_successful=True)

    def save_lock(self, lock: TicketLock) -> None:
        """Commit the newest ticket of ``lock`` to storage.

        The store's own paths never call this; it implements the storage
        contract for direct callers. The hash's expiry only ever grows, and
        the counter is raised to the saved ticket's number if it is lower, so
        ``issue_ticket`` never reuses it.
        """
        if not lock.tickets:
            structlogger.debug(
                "atomic_redis_lock_store.save_lock_skipped.no_tickets",
                event_info=(
                    f"No tickets to persist for conversation "
                    f"'{lock.conversation_id}'. Skipping save."
                ),
            )
            return None

        ticket = lock.tickets[-1]
        if ticket.has_expired():
            return None

        key = self._lock_key(lock.conversation_id)

        def store_ticket(watched: WatchedKey) -> QueueWrites:
            fields = watched.hgetall()
            stored_tickets = _stored_tickets(fields)
            counter = max(_last_issued(fields), ticket.number)
            ttl_ms = _growing_ttl_ms(
                watched.pttl(),
                [*(t.expires for t in stored_tickets.values()), ticket.expires],
            )

            def queue_writes(pipe: Any) -> None:
                pipe.hset(
                    key,
                    mapping={
                        LAST_ISSUED_TICKET_NUMBER_FIELD: counter,
                        str(ticket.number): ticket.dumps(),
                    },
                )
                pipe.pexpire(key, ttl_ms)

            return queue_writes

        with raising_as_lock_error(LockError):
            run_watched(self.red, key, store_ticket)

    def issue_ticket(
        self, conversation_id: Text, lock_lifetime: float = LOCK_LIFETIME
    ) -> int:
        """Issue a new ticket for a conversation.

        The number is allocated and the ticket stored in one transaction on
        the conversation's hash, so no other worker can see the new number
        without its ticket. The hash's expiry only ever grows.
        """
        structlogger.debug(
            "atomic_redis_lock_store.issue_ticket",
            event_info=f"Issuing ticket for conversation '{conversation_id}'.",
        )
        key = self._lock_key(conversation_id)
        issued: List[Ticket] = []

        def add_ticket(watched: WatchedKey) -> QueueWrites:
            fields = watched.hgetall()
            stored_tickets = _stored_tickets(fields)
            ticket = Ticket(_last_issued(fields) + 1, time.time() + lock_lifetime)
            issued.append(ticket)
            expired = [f for f, t in stored_tickets.items() if t.has_expired()]
            ttl_ms = _growing_ttl_ms(
                watched.pttl(),
                [*(t.expires for t in stored_tickets.values()), ticket.expires],
            )

            def queue_writes(pipe: Any) -> None:
                if expired:
                    pipe.hdel(key, *expired)
                pipe.hset(
                    key,
                    mapping={
                        LAST_ISSUED_TICKET_NUMBER_FIELD: ticket.number,
                        str(ticket.number): ticket.dumps(),
                    },
                )
                pipe.pexpire(key, ttl_ms)

            return queue_writes

        with raising_as_lock_error(LockError):
            run_watched(self.red, key, add_ticket)
        return issued[-1].number

    def update_lock(self, conversation_id: Text) -> None:
        """Remove expired tickets from storage.

        Nothing is written back, so a poll cannot restore a ticket that
        another worker released in the meantime.
        """
        key = self._lock_key(conversation_id)
        expired = [
            field
            for field, ticket in self._stored_tickets(key).items()
            if ticket.has_expired()
        ]
        if expired:
            self._hdel(key, expired)

    def finish_serving(self, conversation_id: Text, ticket_number: int) -> None:
        """Finish serving a ticket by removing it from storage."""
        self._hdel(self._lock_key(conversation_id), [str(ticket_number)])

    def cleanup(self, conversation_id: Text, ticket_number: int) -> None:
        """Remove ``ticket_number``; the hash expires after its retention.

        The base class deletes the lock when no ticket is left, but another
        worker can issue a ticket between that check and the delete, which
        would then remove its ticket and restart the counter.
        """
        self.finish_serving(conversation_id, ticket_number)

    def _ticket_is_gone(self, lock: TicketLock, ticket: int) -> bool:
        # A ticket is never written back once removed, so a waiter whose
        # ticket expired or was lost (for example in a failover) fails now
        # instead of polling until the conversation's other tickets are done.
        return not any(
            stored.number == ticket and not stored.has_expired()
            for stored in lock.tickets
        )

    def _lock_key(self, conversation_id: Text) -> Text:
        return self.key_prefix + conversation_id

    def _stored_tickets(self, key: Text) -> Dict[Text, Ticket]:
        # A field that is not a ticket raises LockError like issuing does.
        with raising_as_lock_error(LockError):
            return _stored_tickets(run_command(self.red, key, "HGETALL"))

    def _hdel(self, key: Text, fields: List[Text]) -> int:
        with raising_as_lock_error(LockError):
            return run_command(self.red, key, "HDEL", fields)


def _decode(value: Any) -> Text:
    return value.decode("utf-8") if isinstance(value, bytes) else value


def _load_ticket(serialised_ticket: Any) -> Ticket:
    return Ticket.from_dict(json.loads(_decode(serialised_ticket)))


def _stored_tickets(fields: Dict[Any, Any]) -> Dict[Text, Ticket]:
    """Return the tickets in a lock hash by field name, without the counter."""
    return {
        _decode(field): _load_ticket(value)
        for field, value in fields.items()
        if _decode(field) != LAST_ISSUED_TICKET_NUMBER_FIELD
    }


def _last_issued(fields: Dict[Any, Any]) -> int:
    for field, value in fields.items():
        if _decode(field) == LAST_ISSUED_TICKET_NUMBER_FIELD:
            return int(value)
    return 0


def _growing_ttl_ms(current_ttl_ms: int, expiries: List[float]) -> int:
    """Return an expiry that keeps the current one and retains ``expiries``.

    The result outlasts the latest of ``expiries`` by
    ``COUNTER_RETENTION_SECONDS``. ``current_ttl_ms`` is Redis ``PTTL``:
    negative when the key is missing or has no expiry.
    """
    retain_until = max(expiries) + COUNTER_RETENTION_SECONDS
    needed_ms = math.ceil((retain_until - time.time()) * 1000)
    return max(1, current_ttl_ms, needed_ms)
