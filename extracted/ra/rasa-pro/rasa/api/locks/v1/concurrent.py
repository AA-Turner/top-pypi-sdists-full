"""Concurrent Redis lock store."""

from __future__ import annotations

import json
import time
from collections import deque
from typing import Deque, Optional, Text

import structlog
from pydantic import ValidationError

from rasa.api.locks._deprecation import warn_deprecated_lock_store
from rasa.api.locks._ticket_lock import LOCK_LIFETIME, log_deletion
from rasa.api.locks.v1.base import BaseLockStore
from rasa.api.locks.v1.exceptions import LockError
from rasa.api.locks.v1.types import LockStoreSettings, Ticket, TicketLock
from rasa.core.iam_credentials_providers.credentials_provider_protocol import (
    SupportedServiceType,
)
from rasa.core.redis_connection_factory import (
    DeploymentMode,
    RedisConfig,
    RedisConnectionFactory,
)
from rasa.shared.exceptions import RasaException

DEFAULT_REDIS_DB = 1
DEFAULT_PORT = 6379
DEFAULT_HOSTNAME = "localhost"
DEFAULT_SOCKET_TIMEOUT_IN_SECONDS = 10
LAST_ISSUED_TICKET_NUMBER_SUFFIX = "last_issued_ticket_number"
DEFAULT_CONCURRENT_REDIS_LOCK_STORE_KEY_PREFIX = "concurrent_lock:"
# Redis KEYS and SCAN treat these as glob metacharacters. A backslash matches
# the following character literally.
_REDIS_GLOB_METACHARACTERS = str.maketrans(
    {
        "\\": r"\\",
        "*": r"\*",
        "?": r"\?",
        "[": r"\[",
        "]": r"\]",
    }
)

structlogger = structlog.get_logger()


def _escape_redis_glob(value: Text) -> Text:
    """Escape Redis glob metacharacters so ``value`` matches as literal text."""
    return value.translate(_REDIS_GLOB_METACHARACTERS)


class ConcurrentTicketLock(TicketLock):
    def concurrent_issue_ticket(self, lifetime: float, ticket_number: int) -> int:
        """Issue a new ticket and return its number."""
        ticket = Ticket(ticket_number, time.time() + lifetime)
        self.tickets.append(ticket)
        return ticket_number


class ConcurrentRedisLockStore(BaseLockStore):
    """Concurrent Redis lock store.

    Ticket numbers are issued with Redis ``INCR`` and each ticket is stored
    under its own key. This class replaces issue and release for that layout.
    Waiting and cleanup come from :class:`~rasa.api.locks.v1.base.BaseLockStore`.
    ``create_lock`` comes from that base and uses :class:`ConcurrentTicketLock`.

    Deprecated: :class:`~rasa.api.locks.v1.atomic_redis.AtomicRedisLockStore`
    replaces it. Creating it, or a subclass, warns once per process and class.
    """

    ticket_lock_type = ConcurrentTicketLock
    lock_error = LockError

    def __init__(self) -> None:
        """Create an unconnected concurrent Redis lock store."""
        super().__init__()
        warn_deprecated_lock_store(type(self), "ConcurrentRedisLockStore")

    def connect(self, settings: LockStoreSettings) -> None:
        """Configure the store using Mantle settings."""
        params = settings.params
        host = params.get("host", DEFAULT_HOSTNAME)
        port = params.get("port", DEFAULT_PORT)
        db = params.get("db", DEFAULT_REDIS_DB)
        username = params.get("username")
        password = params.get("password")
        use_ssl = bool(params.get("use_ssl", False))
        ssl_certfile = params.get("ssl_certfile")
        ssl_keyfile = params.get("ssl_keyfile")
        ssl_ca_certs = params.get("ssl_ca_certs")
        key_prefix = params.get("key_prefix")
        socket_timeout = params.get("socket_timeout", DEFAULT_SOCKET_TIMEOUT_IN_SECONDS)
        deployment_mode = params.get("deployment_mode", DeploymentMode.STANDARD.value)
        endpoints = params.get("endpoints", [])
        sentinel_service = params.get("sentinel_service")

        try:
            redis_config = RedisConfig(
                host=host,
                port=port,
                service_type=SupportedServiceType.LOCK_STORE,
                db=db,
                username=username,
                password=password,
                use_ssl=use_ssl,
                ssl_certfile=ssl_certfile,
                ssl_keyfile=ssl_keyfile,
                ssl_ca_certs=ssl_ca_certs,
                socket_timeout=socket_timeout,
                deployment_mode=deployment_mode,
                endpoints=endpoints,
                sentinel_service=sentinel_service,
            )
            self.red = RedisConnectionFactory.create_connection(redis_config)
        except ValidationError as error:
            raise RasaException(f"Invalid Redis configuration: {error}") from error

        self.deployment_mode = deployment_mode
        self.key_prefix = DEFAULT_CONCURRENT_REDIS_LOCK_STORE_KEY_PREFIX
        if key_prefix:
            structlogger.debug(
                "concurrent_redis_lock_store._set_key_prefix.non_default_key_prefix",
                event_info=f"Setting non-default redis key prefix: '{key_prefix}'.",
            )
            self._set_key_prefix(key_prefix)

    def _set_key_prefix(self, key_prefix: Text) -> None:
        if isinstance(key_prefix, str) and key_prefix.isalnum():
            self.key_prefix = (
                key_prefix + ":" + DEFAULT_CONCURRENT_REDIS_LOCK_STORE_KEY_PREFIX
            )
        else:
            structlogger.warning(
                "concurrent_redis_lock_store._set_key_prefix.default_instead_of_invalid_key_prefix",
                event_info=(
                    f"Omitting provided non-alphanumeric "
                    f"redis key prefix: '{key_prefix}'. "
                    f"Using default '{self.key_prefix}' instead."
                ),
            )

    def _scan_cluster_keys(self, pattern: Text) -> list:
        """Scan keys in cluster mode with proper cursor handling."""
        keys = []
        cursor = 0

        while True:
            try:
                cursor, batch_keys = self.red.scan(cursor, match=pattern, count=100)
                keys.extend(batch_keys)

                if isinstance(cursor, dict):
                    if all(value == 0 for value in cursor.values()):
                        break
                elif cursor == 0:
                    break
            except Exception as error:
                structlogger.warning(
                    "concurrent_redis_lock_store._get_keys_by_pattern.scan_interrupted",
                    event_info=f"SCAN interrupted in cluster mode: {error}. "
                    f"Returning {len(keys)} keys found so far.",
                )
                break

        return keys

    def _get_keys_by_pattern(self, pattern: Text) -> list:
        """Get keys by pattern, using SCAN for cluster mode and KEYS for others."""
        if self.deployment_mode == DeploymentMode.CLUSTER.value:
            return self._scan_cluster_keys(pattern)
        return self.red.keys(pattern)

    def _lock_key_pattern(self, conversation_id: Text, suffix: Text) -> Text:
        """Build a Redis glob that matches only this conversation's keys.

        ``conversation_id`` is escaped so a sender id cannot widen the scan to
        other conversations. ``suffix`` keeps the intentional glob, such as
        ``:[0-9]*`` or ``:*``.
        """
        return f"{self.key_prefix}{_escape_redis_glob(conversation_id)}{suffix}"

    def _is_conversation_key(self, conversation_id: Text, key: Text) -> bool:
        """Return whether ``key`` belongs exactly to ``conversation_id``.

        The Redis glob is only a coarse prefilter. A conversation id that is a
        prefix of another id can still match sibling keys, so keep only ticket
        numbers and the last-issued counter for this conversation.
        """
        key_prefix = f"{self.key_prefix}{conversation_id}:"
        if not key.startswith(key_prefix):
            return False
        key_suffix = key[len(key_prefix) :]
        return (
            key_suffix.isascii() and key_suffix.isdigit()
        ) or key_suffix == LAST_ISSUED_TICKET_NUMBER_SUFFIX

    def _conversation_keys(self, conversation_id: Text, suffix: Text) -> list:
        """Return Redis keys that belong exactly to ``conversation_id``."""
        pattern = self._lock_key_pattern(conversation_id, suffix)
        keys = []
        for key in self._get_keys_by_pattern(pattern):
            key_str = key.decode("utf-8") if isinstance(key, bytes) else key
            if self._is_conversation_key(conversation_id, key_str):
                keys.append(key)
        return keys

    def get_lock(self, conversation_id: Text) -> Optional[ConcurrentTicketLock]:
        """Retrieve a lock."""
        tickets: Deque[Ticket] = deque()

        for key in self._conversation_keys(conversation_id, ":[0-9]*"):
            serialised_ticket = self.red.get(key)
            if serialised_ticket:
                if isinstance(serialised_ticket, bytes):
                    serialised_ticket = serialised_ticket.decode("utf-8")
                tickets.appendleft(Ticket.from_dict(json.loads(serialised_ticket)))

        if not tickets:
            structlogger.debug(
                "concurrent_redis_lock_store.get_lock_key_not_found",
                event_info=(
                    f"The lock store does not contain any key-value "
                    f"items for conversation '{conversation_id}'. "
                ),
            )
            return None

        tickets = deque(sorted(tickets, key=lambda ticket: ticket.number))
        return ConcurrentTicketLock(conversation_id, tickets)

    def delete_lock(self, conversation_id: Text) -> None:
        """Delete a lock."""
        redis_keys = self._conversation_keys(conversation_id, ":*")

        if not redis_keys:
            structlogger.debug(
                "concurrent_redis_lock_store.delete_lock_key_not_found",
                event_info=(
                    f"The lock store does not contain any key-value "
                    f"items for conversation '{conversation_id}'."
                ),
            )
            return None

        log_deletion(
            conversation_id, deletion_successful=bool(self.red.delete(*redis_keys))
        )

    def save_lock(self, lock: TicketLock) -> None:
        """Commit the newest ticket to storage."""
        if not lock.tickets:
            structlogger.debug(
                "concurrent_redis_lock_store.save_lock_skipped.no_tickets",
                event_info=(
                    f"No tickets to persist for conversation "
                    f"'{lock.conversation_id}'. Skipping save."
                ),
            )
            return None

        last_issued_ticket = lock.tickets[-1]
        ttl = int(last_issued_ticket.expires - time.time())
        if ttl <= 0:
            return None

        key = (
            self.key_prefix
            + lock.conversation_id
            + ":"
            + str(last_issued_ticket.number)
        )
        self.red.set(name=key, value=last_issued_ticket.dumps(), ex=ttl)

    def increment_ticket_number(self, lock: TicketLock) -> int:
        """Use a Redis atomic transaction to increment the ticket number."""
        last_issued_key = (
            self.key_prefix
            + lock.conversation_id
            + ":"
            + LAST_ISSUED_TICKET_NUMBER_SUFFIX
        )
        return self.red.incr(name=last_issued_key)

    def issue_ticket(
        self, conversation_id: Text, lock_lifetime: float = LOCK_LIFETIME
    ) -> int:
        """Issue a new ticket for a conversation."""
        structlogger.debug(
            "concurrent_redis_lock_store.issue_ticket",
            event_info=f"Issuing ticket for conversation '{conversation_id}'.",
        )
        try:
            lock = self.get_or_create_lock(conversation_id)
            lock.remove_expired_tickets()
            ticket_number = self.increment_ticket_number(lock)
            lock.concurrent_issue_ticket(lock_lifetime, ticket_number)
            self.save_lock(lock)
            return ticket_number
        except Exception as error:
            raise LockError(f"Error while acquiring lock. Error:\n{error}")

    def finish_serving(self, conversation_id: Text, ticket_number: int) -> None:
        """Finish serving a ticket by removing it from storage."""
        ticket_key = self.key_prefix + conversation_id + ":" + str(ticket_number)
        self.red.delete(ticket_key)
