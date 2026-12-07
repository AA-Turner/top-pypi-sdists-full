"""Bridge from stdlib ``logging`` to an OTel ``LoggerProvider``, independent of the OTel SDK version.

``opentelemetry-sdk`` 1.46 removed ``opentelemetry.sdk._logs.LoggingHandler`` (deprecated since 1.39 in
favour of the handler in ``opentelemetry-instrumentation-logging``), so importing it fails with
``ImportError`` on a fresh install. This handler reproduces the 1.45 SDK handler on top of the stable
logs API (``opentelemetry.logs``, ``opentelemetry._logs`` before 1.46, loaded through
``_otel_logs_compat``), so it behaves the same with every SDK release the SDK allows and adds
no dependency.
"""

import logging
import threading
import traceback
from collections.abc import Mapping, Sequence
from time import time_ns
from typing import Any

from opentelemetry.context import get_current
from opentelemetry.util.types import AnyValue

from mistralai.workflows.core.tracing._otel_logs_compat import ApiLoggerProvider as LoggerProvider
from mistralai.workflows.core.tracing._otel_logs_compat import (
    LogRecord,
    NoOpLogger,
    SeverityNumber,
    get_logger,
    get_logger_provider,
)

# Natural LogRecord attributes, which are not exported as OTel attributes; as the OTel SDK handler.
# https://docs.python.org/3/library/logging.html#logrecord-attributes
_RESERVED_ATTRS = frozenset(
    (
        "asctime",
        "args",
        "created",
        "exc_info",
        "exc_text",
        "filename",
        "funcName",
        "getMessage",
        "message",
        "levelname",
        "levelno",
        "lineno",
        "module",
        "msecs",
        "msg",
        "name",
        "pathname",
        "process",
        "processName",
        "relativeCreated",
        "stack_info",
        "thread",
        "threadName",
        "taskName",
    )
)

# Semantic-convention keys (opentelemetry.semconv.attributes code_attributes / exception_attributes).
_CODE_FILE_PATH = "code.file.path"
_CODE_FUNCTION_NAME = "code.function.name"
_CODE_LINE_NUMBER = "code.line.number"
_EXCEPTION_TYPE = "exception.type"
_EXCEPTION_MESSAGE = "exception.message"
_EXCEPTION_STACKTRACE = "exception.stacktrace"

# Python level names to OTel severity text (data model "displaying severity"): WARNING -> WARN,
# CRITICAL -> FATAL; every other name passes through.
_PYTHON_TO_OTEL_SEVERITY_TEXT = {"WARNING": "WARN", "CRITICAL": "FATAL"}

# Each stdlib decade (DEBUG=10 ... CRITICAL=50) maps to the first of its four OTel severity numbers.
_DECADE_TO_SEVERITY_BASE = {
    1: SeverityNumber.DEBUG.value,
    2: SeverityNumber.INFO.value,
    3: SeverityNumber.WARN.value,
    4: SeverityNumber.ERROR.value,
    5: SeverityNumber.FATAL.value,
}


def std_to_otel(levelno: int) -> SeverityNumber:
    """Map a stdlib level number to an OTel severity number, as the OTel SDK does.

    ``N0`` maps to the decade's first severity, ``N1``-``N2`` to the next ones, and ``N3``-``N9`` to the
    fourth (e.g. 20 -> INFO, 21 -> INFO2, 25 -> INFO4). Below 10 is UNSPECIFIED, above 53 FATAL4.
    """
    if levelno < logging.DEBUG:
        return SeverityNumber.UNSPECIFIED
    if levelno > 53:
        return SeverityNumber.FATAL4
    base = _DECADE_TO_SEVERITY_BASE[levelno // 10]
    return SeverityNumber(base + min(levelno % 10, 3))


class OtelLoggingHandler(logging.Handler):
    """Writes stdlib log records to an OTel ``LoggerProvider``, like the OTel SDK 1.45 ``LoggingHandler``."""

    def __init__(self, level: int = logging.NOTSET, logger_provider: LoggerProvider | None = None) -> None:
        super().__init__(level=level)
        self._logger_provider = logger_provider or get_logger_provider()

    def _get_attributes(self, record: logging.LogRecord) -> dict[str, Any]:
        attributes: dict[str, Any] = {k: v for k, v in vars(record).items() if k not in _RESERVED_ATTRS}
        attributes[_CODE_FILE_PATH] = record.pathname
        attributes[_CODE_FUNCTION_NAME] = record.funcName
        attributes[_CODE_LINE_NUMBER] = record.lineno
        if record.exc_info:
            exctype, value, tb = record.exc_info
            if exctype is not None:
                attributes[_EXCEPTION_TYPE] = exctype.__name__
            if value is not None and value.args:
                attributes[_EXCEPTION_MESSAGE] = str(value.args[0])
            if tb is not None:
                attributes[_EXCEPTION_STACKTRACE] = "".join(traceback.format_exception(*record.exc_info))
        return attributes

    def _body(self, record: logging.LogRecord) -> AnyValue:
        if self.formatter:
            return self.format(record)
        # `getMessage()` only formats when args are given; a non-string msg without args is exported as
        # the value itself when OTLP can carry it, else as its string, as the OTel SDK handler does.
        if not record.args and not isinstance(record.msg, str):
            if record.msg is None or isinstance(record.msg, (bool, bytes, int, float, Sequence, Mapping)):
                return record.msg
            return str(record.msg)
        return record.getMessage()

    def _translate(self, record: logging.LogRecord) -> LogRecord:
        return LogRecord(
            timestamp=int(record.created * 1e9),
            observed_timestamp=time_ns(),
            context=get_current() or None,
            severity_text=_PYTHON_TO_OTEL_SEVERITY_TEXT.get(record.levelname, record.levelname),
            severity_number=std_to_otel(record.levelno),
            body=self._body(record),
            attributes=self._get_attributes(record),
        )

    def emit(self, record: logging.LogRecord) -> None:
        """Emit a record, unless the provider hands out a no-op logger."""
        logger = get_logger(record.name, logger_provider=self._logger_provider)
        if not isinstance(logger, NoOpLogger):
            logger.emit(self._translate(record))

    def flush(self) -> None:
        """Flush the provider off-thread (a flush from a log call can deadlock; OTel python #4636)."""
        force_flush = getattr(self._logger_provider, "force_flush", None)
        if callable(force_flush):
            threading.Thread(target=force_flush).start()
