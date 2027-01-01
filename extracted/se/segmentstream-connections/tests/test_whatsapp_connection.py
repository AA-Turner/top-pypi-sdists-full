import json
import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from segmentstream_connections import (
    WhatsAppBusinessConnection,
    WhatsAppConnection,
    WhatsAppLinkedDeviceConnection,
)
from segmentstream_connections._inspection import connections_manifest
from segmentstream_connections._loader import load_connections

FIXTURE = Path(__file__).resolve().parents[3] / "tests/fixtures/whatsapp-connection.json"


def test_whatsapp_connection_needs_only_a_key() -> None:
    connection = WhatsAppConnection(key="whatsapp")

    assert (connection.name, connection.provider, connection.application) == (
        "WhatsApp Business Platform",
        "whatsapp",
        "segmentstream",
    )
    assert connection.scopes == ("whatsapp_business_management", "whatsapp_business_messaging")
    assert connection.history is False
    assert connection.coexistence is True


def test_whatsapp_connection_may_connect_through_the_workspaces_own_meta_app() -> None:
    connection = WhatsAppConnection(key="whatsapp", application="own")

    assert connections_manifest((connection,))["connections"][0]["application"] == "own"


@pytest.mark.parametrize("field", ["history", "coexistence"])
@pytest.mark.parametrize("value", [1, "yes", None])
def test_whatsapp_connection_options_are_strict_booleans(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        WhatsAppConnection.model_validate({"key": "whatsapp", field: value})


def test_whatsapp_connection_history_requires_coexistence() -> None:
    with pytest.raises(ValidationError, match="history requires coexistence"):
        WhatsAppConnection(key="whatsapp", history=True, coexistence=False)


def test_whatsapp_connection_manifest_names_options_only_when_not_default() -> None:
    manifest = connections_manifest(
        (
            WhatsAppConnection(key="whatsapp", history=True),
            WhatsAppConnection(key="whatsapp_support", name="WhatsApp support"),
            WhatsAppConnection(key="whatsapp_cloud", name="WhatsApp Cloud API", coexistence=False),
            WhatsAppBusinessConnection(key="whatsapp_own"),
        )
    )
    managed, plain, cloud, own = manifest["connections"]  # type: ignore[index]

    assert manifest["schemaVersion"] == 27
    assert managed == {
        "type": "managed",
        "key": "whatsapp",
        "name": "WhatsApp Business Platform",
        "provider": "whatsapp",
        "application": "segmentstream",
        "scopes": ["whatsapp_business_management", "whatsapp_business_messaging"],
        "history": True,
    }
    assert "history" not in plain
    assert "coexistence" not in plain
    assert "coexistence" not in managed
    assert cloud["coexistence"] is False
    assert "history" not in cloud
    assert own["type"] == "api_key"

    rendered = (
        json.dumps(
            {**manifest, "sdkVersion": "0.0.0", "connections": [managed, plain, cloud]},
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        FIXTURE.write_text(rendered)
    assert FIXTURE.read_text() == rendered


def test_linked_device_loads_alongside_cloud_without_selecting_meta_authorization(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "connections.py").write_text(
        "from segmentstream_connections import WhatsAppConnection, WhatsAppLinkedDeviceConnection\n"
        "connections = (WhatsAppConnection(key='cloud'),\n"
        "               WhatsAppLinkedDeviceConnection(key='phone'))\n"
    )
    manifest = connections_manifest(load_connections())
    assert manifest["schemaVersion"] == 28
    cloud, phone = manifest["connections"]
    assert cloud["type"] == "managed" and cloud["provider"] == "whatsapp"
    assert phone == {
        "type": "linked_device",
        "provider": "whatsapp_linked_device",
        "key": "phone",
        "name": "WhatsApp Linked Device",
    }
    rendered = json.dumps({**manifest, "sdkVersion": "0.0.0"}, indent=2, sort_keys=True) + "\n"
    fixture = FIXTURE.with_name("whatsapp-linked-device-connection.json")
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        fixture.write_text(rendered)
    assert fixture.read_text() == rendered


@pytest.mark.parametrize(
    "field", ["provider", "application", "scopes", "session", "token", "history", "owner"]
)
def test_linked_device_refuses_oauth_options_and_credentials(field):
    with pytest.raises(ValidationError):
        WhatsAppLinkedDeviceConnection.model_validate({"key": "phone", field: "unsupported"})
