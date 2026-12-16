"""Structured API errors normalized from HTTP responses, transport failures, and SSE error events.

Importing `fasttransport.errors` (done automatically by `fasttransport.core`) patches three convenience methods onto `httpx2`:

- `httpx2.Response.error()`: parse OpenAI, Anthropic, Gemini, GitHub, and plain-text HTTP error bodies into `AttrDict(message, type, code, raw)`.
- `httpx2.HTTPStatusError.api_error(provider=, model=, endpoint=)`: convert an HTTP status exception into an `APIError` carrying `response` and `request_id`.
- `httpx2.RequestError.api_error(provider=, model=, endpoint=)`: convert a transport exception (timeout, network, protocol, proxy) into an `APIError`.

Use `api_error_from_event` to normalize mid-stream SSE error events into the same `APIError` type.

```{python}
err = api_error_from_event({"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}, provider="anthropic")
assert err.retryable and err.code == "overloaded_error"
```
"""
# - order: 2
# - title: Structured API errors

from fastcore.utils import AttrDict, patch
import httpx2, json

__all__ = ['APIError', 'api_error_from_event']


def _to_text(v) -> str:
    if v is None: return ""
    if isinstance(v, str): return v
    try: return json.dumps(v, ensure_ascii=False)
    except Exception: return str(v)


def _retryable(status_code, error_type, code, message) -> bool:
    if isinstance(status_code, int) and (status_code >= 500 or status_code in (408, 409, 425, 429)): return True
    t, c, m = str(error_type or "").lower(), str(code or "").lower(), (message or "").lower()
    hints = ("server_error", "internal", "overload", "rate_limit", "timeout", "unavailable", "temporar")
    if any(h in t for h in hints) or any(h in c for h in hints): return True
    return any(h in m for h in ("try again", "server error", "temporar", "timeout", "overloaded", "unavailable", "rate limit"))


def _req_id(headers) -> str:
    if headers is None: return ""
    for k in ("x-request-id", "request-id", "anthropic-request-id", "x-goog-request-id"):
        if v := headers.get(k): return str(v)
    return ""


def _parse_sse_error_event(event) -> AttrDict:
    raw = event
    e = event.get("error") if isinstance(event, dict) and isinstance(event.get("error"), dict) else (
        event if isinstance(event, dict) else {"message": _to_text(event)})
    msg = str(e.get("message") or e.get("detail") or _to_text(e))
    et = str(e.get("type") or e.get("status") or "")
    code = e.get("code")
    if (code is None or isinstance(code, int)) and isinstance(et, str) and et: code = et
    return AttrDict(message=msg, type=et, code=code, raw=raw)


class APIError(Exception):
    """Structured API error with optional provider, model, endpoint, status, code, and retryability.

    When `retryable` is omitted (`None`), it is inferred from `status_code` (`5xx`, `408`, `409`, `425`, `429`), `error_type`, `code`, and `message`.

    ```{python}
    err = APIError("Rate limit exceeded", status_code=429).with_context(provider="openai", model="gpt-4o")
    assert err.retryable and err.provider == "openai"
    ```
    """
    def __init__(
        self,
        message:str,           # Human-readable error message
        *,
        provider:str="",       # Provider name (e.g. `'openai'`, `'anthropic'`, `'gemini'`)
        model:str="",          # Model identifier if applicable
        endpoint:str="",       # HTTP endpoint (e.g. `'POST /v1/messages'`)
        status_code:int=None,  # HTTP status code when known
        error_type:str="",     # Provider error type or exception class name
        code=None,             # Semantic provider code or numeric error code
        request_id:str="",     # Provider request ID from response headers
        retryable:bool=None,   # Explicit retryability override (`None` infers automatically)
        raw=None,              # Original parsed response/event payload or exception
        response=None,         # Original `httpx2.Response` when built from an HTTP error
    ):
        self.message = message or "API request failed"
        self.provider, self.model, self.endpoint = provider or "", model or "", endpoint or ""
        self.status_code, self.error_type, self.code = status_code, error_type or "", code
        self.request_id = request_id or ""
        self.retryable = _retryable(status_code, self.error_type, self.code, self.message) if retryable is None else bool(retryable)
        self.raw, self.response = raw, response
        super().__init__(self.__str__())

    def with_context(
        self, *,
        provider:str="", # Fallback provider name if currently empty
        model:str="",    # Fallback model identifier if currently empty
        endpoint:str="", # Fallback endpoint string if currently empty
    ) -> "APIError":     # New `APIError` preserving existing fields and filling missing context
        "Return a copy of this error with any missing context fields populated."
        return APIError(self.message, provider=self.provider or provider, model=self.model or model,
            endpoint=self.endpoint or endpoint, status_code=self.status_code, error_type=self.error_type,
            code=self.code, request_id=self.request_id, retryable=self.retryable, raw=self.raw, response=self.response)

    def __str__(self):
        fields = ['message', 'provider', 'model', 'endpoint', 'status_code', 'error_type', 'code', 'request_id', 'retryable', 'raw']
        parts = [f"{f}={getattr(self, f)!r}" for f in fields if getattr(self, f) not in (None, "", False)]
        return f"APIError({', '.join(parts)})"

    __repr__ = __str__


def api_error_from_event(
    event,           # Parsed SSE error event dict (or arbitrary fallback value)
    *,
    provider:str="", # Provider name
    model:str="",    # Model identifier
    endpoint:str="", # Endpoint path
) -> APIError:       # Normalized `APIError` with inferred `retryable`
    "Build an `APIError` from a provider SSE error event payload."
    parsed = _parse_sse_error_event(event)
    return APIError(parsed.message, provider=provider, model=model, endpoint=endpoint,
        error_type=parsed.type, code=parsed.code, raw=parsed.raw)


@patch
def error(self:httpx2.Response) -> AttrDict:
    "Parse common HTTP API error shapes into `AttrDict(message, type, code, raw)`."
    try: raw = self.json()
    except Exception: raw = self.text
    msg, et, code, status = "", "", None, None
    if isinstance(raw, dict):
        err = raw.get("error")
        if isinstance(err, dict):
            msg = str(err.get("message") or raw.get("message") or raw.get("detail") or "")
            status = err.get("status", raw.get("status"))
            et = str(err.get("type") or status or raw.get("type") or "")
            code = err.get("code", raw.get("code"))
        elif err is not None:
            msg, status, et, code = _to_text(err), raw.get("status"), str(raw.get("type") or raw.get("status") or ""), raw.get("code")
        else:
            msg = str(raw.get("message") or raw.get("detail") or raw.get("error_description") or "")
            status, et, code = raw.get("status"), str(raw.get("type") or raw.get("status") or ""), raw.get("code")
        if not msg: msg = _to_text(raw)
    else: msg = _to_text(raw)
    if (code is None or isinstance(code, int)) and isinstance(status, str) and status: code = status
    if code in (None, "") and isinstance(et, str) and et: code = et
    return AttrDict(message=msg, type=et, code=code, raw=raw)


@patch
def api_error(self:httpx2.HTTPStatusError, *, provider:str="", model:str="", endpoint:str="") -> APIError:
    "Build an `APIError` from an `httpx2.HTTPStatusError`, preserving `.response` and request ID."
    resp = self.response
    err = resp.error()
    if not endpoint and resp.request is not None: endpoint = f"{resp.request.method.upper()} {resp.request.url.path}"
    return APIError(err.message, provider=provider, model=model, endpoint=endpoint, status_code=resp.status_code,
        error_type=err.type, code=err.code, request_id=_req_id(resp.headers), raw=err.raw, response=resp)


@patch
def api_error(self:httpx2.RequestError, *, provider:str="", model:str="", endpoint:str="") -> APIError:
    "Build an `APIError` from an `httpx2.RequestError` transport failure."
    req = getattr(self, '_request', None)
    if not endpoint and req is not None: endpoint = f"{req.method.upper()} {req.url.path}"
    et = type(self).__name__
    retry = isinstance(self, (httpx2.TimeoutException, httpx2.NetworkError, httpx2.ProtocolError, httpx2.ProxyError))
    return APIError(str(self) or et, provider=provider, model=model, endpoint=endpoint,
        error_type=et, code=et, retryable=retry, raw=self)
