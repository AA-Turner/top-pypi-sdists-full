import logging
import sys
from typing import Any

import pytest
from opentelemetry._logs import SeverityNumber
from opentelemetry.sdk._logs import LoggerProvider
from opentelemetry.sdk._logs.export import InMemoryLogRecordExporter, SimpleLogRecordProcessor

from mistralai.workflows.core.tracing._otel_logging_handler import OtelLoggingHandler, std_to_otel


def _record(
    msg: Any = "hello %s", args: Any = ("world",), level: int = logging.INFO, exc_info: Any = None
) -> logging.LogRecord:
    return logging.LogRecord(
        name="mistralai.test",
        level=level,
        pathname="/app/worker.py",
        lineno=12,
        msg=msg,
        args=args,
        exc_info=exc_info,
        func="run",
    )


def _exported(handler_provider: tuple[OtelLoggingHandler, InMemoryLogRecordExporter], record: logging.LogRecord) -> Any:
    handler, exporter = handler_provider
    handler.emit(record)
    (finished,) = exporter.get_finished_logs()
    return finished.log_record


@pytest.fixture
def handler_and_exporter() -> tuple[OtelLoggingHandler, InMemoryLogRecordExporter]:
    provider = LoggerProvider()
    exporter = InMemoryLogRecordExporter()
    provider.add_log_record_processor(SimpleLogRecordProcessor(exporter))
    return OtelLoggingHandler(logger_provider=provider), exporter


@pytest.mark.parametrize(
    ("levelno", "expected"),
    [
        (0, SeverityNumber.UNSPECIFIED),
        (9, SeverityNumber.UNSPECIFIED),
        (logging.DEBUG, SeverityNumber.DEBUG),
        (11, SeverityNumber.DEBUG2),
        (12, SeverityNumber.DEBUG3),
        (13, SeverityNumber.DEBUG4),
        (19, SeverityNumber.DEBUG4),
        (logging.INFO, SeverityNumber.INFO),
        (25, SeverityNumber.INFO4),
        (logging.WARNING, SeverityNumber.WARN),
        (31, SeverityNumber.WARN2),
        (logging.ERROR, SeverityNumber.ERROR),
        (42, SeverityNumber.ERROR3),
        (logging.CRITICAL, SeverityNumber.FATAL),
        (53, SeverityNumber.FATAL4),
        (60, SeverityNumber.FATAL4),
    ],
)
def test_std_to_otel_matches_the_otel_sdk_mapping(levelno: int, expected: SeverityNumber) -> None:
    assert std_to_otel(levelno) is expected


def test_record_is_exported_with_body_severity_and_code_attributes(
    handler_and_exporter: tuple[OtelLoggingHandler, InMemoryLogRecordExporter],
) -> None:
    record = _record()
    record.__dict__["status_code"] = 404

    exported = _exported(handler_and_exporter, record)

    assert exported.body == "hello world"
    assert exported.severity_text == "INFO"
    assert exported.severity_number is SeverityNumber.INFO
    assert exported.timestamp == int(record.created * 1e9)
    assert dict(exported.attributes) == {
        "status_code": 404,
        "code.file.path": "/app/worker.py",
        "code.function.name": "run",
        "code.line.number": 12,
    }


@pytest.mark.parametrize(("level", "text"), [(logging.WARNING, "WARN"), (logging.CRITICAL, "FATAL")])
def test_severity_text_uses_otel_names(
    handler_and_exporter: tuple[OtelLoggingHandler, InMemoryLogRecordExporter], level: int, text: str
) -> None:
    assert _exported(handler_and_exporter, _record(level=level)).severity_text == text


def test_exception_attributes_are_exported(
    handler_and_exporter: tuple[OtelLoggingHandler, InMemoryLogRecordExporter],
) -> None:
    try:
        raise ValueError("boom")
    except ValueError:
        record = _record(level=logging.ERROR, exc_info=sys.exc_info())

    attributes = _exported(handler_and_exporter, record).attributes

    assert attributes["exception.type"] == "ValueError"
    assert attributes["exception.message"] == "boom"
    assert "ValueError: boom" in attributes["exception.stacktrace"]


@pytest.mark.parametrize(("msg", "body"), [({"k": "v"}, {"k": "v"}), (None, None), (object, str(object))])
def test_non_string_messages_without_args_keep_exportable_values(
    handler_and_exporter: tuple[OtelLoggingHandler, InMemoryLogRecordExporter], msg: Any, body: Any
) -> None:
    assert _exported(handler_and_exporter, _record(msg=msg, args=())).body == body


def test_formatter_renders_the_body(handler_and_exporter: tuple[OtelLoggingHandler, InMemoryLogRecordExporter]) -> None:
    handler_and_exporter[0].setFormatter(logging.Formatter("%(levelname)s %(message)s"))

    assert _exported(handler_and_exporter, _record()).body == "INFO hello world"


def test_matches_the_otel_sdk_handler_where_it_still_exists(
    handler_and_exporter: tuple[OtelLoggingHandler, InMemoryLogRecordExporter],
) -> None:
    # opentelemetry-sdk < 1.46 still ships the LoggingHandler this one replaces: same output.
    sdk_logs = pytest.importorskip("opentelemetry.sdk._logs")
    if not hasattr(sdk_logs, "LoggingHandler"):
        pytest.skip("this opentelemetry-sdk has no LoggingHandler")
    provider = LoggerProvider()
    exporter = InMemoryLogRecordExporter()
    provider.add_log_record_processor(SimpleLogRecordProcessor(exporter))
    with pytest.warns(DeprecationWarning):
        upstream = sdk_logs.LoggingHandler(logger_provider=provider)
    try:
        raise KeyError("missing")
    except KeyError:
        records = [_record(), _record(level=logging.WARNING), _record(level=logging.ERROR, exc_info=sys.exc_info())]

    for record in records:
        upstream.emit(record)
        handler_and_exporter[0].emit(record)

    def comparable(log_record: Any) -> tuple[Any, ...]:
        return (
            log_record.body,
            log_record.severity_text,
            log_record.severity_number,
            log_record.timestamp,
            dict(log_record.attributes),
        )

    ours = [comparable(finished.log_record) for finished in handler_and_exporter[1].get_finished_logs()]
    theirs = [comparable(finished.log_record) for finished in exporter.get_finished_logs()]
    assert ours == theirs
