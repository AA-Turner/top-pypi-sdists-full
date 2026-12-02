"""Abstract LLM provider interface and message types."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any


class LLMError(Exception):
    """User-facing LLM error with a clear reason.

    Wraps provider exceptions into messages suitable for showing
    to end-users (in chat, WhatsApp, UI, logs, etc.).
    """

    def __init__(
        self,
        reason: str,
        *,
        provider: str = "",
        model: str = "",
        original: Exception | None = None,
        retryable: bool = False,
        provider_wide: bool = False,
    ) -> None:
        self.reason = reason
        self.provider = provider
        self.model = model
        self.original = original
        self.retryable = retryable
        # True when every later call fails the same way (invalid key, credit,
        # quota, the configured model). False for a rejection of this request
        # only (context window, content policy). The work queue pauses on the
        # first and dead-letters the second.
        self.provider_wide = provider_wide
        super().__init__(reason)

    @property
    def user_message(self) -> str:
        """Short message safe to show to the user."""
        prefix = f"[{self.model}] " if self.model else ""
        return f"{prefix}{self.reason}"


class TerminalProviderRejection(Exception):
    """A non-retryable provider rejection that has already been logged.

    Batch callers must let this propagate and stop. Calling the provider
    again — per unit, per chunk, per source — cannot change an invalid key,
    a quota block, an unknown model, a content-policy refusal, or a context
    window that is already too small.
    """

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def is_terminal_provider_rejection(exc: BaseException) -> bool:
    """True when retrying this call cannot succeed.

    ``VisionUnavailableError`` is included: installing a vision model is not
    something a retry does.
    """
    return isinstance(exc, LLMError) and not exc.retryable


def log_llm_failure(logger: Any, msg: str, *args: object, exc: BaseException) -> bool:
    """Log an LLM-call failure. Returns True when it is terminal.

    A non-retryable ``LLMError`` is a warning. ``log.exception`` would open
    an active /logs incident, and the error-log forwarder groups by the
    unformatted template, so every scheduler tick increments the same row.
    The key, quota, model, or policy does not change by retrying.

    Every other exception stays ``logger.exception`` so unexpected crashes
    remain visible. Call this from the ``except`` block: ``logger.exception``
    reads the active exception.
    """
    if is_terminal_provider_rejection(exc):
        reason = (getattr(exc, "reason", "") or str(exc)).strip()
        logger.warning(
            msg + " — provider rejected the request: %s", *args, reason,
        )
        return True
    logger.exception(msg, *args)
    return False


class VisionUnavailableError(LLMError):
    """No vision-capable model is available for an image call.

    Raised by ``complete_vision`` when the active model is text-only AND no
    vision-capable model could be resolved (local: none installed; cloud: the
    active profile declares vision unavailable and no vision default exists).

    Distinct from a generic ``LLMError`` so callers (e.g. finance receipt
    ingest) can give a SPECIFIC, correct "install a vision model" message
    instead of sending the image to a blind model that fabricates a refusal.
    The architectural commitment "explain why + what to do" depends on this.
    """


@dataclass
class Message:
    """A chat message."""

    role: str  # "user" | "assistant" | "tool"
    content: str | list  # str for text, list for tool_use/tool_result blocks
    tool_call_id: str | None = None  # for role="tool" responses


@dataclass
class ImageContent:
    """An image for multimodal messages."""

    base64_data: str
    media_type: str = "image/png"  # image/png, image/jpeg, image/webp, image/gif


@dataclass
class ToolCall:
    """A tool call requested by the LLM.

    When the model's argument string could not be parsed — in practice, cut
    off at the output ceiling — ``input`` is NOT ``{}``. It carries exactly
    one reserved key, :data:`ARGUMENTS_ERROR_KEY`, so every execution path
    refuses the call with the true reason (:func:`arguments_error_result`)
    instead of running the tool on nothing. ``input`` is the one field every
    tool loop forwards, which is why the marker rides there.
    """

    id: str
    name: str
    input: dict


ARGUMENTS_ERROR_KEY = "_arguments_error"


def unparseable_arguments(raw: str, detail: str = "") -> dict:
    """The ``ToolCall.input`` for an argument string that did not parse."""
    return {ARGUMENTS_ERROR_KEY: {"received_chars": len(raw or ""), "detail": str(detail)[:200]}}


def arguments_error_result(tool_name: str, tool_input: object) -> dict | None:
    """The refusal for a tool call whose arguments never arrived whole, or
    ``None`` for a normal call. Checked FIRST by every tool-execution path.

    Until 2026-09-18 a cut-off argument string degraded to ``{}``. The tool
    then answered from its own validation — ``create_document`` said "title is
    required." about a call whose title was the first thing the model wrote —
    and the agent relayed that false reason to the user and retried the same
    doomed call (Rule 26: a reason is recorded, never re-derived). The result
    says what happened, that nothing was performed, and what can be done.
    """
    if not isinstance(tool_input, dict) or ARGUMENTS_ERROR_KEY not in tool_input:
        return None
    info = tool_input.get(ARGUMENTS_ERROR_KEY) or {}
    received = int(info.get("received_chars", 0) or 0) if isinstance(info, dict) else 0
    cause = (
        f"Your call to {tool_name} was cut off before its arguments were complete "
        f"({received:,} characters arrived and they are not valid JSON). The output "
        f"limit was reached mid-call. The tool did NOT run and nothing was created."
    )
    return {
        "ok": False,
        "error": "tool_arguments_truncated",
        "was_performed": False,
        "cause": cause,
        "options": [
            "Call the tool again with a smaller payload — fewer or shorter parts per call.",
            "Give the user the content directly in your reply instead of through this tool.",
        ],
        "message": (
            cause + " Do NOT repeat the same call unchanged, and do NOT tell the user a "
            "required field was missing — that is not what happened. Either send a smaller "
            "call, or deliver the content in your reply."
        ),
    }


@dataclass
class LLMResponse:
    """Complete response from an LLM provider."""

    content: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0   # tokens served from prompt cache (discounted)
    cache_write_tokens: int = 0  # tokens written into prompt cache (Anthropic: 25% premium)
    provider_cost: float | None = None  # exact cost from provider (LiteLLM), None = use YAML estimate
    stop_reason: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw_content: Any = None  # provider-specific content blocks
    # Why a tool loop stopped this response early, in a sentence (set by the
    # loop, never by a provider; "" when it finished normally). Kept apart from
    # ``content`` so the reason survives when the model also wrote text.
    stop_detail: str = ""
    # Identifier-only MCA1 attribution attached by RoutingProvider. ``Any``
    # avoids a base→attribution import cycle; CostTracker normalizes it.
    attribution: Any = None


@dataclass
class StreamChunk:
    """An incremental streaming chunk from an LLM provider.

    The base contract is "append ``delta`` to the visible message buffer."
    Two optional control fields exist for advanced flows:

    * ``tool_name`` + ``tool_status`` — UI status indicator for tool calls.
    * ``replace_after`` — non-None integer means "before processing this
      chunk, retract the last N chars from the visible buffer." Used by
      the P4.5 speculative streaming engine to undo draft text the real
      model later contradicted. ``delta`` may be empty (pure retract)
      or carry the canonical replacement text. Clients that don't know
      about ``replace_after`` MAY safely ignore it — the engine emits
      `add` events for all canonical text either way, so the buffer
      ends up correct on `done`; only the mid-stream draft preview is
      lost (which is the same fallback as kill-switch-off behavior).
    * ``correlation_id`` — P4.7 (2026-05-19) the chat turn's correlation
      id, emitted on the FIRST chunk of each turn so the UI can match
      this assistant message to activity events fired by tools running
      inside the same correlation scope. Empty string when no scope is
      active. Subsequent chunks of the same turn leave this empty —
      only the first chunk carries it. Clients that don't read this
      field see byte-identical pre-P4.7 behavior.
    """

    delta: str
    done: bool = False
    response: LLMResponse | None = None
    tool_name: str | None = None
    tool_status: str | None = None  # "running", "done", "error"
    replace_after: int | None = None  # retract trailing N chars (P4.5)
    correlation_id: str = ""  # P4.7: chat turn's correlation id (first chunk only)
    # 2026-08-04 confirmation gate: when a tool call was gated pending user
    # confirmation, an event-shaped chunk (empty delta) carries the payload
    # for the chat UI's inline Approve/Decline bar — {contract_action,
    # tool_name, summary, reason}. Clients that don't read the field see
    # byte-identical behavior (same contract as correlation_id above).
    confirmation_request: dict | None = None
    # 2026-09-02 (bots A2) connect card: a tool refused because its
    # integration is not connected — {integration, tool_name,
    # settings_anchor, cause, remedies}. Same empty-delta event contract.
    connect_request: dict | None = None
    # 2026-09-02 (bots A3) routine draft card — the draft_automation result
    # the user decides on (Try it / Edit / Save / Discard).
    routine_draft: dict | None = None
    # 2026-09-03 (bots B1) command output for the dock — the run_command
    # result (argv, cwd, exit code, capped stdout/stderr).
    command_result: dict | None = None
    # 2026-09-03 (bots B2) the browser screen a read just used — {id, url,
    # title, agent_key}; the dock opens/focuses that screen's panel.
    browser_screen: dict | None = None
    # 2026-09-10 a created deck, for the dock's canvas — {id, title, slides,
    # path, html}. The HTML rides HERE and never in the tool result: it is a
    # whole styled document, and the result is what goes to the model.
    deck_preview: dict | None = None


class LLMProvider(ABC):
    """Abstract base for LLM providers (Anthropic, OpenAI, Ollama)."""

    @abstractmethod
    async def complete(
        self,
        messages: list[Message],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        response_schema: dict | None = None,
        fallback_models: list[str] | None = None,
    ) -> LLMResponse:
        """Generate a complete response. model overrides the default.

        ``fallback_models`` (free-model fallback chain): an ordered list of
        models to try left->right if the primary call fails. Honored by the
        ``RoutingProvider`` facade; leaf providers accept and ignore it (they
        have their own single ``fallback_model``). Default None = no chain.

        ``response_schema`` (P2, 2026-06-10): optional JSON schema for
        Anthropic GA structured outputs. When the target model supports
        it, the response is API-enforced to conform; otherwise it is
        silently skipped and the caller's defensive parser remains the
        enforcement layer. Callers passing it to duck-typed stub
        providers should use the established TypeError-fallback
        convention (retry the call without the kwarg).
        """

    @abstractmethod
    def stream(
        self,
        messages: list[Message],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> AsyncIterator[StreamChunk]:
        """Stream response chunks. model overrides the default.

        ``fallback_models`` is accepted for call-site uniformity but ignored
        on the streaming path — yielded chunks can't be retracted, so a
        mid-stream model swap would corrupt the turn. See RoutingProvider.stream.
        """

    async def complete_vision(
        self,
        prompt: str,
        images: list[ImageContent],
        system: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.3,
        model: str | None = None,
    ) -> LLMResponse:
        """Analyze images with text prompt. Default: builds multimodal message.

        ``model`` (optional) overrides the model for this call only — used to
        route a receipt to a stronger vision model than the active default.
        """
        # Build multimodal content array
        content: list[dict] = [{"type": "text", "text": prompt}]
        for img in images:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:{img.media_type};base64,{img.base64_data}"},
            })
        messages = [Message(role="user", content=content)]
        return await self.complete(messages=messages, system=system, max_tokens=max_tokens, temperature=temperature, model=model)

    async def complete_with_tools(
        self,
        messages: list[Message],
        tools: list[dict],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> LLMResponse:
        """Generate a response with tool use support.

        Returns LLMResponse with tool_calls populated if the LLM
        wants to use tools. The caller should execute the tools and
        call again with results.

        ``fallback_models``: ordered models tried left->right on failure,
        honored by the RoutingProvider facade (leaf providers ignore it).

        Default: falls back to complete() without tools.
        Providers override this with native tool support.
        """
        return await self.complete(messages, system, max_tokens, temperature, model=model)

    async def stream_with_tools(
        self,
        messages: list[Message],
        tools: list[dict],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> AsyncIterator[StreamChunk]:
        """``complete_with_tools``, but the text arrives as it is generated.

        Why this exists (2026-08-05): the agent's tool loop called
        ``complete_with_tools`` for every round, which returns only when the
        WHOLE response is ready — so the final answer of a tool-using turn was
        already complete before the first character could be shown, and the
        loop then "streamed" it in 12-character slices instantly. Measured on
        a live 31.4s turn: first visible character at 31.3s. The silence is
        not the tools, it is the generation nobody could see.

        Contract: yields text deltas as they arrive, then exactly one terminal
        chunk with ``done=True`` whose ``response`` carries the assembled
        ``tool_calls`` (empty when the model answered in prose). A caller
        cannot know which kind of round it is until that terminal chunk —
        tool calls may follow text within the same round.

        Default: no real streaming, but the SHAPE is honoured — one text chunk
        then the terminal chunk — so a provider without native support (the
        no-API-key stub, any future backend) works unchanged through the same
        call site. Overriding it is a latency win, never a correctness fix.
        """
        response = await self.complete_with_tools(
            messages, tools, system=system, max_tokens=max_tokens,
            temperature=temperature, model=model, fallback_models=fallback_models,
        )
        if response.content:
            yield StreamChunk(delta=response.content)
        yield StreamChunk(delta="", done=True, response=response)
