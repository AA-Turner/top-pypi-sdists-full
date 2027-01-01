import os

import pytest
from pytest import MonkeyPatch

from elementary_runtime.config import (
    InvalidPlaceholderError,
    MissingEnvironmentVariableError,
    RuntimeConfig,
)
from elementary_runtime.config.env import expand_env

from .factory import Factory


def test_expands_braced_variable(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("ELEMENTARY_RUNTIME_TOKEN", Factory.TOKEN)
    assert expand_env("${ELEMENTARY_RUNTIME_TOKEN}") == Factory.TOKEN


def test_missing_variable_is_an_error() -> None:
    with pytest.raises(
        MissingEnvironmentVariableError, match="MISSING_RUNTIME_VAR"
    ) as exc_info:
        expand_env("${MISSING_RUNTIME_VAR}")
    assert exc_info.value.name == "MISSING_RUNTIME_VAR"
    assert exc_info.value.hint is None


def test_default_placeholder_falls_back() -> None:
    assert expand_env("${MISSING_RUNTIME_VAR:-fallback}") == "fallback"


def test_required_placeholder_uses_custom_message() -> None:
    with pytest.raises(
        MissingEnvironmentVariableError, match="token is required"
    ) as exc_info:
        expand_env("${MISSING_RUNTIME_VAR:?token is required}")
    assert exc_info.value.name == "MISSING_RUNTIME_VAR"
    assert exc_info.value.hint == "token is required"


def test_literal_dollar_is_left_untouched() -> None:
    assert expand_env("cost is $5") == "cost is $5"


def test_unbraced_variable_is_left_untouched(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("ELEMENTARY_RUNTIME_TOKEN", Factory.TOKEN)
    assert expand_env("$ELEMENTARY_RUNTIME_TOKEN") == "$ELEMENTARY_RUNTIME_TOKEN"


def test_recover_null_does_not_weaken_missing_variable(
    monkeypatch: MonkeyPatch,
) -> None:
    monkeypatch.setenv("EXPANDVARS_RECOVER_NULL", "recovered")
    with pytest.raises(MissingEnvironmentVariableError):
        expand_env("${MISSING_RUNTIME_VAR}")


def test_assign_default_does_not_mutate_os_environ() -> None:
    name = "ELEMENTARY_RUNTIME_ASSIGN_DEFAULT"
    os.environ.pop(name, None)
    assert expand_env(f"${{{name}:=assigned}}") == "assigned"
    assert name not in os.environ


def test_malformed_placeholder_is_an_error() -> None:
    with pytest.raises(InvalidPlaceholderError):
        expand_env("${MISSING_RUNTIME_VAR")


def test_from_dict_does_not_expand_placeholders(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("ELEMENTARY_RUNTIME_TOKEN", Factory.TOKEN)
    config = RuntimeConfig.from_dict(
        Factory.runtime_config(cloud=Factory.cloud(token="${ELEMENTARY_RUNTIME_TOKEN}"))
    )
    assert config.cloud.token.get_secret_value() == "${ELEMENTARY_RUNTIME_TOKEN}"
