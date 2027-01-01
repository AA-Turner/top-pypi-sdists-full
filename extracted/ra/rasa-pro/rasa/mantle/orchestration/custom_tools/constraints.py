"""Runtime enforcement for skill tool constraints.

Provides the single collaborator used by ``SkillExecutor`` for
``tool_constraints``. It owns confirmation gating for LLM-dispatched tools and
the additional run/pause/resume lifecycle required by ordered-block
``execute_tool`` steps. ``ToolConfirmationGate`` is an internal helper of this
module — callers should go through :class:`ToolConstraintsExecutor`.
"""

from __future__ import annotations

import copy
import json
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    Mapping,
    Optional,
    Sequence,
    Union,
)

import structlog
from pydantic import BaseModel, ConfigDict

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
)
from rasa.mantle.content.responses import ResponseRegistry, has_deliverable_body
from rasa.mantle.hooks.exceptions import HookExecutionError
from rasa.mantle.hooks.registry import HookRegistry
from rasa.mantle.hooks.utils import ensure_json_serializable_tool_call_metadata
from rasa.mantle.llm.custom_tool_schemas import visible_custom_tool_names_for_skill
from rasa.mantle.llm.tool_names import TOOL_CANCEL
from rasa.mantle.memory.memory_slice import MemorySlice
from rasa.mantle.orchestration.custom_tools.confirmation_payload import (
    awaiting_confirmation_tool_result,
    declined_confirmation_tool_result,
    pending_tool_must_use_resolve_error,
    resolved_tool_must_not_be_recalled_error,
    superseded_confirmation_tool_result,
)
from rasa.mantle.orchestration.custom_tools.invoker import (
    PendingInstruction,
    ToolInvoker,
)
from rasa.mantle.orchestration.custom_tools.payload import (
    error_from_tool_payload,
    format_engine_refusal_as_json,
    format_error_as_json,
)
from rasa.mantle.orchestration.custom_tools.pii_redaction import (
    redact_pii_in_execute_step_arguments,
)
from rasa.mantle.orchestration.dispatch_result import (
    STATUS_SUCCESS,
    dispatch_result_from_payload,
)
from rasa.mantle.orchestration.hooks.tool_result import (
    ToolResultHookOutcome,
    apply_tool_result_hooks,
)
from rasa.mantle.orchestration.turn_result import (
    AgentResponse,
    ResolvedUtterance,
    ResolveUtteranceFunc,
    ResponseMode,
    button_source_scope_fields,
)
from rasa.mantle.prompts.messages import (
    METADATA_TOOL_BATCH_ID,
    METADATA_TOOL_CALL_ID,
    METADATA_TOOL_SOURCE,
    METADATA_TOOL_SOURCE_EXECUTE_STEP,
    serialize_tool_result_value,
)
from rasa.mantle.skills.catalog import SkillCatalog, ordered_blocks_in_body
from rasa.mantle.skills.conditions import (
    GatedTool,
    NextBranch,
    RequiresConfirmation,
    evaluate_expression,
    is_confirmation_gate_active,
    mismatched_argument_names,
    resolve_parameter_map,
)
from rasa.mantle.skills.steps import ExecuteStep
from rasa.mantle.state.pending_tool_confirmation import (
    METADATA_TOOL_SOURCE_CONFIRMATION,
    PendingToolConfirmation,
)
from rasa.mantle.tools.execute_only import EXECUTE_ONLY_TOOL_NAMES
from rasa.mantle.tracing import traced_tool_execution
from rasa.shared.core.events import create_tool_execution_events
from rasa.tracing.genai import semconv as genai_semconv

if TYPE_CHECKING:
    from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
        SkillStackFrame,
    )
    from rasa.mantle.skills.catalog import ResolvedActivationTarget
    from rasa.mantle.state.tracker_handle import TrackerHandle
    from rasa.mantle.tools.mcp_runtime import MCPRuntime

structlogger = structlog.get_logger()

# Some providers reject tool-call ids longer than 40 characters.
_SYNTHETIC_REPLAY_ID_HEX_LENGTH = 24
CONFIRMATION_REPLAY_ID_PREFIX = "confirmation-"
EXECUTE_STEP_REPLAY_ID_PREFIX = "execute-step-"


def _synthetic_replay_id(prefix: str) -> str:
    """Return a replay id for an engine-written tool event."""
    return f"{prefix}{uuid.uuid4().hex[:_SYNTHETIC_REPLAY_ID_HEX_LENGTH]}"


@dataclass(frozen=True)
class RecordedToolResult:
    """The result of a deterministic tool run as stored on the tracker.

    Attributes:
        result: Result text after ``modify_tool_result``.
        is_error: Error flag after ``modify_tool_result``.
        error_message: Error text when *is_error* is set.
    """

    result: str
    is_error: bool
    error_message: Optional[str]


def _stored_tool_result(
    tool_name: str, hooked: ToolResultHookOutcome
) -> RecordedToolResult:
    """Return the result the tracker stores for a hooked execute-step run."""
    serialize_value = hooked.value
    if serialize_value == "null":
        # Bare ``ToolResult()`` serializes as JSON null; match listen/hangup.
        serialize_value = None
    persisted_result = serialize_tool_result_value(tool_name, serialize_value)
    error_message = None
    if hooked.is_error:
        _, error_message = error_from_tool_payload(persisted_result)
        error_message = error_message or persisted_result
    return RecordedToolResult(
        result=persisted_result,
        is_error=hooked.is_error,
        error_message=error_message,
    )


class ResponseToolOffer(BaseModel):
    """Custom-tool names shown to the model before one response's tool batch.

    ``tool_names`` and ``memory_values`` stay as captured. Dispatch refuses
    a builder tool when the name is absent (including after
    :meth:`without_custom_tools`), the active skill is no longer
    ``skill_id``, or ``enter`` moved to a target that does not show the
    name under this memory.

    Attributes:
        skill_id: Skill the offer was computed for. Empty when none is active.
        target_id: Compiled frame id the offer was computed for.
        tool_names: Custom-tool names visible for that skill and target.
        memory_values: Gate memory copied before the batch runs.
    """

    model_config = ConfigDict(frozen=True)

    skill_id: str
    target_id: str
    tool_names: frozenset[str]
    memory_values: dict[str, Any]

    def without_custom_tools(self) -> "ResponseToolOffer":
        """Return a copy with no custom tools.

        Skill, target, and memory stay as captured.
        """
        if not self.tool_names:
            return self
        return self.model_copy(update={"tool_names": frozenset()})


def _imported_mcp_server(
    mcp_runtime: Optional["MCPRuntime"],
    skill_id: str,
    tool_name: str,
) -> Optional[str]:
    """Return the imported MCP server for *tool_name*, if any."""
    if mcp_runtime is None or not mcp_runtime.has_mcp_tool(skill_id, tool_name):
        return None
    return mcp_runtime.server_id_for(skill_id, tool_name)


MemoryValuesFunc = Callable[["TrackerHandle"], Mapping[str, Any]]
MismatchedArgumentNamesFunc = Callable[
    [Mapping[str, Any], str, "TrackerHandle"], list[str]
]
ResolveActivationTarget = Callable[[str], Optional["ResolvedActivationTarget"]]
AdvanceOrCompleteFunc = Callable[
    [
        str | list[NextBranch] | None,
        "OrderedBlockStackFrame | SkillStackFrame",
        "TrackerHandle",
    ],
    None,
]
ConfirmedCancelFunc = Callable[["TrackerHandle"], bool]


def _refusal_for_mismatched_arguments(
    tool_name: str, argument_names: Sequence[str]
) -> str:
    """Return the engine refusal for model arguments that contradict memory.

    Logs the tool and argument names at WARNING. The refusal text names every
    disagreeing argument and does not include either value. It tells the model
    not to run the call or rewrite memory to match it, and to ask the customer
    whether to continue with the stored value or change it the way the skill
    says.

    Args:
        tool_name: Tool the model called.
        argument_names: The arguments that disagree with stored values, in
            call order. Must not be empty.

    Returns:
        Engine-refusal JSON for the LLM.
    """
    structlogger.warning(
        "mantle.tool_constraints.stored_argument_refused",
        tool_name=tool_name,
        argument_names=list(argument_names),
    )
    quoted = _quoted_argument_names(argument_names)
    if len(argument_names) == 1:
        mismatch = f"argument {quoted} contradicts a value"
        target = "this argument"
    else:
        mismatch = f"arguments {quoted} contradict values"
        target = "these arguments"
    return format_engine_refusal_as_json(
        f"Tool '{tool_name}' {mismatch} already stored by the active skill. "
        f"Do not run this call, and do not change stored memory to match {target}. "
        "Ask the user whether to continue with the choice they already gave or "
        "to change it, and wait for their reply. If they change it, record that "
        "the way the skill says, then call the tool again."
    )


def _quoted_argument_names(argument_names: Sequence[str]) -> str:
    """Return argument names quoted and joined as ``'a', 'b' and 'c'``."""
    quoted = [f"'{name}'" for name in argument_names]
    if len(quoted) == 1:
        return quoted[0]
    return f"{', '.join(quoted[:-1])} and {quoted[-1]}"


class ToolConfirmationGate:
    """Pause builder tools on ``requires_confirmation`` and resume after LLM resolve.

    Internal to :class:`ToolConstraintsExecutor` — not a SkillExecutor collaborator.
    """

    def __init__(
        self,
        skill_catalog: SkillCatalog,
        tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
        tool_invoker: ToolInvoker,
        resolve_utterance: ResolveUtteranceFunc,
        mcp_runtime: Optional["MCPRuntime"] = None,
        on_confirmed_cancel: Optional[ConfirmedCancelFunc] = None,
        mismatched_argument_names: Optional[MismatchedArgumentNamesFunc] = None,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._tool_funcs = tool_funcs
        self._tool_invoker = tool_invoker
        self._resolve_utterance = resolve_utterance
        self._mcp_runtime = mcp_runtime
        self._on_confirmed_cancel = on_confirmed_cancel
        self._mismatched_argument_names = mismatched_argument_names
        self._confirmation_ask_this_turn: Optional[AgentResponse] = None
        self._confirmation_denial_this_turn: Optional[AgentResponse] = None
        # Set when a tool is paused this turn; cleared on begin_user_turn.
        # Blocks same-turn resolve so the original request cannot approve.
        self._confirmation_paused_this_turn: bool = False
        # Per-dispatch, not per-turn: valid only because tool calls dispatch one
        # at a time. Concurrent dispatches would overwrite each other's marker.
        self._dispatch_paused: bool = False
        self._dispatch_hooked: Optional[ToolResultHookOutcome] = None
        self._resolved_tools_this_turn: set[tuple[str, str]] = set()
        self._record_execute_step_tool_event: Optional[Callable[..., Any]] = None
        self._after_pending_cleared: Optional[
            Callable[["TrackerHandle", PendingToolConfirmation], None]
        ] = None

    def bind_execute_step_recorder(self, recorder: Callable[..., Any]) -> None:
        """Wire ordered-block execute recording used after a tap confirmation."""
        self._record_execute_step_tool_event = recorder

    def bind_after_pending_cleared(
        self,
        callback: Callable[["TrackerHandle", PendingToolConfirmation], None],
    ) -> None:
        """Wire execute-step advance and deferred-next requeue after supersede."""
        self._after_pending_cleared = callback

    def begin_user_turn(self) -> None:
        """Reset per-turn confirmation state at the start of a user turn."""
        self._confirmation_ask_this_turn = None
        self._confirmation_denial_this_turn = None
        self._confirmation_paused_this_turn = False
        self._resolved_tools_this_turn.clear()

    def begin_dispatch(self) -> None:
        """Reset the per-dispatch markers before one tool dispatch."""
        self._dispatch_paused = False
        self._dispatch_hooked = None

    def dispatch_paused(self) -> bool:
        """Return whether the dispatch since :meth:`begin_dispatch` paused."""
        return self._dispatch_paused

    def dispatch_hooked(self) -> Optional[ToolResultHookOutcome]:
        """Return the hooked result of a confirmed step in the dispatch, if any."""
        return self._dispatch_hooked

    def consume_confirmation_ask(self) -> Optional[AgentResponse]:
        """Return and clear a confirmation ask produced during tool dispatch."""
        confirmation_ask = self._confirmation_ask_this_turn
        self._confirmation_ask_this_turn = None
        return confirmation_ask

    def consume_confirmation_denial(self) -> Optional[AgentResponse]:
        """Return and clear a denial utter queued on ``resolve(false)``."""
        confirmation_denial = self._confirmation_denial_this_turn
        self._confirmation_denial_this_turn = None
        return confirmation_denial

    async def dispatch_resolve(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        *,
        replay_result: bool = False,
    ) -> tuple[str, bool]:
        """Handle confirmation and report whether the pending step is resolved.

        ``replay_result`` marks a resolve the model did not issue, such as a
        button tap. The model's own ``resolve_tool_confirmation`` call carries
        the outcome into the next prompt; a tap has no such call, so the outcome
        is replayed instead. Replay applies to pauses the model started and to
        ordered-block execute-step pauses.

        Rejects resolve in the same user turn as the pause so an omitted ask
        cannot be approved from the original request before the user answers.
        """
        if self._confirmation_paused_this_turn:
            return (
                format_engine_refusal_as_json(
                    "Cannot resolve tool confirmation in the same turn as the pause; "
                    "ask the user (if needed) and wait for their reply."
                ),
                False,
            )

        pending_tool_confirmation = (
            tracker_handle.pending_tool_confirmation_for_active_frame()
        )
        if pending_tool_confirmation is None:
            return (
                format_engine_refusal_as_json(
                    "No tool confirmation is pending; nothing to resolve."
                ),
                False,
            )
        confirmed = tool_args.get("confirmed")
        if not isinstance(confirmed, bool):
            return (
                format_engine_refusal_as_json(
                    "resolve_tool_confirmation requires a boolean 'confirmed' argument."
                ),
                False,
            )

        if not confirmed:
            declined = self._decline_pending_confirmation(
                tracker_handle,
                pending_tool_confirmation,
                speak_denial=True,
                replay_result=replay_result,
            )
            return declined, True

        structlogger.info(
            "mantle.tool_confirmation.confirmed",
            tool_name=pending_tool_confirmation.tool_name,
        )
        result, resolution_complete = await self._run_confirmed_pending_tool(
            tracker_handle, pending_tool_confirmation, replay_result=replay_result
        )
        if resolution_complete:
            self._resolved_tools_this_turn.add(
                (
                    pending_tool_confirmation.skill_id,
                    pending_tool_confirmation.tool_name,
                )
            )
        return result, resolution_complete

    def gate_builder_tool(
        self,
        *,
        tool_gate: GatedTool,
        tool_name: str,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        skill_id: str,
        execute_step_id: Optional[str] = None,
        execute_step_parameters: Optional[Mapping[str, Any]] = None,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
    ) -> str:
        """Enforce ``requires_confirmation`` before invoking a builder tool.

        Returns a JSON tool-result when the call is paused, declined, or
        blocked. The tool itself is never invoked here — only after the LLM
        confirms via ``resolve_tool_confirmation``, which looks up the callable
        from the tool registry by the stored skill/tool names.

        While confirmation is pending, the LLM must resume via
        ``resolve_tool_confirmation`` (``confirmed=true`` runs the stored call with
        its stored arguments and stored MCP metadata; ``confirmed=false`` cancels).
        Re-calling the same gated tool returns an error and leaves pending state
        unchanged. After a completed resolve, an LLM re-call of the same tool in
        this turn is rejected; a later ordered ``execute_tool`` step of that tool
        can still pause for a new confirmation. A different tool on the active
        frame supersedes the open confirmation: the previous call is recorded as
        superseded without speaking ``utter_on_user_denial``, and the new ask
        becomes the only pending confirmation. A digressed skill's gated tool
        while another frame still holds pending confirmation is rejected so
        ``set_pending_tool_confirmation`` cannot overwrite that parked call. The
        resolve path records an additional ``ToolExecuted`` tagged as
        confirmation-resumed.

        Args:
            tool_gate: The gated-tool definition with ``requires_confirmation``.
            tool_name: Name of the builder tool being paused.
            tool_args: Arguments captured for the eventual confirmed call.
            tracker_handle: Active conversation handle for pending state.
            skill_id: Skill that owns the tool in the registry.
            execute_step_id: When the pause originates from an ordered-block
                ``execute_tool`` step, the step id to advance after resolve.
            execute_step_parameters: Authored step ``parameters`` when the pause is
                from an execute step; used to redact session-bound PII on replay.
            tool_call_metadata: MCP ``_meta`` to replay after confirm. Stored only
                when the paused tool is imported from MCP. The memory write stays
                in tracker history after the slot is cleared.

        Returns:
            A JSON tool-result string for the LLM (awaiting confirmation, or an
            error when the call cannot be paused).
        """
        rejection = self.rejection_for_new_pause(
            tool_name=tool_name,
            skill_id=skill_id,
            tracker_handle=tracker_handle,
            execute_step_id=execute_step_id,
        )
        if rejection is not None:
            return rejection

        validation_error = self._tool_invoker.validate_builder_tool_arguments(
            skill_id,
            tool_name,
            self._tool_funcs.get(skill_id, {}).get(tool_name),
            tool_args,
        )
        if validation_error is not None:
            return validation_error

        return self._pause_for_tool_confirmation(
            confirmation=tool_gate.requires_confirmation,
            tool_name=tool_name,
            tool_args=tool_args,
            tracker_handle=tracker_handle,
            skill_id=skill_id,
            execute_step_id=execute_step_id,
            execute_step_parameters=execute_step_parameters,
            tool_call_metadata=tool_call_metadata,
        )

    def rejection_for_new_pause(
        self,
        *,
        tool_name: str,
        skill_id: str,
        tracker_handle: TrackerHandle,
        execute_step_id: Optional[str] = None,
        replace_other_pending: bool = False,
    ) -> Optional[str]:
        """Return an error when a new pause cannot replace the open question.

        A second call of the tool that is already waiting on the active frame
        must resolve instead. Another tool on the active frame may supersede the
        open confirmation once the new pause succeeds (superseded without a
        denial utter in :meth:`_pause_for_tool_confirmation`). A pending confirmation
        owned by another frame stays in place unless *replace_other_pending* is
        set — that flag lets ``cancel`` replace it, including a cancel ask
        parked on another frame. An explicit denial utter already queued this
        turn still blocks a new pause.
        """
        pending_for_active_frame = (
            tracker_handle.pending_tool_confirmation_for_active_frame()
        )
        if (
            pending_for_active_frame is not None
            and pending_for_active_frame.tool_name == tool_name
        ):
            structlogger.info(
                "mantle.tool_confirmation.recall_rejected",
                tool_name=tool_name,
                event_info=(
                    "Gated tool re-called while confirmation is still pending; "
                    "caller must use resolve_tool_confirmation."
                ),
            )
            return pending_tool_must_use_resolve_error(tool_name)

        if (
            execute_step_id is None
            and (skill_id, tool_name) in self._resolved_tools_this_turn
        ):
            structlogger.info(
                "mantle.tool_confirmation.recall_after_resolve_rejected",
                tool_name=tool_name,
            )
            return resolved_tool_must_not_be_recalled_error(tool_name)

        pending = tracker_handle.pending_tool_confirmation
        can_supersede = False
        if pending is not None:
            can_supersede = (
                replace_other_pending or pending_for_active_frame is not None
            )
            if not can_supersede:
                return format_engine_refusal_as_json(
                    f"Tool '{tool_name}' cannot run: another tool "
                    "confirmation is already pending."
                )

        if self._confirmation_denial_this_turn is not None:
            return format_engine_refusal_as_json(
                f"Tool '{tool_name}' cannot run: another tool "
                "confirmation is already pending."
            )
        # An ask queued this turn blocks unless the new pause will supersede
        # that pending confirmation (decline happens only when pause succeeds).
        if self._confirmation_ask_this_turn is not None and not can_supersede:
            return format_engine_refusal_as_json(
                f"Tool '{tool_name}' cannot run: another tool "
                "confirmation is already pending."
            )
        return None

    def _decline_pending_confirmation(
        self,
        tracker_handle: TrackerHandle,
        pending_tool_confirmation: PendingToolConfirmation,
        *,
        speak_denial: bool,
        replay_result: bool = False,
    ) -> str:
        """Clear pending confirmation and record a declined or superseded result.

        When *speak_denial* is true (explicit ``confirmed=false``), queue
        ``utter_on_user_denial`` if authored and write ``status: declined``.
        Supersede paths pass false so the customer only hears the newest ask
        and the tracker records ``status: superseded``.
        """
        tracker_handle.clear_pending_tool_confirmation()
        if speak_denial:
            result_payload = declined_confirmation_tool_result(
                pending_tool_confirmation.tool_name
            )
            log_event = "mantle.tool_confirmation.declined"
        else:
            result_payload = superseded_confirmation_tool_result(
                pending_tool_confirmation.tool_name
            )
            log_event = "mantle.tool_confirmation.superseded"
        structlogger.info(
            log_event,
            tool_name=pending_tool_confirmation.tool_name,
            speak_denial=speak_denial,
        )
        self._record_confirmation_tool_event(
            tracker_handle,
            skill_id=pending_tool_confirmation.skill_id,
            tool_name=pending_tool_confirmation.tool_name,
            arguments=dict(pending_tool_confirmation.tool_args),
            result=result_payload,
            replay_result=replay_result,
            parameter_map=pending_tool_confirmation.execute_step_parameters,
        )
        if speak_denial:
            denial_response_name = pending_tool_confirmation.utter_on_user_denial
            if denial_response_name is not None:
                resolved_denial = self._resolve_utterance(
                    denial_response_name, tracker_handle
                )
                if not has_deliverable_body(
                    resolved_denial.text, resolved_denial.custom
                ):
                    structlogger.warning(
                        "mantle.tool_confirmation.empty_resolved_denial",
                        tool_name=pending_tool_confirmation.tool_name,
                        response_name=denial_response_name,
                    )
                else:
                    self._confirmation_denial_this_turn = AgentResponse(
                        text=resolved_denial.text,
                        mode=ResponseMode.WAIT,
                        rephrase=resolved_denial.rephrase,
                        response_name=denial_response_name,
                        buttons=resolved_denial.buttons,
                        button_source=resolved_denial.button_source,
                        variant_metadata=resolved_denial.variant_metadata,
                        custom=resolved_denial.custom,
                        **button_source_scope_fields(
                            resolved_denial.button_source,
                            pending_tool_confirmation.skill_id,
                            tracker_handle.memory_scope()[1],
                        ),
                    )
        self._resolved_tools_this_turn.add(
            (
                pending_tool_confirmation.skill_id,
                pending_tool_confirmation.tool_name,
            )
        )
        return result_payload

    def run_cancel_skill(
        self,
        *,
        confirmation: RequiresConfirmation,
        tracker_handle: TrackerHandle,
    ) -> str:
        """Start the ``cancel`` confirmation, replacing another tool's open question."""
        skill_id, _memory_key = tracker_handle.memory_scope()
        rejection = self.rejection_for_new_pause(
            tool_name=TOOL_CANCEL,
            skill_id=skill_id,
            tracker_handle=tracker_handle,
            replace_other_pending=True,
        )
        if rejection is not None:
            return rejection
        return self._pause_for_tool_confirmation(
            confirmation=confirmation,
            tool_name=TOOL_CANCEL,
            tool_args={},
            tracker_handle=tracker_handle,
            skill_id=skill_id,
        )

    async def _run_confirmed_pending_tool(
        self,
        tracker_handle: TrackerHandle,
        pending_tool_confirmation: PendingToolConfirmation,
        *,
        replay_result: bool = False,
    ) -> tuple[str, bool]:
        """Invoke a stored pending tool and report whether resolution completed."""
        execute_step_parameters = dict(
            pending_tool_confirmation.execute_step_parameters
        )
        if (
            pending_tool_confirmation.tool_name == TOOL_CANCEL
            and self._on_confirmed_cancel is not None
        ):
            cancelled = self._on_confirmed_cancel(tracker_handle)
            tracker_handle.clear_pending_tool_confirmation()
            result = (
                json.dumps({"status": "cancelled"})
                if cancelled
                else format_error_as_json(
                    "User confirmed cancel, but no active skill was left to cancel."
                )
            )
            self._record_confirmation_tool_event(
                tracker_handle,
                skill_id=pending_tool_confirmation.skill_id,
                tool_name=pending_tool_confirmation.tool_name,
                arguments=dict(pending_tool_confirmation.tool_args),
                result=result,
                replay_result=replay_result,
            )
            return result, True

        tools_for_skill = self._tool_funcs.get(pending_tool_confirmation.skill_id, {})
        tool_func = tools_for_skill.get(pending_tool_confirmation.tool_name)
        is_mcp = bool(
            self._mcp_runtime is not None
            and self._mcp_runtime.has_mcp_tool(
                pending_tool_confirmation.skill_id,
                pending_tool_confirmation.tool_name,
            )
        )
        if tool_func is None and not is_mcp:
            tracker_handle.clear_pending_tool_confirmation()
            missing = format_error_as_json(
                f"Confirmed tool '{pending_tool_confirmation.tool_name}' "
                "is no longer registered."
            )
            self._record_confirmation_tool_event(
                tracker_handle,
                skill_id=pending_tool_confirmation.skill_id,
                tool_name=pending_tool_confirmation.tool_name,
                arguments=dict(pending_tool_confirmation.tool_args),
                result=missing,
                replay_result=replay_result,
            )
            return missing, True

        validation_error = self._tool_invoker.validate_builder_tool_arguments(
            pending_tool_confirmation.skill_id,
            pending_tool_confirmation.tool_name,
            tool_func,
            pending_tool_confirmation.tool_args,
        )
        # The two refusals below leave the pause in place and the tap answers
        # with the unusable-button notice, so their events are deliberately not
        # replayed to the model.
        if validation_error is not None:
            self._record_confirmation_tool_event(
                tracker_handle,
                skill_id=pending_tool_confirmation.skill_id,
                tool_name=pending_tool_confirmation.tool_name,
                arguments=dict(pending_tool_confirmation.tool_args),
                result=validation_error,
            )
            return validation_error, False

        # Re-verify model arguments against current memory in case values shifted
        # while the confirmation pause was open. Ordered steps are exempt because
        # their arguments are bound from the step definition rather than model output.
        if (
            pending_tool_confirmation.execute_step_id is None
            and self._mismatched_argument_names is not None
        ):
            argument_names = self._mismatched_argument_names(
                pending_tool_confirmation.tool_args,
                pending_tool_confirmation.skill_id,
                tracker_handle,
            )
            if argument_names:
                refusal = _refusal_for_mismatched_arguments(
                    pending_tool_confirmation.tool_name, argument_names
                )
                self._record_confirmation_tool_event(
                    tracker_handle,
                    skill_id=pending_tool_confirmation.skill_id,
                    tool_name=pending_tool_confirmation.tool_name,
                    arguments=dict(pending_tool_confirmation.tool_args),
                    result=refusal,
                )
                return refusal, False

        tracker_handle.clear_pending_tool_confirmation()
        stored_metadata = pending_tool_confirmation.tool_call_metadata or None
        # The confirmed run is the tool execution the paused request asked
        # for, so it gets its own ``execute_tool`` span sourced like that
        # request: an ordered-block step or the model.
        with traced_tool_execution(
            tracker_handle.tracker,
            tool_name=pending_tool_confirmation.tool_name,
            tool_call_id=None,
            arguments=dict(pending_tool_confirmation.tool_args),
            skill_id=pending_tool_confirmation.skill_id,
            source=(
                genai_semconv.TOOL_SOURCE_STEP
                if pending_tool_confirmation.execute_step_id is not None
                else genai_semconv.TOOL_SOURCE_MODEL
            ),
        ) as tool_span:
            result = await self._tool_invoker.call_builder_tool(
                tool_func,
                pending_tool_confirmation.tool_name,
                dict(pending_tool_confirmation.tool_args),
                tracker_handle,
                tool_call_metadata=stored_metadata or None,
            )
            is_error, error_message = error_from_tool_payload(result)
            recorded = RecordedToolResult(
                result=result, is_error=is_error, error_message=error_message
            )
            mcp_server = _imported_mcp_server(
                self._mcp_runtime,
                pending_tool_confirmation.skill_id,
                pending_tool_confirmation.tool_name,
            )
            if (
                pending_tool_confirmation.execute_step_id is not None
                and self._record_execute_step_tool_event is not None
            ):
                hooked = await self._record_execute_step_tool_event(
                    tracker_handle,
                    tool_name=pending_tool_confirmation.tool_name,
                    arguments=dict(pending_tool_confirmation.tool_args),
                    result=result,
                    mcp_server=mcp_server,
                    skill_id=pending_tool_confirmation.skill_id,
                    parameter_map=execute_step_parameters,
                )
                self._dispatch_hooked = hooked
                recorded = _stored_tool_result(
                    pending_tool_confirmation.tool_name, hooked
                )
            else:
                self._record_confirmation_tool_event(
                    tracker_handle,
                    skill_id=pending_tool_confirmation.skill_id,
                    tool_name=pending_tool_confirmation.tool_name,
                    arguments=dict(pending_tool_confirmation.tool_args),
                    result=result,
                    replay_result=replay_result,
                    parameter_map=execute_step_parameters,
                )
                # This record runs no result hooks, so the raw result decides.
                self._tool_invoker.finish_engine_outcome(
                    pending_tool_confirmation.tool_name, is_error=is_error
                )
            tool_span.record_result(
                result=recorded.result,
                is_error=recorded.is_error,
                error_message=recorded.error_message,
            )
        return result, True

    def reask(self, tracker_handle: TrackerHandle) -> Optional[AgentResponse]:
        """Return the pending confirmation's authored ask again, or ``None``.

        ``None`` when nothing is pending for the active frame, or when the
        model worded the original ask (no stored response name, including a
        pause stored before the name was recorded), or when the response no
        longer resolves to anything deliverable. Unlike a fresh pause this
        queues nothing: the caller speaks the returned ask itself, and the
        pending call and the resolve gate stay as they were.
        """
        pending = tracker_handle.pending_tool_confirmation_for_active_frame()
        if pending is None or pending.confirmation_response_name is None:
            return None
        resolved_ask = self._resolve_utterance(
            pending.confirmation_response_name, tracker_handle
        )
        if not has_deliverable_body(resolved_ask.text, resolved_ask.custom):
            return None
        return self._confirmation_ask_response(
            resolved_ask,
            pending.confirmation_response_name,
            pending.skill_id,
            tracker_handle,
        )

    @staticmethod
    def _confirmation_ask_response(
        resolved_ask: ResolvedUtterance,
        response_name: str,
        skill_id: str,
        tracker_handle: TrackerHandle,
    ) -> AgentResponse:
        """Build the ``WAIT`` response that delivers a confirmation ask."""
        return AgentResponse(
            text=resolved_ask.text,
            mode=ResponseMode.WAIT,
            rephrase=resolved_ask.rephrase,
            response_name=response_name,
            buttons=resolved_ask.buttons,
            button_source=resolved_ask.button_source,
            variant_metadata=resolved_ask.variant_metadata,
            custom=resolved_ask.custom,
            **button_source_scope_fields(
                resolved_ask.button_source,
                skill_id,
                tracker_handle.memory_scope()[1],
            ),
        )

    def _pause_for_tool_confirmation(
        self,
        *,
        confirmation: RequiresConfirmation | None,
        tool_name: str,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        skill_id: str,
        execute_step_id: Optional[str] = None,
        execute_step_parameters: Optional[Mapping[str, Any]] = None,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
    ) -> str:
        """Persist a pending tool call and queue a WAIT confirmation ask."""
        ask_response_name = (
            confirmation.utter_for_confirmation if confirmation is not None else None
        )
        denial_response_name = (
            confirmation.utter_on_user_denial if confirmation is not None else None
        )
        confirmation_ask: Optional[str] = None
        resolved_ask = None
        if ask_response_name is not None:
            resolved_ask = self._resolve_utterance(ask_response_name, tracker_handle)
            if not has_deliverable_body(resolved_ask.text, resolved_ask.custom):
                structlogger.warning(
                    "mantle.tool_confirmation.empty_resolved_ask",
                    tool_name=tool_name,
                    response_name=ask_response_name,
                )
                return format_engine_refusal_as_json(
                    f"Tool '{tool_name}' requires_confirmation.utter_for_confirmation "
                    f"({ask_response_name!r}) resolved to empty text; provide a "
                    "non-empty response body or a custom object, or set memory "
                    "values for placeholders."
                )
            # A custom-only ask has no speakable question. Store nothing so the
            # next turn's confirmation prompt uses the generic wording.
            confirmation_ask = resolved_ask.text.strip() or None

        active_frame = tracker_handle.active_frame
        # Only an imported MCP tool replays this on confirm. Copy it so a later
        # mutation of the hook dict cannot change the stored ``_meta``.
        is_mcp = bool(
            self._mcp_runtime is not None
            and self._mcp_runtime.has_mcp_tool(skill_id, tool_name)
        )
        stored_metadata: dict[str, Any] = {}
        if tool_call_metadata and is_mcp:
            try:
                ensure_json_serializable_tool_call_metadata(tool_call_metadata)
            except HookExecutionError as exc:
                return format_engine_refusal_as_json(str(exc))
            stored_metadata = copy.deepcopy(dict(tool_call_metadata))
        # Decline only after the new pause is ready so a failed ask/validation
        # cannot drop a still-valid open confirmation.
        existing_pending = tracker_handle.pending_tool_confirmation
        if existing_pending is not None:
            self._decline_pending_confirmation(
                tracker_handle,
                existing_pending,
                speak_denial=False,
            )
            self._confirmation_ask_this_turn = None
            # Mirror resolve_and_advance: leave the abandoned execute step and
            # release deferred next instructions held for the superseded pause.
            if self._after_pending_cleared is not None:
                self._after_pending_cleared(tracker_handle, existing_pending)
        pending_tool_confirmation = PendingToolConfirmation(
            tool_name=tool_name,
            tool_args=dict(tool_args),
            tool_call_metadata=stored_metadata,
            confirmation_ask=confirmation_ask,
            confirmation_response_name=(
                ask_response_name if resolved_ask is not None else None
            ),
            utter_on_user_denial=denial_response_name,
            skill_id=skill_id,
            frame_id=active_frame.frame_id if active_frame is not None else None,
            execute_step_id=execute_step_id,
            execute_step_parameters=dict(execute_step_parameters or {}),
        )
        tracker_handle.set_pending_tool_confirmation(pending_tool_confirmation)
        self._confirmation_paused_this_turn = True
        self._dispatch_paused = True
        if resolved_ask is not None and ask_response_name is not None:
            self._confirmation_ask_this_turn = self._confirmation_ask_response(
                resolved_ask, ask_response_name, skill_id, tracker_handle
            )
        structlogger.info(
            "mantle.tool_confirmation.paused",
            tool_name=tool_name,
            execute_step_id=execute_step_id,
        )
        return awaiting_confirmation_tool_result(tool_name, confirmation_ask)

    def _record_confirmation_tool_event(
        self,
        tracker_handle: TrackerHandle,
        *,
        skill_id: str,
        tool_name: str,
        arguments: Dict[str, Any],
        result: str,
        replay_result: bool = False,
        parameter_map: Optional[Mapping[str, Any]] = None,
    ) -> None:
        """Append the tool-run event for a resumed tool dispatch.

        Without replay ids the prompt skips this event, so a tap-resolved tool
        would still look unanswered to the model (only its ``awaiting_confirmation``
        result is replayed) and it would call the tool again. Ordered-block
        execute-step tap replays use the execute-step recorder so
        ``modify_tool_result`` applies. LLM ``resolve_tool_confirmation``
        carries the outcome in the model's own tool call.
        """
        is_error, error_message = error_from_tool_payload(result)
        mcp_server = _imported_mcp_server(self._mcp_runtime, skill_id, tool_name)
        metadata: Dict[str, Any] = {
            METADATA_TOOL_SOURCE: METADATA_TOOL_SOURCE_CONFIRMATION,
        }
        if replay_result:
            replay_id = _synthetic_replay_id(CONFIRMATION_REPLAY_ID_PREFIX)
            metadata[METADATA_TOOL_CALL_ID] = replay_id
            metadata[METADATA_TOOL_BATCH_ID] = replay_id
        if mcp_server is not None:
            metadata["mcp_server"] = mcp_server
        # Prefer the skill that owns the recorded call. Cancel (or another
        # active-frame tool) can supersede a pause parked on a digressed skill;
        # redacting with the active skill would miss that skill's ``pii`` fields.
        active_skill_id, _ = tracker_handle.memory_scope()
        recording_skill_id = skill_id or active_skill_id
        recorded_arguments = redact_pii_in_execute_step_arguments(
            self._skill_catalog,
            tracker_handle.memory.project_memory,
            recording_skill_id,
            parameter_map or {},
            arguments,
        )
        tracker_handle.apply_events(
            create_tool_execution_events(
                tool_name=tool_name,
                arguments=recorded_arguments,
                source="mcp" if mcp_server is not None else "local",
                result=result,
                is_error=is_error,
                error_message=error_message,
                mcp_server=mcp_server,
                metadata=metadata,
                skill_id=recording_skill_id or None,
            )
        )


class ExecuteStepControl(Enum):
    """Non-response control signal for an ordered-block execute step."""

    YIELD_TO_LLM = "yield_to_llm"


# ``None`` — tool ran; caller should advance the step.
# ``AgentResponse`` — WAIT ask/error; stay on the step.
# ``ExecuteStepControl.YIELD_TO_LLM`` — stay on the step; let the LLM run.
ExecuteStepOutcome = Union[AgentResponse, ExecuteStepControl, None]


class ToolConstraintsExecutor:
    """Enforce tool constraints across LLM and ordered-block dispatch."""

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
        tool_invoker: ToolInvoker,
        resolve_utterance: ResolveUtteranceFunc,
        current_memory_values: MemoryValuesFunc,
        resolve_activation_target: ResolveActivationTarget,
        advance_or_complete: AdvanceOrCompleteFunc,
        response_registry: ResponseRegistry,
        mcp_runtime: Optional["MCPRuntime"] = None,
        on_confirmed_cancel: Optional[ConfirmedCancelFunc] = None,
        hooks: Optional[HookRegistry] = None,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._tool_funcs = tool_funcs
        self._response_registry = response_registry
        self._confirmation_gate = ToolConfirmationGate(
            skill_catalog=skill_catalog,
            tool_funcs=tool_funcs,
            tool_invoker=tool_invoker,
            resolve_utterance=resolve_utterance,
            mcp_runtime=mcp_runtime,
            on_confirmed_cancel=on_confirmed_cancel,
            mismatched_argument_names=self._mismatched_argument_names,
        )
        self._confirmation_gate.bind_execute_step_recorder(
            self._record_execute_tool_event
        )
        self._confirmation_gate.bind_after_pending_cleared(
            self._finalize_cleared_pending_confirmation
        )
        self._tool_invoker = tool_invoker
        self._current_memory_values = current_memory_values
        self._resolve_activation_target = resolve_activation_target
        self._advance_or_complete = advance_or_complete
        self._mcp_runtime = mcp_runtime
        self._hooks = hooks if hooks is not None else HookRegistry.empty()

    def begin_user_turn(self) -> None:
        """Reset per-turn confirmation responses."""
        self._confirmation_gate.begin_user_turn()

    def consume_confirmation_ask(self) -> Optional[AgentResponse]:
        """Return and clear a confirmation ask produced during tool dispatch."""
        return self._confirmation_gate.consume_confirmation_ask()

    def begin_dispatch(self) -> None:
        """Reset the confirmation pause marker before one tool dispatch."""
        self._confirmation_gate.begin_dispatch()

    def dispatch_paused(self) -> bool:
        """Return whether the dispatch since :meth:`begin_dispatch` paused."""
        return self._confirmation_gate.dispatch_paused()

    def dispatch_hooked(self) -> Optional[ToolResultHookOutcome]:
        """Return the hooked result of a confirmed step in the dispatch, if any."""
        return self._confirmation_gate.dispatch_hooked()

    def confirmation_reask(
        self, tracker_handle: TrackerHandle
    ) -> Optional[AgentResponse]:
        """Return the pending confirmation's authored ask again, if it has one."""
        return self._confirmation_gate.reask(tracker_handle)

    def consume_confirmation_denial(self) -> Optional[AgentResponse]:
        """Return and clear a denial utter queued on confirmation decline."""
        return self._confirmation_gate.consume_confirmation_denial()

    def run_cancel_skill(
        self,
        *,
        confirmation: RequiresConfirmation,
        tracker_handle: TrackerHandle,
    ) -> str:
        """Start the ``cancel`` confirmation before the skill is dropped."""
        return self._confirmation_gate.run_cancel_skill(
            confirmation=confirmation,
            tracker_handle=tracker_handle,
        )

    def _mismatched_argument_names(
        self,
        tool_args: Mapping[str, Any],
        active_skill_id: str,
        tracker_handle: TrackerHandle,
    ) -> list[str]:
        """Return every model argument that contradicts a stored value.

        Args:
            tool_args: Arguments the model chose for this call.
            active_skill_id: Skill whose stored values may constrain the call.
            tracker_handle: Tracker whose current memory is compared.

        Returns:
            Disagreeing argument names in call order, or an empty list when the
            call is allowed.
        """
        skill = self._skill_catalog.skill_by_id(active_skill_id)
        parameter_maps = [
            step.parameters
            for block in (ordered_blocks_in_body(skill) if skill else [])
            for step in block.steps
            if isinstance(step, ExecuteStep)
        ]
        return mismatched_argument_names(
            tool_args=tool_args,
            memory_values=self._current_memory_values(tracker_handle),
            ordered_step_parameter_maps=parameter_maps,
            active_skill_id=active_skill_id,
        )

    async def dispatch_builder_tool(
        self,
        *,
        tool_name: str,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        memory_values: Mapping[str, Any],
        active_skill_id: str,
        active_target_id: str,
        tool_func: Optional[Callable[..., Any]],
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
        knowledge_searched: bool = False,
        response_offer: Optional[ResponseToolOffer] = None,
    ) -> str:
        """Enforce constraints and invoke an LLM-dispatched builder tool.

        A closed ``requires`` gate is refused first, against live memory. A tool
        marked ``llm_invokable: false`` is refused next: only ordered-block
        ``execute_tool`` steps may run it. A name absent from this response's
        offer is refused after that. An argument that contradicts a stored value
        is refused before confirmation and schema validation. See
        :class:`ResponseToolOffer`.

        Args:
            tool_name: Builder tool the model called.
            tool_args: Arguments from the model tool call.
            tracker_handle: Live tracker for the current turn.
            memory_values: Memory for the closed-gate check. Also the
                allowlist input when *response_offer* is omitted.
            active_skill_id: Skill that owns the call.
            active_target_id: Compiled id of the active frame.
            tool_func: Local tool callable, when this name is not an MCP tool.
            tool_call_metadata: MCP ``_meta`` for this call, if any.
            knowledge_searched: When true, every custom tool is refused.
            response_offer: Offer captured for this response. ``None``
                recomputes visibility from *memory_values*.

        Returns:
            The tool result JSON, or an engine refusal JSON string.
        """
        gated_tools = self._skill_catalog.resolve_tool_gates(
            active_skill_id, active_target_id
        )
        tool_gate = next((tool for tool in gated_tools if tool.name == tool_name), None)
        if tool_gate is not None and not self._is_tool_gate_open(
            tool_gate, memory_values
        ):
            structlogger.warning(
                "mantle.skill_executor.dispatch.gated_tool.blocked",
                tool_name=tool_name,
            )
            return format_engine_refusal_as_json(
                f"Tool '{tool_name}' gating condition not met "
                "for the current skill state."
            )
        if not self._skill_catalog.is_tool_llm_invokable(
            active_skill_id, active_target_id, tool_name
        ):
            structlogger.warning(
                "mantle.skill_executor.dispatch.tool_not_llm_invokable",
                tool_name=tool_name,
            )
            return format_engine_refusal_as_json(
                f"Tool '{tool_name}' cannot be invoked by the model. "
                "The engine runs it at the right step. Do not call it."
            )
        if not self._is_tool_offered(
            tool_name=tool_name,
            active_skill_id=active_skill_id,
            active_target_id=active_target_id,
            memory_values=memory_values,
            knowledge_searched=knowledge_searched,
            response_offer=response_offer,
        ):
            structlogger.warning(
                "mantle.skill_executor.dispatch.tool_not_offered",
                tool_name=tool_name,
            )
            return format_engine_refusal_as_json(
                f"Tool '{tool_name}' was not offered this turn."
            )
        argument_names = self._mismatched_argument_names(
            tool_args, active_skill_id, tracker_handle
        )
        if argument_names:
            return _refusal_for_mismatched_arguments(tool_name, argument_names)
        if tool_gate is not None and is_confirmation_gate_active(
            tool_gate.requires_confirmation
        ):
            return self._confirmation_gate.gate_builder_tool(
                tool_gate=tool_gate,
                tool_name=tool_name,
                tool_args=tool_args,
                tracker_handle=tracker_handle,
                skill_id=active_skill_id,
                tool_call_metadata=tool_call_metadata,
            )
        validation_error = self._tool_invoker.validate_builder_tool_arguments(
            active_skill_id,
            tool_name,
            tool_func,
            tool_args,
        )
        if validation_error is not None:
            return validation_error
        return await self._tool_invoker.call_builder_tool(
            tool_func,
            tool_name,
            tool_args,
            tracker_handle,
            tool_call_metadata=tool_call_metadata,
        )

    async def dispatch_execute_step(
        self,
        *,
        step: ExecuteStep,
        tracker_handle: TrackerHandle,
        active_skill_id: str,
        tool_func: Optional[Callable[..., Any]],
    ) -> ExecuteStepOutcome:
        """Run an execute-step tool, or return a pause/block outcome when gated.

        Returns ``None`` when the tool ran successfully and the caller should
        advance the step. A closed ``requires`` gate returns
        :attr:`ExecuteStepControl.YIELD_TO_LLM`. Confirmation handling returns
        that same control signal or a WAIT :class:`AgentResponse`.
        """
        # Resolve any ``session.<namespace>.<entry>`` parameter references
        # against current memory so the tool receives the stored value
        # (e.g. the resolved card id) rather than the literal reference
        # string. Literal parameter values pass through unchanged.
        resolved_parameters = resolve_parameter_map(
            step.parameters, self._current_memory_values(tracker_handle)
        )
        memory_values = self._current_memory_values(tracker_handle)
        execute_only = step.execute_tool in EXECUTE_ONLY_TOOL_NAMES
        tool_gate = (
            None
            if execute_only
            else self._tool_gate(
                active_skill_id=active_skill_id,
                target_id=tracker_handle.active_target_id or "",
                tool_name=step.execute_tool,
            )
        )
        if tool_gate is not None and not self._is_tool_gate_open(
            tool_gate, memory_values
        ):
            structlogger.warning(
                "mantle.skill_executor.advance_steps.gated_tool.blocked",
                tool=step.execute_tool,
            )
            # Fail closed without a user-visible error: stay on this step and
            # yield to the LLM so it can collect missing memory (or cancel).
            # LLM tool dispatch keeps the same message as tool JSON only.
            return ExecuteStepControl.YIELD_TO_LLM

        validation_error = self._tool_invoker.validate_builder_tool_arguments(
            active_skill_id,
            step.execute_tool,
            tool_func,
            resolved_parameters,
        )
        if validation_error is not None:
            structlogger.warning(
                "mantle.skill_executor.advance_steps.tool_arguments_invalid",
                tool=step.execute_tool,
            )
            return ExecuteStepControl.YIELD_TO_LLM

        confirmation_outcome = await self._confirmation_outcome(
            step=step,
            tool_gate=tool_gate,
            resolved_parameters=resolved_parameters,
            tracker_handle=tracker_handle,
            active_skill_id=active_skill_id,
        )
        if confirmation_outcome is not None:
            return confirmation_outcome

        with traced_tool_execution(
            tracker_handle.tracker,
            tool_name=step.execute_tool,
            tool_call_id=None,
            arguments=resolved_parameters,
            skill_id=active_skill_id or None,
            source=genai_semconv.TOOL_SOURCE_STEP,
        ) as tool_span:
            tool_result = await self._tool_invoker.call_builder_tool(
                tool_func,
                step.execute_tool,
                resolved_parameters,
                tracker_handle,
            )
            structlogger.debug(
                "mantle.skill_executor.advance_steps.execute_tool",
                tool=step.execute_tool,
                result=tool_result,
            )
            hooked = await self._record_execute_tool_event(
                tracker_handle,
                tool_name=step.execute_tool,
                arguments=resolved_parameters,
                result=tool_result,
                mcp_server=(
                    None
                    if execute_only
                    else _imported_mcp_server(
                        self._mcp_runtime, active_skill_id, step.execute_tool
                    )
                ),
                skill_id=active_skill_id,
                parameter_map=step.parameters,
            )
            stored = _stored_tool_result(step.execute_tool, hooked)
            tool_span.record_result(
                result=stored.result,
                is_error=stored.is_error,
                error_message=stored.error_message,
            )
        return None

    async def resolve_and_advance(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        *,
        replay_result: bool = False,
    ) -> str:
        """Resume or cancel a pending tool, then advance an execute-step pause."""
        pending_before = tracker_handle.pending_tool_confirmation_for_active_frame()
        result, resolution_complete = await self._confirmation_gate.dispatch_resolve(
            tool_args, tracker_handle, replay_result=replay_result
        )
        # Ordered-block execute pauses leave the frame on the execute step;
        # advance only after a successful confirm/decline (pending cleared).
        # Invalid resolve (e.g. non-boolean ``confirmed``) leaves pending intact
        # — do not advance, or the gate would no longer cover that step.
        # Schema-invalid stored args leave pending in place so confirmation
        # still covers the step; a completed run or decline advances.
        if pending_before is not None and resolution_complete:
            self._finalize_cleared_pending_confirmation(tracker_handle, pending_before)
        return result

    def _finalize_cleared_pending_confirmation(
        self,
        tracker_handle: TrackerHandle,
        pending_tool_confirmation: PendingToolConfirmation,
    ) -> None:
        """Advance past an execute-step pause and requeue deferred next instructions.

        Shared by explicit resolve and newest-wins supersede so both leave the
        frame and side-effect queue consistent after pending is cleared.
        """
        if pending_tool_confirmation.execute_step_id is not None:
            self.advance_after_confirmation(tracker_handle, pending_tool_confirmation)
        if pending_tool_confirmation.deferred_next:
            self._requeue_deferred_instructions(pending_tool_confirmation)

    def _requeue_deferred_instructions(
        self, pending_tool_confirmation: PendingToolConfirmation
    ) -> None:
        """Re-queue ``ToolResult.next`` instructions held back by the pause.

        Confirm and decline both release them: they came from other tools in
        the paused response that ran successfully, so they do not depend on
        the confirmed tool's outcome. The orchestrator's batch flush runs them.
        """
        self._tool_invoker.requeue_instructions(
            [
                PendingInstruction(
                    tool_name=deferred.tool_name, instruction=deferred.instruction
                )
                for deferred in pending_tool_confirmation.deferred_next
            ]
        )
        structlogger.info(
            "mantle.skill_executor.tool.next.requeued_after_confirmation",
            pending_tool=pending_tool_confirmation.tool_name,
            count=len(pending_tool_confirmation.deferred_next),
        )

    def advance_after_confirmation(
        self,
        tracker_handle: TrackerHandle,
        pending_tool_confirmation: PendingToolConfirmation,
    ) -> None:
        """Advance past an ordered-block execute step that paused for confirmation.

        Confirm and decline both leave the tool's side effects decided (ran or
        skipped), so the block must not re-enter the same ``requires_confirmation``
        gate on the next ``advance_steps`` pass.
        """
        execute_step_id = pending_tool_confirmation.execute_step_id
        if execute_step_id is None:
            return

        frame = tracker_handle.active_frame
        if frame is None:
            return
        if (
            pending_tool_confirmation.frame_id is not None
            and frame.frame_id != pending_tool_confirmation.frame_id
        ):
            return

        target_id = tracker_handle.active_target_id
        step_id = tracker_handle.active_step_id
        if target_id is None or step_id is None:
            return
        target = self._resolve_activation_target(target_id)
        if target is None:
            return
        step = target.step_by_id(step_id)
        if not isinstance(step, ExecuteStep):
            return
        if step.id != execute_step_id:
            return
        if step.execute_tool != pending_tool_confirmation.tool_name:
            return
        if not isinstance(frame, OrderedBlockStackFrame):
            return

        structlogger.info(
            "mantle.skill_executor.execute_step.advanced_after_confirmation",
            tool_name=pending_tool_confirmation.tool_name,
            execute_step_id=execute_step_id,
        )
        self._advance_or_complete(step.next, frame, tracker_handle)

    def _tool_gate(
        self,
        *,
        active_skill_id: str,
        target_id: str,
        tool_name: str,
    ) -> Optional[GatedTool]:
        """Resolve the gate for an engine-driven ``execute_tool`` step.

        Delegates to :meth:`SkillCatalog.effective_tool_gate` so an
        ordered-block step honours skill-level ``requires`` /
        ``requires_confirmation`` even though the active sub-block is non-routable.
        """
        return self._skill_catalog.effective_tool_gate(
            active_skill_id, target_id, tool_name
        )

    def _is_tool_offered(
        self,
        *,
        tool_name: str,
        active_skill_id: str,
        active_target_id: str,
        memory_values: Mapping[str, Any],
        knowledge_searched: bool,
        response_offer: Optional[ResponseToolOffer] = None,
    ) -> bool:
        """Return whether *tool_name* was offered for the active skill and target.

        After ``search_knowledge``, no custom tool is offered. A snapshotted
        offer is not reused for a different skill. A new target must still
        list the name under the snapshot's memory.
        """
        if knowledge_searched:
            return False
        if response_offer is None:
            return tool_name in self._visible_custom_tool_names(
                active_skill_id, active_target_id, memory_values
            )
        if tool_name not in response_offer.tool_names:
            return False
        if active_skill_id != response_offer.skill_id:
            return False
        if active_target_id == response_offer.target_id:
            return True
        return tool_name in self._visible_custom_tool_names(
            active_skill_id,
            active_target_id,
            response_offer.memory_values,
        )

    def _visible_custom_tool_names(
        self,
        skill_id: str,
        target_id: str,
        memory_values: Mapping[str, Any],
    ) -> list[str]:
        """Return custom-tool names visible for *skill_id* and *target_id*."""
        return visible_custom_tool_names_for_skill(
            self._skill_catalog,
            skill_id,
            target_id,
            self._tool_funcs,
            memory_values,
            self._mcp_runtime.mcp_tool_schemas
            if self._mcp_runtime is not None
            else None,
            self._response_registry,
        )

    @staticmethod
    def _is_tool_gate_open(tool: GatedTool, memory_values: Mapping[str, Any]) -> bool:
        """Return whether a tool's ``requires`` condition allows dispatch.

        Runtime dispatch fails closed: evaluation errors block the tool rather
        than silently allowing it.
        """
        if tool.requires is None:
            return True
        try:
            return bool(evaluate_expression(tool.requires, memory_values))
        except Exception:
            structlogger.warning(
                "mantle.skill_executor.dispatch.gate_eval_error",
                tool_name=tool.name,
            )
            return False

    async def _confirmation_outcome(
        self,
        *,
        step: ExecuteStep,
        tool_gate: Optional[GatedTool],
        resolved_parameters: Dict[str, Any],
        tracker_handle: TrackerHandle,
        active_skill_id: str,
    ) -> Optional[ExecuteStepOutcome]:
        """Pause or yield for ``requires_confirmation`` on an execute step.

        Returns ``None`` when confirmation is not required for this tool.

        After a fresh gate call there are three outcomes:
        - Engine ask queued → WAIT :class:`AgentResponse` (stay on the step).
        - Pause succeeded but ``utter_for_confirmation`` was omitted → no ask
          is queued by design (LLM owns that response); yield
          :attr:`ExecuteStepControl.YIELD_TO_LLM` so the model can ask.
        - Gate failed (e.g. empty resolved ask, or a confirmation pending on
          another frame that cannot be superseded) → WAIT error; do not treat
          a missing ask as success.
        A pending ``cancel`` question yields to the model so this step
        does not replace that ask.
        """
        if tool_gate is None or not is_confirmation_gate_active(
            tool_gate.requires_confirmation
        ):
            return None

        pending = tracker_handle.pending_tool_confirmation_for_active_frame()
        if pending is not None and pending.tool_name == TOOL_CANCEL:
            return ExecuteStepControl.YIELD_TO_LLM
        if (
            pending is not None
            and pending.tool_name == step.execute_tool
            and pending.execute_step_id == step.id
        ):
            # Already paused on this step — let the LLM call resolve.
            return ExecuteStepControl.YIELD_TO_LLM

        tool_result = self._confirmation_gate.gate_builder_tool(
            tool_gate=tool_gate,
            tool_name=step.execute_tool,
            tool_args=resolved_parameters,
            tracker_handle=tracker_handle,
            skill_id=active_skill_id,
            execute_step_id=step.id,
            execute_step_parameters=step.parameters,
        )
        confirmation_ask = self._confirmation_gate.consume_confirmation_ask()
        pending_after = tracker_handle.pending_tool_confirmation_for_active_frame()
        paused_on_step = (
            pending_after is not None
            and pending_after.tool_name == step.execute_tool
            and pending_after.execute_step_id == step.id
        )
        if confirmation_ask is not None or paused_on_step:
            await self._record_execute_tool_event(
                tracker_handle,
                tool_name=step.execute_tool,
                arguments=resolved_parameters,
                result=tool_result,
                skill_id=active_skill_id,
                parameter_map=step.parameters,
                awaiting_confirmation=True,
            )

        if confirmation_ask is not None:
            return confirmation_ask

        # No ask queued. If pending is set for this step, the pause succeeded
        # with an omitted ask template — yield to the LLM. Otherwise the gate
        # failed and we surface its error (missing ask is not an error by itself).
        if paused_on_step:
            return ExecuteStepControl.YIELD_TO_LLM

        _, error_message = error_from_tool_payload(tool_result)
        return AgentResponse(
            text=error_message
            or (f"Tool '{step.execute_tool}' could not start " "confirmation."),
            mode=ResponseMode.WAIT,
        )

    async def _record_execute_tool_event(
        self,
        tracker_handle: TrackerHandle,
        *,
        tool_name: str,
        arguments: Dict[str, Any],
        result: str,
        mcp_server: Optional[str] = None,
        skill_id: Optional[str] = None,
        parameter_map: Optional[Mapping[str, Any]] = None,
        awaiting_confirmation: bool = False,
    ) -> ToolResultHookOutcome:
        """Append the tool-run event for a deterministic tool run.

        Stores ``execute-step-`` replay ids so conversation history includes
        the result. ``modify_tool_result`` runs first; the stored text, error
        flag, and arguments are what it returns. Memory the hook writes is
        stamped with the replay id, which the ``ToolExecuted`` event carries.
        The tool's held outcome response follows the hooked error flag; records
        for runs with no held outcome (pauses, ``listen``, ``hangup``) leave it
        alone.

        Returns:
            The hook outcome whose value and error flag were stored. Use
            :func:`_stored_tool_result` for the tracker's view of it.
        """
        is_error, _ = error_from_tool_payload(result)
        active_skill_id, _ = tracker_handle.memory_scope()
        scope_skill_id = skill_id or active_skill_id
        replay_id = _synthetic_replay_id(EXECUTE_STEP_REPLAY_ID_PREFIX)
        with tracker_handle.recording_tool_call(replay_id):
            hooked = await apply_tool_result_hooks(
                self._hooks,
                tool_name=tool_name,
                arguments=dict(arguments),
                value=result,
                is_error=is_error,
                memory=(
                    MemorySlice(tracker_handle.memory, scope_skill_id)
                    if scope_skill_id
                    else None
                ),
                awaiting_confirmation=awaiting_confirmation,
            )
        self._tool_invoker.finish_engine_outcome(tool_name, is_error=hooked.is_error)
        stored = _stored_tool_result(tool_name, hooked)
        dispatch = dispatch_result_from_payload(result)
        persisted_is_hint = not stored.is_error and (
            dispatch.status != STATUS_SUCCESS or hooked.value != result
        )
        recorded_arguments = redact_pii_in_execute_step_arguments(
            self._skill_catalog,
            tracker_handle.memory.project_memory,
            scope_skill_id,
            parameter_map or {},
            hooked.arguments,
        )
        metadata: Dict[str, Any] = {
            METADATA_TOOL_SOURCE: METADATA_TOOL_SOURCE_EXECUTE_STEP,
            METADATA_TOOL_CALL_ID: replay_id,
            METADATA_TOOL_BATCH_ID: replay_id,
        }
        if mcp_server is not None:
            metadata["mcp_server"] = mcp_server
        tracker_handle.apply_events(
            create_tool_execution_events(
                tool_name=tool_name,
                arguments=recorded_arguments,
                source="mcp" if mcp_server is not None else "local",
                result=stored.result,
                is_error=stored.is_error,
                error_message=stored.error_message,
                mcp_server=mcp_server,
                metadata=metadata,
                skill_id=active_skill_id or None,
                is_hint=persisted_is_hint,
            )
        )
        return hooked
