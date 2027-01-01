"""Client configuration (spec §10.6): arguments, then environment variables,
then the config and credentials files, then built-in defaults. The rules both
SDKs share are the cases of `sdk/fixtures/config.json`; the rest is Python's
own (arguments)."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from olyzon import ConfigurationError
from olyzon._core.config import (
    ClientConfig,
    clerk_token_source,
    missing_org,
    origin_variable,
    refreshes_refused_token,
    resolve_client_config,
)

FIXTURES = json.loads((Path(__file__).parents[2] / "fixtures" / "config.json").read_text("utf-8"))
CONTEXT = FIXTURES["context"]
CREDENTIALS = "/home/lea/.config/olyzon/credentials"
KEY = {"OLYZON_API_KEY": "ak", "OLYZON_ORG_ID": "org_agency"}


def resolve(
    env: dict[str, str] | None = None, files: dict[str, str] | None = None, **arguments: Any
) -> ClientConfig:
    """Resolves with only what the test gives: no real environment or files."""
    return resolve_client_config(
        services=CONTEXT["services"],
        local_ports=CONTEXT["local_ports"],
        default_environment=CONTEXT["default_environment"],
        env=env or {},
        read_file=(files or {}).get,
        home=CONTEXT["home"],
        **arguments,
    )


@pytest.mark.parametrize("case", FIXTURES["cases"], ids=lambda case: case["name"])
def test_shared_rules(case: dict[str, Any]) -> None:
    def run() -> ClientConfig:
        return resolve(case.get("env"), case.get("files"))

    if "error" in case:
        with pytest.raises(ConfigurationError) as raised:
            run()
        assert re.search(case["error"], str(raised.value)), str(raised.value)
        return
    settings = run().settings()
    for name, expected in case["expect"].items():
        actual = getattr(settings, name)
        if name == "sources":
            actual = {key: actual.get(key) for key in expected}
        assert actual == expected, name


def test_arguments_win_over_the_environment() -> None:
    config = resolve(
        {**KEY, "OLYZON_ENVIRONMENT": "local"}, api_key="ak_argument", org_id="org_argument"
    )
    assert (config.secret.kind, config.secret.value) == ("api_key", "ak_argument")
    assert config.org_id == "org_argument"
    assert config.sources["credential"] == "api_key"
    assert config.sources["org_id"] == "org_id"


def test_a_grant_is_its_actors_never_with_a_persons_clerk_token() -> None:
    with pytest.raises(
        ConfigurationError,
        match=r"^grant_id: only the grant's actor exchanges it, a registered service or agent "
        r"signed in with its M2M token, not get_clerk_token$",
    ):
        resolve(
            get_clerk_token=lambda: "eyJ.person",
            org_id="org_agency",
            grant_id="grt_1",
            environment="local",
        )


def test_one_credential_among_the_arguments() -> None:
    with pytest.raises(ConfigurationError, match="give one credential, not api_key and m2m_token"):
        resolve(api_key="ak", m2m_token="mt_1", environment="local")


def test_a_machine_needs_an_org_for_calls_of_its_own() -> None:
    forwarding = resolve({"OLYZON_M2M_TOKEN": "mt_1"}, environment="local")
    error = missing_org(forwarding)
    assert error is not None
    assert str(error) == (
        "a machine credential (OLYZON_M2M_TOKEN) needs an org (OLYZON_ORG_ID) for calls of its "
        "own; without one, it only calls on behalf of a caller (on_behalf_of)"
    )
    own = resolve(
        {"OLYZON_M2M_TOKEN": "mt_1"},
        environment="local",
        org_id="org_agency",
    )
    assert missing_org(own) is None


def test_from_environment_false_reads_no_variable_and_no_file() -> None:
    with pytest.raises(
        ConfigurationError, match=r"environment: not read \(from_environment=False\)"
    ):
        resolve(
            KEY,
            {CREDENTIALS: "[default]\napi_key = ak\n"},
            from_environment=False,
            environment="local",
        )
    with pytest.raises(ConfigurationError, match="profile: profiles live in files"):
        resolve(from_environment=False, profile="work", api_key="ak")


def test_endpoints_point_an_api_elsewhere() -> None:
    env = {**KEY, "OLYZON_ENVIRONMENT": "local", "OLYZON_AD_REPORTS_URL": "http://env:2"}
    config = resolve(env, endpoints={"ad-reports": "http://option:3"})
    assert config.origins["ad-reports"] == "http://option:3"
    with pytest.raises(
        ConfigurationError,
        match=r"endpoints\['nope'\]: no such API \(sts, sync, notes, ad-reports\)",
    ):
        resolve(env, endpoints={"nope": "http://x"})


def test_never_shows_the_credential() -> None:
    config = resolve(api_key="ak_secret", org_id="org_1", environment="local")
    assert "ak_secret" not in repr(config)
    assert "ak_secret" not in repr(config.settings())


def test_an_m2m_token_is_used_as_given() -> None:
    config = resolve({"OLYZON_M2M_TOKEN": "mt_week"}, environment="local")
    source = clerk_token_source(config.secret)
    assert source() == source() == "mt_week"


def test_a_signed_in_profiles_access_token_until_it_expires() -> None:
    def signed_in(expires_at: str) -> ClientConfig:
        return resolve(
            files={
                CREDENTIALS: "[default]\noauth_access_token = eyJ.access\n"
                f"oauth_expires_at = {expires_at}\noauth_refresh_token = rt_lea\n"
            },
            environment="local",
        )

    later = (datetime.now(UTC) + timedelta(minutes=1)).isoformat().replace("+00:00", "Z")
    valid = signed_in(later)
    assert valid.credential == "login"
    assert not refreshes_refused_token(valid.secret)
    assert "eyJ.access" not in repr(valid)
    assert clerk_token_source(valid.secret, valid.sources["credential"])() == "eyJ.access"

    expired = signed_in("2026-01-02T03:04:05Z")
    with pytest.raises(ConfigurationError) as raised:
        clerk_token_source(expired.secret, expired.sources["credential"])()
    assert str(raised.value) == (
        "credentials [default] oauth_access_token: the sign-in expired at "
        "2026-01-02T03:04:05.000Z. Any olyzon command with this profile renews it; "
        "`olyzon login` signs in again"
    )


def test_names_each_apis_variable() -> None:
    assert origin_variable("ad-reports") == "OLYZON_AD_REPORTS_URL"
