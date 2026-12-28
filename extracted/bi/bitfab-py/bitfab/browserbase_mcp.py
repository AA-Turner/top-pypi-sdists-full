from __future__ import annotations

import asyncio
import concurrent.futures
import contextlib
import functools
import importlib
import importlib.util
import inspect
import os
import re
import threading
import time
import weakref
from collections.abc import Awaitable, Callable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

from bitfab import browserbase as integration
from bitfab.browserbase import (
    _SESSION_ID,
    _SKIPPED_BECAUSE,
    INSTRUMENTATION,
    BrowserbaseStepContext,
    _awaited,
    _connect_url,
    _reports_failure,
    _result_text,
    _text_bytes,
    _without_blocking,
    _without_browser_keys,
    _without_browser_objects,
)
from bitfab.browserbase_api import BrowserbaseSessions
from bitfab.browserbase_cdp import on_browser_loop
from bitfab.browserbase_recorder import BrowserRecorder, StepRecord, StepStart
from bitfab.browserbase_replay import SessionReplayBrowser
from bitfab.browserbase_sandbox import (
    BROWSERBASE_SANDBOX_NAME,
    BROWSERBASE_SERVICE,
    RECORDING_KEY,
    SPAN_PREFIX,
    BrowserbaseSandbox,
    BrowserbaseSandboxOptions,
    CapturedStep,
    SandboxOwner,
    calling_browserbase,
    captured_step,
    on_install,
    on_load_recording,
    on_tool_call,
    step_replay_context,
    through_integration,
)
from bitfab.browserbase_web_data import body_key, body_key_id
from bitfab.client import _active_span_context, get_current_span, get_current_trace
from bitfab.constants import _replay_context, _seed_context, running_sandboxes
from bitfab.integration_fixture import extract_integration_fixtures
from bitfab.recording_trace import RecordingTraceError, linked_recorded_spans
from bitfab.redact_text import (
    RedactedError,
    never_raising_redact,
    redacted_error,
    redacted_value,
)
from bitfab.sandbox import (
    RECORDING_TRACE_KEY,
    SandboxSession,
    current_session,
    is_sandbox_off,
    leaves_calls_to_the_service,
    sandbox_state,
    serves_recording_in_seed,
)
from bitfab.service_calls import (
    ServiceCallHeldBackError,
    _alive_clients,
    _inside_trace,
    lost_replay_context,
    refuse,
    replaying,
)
from bitfab.warn_once import warn_once

CONNECT_SECONDS = 10.0
STEP_CAPTURE_SECONDS = 8.0
OPEN_SECONDS = 90.0
RELEASE_SECONDS = 30.0
RELEASE_AGAIN_AFTER_SECONDS = (1.0, 3.0, 10.0)
MAX_REFUSED_LISTED = 1000
DIVERGED = "browserbase.diverged"
_MARKER = "_bitfab_browserbase_sandbox"
_REPLAY_KEY = "browserbase_sandbox_turn"
_END = "end"
_START = "start"
KEPT_ON = "webDataKeptOn"
_READ_TOOLS = frozenset({"observe", "extract", "screenshot"})
_BROWSER_TOOLS = _READ_TOOLS | {"navigate", "act", _END}
_SERVER_NAMES = ("browserbase", "stagehand")
_CONNECT_URL = re.compile(r"wss?://[^\s\"'<>]+", re.IGNORECASE)


class BrowserbaseNotRecordedError(ServiceCallHeldBackError):
    """Raised during a replay when a Browserbase call cannot be served from the recording.

    The session has no recording, Bitfab could not put the browser on it, the
    call names no session this replay has open, or the connection that keeps
    the browser on the recording was lost. The message says which, and whether
    the call was sent. The replay item fails even if your code catches this
    error.
    """


Call = Callable[[], Awaitable[Any]]


def _client_session_class() -> type | None:
    if importlib.util.find_spec("mcp") is None:
        return None
    return getattr(importlib.import_module("mcp"), "ClientSession", None)


def _install() -> None:
    session_class = _client_session_class()
    if session_class is None or _MARKER in session_class.__dict__:
        return
    original = session_class.call_tool
    signature = inspect.signature(original)
    _, name_parameter, arguments_parameter = list(signature.parameters)[:3]

    @functools.wraps(original)
    async def call_tool(self: Any, *args: Any, **kwargs: Any) -> Any:
        given = signature.bind(self, *args, **kwargs).arguments
        return await _call(
            self,
            given[name_parameter],
            given.get(arguments_parameter),
            lambda: original(self, *args, **kwargs),
        )

    session_class.call_tool = call_tool
    setattr(session_class, _MARKER, True)


on_install(_install)


async def _through(
    integration_used: Any,
    owner: Any,
    tool: str,
    arguments: dict[str, Any],
    call: Call,
) -> Any:
    turn = _replay_turn()
    if turn is not None:
        if not turn.has_recordings():
            return await call()
        turn.via = integration_used
        return await turn.call(owner, tool, arguments, call)
    _refuse_if_replay_unknown(owner, tool, arguments)
    if replaying():
        return await call()
    found = _recording_client(integration_used._client)
    if found is None:
        return await call()
    client, options = found
    _warn_when_one_redacts(options, integration_used)
    return await _record(
        client,
        options,
        owner,
        tool,
        arguments,
        call,
        shared=_reads_the_same(options, integration_used),
    )


on_tool_call(_through)


def _server_name(owner: Any) -> str | None:
    name = getattr(getattr(owner, "server_info", None), "name", None)
    return name.lower() if isinstance(name, str) else None


def _is_browserbase(owner: Any) -> bool:
    if isinstance(owner, SandboxOwner):
        return True
    name = _server_name(owner)
    return name is not None and any(known in name for known in _SERVER_NAMES)


def _is_another_server(owner: Any) -> bool:
    return _server_name(owner) is not None and not _is_browserbase(owner)


def _refuse_if_replay_unknown(
    owner: Any, tool: str, arguments: Mapping[str, Any]
) -> None:
    if not lost_replay_context():
        return
    if tool not in _BROWSER_TOOLS | {_START} and arguments.get("sessionId") is None:
        return
    serving = [
        sandbox
        for sandbox, seed in running_sandboxes()
        if isinstance(sandbox, BrowserbaseSandbox)
        and not is_sandbox_off(sandbox)
        and not leaves_calls_to_the_service(sandbox)
        and (not seed or serves_recording_in_seed(sandbox))
    ]
    known = _is_browserbase(owner)
    if not any(known or sandbox.options.given for sandbox in serving):
        return
    raise _not_recorded(
        f"The Browserbase {tool} call was not sent, because it could have reached "
        "the live site: a replay is running, and the call came from work started "
        "outside the replayed function, such as a queue, pool or worker created "
        "before the replay, so Bitfab cannot tell which replayed trace it belongs "
        "to. Make the call from inside the replayed function, or turn the "
        'Browserbase sandbox off with sandboxes={"browserbase": False}.'
    )


async def _call(owner: Any, tool: str, arguments: Any, call: Call) -> Any:
    if (
        calling_browserbase.get()
        or through_integration.get()
        or _is_another_server(owner)
        or integration._tool_call_from.get() is not None
        or integration._inside_step.get()
    ):
        return await call()
    turn = _replay_turn()
    if turn is not None:
        return await turn.call(owner, tool, dict(arguments or {}), call)
    _refuse_if_replay_unknown(owner, tool, dict(arguments or {}))
    if replaying():
        return await call()
    found = _recording_client()
    if found is None:
        return await call()
    client, options = found
    return await _record(client, options, owner, tool, dict(arguments or {}), call)


def _options_of(setting: Any) -> BrowserbaseSandboxOptions:
    if isinstance(setting, BrowserbaseSandbox):
        return setting.options
    return BrowserbaseSandboxOptions()


def _recording_client(
    preferred: Any = None,
) -> tuple[Any, BrowserbaseSandboxOptions] | None:
    if not _inside_trace():
        return None
    candidates = [preferred] if preferred is not None else _alive_clients()
    for client in candidates:
        setting = getattr(client, "_sandboxes", {}).get(BROWSERBASE_SERVICE)
        if setting is None or setting is False or not client.capture_enabled:
            continue
        return client, _options_of(setting)
    return None


def _current_trace_id() -> str | None:
    active = _active_span_context()
    return active["trace_id"] if active is not None else None


def _redact_for(
    options: BrowserbaseSandboxOptions, context: BrowserbaseStepContext
) -> Callable[[str], str]:
    if options.redact is None:
        return _without_browser_keys
    own = never_raising_redact(options.redact, "browserbase")
    return lambda text: own(_without_browser_keys(text), context)


def _request_body_key(options: BrowserbaseSandboxOptions) -> bytes | None:
    if options.request_body_key is None:
        return None
    return body_key(options.request_body_key)


def _warn_when_one_redacts(
    options: BrowserbaseSandboxOptions, integration_used: Any
) -> None:
    if (options.redact is None) == (integration_used._given_redact is None):
        return
    given, missing = (
        ("integration", "sandbox")
        if options.redact is None
        else ("sandbox", "integration")
    )
    warn_once(
        f"browserbase-redact-only-on-{given}:{integration_used._trace_function_key}",
        f"the Browserbase {given} has a redact and the {missing} does not, so "
        f"what the {missing} records is not redacted. Give redact to both to "
        "blank the same text in both.",
    )


def _reads_the_same(options: BrowserbaseSandboxOptions, integration_used: Any) -> bool:
    return bool(
        options.redact == integration_used._given_redact
        and _request_body_key(options) == integration_used._request_body_key()
        and options.keeps_body == integration_used._keeps_body
        and options.capture_timeout == integration_used._capture_timeout
    )


def _sessions(options: BrowserbaseSandboxOptions) -> Any:
    return (options.browserbase_client or BrowserbaseSessions()).sessions


def _started_session(result: Any) -> str | None:
    if _reports_failure(result):
        return None
    found = _SESSION_ID.search(_result_text(result))
    return found.group(1) if found else None


def _context(
    tool: str, arguments: dict[str, Any], session_id: str | None
) -> BrowserbaseStepContext:
    trace_id = _current_trace_id()
    return BrowserbaseStepContext(
        step=tool,
        arguments=arguments,
        session_id=session_id,
        trace_id=trace_id,
        step_trace_id=trace_id,
        replay_context=step_replay_context.get(),
    )


def _span(
    client: Any, tool: str, finalize: Callable[[Any], Any]
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    name = f"{SPAN_PREFIX}{tool}"
    return client._integration_span(
        name,
        name=name,
        type="function",
        mock_on_replay=False,
        finalize=finalize,
        instrumentation=INSTRUMENTATION,
        keeps_own_key=True,
    )


async def _traced(
    client: Any,
    tool: str,
    arguments: dict[str, Any],
    redact: Callable[[str], str],
    keep_objects: bool,
    run: Call,
    recording: Callable[[], dict[str, Any] | None],
) -> Any:
    def finalize(result: Any) -> Any:
        output: dict[str, Any] = {
            "result": redacted_value(
                _without_browser_objects(result), redact, keep_objects
            )
        }
        found = recording()
        if found is not None:
            output[RECORDING_KEY] = found
        return output

    async def step(_tool: str, _arguments: dict[str, Any]) -> Any:
        try:
            return await run()
        except Exception as error:
            if redact(str(error)) == str(error):
                raise
            raise redacted_error(error, redact) from None

    token = calling_browserbase.set(True)
    try:
        return await _span(client, tool, finalize)(step)(
            tool, redacted_value(arguments, redact, keep_objects)
        )
    except RedactedError as stand_in:
        original = stand_in.original
    finally:
        calling_browserbase.reset(token)
    raise original


@dataclass
class _Recording:
    session_id: str
    options: BrowserbaseSandboxOptions
    recorder: BrowserRecorder | None = None
    connecting: concurrent.futures.Future[None] | None = None
    failed: str | None = None
    ended: bool = False
    seconds_left: float | None = None

    async def connect(self) -> None:
        self.recorder = BrowserRecorder(
            self.session_id,
            None,
            self.options.keeps_body,
            _request_body_key(self.options),
        )
        try:
            url = _connect_url(
                await asyncio.wait_for(
                    _without_blocking(
                        _sessions(self.options).retrieve, self.session_id
                    ),
                    CONNECT_SECONDS,
                )
            )
        except Exception as error:
            self._could_not_connect(error)
            return
        self.connecting = on_browser_loop(self.recorder.connect(url))
        wait = self.options.capture_timeout
        await self._connected(CONNECT_SECONDS if wait is None else 0.0)

    async def _connected(self, wait: float) -> BrowserRecorder | None:
        if self.failed is not None or self.connecting is None:
            return None
        if not self.connecting.done():
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(
                    asyncio.shield(asyncio.wrap_future(self.connecting)), wait
                )
        if not self.connecting.done():
            return None
        error = self.connecting.exception()
        if error is not None:
            self._could_not_connect(error)
            return None
        return self.recorder

    def _could_not_connect(self, error: BaseException) -> None:
        self.failed = "not_connected"
        self.close()
        warn_once(
            f"browserbase-sandbox-not-connected:{self.session_id}",
            "could not connect to a Browserbase session to record its web data "
            f"({type(error).__name__}: {error}). Its tool calls are still "
            "recorded, without the responses, so the session cannot be replayed.",
        )

    def close(self) -> None:
        recorder, self.recorder = self.recorder, None
        if recorder is not None:
            on_browser_loop(recorder.close())

    def _seconds(self) -> float:
        if self.seconds_left is None:
            return STEP_CAPTURE_SECONDS
        return self.seconds_left

    @contextlib.contextmanager
    def _spending(self) -> Iterator[None]:
        started = time.monotonic()
        try:
            yield
        finally:
            if self.seconds_left is not None:
                spent = time.monotonic() - started
                self.seconds_left = max(0.0, self.seconds_left - spent)

    async def begin(
        self, redact: Callable[[str], str]
    ) -> tuple[BrowserRecorder, StepStart] | str:
        self.seconds_left = self.options.capture_timeout
        with self._spending():
            recorder = await self._connected(self._seconds())
        if recorder is None:
            return self.failed or "connecting"
        beginning = on_browser_loop(recorder.begin_step(None, redact))
        try:
            with self._spending():
                return recorder, await asyncio.wait_for(
                    asyncio.wrap_future(beginning), self._seconds()
                )
        except Exception as error:
            beginning.add_done_callback(
                functools.partial(integration._abandon, recorder)
            )
            beginning.cancel()
            return "timeout" if integration._is_timeout(error) else "unreadable"

    async def end(
        self,
        recorder: BrowserRecorder,
        start: StepStart,
        tool: str,
        settle: bool,
        result_bytes: int,
    ) -> StepRecord | str:
        ending = on_browser_loop(
            recorder.end_step(start, tool not in _READ_TOOLS, settle, result_bytes)
        )
        try:
            with self._spending():
                return await asyncio.wait_for(
                    asyncio.shield(asyncio.wrap_future(ending)), self._seconds()
                )
        except Exception as error:
            return "timeout" if integration._is_timeout(error) else "unreadable"


_recordings: weakref.WeakKeyDictionary[Any, list[_Recording]] = (
    weakref.WeakKeyDictionary()
)


def _recording_for(owner: Any, arguments: dict[str, Any]) -> _Recording | None:
    open_ones = [r for r in _recordings.get(owner, []) if not r.ended]
    named = arguments.get("sessionId")
    found = next((r for r in open_ones if r.session_id == named), None)
    if found is not None or named is not None:
        return found
    return open_ones[-1] if open_ones else None


def _wants(options: BrowserbaseSandboxOptions, context: BrowserbaseStepContext) -> bool:
    if options.should_record is None:
        return True
    try:
        return bool(options.should_record(context))
    except Exception as error:
        warn_once(
            "browserbase-sandbox-should-record-failed",
            f"should_record raised {type(error).__name__}, so the step's "
            "responses were recorded as if it had returned True.",
        )
        return True


def _seen(record: StepRecord, redact: Callable[[str], str]) -> dict[str, Any]:
    seen: dict[str, Any] = {}
    if record.after is not None:
        seen["urlAfter"] = redact(record.after.url)
        seen["titleAfter"] = redact(record.after.title)
    if record.problems:
        seen["failedRequests"] = [
            {**problem, "url": redact(problem["url"])} for problem in record.problems
        ]
    return seen


def _page_already_recorded() -> bool:
    contexts = getattr(get_current_span(), "_context", {}).get("contexts") or []
    return any("browser" in context for context in contexts)


async def _record(
    client: Any,
    options: BrowserbaseSandboxOptions,
    owner: Any,
    tool: str,
    arguments: dict[str, Any],
    call: Call,
    shared: bool = False,
) -> Any:
    keep_objects = options.redact is None
    if tool == _START:
        started: dict[str, Any] = {}

        async def start() -> Any:
            result = await call()
            session_id = _started_session(result)
            if session_id is not None:
                recording = _Recording(session_id, options)
                _recordings.setdefault(owner, []).append(recording)
                started.update(sessionId=session_id, started=True)
                if not shared:
                    await recording.connect()
            return result

        redact = _redact_for(options, _context(tool, arguments, None))
        return await _traced(
            client,
            tool,
            arguments,
            redact,
            keep_objects,
            start,
            lambda: started or None,
        )
    recording = _recording_for(owner, arguments)
    if recording is None:
        return await call()
    context = _context(tool, arguments, recording.session_id)
    redact = _redact_for(options, context)
    recorded: dict[str, Any] = {"sessionId": recording.session_id}
    if tool == _END:

        async def end() -> Any:
            recording.ended = True
            recording.close()
            recorded["ended"] = True
            return await call()

        return await _traced(
            client, tool, arguments, redact, keep_objects, end, lambda: recorded
        )

    async def shared_step() -> Any:
        captured = CapturedStep(wanted=_wants(options, context))
        token = captured_step.set(captured)
        try:
            return await call()
        finally:
            captured_step.reset(token)
            if not captured.wanted:
                recorded["captureSkipped"] = "should_record"
            elif captured.kept_on is not None:
                recorded[KEPT_ON] = captured.kept_on
            elif captured.web_data is not None:
                recorded["webData"] = captured.web_data
            else:
                recorded["captureSkipped"] = captured.skipped or "not_connected"

    async def step() -> Any:
        if not _wants(options, context):
            recorded["captureSkipped"] = "should_record"
            return await call()
        began = await recording.begin(redact)
        if isinstance(began, str):
            recorded["captureSkipped"] = began
            return await call()
        recorder, start = began
        settle = True
        result_bytes = 0
        try:
            result = await call()
            result_bytes = _text_bytes(result)
            return result
        except BaseException as error:
            settle = isinstance(error, Exception)
            raise
        finally:
            ended = await recording.end(recorder, start, tool, settle, result_bytes)
            if isinstance(ended, str):
                recorded["captureSkipped"] = ended
            else:
                recorded["webData"] = ended.web_data
                seen = _seen(ended, redact)
                if seen and not _page_already_recorded():
                    get_current_span().add_context({"browser": seen})

    return await _traced(
        client,
        tool,
        arguments,
        redact,
        keep_objects,
        shared_step if shared else step,
        lambda: recorded,
    )


@dataclass
class _RecordedSession:
    session_id: str
    steps: list[dict[str, Any]] = field(default_factory=list)

    def missing_web_data(self) -> str | None:
        if not self.steps or any(
            "webData" in step or KEPT_ON in step for step in self.steps
        ):
            return None
        reasons = {step.get("captureSkipped") for step in self.steps}
        reason = next((r for r in reasons if isinstance(r, str)), "not_connected")
        return _SKIPPED_BECAUSE.get(
            reason, "Bitfab could not connect to the browser when it was recorded"
        )

    def web_data(self) -> dict[str, Any]:
        responses: list[dict[str, Any]] = []
        seen: set[tuple[Any, ...]] = set()
        keys: set[str] = set()
        for step in self.steps:
            web_data = step.get("webData")
            if not isinstance(web_data, dict):
                continue
            if isinstance(web_data.get("requestHashKey"), str):
                keys.add(web_data["requestHashKey"])
            for response in web_data.get("responses") or []:
                same = (
                    response.get("method"),
                    response.get("url"),
                    response.get("requestHash"),
                    response.get("status"),
                    response.get("body"),
                )
                if not response.get("duringStep") and same in seen:
                    continue
                seen.add(same)
                responses.append({**response, "duringStep": True})
        return {
            "responses": responses,
            **({"requestHashKeys": sorted(keys)} if keys else {}),
        }


def recorded_sessions(outputs: list[Any]) -> list[_RecordedSession]:
    sessions: list[_RecordedSession] = []
    by_id: dict[str, _RecordedSession] = {}
    for output in outputs:
        found = output.get(RECORDING_KEY) if isinstance(output, dict) else None
        session_id = found.get("sessionId") if isinstance(found, dict) else None
        if not isinstance(found, dict) or not isinstance(session_id, str):
            continue
        if found.get("started"):
            by_id[session_id] = _RecordedSession(session_id)
            sessions.append(by_id[session_id])
        elif session_id in by_id and not found.get("ended"):
            by_id[session_id].steps.append(found)
    return sessions


@dataclass
class _ReplaySession:
    owner: weakref.ReferenceType[Any]
    session_id: str
    recorded: _RecordedSession
    report: dict[str, Any]
    browser: SessionReplayBrowser | None = None
    listed: int = 0
    serving: bool = False
    lost: BrowserbaseNotRecordedError | None = None
    release: concurrent.futures.Future[None] | None = None
    end_result: Any = None
    loop: asyncio.AbstractEventLoop | None = None
    lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def is_open(self) -> bool:
        return self.release is None

    async def check(self) -> None:
        if self.browser is not None:
            await asyncio.wrap_future(on_browser_loop(self.browser.check()))


async def _on_loop(
    loop: asyncio.AbstractEventLoop | None, work: Awaitable[None]
) -> None:
    here = asyncio.get_running_loop()
    if loop is None or loop is here or not loop.is_running():
        await work
        return
    await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(_awaited(work), loop))


def _replay_turn() -> _ReplayTurn | None:
    replay_context = _replay_context.get()
    context = replay_context if replay_context is not None else _seed_context.get()
    session = current_session()
    if context is None or session is None:
        return None
    sandbox = session.find_named(BROWSERBASE_SANDBOX_NAME)
    if not isinstance(sandbox, BrowserbaseSandbox) or leaves_calls_to_the_service(
        sandbox
    ):
        return None
    if replay_context is None and not serves_recording_in_seed(sandbox):
        return None
    turn = context.get(_REPLAY_KEY)
    if not isinstance(turn, _ReplayTurn):
        turn = context[_REPLAY_KEY] = _ReplayTurn(session, sandbox)
    return turn


def _load_recording() -> bool:
    turn = _replay_turn()
    return turn is not None and turn.can_serve()


on_load_recording(_load_recording)


def _not_recorded(message: str) -> BrowserbaseNotRecordedError:
    return refuse(BrowserbaseNotRecordedError(message))


def _described(error: BaseException, browserbase_client: Any) -> str:
    said = _without_browser_keys(_CONNECT_URL.sub("[connect URL]", str(error)))
    for key in (
        getattr(browserbase_client, "api_key", None),
        os.environ.get("BROWSERBASE_API_KEY"),
    ):
        if isinstance(key, str) and key:
            said = said.replace(key, "[removed]")
    return f"{type(error).__name__}: {said}" if said else type(error).__name__


def _already_ended(session_id: str | None) -> Any:
    if importlib.util.find_spec("mcp") is None:
        return None
    types = importlib.import_module("mcp.types")
    which = (
        "No Browserbase session is" if session_id is None else f"{session_id} is not"
    )
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=f"{which} open in this replay.")]
    )


class _ReplayTurn:
    def __init__(self, session: SandboxSession, sandbox: BrowserbaseSandbox) -> None:
        self._session = session
        self._sandbox = sandbox
        self.options = (
            sandbox.options
            if sandbox.options.given
            else _options_of(
                getattr(session.client, "_sandboxes", {}).get(BROWSERBASE_SERVICE)
            )
        )
        self._recorded: list[_RecordedSession] | None = None
        self._recorded_on = "the original trace"
        self._linked: str | None = None
        self._started = 0
        self._sessions: list[_ReplaySession] = []
        self.via: Any = None
        session.when_item_ends(self.release_all)

    def has_recordings(self) -> bool:
        return bool(self._recordings())

    def can_serve(self) -> bool:
        return any(s.missing_web_data() is None for s in self._recordings())

    def _redact(self, context: BrowserbaseStepContext) -> Callable[[str], str]:
        return _redact_for(self.options, context)

    def _keeps_objects(self) -> bool:
        return self.options.redact is None

    def _body_key(self, recorded: list[str]) -> bytes | None:
        own = _request_body_key(self.options)
        given = [own, self.via._request_body_key() if self.via is not None else None]
        return next(
            (
                key
                for key in given
                if key is not None and recorded == [body_key_id(key)]
            ),
            own,
        )

    def _state(self) -> dict[str, Any]:
        state: dict[str, Any] = sandbox_state(BROWSERBASE_SANDBOX_NAME)
        return state

    def _recordings(self) -> list[_RecordedSession]:
        if self._recorded is None:
            linked = self._linked_trace_id()
            if linked is None:
                self._recorded = self._own_recordings()
            else:
                self._recorded = self._linked_recordings(linked)
                self._recorded_on = f"trace {linked}, the linked recording,"
                self._linked = linked
        return self._recorded

    def _own_recordings(self) -> list[_RecordedSession]:
        try:
            spans = self._session.make_start_ctx(self._sandbox).recorded_spans(
                prefix=SPAN_PREFIX
            )
        except Exception as error:
            raise _not_recorded(
                "Bitfab could not read this trace's browser recording "
                f"({self._describe(error)}), so the replay stopped before its "
                "browser reached any site. Run the replay again."
            ) from error
        return recorded_sessions([span.output for span in spans])

    def _describe(self, error: BaseException) -> str:
        return _described(error, self.options.browserbase_client)

    def _linked_trace_id(self) -> str | None:
        if self._sandbox.recording_trace_id is not None:
            return self._sandbox.recording_trace_id
        try:
            saved = self._session.saved_state(BROWSERBASE_SANDBOX_NAME)
        except Exception as error:
            raise _not_recorded(
                "Bitfab could not check whether this trace's browser recording is "
                f"on another trace ({type(error).__name__}: {error}), so the "
                "replay stopped before its browser reached any site."
            ) from error
        if not isinstance(saved, dict) or saved.get(RECORDING_TRACE_KEY) is None:
            return None
        linked = saved[RECORDING_TRACE_KEY]
        if not isinstance(linked, str) or not linked.strip():
            raise _not_recorded(
                f"This trace's saved Browserbase state has {RECORDING_TRACE_KEY} "
                f"{linked!r}, which is not a trace ID."
            )
        return linked

    def _linked_recordings(self, trace_id: str) -> list[_RecordedSession]:
        never_live = "The browser recording is linked to it, and the live site is never used instead."
        try:
            spans = linked_recorded_spans(self._session.client, trace_id, SPAN_PREFIX)
        except RecordingTraceError as error:
            raise _not_recorded(
                f"Cannot serve browser pages: {error}. {never_live}"
            ) from error
        sessions = recorded_sessions([span.output for span in spans])
        if not sessions:
            raise _not_recorded(
                f"Cannot serve browser pages: trace {trace_id} has no browser "
                f"recording. {never_live} Name a trace recorded with "
                'Bitfab(sandboxes={"browserbase": "recorded"}).'
            )
        reasons = [session.missing_web_data() for session in sessions]
        if None not in reasons:
            raise _not_recorded(
                f"Cannot serve browser pages: trace {trace_id} was recorded "
                f"without its responses: {reasons[0]}. {never_live}"
            )
        return sessions

    def _session_for(
        self, owner: Any, arguments: dict[str, Any]
    ) -> _ReplaySession | None:
        open_ones = [s for s in self._sessions if s.is_open]
        named = arguments.get("sessionId")
        if named is not None:
            return next((s for s in open_ones if s.session_id == named), None)
        return next((s for s in reversed(open_ones) if s.owner() is owner), None)

    def _closed_session_for(self, owner: Any, named: Any) -> _ReplaySession | None:
        return next(
            (
                s
                for s in reversed(self._sessions)
                if not s.is_open
                and (s.session_id == named if named is not None else s.owner() is owner)
            ),
            None,
        )

    def _is_recorded_id(self, session_id: Any) -> bool:
        return any(s.session_id == session_id for s in self._recordings())

    def _uses_a_browser(self, owner: Any, tool: str, named: Any) -> bool:
        if tool not in _BROWSER_TOOLS and named is None:
            return False
        if _is_browserbase(owner) or any(s.owner() is owner for s in self._sessions):
            return True
        if named is not None and any(s.session_id == named for s in self._sessions):
            return True
        return self.has_recordings() and (
            tool in _BROWSER_TOOLS or self._is_recorded_id(named)
        )

    async def _without_open_session(
        self, owner: Any, tool: str, arguments: dict[str, Any], call: Call
    ) -> Any:
        named = arguments.get("sessionId")
        if not self._uses_a_browser(owner, tool, named):
            return await call()
        closed = self._closed_session_for(owner, named)
        if tool == _END and (closed is not None or named is None):
            return await self._ended_before(closed)
        return await self._refused(
            tool, arguments, self._why_not_open(tool, named, closed)
        )

    async def _ended_before(self, closed: _ReplaySession | None) -> Any:
        if closed is None:
            return _already_ended(None)
        await self._release(closed)
        if closed.end_result is not None:
            return closed.end_result
        return _already_ended(closed.session_id)

    def _why_not_open(
        self, tool: str, named: Any, closed: _ReplaySession | None
    ) -> str:
        not_sent = (
            f"The Browserbase {tool} call was not sent, because it could have "
            "reached the live site: "
        )
        if closed is not None and closed.lost is not None:
            return f"The Browserbase {tool} call was not sent. {closed.lost}"
        if closed is not None:
            return (
                f"{not_sent}session {closed.session_id} was already closed in this "
                "replay. Call start for a new session before using the browser again."
            )
        if named is None:
            return (
                f"{not_sent}this replay has no Browserbase session open on this MCP "
                "connection. Call start, and wait for it to return, before using "
                "the browser."
            )
        return (
            f"{not_sent}this replay never opened session {named}. A session ID saved "
            "from the original run names that run's browser. Use the ID that start "
            "returned in this run."
        )

    async def _refused(self, tool: str, arguments: dict[str, Any], message: str) -> Any:
        async def refusing() -> Any:
            raise _not_recorded(message)

        return await _traced(
            self._session.client,
            tool,
            arguments,
            self._redact(_context(tool, arguments, None)),
            self._keeps_objects(),
            refusing,
            lambda: None,
        )

    async def call(
        self, owner: Any, tool: str, arguments: dict[str, Any], call: Call
    ) -> Any:
        if tool == _START:
            return await self._start(owner, arguments, call)
        target = self._session_for(owner, arguments)
        if target is None:
            return await self._without_open_session(owner, tool, arguments, call)
        if not target.serving:
            return await self._refused(
                tool,
                arguments,
                f"The Browserbase {tool} call was not sent, because session "
                f"{target.session_id} is not on its recording yet and the call could "
                "have reached the live site. Wait for start to return before using "
                "the browser.",
            )
        redact = self._redact(_context(tool, arguments, target.recorded.session_id))
        if target.browser is not None:
            target.browser.use_redact(redact)

        async def end() -> Any:
            assert target.browser is not None
            target.browser.expect_close()
            try:
                target.end_result = await call()
                return target.end_result
            finally:
                self._list_refused(target)
                await self._release(target)

        async def step() -> Any:
            await target.check()
            if not target.is_open:
                if tool == _END:
                    return await self._ended_before(target)
                raise _not_recorded(self._why_not_open(tool, None, target))
            if tool == _END:
                return await end()
            failure: Exception | None = None
            result: Any = None
            try:
                result = await call()
            except Exception as error:
                failure = error
            finally:
                await self._settled(target)
                self._list_refused(target)
            if target.lost is not None:
                raise target.lost from failure
            if failure is not None:
                raise failure
            return result

        return await _traced(
            self._session.client,
            tool,
            arguments,
            redact,
            self._keeps_objects(),
            step,
            lambda: None,
        )

    async def _start(self, owner: Any, arguments: dict[str, Any], call: Call) -> Any:
        named = arguments.get("sessionId")
        if named is not None and (
            self._is_recorded_id(named)
            or self._closed_session_for(owner, named) is not None
        ):
            return await self._refused(
                _START,
                arguments,
                f"The Browserbase start call was not sent, because session {named} "
                "belongs to the original run or was already closed in this replay. "
                "Leave sessionId out so the replay opens a session of its own.",
            )
        redact = self._redact(_context(_START, arguments, None))

        async def start() -> Any:
            self._recordings()
            result = await call()
            session_id = _started_session(result)
            if session_id is not None:
                await self._serve_from_recording(owner, session_id)
            return result

        return await _traced(
            self._session.client,
            _START,
            arguments,
            redact,
            self._keeps_objects(),
            start,
            lambda: None,
        )

    async def _serve_from_recording(self, owner: Any, session_id: str) -> None:
        index = self._started
        self._started += 1
        state = self._state()
        get_current_trace().set_metadata({DIVERGED: state["diverged"]})
        recordings = self._recordings()
        if self._linked is not None:
            state[RECORDING_TRACE_KEY] = self._linked
        recorded = recordings[index] if index < len(recordings) else None
        report: dict[str, Any] = {
            "sessionId": session_id,
            "recordedSessionId": recorded.session_id if recorded else None,
            "refusedRequests": [],
            "released": False,
        }
        state["sessions"].append(report)
        target = _ReplaySession(
            weakref.ref(owner),
            session_id,
            recorded or _RecordedSession(""),
            report,
        )
        self._sessions.append(target)
        try:
            self._check_recorded(index, recordings, recorded)
            await self._load_kept_on_steps(index, target.recorded)
            await self._open(target)
            target.serving = True
        except BrowserbaseNotRecordedError:
            await self._release(target)
            raise
        except Exception as error:
            await self._release(target)
            raise _not_recorded(
                f"Bitfab could not put Browserbase session {session_id} on its "
                f"recording ({self._describe(error)}), so it asked Browserbase to "
                "release the session before any call used it. Check the Browserbase API key and that "
                "Browserbase is up, then run the replay again."
            ) from error
        except BaseException:
            await self._release(target)
            raise

    def _check_recorded(
        self,
        index: int,
        recordings: list[_RecordedSession],
        recorded: _RecordedSession | None,
    ) -> None:
        if recorded is None:
            raise refuse(
                BrowserbaseNotRecordedError(
                    f"This run started Browserbase session {index + 1}, and "
                    f"{self._recorded_on} recorded {len(recordings)}, so there is no "
                    "recording to serve its pages from and the live site is never "
                    "used. Record the turn with "
                    'Bitfab(sandboxes={"browserbase": "recorded"}), replay a '
                    "trace that opens as many sessions, or turn the sandbox off "
                    'for this replay with sandboxes={"browserbase": False}.'
                )
            )
        missing = recorded.missing_web_data()
        if missing is not None:
            raise refuse(
                BrowserbaseNotRecordedError(
                    f"Browserbase session {index + 1} of {self._recorded_on} was "
                    f"recorded without its responses, so it cannot be replayed: "
                    f"{missing}."
                )
            )

    async def _load_kept_on_steps(self, index: int, recorded: _RecordedSession) -> None:
        async def loaded(step: dict[str, Any]) -> dict[str, Any]:
            kept_on = step.get(KEPT_ON)
            if kept_on is None:
                return step
            return {
                **step,
                "webData": await asyncio.to_thread(self._kept_web_data, kept_on),
            }

        try:
            recorded.steps = await asyncio.gather(*map(loaded, recorded.steps))
        except Exception as error:
            raise refuse(
                BrowserbaseNotRecordedError(
                    f"Browserbase session {index + 1} of {self._recorded_on} keeps "
                    "its responses on the traces of its steps, and one could not "
                    f"be read ({type(error).__name__}: {error}), so the session "
                    "cannot be replayed."
                )
            ) from error

    def _kept_web_data(self, kept_on: dict[str, str]) -> dict[str, Any]:
        span = self._session.client.http_client.get_span_raw(
            kept_on["spanId"], replay_view=True, source_trace_id=kept_on["traceId"]
        )
        span_data = (span.get("rawData") or {}).get("span_data") or {}
        web_data = (extract_integration_fixtures(span_data) or {}).get(kept_on["name"])
        if not isinstance(web_data, dict):
            raise LookupError("the step's trace has no web data")
        return web_data

    def _hashes(self, web_data: dict[str, Any]) -> tuple[bytes | None, bool]:
        recorded = web_data.pop("requestHashKeys", [])
        key = self._body_key(recorded)
        if not recorded or (key is not None and recorded == [body_key_id(key)]):
            return key, False
        warn_once(
            "browserbase-sandbox-request-body-key-differs",
            "this turn's request bodies were hashed with a key this replay does "
            "not have, so their hashes are ignored and requests to the same "
            "address are answered in the order they were recorded. Pass the "
            "request_body_key the recording used to match them by body.",
        )
        get_current_trace().set_metadata({"browserbase.request_hash_ignored": True})
        return key, True

    async def _open(self, target: _ReplaySession) -> None:
        target.loop = asyncio.get_running_loop()
        url = _connect_url(
            await _without_blocking(_sessions(self.options).retrieve, target.session_id)
        )
        web_data = target.recorded.web_data()
        key, ignores_hashes = self._hashes(web_data)
        target.browser = SessionReplayBrowser(
            web_data,
            _without_browser_keys,
            key,
            ignores_hashes=ignores_hashes,
            max_listed=MAX_REFUSED_LISTED,
            on_lost=functools.partial(self._when_lost, target),
        )
        await asyncio.wrap_future(
            on_browser_loop(asyncio.wait_for(target.browser.open(url), OPEN_SECONDS))
        )

    def _when_lost(self, target: _ReplaySession, what_happened: str) -> None:
        target.lost = BrowserbaseNotRecordedError(
            f"The connection that keeps Browserbase session {target.session_id} on "
            f"its recording {what_happened}, so its pages may have been able to "
            "reach the live site. Bitfab asked Browserbase to release the session at "
            "once and failed this replay item. Check for anything the page could "
            "have changed on the live site, then run the replay again."
        )
        self._session.fail(target.lost)
        self._begin_release(target)

    async def _settled(self, target: _ReplaySession) -> None:
        if target.browser is not None:
            with contextlib.suppress(Exception):
                await asyncio.wrap_future(on_browser_loop(target.browser.settle()))
            await target.check()

    def _list_refused(self, target: _ReplaySession) -> None:
        browser = target.browser
        if browser is None:
            return
        refused = list(browser.unrecorded[target.listed :])
        target.listed += len(refused)
        if not refused:
            return
        target.report["refusedRequests"].extend(refused)
        self._state()["diverged"] = True
        get_current_span().add_context({"browser": {"refusedRequests": refused}})
        get_current_trace().set_metadata({DIVERGED: True})

    def _begin_release(self, target: _ReplaySession) -> concurrent.futures.Future[None]:
        with target.lock:
            if target.release is None:
                target.release = on_browser_loop(self._release_now(target))
            return target.release

    async def _release(self, target: _ReplaySession) -> None:
        await asyncio.shield(asyncio.wrap_future(self._begin_release(target)))

    async def _release_now(self, target: _ReplaySession) -> None:
        browser = target.browser
        if browser is not None:
            browser.expect_close()
        try:
            await asyncio.wait_for(self._request_release(target), RELEASE_SECONDS)
        except Exception as error:
            warn_once(
                f"browserbase-sandbox-release-failed:{target.session_id}",
                f"could not release Browserbase session {target.session_id} "
                f"({self._describe(error)}). It ends on its own when it times out.",
            )
            return
        target.report["released"] = True
        if browser is not None:
            with contextlib.suppress(Exception):
                await asyncio.wait_for(browser.close(), RELEASE_SECONDS)

    async def _request_release(self, target: _ReplaySession) -> None:
        waits = iter(RELEASE_AGAIN_AFTER_SECONDS if target.lost is not None else ())
        while True:
            try:
                await self._send_release(target)
                return
            except Exception:
                wait = next(waits, None)
                if wait is None:
                    raise
            await asyncio.sleep(wait)

    async def _send_release(self, target: _ReplaySession) -> None:
        update = _sessions(self.options).update
        sending = _without_blocking(update, target.session_id, status="REQUEST_RELEASE")
        if inspect.iscoroutinefunction(update):
            await _on_loop(target.loop, sending)
        else:
            await sending

    async def release_all(self) -> None:
        for target in self._sessions:
            if target.is_open:
                await target.check()
            await self._release(target)
