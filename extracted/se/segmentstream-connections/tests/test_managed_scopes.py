"""SDK conformance to the backend's shared managed-connection-scopes.json contract."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from segmentstream_connections._inspection import connections_manifest
from segmentstream_connections._managed import _ManagedConnection

CATALOG = json.loads(
    (
        Path(__file__).resolve().parents[3] / "tests/fixtures/managed-connection-scopes.json"
    ).read_text()
)
PRESETS = {preset.provider: preset for preset in _ManagedConnection.__subclasses__()}


def test_catalog_covers_every_managed_preset():
    assert set(PRESETS) == set(CATALOG)


@pytest.mark.parametrize("provider", CATALOG)
def test_presets_publish_all_available_permissions(provider):
    preset = PRESETS[provider]
    catalog = CATALOG[provider]
    identity = {"as_user": True} if provider == "github" else {}
    connection = preset(key="source", **identity)
    # A provider that offers more permissions than one authorization may request defaults to some.
    defaults = catalog.get("defaultScopes", catalog["availableScopes"])
    assert list(connection.scopes) == defaults
    assert list(preset.available_scopes) == catalog["availableScopes"]
    manifest = connections_manifest((connection,))
    assert manifest["schemaVersion"] == 27
    assert manifest["connections"][0]["scopes"] == defaults
    segmentstream_application = catalog.get("segmentstreamApplication", True)
    assert preset.segmentstream_application_supported is segmentstream_application
    assert connection.application == ("segmentstream" if segmentstream_application else "own")
    if preset.own_application_supported:
        own = preset(key="source", application="own")
        assert list(own.scopes) == catalog.get(
            "defaultScopes", catalog.get("ownAvailableScopes", catalog["availableScopes"])
        )


@pytest.mark.parametrize("provider", CATALOG)
def test_every_permission_can_be_requested_alone(provider):
    for scope in (
        *CATALOG[provider]["availableScopes"],
        *CATALOG[provider].get("optionalScopes", ()),
    ):
        connection = PRESETS[provider](key="source", scopes=(scope,))
        assert connections_manifest((connection,))["connections"][0]["scopes"] == [scope]


@pytest.mark.parametrize("provider", CATALOG)
def test_presets_reject_invalid_scope_sets(provider):
    preset = PRESETS[provider]
    for scopes in (("unknown",), ("scope with spaces",), ("",), ("unknown",) * 65):
        with pytest.raises(ValidationError):
            preset(key="source", scopes=scopes)
    available = CATALOG[provider]["availableScopes"]
    if available:
        for scopes in ((), (available[0], available[0])):
            with pytest.raises(ValidationError):
                preset(key="source", scopes=scopes)
    else:
        identity = {"as_user": True} if provider == "github" else {}
        assert preset(key="source", scopes=(), **identity).scopes == ()


@pytest.mark.parametrize("provider", CATALOG)
def test_optional_permissions_are_requested_only_when_declared(provider):
    preset = PRESETS[provider]
    optional = CATALOG[provider].get("optionalScopes", [])
    assert list(preset.optional_scopes) == optional
    for scope in optional:
        assert scope not in preset(key="source").scopes
        declared = (*CATALOG[provider]["availableScopes"], scope)
        assert preset(key="source", scopes=declared).scopes == declared
        if preset.own_application_supported:
            assert scope not in preset(key="source", application="own").scopes
            assert preset(key="source", application="own", scopes=(scope,)).scopes == (scope,)


def test_optional_community_permissions_require_the_workspace_application():
    preset = PRESETS["linkedin_community"]
    with pytest.raises(ValidationError):
        preset(key="source", scopes=("r_member_profileAnalytics",))
    assert preset(
        key="source", application="own", scopes=("r_member_profileAnalytics",)
    ).scopes == ("r_member_profileAnalytics",)


@pytest.mark.parametrize("provider", CATALOG)
def test_owned_presets_publish_the_owned_permissions(provider):
    preset = PRESETS[provider]
    owned = CATALOG[provider].get("ownedScopes")
    assert preset.owned_scopes == (None if owned is None else tuple(owned))
    if owned is None:
        with pytest.raises(ValidationError, match="does not support owner"):
            preset(key="source", owner="user")
        return
    connection = preset(key="source", owner="user")
    assert set(connection.scopes) <= set(owned)
    assert connections_manifest((connection,))["connections"][0]["owner"] == "user"
