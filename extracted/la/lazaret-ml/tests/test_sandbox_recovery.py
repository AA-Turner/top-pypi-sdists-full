"""Cloud sandbox recovery without live credentials or rented machines."""

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from lazaret_ml import providers
from lazaret_ml.config import SandboxConfig, Secrets
from lazaret_ml.gpu import machine
from lazaret_ml.providers.aws import Ec2Machines
from lazaret_ml.providers.digitalocean import Droplets
from lazaret_ml.runs import _write_atomic
from lazaret_ml.sandbox import recovery
from lazaret_ml.sandbox.remote import RemoteSandbox
from test_cli import CONFIG, run

DO = SandboxConfig(provider="digitalocean")
NAME = "lazaret-sandbox-" + "a" * 32


@pytest.fixture
def cloud(monkeypatch: pytest.MonkeyPatch) -> Mock:
    machine = Mock()
    machine.create.return_value = "123"
    machine.find_sandbox.return_value = ("123", "active")
    monkeypatch.setattr(providers, "sandbox_machines", lambda config, secrets: machine)
    return machine


def test_cli_preview_and_cleanup(tmp_path: Path, cloud: Mock) -> None:
    config = tmp_path / "config.yaml"
    config.write_text(CONFIG + "\nsandbox:\n  provider: digitalocean\n")
    folder = tmp_path / "runs" / recovery.DIRECTORY
    with recovery.track(folder, cloud, DO) as (machines, name):
        machines.create(name, "private boot script")
        assert "private" not in (folder / (name + ".json")).read_text()
        listing = run(config, "sandbox", "list", "--json")
        assert json.loads(listing.stdout)["rentals"][0]["state"] == "active"
        assert run(config, "sandbox", "cleanup", name, "--execute").exit_code != 0
        cloud.find_sandbox.assert_not_called()
    status = json.loads(run(config, "sandbox", "status", name, "--json").stdout)
    assert status["machine_id"] == "123" and status["cloud_state"] == "active"
    assert status["elapsed_minutes"] >= 0 and not status["expired"]
    assert json.loads(run(config, "sandbox", "cleanup", name, "--json").stdout)["dry_run"]
    cloud.destroy.assert_not_called()
    assert run(config, "sandbox", "cleanup", name, "--execute").exit_code == 0
    cloud.destroy.assert_called_once_with("123")
    assert run(config, "sandbox", "cleanup", name, "--execute").exit_code != 0
    assert recovery.rentals(folder) == []


def test_successful_close(tmp_path: Path, cloud: Mock) -> None:
    with recovery.track(tmp_path, cloud, DO) as (machines, name):
        machines.destroy(machines.create(name, ""))
    assert not list(tmp_path.iterdir())


def test_create_response_lost(tmp_path: Path, cloud: Mock) -> None:
    cloud.create.side_effect = TimeoutError()
    with recovery.track(tmp_path, cloud, DO) as (machines, name), pytest.raises(TimeoutError):
        machines.create(name, "")
    assert recovery.rentals(tmp_path)[0]["machine_id"] is None
    recovery.inspect_rental(tmp_path, name, DO, Secrets(), execute=True)
    cloud.find_sandbox.assert_called_once_with(name)
    cloud.destroy.assert_called_once_with("123")


def test_process_death_releases_lock(tmp_path: Path, cloud: Mock) -> None:
    source = """
import os,sys
from pathlib import Path
from unittest.mock import Mock
from lazaret_ml.config import SandboxConfig
from lazaret_ml.sandbox.recovery import track
with track(Path(sys.argv[1]),Mock(create=Mock(return_value="123")),SandboxConfig(provider="digitalocean")) as (machines,name):
    machines.create(name,"")
    os._exit(22)
"""
    result = subprocess.run(  # noqa: S603 - fixed interpreter and inline fixture
        [sys.executable, "-c", source, str(tmp_path)],
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")},
        timeout=30,
    )
    assert result.returncode == 22
    (row,) = recovery.rentals(tmp_path)
    assert row["state"] == "interrupted" and row["machine_id"] == "123"
    recovery.inspect_rental(tmp_path, str(row["name"]), DO, Secrets(), execute=True)
    cloud.destroy.assert_called_once_with("123")


@pytest.mark.parametrize("response", [None, ("456", "active"), RuntimeError("secret")])
def test_unverified_machine(tmp_path: Path, cloud: Mock, response: object) -> None:
    with recovery.track(tmp_path, cloud, DO) as (machines, name):
        machines.create(name, "")
    if isinstance(response, Exception):
        cloud.find_sandbox.side_effect = response
    else:
        cloud.find_sandbox.return_value = response
    with pytest.raises(recovery.RecoveryError) as error:
        recovery.inspect_rental(tmp_path, name, DO, Secrets(), execute=True)
    assert "secret" not in str(error.value)
    assert len(recovery.rentals(tmp_path)) == 1
    cloud.destroy.assert_not_called()


def test_delete_failure_retains_record(tmp_path: Path, cloud: Mock) -> None:
    cloud.destroy.side_effect = RuntimeError("secret")
    with recovery.track(tmp_path, cloud, DO) as (machines, name):
        machine_id = machines.create(name, "")
        with pytest.raises(RuntimeError):
            machines.destroy(machine_id)
    with pytest.raises(recovery.RecoveryError, match="deletion failed"):
        recovery.inspect_rental(tmp_path, name, DO, Secrets(), execute=True)
    assert recovery.rentals(tmp_path)[0]["machine_id"] == "123"


def test_wrong_region_or_invalid_record(tmp_path: Path, cloud: Mock) -> None:
    with recovery.track(tmp_path, cloud, DO) as (machines, name):
        machines.create(name, "")
    other = DO.model_copy(
        update={"digitalocean": DO.digitalocean.model_copy(update={"region": "nyc1"})}
    )
    with pytest.raises(recovery.RecoveryError):
        recovery.inspect_rental(tmp_path, name, other, Secrets(), execute=True)
    (tmp_path / (name + ".json")).write_text("{}")
    for query in (name, "../" + name):
        with pytest.raises(recovery.RecoveryError):
            recovery.inspect_rental(tmp_path, query, DO, Secrets(), execute=True)
    cloud.find_sandbox.assert_not_called()


def test_droplet_identity() -> None:
    api = Mock()
    droplet = Droplets(DO.digitalocean, Secrets(), client=SimpleNamespace(droplets=api))
    row = {
        "name": NAME,
        "tags": ["lazaret"],
        "region": {"slug": DO.digitalocean.region},
        "id": 123,
        "status": "off",
    }
    api.list.return_value = {"droplets": [row]}
    assert droplet.find_sandbox(NAME) == ("123", "off")
    for bad in (
        [row, row],
        [dict(row, tags=[])],
        [dict(row, name="other")],
        [dict(row, region={"slug": "other"})],
    ):
        api.list.return_value = {"droplets": bad}
        with pytest.raises(ValueError):
            droplet.find_sandbox(NAME)


def test_ec2_identity_and_pagination() -> None:
    ec2 = Mock()
    machine = Ec2Machines(DO.aws, ec2=ec2, ssm=Mock(), purpose="sandbox")
    instance = {
        "Tags": [{"Key": "Name", "Value": NAME}, {"Key": "lazaret", "Value": "sandbox"}],
        "InstanceId": "i-123",
        "State": {"Name": "running"},
    }
    page = {"Reservations": [{"Instances": [instance]}]}
    pages = ec2.get_paginator.return_value.paginate
    pages.return_value = [page]
    assert machine.find_sandbox(NAME) == ("i-123", "running")
    pages.return_value = [page, page]
    with pytest.raises(ValueError):
        machine.find_sandbox(NAME)
    pages.return_value = [page]
    instance["Tags"] = [{"Key": "Name", "Value": NAME}, {"Key": "lazaret", "Value": "gpu-test"}]
    with pytest.raises(ValueError):
        machine.find_sandbox(NAME)


@pytest.mark.parametrize("fail_at", [1, 2])
def test_record_write_failure(
    tmp_path: Path, cloud: Mock, monkeypatch: pytest.MonkeyPatch, fail_at: int
) -> None:
    write = _write_atomic
    calls = 0

    def flaky(path: Path, data: bytes) -> None:
        nonlocal calls
        calls += 1
        if calls == fail_at:
            raise OSError("disk full")
        write(path, data)

    monkeypatch.setattr(recovery, "_write_atomic", flaky)
    with (
        pytest.raises(machine.GpuSetupError),
        recovery.track(tmp_path, cloud, DO) as (machines, name),
    ):
        machines.create(name, "")
    if fail_at == 1:
        cloud.create.assert_not_called()
    else:
        cloud.destroy.assert_called_once_with("123")
    assert not recovery.rentals(tmp_path)


def test_missing_lock_is_not_a_free_lock(tmp_path: Path, cloud: Mock) -> None:
    with recovery.track(tmp_path, cloud, DO) as (machines, name):
        machines.create(name, "")
    (tmp_path / (name + ".lock")).unlink()
    assert recovery.rentals(tmp_path)[0]["state"] == "invalid"
    with pytest.raises(recovery.RecoveryError, match="lock"):
        recovery.inspect_rental(tmp_path, name, DO, Secrets(), execute=True)
    cloud.find_sandbox.assert_not_called()


def test_concurrent_cleanup(tmp_path: Path, cloud: Mock) -> None:
    with recovery.track(tmp_path, cloud, DO) as (machines, name):
        machines.create(name, "")

    def race(machine_id: str) -> None:
        with pytest.raises(recovery.RecoveryError, match="active"):
            recovery.inspect_rental(tmp_path, name, DO, Secrets(), execute=True)

    cloud.destroy.side_effect = race
    recovery.inspect_rental(tmp_path, name, DO, Secrets(), execute=True)
    cloud.destroy.assert_called_once_with("123")


def test_remote_lifecycle(tmp_path: Path, cloud: Mock, monkeypatch: pytest.MonkeyPatch) -> None:
    keys = machine.Keys(tmp_path, tmp_path / "login", "login-key", "host-private", "host-public")
    monkeypatch.setattr(machine, "make_keys", Mock(return_value=keys))
    monkeypatch.setattr(machine, "RemoteHost", Mock())
    monkeypatch.setattr(RemoteSandbox, "_install", Mock())
    monkeypatch.setattr(RemoteSandbox, "_call", Mock(return_value={"description": "test"}))
    cloud.address.return_value = "192.0.2.1"
    sandbox = RemoteSandbox(
        DO.model_copy(update={"image": "worker@sha256:" + "a" * 64}),
        Secrets(),
        log_path=tmp_path / "sessions.jsonl",
    )
    sandbox.describe()
    folder = tmp_path / recovery.DIRECTORY
    (row,) = recovery.rentals(folder)
    assert row["state"] == "active" and row["name"] == cloud.create.call_args.args[0]
    assert sandbox.close() is None
    cloud.destroy.assert_called_once_with("123")
    assert not recovery.rentals(folder)
