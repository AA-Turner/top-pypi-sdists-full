"""The SDK acts as the account ``cmpnd login`` stored, as the CLI does.

A user who logs in once expects every entry point to use that login: the CLI,
``cmpnd.Client()``, ``cmpnd.configure()`` and the module-level readers. The order
is the argument, then ``CMPND_API_KEY``, then the key the CLI stored for the
endpoint, which is the active org's. A call that only changes capture settings,
such as a program file's ``configure(max_input_size=...)``, needs no account.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

import cmpnd
from cmpnd import _assessments, _traces, _valsets, configuration
from cmpnd import credentials as provider_credentials
from cmpnd.cli import credentials as stored

ENDPOINT = "https://login.example"
OTHER_ENDPOINT = "https://elsewhere.example"


@pytest.fixture(autouse=True)
def _no_ambient_account(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """No key in the environment, an empty credential store, and nothing configured."""
    monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.delenv("CMPND_API_KEY", raising=False)
    monkeypatch.setenv("CMPND_ENDPOINT", ENDPOINT)
    monkeypatch.delenv("CMPND_SANDBOX", raising=False)
    monkeypatch.setattr(configuration, "_config", None)
    monkeypatch.setattr(configuration, "_settings_without_account", {}, raising=False)
    yield


def _log_in(key: str, *, org_id: str = "o_first", endpoint: str = ENDPOINT, activate: bool = True) -> None:
    stored.save(endpoint, key, org_id=org_id, activate=activate)


class TestClient:
    def test_uses_the_stored_login_for_the_endpoint(self) -> None:
        _log_in("ct_stored")
        assert cmpnd.Client()._config.api_key == "ct_stored"

    def test_uses_the_active_orgs_key(self) -> None:
        _log_in("ct_first", org_id="o_first")
        _log_in("ct_second", org_id="o_second", activate=False)
        assert cmpnd.Client()._config.api_key == "ct_first"
        assert stored.switch(ENDPOINT, "o_second")
        assert cmpnd.Client()._config.api_key == "ct_second"

    def test_ignores_a_login_for_another_endpoint(self) -> None:
        _log_in("ct_elsewhere", endpoint=OTHER_ENDPOINT)
        with pytest.raises(ValueError, match="cmpnd login"):
            cmpnd.Client()

    def test_the_environment_beats_the_stored_login(self, monkeypatch: pytest.MonkeyPatch) -> None:
        _log_in("ct_stored")
        monkeypatch.setenv("CMPND_API_KEY", "ct_env")
        assert cmpnd.Client()._config.api_key == "ct_env"

    def test_the_argument_beats_the_environment(self, monkeypatch: pytest.MonkeyPatch) -> None:
        _log_in("ct_stored")
        monkeypatch.setenv("CMPND_API_KEY", "ct_env")
        assert cmpnd.Client(api_key="ct_arg")._config.api_key == "ct_arg"

    def test_an_explicit_endpoint_picks_its_own_login(self) -> None:
        _log_in("ct_here")
        _log_in("ct_there", endpoint=OTHER_ENDPOINT)
        assert cmpnd.Client(endpoint=OTHER_ENDPOINT)._config.api_key == "ct_there"

    def test_no_key_anywhere_names_cmpnd_login(self) -> None:
        with pytest.raises(ValueError, match="API key required.*cmpnd login"):
            cmpnd.Client()


class TestHostedKernel:
    def test_a_kernel_never_opens_the_credential_store(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A kernel has no login and its sandbox traps a file access, so the lookup
        must not reach the store at all, not merely find it empty."""
        from cmpnd import _account

        _log_in("ct_stored")
        monkeypatch.setenv("CMPND_SANDBOX", "1")

        def refuse(*_args: object, **_kwargs: object) -> None:
            raise AssertionError("the credential store was read inside a kernel")

        monkeypatch.setattr(stored, "load", refuse)
        assert _account.stored_key(ENDPOINT) is None
        assert _account.api_key(None, ENDPOINT) is None


class TestConfigure:
    def test_uses_the_stored_login(self) -> None:
        _log_in("ct_stored")
        assert cmpnd.configure().api_key == "ct_stored"

    def test_a_call_naming_an_endpoint_without_a_key_names_cmpnd_login(self) -> None:
        with pytest.raises(ValueError, match="API key required.*cmpnd login"):
            cmpnd.configure(endpoint=OTHER_ENDPOINT)

    def test_a_settings_only_call_needs_no_account(self) -> None:
        assert cmpnd.configure(max_input_size=1234, max_output_size=5678) is None
        assert configuration.get_config() is None

    def test_settings_stored_without_an_account_apply_once_one_is_configured(self) -> None:
        cmpnd.configure(max_input_size=1234)
        config = cmpnd.configure(api_key="ct_later", max_output_size=5678)
        assert config is not None
        assert (config.max_input_size, config.max_output_size) == (1234, 5678)

    def test_a_later_setting_wins_over_a_stored_one(self) -> None:
        cmpnd.configure(max_input_size=1234)
        config = cmpnd.configure(api_key="ct_later", max_input_size=99)
        assert config is not None and config.max_input_size == 99

    def test_a_settings_only_call_keeps_the_configured_account(self) -> None:
        cmpnd.configure(api_key="ct_configured", endpoint=OTHER_ENDPOINT)
        config = cmpnd.configure(max_input_size=1234)
        assert config is not None
        assert (config.api_key, config.endpoint, config.max_input_size) == ("ct_configured", OTHER_ENDPOINT, 1234)

    def test_a_settings_only_call_with_a_login_configures_that_account(self) -> None:
        _log_in("ct_stored")
        config = cmpnd.configure(max_input_size=1234)
        assert config is not None
        assert (config.api_key, config.max_input_size) == ("ct_stored", 1234)


@pytest.mark.parametrize(
    "client",
    [_traces._client, _valsets._client, _assessments._client, provider_credentials._client],
    ids=["traces", "valsets", "assessments", "credentials"],
)
class TestReaders:
    def test_use_the_stored_login(self, client) -> None:
        _log_in("ct_stored")
        api = client(None, None)
        assert (api._api_key, api._endpoint) == ("ct_stored", ENDPOINT)

    def test_name_cmpnd_login_when_no_key_is_found(self, client) -> None:
        with pytest.raises(cmpnd._http.ApiError, match="cmpnd login"):
            client(None, None)
