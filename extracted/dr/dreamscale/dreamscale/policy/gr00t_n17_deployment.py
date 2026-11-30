"""Server-described GR00T N1.7 deployment wire: the Bimanual YAM or SO-101 preset exactly as
`dreamscale run` sends it, or a custom robot whose cameras, widths and horizon its checkpoint
records (dreamscale_core.gr00t_n17_deploy). RTC is off."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from dreamscale_core import gr00t_n17_deploy as C
from dreamscale_core.deploy_errors import wrong_wire

from dreamscale import deploy_bases
from dreamscale.deploy_bases.preset import PresetCamera
from dreamscale.deploy_bases.session import build_runtime_contract, parse_deployment_core
from dreamscale.policy.deployment import PresetLayout

# Each preset's robot: its camera keys (paired with the checkpoint's cameras by role, in the
# checkpoint's order) and its widths, rate and units.
_PRESETS = {
    C.PRESET: (frozenset(key for key, _ in C.CAMERAS), C.YAM_FIELDS),
    C.SO101_PRESET: (frozenset(key for key, _ in C.SO101_CAMERAS), C.SO101_FIELDS),
}


@dataclass(frozen=True)
class Gr00tN17SessionDeployment:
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
        """The preset's robot layout (joint groups, units), where the SDK declares it."""
        return deploy_bases.robot_presets().get(self.preset) if self.preset in _PRESETS else None

    @property
    def robot(self) -> str | None:
        return self.preset if self.layout is not None else None

    @property
    def normalized_gripper_indices(self) -> tuple[int, ...]:
        return self.gripper_indices if self.gripper_unit == "normalized_0_1" else ()

    @property
    def so101_cameras(self) -> tuple[str, str] | None:
        """Its side and wrist camera keys when `dreamscale run so101` drives it (the SO-101
        preset), else None."""
        if self.preset != C.SO101_PRESET:
            return None
        return tuple(key for key, _ in C.SO101_CAMERAS)  # type: ignore[return-value]

    @classmethod
    def from_json(cls, data: Any) -> Gr00tN17SessionDeployment:
        result = cls(**parse_deployment_core(
            data, base_model=C.GR00T_N17_BASE_MODEL, label="GR00T N1.7",
            keys=("preset", "action_horizon", "rtc_method"), camera=PresetCamera.from_json,
            extra=lambda data: {
                "joint_unit": data.get("joint_unit"),
                "gripper_unit": data.get("gripper_unit"),
                "gripper_indices": tuple(data.get("gripper_indices") or ()),
                "rtc_max_delay": data.get("rtc_max_delay"),
            },
        ))
        if result.rtc_method != "off" or result.rtc_max_delay is not None:
            raise ValueError("GR00T N1.7 deployments run RTC off")
        if (
            any(type(value) is not int or not 1 <= value <= bound for value, bound in (
                (result.state_dim, C.MAX_DIM), (result.action_dim, C.MAX_DIM),
                (result.action_horizon, C.MODEL_HORIZON),
                (result.executed_actions, result.action_horizon),
            ))
            or isinstance(result.action_hz, bool)
            or not isinstance(result.action_hz, int | float)
            or not math.isfinite(result.action_hz)
            or not 1 <= result.action_hz <= C.MAX_HZ
            or result.action_space not in ("absolute_joint_position", "model_defined")
            or (result.joints and not result.joint_unit)
            or not 1 <= len(result.cameras) <= C.MAX_CAMERAS
            or len(set(result.camera_keys)) != len(result.cameras)
            or any(type(i) is not int or not 0 <= i < result.action_dim
                   for i in result.gripper_indices)
        ):
            raise ValueError("invalid GR00T N1.7 deployment shape or action contract")
        if isinstance(result.preset, str) and result.preset in _PRESETS:
            keys, fields = _PRESETS[result.preset]
            if set(result.camera_keys) != keys or any(
                getattr(result, key) != (tuple(value) if isinstance(value, tuple) else value)
                for key, value in fields.items()
            ):
                raise wrong_wire("GR00T N1.7", C.PRESET_LABELS[result.preset])
        elif result.preset != "custom":
            raise ValueError(f"unknown GR00T N1.7 preset {result.preset!r}")
        return result


def runtime_contract(resolved: Any, deployment: Any) -> Any:
    """The session's contract: the deployment's sealed one, refused where the server's
    resolved runtime differs from it."""
    if not isinstance(deployment, Gr00tN17SessionDeployment):
        deployment = Gr00tN17SessionDeployment.from_json(deployment)
    layout = deployment.layout
    return build_runtime_contract(
        resolved, deployment, label="GR00T N1.7", rtc_contract=None,
        hold_behavior="current_position" if deployment.joints else "wait",
        joint_unit=deployment.joint_unit,
        normalized_gripper_indices=deployment.normalized_gripper_indices,
        **({"joint_groups": layout.joint_groups, "gripper_indices": layout.gripper_indices,
            "startup_motion_delay_s": layout.startup_motion_delay_s}
           if layout is not None and deployment.joints else {}),
    )
