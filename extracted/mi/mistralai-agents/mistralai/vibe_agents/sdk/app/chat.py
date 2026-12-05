"""Talk to an agent turn by turn, for `agents chat`.

`open_session` opens a Session on the project's agent, in this process, or on a served or deployed agent
by name. `run_turn` drives one turn and reports what happens to a `ChatOutput`: the reply as it is
written, each tool call and its result, and approvals, which it answers with what the output decides.
The terminal is the CLI's business; this module only reads the Session's events.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import signal
import threading
from collections.abc import Iterator
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Any, Literal, Protocol, TypeGuard

import httpx
from pydantic import BaseModel, Field, JsonValue, StrictStr, ValidationError

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.app_server.session.models import UnknownContentBlock
from mistralai.vibe_agents.sessions_client.rendered_session_v1 import apply_patch

from .runtime_logs import terminal_safe


class ChatError(Exception):
    pass


class AgentUnreachableError(ChatError):
    """The named agent cannot take a turn: no agent has that name, or no `agents serve` process runs it."""


class ApprovalAnswer(StrEnum):
    ONCE = "once"
    SESSION = "session"
    DENY = "deny"


class ChatOutput(Protocol):
    def reply(self, text: str) -> None:
        """More of the agent's reply. Called as it is written, then once more for the rest when it is final."""

    def reply_done(self) -> None:
        """The reply entry is final."""

    def tool_call(self, name: str, arguments: JsonValue) -> None: ...

    def tool_partial_result(self, name: str, text: str) -> None:
        """A running tool's result so far, as text. Each one replaces the last one."""

    def tool_result(self, name: str, error: str | None) -> None: ...

    def ask_approval(self, callback: harness_session.ApprovalCallback) -> ApprovalAnswer: ...

    def notice(self, message: str) -> None:
        """Something the user should know that is not part of the reply: a refused callback, an error entry."""

    def turn_failed(self, message: str) -> None: ...

    def turn_cancelled(self, reason: str | None) -> None: ...


async def open_session(*, agent_name: str | None, path: Path) -> harness_session.SessionClient:
    """Open a Session on the named served or deployed agent, or, without a name, on the project at ``path``.

    The project's agent runs in this process: no worker, nothing registered.
    """
    from mistralai.vibe_agents.sdk.authoring import errors as sdk_errors  # noqa: PLC0415
    from mistralai.vibe_agents.sdk.authoring.agent import Agent  # noqa: PLC0415
    from mistralai.vibe_agents.sdk.transport.remote import RemoteSessionStartFailedError  # noqa: PLC0415

    if agent_name is not None:
        await require_reachable(agent_name)
        try:
            return await Agent.load_from(agent_name=agent_name)._create_session()
        except sdk_errors.RemoteAgentDeploymentNotFoundError as exc:
            raise ChatError(f"Agent {agent_name} no longer exists; it may have been shut down.") from exc
        except sdk_errors.SdkError as exc:
            raise ChatError(f"Cannot start a session with {agent_name}: {exc}") from exc
        except sdk_errors.SessionStartupTimeoutError as exc:
            raise ChatError(
                f"Agent {agent_name} did not report ready in time; the session "
                f"{exc.session_id} was created and may still start. Attach to it with "
                f"`Agent.load_from(agent_name={agent_name!r}).session({exc.session_id!r})` "
                "instead of starting another chat."
            ) from exc
        except RemoteSessionStartFailedError as exc:
            # The session ended before it was ready, such as a sandbox that could not be created: the agent's
            # own failure, so it is reported as one line rather than a traceback.
            raise ChatError(f"The session with {agent_name} failed to start: {terminal_safe(str(exc))}") from exc
        except httpx.HTTPError as exc:
            raise ChatError(f"Cannot start a session with {agent_name}: {exc}") from exc

    from . import loader, preflight  # noqa: PLC0415

    loaded = loader.load_app(path)
    # The checks `agents serve` makes: without them, a missing key or Koyeb token is a traceback.
    issues = [
        *preflight.model_key_issues(loaded.agent),
        *preflight.sandbox_dependency_issues(loaded),
        *preflight.sandbox_config_issues(loaded.harness),
    ]
    if issues:
        raise ChatError("\n".join(["This agent cannot run here:", *(f"  - {issue}" for issue in issues)]))
    try:
        return await loaded.agent._create_session()
    except sdk_errors.SdkError as exc:
        raise ChatError(f"Cannot start a session with {loaded.name}: {exc}") from exc


async def require_reachable(agent_name: str) -> None:
    """Fail now on a name that matches nothing, or a served agent whose worker is stopped.

    Otherwise the first would surface as a bare HTTP error, and the second would wait out the Session's
    whole startup budget. A deployed agent is not refused when it reads inactive: its platform starts it.
    Those two raise `AgentUnreachableError`; a lookup that fails raises `ChatError`.
    """
    from mistralai.vibe_agents.agents_client import AgentsClient  # noqa: PLC0415

    from . import config  # noqa: PLC0415

    try:
        settings = config.load_control_plane_settings()
    except config.SettingsError as exc:
        raise ChatError(str(exc)) from exc
    async with AgentsClient(base_url=settings.deploy_control_plane_url, api_key=settings.api_key) as client:
        try:
            agent = await client.get_agent_by_name(agent_name)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == httpx.codes.NOT_FOUND:
                raise AgentUnreachableError(
                    f"No agent named {agent_name} in this workspace. See your agents with `agents list`."
                ) from exc
            raise ChatError(f"Failed to look up agent {agent_name} (HTTP {exc.response.status_code})") from exc
        # A 200 with a body that is not JSON, or not an agent, raises a ValueError (JSONDecodeError,
        # ValidationError) rather than an HTTP error.
        except (httpx.HTTPError, ValueError) as exc:
            raise ChatError(f"Failed to look up agent {agent_name}: {exc}") from exc
    if not agent.managed and not agent.is_active:
        raise AgentUnreachableError(
            f"Agent {agent_name} is served, but no `agents serve` process is running it. Start it with `agents serve`."
        )


def hide_noticed_connector_logs() -> None:
    """Leave out the warnings for a connector the Session starts without: the chat prints its notice.

    Only in this process, and only those warnings: the SDK's other logs still show.
    """
    from mistralai.vibe_agents.sdk.assembly import connectors  # noqa: PLC0415

    logging.getLogger(connectors.__name__).addFilter(_NoticedConnectorLogs())


class _NoticedConnectorLogs(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        from mistralai.vibe_agents.sdk.assembly import connectors  # noqa: PLC0415

        return connectors.SESSION_GOES_ON_WITHOUT_IT not in record.getMessage()


async def report_startup_notices(session: harness_session.SessionClient, output: ChatOutput) -> None:
    """Report the warnings and errors the Session recorded while it started, before any turn.

    Such as a connector it could not install: they come before the first turn, so its events do not
    carry them.
    """
    cursor: str | None = None
    while True:
        history = await session.list_history(page=harness_session.PageRequest(cursor=cursor, direction="forward"))
        for entry in history.page.items:
            # A turn's own notices reach the chat with that turn's events.
            if entry.turn_id is None and (line := _notice_line(entry)) is not None:
                output.notice(line)
        cursor = history.page.next_cursor
        if cursor is None:
            return


def _notice_line(entry: harness_session.HistoryEntry) -> str | None:
    """The line `agents chat` prints for a warning or error notice, or None for any other entry.

    Shared by the startup notices and a turn's own, so both read the same.
    """
    if isinstance(entry, harness_session.NoticeHistoryEntry) and entry.level != "info":
        # str(): a level a newer host added reads as an UnknownValue.
        return f"{str(entry.level).capitalize()}: {terminal_safe(entry.message)}"
    return None


async def run_turn(session: harness_session.SessionClient, text: str, output: ChatOutput) -> bool:
    """Send ``text`` as one turn, report it to ``output`` until the turn ends, and return whether it completed.

    A failed or cancelled turn returns False after it is reported, so a one-shot caller can exit nonzero.
    Any exception while the turn runs, such as Ctrl+C at an approval prompt or a cancelled task, interrupts
    the turn on the agent's side and waits until it has ended, which leaves the Session usable. Only this
    turn's events are reported: a turn interrupted before it can still be ending when the next one starts.
    """
    message: list[harness_session.ContentBlock] = [harness_session.TextContentBlock(text=text)]
    turn_id = await _start_turn(session, message)
    stream = _ReplyStream(output)
    try:
        async with contextlib.aclosing(session.events()) as events:
            async for event in events:
                payload = event.payload
                if _of_another_turn(payload, turn_id):
                    continue
                if isinstance(payload, harness_session.HistoryEntryAddedEvent):
                    stream.added(payload.entry)
                elif isinstance(payload, harness_session.HistoryEntryPatchedEvent):
                    stream.patched(payload)
                elif isinstance(payload, harness_session.HistoryEntryCompletedEvent):
                    stream.completed(payload.entry)
                elif isinstance(payload, harness_session.CallbackOpenedEvent):
                    # A prompt or notice must not land on the end of a reply that is still being written.
                    stream.close()
                    await _answer(session, payload.callback, output)
                elif isinstance(payload, harness_session.CallbackResolvedEvent):
                    stream.close()
                    _report_unanswered(payload, output)
                elif isinstance(payload, harness_session.TurnTerminatedEvent):
                    stream.close()
                    _report_termination(payload.turn.termination, output)
                    return isinstance(payload.turn.termination, harness_session.CompletedTermination)
    except harness_session.SessionEventStreamLostError:
        # The turn runs on: the caller says so, and how to follow it.
        raise
    except BaseException:
        await _stop_turn(session, turn_id)
        raise
    finally:
        # An error mid-reply, such as a lost stream, is printed by the caller: it must start on a line of its own.
        stream.close()
    raise ChatError(f"The session's events ended before its turn {turn_id} did.")


async def _start_turn(session: harness_session.SessionClient, message: list[harness_session.ContentBlock]) -> str:
    """Start the turn and return its id. Cancelled meanwhile, it still lets the start end, then stops the turn.

    The agent may have taken the start already: left alone, the turn would run on into the next one.
    """
    starting = asyncio.ensure_future(session.start_turn(message))
    try:
        return (await asyncio.shield(starting)).turn.id
    except asyncio.CancelledError:
        try:
            # Unlike a timeout around `await starting`, it never discards a start that ends as the wait gives up.
            await asyncio.wait([starting], timeout=_INTERRUPTED_TURN_END_SECONDS)
        finally:
            starting.cancel()
        # A start that failed or never came leaves no turn to stop.
        if starting.done() and not starting.cancelled() and starting.exception() is None:
            await _stop_turn(session, starting.result().turn.id)
        raise


def _of_another_turn(payload: harness_session.ClientEventPayload, turn_id: str) -> bool:
    """Whether the event is about another turn than ``turn_id``. A patch is not: it follows an entry already shown."""
    if isinstance(payload, harness_session.HistoryEntryAddedEvent | harness_session.HistoryEntryCompletedEvent):
        other = payload.entry.turn_id
    elif isinstance(payload, harness_session.CallbackOpenedEvent):
        other = payload.callback.turn_id
    elif isinstance(payload, harness_session.CallbackResolvedEvent):
        other = payload.turn_id
    elif isinstance(payload, harness_session.TurnTerminatedEvent):
        other = payload.turn.id
    else:
        return False
    return other is not None and other != turn_id


# How long an interrupted turn may take to report its end before the chat goes on without it.
_INTERRUPTED_TURN_END_SECONDS = 10


async def _stop_turn(session: harness_session.SessionClient, turn_id: str) -> None:
    """Interrupt the turn and wait until it has ended, so that it no longer writes once the chat goes on.

    A served or deployed agent confirms the interrupt before its turn has ended: without the wait, the rest
    of its reply and its end would come with the next turn's events. A turn that already ended refuses the
    interrupt, and is not waited for.
    """
    try:
        async with asyncio.timeout(_INTERRUPTED_TURN_END_SECONDS):
            await session.interrupt_turn(turn_id)
            # Its end may have been received already, by the stream the caller left.
            if _has_ended(session.state, turn_id):
                return
            async with contextlib.aclosing(session.events()) as events:
                async for event in events:
                    payload = event.payload
                    if isinstance(payload, harness_session.TurnTerminatedEvent) and payload.turn.id == turn_id:
                        return
    except Exception:  # noqa: BLE001 - the turn's own failure is the one to report
        logging.getLogger(__name__).debug("agents chat could not stop turn %s", turn_id, exc_info=True)


def _has_ended(state: harness_session.SessionState, turn_id: str) -> bool:
    turns = [] if state.turns is None else state.turns.items
    return any(turn.id == turn_id and turn.status == "terminated" for turn in turns)


class _ReplyStream:
    """Print each assistant message once, as it grows, whichever way the Session reports the growth.

    An in-process Session appends text with `append` patches; a served or deployed one replaces the whole
    entry. Tracking what was printed per entry, and printing only the new suffix, covers both.
    """

    def __init__(self, output: ChatOutput) -> None:
        self._output = output
        self._printed: dict[str, str] = {}
        self._open: str | None = None
        self._tool_names: dict[str, str] = {}
        self._finished: set[str] = set()
        # The generating result entries of running tools, by entry id: each one's tool call id and name, the
        # entry as its patches leave it, and the last partial result shown for it.
        self._running_tools: dict[str, _RunningTool] = {}

    def added(self, entry: harness_session.HistoryEntry) -> None:
        # An entry the runtime records whole, such as a tool call, is added already complete: show it
        # now; its completed event finds it finished. Only "generating" is still written: a status a
        # newer host added is complete too.
        if entry.generation_status != "generating":
            self.completed(entry)
        elif _is_assistant_message(entry):
            self._show(entry.id, _message_text(entry))
        elif isinstance(entry, harness_session.ToolResultHistoryEntry):
            self._running_tools[entry.id] = _RunningTool(
                tool_call_id=entry.tool_call_id,
                name=_display_name(entry.name or "tool"),
                # Dumped as the canonical patch helper does, nulls kept, so a `replace` of a null field applies.
                document=entry.model_dump(mode="json"),
            )
            self._show_partial_result(entry.id)

    def patched(self, event: harness_session.HistoryEntryPatchedEvent) -> None:
        running = self._running_tools.get(event.entry_id)
        if running is not None:
            # A served or deployed Session can change the result piece by piece, so the partial result shown
            # is read from the patched entry, not from the patches.
            for patch in event.patches:
                running.apply(patch)
            self._show_partial_result(event.entry_id)
            return
        if event.entry_id not in self._printed:
            return
        current = self._printed[event.entry_id]
        for patch in event.patches:
            if isinstance(patch, harness_session.JsonPatchAppendOperation) and patch.path == "/content/0/text":
                current += patch.value
            elif isinstance(patch, harness_session.JsonPatchReplaceOperation):
                if patch.path == "/content/0/text" and isinstance(patch.value, str):
                    current = patch.value
                elif patch.path == "":
                    current = _text_of_entry_value(patch.value, default=current)
        self._show(event.entry_id, current)

    def completed(self, entry: harness_session.HistoryEntry) -> None:
        if entry.id in self._finished:
            return
        self._finished.add(entry.id)
        if _is_assistant_message(entry):
            self._show(entry.id, _message_text(entry))
            self._finish(entry.id)
        elif isinstance(entry, harness_session.ToolCallHistoryEntry):
            self._end_reply()
            name = _display_name(entry.name)
            self._tool_names[entry.tool_call_id] = name
            self._output.tool_call(name, entry.arguments)
        elif isinstance(entry, harness_session.ToolResultHistoryEntry):
            self._end_reply()
            self._running_tools.pop(entry.id, None)
            name = self._tool_names.get(entry.tool_call_id) or _display_name(entry.name or "tool")
            self._output.tool_result(name, terminal_safe(entry.error.message) if entry.error else None)
        elif isinstance(entry, harness_session.ErrorHistoryEntry):
            self._end_reply()
            self._output.notice(f"Error: {terminal_safe(entry.error.message)}")
        elif (line := _notice_line(entry)) is not None:
            self._end_reply()
            self._output.notice(line)

    def close(self) -> None:
        self._end_reply()

    def _show_partial_result(self, entry_id: str) -> None:
        running = self._running_tools[entry_id]
        text = _partial_result_text(running.document.get("result"))
        # A served or deployed Session can resend the whole entry: a partial result already shown is not repeated.
        if text is None or text == running.shown:
            return
        running.shown = text
        self._end_reply()
        self._output.tool_partial_result(self._tool_names.get(running.tool_call_id) or running.name, text)

    def _show(self, entry_id: str, text: str) -> None:
        if self._open is not None and self._open != entry_id:
            self._end_reply()
        printed = self._printed.get(entry_id, "")
        # Registered even while empty: `patched` only follows entries it has seen added.
        self._printed[entry_id] = printed
        if text == printed:
            return
        if not text.startswith(printed):
            # The entry was rewritten. What is on screen cannot be unprinted, so end that line and print the
            # corrected text in full; later growth then continues from the correction.
            if self._open == entry_id:
                self._end_reply()
            printed = ""
        self._open = entry_id
        self._output.reply(terminal_safe(text[len(printed) :], keep_newlines=True))
        self._printed[entry_id] = text

    def _finish(self, entry_id: str) -> None:
        if self._open == entry_id:
            self._end_reply()

    def _end_reply(self) -> None:
        if self._open is not None:
            self._open = None
            self._output.reply_done()


def _is_assistant_message(entry: harness_session.HistoryEntry) -> TypeGuard[harness_session.MessageHistoryEntry]:
    return isinstance(entry, harness_session.MessageHistoryEntry) and entry.role == "assistant"


def _message_text(entry: harness_session.MessageHistoryEntry) -> str:
    return "".join(_block_text(block) for block in entry.content)


def _block_text(block: harness_session.ContentBlock) -> str:
    """What the chat prints of one block: its text, ``[<type>]`` for a block type this SDK does not know."""
    if isinstance(block, harness_session.TextContentBlock):
        return block.text
    if isinstance(block, harness_session.UnknownContentBlock):
        return f"[{block.original_type}]"
    return ""


class _ReplacedTextBlock(BaseModel):
    type: Literal["text"]
    text: StrictStr


class _ReplacedEntry(BaseModel):
    """A whole entry a patch replaces, read leniently: a block other than a text block is kept as it came."""

    content: list[Annotated[_ReplacedTextBlock | JsonValue, Field(union_mode="left_to_right")]]


class _RunningTool:
    """A running tool's generating result entry, kept as the JSON document its patches change."""

    def __init__(self, *, tool_call_id: str, name: str, document: dict[str, Any]) -> None:
        self.tool_call_id = tool_call_id
        self.name = name
        self.document = document
        self.shown: str | None = None

    def apply(self, patch: harness_session.JsonPatchOperation) -> None:
        operation = patch.model_dump(mode="json", by_alias=True)
        if operation.get("path") == "" and operation.get("op") in ("add", "replace"):
            value = operation.get("value")
            if isinstance(value, dict):
                self.document = value
            return
        apply_patch(self.document, operation)


def _partial_result_text(value: JsonValue) -> str | None:
    """A partial result as text: a string as it is, the text of content blocks, other values as JSON."""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, list) and value and all(_is_content_block(block) for block in value):
        return "\n".join(_json_block_text(block) for block in value if isinstance(block, dict))
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _is_content_block(value: JsonValue) -> bool:
    # A typed object of a type the protocol does not define, such as {"type": "scene"}, is the tool's own
    # data: the adapter keeps it as an unknown block, but it is shown as JSON.
    try:
        block = harness_session.ContentBlockAdapter.validate_python(value)
    except ValidationError:
        return False
    return not isinstance(block, UnknownContentBlock)


def _json_block_text(block: dict[str, JsonValue]) -> str:
    text = block.get("text")
    if block.get("type") == "text" and isinstance(text, str):
        return text
    return f"[{block.get('type')}]"


def _text_of_entry_value(value: JsonValue, *, default: str) -> str:
    try:
        entry = _ReplacedEntry.model_validate(value)
    except ValidationError:
        return default
    texts: list[str] = []
    for block in entry.content:
        if isinstance(block, _ReplacedTextBlock):
            texts.append(block.text)
            continue
        try:
            known = harness_session.ContentBlockAdapter.validate_python(block)
        except ValidationError:
            continue
        if isinstance(known, harness_session.UnknownContentBlock):
            texts.append(_block_text(known))
    return "".join(texts)


# The namespace the harness gives tools an agent defines itself; approvals name them without it.
_DEFAULT_TOOL_NAMESPACE = "client."


def _display_name(name: str) -> str:
    """``name`` as the approval prompt shows it: without the default namespace, with any other one."""
    return name.removeprefix(_DEFAULT_TOOL_NAMESPACE)


@contextlib.contextmanager
def _interruptible() -> Iterator[None]:
    """Let Ctrl+C raise KeyboardInterrupt inside a blocking prompt.

    Under ``asyncio.run`` the first Ctrl+C only cancels the main task, which a prompt blocking the loop
    never sees; the second then cancels the deny sent after it. The default handler raises at once.
    """
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    previous = signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, previous)


async def _answer(
    session: harness_session.SessionClient, callback: harness_session.SessionCallback, output: ChatOutput
) -> None:
    if isinstance(callback, harness_session.ApprovalCallback):
        try:
            with _interruptible():
                answer = output.ask_approval(callback)
        except BaseException:
            # The user gave up on the question (Ctrl+C at the prompt). Deny the call so the callback does
            # not stay open until its deadline, then let the interruption end the turn.
            await session.answer_callback(
                harness_session.CallbackResult(callback_id=callback.id, output={"decision": "deny"})
            )
            raise
        decision: JsonValue = (
            {"decision": "deny"} if answer is ApprovalAnswer.DENY else {"decision": "allow", "scope": answer.value}
        )
        await session.answer_callback(harness_session.CallbackResult(callback_id=callback.id, output=decision))
        return
    # Client tools, user input and the like need the application that defines them; a terminal cannot
    # stand in for it. Refusing at once lets the turn go on instead of waiting for the callback's deadline.
    output.notice(f"The agent asked for a {callback.kind} callback, which `agents chat` cannot answer; refused.")
    await session.answer_callback(
        harness_session.CallbackResult(
            callback_id=callback.id,
            error=harness_session.ProtocolError(
                message=f"agents chat cannot answer {callback.kind} callbacks", code="unsupported_callback"
            ),
        )
    )


def _report_unanswered(event: harness_session.CallbackResolvedEvent, output: ChatOutput) -> None:
    outcome = event.outcome
    if isinstance(outcome, harness_session.FailedCallbackOutcome) and outcome.error.code == "callback_timed_out":
        output.notice("A callback timed out before it was answered.")


def _report_termination(termination: harness_session.Termination | None, output: ChatOutput) -> None:
    if isinstance(termination, harness_session.FailedTermination):
        output.turn_failed(terminal_safe(termination.error.message))
    elif isinstance(termination, harness_session.CancelledTermination):
        output.turn_cancelled(termination.reason)
    elif isinstance(termination, harness_session.UnknownTermination):
        output.notice(f"The turn ended: {terminal_safe(termination.original_outcome)}.")
