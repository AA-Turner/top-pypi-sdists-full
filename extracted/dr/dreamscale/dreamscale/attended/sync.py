"""Sequential whole-chunk execution; native controllers hold while inference waits."""

from __future__ import annotations

import asyncio
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from dreamscale.policy.run_loop import (
    _accepted_action,
    _act_done,
    _call_user_callback,
    _timing_event_from_result,
)
from dreamscale.policy.runtime.action_smoothing import validate_normalized_grippers
from dreamscale.policy.runtime.contract import resolve_runtime_contract
from dreamscale.policy.runtime.savgol import apply_savgol_actions, resolve_savgol
from dreamscale.policy.telemetry import RunTelemetryAccumulator, publish_run_summary
from dreamscale.policy.types import (
    ActionEvent,
    BufferEvent,
    ChunkEvent,
    DispatchEvent,
    MergeEvent,
    QueueMergeEvent,
    RequestEvent,
    RunContext,
    RunHooks,
    RunResult,
)


def validate_mode(mode, strategy):
    if mode not in ("async", "sync"):
        raise ValueError("mode must be async or sync")
    if mode == "sync" and (
        strategy.action_smoothing != "auto"
        or strategy.smoothing_new_weight is not None
        or strategy.smoothing_correction_steps is not None
        or strategy.smoothing_reference_speed is not None
        or strategy.smoothing_time_scale is not None
    ):
        raise ValueError("Sync executes raw chunks; smoothing options require --mode async.")


async def run_sync(
    *, policy, instruction, observe, act, strategy, max_actions, hooks=None,
    execution_contract=None,
):
    """Execute qualified prefixes without prefetch or smoothing; runner owns cleanup."""
    if max_actions is not None and (type(max_actions) is not int or max_actions < 1):
        raise ValueError("max_actions must be a positive integer or None")
    contract = execution_contract or resolve_runtime_contract(
        model=policy.model,
        resolved_config=getattr(policy, "resolved_optimization_config", None),
        action_hz_override=strategy.action_hz,
        chunk_size_override=strategy.chunk_size,
        control_hz=getattr(policy, "action_hz", None),
        deployment=getattr(policy, "deployment", None),
    )
    if execution_contract is not None and (
        strategy.action_hz not in (None, contract.action_hz)
        or strategy.chunk_size not in (None, contract.chunk_size)
    ):
        raise ValueError("strategy must match the adapter's execution contract")
    savgol = resolve_savgol(strategy.savgol, contract)
    executed_history: deque[tuple[float, ...]] = deque(maxlen=max(2, savgol.half_window))
    execution_size = contract.execution_chunk_size
    fewest_rows = contract.fewest_chunk_rows
    # An episode history counts the robot's executed actions (InternW0-Δ): each request
    # carries the episode's first frames and those that many actions back. Sync observes
    # once per chunk, so that frame is a previous request's observation. An episode the server
    # keeps (Praxis-1's EpisodeTicks) reads every executed step instead: sync observes after
    # each action and sends that step's frames ahead (``push_history``), as the async loop does,
    # and each request then carries the joints of every step it ran.
    history = getattr(policy, "observation_history", None)
    episode = history if callable(getattr(history, "executed", None)) else None
    if episode is not None:
        episode.clear()
    every_step = episode is not None and getattr(episode, "pushes_ahead_in_steps", False)
    push_history = getattr(policy, "push_history", None) if every_step else None
    hooks = hooks or RunHooks()
    telemetry = RunTelemetryAccumulator()
    executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="attended-sync")
    started = time.monotonic()
    completed = attempts = calls = 0
    startup_wait_ms = 0.0
    failure = None
    prepared_owner = None
    reason = "action_limit"

    def emit(name, event):
        callback = getattr(hooks, name)
        if callback is not None:
            callback(event)

    def context(observation_id, remaining=0):
        return RunContext(completed, observation_id, remaining, False, time.monotonic() - started)

    try:
        if getattr(policy, "requires_task_preparation", False):
            owner = getattr(policy, "remote", policy)
            prepare_managed = getattr(owner, "_prepare_task", None)
            if callable(prepare_managed):
                await prepare_managed(instruction=instruction, managed=True)
                prepared_owner = owner
            else:
                await policy.prepare(instruction=instruction)
        while max_actions is None or completed < max_actions:
            observation = await _call_user_callback(observe, context(calls), executor=executor)
            submitted = time.monotonic_ns()
            emit("on_request", RequestEvent(submitted, completed, 0, observation))
            emit("on_buffer", BufferEvent(completed, 0, execution_size, "waiting", True))
            calls += 1
            request = observation
            if episode is not None:
                request = episode.window(observation)
                episode.push(observation)
            chunk = await policy.predict(
                request, instruction=instruction, timeout_s=strategy.timeout_s
            )
            received = time.monotonic_ns()
            # An answer holds between the model's fewest real rows and its chunk; the rows run
            # are its real rows up to the executed count (a checkpoint may generate an
            # unqualified tail, which is never queued). Validate every row that runs, including
            # rows beyond a run limit.
            if not fewest_rows <= len(chunk.actions) <= contract.chunk_size:
                raise ValueError(
                    "Sync prediction must be a complete generated action chunk: "
                    f"{fewest_rows} to {contract.chunk_size} rows, got {len(chunk.actions)}."
                )
            run_rows = min(len(chunk.actions), execution_size)
            values = np.asarray(chunk.actions[:run_rows])
            if (
                values.shape != (run_rows, contract.action_dim)
                or values.dtype.kind not in "fiu"
                or not np.isfinite(values).all()
            ):
                raise ValueError("Sync prediction must be a complete finite action chunk.")
            if chunk.action_indices is not None and (
                len(chunk.action_indices) != len(chunk.actions)
                or tuple(chunk.action_indices[:run_rows]) != tuple(range(run_rows))
            ):
                raise ValueError(
                    "Sync prediction must contain consecutive actions from index zero."
                )
            actions = tuple(tuple(float(v) for v in row) for row in values)
            for action in actions:
                validate_normalized_grippers(action, contract.normalized_gripper_indices)
            sg_window: int | None = None
            if savgol.enabled:
                actions, sg_window = apply_savgol_actions(
                    actions, savgol=savgol, executed_history=tuple(executed_history),
                )
            timing = _timing_event_from_result(chunk)
            telemetry.record(timing)
            emit("on_timing", timing)
            event = ChunkEvent(
                chunk.observation_id,
                chunk.chunk_id,
                completed,
                completed,
                actions,
                tuple(range(len(actions))),
            )
            emit("on_chunk", event)
            emit(
                "on_merge",
                MergeEvent(
                    chunk.observation_id,
                    chunk.chunk_id,
                    completed,
                    completed,
                    "none",
                    "none",
                    None,
                    None,
                    0,
                    0,
                    len(actions),
                    0,
                    0,
                    0.0,
                    savgol=savgol.enabled,
                    savgol_window_steps=sg_window,
                ),
            )
            emit(
                "on_queue_merge",
                QueueMergeEvent(
                    submitted,
                    received,
                    event,
                    (),
                    (),
                    tuple(enumerate(actions, completed)),
                ),
            )
            if completed == 0:
                startup_wait_ms = (time.monotonic() - started) * 1000
            for offset, action in enumerate(actions):
                if max_actions is not None and completed >= max_actions:
                    break
                remaining = len(actions) - offset - 1
                emit("on_action", ActionEvent(completed, False, remaining, action))
                dispatch_start = time.monotonic_ns()
                attempts += 1
                result = await _call_user_callback(
                    act,
                    action,
                    context(chunk.observation_id, remaining),
                    executor=executor,
                )
                accepted = _accepted_action(result, action)
                executed_history.append(accepted)
                emit(
                    "on_dispatch",
                    DispatchEvent(
                        completed, False, action, accepted, dispatch_start, time.monotonic_ns()
                    ),
                )
                completed += 1
                if episode is not None:
                    episode.executed()
                more = remaining > 0 and (max_actions is None or completed < max_actions)
                if push_history is not None and more and not _act_done(result):
                    # This executed step's frames, sent ahead; the step after the chunk's last
                    # is the next request's own observation.
                    await push_history(await _call_user_callback(
                        observe, context(chunk.observation_id, remaining), executor=executor,
                    ))
                emit(
                    "on_buffer",
                    BufferEvent(
                        completed,
                        remaining,
                        execution_size,
                        "ok" if remaining else "empty",
                        False,
                    ),
                )
                if _act_done(result):
                    reason = "act_callback"
                    break
                # Pace every command, including chunk boundaries; late callbacks never catch up.
                delay = max(
                    0.0, 1 / contract.action_hz - (time.monotonic_ns() - dispatch_start) / 1e9
                )
                await asyncio.sleep(delay if strategy.real_time else 0)
            if reason == "act_callback":
                break
    except BaseException as exc:
        failure = exc
        reason = (
            "interrupted"
            if isinstance(exc, (asyncio.CancelledError, KeyboardInterrupt))
            else "error"
        )
        raise
    finally:
        # Drain an in-progress bounded hardware callback before runner cleanup takes ownership.
        executor.shutdown(wait=True, cancel_futures=True)
        if prepared_owner is not None:
            prepared_owner._prepared_run_active = False
        summary = RunResult(
            actions=completed,
            policy_calls=calls,
            underruns=0,
            done=reason == "act_callback",
            elapsed_s=time.monotonic() - started,
            max_actions=max_actions,
            stop_reason=reason,
            timing=telemetry.summary(),
            model=policy.model,
            region=getattr(policy, "region", None),
            transport_mode=getattr(policy, "transport_mode", None),
            fallback_reason=getattr(policy, "fallback_reason", None),
            startup_wait_ms=startup_wait_ms,
            action_attempts=attempts,
            error_type=type(failure).__name__ if failure else None,
        )
        publish_run_summary(policy, hooks, summary, preserve_error=failure is not None)
    return summary
