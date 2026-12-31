"""`dreamscale run so101`: the attended runner over one SO-101 arm.

Connect the arm, then for each instruction: home (when a home pose is saved),
preview one plan (nothing moves), run until Ctrl+C, hold, and return home. The arm
holds its pose when the command exits; `dreamscale robots so101 release` ends that.
SO-101 contributes its models, its rig and its setup check; everything else is
dreamscale.attended.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import Any

from dreamscale import errors
from dreamscale.attended.lifecycle import safe_printer
from dreamscale.attended.runner import (
    AttendedTaskRunner,
    _close_quietly,
    run_attended,
    task_instructions,
    validate_run_options,
)
from dreamscale.config import load_config
from dreamscale.embodiments import SO101
from dreamscale.hardware.so101_rig import (
    DEFAULT_MAX_JOINT_STEP,
    DEFAULT_MAX_JOINT_VELOCITY,
    So101Rig,
)
from dreamscale.model_names import listed_model, public_model
from dreamscale.policy.deployment import runs_robot_deployments
from dreamscale.policy.exported_deployments import exported_base
from dreamscale.policy.remote import aconnect
from dreamscale.policy.runtime.action_smoothing import resolve_action_smoothing
from dreamscale.policy.runtime.contract import follows_server_contract
from dreamscale.policy.runtime.savgol import resolve_savgol

SO101_RUN_MODELS = SO101.policy_models
_LISTED_AS = ("SO-101", "robot")  # this robot in GET /v1/models ``runs_on``
COMMAND = "dreamscale run so101"


class DeploymentObservation:
    """An SO-101 observation for a deployment that names its own cameras (FLUX 3 Action,
    Praxis-1, GR00T N1.7): the side (and optional wrist) frames under the deployment's keys,
    the six joints as its state. Anything else reads the SO-101 observation it wraps."""

    def __init__(self, observation: Any, keys: tuple[str, ...]) -> None:
        self.observation, self.keys = observation, keys

    def __getattr__(self, name: str) -> Any:
        return getattr(self.observation, name)

    @property
    def state(self) -> tuple[float, ...]:
        """Its state vector (the history window's measured ticks read it)."""
        return self.observation.joint_positions

    def to_wire(self, *, session_id: str, observation_id: int, instruction: str):
        from dreamscale import robot

        cameras = {self.keys[0]: self.observation.side_frame}
        if len(self.keys) == 2:
            if self.observation.wrist_frame is None:
                raise errors.DreamscaleError(errors.ErrorInfo(
                    code="invalid_deployment",
                    problem="this deployment needs both side and wrist cameras",
                    cause="no wrist camera is configured on this SO-101 rig",
                    fix="configure a wrist camera with `dreamscale robots so101 setup`",
                ))
            cameras[self.keys[1]] = self.observation.wrist_frame
        return robot.observation(
            cameras=cameras,
            state=self.observation.joint_positions,
            actions_remaining=self.observation.actions_remaining,
        ).to_wire(session_id=session_id, observation_id=observation_id, instruction=instruction)


def deployment_observe(rig: Any, runner: Callable[[], Any]) -> Callable[..., Any]:
    """The rig's observations for the connected deployment's cameras (so101_camera_keys)."""
    from dreamscale.policy.flux3_deployment import so101_camera_keys

    def observe(ctx=None):
        deployment = getattr(runner().policy, "deployment", None)
        # A deployment that names its SO-101 cameras itself (GR00T N1.7's preset), else FLUX's
        # BFL layout.
        keys = (deployment.so101_cameras if hasattr(deployment, "so101_cameras")
                else so101_camera_keys(deployment))
        if keys is None:
            raise errors.DreamscaleError(errors.ErrorInfo(
                code="invalid_deployment",
                problem="this deployment isn't SO-101 joint targets from scene and wrist cameras",
                cause=f"`{COMMAND}` drives SO-101 deployments in degrees only",
                fix="drive it from Python: dreamscale.connect(...), then policy.next_action(...)",
            ))
        return DeploymentObservation(rig.observe(ctx), keys)

    return observe


def _default_robot_factory() -> Any:
    """The SO-101 arm alone: its cameras come from the rig file (rig_cameras)."""
    from dreamscale.hardware.lerobot_so101 import create_so101
    from dreamscale.optional import require_so101_extra

    require_so101_extra()
    config = load_config()
    if config.robot_port is None:
        raise errors.catalog("so101_not_set_up")
    return create_so101(
        port=config.robot_port, calibration_path=config.calibration_path, include_camera=False,
    )


def _runs_on_so101(model: str, checkpoint: str | None) -> bool:
    return model in SO101_RUN_MODELS or (runs_robot_deployments(model) and bool(checkpoint))


def _listed_for_so101(model: str, checkpoint: str | None) -> bool:
    """A shared model or custom deployment this SDK has no contract for: shared models must
    be listed on SO-101 in GET /v1/models; custom deployments are checked once connected
    (their session contract must act in single-arm hand poses)."""
    if not follows_server_contract(model):
        return False
    if checkpoint not in (None, "base"):
        return True
    row = listed_model(model)
    return row is not None and row.get("billing") != "per_token" and any(
        (place.get("name"), place.get("kind")) == _LISTED_AS for place in row.get("runs_on") or ()
    )


def _camera_roles_for(model: str, mapped_roles, *, tool_pose: bool) -> tuple[str, ...]:
    if tool_pose:
        roles = tuple(role for role in SO101.camera_roles if role in set(mapped_roles))
        if "side" not in roles:
            raise errors.catalog("so101_not_set_up")
        return roles
    try:
        return SO101.roles_for(model or SO101_RUN_MODELS[0], mapped_roles)
    except ValueError as exc:
        raise errors.catalog("so101_not_set_up") from exc


def rig_cameras(robot_factory, model=None, *, tool_pose: bool = False):
    """The rig file's cameras for the stock robot; a custom robot_factory brings its own
    (capture_frames). Raises so101_not_set_up when required cameras are unmapped."""
    if robot_factory is not _default_robot_factory:
        return None
    from dreamscale.hardware.so101_config import load_config as load_rig

    rig = load_rig()
    _camera_roles_for(model or SO101_RUN_MODELS[0], rig.roles, tool_pose=tool_pose)
    return rig


class So101TaskRunner(AttendedTaskRunner):
    """The attended runner for one SO-101 rig connection; supports optional hand-pose adapters."""

    def __init__(self, rig, *, end_effector_adapter=None, observe=None, **options):
        self._adapted = getattr(end_effector_adapter, "require_session", None) is not None
        contract = options.pop("execution_contract", None)
        if self._adapted:
            observe = observe or (lambda ctx: end_effector_adapter.observe(rig.observe(ctx)))
            contract = contract or end_effector_adapter.provisional_contract()
        super().__init__(
            rig,
            embodiment=SO101,
            observe=observe,
            end_effector_adapter=end_effector_adapter,
            execution_contract=contract,
            **options,
        )

    @property
    def execution_contract(self):
        bound = getattr(getattr(self, "policy", None), "execution_contract", None)
        if getattr(self, "_adapted", False) and bound is not None:
            return bound
        return self._execution_contract

    @execution_contract.setter
    def execution_contract(self, contract):
        self._execution_contract = contract

    async def _connect_policy(self, on_progress):
        policy = await super()._connect_policy(on_progress)
        check = getattr(self.end_effector_adapter, "require_session", None)
        if self._adapted and check is not None:
            try:
                check(policy)
            except BaseException:
                await _close_quietly(policy)
                raise
        return policy


def so101_preflight(config, home, *, cameras=None, print_fn=print) -> None:
    """What every SO-101 run (policy or LLM) shows before the arm is armed."""
    if cameras is not None:
        views = ", ".join(f"{role} {cameras.camera(role).id}" for role in cameras.roles)
    else:
        views = f"side {config.camera_index}, wrist {config.wrist_camera_index}"
    print_fn(
        f"Confirm the camera views before connecting. Arm: SO-101 on "
        f"{config.robot_port or 'no configured port'}; cameras {views}."
    )
    if home is None:
        print_fn(
            "No home pose saved: the arm starts and ends each task where it is. "
            f"Save one with `{errors.COMMAND_HOME} --set`."
        )


def run_so101(
    *,
    model: str,
    instruction: str | list[str] | None = None,
    mode: str = "auto",
    max_actions: int | None = None,
    keep_warm: int = 300,
    region: str = "available",
    provider: str | None = None,
    speed: str | None = None,
    rtc: str = "auto",
    checkpoint: str | None = None,
    context: str = "auto",
    max_joint_step: float = DEFAULT_MAX_JOINT_STEP,
    max_joint_velocity: float = DEFAULT_MAX_JOINT_VELOCITY,
    action_smoothing: str = "auto",
    smoothing_new_weight: float | None = None,
    smoothing_correction_steps: int | None = None,
    smoothing_reference_speed: float | None = None,
    smoothing_time_scale: float | None = None,
    savgol: bool = False,
    trace_dir=None,
    trace_images: bool = False,
    hud: bool = False,
    hud_job: str | None = None,
    recorder: Any = None,
    connect: Callable[..., Any] = aconnect,
    steady_send: int | None = None,
    robot_factory: Callable[[], Any] = _default_robot_factory,
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
    hud_platform: Any = None,
    read_line: Callable[[str], Any] | None = None,
    rig_options: dict[str, Any] | None = None,
    end_effector_adapter: Any = None,
) -> None:
    print_fn = safe_printer(print_fn)
    instruction = task_instructions(instruction)
    if steady_send is not None:  # the preview and the task loop share this connection
        connect = partial(connect, steady_send=steady_send)
    # A π0.5 or FLUX 3 Action deployment built for SO-101 runs here too, as does any shared
    # model listed on SO-101 (or unknown-base deployment) whose server acts in hand poses.
    tool_pose = not _runs_on_so101(model, checkpoint)
    if tool_pose and not _listed_for_so101(model, checkpoint):
        raise ValueError(f"{public_model(model)} doesn't run on SO-101. {errors.SEE_MODELS}")
    contract, strategy = validate_run_options(
        model, label=SO101.label, mode=mode, region=region, provider=provider, speed=speed,
        keep_warm=keep_warm, rtc=rtc, context=context, max_actions=max_actions,
        trace_dir=trace_dir, trace_images=trace_images, action_smoothing=action_smoothing,
        smoothing_new_weight=smoothing_new_weight,
        smoothing_correction_steps=smoothing_correction_steps,
        smoothing_reference_speed=smoothing_reference_speed,
        smoothing_time_scale=smoothing_time_scale,
        savgol=savgol,
    )
    if tool_pose and mode == "auto":
        # Sync by default for server-contract hand-pose runs so slow answers are never dropped
        # stale; explicit --mode async still works on low-latency servers.
        mode = "sync"
    resolve_action_smoothing(strategy, contract)
    resolve_savgol(strategy.savgol, contract, allow_preview=True)
    from dreamscale.homing import _valid_pose

    config = load_config()
    home = [float(v) for v in config.home_position] if _valid_pose(
        config.home_position
    ) else None
    resolved = {}

    def cameras():
        # Read when the arm is about to be used, as the robot itself is.
        if "rig" not in resolved:
            resolved["rig"] = rig_cameras(robot_factory, model, tool_pose=tool_pose)
        return resolved["rig"]

    hud_session = None
    if hud:
        from dreamscale.integrations.hud_recorder import HudJob

        hud_session = HudJob(
            model=model, robot=SO101.label, name=hud_job, platform=hud_platform,
            print_fn=print_fn,
        )

    def preflight():
        so101_preflight(config, home, cameras=cameras(), print_fn=print_fn)

    def make_rig():
        camera_config = cameras()
        camera_roles = (
            _camera_roles_for(model, camera_config.roles, tool_pose=tool_pose)
            if camera_config is not None
            else SO101.camera_roles
        )
        return So101Rig(
            robot_factory,
            calibration_path=config.calibration_path,
            home=home,
            max_joint_step=max_joint_step,
            max_joint_velocity=max_joint_velocity,
            cameras={"side": config.camera_index, "wrist": config.wrist_camera_index},
            camera_config=camera_config,
            camera_roles=camera_roles,
            gripper_range=getattr(camera_config, "gripper_range", None),
            retry_command=COMMAND,
            print_fn=print_fn,
            **(rig_options or {}),
        )

    def make_runner(rig, lifecycle):
        adapter = end_effector_adapter
        if tool_pose and adapter is None:
            from dreamscale.hardware.so101_tool_pose import So101ToolPoseAdapter

            adapter = So101ToolPoseAdapter(
                model=model,
                gripper_range=getattr(rig, "gripper_range", None),
                available_roles=getattr(rig, "camera_roles", SO101.camera_roles),
                use_deployment_cameras=bool(checkpoint),
            )
        # A deployment naming its own cameras (FLUX) takes the rig's frames under its keys.
        names_cameras = exported_base(model) is not None
        runner_cls = So101TaskRunner if adapter is not None else AttendedTaskRunner
        runner_kwargs = {
            "observe": deployment_observe(rig, lambda: runner) if names_cameras else None,
            "lifecycle": lifecycle,
            "model": model,
            "connect": connect,
            "mode": mode,
            "keep_warm": keep_warm,
            "region": region,
            "provider": provider,
            "speed": speed,
            "rtc": rtc,
            "checkpoint": checkpoint,
            "context": context,
            "print_fn": print_fn,
            "strategy": strategy,
            "trace_dir": trace_dir,
            "trace_images": trace_images,
            "hud": hud_session,
            "recorder": recorder,
        }
        if adapter is not None:
            runner_kwargs["end_effector_adapter"] = adapter
        else:
            runner_kwargs["embodiment"] = SO101
        runner = runner_cls(rig, **runner_kwargs)
        return runner

    try:
        run_attended(
            embodiment=SO101,
            preflight=preflight,
            make_rig=make_rig,
            make_runner=make_runner,
            instruction=instruction,
            max_actions=max_actions,
            input_fn=input_fn,
            print_fn=print_fn,
            read_line=read_line,
        )
    finally:
        if hud_session is not None:
            hud_session.close()
        if recorder is not None:
            recorder.close()
