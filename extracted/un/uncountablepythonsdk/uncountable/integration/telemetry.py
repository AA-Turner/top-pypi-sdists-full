import dataclasses
import datetime as dt
import functools
import io
import json
import os
import sys
import threading
import time
import traceback
import types
import typing
from collections.abc import Callable, Generator, Mapping, Sequence
from contextlib import contextmanager
from enum import StrEnum
from typing import assert_never, cast, override

import psutil
from opentelemetry import _logs, trace  # ruff: ignore[import-private-name]  # IMPROVE: opentelemetry has no public logs API
from opentelemetry._logs import (  # ruff: ignore[import-private-name]  # IMPROVE: opentelemetry has no public logs API
    Logger as OTELLogger,
    LogRecord,
)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk._logs import (  # ruff: ignore[import-private-name]  # IMPROVE: opentelemetry SDK has no public logs API
    LoggerProvider,
    ReadableLogRecord,
)
from opentelemetry.sdk._logs.export import (  # ruff: ignore[import-private-name]  # IMPROVE: opentelemetry SDK has no public logs API
    BatchLogRecordProcessor,
    ConsoleLogRecordExporter,
)
from opentelemetry.sdk.resources import Attributes, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    SimpleSpanProcessor,
)
from opentelemetry.trace import Span, Tracer

from uncountable.core.environment import (
    get_log_level,
    get_otel_enabled,
    get_server_env,
    get_version,
)
from uncountable.types import base_t, job_definition_t

type OpenTelemetryAttributeValue = (
    str
    | bool
    | int
    | float
    | bytes
    | Sequence[OpenTelemetryAttributeValue]
    | Mapping[str, OpenTelemetryAttributeValue]
    | None
)

# Conditionally import resource module - not available on Windows
if sys.platform != "win32":
    import resource


def _cast_attributes(attributes: dict[str, base_t.JsonValue]) -> Attributes:
    return cast(Attributes, attributes)


def one_line_formatter(record: ReadableLogRecord) -> str:
    payload = json.loads(record.to_json())

    trace_id = record.log_record.trace_id
    span_id = record.log_record.span_id
    if trace_id:
        payload["dd.trace_id"] = trace.format_trace_id(trace_id)
    if span_id:
        payload["dd.span_id"] = str(span_id)
    return json.dumps(payload, separators=(",", ":")) + "\n"


@functools.cache
def get_otel_resource() -> Resource:
    attributes: dict[str, base_t.JsonValue] = {
        "service.name": os.environ.get("DD_SERVICE", "integration-server"),
        "sdk.version": get_version(),
    }
    unc_version = os.environ.get("UNC_VERSION")
    if unc_version is not None:
        attributes["service.version"] = unc_version
    unc_env = get_server_env()
    if unc_env is not None:
        attributes["deployment.environment"] = unc_env
    return Resource.create(attributes=_cast_attributes(attributes))


@functools.cache
def get_otel_tracer() -> Tracer:
    provider = TracerProvider(resource=get_otel_resource())
    if get_otel_enabled():
        provider.add_span_processor(SimpleSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    return provider.get_tracer("integration.telemetry")


def _get_stdout_stream() -> typing.TextIO | None:
    stream = sys.stdout
    if stream is not None and not stream.closed:
        return stream
    stream = sys.__stdout__
    if stream is not None and not stream.closed:
        return stream
    return None


class _SafeStdoutWriter(io.TextIOBase, typing.TextIO):
    def __init__(
        self,
        *,
        stream_provider: Callable[[], typing.TextIO | None] = _get_stdout_stream,
    ) -> None:
        self._stream_provider = stream_provider

    def _get_open_stream(self) -> typing.TextIO | None:
        stream = self._stream_provider()
        if stream is None or stream.closed:
            return None
        return stream

    @override
    def write(self, text: str) -> int:
        stream = self._get_open_stream()
        if stream is None:
            return 0
        return stream.write(text)

    @override
    def flush(self) -> None:
        stream = self._get_open_stream()
        if stream is None:
            return
        stream.flush()

    @override
    def writable(self) -> bool:
        return True


@functools.cache
def get_otel_logger() -> OTELLogger:
    provider = LoggerProvider(resource=get_otel_resource())
    provider.add_log_record_processor(
        BatchLogRecordProcessor(
            ConsoleLogRecordExporter(
                out=_SafeStdoutWriter(),
                formatter=one_line_formatter,
            )
        )
    )
    _logs.set_logger_provider(provider)
    return provider.get_logger("integration.telemetry")


class LogSeverity(StrEnum):
    DEBUG = "Debug"
    INFO = "Info"
    WARN = "Warn"
    ERROR = "Error"


def _get_severity_number(severity: LogSeverity) -> _logs.SeverityNumber:
    """Map LogSeverity to OpenTelemetry SeverityNumber for Datadog."""
    match severity:
        case LogSeverity.DEBUG:
            return _logs.SeverityNumber.DEBUG
        case LogSeverity.INFO:
            return _logs.SeverityNumber.INFO
        case LogSeverity.WARN:
            return _logs.SeverityNumber.WARN
        case LogSeverity.ERROR:
            return _logs.SeverityNumber.ERROR
        case _:
            assert_never(severity)


class Logger:
    base_span: Span
    _bound_attributes: dict[str, base_t.JsonValue]
    _scope_attributes_stack: list[dict[str, base_t.JsonValue]]
    _min_severity: LogSeverity

    def __init__(self, base_span: Span) -> None:
        self.base_span = base_span
        self._bound_attributes = {}
        self._scope_attributes_stack = []
        self._min_severity = LogSeverity[get_log_level()]

    @property
    def base_span_id(self) -> int:
        return self.base_span.get_span_context().span_id

    @property
    def trace_id(self) -> int | None:
        return self.base_span.get_span_context().trace_id

    def _current_span_with_fallback(self) -> Span:
        active_span = trace.get_current_span()
        if active_span.get_span_context().is_valid:
            return active_span
        return self.base_span

    def _patch_attributes(
        self,
        attributes: Attributes | None,
        *,
        message: str | None = None,
        severity: LogSeverity | None = None,
    ) -> Attributes:
        patched_attributes: dict[str, base_t.JsonValue] = {
            **self._bound_attributes,
        }
        for scope_attrs in self._scope_attributes_stack:
            patched_attributes.update(scope_attrs)
        if attributes is not None:
            patched_attributes.update(attributes)
        if message is not None:
            patched_attributes["message"] = message
        elif "body" in patched_attributes:
            patched_attributes["message"] = patched_attributes["body"]

        if severity is not None:
            patched_attributes["status"] = severity.lower()
        elif "severity_text" in patched_attributes and isinstance(
            patched_attributes["severity_text"], str
        ):
            patched_attributes["status"] = patched_attributes["severity_text"].lower()

        return _cast_attributes(patched_attributes)

    def _should_emit(self, severity: LogSeverity) -> bool:
        return (
            _get_severity_number(severity).value
            >= _get_severity_number(self._min_severity).value
        )

    def _emit_log(
        self, message: str, *, severity: LogSeverity, attributes: Attributes | None
    ) -> None:
        if not self._should_emit(severity):
            return

        otel_logger = get_otel_logger()

        log_record = LogRecord(
            body=message,
            severity_text=severity,
            timestamp=time.time_ns(),
            attributes=self._patch_attributes(
                message=message, severity=severity, attributes=attributes
            ),
            context=trace.set_span_in_context(self._current_span_with_fallback()),
            severity_number=_get_severity_number(severity),
        )
        otel_logger.emit(log_record)

    def set_span_attribute(self, key: str, value: OpenTelemetryAttributeValue) -> None:
        self._current_span_with_fallback().set_attribute(key, value)

    def bind(self, *, attributes: Attributes) -> None:
        # Bound attributes flow into log records and the X-UNC-METADATA request
        # header on outbound API calls. The header is capped at 2048 bytes; if
        # the serialized payload exceeds the cap, entries are dropped and the
        # payload is marked truncated. See client._serialize_request_metadata.
        self._bound_attributes.update(attributes)

    def log_debug(self, message: str, *, attributes: Attributes | None = None) -> None:
        self._emit_log(
            message=message, severity=LogSeverity.DEBUG, attributes=attributes
        )

    # Use log_info for user-facing job logs (e.g. example_* and custom executor output).
    # SDK-internal instrumentation should use log_debug instead, except job lifecycle
    # events (job submitted/started/completed, resource usage summary).
    def log_info(self, message: str, *, attributes: Attributes | None = None) -> None:
        self._emit_log(
            message=message, severity=LogSeverity.INFO, attributes=attributes
        )

    def log_warning(
        self, message: str, *, attributes: Attributes | None = None
    ) -> None:
        self._emit_log(
            message=message, severity=LogSeverity.WARN, attributes=attributes
        )

    def log_error(self, message: str, *, attributes: Attributes | None = None) -> None:
        self._emit_log(
            message=message, severity=LogSeverity.ERROR, attributes=attributes
        )

    def log_exception(
        self,
        exception: BaseException,
        *,
        message: str | None = None,
        attributes: Attributes | None = None,
        severity: LogSeverity = LogSeverity.ERROR,
    ) -> None:
        traceback_str = "".join(traceback.format_exception(exception))
        patched_attributes = self._patch_attributes(
            message=message, severity=severity, attributes=attributes
        )
        self._current_span_with_fallback().record_exception(
            exception=exception, attributes=patched_attributes
        )
        log_message = f"{message}\nexception: {exception}{traceback_str}"
        self._emit_log(
            message=log_message, severity=severity, attributes=patched_attributes
        )

    @contextmanager
    def push_scope(
        self, scope_name: str, *, attributes: Attributes | None = None
    ) -> Generator[typing.Self, None, None]:
        scope_attrs: dict[str, base_t.JsonValue] = (
            dict(attributes) if attributes is not None else {}
        )
        self._scope_attributes_stack.append(scope_attrs)
        try:
            with get_otel_tracer().start_as_current_span(
                scope_name, attributes=self._patch_attributes(None)
            ):
                yield self
        finally:
            self._scope_attributes_stack.pop()

    def get_attributes(self) -> dict[str, base_t.JsonValue]:
        """Returns the current attributes (bound + active scopes) merged into a
        single dict. Inner scopes override outer scopes, which override bound
        attributes."""
        return dict(self._patch_attributes(None))


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _JobResourceStats:
    cpu_user_s: float
    cpu_system_s: float
    cpu_total_s: float
    wall_time_s: float
    current_rss_mb: float
    peak_rss_mb: float


class PerJobResourceTracker:
    def __init__(
        self,
        logger: "JobLogger",
        *,
        sample_interval: float = 0.5,
        log_interval: float = 30.0,
        bootup_delay: float = 3.0,
    ) -> None:
        self.logger = logger
        self.sample_interval = sample_interval
        self.log_interval = log_interval
        self.bootup_delay = bootup_delay
        self._process = psutil.Process(os.getpid())
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

        self.max_rss: int = 0
        self.start_cpu_times: psutil._ntp.pcputimes | None = None
        self.start_wall_time: float | None = None

    def _current_stats(self) -> _JobResourceStats:
        assert self.start_cpu_times is not None
        assert self.start_wall_time is not None
        current_cpu_times = self._process.cpu_times()
        cpu_user = current_cpu_times.user - self.start_cpu_times.user
        cpu_sys = current_cpu_times.system - self.start_cpu_times.system
        return _JobResourceStats(
            cpu_user_s=round(cpu_user, 3),
            cpu_system_s=round(cpu_sys, 3),
            cpu_total_s=round(cpu_user + cpu_sys, 3),
            wall_time_s=round(time.monotonic() - self.start_wall_time, 3),
            current_rss_mb=round(self._process.memory_info().rss / (1024 * 1024), 2),
            peak_rss_mb=round(self.max_rss / (1024 * 1024), 2),
        )

    def _stats_attributes(self) -> Attributes:
        return _cast_attributes(dataclasses.asdict(self._current_stats()))

    def start(self) -> None:
        self.start_cpu_times = self._process.cpu_times()
        self.start_wall_time = time.monotonic()

        def _monitor() -> None:
            now = time.monotonic()
            boot_at: float | None = now + self.bootup_delay
            next_periodic_at = now + self.log_interval
            try:
                while not self._stop_event.is_set():
                    self.max_rss = max(self.max_rss, self._process.memory_info().rss)
                    now = time.monotonic()
                    if boot_at is not None and now >= boot_at:
                        self.logger.log_debug(
                            "Job resource usage (bootup)",
                            attributes=self._stats_attributes(),
                        )
                        boot_at = None
                    if now >= next_periodic_at:
                        self.logger.log_debug(
                            "Job resource usage (periodic)",
                            attributes=self._stats_attributes(),
                        )
                        next_periodic_at = now + self.log_interval
                    self._stop_event.wait(self.sample_interval)
            except psutil.Error:
                self._stop_event.set()

        self._thread = threading.Thread(target=_monitor, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join()

    def __enter__(self) -> typing.Self:
        self.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: types.TracebackType | None,
    ) -> None:
        self.stop()
        if isinstance(exc_value, MemoryError):
            if sys.platform != "win32":
                limit, _ = resource.getrlimit(resource.RLIMIT_AS)
                self.logger.log_exception(
                    exc_value,
                    message=(
                        f"Job '{self.logger.job_definition.name}' (ID={self.logger.job_definition.id}) "
                        f"exceeded memory limit ({limit / (1024**3):.2f} GB)."
                    ),
                )
            return
        self.logger.log_info(
            "Job resource usage summary", attributes=self._stats_attributes()
        )


class JobLogger(Logger):
    def __init__(
        self,
        *,
        base_span: Span,
        profile_metadata: job_definition_t.ProfileMetadata,
        job_definition: job_definition_t.JobDefinition,
        queued_job_uuid: str,
        submitted_at: dt.datetime,
    ) -> None:
        self.profile_metadata = profile_metadata
        self.job_definition = job_definition
        self.queued_job_uuid = queued_job_uuid
        self.submitted_at = submitted_at
        super().__init__(base_span)

    @override
    def _patch_attributes(
        self,
        attributes: Attributes | None,
        *,
        message: str | None = None,
        severity: LogSeverity | None = None,
    ) -> Attributes:
        patched_attributes: dict[str, base_t.JsonValue] = {
            **super()._patch_attributes(
                attributes=attributes, message=message, severity=severity
            )
        }
        patched_attributes["profile.name"] = self.profile_metadata.name
        patched_attributes["profile.base_url"] = self.profile_metadata.base_url
        patched_attributes["job.name"] = self.job_definition.name
        patched_attributes["job.id"] = self.job_definition.id
        patched_attributes["job.definition_type"] = self.job_definition.type
        patched_attributes["job.queued_job_uuid"] = self.queued_job_uuid
        patched_attributes["job.submitted_at"] = self.submitted_at.isoformat()

        match self.job_definition:
            case job_definition_t.CronJobDefinition():
                patched_attributes["job.definition.cron_spec"] = (
                    self.job_definition.cron_spec
                )
            case job_definition_t.HttpJobDefinitionBase():
                pass
            case _:
                assert_never(self.job_definition)
        patched_attributes["job.definition.executor.type"] = (
            self.job_definition.executor.type
        )
        match self.job_definition.executor:
            case job_definition_t.JobExecutorScript():
                patched_attributes["job.definition.executor.import_path"] = (
                    self.job_definition.executor.import_path
                )
            case (
                job_definition_t.JobExecutorGenericUpload()
                | job_definition_t.JobExecutorGenericDataPipelineUpload()
            ):
                patched_attributes["job.definition.executor.data_source.type"] = (
                    self.job_definition.executor.data_source.type
                )
            case _:
                assert_never(self.job_definition.executor)
        return _cast_attributes(patched_attributes)

    def resource_tracking(self) -> PerJobResourceTracker:
        return PerJobResourceTracker(self)


@contextmanager
def push_scope_optional(
    logger: Logger | None, scope_name: str, *, attributes: Attributes | None = None
) -> Generator[None, None, None]:
    if logger is None:
        yield
    else:
        with logger.push_scope(scope_name, attributes=attributes):
            yield
