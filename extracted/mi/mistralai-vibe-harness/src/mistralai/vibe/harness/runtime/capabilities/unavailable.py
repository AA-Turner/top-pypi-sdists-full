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
    PreToolCallHookInvocation,
    PreToolCallHookSkip,
    ProvidedToolInvocation,
    ProvidedToolInvocationFailed,
)


class UnavailableCapabilityHandler:
    """Fail a Tool's calls and pass or skip at a Hook, for a route with no handler in this build.

    A Session restored on other code keeps the Tools and Hooks it saved (see
    `SessionRuntime.open`). Where the new code lost one, the Session goes on: a call of the
    Tool returns a tool error the model reads, and the Hook leaves its input as it is. A lost
    pre-tool-call Hook fails closed instead: it may have been a guard (a deny or approval
    check), so the tool calls it matches are skipped, with a reason the model reads.
    """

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
            return PreToolCallHookSkip(
                reason=[
                    core_protocol.TextContentBlock(
                        text=(
                            "This tool call did not run: a check it needs, hook "
                            f"{invocation.binding_id!r}, is not available on this build"
                        )
                    )
                ]
            )
        if isinstance(invocation, PostToolCallHookInvocation):
            return PostToolCallHookContinue(tool_result=invocation.tool_result)
        raise TypeError(f"unknown capability invocation {type(invocation).__name__}")


__all__ = ["UnavailableCapabilityHandler"]
