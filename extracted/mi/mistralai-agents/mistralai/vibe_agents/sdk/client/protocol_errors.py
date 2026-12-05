"""``ProtocolError``: an error the host or the runtime reported, as the SDK hands it to your code."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import JsonValue

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.core import protocol as core_protocol

__all__ = ["ProtocolError", "protocol_error"]


@dataclass(frozen=True, slots=True, kw_only=True)
class ProtocolError:
    """An error from where the session runs, such as the one a turn failed with.

    The ``code`` of a failed turn's error says what failed, so you can match on it:

    - ``"completion_rejected"``: the model provider refused the request with an HTTP 4xx status other than 401,
      403, 408, 409 and 429, for example an unknown model, an invalid parameter or an image it cannot read: fix
      the request. After a final HTTP 400, later turns send a short note in place of that turn's message,
      unless the model had already answered or called a tool in the turn, or a context compaction during it
      had to shorten one of its messages.
    - ``"completion_unauthorized"``: the model provider refused the credentials (HTTP 401 or 403). Not retryable.
    - ``"completion_rate_limited"``: more requests than your rate limit allows (HTTP 429 with reason
      ``rate_limited``). Retryable.
    - ``"completion_unavailable"``: the model provider could not serve the request: no model capacity (HTTP 409,
      or any other 429), an outage or a server error. Retryable for a transient cause, such as HTTP 502, 503 or
      504.
    - ``"completion_timed_out"``: the provider answered HTTP 408, the model stopped producing output, or the
      call ran past its time limit. Retryable, except for a call past its time limit.
    - ``"completion_context_too_large"``: the request is larger than the model's context window. Not
      retryable, except when the provider refuses it again right after a context compaction, or refuses even
      the smallest compaction request (``details.reason`` is ``"after_compaction"`` or
      ``"minimal_summary_request"``).
    - ``"completion_billing_denied"``: billing refused the request, for example because the budget is spent.
      With a Mistral model, ``details.reason`` names the refusal, for example ``"billing_spend_limit_user"``, and
      ``details.message`` explains it for the user, for example when a spending limit resets. Not retryable.
    - ``"completion_output_type_unsupported"``: the model cannot answer in the turn's output type. Either the model
      takes no structured outputs, and no model call was made (``details.reason`` is
      ``"model_takes_no_structured_outputs"``), or the model provider refused the type's schema, for example
      Anthropic and a recursive model, and the message ends with the provider's reason (``details.reason`` is
      ``"provider_refused_schema"``). ``details.output_type`` names the type. Not retryable.
    - ``"completion_failed"``: the model call failed without an HTTP status, for example a lost connection,
      a stream that ended early, or a reply with no text and no tool call that was filtered or lost its tool call,
      even after retries (``details.reason`` is ``"empty_reply"``). Retryable. A reply with no text and no tool
      call that stops normally is not a failure: it completes the turn with no text.
    - ``"completion_failed_permanently"``: the model call failed without an HTTP status and a retry will not
      help, for example a reply that reports no token usage: an OpenAI-compatible server must support
      ``stream_options.include_usage``. Not retryable.
    - ``"session_failed"``: the session failed while the turn ran, for example because a deployed agent, or one
      ``agents serve`` runs, could not save it, or the execution of a self-hosted or Mistral-managed session timed out.
      The message gives the cause, or is ``"Session failed"`` when none is known. The session has ended: start a new
      one.
    - ``"internal_error"``: an unexpected exception (a bug) failed the turn. The message is always
      ``"Internal error"``: the exception's text is never sent, and the agent's logs keep only its type and stack
      trace. The session stays open: send the next message. Not retryable.
    - ``"capability_execution_failed"``: a hook other than ``pre_tool_call`` or ``post_tool_call`` raised an
      exception, or its saved state was too large. For an exception, the message names the hook and the
      exception's type and ends with its text, such as
      ``Hook 'agents-sdk:0:LoadPolicy:pre_agent_turn' raised KeyError: 'us'``, and ``details`` has ``hook`` and
      ``error_type``. Not retryable.
    - ``"tool_raised"``: a tool raised an exception other than ``agents.ToolError`` on an agent with
      ``tool_errors="raise"``. The message names the tool and the exception's type. Not retryable.
    - ``"tool_output_schema_mismatch"``: a tool's result did not match its ``output_schema=`` on an agent with
      ``tool_errors="raise"``. Not retryable.
    - ``"invalid_compaction_summary"``: a context compaction failed because the model gave no usable summary.
      ``details.reason`` names the cause: ``"empty_reply"`` (no text), ``"malformed_delimiters"`` (a partial
      ``<summary>`` delimiter pair or an empty block), ``"tool_calls"`` (the model called tools), or ``"cut_off"``
      (the summary reached the output token limit). Errors from an older harness have no ``details``.
      Other values may be added: treat an unknown or missing one as no reason. Not retryable.
    - ``"compaction_request_too_large"``: a context compaction could not start, because the context it must
      send does not fit under the compaction threshold. Not retryable.
    - ``"compaction_replacement_too_large"``: the summary and the context the turn needs do not fit under the
      compaction threshold. Not retryable.
    - ``"turn_failed"``: a served agent's error that has no code of its own.

    The ``code`` of a failed tool call's error, as a ``post_tool_call`` hook reads it in ``result.error``:

    - ``"tool_returned_error"``: a tool returned an error, raised ``agents.ToolError``, or raised another
      exception on an agent with ``tool_errors="hide"`` or ``"show"``. The message is the text the model reads:
      the ``ToolError``'s message, or for another exception, ``"The tool failed with an unexpected error."``
      with ``"hide"``, the default, and the exception's type and message with ``"show"``.
    - ``"tool_output_schema_mismatch"``: a tool's result did not match its ``output_schema=`` on an agent with
      ``tool_errors="hide"`` or ``"show"``.
    - ``"mcp_tool_execution_failed"``: an MCP or connector tool failed: it returned an error, timed out, or its
      server could not be reached or refused the credentials.
    - ``"command_failed"``: a ``file_system.bash`` command exited with a non-zero code.
    - ``"tool_timeout"``: a ``file_system.bash`` command ran past its timeout, a tool of a deployed agent
      ran past its time limit, or a tool called from code ran past the program's time budget (no
      ``details``). For a deployed agent's tool, ``details.outcome`` is ``"unknown"``: the call may have
      taken effect.
    - ``"tool_execution_interrupted"``: the call stopped before its result was recorded, for example because
      the process running the session stopped. It may have taken effect: ``details.outcome`` is ``"unknown"``.
    - ``"tool_execution_unavailable"``: a sandbox tool call that is safe to run again, such as a file read,
      could not run after its retries. Retryable.
    - ``"sandbox_lost"``: the sandbox was lost while the tool ran, or before the call reached it. A deployed
      agent's ``LocalDockerSandbox``, ``BashkitSandbox`` or ``DangerousLocalSandbox`` is lost before the call
      reaches it when the worker that holds it stops, or, when other workers serve the agent, is too busy to
      take the call within 2 minutes by default. A call that never reached the sandbox did not run:
      ``details`` has no ``outcome``. ``retryable`` says whether running the call again is safe.
    - ``"capability_execution_failed"``: a deployed agent's tool failed in a way the tool did not report
      itself. The message gives the cause.
    - ``"capability_unavailable"``: no handler for the tool was installed in the session when the call ran.
    - ``"capability_contract_error"``: a tool's handler or its MCP server answered with a result the runtime
      cannot read.
    - ``"invalid_callback_result"``: a client tool answered with content that is not valid.

    This list is not complete: any tool can fail with another code, and built-in tools and subagents have codes
    of their own, such as ``"missing_file"`` for a file that does not exist. Treat a code you do not match as a
    failed call. A call that never reached its tool, such as one a
    ``pre_tool_call`` hook skipped or an approval denied, does not reach ``post_tool_call``. With
    ``tool_errors="raise"``, neither does a tool that raises or fails its ``output_schema=``: the turn fails
    with ``"tool_raised"`` or ``"tool_output_schema_mismatch"``.
    """

    message: str
    """What went wrong."""
    code: str | None = None
    """The error's code, such as ``"completion_rate_limited"``, or ``None`` when it has none."""
    retryable: bool = False
    """``True`` when sending the same request again may succeed, for example after a model stream timeout."""
    details: dict[str, JsonValue] | None = None
    """The structured data that came with the error, such as
    ``{"reason": "invalid_request_error", "status_code": 422}`` from the model provider, or ``None`` when
    none came (data that is not a JSON object is left out)."""


def protocol_error(error: harness_session.ProtocolError | core_protocol.ProtocolError) -> ProtocolError:
    """Return the SDK record of an error the host or the runtime reported."""
    return ProtocolError(
        message=error.message,
        code=error.code,
        retryable=error.retryable,
        details=error.details if isinstance(error.details, dict) else None,
    )
