"""Server-described Rho deployment wire: Bimanual YAM, SO-101, LIBERO, RoboEval, or custom
robot, its action meaning, and RTC off."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from dreamscale_core import rho_deploy as C
from dreamscale_transport.images import WireImage

from dreamscale import deploy_bases
from dreamscale.deploy_bases.preset import PresetCamera
from dreamscale.policy.deployment import PresetLayout

_ROBOT_PRESETS = {C.YAM_PRESET, C.SO101_PRESET}


@dataclass(frozen=True)
class RhoSessionDeployment:
    id: str
    preset: str
    cameras: tuple[PresetCamera, ...]
    state_dim: int
    action_dim: int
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
    def camera_keys(self) -> tuple[str, ...]:
        return tuple(camera.key for camera in self.cameras)

    @property
    def joints(self) -> bool:
        return self.action_space == "absolute_joint_position"

    @property
    def layout(self) -> PresetLayout | None:
        return (
            deploy_bases.robot_presets().get(self.preset)
            if self.preset in _ROBOT_PRESETS
            else None
        )

    @property
    def robot(self) -> str | None:
        return self.preset if self.layout is not None else None

    @property
    def normalized_gripper_indices(self) -> tuple[int, ...]:
        return self.gripper_indices if self.gripper_unit == "normalized_0_1" else ()

    @classmethod
    def from_json(cls, data: Any) -> RhoSessionDeployment:
        if not isinstance(data, dict) or data.get("base_model") != C.RHO_BASE_MODEL:
            raise ValueError("the server returned no Rho deployment contract")
        try:
            result = cls(
                **{
                    key: data[key]
                    for key in (
                        "id",
                        "preset",
                        "state_dim",
                        "action_dim",
                        "action_horizon",
                        "executed_actions",
                        "action_hz",
                        "action_space",
                        "rtc_method",
                    )
                },
                cameras=tuple(PresetCamera.from_json(camera) for camera in data["cameras"]),
                joint_unit=data.get("joint_unit"),
                gripper_unit=data.get("gripper_unit"),
                gripper_indices=tuple(data.get("gripper_indices") or ()),
                wire_image=WireImage.from_json(data["wire_image"]),
                rtc_max_delay=data.get("rtc_max_delay"),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("incomplete Rho deployment contract") from error
        if result.rtc_method != "off" or result.rtc_max_delay is not None:
            raise ValueError("Rho deployments run RTC off")
        if (
            any(
                type(value) is not int or not 1 <= value <= bound
                for value, bound in (
                    (result.state_dim, C.MAX_STATE_DIM),
                    (result.action_dim, C.MAX_ACTION_DIM),
                    (result.action_horizon, C.MAX_HORIZON),
                    (result.executed_actions, result.action_horizon),
                )
            )
            or isinstance(result.action_hz, bool)
            or not isinstance(result.action_hz, int | float)
            or not math.isfinite(result.action_hz)
            or not 1 <= result.action_hz <= C.MAX_HZ
            or result.action_space not in C.ACTION_SPACES
            or (result.joints and not result.joint_unit)
            or not 1 <= len(result.cameras) <= C.MAX_CAMERAS
            or len(set(result.camera_keys)) != len(result.cameras)
            or any(
                type(i) is not int or not 0 <= i < result.action_dim
                for i in result.gripper_indices
            )
            or result.preset not in C.PRESETS
        ):
            raise ValueError("invalid Rho deployment shape or action contract")
        return result


def runtime_contract(resolved: Any, deployment: Any) -> Any:
    """Build the session RuntimeContract from the server's sealed Rho deployment contract."""
    from dreamscale.policy.runtime.contract import RuntimeContract

    if not isinstance(deployment, RhoSessionDeployment):
        deployment = RhoSessionDeployment.from_json(deployment)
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
        raise ValueError("Rho runtime differs from the deployment's sealed contract")
    layout = deployment.layout
    return RuntimeContract(
        action_hz=float(deployment.action_hz),
        chunk_size=deployment.executed_actions,
        action_dim=deployment.action_dim,
        action_space=deployment.action_space,
        hold_behavior=hold,
        fixed_rate=True,
        execution_horizon=deployment.executed_actions,
        joint_unit=deployment.joint_unit,
        normalized_gripper_indices=deployment.normalized_gripper_indices,
        wire_image=deployment.wire_image,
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
