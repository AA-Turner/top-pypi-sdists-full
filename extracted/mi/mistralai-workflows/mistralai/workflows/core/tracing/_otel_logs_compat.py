"""Version-independent access to the OpenTelemetry logs modules.

``opentelemetry-api``/``-sdk``/``-exporter-otlp-proto-http`` 1.46 made the logs modules public
(``opentelemetry.logs``, ``opentelemetry.sdk.logs``, ``...proto.http.log_exporter``). Importing the
old private paths (``opentelemetry._logs``, ``opentelemetry.sdk._logs``, ``..._log_exporter``) still
works there, but emits a ``DeprecationWarning`` and they will be removed. Releases before 1.46 only
have the private paths. Both paths export the very same objects, so this module loads the public
module when it exists and falls back to the private one otherwise. Every SDK import of the logs API
goes through here.

Type checking always sees the private paths: they exist in every supported release and carry the
same types.
"""

from __future__ import annotations

import importlib
from types import ModuleType
from typing import TYPE_CHECKING

__all__ = [
    "DEFAULT_LOGS_EXPORT_PATH",
    "ApiLoggerProvider",
    "BatchLogRecordProcessor",
    "LoggerProvider",
    "LogRecord",
    "LogRecordExporter",
    "LogRecordExportResult",
    "NoOpLogger",
    "OTLPLogExporter",
    "ReadableLogRecord",
    "SeverityNumber",
    "get_logger",
    "get_logger_provider",
    "set_logger_provider",
]

if TYPE_CHECKING:
    from opentelemetry._logs import LoggerProvider as ApiLoggerProvider
    from opentelemetry._logs import (
        LogRecord,
        NoOpLogger,
        SeverityNumber,
        get_logger,
        get_logger_provider,
        set_logger_provider,
    )
    from opentelemetry.exporter.otlp.proto.http._log_exporter import DEFAULT_LOGS_EXPORT_PATH, OTLPLogExporter
    from opentelemetry.sdk._logs import LoggerProvider, ReadableLogRecord
    from opentelemetry.sdk._logs.export import BatchLogRecordProcessor, LogRecordExporter, LogRecordExportResult
else:

    def _import_first(public: str, private: str) -> ModuleType:
        try:
            return importlib.import_module(public)
        except ImportError:
            return importlib.import_module(private)

    _api = _import_first("opentelemetry.logs", "opentelemetry._logs")
    _sdk = _import_first("opentelemetry.sdk.logs", "opentelemetry.sdk._logs")
    _sdk_export = _import_first("opentelemetry.sdk.logs.export", "opentelemetry.sdk._logs.export")
    _otlp_http = _import_first(
        "opentelemetry.exporter.otlp.proto.http.log_exporter",
        "opentelemetry.exporter.otlp.proto.http._log_exporter",
    )

    ApiLoggerProvider = _api.LoggerProvider
    LogRecord = _api.LogRecord
    NoOpLogger = _api.NoOpLogger
    SeverityNumber = _api.SeverityNumber
    get_logger = _api.get_logger
    get_logger_provider = _api.get_logger_provider
    set_logger_provider = _api.set_logger_provider

    LoggerProvider = _sdk.LoggerProvider
    ReadableLogRecord = _sdk.ReadableLogRecord

    BatchLogRecordProcessor = _sdk_export.BatchLogRecordProcessor
    LogRecordExporter = _sdk_export.LogRecordExporter
    LogRecordExportResult = _sdk_export.LogRecordExportResult

    DEFAULT_LOGS_EXPORT_PATH = _otlp_http.DEFAULT_LOGS_EXPORT_PATH
    OTLPLogExporter = _otlp_http.OTLPLogExporter
