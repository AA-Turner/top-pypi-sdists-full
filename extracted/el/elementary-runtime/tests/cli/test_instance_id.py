from pathlib import Path

import pytest

from elementary_runtime.cli.errors import CliError, InvalidInstanceIdError
from elementary_runtime.cli.instance_id import (
    POD_NAME_ENV,
    POD_UID_ENV,
    resolve_display_name,
    resolve_instance_id,
)
from elementary_runtime.config.sections import InstanceConfig
from elementary_runtime.protocol.limits import (
    MAX_INSTANCE_ID_LENGTH,
    MAX_INSTANCE_ID_PREFIX_LENGTH,
)

from .factory import Factory


def test_host_instance_id_uses_the_hostname() -> None:
    assert resolve_instance_id(InstanceConfig(), None) == f"host:{Factory.HOSTNAME}"


def test_blank_explicit_id_is_generated() -> None:
    assert resolve_instance_id(InstanceConfig(), "  ") == f"host:{Factory.HOSTNAME}"


@pytest.mark.parametrize("marker_name", [".dockerenv", ".containerenv"])
def test_container_marker_selects_docker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, marker_name: str
) -> None:
    marker = tmp_path / marker_name
    marker.write_text("", encoding="utf-8")
    monkeypatch.setattr(
        "elementary_runtime.cli.instance_id.CONTAINER_MARKER_PATHS",
        (marker,),
    )
    assert resolve_instance_id(InstanceConfig(), None) == f"docker:{Factory.HOSTNAME}"


def test_prefix_is_prepended_to_the_generated_id() -> None:
    instance = InstanceConfig(id_prefix=Factory.ID_PREFIX)
    assert (
        resolve_instance_id(instance, None)
        == f"{Factory.ID_PREFIX}:host:{Factory.HOSTNAME}"
    )


def test_helm_pod_uid_skips_the_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(POD_UID_ENV, Factory.POD_UID)
    instance = InstanceConfig(id_prefix=Factory.ID_PREFIX)
    assert resolve_instance_id(instance, None) == f"helm:{Factory.POD_UID}"


def test_helm_wins_over_a_container_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    marker = tmp_path / ".dockerenv"
    marker.write_text("", encoding="utf-8")
    monkeypatch.setattr(
        "elementary_runtime.cli.instance_id.CONTAINER_MARKER_PATHS",
        (marker,),
    )
    monkeypatch.setenv(POD_UID_ENV, Factory.POD_UID)
    instance = InstanceConfig(id_prefix=Factory.ID_PREFIX)
    assert resolve_instance_id(instance, None) == f"helm:{Factory.POD_UID}"


def test_explicit_id_is_used_as_given(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(POD_UID_ENV, Factory.POD_UID)
    instance = InstanceConfig(id_prefix=Factory.ID_PREFIX)
    assert resolve_instance_id(instance, "custom-id") == "custom-id"


def test_invalid_instance_id_is_rejected() -> None:
    with pytest.raises(InvalidInstanceIdError):
        resolve_instance_id(InstanceConfig(), "has space")


def test_overlong_instance_id_is_rejected() -> None:
    with pytest.raises(InvalidInstanceIdError):
        resolve_instance_id(InstanceConfig(), "a" * (MAX_INSTANCE_ID_LENGTH + 1))


def test_generated_id_over_the_limit_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "elementary_runtime.cli.instance_id.socket.gethostname",
        lambda: "b" * 122,
    )
    instance = InstanceConfig(id_prefix="a" * MAX_INSTANCE_ID_PREFIX_LENGTH)
    with pytest.raises(InvalidInstanceIdError):
        resolve_instance_id(instance, None)


def test_invalid_hostname_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "elementary_runtime.cli.instance_id.socket.gethostname",
        lambda: "not a host",
    )
    with pytest.raises(InvalidInstanceIdError):
        resolve_instance_id(InstanceConfig(), None)


def test_pod_name_becomes_the_display_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(POD_NAME_ENV, Factory.POD_NAME)
    assert resolve_display_name(InstanceConfig()) == Factory.POD_NAME


def test_configured_display_name_wins(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(POD_NAME_ENV, Factory.POD_NAME)
    assert (
        resolve_display_name(InstanceConfig(display_name=Factory.HOSTNAME))
        == Factory.HOSTNAME
    )


def test_overlong_pod_name_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(POD_NAME_ENV, "a" * 256)
    with pytest.raises(CliError, match="display name"):
        resolve_display_name(InstanceConfig())
