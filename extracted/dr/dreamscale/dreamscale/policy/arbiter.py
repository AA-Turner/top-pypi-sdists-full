"""Callable ``teleop(ctx)`` & 5-state Clutch Arbiter for ``policy.run(..., teleop=, recorder=)``
and cold-start ``dreamscale.record(..., teleop=, recorder=)``.

One shared control loop engine drives both autonomous-with-clutch-in and cold-start teleop
(``policy=None``, $0 compute cost).
"""

from __future__ import annotations

import asyncio
import inspect
import math
import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import dataclass
from itertools import count
from numbers import Real
from typing import Any, Literal

import numpy as np

from dreamscale import errors
from dreamscale.policy import open_sessions
from dreamscale.policy.run_loop import (
    AsyncActionController,
    _accepted_action,
    _act_done,
    _call_user_callback,
    _hold_position_action,
    _sleep_until,
    require_run_hold,
)
from dreamscale.policy.runtime.contract import resolve_runtime_contract
from dreamscale.policy.telemetry import RunTelemetryAccumulator, publish_run_summary
from dreamscale.policy.types import (
    ActionEvent,
    ActResult,
    DispatchEvent,
    RunContext,
    RunHooks,
    RunResult,
    RunStrategy,
)
from dreamscale.recorder import Episode, EpisodeSummary, Outcome, Recorder

ArbiterMode = Literal[
    "idle",
    "teleop_only",
    "autonomous",
    "human_takeover",
    "handback_reset",
]


@dataclass(frozen=True)
class StepContext:
    """Context passed on every control tick to ``teleop(ctx)``."""

    step: int
    state: tuple[float, ...]
    last_action: tuple[float, ...]
    mode: ArbiterMode
    just_engaged: bool
    elapsed_s: float


TeleopFn = Callable[[StepContext], Sequence[float] | np.ndarray | None]
ExtractFn = Callable[[Any], tuple[Sequence[float], Mapping[str, np.ndarray]]]
EngageRefusedFn = Callable[[int, float, float], None]


@dataclass(frozen=True)
class RecordResult:
    """Result returned by cold-start ``dreamscale.record(...)`` / ``arecord(...)``."""

    steps: int
    elapsed_s: float
    stop_reason: Literal["act_callback", "step_limit", "interrupted", "error"]
    episode: EpisodeSummary | None = None


def _to_finite_tuple(name: str, values: Sequence[float] | np.ndarray) -> tuple[float, ...]:
    if isinstance(values, np.ndarray):
        if values.ndim != 1 or values.size == 0 or not np.all(np.isfinite(values)):
            raise ValueError(f"{name} must be a non-empty 1D array of finite numbers")
        return tuple(float(v) for v in values.tolist())
    raw = tuple(values)
    if not raw:
        raise ValueError(f"{name} must be non-empty")
    out: list[float] = []
    for v in raw:
        if isinstance(v, bool) or not isinstance(v, Real):
            raise ValueError(f"{name} must contain finite numeric values")
        fv = float(v)
        if not math.isfinite(fv):
            raise ValueError(f"{name} must not contain NaN or Inf")
        out.append(fv)
    return tuple(out)


def extract_step_data(
    obs: Any,
    *,
    extract: ExtractFn | None = None,
    recording: bool = False,
) -> tuple[tuple[float, ...], dict[str, np.ndarray]]:
    """Extract ``(state, images)`` from heterogeneous Dreamscale observations or user dicts.

    Supports ``YamObservation``, ``YamEndEffectorObservation``, ``So101Observation``,
    ``RobotObservation``, plain ``Mapping`` (``{"state": ..., "images": ...}``), or a custom
    ``extract`` callable. Fails closed when ``RobotObservation`` carries only ``camera_refs``
    (encoded stream handles without raw RGB frames) and ``recording=True``.
    """
    if extract is not None:
        raw_state, raw_images = extract(obs)
        return _to_finite_tuple("state", raw_state), {
            str(k): np.asarray(v) for k, v in (raw_images or {}).items()
        }

    # Plain dict / Mapping observation: {"state": [...], "images": {...}} or {"cameras": {...}}.
    if isinstance(obs, Mapping):
        raw_state = obs.get("state")
        if raw_state is None:
            raw_state = obs.get("joint_positions")
        if raw_state is None:
            raise ValueError("mapping observation must contain 'state' or 'joint_positions'")
        raw_imgs = obs.get("images")
        if raw_imgs is None:
            raw_imgs = obs.get("cameras")
        images = {str(k): np.asarray(v) for k, v in (raw_imgs or {}).items()}
        return _to_finite_tuple("state", raw_state), images

    # RobotObservation: .cameras tuple[(name, array)] + .state + optional .camera_refs
    if hasattr(obs, "camera_refs") and hasattr(obs, "cameras") and hasattr(obs, "state"):
        cameras = tuple(obs.cameras or ())
        camera_refs = tuple(obs.camera_refs or ())
        if recording and camera_refs and not cameras:
            raise errors.DreamscaleError(
                errors.ErrorInfo(
                    code="camera_refs_cannot_record",
                    problem="cannot record video from camera_refs-only observations",
                    cause="camera_refs hold remote stream timestamps without local RGB arrays",
                    fix="pass RGB frames in dreamscale.robot.observation(cameras=...) or call "
                    "ep.record_frame(camera, rgb) directly from your camera thread",
                )
            )
        return _to_finite_tuple("state", obs.state), {
            str(k): np.asarray(v) for k, v in cameras
        }

    # YamObservation / YamEndEffectorObservation: top/left/right frames + hold_action
    if (
        hasattr(obs, "top_frame")
        and hasattr(obs, "left_frame")
        and hasattr(obs, "right_frame")
        and hasattr(obs, "hold_action")
    ):
        images = {
            "top": np.asarray(obs.top_frame),
            "left": np.asarray(obs.left_frame),
            "right": np.asarray(obs.right_frame),
        }
        return _to_finite_tuple("state", obs.hold_action), images

    # So101Observation: side_frame + optional wrist_frame + joint_positions
    if hasattr(obs, "side_frame") and hasattr(obs, "joint_positions"):
        images = {"side": np.asarray(obs.side_frame)}
        wrist = getattr(obs, "wrist_frame", None)
        if wrist is not None:
            images["wrist"] = np.asarray(wrist)
        return _to_finite_tuple("state", obs.joint_positions), images

    # Generic fallback object with .hold_action / .state / .joint_positions
    for attr in ("hold_action", "state", "joint_positions"):
        val = getattr(obs, attr, None)
        if val is not None:
            raw_imgs = getattr(obs, "images", None) or getattr(obs, "cameras", None) or {}
            images = (
                {str(k): np.asarray(v) for k, v in raw_imgs.items()}
                if isinstance(raw_imgs, Mapping)
                else {str(k): np.asarray(v) for k, v in raw_imgs}
            )
            return _to_finite_tuple("state", val), images

    raise ValueError(
        f"cannot extract state/images from observation of type {type(obs).__name__}; "
        "pass extract=lambda obs: (state, images)"
    )


def _clamp_step(
    target: tuple[float, ...],
    prev: tuple[float, ...],
    max_step: float | None,
) -> tuple[float, ...]:
    if max_step is None:
        return target
    limit = float(max_step)
    return tuple(
        p + max(-limit, min(limit, t - p))
        for t, p in zip(target, prev, strict=True)
    )


@dataclass(frozen=True)
class ArbiterTick:
    """Output of one ``ClutchArbiter.step(...)`` decision."""

    mode: ArbiterMode
    action: tuple[float, ...]
    action_source: Literal["policy", "human"]
    intervention: bool
    held: bool
    should_record: bool
    need_policy_reset: bool
    inference_active: bool
    engage_refused: bool = False
    policy_action: tuple[float, ...] | None = None


class ClutchArbiter:
    """Explicit 5-state control arbiter for cold-start teleop and autonomous clutch-in."""

    def __init__(
        self,
        *,
        has_policy: bool,
        blend_steps: int = 5,
        max_step: float | None = None,
        engage_tolerance: float | None = None,
        on_engage_refused: EngageRefusedFn | None = None,
    ) -> None:
        if isinstance(blend_steps, bool) or not isinstance(blend_steps, int) or blend_steps < 1:
            raise ValueError("blend_steps must be a positive integer")
        if max_step is not None and (not math.isfinite(float(max_step)) or float(max_step) <= 0.0):
            raise ValueError("max_step must be a positive finite number or None")
        if engage_tolerance is not None and (
            not math.isfinite(float(engage_tolerance)) or float(engage_tolerance) <= 0.0
        ):
            raise ValueError("engage_tolerance must be a positive finite number or None")
        self.has_policy = bool(has_policy)
        self.blend_steps = int(blend_steps)
        self.max_step = float(max_step) if max_step is not None else None
        self.engage_tolerance = float(engage_tolerance) if engage_tolerance is not None else None
        self._on_engage_refused = on_engage_refused

        self.mode: ArbiterMode = "autonomous" if self.has_policy else "idle"
        self.takeover_count = 0
        self.takeover_frames = 0
        self._blend_from: tuple[float, ...] | None = None
        self._blend_idx = 0
        self._engaged_prev = False

    def _start_blend(self, anchor: tuple[float, ...]) -> None:
        if self.blend_steps <= 1:
            self._blend_from = None
            self._blend_idx = 0
        else:
            self._blend_from = anchor
            self._blend_idx = 0

    def _apply_blend(
        self, target: tuple[float, ...], last_action: tuple[float, ...]
    ) -> tuple[float, ...]:
        if self._blend_from is not None and len(self._blend_from) == len(target):
            self._blend_idx += 1
            alpha = min(1.0, self._blend_idx / float(self.blend_steps))
            blended = tuple(
                (1.0 - alpha) * a + alpha * t
                for a, t in zip(self._blend_from, target, strict=True)
            )
            if self._blend_idx >= self.blend_steps:
                self._blend_from = None
                self._blend_idx = 0
            out = blended
        else:
            self._blend_from = None
            out = target
        return _clamp_step(out, last_action, self.max_step)

    def _check_engage_tolerance(
        self,
        target: tuple[float, ...],
        anchor: tuple[float, ...],
    ) -> bool:
        """Return True if engage is allowed; False (and call hook) if delta exceeds tolerance.

        Always fails closed if ``target`` and ``anchor`` have mismatched action dimensions so a
        misconfigured teleop callback can never bypass safety checks.
        """
        if len(target) != len(anchor):
            raise ValueError(
                f"teleop action dimension {len(target)} does not match expected action dimension "
                f"{len(anchor)}"
            )
        if self.engage_tolerance is None:
            return True
        worst_idx = 0
        worst_delta = 0.0
        for i, (t, a) in enumerate(zip(target, anchor, strict=True)):
            d = abs(t - a)
            if d > worst_delta:
                worst_delta = d
                worst_idx = i
        if worst_delta > self.engage_tolerance:
            if self._on_engage_refused is not None:
                self._on_engage_refused(worst_idx, worst_delta, self.engage_tolerance)
            return False
        return True

    def make_context(
        self,
        *,
        step: int,
        state: tuple[float, ...],
        last_action: tuple[float, ...],
        elapsed_s: float,
    ) -> StepContext:
        return StepContext(
            step=step,
            state=state,
            last_action=last_action,
            mode=self.mode,
            just_engaged=not self._engaged_prev,
            elapsed_s=elapsed_s,
        )

    def decide(
        self,
        *,
        teleop_target: tuple[float, ...] | None,
        policy_action: tuple[float, ...] | None,
        policy_ready: bool,
        hold_pose: tuple[float, ...],
        last_action: tuple[float, ...],
    ) -> ArbiterTick:
        """Compute one deterministic FSM transition and safe blended command."""
        if teleop_target is not None and len(teleop_target) != len(last_action):
            raise ValueError(
                f"teleop action dimension {len(teleop_target)} does not match expected action "
                f"dimension {len(last_action)}"
            )
        # --- Cold-start teleop (policy=None) ---
        if not self.has_policy:
            if teleop_target is None:
                self.mode = "idle"
                self._engaged_prev = False
                self._blend_from = None
                return ArbiterTick(
                    mode="idle",
                    action=hold_pose,
                    action_source="human",
                    intervention=False,
                    held=True,
                    should_record=False,
                    need_policy_reset=False,
                    inference_active=False,
                )
            if not self._engaged_prev:
                if not self._check_engage_tolerance(teleop_target, last_action):
                    self.mode = "idle"
                    return ArbiterTick(
                        mode="idle",
                        action=hold_pose,
                        action_source="human",
                        intervention=False,
                        held=True,
                        should_record=False,
                        need_policy_reset=False,
                        inference_active=False,
                        engage_refused=True,
                    )
                self._start_blend(last_action)
                self._engaged_prev = True
            self.mode = "teleop_only"
            cmd = self._apply_blend(teleop_target, last_action)
            return ArbiterTick(
                mode="teleop_only",
                action=cmd,
                action_source="human",
                intervention=False,
                held=False,
                should_record=True,
                need_policy_reset=False,
                inference_active=False,
            )

        # --- Autonomous + clutch-in (policy != None) ---
        if teleop_target is not None:
            if self.mode != "human_takeover":
                if not self._check_engage_tolerance(teleop_target, last_action):
                    # Refuse unsafe jump; hold pose safely without leaving current state.
                    return ArbiterTick(
                        mode=self.mode,
                        action=hold_pose,
                        action_source="policy" if self.mode == "autonomous" else "human",
                        intervention=False,
                        held=True,
                        should_record=False,
                        need_policy_reset=False,
                        inference_active=self.mode in ("autonomous", "handback_reset"),
                        engage_refused=True,
                    )
                self.mode = "human_takeover"
                self.takeover_count += 1
                self._engaged_prev = True
                self._start_blend(last_action)
            self.takeover_frames += 1
            cmd = self._apply_blend(teleop_target, last_action)
            return ArbiterTick(
                mode="human_takeover",
                action=cmd,
                action_source="human",
                intervention=True,
                held=False,
                should_record=True,
                need_policy_reset=False,
                inference_active=False,
                policy_action=policy_action,
            )

        # Teleop clutch is open (teleop_target is None).
        self._engaged_prev = False
        if self.mode == "human_takeover":
            # Transition into HANDBACK_RESET: structurally hold pose & trigger policy.reset().
            self.mode = "handback_reset"
            self._blend_from = None
            return ArbiterTick(
                mode="handback_reset",
                action=hold_pose,
                action_source="policy",
                intervention=False,
                held=True,
                should_record=True,
                need_policy_reset=True,
                inference_active=True,
            )

        if self.mode == "handback_reset":
            if policy_ready and policy_action is not None:
                # Fresh post-reset chunk arrived: blend back into autonomous smoothly!
                self.mode = "autonomous"
                self._start_blend(last_action)
                cmd = self._apply_blend(policy_action, last_action)
                return ArbiterTick(
                    mode="autonomous",
                    action=cmd,
                    action_source="policy",
                    intervention=False,
                    held=False,
                    should_record=True,
                    need_policy_reset=False,
                    inference_active=True,
                )
            return ArbiterTick(
                mode="handback_reset",
                action=hold_pose,
                action_source="policy",
                intervention=False,
                held=True,
                should_record=True,
                need_policy_reset=False,
                inference_active=True,
            )

        # Normal AUTONOMOUS execution.
        self.mode = "autonomous"
        if policy_ready and policy_action is not None:
            cmd = self._apply_blend(policy_action, last_action)
            return ArbiterTick(
                mode="autonomous",
                action=cmd,
                action_source="policy",
                intervention=False,
                held=False,
                should_record=True,
                need_policy_reset=False,
                inference_active=True,
            )
        return ArbiterTick(
            mode="autonomous",
            action=hold_pose,
            action_source="policy",
            intervention=False,
            held=True,
            should_record=True,
            need_policy_reset=False,
            inference_active=True,
        )


async def run_arbiter_policy_loop(
    *,
    instruction: str,
    policy: Any,
    observe: Callable[[RunContext], Any | Awaitable[Any]],
    act: Callable[
        [Sequence[float], RunContext],
        ActResult | bool | None | Awaitable[ActResult | bool | None],
    ],
    teleop: TeleopFn | None = None,
    recorder: Recorder | None = None,
    monitor: Any | None = None,
    read_hold_action: Callable[[RunContext], Sequence[float] | Awaitable[Sequence[float]]]
    | None = None,
    max_actions: int | None = None,
    strategy: RunStrategy | None = None,
    hooks: RunHooks | None = None,
    blend_steps: int = 5,
    max_step: float | None = None,
    engage_tolerance: float | None = None,
    on_engage_refused: EngageRefusedFn | None = None,
    extract: ExtractFn | None = None,
    outcome: Outcome | None = None,
    reset_policy: Callable[[], Awaitable[None]] | None = None,
) -> RunResult:
    """Unified async control loop for ``policy.run(..., teleop=, recorder=)``."""
    if max_actions is not None and (type(max_actions) is not int or max_actions < 1):
        raise ValueError("max_actions must be a positive integer or None")
    run_started = time.monotonic()
    strategy = strategy or RunStrategy()
    hooks = hooks or RunHooks()
    contract = resolve_runtime_contract(
        model=getattr(policy, "model", None),
        resolved_config=getattr(policy, "resolved_optimization_config", None),
        action_hz_override=strategy.action_hz,
        chunk_size_override=strategy.chunk_size,
        control_hz=getattr(policy, "action_hz", None),
        deployment=getattr(policy, "deployment", None),
    )
    require_run_hold(contract)
    period_s = 1.0 / contract.action_hz
    arbiter = ClutchArbiter(
        has_policy=True,
        blend_steps=blend_steps,
        max_step=max_step,
        engage_tolerance=engage_tolerance,
        on_engage_refused=on_engage_refused,
    )
    controller = AsyncActionController(
        policy=policy,
        strategy=strategy,
        skip_calibration=False,
        hooks=hooks,
    )
    callback_executor = ThreadPoolExecutor(
        max_workers=1,
        thread_name_prefix="dreamscale-arbiter-callback",
    )
    telemetry = RunTelemetryAccumulator()
    session_id = getattr(policy, "session_id", None)
    last_inference_active: bool | None = None
    last_teleop_active: bool = False
    completed_actions = action_attempts = startup_holds = execution_underruns = 0
    policy_calls = underruns = 0
    first_motion = False
    last_action: tuple[float, ...] | None = None
    hold_latch: tuple[float, ...] | None = None
    stop_reason: Literal["act_callback", "action_limit", "interrupted", "error"] = "action_limit"
    failure: BaseException | None = None
    episode: Episode | None = None
    final_outcome: Outcome | None = outcome
    seen_reset_gen = int(getattr(policy, "_reset_gen", 0))

    async def _do_policy_reset() -> None:
        nonlocal seen_reset_gen
        # Flush the local controller FIRST so local queues/in-flight tasks drop immediately
        # before awaiting any remote stateful re-prepare.
        await controller.reset()
        if reset_policy is not None:
            await reset_policy()
        else:
            reset_fn = getattr(policy, "reset", None)
            if callable(reset_fn):
                res = reset_fn()
                if inspect.isawaitable(res):
                    await res
        await controller.reset()
        seen_reset_gen = int(getattr(policy, "_reset_gen", 0))

    def _set_uplink_active(active: bool) -> None:
        nonlocal last_inference_active
        if not session_id or last_inference_active == active:
            return
        last_inference_active = active
        open_sessions.set_active(str(session_id), active)

    def _set_teleop_uplink(active: bool) -> None:
        nonlocal last_teleop_active
        is_active = bool(active)
        if last_teleop_active == is_active:
            return
        last_teleop_active = is_active
        open_sessions.set_teleop_active(is_active)
        ll = getattr(policy, "live_link_client", None)
        pause_fn = getattr(ll, "set_l0_paused", None)
        if callable(pause_fn):
            with suppress(Exception):
                pause_fn(is_active)

    def _compute_fallback_hold(
        obs_val: Any,
        state_val: tuple[float, ...],
        current_last: tuple[float, ...] | None,
    ) -> tuple[float, ...]:
        nonlocal hold_latch
        if strategy.underrun == "repeat_last_action" and current_last is not None:
            return current_last
        if contract.hold_last_command and current_last is not None:
            return current_last
        if hold_latch is not None:
            return hold_latch
        base = _hold_position_action(
            contract=contract, observation=obs_val, last_action=current_last
        )
        if not base and contract.action_dim is None:
            base = state_val
        hold_latch = base
        return hold_latch

    try:
        reset_task: asyncio.Task[None] | None = None
        if recorder is not None:
            episode = recorder.episode(task=instruction, policy=policy)
        started = action_started = time.monotonic()
        _set_uplink_active(True)

        for action_index in (count() if max_actions is None else range(max_actions)):
            if strategy.real_time:
                await _sleep_until(action_started + action_index * period_s)

            cur_reset_gen = int(getattr(policy, "_reset_gen", 0))
            if cur_reset_gen != seen_reset_gen:
                seen_reset_gen = cur_reset_gen
                await controller.reset()

            elapsed_s = time.monotonic() - started
            ctx = RunContext(
                action_index=action_index,
                observation_id=action_index,
                actions_remaining=controller.actions_remaining,
                stalled=False,
                elapsed_s=elapsed_s,
            )
            observed_at = time.monotonic()
            observed_ns = time.monotonic_ns()
            obs = await _call_user_callback(observe, ctx, executor=callback_executor)
            state_vec, images = extract_step_data(
                obs, extract=extract, recording=(recorder is not None or monitor is not None)
            )

            if last_action is None:
                if read_hold_action is not None and contract.hold_behavior == "current_position":
                    raw_hold = await _call_user_callback(
                        read_hold_action, ctx, executor=callback_executor
                    )
                    hold_latch = _to_finite_tuple("hold_action", raw_hold)
                    last_action = hold_latch
                else:
                    last_action = _compute_fallback_hold(obs, state_vec, last_action)

            # 1. Poll callable teleop(ctx) on every tick.
            teleop_target: tuple[float, ...] | None = None
            if teleop is not None:
                step_ctx = arbiter.make_context(
                    step=action_index,
                    state=state_vec,
                    last_action=last_action,
                    elapsed_s=elapsed_s,
                )
                raw_teleop = await _call_user_callback(
                    teleop, step_ctx, executor=callback_executor
                )
                if raw_teleop is not None:
                    teleop_target = _to_finite_tuple("teleop", raw_teleop)

            # 1b. Poll any in-flight asynchronous handback reset without stalling control ticks.
            # Never cancel an in-flight reset when teleop re-engages: cancelling
            # WebSocketClient.prepare_task() closes the session transport! Keep it running
            # quietly in the background while the human drives.
            if reset_task is not None and reset_task.done():
                done_reset = reset_task
                reset_task = None
                await done_reset
                if teleop_target is None:
                    # Reset completed while waiting for handback: kick off post-reset inference.
                    await controller.prepare(
                        obs,
                        instruction=instruction,
                        timeout_s=strategy.timeout_s,
                        wait_for_chunk=False,
                    )

            # 2. Query policy only when NOT in human_takeover, clutch is open, and no reset pending.
            policy_action: tuple[float, ...] | None = None
            policy_ready = False
            controller_hold: tuple[float, ...] | None = None
            just_released_clutch = arbiter.mode == "human_takeover" and teleop_target is None
            if teleop_target is None and not just_released_clutch and reset_task is None:
                _set_uplink_active(True)
                step_res = await controller.step(
                    obs,
                    instruction=instruction,
                    timeout_s=strategy.timeout_s,
                    action_index=action_index,
                    wait_for_chunk=(not strategy.real_time)
                    and arbiter.mode != "handback_reset",
                    observed_at=observed_at,
                )
                policy_calls += len(step_res.chunk_events)
                for ev in step_res.timing_events:
                    telemetry.record(ev)
                    if hooks.on_timing is not None:
                        hooks.on_timing(ev)
                if hooks.on_chunk is not None:
                    for ev in step_res.chunk_events:
                        hooks.on_chunk(ev)
                if hooks.on_merge is not None:
                    for ev in step_res.merge_events:
                        hooks.on_merge(ev)
                if hooks.on_queue_merge is not None:
                    for ev in step_res.queue_merge_events:
                        hooks.on_queue_merge(ev)
                if not step_res.stalled:
                    policy_ready = True
                    policy_action = step_res.action
                    hold_latch = None
                else:
                    underruns += 1
                    if first_motion:
                        execution_underruns += 1
                    else:
                        startup_holds += 1
                    # Preserve the controller's exact hold semantics (hold_last_command,
                    # repeat_last_action, one-pose-per-stall latch).
                    if (
                        read_hold_action is not None
                        and contract.hold_behavior == "current_position"
                        and not contract.hold_last_command
                        and strategy.underrun != "repeat_last_action"
                    ):
                        if hold_latch is None:
                            raw_hold = await _call_user_callback(
                                read_hold_action, ctx, executor=callback_executor
                            )
                            hold_latch = _to_finite_tuple("hold_action", raw_hold)
                        controller_hold = hold_latch
                    else:
                        controller_hold = step_res.action

            if controller_hold is not None:
                hold_pose = controller_hold
            elif (
                (just_released_clutch or reset_task is not None)
                and read_hold_action is not None
                and contract.hold_behavior == "current_position"
                and not contract.hold_last_command
                and strategy.underrun != "repeat_last_action"
            ):
                if hold_latch is None:
                    raw_hold = await _call_user_callback(
                        read_hold_action, ctx, executor=callback_executor
                    )
                    hold_latch = _to_finite_tuple("hold_action", raw_hold)
                hold_pose = hold_latch
            else:
                hold_pose = _compute_fallback_hold(obs, state_vec, last_action)

            # 3. Arbiter FSM decides mode, command, blend, and reset trigger.
            decision = arbiter.decide(
                teleop_target=teleop_target,
                policy_action=policy_action,
                policy_ready=policy_ready,
                hold_pose=hold_pose,
                last_action=last_action,
            )
            _set_uplink_active(decision.inference_active)
            _set_teleop_uplink(decision.mode == "human_takeover")
            if decision.need_policy_reset:
                # Start reset asynchronously so the hold command dispatches immediately on this
                # tick and control/teleop ticks keep running if remote reset takes seconds.
                # If a prior reset is still in flight (from an earlier handback before human
                # re-engaged), reuse it rather than cancelling the live transport!
                if reset_task is None or reset_task.done():
                    reset_task = asyncio.create_task(_do_policy_reset())

            act_ctx = RunContext(
                action_index=action_index,
                observation_id=action_index,
                actions_remaining=controller.actions_remaining,
                stalled=decision.held,
                elapsed_s=elapsed_s,
            )
            if hooks.on_action is not None:
                hooks.on_action(
                    ActionEvent(
                        action_index=action_index,
                        stalled=decision.held,
                        actions_remaining=controller.actions_remaining,
                        action=decision.action,
                    )
                )
            dispatch_started_ns = time.monotonic_ns()
            action_attempts += 1
            act_result = await _call_user_callback(
                act, decision.action, act_ctx, executor=callback_executor
            )
            accepted = _accepted_action(act_result, decision.action)
            if policy_ready and policy_action is not None and accepted != policy_action:
                with suppress(RuntimeError):
                    await controller.record_act_result(
                        policy_action, ActResult(accepted_action=accepted)
                    )
            last_action = accepted
            completed_actions += 1
            if not decision.held:
                first_motion = True
                hold_latch = None
            if hooks.on_dispatch is not None:
                hooks.on_dispatch(
                    DispatchEvent(
                        action_index,
                        decision.held,
                        decision.action,
                        accepted,
                        dispatch_started_ns,
                        time.monotonic_ns(),
                    )
                )
            if episode is not None and decision.should_record:
                episode.step(
                    state=state_vec,
                    action=accepted,
                    images=images or None,
                    action_source=decision.action_source,
                    intervention=decision.intervention,
                    policy_action=decision.policy_action,
                    monotonic_ns=observed_ns,
                )
            if monitor is not None:
                publish_fn = getattr(monitor, "publish", None)
                if callable(publish_fn):
                    with suppress(Exception):
                        publish_fn(
                            images=images or None,
                            state=state_vec,
                            in_teleop=(decision.mode == "human_takeover"),
                            mode_label=decision.mode,
                            monotonic_ns=observed_ns,
                        )
                intent_fn = getattr(monitor, "consume_episode_intent", None)
                if callable(intent_fn):
                    remote_outcome = intent_fn()
                    if remote_outcome is not None:
                        final_outcome = remote_outcome
                        stop_reason = "act_callback"
                        break
            if isinstance(act_result, ActResult) and act_result.outcome is not None:
                final_outcome = act_result.outcome
            if _act_done(act_result):
                stop_reason = "act_callback"
                break
            if not strategy.real_time:
                await asyncio.sleep(0)
            if reset_task is not None and reset_task.done():
                done_reset = reset_task
                reset_task = None
                await done_reset
                if teleop_target is None:
                    await controller.prepare(
                        obs,
                        instruction=instruction,
                        timeout_s=strategy.timeout_s,
                        wait_for_chunk=False,
                    )
        if episode is not None and not episode._finished:
            episode.finish(outcome=final_outcome)
    except BaseException as exc:
        failure = exc
        stop_reason = (
            "interrupted"
            if isinstance(exc, (asyncio.CancelledError, KeyboardInterrupt))
            else "error"
        )
        if episode is not None and not episode._finished and not episode._failed:
            episode.finish(outcome="discarded")
        raise
    finally:
        if reset_task is not None and not reset_task.done():
            reset_task.cancel()
            with suppress(BaseException):
                await reset_task
        _set_teleop_uplink(False)
        _set_uplink_active(False)
        with suppress(BaseException):
            await controller.close()
        with suppress(BaseException):
            callback_executor.shutdown(wait=True, cancel_futures=True)
        result = RunResult(
            actions=completed_actions,
            policy_calls=policy_calls,
            underruns=underruns,
            done=stop_reason == "act_callback",
            elapsed_s=time.monotonic() - run_started,
            max_actions=max_actions,
            stop_reason=stop_reason,
            timing=telemetry.summary(),
            model=getattr(policy, "model", None),
            region=getattr(policy, "region", None),
            transport_mode=getattr(policy, "transport_mode", None),
            fallback_reason=getattr(policy, "fallback_reason", None),
            startup_wait_ms=0.0,
            startup_holds=startup_holds,
            execution_underruns=execution_underruns,
            action_attempts=action_attempts,
            error_type=type(failure).__name__ if failure else None,
        )
        publish_run_summary(policy, hooks, result, preserve_error=failure is not None)
    return result


async def arecord(
    *,
    task: str,
    observe: Callable[[RunContext], Any | Awaitable[Any]],
    act: Callable[
        [Sequence[float], RunContext],
        ActResult | bool | None | Awaitable[ActResult | bool | None],
    ],
    teleop: TeleopFn,
    recorder: Recorder,
    monitor: Any | None = None,
    fps: float | None = None,
    max_steps: int | None = None,
    real_time: bool = True,
    blend_steps: int = 5,
    max_step: float | None = None,
    engage_tolerance: float | None = None,
    on_engage_refused: EngageRefusedFn | None = None,
    extract: ExtractFn | None = None,
    outcome: Outcome | None = None,
) -> RecordResult:
    """Async cold-start teleoperation recording loop (``policy=None``, zero GPU sessions)."""
    if max_steps is not None and (type(max_steps) is not int or max_steps < 1):
        raise ValueError("max_steps must be a positive integer or None")
    rate_hz = float(recorder.fps if fps is None else fps)
    if not math.isfinite(rate_hz) or rate_hz <= 0.0:
        raise ValueError(f"fps must be positive, got {rate_hz!r}")
    period_s = 1.0 / rate_hz
    arbiter = ClutchArbiter(
        has_policy=False,
        blend_steps=blend_steps,
        max_step=max_step,
        engage_tolerance=engage_tolerance,
        on_engage_refused=on_engage_refused,
    )
    callback_executor = ThreadPoolExecutor(
        max_workers=1,
        thread_name_prefix="dreamscale-record-callback",
    )
    run_started = time.monotonic()
    last_action: tuple[float, ...] | None = None
    steps_done = 0
    stop_reason: Literal["act_callback", "step_limit", "interrupted", "error"] = "step_limit"
    ep_summary: EpisodeSummary | None = None
    final_outcome: Outcome | None = outcome
    teleop_engaged = False

    try:
        with recorder.episode(task=task) as ep:
            started = time.monotonic()
            for step_idx in (count() if max_steps is None else range(max_steps)):
                if real_time:
                    await _sleep_until(started + step_idx * period_s)
                elapsed_s = time.monotonic() - started
                ctx = RunContext(
                    action_index=step_idx,
                    observation_id=step_idx,
                    actions_remaining=0,
                    stalled=False,
                    elapsed_s=elapsed_s,
                )
                obs = await _call_user_callback(observe, ctx, executor=callback_executor)
                state_vec, images = extract_step_data(obs, extract=extract, recording=True)
                hold_pose = state_vec
                if last_action is None:
                    last_action = hold_pose

                step_ctx = arbiter.make_context(
                    step=step_idx,
                    state=state_vec,
                    last_action=last_action,
                    elapsed_s=elapsed_s,
                )
                raw_teleop = await _call_user_callback(
                    teleop, step_ctx, executor=callback_executor
                )
                teleop_target = (
                    _to_finite_tuple("teleop", raw_teleop) if raw_teleop is not None else None
                )
                decision = arbiter.decide(
                    teleop_target=teleop_target,
                    policy_action=None,
                    policy_ready=False,
                    hold_pose=hold_pose,
                    last_action=last_action,
                )
                is_tel = decision.mode == "teleop_only"
                if is_tel != teleop_engaged:
                    teleop_engaged = is_tel
                    open_sessions.set_teleop_active(is_tel)
                act_ctx = RunContext(
                    action_index=step_idx,
                    observation_id=step_idx,
                    actions_remaining=0,
                    stalled=decision.held,
                    elapsed_s=elapsed_s,
                )
                now_ns = time.monotonic_ns()
                act_result = await _call_user_callback(
                    act, decision.action, act_ctx, executor=callback_executor
                )
                accepted = _accepted_action(act_result, decision.action)
                last_action = accepted
                steps_done += 1
                if decision.should_record:
                    ep.step(
                        state=state_vec,
                        action=accepted,
                        images=images or None,
                        action_source=decision.action_source,
                        intervention=decision.intervention,
                        monotonic_ns=now_ns,
                    )
                if monitor is not None:
                    publish_fn = getattr(monitor, "publish", None)
                    if callable(publish_fn):
                        with suppress(Exception):
                            publish_fn(
                                images=images or None,
                                state=state_vec,
                                in_teleop=(decision.mode == "teleop_only"),
                                mode_label=decision.mode,
                                monotonic_ns=now_ns,
                            )
                    intent_fn = getattr(monitor, "consume_episode_intent", None)
                    if callable(intent_fn):
                        remote_outcome = intent_fn()
                        if remote_outcome is not None:
                            final_outcome = remote_outcome
                            stop_reason = "act_callback"
                            break
                if isinstance(act_result, ActResult) and act_result.outcome is not None:
                    final_outcome = act_result.outcome
                if _act_done(act_result):
                    stop_reason = "act_callback"
                    break
                if not real_time:
                    await asyncio.sleep(0)
            ep_summary = ep.finish(outcome=final_outcome)
    except (asyncio.CancelledError, KeyboardInterrupt):
        stop_reason = "interrupted"
        raise
    finally:
        if teleop_engaged:
            open_sessions.set_teleop_active(False)
        callback_executor.shutdown(wait=True, cancel_futures=True)
    return RecordResult(
        steps=steps_done,
        elapsed_s=time.monotonic() - run_started,
        stop_reason=stop_reason,
        episode=ep_summary,
    )


def record(
    *,
    task: str,
    observe: Callable[[RunContext], Any],
    act: Callable[[Sequence[float], RunContext], ActResult | bool | None],
    teleop: TeleopFn,
    recorder: Recorder,
    monitor: Any | None = None,
    fps: float | None = None,
    max_steps: int | None = None,
    real_time: bool = True,
    blend_steps: int = 5,
    max_step: float | None = None,
    engage_tolerance: float | None = None,
    on_engage_refused: EngageRefusedFn | None = None,
    extract: ExtractFn | None = None,
    outcome: Outcome | None = None,
) -> RecordResult:
    """Synchronous cold-start teleoperation recording loop (``policy=None``, zero GPU sessions)."""
    if max_steps is not None and (type(max_steps) is not int or max_steps < 1):
        raise ValueError("max_steps must be a positive integer or None")
    rate_hz = float(recorder.fps if fps is None else fps)
    if not math.isfinite(rate_hz) or rate_hz <= 0.0:
        raise ValueError(f"fps must be positive, got {rate_hz!r}")
    period_s = 1.0 / rate_hz
    arbiter = ClutchArbiter(
        has_policy=False,
        blend_steps=blend_steps,
        max_step=max_step,
        engage_tolerance=engage_tolerance,
        on_engage_refused=on_engage_refused,
    )
    run_started = time.monotonic()
    last_action: tuple[float, ...] | None = None
    steps_done = 0
    stop_reason: Literal["act_callback", "step_limit", "interrupted", "error"] = "step_limit"
    ep_summary: EpisodeSummary | None = None
    final_outcome: Outcome | None = outcome
    teleop_engaged = False

    try:
        with recorder.episode(task=task) as ep:
            started = time.monotonic()
            for step_idx in (count() if max_steps is None else range(max_steps)):
                if real_time:
                    delay = started + step_idx * period_s - time.monotonic()
                    if delay > 0:
                        time.sleep(delay)
                elapsed_s = time.monotonic() - started
                ctx = RunContext(
                    action_index=step_idx,
                    observation_id=step_idx,
                    actions_remaining=0,
                    stalled=False,
                    elapsed_s=elapsed_s,
                )
                obs = observe(ctx)
                state_vec, images = extract_step_data(obs, extract=extract, recording=True)
                hold_pose = state_vec
                if last_action is None:
                    last_action = hold_pose

                step_ctx = arbiter.make_context(
                    step=step_idx,
                    state=state_vec,
                    last_action=last_action,
                    elapsed_s=elapsed_s,
                )
                raw_teleop = teleop(step_ctx)
                teleop_target = (
                    _to_finite_tuple("teleop", raw_teleop) if raw_teleop is not None else None
                )
                decision = arbiter.decide(
                    teleop_target=teleop_target,
                    policy_action=None,
                    policy_ready=False,
                    hold_pose=hold_pose,
                    last_action=last_action,
                )
                is_tel = decision.mode == "teleop_only"
                if is_tel != teleop_engaged:
                    teleop_engaged = is_tel
                    open_sessions.set_teleop_active(is_tel)
                act_ctx = RunContext(
                    action_index=step_idx,
                    observation_id=step_idx,
                    actions_remaining=0,
                    stalled=decision.held,
                    elapsed_s=elapsed_s,
                )
                now_ns = time.monotonic_ns()
                act_result = act(decision.action, act_ctx)
                accepted = _accepted_action(act_result, decision.action)
                last_action = accepted
                steps_done += 1
                if decision.should_record:
                    ep.step(
                        state=state_vec,
                        action=accepted,
                        images=images or None,
                        action_source=decision.action_source,
                        intervention=decision.intervention,
                        monotonic_ns=now_ns,
                    )
                if monitor is not None:
                    publish_fn = getattr(monitor, "publish", None)
                    if callable(publish_fn):
                        with suppress(Exception):
                            publish_fn(
                                images=images or None,
                                state=state_vec,
                                in_teleop=(decision.mode == "teleop_only"),
                                mode_label=decision.mode,
                                monotonic_ns=now_ns,
                            )
                    intent_fn = getattr(monitor, "consume_episode_intent", None)
                    if callable(intent_fn):
                        remote_outcome = intent_fn()
                        if remote_outcome is not None:
                            final_outcome = remote_outcome
                            stop_reason = "act_callback"
                            break
                if isinstance(act_result, ActResult) and act_result.outcome is not None:
                    final_outcome = act_result.outcome
                if _act_done(act_result):
                    stop_reason = "act_callback"
                    break
            ep_summary = ep.finish(outcome=final_outcome)
    finally:
        if teleop_engaged:
            open_sessions.set_teleop_active(False)
    return RecordResult(
        steps=steps_done,
        elapsed_s=time.monotonic() - run_started,
        stop_reason=stop_reason,
        episode=ep_summary,
    )
