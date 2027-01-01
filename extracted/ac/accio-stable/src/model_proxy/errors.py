"""Safe internal classification and separately preserved upstream wire errors."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import json
import re
from urllib.parse import quote, quote_plus, unquote, unquote_plus

from starlette.responses import JSONResponse

from model_proxy.types.endpoint import ModelEndpoint
from model_proxy.types.reports import ExceptionDiagnostic
from model_proxy.types.errors import ErrorCode, ErrorSource, UpstreamErrorDetails


@dataclass
class ProxyError(Exception):
    code: ErrorCode
    message: str
    status: int | None = None
    upstream: UpstreamErrorDetails | None = field(default=None, repr=False, kw_only=True)
    source: ErrorSource = field(default=ErrorSource.MODEL_PROXY, kw_only=True)
    diagnostics: ExceptionDiagnostic | None = field(default=None, kw_only=True, repr=False)

    request_diagnostics: dict | None = field(default=None, repr=False, kw_only=True)

    def __post_init__(self) -> None:
        if self.status is None:
            self.status = self.code.status

    @property
    def http_status(self) -> int:
        """Expose the status normalized during construction."""
        assert self.status is not None
        return self.status

    def payload(self, endpoint: ModelEndpoint = ModelEndpoint.CHAT_COMPLETIONS) -> dict:
        error = _error_fields(self.upstream.body) if self.upstream is not None else {}
        error.setdefault("type", self.code.value)
        error.setdefault("message", self.message)
        error["source"] = self.source.value
        if self.diagnostics is not None:
            error["details"] = asdict(self.diagnostics)
        if self.request_diagnostics is not None:
            error["diagnostics"] = {**(asdict(self.diagnostics) if self.diagnostics else {}),
                                    **self.request_diagnostics}
            error["request_id"] = self.request_diagnostics["request_id"]
        if self.upstream is not None:
            try:
                error["upstream"] = _json_body(self.upstream.body)
            except ValueError:
                error["upstream"] = self.upstream.body.decode("utf-8")
        if endpoint == ModelEndpoint.MESSAGES:
            return {"type": "error", "error": error}
        return {"error": {"code": self.code.value, "param": None, **error}}

    def redacted(self, headers=(), *, query: bytes = b"") -> ProxyError:
        """Mask known wire credentials without putting raw details into reports."""
        if self.upstream is None:
            return self
        secrets = set()
        for name, value in headers:
            name = name.lower()
            if value and (name in {"authorization", "cookie", "api-key"}
                          or name.endswith(("-api-key", "-token"))):
                secrets.add(value)
                if name == "authorization" and " " in value:
                    token = value.split(" ", 1)[1].strip()
                    if token:
                        secrets.add(token)
        for parameter in query.decode("ascii").split("&"):
            key, _, value = parameter.partition("=")
            name = unquote_plus(key).lower().replace("-", "_")
            if value and (name in {"key", "apikey", "token", "secret", "password", "signature", "credential"}
                          or name.endswith(("_key", "_token", "_secret", "_signature"))):
                secrets.add(value)
                for decoded in {unquote(value), unquote_plus(value)}:
                    form = quote_plus(decoded)
                    # URLSearchParams leaves '*' unescaped and encodes '~'.
                    secrets.update((decoded, quote(decoded, safe=""), form,
                                    form.replace("%2A", "*").replace("~", "%7E")))
        body = _redact_body(self.upstream.body, secrets)
        if body == self.upstream.body:
            return self
        return replace(self, upstream=replace(self.upstream, body=body))

    def response(self, endpoint: ModelEndpoint = ModelEndpoint.CHAT_COMPLETIONS, *,
                 headers=(), query: bytes = b"") -> JSONResponse:
        error = self.redacted(headers, query=query)
        status = error.upstream.status if error.upstream is not None else error.http_status
        return JSONResponse(error.payload(endpoint), status_code=status)


def _json_body(raw: bytes):
    payload = json.loads(raw)
    json.dumps(payload, allow_nan=False)
    return payload


def _error_fields(raw: bytes) -> dict:
    text = raw.decode("utf-8")
    try:
        payload = _json_body(raw)
    except ValueError:
        return {"message": text}
    if not isinstance(payload, dict):
        return {"message": text}
    outer = {key: payload[key] for key in ("code", "type", "param") if key in payload}
    if outer.get("type") in ("error", "response.failed"):
        outer.pop("type")
    detail = payload.get("detail") or payload.get("response")
    for value in (payload.get("error"), detail.get("error") if isinstance(detail, dict) else None, detail, payload):
        if isinstance(value, dict) and value:
            result = {**outer, **value}
            if not isinstance(result.get("message"), str):
                result["message"] = text
            return result
        if isinstance(value, str) and value:
            return {"message": value}
    return {"message": text}


def _redact_body(raw: bytes, secrets: set[str]) -> bytes:
    if not secrets:
        return raw
    # Percent escape hex digits are case-insensitive even if the secret is not.
    pattern = re.compile("|".join(
        re.sub(r"%[0-9a-fA-F]{2}", lambda match: "(?i:" + match[0] + ")", re.escape(value))
        for value in sorted(secrets, key=len, reverse=True)
    ))
    def mask(text):
        return pattern.sub("[REDACTED]", text)
    def visit(value):
        if isinstance(value, str):
            return mask(value)
        if isinstance(value, dict):
            return {mask(key): visit(item) for key, item in value.items()}
        if isinstance(value, list):
            return [visit(item) for item in value]
        return value
    try:
        payload = _json_body(raw)
    except ValueError:
        return mask(raw.decode("utf-8")).encode("utf-8")
    redacted = visit(payload)
    return (raw if redacted == payload else
            json.dumps(redacted, ensure_ascii=False, allow_nan=False).encode("utf-8"))


ERROR_BODY_LIMIT = 64 * 1024
_UPSTREAM_CODES = {
    ErrorCode.MAX_STEPS_EXCEEDED.value: ErrorCode.MAX_STEPS_EXCEEDED,
    ErrorCode.CONFLICT.value: ErrorCode.CONFLICT,
    ErrorCode.CONTEXT_OVERFLOW.value: ErrorCode.CONTEXT_OVERFLOW,
    "context_length_exceeded": ErrorCode.CONTEXT_OVERFLOW,
    "prompt_too_long": ErrorCode.CONTEXT_OVERFLOW,
    ErrorCode.GENERATION_PREEMPTED.value: ErrorCode.GENERATION_PREEMPTED,
    ErrorCode.PARTIAL_ROLLOUT_STALENESS_EXCEEDED.value: ErrorCode.PARTIAL_ROLLOUT_STALENESS_EXCEEDED,
    ErrorCode.TRAJECTORY_VERSION_CHANGED.value: ErrorCode.TRAJECTORY_VERSION_CHANGED,
}
_UPSTREAM_STATUS = {
    400: ErrorCode.REQUEST_ERROR,
    413: ErrorCode.CONTEXT_OVERFLOW,
    503: ErrorCode.SERVICE_UNAVAILABLE,
    504: ErrorCode.BACKEND_TIMEOUT,
}


def _known_error(payload) -> ProxyError | None:
    """Inspect only supported envelopes, preferring known outer codes."""
    if not isinstance(payload, dict):
        return None
    detail = payload.get("detail")
    response = payload.get("response") if payload.get("type") == "response.failed" else None
    candidates = (payload, detail, detail.get("error") if isinstance(detail, dict) else None,
                  response, response.get("error") if isinstance(response, dict) else None,
                  payload.get("error"))
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        for key in ("code", "type", "error"):
            code = candidate.get(key)
            if isinstance(code, str) and code in _UPSTREAM_CODES:
                canonical = _UPSTREAM_CODES[code]
                return ProxyError(canonical, f"Upstream reported {canonical.value}.", source=ErrorSource.PROVIDER)
    return None


def upstream_error(status: int, payload=None) -> ProxyError:
    """Classify known codes without trusting upstream messages or arbitrary fields."""
    known = _known_error(payload)
    if known is not None:
        return known
    status = status if status >= 400 else 502
    code = _UPSTREAM_STATUS.get(status, ErrorCode.BACKEND_ERROR)
    return ProxyError(code, f"Upstream returned HTTP {status}.", status=status, source=ErrorSource.PROVIDER)


def error_from_bytes(status: int, raw: bytes | None) -> ProxyError:
    payload = None
    if raw and len(raw) <= ERROR_BODY_LIMIT:
        try:
            payload = _json_body(raw)
        except (ValueError, UnicodeError):
            pass
    error = upstream_error(status, payload)
    if raw is None or raw and len(raw) > ERROR_BODY_LIMIT:
        error.message = "Upstream error body exceeds the 64 KiB limit."
    elif raw:
        try:
            raw.decode("utf-8")
        except UnicodeError:
            error.message = "Upstream error body is not valid UTF-8."
        else:
            error.upstream = UpstreamErrorDetails(status if status >= 300 else 502, raw)
    return error


def stream_error_from_bytes(raw: bytes) -> ProxyError:
    error = error_from_bytes(502, raw)
    if error.code == ErrorCode.BACKEND_ERROR and error.upstream is not None:
        error.message = "Upstream stream reported an error."
    return error


def embedded_error(payload: dict, *, native: bool = False) -> ProxyError | None:
    if (_known_error(payload) is not None or payload.get("error") not in (None, "") or payload.get("type") == "error"
            or payload.get("status") == "failed"
            or (payload.get("success") is False and "code" in payload and "message" in payload
                and not any(key in payload for key in ("choices", "content", "output")))
            or (not native and "choices" not in payload and ("code" in payload or "detail" in payload))):
        return error_from_bytes(502, json.dumps(payload).encode())
    return None
