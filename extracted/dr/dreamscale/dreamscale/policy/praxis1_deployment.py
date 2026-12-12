"""A Praxis-1 deployment's server-described contract: each session's deployment block
is its checkpoint's own robot (cameras by role, widths, joint names, grippers, units), read as
the server sends it.

The session is the catalog Praxis-1 pools' (``praxis_episode_v1``): the unit keeps the episode,
every executed step's frames ride ahead (``episode_tick_steps`` 1), each request carries the
states of the steps executed since the last one (``measured_state_steps`` 24), and the robot
replans with rows still queued (``min_replan_steps``); 24 rows a chunk, at most 21 executed.

RTC is off, or trained (experimental): the shared late-bound prefix contract, each
request carrying at most ``rtc_max_delay`` committed rows, the deployment's cap in whole 4-row
action tokens within what its export trained."""

from __future__ import annotations

from dataclasses import dataclass

from dreamscale_core.praxis import (
    ASYNC_MAX_STALE_ROWS,
    DEFAULT_MODE,
    FIRST_CHUNK_ROWS,
)
from dreamscale_core.praxis1_deploy import (
    ACTION_HORIZON,
    ACTION_HZ,
    EXECUTION_HORIZON,
    HOLD,
    MAX_CAMERAS,
    MAX_DIM,
    MIN_REPLAN_STEPS,
    NORMALIZED_GRIPPER_UNITS,
    PRAXIS1_BASE_MODEL,
    RTC_MAX_PREFIX_ROWS,
    RTC_TOKEN_ROWS,
    SINGLE_ARM_WRIST_ROLES,
    SO101_GRIPPER_UNITS,
    Praxis1Camera,
    rtc_contract_for,
)
from dreamscale_core.praxis1_deploy import (
    ALL_WIRE_IMAGES as _ALL_WIRE_LAYOUTS,
)
from dreamscale_core.praxis1_deploy import (
    WIRE_IMAGE as _WIRE_LAYOUT,
)
from dreamscale_core.praxis1_deploy import (
    WIRE_IMAGES as _WIRE_LAYOUTS,
)
from dreamscale_transport.images import WireImage

from dreamscale.deploy_bases.session import build_runtime_contract, parse_deployment_core
from dreamscale.policy.xarm7_observation import xarm7_observation

WIRE_IMAGE = WireImage.from_layout(_WIRE_LAYOUT)
WIRE_IMAGES = {mode: WireImage.from_layout(layout) for mode, layout in _WIRE_LAYOUTS.items()}
ALL_WIRE_IMAGES = tuple(WireImage.from_layout(layout) for layout in _ALL_WIRE_LAYOUTS)


def _rtc_valid(method, cap, trained) -> bool:
    """Off with no cap, or trained with a cap of whole action tokens within what the export
    trained (``trained_rtc_max_delay``, where the server says)."""
    if method == "off":
        return cap is None
    bound = RTC_MAX_PREFIX_ROWS
    if trained is not None:
        if type(trained) is not int or not 0 < trained <= RTC_MAX_PREFIX_ROWS:
            return False
        bound = trained
    return (method == "trained" and type(cap) is int and RTC_TOKEN_ROWS <= cap <= bound
            and cap % RTC_TOKEN_ROWS == 0)


def _parse_grippers(data: dict) -> tuple[int, ...] | None:
    if "grippers" not in data:
        return ()
    raw = data["grippers"]
    if not isinstance(raw, (list, tuple)):
        return None
    return tuple(raw)


def _joint_groups(action_dim: int, grippers: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    """Partition non-gripper action indices into contiguous joint groups."""
    grips = set(grippers)
    groups: list[tuple[int, ...]] = []
    run: list[int] = []
    for i in range(action_dim):
        if i in grips:
            if run:
                groups.append(tuple(run))
                run = []
        else:
            run.append(i)
    if run:
        groups.append(tuple(run))
    return tuple(groups)


@dataclass(frozen=True)
class Praxis1SessionDeployment:
    id: str
    cameras: tuple[Praxis1Camera, ...]
    state_dim: int
    action_dim: int
    action_horizon: int
    executed_actions: int
    action_hz: float
    action_space: str
    joint_unit: str | None
    grippers: tuple[int, ...] = ()
    gripper_unit: str | None = None
    # Off, or trained: the late-bound prefix, at most ``rtc_max_delay`` committed rows held.
    rtc_method: str = "off"
    rtc_max_delay: int | None = None
    wire_image: WireImage = WIRE_IMAGE
    preset: str = "custom"
    layout: None = None
    robot: None = None

    @property
    def camera_keys(self):
        return tuple(camera.key for camera in self.cameras)

    @property
    def joints(self):
        return self.action_space == "absolute_joint_position"

    @property
    def normalized_gripper_indices(self) -> tuple[int, ...]:
        return self.grippers if self.gripper_unit in ("normalized", "normalized_0_1") else ()

    @property
    def so101_cameras(self) -> tuple[str, ...] | None:
        """Camera keys (side, or side + wrist) when `dreamscale run so101` drives this."""
        return so101_camera_keys(self)

    @classmethod
    def from_json(cls, data):
        result = cls(**parse_deployment_core(
            data, base_model=PRAXIS1_BASE_MODEL, label="Praxis-1", keys=("action_horizon",),
            camera=lambda camera: Praxis1Camera.model_validate(camera, strict=False),
            extra=lambda data: {
                "joint_unit": data.get("joint_unit"),
                "grippers": _parse_grippers(data),
                "gripper_unit": data.get("gripper_unit"),
                "rtc_method": data.get("rtc_method"),
                "rtc_max_delay": data.get("rtc_max_delay"),
                "wire_image": (
                    WIRE_IMAGE if data.get("wire_image") is None
                    else WireImage.from_json(data["wire_image"])
                ),
            },
        ))
        if (
            any(type(value) is not int or not 1 <= value <= bound for value, bound in (
                (result.state_dim, MAX_DIM), (result.action_dim, MAX_DIM),
                (result.executed_actions, EXECUTION_HORIZON),
            ))
            or result.action_horizon != ACTION_HORIZON
            or isinstance(result.action_hz, bool)
            or not isinstance(result.action_hz, int | float)
            or result.action_hz != ACTION_HZ
            or not isinstance(result.action_space, str) or result.action_space not in HOLD
            or (result.joints and not result.joint_unit)
            or (result.joint_unit is not None
                and (not isinstance(result.joint_unit, str)
                     or not 1 <= len(result.joint_unit) <= 32))
            or (result.gripper_unit is not None
                and (not isinstance(result.gripper_unit, str)
                     or not 1 <= len(result.gripper_unit) <= 32))
            or result.grippers is None
            or any(type(i) is not int or not 0 <= i < result.action_dim for i in result.grippers)
            or len(set(result.grippers)) != len(result.grippers)
            or not 1 <= len(result.cameras) <= MAX_CAMERAS
            or len(set(result.camera_keys)) != len(result.cameras)
            or result.wire_image not in ALL_WIRE_IMAGES
            or not _rtc_valid(result.rtc_method, result.rtc_max_delay,
                              data.get("trained_rtc_max_delay"))
        ):
            raise ValueError("invalid Praxis-1 deployment shape or action contract")
        return result


def runtime_contract(resolved, deployment):
    if not isinstance(deployment, Praxis1SessionDeployment):
        deployment = Praxis1SessionDeployment.from_json(deployment)
    groups = (
        _joint_groups(deployment.action_dim, deployment.grippers)
        if deployment.joints and deployment.joint_unit in {"rad", "deg"}
        else ()
    )
    return build_runtime_contract(
        resolved, deployment, label="Praxis-1",
        # Trained: the session runs the late-bound prefix contract, so the policy's queue sends
        # its committed rows (at most the deployment's cap); off: no RTC.
        rtc_contract=rtc_contract_for(deployment.rtc_method),
        hold_behavior=HOLD[deployment.action_space],
        chunk_size=deployment.action_horizon,
        action_hz=deployment.action_hz,
        fixed_rate=True,
        joint_unit=deployment.joint_unit,
        wire_image=deployment.wire_image,
        episode_tick_steps=1,
        measured_state_steps=ACTION_HORIZON,
        min_replan_steps=MIN_REPLAN_STEPS,
        min_chunk_rows=FIRST_CHUNK_ROWS,
        hold_last_command=True,
        default_mode="async" if deployment.rtc_method == "trained" else DEFAULT_MODE,
        async_max_stale_rows=ASYNC_MAX_STALE_ROWS,
        **(
            {
                "joint_groups": groups,
                "gripper_indices": deployment.grippers,
                "normalized_gripper_indices": deployment.normalized_gripper_indices,
                "default_smoothing": "continuation",
            }
            if groups
            else {}
        ),
    )


# Robot-runner camera role maps for Praxis-1 joint-target fine-tunes.
BIMANUAL_ROLES = {"top": "base", "left": "left_wrist", "right": "right_wrist"}
XARM7_ROLES = BIMANUAL_ROLES
YAM_ROLES = BIMANUAL_ROLES
YAM_WIDTH = 14
XARM7_WIDTH = 16
FRANKA_WIDTH = 8
SO101_WIDTH = 6


def _get(value, key):
    from collections.abc import Mapping

    return value.get(key) if isinstance(value, Mapping) else getattr(value, key, None)


def _bimanual_camera_keys(deployment, width: int) -> dict[str, str] | None:
    cameras = tuple(_get(deployment, "cameras") or ())
    by_role = {str(_get(camera, "role")): str(_get(camera, "key")) for camera in cameras}
    if (
        _get(deployment, "action_space") != "absolute_joint_position"
        or _get(deployment, "joint_unit") != "rad"
        or _get(deployment, "gripper_unit") not in NORMALIZED_GRIPPER_UNITS
        or not _get(deployment, "state_dim") == _get(deployment, "action_dim") == width
        or len(cameras) != len(BIMANUAL_ROLES)
        or set(by_role) != set(BIMANUAL_ROLES.values())
    ):
        return None
    return {rig: by_role[role] for rig, role in BIMANUAL_ROLES.items()}


def yam_camera_keys(deployment) -> dict[str, str] | None:
    """The deployment's camera key for each of the bimanual YAM rig's cameras (top, left, right),
    by role, when `dreamscale run yam` drives it, else None."""
    return _bimanual_camera_keys(deployment, YAM_WIDTH)


def xarm7_camera_keys(deployment) -> dict[str, str] | None:
    """The deployment's camera key for each of the xArm 7 rig's cameras (top, left = fore
    wrist, right = aft wrist), by the roles its export trained, when `dreamscale run xarm7`
    drives it, else None: sixteen joint targets in radians with 0–1 grippers, one camera per
    role. ``deployment`` is a deployment row's ``embodiment`` or a session's
    Praxis1SessionDeployment."""
    return _bimanual_camera_keys(deployment, XARM7_WIDTH)


def so101_camera_keys(deployment) -> tuple[str, ...] | None:
    """The deployment's camera keys for SO-101's side (and optional wrist) cameras when
    `dreamscale run so101` drives it, else None: six joint targets in degrees, 1 or 2 views."""
    cameras = tuple(_get(deployment, "cameras") or ())
    by_role = {str(_get(camera, "role")): str(_get(camera, "key")) for camera in cameras}
    if (
        _get(deployment, "action_space") != "absolute_joint_position"
        or _get(deployment, "joint_unit") != "deg"
        or _get(deployment, "gripper_unit") not in SO101_GRIPPER_UNITS
        or not _get(deployment, "state_dim") == _get(deployment, "action_dim") == SO101_WIDTH
        or len(by_role) != len(cameras)
        or "base" not in by_role
    ):
        return None
    if len(cameras) == 1:
        return (by_role["base"],)
    if len(cameras) == 2:
        wrist = next((by_role[r] for r in SINGLE_ARM_WRIST_ROLES if r in by_role), None)
        if wrist is not None:
            return (by_role["base"], wrist)
    return None


def franka_camera_keys(deployment) -> dict[str, str] | None:
    """The deployment's camera keys for a Franka rig's exterior_1 and wrist cameras when
    `dreamscale run franka` drives it, else None: eight joint targets in radians with 0–1
    gripper, base + wrist views."""
    cameras = tuple(_get(deployment, "cameras") or ())
    by_role = {str(_get(camera, "role")): str(_get(camera, "key")) for camera in cameras}
    if (
        _get(deployment, "action_space") != "absolute_joint_position"
        or _get(deployment, "joint_unit") != "rad"
        or _get(deployment, "gripper_unit") not in NORMALIZED_GRIPPER_UNITS
        or not _get(deployment, "state_dim") == _get(deployment, "action_dim") == FRANKA_WIDTH
        or len(cameras) != 2
        or len(by_role) != 2
        or "base" not in by_role
    ):
        return None
    wrist = next((by_role[r] for r in SINGLE_ARM_WRIST_ROLES if r in by_role), None)
    if wrist is None:
        return None
    return {"exterior_1": by_role["base"], "wrist": wrist}


def yam_deployment_observe(rig, runner):
    """`dreamscale run yam`'s observe for a Praxis-1 deployment: the rig's top/left/right frames
    under the connected deployment's camera keys, and the 14 joint values as state."""
    from dreamscale import errors
    from dreamscale.hardware.yam_runner import YamDeploymentObservation

    def observe(ctx=None):
        keys = yam_camera_keys(getattr(runner().policy, "deployment", None))
        if keys is None:
            raise errors.DreamscaleError(errors.ErrorInfo(
                code="invalid_deployment",
                problem="this deployment isn't bimanual YAM joint targets from base, left "
                "wrist and right wrist cameras",
                cause="`dreamscale run yam` drives Praxis-1 deployments of bimanual YAM "
                "recordings only",
                fix="drive it from Python: dreamscale.connect(...), then policy.next_action(...)",
            ))
        return YamDeploymentObservation(rig.observe(ctx), keys)

    return observe


def franka_deployment_observe(rig, runner):
    """`dreamscale run franka`'s observe for a Praxis-1 deployment: the rig's exterior_1 and wrist
    frames under the connected deployment's camera keys, and the 8 joint values as state."""
    from dreamscale import errors
    from dreamscale.hardware.franka_runner import FrankaDeploymentObservation

    def observe(ctx=None):
        keys = franka_camera_keys(getattr(runner().policy, "deployment", None))
        if keys is None:
            raise errors.DreamscaleError(errors.ErrorInfo(
                code="invalid_deployment",
                problem="this deployment isn't Franka joint targets from base and wrist cameras",
                cause="`dreamscale run franka` drives Praxis-1 deployments of Franka recordings "
                "only",
                fix="drive it from Python: dreamscale.connect(...), then policy.next_action(...)",
            ))
        return FrankaDeploymentObservation(rig.observe(ctx), keys)

    return observe


def xarm7_deployment_observe(rig, runner):
    """`dreamscale run xarm7`'s observe for a Praxis-1 deployment: the rig's frames under the
    connected deployment's keys, letterboxed as recorded, and the rig's state as read.
    ``runner``: () -> the task runner."""
    from dreamscale import errors

    def observe(ctx=None):
        keys = xarm7_camera_keys(getattr(runner().policy, "deployment", None))
        if keys is None:
            raise errors.DreamscaleError(errors.ErrorInfo(
                code="invalid_deployment",
                problem="this deployment isn't bimanual xArm 7 joint targets from base, left "
                "wrist and right wrist cameras",
                cause="`dreamscale run xarm7` drives Praxis-1 deployments of bimanual xArm 7 "
                "recordings only",
                fix="drive it from Python: dreamscale.connect(...), then policy.next_action(...)",
            ))
        return xarm7_observation(rig.observe(ctx), keys)

    return observe
