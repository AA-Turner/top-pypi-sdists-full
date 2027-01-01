# @scry.entry
# id: code.context-benchmark-session~feacee8a
# kind: code
# status: active
# weight: 0.6
# extras:
#   lifecycle: implemented
# tags: ["topic:context-benchmark", "context-benchmark", "topic:running-context", "running-context", "scope:dashboard", "dashboard", "R11", "topic:claude-agent-sdk", "claude-agent-sdk", "paid-api"]
# summary: >
#   The real model session of the context-size benchmark's part two (unit R11). SdkSession starts
#   one Claude Agent SDK session with the options the reflect chat's control session is built with
#   (ControlSessionManager._build_options: the same system prompt, model and provider), then
#   switches tools off: no built-in tools, no allowed tools, no MCP servers, one model turn per
#   call. The first ask sends the chat's preface, the page, the chat's separator and the probe, as a
#   fresh chat session's first message does; later asks send the probe alone. ask() returns the
#   answer text with input, output and cached token counts, seconds and the model id. Every call
#   costs money: only context_benchmark_recall calls it, after the spend guard allowed the call.
#   Also: SdkSession, benchmark model call, tools off session, fresh chat session on a page,
#   ClaudeSDKClient benchmark, usage tokens of a call.
# rationale: >
#   Kept in its own module so the recall code and its tests import no SDK and can never call a
#   model by accident; this file is the one place the benchmark spends money.
# applies: >
#   changing how the benchmark calls the model, which tools or servers a benchmark session has,
#   or what a call's token counts are read from
# seeded_questions:
#   - "How does the context benchmark start a model session with tools off?"
#   - "Where does the context benchmark call the model?"
#   - "benchmark SdkSession tools off"
# @scry.entry.end
"""A fresh chat session on a page, with tools switched off (unit R11)."""
from __future__ import annotations

import asyncio
import time
import uuid
from typing import Callable, Optional

from agent.dashboard.context_benchmark_recall import Reply

# A call that has not answered by then is given up; its session ends and
# the probe is asked again by a resumed run.
CALL_TIMEOUT_SECONDS = 600.0


def _is_assistant(message) -> bool:
    from claude_agent_sdk import AssistantMessage  # noqa: PLC0415
    return isinstance(message, AssistantMessage)


def _is_result(message) -> bool:
    from claude_agent_sdk import ResultMessage  # noqa: PLC0415
    return isinstance(message, ResultMessage)


def _usage(message) -> dict:
    usage = getattr(message, "usage", None) or {}
    return usage if isinstance(usage, dict) else dict(getattr(usage, "__dict__", {}))


class SdkSession:
    """One session of the benchmark: the page, then one probe per call.

    ``job`` is the recall run's job (cut, treatment, page). ``model`` pins
    a model id; None leaves the model the chat's options give. The three
    callables are replaced in tests, which never reach a real client."""

    def __init__(self, job: dict, model: Optional[str] = None,
                 new_client: Optional[Callable] = None,
                 is_assistant: Callable = _is_assistant,
                 is_result: Callable = _is_result,
                 timeout: float = CALL_TIMEOUT_SECONDS) -> None:
        self.job, self.model, self.timeout = job, model, timeout
        self._new_client = new_client
        self._is_assistant, self._is_result = is_assistant, is_result
        self._loop = asyncio.new_event_loop()
        self._client = None
        self._sent_page = False

    def options(self):
        """The chat's session options, with every tool switched off."""
        from agent.dashboard import control_loop as cl  # noqa: PLC0415
        mgr = cl.ControlSessionManager()
        opts = mgr._build_options(
            session_id=str(uuid.uuid4()),
            # The control session's own prompt, written to a file named by
            # its hash so the live control prompt file is not rewritten.
            system_prompt=cl._build_system_prompt(),
            allowed_tools=[], strict_mcp=True)
        opts.tools = []            # no built-in tool
        opts.mcp_servers = {}      # no scry, no reflect
        opts.max_turns = 1         # one model turn per probe
        if self.model:
            opts.model = self.model
        return opts, mgr

    async def _connect(self) -> None:
        opts, mgr = self.options()
        self._client = (self._new_client or mgr._new_client)(opts)
        await self._client.connect()

    async def _ask(self, text: str) -> Reply:
        from agent.dashboard import reflect_chat  # noqa: PLC0415
        if self._client is None:
            await self._connect()
        if not self._sent_page:
            # A fresh chat session's first message: preface, page, separator, line.
            text = (reflect_chat._CHAT_PREFACE + self.job["page"]
                    + reflect_chat._CHAT_SEPARATOR + text)
        started = time.monotonic()
        await self._client.query(text)
        self._sent_page = True
        parts: list[str] = []
        model = self.model or ""
        usage: dict = {}
        async for message in self._client.receive_response():
            if self._is_assistant(message):
                model = getattr(message, "model", None) or model
                for block in getattr(message, "content", None) or []:
                    if isinstance(getattr(block, "text", None), str):
                        parts.append(block.text)
            elif self._is_result(message):
                usage = _usage(message)
                if getattr(message, "is_error", False):
                    raise RuntimeError(
                        f"the model call failed: {getattr(message, 'result', '') or 'error'}")
        return Reply(
            text="".join(parts).strip(),
            input_tokens=int(usage.get("input_tokens") or 0),
            output_tokens=int(usage.get("output_tokens") or 0),
            cache_read_tokens=int(usage.get("cache_read_input_tokens") or 0),
            cache_write_tokens=int(usage.get("cache_creation_input_tokens") or 0),
            seconds=time.monotonic() - started, model=model)

    def ask(self, text: str) -> Reply:
        return self._loop.run_until_complete(asyncio.wait_for(self._ask(text), self.timeout))

    def close(self) -> None:
        try:
            if self._client is not None:
                self._loop.run_until_complete(
                    asyncio.wait_for(self._client.disconnect(), 30))
        finally:
            self._client = None
            self._loop.close()
