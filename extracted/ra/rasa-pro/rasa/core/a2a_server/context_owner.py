"""Bind an A2A ``context_id`` to the authenticated caller that first used it.

The owner is the stamp written on the newest A2A user event, so a restart or
an eviction does not hand the conversation to the next caller. Stamps read
from the tracker are cached in memory. A context with no stamp yet receives a
provisional in-memory binding until its first authenticated turn is stored.
Unauthenticated callers are not recorded.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from a2a.server.context import ServerCallContext

from rasa.core.a2a_server.a2a_message_cache import caller_scope
from rasa.core.constants import A2A_CALLER_METADATA_KEY, RASA_A2A_INPUT_CHANNEL
from rasa.shared.core.events import UserUttered

if TYPE_CHECKING:
    from rasa.core.a2a_server.auth import A2ABearerAuthValidator
    from rasa.shared.core.trackers import DialogueStateTracker

_MAX_CONTEXT_OWNERS = 10_000

CONTEXT_NOT_FOUND_MESSAGE = "Context not found."

# Stamps are only written for an authenticated caller. When auth is not
# configured there is no verification key, so this constant keeps tests that
# inject an authenticated user deterministic. Production auth uses the JWT
# verification key instead.
UNCONFIGURED_OWNER_STAMP_KEY = b"rasa-a2a-context-owner"

OwnerLookup = Callable[[str], Awaitable[str | None]]
ProvisionalOwnerReservation = tuple[str, object]


class ContextOwnerLookupFailed(Exception):
    """The persisted owner of a context could not be read."""


def owner_stamp_key(auth_validator: A2ABearerAuthValidator | None) -> bytes:
    """Return the HMAC key for owner stamps.

    The key is the validator's already-loaded verification material: the shared
    secret for HS256/HS512, or the public-key PEM for asymmetric algorithms.
    Replacing that material makes existing stamps stop matching. Without a
    validator there is no key to load, and no authenticated caller to stamp.
    """
    if auth_validator is None:
        return UNCONFIGURED_OWNER_STAMP_KEY
    return auth_validator.verification_key.encode("utf-8")


def caller_owner_stamp(context: ServerCallContext | None, key: bytes) -> str | None:
    """Return the opaque owner stamp, or None when the caller is unauthenticated.

    The stamp is the HMAC-SHA256 hex of :func:`caller_scope` under ``key``.
    Tracker events then hold a keyed digest, not the JWT subject.
    """
    if context is None or not context.user.is_authenticated:
        return None
    owner = caller_scope(context)
    if not owner:
        return None
    return hmac.new(key, owner.encode("utf-8"), hashlib.sha256).hexdigest()


def owner_stamp_from_tracker(tracker: DialogueStateTracker | None) -> str | None:
    """Return the owner stamp on the newest A2A user event, or None.

    Events from other channels are skipped. An A2A user event with no stamp
    is unclaimed: older stamps are not consulted, because a mismatched send
    is rejected before it can append one.
    """
    if tracker is None:
        return None
    for event in reversed(tracker.events):
        if not isinstance(event, UserUttered):
            continue
        if event.input_channel != RASA_A2A_INPUT_CHANNEL:
            continue
        metadata = event.metadata or {}
        stamp = metadata.get(A2A_CALLER_METADATA_KEY)
        if isinstance(stamp, str) and stamp:
            return stamp
        return None
    return None


class A2AContextOwnerRegistry:
    """Cache the persisted owner stamp of each ``context_id``.

    Insertion order is the eviction order. A repeat claim by the same caller
    refreshes that order. A different caller is refused and the binding stays.
    """

    def __init__(
        self,
        *,
        owner_lookup: OwnerLookup,
        max_owners: int = _MAX_CONTEXT_OWNERS,
    ) -> None:
        """Create a registry.

        Args:
            owner_lookup: Reads the persisted stamp on a cache miss.
            max_owners: How many context bindings to keep. The oldest is dropped.
        """
        if max_owners < 1:
            raise ValueError("max_owners must be at least 1.")
        self._max_owners = max_owners
        self._owners: dict[str, tuple[str, object | None]] = {}
        self._lock = asyncio.Lock()
        self._owner_lookup = owner_lookup

    def cached_owner(self, context_id: str) -> str | None:
        """Return the bound stamp, or None when this process has not seen it."""
        binding = self._owners.get(context_id)
        return binding[0] if binding is not None else None

    async def claim(self, context_id: str, owner: str) -> bool:
        """Return whether ``owner`` may send on ``context_id``.

        A cache hit is decided under the lock. A miss reads the persisted
        stamp without holding the lock. The lock is reacquired and the cache
        is checked again before either the persisted owner or the caller is
        bound. A lookup that cannot read the store raises instead of looking
        unclaimed. Returns False when a different owner holds it.

        Raises:
            ContextOwnerLookupFailed: The owner lookup raised. Nothing is bound.
        """
        allowed, _ = await self.claim_with_reservation(context_id, owner)
        return allowed

    async def claim_with_reservation(
        self, context_id: str, owner: str
    ) -> tuple[bool, ProvisionalOwnerReservation | None]:
        """Claim a context and return a rollback handle for a new provisional claim.

        Only the call that creates a provisional binding receives a handle. The
        caller must release it when it rejects the request before the turn can
        write an owner stamp. A later claim that finds the binding already
        there — provisional or persisted, by the same owner or not — never
        receives one, so a rejected retry cannot drop a binding that an
        earlier, still-running request for the same context depends on.
        """
        async with self._lock:
            if context_id in self._owners:
                return self._claim_cached(context_id, owner)

        persisted = await self._read_persisted_owner(context_id)
        if not persisted:
            return await self._bind_if_unclaimed(
                context_id, owner, owner, provisional=True
            )
        return await self._bind_if_unclaimed(
            context_id, owner, persisted, provisional=False
        )

    async def _bind_if_unclaimed(
        self,
        context_id: str,
        owner: str,
        owner_to_bind: str,
        *,
        provisional: bool,
    ) -> tuple[bool, ProvisionalOwnerReservation | None]:
        """Bind ``owner_to_bind`` unless a concurrent claim bound the context."""
        async with self._lock:
            if context_id in self._owners:
                return self._claim_cached(context_id, owner)
            reservation = object() if provisional else None
            self._remember(context_id, owner_to_bind, reservation)
            if owner_to_bind != owner:
                return False, None
            return (
                True,
                (owner, reservation) if reservation is not None else None,
            )

    async def release_provisional(
        self,
        context_id: str,
        reservation: ProvisionalOwnerReservation,
    ) -> None:
        """Remove the exact provisional claim that has not reached a turn."""
        owner, token = reservation
        async with self._lock:
            binding = self._owners.get(context_id)
            if binding is not None and binding[0] == owner and binding[1] is token:
                self._owners.pop(context_id)

    async def _read_persisted_owner(self, context_id: str) -> str | None:
        """Return the tracker stamp. The registry lock is not held."""
        try:
            return await self._owner_lookup(context_id)
        except Exception as exc:
            # A raised store error must fail closed. Swallowing it would treat
            # the conversation as unclaimed and let the caller in.
            raise ContextOwnerLookupFailed(context_id) from exc

    def _claim_cached(
        self, context_id: str, owner: str
    ) -> tuple[bool, ProvisionalOwnerReservation | None]:
        """Accept a cached binding, refreshing it but never issuing a handle.

        The handle for a provisional binding is minted once, by whichever call
        created it (see ``_bind_if_unclaimed``). A later claim that finds the
        binding already there — even from the same owner — must not mint a
        new one: that would let this claim's own rejection release a binding
        the earlier request that created it is still relying on.
        """
        cached_owner, reservation = self._owners[context_id]
        if cached_owner != owner:
            return False, None
        self._remember(context_id, owner, reservation)
        return True, None

    def _remember(
        self, context_id: str, owner: str, reservation: object | None
    ) -> None:
        """Store ``owner`` and drop the oldest bindings past the cap.

        The caller holds ``_lock``. Re-inserting an existing key moves it to
        the newest position so an active context is not evicted first.
        """
        cached = self._owners.get(context_id)
        if cached is not None and cached[0] == owner:
            self._owners.pop(context_id, None)
        while len(self._owners) >= self._max_owners:
            oldest_context_id = next(iter(self._owners))
            self._owners.pop(oldest_context_id, None)
        self._owners[context_id] = (owner, reservation)
