"""A Verne V0.5 deployment's server-described contract (dreamscale_core.verne_v05_deploy).

Verne V0.5 reads and predicts end-effector poses, both arms in one robot frame: each request
carries the pose state (per arm: xyz in metres, rotation-matrix rows 0 and 1, the jaw opening
0-1) now and one executed step before, the instruction, and one 256x256 tile per camera. The
server keeps the episode's memory: the frames of every 4th executed step are sent ahead
(``context.EpisodeTicks``). Each chunk row is the poses of the arms and the instruction's
progress, absolute in the robot frame; the robot side turns them into joint targets.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Any

from dreamscale_core.deploy_errors import wrong_wire
from dreamscale_core.verne_v05_deploy import (
    ACTION_HORIZON,
    ACTION_HZ,
    ARM_ORDER,
    CAMERAS,
    MAX_EXECUTED_ACTIONS,
    MAX_TRAINED_RTC_DELAY,
    MIN_EXECUTED_ACTIONS,
    MIN_REPLAN_STEPS,
    POSE_WIDTH,
    PRESET,
    PRESET_LABEL,
    PRESETS,
    SINGLE_ARM,
    TICK_STEPS,
    TRAINED_RTC_CONTRACT,
    VERNE_V05_BASE_MODEL,
    VERNE_V05_SOURCE_FORMAT,
    VerneV05Camera,
    gripper_indices,
    jaw,
    raw_gripper,
    rigid_rtc_row,
)
from dreamscale_transport.images import STRETCH_256_OPENCV

from dreamscale.deploy_bases.session import (
    build_runtime_contract,
    check_rtc,
    parse_deployment_core,
)


@dataclass(frozen=True)
class VerneV05SessionDeployment:
    id: str
    preset: str
    cameras: tuple[VerneV05Camera, ...]
    arms: tuple[str, ...]
    state_dim: int
    action_dim: int
    action_horizon: int
    executed_actions: int
    action_hz: float
    action_space: str
    trained_rtc_max_delay: int
    rtc_method: str
    rtc_max_delay: int | None
    # The fine-tune's gripper per arm in the robot's own units, [closed, open]; None: 0-1.
    gripper_range: tuple[tuple[float, float], ...] | None = None
    # The frame the robot's poses must be in (the fine-tune's training); None: the release's.
    ee_frame: str | None = None
    # No joint layout of its own: the robot side owns kinematics.
    layout: None = None
    robot: None = None
    joints: bool = False

    @property
    def camera_keys(self) -> tuple[str, ...]:
        return tuple(camera.key for camera in self.cameras)

    def jaw(self, arm: int, raw: float) -> float:
        """Arm ``arm``'s gripper reading as the wire's jaw (0 closed, 1 open), by the
        deployment's gripper range (the one its fine-tune trained with)."""
        return jaw(self.gripper_range[arm] if self.gripper_range else None, raw)

    def raw_gripper(self, arm: int, value: float) -> float:
        """Arm ``arm``'s returned jaw (0 closed, 1 open) in your gripper's units."""
        return raw_gripper(self.gripper_range[arm] if self.gripper_range else None, value)

    @property
    def maps_grippers(self) -> bool:
        """Whether your grippers' units are not the wire's: a custom robot's gripper_range. The
        bimanual YAM preset's rig reads the wire's 0-1 itself (its adapter's gripper profile)."""
        return bool(self.gripper_range) and self.preset != PRESET

    def wire_observation(self, observation: Any) -> Any:
        """Your observation as the session sends it: each arm's gripper reading as the wire's
        jaw (``jaw``: by the gripper range, clipped to 0-1)."""
        from dreamscale import errors
        from dreamscale.robot import RobotObservation

        if not isinstance(observation, RobotObservation):
            raise errors.observation_error(
                "observation", f"a {type(observation).__name__}",
                "an observation from dreamscale.robot.observation, whose grippers this "
                "deployment's gripper_range maps",
            )
        if len(observation.state) != self.state_dim:
            return observation  # not this robot's state: refused before it is sent
        state = list(observation.state)
        for arm, index in enumerate(gripper_indices(self.arms)):
            state[index] = self.jaw(arm, state[index])
        return replace(observation, state=tuple(state))

    def robot_action(self, row: Sequence[float]) -> tuple[float, ...]:
        """A returned row with each arm's jaw (0 closed, 1 open) in your gripper's units."""
        values = [float(value) for value in row]
        for arm, index in enumerate(gripper_indices(self.arms)):
            values[index] = self.raw_gripper(arm, values[index])
        return tuple(values)

    def wire_action(self, row: Sequence[float]) -> tuple[float, ...]:
        """``robot_action``'s inverse, unclipped: a committed row in your gripper's units as the
        wire's, so the server pins the jaw it returned."""
        values = [float(value) for value in row]
        for (closed, opened), index in zip(self.gripper_range, gripper_indices(self.arms),
                                           strict=True):
            values[index] = (values[index] - closed) / (opened - closed)
        return tuple(values)

    def wire_committed(self, row: Sequence[float]) -> tuple[float, ...]:
        """A committed row as it is sent: in the wire's jaw units (``wire_action``, for a
        custom robot's gripper_range), each arm's rotation rows orthonormal again. A runner
        that eases one chunk into the next by blending values commits rotations a little off
        rigid; servers before the fix refused those, ending the session mid-episode."""
        values = self.wire_action(row) if self.maps_grippers else tuple(float(v) for v in row)
        try:
            return tuple(rigid_rtc_row(values, len(self.arms)))
        except ValueError:
            return values  # not repairable: the server says why

    @classmethod
    def from_json(cls, data: Any) -> VerneV05SessionDeployment:
        """Strict on what it reads, tolerant of fields it doesn't."""
        result = cls(**parse_deployment_core(
            data, base_model=VERNE_V05_BASE_MODEL, label="Verne V0.5",
            keys=("preset", "action_horizon", "trained_rtc_max_delay", "rtc_method"),
            camera=VerneV05Camera.model_validate,
            extra=lambda data: {
                "arms": tuple(data["arms"]),
                "rtc_max_delay": data.get("rtc_max_delay"),
                "gripper_range": (tuple(tuple(float(v) for v in span)
                                        for span in data["gripper_range"])
                                  if data.get("gripper_range") is not None else None),
                "ee_frame": data.get("ee_frame"),
            },
        ))
        trained = result.trained_rtc_max_delay
        features = [camera.feature for camera in result.cameras]
        memory = data.get("memory") or {}
        if (
            data.get("source_format", VERNE_V05_SOURCE_FORMAT) != VERNE_V05_SOURCE_FORMAT
            or not isinstance(result.id, str) or not result.id
            or result.preset not in PRESETS
            or result.arms not in (ARM_ORDER, SINGLE_ARM)
            or result.state_dim != POSE_WIDTH * len(result.arms)
            or result.action_dim != POSE_WIDTH * len(result.arms) + 1
            or result.action_horizon != ACTION_HORIZON
            or type(result.executed_actions) is not int
            or not MIN_EXECUTED_ACTIONS <= result.executed_actions <= MAX_EXECUTED_ACTIONS
            or isinstance(result.action_hz, bool)
            or not isinstance(result.action_hz, int | float)
            or result.action_hz != ACTION_HZ
            or result.action_space != "model_defined"
            or data.get("rotation_6d", "rows") != "rows"
            or not isinstance(data.get("gripper_indices", ()), list | tuple)
            or list(data.get("gripper_indices", gripper_indices(result.arms)))
            != list(gripper_indices(result.arms))
            or not isinstance(memory, dict) or memory.get("tick_steps", TICK_STEPS) != TICK_STEPS
            or type(trained) is not int or not 0 <= trained <= MAX_TRAINED_RTC_DELAY
            or not features or features != sorted(set(features))
            or len(set(result.camera_keys)) != len(result.cameras)
            or (result.arms == SINGLE_ARM and "camera_0" in features)
            or (result.gripper_range is not None and (
                len(result.gripper_range) != len(result.arms)
                or any(len(span) != 2 or span[0] == span[1] for span in result.gripper_range)))
        ):
            raise ValueError("invalid Verne V0.5 deployment shape or action contract")
        if result.preset == PRESET and (
            tuple((camera.key, camera.feature) for camera in result.cameras) != CAMERAS
            or result.arms != ARM_ORDER
        ):
            raise wrong_wire("Verne V0.5", PRESET_LABEL)
        check_rtc("Verne V0.5", result.rtc_method, result.rtc_max_delay, {"trained": trained})
        return result


def runtime_contract(resolved, deployment):
    if not isinstance(deployment, VerneV05SessionDeployment):
        deployment = VerneV05SessionDeployment.from_json(deployment)
    return build_runtime_contract(
        resolved, deployment, label="Verne V0.5",
        rtc_contract=TRAINED_RTC_CONTRACT if deployment.rtc_method == "trained" else None,
        # Pose rows: the robot waits for each chunk rather than holding a joint position.
        hold_behavior="wait",
        wire_image=STRETCH_256_OPENCV,
        episode_tick_steps=TICK_STEPS,
        min_replan_steps=min(MIN_REPLAN_STEPS, deployment.executed_actions - 1),
    )
