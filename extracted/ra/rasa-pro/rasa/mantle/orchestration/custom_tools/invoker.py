"""Validate and invoke local and MCP builder tools."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from typing import Any, NamedTuple, Optional

import anyio
import structlog

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.api.channels.v1.transfer import TransferError
from rasa.mantle.llm.custom_tool_schemas import resolve_builder_tool_schema
from rasa.mantle.memory.manager import (
    MemoryWriteError,
    ProjectMemoryAlreadySetError,
)
from rasa.mantle.memory.validation_tools import (
    is_memory_validation_tool,
    snapshot_accessible_memory,
)
from rasa.mantle.orchestration.custom_tools.payload import (
    INVALID_ARGUMENTS_ERROR_CODE,
    error_from_tool_payload,
    format_error_as_json,
    format_retryable_error_as_json,
)
from rasa.mantle.orchestration.verbatim_triggers import VerbatimTriggerEvaluator
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.tools.argument_conversion import (
    ArgumentConversionError,
    convert_tool_arguments,
)
from rasa.mantle.tools.argument_validation import (
    coerce_tool_arguments,
    unusable_tool_schema_error,
    validate_tool_arguments,
)
from rasa.mantle.tools.mcp_runtime import MCPRuntime
from rasa.mantle.tools.result import NextInstruction, ToolResult

structlogger = structlog.get_logger()

_NO_INSTRUCTIONS: tuple[NextInstruction, ...] = ()


class PendingInstruction(NamedTuple):
    """A ``ToolResult.next`` instruction waiting to run, with its producing tool."""

    tool_name: str
    instruction: NextInstruction


def _mcp_schema_is_usable(schema: Optional[AgentToolSchema]) -> bool:
    """Return whether an imported MCP tool has a usable argument schema."""
    if schema is None or not schema.parameters:
        return False
    schema_type = schema.parameters.get("type")
    if schema_type is None:
        return True
    if schema_type == "object":
        return True
    return isinstance(schema_type, list) and "object" in schema_type


def _conversion_refusal_json(tool_name: str, error: ArgumentConversionError) -> str:
    structlogger.warning(
        "mantle.tools.argument_validation_failed",
        tool=tool_name,
        field_count=len(error.fields),
    )
    return format_retryable_error_as_json(str(error), code=INVALID_ARGUMENTS_ERROR_CODE)


class ToolInvoker:
    """Validate and invoke builder-defined local and MCP tools.

    Also owns the per-turn queue of ``ToolResult.next`` instructions produced
    by control-flow-capable dispatches (:meth:`call_builder_tool`). The queue
    is drained by the caller once the producing tool's bookkeeping is done.
    """

    def __init__(
        self,
        *,
        mcp_runtime: Optional[MCPRuntime],
        tool_timeout: float,
        verbatim_trigger_evaluator: VerbatimTriggerEvaluator,
    ) -> None:
        self._mcp_runtime = mcp_runtime
        self._tool_timeout = tool_timeout
        self._verbatim_trigger_evaluator = verbatim_trigger_evaluator
        self._pending: list[PendingInstruction] = []
        self._latest_run_queued: list[PendingInstruction] = []

    def begin_user_turn(self) -> None:
        """Drop instructions left over from a cancelled or failed turn."""
        self._pending = []

    @property
    def transfer_sent(self) -> bool:
        """Whether a tool sent a transfer during this turn."""
        from rasa.mantle.turn_context import current_turn_context

        try:
            return current_turn_context().transfer_sent
        except LookupError:
            return False

    def drain_pending_instructions(self) -> list[PendingInstruction]:
        """Return queued ``ToolResult.next`` instructions in order and clear them."""
        pending = self._pending
        self._pending = []
        return pending

    def finish_tool_outcome(self, tool_name: str, *, is_error: bool) -> None:
        """Queue the held outcome response for the final post-hook *is_error*."""
        self._latest_run_queued = []
        self._verbatim_trigger_evaluator.finish_tool_outcome(
            tool_name, is_error=is_error
        )

    def finish_engine_outcome(self, tool_name: str, *, is_error: bool) -> None:
        """Finish an execute-step or confirmed call and veto ``next`` on failure.

        These runs get their verdict here, so a failed one drops the instructions
        the latest :meth:`call_builder_tool` queued. Those of earlier runs stay,
        also when they came from the same tool. When the model resolves a
        confirmation, the orchestrator's own veto still runs later and can drop
        what was deferred from other calls.

        Args:
            tool_name: Tool whose run just got its final verdict.
            is_error: Whether the recorded call is a failure.
        """
        # By identity: instructions of two runs can compare equal. Read before
        # finishing, so a later record with no run of its own drops nothing.
        failed = {id(item) for item in self._latest_run_queued}
        self.finish_tool_outcome(tool_name, is_error=is_error)
        if not is_error:
            return
        kept = [item for item in self._pending if id(item) not in failed]
        dropped_count = len(self._pending) - len(kept)
        if not dropped_count:
            return
        self._pending = kept
        structlogger.warning(
            "mantle.skill_executor.tool.next_dropped_on_error",
            tool=tool_name,
            count=dropped_count,
        )

    def requeue_instructions(self, items: Sequence[PendingInstruction]) -> None:
        """Put instructions deferred by a confirmation pause back on the queue."""
        self._pending.extend(items)

    def validate_builder_tool_arguments(
        self,
        skill_id: str,
        tool_name: str,
        tool_func: Optional[Callable[..., Any]],
        tool_args: Mapping[str, Any],
    ) -> Optional[str]:
        """Validate arguments against the schema offered for a builder tool."""
        schema = resolve_builder_tool_schema(
            skill_id=skill_id,
            tool_name=tool_name,
            tool_func=tool_func,
            mcp_runtime=self._mcp_runtime,
        )
        if not self._is_imported_mcp_tool(skill_id, tool_name):
            refusal = validate_tool_arguments(
                schema, coerce_tool_arguments(schema, tool_args)
            )
            if refusal is not None or tool_func is None:
                return refusal
            # A model validator can refuse what the schema accepts. Refusing it
            # here, with the schema refusal, makes every caller treat the two
            # alike: an execute step yields instead of advancing past a tool
            # that never ran.
            return self._conversion_refusal(schema, tool_name, tool_func, tool_args)
        if not _mcp_schema_is_usable(schema):
            return unusable_tool_schema_error()
        return validate_tool_arguments(schema, tool_args)

    @staticmethod
    def _conversion_refusal(
        schema: Optional[AgentToolSchema],
        tool_name: str,
        func: Callable[..., Any],
        tool_args: Mapping[str, Any],
    ) -> Optional[str]:
        try:
            convert_tool_arguments(
                func, coerce_tool_arguments(schema, tool_args, exact_numbers=True)
            )
        except ArgumentConversionError as exc:
            return _conversion_refusal_json(tool_name, exc)
        return None

    def _timeout_for(self, func: Optional[Callable[..., Any]]) -> float:
        """Return the timeout for a local tool.

        A ``@tool(timeout_seconds=...)`` override wins over the agent-level
        ``tool_timeout``.
        """
        override = getattr(func, "_tool_timeout_seconds", None)
        return float(override) if override is not None else self._tool_timeout

    def _is_imported_mcp_tool(self, skill_id: str, tool_name: str) -> bool:
        return self._mcp_runtime is not None and self._mcp_runtime.has_mcp_tool(
            skill_id, tool_name
        )

    async def call_builder_tool(
        self,
        func: Optional[Callable[..., Any]],
        tool_name: str,
        tool_args: dict[str, Any],
        session: TrackerHandle,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
    ) -> str:
        """Invoke a builder tool, queue its ``next``, and hold its outcome.

        ``ToolResult.next`` instructions are appended to the pending queue in
        order; they run only when the caller calls
        :meth:`drain_pending_instructions`.

        The ``on_success`` / ``on_failure`` response and the ``when:`` triggers
        are held, not queued: result hooks can change ``is_error``, so the
        caller reports the final value through :meth:`finish_tool_outcome`.
        Without that call the raw result decides, at the next builder call or
        when the turn's responses are consumed.

        ``tool_call_metadata`` is forwarded only when this tool is an imported MCP
        tool. Local tools do not receive it.
        """
        # Settle first: the earlier call's `when:` triggers must read memory
        # before this tool writes to it.
        self._verbatim_trigger_evaluator.settle_held_tool_outcome()

        frame = session.active_frame
        when_scope: Optional[tuple[str, str]] = None
        memory_values_before: dict[str, Any] = {}
        if frame is not None:
            when_scope = session.memory.resolve_scope(frame)
            memory_values_before = snapshot_accessible_memory(
                session.memory, when_scope[0]
            )

        result, instructions = await self._invoke(
            func,
            tool_name,
            tool_args,
            session,
            tool_call_metadata=tool_call_metadata,
            allow_transfer=True,
        )
        queued_before = len(self._pending)
        self._queue_instructions(tool_name, instructions)
        self._latest_run_queued = self._pending[queued_before:]
        self._verbatim_trigger_evaluator.hold_tool_outcome(
            tool_name=tool_name,
            raw_result=result,
            tracker_handle=session,
            when_scope=when_scope,
            memory_values_before=memory_values_before,
        )
        return result

    async def call_tool_func(
        self,
        func: Optional[Callable[..., Any]],
        tool_name: str,
        tool_args: dict[str, Any],
        session: TrackerHandle,
        skill_id: Optional[str] = None,
    ) -> str:
        """Invoke a local or MCP tool and return its serialized result.

        Used by callers that do not honour control flow (memory validation tools
        such as ``run_after_setting_<field>``, settable writes, button-source
        tools, correction replay), so any ``ToolResult.next`` is logged and
        dropped. The ``on_tool_result`` / ``modify_tool_result`` hook lanes are
        unrelated: they run in the orchestrator around LLM-dispatched calls.
        """
        result, instructions = await self._invoke(
            func, tool_name, tool_args, session, skill_id
        )
        if instructions:
            structlogger.warning(
                "mantle.skill_executor.tool.next_ignored",
                tool=tool_name,
                count=len(instructions),
                reason=(
                    "control flow is only honoured for LLM-dispatched and "
                    "execute-step tools"
                ),
            )
        return result

    def _queue_instructions(
        self, tool_name: str, instructions: Sequence[NextInstruction]
    ) -> None:
        """Append *instructions* produced by *tool_name* to the pending queue."""
        if not instructions:
            return
        self._pending.extend(
            PendingInstruction(tool_name=tool_name, instruction=instruction)
            for instruction in instructions
        )
        structlogger.debug(
            "mantle.skill_executor.tool.next_queued",
            tool=tool_name,
            count=len(instructions),
        )

    async def _invoke(
        self,
        func: Optional[Callable[..., Any]],
        tool_name: str,
        tool_args: dict[str, Any],
        session: TrackerHandle,
        skill_id: Optional[str] = None,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
        allow_transfer: bool = False,
    ) -> tuple[str, Sequence[NextInstruction]]:
        """Invoke a local or MCP tool; return its payload and ``next`` instructions.

        Memory writes retain the producing tool and arguments so correction
        replay can invoke the same producer. MCP failures are sanitized before
        being returned, while local tool errors remain actionable to builders.
        Every error path returns no instructions.
        """
        from rasa.mantle.tools.decorator import ToolContext

        ctx = ToolContext(session, skill_id, allow_transfer=allow_transfer)
        if skill_id is None:
            skill_id, _ = session.memory_scope()
        try:
            # Write provenance is needed to replay the producer during corrections.
            with session.recording_write(tool=tool_name, arguments=tool_args):
                raw, error_json = await self._invoke_registered_tool(
                    func,
                    tool_name,
                    tool_args,
                    skill_id,
                    ctx,
                    tool_call_metadata=tool_call_metadata,
                )
                if error_json is not None:
                    return error_json, _NO_INSTRUCTIONS
        except MemoryWriteError as exc:
            return self._json_for_memory_write_error(exc, tool_name), _NO_INSTRUCTIONS
        except Exception as exc:
            structlogger.error(
                "mantle.skill_executor.tool_error",
                tool=tool_name,
                error_type=type(exc).__name__,
            )
            structlogger.debug(
                "mantle.skill_executor.tool_error.debug",
                tool=tool_name,
                error=str(exc),
            )
            return format_error_as_json(str(exc)), _NO_INSTRUCTIONS

        if not isinstance(raw, ToolResult):
            structlogger.error(
                "mantle.skill_executor.tool.invalid_return",
                tool=tool_name,
                return_type=type(raw).__name__,
            )
            return format_error_as_json(
                f"Tool {tool_name!r} must return a ToolResult, "
                f"got {type(raw).__name__}."
            ), _NO_INSTRUCTIONS

        # Common values such as datetime and Decimal should remain usable by the LLM.
        try:
            result = json.dumps(raw.llm_response, default=str)
        except (TypeError, ValueError) as exc:
            structlogger.error(
                "mantle.skill_executor.tool.unserializable_result",
                tool=tool_name,
                error_type=type(exc).__name__,
            )
            return format_error_as_json(
                f"Tool {tool_name!r} returned a non-serializable result."
            ), _NO_INSTRUCTIONS

        if ctx._transfer_request is not None and not error_from_tool_payload(result)[0]:
            if raw.next:
                return format_error_as_json(
                    "A transfer tool cannot return next instructions."
                ), _NO_INSTRUCTIONS
            from rasa.mantle.turn_context import current_turn_context

            try:
                await current_turn_context().send_transfer(ctx._transfer_request)
            except TransferError as exc:
                return format_error_as_json(str(exc)), _NO_INSTRUCTIONS
            except Exception as exc:
                structlogger.error(
                    "mantle.transfer.send_failed", error_type=type(exc).__name__
                )
                return format_error_as_json(
                    "The transfer request could not be sent."
                ), _NO_INSTRUCTIONS
        return result, raw.next

    async def _invoke_registered_tool(
        self,
        func: Optional[Callable[..., Any]],
        tool_name: str,
        tool_args: dict[str, Any],
        skill_id: str,
        ctx: Any,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
    ) -> tuple[Any, Optional[str]]:
        """Run the MCP or local handler for a tool."""
        if self._mcp_runtime is not None and self._mcp_runtime.has_mcp_tool(
            skill_id, tool_name
        ):
            try:
                return await self._execute_mcp_tool(
                    skill_id,
                    tool_name,
                    tool_args,
                    ctx,
                    tool_call_metadata=tool_call_metadata,
                ), None
            except Exception as exc:
                # Remote errors may contain hostnames or credentials.
                # Log only the exception type; the LLM gets a sanitized result.
                structlogger.error(
                    "mantle.skill_executor.mcp_tool_error",
                    tool=tool_name,
                    error_type=type(exc).__name__,
                )
                return None, format_error_as_json(
                    f"Tool '{tool_name}' encountered an error."
                )
        if func is not None:
            # Local tools never receive hook metadata as arguments.
            try:
                schema = resolve_builder_tool_schema(
                    skill_id=skill_id,
                    tool_name=tool_name,
                    tool_func=func,
                    mcp_runtime=self._mcp_runtime,
                )
                call_args = convert_tool_arguments(
                    func, coerce_tool_arguments(schema, tool_args, exact_numbers=True)
                )
            except ArgumentConversionError as exc:
                return None, _conversion_refusal_json(tool_name, exc)
            timeout_seconds = self._timeout_for(func)
            try:
                with anyio.fail_after(timeout_seconds) as scope:
                    return await func(context=ctx, **call_args), None
            except TimeoutError:
                if not scope.cancelled_caught:
                    # The tool raised its own timeout (for example from an HTTP
                    # client); that is a tool error, not our wall-clock limit.
                    raise
                structlogger.warning(
                    "mantle.skill_executor.tool.timeout",
                    tool=tool_name,
                    timeout_seconds=timeout_seconds,
                )
                return None, format_error_as_json(
                    f"Tool '{tool_name}' timed out after {timeout_seconds} seconds."
                )
        return None, format_error_as_json(
            f"Unknown tool '{tool_name}' — no handler registered."
        )

    def _json_for_memory_write_error(
        self, exc: MemoryWriteError, tool_name: str
    ) -> str:
        """Serialize a denied memory write for the LLM, or a no-op for hooks."""
        # Hooks mirror YAML writes: an already-set project field is a no-op,
        # not a rollback.
        if isinstance(exc, ProjectMemoryAlreadySetError) and is_memory_validation_tool(
            tool_name
        ):
            structlogger.warning(
                "mantle.skill_executor.hook.project_already_set",
                tool=tool_name,
                reason=str(exc),
            )
            return json.dumps({"error": None})

        structlogger.warning(
            "mantle.skill_executor.tool.memory_write_denied",
            tool=tool_name,
            reason=str(exc),
        )
        return format_error_as_json(str(exc))

    async def _execute_mcp_tool(
        self,
        skill_id: str,
        tool_name: str,
        arguments: Mapping[str, Any],
        context: Any,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
    ) -> ToolResult:
        """Execute an MCP tool through the processor-owned runtime.

        LLM tool dispatch and ordered-block ``execute_tool`` both reach this
        method. ``meta_map.from_memory`` is read from the call's memory scope
        here. Ephemeral ``tool_call_metadata`` is forwarded unchanged and
        overlaid afterwards, so a hook key replaces a memory key.
        """
        if self._mcp_runtime is None:
            raise RuntimeError(f"MCP runtime is unavailable for tool {tool_name!r}.")
        server_id = self._mcp_runtime.server_id_for(skill_id, tool_name)
        call_kwargs: dict[str, Any] = {"memory": context.memory}
        if tool_call_metadata:
            call_kwargs["tool_call_metadata"] = tool_call_metadata
        return await self._mcp_runtime.call_mcp_tool(
            server_id,
            tool_name,
            arguments,
            **call_kwargs,
        )
