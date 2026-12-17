"""Versioned, data-only remote exception transport shared by all call modes."""

from __future__ import annotations

import importlib
import json
import sys
import traceback
import urllib.error
from collections.abc import Callable
from types import TracebackType
from typing import Any


def _user_stack(tb: TracebackType | None) -> traceback.StackSummary:
    # Start at the outermost bridge's callee, so Python callers above the
    # dispatch boundary cannot leak into user diagnostics or make async runner
    # frames look like user code. Stop at the first bridge to preserve user
    # frames if a handler itself invokes another bridge.
    dispatch_tb = tb
    while dispatch_tb is not None:
        frame = dispatch_tb.tb_frame
        if frame.f_globals.get("__name__") == "chalk_remote_call.servicer" and frame.f_code.co_name in {
            "process_batches",
            "process_batches_coalesced",
            "process_batches_coalesced_combined",
        }:
            tb = dispatch_tb.tb_next
            break
        dispatch_tb = dispatch_tb.tb_next

    frames = []
    entered_user_code = False
    while tb is not None:
        frame = tb.tb_frame
        module = str(frame.f_globals.get("__name__", ""))
        runner_frame = not entered_user_code and module in {
            "asyncio.base_events",
            "asyncio.runners",
            "concurrent.futures._base",
            "concurrent.futures.thread",
        }
        if not (
            runner_frame
            or module == "chalk_remote_call.servicer"
            or module == "chalk_remote_call.errors"
            or module.startswith("chalkcompute.")
            or frame.f_globals.get("__chalk_generated_handler__") is True
        ):
            entered_user_code = True
            filename, lineno = frame.f_code.co_filename, tb.tb_lineno
            source_map = frame.f_globals.get("__chalk_source_map__", {})
            mapped = source_map.get(lineno) if isinstance(source_map, dict) else None
            if isinstance(mapped, tuple) and len(mapped) == 3:
                filename, lineno, source = mapped
            else:
                source = None
            frames.append(traceback.FrameSummary(filename, lineno, frame.f_code.co_name, line=source))
        tb = tb.tb_next
    return traceback.StackSummary.from_list(frames)


def _filter_traceback(summary: traceback.TracebackException, error: BaseException) -> None:
    summary.stack = _user_stack(error.__traceback__)
    if summary.__cause__ is not None and error.__cause__ is not None:
        _filter_traceback(summary.__cause__, error.__cause__)
    if summary.__context__ is not None and error.__context__ is not None:
        _filter_traceback(summary.__context__, error.__context__)
    children = getattr(error, "exceptions", ())
    for child_summary, child in zip(getattr(summary, "exceptions", None) or (), children, strict=False):
        _filter_traceback(child_summary, child)


# HTTP client exceptions whose HTTP status the worker reports: (module, class, status reader).
# Each class is looked up in `sys.modules`, never imported: an exception of its type exists only
# if the handler already loaded its library, so the worker depends on none of them.
_HTTP_STATUS_EXCEPTIONS: tuple[tuple[str, str, Callable[[Any], object]], ...] = (
    ("requests.exceptions", "HTTPError", lambda error: getattr(error.response, "status_code", None)),
    ("httpx", "HTTPStatusError", lambda error: error.response.status_code),
    ("aiohttp", "ClientResponseError", lambda error: error.status),
    ("openai", "APIStatusError", lambda error: error.status_code),
    ("anthropic", "APIStatusError", lambda error: error.status_code),
)


def _valid_status(value: object) -> int | None:
    return value if type(value) is int and 100 <= value <= 599 else None


def _exception_http_status_code(error: Exception) -> int | None:
    """The HTTP status of the response a supported HTTP client exception reports."""
    if isinstance(error, urllib.error.HTTPError):
        return _valid_status(error.code)
    for module, name, read_status in _HTTP_STATUS_EXCEPTIONS:
        # A failure here must not cost the error report it belongs to: module `__getattr__`,
        # `__instancecheck__` and the reader are all library code.
        try:
            exception_type = getattr(sys.modules.get(module), name, None)
            if isinstance(exception_type, type) and isinstance(error, exception_type):
                return _valid_status(read_status(error))
        except Exception:
            return None
    return None


def exception_fields(error: BaseException) -> dict[str, object]:
    """The envelope's exception fields for an error; chains and groups are kept, locals are not."""
    summary = traceback.TracebackException.from_exception(error, capture_locals=False)
    internal = "".join(summary.format())
    _filter_traceback(summary, error)
    fields: dict[str, object] = {
        "kind": type(error).__name__[:256],
        "message": _safe_message(error),
        "stacktrace": "".join(summary.format()),
        "internal_stacktrace": internal,
    }
    status = _exception_http_status_code(error) if isinstance(error, Exception) else None
    if status is not None:
        fields["http_status_code"] = status
    return fields


def serialize_exception(error: BaseException) -> str:
    """Keep chains and groups, without pickling exceptions or their locals."""
    exception = exception_fields(error)
    payload: dict[str, object] = {
        "chalk_remote_error": 1,
        "exception": exception,
    }
    # Include a trace ID when serialization runs with an active trace context.
    try:
        trace = importlib.import_module("opentelemetry.trace")
        context = trace.get_current_span().get_span_context()
        if context.is_valid:
            payload["trace_id"] = format(context.trace_id, "032x")
    except ImportError:
        pass
    # gRPC status messages live in headers. Keep the complete diagnostic in
    # server logs, and bound the wire payload below common 8 KiB header limits.
    encoded = json.dumps(payload, ensure_ascii=True)
    while _status_header_size(encoded) > 6000:
        text_fields = {key: value for key, value in exception.items() if isinstance(value, str)}
        field = max(text_fields, key=lambda key: _status_header_size(json.dumps(text_fields[key], ensure_ascii=True)))
        text = text_fields[field]
        keep = len(text) // 4
        if keep < 20:
            break
        exception[field] = text[:keep] + "\n... remote traceback truncated ...\n" + text[-keep:]
        encoded = json.dumps(payload, ensure_ascii=True)
    return encoded


def _status_header_size(message: str) -> int:
    # Tonic percent-encodes these ASCII characters in grpc-message. The JSON
    # serializer already escapes controls and non-ASCII code points.
    return len(message) + 2 * sum(char in ' "#%<>`?{}' for char in message)


def _safe_message(error: BaseException) -> str:
    try:
        return str(error)
    except Exception:
        return "<exception message unavailable>"
