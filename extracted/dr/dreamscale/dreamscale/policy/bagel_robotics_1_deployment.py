"""A Bagel-Robotics-1 deployment's server-described contract
(dreamscale_core.bagel_robotics_1_deploy): each session's deployment block is its checkpoint's own
robot (cameras by role, widths, names, grippers, units), read as the server sends it.

The unit keeps the episode: every tick's frames ride ahead (``episode_tick_steps`` 1), each
request names its step, and the unit composes the history the model reads from them. 32 rows a
chunk at 25 Hz, 16 executed, run to their end before the next request (sync): the unit blends
each chunk's first 16 rows with what the last one predicted for them, which an earlier replan
would misalign. Each camera travels at its own wire image (``wire_images``, in the block).
"""

from __future__ import annotations

from dataclasses import dataclass

from dreamscale_core.bagel_robotics_1_deploy import (
    ACTION_HORIZON,
    BAGEL_ROBOTICS_1_BASE_MODEL,
    CAMERA_ROLES,
    EXECUTION_HORIZON,
    HOLD,
    MAX_DIM,
    MAX_ROBOT_DIM,
    MAX_RTC_DELAY,
    MIN_REPLAN_STEPS,
    MIN_RTC_DELAY,
    SUPPORTED_ACTION_HZ,
    TRAINED_RTC_CONTRACT,
)
from dreamscale_core.bagel_robotics_1_deploy import (
    WIRE_IMAGES as _WIRE_LAYOUTS,
)


def _rtc_valid(method, cap, trained) -> bool:
    """Off with no cap, or trained with a prefix cap in 1..trained_rtc_max_delay (<= 15)."""
    if method == "off":
        return cap is None
    bound = MAX_RTC_DELAY
    if trained is not None:
        if type(trained) is not int or not MIN_RTC_DELAY <= trained <= MAX_RTC_DELAY:
            return False
        bound = trained
    return method == "trained" and type(cap) is int and MIN_RTC_DELAY <= cap <= bound


@dataclass(frozen=True)
class BagelRobotics1Camera:
    key: str
    role: str
    feature: str | None = None


@dataclass(frozen=True)
class BagelRobotics1SessionDeployment:
    """A session's deployment block: its checkpoint's robot, as the server sends it."""

    id: str
    cameras: tuple[BagelRobotics1Camera, ...]
    state_dim: int
    action_dim: int
    action_horizon: int
    executed_actions: int
    action_hz: float
    action_space: str
    joint_unit: str | None
    rtc_method: str = "off"
    rtc_max_delay: int | None = None
    preset: str = "custom"
    layout: None = None
    robot: None = None

    @property
    def camera_keys(self):
        return tuple(camera.key for camera in self.cameras)

    @property
    def joints(self):
        return self.action_space == "absolute_joint_position"

    @classmethod
    def from_json(cls, data) -> BagelRobotics1SessionDeployment:
        if not isinstance(data, dict) or data.get("base_model") != BAGEL_ROBOTICS_1_BASE_MODEL:
            raise ValueError("the server returned no Bagel-Robotics-1 deployment contract")
        try:
            result = cls(
                **{key: data[key] for key in (
                    "id", "state_dim", "action_dim", "action_horizon", "executed_actions",
                    "action_hz", "action_space",
                )},
                cameras=tuple(BagelRobotics1Camera(key=str(camera["key"]),
                                                   role=str(camera["role"]),
                                                   feature=camera.get("feature"))
                              for camera in data["cameras"]),
                joint_unit=data.get("joint_unit"),
                rtc_method=data.get("rtc_method", "off"),
                rtc_max_delay=data.get("rtc_max_delay"),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("incomplete Bagel-Robotics-1 deployment contract") from error
        roles = [camera.role for camera in result.cameras]
        images = data.get("wire_images")
        expected = {camera.key: _WIRE_LAYOUTS[camera.role].to_json()
                    for camera in result.cameras if camera.role in _WIRE_LAYOUTS}
        if (
            data.get("layout", "joint") not in ("joint", "ee_pose")
            or any(type(value) is not int or not 1 <= value <= (
                MAX_DIM if data.get("layout", "joint") == "joint" else MAX_ROBOT_DIM)
                for value in (result.state_dim, result.action_dim))
            or result.action_horizon != ACTION_HORIZON
            or result.executed_actions != EXECUTION_HORIZON
            or float(result.action_hz) not in SUPPORTED_ACTION_HZ
            or result.action_space not in HOLD
            or (result.joints and not result.joint_unit)
            or "head" not in roles
            or roles != [role for role in CAMERA_ROLES if role in roles]
            or len(set(result.camera_keys)) != len(result.cameras)
            or not _rtc_valid(result.rtc_method, result.rtc_max_delay,
                              data.get("trained_rtc_max_delay"))
            or images != expected
        ):
            raise ValueError("invalid Bagel-Robotics-1 deployment shape or action contract")
        return result


def runtime_contract(resolved, deployment):
    """The session's contract: its deployment block's, refused where the server's resolved
    runtime differs from it."""
    from dreamscale.policy.runtime.contract import RuntimeContract

    if not isinstance(deployment, BagelRobotics1SessionDeployment):
        deployment = BagelRobotics1SessionDeployment.from_json(deployment)
    hold = HOLD[deployment.action_space]
    trained = deployment.rtc_method == "trained"
    expected = {
        "backend": "pytorch",
        "rtc": "on" if trained else "off",
        "rtc_contract": TRAINED_RTC_CONTRACT if trained else None,
        "action_hz": deployment.action_hz,
        "chunk_size": deployment.action_horizon,
        "action_dim": deployment.action_dim,
        "action_space": deployment.action_space,
        "hold_behavior": hold,
    }
    served = resolved.get if isinstance(resolved, dict) else (
        lambda key: getattr(resolved, key, None))
    if any(served(key) != value for key, value in expected.items()):
        raise ValueError("Bagel-Robotics-1 runtime differs from the deployment's sealed contract")
    if trained:
        return RuntimeContract(
            action_hz=deployment.action_hz,
            chunk_size=deployment.action_horizon,
            action_dim=deployment.action_dim,
            action_space=deployment.action_space,
            hold_behavior=hold,
            fixed_rate=True,
            execution_horizon=deployment.action_horizon,
            min_replan_steps=MIN_REPLAN_STEPS,
            hold_last_command=True,
            joint_unit=deployment.joint_unit,
            episode_tick_steps=1,
            default_mode="async",
        )
    return RuntimeContract(
        action_hz=deployment.action_hz,
        chunk_size=deployment.action_horizon,
        action_dim=deployment.action_dim,
        action_space=deployment.action_space,
        hold_behavior=hold,
        execution_horizon=deployment.executed_actions,
        joint_unit=deployment.joint_unit,
        episode_tick_steps=1,
        default_mode="sync",
    )
