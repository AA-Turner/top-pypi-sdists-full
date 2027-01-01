import logging
from collections.abc import Iterator

import pytest

from elementary_runtime.cli.instance_id import POD_NAME_ENV, POD_UID_ENV
from elementary_runtime.cli.main import CONFIG_ENV, INSTANCE_ID_ENV, LOG_LEVEL_ENV

from .factory import Factory


@pytest.fixture(autouse=True)
def _isolate_cli_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(POD_UID_ENV, raising=False)
    monkeypatch.delenv(POD_NAME_ENV, raising=False)
    monkeypatch.delenv(INSTANCE_ID_ENV, raising=False)
    monkeypatch.delenv(CONFIG_ENV, raising=False)
    monkeypatch.delenv(LOG_LEVEL_ENV, raising=False)
    monkeypatch.setattr(
        "elementary_runtime.cli.instance_id.socket.gethostname",
        lambda: Factory.HOSTNAME,
    )
    monkeypatch.setattr(
        "elementary_runtime.cli.instance_id.CONTAINER_MARKER_PATHS",
        (),
    )


@pytest.fixture(autouse=True)
def _restore_root_logging() -> Iterator[None]:
    root = logging.getLogger()
    level = root.level
    handlers = root.handlers[:]
    httpx_level = logging.getLogger("httpx").level
    httpcore_level = logging.getLogger("httpcore").level
    yield
    for handler in root.handlers[:]:
        if handler not in handlers:
            root.removeHandler(handler)
            handler.close()
    for handler in handlers:
        if handler not in root.handlers:
            root.addHandler(handler)
    root.setLevel(level)
    logging.getLogger("httpx").setLevel(httpx_level)
    logging.getLogger("httpcore").setLevel(httpcore_level)
