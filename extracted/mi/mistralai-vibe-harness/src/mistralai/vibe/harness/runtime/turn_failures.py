"""Every code a Turn can fail with, in one table: what failed, and how it counts against the
Turn SLA.

A failed Turn is published with the code it failed with; a code not listed here is logged
(`report_unlisted_turn_failure`), since a client cannot word it. Clients word a failure by its
kind, and the model failures each have words of their own. The classification test scans the
Harness source and fails until a new code it finds is listed here, or as a code that never ends a
Turn (`observability.TOOL_CALL_ONLY_CODES`, `observability.CALL_REFUSAL_CODES`).
"""

import enum
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from .logging import get_logger

logger = get_logger(__name__)

type HarnessApiOutcome = Literal["success", "failure", "client_error", "cancelled"]
type HarnessApiCause = Literal[
    "none",
    "model_unavailable",
    "model_rejected",
    "context_overflow",
    "hook_contract",
    "tool",
    "sandbox",
    "timeout",
    "overload",
    "runtime_error",
    "client",
    "other",
]
"""Why a call did not succeed. ``none`` is the cause of every ``success`` and
``cancelled`` outcome, so the metric label is never empty.

- ``model_unavailable``: the model API failed, was unavailable or gave a reply the Harness
  cannot use, and retrying did not help. A reply Core refused is the Harness's own failure
  (``runtime_error``, see `TURN_FAILURE_REASONS`).
- ``model_rejected``: the model API refused the request itself, or the credentials.
- ``context_overflow``: the conversation no longer fits the model, or compacting it failed.
- ``hook_contract``: the agent's Hooks or capabilities are wired against their contract.
- ``runtime_error``: the Harness itself failed, such as an exception it does not translate.
"""


class TurnFailureKind(enum.StrEnum):
    """What failed a Turn: the part of the system a client names when it words the failure."""

    MODEL = "model"
    CONTEXT = "context"
    HOOK = "hook"
    TOOL = "tool"
    SUBAGENT = "subagent"
    SANDBOX = "sandbox"
    SESSION = "session"


@dataclass(frozen=True, slots=True)
class TurnFailure:
    """What a Turn failure code means: what failed, and how it counts against the Turn SLA."""

    kind: TurnFailureKind
    outcome: HarnessApiOutcome
    cause: HarnessApiCause


INTERNAL_ERROR_CODE = "internal_error"
"""The code of a Turn that `SessionRuntime.serve` failed because an error escaped its driver."""

# When adding a code or changing its kind, update the clients' `TURN_FAILURE_KINDS`; until then
# clients word the failure by its old kind, or a new code as a turn that failed for an unknown
# reason. One code is left out of `TURN_FAILURE_KINDS` on purpose: `internal_error`, which
# clients word as a turn that failed for an unknown reason, as they word the Vibe local runtime's
# own `internal_error` (its `TurnErrorCode`).
TURN_FAILURES: Mapping[str, TurnFailure] = {
    # The model provider failed (`model_unavailable`) or refused the request
    # (`model_rejected`). `completion_provider`, `completion_image_rejected`,
    # `model_stream_incomplete` and `model_stream_timeout` reach Core only: publication maps them
    # to the other model codes (`publish_completion_failure`), so a published Turn never carries
    # them.
    "completion_unavailable": TurnFailure(TurnFailureKind.MODEL, "failure", "model_unavailable"),
    "completion_repeated_provider_error": TurnFailure(
        TurnFailureKind.MODEL, "failure", "model_unavailable"
    ),
    "completion_failed": TurnFailure(TurnFailureKind.MODEL, "failure", "model_unavailable"),
    "completion_failed_permanently": TurnFailure(
        TurnFailureKind.MODEL, "failure", "model_unavailable"
    ),
    "completion_rejected": TurnFailure(TurnFailureKind.MODEL, "failure", "model_rejected"),
    "completion_unauthorized": TurnFailure(TurnFailureKind.MODEL, "failure", "model_rejected"),
    "completion_timed_out": TurnFailure(TurnFailureKind.MODEL, "failure", "timeout"),
    "completion_billing_denied": TurnFailure(TurnFailureKind.MODEL, "client_error", "client"),
    "completion_rate_limited": TurnFailure(TurnFailureKind.MODEL, "client_error", "client"),
    "completion_output_type_unsupported": TurnFailure(
        TurnFailureKind.MODEL, "client_error", "client"
    ),
    "model_credential_unavailable": TurnFailure(
        TurnFailureKind.MODEL, "failure", "model_unavailable"
    ),
    "completion_provider": TurnFailure(TurnFailureKind.MODEL, "failure", "model_unavailable"),
    "completion_image_rejected": TurnFailure(TurnFailureKind.MODEL, "failure", "model_rejected"),
    "model_stream_incomplete": TurnFailure(TurnFailureKind.MODEL, "failure", "model_unavailable"),
    "model_stream_timeout": TurnFailure(TurnFailureKind.MODEL, "failure", "timeout"),
    # The conversation no longer fits the model, or compacting it failed. `context_overflow` is
    # published as `completion_context_too_large`.
    "completion_context_too_large": TurnFailure(
        TurnFailureKind.CONTEXT, "failure", "context_overflow"
    ),
    "context_overflow": TurnFailure(TurnFailureKind.CONTEXT, "failure", "context_overflow"),
    "compaction_request_too_large": TurnFailure(
        TurnFailureKind.CONTEXT, "failure", "context_overflow"
    ),
    "compaction_replacement_too_large": TurnFailure(
        TurnFailureKind.CONTEXT, "failure", "context_overflow"
    ),
    "invalid_compaction_summary": TurnFailure(
        TurnFailureKind.CONTEXT, "failure", "context_overflow"
    ),
    # One of the agent's lifecycle Hooks failed, or the client that answers it did. A capability
    # that raises ends a Turn only as a lifecycle Hook: a tool's failure is its result, and a tool
    # that ends its Turn does so with `tool_raised`.
    "capability_execution_failed": TurnFailure(TurnFailureKind.HOOK, "failure", "tool"),
    "hook_execution_failed": TurnFailure(TurnFailureKind.HOOK, "failure", "tool"),
    "capability_unavailable": TurnFailure(TurnFailureKind.HOOK, "failure", "tool"),
    "capability_refresh_failed": TurnFailure(TurnFailureKind.HOOK, "failure", "tool"),
    "capability_contract_error": TurnFailure(TurnFailureKind.HOOK, "failure", "hook_contract"),
    "unsupported_hook_invocation": TurnFailure(TurnFailureKind.HOOK, "failure", "hook_contract"),
    "hook_pipeline_invalid": TurnFailure(TurnFailureKind.HOOK, "failure", "hook_contract"),
    "invalid_callback_result": TurnFailure(TurnFailureKind.HOOK, "client_error", "client"),
    "unsupported_callback_result": TurnFailure(TurnFailureKind.HOOK, "client_error", "client"),
    "callback_failed": TurnFailure(TurnFailureKind.HOOK, "client_error", "client"),
    # A tool or capability the Turn depends on failed in a way the model cannot work around.
    "mcp_tool_execution_failed": TurnFailure(TurnFailureKind.TOOL, "failure", "tool"),
    "tool_execution_unavailable": TurnFailure(TurnFailureKind.TOOL, "failure", "tool"),
    "mcp_list_unavailable": TurnFailure(TurnFailureKind.TOOL, "failure", "tool"),
    "connector_catalog_unavailable": TurnFailure(TurnFailureKind.TOOL, "failure", "tool"),
    "skill_read_failed": TurnFailure(TurnFailureKind.TOOL, "failure", "tool"),
    "filesystem_write_unavailable": TurnFailure(TurnFailureKind.TOOL, "failure", "tool"),
    "process_output_unavailable": TurnFailure(TurnFailureKind.TOOL, "failure", "tool"),
    "capability_callback_timeout": TurnFailure(TurnFailureKind.TOOL, "failure", "timeout"),
    "process_limit_reached": TurnFailure(TurnFailureKind.TOOL, "failure", "overload"),
    "tool_execution_interrupted": TurnFailure(TurnFailureKind.TOOL, "failure", "runtime_error"),
    "capability_callback_closed": TurnFailure(TurnFailureKind.TOOL, "cancelled", "none"),
    # A host's tool ended the Turn: it raised, or its output did not match its schema.
    "tool_raised": TurnFailure(TurnFailureKind.TOOL, "failure", "tool"),
    "tool_output_schema_mismatch": TurnFailure(TurnFailureKind.TOOL, "failure", "tool"),
    # A subagent the Turn waited on could not run or answer.
    "subagent_unavailable": TurnFailure(TurnFailureKind.SUBAGENT, "failure", "tool"),
    "subagent_turn_ended": TurnFailure(TurnFailureKind.SUBAGENT, "failure", "tool"),
    "subagent_interrupt_timed_out": TurnFailure(TurnFailureKind.SUBAGENT, "failure", "timeout"),
    "subagent_queue_full": TurnFailure(TurnFailureKind.SUBAGENT, "failure", "overload"),
    "subagent_concurrency_limit": TurnFailure(TurnFailureKind.SUBAGENT, "failure", "overload"),
    # The Session's sandbox was lost or could not be prepared.
    "sandbox_lost": TurnFailure(TurnFailureKind.SANDBOX, "failure", "sandbox"),
    # A sandbox the caller provides refused a request and ended the Turn; the Session stays open.
    "sandbox_aborted": TurnFailure(TurnFailureKind.SANDBOX, "client_error", "client"),
    "sandbox_provisioning_failed": TurnFailure(TurnFailureKind.SANDBOX, "failure", "sandbox"),
    "sandbox_helper_failed": TurnFailure(TurnFailureKind.SANDBOX, "failure", "sandbox"),
    # The Session ended or could not provide what the Turn needs. A host refuses a Turn's message
    # with `message_too_large` or `message_rejected`.
    "session_input_unresolved": TurnFailure(TurnFailureKind.SESSION, "failure", "runtime_error"),
    "message_too_large": TurnFailure(TurnFailureKind.SESSION, "client_error", "client"),
    "message_rejected": TurnFailure(TurnFailureKind.SESSION, "client_error", "client"),
    "session_failed": TurnFailure(TurnFailureKind.SESSION, "failure", "runtime_error"),
    # The Host's completion budget cannot price the call's route under a price limit
    # (`completion.budget.CompletionBudgetStop`, `ends_turn="fail"`): the Host's configuration.
    "pricing_unavailable": TurnFailure(TurnFailureKind.SESSION, "client_error", "client"),
    # The Turn's driver raised an unexpected error: the Runtime failed the Turn alone, and the
    # Session goes on. Clients never see this kind (see above), but the controller's turn-ended
    # metric labels it `session`.
    INTERNAL_ERROR_CODE: TurnFailure(TurnFailureKind.SESSION, "failure", "runtime_error"),
}


UNUSABLE_REPLY_REASON = "unusable_reply"
"""The `details.reason` of a `completion_failed_permanently` Turn whose model reply Core refused."""

# A Turn failure whose code and `details.reason` are listed here counts against the Turn SLA
# with this outcome and cause, not its code's: the code, and so its kind in `TURN_FAILURES`,
# stays the one clients word, and the cause names what really failed.
TURN_FAILURE_REASONS: Mapping[tuple[str, str], tuple[HarnessApiOutcome, HarnessApiCause]] = {
    # The model answered, and the Runtime handed Core a reply it should have made valid (a
    # finish that disagrees with its tool calls, a tool call with no name): the Harness failed.
    ("completion_failed_permanently", UNUSABLE_REPLY_REASON): ("failure", "runtime_error"),
}


def report_unlisted_turn_failure(code: str) -> None:
    """Log a failed Turn's code that this table does not list, so the failure gets listed.

    The code is published as is: it is part of the Session API, which callers match on.
    """

    if code not in TURN_FAILURES:
        logger.warning("turn_failure_unlisted", code=code)


__all__ = [
    "INTERNAL_ERROR_CODE",
    "UNUSABLE_REPLY_REASON",
    "TURN_FAILURES",
    "TURN_FAILURE_REASONS",
    "HarnessApiCause",
    "HarnessApiOutcome",
    "TurnFailure",
    "TurnFailureKind",
    "report_unlisted_turn_failure",
]
