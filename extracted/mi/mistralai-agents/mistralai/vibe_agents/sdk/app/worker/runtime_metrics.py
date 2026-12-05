"""Session bootstrap and agent-turn metrics, tool-call and model-attempt metrics, Registry skill metrics, completion
band resolution metrics, sandbox metrics and Koyeb sandbox activity metrics, for the Agents SDK worker."""

import functools
import os
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass
from typing import Literal, get_args

from opentelemetry.metrics import Counter, Histogram, Meter, get_meter

from mistralai.vibe.harness.core import protocol
from mistralai.vibe.harness.runtime.capabilities import (
    CapabilitySourceSnapshot,
    FailedMcpSourceSnapshot,
    McpSourceSnapshot,
)
from mistralai.vibe.harness.runtime.completion.models import EMPTY_REPLY_REASON, CompletionFailureKind
from mistralai.vibe.harness.runtime.hosts.workflows import (
    CompletionHistoryMode,
    add_workflow_activity_sink,
    workflow_is_replaying,
)
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.observability import (
    ModelAttemptFinished,
    ModelOperationCompleted,
    ModelOperationFailed,
    ModelOperationFinished,
    ModelOperationOutcome,
    ObservabilityEvent,
    ToolOperationCancelled,
    ToolOperationCompleted,
    ToolOperationFailed,
    ToolOperationFinished,
    ToolOperationStarted,
)
from mistralai.vibe.harness.runtime.session.turns import (
    TurnCompleted,
    TurnContinuationRequested,
    TurnFailed,
    TurnInterrupted,
    TurnRunResult,
)
from mistralai.vibe_agents import __version__
from mistralai.vibe_agents.sdk.app import config
from mistralai.vibe_agents.sdk.app.worker.session_bootstrap import SessionBootstrap
from mistralai.vibe_agents.sdk.assembly.skill_metrics import (
    SkillCatalogOutcome,
    SkillCatalogReason,
    SkillLoadSource,
    SkillMaterializationOutcome,
    SkillMaterializationReason,
)
from mistralai.vibe_agents.sdk.sandbox.metrics import (
    UNSPECIFIED_KOYEB_EXEC_OPERATION,
    KoyebApiErrorKind,
    KoyebApiOperation,
    KoyebCreateOutcome,
    KoyebCreatePhase,
    KoyebDeleteOutcome,
    KoyebExecOutcome,
    KoyebExitCodeClass,
    KoyebPhaseOutcome,
    KoyebProbeKind,
    KoyebReadinessOutcome,
    KoyebSandboxPath,
    SandboxCreateOutcome,
    SandboxCreateReason,
    SandboxCreateSource,
    SandboxExecOutcome,
    SandboxKind,
    SandboxProvisioningOutcome,
    SandboxProvisioningStage,
    SandboxReplacementReason,
    set_koyeb_sandbox_metrics,
)
from mistralai.vibe_agents.session_workflow.outputs import WorkflowFailureCode

logger = get_logger(__name__)

UserOrgTierReadOutcome = Literal["band", "no_band", "failed"]
"""A root Session run's read of its user's band: ``band``, the Agents API answered one, which lifts the customer's
when higher; ``no_band``, it answered none; ``failed``, it could not be read. Without a band the customer's applies."""

CompletionOrgTierOutcome = Literal["resolved", "missing", "unknown", "error"]
"""``resolved``: a known band reached the gateway. ``missing``: Albe has no row or no tier. ``unknown``: a band
``OrgTier`` does not list. ``error``: Albe could not be read. ``missing`` and ``unknown`` schedule the completion as
free; ``error`` fails it."""

# Names, units, buckets and labels mirror Nuage's AgentRuntimeMetrics so dashboards read both engines alike.
_METER_NAME = "agent_runtime"
_SERVICE_NAME = "agent_runtime"
_NAMESPACE = "agents_platform.agent_runtime"
AGENT_ENGINE = "agents_sdk"

_MINUTE = 60.0
_HOUR = 60 * _MINUTE
_COMPLETION_LATENCY_SECONDS_BUCKETS = [0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0, 180.0, 300.0, 600.0]
_AGENT_TURN_DURATION_SECONDS_BUCKETS = [
    *_COMPLETION_LATENCY_SECONDS_BUCKETS,
    15 * _MINUTE,
    20 * _MINUTE,
    30 * _MINUTE,
    45 * _MINUTE,
    _HOUR,
    90 * _MINUTE,
    2 * _HOUR,
    3 * _HOUR,
    4 * _HOUR,
]
_SESSION_BOOTSTRAP_DURATION_SECONDS_BUCKETS = [
    0.1,
    0.25,
    0.5,
    1.0,
    2.5,
    5.0,
    10.0,
    30.0,
    60.0,
    120.0,
    300.0,
    600.0,
    900.0,
    1800.0,
    3600.0,
]
_AGENT_TURN_TOOL_CALLS_BUCKETS = [0, 1, 2, 4, 8, 16, 32, 64]
# The buckets the tool-call and model-attempt metrics were first released with (kazekit's MetricsBuckets): a dashboard
# reads their `le` labels, so keep them.
_TIME_TO_FIRST_TOKEN_SECONDS_BUCKETS = [
    0.01,
    0.05,
    0.1,
    0.2,
    0.5,
    1.0,
    2.0,
    4.0,
    7.0,
    10.0,
    20.0,
    30.0,
    60.0,
    120.0,
    300.0,
    600.0,
]
_TOKENS_BUCKETS = [
    16.0,
    128.0,
    512.0,
    1024.0,
    2048.0,
    4096.0,
    8192.0,
    16384.0,
    32768.0,
    65536.0,
    131072.0,
    262144.0,
    524288.0,
    1048576.0,
    2097152.0,
]
_SESSION_MCP_TOOLS_BUCKETS = [0, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1_024]
_KIB = 1_024
_MIB = 1_024 * _KIB
# Up to and past Temporal's 2 MiB payload limit, so a dashboard sees Sessions coming close to it.
_CONTINUE_AS_NEW_INPUT_BYTES_BUCKETS = [
    64 * _KIB,
    128 * _KIB,
    256 * _KIB,
    512 * _KIB,
    _MIB,
    1_536 * _KIB,
    1_792 * _KIB,
    2 * _MIB,
    3 * _MIB,
    4 * _MIB,
    8 * _MIB,
]

_SANDBOX_DURATION_SECONDS_BUCKETS = [0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0, 1800.0]

_KOYEB_NAMESPACE = f"{_NAMESPACE}.sandbox.koyeb"
_KOYEB_READINESS_DURATION_SECONDS_BUCKETS = [0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0]
_KOYEB_CREATE_DURATION_SECONDS_BUCKETS = [1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0]
_KOYEB_CREATE_PHASE_DURATION_SECONDS_BUCKETS = [0.5, 1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0]
_LATENCY_SECONDS_BUCKETS = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0]


@dataclass(frozen=True, slots=True)
class _Instruments:
    agent_loop_started: Counter
    continue_as_new_requested: Counter
    continue_as_new_input_bytes: Histogram
    agent_turn_duration_seconds: Histogram
    agent_turn_tool_calls: Histogram
    session_bootstrap_duration_seconds: Histogram
    session_mcp_tools: Histogram
    skill_loads: Counter
    skill_registry_catalog_results: Counter
    skill_materialization_results: Counter
    completion_org_tier_resolved: Counter
    user_org_tier_reads: Counter
    sandbox_create_duration_seconds: Histogram
    sandbox_exec_duration_seconds: Histogram
    sandbox_replacements: Counter
    sandbox_delete_failures: Counter
    sandbox_provisioning_duration_seconds: Histogram


@functools.cache
def _instruments() -> _Instruments:
    meter = get_meter(_METER_NAME)
    return _Instruments(
        agent_loop_started=meter.create_counter(f"{_NAMESPACE}.agent_loop.started", description="Agent loop started."),
        continue_as_new_requested=meter.create_counter(
            f"{_NAMESPACE}.continue_as_new.requested",
            description="Continue-as-new requested, as history grows or to move to the current build (upgrade).",
        ),
        continue_as_new_input_bytes=meter.create_histogram(
            f"{_NAMESPACE}.continue_as_new.input_bytes",
            unit="By",
            description=(
                "Size of a Session's continue-as-new input as the worker's codec sends it to Temporal. "
                "outcome=refused: over Temporal's payload limit, so the Session ended failed instead. "
                "Not recorded when the worker offloads payloads."
            ),
            explicit_bucket_boundaries_advisory=_CONTINUE_AS_NEW_INPUT_BYTES_BUCKETS,
        ),
        agent_turn_duration_seconds=meter.create_histogram(
            f"{_NAMESPACE}.agent_turn.duration_seconds",
            unit="s",
            description="Agent turn duration in seconds.",
            explicit_bucket_boundaries_advisory=_AGENT_TURN_DURATION_SECONDS_BUCKETS,
        ),
        agent_turn_tool_calls=meter.create_histogram(
            f"{_NAMESPACE}.agent_turn.tool_calls",
            unit="{tool_call}",
            description="Tool calls per agent turn.",
            explicit_bucket_boundaries_advisory=_AGENT_TURN_TOOL_CALLS_BUCKETS,
        ),
        session_bootstrap_duration_seconds=meter.create_histogram(
            f"{_NAMESPACE}.session.bootstrap.duration_seconds",
            unit="s",
            description="Time from persisted session creation until the first LLM completion request starts.",
            explicit_bucket_boundaries_advisory=_SESSION_BOOTSTRAP_DURATION_SECONDS_BUCKETS,
        ),
        session_mcp_tools=meter.create_histogram(
            f"{_NAMESPACE}.session.mcp_tools.count",
            unit="{tool}",
            description="MCP tools returned while materializing a session tool catalog.",
            explicit_bucket_boundaries_advisory=_SESSION_MCP_TOOLS_BUCKETS,
        ),
        skill_loads=meter.create_counter(
            f"{_NAMESPACE}.skill.loads",
            unit="{load}",
            description="Skills the skill tool loaded, by where their files came from.",
        ),
        skill_registry_catalog_results=meter.create_counter(
            f"{_NAMESPACE}.skill.registry_catalog.results",
            unit="{listing}",
            description="Registry skill catalogue listings at Session start, by outcome and bounded reason.",
        ),
        skill_materialization_results=meter.create_counter(
            f"{_NAMESPACE}.skill.materialization.results",
            unit="{materialization}",
            description="Discovered Registry skill installs on first use, by outcome and bounded reason.",
        ),
        completion_org_tier_resolved=meter.create_counter(
            f"{_NAMESPACE}.completion_org_tier.resolved",
            unit="{resolution}",
            description="Completion band reads from the customer's metadata, by outcome and forwarded band.",
        ),
        user_org_tier_reads=meter.create_counter(
            f"{_NAMESPACE}.user_org_tier.reads",
            unit="{read}",
            description="Reads of a root Session run's user's completion band, by outcome and answered band.",
        ),
        sandbox_create_duration_seconds=meter.create_histogram(
            f"{_NAMESPACE}.sandbox.create.duration_seconds",
            unit="s",
            description="Sandbox creates for a Session, by sandbox, source, outcome, bounded reason and replacement.",
            explicit_bucket_boundaries_advisory=_SANDBOX_DURATION_SECONDS_BUCKETS,
        ),
        sandbox_exec_duration_seconds=meter.create_histogram(
            f"{_NAMESPACE}.sandbox.exec.duration_seconds",
            unit="s",
            description="Sandbox command executions, by sandbox and outcome.",
            explicit_bucket_boundaries_advisory=_SANDBOX_DURATION_SECONDS_BUCKETS,
        ),
        sandbox_replacements=meter.create_counter(
            f"{_NAMESPACE}.sandbox.replacements",
            unit="{replacement}",
            description="Ready sandboxes a Session marked lost for replacement, by sandbox and reason.",
        ),
        sandbox_delete_failures=meter.create_counter(
            f"{_NAMESPACE}.sandbox.delete_failures",
            unit="{delete}",
            description=(
                "Sandbox deletes that failed at a Session's end, by sandbox and error: the sandbox stays up until its "
                "lifetime ends."
            ),
        ),
        sandbox_provisioning_duration_seconds=meter.create_histogram(
            f"{_NAMESPACE}.sandbox.provisioning.duration_seconds",
            unit="s",
            description=(
                "Sandboxes provisioned after Session open, on first use or as a replacement, while a sandbox "
                "operation waits: by sandbox, outcome, failed stage and replacement."
            ),
            explicit_bucket_boundaries_advisory=_SANDBOX_DURATION_SECONDS_BUCKETS,
        ),
    )


@dataclass(frozen=True, slots=True)
class _KoyebInstruments:
    readiness_duration_seconds: Histogram
    create_duration_seconds: Histogram
    create_phase_duration_seconds: Histogram
    exec_duration_seconds: Histogram
    exec_remote_duration_seconds: Histogram
    exec_results: Counter
    delete_duration_seconds: Histogram
    delete_results: Counter
    api_errors: Counter


def _build_koyeb_instruments(meter: Meter) -> _KoyebInstruments:
    return _KoyebInstruments(
        readiness_duration_seconds=meter.create_histogram(
            f"{_KOYEB_NAMESPACE}.readiness.duration_seconds",
            unit="s",
            description=(
                "Wall-clock time for a freshly-created Koyeb sandbox to pass its exec-readiness probe loop, "
                "including failed attempts and retry sleeps."
            ),
            explicit_bucket_boundaries_advisory=_KOYEB_READINESS_DURATION_SECONDS_BUCKETS,
        ),
        create_duration_seconds=meter.create_histogram(
            f"{_KOYEB_NAMESPACE}.create.duration_seconds",
            unit="s",
            description="End-to-end wall-clock time until a Koyeb sandbox is usable, by lifecycle path and outcome.",
            explicit_bucket_boundaries_advisory=_KOYEB_CREATE_DURATION_SECONDS_BUCKETS,
        ),
        create_phase_duration_seconds=meter.create_histogram(
            f"{_KOYEB_NAMESPACE}.create.phase_duration_seconds",
            unit="s",
            description=(
                "Wall-clock time of each Koyeb sandbox create phase, to reveal which phase dominates create latency."
            ),
            explicit_bucket_boundaries_advisory=_KOYEB_CREATE_PHASE_DURATION_SECONDS_BUCKETS,
        ),
        exec_duration_seconds=meter.create_histogram(
            f"{_KOYEB_NAMESPACE}.exec.duration_seconds",
            unit="s",
            description="Wall-clock time of a Koyeb sandbox command execution activity, by outcome.",
            explicit_bucket_boundaries_advisory=_COMPLETION_LATENCY_SECONDS_BUCKETS,
        ),
        exec_remote_duration_seconds=meter.create_histogram(
            f"{_KOYEB_NAMESPACE}.exec.remote_duration_seconds",
            unit="s",
            description="Koyeb-reported remote command execution time.",
            explicit_bucket_boundaries_advisory=_COMPLETION_LATENCY_SECONDS_BUCKETS,
        ),
        exec_results=meter.create_counter(
            f"{_KOYEB_NAMESPACE}.exec.results",
            description="Koyeb sandbox command executions by outcome and zero/nonzero exit code class.",
        ),
        delete_duration_seconds=meter.create_histogram(
            f"{_KOYEB_NAMESPACE}.delete.duration_seconds",
            unit="s",
            description="End-to-end wall-clock time of a Koyeb sandbox delete attempt, by lifecycle path and outcome.",
            explicit_bucket_boundaries_advisory=_LATENCY_SECONDS_BUCKETS,
        ),
        delete_results=meter.create_counter(
            f"{_KOYEB_NAMESPACE}.delete.results",
            description="Koyeb sandbox delete attempts by lifecycle path and outcome.",
        ),
        api_errors=meter.create_counter(
            f"{_KOYEB_NAMESPACE}.api_errors",
            description="Classified Koyeb API errors by operation and error kind.",
        ),
    )


@functools.cache
def _koyeb_instruments() -> _KoyebInstruments:
    return _build_koyeb_instruments(get_meter(_METER_NAME))


@dataclass(frozen=True, slots=True)
class _CallInstruments:
    tool_call_duration_seconds: Histogram
    llm_completion_duration_seconds: Histogram
    llm_time_to_first_token_seconds: Histogram
    llm_prompt_tokens: Histogram
    llm_cached_prompt_tokens: Histogram
    llm_completion_tokens: Histogram
    llm_empty_stop_completions: Counter


@functools.cache
def _call_instruments() -> _CallInstruments:
    # Nuage records the same names under its own `agent_engine`: keep names, units and buckets in step with it.
    meter = get_meter(_METER_NAME)
    return _CallInstruments(
        tool_call_duration_seconds=meter.create_histogram(
            f"{_NAMESPACE}.tool_call.duration_seconds",
            unit="s",
            description=(
                "Tool calls the worker ran, from the Workflow scheduling the call to its result (a client tool's "
                "includes the wait for the application), one sample per call (at least once: a retried Workflow task "
                "can record it again), by tool_name (a built-in tool's name, or `provided` for any other tool) and "
                "outcome (completed, errored, cancelled). Sum _count by outcome for the error rate; "
                "histogram_quantile over _bucket for latency."
            ),
            explicit_bucket_boundaries_advisory=_COMPLETION_LATENCY_SECONDS_BUCKETS,
        ),
        llm_completion_duration_seconds=meter.create_histogram(
            f"{_NAMESPACE}.llm_completion.duration_seconds",
            unit="s",
            description=(
                "Model attempts, one sample per attempt (an activity retry is another attempt; at least once), by "
                "model (the id of a model the Mistral provider accepted, or `other` for a fine-tune, another "
                "provider's model or an attempt the provider rejected with a 4xx other than 429), outcome "
                "(completed, completed_close_failed, errored, cancelled), stop_reason, error_type (`none` unless "
                "the attempt failed) and completion_history_mode (off, shadow, on, or unknown from a Harness that "
                "does not report it). Sum _count by outcome or error_type for failure rates; histogram_quantile "
                "over _bucket for latency."
            ),
            explicit_bucket_boundaries_advisory=_COMPLETION_LATENCY_SECONDS_BUCKETS,
        ),
        llm_time_to_first_token_seconds=meter.create_histogram(
            f"{_NAMESPACE}.llm_completion.time_to_first_token_seconds",
            unit="s",
            description=(
                "Time from the start of a model attempt until its first streamed item, by model, request_kind and "
                "completion_history_mode. An attempt that streamed nothing records no sample. "
                "histogram_quantile over _bucket."
            ),
            explicit_bucket_boundaries_advisory=_TIME_TO_FIRST_TOKEN_SECONDS_BUCKETS,
        ),
        llm_prompt_tokens=meter.create_histogram(
            f"{_NAMESPACE}.llm_completion.prompt_tokens",
            unit="{token}",
            description=(
                "Prompt tokens per model attempt that reported any, by model; harness_host is always `workflow`. "
                "_sum is the prompt tokens used; _sum / _count the mean per attempt."
            ),
            explicit_bucket_boundaries_advisory=_TOKENS_BUCKETS,
        ),
        llm_cached_prompt_tokens=meter.create_histogram(
            f"{_NAMESPACE}.llm_completion.cached_prompt_tokens",
            unit="{token}",
            description=(
                "Prompt tokens the provider served from its cache, per model attempt that reported prompt tokens, "
                "by model; harness_host is always `workflow`. Divide its _sum by prompt_tokens' _sum for the cache "
                "hit ratio."
            ),
            explicit_bucket_boundaries_advisory=_TOKENS_BUCKETS,
        ),
        llm_completion_tokens=meter.create_histogram(
            f"{_NAMESPACE}.llm_completion.completion_tokens",
            unit="{token}",
            description=(
                "Completion tokens per model attempt that reported any, by model; harness_host is always "
                "`workflow`. _sum is the completion tokens used; _sum / _count the mean per attempt."
            ),
            explicit_bucket_boundaries_advisory=_TOKENS_BUCKETS,
        ),
        llm_empty_stop_completions=meter.create_counter(
            f"{_NAMESPACE}.llm_completion.empty_stop_completions",
            unit="{completion}",
            description=(
                "Model calls that ended without visible text or a tool call, by model and request_kind. "
                "Sum its rate over the labels you need."
            ),
        ),
    )


def _attributes(**extra: str) -> dict[str, str | int]:
    return {
        "service": _SERVICE_NAME,
        "version": __version__,
        "worker_id": os.getpid(),
        "agent_engine": AGENT_ENGINE,
        **extra,
    }


def _record(metric: str, record: Callable[[_Instruments], None]) -> None:
    if workflow_is_replaying():
        return
    try:
        record(_instruments())
    except Exception as error:
        logger.warning("Failed to record agent runtime metric", metric=metric, error_type=type(error).__name__)


def _record_if_enabled(metric: str, record: Callable[[_Instruments], None]) -> None:
    # The worker builds its skill observer at import, before it reads settings, so each sample reads the switch.
    def record_enabled(instruments: _Instruments) -> None:
        if config.get_app_settings().runtime_metrics_enabled:
            record(instruments)

    _record(metric, record_enabled)


class WorkerSkillMetrics:
    """Record Registry skill metrics on a worker that enables runtime metrics."""

    def record_skill_load(self, source: SkillLoadSource) -> None:
        _record_if_enabled(
            "skill.loads", lambda instruments: instruments.skill_loads.add(1, _attributes(source=source))
        )

    def record_skill_registry_catalog(self, outcome: SkillCatalogOutcome, reason: SkillCatalogReason) -> None:
        _record_if_enabled(
            "skill.registry_catalog.results",
            lambda instruments: instruments.skill_registry_catalog_results.add(
                1, _attributes(outcome=outcome, reason=reason)
            ),
        )

    def record_skill_materialization(
        self, outcome: SkillMaterializationOutcome, reason: SkillMaterializationReason
    ) -> None:
        _record_if_enabled(
            "skill.materialization.results",
            lambda instruments: instruments.skill_materialization_results.add(
                1, _attributes(outcome=outcome, reason=reason)
            ),
        )


class WorkerSandboxMetrics:
    """Record sandbox metrics on a worker that enables runtime metrics."""

    def record_sandbox_create(
        self,
        *,
        sandbox: SandboxKind,
        source: SandboxCreateSource,
        outcome: SandboxCreateOutcome,
        reason: SandboxCreateReason,
        replacement: bool,
        duration_seconds: float,
    ) -> None:
        _record_if_enabled(
            "sandbox.create.duration_seconds",
            lambda instruments: instruments.sandbox_create_duration_seconds.record(
                duration_seconds,
                _attributes(
                    sandbox=sandbox,
                    source=source,
                    outcome=outcome,
                    reason=reason,
                    replacement="true" if replacement else "false",
                ),
            ),
        )

    def record_sandbox_exec(
        self, *, sandbox: SandboxKind, outcome: SandboxExecOutcome, duration_seconds: float
    ) -> None:
        _record_if_enabled(
            "sandbox.exec.duration_seconds",
            lambda instruments: instruments.sandbox_exec_duration_seconds.record(
                duration_seconds, _attributes(sandbox=sandbox, outcome=outcome)
            ),
        )


def _record_koyeb(metric: str, record: Callable[[_KoyebInstruments], None]) -> None:
    _record_if_enabled(metric, lambda _: record(_koyeb_instruments()))


class WorkerKoyebSandboxMetrics:
    """Record Koyeb sandbox activity metrics on a worker that enables runtime metrics."""

    def record_readiness(
        self, *, outcome: KoyebReadinessOutcome, probe_kind: KoyebProbeKind, duration_seconds: float
    ) -> None:
        _record_koyeb(
            "sandbox.koyeb.readiness.duration_seconds",
            lambda instruments: instruments.readiness_duration_seconds.record(
                duration_seconds, _attributes(outcome=outcome, probe_kind=probe_kind)
            ),
        )

    def record_create(
        self,
        *,
        path: KoyebSandboxPath,
        outcome: KoyebCreateOutcome,
        failure_phase: KoyebCreatePhase,
        region: str,
        duration_seconds: float,
    ) -> None:
        _record_koyeb(
            "sandbox.koyeb.create.duration_seconds",
            lambda instruments: instruments.create_duration_seconds.record(
                duration_seconds,
                _attributes(path=path, outcome=outcome, failure_phase=failure_phase, region=region),
            ),
        )

    def record_create_phase(
        self, *, phase: KoyebCreatePhase, outcome: KoyebPhaseOutcome, duration_seconds: float
    ) -> None:
        _record_koyeb(
            "sandbox.koyeb.create.phase_duration_seconds",
            lambda instruments: instruments.create_phase_duration_seconds.record(
                duration_seconds, _attributes(phase=phase, outcome=outcome)
            ),
        )

    def record_exec(
        self, *, operation: str, outcome: KoyebExecOutcome, exit_code_class: KoyebExitCodeClass, duration_seconds: float
    ) -> None:
        attributes = _attributes(outcome=outcome, operation=operation or UNSPECIFIED_KOYEB_EXEC_OPERATION)

        def record(instruments: _KoyebInstruments) -> None:
            instruments.exec_duration_seconds.record(duration_seconds, attributes)
            instruments.exec_results.add(1, {**attributes, "exit_code_class": exit_code_class})

        _record_koyeb("sandbox.koyeb.exec", record)

    def record_exec_remote_duration(self, *, operation: str, duration_seconds: float) -> None:
        _record_koyeb(
            "sandbox.koyeb.exec.remote_duration_seconds",
            lambda instruments: instruments.exec_remote_duration_seconds.record(
                duration_seconds, _attributes(operation=operation or UNSPECIFIED_KOYEB_EXEC_OPERATION)
            ),
        )

    def record_delete(self, *, path: KoyebSandboxPath, outcome: KoyebDeleteOutcome, duration_seconds: float) -> None:
        attributes = _attributes(path=path, outcome=outcome)

        def record(instruments: _KoyebInstruments) -> None:
            instruments.delete_duration_seconds.record(duration_seconds, attributes)
            instruments.delete_results.add(1, attributes)

        _record_koyeb("sandbox.koyeb.delete", record)

    def record_api_error(self, *, operation: KoyebApiOperation, error_kind: KoyebApiErrorKind) -> None:
        _record_koyeb(
            "sandbox.koyeb.api_errors",
            lambda instruments: instruments.api_errors.add(1, _attributes(operation=operation, error_kind=error_kind)),
        )


def observe_koyeb_sandboxes() -> None:
    """Record the Koyeb activities this worker process runs."""

    set_koyeb_sandbox_metrics(WorkerKoyebSandboxMetrics())


def record_sandbox_replacement(*, sandbox: SandboxKind, reason: SandboxReplacementReason) -> None:
    _record_if_enabled(
        "sandbox.replacements",
        lambda instruments: instruments.sandbox_replacements.add(1, _attributes(sandbox=sandbox, reason=reason)),
    )


def record_sandbox_delete_failure(*, sandbox: SandboxKind, error_type: str) -> None:
    _record_if_enabled(
        "sandbox.delete_failures",
        lambda instruments: instruments.sandbox_delete_failures.add(
            1, _attributes(sandbox=sandbox, error_type=error_type)
        ),
    )


def record_sandbox_provisioning(
    *,
    sandbox: SandboxKind,
    outcome: SandboxProvisioningOutcome,
    stage: SandboxProvisioningStage,
    replacement: bool,
    duration_seconds: float,
) -> None:
    _record_if_enabled(
        "sandbox.provisioning.duration_seconds",
        lambda instruments: instruments.sandbox_provisioning_duration_seconds.record(
            duration_seconds,
            _attributes(sandbox=sandbox, outcome=outcome, stage=stage, replacement="true" if replacement else "false"),
        ),
    )


def _record_call(metric: str, record: Callable[[_CallInstruments], None]) -> None:
    _record_if_enabled(metric, lambda _: record(_call_instruments()))


# Built-in tools are named by the Harness and the SDK. Any other tool's name comes from an agent's own code, an MCP
# server or a connector, so it could grow the label without bound.
_PROVIDED_TOOL = "provided"
# A fine-tune's id, and any other provider's model, is named by its owner's config.
_OTHER_MODEL = "other"
_FINE_TUNE_PREFIX = "ft:"
_PROVIDER_FAILURE = "completion_provider"
_LISTED_ERROR_TYPES = frozenset(
    {f"completion_{kind}" for kind in get_args(CompletionFailureKind.__value__)}
    | {"completion_execution_failed", "completion_close_failed"}
)


def _tool_name_label(event: ToolOperationFinished) -> str:
    return event.tool_name if event.category == "runtime_builtin" else _PROVIDED_TOOL


def _model_label(provider: str, model: str) -> str:
    return model if provider == "mistral" and not model.startswith(_FINE_TUNE_PREFIX) else _OTHER_MODEL


@functools.cache
def _served_model_labels() -> set[str]:
    """The model labels this worker has recorded for an attempt the provider did not reject.

    It holds only label values the metrics already carry, so it grows no faster than their series.
    """
    return set()


def _attempt_model_label(event: ModelAttemptFinished) -> str:
    # A Session's caller can name any model, and the provider rejects an id it does not serve with a 4xx. A rejected
    # attempt keeps its model's label only if this worker already recorded that label for an attempt the provider did
    # not reject; any other is `other`, so a caller's made-up ids add no series. A rejection of a served model (a
    # malformed request, a workspace without that provider's credential) then counts against that model, among its
    # completions, instead of making `other` read 100% failed.
    label = _model_label(event.provider, event.model)
    if _error_type_label(event) == f"{_PROVIDER_FAILURE}_rejected":
        return label if label in _served_model_labels() else _OTHER_MODEL
    _served_model_labels().add(label)
    return label


def _error_type_label(event: ModelAttemptFinished) -> str:
    """The attempt's error type as a label: ``none`` without one, a provider failure by its HTTP status, a code the
    Harness lists as is, and any other as ``other``."""
    match event.error_type:
        case None:
            return "none"
        case str() as error_type if error_type == _PROVIDER_FAILURE:
            # The released mistralai-vibe-harness 0.1.30 reports no status.
            return f"{_PROVIDER_FAILURE}_{_provider_status(getattr(event, 'status_code', None))}"
        case str() as error_type if error_type in _LISTED_ERROR_TYPES:
            return error_type
        case _:
            return "other"


def _provider_status(status_code: int | None) -> str:
    match status_code:
        case 429:
            return "rate_limited"
        case int() if 500 <= status_code <= 599:
            return "unavailable"
        case int() if 400 <= status_code <= 499:
            return "rejected"
        case _:
            return "unknown"


def _tool_outcome(event: ToolOperationFinished) -> str:
    match event.outcome:
        case ToolOperationCompleted():
            return "completed"
        case ToolOperationFailed():
            return "errored"
        case ToolOperationCancelled():
            return "cancelled"


def record_tool_call(event: ToolOperationFinished, duration_seconds: float) -> None:
    _record_call(
        "tool_call.duration_seconds",
        lambda instruments: instruments.tool_call_duration_seconds.record(
            duration_seconds, _attributes(tool_name=_tool_name_label(event), outcome=_tool_outcome(event))
        ),
    )


def record_model_attempt(event: ModelAttemptFinished) -> None:
    def record(instruments: _CallInstruments) -> None:
        attributes = _attributes(model=_attempt_model_label(event))
        # The released mistralai-vibe-harness 0.1.30 has the modes but reports none on the attempt.
        reported_mode: CompletionHistoryMode | None = getattr(event, "completion_history_mode", None)
        history_mode = reported_mode.value if reported_mode is not None else "unknown"
        instruments.llm_completion_duration_seconds.record(
            event.duration_seconds,
            {
                **attributes,
                "outcome": "errored" if event.outcome == "failed" else event.outcome,
                "stop_reason": event.stop_reason,
                "error_type": _error_type_label(event),
                "completion_history_mode": history_mode,
            },
        )
        if event.time_to_first_token_seconds is not None:
            instruments.llm_time_to_first_token_seconds.record(
                event.time_to_first_token_seconds,
                {**attributes, "request_kind": event.purpose, "completion_history_mode": history_mode},
            )
        # Only the Workflow host's completion activity reports model attempts to this sink.
        token_attributes = {**attributes, "harness_host": "workflow"}
        usage = event.usage
        if usage.input_tokens > 0:
            instruments.llm_prompt_tokens.record(usage.input_tokens, token_attributes)
            instruments.llm_cached_prompt_tokens.record(usage.cache_read_tokens, token_attributes)
        if usage.output_tokens > 0:
            instruments.llm_completion_tokens.record(usage.output_tokens, token_attributes)

    _record_call("llm_completion", record)


def record_empty_stop_completion(event: ModelOperationFinished) -> None:
    _record_call(
        "llm_completion.empty_stop_completions",
        lambda instruments: instruments.llm_empty_stop_completions.add(
            1, _attributes(model=_model_label(event.provider, event.model), request_kind=event.purpose)
        ),
    )


class _RuntimeMetricsSink:
    """Record each finished tool call (Workflow side) and each model attempt and empty reply (completion activity).

    Holds no state, so one instance serves every Session of the process; each sample reads the worker's
    ``runtime_metrics_enabled`` switch and is dropped while Workflow code replays.
    """

    def emit(self, event: ObservabilityEvent) -> None:
        match event:
            # A call Core runs itself is reported only when its Turn is traced, so counting it would skew the rate.
            case ToolOperationFinished(executed_by_core=False, duration_seconds=float() as duration_seconds):
                record_tool_call(event, duration_seconds)
            case ModelAttemptFinished():
                record_model_attempt(event)
            case ModelOperationFinished() if _is_empty_reply(event.outcome):
                record_empty_stop_completion(event)
            case _:
                return


def _is_empty_reply(outcome: ModelOperationOutcome) -> bool:
    match outcome:
        case ModelOperationCompleted():
            return not any(_is_usable(part) for part in outcome.response.parts)
        case ModelOperationFailed():
            # A stream cut off upstream is incomplete and retryable too: only the marker tells.
            details = outcome.failure.details
            return (
                outcome.failure.kind == "incomplete"
                and isinstance(details, dict)
                and details.get("reason") == EMPTY_REPLY_REASON
            )
        case _:
            return False


def _is_usable(part: protocol.CompletionResultPart) -> bool:
    match part:
        case protocol.TextContentBlock():
            return bool(part.text.strip())
        case protocol.CompletionResultToolCallPart():
            return True
        case _:
            return False


RUNTIME_METRICS_SINK = _RuntimeMetricsSink()
"""The process's one sink: the Session binding adds it to each Session's Workflow-side sinks."""


def observe_model_attempts() -> None:
    """Record the model attempts of the completion activities this worker process runs (added once)."""

    add_workflow_activity_sink(RUNTIME_METRICS_SINK)


def record_agent_loop_started() -> None:
    _record("agent_loop.started", lambda instruments: instruments.agent_loop_started.add(1, _attributes()))


def record_continue_as_new_requested(*, upgrade: bool = False) -> None:
    _record(
        "continue_as_new.requested",
        lambda instruments: instruments.continue_as_new_requested.add(
            1, _attributes(upgrade="true" if upgrade else "false")
        ),
    )


ContinueAsNewInputOutcome = Literal["continued", "refused"]
"""``continued``: the input fits Temporal's payload limit and the Session continues as new. ``refused``: it does not,
and the Session ends failed instead of retrying a command Temporal refuses."""


def record_continue_as_new_input(encoded_bytes: int, *, outcome: ContinueAsNewInputOutcome) -> None:
    _record_if_enabled(
        "continue_as_new.input_bytes",
        lambda instruments: instruments.continue_as_new_input_bytes.record(encoded_bytes, _attributes(outcome=outcome)),
    )


def record_session_bootstrap(duration_seconds: float) -> None:
    _record(
        "session.bootstrap.duration_seconds",
        lambda instruments: instruments.session_bootstrap_duration_seconds.record(duration_seconds, _attributes()),
    )


def record_completion_org_tier(outcome: CompletionOrgTierOutcome, band: str = "") -> None:
    _record_if_enabled(
        "completion_org_tier.resolved",
        lambda instruments: instruments.completion_org_tier_resolved.add(1, _attributes(outcome=outcome, band=band)),
    )


def record_user_org_tier_read(outcome: UserOrgTierReadOutcome, band: str = "") -> None:
    _record_if_enabled(
        "user_org_tier.reads",
        lambda instruments: instruments.user_org_tier_reads.add(1, _attributes(outcome=outcome, band=band)),
    )


def turn_outcome(result: TurnRunResult) -> str:
    match result:
        case TurnCompleted():
            return "completed"
        case TurnFailed():
            return "errored"
        case TurnInterrupted():
            return "cancelled"
        case TurnContinuationRequested():
            return "continued_as_new"


def record_agent_turn(
    outcome: str, duration_seconds: float, tool_calls: int, *, failure_code: WorkflowFailureCode | None = None
) -> None:
    """Record a Turn's duration and tool calls; `failure_code` labels only the duration."""

    def record(instruments: _Instruments) -> None:
        attributes = _attributes(outcome=outcome)
        duration_attributes = attributes if failure_code is None else {**attributes, "failure_code": failure_code.value}
        instruments.agent_turn_duration_seconds.record(duration_seconds, duration_attributes)
        instruments.agent_turn_tool_calls.record(tool_calls, attributes)

    _record("agent_turn.duration_seconds", record)


def _mcp_tool_count(sources: Sequence[CapabilitySourceSnapshot]) -> int | None:
    mcp_sources = [source for source in sources if isinstance(source, McpSourceSnapshot | FailedMcpSourceSnapshot)]
    if not mcp_sources:
        return None
    return sum(len(source.tools) for source in mcp_sources if isinstance(source, McpSourceSnapshot))


def record_session_mcp_tools(capability_sources: Callable[[], Sequence[CapabilitySourceSnapshot]]) -> None:
    """Record the MCP tools a new Session listed; a Session with no MCP source records nothing."""

    def record(instruments: _Instruments) -> None:
        count = _mcp_tool_count(capability_sources())
        if count is not None:
            instruments.session_mcp_tools.record(count, _attributes())

    _record("session.mcp_tools.count", record)


class TurnToolCalls:
    """Count each tracked Turn's dispatched Host-run tool calls, once per Action, from the Workflow-side events."""

    def __init__(self) -> None:
        self._action_ids: dict[str, set[str]] = {}

    def emit(self, event: ObservabilityEvent) -> None:
        if not isinstance(event, ToolOperationStarted):
            return
        action_ids = self._action_ids.get(event.turn_id)
        if action_ids is not None:
            action_ids.add(event.action_id)

    def track(self, turn_id: str) -> None:
        self._action_ids.setdefault(turn_id, set())

    def retain(self, turn_ids: Collection[str]) -> None:
        self._action_ids = {turn_id: ids for turn_id, ids in self._action_ids.items() if turn_id in turn_ids}

    def take(self, turn_id: str) -> int:
        return len(self._action_ids.pop(turn_id, ()))

    def clear(self) -> None:
        self._action_ids.clear()


def _never_raises[**P, R](default: R) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorate(method: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(method)
        def guarded(*args: P.args, **kwargs: P.kwargs) -> R:
            try:
                return method(*args, **kwargs)
            except Exception as error:
                logger.warning(
                    "Failed to track agent runtime metrics", step=method.__name__, error_type=type(error).__name__
                )
                return default

        return guarded

    return decorate


class WorkflowRuntimeMetrics:
    """Own one Workflow run's agent-runtime metrics; the Session driver only forwards lifecycle events."""

    def __init__(
        self,
        *,
        now_unix_ms: Callable[[], int],
        session_created_at_unix_ms: Callable[[], int],
        turns_to_drive: Callable[[], Sequence[str]],
        active_turn_id: Callable[[], str | None],
        tool_calls: TurnToolCalls,
        bootstrap: SessionBootstrap,
    ) -> None:
        self._now_unix_ms = now_unix_ms
        self._session_created_at_unix_ms = session_created_at_unix_ms
        self._turns_to_drive = turns_to_drive
        self._active_turn_id = active_turn_id
        self._enabled = False
        self._running = False
        self._bootstrap = bootstrap
        self._run_started_unix_ms = now_unix_ms()
        self._drive_started_unix_ms: dict[str, int] = {}
        self._tool_calls = tool_calls

    @_never_raises(None)
    def run_started(self, *, enabled: bool) -> None:
        self._enabled = enabled
        self._running = True
        if enabled:
            record_agent_loop_started()

    @_never_raises(None)
    def turn_seen(self, turn_id: str) -> None:
        # Command admission enters the same scope; serve() drives only the head of turns_to_drive.
        if not self._running or not (self._enabled or self._bootstrap.owed):
            return
        turns_to_drive = self._turns_to_drive()
        if turn_id in self._drive_started_unix_ms or not turns_to_drive or turns_to_drive[0] != turn_id:
            return
        now = self._now_unix_ms()
        if self._enabled:
            self._drive_started_unix_ms = {
                tracked: started
                for tracked, started in self._drive_started_unix_ms.items()
                if tracked in turns_to_drive
            }
            self._drive_started_unix_ms[turn_id] = now
            self._tool_calls.retain(self._drive_started_unix_ms)
            self._tool_calls.track(turn_id)
        if self._bootstrap.owed:
            measured = self._bootstrap.measure(turn_id, max(now - self._session_created_at_unix_ms(), 0))
            if measured is not None and self._enabled:
                record_session_bootstrap(measured.duration_ms / 1000)

    @_never_raises(None)
    def turn_finished(self, turn_id: str, result: TurnRunResult) -> None:
        if not self._enabled:
            return
        record_agent_turn(turn_outcome(result), *self._segment(turn_id))

    @_never_raises(None)
    def run_ended(self, *, failed: bool, failure_code: WorkflowFailureCode | None = None) -> None:
        """Record any Turn still driving when the run ends without finishing it.

        `failure_code` is the code of a Session that ended failed, which labels its errored Turns.
        """
        for turn_id in list(self._drive_started_unix_ms):
            if failed:
                record_agent_turn("errored", *self._segment(turn_id), failure_code=failure_code)
            else:
                record_agent_turn("cancelled", *self._segment(turn_id))

    def continuation_requested(self, *, upgrade: bool = False) -> None:
        """Record the run's end by Continue-As-New; a bootstrap still owed is measured by the next run."""
        self._running = False
        if not self._enabled:
            return
        self._record_continuation(upgrade=upgrade)
        self._enabled = False
        self._drive_started_unix_ms.clear()
        self._tool_calls.clear()

    @_never_raises(None)
    def _record_continuation(self, *, upgrade: bool) -> None:
        record_continue_as_new_requested(upgrade=upgrade)
        active_turn_id = self._active_turn_id()
        if active_turn_id is not None:
            record_agent_turn("continued_as_new", *self._segment(active_turn_id))

    @_never_raises(None)
    def session_opened(self, capability_sources: Callable[[], Sequence[CapabilitySourceSnapshot]]) -> None:
        if self._enabled:
            record_session_mcp_tools(capability_sources)

    def _segment(self, turn_id: str) -> tuple[float, int]:
        started = self._drive_started_unix_ms.pop(turn_id, self._run_started_unix_ms)
        return max(self._now_unix_ms() - started, 0) / 1000, self._tool_calls.take(turn_id)


__all__ = [
    "AGENT_ENGINE",
    "RUNTIME_METRICS_SINK",
    "TurnToolCalls",
    "WorkerKoyebSandboxMetrics",
    "WorkerSandboxMetrics",
    "WorkerSkillMetrics",
    "WorkflowRuntimeMetrics",
    "observe_koyeb_sandboxes",
    "observe_model_attempts",
    "record_sandbox_delete_failure",
    "record_sandbox_replacement",
    "turn_outcome",
]
