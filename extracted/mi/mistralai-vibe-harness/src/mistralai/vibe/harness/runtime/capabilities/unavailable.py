"""The handler a kept Session binds to a saved Tool or Hook that this build does not have."""

from ...core import protocol as core_protocol
from .models import (
    CapabilityInvocation,
    CapabilityInvocationResult,
    PostAgentTurnHookAccept,
    PostAgentTurnHookInvocation,
    PostLlmCallHookAccept,
    PostLlmCallHookInvocation,
    PostToolCallHookContinue,
    PostToolCallHookInvocation,
    PreAgentTurnHookContinue,
    PreAgentTurnHookInvocation,
    PreLlmCallHookContinue,
    PreLlmCallHookInvocation,
    PreToolCallHookContinue,
    PreToolCallHookInvocation,
    PreToolCallHookSkip,
    ProvidedToolInvocation,
    ProvidedToolInvocationFailed,
)


class UnavailableCapabilityHandler:
    """Fail a Tool's calls and pass at a Hook, for a route with no handler in this build.

    A Session restored on other code keeps the Tools and Hooks it saved (see
    `SessionRuntime.open`). Where the new code lost one, the Session goes on: a call of the
    Tool returns a tool error the model reads, and the Hook is skipped: it leaves its input as
    it is, so a tool call a lost pre-tool-call Hook would check runs. A lost Hook never
    blocks the Session's tool calls.

    One case refuses instead: a pre-tool-call Hook call that was already pending when the
    Session was restored (its checks waiting on an approval, say), named in
    `pending_action_ids`. The Action holds the whole pre-tool-call chain of that one tool
    call, and one of its checks is gone, so that call does not run, with a reason the model
    reads. The rest of the Session runs, and a new call of the same tool is not checked by
    the lost Hook: that is the cost of never blocking a Session on a lost Hook.
    """

    def __init__(self, *, pending_action_ids: frozenset[str] = frozenset()) -> None:
        self._pending_action_ids = pending_action_ids

    async def invoke(self, invocation: CapabilityInvocation) -> CapabilityInvocationResult:
        if isinstance(invocation, ProvidedToolInvocation):
            name = invocation.tool.qualified_name
            message = f"Tool {name!r} is not available on this build"
            return ProvidedToolInvocationFailed(
                error=core_protocol.ProtocolError(
                    code="capability_unavailable",
                    message=message,
                    retryable=False,
                    details={"tool": name},
                ),
                content=[core_protocol.TextContentBlock(text=message)],
            )
        if isinstance(invocation, PreAgentTurnHookInvocation):
            return PreAgentTurnHookContinue(user_content=invocation.user_content)
        if isinstance(invocation, PreLlmCallHookInvocation):
            return PreLlmCallHookContinue()
        if isinstance(invocation, PostLlmCallHookInvocation):
            return PostLlmCallHookAccept()
        if isinstance(invocation, PostAgentTurnHookInvocation):
            return PostAgentTurnHookAccept()
        if isinstance(invocation, PreToolCallHookInvocation):
            if invocation.action_id not in self._pending_action_ids:
                return PreToolCallHookContinue(
                    effective_arguments=dict(invocation.tool_call.call.arguments)
                )
            return PreToolCallHookSkip(
                reason=[
                    core_protocol.TextContentBlock(
                        text=(
                            "This tool call did not run: it was waiting on its checks when "
                            f"the session moved to this build, and one of them, hook "
                            f"{invocation.binding_id!r}, is not in this build"
                        )
                    )
                ]
            )
        if isinstance(invocation, PostToolCallHookInvocation):
            return PostToolCallHookContinue(tool_result=invocation.tool_result)
        raise TypeError(f"unknown capability invocation {type(invocation).__name__}")


__all__ = ["UnavailableCapabilityHandler"]
