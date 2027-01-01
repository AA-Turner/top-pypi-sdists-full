"""Explicit local opt-in; provision the actual V2/PostgreSQL stack outside pytest."""

from time import monotonic, sleep
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import pytest
from pydantic import SecretStr

from healthcloud import HCSDK
from healthcloud.clients.ams import _origin
from healthcloud.clients.ams_v2_socket import open_v2_chat_socket, open_v2_socket
from healthcloud.config import normalize_base_url
from healthcloud.errors import HealthCloudHTTPError, V2SocketError
from healthcloud.models.ams_v2 import (
    V2ActionCommand,
    V2ActionPayload,
    V2ChatCommand,
    V2ChatPayload,
    V2CTAConfirmation,
    V2PatientBindingRequest,
    V2SocketCapabilities,
    V2TurnAck,
)


def _entry_target(base: str | None, origin: str | None) -> tuple[str, str] | None:
    if base is None and origin is None:
        return None
    if base is None or origin is None:
        raise ValueError("Both local V2 entry options are required")
    normalized = normalize_base_url(base)
    parsed = urlsplit(normalized)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "::1"} or parsed.path != "/api/ams":
        raise ValueError("Only an owned literal-loopback HTTP AMS target is accepted")
    return normalized, _origin(origin)


@pytest.fixture
def entry_target(request):
    try:
        target = _entry_target(
            request.config.getoption("--ams-v2-entry-url"),
            request.config.getoption("--ams-v2-entry-origin"),
        )
    except ValueError:
        pytest.fail("Invalid explicit local V2 entry target options", pytrace=False)
    if target is None:
        pytest.skip("Requires an explicitly provisioned owned local V2 target")
    return target


@pytest.mark.parametrize(
    "base,origin",
    [
        ("http://127.0.0.1:18085/api/ams", None),
        (None, "http://localhost:4173"),
        ("https://dev-ams-v2-services.health.cloud/api/ams", "http://localhost:4173"),
        ("http://example.test/api/ams", "http://localhost:4173"),
        ("http://localhost:18085/api/ams", "http://localhost:4173"),
        ("http://127.0.0.1:18085/wrong", "http://localhost:4173"),
        ("http://user:private@127.0.0.1:18085/api/ams", "http://localhost:4173"),
        ("http://127.0.0.1:18085/api/ams", "http://localhost:4173/path"),
    ],
)
def test_v2_e2e_options_refuse_partial_or_remote_target(base, origin):
    with pytest.raises(ValueError):
        _entry_target(base, origin)
    assert _entry_target(None, None) is None


def test_native_entry_against_v2(entry_target):
    base, origin = entry_target
    with HCSDK(ams_base_url_override=base, access_token="synthetic-staff-token-must-not-travel") as sdk:
        with pytest.raises(HealthCloudHTTPError) as refused:
            sdk.ams.discover_v2_agents("ams-v2-concierge", origin="http://localhost:1")
        assert refused.value.status_code == 403
        entries = sdk.ams.discover_v2_agents("ams-v2-concierge", origin=origin)
        assert len(entries.agents) == 1
        selected = entries.agents[0]
        with pytest.raises(HealthCloudHTTPError) as wrong_entry:
            sdk.ams.create_v2_run("ams-v2-concierge", "not-selected-entry", origin=origin)
        assert wrong_entry.value.status_code == 404
        owned = sdk.ams.create_v2_run("ams-v2-concierge", selected.id, origin=origin)
        assert owned.protocol == selected.protocol
        assert len(owned.run_id) == 36
        assert len(owned.run_secret.get_secret_value()) >= 32
        assert owned.run_secret.get_secret_value() not in owned.model_dump_json()


@pytest.mark.parametrize("context", ["concierge", "careco"])
def test_native_patient_binding_against_v2(entry_target, context):
    base, origin = entry_target
    tenant = f"ams-v2-{context}"
    # Only this explicit loopback fixture setup uses test-credential administration.
    # The binding itself is always exercised through the maintained public SDK.
    with httpx.Client(timeout=20, follow_redirects=False, trust_env=False) as setup:
        admin = setup.post(
            base.removesuffix("/api/ams") + "/api/auth/login",
            json={"tenant_id": tenant, "username": "v2-admin@ams.example.invalid", "password": "V2-fixture-admin-1!"},
        )
        assert admin.status_code == 200
        staff_token = admin.json()["access_token"]
        headers = {"Authorization": "Bearer " + staff_token}
        created = setup.post(
            base + "/test-patient-credentials",
            headers=headers,
            json={
                "name": f"Synthetic Python binding {context}",
                "email": f"patient@{tenant}.example.invalid",
                "password": f"V2-fixture-{tenant}-1!",
                "patient_id": f"{tenant}-patient",
                "healthcloud_environment": "dev",
                "enabled": True,
            },
        )
        assert created.status_code == 201
        credential = created.json()["id"]
        login = setup.post(base + f"/test-patient-credentials/{credential}/login", headers=headers)
        assert login.status_code == 200
        identity = login.json()
        assert identity["healthcloud_tenant_id"] == tenant
        patient_token = SecretStr(identity["access_token"])
    with HCSDK(ams_base_url_override=base, access_token=staff_token) as sdk:
        sdk.ams.set_access_token(staff_token)
        selected = sdk.ams.discover_v2_agents(tenant, origin=origin).agents[0]
        owned = sdk.ams.create_v2_run(tenant, selected.id, origin=origin)
        command = V2PatientBindingRequest(
            operation_id=str(uuid4()),
            run_secret=owned.run_secret,
            expected_last_turn_id=None,
        )
        with pytest.raises(HealthCloudHTTPError) as refused:
            sdk.ams.bind_v2_patient(
                tenant, selected.id, owned.run_id, command, patient_access_token=staff_token, origin=origin
            )
        assert refused.value.status_code == 401
        result = sdk.ams.bind_v2_patient(
            tenant,
            selected.id,
            owned.run_id,
            command,
            patient_access_token=patient_token,
            origin=origin,
        )
        retry = sdk.ams.bind_v2_patient(
            tenant,
            selected.id,
            owned.run_id,
            command,
            patient_access_token=patient_token,
            origin=origin,
        )
        assert result == retry
        assert result.status == "bound" and result.run_id == owned.run_id
        assert result.operation_id == command.operation_id and result.last_turn_id is None
        assert result.patient_id == identity["patient_id"]
        assert sdk.ams.access_token == staff_token


@pytest.fixture
def socket_patient(entry_target, context):
    base, _origin_value = entry_target
    tenant = f"ams-v2-{context}"
    with httpx.Client(timeout=20, follow_redirects=False, trust_env=False) as setup:
        admin = setup.post(
            base.removesuffix("/api/ams") + "/api/auth/login",
            json={"tenant_id": tenant, "username": "v2-admin@ams.example.invalid", "password": "V2-fixture-admin-1!"},
        )
        assert admin.status_code == 200
        staff = SecretStr(admin.json()["access_token"])
        headers = {"Authorization": "Bearer " + staff.get_secret_value()}
        created = setup.post(
            base + "/test-patient-credentials",
            headers=headers,
            json={
                "name": f"Synthetic Python socket {context}",
                "email": f"patient@{tenant}.example.invalid",
                "password": f"V2-fixture-{tenant}-1!",
                "patient_id": f"{tenant}-patient",
                "healthcloud_environment": "dev",
                "enabled": True,
            },
        )
        assert created.status_code == 201
        login = setup.post(base + f"/test-patient-credentials/{created.json()['id']}/login", headers=headers)
        assert login.status_code == 200
        identity = login.json()
        assert identity["healthcloud_tenant_id"] == tenant
        return identity["patient_id"], SecretStr(identity["access_token"]), staff


@pytest.mark.parametrize("context", ["concierge", "careco"])
def test_native_socket_bootstrap_against_v2(entry_target, socket_patient, context):
    from healthcloud.clients.ams_v2_socket import open_v2_socket

    base, origin = entry_target
    patient_id, token, staff = socket_patient
    tenant = f"ams-v2-{context}"
    with HCSDK(ams_base_url_override=base) as sdk:
        sdk.ams.set_access_token(staff.get_secret_value())
        selected = sdk.ams.discover_v2_agents(tenant, origin=origin).agents[0]
        owned = sdk.ams.create_v2_run(tenant, selected.id, origin=origin)
        with open_v2_socket(base, tenant, selected.id, owned, origin=origin) as anonymous:
            snapshot = anonymous.bootstrap
            assert snapshot.auth.run_id == owned.run_id and snapshot.auth.protocol == owned.protocol
            assert snapshot.auth.patient_id is None and selected.id in snapshot.auth.agent_ids
            assert snapshot.history.complete and snapshot.history.messages == []
            assert snapshot.replay.complete and snapshot.replay.events == []
            assert anonymous.replay_cursor == snapshot.auth.last_event_seq == 0
            previous = snapshot.auth.last_turn_id
        command = V2PatientBindingRequest(
            operation_id=str(uuid4()),
            run_secret=owned.run_secret,
            expected_last_turn_id=previous,
        )
        # A wire close can precede the server's ephemeral run detach. The caller
        # reconciles only explicit 409s, with the identical operation and proof.
        status = None
        for delay in (0, 0.05, 0.1, 0.2):
            if delay:
                sleep(delay)
            try:
                binding = sdk.ams.bind_v2_patient(
                    tenant,
                    selected.id,
                    owned.run_id,
                    command,
                    patient_access_token=token,
                    origin=origin,
                )
            except HealthCloudHTTPError as error:
                status = error.status_code
                if status != 409:
                    break
            else:
                status = None
                break
        if status is not None:
            pytest.fail(f"Native binding rejected with HTTP {status}", pytrace=False)
        assert binding.patient_id == patient_id
        with open_v2_socket(
            base, tenant, selected.id, owned, origin=origin, patient=binding, patient_access_token=token
        ) as authenticated:
            snapshot = authenticated.bootstrap
            assert snapshot.auth.patient_id == patient_id and snapshot.auth.run_id == owned.run_id
            assert snapshot.auth.protocol == selected.protocol and selected.id in snapshot.auth.agent_names
            assert snapshot.history.complete and snapshot.history.messages == []
            assert snapshot.replay.complete
            cursor = authenticated.replay_cursor
            assert cursor == snapshot.auth.last_event_seq
        with open_v2_socket(
            base,
            tenant,
            selected.id,
            owned,
            origin=origin,
            patient=binding,
            patient_access_token=token,
            replay_since=cursor,
        ) as resumed:
            restored = resumed.bootstrap
            assert restored == snapshot
            assert resumed.replay_cursor == cursor
        assert sdk.ams.access_token == staff.get_secret_value()


def _writable(base, tenant, agent, owned, origin, **identity):
    return open_v2_chat_socket(
        base,
        tenant,
        agent,
        owned,
        origin=origin,
        capabilities=V2SocketCapabilities(supported_actions=("login", "slot_picker")),
        **identity,
    )


def _committed_turn(connection, turn_id):
    deadline = monotonic() + 30
    events = []
    while monotonic() < deadline and len(events) < 200:
        event = connection.receive_event()
        if event is None:
            continue
        if event.type == "turn_ack":
            acknowledgment = V2TurnAck.model_validate(event.payload)
            assert acknowledgment.turn_id == turn_id
            return acknowledgment, events
        events.append(event)
    pytest.fail("Native synthetic turn did not reach its committed acknowledgment", pytrace=False)


def _bind_original(sdk, tenant, agent, owned, origin, token, predecessor):
    command = V2PatientBindingRequest(
        operation_id=str(uuid4()),
        run_secret=owned.run_secret,
        expected_last_turn_id=predecessor,
    )
    for index, delay in enumerate((0, 0.05, 0.1, 0.2)):
        sleep(delay)
        try:
            return sdk.ams.bind_v2_patient(
                tenant,
                agent,
                owned.run_id,
                command,
                origin=origin,
                patient_access_token=token,
            )
        except HealthCloudHTTPError as error:
            if error.status_code != 409 or index == 3:
                raise


def _history_count(snapshot, text):
    return sum(
        message.get("role") == "user" and message.get("content") == text for message in snapshot.history.messages
    )


@pytest.mark.parametrize("context", ["concierge", "careco"])
def test_native_chat_history_binding_against_v2(entry_target, socket_patient, context):
    base, origin = entry_target
    patient_id, token, _staff = socket_patient
    tenant = f"ams-v2-{context}"
    text = (
        "Show private coverage before sign-in." if context == "concierge" else "Show clinical records without sign-in."
    )
    command = V2ChatCommand(payload=V2ChatPayload(content=text, turn_id=str(uuid4())))
    with HCSDK(ams_base_url_override=base) as sdk:
        agent = sdk.ams.discover_v2_agents(tenant, origin=origin).agents[0]
        owned = sdk.ams.create_v2_run(tenant, agent.id, origin=origin)
        with _writable(base, tenant, agent.id, owned, origin) as connection:
            connection.send_command(command)
            ack, events = _committed_turn(connection, command.payload.turn_id)
            assert any(event.type == "turn_completed" for event in events)
        with _writable(base, tenant, agent.id, owned, origin, replay_since=ack.event_seq) as connection:
            assert _history_count(connection.bootstrap, text) == 1
            connection.send_command(command)
            retry_ack, _events = _committed_turn(connection, command.payload.turn_id)
            assert retry_ack == ack
            changed = V2ChatCommand(payload=command.payload.model_copy(update={"content": "Altered synthetic retry."}))
            # New connection has no earlier ledger: the server must refuse altered terms.
        with _writable(base, tenant, agent.id, owned, origin, replay_since=ack.event_seq) as connection:
            connection.send_command(changed)
            with pytest.raises(V2SocketError, match="receive failed"):
                _committed_turn(connection, command.payload.turn_id)
        binding = _bind_original(sdk, tenant, agent.id, owned, origin, token, ack.turn_id)
        assert binding.patient_id == patient_id and binding.last_turn_id == ack.turn_id
        for _reconnect in range(2):
            with open_v2_socket(
                base,
                tenant,
                agent.id,
                owned,
                origin=origin,
                patient=binding,
                patient_access_token=token,
                replay_since=ack.event_seq,
            ) as connection:
                snapshot = connection.bootstrap
                assert snapshot.auth.patient_id == patient_id and snapshot.auth.run_id == owned.run_id
                assert snapshot.auth.last_turn_id == ack.turn_id
                assert snapshot.history.complete and _history_count(snapshot, text) == 1
                assert _history_count(snapshot, "Altered synthetic retry.") == 0


@pytest.mark.parametrize("context", ["concierge", "careco"])
def test_native_cta_commands_against_v2(entry_target, socket_patient, context):
    base, origin = entry_target
    _patient_id, token, _staff = socket_patient
    tenant = f"ams-v2-{context}"
    text = f"Synthetic fixture: {context} cta transport"
    with HCSDK(ams_base_url_override=base) as sdk:
        agent = sdk.ams.discover_v2_agents(tenant, origin=origin).agents[0]
        owned = sdk.ams.create_v2_run(tenant, agent.id, origin=origin)
        assert owned.protocol == "dbos_signin_cta_v1"
        binding = _bind_original(sdk, tenant, agent.id, owned, origin, token, None)
        identity = {"patient": binding, "patient_access_token": token}
        with _writable(base, tenant, agent.id, owned, origin, **identity) as connection:
            opening = V2ChatCommand(payload=V2ChatPayload(content=text, turn_id=str(uuid4())))
            connection.send_command(opening)
            first_ack, events = _committed_turn(connection, opening.payload.turn_id)
            suggestions = [event for event in events if event.type == "response_suggestions"]
            assert len(suggestions) == 1
            offered = suggestions[0].payload["options"][0]["cta_confirmation"]
            command = V2ChatCommand(
                payload=V2ChatPayload(
                    content="Yes",
                    turn_id=str(uuid4()),
                    previous_turn_id=first_ack.turn_id,
                    cta_confirmation=V2CTAConfirmation.model_validate(offered),
                )
            )
            connection.send_command(command)
            ack, delivered = _committed_turn(connection, command.payload.turn_id)
            assert any(event.type == "artifact_block" for event in delivered)
            connection.send_command(command)
            retry_ack, repeated = _committed_turn(connection, command.payload.turn_id)
            assert retry_ack == ack and not repeated
            unknown = V2ActionCommand(
                payload=V2ActionPayload(
                    action_id=str(uuid4()),
                    turn_id=str(uuid4()),
                    previous_turn_id=ack.turn_id,
                    status="completed",
                    data={"slot_id": "never-offered-synthetic-slot"},
                )
            )
            connection.send_command(unknown)
            with pytest.raises(V2SocketError, match="receive failed"):
                _committed_turn(connection, unknown.payload.turn_id)
        with open_v2_socket(
            base, tenant, agent.id, owned, origin=origin, replay_since=ack.event_seq, **identity
        ) as connection:
            snapshot = connection.bootstrap
            assert snapshot.history.complete
            assert _history_count(snapshot, text) == _history_count(snapshot, "Yes") == 1
            assert snapshot.auth.last_turn_id == ack.turn_id
