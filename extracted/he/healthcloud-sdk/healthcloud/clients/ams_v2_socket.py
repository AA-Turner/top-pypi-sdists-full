"""Native V2 sockets with reception-only default and explicit command sends."""

import json
import logging
from math import isfinite
from time import monotonic
from types import TracebackType
from typing import Never, cast
from urllib.parse import urlencode, urlsplit
from uuid import uuid4

from pydantic import SecretStr
from websockets.exceptions import WebSocketException
from websockets.sync.client import ClientConnection, reconnect

from ..config import normalize_base_url
from ..errors import V2SocketError
from ..models.ams_v2 import (
    V2ActionCommand,
    V2ChatCommand,
    V2OwnedRun,
    V2PatientBindingResult,
    V2SocketAuth,
    V2SocketBootstrap,
    V2SocketCapabilities,
    V2SocketEvent,
    V2SocketHistory,
    V2SocketReplay,
)
from .ams import _origin, _patient_token

_PROTOCOLS = frozenset(
    {
        "dbos_signin_v1",
        "dbos_signin_cards_v1",
        "dbos_signin_actions_v1",
        "dbos_signin_booking_v1",
        "dbos_signin_cta_v1",
        "dbos_signin_insurance_v1",
    }
)
_ERRORS = (WebSocketException, OSError, TimeoutError, ValueError, TypeError, RecursionError)
_MAX_BYTES = 256 * 1024
_READ_SECONDS = 10


class _ReadIdle(TimeoutError):
    pass


class _NoRedirect(reconnect):
    def process_redirect(self, exc: Exception) -> Exception | str:
        return exc


def _raise_safe(error: Exception) -> Never:
    # Even callers inside their own except block must not attach private context.
    try:
        raise error from None
    finally:
        error.__context__ = None


def _identity(value: str) -> str:
    if (
        not isinstance(value, str)
        or not 1 <= len(value) <= 128
        or "/" in value
        or any(character.isspace() or ord(character) < 32 or ord(character) == 127 for character in value)
    ):
        raise ValueError("Invalid socket identity")
    return value


def _input(base_url, tenant_id, agent_id, run, origin, patient, patient_access_token, replay_since, capabilities=None):
    valid = False
    try:
        base = urlsplit(normalize_base_url(base_url))
        if base.path != "/api/ams" or type(replay_since) is not int or not 0 <= replay_since <= 2**63 - 1:
            raise ValueError
        _identity(tenant_id)
        _identity(agent_id)
        origin = _origin(origin)
        if not isinstance(run, V2OwnedRun):
            raise ValueError
        run = V2OwnedRun.model_validate(vars(run))
        if run.protocol not in _PROTOCOLS:
            raise ValueError
        patient_id = None
        token = None
        if patient is not None or patient_access_token is not None:
            if not isinstance(patient, V2PatientBindingResult) or patient_access_token is None:
                raise ValueError
            patient = V2PatientBindingResult.model_validate(vars(patient))
            if patient.run_id != run.run_id:
                raise ValueError
            patient_id = _identity(patient.patient_id)
            token = _patient_token(patient_access_token)
        query = urlencode(
            {
                "session_id": tenant_id + "/" + (patient_id or "anonymous-" + uuid4().hex),
                "agent_id": agent_id,
                "transport": run.protocol,
                "run_id": run.run_id,
                "replay_since": replay_since,
                "anonymous": "0" if patient_id else "1",
            }
        )
        uri = ("wss" if base.scheme == "https" else "ws") + "://" + base.netloc + "/ws?" + query
        frame = {
            "type": "auth",
            "run_id": run.run_id,
            "run_secret": run.run_secret.get_secret_value(),
            "client": {"platform": "terminal", "supported_actions": [], "read_only": True},
        }
        if capabilities is not None:
            if type(capabilities) is not V2SocketCapabilities:
                raise ValueError
            capabilities = V2SocketCapabilities.model_validate(vars(capabilities))
            required = {"login"}
            if run.protocol in {
                "dbos_signin_actions_v1",
                "dbos_signin_booking_v1",
                "dbos_signin_cta_v1",
                "dbos_signin_insurance_v1",
            }:
                required.add("slot_picker")
            if run.protocol == "dbos_signin_booking_v1":
                required.add("confirm")
            if not required.issubset(capabilities.supported_actions):
                raise ValueError
            frame["client"] = {
                "platform": "terminal",
                "supported_actions": list(capabilities.supported_actions),
                "read_only": False,
            }
        if token is not None:
            frame.update(token=token, patient_id=patient_id)
        valid = True
    except ValueError, TypeError, AttributeError, RecursionError:
        pass
    if not valid:
        _raise_safe(ValueError("Invalid V2 socket input"))
    return uri, origin, json.dumps(frame), run.run_id, run.protocol, patient_id, capabilities


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _constant(_value):
    raise ValueError("Nonfinite JSON")


def _float(value):
    result = float(value)
    if not isfinite(result):
        raise ValueError("Nonfinite JSON")
    return result


def _receive(ws: ClientConnection, deadline: float) -> V2SocketEvent:
    while True:
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise _ReadIdle
        try:
            raw = ws.recv(timeout=remaining)
        except TimeoutError:
            raise _ReadIdle from None
        if not isinstance(raw, str) or len(raw.encode("utf-8")) > _MAX_BYTES:
            raise ValueError("Invalid text frame")
        frame = V2SocketEvent.model_validate(
            json.loads(raw, object_pairs_hook=_object, parse_constant=_constant, parse_float=_float)
        )
        if frame.type != "ping":
            return frame
        ws.send('{"type":"pong"}')


def _bootstrap(ws, run_id, protocol, patient_id, agent_id, replay_since):
    deadline = monotonic() + _READ_SECONDS
    auth_frame = _receive(ws, deadline)
    if auth_frame.type != "auth_ok":
        raise ValueError("Invalid bootstrap order")
    auth = V2SocketAuth.model_validate(auth_frame.payload)
    if (
        auth.run_id != run_id
        or auth.protocol != protocol
        or auth.patient_id != patient_id
        or agent_id not in auth.agent_ids
        or len(set(auth.agent_ids)) != len(auth.agent_ids)
        or set(auth.agent_ids) != set(auth.agent_names)
        or auth.last_event_seq < replay_since
    ):
        raise ValueError("Invalid bootstrap authority")
    for identifier in auth.agent_ids:
        _identity(identifier)
    history_frame = _receive(ws, deadline)
    if history_frame.type != "history":
        raise ValueError("Invalid bootstrap order")
    history = V2SocketHistory.model_validate(history_frame.payload)
    replay_frame = _receive(ws, deadline)
    if replay_frame.type != "event_replay":
        raise ValueError("Invalid bootstrap order")
    replay = V2SocketReplay.model_validate(replay_frame.payload)
    previous = replay_since
    for event in replay.events:
        seq = event.payload.get("event_seq")
        if type(seq) is not int or not previous < seq <= auth.last_event_seq:
            raise ValueError("Invalid replay sequence")
        previous = seq
    return V2SocketBootstrap(auth=auth, history=history, replay=replay)


class V2SocketConnection:
    """One serial receive pump; no command API or automatic reconnect."""

    def __init__(self) -> None:
        self._manager: _NoRedirect | None = None
        self._ws: ClientConnection | None = None
        self._bootstrap: V2SocketBootstrap | None = None
        self._cursor: int | None = None

    def __repr__(self) -> str:
        return "<V2SocketConnection " + ("open" if self._ws is not None else "closed") + ">"

    @property
    def bootstrap(self) -> V2SocketBootstrap:
        if self._bootstrap is None:
            _raise_safe(V2SocketError("V2 socket is closed"))
        return self._bootstrap.model_copy(deep=True)

    @property
    def replay_cursor(self) -> int:
        if self._cursor is None:
            _raise_safe(V2SocketError("V2 socket is closed"))
        return self._cursor

    def receive_event(self, *, timeout: float = _READ_SECONDS) -> V2SocketEvent | None:
        if type(timeout) not in (int, float) or not 0 < timeout <= _READ_SECONDS or not isfinite(timeout):
            _raise_safe(ValueError("Invalid V2 receive timeout"))
        if self._ws is None:
            _raise_safe(V2SocketError("V2 socket is closed"))
        try:
            event = _receive(self._ws, monotonic() + timeout)
            if event.type in {"auth_ok", "history", "event_replay", "error"}:
                raise ValueError("Unexpected control frame")
        except _ReadIdle:
            return None
        except _ERRORS:
            pass
        else:
            return event
        self.close()
        _raise_safe(V2SocketError("V2 socket receive failed"))

    def close(self) -> None:
        manager, ws = self._manager, self._ws
        self._manager = self._ws = self._bootstrap = self._cursor = None
        if manager is not None and ws is not None:
            try:
                manager.__exit__(None, None, None)
            except _ERRORS:
                pass

    def __enter__(self) -> V2SocketConnection:
        if self._ws is None:
            _raise_safe(V2SocketError("V2 socket is closed"))
        return self

    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None:
        self.close()


class V2ChatConnection(V2SocketConnection):
    """Explicit command sends. The server owns ordering and durable idempotence."""

    def __init__(self, capabilities: V2SocketCapabilities, protocol: str) -> None:
        super().__init__()
        self._capabilities: V2SocketCapabilities | None = capabilities
        self._protocol: str | None = protocol
        self._commands: dict[str, str] = {}

    def send_command(self, command: V2ChatCommand | V2ActionCommand) -> None:
        if self._ws is None or self._capabilities is None:
            _raise_safe(V2SocketError("V2 socket is closed"))
        valid = False
        try:
            if type(command) not in {V2ChatCommand, V2ActionCommand}:
                raise ValueError
            command = type(command).model_validate(vars(command))
            payload = command.payload
            if isinstance(command, V2ChatCommand):
                if payload.cta_confirmation is not None and self._protocol not in {
                    "dbos_signin_cta_v1",
                    "dbos_signin_insurance_v1",
                }:
                    raise ValueError
            elif "proposal_id" in payload.data:
                if self._protocol != "dbos_signin_booking_v1" or "confirm" not in self._capabilities.supported_actions:
                    raise ValueError
            elif (
                self._protocol
                not in {
                    "dbos_signin_actions_v1",
                    "dbos_signin_booking_v1",
                    "dbos_signin_cta_v1",
                    "dbos_signin_insurance_v1",
                }
                or "slot_picker" not in self._capabilities.supported_actions
            ):
                raise ValueError
            value = command.model_dump(mode="json", exclude_none=True)
            value["payload"]["previous_turn_id"] = payload.previous_turn_id
            if isinstance(command, V2ActionCommand) and "proposal_id" in payload.data:
                # A status lookup's explicit null is not absent consent.
                value["payload"]["data"]["approved"] = payload.data["approved"]
            wire = json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))
            if len(wire.encode("utf-8")) > _MAX_BYTES:
                raise ValueError
            original = self._commands.get(payload.turn_id)
            if (original is not None and original != wire) or (original is None and len(self._commands) >= 256):
                raise ValueError
            valid = True
        except _ERRORS:
            pass
        if not valid:
            _raise_safe(ValueError("Invalid V2 command"))
        sent = False
        try:
            self._ws.send(wire)
            sent = True
        except _ERRORS:
            pass
        if not sent:
            self.close()
            _raise_safe(V2SocketError("V2 socket send failed; outcome unknown; retry only the original command"))
        self._commands[payload.turn_id] = wire

    def close(self) -> None:
        self._commands.clear()
        self._capabilities = self._protocol = None
        super().close()

    def __enter__(self) -> V2ChatConnection:
        super().__enter__()
        return self


def _open_v2_connection(
    base_url: str,
    tenant_id: str,
    agent_id: str,
    run: V2OwnedRun,
    *,
    origin: str,
    patient: V2PatientBindingResult | None = None,
    patient_access_token: str | SecretStr | None = None,
    replay_since: int = 0,
    capabilities: V2SocketCapabilities | None = None,
) -> V2SocketConnection:
    """Authenticate and bootstrap once. Caller supplies fresh authority on reconnect."""
    uri, origin, frame, run_id, protocol, patient_id, capabilities = _input(
        base_url, tenant_id, agent_id, run, origin, patient, patient_access_token, replay_since, capabilities
    )
    logger = logging.Logger("healthcloud.v2.private")
    logger.disabled = True
    logger.propagate = False
    connection = V2SocketConnection() if capabilities is None else V2ChatConnection(capabilities, protocol)
    ready = False
    phase = "open"
    try:
        connection._manager = _NoRedirect(
            uri,
            origin=origin,
            proxy=None,
            compression=None,
            logger=logger,
            open_timeout=10,
            close_timeout=5,
            max_size=_MAX_BYTES,
            max_queue=16,
            ping_interval=None,
        )
        connection._ws = connection._manager.__enter__()
        phase = "bootstrap"
        connection._ws.send(frame)
        connection._bootstrap = _bootstrap(connection._ws, run_id, protocol, patient_id, agent_id, replay_since)
        connection._cursor = (
            connection._bootstrap.auth.last_event_seq if connection._bootstrap.replay.complete else replay_since
        )
        ready = True
    except _ERRORS:
        pass
    finally:
        if not ready:
            connection.close()
    if not ready:
        _raise_safe(V2SocketError("V2 socket " + phase + " failed"))
    return connection


def open_v2_socket(
    base_url: str,
    tenant_id: str,
    agent_id: str,
    run: V2OwnedRun,
    *,
    origin: str,
    patient: V2PatientBindingResult | None = None,
    patient_access_token: str | SecretStr | None = None,
    replay_since: int = 0,
) -> V2SocketConnection:
    """Reception-only bootstrap; caller supplies fresh authority on explicit reopen."""
    return _open_v2_connection(
        base_url,
        tenant_id,
        agent_id,
        run,
        origin=origin,
        patient=patient,
        patient_access_token=patient_access_token,
        replay_since=replay_since,
    )


def open_v2_chat_socket(
    base_url: str,
    tenant_id: str,
    agent_id: str,
    run: V2OwnedRun,
    *,
    capabilities: V2SocketCapabilities,
    origin: str,
    patient: V2PatientBindingResult | None = None,
    patient_access_token: str | SecretStr | None = None,
    replay_since: int = 0,
) -> V2ChatConnection:
    """Open once with explicit host-rendered actions; sends/retries remain caller-owned."""
    if capabilities is None:
        _raise_safe(ValueError("Invalid V2 socket input"))
    return cast(
        V2ChatConnection,
        _open_v2_connection(
            base_url,
            tenant_id,
            agent_id,
            run,
            origin=origin,
            patient=patient,
            patient_access_token=patient_access_token,
            replay_since=replay_since,
            capabilities=capabilities,
        ),
    )
