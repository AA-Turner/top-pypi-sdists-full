"""Server-described MolmoAct2 deployment wire: SO-101, Bimanual YAM, Franka DROID, or custom
robot, its action meaning and its trained RTC."""

from __future__ import annotations

from typing import Any

from dreamscale_core.molmoact2_ft_deploy import (
    DROID_CAMERAS,
    DROID_PRESET,
    SO101_CAMERAS,
    SO101_PRESET,
    TRAINED_RTC_CONTRACT,
    YAM_CAMERAS,
    YAM_PRESET,
)
from dreamscale_core.molmoact2_ft_deploy import (
    Molmoact2FtSessionDeployment as _Descriptor,
)

from dreamscale.policy.deployment import PresetLayout

MOLMOACT2_PRESET_LAYOUTS: dict[str, PresetLayout] = {
    SO101_PRESET: PresetLayout(
        label="SO-101",
        cameras=SO101_CAMERAS,
        action_hz=30.0,
        action_dim=6,
        joint_groups=((0, 1, 2, 3, 4),),
        gripper_indices=(5,),
        normalized_gripper_indices=(),
        joint_unit="deg",
        startup_motion_delay_s=0.0,
        observe_helper="observe_so101",
        run_command="dreamscale run so101",
    ),
    YAM_PRESET: PresetLayout(
        label="Bimanual YAM",
        cameras=YAM_CAMERAS,
        action_hz=30.0,
        action_dim=14,
        joint_groups=((0, 1, 2, 3, 4, 5), (7, 8, 9, 10, 11, 12)),
        gripper_indices=(6, 13),
        normalized_gripper_indices=(6, 13),
        joint_unit="rad",
        startup_motion_delay_s=0.1,
        observe_helper="observe_bimanual_yam",
        run_command="dreamscale run yam",
    ),
    DROID_PRESET: PresetLayout(
        label="Franka DROID",
        cameras=DROID_CAMERAS,
        action_hz=15.0,
        action_dim=8,
        joint_groups=((0, 1, 2, 3, 4, 5, 6),),
        gripper_indices=(7,),
        normalized_gripper_indices=(7,),
        joint_unit="rad",
        startup_motion_delay_s=0.0,
        observe_helper="observe_droid",
        run_command="dreamscale run franka",
    ),
}


class Molmoact2FtSessionDeployment(_Descriptor):
    """MolmoAct2's session descriptor with the SDK's preset layout metadata."""

    @property
    def layout(self) -> PresetLayout | None:
        return MOLMOACT2_PRESET_LAYOUTS.get(self.robot or "")


def _field(obj: Any, key: str) -> Any:
    return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)


def runtime_contract(resolved: Any, deployment: Any) -> Any:
    from dreamscale.policy.runtime.contract import RuntimeContract

    if not isinstance(deployment, Molmoact2FtSessionDeployment):
        deployment = Molmoact2FtSessionDeployment.from_json(deployment)
    hold = "current_position" if deployment.joints else "wait"
    trained = deployment.rtc_method == "trained"
    expected = {
        "backend": "pytorch",
        "rtc": "on" if trained else "off",
        "rtc_contract": TRAINED_RTC_CONTRACT if trained else None,
        "action_hz": deployment.action_hz,
        "chunk_size": deployment.executed_actions,
        "action_dim": deployment.action_dim,
        "action_space": deployment.action_space,
        "hold_behavior": hold,
    }
    if any(_field(resolved, key) != value for key, value in expected.items()):
        raise ValueError("MolmoAct2 runtime differs from the deployment's sealed contract")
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
        **(
            {
                "joint_groups": layout.joint_groups,
                "gripper_indices": layout.gripper_indices,
                "startup_motion_delay_s": layout.startup_motion_delay_s,
            }
            if layout is not None
            else {}
        ),
    )
