from __future__ import annotations

from collections.abc import Awaitable, Callable, Collection, Mapping
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

from bitfab.browserbase_web_data import KeepsBody, body_filter, domain_names
from bitfab.mock_override import MockOverrideCtx, SpanNodeMeta
from bitfab.sandbox import (
    RECORDING_TRACE_KEY,
    LiveSandbox,
    SandboxStartCtx,
    seeding_session,
    serves_recording_in_seed,
)

BROWSERBASE_SANDBOX_NAME = "Browserbase"
BROWSERBASE_SERVICE = "browserbase"
RECORDED = "recorded"
BROWSERBASE_MODES = (RECORDED,)
SPAN_PREFIX = "browserbase."
RECORDING_KEY = "browserbaseSandbox"
WEB_DATA = "Browserbase web data"

calling_browserbase: ContextVar[bool] = ContextVar(
    "bitfab_calling_browserbase", default=False
)
_installers: list[Callable[[], None]] = []
ThroughSandbox = Callable[
    [Any, Any, str, dict[str, Any], Callable[[], Awaitable[Any]]], Awaitable[Any]
]
_through_sandbox: list[ThroughSandbox] = []
_recording_loaders: list[Callable[[], bool]] = []


@dataclass
class CapturedStep:
    wanted: bool = True
    web_data: dict[str, Any] | None = None
    kept_on: dict[str, str] | None = None
    skipped: str | None = None


captured_step: ContextVar[CapturedStep | None] = ContextVar(
    "bitfab_browserbase_captured_step", default=None
)


through_integration: ContextVar[bool] = ContextVar(
    "bitfab_browserbase_through_integration", default=False
)
step_replay_context: ContextVar[Mapping[str, Any] | None] = ContextVar(
    "bitfab_browserbase_step_replay_context", default=None
)


class SandboxOwner:
    pass


def owner_of(holder: Any) -> SandboxOwner:
    found = vars(holder).get("_bitfab_sandbox_owner")
    if isinstance(found, SandboxOwner):
        return found
    owner = SandboxOwner()
    vars(holder)["_bitfab_sandbox_owner"] = owner
    return owner


def on_tool_call(run: ThroughSandbox) -> None:
    _through_sandbox.append(run)


async def through_sandbox(
    integration: Any,
    owner: Any,
    tool: str,
    arguments: dict[str, Any],
    call: Callable[[], Awaitable[Any]],
    replay_context: Mapping[str, Any] | None = None,
) -> Any:
    token = through_integration.set(True)
    context_token = step_replay_context.set(replay_context)
    try:
        if not _through_sandbox:
            return await call()
        return await _through_sandbox[0](integration, owner, tool, arguments, call)
    finally:
        step_replay_context.reset(context_token)
        through_integration.reset(token)


@dataclass(frozen=True)
class BrowserbaseSandboxOptions:
    browserbase_client: Any = None
    redact: Callable[..., str] | None = None
    should_record: Callable[[Any], bool] | None = None
    keeps_body: KeepsBody | None = None
    request_body_key: str | bytes | None = None
    capture_timeout: float | None = None
    given: bool = False


@dataclass(frozen=True)
class BrowserbaseSandbox(LiveSandbox):
    options: BrowserbaseSandboxOptions = field(
        default_factory=BrowserbaseSandboxOptions
    )


def on_install(install: Callable[[], None]) -> None:
    _installers.append(install)


def install() -> None:
    for each in _installers:
        each()


def on_load_recording(load: Callable[[], bool]) -> None:
    _recording_loaders.append(load)


def _load_recording() -> bool:
    return any(load() for load in _recording_loaders)


def seed_serves_recording() -> bool:
    session = seeding_session()
    found = session.find_named(BROWSERBASE_SANDBOX_NAME) if session else None
    return found is not None and serves_recording_in_seed(found)


def is_browserbase_call(_node: SpanNodeMeta) -> bool:
    return calling_browserbase.get()


def _starts_with(
    recording_trace_id: str | None,
) -> Callable[[SandboxStartCtx], dict[str, Any]]:
    linked = (
        {} if recording_trace_id is None else {RECORDING_TRACE_KEY: recording_trace_id}
    )
    return lambda _ctx: {**linked, "sessions": [], "diverged": False}


def _counts_call(_state: Any, _call: MockOverrideCtx) -> None:
    return None


def _is_write(call: MockOverrideCtx) -> bool:
    return call.node.trace_function_key not in (
        f"{SPAN_PREFIX}observe",
        f"{SPAN_PREFIX}extract",
        f"{SPAN_PREFIX}screenshot",
    )


def _session_of(call: MockOverrideCtx) -> str | None:
    arguments = call.inputs[1] if len(call.inputs) > 1 else None
    found = arguments.get("sessionId") if isinstance(arguments, dict) else None
    return f"sessions/{found}" if isinstance(found, str) else None


def browserbase_sandbox(
    mode: str = RECORDED,
    *,
    browserbase_client: Any = None,
    redact: Callable[..., str] | None = None,
    should_record: Callable[[Any], bool] | None = None,
    capture_bodies_from: Collection[str] | None = None,
    skip_bodies_from: Collection[str] = (),
    request_body_key: str | bytes | None = None,
    capture_timeout: float | None = None,
    inside_trace_only: bool = False,
    recording_trace_id: str | None = None,
) -> BrowserbaseSandbox:
    """The Browserbase sandbox: runs a whole traced turn again for an agent that drives Browserbase through its hosted MCP server, against the web as it was recorded.

    It works on calls made through the official MCP client (``mcp.ClientSession``,
    which an Agents SDK ``MCPServerStreamableHttp`` and its subclasses use), so
    your server class and its ``call_tool`` run unchanged.

    With ``Bitfab(sandboxes={"browserbase": "recorded"})`` (or this sandbox
    with options), each Browserbase session the traced function opens with the
    hosted MCP's ``start`` tool is recorded: every tool call on it becomes a
    ``browserbase.<tool>`` span on the calling trace, holding what the tool
    returned and the responses the session's pages loaded during it.

    In a scenario run, each ``start``
    your code calls still opens a new Browserbase session, the Nth one standing
    in for the Nth recorded one, and every request its pages make is answered
    only from that session's recording, scripts on. A request matches by its
    body's hash, or by address in recorded order when the turn's bodies were
    hashed with a ``request_body_key`` the scenario run does not have. A request the
    recording does not have is refused and never reaches the site: each one is listed
    (method and redacted address) on its step's span and in the sandbox's state, and the
    run trace's ``browserbase.diverged`` metadata is ``True`` (``False``
    when nothing was refused). ``end`` releases the session, and every session
    still open is released when the scenario run ends, also when it fails. A
    ``start`` with no recorded session to stand in for fails the scenario run
    and says why; it never falls back to the live site.

    A call that uses a browser but names no session this run has open (made
    before ``start`` or after ``end``, or naming another run's session) is not
    sent, and fails the item. So does losing the connection that keeps a
    session on its recording: the session is released at once and later calls
    on it are not sent. Until Browserbase has released it, for a dead
    connection up to about 15 seconds plus the release, its page may be able to
    reach the live site, and the error says so.

    It is on in every scenario run, in ``"recorded"`` mode, and answers only calls
    to an MCP server whose name, when it gives one, contains "browserbase" or
    "stagehand" (Browserbase's hosted server names itself ``stagehand-api``).
    Turn it off with ``sandboxes={"browserbase": False}``, which a trace
    recorded without it needs, since its ``start`` would otherwise fail.

    It works together with ``get_browserbase_integration()`` on the same MCP
    server: the integration still traces each step, and each records with its
    own settings. When ``request_body_key``, ``capture_timeout``, the body
    domains, and ``redact`` are the same on both, the page is read once and
    its responses are stored once, on the step's own trace, where a scenario run of
    the turn reads them too, so keep the step traces as long as the turn.
    When any differ, each reads the page over its own connection and keeps
    its own copy. In a scenario run of a trace recorded with
    the sandbox, the integration's steps run for real and the sandbox serves
    their pages. For a trace the integration recorded alone the sandbox steps
    aside: the steps run live, or return their recorded results with
    ``mock_steps_on_replay=True``.
    A ``redact`` given to only one leaves what the other records unredacted,
    so give it to both.

    Args:
        mode: ``"recorded"``, the only mode.
        browserbase_client: Looks up a session's connect URL
            (``sessions.retrieve``) and releases sessions
            (``sessions.update``). ``None`` uses Browserbase's API with the
            ``BROWSERBASE_API_KEY`` environment variable.
        redact: Takes text, and optionally a ``BrowserbaseStepContext``, and
            returns it with secrets blanked. It runs over each step's
            arguments, result, page and recorded responses, and request
            bodies are hashed after it. A scenario run applies it to the addresses
            and bodies its pages request, so it must blank them the same way.
            Browserbase keys in addresses are always blanked.
        should_record: Takes a ``BrowserbaseStepContext`` and returns
            ``False`` to record a step without its responses. Its requests
            are then refused during a scenario run.
        capture_bodies_from: Only keep response bodies from these domains
            (and their subdomains). ``None`` keeps every domain's.
        skip_bodies_from: Never keep response bodies from these domains.
        request_body_key: Optional, and most people don't need it. Request
            bodies are kept as hashes, after ``redact``, so a scenario run can match
            each request to its recorded answer. ``None`` keeps a plain
            SHA-256. A secret keys the hash so a body cannot be guessed from
            it; use the same one where the turn is recorded and run again.
        capture_timeout: The most seconds a step waits to read the page and
            its responses, in all, shorter or longer than the defaults. The
            time the step's own browser action takes does not count.
            ``None`` waits up to 10 seconds to connect and 8 for each read.
        inside_trace_only: ``True`` answers only the calls your traced
            function makes before it returns. A call made outside it, such as
            one in a background task that runs after the response, goes to the
            real service, and what it writes there stays. ``False`` (default)
            answers every call during a scenario run.
        recording_trace_id: The trace whose browser recording to serve, for a
            trace that has none of its own. Pass it to ``seed_trace``: the
            seeded run is served from that trace, and only its ID is saved on
            the new trace, so scenario runs of the new trace find the recording
            without it. Keep the linked trace as long as you run from it.
            It must be in your organization. When it is missing, cannot be
            read, or has no browser recording, the seed or scenario run fails
            with an error naming it. To link a trace you already seeded, call
            ``sandbox_stores.seed("Browserbase", trace_id,
            {"recordingTraceId": ...})``. Given to a scenario run, it serves every
            trace in that run, ahead of any saved link. ``None`` (default)
            uses the saved link, else the original trace's own recording.

    Raises:
        ValueError: For an unknown mode, an empty ``request_body_key`` or
            ``recording_trace_id``, a
            negative ``capture_timeout``, or a domain that is not one.
        TypeError: When ``request_body_key`` is not text or bytes, or a
            domain list is one string.
    """
    if mode not in BROWSERBASE_MODES:
        raise ValueError(
            f"The {BROWSERBASE_SANDBOX_NAME} sandbox has no mode {mode!r}. Its "
            f"modes are {', '.join(repr(m) for m in BROWSERBASE_MODES)}."
        )
    if request_body_key is not None and not isinstance(request_body_key, (str, bytes)):
        raise TypeError("request_body_key takes a str or bytes.")
    if request_body_key is not None and not request_body_key:
        raise ValueError("request_body_key cannot be empty.")
    if capture_timeout is not None and capture_timeout < 0:
        raise ValueError("capture_timeout must be zero or more seconds.")
    if recording_trace_id is not None and not recording_trace_id.strip():
        raise ValueError("recording_trace_id cannot be empty.")
    keeps_body = body_filter(
        None
        if capture_bodies_from is None
        else domain_names(capture_bodies_from, "capture_bodies_from"),
        domain_names(skip_bodies_from, "skip_bodies_from"),
    )
    given = any(
        value is not None
        for value in (
            browserbase_client,
            redact,
            should_record,
            keeps_body,
            request_body_key,
            capture_timeout,
        )
    )
    install()
    return BrowserbaseSandbox(
        name=BROWSERBASE_SANDBOX_NAME,
        match=is_browserbase_call,
        handle=_counts_call,
        start=_starts_with(recording_trace_id),
        recording_trace_id=recording_trace_id,
        load_recording=_load_recording,
        mode=mode,
        inside_trace_only=inside_trace_only,
        is_write=_is_write,
        accessed_object=_session_of,
        options=BrowserbaseSandboxOptions(
            browserbase_client=browserbase_client,
            redact=redact,
            should_record=should_record,
            keeps_body=keeps_body,
            request_body_key=request_body_key,
            capture_timeout=capture_timeout,
            given=given,
        ),
    )
