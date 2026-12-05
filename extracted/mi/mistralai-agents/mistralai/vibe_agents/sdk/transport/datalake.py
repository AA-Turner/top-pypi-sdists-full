"""Datalake events for SDK telemetry.

An event goes to the OTLP exporter at ``DATALAKE_OTEL_EXPORTER_OTLP_ENDPOINT`` when it is set and its exporter
is installed. Otherwise it is a Structlog line with ``track=True``, which the host log pipeline ships to the
datalake. ``DATALAKE_CONSOLE_TEE`` also writes the OTLP events as Structlog lines, without ``track``.
"""

import asyncio
import ipaddress
import json
import logging
import os
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlparse

from mistralai.vibe_agents._internal.replay_safe_logging import get_contextvars, get_logger

_logger = get_logger("vibe_sdk.telemetry.datalake")
_OTEL_LOGGER_NAME = "mistralai.vibe_agents.telemetry.otel"
_ERROR_EVENT = "telemetry.emit_failed"
_AUTO_CONTEXT_PROPERTY_KEYS = ("session_id", "conversation_id")
_TRUE_STRINGS = {"1", "true", "yes", "on"}

_configured = False
_otel_logger: logging.Logger | None = None
_console_tee = False


def is_otel_enabled() -> bool:
    """Whether events go to the OTLP exporter. Reads the ``DATALAKE_*`` settings on the first call."""
    global _configured, _otel_logger, _console_tee

    if _configured:
        return _otel_logger is not None

    protocol = os.getenv("DATALAKE_OTEL_EXPORTER_OTLP_PROTOCOL", "grpc").lower()
    if protocol not in {"grpc", "http"}:
        raise ValueError(f"Invalid OTLP protocol: {protocol}")
    endpoint = os.getenv("DATALAKE_OTEL_EXPORTER_OTLP_ENDPOINT", "")
    log_level = os.getenv("DATALAKE_OTEL_LOG_LEVEL", "INFO")
    console_tee = os.getenv("DATALAKE_CONSOLE_TEE", "").strip().lower() in _TRUE_STRINGS

    otel_logger = None
    if endpoint:
        try:
            from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler  # noqa: PLC0415
            from opentelemetry.sdk._logs.export import BatchLogRecordProcessor  # noqa: PLC0415
            from opentelemetry.sdk.resources import Resource  # noqa: PLC0415

            if protocol == "grpc":
                # `mistralai-agents` does not install the gRPC exporter: without it, the events are log lines.
                from opentelemetry.exporter.otlp.proto.grpc._log_exporter import (  # noqa: PLC0415
                    OTLPLogExporter as GrpcLogExporter,
                )

                target = endpoint.strip()
                host = (urlparse(target if "://" in target else f"//{target}").hostname or "").rstrip(".").lower()
                try:
                    loopback = host == "localhost" or ipaddress.ip_address(host).is_loopback
                except ValueError:
                    loopback = False
                exporter: Any = GrpcLogExporter(endpoint=endpoint, insecure=loopback)
            else:
                from opentelemetry.exporter.otlp.proto.http._log_exporter import (  # noqa: PLC0415
                    OTLPLogExporter as HttpLogExporter,
                )

                http_endpoint = endpoint if endpoint.startswith(("http://", "https://")) else "https://" + endpoint
                exporter = HttpLogExporter(endpoint=http_endpoint.rstrip("/") + "/v1/logs")
        except ImportError:
            pass
        else:
            provider = LoggerProvider(resource=Resource.create())
            try:
                provider.add_log_record_processor(BatchLogRecordProcessor(exporter))
                handler = LoggingHandler(logger_provider=provider)
            except Exception:
                provider.shutdown()
                raise
            otel_logger = logging.getLogger(_OTEL_LOGGER_NAME)
            otel_logger.addHandler(handler)
            otel_logger.setLevel(log_level)
            otel_logger.propagate = False

    _otel_logger = otel_logger
    _console_tee = console_tee
    _configured = True
    return _otel_logger is not None


def track(
    event: str,
    *,
    properties: dict[str, str | int],
    correlation_id: str | None,
    customer_uuid: str | None,
    workspace_uuid: str | None,
    user_uuid: str | None,
) -> None:
    """Send one datalake event from synchronous code, such as Workflow code. Never raises, as ``atrack``."""
    try:
        line = _export(
            event,
            properties=properties,
            correlation_id=correlation_id,
            customer_uuid=customer_uuid,
            workspace_uuid=workspace_uuid,
            user_uuid=user_uuid,
        )
        if line is not None:
            _logger.info(event, **line)
    except Exception:
        _logger.warning(_ERROR_EVENT, telemetry_event=event, exc_info=True)


async def atrack(
    event: str,
    *,
    properties: dict[str, str | int],
    correlation_id: str | None,
    customer_uuid: str | None,
    workspace_uuid: str | None,
    user_uuid: str | None,
) -> None:
    """Send one datalake event. Never raises: a failure is logged as ``telemetry.emit_failed``."""
    try:
        line = _export(
            event,
            properties=properties,
            correlation_id=correlation_id,
            customer_uuid=customer_uuid,
            workspace_uuid=workspace_uuid,
            user_uuid=user_uuid,
        )
        if line is None:
            return
        pending_log = _logger.ainfo(event, **line)
        try:
            await asyncio.shield(pending_log)
        except NotImplementedError:
            _logger.info(event, **line)
    except Exception:
        _logger.warning(_ERROR_EVENT, telemetry_event=event, exc_info=True)


def _export(
    event: str,
    *,
    properties: dict[str, str | int],
    correlation_id: str | None,
    customer_uuid: str | None,
    workspace_uuid: str | None,
    user_uuid: str | None,
) -> dict[str, Any] | None:
    """Export the event over OTLP when configured. Return the fields of its log line, or None when it has none."""
    context = get_contextvars()
    event_properties: dict[str, Any] = {
        **{key: context[key] for key in _AUTO_CONTEXT_PROPERTY_KEYS if context.get(key) is not None},
        **properties,
    }
    extra: dict[str, Any] = {"properties": event_properties}
    if customer_uuid is not None:
        event_properties["customer_id"] = customer_uuid
        extra["customer_uuid"] = customer_uuid
    if correlation_id is not None:
        extra["correlation_id"] = correlation_id
    if workspace_uuid is not None:
        extra["workspace_uuid"] = workspace_uuid
    if user_uuid is not None:
        extra["user_uuid"] = user_uuid

    is_otel_enabled()
    otel_logger = _otel_logger
    if otel_logger is None:
        return {"track": True, **extra}
    otel_logger.info(
        event,
        extra={
            key: json.dumps(value, separators=(",", ":"), sort_keys=True) if isinstance(value, Mapping) else value
            for key, value in extra.items()
        },
    )
    # The console tee repeats the event without `track`, so the datalake does not ingest it twice.
    return extra if _console_tee else None
