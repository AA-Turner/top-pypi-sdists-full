"""Write keys given as a string or as a callable that returns one.

A callable is called for every request the SDK sends (and every span export),
so a short-lived token, such as a Vercel Marketplace resource token from
``raindrop.vercel.integration_token``, can stand in for a long-lived key.
Resolved keys are never logged.
"""

from __future__ import annotations

import inspect
import random
import re
import types
from typing import Callable, Optional, Union

import requests

WriteKey = Union[str, Callable[[], str]]

# Error codes safe to log. Anything else is logged as "other": a code is
# caller-controlled text and could carry a credential.
_LOGGABLE_CODES = frozenset(
    {
        "ambiguous_resource",
        "bad_request",
        "forbidden",
        "internal_server_error",
        "invalid_resource",
        "invalid_response",
        "invalid_role",
        "not_found",
        "oidc_token_unavailable",
        "rate_limited",
        "reentrant_mint",
        "request_failed",
        "resource_oidc_not_enabled",
        "unauthorized",
    }
)

# The token68 alphabet (RFC 7235) plus a few separators real keys use; anything
# else (whitespace, CR/LF) would make requests echo the value in an error.
_KEY_RE = re.compile(r"[A-Za-z0-9\-._~+/=:]+")


class WriteKeyUnavailable(requests.exceptions.ConnectionError):
    """A callable write key raised, returned nothing, or returned an unusable value.

    A ``ConnectionError`` so the send is retried, then dropped, exactly like a
    network error.
    """


class ExportKeyUnavailable(requests.exceptions.RequestException):
    """A span export has no key. Not a ``ConnectionError``: the OTLP exporter
    would retry that at once and call the provider a second time."""


def safe_code(code: object) -> Optional[str]:
    """``code`` when it's a known error code, else None."""
    if isinstance(code, str) and code in _LOGGABLE_CODES:
        return code
    return None


def error_label(exc: BaseException) -> str:
    """The exception's class and code, never its message, which may carry secrets."""
    code = getattr(exc, "code", None)
    if code is None:
        return type(exc).__name__
    return f"{type(exc).__name__}: {safe_code(code) or 'other'}"


def has_write_key(write_key: object) -> bool:
    """Whether a key is configured. Any callable counts, even one that is falsy."""
    return callable(write_key) or bool(write_key)


def is_valid_key(key: object) -> bool:
    """A non-empty string that can go in a header without being echoed back."""
    return isinstance(key, str) and bool(_KEY_RE.fullmatch(key))


_UNSAMPLED_PARENT: object = None


def _provider_context() -> object:
    """A context in which a key provider's spans are neither instrumented nor sampled.

    Spans it started would be exported with this same key, calling the
    provider again: a forced flush would chase them forever. Instrumentation
    honors the suppression flag; a span the provider starts itself gets an
    unsampled parent, so the default parent-based sampler drops it.
    """
    global _UNSAMPLED_PARENT
    from opentelemetry import context as otel_context
    from opentelemetry import trace

    if _UNSAMPLED_PARENT is None:
        _UNSAMPLED_PARENT = trace.NonRecordingSpan(
            trace.SpanContext(
                trace_id=random.getrandbits(128) | 1,
                span_id=random.getrandbits(64) | 1,
                is_remote=False,
                trace_flags=trace.TraceFlags(trace.TraceFlags.DEFAULT),
            )
        )
    ctx = otel_context.set_value(otel_context._SUPPRESS_INSTRUMENTATION_KEY, True)
    return trace.set_span_in_context(_UNSAMPLED_PARENT, ctx)  # type: ignore[arg-type]


def provider_trace_id() -> Optional[int]:
    """The trace id of spans a key provider starts, once one has run."""
    parent = _UNSAMPLED_PARENT
    if parent is None:
        return None
    return parent.get_span_context().trace_id  # type: ignore[attr-defined]


def _call_suppressed(write_key: Callable[[], str]) -> str:
    try:
        from opentelemetry import context as otel_context

        ctx = _provider_context()
    except Exception:
        return write_key()
    token = otel_context.attach(ctx)  # type: ignore[arg-type]
    try:
        return write_key()
    finally:
        otel_context.detach(token)


def resolve_write_key(write_key: WriteKey) -> str:
    """The key to send now. A string is returned as is."""
    if not callable(write_key):
        return write_key
    try:
        key = _call_suppressed(write_key)
    except (KeyboardInterrupt, SystemExit):
        raise
    except BaseException as exc:
        # Includes asyncio.CancelledError: a provider awaiting a cancelled
        # task must not take the sender thread down with it.
        raise WriteKeyUnavailable(f"write key callable failed ({error_label(exc)})") from None
    if not isinstance(key, str) or not key:
        raise WriteKeyUnavailable("write key callable returned no key")
    if not is_valid_key(key):
        raise WriteKeyUnavailable("write key callable returned a value that isn't a valid key")
    return key


def callable_identity(write_key: Callable[[], str]) -> str:
    """A stable identity for a callable key.

    A bound method is a new object on every attribute access, so it's
    identified by its instance and function instead.
    """
    if inspect.ismethod(write_key):
        return f"method:{id(write_key.__self__)}:{id(write_key.__func__)}"
    owner = getattr(write_key, "__self__", None)
    builtin = isinstance(write_key, (types.BuiltinMethodType, types.MethodWrapperType))
    if builtin and owner is not None and not inspect.ismodule(owner):
        return f"builtin:{id(owner)}:{write_key.__name__}"
    return f"callable:{id(write_key)}"


class BearerAuth(requests.auth.AuthBase):
    """Sets ``Authorization`` from a callable write key on every request."""

    def __init__(self, write_key: Callable[[], str]) -> None:
        self._write_key = write_key

    def __call__(self, request: requests.PreparedRequest) -> requests.PreparedRequest:
        try:
            key = resolve_write_key(self._write_key)
        except WriteKeyUnavailable:
            raise ExportKeyUnavailable("no write key for this export") from None
        request.headers["Authorization"] = f"Bearer {key}"
        return request
