import logging
import sys

import pytest

from elementary_runtime.cli.logging import configure_logging


def test_configure_logging_installs_one_stderr_handler() -> None:
    configure_logging("DEBUG")
    root = logging.getLogger()
    assert root.level == logging.DEBUG
    assert len(root.handlers) == 1
    handler = root.handlers[0]
    assert isinstance(handler, logging.StreamHandler)
    assert handler.stream is sys.stderr


def test_configure_logging_replaces_existing_handlers() -> None:
    configure_logging("INFO")
    configure_logging("ERROR")
    root = logging.getLogger()
    assert root.level == logging.ERROR
    assert len(root.handlers) == 1


def test_http_client_loggers_stay_at_warning() -> None:
    configure_logging("DEBUG")
    for name in ("httpx", "httpcore"):
        logger = logging.getLogger(name)
        assert logger.level == logging.WARNING
        assert not logger.isEnabledFor(logging.INFO)
        assert logger.isEnabledFor(logging.WARNING)


def test_package_logs_reach_the_root_handler(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO")
    logging.getLogger("elementary_runtime.example").info("runtime ready")
    logging.getLogger("elementary_runtime.example").debug("hidden detail")
    captured = capsys.readouterr().err
    assert "runtime ready" in captured
    assert "elementary_runtime.example" in captured
    assert "INFO" in captured
    assert "hidden detail" not in captured


def test_log_format_includes_extra_fields(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO")
    logging.getLogger("elementary_runtime.example").info(
        "connection check finished",
        extra={"health": "healthy", "error_code": None},
    )
    captured = capsys.readouterr().err
    assert "connection check finished health=healthy error_code=None" in captured
