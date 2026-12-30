from __future__ import annotations

import asyncio
import concurrent.futures
import contextlib
import dataclasses
import functools
import importlib
import inspect
import json
import re
import threading
import time
import uuid
import weakref
from collections.abc import (
    AsyncIterator,
    Awaitable,
    Callable,
    Collection,
    Coroutine,
    Iterator,
    Mapping,
)
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, NoReturn, TypeVar, Union

from bitfab import subtree
from bitfab.browserbase_api import BrowserbaseSessions
from bitfab.browserbase_cdp import on_browser_loop
from bitfab.browserbase_recorded_browser import Answers, RecordedBrowser
from bitfab.browserbase_recorder import BrowserRecorder, StepRecord, StepStart
from bitfab.browserbase_replay import ReplayBrowser
from bitfab.browserbase_sandbox import (
    SPAN_PREFIX,
    calling_browserbase,
    captured_step,
    owner_of,
    seed_serves_recording,
    through_sandbox,
)
from bitfab.browserbase_session_limit import (
    when_a_session_is_free,
    when_a_session_is_free_async,
)
from bitfab.browserbase_web_data import (
    KeepsBody,
    body_filter,
    body_key,
    body_key_id,
    domain_names,
)
from bitfab.client import (
    CurrentSpan,
    _active_span_context,
    _active_trace_function_key,
    _trace_root_span_context,
    get_current_span,
    get_current_trace,
)
from bitfab.constants import INTEGRATION_FIXTURES_KEY, _replay_context
from bitfab.integration_fixture import (
    create_integration_fixture_context,
    has_integration_fixture,
)
from bitfab.mock_matching import MATCHER
from bitfab.redact_text import (
    RedactedError,
    never_raising_redact,
    redacted_error,
    redacted_value,
    takes_two,
)
from bitfab.serialize import deserialize_value, serialize_value
from bitfab.service_calls import ServiceCallHeldBackError, refuse
from bitfab.warn_once import warn_once

INSTRUMENTATION = "browserbase"
CONNECT_SECONDS = 10.0
STEP_CAPTURE_SECONDS = 8.0
REPLAY_OPEN_SECONDS = 90.0
MAX_FAILED_CONNECTIONS = 2
MAX_REPLAY_CONTEXT_BYTES = 10_000
_HANDLE = "_bitfab_browserbase"
_REGEX_KEY = "bitfabRegex"
_LOCATOR_KEY = "bitfabLocator"
_CLASS_KEY = "bitfabClass"
_BROWSER_KEY = re.compile(
    r"((?:signingKey|apiKey|browserbaseApiKey)(?:=|%3D|[\\\"]+\s*:\s*[\\\"]+))"
    r"[^&\s\"'\\<>]+",
    re.IGNORECASE,
)
_SESSION_ID = re.compile(r'\\?"sessionId\\?"\s*:\s*\\?"([^"\\]+)')

_READ_STEPS = frozenset(
    {
        "observe",
        "extract",
        "screenshot",
        "inner_text",
        "text_content",
        "all_inner_texts",
        "all_text_contents",
        "all",
        "wait_for",
        "wait_for_selector",
        "wait_for_function",
        "wait_for_load_state",
        "wait_for_url",
    }
)
_ACTION_STEPS = frozenset(
    {
        "goto",
        "navigate",
        "reload",
        "go_back",
        "go_forward",
        "click",
        "dblclick",
        "tap",
        "fill",
        "clear",
        "type",
        "press",
        "press_sequentially",
        "insert_text",
        "wheel",
        "scroll",
        "scroll_to",
        "key_press",
        "send_click_event",
        "check",
        "uncheck",
        "set_checked",
        "select_option",
        "set_input_files",
        "hover",
        "drag_to",
        "drag_and_drop",
        "evaluate",
    }
)
_PAGE_STEPS = (_READ_STEPS | _ACTION_STEPS) - {"observe", "extract", "navigate"}
_STAGEHAND_STEPS = frozenset({"act", "observe", "extract", "execute", "navigate"})
_LOCATOR_METHODS = frozenset(
    {
        "locator",
        "frame_locator",
        "get_by_alt_text",
        "get_by_label",
        "get_by_placeholder",
        "get_by_role",
        "get_by_test_id",
        "get_by_text",
        "get_by_title",
        "filter",
        "first",
        "last",
        "nth",
        "and_",
        "or_",
    }
)
_LOCATOR_PROPERTIES = frozenset(
    {"first", "last", "owner", "content_frame", "mouse", "keyboard", "touchscreen"}
)
_SESSION_TOOLS = frozenset({"start", "end"})
_ANSWERED_TOOLS = "browserbase_answered_tools"
_NOT_RECORDED = object()
_CLOSING_METHODS = frozenset({"end", "close", "cleanup"})
_CONNECT_URL_NAMES = ("connect_url", "connectUrl")
_SKIPPED_BECAUSE = {
    "should_record": "should_record returned False for it",
    "connecting": (
        "the connection that records the page was still opening when "
        "capture_timeout ran out"
    ),
    "timeout": "reading the page took longer than capture_timeout allowed",
    "unreadable": "the page could not be read",
}
MAX_ANSWER_SHOWN = 300
MARKER_SECONDS = 10.0
MARKER_ATTEMPTS = 3
_SESSION_ID_NAMES = ("id", "session_id", "sessionId")

T = TypeVar("T")
Call = Callable[[], Any]
_inside_step: ContextVar[bool] = ContextVar("bitfab_inside_browser_step", default=False)
_tool_call_from: ContextVar[_Handle | None] = ContextVar(
    "bitfab_browserbase_tool_call_from", default=None
)
_replay_starts: ContextVar[_ReplayStarts | None] = ContextVar(
    "bitfab_browserbase_replay_starts", default=None
)


@dataclass(frozen=True)
class BrowserbaseStepContext:
    """The Browserbase step a callback is working for.

    Passed to ``redact`` (when it takes two arguments), ``metadata`` (when it
    is a callable), and ``should_record``. Each runs on whichever thread
    reads the step, the SDK's own browser thread included, so read which
    trace a call belongs to from here rather than from
    ``get_current_trace()``.

    A request body the page sends is redacted with the context of the step
    it was recorded for, then kept as a hash so a scenario run can tell which
    recorded answer to give it. A scenario run hashes the body its step sends
    with the original step's context. The step runs again on the
    arguments as ``redact`` left them, so a ``redact`` that blanks a secret
    from the step's arguments and from the body the same way gives both the
    same hash.

    Attributes:
        step: The step's name, such as ``"goto"`` or an MCP tool's name.
        arguments: The step's arguments as your code passed them, before
            ``redact``.
        session_id: The Browserbase session the step works in, when known.
        trace_id: The trace the step was called from, such as your agent's,
            or None when it was called outside any trace.
        step_trace_id: The step's own trace. None while the step's arguments
            are redacted, which happens before that trace starts, and for
            the results of an MCP server's ``start`` and ``end`` tools,
            which are kept on the trace they were called from. Equal to
            ``trace_id`` when the step joins the trace it was called from,
            as it does inside a trace of the same key or a scenario run.
        replay_context: The ``replay_context`` the step's browser, MCP
            server, or ``step()`` call was given, or None. In a scenario run it is
            the one the step was recorded with, as ``redact`` left it, which
            makes it the place to keep what scopes a run's secrets: unlike
            ``trace_id``, it is the same when the step is recorded and when
            it is run again.
    """

    step: str
    arguments: Mapping[str, Any] = field(default_factory=dict)
    session_id: str | None = None
    trace_id: str | None = None
    step_trace_id: str | None = None
    replay_context: Mapping[str, Any] | None = None


Redact = Callable[[str, BrowserbaseStepContext], str]
StepMetadata = Union[
    Mapping[str, Any], Callable[[BrowserbaseStepContext], Mapping[str, Any]]
]


# Traces recorded before request body hashes were keyed hashed each body
# redacted with this empty context, so their replays hash it the same way.
_UNKEYED_HASH_CONTEXT = BrowserbaseStepContext(step="")


def web_data_fixture_name(trace_function_key: str) -> str:
    return f"browserbase-step:{trace_function_key}"


def replay_context_fixture_name(trace_function_key: str) -> str:
    return f"browserbase-replay-context:{trace_function_key}"


def _current_trace_id() -> str | None:
    active = _active_span_context()
    return active["trace_id"] if active is not None else None


def _session_tool_fixture_name(trace_function_key: str, tool: str, index: int) -> str:
    return f"browserbase-{tool}:{trace_function_key}:{index}"


def _field(value: Any, *names: str) -> Any:
    for name in names:
        found = (
            value.get(name)
            if isinstance(value, Mapping)
            else getattr(value, name, None)
        )
        if found is not None:
            return found
    return None


@contextlib.contextmanager
def _running_a_step() -> Iterator[None]:
    token = _inside_step.set(True)
    try:
        yield
    finally:
        _inside_step.reset(token)


def _encoded(value: Any) -> Any:
    if isinstance(value, re.Pattern):
        return {_REGEX_KEY: value.pattern, "flags": value.flags}
    handle = getattr(value, "__dict__", {}).get(_HANDLE)
    if handle is not None:
        return {_LOCATOR_KEY: handle.path}
    if _kind(value) == "page":
        return {_LOCATOR_KEY: []}
    if isinstance(value, type):
        return {_CLASS_KEY: f"{value.__module__}:{value.__qualname__}"}
    if isinstance(value, Mapping):
        return {key: _encoded(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_encoded(item) for item in value]
    return value


def _decoded(value: Any, page: Any) -> Any:
    if isinstance(value, Mapping):
        if _REGEX_KEY in value:
            return re.compile(value[_REGEX_KEY], value.get("flags") or 0)
        if _LOCATOR_KEY in value:
            return _resolved(page, value[_LOCATOR_KEY])
        if _CLASS_KEY in value:
            return _imported(value[_CLASS_KEY])
        return {key: _decoded(item, page) for key, item in value.items()}
    if isinstance(value, list):
        return [_decoded(item, page) for item in value]
    return value


def _imported(name: str) -> Any:
    module, _, path = name.partition(":")
    try:
        return functools.reduce(
            getattr, path.split("."), importlib.import_module(module)
        )
    except (ImportError, AttributeError) as error:
        raise RuntimeError(
            f"The recorded step was given the class {path} from {module}, which "
            "cannot be imported here. Define it at the top level of a module so "
            "a scenario run can find it."
        ) from error


def _resolved(page: Any, path: list[dict[str, Any]]) -> Any:
    found = page
    for part in path:
        member = getattr(found, part["name"])
        if "args" in part or "kwargs" in part:
            member = member(
                *_decoded(part.get("args") or [], page),
                **_decoded(part.get("kwargs") or {}, page),
            )
        found = member
    return found


def _without_browser_keys(text: str) -> str:
    return _BROWSER_KEY.sub(r"\1[removed]", text)


def _text_bytes(value: Any) -> int:
    if isinstance(value, str):
        return len(value)
    if isinstance(value, Mapping):
        return sum(_text_bytes(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return sum(_text_bytes(item) for item in value)
    if hasattr(type(value), "model_fields") or dataclasses.is_dataclass(value):
        return _text_bytes(getattr(value, "__dict__", {}))
    return 0


def _call_record(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
    return {
        **({"args": _encoded(args)} if args else {}),
        **({"kwargs": _encoded(kwargs)} if kwargs else {}),
    }


def _without_browser_objects(result: Any) -> Any:
    kind = type(result)
    if kind.__name__ == "Response" and kind.__module__.startswith("playwright."):
        return {"url": result.url, "status": result.status}
    return result


def _result_text(result: Any) -> str:
    content = getattr(result, "content", None)
    if not isinstance(content, list):
        return ""
    return "\n".join(str(getattr(item, "text", "") or "") for item in content)


def _reports_failure(result: Any) -> bool:
    if _field(result, "isError", "is_error") is True:
        return True
    data = _field(result, "data")
    outcome = _field(data, "result") if data is not None else None
    return _field(outcome if outcome is not None else result, "success") is False


async def _awaited(value: Any) -> Any:
    return await value if inspect.isawaitable(value) else value


async def _without_blocking(work: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    if inspect.iscoroutinefunction(work):
        return await work(*args, **kwargs)
    return await _awaited(await asyncio.to_thread(work, *args, **kwargs))


_connections = concurrent.futures.ThreadPoolExecutor(
    max_workers=4, thread_name_prefix="bitfab-browserbase-connect"
)


@dataclass
class _Browser:
    integration: BitfabBrowserbaseIntegration
    session_id: str | None
    connect_url: str | None
    recorder: BrowserRecorder | None = None
    failed_connections: int = 0
    ended: bool = False
    connecting: concurrent.futures.Future[None] | None = None
    opening: asyncio.Task[None] | concurrent.futures.Future[None] | None = None
    lock: threading.Lock = field(default_factory=threading.Lock)
    generation: int = 0

    def follow(self, session_id: str | None) -> None:
        if not session_id or (session_id == self.session_id and not self.ended):
            return
        self.stop()
        self.session_id = session_id
        self.connect_url = None
        self.failed_connections = 0
        self.ended = False

    def stop(self) -> None:
        self.ended = True
        self.generation += 1
        connecting, self.connecting = self.connecting, None
        if connecting is not None:
            connecting.cancel()
        opening, self.opening = self.opening, None
        if isinstance(opening, asyncio.Task) and not opening.done():
            with contextlib.suppress(RuntimeError):
                opening.get_loop().call_soon_threadsafe(opening.cancel)
        self.disconnect()

    def disconnect(self) -> None:
        recorder, self.recorder = self.recorder, None
        if recorder is not None:
            on_browser_loop(recorder.close())

    @property
    def is_connected(self) -> bool:
        return self.recorder is not None and self.recorder.connected

    @property
    def still_opening(self) -> bool:
        return self.opening is not None and not self.opening.done()

    @property
    def _unreachable(self) -> bool:
        return (
            self.ended
            or self.failed_connections >= MAX_FAILED_CONNECTIONS
            or (self.connect_url is None and self.session_id is None)
        )

    def _connecting(self) -> concurrent.futures.Future[None]:
        assert self.connect_url is not None
        if self.connecting is None or self.connecting.done():
            integration = self.integration
            self.recorder = BrowserRecorder(
                self.session_id,
                None,
                integration._keeps_body,
                integration._request_body_key(),
            )
            self.connecting = on_browser_loop(self.recorder.connect(self.connect_url))
        return self.connecting

    def _could_not_connect(self, error: BaseException, generation: int) -> None:
        if generation != self.generation:
            return
        self.failed_connections += 1
        connecting, self.connecting = self.connecting, None
        if connecting is not None:
            connecting.cancel()
        recorder, self.recorder = self.recorder, None
        if recorder is not None:
            on_browser_loop(recorder.close())
        warn_once(
            f"browserbase-not-connected:{self.integration._trace_function_key}",
            "could not connect to a Browserbase session to record its web data "
            f"({type(error).__name__}: {error}). Its steps are still recorded, "
            "without the page, so they cannot be run again.",
        )

    async def _open(self) -> None:
        session_id, generation = self.session_id, self.generation
        try:
            if self.connect_url is None:
                sessions = self.integration._browserbase().sessions
                connect_url = _connect_url(
                    await _without_blocking(sessions.retrieve, session_id)
                )
                if self.ended or generation != self.generation:
                    return
                self.connect_url = connect_url
            await asyncio.wait_for(
                asyncio.shield(asyncio.wrap_future(self._connecting())),
                CONNECT_SECONDS,
            )
        except Exception as error:
            self._could_not_connect(error, generation)

    def _open_sync(self) -> None:
        session_id, generation = self.session_id, self.generation
        try:
            if self.connect_url is None:
                connect_url = _connect_url(
                    _sync_answer(
                        self.integration._browserbase().sessions.retrieve(session_id)
                    )
                )
                if self.ended or generation != self.generation:
                    return
                self.connect_url = connect_url
            self._connecting().result(CONNECT_SECONDS)
        except Exception as error:
            self._could_not_connect(error, generation)

    async def connected(self, wait: float | None = None) -> BrowserRecorder | None:
        if self.is_connected:
            return self.recorder
        if self._unreachable:
            return None
        if wait is None:
            await self._open()
            return self.recorder
        loop = asyncio.get_running_loop()
        with self.lock:
            opening = self.opening
            if not (
                isinstance(opening, asyncio.Task)
                and not opening.done()
                and opening.get_loop() is loop
            ):
                opening = self.opening = loop.create_task(self._open())
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(asyncio.shield(opening), wait)
        return self.recorder if self.is_connected else None

    def connected_sync(self, wait: float | None = None) -> BrowserRecorder | None:
        if self.is_connected:
            return self.recorder
        if self._unreachable:
            return None
        if wait is None:
            self._open_sync()
            return self.recorder
        with self.lock:
            opening = self.opening
            if not (
                isinstance(opening, concurrent.futures.Future) and not opening.done()
            ):
                opening = self.opening = _connections.submit(self._open_sync)
        with contextlib.suppress(concurrent.futures.TimeoutError):
            opening.result(wait)
        return self.recorder if self.is_connected else None


def _connect_url(session: Any) -> str:
    url = _field(session, *_CONNECT_URL_NAMES)
    if not isinstance(url, str):
        raise RuntimeError("Browserbase gave no connect URL for this session.")
    return url


def _sync_answer(answer: Any) -> Any:
    if inspect.isawaitable(answer):
        if inspect.iscoroutine(answer):
            answer.close()
        raise RuntimeError(
            "This browser code is sync, so pass browserbase_client a "
            "browserbase.Browserbase client, not AsyncBrowserbase."
        )
    return answer


@dataclass
class _Handle:
    browser: _Browser
    path: list[dict[str, Any]] = field(default_factory=list)
    page: Any = None
    replay_context: dict[str, Any] | None = None

    def at(self, part: dict[str, Any], made: Any) -> Any:
        return _instrument_object(
            made,
            _Handle(self.browser, [*self.path, part], self.page, self.replay_context),
        )

    @property
    def page_url(self) -> str | None:
        url = getattr(self.page, "url", None)
        return url if isinstance(url, str) else None


def _method_step(step: str, original: Callable[..., Any]) -> Callable[..., Any]:
    if inspect.iscoroutinefunction(original):

        @functools.wraps(original)
        async def run_async(self: Any, *args: Any, **kwargs: Any) -> Any:
            handle: _Handle = self.__dict__[_HANDLE]
            return await handle.browser.integration._step_async(
                handle,
                step,
                _method_arguments(handle, args, kwargs),
                lambda: original(self, *args, **kwargs),
            )

        return run_async

    @functools.wraps(original)
    def run(self: Any, *args: Any, **kwargs: Any) -> Any:
        handle: _Handle = self.__dict__[_HANDLE]
        return handle.browser.integration._step_sync(
            handle,
            step,
            _method_arguments(handle, args, kwargs),
            lambda: original(self, *args, **kwargs),
        )

    return run


def _method_arguments(
    handle: _Handle, args: tuple[Any, ...], kwargs: dict[str, Any]
) -> dict[str, Any]:
    return {
        **({"on": handle.path} if handle.path else {}),
        **_call_record(args, kwargs),
    }


def _locator_method(name: str, original: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(original)
    def find(self: Any, *args: Any, **kwargs: Any) -> Any:
        part = {"name": name, "args": _encoded(args), "kwargs": _encoded(kwargs)}
        return self.__dict__[_HANDLE].at(part, original(self, *args, **kwargs))

    return find


def _list_method(original: Callable[..., Any]) -> Callable[..., Any]:
    if inspect.iscoroutinefunction(original):

        @functools.wraps(original)
        async def list_async(self: Any) -> list[Any]:
            handle: _Handle = self.__dict__[_HANDLE]
            found = await handle.browser.integration._step_async(
                handle, "all", _method_arguments(handle, (), {}), self.count
            )
            return [self.nth(index) for index in range(found)]

        return list_async

    @functools.wraps(original)
    def list_found(self: Any) -> list[Any]:
        handle: _Handle = self.__dict__[_HANDLE]
        found = handle.browser.integration._step_sync(
            handle, "all", _method_arguments(handle, (), {}), self.count
        )
        return [self.nth(index) for index in range(found)]

    return list_found


def _locator_property(name: str, original: property) -> property:
    def find(self: Any) -> Any:
        assert original.fget is not None
        return self.__dict__[_HANDLE].at({"name": name}, original.fget(self))

    return property(find, doc=original.__doc__)


def _closing_method(original: Callable[..., Any]) -> Callable[..., Any]:
    if inspect.iscoroutinefunction(original):

        @functools.wraps(original)
        async def end_async(self: Any, *args: Any, **kwargs: Any) -> Any:
            self.__dict__[_HANDLE].browser.disconnect()
            return await original(self, *args, **kwargs)

        return end_async

    @functools.wraps(original)
    def end(self: Any, *args: Any, **kwargs: Any) -> Any:
        self.__dict__[_HANDLE].browser.disconnect()
        return original(self, *args, **kwargs)

    return end


@dataclass
class _ReplayStarts:
    session_id: str
    attached: bool | None = None

    def note(self, result: Any) -> None:
        found = _SESSION_ID.search(_result_text(result))
        if _reports_failure(result):
            self.attached = False
        elif found is not None:
            self.attached = found.group(1) == self.session_id


async def _noting_start(
    name: str, arguments: Any, call: Callable[[], Awaitable[Any]]
) -> Any:
    starts = _replay_starts.get()
    if (
        starts is None
        or name != "start"
        or _field(arguments or {}, "sessionId") != starts.session_id
    ):
        return await call()
    starts.attached = False
    result = await call()
    starts.attached = None
    starts.note(result)
    return result


async def _tool_call(
    handle: _Handle, name: str, arguments: Any, call: Callable[[], Any]
) -> Any:
    return await _noting_start(
        name,
        arguments,
        lambda: through_sandbox(
            handle.browser.integration,
            owner_of(handle.browser),
            name,
            dict(arguments or {}),
            lambda: _integration_tool_call(handle, name, arguments, call),
            handle.replay_context,
        ),
    )


async def _integration_tool_call(
    handle: _Handle, name: str, arguments: Any, call: Callable[[], Any]
) -> Any:
    given = _field(arguments or {}, "sessionId")
    integration = handle.browser.integration
    if name not in _SESSION_TOOLS:
        handle.browser.follow(given)
        return await integration._step_async(handle, name, dict(arguments or {}), call)
    if name == "end":
        handle.browser.stop()
    recorded = integration._recorded_session_tool(name)
    if recorded is not _NOT_RECORDED:
        return recorded
    result = await call()
    integration._record_session_tool(name, arguments, result, handle.replay_context)
    if name == "start" and not _inside_step.get() and not _reports_failure(result):
        found = _SESSION_ID.search(_result_text(result))
        handle.browser.follow(found.group(1) if found else given)
        if integration._records():
            await handle.browser.connected(
                None if integration._capture_timeout is None else 0.0
            )
    return result


def _tool_method(original: Callable[..., Awaitable[Any]]) -> Callable[..., Any]:
    signature = inspect.signature(original)
    _, name_parameter, arguments_parameter = list(signature.parameters)[:3]

    @functools.wraps(original)
    async def call_tool(self: Any, *args: Any, **kwargs: Any) -> Any:
        handle: _Handle = self.__dict__[_HANDLE]
        if _uses_client_session(self):
            token = _tool_call_from.set(_tool_call_from.get() or handle)
            try:
                return await original(self, *args, **kwargs)
            finally:
                _tool_call_from.reset(token)
        given_arguments = signature.bind(self, *args, **kwargs).arguments
        return await _tool_call(
            handle,
            given_arguments[name_parameter],
            given_arguments.get(arguments_parameter),
            lambda: original(self, *args, **kwargs),
        )

    return call_tool


def _client_session_class() -> type | None:
    try:
        from mcp import ClientSession
    except ImportError:
        return None
    return ClientSession


def _uses_client_session(target: Any) -> bool:
    session_class = _client_session_class()
    if session_class is None:
        return False
    if isinstance(target, session_class):
        return True
    session = getattr(target, "__dict__", {}).get("session", _NOT_RECORDED)
    return session is None or isinstance(session, session_class)


def _record_client_session_calls() -> None:
    session_class = _client_session_class()
    if session_class is None or "_bitfab_records" in session_class.__dict__:
        return
    original = session_class.call_tool
    signature = inspect.signature(original)
    _, name_parameter, arguments_parameter = list(signature.parameters)[:3]

    @functools.wraps(original)
    async def call_tool(self: Any, *args: Any, **kwargs: Any) -> Any:
        handle = _tool_call_from.get()
        if handle is None and _replay_starts.get() is None:
            return await original(self, *args, **kwargs)
        given_arguments = signature.bind(self, *args, **kwargs).arguments
        if handle is None:
            return await _noting_start(
                given_arguments[name_parameter],
                given_arguments.get(arguments_parameter),
                lambda: original(self, *args, **kwargs),
            )
        token = _tool_call_from.set(None)
        try:
            return await _tool_call(
                handle,
                given_arguments[name_parameter],
                given_arguments.get(arguments_parameter),
                lambda: original(self, *args, **kwargs),
            )
        finally:
            _tool_call_from.reset(token)

    session_class.call_tool = call_tool
    session_class._bitfab_records = True


class BrowserbaseMcpServer:
    """An MCP server whose Browserbase tool calls are recorded as steps.

    What :meth:`BitfabBrowserbaseIntegration.wrap_mcp_server` returns. It
    leaves your server object as it was and forwards everything to it:
    ``call_tool`` records the call as a step, as :meth:`instrument` does, and
    every other attribute and method is your server's own, and ``cleanup``,
    when your server has one, stops recording before it runs. Use it as your
    server, ``async with`` included.
    """

    def __init__(self, server: Any, handle: _Handle) -> None:
        self.__dict__["_server"] = server
        self.__dict__[_HANDLE] = handle
        self.__dict__["_signature"] = inspect.signature(server.call_tool)

    @property
    def server(self) -> Any:
        """The server this wraps, unchanged."""
        return self.__dict__["_server"]

    async def call_tool(self, *args: Any, **kwargs: Any) -> Any:
        """Call a tool on the wrapped server, recorded as a Browserbase step.

        Takes the same arguments as the wrapped server's ``call_tool``.
        """
        server = self.server
        handle: _Handle = self.__dict__[_HANDLE]
        if _uses_client_session(server):
            token = _tool_call_from.set(_tool_call_from.get() or handle)
            try:
                return await server.call_tool(*args, **kwargs)
            finally:
                _tool_call_from.reset(token)
        signature: inspect.Signature = self.__dict__["_signature"]
        name_parameter, arguments_parameter = list(signature.parameters)[:2]
        given = signature.bind(*args, **kwargs).arguments
        return await _tool_call(
            handle,
            given[name_parameter],
            given.get(arguments_parameter),
            lambda: server.call_tool(*args, **kwargs),
        )

    async def _cleanup(self, *args: Any, **kwargs: Any) -> Any:
        self.__dict__[_HANDLE].browser.disconnect()
        return await _awaited(self.server.cleanup(*args, **kwargs))

    async def __aenter__(self) -> BrowserbaseMcpServer:
        await self.server.__aenter__()
        return self

    async def __aexit__(self, *exc_info: Any) -> Any:
        self.__dict__[_HANDLE].browser.disconnect()
        return await self.server.__aexit__(*exc_info)

    def __getattr__(self, name: str) -> Any:
        found = getattr(self.__dict__["_server"], name)
        if name == "cleanup":
            return self._cleanup
        return found


_instrumented_types: dict[tuple[type, str], type] = {}


def _kind(target: Any) -> str | None:
    if callable(getattr(target, "call_tool", None)):
        return "mcp"
    if callable(getattr(target, "act", None)) and callable(
        getattr(target, "extract", None)
    ):
        return "stagehand"
    if callable(getattr(target, "goto", None)):
        return "page"
    return None


def _overrides(cls: type, kind: str) -> dict[str, Any]:
    made: dict[str, Any] = {}
    steps = _STAGEHAND_STEPS if kind == "stagehand" else _PAGE_STEPS
    for name in dir(cls):
        original = getattr(cls, name, None)
        if kind == "mcp":
            if name == "call_tool":
                made[name] = _tool_method(original)
            elif name == "cleanup":
                made[name] = _closing_method(original)
            continue
        if name == "all":
            if kind == "page" and hasattr(cls, "count") and hasattr(cls, "nth"):
                made[name] = _list_method(original)
        elif name in steps and callable(original):
            made[name] = _method_step(name, original)
        elif kind == "stagehand" and name in _CLOSING_METHODS and callable(original):
            made[name] = _closing_method(original)
        elif kind == "page" and name in _LOCATOR_METHODS and callable(original):
            made[name] = _locator_method(name, original)
        elif (
            kind == "page"
            and name in _LOCATOR_PROPERTIES
            and isinstance(original, property)
        ):
            made[name] = _locator_property(name, original)
    return made


def _instrument_object(target: Any, handle: _Handle, kind: str = "page") -> Any:
    cls = type(target)
    made = _instrumented_types.get((cls, kind))
    if made is None:
        made = type(
            cls.__name__,
            (cls,),
            {**_overrides(cls, kind), "__module__": cls.__module__},
        )
        made.__qualname__ = cls.__qualname__
        _instrumented_types[(cls, kind)] = made
    if _HANDLE not in target.__dict__:
        target.__class__ = made
    target.__dict__[_HANDLE] = handle
    return target


def _with_session_id(value: Any, recorded: str | None, session_id: str | None) -> Any:
    if recorded is None or session_id is None:
        return value
    if isinstance(value, Mapping):
        return {
            key: _with_session_id(item, recorded, session_id)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_with_session_id(item, recorded, session_id) for item in value]
    return session_id if value == recorded else value


async def _run_stagehand_step(
    stagehand: Any, step: str, arguments: dict[str, Any]
) -> Any:
    page = await _stagehand_page(stagehand)
    target = stagehand if step in _STAGEHAND_STEPS else page
    return await _awaited(_run_on(target, page, step, arguments))


def _run_on(target: Any, page: Any, step: str, arguments: dict[str, Any]) -> Any:
    found = _resolved(target, arguments.get("on") or [])
    return getattr(found, "count" if step == "all" else step)(
        *_decoded(arguments.get("args") or [], page),
        **_decoded(arguments.get("kwargs") or {}, page),
    )


def _run_recorded_step(
    browser: Any, step: str, arguments: dict[str, Any], session: Any
) -> Any:
    kind = _kind(browser)
    if kind == "mcp":
        return browser.call_tool(
            step, {**arguments, "sessionId": _field(session, *_SESSION_ID_NAMES)}
        )
    if kind is None:
        raise TypeError(
            "build_browser must return the Playwright page, Stagehand session, or "
            f"MCP server your code drives, got {type(browser).__name__}."
        )
    if kind == "stagehand":
        return _run_stagehand_step(browser, step, arguments)
    return _run_on(browser, browser, step, arguments)


async def _stagehand_page(stagehand: Any) -> Any:
    page = _field(stagehand, "page")
    context = _field(_field(stagehand, "browser"), "context")
    if page is None and context is not None:
        page = (await _awaited(context.pages()))[0]
    return page


async def _sees_marker(browser: Any, kind: str, marker: str) -> bool | None:
    try:
        page = await _stagehand_page(browser) if kind == "stagehand" else browser
        if page is None:
            return None
        owner = _field(page, "page") or page
        return bool(await _awaited(owner.evaluate(f"'{marker}' in globalThis")))
    except Exception:
        return None


def _finished_now(work: Coroutine[Any, Any, T]) -> T | None:
    try:
        work.send(None)
    except StopIteration as done:
        return done.value
    work.close()
    return None


def _reported_attached(browser: Any, kind: str, starts: _ReplayStarts) -> bool | None:
    if kind == "mcp":
        return starts.attached
    if kind == "stagehand":
        reported = _field(_field(browser, "browser"), *_SESSION_ID_NAMES)
        return reported == starts.session_id if isinstance(reported, str) else None
    return None


async def _within_time(work: Awaitable[None]) -> bool:
    try:
        await asyncio.wait_for(work, MARKER_SECONDS)
    except Exception:
        return False
    return True


@contextlib.contextmanager
def _noting_starts(session: Any) -> Iterator[_ReplayStarts]:
    _record_client_session_calls()
    starts = _ReplayStarts(_field(session, *_SESSION_ID_NAMES))
    token = _replay_starts.set(starts)
    try:
        yield starts
    finally:
        _replay_starts.reset(token)


def _refuse_unattached(session_id: str, what_happened: str) -> NoReturn:
    raise RuntimeError(
        "The browser build_browser returned is not attached to the scenario run's "
        f"session {session_id}, {what_happened} Check that the call in "
        "build_browser that attaches it to the session succeeded. An MCP "
        "server's start tool can return its failure instead of raising it, and "
        "a page has to come from this session's connect URL."
    )


def _refuse_unreached(
    session_id: str, result: Any, redact: Callable[[str], str]
) -> NoReturn:
    said = redact(_result_text(result)).strip()[:MAX_ANSWER_SHOWN]
    answer = f' The step answered: "{said}".' if said else ""
    _refuse_unattached(
        session_id,
        "because the step finished without reaching that session, so it did not "
        f"use the recorded page.{answer}",
    )


async def _check_still_blocked(replay: ReplayBrowser, session_id: str) -> None:
    await replay.check()
    if replay.lost is None:
        return
    raise refuse(
        ServiceCallHeldBackError(
            f"The connection that keeps Browserbase session {session_id} on its "
            f"recording {replay.lost}, so its page may have been able to reach the "
            "live site. Bitfab asked Browserbase to release the session at once and "
            "failed this run. Check for anything the page could have changed on "
            "the live site, then run it again."
        )
    )


def _attached_or_refused(attached: bool | None, starts: _ReplayStarts) -> bool:
    if attached is False:
        _refuse_unattached(starts.session_id, "so the step was not run.")
    return attached is True


async def _check_attached(
    browser: Any, replay: ReplayBrowser, starts: _ReplayStarts
) -> bool:
    kind = _kind(browser)
    if kind is None:
        return False
    attached = _reported_attached(browser, kind, starts)
    if attached is None and kind != "mcp":
        for _ in range(MARKER_ATTEMPTS):
            attached = await _in_replay_session(browser, kind, replay)
            if attached is not False:
                break
    return _attached_or_refused(attached, starts)


async def _in_replay_session(
    browser: Any, kind: str, replay: ReplayBrowser
) -> bool | None:
    marker = f"bitfab_{uuid.uuid4().hex}"
    try:
        marked = await asyncio.wrap_future(
            on_browser_loop(_within_time(replay.mark_pages(marker)))
        )
        if not marked:
            return None
        return await asyncio.wait_for(
            _sees_marker(browser, kind, marker), MARKER_SECONDS
        )
    except asyncio.TimeoutError:
        return None
    finally:
        await asyncio.wrap_future(
            on_browser_loop(_within_time(replay.unmark_pages(marker)))
        )


def _check_attached_sync(
    browser: Any, replay: ReplayBrowser, starts: _ReplayStarts
) -> bool:
    kind = _kind(browser)
    if kind is None:
        return False
    attached = _reported_attached(browser, kind, starts)
    if attached is None and kind != "mcp":
        for _ in range(MARKER_ATTEMPTS):
            attached = _in_replay_session_sync(browser, kind, replay)
            if attached is not False:
                break
    return _attached_or_refused(attached, starts)


def _in_replay_session_sync(
    browser: Any, kind: str, replay: ReplayBrowser
) -> bool | None:
    marker = f"bitfab_{uuid.uuid4().hex}"
    try:
        if not on_browser_loop(_within_time(replay.mark_pages(marker))).result():
            return None
        return _finished_now(_sees_marker(browser, kind, marker))
    finally:
        on_browser_loop(_within_time(replay.unmark_pages(marker))).result()


def _replay_context_of(given: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if given is None:
        return None
    if not isinstance(given, Mapping):
        raise TypeError(f"replay_context takes a dict, got {type(given).__name__}.")
    try:
        encoded = json.dumps(dict(given))
    except (TypeError, ValueError) as error:
        raise TypeError(
            f"replay_context takes a dict of JSON values: {error}"
        ) from None
    if len(encoded.encode("utf-8")) > MAX_REPLAY_CONTEXT_BYTES:
        raise ValueError(
            f"replay_context is {len(encoded)} bytes of JSON, more than the "
            f"{MAX_REPLAY_CONTEXT_BYTES} it can hold. Keep only what a scenario run "
            "needs to set up the browser."
        )
    return json.loads(encoded)


def _built(build_browser: Callable[..., Any], session: Any, replay_context: Any) -> Any:
    if takes_two(build_browser):
        return build_browser(session, replay_context)
    return build_browser(session)


def _is_async_builder(build_browser: Callable[..., Any]) -> bool:
    built = inspect.unwrap(build_browser)
    return inspect.iscoroutinefunction(built) or inspect.isasyncgenfunction(built)


class BitfabBrowserbaseIntegration:
    """Experimental recording and running single steps again for Browserbase.

    This API may change before it is stable.
    """

    def __init__(
        self,
        *,
        client: Any,
        trace_function_key: str,
        browserbase_client: Any = None,
        mock_steps_on_replay: bool = False,
        trace_each_step: bool = False,
        redact: Callable[..., str] | None = None,
        metadata: StepMetadata | None = None,
        should_record: Callable[[BrowserbaseStepContext], bool] | None = None,
        capture_bodies_from: Collection[str] | None = None,
        skip_bodies_from: Collection[str] = (),
        capture_timeout: float | None = None,
        request_body_key: str | bytes | None = None,
    ) -> None:
        if request_body_key is not None and not isinstance(
            request_body_key, (str, bytes)
        ):
            raise TypeError("request_body_key takes a str or bytes.")
        if request_body_key is not None and not request_body_key:
            raise ValueError("request_body_key cannot be empty.")
        if capture_timeout is not None and capture_timeout < 0:
            raise ValueError("capture_timeout must be zero or more seconds.")
        if metadata is not None and not (
            callable(metadata) or isinstance(metadata, Mapping)
        ):
            raise TypeError("metadata takes a dict or a function that returns one.")
        self._client = client
        self._trace_function_key = trace_function_key
        self._browserbase_client = browserbase_client
        self._mock_steps_on_replay = mock_steps_on_replay
        self._trace_each_step = trace_each_step
        self._browsers: weakref.WeakValueDictionary[str, _Browser] = (
            weakref.WeakValueDictionary()
        )
        self._given_redact = redact
        self._own_redact: Redact | None = (
            never_raising_redact(redact, "browserbase") if redact is not None else None
        )
        self._metadata = metadata
        self._should_record = should_record
        self._keeps_body: KeepsBody | None = body_filter(
            None
            if capture_bodies_from is None
            else domain_names(capture_bodies_from, "capture_bodies_from"),
            domain_names(skip_bodies_from, "skip_bodies_from"),
        )
        self._capture_timeout = capture_timeout
        self._given_body_key = request_body_key

    @property
    def _keeps_objects(self) -> bool:
        return self._own_redact is None

    def _redact_for(self, context: BrowserbaseStepContext) -> Callable[[str], str]:
        own = self._own_redact
        if own is None:
            return _without_browser_keys
        return lambda text: own(_without_browser_keys(text), context)

    def _request_body_key(self) -> bytes | None:
        if self._given_body_key is None:
            return None
        return body_key(self._given_body_key)

    def instrument(
        self,
        browser: T,
        *,
        session: Any = None,
        replay_context: Mapping[str, Any] | None = None,
    ) -> T:
        """Trace what drives a Browserbase session and return the same object.

        Each step becomes one trace under this integration's key, with the
        step's name and arguments as its input and what it returned as its
        output. Its trace also holds the page before the step, the page's
        address and text after it, and every request of the step that failed.
        A step inside another trace shows up there too. Recording uses a
        connection of its own to the browser, closed when yours closes, and a
        step waits up to a second for the requests it started to finish. When
        that connection fails, your code runs as before and the step is
        recorded without the page.

        Args:
            browser: A Playwright page (async or sync), a Stagehand session, or
                an MCP server connected to Browserbase's hosted MCP server. On
                a page, its locators, ``mouse``, and ``keyboard`` are traced
                too. On an MCP server built on the official MCP client, a step
                is a call that reaches Browserbase: code of your own around
                the server's ``call_tool`` runs again during a scenario run. Record a
                browser call of your own with :meth:`step`.
            session: The Browserbase session ``browser`` drives: what
                ``browserbase.sessions.create()`` or ``retrieve()`` returned,
                or the session's ID, looked up with ``browserbase_client``.
                Leave it out for an MCP server, whose ``start`` tool names the
                session, and for a Stagehand session that knows its own
                (``stagehand.browser.session_id``).
            replay_context: A small dict (10,000 bytes of JSON at most) kept
                with each step this browser takes, such as the account or
                region your code opened the session for. A scenario run of one step
                hands it to ``run_step``'s ``build_browser`` beside the session,
                so the browser can be set up the same way. It passes through
                ``redact`` before it is recorded.

        Raises:
            TypeError: If ``browser`` is none of these, ``session`` is missing
                for a page or a Stagehand session that does not know its own,
                or ``replay_context`` is not a dict of JSON values.
            ValueError: If ``replay_context`` is larger than 10,000 bytes.
        """
        given_context = _replay_context_of(replay_context)
        if isinstance(browser, RecordedBrowser):
            return browser
        kind = _kind(browser)
        if kind is None:
            raise TypeError(
                "get_browserbase_integration().instrument() takes a Playwright "
                "page, a Stagehand session, or an MCP server, got "
                f"{type(browser).__name__}."
            )
        if session is None and kind == "stagehand":
            session = _field(browser, "browser")
        session_id = (
            session if isinstance(session, str) else _field(session, *_SESSION_ID_NAMES)
        )
        connect_url = _field(session, *_CONNECT_URL_NAMES)
        if kind != "mcp" and session_id is None and connect_url is None:
            raise TypeError(
                "instrument() needs the Browserbase session this browser is in: "
                "pass session=browserbase.sessions.create(...) or the session's ID."
            )
        existing = getattr(browser, "__dict__", {}).get(_HANDLE)
        if existing is not None:
            if given_context is not None:
                existing.replay_context = given_context
            return browser
        driven = self._driven_browser(session_id, connect_url)
        if kind == "mcp":
            _record_client_session_calls()
        if kind == "page":
            self._stop_when_disconnected(browser, driven)
        return _instrument_object(
            browser,
            _Handle(driven, page=browser, replay_context=given_context),
            kind,
        )

    def wrap_mcp_server(
        self, server: Any, *, replay_context: Mapping[str, Any] | None = None
    ) -> BrowserbaseMcpServer:
        """Record an MCP server's Browserbase steps without changing the server.

        An alternative to :meth:`instrument` for an MCP server connected to
        Browserbase's hosted MCP server. :meth:`instrument` changes the class
        of the object you give it, so ``type(server)`` is a subclass Bitfab
        made. This returns a new object that wraps ``server`` instead and
        leaves it untouched: call tools through what it returns. Each call is
        recorded, and run again, as :meth:`instrument` records it, and every
        other attribute is the server's own.

        Args:
            server: An object with an async ``call_tool(name, arguments)``,
                such as an Agents SDK ``MCPServerStreamableHttp`` or an MCP
                ``ClientSession``.
            replay_context: A small dict kept with each step, as on
                :meth:`instrument`.

        Returns:
            A :class:`BrowserbaseMcpServer` that forwards to ``server``.

        Raises:
            TypeError: If ``server`` has no ``call_tool`` method.
        """
        if _kind(server) != "mcp":
            raise TypeError(
                "wrap_mcp_server() takes an MCP server or client with a "
                f"call_tool method, got {type(server).__name__}."
            )
        _record_client_session_calls()
        return BrowserbaseMcpServer(
            server,
            _Handle(
                self._driven_browser(None, None),
                replay_context=_replay_context_of(replay_context),
            ),
        )

    def step(
        self,
        name: str,
        call: Callable[[], Any],
        *,
        arguments: Mapping[str, Any] | None = None,
        session: Any = None,
        replay_context: Mapping[str, Any] | None = None,
    ) -> Any:
        """Record a browser call of your own as one Browserbase step.

        Use it for a tool your code adds beside the ones :meth:`instrument`
        records, such as a screenshot taken over your own connection to the
        session. The step is recorded like any other: its name and
        ``arguments`` as its input, what ``call`` returned as its output, and
        the page around it. When your agent is run again with steps mocked,
        ``call`` is not run and the recorded result is returned. For async
        code, use :meth:`step_async`.

        Args:
            name: The step's name, shown as ``browserbase.<name>``.
            call: Runs the step and returns its result.
            arguments: The step's input, recorded with it.
            session: The Browserbase session the step works in, or its ID.
                Omitted, it is ``arguments["sessionId"]`` when there is one.
            replay_context: A small dict kept with the step, as on
                :meth:`instrument`.

        Returns:
            What ``call`` returned, or the recorded result during a mocked
            scenario run.
        """
        handle, given = self._step_handle(arguments, session, replay_context)
        return self._step_sync(handle, name, given, call)

    async def step_async(
        self,
        name: str,
        call: Callable[[], Any],
        *,
        arguments: Mapping[str, Any] | None = None,
        session: Any = None,
        replay_context: Mapping[str, Any] | None = None,
    ) -> Any:
        """Record a browser call of your own as one Browserbase step.

        The async form of :meth:`step`. ``call`` may return an awaitable,
        which is awaited.

        Args:
            name: The step's name, shown as ``browserbase.<name>``.
            call: Runs the step and returns its result.
            arguments: The step's input, recorded with it.
            session: The Browserbase session the step works in, or its ID.
                Omitted, it is ``arguments["sessionId"]`` when there is one.
            replay_context: A small dict kept with the step, as on
                :meth:`instrument`.

        Returns:
            What ``call`` returned, or the recorded result during a mocked
            scenario run.
        """
        handle, given = self._step_handle(arguments, session, replay_context)

        async def run() -> Any:
            return await _awaited(call())

        return await self._step_async(handle, name, given, run)

    def _step_handle(
        self,
        arguments: Mapping[str, Any] | None,
        session: Any,
        replay_context: Mapping[str, Any] | None,
    ) -> tuple[_Handle, dict[str, Any]]:
        given = dict(arguments or {})
        session_id = (
            session
            if isinstance(session, str)
            else _field(session, *_SESSION_ID_NAMES) or _field(given, "sessionId")
        )
        connect_url = _field(session, *_CONNECT_URL_NAMES)
        browser = self._driven_browser(
            session_id if isinstance(session_id, str) else None,
            connect_url if isinstance(connect_url, str) else None,
        )
        return _Handle(
            browser, replay_context=_replay_context_of(replay_context)
        ), given

    def open_browser(
        self,
        *,
        build_browser: Callable[..., Any],
        create_session: Callable[..., Any] | None = None,
        replay_context: Mapping[str, Any] | None = None,
    ) -> Any:
        """Open a Browserbase session for your agent, already instrumented.

        A context manager that creates the session, connects your code to it
        with ``build_browser``, gives you what :meth:`instrument` returns for
        it, and ends the session when the block is done. ``build_browser`` can
        be the same function you pass to :meth:`run_step`.

        With ``mock_steps_on_replay=True``, running your whole agent then
        needs no session: each step returns its recorded result, and calls that only prepare the page
        (``set_viewport_size``, ``route``, ``wait_for_timeout``) do nothing. A
        session is opened during such a scenario run only when your agent asks the
        page something that was not recorded, such as ``count()`` or
        ``title()``. Left out, the steps run live in a new session. An MCP server does not need
        this, because the results of its ``start`` and ``end`` tools are
        recorded.

        Args:
            build_browser: Takes the new Browserbase session and returns the
                Playwright page or Stagehand session your agent drives. It may
                be an async function, or a (sync or async) context manager that
                disconnects when the block is done. When it takes a second
                argument, as the one you give :meth:`run_step` may, it is
                given None.
            create_session: Creates the Browserbase session, with settings of
                your own. Omitted, it is ``browserbase_client.sessions.create``.
            replay_context: A small dict kept with each step the browser
                takes, as on :meth:`instrument`.

        Returns:
            An async context manager when ``build_browser`` is async, otherwise
            a sync one.

        Raises:
            TypeError: If ``replay_context`` is not a dict of JSON values.
            ValueError: If ``replay_context`` is larger than 10,000 bytes.
        """
        given = _replay_context_of(replay_context)
        if _is_async_builder(build_browser):
            return self._opened_async(build_browser, create_session, given)
        return self._opened_sync(build_browser, create_session, given)

    def run_step(
        self,
        *,
        build_browser: Callable[[Any], Any],
        create_session: Callable[..., Any] | None = None,
    ) -> Callable[[str, dict[str, Any]], Any]:
        """Build the scenario registry entry point that runs one recorded step.

        Register what it returns in a ``ScenarioRegistry`` under this
        integration's key. For each recorded step it creates a Browserbase
        session, opens the recorded page in it, connects your code to it with
        ``build_browser``, runs the step, and ends the session. Every request
        the browser makes is answered from the recording. One the recording
        does not have is refused and listed in the trace's ``browser`` context,
        so a scenario run never reaches the site.

        The page starts as it was right before the step. When no earlier step
        changed it, it loads again from its recorded responses with its scripts
        running. Otherwise it is put back as it stood, with its scripts off, so
        what the step finds and clicks on is the same but the page does not
        react to it. The trace's ``browserbase.started_from`` metadata says
        which (``load``, ``snapshot``, or ``blank`` for a step with no page
        open).

        Args:
            build_browser: Takes the new Browserbase session and returns the
                Playwright page, Stagehand session, or MCP server to run the
                step with, connected to that session. When it is connected to
                another one, or the MCP server's ``start`` failed for this
                one, the step is not run and the scenario run fails with a
                RuntimeError. It may be an async
                function, or a (sync or async) context manager that disconnects
                when the step is done. With a plain function or a sync context
                manager the step runs as sync code. When it takes a second
                argument, it is also given the ``replay_context`` the step was
                recorded with (as ``redact`` left it), or None when it had
                none.
            create_session: Creates the Browserbase session the step runs in,
                and is called with the settings that match the recorded page
                (``browser_settings=...``). Omitted, it is
                ``browserbase_client.sessions.create``. Pass it to create the
                session with settings of your own, or when your browser library
                has to create it: Stagehand 4 only connects to a session it
                launched. What it returns is handed to ``build_browser`` and
                needs the session's ``id`` or ``session_id``.

        Returns:
            A function taking the recorded step name and arguments, async when
            ``build_browser`` is.
        """
        integration = self
        key = self._trace_function_key

        async def run_step(step: str, arguments: dict[str, Any]) -> Any:
            web_data = integration._recorded_web_data()
            redact = integration._replay_redact(step, arguments, web_data)
            here = asyncio.get_running_loop()

            def release_now(_what_happened: str) -> None:
                asyncio.run_coroutine_threadsafe(
                    integration._end_session(session), here
                )

            replay = integration._replay_browser(web_data, redact, release_now)
            session = await integration._create_session(web_data, create_session)
            session_id = _field(session, *_SESSION_ID_NAMES)

            async def check() -> None:
                await asyncio.wrap_future(
                    on_browser_loop(_check_still_blocked(replay, session_id))
                )

            try:
                url = await integration._url_of(session)
                await asyncio.wrap_future(_open_replay(replay, url))

                async def run_on(browser: Any, starts: _ReplayStarts) -> Any:
                    try:
                        return await run_blocked(browser, starts)
                    finally:
                        replay.expect_close()

                async def run_blocked(browser: Any, starts: _ReplayStarts) -> Any:
                    attached = await _check_attached(browser, replay, starts)
                    await check()
                    try:
                        result = await _awaited(
                            _run_recorded_step(
                                browser,
                                step,
                                _for_session(arguments, web_data, session),
                                session,
                            )
                        )
                    except Exception:
                        await check()
                        raise
                    await check()
                    if not attached and not await asyncio.wrap_future(
                        on_browser_loop(replay.was_reached())
                    ):
                        _refuse_unreached(starts.session_id, result, redact)
                    return _without_browser_objects(result)

                try:
                    with _noting_starts(session) as starts, _running_a_step():
                        built = _built(
                            build_browser,
                            session,
                            integration._recorded_replay_context(),
                        )
                        if hasattr(built, "__aenter__"):
                            async with built as browser:
                                return await run_on(browser, starts)
                        return await run_on(await _awaited(built), starts)
                finally:
                    _label_replay(replay)
            finally:
                replay.expect_close()
                await integration._end_session(session)
                await asyncio.wrap_future(on_browser_loop(replay.close()))

        def run_step_sync(step: str, arguments: dict[str, Any]) -> Any:
            web_data = integration._recorded_web_data()
            redact = integration._replay_redact(step, arguments, web_data)
            sessions = integration._browserbase().sessions

            def release_now(_what_happened: str) -> None:
                on_browser_loop(
                    asyncio.to_thread(integration._end_session_sync, session)
                )

            replay = integration._replay_browser(web_data, redact, release_now)
            session = integration._create_session_sync(web_data, create_session)
            session_id = _field(session, *_SESSION_ID_NAMES)

            def check() -> None:
                on_browser_loop(_check_still_blocked(replay, session_id)).result()

            def run_blocked(browser: Any, starts: _ReplayStarts) -> Any:
                attached = _check_attached_sync(browser, replay, starts)
                check()
                try:
                    result = _sync_answer(
                        _run_recorded_step(
                            browser,
                            step,
                            _for_session(arguments, web_data, session),
                            session,
                        )
                    )
                except Exception:
                    check()
                    raise
                check()
                if not attached and not on_browser_loop(replay.was_reached()).result():
                    _refuse_unreached(starts.session_id, result, redact)
                return _without_browser_objects(result)

            try:
                connect_url = _field(session, *_CONNECT_URL_NAMES) or _connect_url(
                    _sync_answer(sessions.retrieve(_field(session, *_SESSION_ID_NAMES)))
                )
                _open_replay(replay, connect_url).result()
                try:
                    with _noting_starts(session) as starts, _running_a_step():
                        built = _built(
                            build_browser,
                            session,
                            integration._recorded_replay_context(),
                        )
                        opened = (
                            built
                            if hasattr(built, "__enter__")
                            else contextlib.nullcontext(built)
                        )
                        with opened as browser:
                            try:
                                return run_blocked(browser, starts)
                            finally:
                                replay.expect_close()
                finally:
                    _label_replay(replay)
            finally:
                replay.expect_close()
                integration._end_session_sync(session)
                on_browser_loop(replay.close()).result()

        entry: Callable[[str, dict[str, Any]], Any] = (
            run_step if _is_async_builder(build_browser) else run_step_sync
        )
        entry.__name__ = "run_step"
        entry._bitfab_trace_function_key = key  # type: ignore[attr-defined]
        if not self._trace_each_step:
            entry._bitfab_nothing_to_replay = (  # type: ignore[attr-defined]
                "A Browserbase step that ran inside another trace is recorded in "
                "that trace and cannot be run again on its own. Pass "
                f'get_browserbase_integration("{key}", trace_each_step=True) and record '
                "again to give each step a trace of its own, or run the trace "
                "the step ran in."
            )
        return entry

    def _browserbase(self) -> Any:
        if self._browserbase_client is None:
            self._browserbase_client = BrowserbaseSessions()
        return self._browserbase_client

    def _driven_browser(
        self, session_id: str | None, connect_url: str | None
    ) -> _Browser:
        known = self._browsers.get(session_id) if session_id else None
        if known is not None and not known.ended and known.session_id == session_id:
            return known
        driven = _Browser(self, session_id, connect_url)
        if session_id:
            self._browsers[session_id] = driven
        return driven

    def _records(self) -> bool:
        return (
            _replay_context.get() is None
            and self._client.capture_enabled
            and not seed_serves_recording()
        )

    def _stop_when_disconnected(self, page: Any, browser: _Browser) -> None:
        with contextlib.suppress(Exception):
            page.context.browser.on("disconnected", lambda *_: browser.stop())

    def _span(
        self, step: str, run: _StepRun
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._client._integration_span(
            self._trace_function_key,
            name=f"browserbase.{step}",
            type="function",
            mock_on_replay=self._mock_steps_on_replay,
            finalize=lambda result: self._recorded_result(result, run.context),
            instrumentation=INSTRUMENTATION,
            nests_as_own_trace=True,
            own_trace=self._trace_each_step,
        )

    def _sandbox_span(
        self, step: str
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        name = f"{SPAN_PREFIX}{step}"
        return self._client._integration_span(
            name,
            name=name,
            type="function",
            mock_on_replay=True,
            instrumentation=INSTRUMENTATION,
            keeps_own_key=True,
        )

    def _only_sandbox_recorded(self, step: str) -> bool:
        context = _replay_context.get()
        if context is None or not self._steps_are_mocked():
            return False
        name = f"{SPAN_PREFIX}{step}"

        def was_recorded(trace_function_key: str | None) -> bool:
            key = MATCHER.key_for(
                context,
                trace_function_key=trace_function_key or "",
                span_name=name,
                variant_chain=self._client._current_variant_chain(),
            )
            return f"{key}:0" in (context.get("mock_tree") or {})

        return was_recorded(name) and not was_recorded(_active_trace_function_key())

    def _recorded_result(self, result: Any, context: BrowserbaseStepContext) -> Any:
        return redacted_value(
            _without_browser_objects(result),
            self._redact_for(context),
            self._keeps_objects,
        )

    def _recorded_arguments(
        self, arguments: dict[str, Any], context: BrowserbaseStepContext
    ) -> dict[str, Any]:
        return redacted_value(arguments, self._redact_for(context), self._keeps_objects)

    def _step_run(
        self, handle: _Handle, step: str, arguments: dict[str, Any]
    ) -> _StepRun:
        return _StepRun(
            self,
            handle,
            BrowserbaseStepContext(
                step=step,
                arguments=arguments,
                session_id=handle.browser.session_id,
                trace_id=_current_trace_id(),
                replay_context=handle.replay_context,
            ),
        )

    async def _step_async(
        self, handle: _Handle, step: str, arguments: dict[str, Any], call: Call
    ) -> Any:
        if _inside_step.get():
            return await call()
        run = self._step_run(handle, step, arguments)
        called_from = run.context

        async def browser_step(step: str, arguments: dict[str, Any]) -> Any:
            self._begin(run)
            recorder, start = await self._begin_capture_async(run)
            settle = True
            result_bytes = 0
            try:
                with _running_a_step(), run.paused():
                    result = await call()
                result_bytes = _text_bytes(result)
                if _reports_failure(result):
                    get_current_span().set_metadata({"browserbase.failed": True})
                return result
            except Exception as error:
                redact = run.redact
                if redact(str(error)) == str(error):
                    raise
                raise redacted_error(error, redact) from None
            except BaseException:
                settle = False
                raise
            finally:
                if recorder is not None and start is not None:
                    ending = on_browser_loop(
                        recorder.end_step(
                            start, step not in _READ_STEPS, settle, result_bytes
                        )
                    )
                    seconds = run.seconds_left(STEP_CAPTURE_SECONDS)
                    self._attach(
                        await _waited(ending, seconds, run)
                        if settle
                        else _waited_now(ending, seconds, run),
                        run,
                    )
                self._mark_skipped(run)

        try:
            if calling_browserbase.get() and not self._trace_each_step:
                return await browser_step(step, arguments)
            given = self._recorded_arguments(arguments, called_from)
            if self._only_sandbox_recorded(step):
                answered = await self._sandbox_span(step)(browser_step)(step, given)
                return answered["result"]
            return await self._span(step, run)(browser_step)(step, given)
        except RedactedError as stand_in:
            original = stand_in.original
        raise original

    def _step_sync(
        self, handle: _Handle, step: str, arguments: dict[str, Any], call: Call
    ) -> Any:
        if _inside_step.get():
            return call()
        run = self._step_run(handle, step, arguments)
        called_from = run.context

        def browser_step(step: str, arguments: dict[str, Any]) -> Any:
            self._begin(run)
            recorder, start = self._begin_capture_sync(run)
            result_bytes = 0
            try:
                with _running_a_step(), run.paused():
                    result = call()
                result_bytes = _text_bytes(result)
                if _reports_failure(result):
                    get_current_span().set_metadata({"browserbase.failed": True})
                return result
            except Exception as error:
                redact = run.redact
                if redact(str(error)) == str(error):
                    raise
                raise redacted_error(error, redact) from None
            finally:
                if recorder is not None and start is not None:
                    ending = on_browser_loop(
                        recorder.end_step(
                            start, step not in _READ_STEPS, True, result_bytes
                        )
                    )
                    self._attach(
                        _waited_now(
                            ending, run.seconds_left(STEP_CAPTURE_SECONDS), run
                        ),
                        run,
                    )
                self._mark_skipped(run)

        try:
            return self._span(step, run)(browser_step)(
                step, self._recorded_arguments(arguments, called_from)
            )
        except RedactedError as stand_in:
            original = stand_in.original
        raise original

    def _begin(self, run: _StepRun) -> None:
        run.context = dataclasses.replace(
            run.context,
            session_id=run.handle.browser.session_id or run.context.session_id,
            step_trace_id=_current_trace_id(),
        )
        if self._capture_timeout is not None:
            run.deadline = time.monotonic() + self._capture_timeout
        is_root = self._is_step_root()
        self._label_step(run.handle.browser, run.context.step, is_root)
        self._stamp_metadata(run, is_root)
        replay_context = run.handle.replay_context
        if is_root and replay_context is not None and self._records():
            self._keep_on_root(
                replay_context_fixture_name(self._trace_function_key),
                redacted_value(replay_context, run.redact, keep_objects=True),
            )

    def _wants(self, run: _StepRun) -> bool:
        if not self._records():
            return False
        run.declined = not self._wants_own_copy(run)
        shared = captured_step.get()
        if run.declined and (shared is None or not shared.wanted):
            run.skipped = "should_record"
            return False
        return True

    def _wants_own_copy(self, run: _StepRun) -> bool:
        if self._should_record is None:
            return True
        try:
            return bool(subtree.unrecorded(self._should_record, run.context))
        except Exception as error:
            warn_once(
                "browserbase-should-record-failed",
                f"should_record raised {type(error).__name__}, so the step's "
                "page was recorded as if it had returned True.",
            )
            return True

    async def _begin_capture_async(
        self, run: _StepRun
    ) -> tuple[BrowserRecorder | None, StepStart | None]:
        if not self._wants(run):
            return None, None
        recorder = await run.handle.browser.connected(run.connect_wait)
        if recorder is None:
            run.not_connected()
            return None, None
        if run.out_of_time:
            run.skipped = "timeout"
            return None, None
        beginning = on_browser_loop(
            recorder.begin_step(run.handle.page_url, run.redact)
        )
        start = await _waited(
            beginning, run.seconds_left(STEP_CAPTURE_SECONDS), run, recorder
        )
        return recorder, start

    def _begin_capture_sync(
        self, run: _StepRun
    ) -> tuple[BrowserRecorder | None, StepStart | None]:
        if not self._wants(run):
            return None, None
        recorder = run.handle.browser.connected_sync(run.connect_wait)
        if recorder is None:
            run.not_connected()
            return None, None
        if run.out_of_time:
            run.skipped = "timeout"
            return None, None
        beginning = on_browser_loop(
            recorder.begin_step(run.handle.page_url, run.redact)
        )
        start = _waited_now(
            beginning, run.seconds_left(STEP_CAPTURE_SECONDS), run, recorder
        )
        return recorder, start

    def _is_step_root(self) -> bool:
        root = _trace_root_span_context()
        return root is not None and root["spanId"] == get_current_span().id

    def _keep_on_root(self, name: str, value: Any) -> None:
        root = _trace_root_span_context()
        if root is None:
            return
        root.setdefault("rootOnlyContexts", []).append(
            create_integration_fixture_context(name, value)
        )

    def _label_step(self, browser: _Browser, step: str, is_root: bool) -> None:
        session_id = browser.session_id
        if session_id is None or _replay_context.get() is not None:
            return
        metadata = {
            "browserbase.session_id": session_id,
            "browserbase.session_url": f"https://browserbase.com/sessions/{session_id}",
        }
        if not is_root:
            get_current_span().set_metadata(metadata)
            return
        trace = get_current_trace()
        trace.set_session_id(session_id)
        trace.set_name(f"Browserbase session {session_id}, {step}")
        trace.set_metadata(metadata)

    def _stamp_metadata(self, run: _StepRun, is_root: bool) -> None:
        given = self._metadata
        if given is None:
            return
        try:
            found = subtree.unrecorded(given, run.context) if callable(given) else given
            metadata = dict(found)
        except Exception as error:
            warn_once(
                "browserbase-metadata-failed",
                f"metadata raised or returned no dict ({type(error).__name__}: "
                f"{error}), so a step was recorded without it.",
            )
            return
        if is_root:
            get_current_trace().set_metadata(metadata)
        else:
            get_current_span().set_metadata(metadata)

    def _mark_skipped(self, run: _StepRun) -> None:
        shared = captured_step.get()
        if shared is not None:
            shared.skipped = run.skipped
        reason = "should_record" if run.declined else run.skipped
        if reason is None:
            return
        get_current_span().set_metadata({"browserbase.capture_skipped": reason})
        if reason != "not_connected" and self._is_step_root():
            self._keep_on_root(
                web_data_fixture_name(self._trace_function_key),
                {"captureSkipped": reason},
            )

    def _attach(self, record: StepRecord | None, run: _StepRun) -> None:
        if record is None:
            return
        shared = captured_step.get()
        if shared is not None:
            shared.web_data = record.web_data
        if run.declined:
            return
        redact = run.redact
        before, after = record.before, record.after
        seen: dict[str, Any] = {}
        if before is not None:
            seen["urlBefore"] = redact(before.url)
        if after is not None:
            seen["urlAfter"] = redact(after.url)
            seen["titleAfter"] = redact(after.title)
            seen["textAfter"] = redact(after.text)
        if record.problems:
            seen["failedRequests"] = [
                {**problem, "url": redact(problem["url"])}
                for problem in record.problems
            ]
        get_current_span().add_context({"browser": seen})
        root = _trace_root_span_context()
        if root is not None and self._is_step_root():
            name = web_data_fixture_name(self._trace_function_key)
            self._keep_on_root(name, record.web_data)
            if shared is not None:
                shared.kept_on = {
                    "traceId": root["traceId"],
                    "spanId": root["spanId"],
                    "name": name,
                }

    def _replay_redact(
        self, step: str, arguments: dict[str, Any], web_data: dict[str, Any]
    ) -> Callable[[str], str]:
        return self._redact_for(
            BrowserbaseStepContext(
                step=step,
                arguments=arguments,
                session_id=web_data.get("sessionId"),
                trace_id=_current_trace_id(),
                step_trace_id=_current_trace_id(),
                replay_context=self._recorded_replay_context(),
            )
        )

    def _replay_body_key(self, web_data: dict[str, Any]) -> tuple[bytes | None, bool]:
        recorded = web_data.get("requestHashKey")
        key = self._request_body_key()
        if recorded is None or (key is not None and body_key_id(key) == recorded):
            return key, False
        warn_once(
            f"browserbase-request-body-key-differs:{self._trace_function_key}",
            "this step's request bodies were hashed with a key this run does "
            "not have, so their hashes are ignored and requests to the same "
            "address are answered in the order they were recorded. Pass the "
            "request_body_key= the recording used to match them by body.",
        )
        return key, True

    def _replay_browser(
        self,
        web_data: dict[str, Any],
        redact: Callable[[str], str],
        on_lost: Callable[[str], None],
    ) -> ReplayBrowser:
        key, ignores_hashes = self._replay_body_key(web_data)
        return ReplayBrowser(
            web_data,
            redact,
            key,
            self._redact_for(_UNKEYED_HASH_CONTEXT),
            ignores_hashes,
            on_lost=on_lost,
        )

    def _recorded_replay_context(self) -> dict[str, Any] | None:
        fixtures = (_replay_context.get() or {}).get(INTEGRATION_FIXTURES_KEY) or {}
        found = fixtures.get(replay_context_fixture_name(self._trace_function_key))
        return found if isinstance(found, dict) else None

    def _recorded_web_data(self) -> dict[str, Any]:
        replay_context = _replay_context.get()
        if replay_context is None:
            raise RuntimeError(
                "The function run_step() returns runs only inside a scenario run: pass "
                f'it to client.run_scenarios("{self._trace_function_key}", ...).'
            )
        web_data = (replay_context.get(INTEGRATION_FIXTURES_KEY) or {}).get(
            web_data_fixture_name(self._trace_function_key)
        )
        if not isinstance(web_data, dict):
            raise RuntimeError(
                f'This "{self._trace_function_key}" trace has no recorded web '
                "data, so its step cannot be run again. Bitfab could not connect "
                "to the browser when the step ran."
            )
        skipped = web_data.get("captureSkipped")
        if skipped is not None:
            raise RuntimeError(
                f'This "{self._trace_function_key}" step was recorded without '
                f"its web data, so it cannot be run again: "
                f"{_SKIPPED_BECAUSE.get(skipped, skipped)}."
            )
        return web_data

    async def _create_session(
        self, web_data: dict[str, Any], create_session: Callable[..., Any] | None
    ) -> Any:
        create = create_session or self._browserbase().sessions.create

        async def created() -> Any:
            return await _without_blocking(create, **_session_options(web_data))

        if _replay_context.get() is None:
            return await created()
        return await when_a_session_is_free_async(created)

    def _create_session_sync(
        self, web_data: dict[str, Any], create_session: Callable[..., Any] | None
    ) -> Any:
        create = create_session or self._browserbase().sessions.create

        def created() -> Any:
            return _sync_answer(create(**_session_options(web_data)))

        if _replay_context.get() is None:
            return created()
        return when_a_session_is_free(created)

    def _steps_are_mocked(self) -> bool:
        strategy = (_replay_context.get() or {}).get("mock_strategy")
        return (
            not _inside_step.get()
            and not calling_browserbase.get()
            and (
                strategy == "all"
                or (strategy == "marked" and self._mock_steps_on_replay)
            )
        )

    def _recorded_session_tool(self, tool: str) -> Any:
        context = _replay_context.get()
        if context is None or not self._steps_are_mocked():
            return _NOT_RECORDED
        answered = context.setdefault(_ANSWERED_TOOLS, {})
        index = answered.get((self._trace_function_key, tool), 0)
        found = (context.get(INTEGRATION_FIXTURES_KEY) or {}).get(
            _session_tool_fixture_name(self._trace_function_key, tool, index)
        )
        if found is None:
            return _NOT_RECORDED
        answered[(self._trace_function_key, tool)] = index + 1
        return deserialize_value(found)

    def _record_session_tool(
        self,
        tool: str,
        arguments: Any,
        result: Any,
        replay_context: dict[str, Any] | None,
    ) -> None:
        root = _trace_root_span_context()
        if root is None or _inside_step.get() or not self._records():
            return
        given = dict(arguments or {})
        redact = self._redact_for(
            BrowserbaseStepContext(
                step=tool,
                arguments=given,
                session_id=_field(given, "sessionId"),
                trace_id=_current_trace_id(),
                replay_context=replay_context,
            )
        )
        index = 0
        while has_integration_fixture(
            root,  # type: ignore[arg-type]
            _session_tool_fixture_name(self._trace_function_key, tool, index),
        ):
            index += 1
        CurrentSpan(root).add_context(
            create_integration_fixture_context(
                _session_tool_fixture_name(self._trace_function_key, tool, index),
                serialize_value(redacted_value(result, redact, self._keeps_objects)),
            )
        )

    @contextlib.asynccontextmanager
    async def _session_async(
        self,
        build_browser: Callable[[Any], Any],
        create_session: Callable[..., Any] | None,
    ) -> AsyncIterator[tuple[Any, Any]]:
        session = await self._create_session({}, create_session)
        try:
            built = _built(build_browser, session, None)
            if hasattr(built, "__aenter__"):
                async with built as browser:
                    yield browser, session
            else:
                yield await _awaited(built), session
        finally:
            await self._end_session(session)

    @contextlib.contextmanager
    def _session_sync(
        self,
        build_browser: Callable[[Any], Any],
        create_session: Callable[..., Any] | None,
    ) -> Iterator[tuple[Any, Any]]:
        session = self._create_session_sync({}, create_session)
        try:
            built = _built(build_browser, session, None)
            opened = (
                built if hasattr(built, "__enter__") else contextlib.nullcontext(built)
            )
            with opened as browser:
                yield browser, session
        finally:
            self._end_session_sync(session)

    @contextlib.asynccontextmanager
    async def _opened_async(
        self,
        build_browser: Callable[..., Any],
        create_session: Callable[..., Any] | None,
        replay_context: dict[str, Any] | None,
    ) -> AsyncIterator[Any]:
        if not self._steps_are_mocked():
            async with self._session_async(build_browser, create_session) as opened:
                browser, session = opened
                yield self.instrument(
                    browser, session=session, replay_context=replay_context
                )
            return
        live: list[Any] = []
        opening = asyncio.Lock()
        async with contextlib.AsyncExitStack() as stack:

            async def open_live() -> Any:
                async with opening:
                    if not live:
                        browser, _ = await stack.enter_async_context(
                            self._session_async(build_browser, create_session)
                        )
                        live.append(browser)
                return live[0]

            async def ask(
                standing_in: Any, name: str, args: tuple[Any, ...], kwargs: Any
            ) -> Any:
                browser = await open_live()
                return await _awaited(
                    _run_on(
                        browser,
                        browser,
                        name,
                        _method_arguments(standing_in._handle, args, kwargs),
                    )
                )

            yield self._recorded_browser(ask, is_async=True)

    @contextlib.contextmanager
    def _opened_sync(
        self,
        build_browser: Callable[..., Any],
        create_session: Callable[..., Any] | None,
        replay_context: dict[str, Any] | None,
    ) -> Iterator[Any]:
        if not self._steps_are_mocked():
            with self._session_sync(build_browser, create_session) as opened:
                browser, session = opened
                yield self.instrument(
                    browser, session=session, replay_context=replay_context
                )
            return
        live: list[Any] = []
        with contextlib.ExitStack() as stack:

            def open_live() -> Any:
                if not live:
                    browser, _ = stack.enter_context(
                        self._session_sync(build_browser, create_session)
                    )
                    live.append(browser)
                return live[0]

            def ask(
                standing_in: Any, name: str, args: tuple[Any, ...], kwargs: Any
            ) -> Any:
                browser = open_live()
                return _run_on(
                    browser,
                    browser,
                    name,
                    _method_arguments(standing_in._handle, args, kwargs),
                )

            def read(standing_in: Any, name: str) -> Any:
                return getattr(_resolved(open_live(), standing_in._handle.path), name)

            yield self._recorded_browser(ask, read, is_async=False)

    def _recorded_browser(
        self,
        ask: Callable[..., Any],
        read: Callable[[Any, str], Any] | None = None,
        *,
        is_async: bool,
    ) -> RecordedBrowser:
        run = self._step_async if is_async else self._step_sync

        def step(
            standing_in: Any, name: str, args: tuple[Any, ...], kwargs: dict[str, Any]
        ) -> Any:
            handle = standing_in._handle
            return run(
                handle,
                name,
                _method_arguments(handle, args, kwargs),
                lambda: ask(standing_in, name, args, kwargs),
            )

        def list_found(standing_in: Any) -> Any:
            found = step(standing_in, "all", (), {})
            if not is_async:
                return [standing_in.nth(index) for index in range(found)]

            async def listed() -> list[Any]:
                return [standing_in.nth(index) for index in range(await found)]

            return listed()

        def located(standing_in: Any, call: dict[str, Any] | None, name: str) -> Any:
            handle = standing_in._handle
            part = {"name": name, **(_encoded(call) if call is not None else {})}
            return standing_in._at(_Handle(handle.browser, [*handle.path, part]))

        return RecordedBrowser(
            _Handle(_Browser(self, None, None)),
            _HANDLE,
            Answers(
                is_async=is_async,
                steps=(_PAGE_STEPS | _STAGEHAND_STEPS) - {"all"},
                locator_methods=_LOCATOR_METHODS - {"first", "last"},
                locator_properties=_LOCATOR_PROPERTIES,
                step=step,
                all=list_found,
                located=located,
                ask_browser=ask,
                read_browser=read or ask,
            ),
        )

    async def _url_of(self, session: Any) -> str:
        url = _field(session, *_CONNECT_URL_NAMES)
        if isinstance(url, str):
            return url
        return _connect_url(
            await _without_blocking(
                self._browserbase().sessions.retrieve,
                _field(session, *_SESSION_ID_NAMES),
            )
        )

    async def _end_session(self, session: Any) -> None:
        with contextlib.suppress(Exception):
            await _without_blocking(
                self._browserbase().sessions.update,
                _field(session, *_SESSION_ID_NAMES),
                status="REQUEST_RELEASE",
            )

    def _end_session_sync(self, session: Any) -> None:
        with contextlib.suppress(Exception):
            self._browserbase().sessions.update(
                _field(session, *_SESSION_ID_NAMES), status="REQUEST_RELEASE"
            )


def _session_options(web_data: dict[str, Any]) -> dict[str, Any]:
    page = web_data.get("page") or {}
    if not page.get("width") or not page.get("height"):
        return {}
    viewport = {"width": page["width"], "height": page["height"]}
    return {"browser_settings": {"viewport": viewport}}


def _open_replay(
    replay: ReplayBrowser, connect_url: str
) -> concurrent.futures.Future[None]:
    return on_browser_loop(
        asyncio.wait_for(replay.open(connect_url), REPLAY_OPEN_SECONDS)
    )


def _for_session(
    arguments: dict[str, Any], web_data: dict[str, Any], session: Any
) -> dict[str, Any]:
    return _with_session_id(
        arguments, web_data.get("sessionId"), _field(session, *_SESSION_ID_NAMES)
    )


def _label_replay(replay: ReplayBrowser) -> None:
    get_current_trace().set_metadata(
        {
            "browserbase.started_from": replay.started_from,
            "browserbase.unrecorded_requests": replay.unrecorded_count,
            **(
                {"browserbase.request_hash_ignored": True}
                if replay.ignores_hashes
                else {}
            ),
        }
    )
    if replay.unrecorded:
        get_current_span().add_context(
            {"browser": {"unrecordedRequests": list(replay.unrecorded)}}
        )


@dataclass
class _StepRun:
    integration: BitfabBrowserbaseIntegration
    handle: _Handle
    context: BrowserbaseStepContext
    deadline: float | None = None
    skipped: str | None = None
    declined: bool = False

    @property
    def redact(self) -> Callable[[str], str]:
        return self.integration._redact_for(self.context)

    @property
    def connect_wait(self) -> float | None:
        return None if self.deadline is None else self.seconds_left(0.0)

    @property
    def out_of_time(self) -> bool:
        return self.deadline is not None and time.monotonic() >= self.deadline

    def seconds_left(self, otherwise: float) -> float:
        if self.deadline is None:
            return otherwise
        return max(0.0, self.deadline - time.monotonic())

    @contextlib.contextmanager
    def paused(self) -> Iterator[None]:
        if self.deadline is None:
            yield
            return
        left = max(0.0, self.deadline - time.monotonic())
        try:
            yield
        finally:
            self.deadline = time.monotonic() + left

    def not_connected(self) -> None:
        browser = self.handle.browser
        self.skipped = "connecting" if browser.still_opening else "not_connected"


def _is_timeout(error: BaseException) -> bool:
    return isinstance(
        error, (TimeoutError, asyncio.TimeoutError, concurrent.futures.TimeoutError)
    )


def _abandon(recorder: BrowserRecorder, done: concurrent.futures.Future[Any]) -> None:
    if done.cancelled() or done.exception() is not None:
        return
    on_browser_loop(recorder.abandon_step(done.result()))


def _gave_up(
    reading: concurrent.futures.Future[Any],
    run: _StepRun,
    error: BaseException,
    starting_on: BrowserRecorder | None,
) -> None:
    run.skipped = "timeout" if _is_timeout(error) else "unreadable"
    if starting_on is not None:
        reading.add_done_callback(functools.partial(_abandon, starting_on))
        reading.cancel()
    _warn_step_not_captured(error)


async def _waited(
    reading: concurrent.futures.Future[T],
    seconds: float,
    run: _StepRun,
    starting_on: BrowserRecorder | None = None,
) -> T | None:
    waiting = asyncio.wrap_future(reading)
    try:
        return await asyncio.wait_for(
            waiting if starting_on is not None else asyncio.shield(waiting), seconds
        )
    except Exception as error:
        _gave_up(reading, run, error, starting_on)
        return None


def _waited_now(
    reading: concurrent.futures.Future[T],
    seconds: float,
    run: _StepRun,
    starting_on: BrowserRecorder | None = None,
) -> T | None:
    try:
        return reading.result(seconds)
    except Exception as error:
        _gave_up(reading, run, error, starting_on)
        return None


def _warn_step_not_captured(error: BaseException) -> None:
    warn_once(
        "browserbase-step-not-captured",
        "could not read a browser step's web data "
        f"({type(error).__name__}: {error}). The step ran as usual and is "
        "recorded without it.",
    )
