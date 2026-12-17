"""OpenTelemetry metric for program rounds that Core cut at their round deadline."""

from collections import Counter
from collections.abc import Mapping
from functools import cache
from typing import TYPE_CHECKING

# Imported at module level so the module is also safe in a sandboxed workflow;
# production Harness workflows run unsandboxed (enforce_determinism=False).
try:
    from opentelemetry import metrics as _otel_metrics
except ImportError:  # OpenTelemetry is optional.
    _otel_metrics = None

from ...core import protocol as core_protocol
from ..logging import replaying
from .programs import MAX_ROUND_DEADLINE_MS, WORKFLOW_ROUND_DEADLINE_MS

if TYPE_CHECKING:
    from opentelemetry.metrics import Counter as OtelCounter

_METER_NAME = "mistralai.vibe.harness"

PROGRAM_ROUNDS_CUT_METRIC = "agents_platform.agent_runtime.program_round.cut.total"

# The protocol error codes Core gives the `run_typescript` result of a round it cut, which the
# metric's `code` attribute carries. A program's own error never carries them, whatever it is
# named. The calls a cut program had not started get the stop error's code,
# `ExecutionTimeoutError`, so they do not count.
_CUT_CODES = frozenset({"program_round_deadline_exceeded", "program_round_no_time_left"})


@cache
def _counter() -> "OtelCounter | None":
    if _otel_metrics is None:
        return None
    return _otel_metrics.get_meter(_METER_NAME).create_counter(
        PROGRAM_ROUNDS_CUT_METRIC,
        unit="{round}",
        description=(
            "run_typescript program rounds that Core cut at their round deadline "
            f"(settings.tools.programmatic.max_round_ms: {WORKFLOW_ROUND_DEADLINE_MS} ms on the "
            f"Workflows host, {MAX_ROUND_DEADLINE_MS} ms when unset). "
            "code=program_round_deadline_exceeded: the program ran until the deadline passed; "
            "code=program_round_no_time_left: earlier work of the same Host step used the "
            "deadline before the program ran."
        ),
    )


def program_rounds_cut(result: core_protocol.ApplyResult) -> Counter[str]:
    """The rounds an accepted ``core.apply`` cut at their deadline, by protocol error code."""
    if not isinstance(result, core_protocol.AcceptedApplyResult):
        return Counter()
    return Counter(
        observation.result.error.code
        for observation in result.transition.observations
        if isinstance(observation, core_protocol.ToolExecutionFinishedObservation)
        and isinstance(observation.result, core_protocol.ToolFailureResult)
        and observation.result.error.code in _CUT_CODES
    )


def record_program_rounds_cut(cuts: Mapping[str, int]) -> None:
    """Count the rounds cut by a commit that saved; not on replay.

    At least once: on Workflows, a save only hands the state to the workflow, so a workflow task
    that is retried after it counts its rounds again.
    """
    if not cuts or replaying() or (counter := _counter()) is None:
        return
    for code, count in cuts.items():
        counter.add(count, {"code": code})


__all__ = [
    "PROGRAM_ROUNDS_CUT_METRIC",
    "program_rounds_cut",
    "record_program_rounds_cut",
]
