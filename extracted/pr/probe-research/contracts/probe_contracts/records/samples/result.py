"""SampleResult: what happened in one attempt (passed, failed or error), derived by the server (`derive_result`, the
one pass/fail rule), and why it broke; and why a failed one failed, as one line (`derive_failure_reason`): the run's own reason, else one derived from the
facts a sample carries; and what broke it, as one code (`derive_break_code`). Those rules' SQL twin is `app/runs/samples/store/failure_reason/`; a parity test holds them
equal."""

from __future__ import annotations

import math
import re
from typing import Protocol

from ...compat import StrEnum
from .outcome import FAULT_DROPS

#: `Plan.reward_max`'s wire value when no producer sent one, kept for clients older than `Plan.pass_mark` (D16). Never
#: a pass mark: no stated mark means no pass/fail.
DEFAULT_REWARD_MAX = 1.0


class SampleResult(StrEnum):
    """Pytest's words for one rollout. Never `status`: the SQL tool joins samples to runs (DESIGN.md). A rollout with
    a reward but no verdict and no stated pass mark has none (`result` None): scored, not judged."""

    PASSED = "passed"  # the grader's verdict, else a graded reward at or above the stated pass mark
    FAILED = "failed"  # the grader said no, else a graded reward below the mark (a wrong answer, or graded after a timeout)
    ERROR = "error"  # no verdict and no valid reward because something broke


class SampleErrorReason(StrEnum):
    """Why an attempt broke. Each adapter maps its framework's exceptions onto these once."""

    ENGINE_ABORT = "engine_abort"  # inference engine abort or preemption
    SANDBOX = "sandbox"  # sandbox start or exec failure
    VERIFIER = "verifier"  # verifier crash, or Harbor `reward_valid = false`
    REWARD_FUNCTION = "reward_fn"  # a reward function raised
    TIMEOUT = "timeout"
    OOM = "oom"
    NETWORK = "network"
    TOOL_BACKEND = "tool_backend"  # a lost tool backend
    CANCELED = "canceled"  # someone asked (a live sample's cancel command): the attempt ended `canceled`
    PROBE_PROXY = "probe_proxy"  # the Probe rollout proxy its model calls went through stopped under it
    #: A sibling was aborted (a cancel), so the framework drops the whole group (Miles' filter): this one ended dropped.
    GROUP_HAS_ABORTED = "group_has_aborted"
    UNKNOWN = "unknown"


class BreakCode(StrEnum):
    """Why an episode broke (D11): a closed list, how a length limit was hit, a drop, then every `SampleErrorReason`."""

    CONTEXT = "context"
    OUTPUT_LIMIT = "output_limit"
    LENGTH = "length"
    DROPPED = "dropped"
    ENGINE_ABORT = "engine_abort"
    SANDBOX = "sandbox"
    VERIFIER = "verifier"
    REWARD_FUNCTION = "reward_fn"
    TIMEOUT = "timeout"
    OOM = "oom"
    NETWORK = "network"
    TOOL_BACKEND = "tool_backend"
    CANCELED = "canceled"
    PROBE_PROXY = "probe_proxy"
    GROUP_HAS_ABORTED = "group_has_aborted"
    UNKNOWN = "unknown"


def to_verdict(value: object) -> bool | None:
    """A grader's check as a bool: a bool, or a numpy bool (numpy is never imported here); anything else None, never
    coerced (`1.0` or "true" is a score or a label, not a check)."""
    if isinstance(value, bool):
        return value
    kind = type(value)
    return bool(value) if kind.__module__ == "numpy" and kind.__name__ in ("bool", "bool_") else None


def derive_result(reward: float | None, *, pass_mark: float | None, passed: bool | None = None, is_graded: bool = True,
                  has_error: bool = False) -> SampleResult | None:
    """The one pass/fail rule; its SQL twin is `app/runs/samples/store/result/` (a parity test holds them equal).
    The grader's verdict (`passed`) wins; else a valid graded reward is judged against the stated `pass_mark` (the
    task's, else the run's) whatever broke around it, and with no mark it is scored, not judged: None, never a guess.
    `is_graded`: False for a reward an ungraded evidence summary recorded.

    None = no pass/fail: no verdict and no mark, or nothing graded it and nothing broke (SFT, still in flight).
    """
    if passed is not None:
        return SampleResult.PASSED if passed else SampleResult.FAILED
    if reward is not None and math.isfinite(reward) and is_graded:
        return None if pass_mark is None else SampleResult.PASSED if reward >= pass_mark else SampleResult.FAILED
    if has_error or (reward is not None and not math.isfinite(reward)):
        return SampleResult.ERROR
    return None

#: A run's own reason is one short line: a longer one is cut, never refused (a 422 would dead-letter its batch).
MAX_FAILURE_REASON_CHARS = 200
#: An error type as a settled row keeps it.
MAX_ERROR_TYPE_CHARS = 128


class FailureKind(StrEnum):
    """Where a reason came from. `other` is the Failures tab's bucket past the run's top 8 reasons."""

    SENT = "sent"  # the run's own `failure_reason`
    CONTEXT = "context"
    OUTPUT_LIMIT = "output_limit"
    LENGTH = "length"
    DROPPED = "dropped"
    BROKE = "broke"
    NONE = "none"
    OTHER = "other"


#: `finish_reason = length` split by the error type (its last dotted name) at the start of `error_message`. Harbor
#: files both under `engine_abort` (`connectors/harbor/samples/verdicts.py`), so this branch comes first.
LENGTH_ERROR_PREFIXES: tuple[tuple[str, FailureKind], ...] = (
    ("ContextWindowExceeded", FailureKind.CONTEXT),
    ("ContextLengthExceeded", FailureKind.CONTEXT),
    ("MaxSeqLenExceeded", FailureKind.CONTEXT),  # harbor.llms.base: "Sequence length exceeded: N > M"
    ("OutputTokenExceeded", FailureKind.OUTPUT_LIMIT),
    ("OutputLengthExceeded", FailureKind.OUTPUT_LIMIT),
)
LENGTH_PHRASES = {
    FailureKind.CONTEXT: "Ran out of context",
    FailureKind.OUTPUT_LIMIT: "Hit the output token limit",
    FailureKind.LENGTH: "Hit a length limit",
}
DROPPED_PREFIX = "Dropped: "
BROKE_PHRASES = {
    SampleErrorReason.SANDBOX: "Sandbox failed",
    SampleErrorReason.TIMEOUT: "Timed out",
    SampleErrorReason.OOM: "Ran out of memory",
    SampleErrorReason.VERIFIER: "Checker failed",
    SampleErrorReason.NETWORK: "Model API failed",
    SampleErrorReason.ENGINE_ABORT: "Inference engine aborted",
    SampleErrorReason.REWARD_FUNCTION: "Reward function failed",
    SampleErrorReason.TOOL_BACKEND: "Tool backend lost",
    SampleErrorReason.CANCELED: "Canceled",
    SampleErrorReason.PROBE_PROXY: "Probe proxy stopped",
    SampleErrorReason.GROUP_HAS_ABORTED: "Group dropped after a cancel",
    SampleErrorReason.UNKNOWN: "Broke (unknown cause)",
}
NO_REASON = "No reason recorded"
BREAK_WORDS: dict[BreakCode, str] = {
    **{BreakCode(kind.value): words for kind, words in LENGTH_PHRASES.items()}, BreakCode.DROPPED: "Dropped",
    **{BreakCode(reason.value): words for reason, words in BROKE_PHRASES.items()}}  # fmt: skip
#: The Failures tab's bucket past the top 8.
OTHER_REASONS = "Other"
FAILED_RESULTS = (SampleResult.FAILED, SampleResult.ERROR)
#: The leading identifier of an error message (`litellm.ContextWindowExceededError: ...`).
ERROR_TYPE_PATTERN = r"^\s*([A-Za-z_][A-Za-z0-9_.]*)"
_ERROR_TYPE = re.compile(ERROR_TYPE_PATTERN)
_ERROR_REASONS = frozenset(reason.value for reason in SampleErrorReason)
_LENGTH_CODES = frozenset(BreakCode(kind.value) for kind in LENGTH_PHRASES)


def cut_failure_reason(value: object) -> object:
    """A sent reason trimmed and cut to `MAX_FAILURE_REASON_CHARS` (blank stays '', which every read takes as none).
    Non-text passes through (the field's type refuses it)."""
    return value.strip()[:MAX_FAILURE_REASON_CHARS].strip() if isinstance(value, str) else value


def get_error_type(message: str | None) -> str:
    """The error type an error message starts with, its last dotted name ('' when none)."""
    found = _ERROR_TYPE.match(message or "")
    return found.group(1).rsplit(".", 1)[-1][:MAX_ERROR_TYPE_CHARS] if found else ""


def derive_break_code(*, failure_reason: str | None, finish_reason: str | None, error_type: str | None,
                      drop_reason: str | None, error_reason: str | None) -> BreakCode | None:  # fmt: skip
    """What broke a rollout, first match wins, whatever its result (a pass mark can change it later); None when the run
    gave its own reason (an ordinary wrong answer) or nothing broke. A drop counts only when it is a fault (`FAULT_DROPS`):
    a graded try left out of training ran normally."""
    if failure_reason:
        return None
    if finish_reason == "length":
        kind = next((kind for prefix, kind in LENGTH_ERROR_PREFIXES if (error_type or "").startswith(prefix)),
                    FailureKind.LENGTH)  # fmt: skip
        return BreakCode(kind.value)
    if drop_reason in FAULT_DROPS:
        return BreakCode.DROPPED
    if error_reason:
        return BreakCode(error_reason) if error_reason in _ERROR_REASONS else BreakCode.UNKNOWN
    return None


def derive_failure_reason(*, result: str | None, failure_reason: str | None, finish_reason: str | None,
                          error_type: str | None, drop_reason: str | None,
                          error_reason: str | None) -> tuple[str, FailureKind] | None:  # fmt: skip
    """The reason a failed or broken rollout failed, first match wins; None for any other result."""
    if result not in FAILED_RESULTS:
        return None
    if failure_reason:
        return failure_reason, FailureKind.SENT
    code = derive_break_code(failure_reason=None, finish_reason=finish_reason, error_type=error_type,
                             drop_reason=drop_reason, error_reason=error_reason)  # fmt: skip
    if code in _LENGTH_CODES:
        return BREAK_WORDS[code], FailureKind(code.value)
    if drop_reason:  # a drop for no fault is still why it reads failed
        return f"{DROPPED_PREFIX}{drop_reason}", FailureKind.DROPPED
    return (NO_REASON, FailureKind.NONE) if code is None else (BREAK_WORDS[code], FailureKind.BROKE)


class FailedSample(Protocol):
    """The fields of a whole sample the rule reads."""

    result: str | None
    failure_reason: str | None
    finish_reason: str | None
    error_message: str | None
    drop_reason: str | None
    error_reason: str | None


def derive_sample_failure_reason(sample: FailedSample) -> tuple[str, FailureKind] | None:
    """`derive_failure_reason` of a whole sample."""
    return derive_failure_reason(
        result=sample.result, failure_reason=sample.failure_reason, finish_reason=sample.finish_reason,
        error_type=get_error_type(sample.error_message), drop_reason=sample.drop_reason, error_reason=sample.error_reason,
    )  # fmt: skip
