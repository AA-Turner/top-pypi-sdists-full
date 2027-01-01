"""Native transport behavior with synthetic messages and actual local socket peers."""

import json
import logging
from collections import deque
from contextlib import contextmanager
from copy import deepcopy
from threading import Thread
from time import monotonic, sleep
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

import pytest
from pydantic import SecretStr
from websockets.exceptions import WebSocketException
from websockets.sync.server import serve

from healthcloud.clients import ams_v2_socket as transport
from healthcloud.errors import V2SocketError
from healthcloud.models.ams_v2 import (
    V2ActionCommand,
    V2ActionPayload,
    V2ChatCommand,
    V2ChatPayload,
    V2CTAConfirmation,
    V2OwnedRun,
    V2PatientBindingResult,
    V2SocketCapabilities,
    V2SocketEvent,
    V2TurnAck,
)

RUN = "11111111-1111-4111-8111-111111111111"
OPERATION = "22222222-2222-4222-8222-222222222222"
PRIVATE = "SYNTHETIC_PRIVATE_SOCKET_SENTINEL"
PROTOCOLS = (
    "dbos_signin_v1",
    "dbos_signin_cards_v1",
    "dbos_signin_actions_v1",
    "dbos_signin_booking_v1",
    "dbos_signin_cta_v1",
    "dbos_signin_insurance_v1",
)


def owned(**updates):
    return V2OwnedRun(run_id=RUN, run_secret=SecretStr("s" * 43), protocol=PROTOCOLS[0]).model_copy(update=updates)


def patient(**updates):
    return V2PatientBindingResult(
        status="bound", run_id=RUN, operation_id=OPERATION, patient_id="synthetic-patient", last_turn_id=None
    ).model_copy(update=updates)


def envelope(kind, payload):
    return json.dumps({"type": kind, "payload": payload})


def bootstrap(*, identity=None, protocol=PROTOCOLS[0], agent="entry", head=0, events=None, complete=True):
    return [
        envelope(
            "auth_ok",
            {
                "runtime": "dbos",
                "run_id": RUN,
                "patient_id": identity,
                "protocol": protocol,
                "signin_outcome": {"private": PRIVATE},
                "booking_outcome": None,
                "response_suggestions": {"nested": [PRIVATE]},
                "last_turn_id": None,
                "last_event_seq": head,
                "pending_actions": [{"type": "login", "private": PRIVATE}],
                "agent_ids": [agent],
                "agent_names": {agent: "Synthetic entry"},
            },
        ),
        envelope("history", {"messages": [{"role": "assistant", "content": PRIVATE}], "complete": complete}),
        envelope("event_replay", {"events": events or [], "complete": complete}),
    ]


def open_connection(**kwargs):
    values = {
        "base_url": "https://ams.example.invalid/api/ams",
        "tenant_id": "tenant",
        "agent_id": "entry",
        "run": owned(),
        "origin": "https://console.example.invalid",
    }
    values.update(kwargs)
    return transport.open_v2_socket(**values)


def test_explicit_chat_capabilities_and_readonly_preservation(connector):
    values = dict(
        base_url="https://ams.example.invalid/api/ams",
        tenant_id="tenant",
        agent_id="entry",
        run=owned(),
        origin="https://console.example.invalid",
        capabilities=V2SocketCapabilities(supported_actions=("login",)),
    )
    with transport.open_v2_chat_socket(**values) as connection:
        command = V2ChatCommand(payload=V2ChatPayload(content=PRIVATE, turn_id=OPERATION, previous_turn_id=None))
        before = connection.bootstrap
        connection.send_command(command)
        connection.send_command(command)
        assert connector.sockets[-1].sent[-1] == {
            "type": "chat",
            "payload": {"content": PRIVATE, "turn_id": OPERATION, "previous_turn_id": None},
        }
        assert connector.sockets[-1].sent[-2] == connector.sockets[-1].sent[-1]
        assert connector.sockets[-1].sent[0]["client"] == {
            "platform": "terminal",
            "supported_actions": ["login"],
            "read_only": False,
        }
        assert connection.bootstrap == before and connection.replay_cursor == 0
    with open_connection() as readonly:
        assert connector.sockets[-1].sent[0]["client"]["read_only"] is True
        with pytest.raises(AttributeError):
            readonly.send_command(command)


def chat_command(**changes):
    return V2ChatCommand(payload=V2ChatPayload(content=PRIVATE, turn_id=OPERATION, previous_turn_id=None, **changes))


def open_chat(connector, protocol="dbos_signin_cta_v1", **changes):
    connector.messages = bootstrap(protocol=protocol)
    values = dict(
        base_url="https://ams.example.invalid/api/ams",
        tenant_id="tenant",
        agent_id="entry",
        run=owned(protocol=protocol),
        origin="https://console.example.invalid",
        capabilities=V2SocketCapabilities(supported_actions=("login", "slot_picker", "confirm")),
    )
    values.update(changes)
    return transport.open_v2_chat_socket(**values)


@pytest.mark.parametrize("readonly", [True, False])
def test_insurance_protocol_bootstrap_keeps_outcomes_private(connector, readonly):
    protocol = "dbos_signin_insurance_v1"
    connector.messages = bootstrap(protocol=protocol)
    auth = json.loads(connector.messages[0])
    auth["payload"].update(insurance_outcome={"private": PRIVATE}, pharmacy_outcome={"private": PRIVATE})
    connector.messages[0] = json.dumps(auth)
    if readonly:
        connection = open_connection(run=owned(protocol=protocol))
    else:
        connection = transport.open_v2_chat_socket(
            "https://ams.example.invalid/api/ams",
            "tenant",
            "entry",
            owned(protocol=protocol),
            origin="https://console.example.invalid",
            capabilities=V2SocketCapabilities(supported_actions=("login", "slot_picker")),
        )
    with connection:
        assert connection.bootstrap.auth.insurance_outcome == {"private": PRIVATE}
        assert connection.bootstrap.auth.pharmacy_outcome == {"private": PRIVATE}
        assert PRIVATE not in repr(connection.bootstrap.auth)
        assert connector.sockets[-1].sent[0]["client"] == {
            "platform": "terminal",
            "read_only": readonly,
            "supported_actions": [] if readonly else ["login", "slot_picker"],
        }


def test_insurance_protocol_requires_supported_slot_capability(connector):
    with pytest.raises(ValueError, match="Invalid V2 socket input"):
        open_chat(
            connector,
            "dbos_signin_insurance_v1",
            capabilities=V2SocketCapabilities(supported_actions=("login",)),
        )
    assert connector.calls == []


@pytest.mark.parametrize("actions", [(), ("login", "login"), ("confirm",), ("login", "unknown"), ["login"], None])
def test_invalid_chat_capabilities_fail_before_io(connector, actions):
    invalid = V2SocketCapabilities.model_construct(supported_actions=actions)
    with pytest.raises(ValueError, match="Invalid V2 socket input") as caught:
        open_chat(connector, capabilities=invalid)
    assert connector.calls == []
    assert caught.value.__cause__ is caught.value.__context__ is None


@pytest.mark.parametrize("content", ["", "x" * 16385, None, True, 3, "\ud800"])
def test_command_models_reject_invalid_wire_terms(connector, content):
    payload = V2ChatPayload.model_construct(content=content, turn_id=OPERATION, previous_turn_id=None)
    invalid = V2ChatCommand.model_construct(payload=payload)
    with open_chat(connector) as connection:
        count = len(connector.sockets[0].sent)
        with pytest.raises(ValueError, match="^Invalid V2 command$") as caught:
            connection.send_command(invalid)
        assert len(connector.sockets[0].sent) == count
        assert caught.value.__cause__ is caught.value.__context__ is None


@pytest.mark.parametrize("content", ["x", "x" * 16384, "😀" * 16384])
def test_chat_content_boundaries_send_exact_text(connector, content):
    with open_chat(connector) as connection:
        connection.send_command(V2ChatCommand(payload=V2ChatPayload(content=content, turn_id=OPERATION)))
    assert connector.sockets[0].sent[-1]["payload"]["content"] == content


@pytest.mark.parametrize(
    "field,value", [("turn_id", "bad"), ("turn_id", True), ("previous_turn_id", "bad"), ("previous_turn_id", OPERATION)]
)
def test_constructed_command_identity_refused(connector, field, value):
    invalid = chat_command().payload.model_copy(update={field: value})
    with open_chat(connector) as connection, pytest.raises(ValueError, match="Invalid V2 command"):
        connection.send_command(V2ChatCommand.model_construct(payload=invalid))
    assert len(connector.sockets[0].sent) == 1


def test_chat_command_wire_retry_and_capabilities(connector):
    with open_chat(connector) as connection:
        original = chat_command()
        snapshot, cursor = connection.bootstrap, connection.replay_cursor
        connection.send_command(original)
        connector.sockets[0].messages.append(envelope("turn_ack", {"turn_id": OPERATION, "event_seq": 10}))
        ack = V2TurnAck.model_validate(connection.receive_event().payload)
        assert ack.turn_id == OPERATION and ack.event_seq == 10
        connection.send_command(original)
        for change in ({"content": "changed"}, {"previous_turn_id": RUN}):
            altered = V2ChatCommand(payload=original.payload.model_copy(update=change))
            with pytest.raises(ValueError, match="Invalid V2 command"):
                connection.send_command(altered)
        for index in range(255):
            identity = str(UUID(int=index + 100))
            connection.send_command(V2ChatCommand(payload=V2ChatPayload(content="bounded", turn_id=identity)))
        with pytest.raises(ValueError, match="Invalid V2 command"):
            connection.send_command(
                V2ChatCommand(payload=V2ChatPayload(content="overflow", turn_id=str(UUID(int=999))))
            )
        connection.send_command(original)
        assert connection.bootstrap == snapshot and connection.replay_cursor == cursor
    assert connection._commands == {} and connection._capabilities is None


@pytest.mark.parametrize("protocol", PROTOCOLS)
def test_action_capability_and_protocol_wire_contract(connector, protocol):
    slot = V2ActionCommand(
        payload=V2ActionPayload(
            action_id=RUN,
            turn_id=OPERATION,
            previous_turn_id=RUN,
            status="completed",
            data={"slot_id": "slot"},
        )
    )
    booking = V2ActionCommand(
        payload=V2ActionPayload(
            action_id=RUN,
            turn_id=OPERATION,
            previous_turn_id=RUN,
            status="cancelled",
            data={"proposal_id": RUN, "approved": False},
        )
    )
    for command, allowed in ((slot, protocol in PROTOCOLS[2:]), (booking, protocol == "dbos_signin_booking_v1")):
        with open_chat(connector, protocol) as connection:
            if allowed:
                connection.send_command(command)
                assert connector.sockets[-1].sent[-1]["type"] == "action_result"
            else:
                count = len(connector.sockets[-1].sent)
                with pytest.raises(ValueError, match="Invalid V2 command"):
                    connection.send_command(command)
                assert len(connector.sockets[-1].sent) == count


@pytest.mark.parametrize(
    "status,data,operation",
    [
        ("cancelled", {"slot_id": "not-selected"}, None),
        ("completed", {}, None),
        ("completed", {"slot_id": "x" * 257}, None),
        ("completed", {"slot_id": ""}, None),
        ("completed", {"slot_id": "x"}, "confirm"),
        ("cancelled", {"proposal_id": RUN, "approved": True}, None),
        ("completed", {"proposal_id": RUN, "approved": None}, None),
        ("completed", {"proposal_id": RUN, "approved": True}, "status"),
        ("failed", {"proposal_id": RUN, "approved": None}, "status"),
        ("completed", {"proposal_id": "bad", "approved": False}, None),
        ("completed", {"proposal_id": RUN, "approved": False, "private": PRIVATE}, None),
    ],
)
def test_action_invalid_terms_send_nothing(connector, status, data, operation):
    payload = V2ActionPayload.model_construct(
        action_id=RUN, turn_id=OPERATION, previous_turn_id=RUN, status=status, data=data, operation=operation
    )
    with open_chat(connector, "dbos_signin_booking_v1") as connection, pytest.raises(ValueError):
        connection.send_command(V2ActionCommand.model_construct(payload=payload))
    assert len(connector.sockets[-1].sent) == 1


@pytest.mark.parametrize("size", [1, 256])
def test_slot_size_boundaries_send(connector, size):
    with open_chat(connector) as connection:
        connection.send_command(
            V2ActionCommand(
                payload=V2ActionPayload(
                    action_id=RUN,
                    turn_id=OPERATION,
                    previous_turn_id=RUN,
                    status="completed",
                    data={"slot_id": "s" * size},
                )
            )
        )
    assert connector.sockets[-1].sent[-1]["payload"]["data"] == {"slot_id": "s" * size}


@pytest.mark.parametrize(
    "action,valid",
    [("", False), ("x" * 129, False), (PRIVATE, False), ("valid-action", True), ("x", True), ("x" * 128, True)],
)
@pytest.mark.parametrize("protocol", ["dbos_signin_cta_v1", "dbos_signin_insurance_v1"])
def test_cta_choice_revalidation_and_protocol(connector, action, valid, protocol):
    choice = V2CTAConfirmation.model_construct(offer_id="a" * 32, option_id="a" * 32 + ":yes", action=action)
    command = V2ChatCommand.model_construct(
        payload=V2ChatPayload.model_construct(
            content="Yes",
            turn_id=OPERATION,
            previous_turn_id=RUN,
            cta_confirmation=choice,
        )
    )
    with open_chat(connector, protocol) as connection:
        if valid:
            connection.send_command(command)
            assert connector.sockets[-1].sent[-1]["payload"]["cta_confirmation"]["action"] == action
        else:
            with pytest.raises(ValueError, match="Invalid V2 command"):
                connection.send_command(command)
    with open_chat(connector, PROTOCOLS[0]) as connection, pytest.raises(ValueError, match="Invalid V2 command"):
        connection.send_command(command)


def test_changed_action_and_cta_terms_preserve_retained_snapshot(connector):
    with open_chat(connector) as connection:
        command = V2ActionCommand(
            payload=V2ActionPayload(
                action_id=RUN,
                turn_id=OPERATION,
                previous_turn_id=RUN,
                status="completed",
                data={"slot_id": "original-slot"},
            )
        )
        connection.send_command(command)
        captured = deepcopy(connector.sockets[-1].sent[-1])
        command.payload.data["slot_id"] = "altered-slot"
        with pytest.raises(ValueError, match="Invalid V2 command"):
            connection.send_command(command)
        assert connector.sockets[-1].sent[-1] == captured
        command.payload.data["slot_id"] = "original-slot"
        connection.send_command(command)
        assert connector.sockets[-1].sent[-1] == captured
    with open_chat(connector) as connection:
        original = V2ChatCommand(
            payload=V2ChatPayload(
                content="Yes",
                turn_id=OPERATION,
                previous_turn_id=RUN,
                cta_confirmation=V2CTAConfirmation(offer_id="a" * 32, action="display", option_id="a" * 32 + ":yes"),
            )
        )
        connection.send_command(original)
        changed = original.payload.cta_confirmation.model_copy(update={"option_id": "a" * 32 + ":no"})
        with pytest.raises(ValueError, match="Invalid V2 command"):
            connection.send_command(
                V2ChatCommand(payload=original.payload.model_copy(update={"cta_confirmation": changed}))
            )


@pytest.mark.parametrize("value", [float("nan"), float("inf"), {"nested": [{"private": PRIVATE}]}])
def test_nonfinite_or_nested_action_data_is_never_sent(connector, value):
    payload = V2ActionPayload.model_construct(
        action_id=RUN,
        turn_id=OPERATION,
        previous_turn_id=RUN,
        status="completed",
        data={"slot_id": value},
        operation=None,
    )
    with open_chat(connector) as connection, pytest.raises(ValueError, match="Invalid V2 command") as caught:
        connection.send_command(V2ActionCommand.model_construct(payload=payload))
    assert len(connector.sockets[-1].sent) == 1
    assert PRIVATE not in str(caught.value)


@pytest.mark.parametrize("option", ["a" * 32 + ":maybe", "b" * 32 + ":yes", "", None])
def test_constructed_cta_choice_refused_before_send(connector, option):
    choice = V2CTAConfirmation.model_construct(offer_id="a" * 32, action="display", option_id=option)
    command = V2ChatCommand.model_construct(
        payload=V2ChatPayload.model_construct(
            content="Yes",
            turn_id=OPERATION,
            previous_turn_id=RUN,
            cta_confirmation=choice,
        )
    )
    with open_chat(connector) as connection, pytest.raises(ValueError, match="Invalid V2 command"):
        connection.send_command(command)
    assert len(connector.sockets[-1].sent) == 1


def test_command_revalidation_and_privacy(connector, caplog):
    caplog.set_level(logging.DEBUG)
    connector.close_error = OSError(PRIVATE)
    command = chat_command()
    with open_chat(connector) as connection:
        connection.send_command(command)
        invalid = command.model_copy(update={"type": "auth"})
        with pytest.raises(ValueError, match="Invalid V2 command") as caught:
            connection.send_command(invalid)
        assert PRIVATE not in repr(connection) + repr(command) + str(caught.value) + caplog.text
        assert caught.value.__cause__ is caught.value.__context__ is None
    assert connection._commands == {} and connection._capabilities is connection._ws is None
    with pytest.raises(V2SocketError, match="closed"):
        connection.send_command(command)
    with pytest.raises(V2SocketError, match="closed"), connection:
        pytest.fail("Closed writable connection reentered")


@pytest.mark.parametrize("close_failure", [False, True])
def test_send_failure_has_unknown_outcome_and_no_replay(connector, close_failure):
    connection = open_chat(connector)
    attempts = []

    def partial_send(wire):
        attempts.append(wire)
        raise OSError(PRIVATE)

    connector.sockets[-1].send = partial_send
    if close_failure:
        connector.close_error = OSError(PRIVATE)
    with pytest.raises(V2SocketError, match="outcome unknown") as caught:
        connection.send_command(chat_command())
    assert caught.value.__cause__ is caught.value.__context__ is None
    assert PRIVATE not in str(caught.value)
    assert len(connector.sockets[-1].sent) == 1
    assert len(attempts) == 1
    assert connection._ws is connection._capabilities is None and connection._commands == {}


@pytest.mark.parametrize("sequence", [-1, 0, 2**63 - 1, 2**63, True])
def test_acknowledgment_consumption_checks_bounds(connector, sequence):
    with open_chat(connector) as connection:
        connector.sockets[-1].messages.append(envelope("turn_ack", {"turn_id": OPERATION, "event_seq": sequence}))
        event = connection.receive_event()
        if type(sequence) is int and 0 <= sequence <= 2**63 - 1:
            assert V2TurnAck.model_validate(event.payload).event_seq == sequence
        else:
            with pytest.raises(ValueError):
                V2TurnAck.model_validate(event.payload)


class FakeSocket:
    def __init__(self, messages):
        self.messages = deque(messages)
        self.sent = []
        self.timeouts = []
        self.closed = False
        self.send_error = None

    def send(self, value):
        if self.send_error is not None:
            raise self.send_error
        self.sent.append(json.loads(value))

    def recv(self, *, timeout):
        self.timeouts.append(timeout)
        value = self.messages.popleft() if self.messages else TimeoutError(PRIVATE)
        if isinstance(value, Exception):
            raise value
        return value


@pytest.fixture
def connector(monkeypatch):
    state = SimpleNamespace(messages=bootstrap(), sockets=[], calls=[], error=None, close_error=None)

    class Manager:
        def __init__(self, uri, **kwargs):
            state.calls.append((uri, kwargs))
            self.socket = FakeSocket(deepcopy(state.messages))
            state.sockets.append(self.socket)

        def __enter__(self):
            if state.error is not None:
                raise state.error
            return self.socket

        def __exit__(self, *_args):
            self.socket.closed = True
            if state.close_error is not None:
                raise state.close_error

    monkeypatch.setattr(transport, "_NoRedirect", Manager)
    return state


@pytest.mark.parametrize(
    "changes",
    [
        {"base_url": "http://example.invalid/api/ams"},
        {"base_url": "https://user:private@ams.example.invalid/api/ams"},
        {"base_url": "https://ams.example.invalid/api/ams?private=yes"},
        {"base_url": "https://ams.example.invalid/wrong"},
        {"origin": "https://console.example.invalid/"},
        {"origin": "https://console.example.invalid?x"},
        {"tenant_id": ""},
        {"tenant_id": "a" * 129},
        {"tenant_id": "a/b"},
        {"agent_id": "bad identity"},
        {"agent_id": "a\x7f"},
        {"agent_id": "a\n"},
        {"replay_since": -1},
        {"replay_since": 2**63},
        {"replay_since": True},
        {"replay_since": 1.0},
        {"run": None},
        {"run": owned(protocol="future_protocol")},
        {"run": owned(run_id="not-a-uuid")},
        {"run": owned(run_secret=SecretStr("s" * 31))},
        {"run": owned(run_secret=SecretStr("s" * 129))},
        {
            "run": V2OwnedRun.model_construct(
                run_id=RUN, run_secret=SecretStr("invalid claim " + PRIVATE), protocol=PROTOCOLS[0]
            )
        },
        {"patient_access_token": PRIVATE},
        {"patient": patient()},
        {"patient": patient(run_id=OPERATION), "patient_access_token": PRIVATE},
        {"patient": patient(status="unbound"), "patient_access_token": PRIVATE},
        {"patient": patient(patient_id="a" * 129), "patient_access_token": PRIVATE},
        {"patient": patient(patient_id="bad/patient"), "patient_access_token": PRIVATE},
        {"patient": patient(), "patient_access_token": "t" * 4097},
        {"patient": patient(), "patient_access_token": "bad token"},
        {"patient": V2PatientBindingResult.model_construct(status="bound"), "patient_access_token": PRIVATE},
    ],
)
def test_input_rejected_before_connect(connector, changes):
    with pytest.raises(ValueError, match="^Invalid V2 socket input$") as caught:
        open_connection(**changes)
    assert not connector.calls
    assert caught.value.__context__ is None and caught.value.__cause__ is None
    assert PRIVATE not in repr(caught.value)


@pytest.mark.parametrize("protocol", PROTOCOLS)
@pytest.mark.parametrize("size,claim_size,cursor", [(1, 32, 0), (128, 128, 2**63 - 1)])
def test_socket_inputs_accept_boundaries_and_selected_protocols(connector, protocol, size, claim_size, cursor):
    agent = "a" * size
    connector.messages = bootstrap(protocol=protocol, agent=agent, head=cursor)
    with open_connection(
        tenant_id="t" * size,
        agent_id=agent,
        run=owned(protocol=protocol, run_secret=SecretStr("s" * claim_size)),
        replay_since=cursor,
    ) as connection:
        assert connection.replay_cursor == cursor


@pytest.mark.parametrize("identity", [None, "synthetic-patient"])
@pytest.mark.parametrize("complete", [False, True])
def test_auth_bootstrap_and_explicit_reconnect(connector, identity, complete):
    events = [
        {"type": "turn_ack", "payload": {"event_seq": 3, "nested": [PRIVATE]}},
        {"type": "turn_ack", "payload": {"event_seq": 7}},
    ]
    connector.messages = bootstrap(identity=identity, head=9, events=events, complete=complete)
    authority = {"patient": patient(), "patient_access_token": SecretStr("t" * 4096)} if identity else {}
    connection = open_connection(replay_since=1, **authority)
    uri, options = connector.calls[0]
    query = parse_qs(urlsplit(uri).query)
    frame = connector.sockets[0].sent[0]
    assert set(query) == {"session_id", "agent_id", "transport", "run_id", "replay_since", "anonymous"}
    assert query["session_id"][0].startswith("tenant/")
    assert query["anonymous"] == (["0"] if identity else ["1"])
    assert frame == {
        "type": "auth",
        "run_id": RUN,
        "run_secret": "s" * 43,
        "client": {"platform": "terminal", "supported_actions": [], "read_only": True},
        **({"token": "t" * 4096, "patient_id": identity} if identity else {}),
    }
    assert "s" * 43 not in uri and "t" * 4096 not in uri
    assert options["origin"] == "https://console.example.invalid"
    assert options["proxy"] is None and options["compression"] is None
    assert "additional_headers" not in options
    snapshot = connection.bootstrap
    assert snapshot.auth.signin_outcome == {"private": PRIVATE}
    assert snapshot.replay.events[0].payload["nested"] == [PRIVATE]
    assert snapshot.history.complete is complete and snapshot.replay.complete is complete
    snapshot.history.messages.clear()
    snapshot.auth.agent_names.clear()
    snapshot.replay.events[0].payload.clear()
    assert connection.bootstrap.history.messages and connection.bootstrap.auth.agent_names
    assert connection.bootstrap.replay.events[0].payload
    assert PRIVATE not in repr(connection) + repr(connection.bootstrap) + repr(connection.bootstrap.auth)
    cursor = connection.replay_cursor
    assert cursor == (9 if complete else 1)
    connection.close()
    connection.close()
    assert connector.sockets[0].closed
    assert connection._ws is connection._manager is connection._bootstrap is connection._cursor is None
    for access in (
        lambda: connection.bootstrap,
        lambda: connection.replay_cursor,
        connection.receive_event,
        connection.__enter__,
    ):
        with pytest.raises(V2SocketError, match="closed"):
            access()
    connector.messages = bootstrap(identity=identity, head=9)
    with open_connection(replay_since=cursor, **authority) as again:
        assert again.bootstrap.auth.run_id == RUN
    assert len(connector.calls) == 2


def malformed_bootstraps():
    for key, value in [
        ("runtime", "other"),
        ("run_id", OPERATION),
        ("patient_id", "foreign"),
        ("protocol", "other"),
        ("agent_ids", ["foreign"]),
        ("agent_ids", ["entry", "entry"]),
        ("agent_names", {}),
        ("last_event_seq", -1),
        ("last_event_seq", True),
        ("last_event_seq", 2**63),
        ("last_turn_id", "bad"),
        ("unexpected", PRIVATE),
    ]:
        frames = bootstrap()
        first = json.loads(frames[0])
        first["payload"][key] = value
        frames[0] = json.dumps(first)
        yield frames
    for value in [
        b"private",
        "{",
        "[]",
        '{"type":"auth_ok","type":"auth_ok","payload":{}}',
        '{"type":"ping","payload":{"x":NaN}}',
        '{"type":"ping","payload":{"x":1e999}}',
        " " * (256 * 1024 + 1),
        envelope("error", {"private": PRIVATE}),
        OSError(PRIVATE),
    ]:
        yield [value]
    yield bootstrap()[1:]
    yield [bootstrap()[0], bootstrap()[2], bootstrap()[1]]
    yield [bootstrap()[0], bootstrap()[1], bootstrap()[1]]
    for seqs in [[0], [3, 3], [4, 3], [10], [True], [1.0], [None]]:
        yield bootstrap(head=9, events=[{"type": "event", "payload": {"event_seq": seq}} for seq in seqs])
    for key, value in [("messages", ["not an object"]), ("complete", 1), ("extra", PRIVATE)]:
        frames = bootstrap()
        history = json.loads(frames[1])
        history["payload"][key] = value
        frames[1] = json.dumps(history)
        yield frames


@pytest.mark.parametrize("frames", list(malformed_bootstraps()))
def test_bootstrap_and_receive_fail_closed(connector, frames):
    connector.messages = frames
    connector.close_error = OSError(PRIVATE)
    with pytest.raises(V2SocketError, match="^V2 socket bootstrap failed$") as caught:
        open_connection()
    assert len(connector.calls) == 1 and connector.sockets[0].closed
    assert caught.value.__context__ is None and caught.value.__cause__ is None
    assert PRIVATE not in repr(caught.value) and not vars(caught.value)


@pytest.mark.parametrize("error", [OSError(PRIVATE), TimeoutError(PRIVATE), WebSocketException(PRIVATE)])
def test_open_failure_never_retries_or_exposes_details(connector, error):
    connector.error = error
    with pytest.raises(V2SocketError, match="^V2 socket open failed$") as caught:
        open_connection()
    assert len(connector.calls) == 1
    assert caught.value.__cause__ is caught.value.__context__ is None


@pytest.mark.parametrize(
    "raw",
    [
        envelope("error", {"secret": PRIVATE}),
        envelope("auth_ok", {}),
        envelope("history", {}),
        envelope("event_replay", {}),
        b"private",
        "{",
    ],
)
def test_live_failure_clears_private_connection(connector, raw):
    connector.messages = bootstrap() + [raw]
    connection = open_connection()
    with pytest.raises(V2SocketError, match="^V2 socket receive failed$") as caught:
        connection.receive_event()
    assert caught.value.__cause__ is caught.value.__context__ is None
    assert connection._bootstrap is connection._ws is None and connector.sockets[0].closed


def test_ping_and_idle_deadline(connector, monkeypatch):
    connector.messages = [envelope("ping", {"ts": 1}), *bootstrap(), envelope("ping", {"ts": 2})]
    with open_connection() as connection:
        assert connection.receive_event() is None
        assert connector.sockets[0].sent[1:] == [{"type": "pong"}, {"type": "pong"}]
    connector.messages = [envelope("ping", {"ts": 1}), envelope("ping", {"ts": 2})]
    ticks = iter([0, 1, 5, 11])
    monkeypatch.setattr(transport, "monotonic", lambda: next(ticks))
    with pytest.raises(V2SocketError, match="bootstrap"):
        open_connection()
    assert connector.sockets[-1].timeouts == [9, 5]
    assert connector.sockets[-1].closed


def test_failed_pong_is_a_transport_failure_not_idle(connector):
    connection = open_connection()
    connector.sockets[0].messages.append(envelope("ping", {"ts": 1}))
    connector.sockets[0].send_error = TimeoutError(PRIVATE)
    with pytest.raises(V2SocketError, match="receive failed"):
        connection.receive_event()
    assert connector.sockets[0].closed


@pytest.fixture
def peer():
    @contextmanager
    def start(handler, **kwargs):
        logger = logging.Logger("synthetic.private.peer")
        logger.disabled = True
        with serve(handler, "127.0.0.1", 0, logger=logger, **kwargs) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                yield f"http://127.0.0.1:{server.socket.getsockname()[1]}/api/ams"
            finally:
                server.shutdown()
                thread.join(timeout=5)

    return start


def test_real_peer_writable_command_roundtrip(peer, caplog):
    received, auths, pongs = [], [], []
    caplog.set_level(logging.DEBUG)

    def handler(ws):
        auths.append(json.loads(ws.recv()))
        frames = bootstrap()
        if len(auths) == 2:
            first = json.loads(frames[0])
            first["payload"].update(last_turn_id=OPERATION, last_event_seq=2)
            frames[0] = json.dumps(first)
        for frame in frames:
            ws.send(frame)
        for index in range(2):
            received.append(ws.recv())
            if index == 0:
                ws.send(envelope("ping", {"ts": 1}))
                pongs.append(json.loads(ws.recv()))
            ws.send(envelope("turn_ack", {"turn_id": OPERATION, "event_seq": 2}))
        try:
            ws.recv()
        except WebSocketException:
            pass

    command = chat_command()
    with peer(handler) as base:
        for cursor in (0, 2):
            with transport.open_v2_chat_socket(
                base,
                "tenant",
                "entry",
                owned(),
                origin="https://console.example.invalid",
                capabilities=V2SocketCapabilities(supported_actions=("login",)),
                replay_since=cursor,
            ) as connection:
                for _attempt in range(2):
                    connection.send_command(command)
                    event = connection.receive_event()
                    assert event.type == "turn_ack"
                    assert V2TurnAck.model_validate(event.payload).turn_id == OPERATION
    assert len(received) == 4 and len(set(received)) == 1
    assert all(value == {"type": "pong"} for value in pongs) and len(pongs) == 2
    assert all(not auth["client"]["read_only"] for auth in auths)
    assert PRIVATE not in caplog.text


@pytest.mark.parametrize(
    "protocol,booking",
    [
        ("dbos_signin_actions_v1", False),
        ("dbos_signin_booking_v1", False),
        ("dbos_signin_cta_v1", False),
        ("dbos_signin_booking_v1", True),
    ],
)
def test_real_peer_action_roundtrip(peer, protocol, booking):
    received = []

    def handler(ws):
        json.loads(ws.recv())
        frames = bootstrap(protocol=protocol, head=10)
        first = json.loads(frames[0])
        first["payload"]["last_turn_id"] = RUN
        frames[0] = json.dumps(first)
        for frame in frames:
            ws.send(frame)
        ws.send(
            envelope(
                "action_request",
                {
                    "action_id": RUN,
                    "type": "confirm" if booking else "slot_picker",
                    "payload": {"proposal_id": RUN} if booking else {"slot_ids": ["offered-slot"]},
                },
            )
        )
        for _attempt in range(2):
            received.append(ws.recv())
            ws.send(envelope("turn_ack", {"turn_id": OPERATION, "event_seq": 11}))
        if booking:
            received.append(ws.recv())
            ws.send(envelope("turn_ack", {"turn_id": str(UUID(int=99)), "event_seq": 12}))
        try:
            ws.recv()
        except WebSocketException:
            pass

    with (
        peer(handler) as base,
        transport.open_v2_chat_socket(
            base,
            "tenant",
            "entry",
            owned(protocol=protocol),
            origin="https://console.example.invalid",
            capabilities=V2SocketCapabilities(supported_actions=("login", "slot_picker", "confirm")),
            replay_since=10,
        ) as connection,
    ):
        offer = connection.receive_event()
        assert offer.type == "action_request"
        action_id = offer.payload["action_id"]
        data = (
            {"proposal_id": offer.payload["payload"]["proposal_id"], "approved": False}
            if booking
            else {
                "slot_id": offer.payload["payload"]["slot_ids"][0],
            }
        )
        command = V2ActionCommand(
            payload=V2ActionPayload(
                action_id=action_id,
                turn_id=OPERATION,
                previous_turn_id=connection.bootstrap.auth.last_turn_id,
                status="cancelled" if booking else "completed",
                data=data,
            )
        )
        for _attempt in range(2):
            connection.send_command(command)
            assert V2TurnAck.model_validate(connection.receive_event().payload).turn_id == OPERATION
        if booking:
            connection.send_command(
                V2ActionCommand(
                    payload=V2ActionPayload(
                        action_id=action_id,
                        turn_id=str(UUID(int=99)),
                        previous_turn_id=OPERATION,
                        status="completed",
                        operation="status",
                        data={"proposal_id": RUN, "approved": None},
                    )
                )
            )
            assert V2TurnAck.model_validate(connection.receive_event().payload).event_seq == 12
    assert received[0] == received[1]
    assert json.loads(received[0])["payload"]["data"] == data
    if booking:
        assert json.loads(received[2])["payload"]["data"]["approved"] is None


def test_live_event_reception_preserves_saved_cursor(peer):
    received = []

    def handler(ws):
        received.append(json.loads(ws.recv()))
        for frame in bootstrap():
            ws.send(frame)
        ws.send(envelope("ping", {"ts": 1}))
        received.append(json.loads(ws.recv()))
        ws.send(envelope("notification", {"nested": {"value": [PRIVATE]}, "event_seq": 1}))
        ws.send(envelope("turn_ack", {"event_seq": 2}))
        try:
            ws.recv()
        except WebSocketException:
            pass

    with peer(handler) as base, open_connection(base_url=base) as connection:
        event = connection.receive_event()
        assert isinstance(event, V2SocketEvent) and event.type == "notification"
        assert event.payload["nested"] == {"value": [PRIVATE]}
        assert PRIVATE not in repr(event)
        assert connection.replay_cursor == 0
        assert connection.receive_event().type == "turn_ack"
    assert received[1] == {"type": "pong"}


def test_redirect_and_debug_logs_do_not_disclose(peer, monkeypatch, caplog):
    from websockets.sync import client as library

    caplog.set_level(logging.DEBUG)
    trap_hits, requests, proxy_lookups, policies = [], [], [], []
    actual = transport._NoRedirect

    class Recording(actual):
        def __init__(self, *args, **kwargs):
            policies.append(kwargs.copy())
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(transport, "_NoRedirect", Recording)

    def trap(ws):
        trap_hits.append(True)

    def handler(ws):
        requests.append(json.loads(ws.recv()))
        for frame in bootstrap(identity="synthetic-patient"):
            ws.send(frame)
        ws.close(code=1008, reason=PRIVATE)

    with peer(trap) as trap_base:

        def proxy(_uri):
            proxy_lookups.append(True)
            return trap_base.removesuffix("/api/ams")

        monkeypatch.setattr(library, "get_proxy", proxy)

        def redirect(connection, _request):
            response = connection.respond(302, PRIVATE)
            response.headers["Location"] = trap_base.removesuffix("/api/ams") + "/ws"
            return response

        with peer(trap, process_request=redirect) as base:
            with pytest.raises(V2SocketError, match="open failed") as denied:
                open_connection(base_url=base, patient=patient(), patient_access_token=PRIVATE)
            assert denied.value.__cause__ is denied.value.__context__ is None
        with (
            peer(handler) as base,
            open_connection(base_url=base, patient=patient(), patient_access_token=PRIVATE) as connection,
        ):
            with pytest.raises(V2SocketError, match="receive failed") as closed:
                connection.receive_event()
            assert closed.value.__cause__ is closed.value.__context__ is None
    assert not trap_hits and not proxy_lookups and len(requests) == 1 and len(policies) == 2
    assert requests[0]["token"] == PRIVATE
    assert all(policy["open_timeout"] == 10 and policy["close_timeout"] == 5 for policy in policies)
    assert all(policy["max_size"] == 256 * 1024 and policy["max_queue"] == 16 for policy in policies)
    for private in (PRIVATE, "s" * 43, RUN, "synthetic-patient"):
        assert private not in caplog.text


def test_real_peer_pings_cannot_extend_bootstrap_read_deadline(peer):
    pongs = []

    def handler(ws):
        ws.recv()
        try:
            while True:
                ws.send(envelope("ping", {"ts": 1}))
                pongs.append(json.loads(ws.recv()))
                sleep(0.05)
        except WebSocketException:
            pass

    with peer(handler) as base:
        started = monotonic()
        with pytest.raises(V2SocketError, match="bootstrap failed"):
            open_connection(base_url=base)
        elapsed = monotonic() - started
    assert 9 <= elapsed < 18
    assert pongs and all(value == {"type": "pong"} for value in pongs)


@pytest.mark.parametrize("failure", ["input", "open", "closed"])
def test_errors_do_not_retain_callers_private_context(connector, failure):
    closed = transport.V2SocketConnection()
    try:
        raise OSError(PRIVATE)
    except OSError:
        connector.error = OSError(PRIVATE)
        with pytest.raises((ValueError, V2SocketError)) as caught:
            if failure == "input":
                open_connection(origin="invalid")
            elif failure == "open":
                open_connection()
            else:
                closed.receive_event()
        assert caught.value.__cause__ is caught.value.__context__ is None
        assert PRIVATE not in str(caught.value) + repr(caught.value)


@pytest.mark.parametrize("timeout", [True, False, 0, -1, float("nan"), float("inf"), 10.1, "1", None])
def test_receive_poll_timeout_invalid(connector, timeout):
    with open_connection() as connection:
        before = list(connector.sockets[-1].timeouts)
        with pytest.raises(ValueError, match="receive timeout"):
            connection.receive_event(timeout=timeout)
        assert connector.sockets[-1].timeouts == before


def test_receive_poll_timeout(connector):
    with open_connection() as connection:
        socket = connector.sockets[-1]
        socket.messages.append(envelope("ping", {}))
        assert connection.receive_event(timeout=0.01) is None
        assert 0 < socket.timeouts[-1] <= 0.01
        assert socket.sent[-1] == {"type": "pong"}
        assert connection.receive_event() is None
        assert 9 <= socket.timeouts[-1] <= 10
