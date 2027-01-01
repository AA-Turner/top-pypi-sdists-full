"""Run historical traces through a function and create an experiment."""

from __future__ import annotations

import asyncio
import contextlib
import functools
import inspect
import json
import logging
import math
import os
import sys
import threading
import time
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Literal, Protocol, TypedDict, cast

from typing_extensions import NotRequired

from bitfab import thread_propagation
from bitfab.agent_session_experiments import record_agent_session_experiment
from bitfab.constants import (
    INTEGRATION_FIXTURES_KEY,
    STREAM_RESULT_KEY,
    _replay_context,
    _seed_context,
    replay_item_running,
)
from bitfab.error_chain import describe_error, serialize_error
from bitfab.git_command import run_git
from bitfab.github_sandbox import GITHUB_SANDBOX_NAME
from bitfab.gmail_sandbox import GMAIL_SANDBOX_NAME
from bitfab.google_calls import restore_replaced_tokens
from bitfab.integration_fixture import extract_integration_fixtures
from bitfab.jira_sandbox import JIRA_SANDBOX_NAME
from bitfab.linear_sandbox import LINEAR_SANDBOX_NAME
from bitfab.mock_matching import MATCHER, span_id_of_tree_node
from bitfab.mock_override import (
    MockOverride,
    MockOverrideInput,
    normalize_mock_overrides,
)
from bitfab.notion_sandbox import NOTION_SANDBOX_NAME
from bitfab.patch_points import check_sandboxes
from bitfab.postgres_calls import install as install_postgres_interception
from bitfab.postgres_calls import postgres_live_sandbox
from bitfab.recorded_placeholders import recorded_placeholder_hint
from bitfab.replay_branch import DbBranchOptions
from bitfab.replay_failures import kept_replay_failure
from bitfab.replay_heartbeat import replay_heartbeat
from bitfab.replay_interrupt import (
    ReplayInterrupt,
    ReplayInterruptHandlers,
    interrupt_replay_on_early_exit,
)
from bitfab.replay_invocation import (
    build_replay_invocation,
    flags_for_invocation,
    safe_replay_invocation,
)
from bitfab.running_trace import while_function_runs
from bitfab.sandbox import (
    DATETIME_SANDBOX_NAME,
    POSTGRES_SANDBOX_NAME,
    SANDBOX_FIXTURE_PREFIX,
    SANDBOX_SESSION_KEY,
    RecordedSpan,
    Sandbox,
    SandboxSession,
    SandboxStartCtx,
    SandboxStoreBinding,
    is_sandbox_off,
)
from bitfab.sandbox_modes import (
    SandboxModeSetting,
    SandboxSetting,
    postgres_sandbox_request,
    recorded_modes_of,
    refuse_unrecorded_modes,
    replay_sandbox_settings,
    resolve_sandboxes,
    sandbox_chooser,
    sandbox_recording_of,
    sandboxes_for_scenario,
    sandboxes_for_trace,
    sandboxes_named_by_replay,
)
from bitfab.sandbox_stores import (
    read_sandbox_store_state,
    read_saved_sandbox_state,
    write_sandbox_stores,
)
from bitfab.scenario_input_types import (
    convert_to_annotated_types,
    input_meta_has_recorded_types,
)
from bitfab.selective_replay import (
    SelectiveReplayOptions,
    SelectiveReplayRuntime,
    wire_options,
)
from bitfab.serialize import deserialize_value
from bitfab.service_hooks import (
    install_for_sandboxes as install_service_hooks_for_sandboxes,
)
from bitfab.simulation_plan import plan_wait_slice
from bitfab.slack_sandbox import SLACK_SANDBOX_NAME
from bitfab.span_meta import restore_inputs, restore_output
from bitfab.subtree import unrecorded
from bitfab.warn_once import warn_once

if TYPE_CHECKING:
    from bitfab.client import Bitfab

logger = logging.getLogger(__name__)

MockStrategy = Literal["none", "all", "marked"]
ConcurrencyPrimitive = Literal["async", "process"]
_REPLAY_PERSISTENCE_TIMEOUT_SECONDS = 30.0
_QUEUED_REPLAY_PERSISTENCE_TIMEOUT_SECONDS = 120.0
JUDGE_ASSERTIONS_DEPRECATION = (
    "judge_assertions is deprecated. Assertion judging is on by default; pass "
    "skip_assertion_judging=True (--skip-assertion-judging) to turn it off."
)
_MAX_REPLAY_ATTEMPTS = 100
_AGENT_SESSION_ID_MAX_LENGTH = 255


def experiment_group_required_message(
    group_id_option: str = "experiment_group_id",
    group_name_option: str = "experiment_group_name",
    skip_option: str = "skip_experiment_group=True",
) -> str:
    """The error shown when a run that starts an experiment names no group."""
    return (
        f"{group_id_option} is required. An experiment group is one series of "
        "experiments testing one thing. Reuse the id of the group whose runs "
        f"test the same thing, or pass a new UUID with {group_name_option}, "
        "named after what this run tests, to start a group. To run without a "
        f"group, pass {skip_option}."
    )


def experiment_group_skip_conflict_message(
    skip_option: str = "skip_experiment_group",
    group_id_option: str = "experiment_group_id",
    group_name_option: str = "experiment_group_name",
) -> str:
    """The error shown when a run both skips and names an experiment group."""
    return (
        f"{skip_option} runs without an experiment group, so it cannot be "
        f"combined with {group_id_option} or {group_name_option}."
    )


_DEFAULT_MAX_CONCURRENCY = 10
_DEFAULT_PROCESS_MAX_CONCURRENCY = 4


class _ConcurrencyUnset:
    pass


_CONCURRENCY_UNSET = _ConcurrencyUnset()


def _validate_attempts(attempts: Any) -> None:
    if (
        not isinstance(attempts, int)
        or isinstance(attempts, bool)
        or not 1 <= attempts <= _MAX_REPLAY_ATTEMPTS
    ):
        raise ValueError(
            f"attempts must be an integer between 1 and {_MAX_REPLAY_ATTEMPTS} "
            f"(got {attempts!r})."
        )


def _validate_max_concurrency(max_concurrency: Any) -> None:
    if max_concurrency is None:
        return
    if (
        not isinstance(max_concurrency, int)
        or isinstance(max_concurrency, bool)
        or max_concurrency < 1
    ):
        raise ValueError(
            "max_concurrency must be a positive integer, or None for unlimited "
            f"(got {max_concurrency!r})."
        )


@dataclass(frozen=True)
class ReplayConcurrency:
    attempts: int = 1
    primitive: ConcurrencyPrimitive = "async"
    max_concurrency: int | _ConcurrencyUnset | None = _CONCURRENCY_UNSET
    on_item_finish_in_child_process: Callable[[ReplayItemFinishEvent], None] | None = (
        None
    )
    memory_throttle: bool | _ConcurrencyUnset = _CONCURRENCY_UNSET
    child_delivery_timeout: float | _ConcurrencyUnset | None = _CONCURRENCY_UNSET

    def __post_init__(self) -> None:
        _validate_attempts(self.attempts)
        if self.primitive not in ("async", "process"):
            raise ValueError(
                "concurrency primitive must be 'async' or 'process' "
                f"(got {self.primitive!r})."
            )
        if isinstance(self.max_concurrency, _ConcurrencyUnset):
            object.__setattr__(
                self,
                "max_concurrency",
                _DEFAULT_PROCESS_MAX_CONCURRENCY
                if self.primitive == "process"
                else _DEFAULT_MAX_CONCURRENCY,
            )
        _validate_max_concurrency(self.max_concurrency)
        if self.primitive == "process" and self.max_concurrency is None:
            raise ValueError(
                "max_concurrency=None means unlimited, and under "
                "primitive='process' that starts one interpreter per work item "
                "at once. Set a positive bound instead."
            )
        if isinstance(self.memory_throttle, _ConcurrencyUnset):
            object.__setattr__(self, "memory_throttle", self.primitive == "process")
        elif not isinstance(self.memory_throttle, bool):
            raise ValueError(
                f"memory_throttle must be a boolean (got {self.memory_throttle!r})."
            )
        elif self.memory_throttle and self.primitive != "process":
            raise ValueError(
                "memory_throttle holds back child interpreters before they are "
                "launched, and only primitive='process' launches any. Under "
                "primitive='async' every item shares this process, so lower "
                "max_concurrency instead."
            )
        self._resolve_child_delivery_timeout()
        if self.on_item_finish_in_child_process is None:
            return
        if not callable(self.on_item_finish_in_child_process):
            raise ValueError(
                "concurrency on_item_finish_in_child_process must be callable."
            )
        if self.primitive != "process":
            raise ValueError(
                "on_item_finish_in_child_process needs a child process to run in, "
                "and only primitive='process' creates one. To grade in the process "
                "that owns the run, set on_item_finish on the registry entry "
                "instead."
            )

    def _resolve_child_delivery_timeout(self) -> None:
        timeout = self.child_delivery_timeout
        if isinstance(timeout, _ConcurrencyUnset):
            object.__setattr__(
                self,
                "child_delivery_timeout",
                _REPLAY_PERSISTENCE_TIMEOUT_SECONDS
                if self.primitive == "process"
                else None,
            )
            return
        if timeout is None and self.primitive != "process":
            return
        if (
            not isinstance(timeout, (int, float))
            or isinstance(timeout, bool)
            or not math.isfinite(timeout)
            or timeout <= 0
        ):
            raise ValueError(
                "child_delivery_timeout must be a positive number of seconds "
                f"(got {timeout!r})."
            )
        if self.primitive != "process":
            raise ValueError(
                "child_delivery_timeout bounds how long a child process waits "
                "for its spans to reach Bitfab, and only primitive='process' "
                "creates one. Under primitive='async' the run's own delivery "
                "wait applies."
            )


ReplayWorkItem = tuple[dict[str, Any], int]


class ProcessLauncher(Protocol):
    def __call__(
        self,
        work_items: list[ReplayWorkItem],
        experiment_id: str | None,
        replayed_trace_ids: list[str],
        carried_over_items: list[ReplayItem] = ...,
        db_branch: DbBranchOptions | bool | None = ...,
    ) -> list[ReplayItem]: ...


def _sandboxes_for_replay(
    sandboxes: Sequence[Sandbox] | None,
    service_settings: Mapping[str, Any] | None,
) -> list[Sandbox]:
    resolved = resolve_sandboxes(sandboxes, service_settings)
    install_service_hooks_for_sandboxes(resolved)
    check_sandboxes(sandbox.name for sandbox in resolved if not is_sandbox_off(sandbox))
    return resolved


def _resolve_concurrency(
    concurrency: ReplayConcurrency | None,
    attempts: int | _ConcurrencyUnset,
    max_concurrency: int | _ConcurrencyUnset | None,
) -> ReplayConcurrency:
    if concurrency is None:
        return ReplayConcurrency(
            attempts=1 if isinstance(attempts, _ConcurrencyUnset) else attempts,
            max_concurrency=max_concurrency,
        )
    if not isinstance(concurrency, ReplayConcurrency):
        raise TypeError(
            "concurrency must be a ReplayConcurrency "
            f"(got {type(concurrency).__name__})."
        )
    superseded = [
        name
        for name, value in (
            ("attempts", attempts),
            ("max_concurrency", max_concurrency),
        )
        if not isinstance(value, _ConcurrencyUnset)
    ]
    if superseded:
        raise ValueError(
            f"concurrency= already carries {' and '.join(superseded)}; passing "
            f"{' and '.join(f'{name}=' for name in superseded)} alongside it is "
            "ambiguous. Move the value into ReplayConcurrency(...)."
        )
    return concurrency


class TokenUsage(TypedDict):
    """Per-item token usage from this run (the item's new execution)."""

    input: int | None
    output: int | None
    cached: int | None
    total: int | None


class ReplayItem(TypedDict):
    """One item of a run: a single scenario run.

    Attributes:
        original_trace_id: Bitfab trace ID of the original trace this item
            was run from. None for a scenario with no trace behind it.
        original_span_id: Bitfab span ID the recorded inputs were read from.
            None for a scenario with no trace behind it.
        scenario_id: The scenario this item ran, when the run selected
            scenarios or the original trace belongs to one. None otherwise.
        runner_error: The exception raised by the scenario runner's own work
            on this item rather than by the function, such as adapting its
            inputs, resolving its database branch, or a sandbox that failed.
            None when that work succeeded. ``trace_error`` holds what the
            function itself raised.
        replay_error: Deprecated: read ``runner_error``, which carries the
            same value. Kept for readers written before the rename.
    """

    input: list[Any]
    result: Any
    original_output: Any
    # Backward-compatible message for either error kind.
    error: str | None
    # The actual exception raised by the replayed customer function.
    trace_error: BaseException | None
    runner_error: BaseException | None
    replay_error: BaseException | None
    # How long the replayed function took on this run, in ms. None if the item
    # failed before it ran. Compare against original_duration_ms.
    duration_ms: int | None
    # The ORIGINAL trace's duration, tokens, and model. Prefixed because the
    # item also carries replay-side measurements: an unprefixed ``tokens``
    # beside an unprefixed ``duration_ms`` gave no way to tell which run
    # either described.
    original_duration_ms: int | None
    original_tokens: TokenUsage | None
    original_model: str | None
    ingestion_type: str | None
    # The REPLAYED run's token usage, filled in by ``replay()`` from the
    # complete-replay response. Unprefixed because the replay is this item's
    # subject; anything describing the trace being replayed carries ``original``.
    tokens: TokenUsage | None
    # Deprecated: the original's model; no replay equivalent exists.
    model: str | None
    trace_id: str | None
    # Bitfab trace id of the original (historical) trace being replayed.
    original_trace_id: str | None
    # Bitfab span id the recorded inputs were read from (the original root span).
    original_span_id: str | None
    # Deprecated aliases for original_trace_id/original_span_id.
    source_trace_id: str | None
    source_span_id: str | None
    scenario_id: str | None
    db_snapshot_ref: dict[str, Any] | None
    attempt: int
    # How long this item's DB branch took to provision, per phase, measured
    # server-side. Present whenever a branch was attempted, on both outcomes:
    # complete on success, partial up to the failing phase when the resolve
    # failed. None when no branch was asked for, when the source trace carried
    # no snapshot ref, or against a server that predates timings.
    db_branch_timings: dict[str, Any] | None
    carried_over: bool
    selective_replay: NotRequired[dict[str, Any]]


class SkippedScenario(TypedDict):
    """A selected scenario the run left out, and why.

    Attributes:
        scenario_id: The scenario that was left out.
        reason: ``"sdk_cannot_read_scenario_input"``,
            ``"scenario_input_for_other_sdk"``, or ``"scenario_has_no_input"``.
        message: What happened and what to do about it, as the server words it.
    """

    scenario_id: str
    reason: str
    message: str


class ReplayResult(TypedDict):
    """Result of a run.

    Attributes:
        items: One entry per item that was run.
        experiment_id: The experiment this run created. None for a dry
            run, which executes nothing and so creates no experiment.
        experiment_url: Link to the experiment in the Bitfab dashboard. None
            for a dry run.
        test_run_id: Deprecated alias for ``experiment_id``.
        test_run_url: Deprecated alias for ``experiment_url``.
        attempts: How many times each source trace was run.
        skipped_scenarios: Selected scenarios this SDK could not run, such
            as one with no trace and no input. Each is also logged as a
            warning. Empty when nothing was left out.
    """

    items: list[ReplayItem]
    experiment_id: str | None
    experiment_url: str | None
    # Deprecated aliases for experiment_id/experiment_url.
    test_run_id: str | None
    test_run_url: str | None
    attempts: int
    skipped_scenarios: list[SkippedScenario]


def _replay_result(
    items: list[ReplayItem],
    experiment_id: str | None,
    experiment_url: str | None,
    attempts: int,
    skipped_scenarios: list[SkippedScenario] | None = None,
) -> ReplayResult:
    return ReplayResult(
        items=items,
        experiment_id=experiment_id,
        experiment_url=experiment_url,
        test_run_id=experiment_id,
        test_run_url=experiment_url,
        attempts=attempts,
        skipped_scenarios=skipped_scenarios or [],
    )


SKIPPED_SCENARIO_WARNING = "Bitfab: the run left out a scenario: "


def _skipped_scenarios(replay_data: dict[str, Any]) -> list[SkippedScenario]:
    return [
        SkippedScenario(
            scenario_id=str(entry.get("scenarioId")),
            reason=str(entry.get("reason")),
            message=str(entry.get("message")),
        )
        for entry in replay_data.get("skippedScenarios") or []
        if isinstance(entry, dict)
    ]


def _warn_skipped_scenarios(skipped: list[SkippedScenario]) -> None:
    for entry in skipped:
        logger.warning(SKIPPED_SCENARIO_WARNING + "%s", entry["message"])


def _original_trace_id(server_item: Mapping[str, Any]) -> str | None:
    return server_item.get("originalTraceId") or server_item.get("sourceTraceId")


def _original_span_id(server_item: Mapping[str, Any]) -> str | None:
    return server_item.get("originalSpanId") or server_item.get("sourceSpanId")


def replay_item_key(server_item: Mapping[str, Any]) -> str | None:
    """The ID that names a work item of a run: its original trace, or its
    scenario when it has no trace behind it.
    """
    return _original_trace_id(server_item) or server_item.get("scenarioId")


class ReplayExperimentStart(TypedDict):
    """The experiment a run created, reported before any item runs.

    Attributes:
        experiment_id: The experiment this run created.
        experiment_url: Link to the experiment in the Bitfab dashboard.
    """

    experiment_id: str
    experiment_url: str


class ReseedResult(TypedDict):
    trace_id: str
    previous_run_trace_id: str


class ScenarioRunError(RuntimeError):
    """Whole-run failure with every item collected before it failed.

    ``experiment_id`` and ``experiment_url`` identify the experiment the run
    created, so it can still be opened after the failure. ``test_run_id`` and
    ``test_run_url`` are deprecated aliases carrying the same values.

    ``ReplayError`` is the deprecated name of this same class, so catching
    either name catches it. Its printed type name stays ``ReplayError``, as
    before the rename, so output that names the type reads the same.
    """

    def __init__(
        self,
        message: str,
        *,
        items: list[ReplayItem],
        cause: BaseException,
        experiment_id: str | None = None,
        experiment_url: str | None = None,
        test_run_id: str | None = None,
        test_run_url: str | None = None,
    ) -> None:
        super().__init__(message)
        resolved_id = experiment_id if experiment_id is not None else test_run_id
        resolved_url = experiment_url if experiment_url is not None else test_run_url
        if resolved_id is None or resolved_url is None:
            raise ValueError("ReplayError requires experiment_id and experiment_url.")
        self.items = items
        self.experiment_id: str = resolved_id
        self.experiment_url: str = resolved_url
        self.cause = cause

    @property
    def test_run_id(self) -> str:
        """Deprecated alias for ``experiment_id``."""
        warn_once(
            "deprecated-replay-error-test-run-id",
            "ReplayError.test_run_id is deprecated; read experiment_id instead.",
        )
        return self.experiment_id

    @property
    def test_run_url(self) -> str:
        """Deprecated alias for ``experiment_url``."""
        warn_once(
            "deprecated-replay-error-test-run-url",
            "ReplayError.test_run_url is deprecated; read experiment_url instead.",
        )
        return self.experiment_url


ScenarioRunError.__name__ = "ReplayError"
ScenarioRunError.__qualname__ = "ReplayError"

ReplayError = ScenarioRunError
"""Deprecated: catch :class:`ScenarioRunError`, the same class under its new
name. ``ReplayError`` keeps working and nothing warns at runtime."""


class DbBranchRunnerError(RuntimeError):
    """A requested database branch for a scenario could not be resolved.

    ``code`` and the server's original message remain available without
    parsing the backward-compatible item ``error`` string.

    ``DbBranchReplayError`` is the deprecated name of this same class, so
    catching either name catches it. Its printed type name stays
    ``DbBranchReplayError``, as before the rename, so output that names the
    type reads the same.
    """

    def __init__(
        self,
        code: str,
        message: str,
        original_trace_id: str | None,
        *,
        cause: BaseException | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.original_trace_id = original_trace_id
        self.cause = cause


DbBranchRunnerError.__name__ = "DbBranchReplayError"
DbBranchRunnerError.__qualname__ = "DbBranchReplayError"

DbBranchReplayError = DbBranchRunnerError
"""Deprecated: catch :class:`DbBranchRunnerError`, the same class under its
new name. ``DbBranchReplayError`` keeps working and nothing warns at
runtime."""


class ReplayProgressItem(TypedDict):
    """The single item that just finished to produce a lifecycle event.

    Attributes:
        trace_id: The server's assigned ``traces.id`` for the run's trace, read back off
            the ingest response and surfaced as this item finishes (its trace is
            flushed on finish). None only if that flush could not confirm
            delivery in time; the client-side correlation id is never surfaced.
        original_trace_id: The original (historical) trace that was run again, so
            a UI can identify or link it. Pulled from the server's run-start
            item. ``source_trace_id`` is kept as a deprecated alias.
        original_span_id: The original root span the inputs were read from; the
            key verdict persistence is scoped by. ``source_span_id`` is kept as
            a deprecated alias.
        scenario_id: The scenario this item ran, or None when it
            ran a trace that belongs to no scenario.
        input: Deserialized inputs from the original trace.
        result: The result returned by the function.
        original_output: The original output from the historical trace.
        error: That item's error (string), or None when it ran ok.
        runner_error: The exception raised by the scenario runner's own work
            on this item, or None. Same value as ``ReplayItem.runner_error``.
        replay_error: Deprecated: read ``runner_error``, which carries the
            same value.
        duration_ms: How long this item took to run, in milliseconds.
    """

    trace_id: str | None
    original_trace_id: str | None
    original_span_id: str | None
    # Deprecated aliases for original_trace_id/original_span_id.
    source_trace_id: str | None
    source_span_id: str | None
    scenario_id: str | None
    input: list[Any]
    result: Any
    original_output: Any
    error: str | None
    trace_error: BaseException | None
    runner_error: BaseException | None
    replay_error: BaseException | None
    # Mirrors ReplayItem field for field, so a progress UI and a final-result
    # UI read one contract.
    duration_ms: int | None
    original_duration_ms: int | None
    original_tokens: TokenUsage | None
    original_model: str | None
    ingestion_type: str | None
    # Always None here: the replayed run's usage is only known at completion.
    tokens: TokenUsage | None
    # Deprecated: the original's model; no replay equivalent exists.
    model: str | None
    db_snapshot_ref: dict[str, Any] | None
    db_branch_timings: dict[str, Any] | None
    attempt: int
    selective_replay: NotRequired[dict[str, Any]]


class _ReplayProgressBase(TypedDict):
    completed: int
    total: int
    succeeded: int
    errored: int


class ReplayItemFinishProgress(_ReplayProgressBase):
    """Running totals reported to a run's ``on_item_finish`` callback.

    Pass or fail is not known at this point (verdicts are assigned
    later), so the totals only distinguish items whose function ran
    (``succeeded``) from items that raised (``errored``).

    Attributes:
        completed: Items that have finished so far, whether they succeeded
            or errored.
        total: Total number of items in this run.
        succeeded: Of the completed items, how many ran without raising.
        errored: Of the completed items, how many raised (their ``error``
            field is set).
        experiment_id: The experiment this run belongs to, so a consumer
            can poll the experiment's status and persist per-item verdicts
            before the run completes. None for a dry run, which creates no
            experiment.
        test_run_id: Deprecated alias for ``experiment_id``.
        item: The single item that just finished to produce this event. Lets
            a progress UI show per-trace pass/fail as the run streams,
            without waiting for the full :class:`ReplayResult`.
    """

    experiment_id: str | None
    # Deprecated alias for experiment_id.
    test_run_id: str | None
    item: ReplayProgressItem


class ReplayProgress(_ReplayProgressBase, total=False):
    """Deprecated progress shape, including the legacy terminal event."""

    type: Literal["item", "complete"]
    result: ReplayResult
    # None for a dry run, which creates no experiment.
    experiment_id: str | None
    # Deprecated alias for experiment_id.
    test_run_id: str | None
    item: ReplayProgressItem


class ReplayItemStartProgress(TypedDict):
    """Lifecycle event emitted when a worker starts an item.

    ``test_run_id`` is a deprecated alias for ``experiment_id``. Both are
    None for a dry run, which creates no experiment.
    """

    type: Literal["started"]
    experiment_id: str | None
    test_run_id: str | None
    started: int
    completed: int
    total: int
    succeeded: int
    errored: int
    item: dict[str, str | int | None]


class ReplayItemFinishEvent(TypedDict):
    """One finished item, reported from the child process that ran it.

    ``test_run_id`` is a deprecated alias for ``experiment_id``.
    """

    experiment_id: str
    test_run_id: str
    item: ReplayItem


BITFAB_PROGRESS_PREFIX = "@@bitfab:progress "


def report_replay_progress(
    progress: ReplayItemFinishProgress | ReplayItemStartProgress | ReplayProgress,
) -> None:
    """Write a run's lifecycle event using the Bitfab plugin wire protocol.

    Pass this as both ``on_item_start`` and ``on_item_finish`` to report in-flight
    and finished items. stdout remains available for direct-run ReplayResult JSON.
    Each line carries the experiment ID under ``experimentId``, and under the
    deprecated ``test_run_id`` for older plugins.
    Never raises because progress reporting must not crash a run.
    """
    with contextlib.suppress(Exception):
        payload: dict[str, Any] = dict(progress)
        experiment_id = payload.get("experiment_id", payload.get("test_run_id"))
        if experiment_id is not None:
            payload["experimentId"] = experiment_id
        sys.stderr.write(
            f"{BITFAB_PROGRESS_PREFIX}{json.dumps(payload, default=_replay_json_default)}\n"
        )


def _replay_json_default(value: Any) -> Any:
    if isinstance(value, BaseException):
        return serialize_error(value, _replay_error_fields)
    return str(value)


def _replay_error_fields(error: BaseException) -> dict[str, Any]:
    if isinstance(error, DbBranchRunnerError):
        return {"original_trace_id": error.original_trace_id}
    return {}


def serialize_replay_result(result: ReplayResult) -> str:
    """Serialize a run's result while retaining structured exception fields."""
    return json.dumps(result, indent=2, default=_replay_json_default)


def serialize_replay_item(item: ReplayItem) -> str:
    """Serialize one item of a run while retaining structured exception fields."""
    return json.dumps(item, default=_replay_json_default)


def failed_replay_item(
    server_item: dict[str, Any], attempt: int, message: str
) -> ReplayItem:
    """A work item that never produced a result, reported rather than dropped.

    A child process that dies before writing its item still owes the run an
    entry: silently returning N-1 items for N work items reads as a smaller
    run rather than a failed one.
    """
    original_trace_id = _original_trace_id(server_item)
    original_span_id = _original_span_id(server_item)
    return ReplayItem(
        input=[],
        result=None,
        original_output=None,
        error=message,
        trace_error=None,
        runner_error=None,
        replay_error=None,
        duration_ms=None,
        original_duration_ms=None,
        original_tokens=None,
        original_model=None,
        ingestion_type=None,
        tokens=None,
        model=None,
        trace_id=None,
        original_trace_id=original_trace_id,
        original_span_id=original_span_id,
        source_trace_id=original_trace_id,
        source_span_id=original_span_id,
        scenario_id=server_item.get("scenarioId"),
        db_snapshot_ref=server_item.get("dbSnapshotRef"),
        db_branch_timings=None,
        attempt=attempt,
        carried_over=False,
    )


def _replay_item_error_message(error: BaseException) -> str:
    if isinstance(error, DbBranchRunnerError) and error.original_trace_id is None:
        return (
            f"This run requested a database branch but it could not be resolved "
            f"({error.code}): {error}. The function was not run."
        )
    if isinstance(error, DbBranchRunnerError):
        return (
            "This run requested a database branch for trace "
            f"{error.original_trace_id} but it could not be resolved "
            f"({error.code}): {error}. The function was not run, because "
            "running it against the live database would produce a result that "
            "looks valid but did not use the historical data you asked for."
        )
    return describe_error(error)


class AdaptContext(TypedDict):
    """Per-trace context passed to a run's ``adapt_inputs`` hook.

    Attributes:
        original_trace_id: Bitfab trace ID of the original (historical) trace
            being run again. Lets a table-driven adapter look up adapted inputs
            per trace. ``source_trace_id`` is kept as a deprecated alias. None
            for a scenario with no trace behind it.
        original_span_id: Bitfab span ID the recorded inputs were read from.
            ``source_span_id`` is kept as a deprecated alias. None for a
            scenario with no trace behind it.
        scenario_id: The scenario being run, or None when the original
            trace belongs to no scenario.
        metadata: The original trace's stored metadata (what ``seed_trace`` or
            ``get_current_trace().set_metadata`` recorded on it), so an adapter
            can read a seeded case's provenance without smuggling it through
            the recorded inputs. Empty when the trace carries none.
    """

    original_trace_id: str | None
    original_span_id: str | None
    scenario_id: str | None
    metadata: dict[str, Any]
    # Deprecated aliases for original_trace_id/original_span_id.
    source_trace_id: str | None
    source_span_id: str | None


class CodeChangeFile(TypedDict):
    """A single file edited as part of a code change.

    Attributes:
        path: File path (relative to repo root, or any consistent root).
        before: File contents before the change ("" for newly created files).
        after: File contents after the change ("" for deleted files).
    """

    path: str
    before: str
    after: str


def _db_branch_enabled(db_branch: DbBranchOptions | bool | None) -> bool:
    """Whether the caller asked for database branching.

    ``True`` and a settings mapping both turn it on; ``False`` and ``None``
    leave it off. Kept separate from :func:`_db_branch_settings` because
    ``db_branch=True`` enables branching while contributing no settings, so the
    presence of settings can't stand in for the switch.
    """
    return db_branch is not None and db_branch is not False


def _with_postgres_sandbox(
    db_branch: DbBranchOptions | bool | None,
    service_settings: Mapping[str, SandboxModeSetting] | None,
    sandboxes: Sequence[Sandbox] | None,
    turned_off_in: str = "sandboxes",
) -> DbBranchOptions | bool | None:
    request = postgres_sandbox_request(sandboxes, service_settings)
    if request is None:
        return db_branch
    enabled, options = request
    if not enabled:
        if _db_branch_enabled(db_branch):
            raise ValueError(
                f"The postgres sandbox is turned off in {turned_off_in} and "
                "turned on by db_branch; set one of them."
            )
        return False
    if options and _db_branch_settings(db_branch) is not None:
        raise ValueError(
            "The postgres sandbox has settings in both postgres_sandbox() and "
            "db_branch; set them in postgres_sandbox()."
        )
    if options:
        return cast(DbBranchOptions, dict(options))
    return db_branch if _db_branch_enabled(db_branch) else True


def _items_with_postgres_set_by_caller(
    server_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    return [
        {
            **item,
            "sandboxModes": {
                name: mode
                for name, mode in item["sandboxModes"].items()
                if name != POSTGRES_SANDBOX_NAME
            },
        }
        if item.get("sandboxModes")
        else item
        for item in server_items
    ]


def _postgres_sandbox_option(
    sandboxes: Sequence[Sandbox] | Mapping[str, SandboxSetting] | None,
    sandbox_modes: Mapping[str, SandboxModeSetting] | None,
) -> str:
    """The option a run's postgres sandbox setting came from, for errors."""
    if sandbox_modes and POSTGRES_SANDBOX_NAME in sandbox_modes:
        return "sandbox_modes"
    if isinstance(sandboxes, Mapping):
        found = POSTGRES_SANDBOX_NAME in sandboxes
    else:
        found = any(s.name == POSTGRES_SANDBOX_NAME for s in sandboxes or [])
    return "sandboxes" if found else "Bitfab(sandboxes=...)"


def _db_branch_settings(
    db_branch: DbBranchOptions | bool | None,
) -> dict[str, Any] | None:
    """Convert the caller's branch options to the wire shape, or None when
    nothing is set.

    Dropping the object entirely keeps the request byte-identical to what
    older SDKs send. Booleans carry no settings: they only move the switch.
    """
    if db_branch is None or isinstance(db_branch, bool):
        return None
    settings: dict[str, Any] = {}
    if db_branch.get("min_cu") is not None:
        settings["minCu"] = db_branch["min_cu"]
    if db_branch.get("max_cu") is not None:
        settings["maxCu"] = db_branch["max_cu"]
    if db_branch.get("warmup_sql") is not None:
        settings["warmupSql"] = db_branch["warmup_sql"]
    return settings or None


CodeChangeType = Literal[
    "working-tree", "last-branch", "default-branch", "ref", "skip", "manual"
]

CODE_CHANGE_TYPES: tuple[CodeChangeType, ...] = (
    "working-tree",
    "last-branch",
    "default-branch",
    "ref",
    "skip",
    "manual",
)

CODE_CHANGE_CHOICES = (
    '"working-tree" (uncommitted changes vs HEAD), "last-branch" (the diff '
    'against the branch this one was cut from), "default-branch" (the diff '
    'against the default branch), "ref" (the diff against a branch or commit '
    'you name), "skip" (no code change), or "manual" (pass the files '
    "yourself)"
)


def is_code_change_type(value: object) -> bool:
    return isinstance(value, str) and value in CODE_CHANGE_TYPES


def validate_code_change(
    code_change: object,
    code_change_description: str | None,
    code_change_files: list[CodeChangeFile] | None,
    code_change_base: str | None = None,
) -> CodeChangeType:
    if code_change is None:
        raise ValueError(
            "run_scenarios needs a code_change naming the code this run tests: "
            f"{CODE_CHANGE_CHOICES}."
        )
    if not is_code_change_type(code_change):
        raise ValueError(
            f"Unknown code_change {json.dumps(code_change, default=repr)}. "
            f"Pass {CODE_CHANGE_CHOICES}."
        )
    if code_change == "manual" and code_change_files is None:
        raise ValueError(
            'code_change "manual" needs code_change_files: the path and '
            "before/after contents of each edited file."
        )
    if code_change != "manual" and code_change_files is not None:
        raise ValueError(
            'code_change_files only applies with code_change "manual" '
            f'(got "{code_change}").'
        )
    if code_change == "ref" and (
        not isinstance(code_change_base, str)
        or not code_change_base.strip()
        or code_change_base.strip().startswith("-")
    ):
        raise ValueError(
            'code_change "ref" needs code_change_base: the branch or commit to '
            'diff against, such as "dev" or a commit SHA.'
        )
    if code_change != "ref" and code_change_base is not None:
        raise ValueError(
            'code_change_base only applies with code_change "ref" '
            f'(got "{code_change}").'
        )
    if code_change == "skip" and code_change_description is not None:
        raise ValueError(
            'code_change "skip" attaches no code change, so it cannot take a '
            "code_change_description."
        )
    return cast(CodeChangeType, code_change)


def _in_replay_item() -> bool:
    return _replay_context.get() is not None


def _in_seed_scope() -> bool:
    return _seed_context.get() is not None


def _find_bitfab_wrapper(fn: Callable) -> Callable | None:
    """Walk the __wrapped__ chain to find the innermost bitfab-decorated function.

    Handles nested decorators (e.g. @retry(@cache(@span(fn)))) by traversing
    through each layer's __wrapped__ attribute until it finds one with
    _bitfab_wrapped=True.
    """
    current = fn
    seen: set[int] = set()
    while current is not None:
        if id(current) in seen:
            break
        seen.add(id(current))
        if getattr(current, "_bitfab_wrapped", False):
            return current
        current = getattr(current, "__wrapped__", None)
    return None


def _resolve_dataset_ids(
    dataset_id: str | None, dataset_ids: list[str] | None
) -> list[str] | None:
    if dataset_id is not None and dataset_ids is not None:
        raise ValueError(
            "dataset_id and dataset_ids are the same selector: pass one dataset "
            "through dataset_id, or several through dataset_ids."
        )
    if dataset_id is not None:
        return [dataset_id]
    if dataset_ids is None:
        return None
    if not dataset_ids:
        raise ValueError("dataset_ids must contain at least one dataset ID.")
    return list(dict.fromkeys(dataset_ids))


def _stream_result(chunks: list[Any]) -> Any:
    replay_context = _replay_context.get()
    if replay_context is not None and STREAM_RESULT_KEY in replay_context:
        return replay_context[STREAM_RESULT_KEY]
    return chunks


def _draining_streams(fn: Callable) -> Callable:
    if inspect.isasyncgenfunction(fn):

        @functools.wraps(fn)
        async def drain_async_stream(*args: Any, **kwargs: Any) -> Any:
            return _stream_result([chunk async for chunk in fn(*args, **kwargs)])

        return drain_async_stream
    if inspect.iscoroutinefunction(fn):
        return fn

    @functools.wraps(fn)
    def drain_stream(*args: Any, **kwargs: Any) -> Any:
        result = fn(*args, **kwargs)
        return _stream_result(list(result)) if inspect.isgenerator(result) else result

    return drain_stream


def nothing_to_replay_reason(fn: Any) -> str | None:
    reason = inspect.getattr_static(fn, "_bitfab_nothing_to_replay", None)
    return reason if isinstance(reason, str) else None


def _resolve_replay_fn(
    client: Bitfab, fn: Callable, trace_function_key: str | None
) -> tuple[Callable, str, bool]:
    """Resolve the callable and trace function key for a run.

    Returns ``(fn, key, auto_wrapped)``. ``auto_wrapped`` is True only when
    ``fn`` was a plain callable wrapped here under an explicit key (the
    handler-instrumented path); it drives the dict-root-input semantics, so a
    decorated function behaves identically whether or not a redundant
    matching key is passed alongside it.
    """
    explicit_key = trace_function_key is not None
    wrapper = _find_bitfab_wrapper(fn)
    if wrapper is not None:
        decorated_key = wrapper._bitfab_trace_function_key
        if explicit_key and decorated_key != trace_function_key:
            raise ValueError(
                f"Function {getattr(fn, '__name__', repr(fn))} is decorated with trace "
                f"function key '{decorated_key}' but run_scenarios was called with "
                f"'{trace_function_key}'. Pass matching keys, or pass an undecorated "
                "callable to run it under the explicit key."
            )
        return fn, decorated_key, False
    if explicit_key:
        # Plain callable replayed under an explicit key (e.g. a
        # handler-instrumented workflow with no decorated root in the app).
        # Wrap it so each replayed invocation records a trace under the same
        # key, exactly like the decorated path.
        #
        # Name the root span after the key (not the callable's __name__) so it
        # matches the production root span: handler-instrumented roots (Claude
        # Agent SDK, OpenAI Agents) are named after the trace function key, so
        # naming the auto-wrap after __name__ would make the replayed root read
        # differently from the trace it replays.
        assert trace_function_key is not None
        return (
            client._span_impl(
                trace_function_key,
                name=trace_function_key,
                type="agent",
                surface=None,
                offers_root_to_integration=True,
            )(_draining_streams(fn)),
            trace_function_key,
            True,
        )
    raise ValueError(
        f"Function {getattr(fn, '__name__', repr(fn))} must be decorated with "
        "@span, or pass an explicit trace function key: "
        'client.run_scenarios("<key>", fn). Handler-instrumented workflows '
        "(LangGraph/LangChain, Claude Agent SDK, OpenAI Agents) have no "
        "decorated root function; use the explicit-key form."
    )


def _explicit_replay_options(arguments: dict[str, Any]) -> dict[str, Any]:
    return {
        name: arguments[name]
        for name, parameter in inspect.signature(replay).parameters.items()
        if parameter.kind is inspect.Parameter.KEYWORD_ONLY
        and arguments[name] is not parameter.default
        and arguments[name] != parameter.default
    }


def replay(
    client: Bitfab,
    fn: Callable,
    *,
    trace_function_key: str | None = None,
    limit: int | None = None,
    trace_ids: list[str] | None = None,
    scenario_ids: list[str] | None = None,
    name: str | None = None,
    notes: str | None = None,
    metadata: dict[str, str] | None = None,
    max_concurrency: int | _ConcurrencyUnset | None = _CONCURRENCY_UNSET,
    code_change: CodeChangeType | None = None,
    code_change_description: str | None = None,
    code_change_files: list[CodeChangeFile] | None = None,
    code_change_base: str | None = None,
    experiment_group_id: str | None = None,
    experiment_group_name: str | None = None,
    baseline_experiment_id: str | None = None,
    skip_experiment_group: bool = False,
    agent_session_id: str | None = None,
    dataset_id: str | None = None,
    dataset_ids: list[str] | None = None,
    only_with_assertions: bool = False,
    only_drafts: bool = False,
    category_ids: list[str] | None = None,
    skip_assertion_judging: bool = False,
    judge_assertions: bool | None = None,
    mock: MockStrategy = "marked",
    mock_override: MockOverrideInput | list[MockOverrideInput] | None = None,
    sandboxes: list[Sandbox] | Mapping[str, SandboxSetting] | None = None,
    sandbox_modes: Mapping[str, SandboxModeSetting] | None = None,
    experimental_selective_replay: SelectiveReplayOptions | None = None,
    adapt_inputs: (
        Callable[
            [list[Any], dict[str, Any], AdaptContext], tuple[list[Any], dict[str, Any]]
        ]
        | None
    ) = None,
    db_branch: DbBranchOptions | bool | None = None,
    dry_run: bool = False,
    attempts: int | _ConcurrencyUnset = _CONCURRENCY_UNSET,
    concurrency: ReplayConcurrency | None = None,
    process_launcher: ProcessLauncher | None = None,
    on_item_start: Callable[[ReplayItemStartProgress], None] | None = None,
    on_item_finish: Callable[[ReplayItemFinishProgress], None] | None = None,
    on_progress: Callable[[ReplayProgress], None] | None = None,
    on_experiment_start: Callable[[ReplayExperimentStart], None] | None = None,
    resume: str | None = None,
    force: bool = False,
    retry_errored: bool = False,
    on_interrupt: Callable[[ReplayInterrupt], None] | None = None,
) -> ReplayResult:
    """Run historical traces through a function and create an experiment.

    Fetches the last N traces for the given trace function key, re-runs each
    through the provided function (wrapped with span decorator for tracing),
    and returns comparison data.

    The function is called through its full decorator chain (e.g. @retry,
    @cache): the SDK injects the experiment ID via context rather than re-wrapping.

    Args:
        client: The Bitfab client instance
        fn: The function to run. Either a function decorated with @span
            (the trace function key is read from the decorator), or any plain
            callable when ``trace_function_key`` is passed explicitly.
        trace_function_key: Explicit trace function key to run. Required
            when ``fn`` is not decorated with @span: handler-instrumented
            workflows (LangGraph/LangChain, Claude Agent SDK, OpenAI Agents)
            record traces under a key with no decorated root function in the
            app, and this parameter is how those traces are run. The SDK
            wraps ``fn`` in a span under this key internally so each
            invocation records a trace tied to the experiment. When ``fn`` is a
            plain callable wrapped this way, a recorded dict root input (e.g.
            a LangGraph state) is passed to it as a single positional
            argument, matching the TypeScript SDK. A decorated ``fn`` keeps
            the decorated-path kwargs semantics whether or not a matching key
            is also passed.
        limit: Maximum number of traces to run (default 5). Ignored when
            ``trace_ids``, ``dataset_id`` or ``dataset_ids`` is passed because
            either source already determines how many traces run. Supplying
            ``trace_ids`` also emits a warning. To run part of a dataset
            selection, name the members to run in ``trace_ids`` rather than
            bounding it here.
        trace_ids: Optional list of trace IDs to run (max 100). Passed
            alongside ``dataset_id`` or ``dataset_ids`` it pins which members of
            that selection run, and the server rejects any ID none of those
            datasets contains. On its own it selects by ID with no dataset
            attribution.
        scenario_ids: Optional list of scenario IDs to run (max 100). A
            scenario runs its trace, or calls ``fn`` with its own input
            when it was saved with one: a list is passed as positional
            arguments and a dict as keyword arguments.
            A scenario with no trace behind it has nothing recorded to mock
            from, so it fails under ``mock="all"`` or mock overrides; run it
            with ``mock="marked"`` or ``mock="none"``. Cannot be combined with
            ``trace_ids``, ``dataset_id`` or ``dataset_ids``. Scenarios this
            SDK cannot run are left out, logged as warnings, and listed on
            the result's ``skipped_scenarios``.
        name: What this run changes, in a few words, such as
            'baseline' or 'shorter system prompt'. Bitfab records the
            commit, branch, tree state, datasets, and who ran it with every
            experiment, so do not repeat them here.
        notes: Run conditions Bitfab cannot see on its own, such as an
            environment override or a forced feature flag. Kept on the
            experiment next to its name.
        metadata: Caller-owned tags on the experiment, such as which
            schedule launched it. Read back and filtered on through
            ``client.experiments``.
        max_concurrency: Maximum number of items to process in parallel.
            Set to 1 for sequential execution, or None for unlimited. Defaults to 10.
        code_change: Required. Which code change this run tests, stored on
            the resulting experiment so it can be reviewed alongside the
            results. A run without it is refused before any request is sent.

            - ``"working-tree"``: the uncommitted changes in the git working
              tree, vs HEAD
            - ``"last-branch"``: the diff against the branch this one was cut
              from, such as the branch below it in a stack, else the default
              branch
            - ``"default-branch"``: the diff against where HEAD split from the
              default branch (``origin/HEAD``, else ``origin/main``,
              ``origin/master``, ``main``, ``master``)
            - ``"ref"``: the diff against where HEAD split from the branch or
              commit in ``code_change_base``
            - ``"skip"``: no code change, such as for a baseline run
            - ``"manual"``: the files passed in ``code_change_files``

            The four git choices include uncommitted edits and untracked
            files, and warn and attach nothing when they find no changed files.
        code_change_description: Description of the code change being tested
            in this run. Defaults to one generated from the captured files.
            Not accepted with ``"skip"``.
        code_change_files: The edited files when ``code_change`` is
            ``"manual"``, and only then. Each entry is
            ``{"path", "before", "after"}`` with the file path and full
            ``before``/``after`` contents. Use ``""`` for newly created
            (``before``) or deleted (``after``) files.
        code_change_base: The branch or commit to diff against when
            ``code_change`` is ``"ref"``, and only then, such as ``"dev"``,
            ``"release/2.3"``, or a commit SHA. A branch that exists only on
            the remote is read as ``origin/<name>``. A name git cannot resolve
            is refused.
        experiment_group_id: UUID of the experiment group this run belongs
            to. An experiment group is one series of experiments testing one
            thing. Required, except for a dry run, a resume, or with
            ``skip_experiment_group``: reuse the ID of the group whose runs
            test the same thing, or pass a new UUID with
            ``experiment_group_name`` to start a group. A run without it is
            refused before any request is sent. The experiments page can stream
            results live by filtering on this ID.
        experiment_group_name: Name for the experiment group, 1 to 120
            characters, named after what this run tests. Applied when this
            run creates the group or the group has no name yet. A group that
            already has a name keeps it. Requires ``experiment_group_id``.
        baseline_experiment_id: Optional UUID of an earlier experiment to
            compare this run against. The server refuses an experiment
            outside your organization. When omitted, the run is compared
            against the last matching experiment on the trace function's
            baseline branch, or against the original traces when there is
            none. Pass ``"original-traces"`` to always compare against the
            original traces.
        skip_experiment_group: Runs without an experiment group, for scripts
            and schedules whose runs should not be grouped. Cannot be combined
            with ``experiment_group_id`` or ``experiment_group_name``.
        agent_session_id: ID of the coding agent session that launched this
            run, 1 to 255 characters, stored on the experiment so runs can be
            traced back to the session. When not given, the first non-empty of
            ``CLAUDE_CODE_SESSION_ID``, ``CODEX_THREAD_ID`` and
            ``AGENT_SESSION_ID`` is used, and nothing is sent when none is set.
        dataset_id: Optional UUID of the dataset this run is for.
            Mutually exclusive with ``dataset_ids``. Alone it runs the
            dataset's full membership, and with ``trace_ids`` it runs only
            those members. Stored on the resulting experiment for durable
            dataset attribution, so it appears under the dataset's experiments.
            Validated server-side.
        dataset_ids: Optional list of dataset UUIDs this run is for,
            for benchmarking one function against several corpora in a single
            run. Mutually exclusive with ``dataset_id``, so pass one dataset
            through ``dataset_id`` and several through this. It runs the
            union of their traces and is attributed to every one of them.
            Passing ``trace_ids`` alongside it narrows the run to those members. Validated server-side.
        skip_assertion_judging: Don't judge confirmed assertions on each
            run. Judging is on by default: every confirmed assertion is
            judged as its scenario run finishes and the verdict is saved as that
            assertion's agent verdict, and each judgement costs model calls.
        only_with_assertions: Run only the selected traces that carry at
            least one confirmed assertion. Narrows whatever ``limit``,
            ``trace_ids`` or ``dataset_ids`` chose, so a run that measures
            assertion outcomes doesn't pay to re-execute traces nothing can
            grade. With ``limit`` it selects the N most recent traces that HAVE
            confirmed assertions, rather than filtering the N most recent down to
            however few do. A draft assertion doesn't count: a scenario run is only
            judged against assertions a person has confirmed, so a
            trace carrying nothing but drafts has nothing here to measure. A
            selection that narrows to nothing runs nothing.
        only_drafts: Run only the selected traces that carry at least
            one draft assertion: not confirmed, not rejected, and not
            archived. Narrows whatever ``limit``, ``trace_ids`` or
            ``dataset_ids`` chose, the way ``only_with_assertions`` does. With
            ``dataset_ids`` it runs the part of the dataset with a draft
            assertion, and the experiment shows as a subset of that
            dataset. A selection that narrows to nothing runs nothing.
        category_ids: Run only the selected traces that carry a
            confirmed assertion in one of these categories. Narrows a
            ``trace_ids`` or ``dataset_ids`` selection the way
            ``only_with_assertions`` does, but counts only assertions filed
            under a named category. It changes which traces run, not which
            assertions are judged on each scenario run. Passing it without
            ``trace_ids``, ``dataset_id`` or ``dataset_ids`` raises
            ``ValueError``. A selection that narrows to nothing runs nothing.
        mock: Mock strategy for child spans during a scenario run.

            * ``"marked"`` (default): only child spans declared with
              ``mock_on_replay=True`` on ``@client.span(...)`` return historical
              output; everything else runs real.
            * ``"none"``: every child span runs real code.
            * ``"all"``: every matched recorded child span returns its
              historical output; a missing occurrence fails the item closed.
        mock_override: Optional selective override(s) layered on top of ``mock``:
            a :class:`~bitfab.mock_override.MockOverride`, global resolver, or
            list. A resolver routes on ``ctx.node.trace_function_key`` and may
            return ``NO_MOCK_OVERRIDE`` to continue to lower-priority overrides
            and the base strategy. Per-call overrides here are
            tried before any registered via
            :meth:`~bitfab.client.Bitfab.register_mock_override`. Because they
            gate the span tree fetch, overrides fire even under ``mock="none"``
            (run everything real but replace node X). The root span is never
            overridden.
        sandboxes: Sandboxes that answer calls to outside services during
            each item, keeping state for the length of the item so a write
            followed by a read sees the write (see :class:`~bitfab.Sandbox`).
            A sandbox that matches a call answers it before any mock override
            or ``mock`` strategy. Either a dict keyed by service (``"gmail"``,
            ``"github"``, ``"slack"``, ``"linear"``, ``"postgres"``), taking
            the values ``Bitfab(sandboxes=...)`` takes (a mode name, ``True``,
            ``False``, a built sandbox, or ``{"mode": ...}``), or a list of
            sandboxes, which is how a sandbox of your own is passed. A service
            named here runs as set here for this run; one left out runs in
            the client's ``sandboxes`` mode, then in its built-in default (the
            Gmail, GitHub and Linear sandboxes are on by default). A list
            entry with a built-in sandbox's name replaces it.
            ``{"postgres": True}`` runs each item against its own copy of your
            database as it stood when the original trace ran; read its
            connection string inside ``fn`` with ``postgres_sandbox_url()``,
            and pass ``postgres_sandbox(min_cu=..., max_cu=...,
            warmup_sql=...)`` to size and warm it. A scenario run whose
            original trace recorded the service for other modes only fails
            before it runs, naming the mode to use instead.
        sandbox_modes: Deprecated alias for the dict form of ``sandboxes``;
            warns once. ``True`` for Gmail now runs ``"recorded"``. A service
            set here cannot also be set in ``sandboxes``.
        experimental_selective_replay: Opt-in must_run manifest. The server
            protects required subtrees and ancestors, combining assertion targets
            and recorded reuse eligibility.
            Requires mock="marked", no overrides or resume, and running in this process.
            Item selective_replay reports execution coverage, not verdicts.
        adapt_inputs: Optional hook to reshape recorded inputs before they are
            passed to ``fn``. The SDK pulls each trace's inputs exactly as they
            were captured against the signature AT TRACE TIME; when the function's
            shape has since changed, the recorded ``(args, kwargs)`` no longer line
            up and ``fn(*args, **kwargs)`` raises. The hook receives the
            deserialized ``args`` and ``kwargs`` plus a per-trace
            :class:`AdaptContext` (so a table-driven adapter can look up adapted
            inputs by ``trace_id``) and returns the ``(args, kwargs)`` actually
            passed to ``fn``. The returned ``args`` (plus the kwargs dict
            appended, when kwargs are non-empty) is what
            ``ReplayItem["input"]`` reports. Runs per item; a raising adapter is
            surfaced on that item's ``error`` rather than crashing the run.
        db_branch: Deprecated. Use the Postgres sandbox:
            ``sandboxes={"postgres": True}``, or
            ``sandboxes=[postgres_sandbox(min_cu=..., max_cu=...,
            warmup_sql=...)]`` to size and warm it. ``True`` and a
            :class:`DbBranchOptions` mapping still turn it on the same way,
            and ``False`` and omission still leave it off.
        attempts: How many times each source trace is run in this run
            (1 to 100, default 1). Superseded by ``concurrency``.
        concurrency: Optional :class:`ReplayConcurrency` carrying ``attempts``,
            ``max_concurrency`` and the ``primitive`` that runs them. Passing it
            alongside the ``attempts``/``max_concurrency`` arguments is an error.
        on_item_finish: Optional callback invoked once per item as it finishes,
            in completion order (not input order), with running totals for the
            whole run and the required finished item (a
            :class:`ReplayItemFinishProgress`). It never receives a whole-run
            completion event. Use it to render the run's progress, for example a
            terminal progress bar. Invoked on the event loop right after each
            item finishes, so keep it cheap. A raising callback never crashes
            the run: the error is swallowed so progress UI can't break it.
        on_progress: Deprecated compatibility callback. It receives the same
            per-item events plus its legacy item-less terminal ``"complete"``
            event. Ignored when ``on_item_finish`` is also provided.
        on_item_start: Optional callback invoked when a worker begins processing
            each item, before setup and customer code run. Pair it with
            ``on_item_finish`` to distinguish queued work from in-flight work. A
            raising callback never crashes the run.
        on_experiment_start: Optional callback invoked once, as soon as the
            server has created the experiment and before any item runs, with
            its ``experiment_id`` and ``experiment_url``. Use it to show the
            experiment link even if the run later fails. A raising callback
            never crashes the run.
        resume: Experiment ID of the run to continue, one that stopped before every item
            finished. Runs only the traces and attempts that did not finish,
            in the same experiment, and returns the finished ones with
            ``carried_over=True`` and no payloads. The traces and
            attempts come from that experiment, so passing ``trace_ids``,
            ``scenario_ids``, ``limit``, ``dataset_id``, ``dataset_ids``, ``attempts``,
            ``only_with_assertions``, ``only_drafts``,
            ``category_ids`` or ``dry_run`` with it is an error. Database branching and its
            settings also come from the experiment, so ``db_branch`` is
            ignored.
        force: Resume even when the experiment had activity in the last two
            minutes or its code change differs from the one it started with.
            Only valid with ``resume``.
        retry_errored: With ``resume``, also re-run the items that finished
            with an error, in the same experiment, replacing their errored
            results. Use it when items failed for a reason outside the code
            under test, such as a database that timed out. Without it, errored
            items are returned as carried-over errors. Only valid with
            ``resume``.
        on_interrupt: Optional callback invoked when SIGINT (Ctrl-C) or SIGTERM
            stops the run after the experiment started, once the SDK has asked
            Bitfab to mark the experiment interrupted. It receives
            ``experiment_id``, ``experiment_url``, ``signal`` (``"SIGINT"`` or
            ``"SIGTERM"``) and ``marked_interrupted``, which is ``False`` when
            that request failed. When it is set, the SDK prints nothing itself.
            Without it, the SDK prints ``[replay] Experiment <id> interrupted.``,
            or says Bitfab could not mark it interrupted. Either way the signal
            then goes on to any handler installed before the run, or ends the
            process as it normally would.

    Returns:
        ReplayResult with items (input, result, original_output, error),
        experiment_id, and experiment_url (``test_run_id`` and
        ``test_run_url`` are deprecated aliases carrying the same values)
    """
    explicit_options = _explicit_replay_options(locals())
    resolved_code_change_type = validate_code_change(
        code_change, code_change_description, code_change_files, code_change_base
    )
    if judge_assertions is not None:
        warn_once("deprecated-judge-assertions", JUDGE_ASSERTIONS_DEPRECATION)
        skip_assertion_judging = skip_assertion_judging or not judge_assertions
    if trace_ids is not None:
        if not trace_ids:
            raise ValueError("trace_ids must contain at least one trace ID.")
        if len(trace_ids) > 100:
            raise ValueError(
                f"trace_ids supports at most 100 trace IDs per run (got {len(trace_ids)})."
            )
    if scenario_ids is not None:
        if not scenario_ids:
            raise ValueError("scenario_ids must contain at least one scenario ID.")
        if len(scenario_ids) > 100:
            raise ValueError(
                f"scenario_ids supports at most 100 scenario IDs per run (got {len(scenario_ids)})."
            )
        if trace_ids is not None or dataset_id is not None or dataset_ids is not None:
            raise ValueError(
                "scenario_ids picks what to run on its own, so it cannot be "
                "combined with trace_ids, dataset_id or dataset_ids."
            )
    if force and resume is None:
        raise ValueError("force only applies to resume: pass resume=<experiment ID>.")
    if retry_errored and resume is None:
        raise ValueError(
            "retry_errored only applies to resume: pass resume=<experiment ID>."
        )
    if skip_experiment_group and (
        experiment_group_id is not None or experiment_group_name is not None
    ):
        raise ValueError(experiment_group_skip_conflict_message())
    if experiment_group_name is not None and experiment_group_id is None:
        raise ValueError(
            "experiment_group_name names an experiment group, so it needs "
            "experiment_group_id: pass the group's ID with it."
        )
    if resume is not None and not resume.strip():
        raise ValueError("resume needs the experiment ID of the run to continue.")
    if agent_session_id is not None and not (
        0 < len(agent_session_id.strip()) <= _AGENT_SESSION_ID_MAX_LENGTH
    ):
        raise ValueError("agent_session_id must be 1 to 255 characters.")
    if resume is not None:
        _refuse_selection_with_resume(
            resume,
            limit=limit,
            trace_ids=trace_ids,
            scenario_ids=scenario_ids,
            dataset_id=dataset_id,
            dataset_ids=dataset_ids,
            attempts=attempts,
            only_with_assertions=only_with_assertions,
            only_drafts=only_drafts,
            category_ids=category_ids,
            dry_run=dry_run,
            experimental_selective_replay=experimental_selective_replay,
        )
    resolved_dataset_ids = _resolve_dataset_ids(dataset_id, dataset_ids)
    if category_ids is not None:
        if not category_ids:
            raise ValueError("category_ids must contain at least one category ID.")
        if trace_ids is None and scenario_ids is None and resolved_dataset_ids is None:
            raise ValueError(
                "category_ids narrows a trace ID, scenario or dataset selection. "
                "Pass it with trace_ids, scenario_ids, dataset_id or dataset_ids."
            )
    resolved_concurrency = _resolve_concurrency(concurrency, attempts, max_concurrency)
    resolved_attempts = resolved_concurrency.attempts
    resolved_max_concurrency = resolved_concurrency.max_concurrency
    in_process_mode = resolved_concurrency.primitive == "process"
    if in_process_mode and process_launcher is None:
        raise ValueError(
            "concurrency primitive 'process' runs one interpreter per work "
            "item, which only the bitfab-run-scenarios registry entrypoint can re-exec. "
            "run_scenarios() is handed a live function object and has no re-exec target, "
            "so run this pipeline through bitfab-run-scenarios --registry instead."
        )
    if limit is not None and trace_ids is not None:
        logger.warning(
            "limit is ignored when trace_ids is passed: the explicit trace ID list already determines how many traces run."
        )
    if limit is not None and scenario_ids is not None:
        logger.warning(
            "limit is ignored when scenario_ids is passed: the explicit scenario ID list already determines how many scenarios run."
        )
    nothing_to_replay = nothing_to_replay_reason(fn)
    fn, trace_function_key, auto_wrapped = _resolve_replay_fn(
        client, fn, trace_function_key
    )

    # Per-call overrides are tried first, then the ones registered on the
    # client, so a per-call override wins over a registered one for the same
    # span (first match wins downstream).
    resolved_mock_overrides = [
        *normalize_mock_overrides(mock_override),
        *client._mock_overrides,
    ]
    listed_sandboxes, service_settings = replay_sandbox_settings(
        getattr(client, "_sandboxes", None), sandboxes, sandbox_modes
    )
    named_sandboxes = sandboxes_named_by_replay(sandboxes, sandbox_modes)
    db_branch_set_by_caller = db_branch is not None
    resolved_sandboxes = _sandboxes_for_replay(listed_sandboxes, service_settings)
    db_branch = _with_postgres_sandbox(
        db_branch,
        service_settings,
        listed_sandboxes,
        _postgres_sandbox_option(sandboxes, sandbox_modes),
    )
    if experimental_selective_replay is not None:
        wire_options(experimental_selective_replay)
        if mock != "marked" or resolved_mock_overrides:
            raise ValueError(
                "experimental_selective_replay requires mock='marked' without mock overrides."
            )
        if in_process_mode:
            raise ValueError(
                "experimental_selective_replay currently supports in-process runs only, not the process registry launcher."
            )

    # limit is meaningless with explicit trace_ids (the ID list determines
    # the count), so it's omitted from the request entirely.
    effective_limit = (
        None
        if trace_ids is not None or scenario_ids is not None
        else (limit if limit is not None else 5)
    )

    # A dry run executes nothing, so a branch would be provisioned (and billed)
    # for code that never runs, and a seeded source's refusal would fail the item
    # before it could report its resolved inputs.
    include_db_branch_lease = _db_branch_enabled(db_branch) and not dry_run

    if (
        resume is None
        and not dry_run
        and not skip_experiment_group
        and (experiment_group_id is None or not experiment_group_id.strip())
    ):
        raise ValueError(experiment_group_required_message())

    resolved_code_change_description, resolved_code_change_files = _resolve_code_change(
        resolved_code_change_type,
        code_change_description,
        code_change_files,
        name,
        code_change_base.strip() if code_change_base is not None else None,
    )

    db_branch_settings = _db_branch_settings(db_branch)
    request_code_change_files = (
        [dict(f) for f in resolved_code_change_files]
        if resolved_code_change_files is not None
        else None
    )
    if resume is not None:
        replay_data = client.http_client.resume_replay(
            resume,
            trace_function_key,
            code_change_files=request_code_change_files,
            force=force,
            retry_errored=retry_errored,
        )
        stored_db_branch = _stored_db_branch(replay_data)
        if db_branch is not None and (
            _db_branch_enabled(db_branch) != _db_branch_enabled(stored_db_branch)
            or db_branch_settings != _db_branch_settings(stored_db_branch)
        ):
            logger.warning(
                "Bitfab: resume keeps experiment %s's database branch setting "
                "(db_branch=%r) and ignores the db_branch=%r passed now.",
                resume,
                stored_db_branch,
                db_branch,
            )
        db_branch = stored_db_branch
        include_db_branch_lease = _db_branch_enabled(db_branch)
        db_branch_settings = _db_branch_settings(db_branch)
    else:
        replay_data = client.http_client.start_replay(
            trace_function_key,
            effective_limit,
            trace_ids=trace_ids,
            scenario_ids=scenario_ids,
            name=name,
            notes=notes,
            metadata=metadata,
            code_change_type=resolved_code_change_type,
            code_change_description=resolved_code_change_description,
            code_change_files=request_code_change_files,
            experiment_group_id=experiment_group_id,
            experiment_group_name=experiment_group_name,
            baseline_experiment_id=baseline_experiment_id,
            skip_experiment_group=skip_experiment_group,
            agent_session_id=agent_session_id,
            include_db_branch_lease=include_db_branch_lease,
            include_original_metadata=adapt_inputs is not None,
            dataset_ids=resolved_dataset_ids,
            db_branch_settings=db_branch_settings,
            only_with_assertions=only_with_assertions,
            only_drafts=only_drafts,
            category_ids=category_ids,
            skip_assertion_judging=skip_assertion_judging,
            attempts=resolved_attempts,
            dry_run=dry_run,
            invocation=safe_replay_invocation(
                lambda: build_replay_invocation(flags_for_invocation(explicit_options))
            ),
            **(
                {
                    "experimental_selective_replay": wire_options(
                        experimental_selective_replay
                    )
                }
                if experimental_selective_replay is not None
                else {}
            ),
        )
    experiment_id: str | None
    full_experiment_url: str | None
    if dry_run and replay_data.get("experimentId", "") is None:
        # Current servers record no experiment for a dry run, so there is none
        # to keep alive, interrupt, or complete.
        experiment_id = None
        full_experiment_url = None
    else:
        experiment_id = replay_data.get("experimentId") or replay_data["testRunId"]
        experiment_url = replay_data.get("experimentUrl") or replay_data["testRunUrl"]
        full_experiment_url = f"{client.service_url}{experiment_url}"
        record_agent_session_experiment(
            experiment_id=experiment_id,
            experiment_url=full_experiment_url,
            name=name,
            service_url=client.service_url,
            explicit_agent_session_id=agent_session_id,
        )
    server_items = replay_data["items"]
    if db_branch_set_by_caller or POSTGRES_SANDBOX_NAME in named_sandboxes:
        server_items = _items_with_postgres_set_by_caller(server_items)
    skipped_scenarios = _skipped_scenarios(replay_data)
    _warn_skipped_scenarios(skipped_scenarios)
    if (
        nothing_to_replay is not None
        and resume is None
        and not server_items
        and not skipped_scenarios
    ):
        logger.warning(
            'Bitfab: no traces matched "%s", so nothing ran. %s',
            trace_function_key,
            nothing_to_replay,
        )
    carried_over_items: list[ReplayItem] = []
    if resume is not None:
        resolved_attempts = int(replay_data.get("attempts") or resolved_attempts)
        work_items = _resumed_replay_work(server_items, replay_data.get("work") or [])
        carried_over_items = [
            _carried_over_item(finished)
            for finished in replay_data.get("finished") or []
        ]
        skipped = replay_data.get("skippedOriginalTraceIds") or []
        if skipped:
            logger.warning(
                "Bitfab: resuming experiment %s skipped %d trace(s) deleted since "
                "it started: %s",
                experiment_id,
                len(skipped),
                ", ".join(skipped),
            )
    else:
        work_items = _expand_replay_work(server_items, resolved_attempts)
    with contextlib.ExitStack() as stack:
        if experiment_id is not None and full_experiment_url is not None:
            live_experiment_id = experiment_id
            stop_heartbeat = stack.enter_context(
                replay_heartbeat(
                    lambda: client.http_client.heartbeat_replay(live_experiment_id)
                )
            )
            interrupt_handlers = stack.enter_context(
                interrupt_replay_on_early_exit(
                    live_experiment_id,
                    full_experiment_url,
                    lambda: _stop_heartbeat_then_interrupt(
                        stop_heartbeat, client, live_experiment_id
                    ),
                    on_interrupt,
                )
            )
        else:
            interrupt_handlers = ReplayInterruptHandlers(
                interrupted=lambda: False, remove=lambda: None
            )
        interrupted = interrupt_handlers.interrupted
        if (
            on_experiment_start is not None
            and experiment_id is not None
            and full_experiment_url is not None
        ):
            try:
                on_experiment_start(
                    ReplayExperimentStart(
                        experiment_id=experiment_id, experiment_url=full_experiment_url
                    )
                )
            except Exception:
                logger.debug(
                    "Bitfab: on_experiment_start callback raised", exc_info=True
                )

        result_items: list[ReplayItem] = []
        # One client-side correlation id per item. It tags that item's replay spans
        # during the run so the server can echo back the row id it minted (resolved
        # in the complete-replay loop below). Kept out of the public ReplayItem: it
        # is a correlation handle, never an id callers use.
        replayed_trace_ids = [str(uuid.uuid4()) for _ in work_items]
        # Declared before the first span is submitted: the transport records delivery
        # only for traces someone asked about, so anything submitted before this
        # would go untracked.
        if not in_process_mode:
            client.http_client.track_trace_deliveries(replayed_trace_ids)

        item_finish_callback = (
            on_item_finish if on_item_finish is not None else on_progress
        )
        if work_items and in_process_mode:
            assert process_launcher is not None
            result_items = process_launcher(
                work_items,
                experiment_id,
                replayed_trace_ids,
                carried_over_items,
                db_branch,
            )
        elif work_items:
            result_items = asyncio.run(
                _run_replay_async(
                    client,
                    server_items,
                    fn,
                    experiment_id,
                    resolved_max_concurrency,
                    mock,
                    adapt_inputs,
                    include_db_branch_lease,
                    db_branch_settings,
                    dict_input_as_positional=auto_wrapped,
                    on_item_start=on_item_start,
                    on_item_finish=item_finish_callback,
                    mock_overrides=resolved_mock_overrides,
                    replayed_trace_ids=replayed_trace_ids,
                    dry_run=dry_run,
                    attempts=resolved_attempts,
                    work_items=work_items,
                    carried_over_items=carried_over_items,
                    experimental_selective_replay=experimental_selective_replay,
                    sandboxes=resolved_sandboxes,
                    named_sandboxes=named_sandboxes,
                )
            )
        reported_items = [*carried_over_items, *result_items]

        if dry_run or experiment_id is None or full_experiment_url is None:
            # An older server still creates an experiment for a dry run, and
            # it is finalized so it does not sit unfinished in the list.
            if experiment_id is not None and full_experiment_url is not None:
                _raise_if_interrupted(
                    interrupted, reported_items, experiment_id, full_experiment_url
                )
                interrupt_handlers.remove()
                with contextlib.suppress(Exception):
                    client.http_client.complete_replay(experiment_id)
            dry_result = _replay_result(
                reported_items,
                experiment_id,
                full_experiment_url,
                resolved_attempts,
                skipped_scenarios,
            )
            _write_replay_result_file(dry_result)
            return dry_result

        try:
            delivered_trace_ids = (
                {}
                if in_process_mode
                else _wait_for_replay_persistence(
                    client,
                    experiment_id,
                    replayed_trace_ids,
                    labels={
                        local_id: _replay_label(server_item, attempt)
                        for local_id, (server_item, attempt) in zip(
                            replayed_trace_ids, work_items
                        )
                    },
                )
            )
        except Exception as cause:
            raise ScenarioRunError(
                str(cause),
                items=reported_items,
                experiment_id=experiment_id,
                experiment_url=full_experiment_url,
                cause=cause,
            ) from cause

        # Primary source for item["trace_id"]: the server's assigned traces.id, read
        # back per trace off the ingest response during the flush above (server-
        # sourced, no polling, already in hand before complete_replay). The
        # complete_replay map below remains the fallback for servers that don't
        # return ids on ingest.
        for item, local_id in zip(result_items, replayed_trace_ids):
            read_back = delivered_trace_ids.get(local_id)
            if read_back is not None:
                item["trace_id"] = read_back

        _raise_if_interrupted(
            interrupted, reported_items, experiment_id, full_experiment_url
        )
        interrupt_handlers.remove()
        try:
            complete_result = client.http_client.complete_replay(experiment_id)
        except Exception as cause:
            raise ScenarioRunError(
                str(cause),
                items=reported_items,
                experiment_id=experiment_id,
                experiment_url=full_experiment_url,
                cause=cause,
            ) from cause

    server_trace_ids: dict[str, str] | None = complete_result.get("traceIds")
    # Per-replay-trace token usage keyed by server trace id: the REPLAYED run's
    # tokens (span-aggregated server-side), used below to fill each item's tokens.
    replay_tokens: dict[str, Any] = complete_result.get("tokens") or {}

    if server_trace_ids is not None:
        missing = []
        completed_count = 0
        for item, local_id in zip(result_items, replayed_trace_ids):
            mapped = server_trace_ids.get(local_id)
            # Fallback fill for servers that did not return ids on the ingest
            # response; the read-back loop above already set it when they did, so
            # never overwrite a resolved id with None here.
            if item["trace_id"] is None:
                item["trace_id"] = mapped
            if item["error"] is None:
                completed_count += 1
                if mapped is None:
                    missing.append(local_id)
            if mapped is not None:
                item["tokens"] = replay_tokens.get(mapped)
        # ALL completed items missing -> systemic (the replayed function is not
        # decorated with @span, or uploads are wholesale broken). Raise; the
        # run's traces never persisted, so nothing can be labeled.
        if completed_count > 0 and len(missing) == completed_count:
            trace_count = complete_result.get("traceCount")
            server_count = (
                f" The server persisted {trace_count} trace(s) for this run."
                if trace_count is not None
                else ""
            )
            cause = RuntimeError(
                f"The run completed but the server has no persisted trace "
                f"for any of the {completed_count} completed item(s) "
                f"(experiment {experiment_id}).{server_count} Trace uploads "
                f"were flushed, so either the uploads failed (check for "
                f"'Bitfab: Failed to send request' errors above) or the "
                f"function is not decorated with @span."
            )
            raise ScenarioRunError(
                str(cause),
                items=reported_items,
                experiment_id=experiment_id,
                experiment_url=full_experiment_url,
                cause=cause,
            ) from cause
        # SOME completed items missing -> per-item upload failure. Log it, but
        # return the run; the items that landed can still be labeled.
        if missing:
            logger.error(
                f"Bitfab: server has no persisted trace for {len(missing)} of "
                f"{completed_count} completed scenario run(s) "
                f"(experiment {experiment_id}). Their token usage is "
                f"unavailable and they cannot be judged."
            )

    result = _replay_result(
        reported_items,
        experiment_id,
        full_experiment_url,
        resolved_attempts,
        skipped_scenarios,
    )
    # Persist the enriched result so the Bitfab plugin never has to parse the
    # replay's stdout, which a dependency's logging can corrupt.
    _write_replay_result_file(result)
    _warn_failed_items(reported_items)
    # Preserve the legacy terminal event only for on_progress. on_item_finish is
    # strictly item-scoped, so every invocation always includes an item.
    if on_item_finish is None and on_progress is not None:
        errored = sum(1 for it in reported_items if it["error"] is not None)
        total = len(reported_items)
        try:
            on_progress(
                {
                    "type": "complete",
                    "experiment_id": experiment_id,
                    "test_run_id": experiment_id,
                    "completed": total,
                    "total": total,
                    "succeeded": total - errored,
                    "errored": errored,
                    "result": result,
                }
            )
        except Exception:
            logger.error("Bitfab: on_progress callback raised", exc_info=True)
    return result


_CC_MAX_FILES = 60
_CC_MAX_FILE_BYTES = 500_000
_CC_MAX_TOTAL_BYTES = 2_000_000


def _resolve_code_change(
    code_change: CodeChangeType,
    description: str | None,
    files: list[CodeChangeFile] | None,
    label: str | None,
    base: str | None = None,
) -> tuple[str | None, list[CodeChangeFile] | None]:
    if code_change == "skip":
        return None, None
    if code_change == "manual":
        return description, files if files is not None else []
    captured = _capture_code_change(code_change, label, base)
    if captured is None:
        logger.warning(
            'Bitfab: code_change "%s" found no changed files, so this run has '
            "no code change attached.",
            code_change,
        )
        return description, None
    return (description if description is not None else captured[0]), captured[1]


def _capture_code_change(
    code_change: CodeChangeType, label: str | None, base: str | None = None
) -> tuple[str | None, list[CodeChangeFile]] | None:
    from_env = _read_code_change_file()
    if from_env is not None:
        env_description, env_files = from_env
        return (env_description, env_files) if env_files else None
    return _capture_code_change_from_git(os.getcwd(), code_change, label, base)


def _read_code_change_file() -> tuple[str | None, list[CodeChangeFile]] | None:
    path = os.environ.get("BITFAB_CODE_CHANGE_PATH")
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as f:
            parsed = json.load(f)
        files = parsed.get("files")
        if not isinstance(files, list) or not all(isinstance(x, dict) for x in files):
            return None
        description = parsed.get("description")
        if not isinstance(description, str):
            description = None
        return description, files
    except Exception:
        return None


def _git(cwd: str, args: list[str]) -> str | None:
    return run_git(cwd, args, timeout=30)


def _cc_ref_exists(root: str, ref: str) -> bool:
    return _git(root, ["rev-parse", "--verify", f"{ref}^{{object}}"]) is not None


class CodeChangeBaseError(ValueError):
    pass


def _cc_resolve_chosen_base(root: str, chosen: str) -> tuple[str, str] | None:
    for ref in (chosen, f"origin/{chosen}"):
        if _cc_ref_exists(root, f"{ref}^{{commit}}"):
            base = (_git(root, ["merge-base", "HEAD", ref]) or "").strip()
            return (base, f"vs {chosen}") if base else None
    raise CodeChangeBaseError(
        f'code_change_base "{chosen}" names no branch or commit in this '
        'repository. Pass a branch name, such as "dev", or a commit SHA; fetch '
        "it first if it only exists on the remote."
    )


def _cc_resolve_base(
    root: str, code_change: CodeChangeType, chosen: str | None = None
) -> tuple[str, str] | None:
    if code_change == "ref":
        return _cc_resolve_chosen_base(root, chosen) if chosen else None
    if code_change == "last-branch":
        return _cc_resolve_branch_point(root)
    if code_change == "default-branch":
        return _cc_resolve_default_branch_point(root)
    return ("HEAD", "uncommitted (vs HEAD)") if _cc_ref_exists(root, "HEAD") else None


def _cc_resolve_default_branch_point(root: str) -> tuple[str, str] | None:
    default = _cc_default_branch(root)
    if not default:
        return None
    base = (_git(root, ["merge-base", "HEAD", default]) or "").strip()
    return (base, f"vs {default}") if base else None


def _cc_list_changes(root: str, base: str) -> list[tuple[str, str, str]]:
    tracked = (
        _git(
            root,
            ["diff", "--name-status", "--find-renames", "-z", base, "--", ":!.bitfab"],
        )
        or ""
    )
    untracked = (
        _git(
            root,
            ["ls-files", "--others", "--exclude-standard", "-z", "--", ":!.bitfab"],
        )
        or ""
    )
    entries = _cc_parse_name_status_z(tracked)
    entries += [("A", p, p) for p in untracked.split("\0") if p]
    return entries


_CC_MAX_BRANCH_WALK = 1000


def _cc_default_branch_candidates(root: str) -> list[str]:
    origin_head = (
        _git(root, ["rev-parse", "--abbrev-ref", "origin/HEAD"]) or ""
    ).strip()
    candidates = [
        origin_head if origin_head and origin_head != "origin/HEAD" else None,
        "origin/main",
        "origin/master",
        "main",
        "master",
    ]
    return list(dict.fromkeys(ref for ref in candidates if ref))


def _cc_default_branch(root: str) -> str | None:
    return next(
        (
            ref
            for ref in _cc_default_branch_candidates(root)
            if _cc_ref_exists(root, ref)
        ),
        None,
    )


def _cc_current_branch_refs(root: str) -> set[str]:
    branch = (_git(root, ["symbolic-ref", "--short", "-q", "HEAD"]) or "").strip()
    if not branch:
        return set()
    remotes = (_git(root, ["remote"]) or "").split()
    return {f"refs/heads/{branch}"} | {
        f"refs/remotes/{remote}/{branch}" for remote in remotes
    }


def _cc_own_branch_refs(root: str) -> set[str]:
    upstream = (
        _git(root, ["rev-parse", "--symbolic-full-name", "@{upstream}"]) or ""
    ).strip()
    own = _cc_current_branch_refs(root)
    if upstream:
        own.add(upstream)
    return own


def _cc_on_default_branch(root: str, default: str) -> bool:
    full_name = (
        _git(root, ["rev-parse", "--symbolic-full-name", default]) or ""
    ).strip()
    return bool(full_name) and full_name in _cc_current_branch_refs(root)


def _cc_branch_tips(root: str) -> dict[str, str]:
    own = _cc_own_branch_refs(root)
    listing = (
        _git(
            root,
            [
                "for-each-ref",
                "--format=%(objectname) %(refname)",
                "refs/heads",
                "refs/remotes",
            ],
        )
        or ""
    )
    tips: dict[str, str] = {}
    for line in listing.splitlines():
        sha, _, ref = line.partition(" ")
        if not ref or ref in own or ref.endswith("/HEAD"):
            continue
        tips.setdefault(
            sha, ref.removeprefix("refs/heads/").removeprefix("refs/remotes/")
        )
    return tips


def _cc_resolve_branch_point(root: str) -> tuple[str, str] | None:
    head = (_git(root, ["rev-parse", "HEAD"]) or "").strip()
    if not head:
        return None
    default = _cc_default_branch(root)
    if default and _cc_on_default_branch(root, default):
        return None
    default_base = (
        (_git(root, ["merge-base", "HEAD", default]) or "").strip() if default else ""
    )
    walk = ["rev-list", "--first-parent", f"--max-count={_CC_MAX_BRANCH_WALK}", "HEAD"]
    if default_base:
        walk.append(f"^{default_base}")
    tips = _cc_branch_tips(root)
    for sha in (_git(root, walk) or "").split()[1:]:
        if sha in tips:
            return sha, f"vs {tips[sha]}"
    if default_base and default_base != head:
        return default_base, f"vs {default}"
    return None


def _cc_blob_bytes(root: str, ref: str, path: str) -> int:
    out = _git(root, ["cat-file", "-s", f"{ref}:{path}"])
    try:
        return int(out.strip()) if out and out.strip() else 0
    except Exception:
        return 0


def _cc_working_bytes(root: str, path: str) -> int:
    try:
        return os.path.getsize(os.path.join(root, path))
    except Exception:
        return 0


def _capture_code_change_from_git(
    cwd: str,
    code_change: CodeChangeType,
    label: str | None = None,
    chosen: str | None = None,
) -> tuple[str | None, list[CodeChangeFile]] | None:
    try:
        root = _git(cwd, ["rev-parse", "--show-toplevel"])
        if not root or not root.strip():
            return None
        root = root.strip()
        resolved = _cc_resolve_base(root, code_change, chosen)
        if not resolved:
            return None
        entries = _cc_list_changes(root, resolved[0])
        if not entries:
            return None
        base, against = resolved

        files: list[CodeChangeFile] = []
        total = 0
        for status, before_path, path in entries:
            if len(files) >= _CC_MAX_FILES:
                break
            before_bytes = (
                0 if status == "A" else _cc_blob_bytes(root, base, before_path)
            )
            after_bytes = 0 if status == "D" else _cc_working_bytes(root, path)
            if before_bytes > _CC_MAX_FILE_BYTES or after_bytes > _CC_MAX_FILE_BYTES:
                continue
            before = (
                ""
                if status == "A"
                else (_git(root, ["show", f"{base}:{before_path}"]) or "")
            ).replace("\r\n", "\n")
            after = (
                "" if status == "D" else _cc_read_working_file(root, path)
            ).replace("\r\n", "\n")
            if before == after:
                continue
            size = len(before.encode("utf-8")) + len(after.encode("utf-8"))
            if (
                total + size > _CC_MAX_TOTAL_BYTES
                or _cc_looks_binary(before)
                or _cc_looks_binary(after)
            ):
                continue
            total += size
            files.append({"path": path, "before": before, "after": after})

        if not files:
            return None

        subject = _git(root, ["log", "-1", "--format=%s", "HEAD"])
        subject = subject.strip() if subject else ""
        head = (
            (label.strip() if label and label.strip() else "")
            or subject
            or "Working-tree change"
        )
        word = "file" if len(files) == 1 else "files"
        return f"{head} ({len(files)} {word} changed {against})", files
    except CodeChangeBaseError:
        raise
    except Exception:
        return None


def _cc_parse_name_status_z(raw: str) -> list[tuple[str, str, str]]:
    parts = [p for p in raw.split("\0") if p]
    out: list[tuple[str, str, str]] = []
    i = 0
    while i + 1 < len(parts):
        status = parts[i][0]
        before_path = parts[i + 1]
        i += 2
        if status in ("R", "C") and i < len(parts):
            out.append((status, before_path, parts[i]))
            i += 1
        else:
            out.append((status, before_path, before_path))
    return out


def _cc_read_working_file(root: str, path: str) -> str:
    try:
        with open(os.path.join(root, path), encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


def _cc_looks_binary(s: str) -> bool:
    return "\0" in s[:8000]


def _absorb_persisted_trace_ids(
    read_back_trace_ids: dict[str, str],
    status: dict[str, Any],
) -> set[str]:
    trace_ids = status.get("traceIds")
    if not isinstance(trace_ids, dict):
        return set()
    for trace_id, server_trace_id in trace_ids.items():
        if isinstance(server_trace_id, str):
            read_back_trace_ids[trace_id] = server_trace_id
    return set(trace_ids)


def _wait_for_replay_persistence(
    client: Bitfab,
    experiment_id: str,
    replayed_trace_ids: list[str],
    timeout: float | None = None,
    labels: dict[str, str] | None = None,
) -> dict[str, str]:
    """Block until the server has persisted every trace this run queued.

    In the normal case the verdict is local: ingestion commits a request's
    carriers before it answers, so a flush that delivered every carrier has
    already proven the traces are whole and polling only asked the server to
    repeat itself. Acks cannot settle a request that timed out client-side after
    the server committed, so anything short of fully delivered falls through to
    the server poll, which stays the authority there.

    Returns the server-assigned ``traces.id`` for each trace, keyed by
    the client-side trace id. It comes off the OTLP ingest response
    during the flush, or, for a trace that had to be polled for, off the status
    answer that found it. Empty when the server predates that field or nothing
    was delivered. A trace the server never confirms within the deadline is
    logged as a warning and left out of the result; it never raises.
    """
    if timeout is None:
        timeout = _REPLAY_PERSISTENCE_TIMEOUT_SECONDS
    release = client.http_client.release_held_spans
    if release is not None:
        release(plan_wait_slice(timeout))

    # Checked before flushing: a run whose traces never closed submitted nothing
    # to wait on, and must not emit an export request just to discover that.
    if not client.http_client.has_closed_deliveries(replayed_trace_ids):
        client.http_client.take_trace_deliveries(replayed_trace_ids)
        return {}

    from bitfab.http import flush_traces

    # A failed flush is a hint, not a verdict. It means delivery was not
    # CONFIRMED within the deadline, which is not the same as lost: the export
    # timeout can fire while requests are still in flight and the server goes on
    # to persist every one of them. Failing here failed runs whose data had
    # fully landed.
    flushed = flush_traces(timeout)

    raw_deliveries = client.http_client.take_trace_deliveries(replayed_trace_ids)
    read_back_trace_ids: dict[str, str] = {}
    for trace_id, report in raw_deliveries.items():
        if report.server_trace_id is not None:
            read_back_trace_ids[trace_id] = report.server_trace_id
    deliveries = {
        trace_id: report for trace_id, report in raw_deliveries.items() if report.closed
    }
    expected_span_counts = {
        trace_id: report.span_count for trace_id, report in deliveries.items()
    }
    if not expected_span_counts or all(
        report.delivered for report in deliveries.values()
    ):
        return read_back_trace_ids

    poll_budget = (
        max(timeout, _QUEUED_REPLAY_PERSISTENCE_TIMEOUT_SECONDS)
        if any(report.queued for report in raw_deliveries.values())
        else timeout
    )
    deadline = time.monotonic() + poll_budget
    missing = set(expected_span_counts)

    while missing:
        status = client.http_client.get_replay_status(
            experiment_id,
            expected_span_counts,
        )
        ready = _absorb_persisted_trace_ids(read_back_trace_ids, status)
        missing = set(expected_span_counts) - ready
        if not missing:
            return read_back_trace_ids
        if time.monotonic() >= deadline:
            break
        time.sleep(min(0.1, max(0.0, deadline - time.monotonic())))

    for trace_id in sorted(missing):
        logger.warning(
            _unconfirmed_replay_warning(
                (labels or {}).get(trace_id, trace_id), poll_budget, flushed
            )
        )
    return read_back_trace_ids


def _unconfirmed_replay_warning(label: str, seconds: float, flushed: bool) -> str:
    return (
        f"[bitfab] scenario run {label} could not confirm all spans reached Bitfab "
        f"within {seconds:g}s. The run continues; Bitfab will show this scenario run as "
        "capture incomplete."
        + ("" if flushed else " Some spans likely never left this process.")
    )


def _replay_label(server_item: dict[str, Any], attempt: int) -> str:
    return f"{replay_item_key(server_item)}#{attempt}"


def execute_replay_item(
    client: Bitfab,
    fn: Callable,
    **options: Any,
) -> ReplayItem:
    """Run one assigned work item against an experiment another process minted.

    The child half of ``primitive="process"``. It never starts a run: the
    parent already called ``/replay/start`` and owns the run, so this executes
    exactly the item it was handed and returns it. Delivery is confirmed here,
    in the process that produced the spans, because the parent's transport
    never sees them.
    """
    return asyncio.run(execute_replay_item_async(client, fn, **options))


async def execute_replay_item_async(
    client: Bitfab,
    fn: Callable,
    *,
    experiment_id: str | None,
    server_item: dict[str, Any],
    replayed_trace_id: str,
    attempt: int = 0,
    trace_function_key: str | None = None,
    mock: MockStrategy = "marked",
    mock_override: MockOverrideInput | list[MockOverrideInput] | None = None,
    sandboxes: list[Sandbox] | Mapping[str, SandboxSetting] | None = None,
    sandbox_modes: Mapping[str, SandboxModeSetting] | None = None,
    adapt_inputs: (
        Callable[
            [list[Any], dict[str, Any], AdaptContext], tuple[list[Any], dict[str, Any]]
        ]
        | None
    ) = None,
    db_branch: DbBranchOptions | bool | None = None,
    dry_run: bool = False,
    delivery_timeout: float | None = None,
) -> ReplayItem:
    """Run one assigned work item inside an event loop that is already running.

    The same as :func:`execute_replay_item`, for a process whose own loop runs
    the customer's code, such as a LiveKit job dispatched by ``lk agent
    simulate``.
    """
    fn, trace_function_key, auto_wrapped = _resolve_replay_fn(
        client, fn, trace_function_key
    )
    listed_sandboxes, service_settings = replay_sandbox_settings(
        getattr(client, "_sandboxes", None), sandboxes, sandbox_modes
    )
    if db_branch is None:
        db_branch = _with_postgres_sandbox(None, service_settings, listed_sandboxes)
    include_db_branch_lease = _db_branch_enabled(db_branch) and not dry_run
    client.http_client.track_trace_deliveries([replayed_trace_id])
    item, _had_error = await _process_item_async(
        client,
        server_item,
        fn,
        experiment_id,
        mock,
        adapt_inputs,
        include_db_branch_lease,
        _db_branch_settings(db_branch),
        dict_input_as_positional=auto_wrapped,
        mock_overrides=[
            *normalize_mock_overrides(mock_override),
            *client._mock_overrides,
        ],
        replayed_trace_id=replayed_trace_id,
        dry_run=dry_run,
        attempt=attempt,
        sandboxes=_sandboxes_for_replay(listed_sandboxes, service_settings),
        named_sandboxes=sandboxes_named_by_replay(sandboxes, sandbox_modes),
    )
    if not dry_run:
        try:
            delivered = await asyncio.to_thread(
                _wait_for_replay_persistence,
                client,
                experiment_id,
                [replayed_trace_id],
                delivery_timeout,
                labels={replayed_trace_id: _replay_label(server_item, attempt)},
            )
        except Exception as cause:
            logger.warning(
                "Bitfab: scenario run %s could not confirm trace delivery: %s",
                replayed_trace_id,
                cause,
            )
            delivered = {}
        read_back = delivered.get(replayed_trace_id)
        if read_back is not None:
            item["trace_id"] = read_back
    return item


def _write_replay_result_file(result: ReplayResult) -> None:
    result_path = os.environ.get("BITFAB_REPLAY_RESULT_PATH")
    if not result_path:
        return

    try:
        parent = os.path.dirname(result_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(result_path, "w", encoding="utf-8") as f:
            f.write(f"{serialize_replay_result(result)}\n")
    except Exception as exc:
        logger.warning(
            "Bitfab: failed to write the run's result to "
            "BITFAB_REPLAY_RESULT_PATH (%s): %s",
            result_path,
            exc,
        )


def _expand_replay_work(
    server_items: list[dict[str, Any]], attempts: int
) -> list[tuple[dict[str, Any], int]]:
    return [
        (server_item, attempt)
        for attempt in range(attempts)
        for server_item in server_items
    ]


def _stored_db_branch(replay_data: dict[str, Any]) -> DbBranchOptions | bool:
    if not replay_data.get("includeDbBranchLease"):
        return False
    settings = replay_data.get("dbBranchSettings") or {}
    options = DbBranchOptions()
    if settings.get("minCu") is not None:
        options["min_cu"] = settings["minCu"]
    if settings.get("maxCu") is not None:
        options["max_cu"] = settings["maxCu"]
    if settings.get("warmupSql") is not None:
        options["warmup_sql"] = settings["warmupSql"]
    return options or True


def _stop_heartbeat_then_interrupt(
    stop_heartbeat: Callable[[], None], client: Bitfab, experiment_id: str
) -> bool:
    stop_heartbeat()
    return client.http_client.interrupt_replay(experiment_id)


def _raise_if_interrupted(
    interrupted: Callable[[], bool],
    items: list[ReplayItem],
    experiment_id: str,
    experiment_url: str,
) -> None:
    if not interrupted():
        return
    message = (
        f"Experiment {experiment_id} was interrupted, so it was not completed or "
        f'graded. Resume it by passing resume="{experiment_id}" to run_scenarios, or with '
        f"bitfab-run-scenarios --resume {experiment_id}."
    )
    cause = RuntimeError(message)
    raise ScenarioRunError(
        message,
        items=items,
        experiment_id=experiment_id,
        experiment_url=experiment_url,
        cause=cause,
    ) from cause


def _resumed_replay_work(
    server_items: list[dict[str, Any]], work: list[dict[str, Any]]
) -> list[ReplayWorkItem]:
    return [(server_items[entry["itemIndex"]], entry["attempt"]) for entry in work]


def _carried_over_item(finished: dict[str, Any]) -> ReplayItem:
    original_trace_id = finished.get("originalTraceId")
    return ReplayItem(
        input=[],
        result=None,
        original_output=None,
        error=(
            "This item errored before the experiment was resumed."
            if finished.get("hasError")
            else None
        ),
        trace_error=None,
        runner_error=None,
        replay_error=None,
        duration_ms=None,
        original_duration_ms=None,
        original_tokens=None,
        original_model=None,
        ingestion_type=None,
        tokens=None,
        model=None,
        trace_id=finished.get("traceId"),
        original_trace_id=original_trace_id,
        original_span_id=None,
        source_trace_id=original_trace_id,
        source_span_id=None,
        scenario_id=finished.get("scenarioId"),
        db_snapshot_ref=None,
        db_branch_timings=None,
        attempt=int(finished.get("attempt") or 0),
        carried_over=True,
    )


def carried_over_progress_counts(
    carried_over_items: list[ReplayItem],
) -> dict[str, int]:
    errored = sum(1 for item in carried_over_items if item["error"] is not None)
    finished = len(carried_over_items)
    return {
        "started": finished,
        "completed": finished,
        "succeeded": finished - errored,
        "errored": errored,
    }


def _refuse_selection_with_resume(
    resume: str,
    *,
    limit: int | None,
    trace_ids: list[str] | None,
    scenario_ids: list[str] | None,
    dataset_id: str | None,
    dataset_ids: list[str] | None,
    attempts: int | _ConcurrencyUnset,
    only_with_assertions: bool,
    only_drafts: bool,
    category_ids: list[str] | None,
    dry_run: bool,
    experimental_selective_replay: SelectiveReplayOptions | None,
) -> None:
    passed = [
        name
        for name, given in (
            ("trace_ids", trace_ids is not None),
            ("scenario_ids", scenario_ids is not None),
            ("limit", limit is not None),
            ("dataset_id", dataset_id is not None),
            ("dataset_ids", dataset_ids is not None),
            ("attempts", not isinstance(attempts, _ConcurrencyUnset)),
            ("only_with_assertions", only_with_assertions),
            ("only_drafts", only_drafts),
            ("category_ids", category_ids is not None),
            ("dry_run", dry_run),
            (
                "experimental_selective_replay",
                experimental_selective_replay is not None,
            ),
        )
        if given
    ]
    if passed:
        raise ValueError(
            f"resume continues experiment {resume} with the traces and attempts "
            "it was started with, so it cannot be combined with "
            f"{', '.join(passed)}. Drop them, or start a new run."
        )


async def _run_replay_async(
    client: Bitfab,
    server_items: list[dict[str, Any]],
    fn: Callable,
    experiment_id: str | None,
    max_concurrency: int | None,
    mock: MockStrategy,
    adapt_inputs: (
        Callable[
            [list[Any], dict[str, Any], AdaptContext], tuple[list[Any], dict[str, Any]]
        ]
        | None
    ) = None,
    include_db_branch_lease: bool = False,
    db_branch_settings: dict[str, Any] | None = None,
    *,
    dict_input_as_positional: bool = False,
    on_item_start: Callable[[ReplayItemStartProgress], None] | None = None,
    on_item_finish: Callable[[ReplayItemFinishProgress], None] | None = None,
    mock_overrides: list[MockOverride] | None = None,
    replayed_trace_ids: list[str] | None = None,
    dry_run: bool = False,
    attempts: int = 1,
    work_items: list[ReplayWorkItem] | None = None,
    carried_over_items: list[ReplayItem] | None = None,
    experimental_selective_replay: SelectiveReplayOptions | None = None,
    sandboxes: list[Sandbox] | None = None,
    named_sandboxes: frozenset[str] = frozenset(),
) -> list[ReplayItem]:
    """Process all items concurrently using asyncio.gather."""
    _validate_max_concurrency(max_concurrency)
    semaphore = (
        asyncio.Semaphore(max_concurrency) if max_concurrency is not None else None
    )
    if work_items is None:
        work_items = _expand_replay_work(server_items, attempts)
    carried_over_items = carried_over_items or []

    # One client-side correlation id per item, tagging that item's replay spans
    # so replay() can map it to the server row id. Supplied by replay(); only
    # generated here as a fallback for direct unit-test calls.
    if replayed_trace_ids is None:
        replayed_trace_ids = [str(uuid.uuid4()) for _ in work_items]

    total = len(work_items) + len(carried_over_items)
    # Mutated only from the single event loop below, so no lock is needed.
    counts = carried_over_progress_counts(carried_over_items)

    def report_start(server_item: dict[str, Any], attempt: int) -> None:
        counts["started"] += 1
        if on_item_start is None:
            return
        original_trace_id = _original_trace_id(server_item)
        original_span_id = _original_span_id(server_item)
        try:
            on_item_start(
                ReplayItemStartProgress(
                    type="started",
                    experiment_id=experiment_id,
                    test_run_id=experiment_id,
                    started=counts["started"],
                    completed=counts["completed"],
                    total=total,
                    succeeded=counts["succeeded"],
                    errored=counts["errored"],
                    item={
                        "original_trace_id": original_trace_id,
                        "original_span_id": original_span_id,
                        "source_trace_id": original_trace_id,
                        "source_span_id": original_span_id,
                        "scenario_id": server_item.get("scenarioId"),
                        "attempt": attempt,
                    },
                )
            )
        except Exception:
            logger.debug("Bitfab: on_item_start callback raised", exc_info=True)

    from bitfab.http import flush_traces

    # Flush an item's trace the moment it finishes, so its server traces.id is
    # read back off the ingest response and surfaced on the item as it settles,
    # instead of waiting for the end-of-run barrier. Waiting until the end is
    # worst at low concurrency: each trace is closed and ready when its item
    # finishes, but nothing fills a batch to force an export, so ready ids sit in
    # the queue for the whole run. Coalesced so a burst of concurrent finishes
    # shares one flush: while a flush runs, later finishers set ``pending`` and
    # await the same task, which loops once more to cover them.
    flush_state: dict[str, Any] = {"pending": False, "task": None}

    async def flush_finished_item_trace() -> None:
        flush_state["pending"] = True
        if flush_state["task"] is None:

            async def _run() -> None:
                try:
                    while flush_state["pending"]:
                        flush_state["pending"] = False
                        await asyncio.to_thread(
                            flush_traces, _REPLAY_PERSISTENCE_TIMEOUT_SECONDS
                        )
                finally:
                    flush_state["task"] = None

            flush_state["task"] = asyncio.ensure_future(_run())
        await flush_state["task"]

    async def report_finish(
        settled_item: ReplayItem,
        had_error: bool,
        replayed_trace_id: str,
        attempt: int,
    ) -> None:
        # Deliver this item's trace now, then read its server id back off the
        # ingest response. A flush failure never crashes the run: the id degrades
        # to None and the end-of-run barrier stays the authority on persistence.
        try:
            await flush_finished_item_trace()
            server_trace_id = client.http_client.peek_server_trace_id(replayed_trace_id)
        except Exception:
            logger.debug("Bitfab: per-item flush failed", exc_info=True)
            server_trace_id = None
        if server_trace_id is not None:
            settled_item["trace_id"] = server_trace_id
        # No await from here to the emit, so each event's running totals stay a
        # consistent snapshot even when items flush concurrently.
        counts["completed"] += 1
        if had_error:
            counts["errored"] += 1
        else:
            counts["succeeded"] += 1
        if on_item_finish is not None:
            try:
                on_item_finish(
                    ReplayItemFinishProgress(
                        experiment_id=experiment_id,
                        test_run_id=experiment_id,
                        completed=counts["completed"],
                        total=total,
                        succeeded=counts["succeeded"],
                        errored=counts["errored"],
                        # The server's assigned traces.id, read back off the
                        # ingest response and surfaced as this item finishes. None
                        # only if the per-item flush could not confirm delivery in
                        # time; the end-of-run barrier then fills the returned
                        # ReplayItem. original_trace_id is the historical trace, so
                        # a UI can identify what settled; source_* are its
                        # deprecated aliases.
                        item=ReplayProgressItem(
                            trace_id=settled_item.get("trace_id"),
                            original_trace_id=settled_item.get("original_trace_id"),
                            original_span_id=settled_item.get("original_span_id"),
                            source_trace_id=settled_item.get("original_trace_id"),
                            source_span_id=settled_item.get("original_span_id"),
                            scenario_id=settled_item.get("scenario_id"),
                            input=settled_item["input"],
                            result=settled_item.get("result"),
                            original_output=settled_item["original_output"],
                            error=settled_item["error"],
                            trace_error=settled_item.get("trace_error"),
                            runner_error=settled_item.get("runner_error"),
                            replay_error=settled_item.get("replay_error"),
                            duration_ms=settled_item.get("duration_ms"),
                            original_duration_ms=settled_item.get(
                                "original_duration_ms"
                            ),
                            original_tokens=settled_item.get("original_tokens"),
                            original_model=settled_item.get("original_model"),
                            ingestion_type=settled_item.get("ingestion_type"),
                            tokens=settled_item.get("tokens"),
                            model=settled_item.get("model"),
                            db_snapshot_ref=settled_item.get("db_snapshot_ref"),
                            db_branch_timings=settled_item.get("db_branch_timings"),
                            attempt=attempt,
                            **(
                                {"selective_replay": settled_item["selective_replay"]}
                                if "selective_replay" in settled_item
                                else {}
                            ),
                        ),
                    )
                )
            except Exception:
                # Progress UI must never crash the replay run.
                logger.debug("Bitfab: on_item_finish callback raised", exc_info=True)

    async def process_with_limit(
        server_item: dict[str, Any],
        attempt: int,
        replayed_trace_id: str,
    ) -> tuple[ReplayItem, bool]:
        # The whole per-item pipeline (start, run, flush, report) runs under the
        # concurrency limit, so the flush and its emit stay serialized with the
        # rest of the item exactly as the other SDKs do: an item's finish is fully
        # reported before the next item under a limit of one begins.
        async def run_one() -> tuple[ReplayItem, bool]:
            report_start(server_item, attempt)
            result = await _process_item_async(
                client,
                server_item,
                fn,
                experiment_id,
                mock,
                adapt_inputs,
                include_db_branch_lease,
                db_branch_settings,
                dict_input_as_positional=dict_input_as_positional,
                mock_overrides=mock_overrides,
                replayed_trace_id=replayed_trace_id,
                dry_run=dry_run,
                attempt=attempt,
                experimental_selective_replay=experimental_selective_replay,
                sandboxes=sandboxes,
                named_sandboxes=named_sandboxes,
            )
            await report_finish(result[0], result[1], replayed_trace_id, attempt)
            return result

        if semaphore:
            async with semaphore:
                return await run_one()
        return await run_one()

    results = await asyncio.gather(
        *(
            process_with_limit(item, attempt, tid)
            for (item, attempt), tid in zip(work_items, replayed_trace_ids)
        )
    )
    return [item for item, _ in results]


async def _process_item_async(
    client: Bitfab,
    server_item: dict[str, Any],
    fn: Callable,
    experiment_id: str | None,
    mock: MockStrategy,
    adapt_inputs: (
        Callable[
            [list[Any], dict[str, Any], AdaptContext], tuple[list[Any], dict[str, Any]]
        ]
        | None
    ) = None,
    include_db_branch_lease: bool = False,
    db_branch_settings: dict[str, Any] | None = None,
    *,
    dict_input_as_positional: bool = False,
    mock_overrides: list[MockOverride] | None = None,
    replayed_trace_id: str | None = None,
    dry_run: bool = False,
    attempt: int = 0,
    experimental_selective_replay: SelectiveReplayOptions | None = None,
    sandboxes: list[Sandbox] | None = None,
    named_sandboxes: frozenset[str] = frozenset(),
) -> tuple[ReplayItem, bool]:
    """Fetch span data and execute a single scenario run.

    Any error while fetching the span, building the mock tree, or
    deserializing inputs is captured on the returned item's ``error`` field
    rather than propagated, so one bad trace never aborts the whole
    run (mirrors the TypeScript SDK's per-item ``try/catch``).
    """
    metrics: dict[str, Any] | None = None
    # The server resolves a Neon preview branch per item during /replay/start
    # (only when include_db_branch_lease was sent). Release it in ``finally`` so
    # any throw (fetch, mock-tree build, or the customer fn) frees the Neon
    # resource. Items whose source trace had no snapshot ref arrive without a
    # lease (``get_current_replay_branch()`` returns None), so the app uses its
    # normal DB path. Unsafe calls on that path still require replay mocking.
    lease = server_item.get("dbBranchLease") if include_db_branch_lease else None
    # A resolve that was ATTEMPTED and failed is different: the caller asked for
    # a branch, so running their function against live data would produce a
    # result that looks valid and is not. Fail the item instead, loudly.
    lease_error = (
        server_item.get("dbBranchLeaseError") if include_db_branch_lease else None
    )
    db_snapshot_ref = server_item.get("dbSnapshotRef")
    # Reported whichever way the resolve went, so it is tracked separately from
    # both the lease and the error rather than hanging off either.
    db_branch_timings = (
        server_item.get("dbBranchTimings") if include_db_branch_lease else None
    )
    original_trace_id = _original_trace_id(server_item)
    original_span_id = _original_span_id(server_item)
    scenario_id = server_item.get("scenarioId")
    try:
        selective = (
            SelectiveReplayRuntime(
                server_item.get("selectiveReplayPlan"), experimental_selective_replay
            )
            if experimental_selective_replay is not None
            else None
        )
        from_scenario = sandboxes_for_scenario(
            sandboxes, server_item.get("sandboxModes"), named_sandboxes, scenario_id
        )
        sandboxes = from_scenario.sandboxes
        if POSTGRES_SANDBOX_NAME in from_scenario.names and not dry_run:
            include_db_branch_lease = True

        def chosen_by_for(
            recording: dict[str, Any] | None,
        ) -> Callable[[Sandbox], str]:
            return lambda sandbox: sandbox_chooser(
                sandbox,
                named_by_replay=named_sandboxes,
                named_by_scenario=from_scenario.names,
                sandbox_recording=recording,
                client_sandboxes=getattr(client, "_sandboxes", None),
            )

        if include_db_branch_lease and not lease and not lease_error:
            if original_trace_id is None:
                raise DbBranchRunnerError(
                    "scenario_has_no_snapshot",
                    f"Scenario {scenario_id} has no trace, so there is no "
                    "database state to restore. Run it without db_branch.",
                    None,
                )
            try:
                resolved = await asyncio.to_thread(
                    client.http_client.resolve_db_branch_lease,
                    experiment_id,
                    original_trace_id,
                    db_branch_settings,
                    attempt,
                )
            except Exception as cause:
                raise DbBranchRunnerError(
                    "lease_request_failed",
                    f"Bitfab could not request the database branch: {cause}",
                    original_trace_id,
                    cause=cause,
                ) from cause
            lease = resolved.get("lease")
            lease_error = resolved.get("leaseError")
            db_snapshot_ref = resolved.get("dbSnapshotRef") or db_snapshot_ref
            db_branch_timings = resolved.get("timings") or db_branch_timings

        if lease_error:
            raise DbBranchRunnerError(
                str(lease_error.get("code")),
                str(lease_error.get("message")),
                original_trace_id,
            )

        metrics = _extract_server_item_metrics(server_item)
        has_overrides = bool(mock_overrides)
        if original_span_id is None:
            return await _execute_traceless_item_async(
                client,
                server_item,
                fn,
                experiment_id,
                mock,
                metrics,
                scenario_id=scenario_id,
                adapt_inputs=adapt_inputs,
                has_overrides=has_overrides,
                mock_overrides=mock_overrides,
                db_snapshot_ref=db_snapshot_ref,
                db_branch_lease=lease,
                db_branch_timings=db_branch_timings,
                dict_input_as_positional=dict_input_as_positional,
                replayed_trace_id=replayed_trace_id,
                dry_run=dry_run,
                attempt=attempt,
                sandboxes=sandboxes,
                chosen_by=chosen_by_for(None),
            )
        span = await asyncio.to_thread(
            client.http_client.get_span_raw,
            original_span_id,
            replay_view=True,
        )
        item_data = _with_inline_input(_extract_span_data(span), server_item)
        sandboxes = sandboxes_for_trace(
            sandboxes,
            item_data.get("sandboxRecording"),
            named_sandboxes | from_scenario.names,
        )
        refuse_unrecorded_modes(item_data.get("sandboxRecording"), sandboxes)

        # Fetch the span tree whenever it's needed: the "all"/"marked" base
        # strategies read recorded outputs from it, and overrides need it both
        # to resolve each node's source_span_id and to gate the per-(key, name)
        # call counter, so overrides can fire even under mock="none".
        #
        # Only "all" fetches outputs inline: when every span is mocked, one
        # bulk tree is cheaper than N lazy fetches, even when overrides exist.
        # Non-"all" runs that need a tree ("marked", or "none" with overrides)
        # fetch it payload-free and pull only the few outputs they mock, lazily.
        include_outputs = mock == "all"
        mock_tree: dict[str, dict[str, Any]] | None = None
        tree_root: dict[str, Any] | None = None
        mock_tree_has_variants = False
        fetch_span_output: Callable[[str], Any] | None = None
        fetch_span_input: Callable[[str], Any] | None = None
        if selective is None and (mock == "all" or mock == "marked" or has_overrides):
            try:
                tree = await asyncio.to_thread(
                    client.http_client.get_span_tree,
                    original_span_id,
                    include_outputs,
                    False,
                )
                tree_root = tree.get("root") or {}
                mock_tree = MATCHER.build_index(tree_root)
                mock_tree_has_variants = MATCHER.records_variants(
                    tree.get("root") or {}
                )
            except Exception:
                if mock != "marked" or has_overrides:
                    raise
                # Keep an active empty tree so the root can still run, while
                # any marked child fails closed at its call site.
                mock_tree = {}
            # A memoized lazy fetcher is present only when outputs were NOT
            # fetched inline: its presence signals the mock path to fetch each
            # mocked span's recorded output on demand. Nodes that still carried
            # an inline output (older servers) are used directly, no fetch.
            fetchers = _make_span_fetchers(client)
            fetch_span_input = fetchers.first_input
            if mock_tree is not None and not include_outputs:
                fetch_span_output = fetchers.output

        adapt_ctx = _adapt_context(server_item)

        return await _execute_item_async(
            item_data,
            fn,
            experiment_id,
            span["id"],
            metrics,
            input_source_trace_id=span.get("traceId") or span.get("externalTraceId"),
            mock_strategy=mock,
            mock_tree=mock_tree,
            mock_tree_has_variants=mock_tree_has_variants,
            adapt_inputs=adapt_inputs,
            adapt_ctx=adapt_ctx,
            db_snapshot_ref=db_snapshot_ref,
            db_branch_lease=lease,
            db_branch_timings=db_branch_timings,
            source_bitfab_trace_id=original_trace_id,
            replay_scenario_id=scenario_id,
            dict_input_as_positional=dict_input_as_positional,
            mock_overrides=mock_overrides,
            fetch_span_output=fetch_span_output,
            fetch_span_input=fetch_span_input,
            replayed_trace_id=replayed_trace_id,
            dry_run=dry_run,
            attempt=attempt,
            selective_replay=selective,
            sandboxes=sandboxes,
            chosen_by=chosen_by_for(item_data.get("sandboxRecording")),
            trace_started_at=span.get("startedAt"),
            load_recorded_spans=_recorded_span_loader(
                client, original_span_id, tree_root
            ),
            client=client,
        )
    except Exception as e:
        logger.warning(
            f"Scenario run for {_item_subject(server_item)} failed before execution: {e}"
        )
        failed_item = ReplayItem(
            input=[],
            result=None,
            original_output=None,
            error=_replay_item_error_message(e),
            trace_error=None,
            runner_error=e,
            replay_error=e,
            duration_ms=None,
            original_duration_ms=metrics.get("original_duration_ms")
            if metrics
            else None,
            original_tokens=metrics.get("original_tokens") if metrics else None,
            original_model=metrics.get("original_model") if metrics else None,
            ingestion_type=metrics.get("ingestion_type") if metrics else None,
            tokens=metrics.get("tokens") if metrics else None,
            model=metrics.get("original_model") if metrics else None,
            trace_id=None,
            original_trace_id=original_trace_id,
            original_span_id=original_span_id,
            # Deprecated aliases for original_trace_id/original_span_id.
            source_trace_id=original_trace_id,
            source_span_id=original_span_id,
            scenario_id=scenario_id,
            db_snapshot_ref=db_snapshot_ref,
            db_branch_timings=db_branch_timings,
            attempt=attempt,
            carried_over=False,
        )
        return failed_item, True
    finally:
        if lease:
            await _release_lease(client, lease)


def _item_subject(server_item: dict[str, Any]) -> str:
    original_span_id = _original_span_id(server_item)
    if original_span_id is not None:
        return f"span {original_span_id}"
    return f"scenario {server_item.get('scenarioId')}"


def _adapt_context(server_item: dict[str, Any]) -> AdaptContext:
    original_trace_id = _original_trace_id(server_item)
    original_span_id = _original_span_id(server_item)
    original_metadata = server_item.get("originalMetadata")
    return {
        "original_trace_id": original_trace_id,
        "original_span_id": original_span_id,
        "scenario_id": server_item.get("scenarioId"),
        "source_trace_id": original_trace_id,
        "source_span_id": original_span_id,
        "metadata": dict(original_metadata)
        if isinstance(original_metadata, dict)
        else {},
    }


_TYPED_FROM_ANNOTATIONS = "typedFromAnnotations"


def _with_inline_input(
    item_data: dict[str, Any], server_item: dict[str, Any]
) -> dict[str, Any]:
    if "input" not in server_item:
        return item_data
    input_meta = server_item.get("inputMeta")
    return {
        **item_data,
        "input": server_item["input"],
        "inputMeta": input_meta,
        "inputSerialized": None,
        _TYPED_FROM_ANNOTATIONS: server_item.get("isSeeded") is True
        and not input_meta_has_recorded_types(input_meta),
    }


def _traceless_mock_error(scenario_id: str | None) -> ValueError:
    return ValueError(
        f"Scenario {scenario_id} has no recorded trace to mock from, so it "
        'cannot run with mock="all" or mock overrides. Run it with '
        'mock="marked" or mock="none".'
    )


async def _execute_traceless_item_async(
    client: Bitfab,
    server_item: dict[str, Any],
    fn: Callable,
    experiment_id: str | None,
    mock: MockStrategy,
    metrics: dict[str, Any],
    *,
    scenario_id: str | None,
    adapt_inputs: (
        Callable[
            [list[Any], dict[str, Any], AdaptContext], tuple[list[Any], dict[str, Any]]
        ]
        | None
    ),
    has_overrides: bool,
    mock_overrides: list[MockOverride] | None,
    db_snapshot_ref: dict[str, Any] | None,
    db_branch_lease: dict[str, Any] | None,
    db_branch_timings: dict[str, Any] | None,
    dict_input_as_positional: bool,
    replayed_trace_id: str | None,
    dry_run: bool,
    attempt: int,
    sandboxes: list[Sandbox] | None,
    chosen_by: Callable[[Sandbox], str] | None = None,
) -> tuple[ReplayItem, bool]:
    if mock == "all" or has_overrides:
        raise _traceless_mock_error(scenario_id)
    item_data = _with_inline_input(
        {"input": None, "output": None, "integrationFixtures": {}}, server_item
    )
    return await _execute_item_async(
        item_data,
        fn,
        experiment_id,
        None,
        metrics,
        mock_strategy=mock,
        mock_tree={} if mock == "marked" else None,
        adapt_inputs=adapt_inputs,
        adapt_ctx=_adapt_context(server_item),
        db_snapshot_ref=db_snapshot_ref,
        db_branch_lease=db_branch_lease,
        db_branch_timings=db_branch_timings,
        replay_scenario_id=scenario_id,
        dict_input_as_positional=dict_input_as_positional,
        mock_overrides=mock_overrides,
        replayed_trace_id=replayed_trace_id,
        dry_run=dry_run,
        attempt=attempt,
        sandboxes=sandboxes,
        chosen_by=chosen_by,
        client=client,
    )


async def _release_lease(client: Bitfab, lease: dict[str, Any]) -> None:
    """Delete the per-item Neon preview branch. Best-effort: a failure is
    logged but never raised: the server-side TTL janitor reaps orphans.
    """
    neon_branch_id = lease.get("neonBranchId")
    if not neon_branch_id:
        return
    try:
        await asyncio.to_thread(
            client.http_client.release_db_branch_lease, neon_branch_id
        )
    except Exception as e:
        logger.warning(
            f"Bitfab: failed to release DB branch {neon_branch_id} "
            f"(TTL janitor will catch it): {e}"
        )


def _extract_server_item_metrics(
    server_item: dict[str, Any],
) -> dict[str, Any]:
    """Pull the original trace's duration / tokens / model from the start item.

    Falls back to the unprefixed keys a server that predates the rename sends.
    ``tokens`` stays None here: it is the NEW run's, filled in by
    ``run_scenarios()`` from the run-completion response once the spans are
    aggregated server-side.
    """
    return {
        "original_duration_ms": server_item.get("originalDurationMs")
        if server_item.get("originalDurationMs") is not None
        else server_item.get("durationMs"),
        "original_tokens": server_item.get("originalTokens")
        if server_item.get("originalTokens") is not None
        else server_item.get("tokens"),
        "original_model": server_item.get("originalModel")
        if server_item.get("originalModel") is not None
        else server_item.get("model"),
        "ingestion_type": server_item.get("ingestionType"),
        "tokens": None,
    }


def _extract_span_data(span: dict[str, Any]) -> dict[str, Any]:
    """Extract input/output data and span options from a span's rawData."""
    raw_data = span.get("rawData") or {}
    span_data = raw_data.get("span_data") or {}

    return {
        "input": span_data.get("input"),
        "output": span_data.get("output"),
        "inputMeta": span_data.get("input_meta"),
        "inputSerialized": span_data.get("input_serialized"),
        "outputSerialized": span_data.get("output_serialized"),
        "integrationFixtures": extract_integration_fixtures(span_data),
        "sandboxRecording": sandbox_recording_of(span_data.get("contexts")),
    }


def _deserialize_span_output(span: dict[str, Any]) -> Any:
    """Deserialize the recorded output from a fetched span's rawData.

    Mirrors the inline deserialization the base ``mock`` path applies to a mock
    tree entry: use the serialized ``{json, meta}`` form when present, otherwise
    the raw JSON-safe output. Fetching a span this way produces the same value
    the eager tree would have carried inline, so lazy and inline resolution
    agree.
    """
    raw_data = span.get("rawData") or {}
    span_data = raw_data.get("span_data") or {}
    output_meta = span_data.get("output_meta")
    if output_meta is not None:
        return restore_output(span_data.get("output"), output_meta)
    output_serialized = span_data.get("output_serialized")
    if (
        output_serialized
        and isinstance(output_serialized, dict)
        and "meta" in output_serialized
    ):
        with contextlib.suppress(Exception):
            return deserialize_value(output_serialized)
    return span_data.get("output")


def _first_recorded_input(span: dict[str, Any]) -> Any:
    inputs, kwargs = _deserialize_inputs(
        _extract_span_data(span), dict_input_as_positional=True
    )
    return inputs[0] if inputs else kwargs or None


@dataclass(frozen=True)
class SpanFetchers:
    output: Callable[[str], Any]
    first_input: Callable[[str], Any]


def _make_span_fetchers(client: Bitfab) -> SpanFetchers:
    spans: dict[str, dict[str, Any]] = {}
    outputs: dict[str, Any] = {}

    def fetch_span(span_id: str) -> dict[str, Any]:
        if span_id not in spans:
            spans[span_id] = client.http_client.get_span_raw(span_id, replay_view=True)
        return spans[span_id]

    def fetch_output(span_id: str) -> Any:
        if span_id not in outputs:
            outputs[span_id] = _deserialize_span_output(fetch_span(span_id))
        return outputs[span_id]

    def fetch_first_input(span_id: str) -> Any:
        return _first_recorded_input(fetch_span(span_id))

    return SpanFetchers(output=fetch_output, first_input=fetch_first_input)


FAILED_ITEMS_SHOWN = 5


def _warn_failed_items(items: list[ReplayItem]) -> None:
    finished = [item for item in items if not item.get("carried_over")]
    failed = [item for item in finished if item["error"] is not None]
    if not failed:
        return
    lines = [
        f"  {_failed_item_label(item)}: {item['error']}"
        for item in failed[:FAILED_ITEMS_SHOWN]
    ]
    if len(failed) > FAILED_ITEMS_SHOWN:
        lines.append(
            f"  and {len(failed) - FAILED_ITEMS_SHOWN} more, each with its error "
            "in the result's items"
        )
    logger.warning(
        "\n".join(
            [
                f"Bitfab: {len(failed)} of {len(finished)} scenario runs failed:",
                *lines,
            ]
        )
    )


def _failed_item_label(item: ReplayItem) -> str:
    original_trace_id = item.get("original_trace_id")
    source = (
        f"trace {original_trace_id}"
        if original_trace_id
        else f"scenario {item.get('scenario_id')}"
    )
    attempt = item.get("attempt") or 0
    return f"{source} (attempt {attempt + 1})" if attempt > 0 else source


BUILT_IN_SANDBOX_NAMES = frozenset(
    {
        GMAIL_SANDBOX_NAME,
        GITHUB_SANDBOX_NAME,
        SLACK_SANDBOX_NAME,
        LINEAR_SANDBOX_NAME,
        JIRA_SANDBOX_NAME,
        NOTION_SANDBOX_NAME,
        POSTGRES_SANDBOX_NAME,
        DATETIME_SANDBOX_NAME,
    }
)


def _warn_custom_sandboxes_that_answered_nothing(session: SandboxSession) -> None:
    for name in session.unanswered_sandboxes():
        if name in BUILT_IN_SANDBOX_NAMES:
            continue
        warn_once(
            f"custom-sandbox-answered-nothing:{name}",
            f"the {name} sandbox answered no calls in this scenario run, so any "
            f"call it was meant to answer ran for real. Beneath a trace() root "
            f"every node's trace_function_key is the root's key and the step's "
            f"own name is in span_name, so a match written for span() "
            f"(node.trace_function_key.startswith(...)) matches nothing there: "
            f"match on node.span_name instead.",
        )


def _sandbox_session(
    sandboxes: list[Sandbox],
    client: Any,
    fixtures: dict[str, Any],
    original_trace_id: str | None,
    trace_started_at: str | None,
    attempt: int,
    load_recorded_spans: Callable[
        [str | Callable[[str], bool] | None], list[RecordedSpan]
    ],
    store: SandboxStoreBinding | None = None,
    sandbox_recording: dict[str, Any] | None = None,
    chosen_by: Callable[[Sandbox], str] | None = None,
) -> SandboxSession:
    def make_start_ctx(sandbox: Sandbox) -> SandboxStartCtx:
        return SandboxStartCtx(
            name=sandbox.name,
            original_trace_id=original_trace_id,
            trace_started_at=trace_started_at,
            attempt=attempt,
            recorded_state=fixtures.get(f"{SANDBOX_FIXTURE_PREFIX}{sandbox.name}"),
            load_recorded_spans=load_recorded_spans,
            recorded_modes=recorded_modes_of(sandbox_recording, sandbox),
        )

    return SandboxSession(
        sandboxes=sandboxes,
        client=client,
        make_start_ctx=make_start_ctx,
        trace_started_at=trace_started_at,
        store=store,
        chosen_by=chosen_by,
    )


def _with_postgres_live_sandbox(
    sandboxes: list[Sandbox] | None, lease: dict[str, Any] | None
) -> list[Sandbox] | None:
    if not lease:
        return sandboxes
    install_postgres_interception()
    return [
        *(s for s in sandboxes or [] if s.name != POSTGRES_SANDBOX_NAME),
        postgres_live_sandbox(lease),
    ]


def _sandbox_store_binding(
    client: Any, start_from: str | None, scenario_id: str | None, save_to: str
) -> SandboxStoreBinding | None:
    if client is None or (start_from is None and scenario_id is None):
        return None

    def read(sandbox: str) -> dict[str, Any] | None:
        return read_sandbox_store_state(
            client.http_client, sandbox, start_from, scenario_id=scenario_id
        )

    def write(states: dict[str, Any]) -> Any:
        return write_sandbox_stores(client.http_client, save_to, states)

    def read_saved(sandbox: str) -> dict[str, Any] | None:
        return read_saved_sandbox_state(
            client.http_client, sandbox, start_from, scenario_id
        )

    return SandboxStoreBinding(read=read, write=write, read_saved=read_saved)


def _tree_nodes(root: dict[str, Any]) -> list[dict[str, Any]]:
    nodes: list[dict[str, Any]] = []
    pending = list(reversed(root.get("children") or []))
    while pending:
        node = pending.pop()
        nodes.append(node)
        pending.extend(reversed(node.get("children") or []))
    return nodes


def _node_span_name(node: dict[str, Any]) -> str:
    return str(node.get("spanName") or node.get("traceFunctionKey") or "")


def _recorded_span(client: Bitfab, node: dict[str, Any]) -> RecordedSpan | None:
    span_id = span_id_of_tree_node(node)
    if not span_id:
        return None
    raw = client.http_client.get_span_raw(span_id, replay_view=True)
    span_data = (raw.get("rawData") or {}).get("span_data") or {}
    restored = restore_inputs(span_data.get("input"), span_data.get("input_meta"))
    return RecordedSpan(
        span_name=_node_span_name(node),
        trace_function_key=node.get("traceFunctionKey"),
        input=(restored[1] or restored[0]) if restored else span_data.get("input"),
        output=_deserialize_span_output(raw),
    )


def _recorded_span_loader(
    client: Bitfab, original_span_id: str | None, tree_root: dict[str, Any] | None
) -> Callable[[str | Callable[[str], bool] | None], list[RecordedSpan]]:
    lock = threading.Lock()
    tree: list[list[dict[str, Any]]] = []
    fetched: dict[str, RecordedSpan | None] = {}

    def nodes() -> list[dict[str, Any]]:
        if not tree:
            root = tree_root
            if root is None and original_span_id:
                root = (
                    client.http_client.get_span_tree(
                        original_span_id, False, False
                    ).get("root")
                    or {}
                )
            tree.append(_tree_nodes(root or {}))
        return tree[0]

    def load(name: str | Callable[[str], bool] | None) -> list[RecordedSpan]:
        with lock:
            wanted = [
                node
                for node in nodes()
                if name is None
                or (
                    name(_node_span_name(node))
                    if callable(name)
                    else _node_span_name(node) == name
                )
            ]
            spans: list[RecordedSpan] = []
            for node in wanted:
                key = span_id_of_tree_node(node) or ""
                if key not in fetched:
                    fetched[key] = _recorded_span(client, node)
                if fetched[key] is not None:
                    spans.append(fetched[key])
            return spans

    return load


def _item_error_message(
    item_error: BaseException | None,
    fn_error: BaseException | None,
    fn: Callable,
    args: Sequence[Any],
    kwargs: Mapping[str, Any],
) -> str | None:
    if item_error is None:
        return None
    message = describe_error(item_error)
    if fn_error is None:
        return message
    hint = recorded_placeholder_hint(fn, args, kwargs)
    return message if hint is None else f"{message} ({hint})"


async def _execute_item_async(
    item: dict[str, Any],
    fn: Callable,
    experiment_id: str | None,
    input_source_span_id: str | None = None,
    metrics: dict[str, Any] | None = None,
    input_source_trace_id: str | None = None,
    mock_strategy: MockStrategy = "marked",
    mock_tree: dict[str, dict[str, Any]] | None = None,
    mock_tree_has_variants: bool = False,
    adapt_inputs: (
        Callable[
            [list[Any], dict[str, Any], AdaptContext], tuple[list[Any], dict[str, Any]]
        ]
        | None
    ) = None,
    adapt_ctx: AdaptContext | None = None,
    db_snapshot_ref: dict[str, Any] | None = None,
    db_branch_lease: dict[str, Any] | None = None,
    db_branch_timings: dict[str, Any] | None = None,
    source_bitfab_trace_id: str | None = None,
    replay_scenario_id: str | None = None,
    dict_input_as_positional: bool = False,
    mock_overrides: list[MockOverride] | None = None,
    fetch_span_output: Callable[[str], Any] | None = None,
    fetch_span_input: Callable[[str], Any] | None = None,
    replayed_trace_id: str | None = None,
    dry_run: bool = False,
    attempt: int = 0,
    selective_replay: SelectiveReplayRuntime | None = None,
    sandboxes: list[Sandbox] | None = None,
    chosen_by: Callable[[Sandbox], str] | None = None,
    trace_started_at: str | None = None,
    load_recorded_spans: Callable[
        [str | Callable[[str], bool] | None], list[RecordedSpan]
    ]
    | None = None,
    client: Any = None,
) -> tuple[ReplayItem, bool]:
    """Execute a single scenario run: deserialize inputs, call fn with the run's context.

    Sets the scenario run context so the existing @span decorator picks up
    experiment_id, input_source_span_id, and input_source_trace_id, then calls fn
    through its full decorator chain.

    Returns:
        Tuple of (ReplayItem, had_error)
    """
    args, kwargs = _deserialize_inputs(
        item, dict_input_as_positional=dict_input_as_positional
    )

    fn_result = None
    fn_error: BaseException | None = None
    replay_error: BaseException | None = None
    replay_duration_ms: int | None = None
    replay_started: float | None = None

    # Client-side correlation id that tags this item's replay spans so the
    # server can echo back the row id it minted (resolved in replay()'s
    # complete-replay loop). Supplied by the caller; only generated here as a
    # fallback for direct unit-test calls. Never surfaced as the item's trace_id.
    replayed_trace_id = replayed_trace_id or str(uuid.uuid4())
    replay_ctx: dict[str, Any] = {
        "experiment_id": experiment_id,
        "trace_id": replayed_trace_id,
        "replay_attempt": attempt,
    }
    if selective_replay is not None:
        replay_ctx["selective_replay"] = selective_replay
    if input_source_span_id is not None:
        replay_ctx["input_source_span_id"] = input_source_span_id
    if input_source_trace_id is not None:
        replay_ctx["input_source_trace_id"] = input_source_trace_id
    if replay_scenario_id is not None:
        replay_ctx["replay_scenario_id"] = replay_scenario_id
    if item.get("integrationFixtures"):
        replay_ctx[INTEGRATION_FIXTURES_KEY] = item["integrationFixtures"]
    # The mock context is active when either the base strategy needs a tree
    # ("all"/"marked") or overrides are present. Overrides can fire under
    # mock="none" with no recorded tree, so the tree defaults to an empty dict
    # to keep the counter and lookup paths uniform.
    has_overrides = bool(mock_overrides)
    if mock_tree is not None or has_overrides:
        replay_ctx["mock_tree"] = mock_tree if mock_tree is not None else {}
        replay_ctx["mock_strategy"] = mock_strategy
        replay_ctx["call_counters"] = {}
        replay_ctx["mock_tree_has_variants"] = mock_tree_has_variants
        if has_overrides:
            replay_ctx["mock_overrides"] = mock_overrides
        # The memoized lazy output fetcher (payload-free tree path). Its
        # presence signals the mock path to fetch a mocked span's recorded
        # output on demand; absent under eager mock="all".
        if fetch_span_output is not None:
            replay_ctx["fetch_span_output"] = fetch_span_output
        if fetch_span_input is not None:
            replay_ctx["fetch_span_input"] = fetch_span_input
    # The per-trace DB branch (resolved server-side) and the Bitfab trace ID it
    # belongs to ride on the context so ReplayBranch can read them inside fn.
    # ReplayBranch sets "db_snapshot_accessed" on this context the first time
    # customer code actually obtains the branch URL (via the database_url
    # property). It is reported on the trace completion inside
    # db_snapshot_usage so the server can distinguish "branch was
    # provisioned and exposed" from "branch URL was actually consumed". Only an
    # explicit database_url read may set it. A path that hands the URL over by
    # other means (e.g. a process-isolated runner writing an env overlay) must
    # leave it alone: setting it there would make every such replay report
    # accessed for free, and the flag would stop separating "branch was used"
    # from "branch was offered".
    if db_branch_lease is not None:
        replay_ctx["db_branch_lease"] = db_branch_lease
    # Kept off ReplayBranch: customer code reads that mid-replay to reach the
    # branch, and provisioning latency is a property of the run, not of the
    # connection. It rides the context only to be echoed on the completion.
    if db_branch_timings is not None:
        replay_ctx["db_branch_timings"] = db_branch_timings
    if source_bitfab_trace_id is not None:
        replay_ctx["source_bitfab_trace_id"] = source_bitfab_trace_id
    sandboxes = _with_postgres_live_sandbox(sandboxes, db_branch_lease)
    install_service_hooks_for_sandboxes(sandboxes)
    if sandboxes:
        replay_ctx[SANDBOX_SESSION_KEY] = _sandbox_session(
            sandboxes,
            client,
            item.get("integrationFixtures") or {},
            source_bitfab_trace_id,
            trace_started_at,
            attempt,
            load_recorded_spans or (lambda _name: []),
            _sandbox_store_binding(
                client, source_bitfab_trace_id, replay_scenario_id, replayed_trace_id
            ),
            item.get("sandboxRecording"),
            chosen_by,
        )
    token = _replay_context.set(replay_ctx)
    running = contextlib.ExitStack()
    thread_propagation.carry_replay_context()
    running.enter_context(replay_item_running(sandboxes, client))
    try:
        # Reshape recorded inputs onto the current signature when an adapter is
        # supplied. Inside the try so a raising adapter surfaces on this item's
        # error instead of crashing the gather; args is reported on the item.
        try:
            started_session = replay_ctx.get(SANDBOX_SESSION_KEY)
            if started_session is not None and started_session.datetime_sandbox():
                await asyncio.to_thread(started_session.start_clock)
            if adapt_inputs is not None:
                ctx: AdaptContext = adapt_ctx or {
                    "original_trace_id": None,
                    "original_span_id": input_source_span_id or "",
                    "scenario_id": replay_scenario_id,
                    # Deprecated aliases for original_trace_id/original_span_id.
                    "source_trace_id": None,
                    "source_span_id": input_source_span_id or "",
                    "metadata": {},
                }
                args, kwargs = unrecorded(adapt_inputs, args, kwargs, ctx)
            if item.get(_TYPED_FROM_ANNOTATIONS):
                args, kwargs = convert_to_annotated_types(fn, args, kwargs)
        except Exception as e:
            replay_error = e
        if replay_error is None and dry_run:
            # Inputs are resolved (fetch, deserialize, adapt) but nothing runs,
            # so the item reports the exact arguments fn would have received.
            pass
        elif replay_error is None:
            try:
                replay_started = time.perf_counter()
                with while_function_runs(replay_ctx):
                    if inspect.iscoroutinefunction(fn):
                        fn_result = await fn(*args, **kwargs)
                    else:
                        fn_result = await asyncio.to_thread(fn, *args, **kwargs)
                kept_failure = kept_replay_failure()
                if isinstance(kept_failure, Exception):
                    fn_result = None
                    raise kept_failure
                replay_duration_ms = round(
                    (time.perf_counter() - replay_started) * 1000
                )
            except Exception as e:
                # The function ran and raised, so it still has a duration.
                if replay_started is not None:
                    replay_duration_ms = round(
                        (time.perf_counter() - replay_started) * 1000
                    )
                fn_error = e
    finally:
        if selective_replay is not None:
            try:
                selective_replay.assert_no_safety_conflict()
            except RuntimeError as error:
                replay_error = error
        session = replay_ctx.get(SANDBOX_SESSION_KEY)
        if session is not None:
            await session.end_item()
            try:
                session.save_to_store()
            except Exception as error:
                session.fail(error)
            if fn_error is None and replay_error is None and session.failure() is None:
                _warn_custom_sandboxes_that_answered_nothing(session)
        sandbox_failure = session.failure() if session is not None else None
        if sandbox_failure is not None and replay_error is None:
            replay_error = sandbox_failure
        _replay_context.reset(token)
        running.close()
        restore_replaced_tokens()

    metrics = metrics or {}
    # Report kwargs alongside args: a kwargs-only call (e.g. a dict root
    # input splatted on the legacy path) would otherwise report input=[].
    reported_input = list(args) if not kwargs else [*args, kwargs]
    item_error = fn_error if fn_error is not None else replay_error
    replay_item = ReplayItem(
        input=reported_input,
        result=fn_result,
        original_output=item.get("output"),
        error=_item_error_message(item_error, fn_error, fn, args, kwargs),
        trace_error=fn_error,
        runner_error=replay_error,
        replay_error=replay_error,
        duration_ms=replay_duration_ms,
        original_duration_ms=metrics.get("original_duration_ms"),
        original_tokens=metrics.get("original_tokens"),
        original_model=metrics.get("original_model"),
        ingestion_type=metrics.get("ingestion_type"),
        tokens=metrics.get("tokens"),
        model=metrics.get("original_model"),
        # Written in by replay() from the complete-replay response once the
        # server has minted this replay trace's row. Null until then: the
        # client-side correlation id is never surfaced as the item's trace_id.
        trace_id=None,
        original_trace_id=source_bitfab_trace_id,
        original_span_id=input_source_span_id,
        # Deprecated aliases for original_trace_id/original_span_id.
        source_trace_id=source_bitfab_trace_id,
        source_span_id=input_source_span_id,
        scenario_id=replay_scenario_id,
        db_snapshot_ref=db_snapshot_ref,
        db_branch_timings=db_branch_timings,
        attempt=attempt,
        carried_over=False,
    )
    if selective_replay is not None:
        replay_item["selective_replay"] = selective_replay.report()
    return replay_item, fn_error is not None or replay_error is not None


def _deserialize_inputs(
    item: dict[str, Any], *, dict_input_as_positional: bool = False
) -> tuple[list[Any], dict[str, Any]]:
    input_serialized = item.get("inputSerialized")
    raw_input = item.get("input")

    restored = restore_inputs(raw_input, item.get("inputMeta"))
    if restored is not None:
        return restored

    if (
        input_serialized
        and isinstance(input_serialized, dict)
        and ("meta" in input_serialized or "json" in input_serialized)
    ):
        deserialized = deserialize_value(input_serialized)
        if isinstance(deserialized, dict):
            return deserialized.get("args", []), deserialized.get("kwargs", {})
        return [deserialized] if deserialized is not None else [], {}

    if isinstance(raw_input, list):
        return raw_input, {}
    if isinstance(raw_input, dict):
        if dict_input_as_positional:
            return [raw_input], {}
        return [], raw_input
    return [raw_input] if raw_input is not None else [], {}
