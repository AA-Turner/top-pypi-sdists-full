"""Server-described ABC-VLA deployment wire: the robot, its action meaning and its RTC."""

from __future__ import annotations

from dreamscale_core.abc_vla_deploy import (
    TRAINED_RTC_CONTRACT,
    YAM_PRESET,
)
from dreamscale_core.abc_vla_deploy import (
    AbcVlaSessionDeployment as _Descriptor,
)

from dreamscale import deploy_bases
from dreamscale.deploy_bases.session import build_runtime_contract
from dreamscale.policy.deployment import PresetLayout


class AbcVlaSessionDeployment(_Descriptor):
    """ABC-VLA's session descriptor with the SDK's observation adapter."""

    @property
    def layout(self) -> PresetLayout | None:
        """That robot's joint layout, units and observe helper (the shared YAM wire)."""
        return deploy_bases.robot_presets()[YAM_PRESET] if self.robot else None


def runtime_contract(resolved, deployment):
    if not isinstance(deployment, AbcVlaSessionDeployment):
        deployment = AbcVlaSessionDeployment.from_json(deployment)
    layout = deployment.layout
    return build_runtime_contract(
        resolved, deployment, label="ABC-VLA",
        rtc_contract=TRAINED_RTC_CONTRACT if deployment.rtc_method == "trained" else None,
        hold_behavior="current_position" if deployment.joints else "wait",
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
