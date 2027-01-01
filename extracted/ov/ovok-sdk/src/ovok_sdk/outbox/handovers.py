"""Hands the guest's items, and an account's held readings, to the signed-in account."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Collection
from dataclasses import replace

from ovok_sdk.errors import OvokErrorDetails, OvokValidationError
from ovok_sdk.outbox.models import (
    BundleEntry,
    OutboxHeldItem,
    OutboxItemSummary,
    Resource,
    newest_first,
    observations_of,
)
from ovok_sdk.outbox.store import OutboxStore
from ovok_sdk.resources.measurement_entries import encode_search_value, is_observation

GUEST_OWNER_KEY = "guest"
"""The owner of what is saved while nobody is signed in; `adopt` hands it on, it is never sent before."""

GUEST_PATIENT_ID = "guest"
"""The patient a guest's Observations name until `adopt` names the real one."""

GUEST_SUBJECT = f"Patient/{GUEST_PATIENT_ID}"
HELD_PREFIX = "held:"

_LOGGER = logging.getLogger(__name__)


def sending_owner(owner_key: str | None) -> str | None:
    """Return the account an owner's items are sent for; a guest's wait for `adopt`.

    Args:
        owner_key: The current owner.

    Returns:
        The owner, or None for a guest.
    """
    return None if owner_key == GUEST_OWNER_KEY else owner_key


def held_owner_key(owner_key: str) -> str:
    """Return the owner of the readings an account keeps until it names who was measured.

    Args:
        owner_key: The account.

    Returns:
        The held readings' owner; `adopt` never takes them.
    """
    return f"{HELD_PREFIX}{owner_key}"


class Handovers:
    """Moves items to the signed-in account, naming the patient as their Observations' subject.

    Args:
        store: Where items are kept.
        writes: The lock every change to the store takes.
        owner_key: Returns the current owner.
        signed_in_profile: Returns the signed-in profile's reference.
        changed: Called after a handover, to send and tell subscribers.
    """

    def __init__(
        self,
        store: OutboxStore,
        writes: threading.RLock,
        owner_key: Callable[[], str | None],
        signed_in_profile: Callable[[], str],
        changed: Callable[[], None],
    ) -> None:
        self._store = store
        self._writes = writes
        self._owner_key = owner_key
        self._signed_in_profile = signed_in_profile
        self._changed = changed

    def held_summaries(self) -> list[OutboxItemSummary]:
        """Return the signed-in account's held readings, without their entries."""
        owner_key = sending_owner(self._owner_key())
        return [] if owner_key is None else self._store.summaries(held_owner_key(owner_key))

    def held(self) -> list[OutboxHeldItem]:
        """Return the signed-in account's held readings, newest first."""
        items = [self._store.get(summary.id) for summary in sorted(self.held_summaries(), key=newest_first)]
        return [
            OutboxHeldItem(id=item.id, created_at=item.created_at, observations=observations_of(item))
            for item in items
            if item is not None
        ]

    def adopt(self, patient_id: str | None) -> int:
        """Hand the guest's items to the signed-in account; returns how many."""
        owner_key = self._signed_in_owner("adopt a guest's readings")
        patient = f"Patient/{patient_id}" if patient_id else self._signed_in_profile()
        return self._hand_over("outbox.adopted", GUEST_OWNER_KEY, owner_key, patient, None)

    def assign(self, patient_id: str, ids: Collection[str] | None) -> int:
        """Hand the signed-in account's held readings, all or those in `ids`, to it; returns how many."""
        owner_key = self._signed_in_owner("assign held readings")
        patient = f"Patient/{patient_id}"
        return self._hand_over("outbox.assigned", held_owner_key(owner_key), owner_key, patient, ids)

    def _signed_in_owner(self, purpose: str) -> str:
        owner_key = sending_owner(self._owner_key())
        if owner_key is None:
            message = f"No user is signed in; sign in to {purpose}."
            raise OvokValidationError(OvokErrorDetails(message))
        return owner_key

    def _hand_over(
        self, event: str, from_owner: str, to_owner: str, patient: str, ids: Collection[str] | None
    ) -> int:
        with self._writes:
            handed = [
                summary
                for summary in self._store.summaries(from_owner)
                if ids is None or summary.id in ids
            ]
            for summary in handed:
                item = self._store.get(summary.id)
                if item is not None:
                    entries = [_adopted_entry(entry, patient) for entry in item.entries]
                    self._store.put(replace(item, owner_key=to_owner, entries=entries))
        _LOGGER.info(event, extra={"items": len(handed)})
        self._changed()
        return len(handed)


def _adopted_entry(entry: BundleEntry, patient: str) -> BundleEntry:
    adopted = dict(entry)
    resource = entry.get("resource")
    if is_observation(resource):
        adopted["resource"] = _adopted_observation(resource, patient)
    request = entry.get("request")
    if request:
        adopted["request"] = {
            key: _adopted_search(value, patient) if key in {"url", "ifNoneExist"} else value
            for key, value in request.items()
        }
    return adopted


def _adopted_observation(observation: Resource, patient: str) -> Resource:
    adopted = dict(observation)
    if observation.get("subject", {}).get("reference") == GUEST_SUBJECT:
        adopted["subject"] = {"reference": patient}
    if "identifier" in observation:
        adopted["identifier"] = [_adopted_identifier(identifier, patient) for identifier in observation["identifier"]]
    return adopted


def _adopted_identifier(identifier: Resource, patient: str) -> Resource:
    prefix = f"{GUEST_SUBJECT}/"
    value = identifier.get("value") or ""
    if not value.startswith(prefix):
        return identifier
    return {**identifier, "value": f"{patient}/{value[len(prefix) :]}"}


def _adopted_search(search: str, patient: str) -> str:
    return search.replace(encode_search_value(GUEST_SUBJECT), encode_search_value(patient))
