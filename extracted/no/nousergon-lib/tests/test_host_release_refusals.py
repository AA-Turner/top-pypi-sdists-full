"""Refusals in host_release: a stopped worker is not reloaded, and malformed declarations are refused."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import pytest

from nousergon_lib import host_release as deploy
from tests.test_host_release import Host

WORKER, OTHER = "example.service", "example-other.service"
TIMER = "example.timer"
INSTALL = "[Install]\nWantedBy=multi-user.target\n"
RELOAD = {"reload": {"check": ["reload-check", "--running", "{origin}"], "seconds": 30}}


class UnitsHost(Host):
    """A host whose releases declare the workers a test gives them."""

    def __init__(self, tmp_path: Path, workers: tuple[str, ...]) -> None:
        super().__init__(tmp_path)
        self.declared_workers = workers
        self.other_worker = OTHER
        self.unit_content = {
            WORKER: f"[Service]\n{INSTALL}",
            OTHER: f"[Service]\n{INSTALL}",
            self.deploy_unit: "[Service]\n",
            self.timer: f"[Timer]\n{INSTALL}",
            self.beat: "[Service]\n",
            self.beat_timer: f"[Timer]\n{INSTALL}",
        }

    def load_pin(self, path: Path) -> deploy.ReleasePin:
        pin = super().load_pin(path)
        return replace(pin, units=deploy.Units(self.declared_workers, (self.timer, self.beat_timer)))


def two_releases(tmp_path: Path, workers: tuple[str, ...]) -> tuple[UnitsHost, Path, Path]:
    host = UnitsHost(tmp_path, workers)
    venv = host.root / "venvs" / "shared"
    venv.mkdir(parents=True)
    origin, release = (host.root / "releases" / name for name in ("a" * 40, "b" * 40))
    for path in (origin, release):
        config = path / "config" / host.config_path.name
        config.parent.mkdir(parents=True)
        _ = config.write_text(json.dumps({"version": "1.0", **RELOAD}))
        deploy.write_units(path / "systemd", host.shipped())
        (path / "venv").symlink_to(venv)
    for worker in workers:
        host.systemd.start(worker)
    return host, origin, release


def test_reloadable_is_true_for_another_release_with_the_same_environment_and_units(tmp_path: Path) -> None:
    host, origin, release = two_releases(tmp_path, (WORKER, OTHER))
    deployer = host.deployer()
    assert deployer.reloadable(origin, release) is True
    assert f"reload-check --running {deployer.config(origin)}" in host.calls


@pytest.mark.parametrize("state", ["failed", "inactive"])
def test_reloadable_is_false_and_skips_the_check_when_a_worker_is_not_active(tmp_path: Path, state: str) -> None:
    host, origin, release = two_releases(tmp_path, (WORKER, OTHER))
    host.systemd.states[OTHER] = state
    assert host.deployer().reloadable(origin, release) is False
    assert not any("reload-check" in call for call in host.calls)


def test_reloadable_is_false_and_skips_the_check_for_the_release_already_running(tmp_path: Path) -> None:
    host, _origin, release = two_releases(tmp_path, (WORKER, OTHER))
    current = host.root / "current"
    current.symlink_to(release)
    assert host.deployer().reloadable(current, release) is False
    assert not any("reload-check" in call for call in host.calls)


def test_reloadable_is_false_and_skips_the_check_without_an_earlier_release(tmp_path: Path) -> None:
    host, _origin, release = two_releases(tmp_path, (WORKER, OTHER))
    assert host.deployer().reloadable(None, release) is False
    assert not any("reload-check" in call for call in host.calls)


def test_reloadable_is_false_and_skips_the_check_when_the_release_declares_no_worker(tmp_path: Path) -> None:
    host, origin, release = two_releases(tmp_path, ())
    assert host.deployer().reloadable(origin, release) is False
    assert not any("reload-check" in call for call in host.calls)


@pytest.mark.parametrize(
    ("units", "files", "reason"),
    [
        (deploy.Units((WORKER, WORKER)), (WORKER,), "a unit is declared twice"),
        (deploy.Units((TIMER,)), (TIMER,), "workers takes services only"),
        (
            deploy.Units(enable=(WORKER,)),
            (WORKER,),
            "enable takes timers, paths and sockets only: a service belongs in workers",
        ),
    ],
    ids=["duplicate", "timer-worker", "service-enable"],
)
def test_units_check_refuses_with_its_own_reason(
    tmp_path: Path, units: deploy.Units, files: tuple[str, ...], reason: str
) -> None:
    folder = tmp_path / "units"
    folder.mkdir()
    for name in files:
        _ = (folder / name).write_text(INSTALL)
    with pytest.raises(deploy.Refused) as caught:
        units.check(folder)
    assert str(caught.value) == reason


@pytest.mark.parametrize("unit", [TIMER, "example.path", "example.socket"])
def test_units_check_accepts_a_timer_path_or_socket_to_enable(tmp_path: Path, unit: str) -> None:
    folder = tmp_path / "units"
    folder.mkdir()
    _ = (folder / unit).write_text(INSTALL)
    deploy.Units(enable=(unit,)).check(folder)


@pytest.mark.parametrize(
    ("commit", "folder"),
    [("not-a-commit-id", "a" * 40), ("a" * 40, "not-a-folder-id")],
    ids=["commit", "folder"],
)
def test_fetch_refuses_an_answer_that_is_not_a_commit_or_folder_id(
    tmp_path: Path, commit: str, folder: str
) -> None:
    host = Host(tmp_path)
    original = host.run
    answers = iter((commit, folder))

    def run(argv: Sequence[str]) -> str:
        if "rev-parse" in argv:
            return next(answers)
        return original(argv)

    deployer = host.deployer()
    deployer.run = run
    with pytest.raises(deploy.Refused) as caught:
        _ = deployer.fetch()
    assert str(caught.value) == "git names no commit or folder id"
