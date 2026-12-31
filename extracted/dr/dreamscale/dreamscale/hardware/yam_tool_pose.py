"""Models that send fingertip poses, on `dreamscale run yam`.

A shared model this SDK has no contract for runs its server's (``follows_server_contract``),
and a fine-tuned deployment on a base this SDK does not bundle runs its session's contract
the same way. One whose session acts in ``absolute_eef_quat`` never sees the rig's joints:
each request carries a 16-value state and each chunk row 16 values, per arm (left, then right)
xyz in metres, the rotation as a unit quaternion (x, y, z, w) and the gripper opening (0
closed, 1 open). Between chunks the arms hold their measured pose (``current_position``).

The pose is the closed fingertips', both arms in one robot frame, the left arm's base (+x
forward, +y left, +z up): 138 mm out from the arm's flange along the approach, with I2RT's
``grasp_site`` axes (+z along the approach). The right arm's base sits the arm spacing along
-y (0.615 m; ``DREAMSCALE_YAM_ARM_SPACING_M`` for another rig).

Execution is the YAM runner's own pose executor (``yam_end_effector.YamEndEffectorAdapter``):
each row's poses become joints by I2RT's seeded IK, verified by FK; every row passes the rig's
``validate_action`` before it is queued, and the rig's joint-step and velocity guards still
apply at dispatch.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

import numpy as np

from dreamscale import errors
from dreamscale.policy.cartesian import PoseApproximation
from dreamscale.policy.runtime.contract import RuntimeContract, deployment_preview_contract

from .verne_v05_yam import VerneYamObservation, arm_spacing, mount
from .yam_end_effector import (
    I2rtKinematics,
    JointExecutionPolicy,
    YamEndEffectorAdapter,
    pose_from_6d,
    pose_to_6d,
)
from .yam_native import YamHardwareError

ACTION_SPACE = "absolute_eef_quat"
POSE_FRAME = "yam_fingertip_left_base_v1"
GRIPPER_UNIT = "open_fraction"
ARM_TYPE, GRIPPER_TYPE = "YAM", "LINEAR_4310"
SIDES = ("left", "right")
JOINTS = 14
ARM_WIDTH = 8  # xyz, quaternion xyzw, gripper
ROW = 2 * ARM_WIDTH
CAMERAS = (("top", "top"), ("left_wrist", "left"), ("right_wrist", "right"))
# The fingertips in I2RT's grasp-site frame: the site is 144.65 mm from the flange, they are
# 138 mm (the tests compare it with managed training's kinematics).
SITE_T_FINGERTIP = np.array([
    [1.0, 0.0, 0.0, -9.681e-05], [0.0, 1.0, 0.0, 3.8898e-05], [0.0, 0.0, 1.0, -0.00665],
    [0.0, 0.0, 0.0, 1.0],
])
MANAGED_POSE_APPROXIMATION = PoseApproximation(None, None)


def rotation_from_quaternion(values) -> np.ndarray:
    """The rotation matrix of a quaternion (x, y, z, w), normalized first."""
    q = np.asarray(values, np.float64)
    norm = np.linalg.norm(q)
    if q.shape != (4,) or not np.isfinite(norm) or norm < 1e-6:
        raise YamHardwareError("End-effector rotation needs a nonzero, finite quaternion.")
    x, y, z, w = q / norm
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def quaternion_from_rotation(rotation) -> np.ndarray:
    """The unit quaternion (x, y, z, w; w >= 0) of a rotation matrix."""
    m = np.asarray(rotation, np.float64)
    # The largest eigenvector of the quaternion's symmetric form: no branch near a half turn.
    form = np.array([
        [m[0, 0] - m[1, 1] - m[2, 2], m[0, 1] + m[1, 0], m[0, 2] + m[2, 0], m[2, 1] - m[1, 2]],
        [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], m[1, 2] + m[2, 1], m[0, 2] - m[2, 0]],
        [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], m[1, 0] - m[0, 1]],
        [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], np.trace(m)],
    ])
    q = np.linalg.eigh(form)[1][:, -1]
    return -q if q[3] < 0 else q


def executor_row(row) -> list[float]:
    """A 16-value row as the pose executor's 20 (per arm xyz, rotation columns 0-1, gripper)."""
    values = np.asarray(row, np.float64)
    if values.shape != (ROW,) or not np.isfinite(values).all():
        raise YamHardwareError(f"Expected {ROW} finite end-effector values.")
    out: list[float] = []
    for at in (0, ARM_WIDTH):
        pose = np.eye(4)
        pose[:3, :3] = rotation_from_quaternion(values[at + 3:at + 7])
        pose[:3, 3] = values[at:at + 3]
        out += [*pose_to_6d(pose), values[at + 7]]
    return [float(v) for v in out]


def _profile(config, model: str, spacing: float) -> dict:
    return {
        "version": 1,
        "model_id": model,
        "coordinate_frame": POSE_FRAME,
        "gripper_unit": GRIPPER_UNIT,
        "calibration_id": f"yam-fingertip-left-base-{spacing:.3f}m",
        "arms": {
            side: {
                "can_interface": arm.can_interface,
                "arm_type": arm.arm_type,
                "gripper_type": arm.gripper_type,
                "site_name": "grasp_site",
                "model_T_base": (np.eye(4) if side == "left" else mount(spacing)).tolist(),
                "site_T_tool": SITE_T_FINGERTIP.tolist(),
                "gripper_closed": 0.0,
                "gripper_open": 1.0,
            }
            for side, arm in config.arms.items()
        },
    }


def _session_deployment_block(policy: Any) -> Mapping[str, Any] | None:
    dep = getattr(policy, "deployment", None)
    if isinstance(dep, Mapping):
        return dep
    conn = getattr(policy, "_connection", None)
    session = getattr(conn, "session", None)
    raw = getattr(session, "deployment", None)
    return raw if isinstance(raw, Mapping) else None


def _map_yam_deployment_cameras(
    deployment: Mapping[str, Any] | None,
) -> tuple[tuple[str, str], ...] | None:
    if not isinstance(deployment, Mapping):
        return None
    raw_cameras = deployment.get("cameras")
    if (
        not isinstance(raw_cameras, Sequence)
        or isinstance(raw_cameras, (str, bytes))
        or not raw_cameras
    ):
        return None
    mapped: list[tuple[str, str]] = []
    used_roles: set[str] = set()
    for item in raw_cameras:
        if isinstance(item, str):
            key, role = item.strip(), ""
        elif isinstance(item, Mapping):
            key = str(item.get("key") or item.get("name") or "").strip()
            role = str(item.get("role") or item.get("slot") or "").strip().lower()
        else:
            continue
        if not key:
            continue
        low = key.lower()
        # Honor explicit declared camera roles first; inspect key text only when role is absent.
        if role in ("head", "top", "scene"):
            rig_role = "top"
        elif role in ("left_wrist", "left"):
            rig_role = "left"
        elif role in ("right_wrist", "right"):
            rig_role = "right"
        elif role == "wrist":
            rig_role = "right" if "right" in low else "left"
        elif "left" in low and "wrist" in low:
            rig_role = "left"
        elif "right" in low and "wrist" in low:
            rig_role = "right"
        elif any(t in low for t in ("top", "head", "high")):
            rig_role = "top"
        else:
            rig_role = next((r for r in ("top", "left", "right") if r not in used_roles), "")
        if rig_role not in ("top", "left", "right") or rig_role in used_roles:
            raise errors.DreamscaleError(errors.ErrorInfo(
                code="invalid_deployment",
                problem=(
                    "this deployment's cameras don't map onto Bimanual YAM's "
                    "top/left/right views"
                ),
                cause="`dreamscale run yam` maps top, left wrist and right wrist cameras",
                fix="drive it from Python: dreamscale.connect(...), then policy.predict(...)",
            ))
        used_roles.add(rig_role)
        mapped.append((key, rig_role))
    return tuple(mapped) if mapped else None


class YamToolPoseAdapter:
    """The 16-value pose state of the rig's joints (FK) and the joint targets of each 16-value
    pose row (seeded IK), over the YAM runner's pose executor."""

    def __init__(self, config, *, model: str, kinematics_factory=I2rtKinematics,
                 pose_approximation=MANAGED_POSE_APPROXIMATION, spacing: float | None = None,
                 use_deployment_cameras: bool = False):
        arms = getattr(config, "arms", None) or {}
        if set(arms) != set(SIDES) or any(
            arm.arm_type != ARM_TYPE or arm.gripper_type != GRIPPER_TYPE for arm in arms.values()
        ):
            raise errors.DreamscaleError(errors.ErrorInfo(
                code="invalid_rig",
                problem=f"this rig isn't two {ARM_TYPE} arms with {GRIPPER_TYPE} grippers",
                cause="this model's hand poses are computed with that robot's kinematics",
                fix="set the rig up as two YAM arms with linear grippers (`dreamscale robots yam "
                "setup`), or drive the model from Python with your robot's own poses",
            ))
        self.spacing = arm_spacing() if spacing is None else float(spacing)
        self._use_deployment_cameras = bool(use_deployment_cameras)
        self._cameras: tuple[tuple[str, str], ...] = CAMERAS
        self.pose = YamEndEffectorAdapter.from_profile(
            _profile(config, model, self.spacing), config, kinematics_factory=kinematics_factory,
            expected_model_id=model, expected_coordinate_frame=POSE_FRAME,
            expected_gripper_unit=GRIPPER_UNIT, pose_approximation=pose_approximation,
        )

    @property
    def calibration_id(self) -> str:
        return self.pose.calibration_id

    @property
    def pose_approximation(self) -> PoseApproximation | None:
        return self.pose.pose_approximation

    def state(self, measured) -> tuple[float, ...]:
        """The rig's 14 measured values (per arm six joints, then the gripper) as 16."""
        values = np.asarray(measured, dtype=np.float64)
        if values.shape != (JOINTS,) or not np.isfinite(values).all():
            raise YamHardwareError(f"Expected the rig's {JOINTS} finite measured values.")
        poses = self.pose.state(values)
        out: list[float] = []
        for side in SIDES:
            pose = pose_from_6d([*getattr(poses, f"{side}_position"),
                                 *getattr(poses, f"{side}_rotation_6d")])
            out += [*pose[:3, 3], *quaternion_from_rotation(pose[:3, :3]),
                    getattr(poses, f"{side}_gripper")]
        return tuple(float(v) for v in out)

    def joint_chunk(self, rows, seed, validate, **options):
        return self.pose.joint_chunk([executor_row(row) for row in rows], seed, validate,
                                     **options)

    def bind_limits(self, rig) -> None:
        self.pose.bind_limits(rig)

    def observe(self, observation) -> VerneYamObservation:
        measured = tuple(float(v) for v in observation.hold_action)
        times = getattr(observation, "camera_capture_times_ns", None)
        return VerneYamObservation(
            cameras=tuple(
                (key, getattr(observation, f"{role}_frame")) for key, role in self._cameras
            ),
            state=self.state(measured),
            actions_remaining=getattr(observation, "actions_remaining", 0),
            capture_time_ns=int(max(times)) if times else None,
            measured_joints=measured,
            camera_capture_times_ns=tuple(int(t) for t in times) if times else None,
        )

    def execution_contract(self, policy_contract) -> RuntimeContract:
        """The arms' joint contract for the session's pose rows."""
        if (
            not isinstance(policy_contract, RuntimeContract)
            or policy_contract.action_dim != ROW
            or policy_contract.action_space != ACTION_SPACE
            or policy_contract.hold_behavior != "current_position"
        ):
            raise YamHardwareError(
                "This model's actions aren't two arms' hand poses, so `dreamscale run yam` can't "
                "drive it. Upgrade dreamscale, or drive it from Python."
            )
        return replace(
            self.pose.execution_contract(replace(
                policy_contract, action_dim=20, action_space="absolute_eef_6d")),
            min_replan_steps=policy_contract.min_replan_steps,
            wire_image=policy_contract.wire_image,
        )

    def provisional_contract(self) -> RuntimeContract:
        """The rig's side before a session names its rate and chunk."""
        preview = deployment_preview_contract()
        return self.execution_contract(RuntimeContract(
            action_hz=preview.action_hz, chunk_size=preview.chunk_size, action_dim=ROW,
            action_space=ACTION_SPACE, hold_behavior="current_position",
        ))

    def require_session(self, policy) -> None:
        """Refuse a connected session this rig can't run, before anything moves."""
        self.execution_contract(getattr(policy, "runtime_contract", None))
        mapped = (
            _map_yam_deployment_cameras(_session_deployment_block(policy))
            if self._use_deployment_cameras
            else None
        )
        self._cameras = mapped if mapped is not None else CAMERAS

    def bind(self, policy, rig, *, on_conversion=None):
        wrapped = JointExecutionPolicy(
            policy, rig, self, getattr(policy, "runtime_contract", None), on_conversion,
        )
        # Connected while the arms are closed: the first conversion binds their bounds.
        if isinstance(getattr(rig, "limits", None), dict) and rig.limits:
            wrapped.bind_limits()
        return wrapped
