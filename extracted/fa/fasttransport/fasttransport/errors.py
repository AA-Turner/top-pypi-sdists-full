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
from datetime import timezone
from email.utils import parsedate_to_datetime
import asyncio, httpx2, json, math, time

__all__ = ['APIError', 'api_error_from_event', 'ContextWindowExceededError', 'model_error', 'retry_model_call', 'retry_model_stream']


def _to_text(v) -> str:
    if v is None: return ""
    if isinstance(v, str): return v
    try: return json.dumps(v, ensure_ascii=False)
    except Exception: return str(v)


def _req_id(headers) -> str:
    if headers is None: return ""
    for k in ("x-request-id", "request-id", "anthropic-request-id", "x-goog-request-id"):
        if v := headers.get(k): return str(v)
    return ""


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
        self.retryable = self._retryable() if retryable is None else bool(retryable)
        self.raw, self.response = raw, response
        super().__init__(self.__str__())

    def _retryable(self):
        status = self.status_code
        if isinstance(status, int) and (status >= 500 or status in (408, 409, 425, 429)): return True
        t,c,m = str(self.error_type).lower(), str(self.code).lower(), self.message.lower()
        hints = ("server_error", "internal", "overload", "rate_limit", "timeout", "unavailable", "temporar")
        if any(h in t or h in c for h in hints): return True
        return any(h in m for h in ("try again", "server error", "temporar", "timeout", "overloaded", "unavailable", "rate limit"))

    def retry_after(self, now=None):
        "Seconds to wait from the HTTP `Retry-After` header, or `None` if absent or invalid. Pass `now` as a Unix timestamp for HTTP dates."
        if self.response is None: return
        if not (value := self.response.headers.get('retry-after')): return
        try: seconds = float(value)
        except ValueError: pass
        else: return seconds if math.isfinite(seconds) and seconds >= 0 else None

        try: when = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError): return
        if when.tzinfo is None: when = when.replace(tzinfo=timezone.utc)
        return max(0, when.timestamp() - (time.time() if now is None else now))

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


class ContextWindowExceededError(APIError):
    "Raised when a provider rejects a request for exceeding its token limit."

_CTX_PHRASES = ('exceed context limit', 'maximum context length', 'maximum context limit', "longer than the model's context length",
    'input tokens exceed the configured limit', 'exceeds the maximum number of tokens allowed',
    'prompt is too long', 'exceeds the context window', 'max_tokens_exceeded')

def model_error(exc:APIError) -> APIError:
    "Return a `ContextWindowExceededError` for a model context limit, otherwise the original error."
    msg = exc.message.lower()
    if 'string_above_max_length' in msg or "invalid 'user'" in msg: return exc
    if str(exc.code).lower() in ('context_length_exceeded', 'max_tokens_exceeded') or any(s in msg for s in _CTX_PHRASES):
        return ContextWindowExceededError(exc.message, provider=exc.provider, model=exc.model,
            endpoint=exc.endpoint, status_code=exc.status_code, error_type=exc.error_type,
            code=exc.code, request_id=exc.request_id, retryable=exc.retryable, raw=exc.raw, response=exc.response)
    return exc


def _attempts(retries):
    if retries < 0: raise ValueError(f"`retries` must be >= 0, got {retries}")
    return range(retries+1)


async def _raise_if_done(e, n, retries, retry_delay, yielded=False):
    if yielded or not e.retryable or n == retries: raise model_error(e)
    delay = e.retry_after()
    if delay is None: delay = retry_delay*2**n
    if delay > 300: raise model_error(e)
    await asyncio.sleep(delay)


async def retry_model_call(
    f, # Zero-argument async callable to execute
    retries:int=2, # Maximum retry attempts after the initial call
    retry_delay:float=0.5, # Initial backoff delay in seconds, doubled per retry
):
    "Retry transient `APIError`s after `Retry-After` or exponential backoff. Re-raise instead of waiting longer than 300 seconds."
    for n in _attempts(retries):
        try: return await f()
        except APIError as e: await _raise_if_done(e, n, retries, retry_delay)


async def retry_model_stream(mk_gen, retries=2, retry_delay=0.5):
    "Use `retry_model_call` delays until the first item. Later failures propagate without replaying earlier output."
    for n in _attempts(retries):
        yielded = False
        try:
            async for o in mk_gen():
                yielded = True
                yield o
            return
        except APIError as e: await _raise_if_done(e, n, retries, retry_delay, yielded=yielded)


def api_error_from_event(
    event,           # Parsed SSE error event dict (or arbitrary fallback value)
    *,
    provider:str="", # Provider name
    model:str="",    # Model identifier
    endpoint:str="", # Endpoint path
) -> APIError:       # Normalized `APIError` with inferred `retryable`
    "Build an `APIError` from a provider SSE error event payload."
    err = event if isinstance(event, dict) else {"message": _to_text(event)}
    if isinstance(err.get("error"), dict): err = err["error"]
    message = str(err.get("message") or err.get("detail") or _to_text(err))
    typ = str(err.get("type") or err.get("status") or "")
    code = err.get("code")
    if typ and (code is None or isinstance(code, int)): code = typ
    return APIError(message, provider=provider, model=model, endpoint=endpoint, error_type=typ, code=code, raw=event)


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
