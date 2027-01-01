"""Cancelling a run: it stops, and nothing it rented or downloaded is left behind."""

import json
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from fakes import FakeHub, FakeSandbox
from lazaret_ml import cancel, cli, guidance, run_log
from lazaret_ml.config import load_settings
from lazaret_ml.gpu.machine import Session, rented
from lazaret_ml.runs import RunStore, Status
from test_cli import config, run
from test_gpu_test import FakeMachines, fake_keygen
from test_ui import Served, make_app
from test_ui import config as ui_config

__all__ = ["config", "ui_config"]  # fixtures
NAME = "ana@example.com"


@pytest.fixture(autouse=True)
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cancel, "POLL_SECONDS", 0.02)


def ask(folder: Path, by: str = NAME) -> None:
    (folder / cancel.CANCEL_NAME).write_text(json.dumps({"by": by}), encoding="utf-8")


def only_run(config: Path) -> tuple[RunStore, str]:
    store = cli._store(load_settings(config, config.parent / ".env"))
    (run_id,) = store.list_ids()
    return store, run_id


def test_a_cancelled_request_stops_and_cleans_up(
    config: Path, fake_hub: FakeHub, fake_sandbox: FakeSandbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    events: list[str] = []

    def scan(found: Any, *_: Any, **__: Any) -> None:
        store, run_id = only_run(config)
        folder = store.path(run_id).parent
        assert any((folder / "quarantine").iterdir())
        found.step("scan").status = Status.RUNNING
        # Another process asks, as `lazaret cancel` and the web UI do.
        thread = threading.Thread(target=cancel.request, args=(store, run_id, NAME))
        thread.start()
        time.sleep(30)

    monkeypatch.setattr(fake_sandbox, "close", lambda: events.append("close"), raising=False)
    monkeypatch.setattr(cli, "run_scan", scan)
    for later in ("run_template", "run_gpu_test", "run_promote"):
        monkeypatch.setattr(cli, later, lambda *a, _n=later, **k: events.append(_n))
    started = time.monotonic()
    result = run(config, "request", "org/model", "--json")
    assert time.monotonic() - started < 10
    assert result.exit_code == 1, result.output
    assert json.loads(result.stdout)["decision"] == "stopped"

    store, run_id = only_run(config)
    folder = store.path(run_id).parent
    saved = store.load(run_id)
    assert saved.stopped == f"cancelled by {NAME}"
    assert saved.step("download").status is Status.PASSED
    assert saved.step("scan").status is Status.PENDING
    assert events and set(events) == {"close"}
    assert not (folder / "quarantine").exists()
    assert not (folder / cancel.CANCEL_NAME).exists()
    settings = load_settings(config, config.parent / ".env")
    (step,) = guidance.next_steps(saved, settings)
    assert "cannot be resumed" in step.text


def test_files_that_cannot_be_deleted_are_named(
    config: Path, fake_hub: FakeHub, fake_sandbox: FakeSandbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    def scan(*_: Any, **__: Any) -> None:
        store, run_id = only_run(config)
        ask(store.path(run_id).parent)
        time.sleep(30)

    def refuse(*_: Any, **__: Any) -> None:
        raise PermissionError

    monkeypatch.setattr(cli, "run_scan", scan)
    monkeypatch.setattr("lazaret_ml.cli.shutil.rmtree", refuse)
    run(config, "request", "org/model", "--json")
    store, run_id = only_run(config)
    stopped = store.load(run_id).stopped or ""
    assert "not all of it was cleaned up" in stopped and "quarantine: PermissionError" in stopped


def test_signing_is_never_cut_short(
    config: Path, fake_hub: FakeHub, fake_sandbox: FakeSandbox, monkeypatch: pytest.MonkeyPatch
) -> None:
    ended: list[bool] = []

    def promote(*_: Any, **__: Any) -> None:
        store, run_id = only_run(config)
        ask(store.path(run_id).parent)
        time.sleep(0.2)
        ended.append(True)

    monkeypatch.setattr(cli, "run_gpu_test", lambda *a, **k: None)
    monkeypatch.setattr(cli, "run_promote", promote)
    run(config, "request", "org/model", "--json")
    store, run_id = only_run(config)
    assert ended == [True]
    assert store.load(run_id).stopped is None


class Asks(FakeMachines):
    """A cancel arrives while the provider is still answering ``during``."""

    def __init__(self, folder: Path, during: str, **kw: Any) -> None:
        super().__init__(**kw)
        self.folder = folder
        self.during = during

    def _asked(self, call: str) -> None:
        if call == self.during:
            ask(self.folder)
            time.sleep(0.2)

    def create(self, name: str, user_data: str) -> str:
        found = super().create(name, user_data)
        self._asked("create")
        return found

    def address(self, machine_id: str) -> str | None:
        self._asked("address")
        return super().address(machine_id)

    def destroy(self, machine_id: str) -> None:
        self._asked("destroy")
        super().destroy(machine_id)


@pytest.mark.parametrize("during", ["create", "address", "body", "destroy"])
def test_a_rented_machine_is_deleted_whenever_the_cancel_lands(tmp_path: Path, during: str) -> None:
    machines = Asks(tmp_path, during)
    session = Session()
    with pytest.raises(cancel.Cancelled), cancel.watch(tmp_path) as watch:
        with (
            cancel.held(),
            rented(machines, "x", 30, session, run=fake_keygen, sleep=lambda s: None),
            cancel.allowed(),
        ):
            assert during in ("body", "destroy")
            machines._asked("body")
        with cancel.allowed():
            pytest.fail("went on after a cancel")
    assert watch.by == NAME
    assert len(machines.created) == 1
    assert machines.destroyed == ["42"]
    assert cancel.leftovers() == []


def test_a_machine_that_may_still_run_is_reported(tmp_path: Path) -> None:
    machines = Asks(tmp_path, "address", destroy_error=True)
    with (
        pytest.raises(cancel.Cancelled),
        cancel.watch(tmp_path),
        cancel.held(),
        rented(machines, "x", 30, Session(), run=fake_keygen, sleep=lambda s: None),
    ):
        pytest.fail("went on after a cancel")
    (left,) = cancel.leftovers()
    assert "machine 42 may still be running" in left


def test_ctrl_c_is_still_an_interrupt(tmp_path: Path) -> None:
    import signal

    with pytest.raises(KeyboardInterrupt) as caught, cancel.watch(tmp_path) as watch:
        signal.raise_signal(signal.SIGINT)  # held: waits
        with cancel.allowed():
            pytest.fail("went on")
    assert not isinstance(caught.value, cancel.Cancelled)
    assert watch.by is None


@contextmanager
def working(folder: Path, step: str = "scan", command: str = "request") -> Iterator[None]:
    """A command working on the run, as another process sees it."""
    with run_log._active(folder):
        logger = run_log.Log(folder / run_log.LOG_NAME, 0, (), command)
        run_log._set_activity(logger, step, "2026-12-25T00:00:00+00:00")
        yield


def test_only_a_working_request_can_be_cancelled(ui_config: Path) -> None:
    from test_decisions import saved, store

    found, runs = saved(ui_config), store(ui_config)
    folder = runs.path(found.run_id).parent
    with pytest.raises(cancel.CancelError, match="nothing is working"):
        cancel.request(runs, found.run_id, NAME)
    for step, command, why in (
        ("promote", "request", "must finish"),
        ("gpu-test", "gpu-test", "Ctrl"),
    ):
        with working(folder, step, command), pytest.raises(cancel.CancelError, match=why):
            cancel.request(runs, found.run_id, NAME)
    with working(folder), pytest.raises(cancel.CancelError, match="who you are"):
        cancel.request(runs, found.run_id, " ")
    assert cancel.requested(folder) is None


def test_the_page_cancels_a_run(ui_config: Path) -> None:
    from test_decisions import saved, store

    found, runs = saved(ui_config), store(ui_config)
    folder = runs.path(found.run_id).parent
    path = f"/api/runs/{found.run_id}"
    for approver, status in ((None, 403), (NAME, 202)):
        served = Served(make_app(ui_config, approver))
        try:
            assert served.post(f"{path}/cancel", {}).status_code in (403, 409)
            with working(folder):
                assert served.client.get(path).json()["can_cancel"] is True
                assert served.post(f"{path}/cancel", {}).status_code == status
                shown = served.client.get(path).json()
                assert shown["cancelling"] is (approver is not None)
        finally:
            served.close()
    assert cancel.requested(folder) == NAME
    found = runs.load(found.run_id)
    found.stopped = f"cancelled by {NAME}"
    runs.save(found)
    served = Served(make_app(ui_config))
    try:
        shown = served.client.get(path).json()
    finally:
        served.close()
    assert shown["state"] == "cancelled" and shown["headline"] == f"Cancelled by {NAME}"


def test_cancel_command(config: Path, fake_hub: FakeHub, fake_sandbox: FakeSandbox) -> None:
    run(config, "request", "org/model", "--json")
    store, run_id = only_run(config)
    folder = store.path(run_id).parent
    assert run(config, "cancel", run_id, "--by", NAME).exit_code != 0  # it has ended
    with working(folder):
        result = run(config, "cancel", run_id, "--by", NAME)
    assert result.exit_code == 0, result.output
    assert cancel.requested(folder) == NAME
