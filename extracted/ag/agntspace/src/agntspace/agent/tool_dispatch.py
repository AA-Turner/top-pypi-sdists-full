"""Run one tool call by name — the ONE resolution every tool loop uses.

The main agent (cloud and local) and the orchestrator's subagent loop used to
resolve tools separately. The orchestrator's copy called sync handlers and the
``ToolExecutor`` directly on the event loop, while its comment said it matched
``Agent._dispatch_tool``. Measured 2026-10-28 on a skill run: a subagent's
``search_vault`` blocked the loop for 30 s inside ``_run_async`` Path 2 and
came back as ``{"error": ""}`` (``str(TimeoutError())`` is empty). The circuit
breaker counted that as a failure while the decision log, which needs a
message, recorded the call as ``ok``. One dispatcher, one error text.

Resolution order:
  1. MCP external tool (``mcp_`` prefix, when an MCP client is wired).
  2. Registry tool with ``async_handler`` — awaited on this loop.
  3. Registry tool with a sync ``handler`` — in a worker thread with a copy
     of the caller's context (correlation id, authorized actions, the
     mutation counter), so ``_run_async`` inside it takes its Path 1 and
     runs coroutines on the main loop where their resources live.
  4. ``ToolExecutor.execute`` — the same worker-thread treatment.
"""

from __future__ import annotations

import asyncio
import contextvars
from collections.abc import Callable
from typing import Any

#: ``(tool_name, tool_input, exc, branch)`` — called on the event loop when a
#: handler raises, so the caller can route the crash to its error log.
CrashHook = Callable[[str, dict, BaseException, str], None]


def tool_error_message(exc: BaseException) -> str:
    """The text a failed tool call carries. Never empty: an exception with no
    message (``TimeoutError()``, ``CancelledError()``) reports its type name,
    because an empty ``error`` reads as success to anything that tests it."""
    text = str(exc).strip()
    return text or type(exc).__name__


async def run_tool(
    tool_name: str,
    tool_input: dict,
    *,
    registry: Any,
    tool_executor: Any,
    on_crash: CrashHook,
) -> Any:
    """Resolve ``tool_name`` and run it. Handler exceptions become
    ``{"error": <message>}`` after ``on_crash`` has seen them.

    Inside a tracked agent run (a skill run or a background delegation) the
    call is also recorded as one step on /agent-runs; elsewhere it is not.
    """
    from agntspace.agent_runs.recorder import tool_result_failed, track_tool_step  # noqa: PLC0415

    async with track_tool_step(tool_name) as step:
        result = await _resolve_and_run(
            tool_name, tool_input, registry=registry, tool_executor=tool_executor, on_crash=on_crash,
        )
        error = tool_result_failed(result)
        if error:
            step["status"], step["summary"] = "failed", error
        return result


async def _resolve_and_run(
    tool_name: str,
    tool_input: dict,
    *,
    registry: Any,
    tool_executor: Any,
    on_crash: CrashHook,
) -> Any:
    # A tool that reads a gated folder does not run for a cloud model. The
    # executor makes the same check; this one covers a tool registered
    # with its own handler, which never reaches the executor.
    from agntspace.security.gated_sources import tool_refusal  # noqa: PLC0415
    contract = getattr(registry, "_contract", None) if registry is not None else None
    if contract is None:
        contract = getattr(tool_executor, "_contract", None)
    withheld = tool_refusal(contract, tool_name, tool_input)
    if withheld is not None:
        return withheld

    # Transport only: every caller has already run the contract, confirmation,
    # untrusted-content and trust gates for this name under the
    # ``call_mcp_tool`` action (SEC-01). ``is_mcp_tool`` is the same predicate
    # those gates use, so the two cannot disagree about which calls are MCP.
    from agntspace.mcp.contract_action import is_mcp_tool  # noqa: PLC0415

    mcp_client = getattr(registry, "_mcp_client", None) if registry is not None else None
    if is_mcp_tool(tool_name) and mcp_client is not None:
        try:
            return await mcp_client.call_tool(tool_name, tool_input)
        except Exception as exc:  # noqa: BLE001 — every crash becomes an error result
            on_crash(tool_name, tool_input, exc, "mcp")
            return {"error": f"MCP tool failed: {tool_error_message(exc)}"}

    tools = getattr(registry, "_tools", None) if registry is not None else None
    tool = tools.get(tool_name) if isinstance(tools, dict) else None
    if tool is not None:
        if tool.async_handler is not None:
            try:
                return await tool.async_handler(tool_input)
            except Exception as exc:  # noqa: BLE001
                on_crash(tool_name, tool_input, exc, "async_handler")
                return {"error": tool_error_message(exc)}
        if tool.handler is not None:
            try:
                return await _in_thread(tool.handler, tool_input)
            except Exception as exc:  # noqa: BLE001
                on_crash(tool_name, tool_input, exc, "sync_handler")
                return {"error": tool_error_message(exc)}

    if tool_executor is not None:
        try:
            return await _in_thread(tool_executor.execute, tool_name, tool_input)
        except Exception as exc:  # noqa: BLE001
            on_crash(tool_name, tool_input, exc, "tool_executor")
            return {"error": tool_error_message(exc)}

    return {"error": f"No executor available for {tool_name}"}


async def _in_thread(fn: Callable[..., Any], *args: Any) -> Any:
    loop = asyncio.get_running_loop()
    ctx = contextvars.copy_context()
    return await loop.run_in_executor(None, ctx.run, fn, *args)
