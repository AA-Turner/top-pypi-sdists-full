"""Durable deployment run submission, discovery, and result retrieval.

Submission sends one POST and never repeats it once a connection opened. A lost or
failed reply may hide an accepted run, so callers inspect the run list before
deciding whether to submit new work. A connection that never opened sent nothing,
so the POST is tried again a few times inside the local budget. Waiting reads the
accepted run's status and result routes, retrying those reads inside one local budget.
"""

from __future__ import annotations

import math
import random
import sys
import time
import warnings
from collections.abc import Callable
from typing import Any

import httpx

# Bound by name for the reason `execution.py` gives: tests patch this module's
# `httpx` attribute, and an exception class reached through it would not be one.
from httpx import HTTPStatusError

from cmpnd_ingest.endpoints import Endpoints

from . import _http, configuration, provider_failures
from . import labels as trace_labels

_now = time.monotonic
_sleep = time.sleep

_TERMINAL = frozenset({"completed", "failed"})
_STATUSES = frozenset({"queued", "running", *_TERMINAL})

# The longest server wait the SDK asks for, and the room it leaves after that
# wait for the response to arrive before the local budget runs out.
_MAX_SERVER_WAIT = 5
_RESPONSE_ROOM = 2.0
# The POST's transport read timeout when the caller set no local budget. It only
# needs to outlast the server wait plus the response transfer.
_UNBOUNDED_POST_READ = 60.0
# One status or result read never takes longer than this, so a stalled read is
# retried rather than consuming the whole budget.
_READ_TIMEOUT = 30.0
_FIRST_POLL_DELAY = 0.5
# Attempts to open the POST's connection, and the first pause between them, which
# doubles. A connection that never opened sent nothing, so another attempt cannot
# submit a second run.
_CONNECT_ATTEMPTS = 3
_FIRST_CONNECT_DELAY = 0.5
_MAX_POLL_DELAY = 5.0
# A server poll hint is honored up to this many seconds.
_MAX_RETRY_AFTER = 60.0
# A read answered with one of these, or with any 5xx, is retried while waiting.
_RETRYABLE_READ_STATUSES = frozenset({408, 429})

# Request-body keys only serve may set. Serve refuses them at the top level, and
# the SDK refuses them as program input names so they never reach a program.
SERVE_OWNED_KEYS = frozenset(
    {
        "deployment_id",
        "deployment_run_id",
        "egress",
        "ingest",
        "checkpoint",
        "tool_access",
        "lms",
        "llm_api_key",
        "llm_api_host",
        "llm_model",
    }
)
# Selectors that travel beside `inputs` rather than inside them.
SELECTOR_KEYS = ("program_name", "lm")


def _jitter(delay: float) -> float:
    return random.uniform(delay, delay * 1.25)


def _set_run_id(error: BaseException, run_id: str | None) -> None:
    error._cmpnd_deployment_run_id = run_id  # pyright: ignore[reportAttributeAccessIssue]


def _list_command(deployment_id: str) -> str:
    return f"cmpnd deployments runs list --deployment {deployment_id}"


def _wait_command(run_id: str) -> str:
    return f"cmpnd deployments runs wait {run_id}"


class RunSubmissionUncertain(RuntimeError):
    """Serve may have accepted a run, but its POST reply was lost or was a server error.

    ``status_code`` is the HTTP status serve answered with, or ``None`` when no
    reply arrived. ``request_id`` is the id serve minted for a server fault, to
    quote to support, or ``None``. Nothing is retried automatically.
    """

    def __init__(
        self,
        deployment_id: str,
        *,
        status_code: int | None = None,
        run_id: str | None = None,
        request_id: str | None = None,
    ):
        answered = f" after serve answered {status_code}" if status_code is not None else ""
        quote = _http.quote_request_id(request_id)
        super().__init__(
            f"Submission outcome for deployment {deployment_id} is uncertain{answered}. "
            f"Inspect recent runs with `{_list_command(deployment_id)}` before submitting again."
            + (f" {quote}" if quote else "")
        )
        self.deployment_id = deployment_id
        self.status_code = status_code
        self.request_id = request_id
        _set_run_id(self, run_id)


class RunNotSubmitted(RunSubmissionUncertain):
    """No connection to serve opened, so the POST sent nothing and no run exists.

    ``endpoint`` is the address the SDK could not connect to, and the message gives
    the transport's reason, such as a refused connection. Submitting again is safe.

    A ``RunSubmissionUncertain`` so a caller that handles the uncertain outcome
    still catches it. Its recovery, inspecting the run list before submitting
    again, is unnecessary here but never wrong.
    """

    def __init__(self, deployment_id: str, endpoint: str, *, attempts: int, cause: BaseException):
        reason = str(cause) or type(cause).__name__
        RuntimeError.__init__(
            self,
            f"Deployment {deployment_id} was not submitted: no connection to {endpoint} opened "
            f"in {attempts} attempt(s) ({reason}). Nothing was sent, so submitting again is safe.",
        )
        self.deployment_id = deployment_id
        self.endpoint = endpoint
        self.status_code = None
        _set_run_id(self, None)


def _cancel_command(run_id: str) -> str:
    return f"cmpnd deployments runs cancel {run_id}"


class RunWaitTimeout(TimeoutError):
    """The local budget ran out; the accepted run continues.

    ``status`` and ``status_reason`` are the run's last header read, when one
    arrived: why the run is still open, such as a queued run waiting for a
    credential or a worker. ``trace_id`` is the run's root trace from that read,
    which streams while the run runs, or ``None`` when serve named none yet.
    """

    def __init__(
        self,
        run_id: str,
        *,
        status: str | None = None,
        status_reason: str | None = None,
        trace_id: str | None = None,
        cancel_requested_at: str | None = None,
    ):
        state = ""
        if status:
            state = f" ({status}: {status_reason})" if status_reason else f" ({status})"
        trace = f" Follow its trace with `cmpnd traces show {trace_id}`." if trace_id else ""
        message = f"Deployment run {run_id} has not settled{state}."
        if status in _TERMINAL:
            message = f"Deployment run {run_id} finished{state}, but the wait for its result timed out."
            hint = f"Resume with `{_wait_command(run_id)}`."
        elif cancel_requested_at:
            hint = f"Cancellation was requested at {cancel_requested_at}. Resume with `{_wait_command(run_id)}`."
        else:
            hint = f"Resume with `{_wait_command(run_id)}`, or request cancellation with `{_cancel_command(run_id)}`."
        super().__init__(f"{message}{trace} {hint}")
        self.cancel_requested_at = cancel_requested_at
        self.status = status
        self.status_reason = status_reason
        self.trace_id = trace_id
        # Where `Client.get_trace_id` reads a run's trace from any run result or error.
        self._cmpnd_deployment_trace_id = trace_id
        _set_run_id(self, run_id)


class RunResultLost(RuntimeError):
    """The run finished but Cmpnd lost the answer before it could save it."""

    error_code = "run_result_lost"

    def __init__(self, run_id: str):
        super().__init__(
            f"Cmpnd lost the result of deployment run {run_id}. Inspect it with `cmpnd deployments runs show {run_id}`."
        )
        _set_run_id(self, run_id)


class RunResultExpired(RuntimeError):
    """The run header remains available after its retained answer expires."""

    error_code = "run_result_expired"

    def __init__(self, run_id: str):
        super().__init__(
            f"Deployment run {run_id} has no retained result. Inspect it with `cmpnd deployments runs show {run_id}`."
        )
        _set_run_id(self, run_id)


# Both bases initialize through `Exception`, so the cooperative `super().__init__`
# chain in `HTTPStatusError` reaches every one of them.
class _RuntimeHTTPStatusError(HTTPStatusError, RuntimeError):  # pyright: ignore[reportUnsafeMultipleInheritance]
    """A refused submission that ``run_deployment()`` reports as a ``RuntimeError``.

    Serve's not-ready ``409`` and unprocessable ``422`` keep that type and message
    and carry the response like every other refusal.
    """


def _deadline(timeout: object) -> float | None:
    """Turn a local budget into a monotonic deadline, or ``None`` for no limit."""
    if timeout is None:
        return None
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise TypeError(f"timeout must be a positive number of seconds or None, got {timeout!r}")
    return _now() + timeout


def _remaining(deadline: float | None) -> float | None:
    return None if deadline is None else deadline - _now()


def server_wait(remaining: float | None) -> int:
    """The ``Prefer: wait=N`` to send with this much local budget left.

    Leaves room for the response to arrive before the budget runs out. Zero means
    no ``Prefer`` header.
    """
    if remaining is None:
        return _MAX_SERVER_WAIT
    return max(0, min(_MAX_SERVER_WAIT, math.floor(remaining - _RESPONSE_ROOM)))


def report_interrupt(deployment_id: str | None, run_id: str | None) -> None:
    """Tell an interrupted caller how to find the work it may have started."""
    if run_id is not None:
        message = f"Interrupted. Deployment run {run_id} continues. Resume with `{_wait_command(run_id)}`."
    elif deployment_id is not None:
        message = (
            f"Interrupted before serve confirmed the submission, so its outcome for deployment {deployment_id} "
            f"is uncertain. Inspect recent runs with `{_list_command(deployment_id)}` before submitting again."
        )
    else:
        return
    print(message, file=sys.stderr)


def _validate_str_map(name: str, value: object) -> dict[str, str]:
    """Trace metadata and tags are string maps end to end, so refuse anything else here."""
    if not isinstance(value, dict):
        raise TypeError(f"{name} must be a dict[str, str], got {type(value).__name__}")
    for key, val in value.items():
        if not isinstance(key, str) or not isinstance(val, str):
            raise TypeError(
                f"{name} must be a dict[str, str]; "
                f"key {key!r} -> {val!r} has a non-string {'key' if not isinstance(key, str) else 'value'}"
            )
    return value


def run_request_body(
    inputs: object,
    *,
    program_name: object = None,
    lm: object = None,
    metadata: object = None,
    tags: object = None,
    labels: object = None,
    hoist_selectors: bool = True,
) -> dict[str, Any]:
    """Build the one submission body: ``inputs`` with selectors and labels beside it.

    With ``hoist_selectors``, a ``program_name`` or ``lm`` among the inputs moves
    beside them, as serve normalizes a flat body. A serve-owned key raises
    ``TypeError`` rather than reaching the program. ``metadata`` and ``tags`` must
    be ``dict[str, str]``, and anything else raises ``TypeError``. ``labels`` are the
    run's trace labels. The run's traces carry all three as labels, so an entry of
    any of them whose key is reserved or invalid, or which breaks a label cap,
    raises ``ValueError`` naming the argument, as do more than
    :data:`cmpnd.labels.MAX_USER_KEYS` distinct keys across the three.
    """
    if not isinstance(inputs, dict):
        raise TypeError(f"inputs must be a dict, got {type(inputs).__name__}")
    program_inputs = dict(inputs)
    owned = sorted(key for key in program_inputs if key in SERVE_OWNED_KEYS)
    if owned:
        raise TypeError(f"{', '.join(owned)} is reserved for serve and cannot be a program input")
    selectors: dict[str, object] = {"program_name": program_name, "lm": lm}
    if hoist_selectors:
        for key in SELECTOR_KEYS:
            if key in program_inputs:
                if selectors[key] is not None:
                    raise TypeError(f"{key} was given twice")
                selectors[key] = program_inputs.pop(key)
    body: dict[str, Any] = {"inputs": program_inputs}
    if selectors["program_name"] is not None:
        if not isinstance(selectors["program_name"], str):
            raise TypeError(
                f"the entrypoint (program_name) must be a str, got {type(selectors['program_name']).__name__}"
            )
        body["program_name"] = selectors["program_name"]
    if selectors["lm"] is not None:
        if not isinstance(selectors["lm"], dict):
            raise TypeError(f"lm must be a dict, got {type(selectors['lm']).__name__}")
        body["lm"] = selectors["lm"]
    if metadata is not None:
        body["metadata"] = _validate_str_map("metadata", metadata)
    if tags is not None:
        body["tags"] = _validate_str_map("tags", tags)
    # The run's metadata, tags and labels reach its traces only as labels, folded
    # where the run executes. An entry that cannot be a label would vanish there,
    # so each is held to the label rules here, where the caller can still fix it.
    keys: set[str] = set()
    for argument, entries in (("metadata", metadata), ("tags", tags), ("labels", labels)):
        if entries is None:
            continue
        validated = trace_labels.validate(entries, argument=argument)
        keys.update(validated)
        if argument == "labels":
            body["labels"] = trace_labels.to_wire(validated)
    if (problem := trace_labels.user_key_count_problem(len(keys))) is not None:
        raise ValueError(f"metadata, tags and labels name {len(keys)} distinct keys together; {problem}")
    return body


def failure_summary(run: dict[str, Any]) -> str:
    """One line naming a failed run's stored error code, message and provider status."""
    run_id = run.get("deployment_run_id")
    result = run.get("result")
    result = result if isinstance(result, dict) else {}
    error = result.get("error")
    code = run.get("error_code")
    message = None
    if isinstance(error, dict):
        code = code or error.get("type")
        message = error.get("message")
    elif isinstance(error, str):
        message = error
    failure = result.get("failure")
    provider_status = failure.get("upstream_status") if isinstance(failure, dict) else None
    line = f"Deployment run {run_id} failed"
    detail = ": ".join(str(part) for part in (code, message) if part)
    if detail:
        line += f": {detail}"
    if isinstance(provider_status, int) and not isinstance(provider_status, bool):
        line += f" (provider status {provider_status})"
    if (cause := provider_failures.cause_message(result)) is not None:
        line += f". {cause}"
    return line


def _protocol_error(message: str, run_id: str | None) -> RuntimeError:
    error = RuntimeError(message + (f" Inspect it with `cmpnd deployments runs show {run_id}`." if run_id else ""))
    _set_run_id(error, run_id)
    return error


def _json(response: httpx.Response, what: str, run_id: str | None) -> object:
    try:
        return response.json()
    except ValueError as exc:
        raise _protocol_error(f"Deployment run {what} returned invalid JSON.", run_id) from exc


def _trace_id(header: dict[str, Any]) -> str | None:
    """The run's root trace ID, which serve names once a worker admits the run."""
    trace_id = header.get("trace_id")
    return trace_id if isinstance(trace_id, str) and trace_id else None


def _validate_run(body: object, *, submitted: bool) -> dict[str, Any]:
    run_id = _http._body_deployment_run_id(body)
    if not isinstance(body, dict) or run_id is None:
        raise _protocol_error("Deployment run response has an invalid run envelope.", run_id)
    if body.get("status") not in _STATUSES:
        raise _protocol_error("Deployment run response has an invalid status.", run_id)
    if submitted and ("result" not in body or not isinstance(body.get("status_url"), str)):
        raise _protocol_error("Deployment run response has an invalid run envelope.", run_id)
    return body


def _retry_after(response: httpx.Response) -> float:
    hint = response.headers.get("Retry-After")
    try:
        parsed = float(hint) if hint is not None else 0.0
    except ValueError:
        return 0.0
    return min(parsed, _MAX_RETRY_AFTER) if math.isfinite(parsed) and parsed > 0 else 0.0


class RunRefused(HTTPStatusError):
    """Serve refused a run request. ``error_code`` is the code it sent, such as
    ``unknown_tag``, ``values`` holds the values its message names, and
    ``remedy`` holds the steps that clear a versioning refusal."""

    def __init__(self, message: str, *, request: httpx.Request, response: httpx.Response) -> None:
        super().__init__(message, request=request, response=response)
        body = _http._json_object(response)
        code = body.get("error_code")
        self.error_code: str | None = code if isinstance(code, str) else None
        self.values: dict[str, Any] = _http.refusal_values(body)
        self.remedy: _http.Remedy | None = _http.Remedy.from_body(body)


def _refusal(response: httpx.Response, message: str, run_id: str | None) -> HTTPStatusError:
    detail = _http.server_detail(response)
    error = RunRefused(message + (f": {detail}" if detail else ""), request=response.request, response=response)
    _set_run_id(error, run_id)
    return error


def _runs_by_address(path: str | None) -> bool:
    """True for a program's run route, a tag's or a bare name's, whose refusals carry
    a versioning code and which a server that predates versions does not have."""
    return path is not None and path.startswith("/api/v1/programs/")


def _submission_refusal(response: httpx.Response, deployment_id: str, *, tagged: bool = False) -> HTTPStatusError:
    run_id = _http.response_deployment_run_id(response)
    status = response.status_code
    if tagged:
        # A run by tag. A serve that predates versions has no such route: it answers
        # 404 with no error code, or 405 where its GET subtree pattern matches.
        code = _http._json_object(response).get("error_code")
        if status == 405 or (status == 404 and not code):
            return HTTPStatusError(
                "This server does not support program versions yet. No run was submitted. "
                "Run a deployment by its d_ id, or upgrade the server.",
                request=response.request,
                response=response,
            )
        if status in {404, 409}:
            return _refusal(response, f"{deployment_id} was refused. No run was submitted", run_id)
    if status == 404:
        return _refusal(response, f"Deployment {deployment_id} was not found. No run was submitted", run_id)
    if status in {409, 422}:
        if status == 409:
            message = f"Deployment {deployment_id} is not ready"
        else:
            message = _http.server_detail(response) or "Execution failed"
        error = _RuntimeHTTPStatusError(message, request=response.request, response=response)
        _set_run_id(error, run_id)
        return error
    return _refusal(response, f"Deployment run submission failed with {status} for {response.request.url}", run_id)


def _raise_for_read(response: httpx.Response, run_id: str) -> None:
    if response.status_code == 410:
        if _http._json_object(response).get("error_code") == RunResultLost.error_code:
            raise RunResultLost(run_id)
        raise RunResultExpired(run_id)
    if response.status_code >= 400:
        raise _refusal(
            response,
            f"Reading deployment run {run_id} failed with {response.status_code} for {response.request.url}",
            run_id,
        )


class _RunClient:
    def __init__(self, endpoint: str | Endpoints, api_key: str):
        # The platform, or its address. Every run route is an API route.
        self.endpoints = (endpoint if isinstance(endpoint, Endpoints) else Endpoints(endpoint)).with_key(api_key)
        self.api_key = api_key
        self.client: httpx.Client | None = None
        self.retry_after = 0.0
        # The last run header a wait read, so a wait that runs out can say why
        # the run is still open.
        self.last_header: dict[str, Any] | None = None
        # Called with the run's trace ID on the first header that names it, and
        # again if a later header names another, so a caller can show the trace
        # while the run is still running.
        self.on_trace: Callable[[str], None] | None = None
        self._named_trace: str | None = None

    def __enter__(self) -> _RunClient:
        self.client = _http.new_client(headers={"X-API-Key": self.api_key})
        return self

    def __exit__(self, *_: object) -> None:
        assert self.client is not None
        self.client.close()

    def _url(self, method: str, path: str) -> str:
        """Where ``method path`` goes. The first call may ask the platform for its
        addresses, so callers resolve it before they measure what is left of a budget."""
        return self.endpoints.url(method, path)

    def _send(
        self,
        method: str,
        url: str,
        *,
        timeout: float,
        body: dict[str, Any] | None = None,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        assert self.client is not None
        return self.client.request(method, url, json=body, params=params, headers=headers, timeout=timeout)

    def get(
        self, path: str, deadline: float | None, *, run_id: str | None = None, params: dict[str, str] | None = None
    ) -> httpx.Response:
        """Send one read bounded by the deadline and record its poll hint."""
        url = self._url("GET", path)
        remaining = _remaining(deadline)
        if remaining is not None and remaining <= 0:
            if run_id is not None:
                raise self._timeout(run_id)
            raise TimeoutError("Deployment run read timed out before it was sent")
        response = self._send(
            "GET", url, timeout=_READ_TIMEOUT if remaining is None else min(remaining, _READ_TIMEOUT), params=params
        )
        self.retry_after = _retry_after(response)
        return response

    def submit(
        self,
        deployment_id: str,
        body: dict[str, Any],
        deadline: float | None,
        *,
        wait: bool,
        path: str | None = None,
    ) -> dict[str, Any]:
        """Send the one POST.

        ``path`` is the run route a program address resolved to
        (``cmpnd.versions.run_path``), and ``deployment_id`` then names the address
        in messages. Without it the POST goes to the deployment's own route.

        Never repeated once a connection opened: a repeat would be a second paid run. A
        connection that never opened sent nothing, so it is attempted again while the
        budget allows, and then raises ``RunNotSubmitted``.
        """
        url = self._url("POST", path or f"/api/v1/deployments/{deployment_id}/runs")
        attempt = 0
        while True:
            attempt += 1
            remaining = _remaining(deadline)
            if remaining is not None and remaining <= 0:
                raise TimeoutError(f"The local budget ran out before deployment {deployment_id} was submitted")
            prefer = server_wait(remaining) if wait else 0
            # The read timeout outlasts the server wait, so the transport never gives
            # up while serve is still holding an accepted run's reply.
            read_timeout = remaining if remaining is not None else prefer + _UNBOUNDED_POST_READ
            try:
                response = self._send(
                    "POST",
                    url,
                    timeout=read_timeout,
                    body=body,
                    headers={"Prefer": f"wait={prefer}"} if prefer > 0 else None,
                )
                break
            # httpx raises these two only while it opens a connection, before any byte
            # of the request is written. Every other transport error may follow a sent
            # request, so it leaves acceptance uncertain.
            except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
                pause = _jitter(_FIRST_CONNECT_DELAY * 2 ** (attempt - 1))
                left = _remaining(deadline)
                if attempt >= _CONNECT_ATTEMPTS or (left is not None and left <= pause):
                    raise RunNotSubmitted(
                        deployment_id,
                        self.endpoints.base_for("POST", path or f"/api/v1/deployments/{deployment_id}/runs"),
                        attempts=attempt,
                        cause=exc,
                    ) from exc
                _sleep(pause)
            except httpx.RequestError as exc:
                raise RunSubmissionUncertain(deployment_id) from exc
        if response.status_code >= 500:
            raise RunSubmissionUncertain(
                deployment_id,
                status_code=response.status_code,
                run_id=_http.response_deployment_run_id(response),
                request_id=_http.response_request_id(response),
            )
        if response.status_code >= 400:
            raise _submission_refusal(response, deployment_id, tagged=_runs_by_address(path))
        accepted = _validate_run(_json(response, "submission", None), submitted=True)
        if response.status_code not in {200, 202}:
            raise _protocol_error(
                f"Deployment run submission returned unexpected status {response.status_code}.",
                accepted["deployment_run_id"],
            )
        self.retry_after = _retry_after(response)
        return accepted

    def show(self, run_id: str, deadline: float | None) -> dict[str, Any]:
        response = self.get(f"/api/v1/deployments/runs/{run_id}", deadline, run_id=run_id)
        _raise_for_read(response, run_id)
        return _validate_run(_json(response, "status", run_id), submitted=False)

    def cancel(self, run_id: str, deadline: float | None) -> dict[str, Any]:
        url = self._url("POST", f"/api/v1/deployments/runs/{run_id}/cancel")
        remaining = _remaining(deadline)
        if remaining is not None and remaining <= 0:
            raise TimeoutError(f"Cancellation request for deployment run {run_id} timed out before it was sent")
        response = self._send("POST", url, timeout=_UNBOUNDED_POST_READ if remaining is None else remaining)
        if response.status_code >= 400:
            raise _refusal(
                response, f"Cancellation request for deployment run {run_id} failed with {response.status_code}", run_id
            )
        header = _validate_run(_json(response, "cancellation", run_id), submitted=False)
        if response.status_code != (200 if header["status"] in _TERMINAL else 202):
            raise _protocol_error(
                f"Deployment run cancellation returned unexpected status {response.status_code}.", run_id
            )
        return header

    def result(self, run_id: str, deadline: float | None) -> dict[str, Any]:
        """Poll only the accepted run's result, including while Cmpnd saves it."""
        delay = _FIRST_POLL_DELAY
        while True:
            response = self._poll(f"/api/v1/deployments/runs/{run_id}/result", deadline, run_id)
            if response is not None:
                if response.status_code != 202:
                    break
                header = _http._json_object(response)
                if header.get("deployment_run_id") == run_id:
                    self._saw(header)
            self._pause(deadline, delay, run_id)
            delay = min(delay * 2, _MAX_POLL_DELAY)
        body = _json(response, "result", run_id)
        if not isinstance(body, dict):
            raise _protocol_error("Deployment run result has an invalid envelope.", run_id)
        return body

    def _poll(self, path: str, deadline: float | None, run_id: str) -> httpx.Response | None:
        """One read while waiting. ``None`` means a retryable failure."""
        try:
            response = self.get(path, deadline, run_id=run_id)
        except httpx.RequestError:
            self.retry_after = 0.0
            return None
        if response.status_code in _RETRYABLE_READ_STATUSES or response.status_code >= 500:
            return None
        _raise_for_read(response, run_id)
        return response

    def _pause(self, deadline: float | None, delay: float, run_id: str) -> None:
        remaining = _remaining(deadline)
        if remaining is not None and remaining <= 0:
            raise self._timeout(run_id)
        pause = _jitter(max(delay, self.retry_after))
        _sleep(pause if remaining is None else min(pause, remaining))

    def _timeout(self, run_id: str) -> RunWaitTimeout:
        header = self.last_header or {}
        reason = header.get("status_reason")
        return RunWaitTimeout(
            run_id,
            status=header.get("status"),
            status_reason=reason if isinstance(reason, str) else None,
            trace_id=_trace_id(header),
            cancel_requested_at=header.get("cancel_requested_at"),
        )

    def _saw(self, header: dict[str, Any]) -> None:
        """Record a header the wait read, and name its trace once it appears."""
        self.last_header = header
        trace_id = _trace_id(header)
        if trace_id is not None and trace_id != self._named_trace:
            self._named_trace = trace_id
            if self.on_trace is not None:
                self.on_trace(trace_id)

    def wait(self, run_id: str, deadline: float | None, initial: dict[str, Any] | None = None) -> dict[str, Any]:
        """Follow an accepted run and its answer inside one local budget."""
        header = initial
        self.last_header = initial
        if header is not None:
            self._saw(header)
        delay = _FIRST_POLL_DELAY
        status_path = f"/api/v1/deployments/runs/{run_id}"
        pause = initial is not None
        while header is None or header["status"] not in _TERMINAL:
            if pause:
                self._pause(deadline, delay, run_id)
                delay = min(delay * 2, _MAX_POLL_DELAY)
            pause = True
            response = self._poll(status_path, deadline, run_id)
            if response is not None:
                header = _validate_run(_json(response, "status", run_id), submitted=False)
                self._saw(header)
        if isinstance(header.get("result"), dict):
            return header
        state = header.get("result_state")
        if state == "lost":
            raise RunResultLost(run_id)
        if state in {"expired", "erased"}:
            raise RunResultExpired(run_id)
        result = self.result(run_id, deadline)
        return {**header, "result": result, "result_state": "available", "result_available": True}


def client_for(config: configuration.Config) -> _RunClient:
    """A run client on the account and endpoint in ``config``."""
    return _RunClient(config.endpoints, config.api_key)


def run_target(target: Any, config: configuration.Config, deadline: float | None = None) -> tuple[str, str | None]:
    """The label and route a run of ``target`` uses.

    A ``cmpnd.versions.ProgramAddress`` resolves to its run route, and the label is
    the address. Anything else is a deployment: its id is the label and the run
    uses the deployment's own route, so the route is ``None``. A lookup the address
    needs spends the run's ``deadline``.
    """
    from . import _http, versions

    if isinstance(target, versions.ProgramAddress):
        client = _http.ApiClient(config.api_key, config.endpoints, timeout=lookup_timeout(deadline))
        return str(target), versions.run_path(client, target)
    return deployment_id_of(target), None


def deployment_id_of(target: Any) -> str:
    """The ``d_`` id a ``cmpnd.DeployedProgram`` or a deployment id string names.

    Each slot holds one kind of identifier, and a deployment's slot takes its id.
    A program name or tag reaches serve only through a ``cmpnd.ProgramAddress``, so
    a string that is no ``d_`` id is refused here, before any request, with the
    address that would run it. Serve never guesses what a string names.
    """
    from . import execution, versions

    if isinstance(target, execution.DeployedProgram):
        return target.deployment_id
    if isinstance(target, str):
        if versions.is_deployment_id(target):
            return target
        if target.startswith("p_"):
            raise ValueError(
                f"{target!r} is a program id. Pass a d_ deployment id from client.list_deployments(), "
                "or use the program name in cmpnd.ProgramAddress.parse('your-program-name')."
            )
        raise ValueError(
            f"{target!r} is not a deployment id (d_…). To name a program, or one of its "
            f"versions by tag, pass an address: cmpnd.ProgramAddress.parse({target!r})."
        )
    raise TypeError(
        "expected a cmpnd.DeployedProgram, a deployment id (d_…) or a cmpnd.ProgramAddress, "
        f"got {type(target).__name__}"
    )


def lookup_timeout(deadline: float | None) -> float | None:
    """The request timeout for a read made before a run's submission: what is left of
    the run's deadline, or ``None`` to keep the client's own when the run has none."""
    remaining = _remaining(deadline)
    if remaining is None:
        return None
    if remaining <= 0:
        raise TimeoutError("the run's timeout ran out before its address was resolved; no run was submitted")
    return remaining


def submit_deployment_run(
    deployment_id: Any,
    inputs: dict[str, Any],
    *,
    program_name: str | None = None,
    lm: dict[str, Any] | None = None,
    metadata: dict[str, str] | None = None,
    tags: dict[str, str] | None = None,
    labels: dict[str, str | list[str]] | None = None,
    timeout: float | None = 30,
    config: configuration.Config,
) -> dict[str, Any]:
    """Submit once and return the accepted run envelope without waiting.

    ``program_name`` and ``lm`` select the module and model and travel beside
    ``inputs``. ``inputs`` holds only the program's inputs, so a program whose input
    is named ``lm`` or ``program_name`` receives it.
    """
    body = run_request_body(
        inputs,
        program_name=program_name,
        lm=lm,
        metadata=metadata,
        tags=tags,
        labels=labels,
        hoist_selectors=False,
    )
    deadline = _deadline(timeout)
    label, path = run_target(deployment_id, config, deadline)
    with client_for(config) as client:
        return client.submit(label, body, deadline, wait=False, path=path)


def list_deployment_runs(
    deployment_id: str | None = None,
    *,
    status: str | None = None,
    result_available: bool | None = None,
    accepted_after: str | None = None,
    accepted_before: str | None = None,
    limit: int = 50,
    offset: int = 0,
    cursor: str | None = None,
    timeout: float | None = 30,
    config: configuration.Config,
) -> dict[str, Any]:
    """List run headers on the deployment or across accessible deployments.

    Pages by ``limit`` and ``offset``. The response's ``total`` counts the
    matching runs, and its ``has_more`` says whether another page follows.
    ``cursor`` is deprecated: it still pages from a previous response's
    ``next_cursor``, and cannot be combined with an offset.
    """
    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100")
    if offset < 0:
        raise ValueError("offset must be 0 or more")
    params = {"limit": str(limit)}
    if cursor is not None:
        warnings.warn(
            "list_deployment_runs(cursor=...) is deprecated; page with offset instead.",
            DeprecationWarning,
            stacklevel=3,
        )
        if offset:
            raise ValueError("page with offset or cursor, not both")
        params["cursor"] = cursor
    else:
        params["offset"] = str(offset)
    for key, value in {
        "status": status,
        "accepted_after": accepted_after,
        "accepted_before": accepted_before,
    }.items():
        if value is not None:
            params[key] = value
    if result_available is not None:
        params["result_available"] = "true" if result_available else "false"
    path = f"/api/v1/deployments/{deployment_id}/runs" if deployment_id else "/api/v1/deployments/runs"
    deadline = _deadline(timeout)
    with client_for(config) as client:
        response = client.get(path, deadline, params=params)
        if response.status_code >= 400:
            raise _refusal(response, f"Listing deployment runs failed with {response.status_code}", None)
        body = _json(response, "list", None)
    if not isinstance(body, dict) or not isinstance(body.get("deployment_runs"), list):
        raise RuntimeError("Deployment run list has an invalid envelope")
    if offset and "offset" not in body:
        raise RuntimeError(OFFSET_UNSUPPORTED)
    return body


# A serve from before offset paging ignores the parameter and answers with the
# first page, which reports no offset. Every caller that pages by offset raises
# this rather than return that first page as the one it asked for.
OFFSET_UNSUPPORTED = (
    "This server does not page deployment runs by offset and returned the first page instead. "
    "Upgrade the server, or page with the deprecated cursor."
)


def get_deployment_run(run_id: str, *, timeout: float | None = 30, config: configuration.Config) -> dict[str, Any]:
    """Read a durable run header without fetching its retained answer."""
    deadline = _deadline(timeout)
    with client_for(config) as client:
        return client.show(run_id, deadline)


def get_deployment_run_result(
    run_id: str, *, timeout: float | None = 30, config: configuration.Config
) -> dict[str, Any]:
    """Read a settled run's retained output or error envelope."""
    deadline = _deadline(timeout)
    with client_for(config) as client:
        return client.result(run_id, deadline)


def wait_deployment_run(run_id: str, *, timeout: float | None = 30, config: configuration.Config) -> dict[str, Any]:
    """Poll one accepted run until its retained answer is ready or the budget ends."""
    deadline = _deadline(timeout)
    with client_for(config) as client:
        return client.wait(run_id, deadline)
