"""The websocket Subscriptions of one `ovok.realtime.subscribe` call, kept bound on one socket."""

from __future__ import annotations

import logging
import random
import threading
import time
from collections.abc import Callable, Sequence
from contextlib import ExitStack
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from ovok_sdk.auth.session import Session
from ovok_sdk.clock import MS_PER_SECOND, Clock, epoch_ms
from ovok_sdk.errors import OvokError, OvokErrorDetails, OvokServiceError
from ovok_sdk.http.client import HttpClient
from ovok_sdk.resources.fhir import FhirResource
from ovok_sdk.resources.realtime_binding import RealtimeBinding, fetch_realtime_binding
from ovok_sdk.resources.realtime_socket import RealtimeSocket, WebSocketConnect, websocket_connect
from ovok_sdk.resources.session import SessionResource

if TYPE_CHECKING:
    from ovok_sdk.resources.realtime import RealtimeNotificationHandler

TOKEN_REFRESH_MARGIN_SECONDS = 5 * 60.0
TOKEN_REFRESH_MIN_DELAY_SECONDS = 60.0
INITIAL_RECONNECT_DELAY_SECONDS = 1.0
MAX_RECONNECT_DELAY_SECONDS = 30.0
SOCKET_OPEN_TIMEOUT_SECONDS = 10.0
REFRESH_NOW = 0.0

SUBSCRIPTION_REASON = "Ovok SDK realtime subscription"
MISSING_SUBSCRIPTION_ID = "The realtime subscription response did not include an id."

# What the server answers for the binding of a Subscription it no longer has.
FORGOTTEN_SUBSCRIPTION_STATUSES = frozenset({400, 404, 410})

_LOGGER = logging.getLogger(__name__)


def jittered(delay: float) -> float:
    """Spread a reconnect delay over its upper half, so clients dropped together do not return together.

    Args:
        delay: The backoff delay in seconds.

    Returns:
        A delay between half of `delay` and `delay`.
    """
    return delay / 2 + random.uniform(0, delay / 2)


@dataclass
class _RealtimeEntry:
    """One subscribed search: its Subscription and, once fetched, the token that binds it to the socket.

    Attributes:
        criteria: The FHIR search.
        subscription_id: The Subscription's ID, once created.
        binding: The latest binding, once fetched.
    """

    criteria: str
    subscription_id: str | None = None
    binding: RealtimeBinding | None = None


class RealtimeConnection:
    """Creates a Subscription per criteria, binds them all on one socket and keeps it connected.

    A daemon thread owns the socket: it pings, refreshes bindings before they expire and reconnects
    with jittered exponential backoff. The handler runs on that thread.

    Args:
        http: The FHIR HTTP client.
        fhir: Creates and deletes the Subscriptions.
        base_url: The API base URL the socket must stay on.
        session: Pauses the socket on sign-out and rebinds on a new token.
        criteria: The FHIR searches to subscribe to.
        handler: Called with each event notification.
        clock: Current time in epoch milliseconds.
    """

    def __init__(
        self,
        http: HttpClient,
        fhir: FhirResource,
        base_url: str,
        session: SessionResource,
        criteria: Sequence[str],
        handler: RealtimeNotificationHandler,
        clock: Clock = epoch_ms,
    ) -> None:
        self._http = http
        self._fhir = fhir
        self._base_url = base_url
        self._session = session
        self._entries = [_RealtimeEntry(each) for each in criteria]
        self._handler = handler
        self._clock = clock
        self._state = threading.Condition()
        self._socket: RealtimeSocket | None = None
        self._worker: threading.Thread | None = None
        self._remove_session_listener: Callable[[], None] = lambda: None
        self._profile_reference: str | None = None
        self._access_token: str | None = None
        self._reconnect_delay = INITIAL_RECONNECT_DELAY_SECONDS
        self._refresh_at = REFRESH_NOW
        self._fresh_bindings = False
        self._paused = False
        self._stopped = False
        self._deleted = False

    def start(self) -> None:
        """Create the Subscriptions, fetch their bindings and connect the socket in the background.

        Raises:
            OvokConfigError: The `realtime` extra is not installed.
            OvokError: A Subscription or binding could not be created.
        """
        connect = websocket_connect()
        for entry in self._entries:
            entry.subscription_id = self._create_subscription(entry.criteria)
        session = self._session.current()
        self._profile_reference = None if session is None else session.profile.reference
        self._access_token = None if session is None else session.access_token
        self._remove_session_listener = self._session.on_change(self._session_changed)
        self._bind_entries()
        self._fresh_bindings = True
        self._worker = threading.Thread(target=self._run, args=(connect,), name="ovok-realtime", daemon=True)
        self._worker.start()

    def unsubscribe(self) -> None:
        """Close the socket and delete every Subscription; a second call does nothing.

        Raises:
            OvokError: A Subscription could not be deleted.
        """
        if self._deleted:
            return
        self._stop()
        if self._worker is not None and self._worker is not threading.current_thread():
            self._worker.join()
        for entry in self._entries:
            if entry.subscription_id is not None:
                _delete_subscription(self._fhir, entry.subscription_id)
        self._deleted = True

    def _run(self, connect: WebSocketConnect) -> None:
        while self._wait_while_paused():
            with ExitStack() as closing:
                try:
                    websocket = closing.enter_context(self._open_websocket(connect))
                except Exception:  # the next attempt follows the backoff
                    _LOGGER.exception("realtime.connect_failed")
                else:
                    self._serve(RealtimeSocket(websocket, self._handler, self._handshaken))
            self._back_off()

    def _open_websocket(self, connect: WebSocketConnect) -> Any:
        if not self._fresh_bindings:
            self._bind_entries()
        self._fresh_bindings = False
        return connect(self._entries[0].binding.url, open_timeout=SOCKET_OPEN_TIMEOUT_SECONDS)

    def _serve(self, socket: RealtimeSocket) -> None:
        if not self._adopt(socket):
            return
        socket.bind(self._tokens())
        while socket.is_open:
            socket.serve_until(self._refresh_at)
            if socket.is_open and time.monotonic() >= self._refresh_at:
                self._refresh_bindings(socket)
        with self._state:
            if self._socket is socket:
                self._socket = None

    def _adopt(self, socket: RealtimeSocket) -> bool:
        with self._state:
            if self._stopped or self._paused:
                return False
            self._socket = socket
            return True

    def _back_off(self) -> None:
        with self._state:
            if self._stopped or self._paused:
                return
            delay = jittered(self._reconnect_delay)
            self._reconnect_delay = min(self._reconnect_delay * 2, MAX_RECONNECT_DELAY_SECONDS)
            _LOGGER.warning("realtime.reconnecting", extra={"delay_ms": round(delay * MS_PER_SECOND)})
            self._state.wait_for(lambda: self._stopped or self._paused, timeout=delay)

    def _wait_while_paused(self) -> bool:
        with self._state:
            self._state.wait_for(lambda: self._stopped or not self._paused)
            return not self._stopped

    def _handshaken(self) -> None:
        self._reconnect_delay = INITIAL_RECONNECT_DELAY_SECONDS

    def _stop(self) -> None:
        with self._state:
            self._stopped = True
            socket, self._socket = self._socket, None
            self._state.notify_all()
        self._remove_session_listener()
        if socket is not None:
            socket.close(self._tokens())

    def _session_changed(self, session: Session | None) -> None:
        if session is None:
            self._pause()
            return
        if self._profile_reference is not None and session.profile.reference != self._profile_reference:
            threading.Thread(target=self._unsubscribe_quietly, name="ovok-realtime-stop", daemon=True).start()
            return
        self._profile_reference = session.profile.reference
        if self._paused:
            self._resume()
            return
        if session.access_token != self._access_token:
            self._access_token = session.access_token
            self._refresh_at = REFRESH_NOW

    def _pause(self) -> None:
        with self._state:
            self._paused = True
            socket, self._socket = self._socket, None
        if socket is not None:
            socket.close()

    def _resume(self) -> None:
        with self._state:
            self._paused = False
            self._state.notify_all()

    def _unsubscribe_quietly(self) -> None:
        try:
            self.unsubscribe()
        except OvokError:
            _LOGGER.warning("realtime.unsubscribe_failed", exc_info=True)

    def _refresh_bindings(self, socket: RealtimeSocket) -> None:
        try:
            bindings = [self._fetch_binding(entry) for entry in self._entries]
        except OvokError:
            _LOGGER.warning("realtime.binding_refresh_failed", exc_info=True)
            socket.close()
            return
        self._assign(bindings)
        socket.bind(self._tokens())

    def _bind_entries(self) -> None:
        self._assign([self._binding_or_fresh_subscription(entry) for entry in self._entries])

    def _assign(self, bindings: list[RealtimeBinding]) -> None:
        for entry, binding in zip(self._entries, bindings):
            entry.binding = binding
        self._schedule_binding_refresh()

    def _schedule_binding_refresh(self) -> None:
        """Every token is fetched again before the first of them expires."""
        expires_at_ms = min(entry.binding.expires_at_ms for entry in self._entries if entry.binding)
        until_expiry = (expires_at_ms - self._clock()) / MS_PER_SECOND
        delay = max(TOKEN_REFRESH_MIN_DELAY_SECONDS, until_expiry - TOKEN_REFRESH_MARGIN_SECONDS)
        self._refresh_at = time.monotonic() + delay

    def _binding_or_fresh_subscription(self, entry: _RealtimeEntry) -> RealtimeBinding:
        """A refused binding of a Subscription that bound before gets a fresh Subscription.

        The server forgets a websocket Subscription once its socket has been gone a while. One refused
        before it ever bound ends the connection instead of retrying.
        """
        try:
            return self._fetch_binding(entry)
        except OvokError as error:
            if not _is_forgotten_subscription(error):
                raise
            if entry.binding is None:
                self._unsubscribe_quietly()
                raise
        self._replace_subscription(entry)
        return self._binding_or_fresh_subscription(entry)

    def _replace_subscription(self, entry: _RealtimeEntry) -> None:
        forgotten = entry.subscription_id
        entry.binding = None
        entry.subscription_id = self._create_subscription(entry.criteria)
        if forgotten is not None:
            try:
                self._fhir.delete("Subscription", forgotten)
            except OvokError:
                _LOGGER.debug("realtime.forgotten_subscription_kept", extra={"subscription": forgotten}, exc_info=True)

    def _create_subscription(self, criteria: str) -> str:
        created = self._fhir.create(
            {
                "resourceType": "Subscription",
                "status": "active",
                "reason": SUBSCRIPTION_REASON,
                "criteria": criteria,
                "channel": {"type": "websocket"},
            }
        )
        subscription_id = (created or {}).get("id")
        if not subscription_id:
            raise OvokServiceError(OvokErrorDetails(MISSING_SUBSCRIPTION_ID))
        return subscription_id

    def _fetch_binding(self, entry: _RealtimeEntry) -> RealtimeBinding:
        return fetch_realtime_binding(self._http, entry.subscription_id or "", self._base_url)

    def _tokens(self) -> list[str]:
        return [entry.binding.token for entry in self._entries if entry.binding]


def _is_forgotten_subscription(error: OvokError) -> bool:
    return error.status in FORGOTTEN_SUBSCRIPTION_STATUSES


def _delete_subscription(fhir: FhirResource, subscription_id: str) -> None:
    """One the server already forgot counts as deleted, so a gone Subscription never keeps the others alive."""
    try:
        fhir.delete("Subscription", subscription_id)
    except OvokError as error:
        if not _is_forgotten_subscription(error):
            raise
