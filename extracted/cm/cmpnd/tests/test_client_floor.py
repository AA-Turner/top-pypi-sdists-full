"""The client-floor header: serve names the oldest cmpnd release it supports on
every API answer, and a client below it tells its user to upgrade.

Driven over real ``httpx.Client`` instances with ``MockTransport``, because the
property is that every client the SDK builds carries the hook.
"""

from __future__ import annotations

import ast
import os
import signal
import sys
import threading
import time
import warnings
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

from cmpnd import _http
from cmpnd_ingest import client_floor

FLOOR = client_floor.HEADER


@pytest.fixture(autouse=True)
def _fresh_floor_state(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(client_floor, "_warned", set())
    monkeypatch.setattr(client_floor, "_installed_version", lambda: "0.46.0")
    yield


def _answering(headers: dict[str, str], status: int = 200) -> httpx.MockTransport:
    return httpx.MockTransport(lambda _request: httpx.Response(status, headers=headers, json={}))


def _get(client: httpx.Client) -> None:
    client.get("https://app.cmpnd.ai/api/v1/deployments")


def test_a_client_below_the_floor_is_told_to_upgrade_once() -> None:
    with _http.new_client(transport=_answering({FLOOR: "0.47.0"}, status=401)) as client:
        with pytest.warns(client_floor.UpgradeRequiredWarning) as caught:
            _get(client)
            _get(client)
    assert len(caught) == 1
    message = str(caught[0].message)
    assert "0.46.0" in message and "0.47.0" in message and "pip install -U cmpnd" in message
    # A user who stays on this release on purpose learns from the warning itself
    # how to silence it.
    assert "CMPND_NO_UPGRADE_WARNING=1" in message


def test_the_warning_names_the_callers_line() -> None:
    with _http.new_client(transport=_answering({FLOOR: "0.47.0"})) as client:
        with pytest.warns(client_floor.UpgradeRequiredWarning) as caught:
            call_line = sys._getframe().f_lineno + 1
            client.get("https://app.cmpnd.ai/api/v1/deployments")
    assert (caught[0].filename, caught[0].lineno) == (__file__, call_line)


def test_a_user_who_stays_on_purpose_can_silence_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CMPND_NO_UPGRADE_WARNING", "1")
    with _http.new_client(transport=_answering({FLOOR: "0.47.0"})) as client:
        with warnings.catch_warnings():
            warnings.simplefilter("error", client_floor.UpgradeRequiredWarning)
            _get(client)


def test_the_warning_class_is_public_for_a_warnings_filter() -> None:
    """``warnings.filterwarnings("ignore", category=cmpnd.UpgradeRequiredWarning)``
    silences it in code, as any Python warning is silenced."""
    import cmpnd

    assert cmpnd.UpgradeRequiredWarning is client_floor.UpgradeRequiredWarning
    assert "UpgradeRequiredWarning" in cmpnd.__all__


@pytest.mark.parametrize(
    "headers",
    [
        {FLOOR: "0.46.0"},  # at the floor
        {FLOOR: "0.9.0"},  # below this client, compared as numbers rather than text
        {},  # a server that names no floor
        {FLOOR: "not-a-version"},  # a floor this client cannot read
    ],
)
def test_a_client_at_or_above_the_floor_says_nothing(headers: dict[str, str]) -> None:
    with _http.new_client(transport=_answering(headers)) as client:
        with warnings.catch_warnings():
            warnings.simplefilter("error", client_floor.UpgradeRequiredWarning)
            _get(client)


def test_an_install_without_cmpnd_says_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """A process with no ``cmpnd`` metadata, such as the worker kernel's copy of the
    transport, has no version to compare, and the floor is about cmpnd."""
    monkeypatch.setattr(client_floor, "_installed_version", lambda: None)
    with _http.new_client(transport=_answering({FLOOR: "99.0.0"})) as client:
        with warnings.catch_warnings():
            warnings.simplefilter("error", client_floor.UpgradeRequiredWarning)
            _get(client)


def test_new_client_keeps_the_callers_own_hooks() -> None:
    seen: list[int] = []
    with _http.new_client(
        transport=_answering({FLOOR: "0.47.0"}),
        event_hooks={"response": [lambda response: seen.append(response.status_code)]},
    ) as client:
        with pytest.warns(client_floor.UpgradeRequiredWarning):
            _get(client)
    assert seen == [200]


def test_the_exporter_clients_carry_the_hook() -> None:
    from cmpnd_ingest.exporter_http import BatchExporter

    kwargs = BatchExporter._client_kwargs  # pyright: ignore[reportPrivateUsage]
    source = Path(__import__("inspect").getsourcefile(kwargs) or "").read_text()
    assert "client_floor.event_hooks()" in source


def test_every_sdk_client_is_built_by_new_client() -> None:
    """A client built any other way would never warn. The exporter builds its two
    clients from ``_client_kwargs``, which the test above holds to the hook."""
    root = Path(_http.__file__).resolve().parent
    allowed = {root / "_http.py"}
    offenders: list[str] = []
    for path in sorted(root.rglob("*.py")):
        if path in allowed:
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"Client", "AsyncClient"}
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "httpx"
            ):
                offenders.append(f"{path.relative_to(root.parent)}:{node.lineno}")
    assert offenders == [], f"build these clients with cmpnd._http.new_client: {offenders}"


@pytest.mark.skipif(not hasattr(os, "fork"), reason="needs os.fork")
def test_a_child_forked_while_another_thread_holds_the_lock_still_warns() -> None:
    """A fork copies a held lock, and the thread holding it does not survive into
    the child. Without a reset, the child's first answer that names a floor would
    block forever, hanging the call or the exporter thread that made it."""
    held, release = threading.Event(), threading.Event()

    def hold_the_lock() -> None:
        with client_floor._lock():
            held.set()
            release.wait()

    holder = threading.Thread(target=hold_the_lock)
    holder.start()
    assert held.wait(timeout=5)
    try:
        with warnings.catch_warnings():
            # The fork itself warns that the process has threads; that is the point.
            warnings.simplefilter("ignore", DeprecationWarning)
            pid = os.fork()
        if pid == 0:  # the child
            code = 1
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", client_floor.UpgradeRequiredWarning)
                    client_floor.check_client_floor(httpx.Response(200, headers={FLOOR: "0.99.0"}))
                code = 0
            finally:
                os._exit(code)
        deadline = time.monotonic() + 5
        while True:
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                break
            if time.monotonic() > deadline:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
                pytest.fail("the forked child blocked on the lock it inherited held")
            time.sleep(0.01)
        assert os.waitstatus_to_exitcode(status) == 0
    finally:
        release.set()
        holder.join(timeout=5)


def test_the_installed_release_is_read_once_per_process(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every answer carries the header, and most are read on the sender's loop. Reading
    the installed release scans sys.path, so it happens once, not per answer."""
    import importlib.metadata

    monkeypatch.undo()
    monkeypatch.setattr(client_floor, "_warned", set())
    calls: list[str] = []
    real = importlib.metadata.version

    def counting(name: str) -> str:
        calls.append(name)
        return real(name)

    monkeypatch.setattr(importlib.metadata, "version", counting)
    getattr(client_floor._installed_version, "cache_clear", lambda: None)()
    answer = httpx.Response(200, headers={FLOOR: "0.0.1"})
    for _ in range(3):
        client_floor.check_client_floor(answer)
    assert calls.count("cmpnd") <= 1, calls
