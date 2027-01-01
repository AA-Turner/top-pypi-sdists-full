import pytest
from pydantic import ValidationError

from segmentstream_connections import ApiKeyConnection, JurnalConnection, Secret
from segmentstream_connections.signing import Credential, Signing


def test_jurnal_preserves_custom_connection_credential_bindings():
    preset = JurnalConnection(key="jurnal", name="Jurnal", read_only=True)
    custom = ApiKeyConnection(
        key="jurnal",
        name="Jurnal",
        provider="mekari-jurnal",
        apis={"accounting": "https://api.mekari.com/public/jurnal/api/v1/"},
        signing=Signing(
            secrets={"client_id": Secret(), "client_secret": Secret()},
            headers={"Authorization": Credential("client_secret")},
        ),
    )
    assert preset.apis == custom.apis
    assert preset.provider == custom.provider
    assert preset.default_api == custom.default_api
    assert preset.name == "Jurnal"
    assert [
        (value.field, value.location, value.secret.type, value.secret.name)
        for value in preset.credentials
    ] == [
        (value.field, value.location, value.secret.type, value.secret.name)
        for value in custom.credentials
    ]
    assert [value.field for value in preset.credentials] == ["client_id", "client_secret"]


@pytest.mark.parametrize(
    "override",
    [
        {"provider": "another-provider"},
        {"apis": {"accounting": "https://example.com/"}},
        {"signing": Signing(headers={"Authorization": "literal"})},
    ],
)
def test_jurnal_fixes_its_provider_api_and_signing(override):
    with pytest.raises(ValidationError, match="accepts only key and name, plus read_only"):
        JurnalConnection(key="jurnal", **override)
