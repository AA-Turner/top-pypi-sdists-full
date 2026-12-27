"""SDK runtime contract for LingBot-VA custom deployments."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from dreamscale_core import lingbot_va_deploy as C
from dreamscale_transport.images import WireImage

from dreamscale import deploy_bases
from dreamscale.deploy_bases.preset import PresetCamera
from dreamscale.policy.deployment import PresetLayout

_ROBOT_PRESETS = {C.YAM_PRESET, C.SO101_PRESET, C.DROID_PRESET}


@dataclass(frozen=True)
class LingBotVaSessionDeployment:
    id: str
    preset: str
    cameras: tuple[PresetCamera, ...]
    height: int
    width: int
    camera_layout: str
    model_state_dim: int
    action_dim: int
    frame_stride: int
    action_per_frame: int
    frame_chunk_size: int
    action_horizon: int
    executed_actions: int
    action_hz: float
    action_space: str
    joint_unit: str | None
    gripper_unit: str | None
    gripper_indices: tuple[int, ...]
    wire_image: WireImage
    rtc_method: str = "off"
    rtc_max_delay: None = None

    @property
    def state_dim(self) -> int:
        """Wire observation state width accepted by SDK ``check_observation`` and worker
        ``validate_observation`` (the Wan2.2-VA model itself consumes ``model_state_dim == 0``)."""
        return self.action_dim

    @property
    def camera_keys(self) -> tuple[str, ...]:
        return tuple(camera.key for camera in self.cameras)

    @property
    def joints(self) -> bool:
        return self.action_space == "absolute_joint_position"

    @property
    def layout(self) -> PresetLayout | None:
        return (
            deploy_bases.robot_presets().get(self.preset) if self.preset in _ROBOT_PRESETS else None
        )

    @property
    def robot(self) -> str | None:
        return self.preset if self.layout is not None else None

    @property
    def normalized_gripper_indices(self) -> tuple[int, ...]:
        return self.gripper_indices if self.gripper_unit == "normalized_0_1" else ()

    @classmethod
    def from_json(cls, data: Any) -> LingBotVaSessionDeployment:
        if not isinstance(data, dict) or data.get("base_model") != C.LINGBOT_VA_BASE_MODEL:
            raise ValueError("the server returned no LingBot-VA deployment contract")
        try:
            result = cls(
                id=data["id"],
                preset=data["preset"],
                cameras=tuple(PresetCamera.from_json(camera) for camera in data["cameras"]),
                height=data.get("height", C.DEFAULT_HEIGHT),
                width=data.get("width", C.DEFAULT_WIDTH),
                camera_layout=data.get("camera_layout", "width_concat"),
                model_state_dim=data.get("state_dim", C.STATE_DIM),
                action_dim=data["action_dim"],
                frame_stride=data.get("frame_stride", 4),
                action_per_frame=data.get("action_per_frame", 16),
                frame_chunk_size=data.get("frame_chunk_size", 2),
                action_horizon=data["action_horizon"],
                executed_actions=data["executed_actions"],
                action_hz=data["action_hz"],
                action_space=data["action_space"],
                joint_unit=data.get("joint_unit"),
                gripper_unit=data.get("gripper_unit"),
                gripper_indices=tuple(data.get("gripper_indices") or ()),
                wire_image=WireImage.from_json(data["wire_image"]),
                rtc_method=data["rtc_method"],
                rtc_max_delay=data.get("rtc_max_delay"),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("incomplete LingBot-VA deployment contract") from error
        if result.rtc_method != "off" or result.rtc_max_delay is not None:
            raise ValueError("LingBot-VA deployments run RTC off")
        if (
            type(result.model_state_dim) is not int
            or result.model_state_dim != C.STATE_DIM
            or type(result.action_dim) is not int
            or not 1 <= result.action_dim <= C.MAX_ACTION_DIM
            or type(result.frame_chunk_size) is not int
            or result.frame_chunk_size not in C.FRAME_CHUNK_SIZES
            or type(result.frame_stride) is not int
            or not C.MIN_FRAME_STRIDE <= result.frame_stride <= C.MAX_FRAME_STRIDE
            or type(result.action_per_frame) is not int
            or not 1 <= result.action_per_frame <= C.MAX_ACTION_PER_FRAME
            or type(result.action_horizon) is not int
            or result.action_horizon != result.frame_chunk_size * result.action_per_frame
            or type(result.executed_actions) is not int
            or not 1 <= result.executed_actions <= result.action_horizon
            or type(result.height) is not int
            or type(result.width) is not int
            or not C.MIN_IMAGE_SIDE <= result.height <= C.MAX_IMAGE_SIDE
            or not C.MIN_IMAGE_SIDE <= result.width <= C.MAX_IMAGE_SIDE
            or result.height % C.IMAGE_MULTIPLE != 0
            or result.width % C.IMAGE_MULTIPLE != 0
            or result.camera_layout not in C.CAMERA_LAYOUTS
            or isinstance(result.action_hz, bool)
            or not isinstance(result.action_hz, int | float)
            or not math.isfinite(result.action_hz)
            or not C.MIN_HZ <= result.action_hz <= C.MAX_HZ
            or result.action_space not in C.ACTION_SPACES
            or (result.joints and not result.joint_unit)
            or not 1 <= len(result.cameras) <= C.MAX_CAMERAS
            or len(set(result.camera_keys)) != len(result.cameras)
            or any(
                type(i) is not int or not 0 <= i < result.action_dim for i in result.gripper_indices
            )
            or result.preset not in C.PRESETS
        ):
            raise ValueError("invalid LingBot-VA deployment shape or action contract")
        return result


def runtime_contract(resolved: Any, deployment: Any) -> Any:
    """Build the episode-stateful session RuntimeContract from the sealed LingBot-VA contract."""
    from dreamscale.policy.runtime.contract import RuntimeContract

    if not isinstance(deployment, LingBotVaSessionDeployment):
        deployment = LingBotVaSessionDeployment.from_json(deployment)
    hold = "current_position" if deployment.joints else "wait"
    expected = {
        "backend": "pytorch",
        "rtc": "off",
        "rtc_contract": None,
        "action_hz": deployment.action_hz,
        "chunk_size": deployment.executed_actions,
        "action_dim": deployment.action_dim,
        "action_space": deployment.action_space,
        "hold_behavior": hold,
    }
    actual = (
        resolved
        if isinstance(resolved, dict)
        else {key: getattr(resolved, key, None) for key in expected}
    )
    if any(actual.get(key) != value for key, value in expected.items()):
        raise ValueError("LingBot-VA runtime differs from the deployment's sealed contract")
    layout = deployment.layout
    return RuntimeContract(
        action_hz=float(deployment.action_hz),
        chunk_size=deployment.executed_actions,
        min_chunk_rows=min(
            deployment.executed_actions,
            (deployment.frame_chunk_size - 1) * deployment.action_per_frame,
        ),
        action_dim=deployment.action_dim,
        action_space=deployment.action_space,
        hold_behavior=hold,
        fixed_rate=True,
        execution_horizon=deployment.executed_actions,
        joint_unit=deployment.joint_unit,
        normalized_gripper_indices=deployment.normalized_gripper_indices,
        wire_image=deployment.wire_image,
        episode_tick_steps=deployment.frame_stride,
        default_mode="sync",
        # RuntimeContract in dreamscale_sdk currently caps action_history at 32; serving
        # contract (C.MAX_ACTION_HISTORY == MAX_HORIZON) and worker runtime support up to 100
        # and splice shorter wire histories onto the previous predicted chunk.
        action_history=min(deployment.executed_actions, C.MAX_ACTION_HISTORY, 32),
        **(
            {
                "joint_groups": layout.joint_groups,
                "gripper_indices": layout.gripper_indices,
                "startup_motion_delay_s": layout.startup_motion_delay_s,
            }
            if layout is not None and deployment.joints
            else {}
        ),
    )
