import pytest
from pydantic import ValidationError

from segmentstream_connections import OAuth2Connection, Secret, SecretReference, secret_ref


def connection(key: str = "example", **changes: object) -> OAuth2Connection:
    return OAuth2Connection.model_validate(
        {
            "key": key,
            "name": "Example",
            "provider": "example",
            "authorization_url": "https://example.com/authorize",
            "token_url": "https://example.com/token",
            "scopes": ["read:data"],
            "client_id": Secret(label="Client ID"),
            "client_secret": Secret(label="Client secret"),
            **changes,
        }
    )


def test_owned_inputs_bind_to_stable_connection_and_field_references() -> None:
    first = connection()
    assert isinstance(first.client_id, SecretReference)
    assert first.client_id.type == "owned_secret"
    assert first.client_id.name != first.client_secret.name
    assert first.client_id.name == connection(name="Renamed").client_id.name
    assert first.client_id.name != connection("another").client_id.name
    assert first.client_id.label == "Client ID"


def test_reusing_a_declaration_does_not_share_values_between_fields() -> None:
    declaration = Secret(label="Credential")
    item = connection(client_id=declaration, client_secret=declaration)
    assert item.client_id.name != item.client_secret.name
    assert declaration.name == ""


def test_explicit_shared_secret_references_remain_supported() -> None:
    item = connection(client_id=secret_ref("shared-id"))
    assert item.client_id.name == "shared-id"
    assert item.client_id.type == "secret"


def test_display_metadata_cannot_disguise_duplicate_references() -> None:
    with pytest.raises(ValidationError):
        connection(
            client_id=SecretReference(name="same-secret", label="ID"),
            client_secret=SecretReference(name="same-secret", label="Secret"),
        )
