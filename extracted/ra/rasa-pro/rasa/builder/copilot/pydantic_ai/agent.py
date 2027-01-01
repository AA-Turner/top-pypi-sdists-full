from __future__ import annotations

import asyncio
import importlib.resources
import uuid
from collections.abc import AsyncGenerator, AsyncIterator, Sequence
from contextlib import aclosing
from typing import TYPE_CHECKING, Any, TypeGuard

import structlog
from jinja2 import Template

try:
    from pydantic_ai import Agent, RunContext
    from pydantic_ai.capabilities import AgentCapability
    from pydantic_ai.capabilities.hooks import Hooks
    from pydantic_ai.mcp import MCPToolset
    from pydantic_ai.messages import (
        FunctionToolCallEvent,
        FunctionToolResultEvent,
        ToolReturnPart,
    )
    from pydantic_ai.output import OutputSpec
    from pydantic_ai.settings import ModelSettings
    from pydantic_ai.tools import ToolDefinition
    from pydantic_ai.usage import UsageLimits
except ImportError as exc:
    raise ImportError(
        "pydantic-ai-slim is required for Copilot v2. "
        "Install with: pip install rasa-pro[copilot-v2]"
    ) from exc

from rasa.builder import config as builder_config
from rasa.builder.copilot.constants import (
    COPILOT_LAST_USER_MESSAGE_CONTEXT_PROMPT_FILE_AGENT,
    COPILOT_PROMPTS_DIR,
    TOOL_CREATE_BRANCH,
)
from rasa.builder.copilot.mcp_server.constants import (
    MCP_IN_PROCESS_AGENT_TOOL_NAMES,
    MCP_REMOTE_EVAL_TOOL_NAMES,
    MCP_V1_ONLY_TOOL_NAMES,
)
from rasa.builder.copilot.message_classifier.message_classifier import (
    MessageClassifier,
)
from rasa.builder.copilot.message_classifier.models import (
    ClassificationRequest,
    ClassificationTurn,
)
from rasa.builder.copilot.pydantic_ai import ag_ui_events, classifier_response
from rasa.builder.copilot.pydantic_ai.actions import ActionHandlers, action_handlers_of
from rasa.builder.copilot.pydantic_ai.branch_tool import register_branch_tool
from rasa.builder.copilot.pydantic_ai.config import PydanticAIConfig
from rasa.builder.copilot.pydantic_ai.conversation_tools import (
    register_conversation_tools,
)
from rasa.builder.copilot.pydantic_ai.custom_events import (
    custom_event_output_types_of,
    custom_event_outputs_of,
    output_custom_event,
    output_tool_names,
)
from rasa.builder.copilot.pydantic_ai.discard_tool import register_discard_tool
from rasa.builder.copilot.pydantic_ai.document_search import (
    register_document_search_tools,
)
from rasa.builder.copilot.pydantic_ai.event_mapper import AgUiEventMapper
from rasa.builder.copilot.pydantic_ai.file_tools import register_file_tools
from rasa.builder.copilot.pydantic_ai.hooks import (
    build_persist_after_run_hook,
    persist_turn,
)
from rasa.builder.copilot.pydantic_ai.instrumentation import build_instrumentation
from rasa.builder.copilot.pydantic_ai.keep_tool import register_keep_tool
from rasa.builder.copilot.pydantic_ai.leftover_changes import (
    read_leftover_changes,
    render_leftover_changes,
)
from rasa.builder.copilot.pydantic_ai.mcp_calls import (
    MCP_TOOL_MAX_RETRIES,
    call_mcp_tool_for_agent,
)
from rasa.builder.copilot.pydantic_ai.model_registry import (
    build_model_settings,
    resolve_model,
)
from rasa.builder.copilot.pydantic_ai.persisted_messages import (
    UnresolvedStop,
    rows_for_text_turn,
    trailing_user_text,
    unresolved_stop_of,
)
from rasa.builder.copilot.pydantic_ai.plan import PLAN_TOOL_NAME, register_plan_tool
from rasa.builder.copilot.pydantic_ai.prompt_loader import (
    agent_not_running_guidance,
    branching_guidance,
    load_system_prompt,
    run_uses_mantle,
    skills_guidance,
)
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.copilot.pydantic_ai.run_errors import run_error_event
from rasa.builder.copilot.pydantic_ai.run_modes import active_run_modes, run_modes_of
from rasa.builder.copilot.pydantic_ai.secret_references import (
    build_secret_references_capability,
    replace_secrets_with_references,
)
from rasa.builder.copilot.pydantic_ai.skills import (
    LoadedSkillTracker,
    register_skill_tools,
    select_skills,
    skill_capabilities,
)
from rasa.builder.copilot.pydantic_ai.status_tools import register_status_tools
from rasa.builder.copilot.pydantic_ai.train_tool import register_train_tool
from rasa.builder.copilot.pydantic_ai.types import Message, RunHost, RunRequest
from rasa.builder.copilot.pydantic_ai.worker_stream import (
    WorkerCancelled,
    stream_in_worker,
)
from rasa.builder.copilot.tracker_context_formatting import (
    format_conversation_history,
    format_current_state,
    format_tracker_event_attachments,
)
from rasa.builder.telemetry.langfuse_integration.constants import (
    COPILOT_V2_AGENT_NAME,
)
from rasa.shared.constants import PACKAGE_NAME

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from rasa.builder.copilot.message_classifier.models import (
        MessageClassifierResult,
    )
    from rasa.builder.copilot.models import ResponseCategory
    from rasa.builder.copilot.pydantic_ai.hooks import EndOfRunHook
    from rasa.builder.copilot.pydantic_ai.run_stop import RunStop
    from rasa.builder.copilot.pydantic_ai.thread_store import ThreadStore
    from rasa.builder.copilot.skill_catalog import CopilotSkill
    from rasa.builder.shared.tracker_context import TrackerContext

    TrackerContextResolver = Callable[[str | None], Awaitable["TrackerContext | None"]]

structlogger = structlog.get_logger()

# Added to the latest user message when the thread's previous turn was stopped.
PREVIOUS_TURN_STOPPED_NOTE = (
    "Your previous turn was stopped by the user before it finished."
)
# Added instead when the previous turn left a stopped turn's files undecided.
STOP_DECISION_PENDING_NOTE = (
    "A turn of yours was stopped earlier, and the user has not said yet whether "
    "to keep the changes it left."
)


class PydanticAICopilot:
    """Copilot v2 runtime — single-turn streaming with MCP read/write tools.

    When a ``thread_store`` is supplied, each completed turn is persisted via a
    native PydanticAI ``after_run`` hook so conversation history survives across
    requests and restarts. A stopped turn is saved as far as it streamed.

    ``capabilities`` add features to every run without code in this core. A
    capability that is also :class:`CustomEventOutputs` can end a run with a
    custom event, and one that is also a :class:`RunMode` is active only in some
    runs.
    ``action_handlers`` handle click actions, which run with no agent run.
    """

    def __init__(
        self,
        config: PydanticAIConfig | None = None,
        thread_store: "ThreadStore | None" = None,
        capabilities: Sequence[AgentCapability[CopilotRunContext]] = (),
        action_handlers: Sequence[ActionHandlers] = (),
    ) -> None:
        self._config = config or PydanticAIConfig()
        self._thread_store = thread_store
        self._capabilities = tuple(capabilities)
        self._custom_event_outputs = custom_event_outputs_of(self._capabilities)
        self._run_modes = run_modes_of(self._capabilities)
        self._action_handlers = action_handlers_of(action_handlers)
        # Triage layer: classify-then-route, gated exactly like v1. Flag off
        # means no classifier is built, no classification runs, and no
        # message_metadata event is ever emitted.
        self._classifier: MessageClassifier | None = (
            MessageClassifier(
                chat_history_size=builder_config.MESSAGE_CLASSIFIER_CHAT_HISTORY_SIZE
            )
            if builder_config.ORCHESTRATOR_ENABLED
            else None
        )
        self._last_user_message_context_prompt_template = Template(
            importlib.resources.read_text(
                f"{PACKAGE_NAME}.{COPILOT_PROMPTS_DIR}",
                COPILOT_LAST_USER_MESSAGE_CONTEXT_PROMPT_FILE_AGENT,
            )
        )
        self._agent: Agent[CopilotRunContext, str] = self._build_agent()

    async def build_run_context(
        self, request: RunRequest, host: RunHost
    ) -> CopilotRunContext:
        """Build the deps of one run: an agent turn, or a click action's handler.

        This is the run's one decision on the engine: an empty agent counts as
        Mantle. The active run modes follow from the request and the host.
        """
        active_modes = active_run_modes(self._run_modes, request, host)
        run_context = CopilotRunContext(
            request=request,
            project_path=host.project_path,
            agent_id=host.agent_id,
            user_id=host.user_id,
            commit_author=host.commit_author,
            assistant_id=host.assistant_id,
            agent_empty=host.agent_empty,
            workspace=host.workspace,
            git_service=host.git_service,
            remote_eval=host.remote_eval,
            model_service=host.model_service,
            uses_mantle_layout=await asyncio.to_thread(
                run_uses_mantle, host.project_path, host.agent_empty
            ),
            custom_event_outputs=self._custom_event_outputs,
            active_modes=frozenset(run_mode.mode_name for run_mode in active_modes),
        )
        # Off the event loop: the first call reads the packaged skills from disk.
        run_context.skills = await asyncio.to_thread(
            select_skills, run_context.engine_version
        )
        return run_context

    def action_handler(self, action: object) -> ActionHandlers | None:
        """Return the capability that handles *action*, or None for an unknown one."""
        if not isinstance(action, dict):
            return None
        action_type = action.get("type")
        if not isinstance(action_type, str):
            return None
        return self._action_handlers.get(action_type)

    async def stream_ag_ui_events(
        self,
        request: RunRequest,
        host: RunHost | None = None,
        end_of_run_hook: EndOfRunHook | None = None,
        *,
        tracker_context_resolver: "TrackerContextResolver | None" = None,
        run_stop: "RunStop | None" = None,
    ) -> AsyncGenerator[dict[str, object], None]:
        """Run one Copilot v2 turn and yield its AG-UI events.

        After ``RUN_STARTED`` the turn is triaged. A run with an active run mode
        that skips the classifier skips the triage: plan mode does, because a
        first description of an agent can look like role play to the
        classifier. Only the agent path builds the run's deps.
        Whenever the classifier returns at all, its category is announced in a
        CUSTOM
        ``message_metadata`` event; when that category is a cheap one, the
        templated reply is streamed and the turn is persisted here — the
        ``after_run`` hook never fires on a bypassed agent. Any triage failure
        degrades to the full agent path, which is byte-identical to the
        pre-triage stream. After the triage the thread store tells whether the
        thread's previous turn was stopped; such a turn always takes the agent
        path, even for a cheap category, so it can keep or discard the files the
        stop left changed.

        ``project_path`` is the server-resolved directory the file tools and the
        end-of-run commit hook operate on; it is never taken from the client.
        ``agent_id`` names the same agent for the MCP toolset, which attaches it
        to every tool call's ``_meta`` so the (per-process) MCP server can
        resolve the matching workspace.
        ``workspace`` is passed only when the client opted into branching: the
        run then offers ``create_branch`` and may move onto a new branch, whose
        checkout the file tools, the commit hook and the MCP toolset follow.
        ``tracker_context_resolver`` is awaited with the request's session id
        only on the agent path — templated turns build no prompt to ground.
        ``host`` goes to :meth:`build_run_context`; without one the run has no
        project, agent or caller.
        ``run_stop`` lets the host stop an agent turn: once its stop is
        requested, the agent run is cancelled and the turn ends with a stopped
        RUN_FINISHED. ``None`` runs the turn to its end. A stop requested before
        the triage and that read return skips the templated reply and the agent
        run. Once the turn no longer acts on a stop, during a templated reply,
        once the ``after_run`` hook starts saving the turn, or once the agent
        run ended, ``run_stop`` is closed so later stops are refused.
        """
        host = host or RunHost()
        message_id = f"msg-{uuid.uuid4().hex}"
        yield ag_ui_events.run_started(request.thread_id, request.run_id)

        skips_classifier = any(
            run_mode.skips_classifier
            for run_mode in active_run_modes(self._run_modes, request, host)
        )
        classification = None if skips_classifier else await self._classify(request)
        if classification is not None:
            # Emitted on both branches. The category is settled here, and the
            # turn's trace needs it whichever way the turn is then served —
            # scoped to the templated branch, it left every agent-path trace
            # with no category at all, indistinguishable from a turn where the
            # classifier never ran. Widening it loses nothing:
            # ``requires_full_copilot`` is a pure function of the category, so
            # a consumer still reads the branch off this one value.
            yield ag_ui_events.message_metadata(classification.category.value)
        # Read before the stop check: an await between that check and the
        # templated branch closing ``run_stop`` would let a stop be accepted and
        # then ignored.
        unresolved_stop: UnresolvedStop | None = None
        if run_stop is None or not run_stop.requested.is_set():
            unresolved_stop = await self._read_unresolved_stop(request.thread_id)
        turn: AsyncGenerator[dict[str, object], None]
        if run_stop is not None and run_stop.requested.is_set():
            # Stopped during triage: save the user message, start no agent.
            triage_context = CopilotRunContext(
                request=request,
                agent_id=host.agent_id,
                custom_event_outputs=self._custom_event_outputs,
            )
            turn = self._stopped_turn(
                triage_context, AgUiEventMapper(message_id=message_id)
            )
        elif _serves_templated_reply(
            classification, request, follows_a_stop=unresolved_stop is not None
        ):
            if run_stop is not None:
                run_stop.close()
            turn = self._templated_turn(request, classification.category, message_id)
        else:
            run_context = await self.build_run_context(request, host)
            run_context.unresolved_stop = unresolved_stop
            turn = self._agent_turn(
                run_context,
                message_id,
                end_of_run_hook,
                tracker_context_resolver,
                run_stop,
            )

        async with aclosing(turn) as events:
            async for event in events:
                yield event

    async def _templated_turn(
        self,
        request: RunRequest,
        category: "ResponseCategory",
        message_id: str,
    ) -> AsyncGenerator[dict[str, object], None]:
        """Stream a classifier-served turn, terminated by RUN_FINISHED or RUN_ERROR."""
        try:
            async for event in self._stream_templated_reply(
                request, category, message_id
            ):
                yield event
            yield ag_ui_events.run_finished(request.thread_id, request.run_id)
        except Exception as exc:
            yield run_error_event(exc, request.thread_id)

    async def _agent_turn(
        self,
        run_context: CopilotRunContext,
        message_id: str,
        end_of_run_hook: EndOfRunHook | None,
        tracker_context_resolver: "TrackerContextResolver | None",
        run_stop: "RunStop | None",
    ) -> AsyncGenerator[dict[str, object], None]:
        """Stream a full agent turn, terminated by RUN_FINISHED or RUN_ERROR.

        A stopped turn ends with a RUN_FINISHED whose ``result`` is
        ``{"stopped": true}``.
        """
        request = run_context.request
        mapper = AgUiEventMapper(
            message_id=message_id,
            output_tool_names=output_tool_names(self._custom_event_outputs),
        )
        if run_stop is None or not run_stop.requested.is_set():
            await self._resolve_tracker_context(run_context, tracker_context_resolver)
            await self._resolve_leftover_changes(run_context)

        # The persist hook reads it to refuse a stop once the turn is saved.
        run_context.run_stop = run_stop
        runtime_events = stream_in_worker(
            self._stream_runtime_events(request, run_context, mapper),
            self._config.stream_event_timeout,
            cancel=run_stop.requested if run_stop is not None else None,
        )
        try:
            try:
                async with aclosing(runtime_events) as events:
                    async for event in events:
                        yield event
            finally:
                if run_stop is not None:
                    run_stop.close()
            if run_stop is not None and run_stop.requested.is_set():
                # Accepted just as the run ended: still a stop, as promised.
                raise WorkerCancelled

            # Flush any section the mapper left open (text or reasoning). On the
            # normal path this also runs before the end-of-run hook so the turn
            # is fully bracketed before any commit event.
            for event in mapper.close():
                yield event

            # End-of-run hook: runs after the turn completes, before RUN_FINISHED.
            if end_of_run_hook is not None:
                async with aclosing(end_of_run_hook(run_context)) as hook_events:
                    # A deadline spanning a ``yield`` would time the client too.
                    final_events = []
                    async with asyncio.timeout(self._config.stream_event_timeout):
                        async for event in hook_events:
                            final_events.append(event)
                for event in final_events:
                    yield event
            yield ag_ui_events.run_finished(request.thread_id, request.run_id)
        except WorkerCancelled:
            async for event in self._stopped_turn(run_context, mapper):
                yield event
        except Exception as exc:
            # Close every open section (text and reasoning) before erroring so
            # the frontend is never left stuck mid-stream. ``close`` is
            # idempotent, so a section already flushed on the normal path above
            # yields nothing here.
            for event in mapper.close():
                yield event
            yield run_error_event(exc, request.thread_id)

    async def _stopped_turn(
        self, run_context: CopilotRunContext, mapper: AgUiEventMapper
    ) -> AsyncGenerator[dict[str, object], None]:
        """End a turn the user stopped: save it, close the stream, finish as stopped."""
        request = run_context.request
        await self._persist_stopped_turn(run_context)
        for event in mapper.close_stopped():
            yield event
        yield ag_ui_events.run_finished(
            request.thread_id, request.run_id, result={"stopped": True}
        )

    async def _persist_stopped_turn(self, run_context: CopilotRunContext) -> None:
        """Save what a stopped turn produced, then the ``run_stopped`` row.

        The cancelled run never fires the ``after_run`` hook. Changed files are
        not committed. Tool results that finished after the last model request
        never passed through the secret references capability, so the saved
        messages get the references here.
        """
        request = run_context.request
        structlogger.info(
            "copilot_v2.run.stopped",
            thread_id=request.thread_id,
            run_id=request.run_id,
        )
        if self._thread_store is None:
            return
        messages = run_context.progress.messages_at_stop(
            output_tool_names(self._custom_event_outputs)
        )
        await persist_turn(
            self._thread_store,
            run_context,
            replace_secrets_with_references(messages),
            self._config.stream_event_timeout,
            stopped=True,
        )

    async def _classify(self, request: RunRequest) -> "MessageClassifierResult | None":
        """Triage the request; ``None`` means take the full agent path.

        The fail-open boundary is this whole step: adapter errors, classifier
        errors, and a request with no user turn all degrade to the agent path
        with a warning — a turn must never fail because of the triage layer.
        """
        if self._classifier is None:
            return None
        try:
            classification_request = _classification_request_from_run_request(request)
            if classification_request is None:
                structlogger.warning(
                    "copilot_v2.triage.no_user_turn",
                    thread_id=request.thread_id,
                )
                return None
            async with asyncio.timeout(self._config.stream_event_timeout):
                return await self._classifier.classify(classification_request)
        except Exception as exc:
            # Exception text can embed user content; log type + id only.
            structlogger.warning(
                "copilot_v2.triage.failed",
                error_type=type(exc).__name__,
                thread_id=request.thread_id,
            )
            return None

    async def _stream_templated_reply(
        self,
        request: RunRequest,
        category: "ResponseCategory",
        message_id: str,
    ) -> AsyncIterator[dict[str, object]]:
        """Resolve, persist, then stream the templated reply, tagged with category.

        The reply text is accumulated from the response module's own events
        (buffered, not yielded yet) so it stays the sole authority on reply
        content, including its missing-template fallback. Persistence happens
        *before* any event is exposed to the caller — mirroring the
        preflight's refused-turn path — so a client disconnect mid-stream can
        never drop the turn from the thread store. ``message_metadata`` is
        not emitted here — the caller emits it for both branches as soon as
        the category is known.
        """
        buffered_events: list[dict[str, object]] = []
        reply_parts: list[str] = []
        async for event in classifier_response.stream_templated_reply(
            category, message_id
        ):
            if event["type"] == "TEXT_MESSAGE_CONTENT":
                reply_parts.append(str(event["delta"]))
            buffered_events.append(event)
        await self._persist_templated_turn(
            request, "".join(reply_parts), category, message_id
        )
        for event in buffered_events:
            yield event

    async def _persist_templated_turn(
        self,
        request: RunRequest,
        reply_text: str,
        category: "ResponseCategory",
        message_id: str,
    ) -> None:
        """Persist a classifier-served turn to the thread store, best-effort.

        The ``after_run`` hook never fires when the agent is bypassed, so the
        templated branch writes the user message and reply itself — the thread
        store is v2's source of truth and every user-visible reply must land in
        it. Same warn-and-continue contract as the hook.
        """
        if self._thread_store is None:
            return
        rows = rows_for_text_turn(
            user_text=trailing_user_text(request.messages),
            assistant_text=reply_text,
            response_category=category.value,
            assistant_message_id=message_id,
            plan_answers=request.plan_answers,
        )
        try:
            async with asyncio.timeout(self._config.stream_event_timeout):
                await self._thread_store.append_messages(request.thread_id, rows)
        except Exception as exc:
            structlogger.warning(
                "copilot_v2.templated_turn.persist_failed",
                error_type=type(exc).__name__,
                thread_id=request.thread_id,
            )

    async def _record_thread_branch(self, thread_id: str, branch: str) -> None:
        """Record the branch the copilot just created as the thread's branch.

        Written when the branch is created rather than at the end of the run, so
        a client switching threads mid-run already sees it. Best-effort: a store
        failure is logged and never breaks the stream.
        """
        if self._thread_store is None:
            return
        try:
            async with asyncio.timeout(self._config.stream_event_timeout):
                await self._thread_store.set_thread_branch(thread_id, branch)
        except Exception as exc:
            structlogger.warning(
                "copilot_v2.thread_branch.record_failed",
                error_type=type(exc).__name__,
                thread_id=thread_id,
            )

    async def _resolve_tracker_context(
        self,
        run_context: CopilotRunContext,
        tracker_context_resolver: "TrackerContextResolver | None",
    ) -> None:
        """Resolve tracker context onto the run context, degrading on failure.

        Runs only on the agent path, after RUN_STARTED, so the already-open SSE
        stream is never silent while the tracker store or the guardrails
        service round-trips. Any failure degrades to a context-free prompt —
        asking the Copilot must never fail because the Inspector session is
        stale or a dependency is down.
        """
        if tracker_context_resolver is None:
            return
        try:
            async with asyncio.timeout(self._config.stream_event_timeout):
                run_context.tracker_context = await tracker_context_resolver(
                    run_context.request.session_id
                )
        except Exception as exc:
            # Exception text can embed user/tracker content; log type + id only.
            structlogger.warning(
                "copilot_v2.tracker_context.resolve_failed",
                error_type=type(exc).__name__,
                session_id=run_context.request.session_id,
            )

    async def _read_unresolved_stop(self, thread_id: str) -> UnresolvedStop | None:
        """Read from the thread store what the previous turn left open after a stop.

        Best-effort like :meth:`_resolve_tracker_context`: without a thread
        store, or when the read fails or times out, nothing counts as open, so
        the prompt only misses the note and a templated reply stays possible.
        """
        if self._thread_store is None:
            return None
        try:
            async with asyncio.timeout(self._config.stream_event_timeout):
                rows = await self._thread_store.get_messages(thread_id)
        except Exception as exc:
            structlogger.warning(
                "copilot_v2.previous_turn.read_failed",
                error_type=type(exc).__name__,
                thread_id=thread_id,
            )
            return None
        return unresolved_stop_of(rows)

    async def _resolve_leftover_changes(self, run_context: CopilotRunContext) -> None:
        """Read the files a stopped turn left changed since the last commit.

        Git is read only when the previous turn was stopped or left a stopped
        turn's files undecided, and the run has a project. Best-effort like
        :meth:`_read_unresolved_stop`: a git failure or timeout leaves
        ``leftover_changes`` unset, so the prompt keeps only the note.
        """
        if run_context.unresolved_stop is None or run_context.project_path is None:
            return
        try:
            async with asyncio.timeout(self._config.stream_event_timeout):
                run_context.leftover_changes = await read_leftover_changes(
                    run_context.project_path
                )
        except Exception as exc:
            structlogger.warning(
                "copilot_v2.run.leftover_changes_failed",
                error_type=type(exc).__name__,
                thread_id=run_context.request.thread_id,
                run_id=run_context.request.run_id,
            )

    def _render_last_user_message_context(
        self, run_context: CopilotRunContext
    ) -> str | None:
        """Render the context block for the final user turn.

        :data:`PREVIOUS_TURN_STOPPED_NOTE` comes first when the previous turn was
        stopped, or :data:`STOP_DECISION_PENDING_NOTE` when it left a stopped
        turn's files undecided, followed on the next line by the files left
        changed when they could be read. Returns ``None`` when there is no note, no
        tracker context and no attachments so the prompt stays byte-identical
        to a context-free run. The tracker-context gate is on the inputs, not
        on formatter output truthiness, because
        ``format_conversation_history(None)`` returns a truthy empty-history
        JSON blob that would otherwise always render it.
        """
        request = run_context.request
        sections: list[str] = []
        unresolved_stop_note = self._render_unresolved_stop(run_context)
        if unresolved_stop_note is not None:
            sections.append(unresolved_stop_note)
        if run_context.tracker_context is not None or request.attachments:
            sections.append(
                self._last_user_message_context_prompt_template.render(
                    current_conversation=format_conversation_history(
                        run_context.tracker_context
                    ),
                    current_state=format_current_state(run_context.tracker_context),
                    attachments=format_tracker_event_attachments(
                        list(request.attachments)
                    ),
                )
            )
        return "\n\n".join(sections) or None

    @staticmethod
    def _render_unresolved_stop(run_context: CopilotRunContext) -> str | None:
        """Render the note on an unresolved stop, with the leftover changes.

        Returns ``None`` when nothing is open, and when a pending decision has
        no files left to decide on, for example because another thread's turn
        committed them.
        """
        unresolved_stop = run_context.unresolved_stop
        leftover_changes = run_context.leftover_changes
        if unresolved_stop is None:
            return None
        if unresolved_stop is UnresolvedStop.STOPPED:
            note = PREVIOUS_TURN_STOPPED_NOTE
        elif leftover_changes is not None and not leftover_changes.files:
            return None
        else:
            note = STOP_DECISION_PENDING_NOTE
        if leftover_changes is None:
            return note
        return f"{note}\n{render_leftover_changes(leftover_changes)}"

    def _build_agent(self) -> Agent[CopilotRunContext, str]:
        """Build the PydanticAI agent wired with MCP, file, and plan tools.

        The ``Instrumentation`` capability emits OpenTelemetry GenAI spans for
        the agent run, every model request, and every tool call — native, plan,
        document-search, and MCP tools alike, since they all execute through
        the same toolset path. Langfuse exports pydantic-ai's spans (see
        ``should_export_span``), so those spans need no adapter; they only need
        the parent span the web layer opens per turn. Instrumentation is
        unconditional: with no provider configured the spans are non-recording.

        When a thread store is configured, a native ``after_run`` hook is
        registered so the completed turn is persisted once the run finishes.
        Ordering between the two capabilities does not matter —
        ``Instrumentation`` declares itself outermost, so the persist hook runs
        inside the run span and its duration is counted in the turn.

        The MCP toolset is shared by every agent the builder serves: each call
        names the run's agent in ``_meta`` (``call_mcp_tool_for_agent``) so
        the (per-process) MCP server resolves the matching workspace, and a
        per-run filter hides the tools that need an in-process agent and the
        CALM v1 tools on a Mantle project.

        The system prompt is registered as a function rather than a static
        string: the agent is built once per process while the project
        directory arrives per request, so the CALM-v1/Mantle prompt choice has
        to be made from the run's deps.
        """
        server = MCPToolset(
            self._config.mcp_url,
            max_retries=MCP_TOOL_MAX_RETRIES,
            read_timeout=self._config.stream_event_timeout,
            process_tool_call=call_mcp_tool_for_agent,
        ).filtered(_offers_mcp_tool)
        capabilities: list[AgentCapability[CopilotRunContext]] = [
            build_instrumentation(),
            build_secret_references_capability(),
        ]
        if self._thread_store is not None:
            capabilities.append(
                Hooks(
                    after_run=build_persist_after_run_hook(
                        self._thread_store, self._config.stream_event_timeout
                    )
                )
            )
        capabilities.extend(self._capabilities)
        agent = Agent(
            self._config.model_name,
            # The provider client is built per run, so the service also runs
            # while no provider key is set.
            defer_model_check=True,
            name=COPILOT_V2_AGENT_NAME,
            deps_type=CopilotRunContext,
            output_type=str,
            toolsets=[server],
            capabilities=capabilities,
            # A custom event output must stop the other tool calls of its response.
            end_strategy="early",
            tool_timeout=self._config.stream_event_timeout,
            model_settings=ModelSettings(timeout=self._config.stream_event_timeout),
        )
        agent.system_prompt(_engine_system_prompt)
        register_file_tools(agent)
        register_plan_tool(agent)
        register_branch_tool(agent)
        register_discard_tool(agent)
        register_keep_tool(agent)
        register_train_tool(agent)
        register_status_tools(agent)
        register_conversation_tools(agent)
        register_document_search_tools(agent)
        register_skill_tools(agent)
        return agent

    async def _stream_runtime_events(
        self,
        request: RunRequest,
        run_context: CopilotRunContext,
        mapper: AgUiEventMapper,
    ) -> AsyncGenerator[dict[str, object], None]:
        """Run PydanticAI and stream AG-UI text, reasoning, and tool-call events.

        Iterates the agent graph node-by-node. Both model-request nodes (which
        stream assistant text and reasoning) and call-tools nodes (which stream
        tool-call and tool-result events) are streamed so the AG-UI lifecycle
        stays faithful to the underlying agent loop. Translation to AG-UI events
        is delegated to ``mapper``; section bracketing and the final
        ``mapper.close()`` flush are owned by the caller so they also run when
        the loop raises mid-stream.

        After a successful ``update_plan`` result, a CUSTOM ``plan_update`` is
        yielded immediately so the frontend checklist updates in lockstep with
        the tool completion, with no queue and no drain task. A successful
        ``create_branch`` is announced the same way with ``branch_created``.

        The run's Copilot skills are passed as deferred capabilities: the model
        sees their catalog and loads a skill's body with ``load_capability``. A
        successful load is announced with ``skill_loaded``; the load's own
        tool-call events are not streamed.

        The run's custom event outputs add their output types next to ``str``, so a
        text answer still ends the run. When the run ends with a custom event output,
        its CUSTOM event is the last event of the stream. The run keeps the
        agent's ``end_strategy='early'``, so no other tool call in the final
        response runs.

        ``run_context.progress`` keeps what streams, to save a stopped turn.
        """
        prompt = _messages_to_prompt(
            request.messages, self._render_last_user_message_context(run_context)
        )
        effective_model_name = request.model or self._config.model_name
        effective_thinking = request.thinking
        resolved_model = resolve_model(effective_model_name)
        model_settings = build_model_settings(effective_model_name, effective_thinking)

        skill_loads = LoadedSkillTracker(run_context.skills)
        extra_output_types = custom_event_output_types_of(
            run_context.custom_event_outputs
        )
        output_type: OutputSpec[Any] | None = (
            [str, *extra_output_types] if extra_output_types else None
        )

        async with self._agent:
            async with self._agent.iter(
                prompt,
                deps=run_context,
                output_type=output_type,
                # Always passed, also for the default model: with None the
                # agent builds its model once and keeps the provider key it
                # read then.
                model=resolved_model,
                model_settings=model_settings,
                usage_limits=UsageLimits(request_limit=self._config.max_model_requests),
                capabilities=skill_capabilities(run_context.skills),
            ) as agent_run:
                skipped_calls: set[str] = set()
                progress = run_context.progress
                progress.agent_run = agent_run
                async for node in agent_run:
                    if not (
                        self._agent.is_model_request_node(node)
                        or self._agent.is_call_tools_node(node)
                    ):
                        continue
                    async with node.stream(agent_run.ctx) as node_stream:
                        progress.watch(node_stream)
                        async for event in node_stream:
                            if _is_skipped_tool_event(event, skipped_calls):
                                continue
                            progress.observe(event)
                            for ag_event in mapper.map(event):
                                yield ag_event
                            if _is_successful_plan_result(event):
                                yield ag_ui_events.plan_update(
                                    run_context.plan.snapshot()
                                )
                            if (created := _created_branch(event)) is not None:
                                await self._record_thread_branch(
                                    request.thread_id, created["branch"]
                                )
                                yield ag_ui_events.branch_created(created)
                            if (skill := _loaded_skill(event, skill_loads)) is not None:
                                yield ag_ui_events.skill_loaded(
                                    name=skill.name,
                                    use_case=skill.use_case.value,
                                    version=skill.version,
                                )
                if agent_run.result is not None and (
                    output_event := output_custom_event(
                        agent_run.result.output, run_context.agent_id or ""
                    )
                ):
                    for closing_event in mapper.close():
                        yield closing_event
                    yield output_event


def _offers_mcp_tool(
    ctx: RunContext[CopilotRunContext], tool_def: ToolDefinition
) -> bool:
    """Filter the MCP server's shared tool registry down to this run's agent.

    Hides the in-process-agent tools for every agent, and the CALM-v1-only
    tools for a Mantle project. The tools that run an evaluation batch are
    hidden too: the chat model starts an evaluation with eval mode's
    ``run_evaluations``, whose job runs the batch in the evaluator subagent, so
    Studio follows it and shows its progress and result cards.
    """
    if tool_def.name in MCP_IN_PROCESS_AGENT_TOOL_NAMES:
        return False
    if tool_def.name in MCP_REMOTE_EVAL_TOOL_NAMES:
        return False
    if tool_def.name in MCP_V1_ONLY_TOOL_NAMES:
        return not ctx.deps.uses_mantle_layout
    return True


def _engine_system_prompt(ctx: RunContext[CopilotRunContext]) -> str:
    """Return the system prompt for this run's engine, resolved from its deps.

    Registered as a PydanticAI system-prompt function, because the agent is
    built once per process while the engine is decided per run.

    The branching section is appended only for a run that may branch, the
    skills section only for a run that offers Copilot skills, and the Agent
    Preview section only for a run whose agent does not run there.
    """
    sections = [load_system_prompt(ctx.deps.engine_version)]
    if ctx.deps.workspace is not None:
        sections.append(branching_guidance(ctx.deps.workspace.branch))
    if ctx.deps.skills:
        sections.append(skills_guidance())
    if ctx.deps.agent_preview_not_running:
        sections.append(agent_not_running_guidance())
    return "\n\n".join(sections)


def _is_skipped_tool_event(event: object, skipped_calls: set[str]) -> bool:
    """Return whether ``event`` belongs to a tool call the run skipped.

    With ``end_strategy='early'`` the function tool calls next to a final
    output never run, yet pydantic-ai still announces each with an unvalidated
    call event (``args_valid is None``) and a "not executed" result. They never
    reach the client. The run has no deferred tools, the only other source of
    unvalidated call events.
    """
    if isinstance(event, FunctionToolCallEvent) and event.args_valid is None:
        skipped_calls.add(event.tool_call_id)
        return True
    return (
        isinstance(event, FunctionToolResultEvent)
        and event.tool_call_id in skipped_calls
    )


def _is_successful_plan_result(event: object) -> bool:
    """Return whether ``event`` is a successful ``update_plan`` tool result.

    A failed or retried call also arrives as ``ToolReturnPart``, with another
    ``outcome``, and must not emit a plan event: the plan was not written.
    """
    return (
        isinstance(event, FunctionToolResultEvent)
        and isinstance(event.part, ToolReturnPart)
        and event.part.outcome == "success"
        and event.part.tool_name == PLAN_TOOL_NAME
    )


def _created_branch(event: object) -> dict[str, Any] | None:
    """Return the ``{"branch", "base"}`` payload of a successful ``create_branch``.

    A refused call arrives as a ``ToolReturnPart`` whose ``outcome`` is not
    ``"success"``: no branch was created, so there is nothing to announce.
    """
    if (
        isinstance(event, FunctionToolResultEvent)
        and isinstance(event.part, ToolReturnPart)
        and event.part.outcome == "success"
        and event.part.tool_name == TOOL_CREATE_BRANCH
        and isinstance(event.part.content, dict)
    ):
        return event.part.content
    return None


def _loaded_skill(
    event: object, skill_loads: LoadedSkillTracker
) -> "CopilotSkill | None":
    """Return the skill a successful ``load_capability`` result just loaded.

    Every tool event goes through ``skill_loads``: the load's call names the
    skill, and only its result shows that the load succeeded.
    """
    if isinstance(event, (FunctionToolCallEvent, FunctionToolResultEvent)):
        return skill_loads.observe(event.part)
    return None


def _render_turn(message: Message, context: str | None = None) -> str:
    """Render one chat turn; ``context`` is spliced before the text when given."""
    if context is None:
        return f"{message.role}: {message.content}"
    return f"{message.role}: {context}\n\n{message.content}"


def _last_user_turn_index(messages: tuple[Message, ...]) -> int | None:
    """Index of the final user turn, scanning backwards; ``None`` without one."""
    return next(
        (
            index
            for index in range(len(messages) - 1, -1, -1)
            if messages[index].role == "user"
        ),
        None,
    )


def _serves_templated_reply(
    classification: MessageClassifierResult | None,
    request: RunRequest,
    *,
    follows_a_stop: bool,
) -> TypeGuard[MessageClassifierResult]:
    """Tell whether the turn gets the classifier's templated reply, not the agent.

    A cheap category gets a templated reply, except when ``follows_a_stop``:
    the previous turn was stopped, or left a stopped turn's files undecided.
    Only the agent sees the note and the files left changed, and can keep or
    discard them. A templated reply would also save a finished turn after it,
    so the turn after that would no longer hear of the stop.
    """
    if classification is None or classification.requires_full_copilot:
        return False
    if follows_a_stop:
        structlogger.debug(
            "copilot_v2.triage.templated_reply_skipped_after_stop",
            response_category=classification.category.value,
            thread_id=request.thread_id,
            run_id=request.run_id,
        )
        return False
    return True


def _classification_request_from_run_request(
    request: RunRequest,
) -> ClassificationRequest | None:
    """Build the classifier's neutral input from an AG-UI run request.

    Mirrors v1 exactly: the request is classifiable only when its literal
    final message is a user turn (v1's ``get_last_user_message`` requires the
    literal last history element to be the user's). A request that ends on an
    assistant turn — a client resending already-answered/rehydrated history —
    has nothing new to triage. System turns are excluded from history,
    mirroring v1's user/copilot-only classifier history. ``None`` means there
    is nothing to classify — the caller degrades to the agent path.
    """
    if not request.messages or request.messages[-1].role != "user":
        return None
    return ClassificationRequest(
        turns=tuple(
            ClassificationTurn(role=message.role, content=message.content)
            for message in request.messages
            if message.role in ("user", "assistant")
        ),
        attachments=request.attachments,
    )


def _messages_to_prompt(
    messages: tuple[Message, ...],
    last_user_message_context: str | None = None,
) -> str:
    """Render chat history into a prompt string for the model.

    When ``last_user_message_context`` is provided it is spliced inside the final
    user turn, immediately before the user's text — mirroring v1's placement
    so the block stays role-attributed in the flattened prompt. The final user
    turn is found by scanning backwards (the last element can be an assistant
    message). With no user turn anywhere there is no question to ground:
    injection is skipped with a warning and the run proceeds.
    """
    context_index: int | None = None
    if last_user_message_context is not None:
        context_index = _last_user_turn_index(messages)
        if context_index is None:
            structlogger.warning("copilot_v2.prompt.no_user_turn_for_tracker_context")
    return "\n\n".join(
        _render_turn(
            message,
            last_user_message_context if index == context_index else None,
        )
        for index, message in enumerate(messages)
    )
