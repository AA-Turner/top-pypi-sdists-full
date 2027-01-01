"""The outbox: measurements kept until the server accepts them."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Collection
from dataclasses import dataclass, replace

from ovok_sdk.errors import OvokErrorDetails, OvokValidationError
from ovok_sdk.http.request import RequestOptions
from ovok_sdk.outbox.drafts import OutboxDraft, delete_draft, item_of, keeps_progress
from ovok_sdk.outbox.handovers import GUEST_OWNER_KEY, Handovers, sending_owner
from ovok_sdk.outbox.legacy_queue import LegacyQueueImport
from ovok_sdk.outbox.models import (
    FlushReport,
    OutboxDeleteTarget,
    OutboxFlushResult,
    OutboxHeldItem,
    OutboxItem,
    OutboxItemSummary,
    OutboxSentItem,
    OutboxSnapshot,
    Resource,
    newest_first,
    observations_of,
)
from ovok_sdk.outbox.policy import RequestBudget
from ovok_sdk.outbox.runner import OutboxRunner, OutboxTransport, RunnerPorts
from ovok_sdk.outbox.snapshot import build_snapshot
from ovok_sdk.outbox.store import OutboxStore
from ovok_sdk.outbox.triggers import OutboxConnectivity, OutboxLifecycle
from ovok_sdk.storage import OvokStorage

STARTUP_DELAY_MS = 1_000
ENQUEUE_DELAY_MS = 1_000
NO_ACCOUNT_FOR_DELETE = "No user is signed in; the outbox keeps items per account."

SnapshotListener = Callable[[OutboxSnapshot], None]
SessionChanges = Callable[[Callable[[], None]], Callable[[], None]]

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class LegacyQueue:
    """Where the old single-key offline queue was kept.

    Attributes:
        storage: The client's storage.
        key: The queue's storage key.
    """

    storage: OvokStorage
    key: str


@dataclass(frozen=True)
class OutboxSettings:
    """What the outbox needs from the client around it.

    Attributes:
        store: Where items are kept.
        transport: Sends one request of items.
        owner_key: Returns the current owner: an account, the guest, or None.
        signed_in_profile: Returns the signed-in profile's reference.
        on_session_change: Subscribes a callback to sign-ins, account switches and sign-outs.
        connectivity: Tells the outbox when the network returns.
        lifecycle: Tells the outbox when the app comes to the foreground.
        request_budget: Requests the outbox may make in 30 seconds.
        now: Returns the current time, in epoch milliseconds.
        legacy_queue: The old queue whose readings move into the outbox at start.
    """

    store: OutboxStore
    transport: OutboxTransport
    owner_key: Callable[[], str | None]
    signed_in_profile: Callable[[], str]
    on_session_change: SessionChanges
    connectivity: OutboxConnectivity
    lifecycle: OutboxLifecycle
    request_budget: int
    now: Callable[[], int]
    legacy_queue: LegacyQueue | None = None


class OutboxResource:
    """Measurements waiting to be sent, kept until the server accepts them; access it as `ovok.outbox`.

    Saves go in here first, so a reading is never lost to a dropped connection. A daemon thread
    sends them newest first, within the rate limit, 1 second after they are queued and again
    whenever a retry is due, the connection returns or an account signs in.

    Args:
        settings: What the outbox needs from the client.

    Examples:
        ```python
        snapshot = ovok.outbox.snapshot()
        result = ovok.outbox.flush()
        ```
    """

    def __init__(self, settings: OutboxSettings) -> None:
        self._settings = settings
        legacy_queue = _legacy_queue_import_of(settings.legacy_queue)
        self._store = settings.store if legacy_queue is None else legacy_queue.track_removals(settings.store)
        self._now = settings.now
        self._writes = threading.RLock()
        self._listeners: list[SnapshotListener] = []
        self._notifications = 0
        self._notifications_lock = threading.Lock()
        ports = RunnerPorts(
            self._store,
            settings.transport,
            lambda: sending_owner(settings.owner_key()),
            settings.now,
            self._notify_listeners,
        )
        self._runner = OutboxRunner(ports, RequestBudget(settings.request_budget), self._writes)
        self._handovers = Handovers(
            self._store, self._writes, settings.owner_key, settings.signed_in_profile, self._send_and_notify
        )
        self._import_legacy_queue(legacy_queue, settings.store)
        self._runner.wake(STARTUP_DELAY_MS)
        settings.connectivity.subscribe(self._send_now)
        settings.lifecycle.subscribe(self._send_now)
        settings.on_session_change(self._on_session_change)

    def snapshot(self) -> OutboxSnapshot:
        """Return what the signed-in account has waiting and what the outbox is doing now.

        Returns:
            The snapshot; empty while nobody is signed in.
        """
        return build_snapshot(self._stored_summaries(), self._runner.view(), len(self._handovers.held_summaries()))

    def items(self) -> list[OutboxItemSummary]:
        """Return the signed-in account's items in any state, newest first, without their entries.

        Returns:
            The items.
        """
        return sorted(self._stored_summaries(), key=newest_first)

    def recently_sent(self) -> list[OutboxSentItem]:
        """Return the last 50 items the server accepted, newest first.

        Returns:
            The sent items.
        """
        return self._runner.recently_sent()

    def subscribe(self, listener: SnapshotListener) -> Callable[[], None]:
        """Call `listener` with the snapshot now and after every change.

        The listener runs on the thread that made the change; it must not call `flush` or save.

        Args:
            listener: Called with each snapshot.

        Returns:
            A function that stops the calls.
        """
        self._listeners.append(listener)
        self._notify_listeners()
        return lambda: self._unsubscribe(listener)

    def flush(self, options: RequestOptions | None = None) -> OutboxFlushResult:
        """Send what is due now and return when nothing more can go.

        Args:
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The counts of this flush.
        """
        report = self._flush_report(options)
        return OutboxFlushResult(sent=report.sent, rejected=report.rejected, pending=self.snapshot().pending)

    def resend(self, ids: Collection[str] | None = None) -> int:
        """Put refused items back to pending, as if they had not been tried.

        Args:
            ids: The items to resend; every refused item when omitted.

        Returns:
            How many items went back to pending.
        """
        refused = [
            summary
            for summary in self._stored_summaries()
            if summary.state == "rejected" and (ids is None or summary.id in ids)
        ]
        with self._writes:
            for summary in refused:
                item = self._store.get(summary.id)
                if item is not None:
                    self._store.put(_resent(item))
        self._runner.wake(0)
        return len(refused)

    def held(self) -> list[OutboxHeldItem]:
        """Return the signed-in account's held readings, newest first, for asking who was measured.

        Returns:
            The held readings; empty while nobody is signed in.
        """
        return self._handovers.held()

    def discard(self, item_id: str) -> None:
        """Delete an item that has not been sent; a reading discarded here is not saved.

        Args:
            item_id: The item's ID.
        """
        with self._writes:
            self._runner.supersede(item_id)
            self._store.remove(item_id)
        self._notify_listeners()

    def pending_observations(self) -> list[Resource]:
        """Return the Observations of the pending items, to show readings that are not saved yet.

        Returns:
            The Observations.
        """
        pending = [item for item in self.items() if item.state == "pending" and item.kind != "delete"]
        items = [self._store.get(summary.id) for summary in pending]
        return [observation for item in items if item is not None for observation in observations_of(item)]

    def enqueue_delete(self, target: OutboxDeleteTarget) -> None:
        """Queue the deletion of the Observations with an identifier, for readings saved before.

        A pending save of the same identifier is cancelled first, so it cannot come back after
        the delete. A guest's readings never reached the server, so for a guest only that happens.

        Args:
            target: The identifier and, optionally, the patient.

        Raises:
            OvokValidationError: There is no account to queue for.
        """
        owner_key = self._settings.owner_key()
        if owner_key is None:
            raise OvokValidationError(OvokErrorDetails(NO_ACCOUNT_FOR_DELETE))
        self._cancel_pending_saves(owner_key, target)
        if owner_key == GUEST_OWNER_KEY:
            self._notify_listeners()
            return
        if target.patient_id:
            subject = f"Patient/{target.patient_id}"
        else:
            subject = self._settings.signed_in_profile()
        self._enqueue(owner_key, [delete_draft(target, subject, owner_key, self._now())])

    def adopt(self, patient_id: str | None = None) -> int:
        """Hand every item saved while nobody was signed in to the signed-in account, then send them.

        Args:
            patient_id: The patient the readings belong to; the signed-in profile when omitted.

        Returns:
            How many items it handed over.

        Raises:
            OvokValidationError: Nobody is signed in.
        """
        return self._handovers.adopt(patient_id)

    def assign(self, patient_id: str, ids: Collection[str] | None = None) -> int:
        """Hand held readings to the signed-in account as readings of the patient, then send them.

        Args:
            patient_id: The measured patient.
            ids: The held readings to hand over; all of them when omitted.

        Returns:
            How many items it handed over.

        Raises:
            OvokValidationError: Nobody is signed in.
        """
        return self._handovers.assign(patient_id, ids)

    def _enqueue(self, owner_key: str, drafts: list[OutboxDraft]) -> None:
        with self._writes:
            for draft in drafts:
                self._store_draft(owner_key, draft)
        self._runner.wake(ENQUEUE_DELAY_MS)
        self._notify_listeners()

    def _flush_report(self, options: RequestOptions | None = None) -> FlushReport:
        return self._runner.flush(options)

    def _store_draft(self, owner_key: str, draft: OutboxDraft) -> None:
        existing = self._store.get(draft.id)
        if keeps_progress(existing, draft):
            return
        self._runner.supersede(draft.id)
        created_at = self._now() if existing is None else existing.created_at
        self._store.put(item_of(draft, owner_key, created_at))

    def _cancel_pending_saves(self, owner_key: str, target: OutboxDeleteTarget) -> None:
        with self._writes:
            for summary in self._store.summaries(owner_key):
                item = self._store.get(summary.id) if summary.kind != "delete" and summary.state == "pending" else None
                if item is not None and _saves_identifier(item, target):
                    self._runner.supersede(summary.id)
                    self._store.remove(summary.id)

    def _stored_summaries(self) -> list[OutboxItemSummary]:
        owner_key = self._settings.owner_key()
        return [] if owner_key is None else self._store.summaries(owner_key)

    def _import_legacy_queue(self, legacy_queue: LegacyQueueImport | None, store: OutboxStore) -> None:
        if legacy_queue is None:
            return
        try:
            legacy_queue.move_into(store, self._now())
        except Exception as error:
            _LOGGER.error("outbox.import-failed", extra={"error": type(error).__name__})

    def _send_now(self) -> None:
        self._runner.wake(0)

    def _send_and_notify(self) -> None:
        self._runner.wake(0)
        self._notify_listeners()

    def _on_session_change(self) -> None:
        self._runner.wake(0)
        if self._listeners:
            threading.Thread(target=self._notify_listeners, daemon=True).start()

    def _unsubscribe(self, listener: SnapshotListener) -> None:
        if listener in self._listeners:
            self._listeners.remove(listener)

    def _notify_listeners(self) -> None:
        with self._notifications_lock:
            self._notifications += 1
            notification = self._notifications
        if not self._listeners:
            return
        try:
            snapshot = self.snapshot()
        except Exception as error:
            _LOGGER.error("outbox.snapshot-failed", extra={"error": type(error).__name__})
            return
        if notification != self._notifications:
            return
        for listener in tuple(self._listeners):
            try:
                listener(snapshot)
            except Exception as error:
                _LOGGER.warning("outbox.listener-failed", extra={"error": type(error).__name__})


def _legacy_queue_import_of(legacy_queue: LegacyQueue | None) -> LegacyQueueImport | None:
    return None if legacy_queue is None else LegacyQueueImport(legacy_queue.storage, legacy_queue.key)


def _resent(item: OutboxItem) -> OutboxItem:
    return replace(item, state="pending", attempts=0, next_attempt_at=0, last_failure=None)


def _saves_identifier(item: OutboxItem, target: OutboxDeleteTarget) -> bool:
    return any(
        identifier.get("system") == target.system and identifier.get("value") == target.value
        for observation in observations_of(item)
        for identifier in observation.get("identifier", [])
    )
