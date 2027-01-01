"""Shared credential masking, immutable exceptions and request transport evidence."""

from collections.abc import Iterable, Mapping
from dataclasses import asdict, fields, is_dataclass, replace
from datetime import datetime, timezone
import json
import re
import time
import traceback
from urllib.parse import parse_qsl, urlsplit, urlunsplit
from typing import Any, TypeVar, overload

from model_proxy.errors import ProxyError
from model_proxy.protocols.sse import Decoder
from model_proxy.types.errors import ErrorSource
from model_proxy.types.reports import ExceptionDiagnostic

_SECRET_NAME = re.compile(
    r"authorization|cookie|password|passwd|secret|token$|(?:api|access|private).?key|credential|signature", re.I,
)
_URL = re.compile(r"https?://[^\s\"'<>]+", re.I)
_METADATA_FIELDS = {"error", "code", "source", "component", "operation", "exception_type", "phase",
                    "request_id", "session_id", "turn_id", "scope_id", "status", "reason"}


_Key = TypeVar("_Key")


def secret_values(*sources: object) -> tuple[str, ...]:
    """Collect explicitly configured credentials, without exposing their containers."""
    secrets: set[str] = set()
    def visit(value: object) -> None:
        if is_dataclass(value) and not isinstance(value, type):
            visit({item.name: getattr(value, item.name) for item in fields(value)})
        elif isinstance(value, Mapping):
            for key, item in value.items():
                if _SECRET_NAME.search(str(key)) and isinstance(item, str) and item:
                    secrets.add(item)
                    if str(key).lower() == "authorization" and " " in item:
                        secrets.add(item.split(" ", 1)[1])
                else:
                    visit(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                visit(item)
        elif isinstance(value, str) and value.lower().startswith(("http://", "https://")):
            try:
                parsed = urlsplit(value)
                secrets.update(item for item in (parsed.username, parsed.password) if item)
                secrets.update(item for name, item in parse_qsl(parsed.query) if item and _SECRET_NAME.search(name))
            except ValueError:
                pass
    for source in sources:
        visit(source)
    return tuple(sorted(secrets, key=len, reverse=True))


@overload
def sanitize(value: str, secrets: Iterable[str] = ()) -> str: ...


@overload
def sanitize(value: Mapping[_Key, Any], secrets: Iterable[str] = ()) -> dict[_Key, Any]: ...


@overload
def sanitize(value: list[Any] | tuple[Any, ...], secrets: Iterable[str] = ()) -> list[Any]: ...


@overload
def sanitize(value: Any, secrets: Iterable[str] = ()) -> Any: ...


def sanitize(value: Any, secrets: Iterable[str] = ()) -> Any:
    """Redact known values and URL credentials, retaining diagnostic structure."""
    def clean_url(match: re.Match[str]) -> str:
        raw = match.group()
        try:
            parsed = urlsplit(raw)
            return urlunsplit(parsed._replace(netloc=parsed.netloc.rsplit("@", 1)[-1],
                                              query="[REDACTED]" if parsed.query else ""))
        except ValueError:
            return "[REDACTED URL]"
    if isinstance(value, str):
        for secret in secrets:
            for spelling in (secret, json.dumps(secret)[1:-1], repr(secret)[1:-1]):
                if spelling:
                    value = value.replace(spelling, "[REDACTED]")
        return _URL.sub(clean_url, value)
    if isinstance(value, Mapping):
        # Protocol codes, operation names and identities are facts, not exception text.
        # A short credential must never rewrite an error code or JSON field name.
        return {key: item if key in _METADATA_FIELDS and isinstance(item, str) else sanitize(item, secrets)
                for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [sanitize(item, secrets) for item in value]
    return value


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def format_traceback(error: BaseException) -> str:
    """Preserve stack frames and exception chains without payload-derived notes."""
    captured = traceback.TracebackException.from_exception(error)
    pending = [captured]
    while pending:
        current = pending.pop()
        current.__notes__ = None
        pending.extend(current.exceptions or ())
        if current.__cause__ is not None:
            pending.append(current.__cause__)
        if current.__context__ is not None:
            pending.append(current.__context__)
    return "".join(captured.format())


def secrets_from(headers=(), query=()) -> set[str]:
    secrets = set()
    for name, value in (*headers, *query):
        name = name.lower().replace("-", "_")
        if value and (name in {"authorization", "cookie", "set_cookie", "key", "apikey"}
                      or any(part in name for part in ("token", "api_key", "credential", "password",
                                                      "secret", "signature"))):
            secrets.add(value)
            if name == "authorization" and " " in value:
                secrets.add(value.split(" ", 1)[1])
    return secrets


def redact(value: str, secrets: set[str]) -> str:
    for secret in sorted(secrets, key=len, reverse=True):
        if secret:
            value = value.replace(secret, "[REDACTED]")
    value = re.sub(r"(?i)(bearer\s+)[^\s\"']+", r"\1[REDACTED]", value)
    value = re.sub(r"(?i)([?&](?:[^=&\s]*(?:key|token|secret|password|signature|credential)[^=&\s]*)=)[^&\s\"']+",
                   r"\1[REDACTED]", value)
    value = re.sub(r"(https?://)[^/\s:@]+:[^/\s@]+@", r"\1[REDACTED]@", value)
    return value


def emit(record, event: str, **facts) -> None:
    if record.captures.audit_event is not None:
        record.captures.audit_event({"event": event, "request_id": record.report.request_id, **facts})


def begin_attempt(record) -> None:
    record.captures.diagnostic["progress_written"] = 0
    record.captures.diagnostic["attempt_started"] = time.monotonic()
    record.captures.diagnostic["attempt_received_bytes"] = 0
    record.captures.diagnostic["attempt_first_byte_at"] = None
    record.captures.diagnostic["last_event_type"] = None
    record.captures.diagnostic["stop_reason"] = None
    for key in ("headers_received_at", "upstream_content_type", "upstream_content_length"):
        record.captures.diagnostic[key] = None


def observe_bytes(record, chunk: bytes) -> None:
    if not chunk:
        return
    stamp = now()
    record.captures.diagnostic.setdefault("first_byte_at", stamp)
    record.captures.diagnostic["last_byte_at"] = stamp
    if record.captures.diagnostic.get("attempt_first_byte_at") is None:
        record.captures.diagnostic["attempt_first_byte_at"] = stamp
    record.captures.diagnostic["received_bytes"] = record.captures.diagnostic.get("received_bytes", 0) + len(chunk)
    previous = record.captures.diagnostic.get("attempt_received_bytes", 0)
    record.captures.diagnostic["attempt_received_bytes"] = previous + len(chunk)
    clock = time.monotonic()
    if clock - record.captures.diagnostic.get("progress_written", 0) >= 5:
        record.captures.diagnostic["progress_written"] = clock
        emit(record, "response_progress", **snapshot(record))


def observe_frame(record, frame: bytes) -> None:
    # Observe event names only; never copy generated text, tool inputs or PDFs into the audit.
    try:
        for event in Decoder().feed(frame, final=True):
            kind = event.event
            if event.data == "[DONE]":
                kind = "[DONE]"
            elif event.data:
                try:
                    payload = json.loads(event.data)
                except ValueError:
                    payload = None
                if isinstance(payload, dict):
                    kind = payload.get("type") or kind or "data"
            if isinstance(kind, str) and kind:
                record.captures.diagnostic["last_event_type"] = redact(kind, record.captures.diagnostic_secrets)[:128]
                record.captures.diagnostic["last_event_at"] = now()
    except (ValueError, UnicodeError):
        record.captures.diagnostic["last_event_type"] = "invalid_frame"


def snapshot(record) -> dict:
    facts = {key: value for key, value in record.captures.diagnostic.items()
             if key not in {"attempt_started", "progress_written"}}
    started = record.captures.diagnostic.get("attempt_started")
    facts.update(
        request_id=record.report.request_id, attempt=record.report.upstream_attempts,
        upstream_status=record.report.upstream_status, upstream_request_id=record.report.upstream_request_id,
        response_started=record.response_started, upstream_complete=record.report.upstream_complete,
        attempt_elapsed_ms=round((time.monotonic() - started) * 1000) if started is not None else None,
    )
    return facts


def decorate(error: ProxyError, record, phase: str, exc: Exception | None = None) -> ProxyError:
    diagnostic = error.diagnostics
    if diagnostic is None and isinstance(exc, ProxyError):
        diagnostic = exc.diagnostics
    if diagnostic is None and exc is not None:
        diagnostic = ExceptionDiagnostic(
            "model_proxy", phase, type(exc).__name__,
            sanitize(str(exc), record.captures.diagnostic_secrets),
            sanitize(format_traceback(exc), record.captures.diagnostic_secrets))
    detail = {**(error.request_diagnostics or {}), **snapshot(record), "phase": phase}
    message = error.message
    if diagnostic is not None and exc is not None:
        if error.source == ErrorSource.MODEL_PROXY and "[proxy_request_id=" not in message:
            message += f" {diagnostic.exception_type}: {diagnostic.exception_message}"
            message += f" [proxy_request_id={record.report.request_id}]"
    decorated = replace(error, message=message, diagnostics=diagnostic, request_diagnostics=detail)
    emit(record, "request_error", error={"code": error.code.value, "message": message,
                                        **(asdict(diagnostic) if diagnostic else {}), **detail})
    return decorated
