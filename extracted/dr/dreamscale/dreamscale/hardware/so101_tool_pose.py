"""Models that send hand poses, on ``dreamscale run so101``.

A shared model this SDK has no contract for runs its server's (``follows_server_contract``),
and a fine-tuned deployment on a base this SDK does not bundle runs its session's contract
the same way. One whose session acts in ``absolute_eef_quat`` never sees the rig's joints:
each request carries an 8-value state and each chunk row 8 values — tool-point xyz in metres
in the SO-101 base frame, orientation as a scalar-last unit quaternion ``(x, y, z, w)``, and
gripper opening (``0`` closed, ``1`` open). Between chunks the arm holds its measured pose
(``current_position``).

The tool point is ``so101_new_calib.urdf``'s ``gripper_frame_link`` between the jaw tips
(``dreamscale.so101_kinematics.tool_pose``), matching managed training's SO-101 kinematics.
Because the SO-101 has five arm joints, each predicted 6-DOF pose is solved in the five
reachable coordinates — tool position (3), approach tilt (1), and heading-invariant jaw roll
(1) — with adaptive Levenberg-Marquardt damping and multi-start seeding. Every decoded joint
row passes the rig's ``validate_action`` before it is queued, and the rig's joint-step and
velocity guards still apply at dispatch.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from dreamscale import errors
from dreamscale.hardware.rig import RigFault
from dreamscale.hardware.so101_rig import ARM, GRIPPER_RANGE
from dreamscale.hardware.yam_end_effector import JointExecutionPolicy
from dreamscale.policy.cartesian import CartesianConversion, PoseApproximation, PoseConversion
from dreamscale.policy.runtime.contract import RuntimeContract, deployment_preview_contract
from dreamscale.robot import RobotObservation
from dreamscale.so101_kinematics import ARM_JOINTS, WRIST_ROLL, tool_pose

ACTION_SPACE = "absolute_eef_quat"
POSE_FRAME = "so101_gripper_base_v1"
GRIPPER_UNIT = "open_fraction"
JOINTS = 6
ROW = 8  # xyz, quaternion xyzw, gripper
_SHOULDER_X = 0.0388353
_SHOULDER_Y = -8.97657e-09
_LIMIT_EPS_DEG = 1e-9
MANAGED_POSE_APPROXIMATION = PoseApproximation(None, None)

DEFAULT_LIMITS_DEG: np.ndarray = np.array(
    [
        [-110.0, 110.0],  # shoulder_pan
        [-100.0, 100.0],  # shoulder_lift
        [-95.0, 95.0],    # elbow_flex
        [-95.0, 95.0],    # wrist_flex
        [-160.0, 160.0],  # wrist_roll
        [GRIPPER_RANGE[0], GRIPPER_RANGE[1]],
    ],
    dtype=np.float64,
)


class So101PoseError(RigFault):
    """Raised when an SO-101 hand-pose contract, observation, or target is invalid."""


def rotation_from_quaternion(values: Sequence[float]) -> np.ndarray:
    """The rotation matrix of a scalar-last quaternion ``(x, y, z, w)``, normalized first."""
    q = np.asarray(values, dtype=np.float64)
    norm = float(np.linalg.norm(q))
    if q.shape != (4,) or not np.isfinite(norm) or norm < 1e-6:
        raise So101PoseError("End-effector rotation needs a nonzero, finite quaternion.")
    x, y, z, w = q / norm
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ],
        dtype=np.float64,
    )


def quaternion_from_rotation(rotation: np.ndarray) -> np.ndarray:
    """The unit quaternion ``(x, y, z, w; w >= 0)`` of a 3x3 rotation matrix."""
    m = np.asarray(rotation, dtype=np.float64)
    form = np.array(
        [
            [m[0, 0] - m[1, 1] - m[2, 2], m[0, 1] + m[1, 0], m[0, 2] + m[2, 0], m[2, 1] - m[1, 2]],
            [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], m[1, 2] + m[2, 1], m[0, 2] - m[2, 0]],
            [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], m[1, 0] - m[0, 1]],
            [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], np.trace(m)],
        ],
        dtype=np.float64,
    )
    q = np.linalg.eigh(form)[1][:, -1]
    return -q if q[3] < 0 else q


def _tilt_deg_from_rot(rot: np.ndarray) -> float:
    return math.degrees(math.asin(max(-1.0, min(1.0, float(-rot[2, 2])))))


def _shortest_arc_rotation(v_from: np.ndarray, v_to: np.ndarray) -> np.ndarray:
    a = v_from / max(float(np.linalg.norm(v_from)), 1e-12)
    b = v_to / max(float(np.linalg.norm(v_to)), 1e-12)
    dot = max(-1.0, min(1.0, float(np.dot(a, b))))
    if dot > 1.0 - 1e-12:
        return np.eye(3, dtype=np.float64)
    if dot < -1.0 + 1e-12:
        ref = np.array([1.0, 0.0, 0.0], dtype=np.float64)
        if abs(float(a[0])) > 0.9:
            ref = np.array([0.0, 1.0, 0.0], dtype=np.float64)
        axis = np.cross(a, ref)
        axis /= float(np.linalg.norm(axis))
        return 2.0 * np.outer(axis, axis) - np.eye(3, dtype=np.float64)
    v = np.cross(a, b)
    s = float(np.linalg.norm(v))
    k = np.array(
        [[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]],
        dtype=np.float64,
    )
    return np.eye(3, dtype=np.float64) + k + (k @ k) * ((1.0 - dot) / (s * s))


def _swing_twist_rad(rot_curr: np.ndarray, rot_target: np.ndarray) -> float:
    r_swing = _shortest_arc_rotation(rot_curr[:, 2], rot_target[:, 2])
    r_aligned = r_swing @ rot_curr
    r_twist = r_aligned.T @ rot_target
    return math.atan2(float(r_twist[1, 0]), float(r_twist[0, 0]))


def _jaw_roll_error_rad(rot_curr: np.ndarray, rot_target: np.ndarray) -> float:
    """Signed jaw-roll error around the tool +z approach axis, invariant to heading yaw."""
    z_c = rot_curr[:, 2]
    z_t = rot_target[:, 2]
    if abs(float(z_c[2])) < 0.995 and abs(float(z_t[2])) < 0.995:
        world_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)

        def _gravity_roll(rot: np.ndarray, z: np.ndarray) -> float:
            u_up = world_up - float(z[2]) * z
            u_up /= max(float(np.linalg.norm(u_up)), 1e-12)
            u_side = np.cross(z, u_up)
            return math.atan2(float(np.dot(rot[:, 0], u_side)), float(np.dot(rot[:, 0], u_up)))

        diff = _gravity_roll(rot_target, z_t) - _gravity_roll(rot_curr, z_c)
        return ((diff + math.pi) % (2.0 * math.pi)) - math.pi
    return _swing_twist_rad(rot_curr, rot_target)


def _wrap_angle_deg(angle_deg: float) -> float:
    return ((angle_deg + 180.0) % 360.0) - 180.0


def _rotation_distance_rad(rot_a: np.ndarray, rot_b: np.ndarray) -> float:
    trace = float(np.trace(rot_a.T @ rot_b))
    return math.acos(max(-1.0, min(1.0, (trace - 1.0) * 0.5)))


def _solve_5dof_lm(
    target_pos: np.ndarray,
    target_rot: np.ndarray,
    target_tilt_deg: float,
    seed_deg: np.ndarray,
    limits_deg: np.ndarray,
    *,
    iterations: int = 150,
    position_tolerance_m: float = 0.003,
    tilt_tolerance_deg: float = 2.0,
    roll_tolerance_deg: float = 1.0,
) -> tuple[np.ndarray, float, float, float, bool]:
    """Adaptive Levenberg-Marquardt 5-DOF IK over ``[pos(3), tilt(1), jaw_roll(1)]``."""
    limits = np.asarray(limits_deg, dtype=np.float64)[:ARM_JOINTS]
    joints = np.clip(
        np.asarray(seed_deg, dtype=np.float64)[:ARM_JOINTS], limits[:, 0], limits[:, 1]
    )
    ang_weight = 0.05
    target_tilt_rad = math.radians(target_tilt_deg)

    def residual(q: np.ndarray) -> np.ndarray:
        pose = tool_pose(q)
        pos = pose[:3, 3]
        rot = pose[:3, :3]
        tilt_rad = math.asin(max(-1.0, min(1.0, float(-rot[2, 2])))) - target_tilt_rad
        twist_rad = _jaw_roll_error_rad(rot, target_rot)
        return np.array(
            [
                pos[0] - target_pos[0],
                pos[1] - target_pos[1],
                pos[2] - target_pos[2],
                ang_weight * tilt_rad,
                -ang_weight * twist_rad,
            ],
            dtype=np.float64,
        )

    def eval_metrics(q: np.ndarray) -> tuple[float, float, float]:
        pose = tool_pose(q)
        pos_err = float(np.linalg.norm(pose[:3, 3] - target_pos))
        rot = pose[:3, :3]
        tilt_err = abs(_tilt_deg_from_rot(rot) - target_tilt_deg)
        twist_err = abs(math.degrees(_jaw_roll_error_rad(rot, target_rot)))
        return pos_err, tilt_err, twist_err

    error = residual(joints)
    cost = float(np.dot(error, error))
    lam = 1e-4
    tight_pos = min(position_tolerance_m, 0.0002)
    tight_tilt = min(tilt_tolerance_deg, 0.1)
    tight_roll = min(roll_tolerance_deg, 0.15)

    for _ in range(iterations):
        pos_err = float(np.linalg.norm(error[:3]))
        tilt_err = abs(math.degrees(float(error[3]) / ang_weight))
        twist_err = abs(math.degrees(float(error[4]) / ang_weight))
        if pos_err <= tight_pos and tilt_err <= tight_tilt and twist_err <= tight_roll:
            break

        jacobian = np.zeros((5, 5), dtype=np.float64)
        eps_deg = 0.01
        inv_eps_rad = 1.0 / math.radians(eps_deg)
        for i in range(5):
            step = joints.copy()
            step[i] += eps_deg
            jacobian[:, i] = (residual(step) - error) * inv_eps_rad

        jtj = jacobian.T @ jacobian
        jtr = jacobian.T @ error
        accepted = False
        for _lm_try in range(8):
            try:
                delta_rad = np.linalg.solve(jtj + lam * np.eye(5), -jtr)
            except np.linalg.LinAlgError:
                lam = min(lam * 10.0, 1e3)
                continue
            delta_deg = np.clip(np.degrees(delta_rad), -25.0, 25.0)
            cand = np.clip(joints + delta_deg, limits[:, 0], limits[:, 1])
            cand_err = residual(cand)
            cand_cost = float(np.dot(cand_err, cand_err))
            if cand_cost < cost - 1e-14:
                joints, error, cost = cand, cand_err, cand_cost
                lam = max(lam * 0.3, 1e-7)
                accepted = True
                break
            lam = min(lam * 5.0, 1e3)
        if not accepted:
            break

    pos_err, tilt_err, twist_err = eval_metrics(joints)
    converged = (
        pos_err <= position_tolerance_m
        and tilt_err <= tilt_tolerance_deg
        and twist_err <= roll_tolerance_deg
    )
    return joints, pos_err, tilt_err, twist_err, converged


def _analytic_pan_seed(
    target_pos: np.ndarray,
    seed: np.ndarray,
    limits: np.ndarray,
    *,
    lift: float = 0.0,
    elbow: float = 30.0,
    wrist_flex: float = 20.0,
) -> np.ndarray:
    cand = seed.copy()
    dx = float(target_pos[0]) - _SHOULDER_X
    dy = float(target_pos[1]) - _SHOULDER_Y
    if math.hypot(dx, dy) > 1e-3:
        pan_deg = _wrap_angle_deg(-math.degrees(math.atan2(dy, dx)))
        cand[0] = float(np.clip(pan_deg, limits[0, 0], limits[0, 1]))
    cand[1] = float(np.clip(lift, limits[1, 0], limits[1, 1]))
    cand[2] = float(np.clip(elbow, limits[2, 0], limits[2, 1]))
    cand[3] = float(np.clip(wrist_flex, limits[3, 0], limits[3, 1]))
    return cand


def _warm_roll_seed(
    seed: np.ndarray, target_rot: np.ndarray, limits: np.ndarray
) -> np.ndarray:
    r_seed = tool_pose(seed)[:3, :3]
    twist_deg = math.degrees(_jaw_roll_error_rad(r_seed, target_rot))
    raw_roll = float(seed[WRIST_ROLL]) + _wrap_angle_deg(-twist_deg)
    lo, hi = float(limits[WRIST_ROLL, 0]), float(limits[WRIST_ROLL, 1])
    if raw_roll < lo and raw_roll + 360.0 <= hi:
        raw_roll += 360.0
    elif raw_roll > hi and raw_roll - 360.0 >= lo:
        raw_roll -= 360.0
    out = seed.copy()
    out[WRIST_ROLL] = float(np.clip(raw_roll, lo, hi))
    return out


def solve_pose(
    target_pos: np.ndarray,
    target_rot: np.ndarray,
    seed_deg: np.ndarray,
    limits_deg: np.ndarray,
) -> tuple[np.ndarray, float, float, float, bool]:
    """Multi-start heading-invariant 5-DOF IK: (joints5, pos_err, tilt_err, roll_err, ok)."""
    limits = np.asarray(limits_deg, dtype=np.float64)[:ARM_JOINTS]
    seed = np.clip(np.asarray(seed_deg, dtype=np.float64)[:ARM_JOINTS], limits[:, 0], limits[:, 1])
    target_tilt_deg = _tilt_deg_from_rot(target_rot)
    pan_a = _analytic_pan_seed(target_pos, seed, limits, lift=0.0, elbow=30.0, wrist_flex=20.0)
    pan_b = _analytic_pan_seed(target_pos, seed, limits, lift=-25.0, elbow=55.0, wrist_flex=-20.0)
    pan_c = _analytic_pan_seed(target_pos, seed, limits, lift=45.0, elbow=35.0, wrist_flex=30.0)
    candidates = (
        seed,
        _warm_roll_seed(seed, target_rot, limits),
        _warm_roll_seed(pan_a, target_rot, limits),
        _warm_roll_seed(pan_b, target_rot, limits),
        _warm_roll_seed(pan_c, target_rot, limits),
    )

    best: tuple[np.ndarray, float, float, float, bool] | None = None
    best_score = float("inf")
    for cand_seed in candidates:
        sol = _solve_5dof_lm(target_pos, target_rot, target_tilt_deg, cand_seed, limits)
        _, pos_err, tilt_err, twist_err, converged = sol
        score = pos_err + 0.001 * (tilt_err + twist_err)
        if (
            best is None
            or (converged and not best[4])
            or (converged == best[4] and score < best_score)
        ):
            best = sol
            best_score = score
        if converged:
            break
    assert best is not None
    return best


def session_deployment_block(policy: Any) -> Mapping[str, Any] | None:
    """Raw server deployment dict from a connected policy (even for unbundled bases)."""
    dep = getattr(policy, "deployment", None)
    if isinstance(dep, Mapping):
        return dep
    conn = getattr(policy, "_connection", None)
    session = getattr(conn, "session", None)
    raw = getattr(session, "deployment", None)
    return raw if isinstance(raw, Mapping) else None


def map_deployment_cameras(
    deployment: Mapping[str, Any] | None,
    *,
    available_roles: Sequence[str] = ("side", "wrist"),
) -> tuple[tuple[str, str], ...] | None:
    """Map a deployment's declared cameras onto SO-101 rig roles ``(wire_key, rig_role)``.

    Returns ``None`` when the session carries no deployment camera list (shared models use
    the rig's own ``side`` / optional ``wrist`` keys directly).
    """
    if not isinstance(deployment, Mapping):
        return None
    raw_cameras = deployment.get("cameras")
    if not isinstance(raw_cameras, Sequence) or isinstance(raw_cameras, (str, bytes)):
        return None
    if not raw_cameras:
        return None

    entries: list[tuple[str, str]] = []
    for item in raw_cameras:
        if isinstance(item, str) and item.strip():
            entries.append((item.strip(), ""))
        elif isinstance(item, Mapping):
            key = str(item.get("key") or item.get("name") or "").strip()
            role = str(item.get("role") or item.get("slot") or "").strip().lower()
            if key:
                entries.append((key, role))
    if not entries:
        return None
    if len(entries) > 2:
        raise errors.DreamscaleError(errors.ErrorInfo(
            code="invalid_deployment",
            problem=f"this deployment expects {len(entries)} cameras, more than an SO-101 rig has",
            cause=(
                "`dreamscale run so101` drives SO-101 rigs with 1 or 2 cameras "
                "(side and optional wrist)"
            ),
            fix="drive it from Python: dreamscale.connect(...), then policy.predict(...)",
        ))

    def _is_wrist(key: str, role: str) -> bool:
        if role:
            return "wrist" in role
        return "wrist" in key.lower() or "hand" in key.lower()

    roles = tuple(available_roles)
    if len(entries) == 1:
        k0, r0 = entries[0]
        target_role = "wrist" if _is_wrist(k0, r0) else "side"
        if target_role not in roles:
            raise errors.DreamscaleError(errors.ErrorInfo(
                code="invalid_deployment",
                problem=f"this deployment needs a {target_role} camera",
                cause=f"no {target_role} camera is configured on this SO-101 rig",
                fix="configure cameras with `dreamscale robots so101 setup`",
            ))
        return ((k0, target_role),)

    if "side" not in roles or "wrist" not in roles:
        raise errors.DreamscaleError(errors.ErrorInfo(
            code="invalid_deployment",
            problem="this deployment needs two cameras (side and wrist)",
            cause="this SO-101 rig doesn't have both side and wrist cameras configured",
            fix="configure both cameras with `dreamscale robots so101 setup`",
        ))

    (k0, r0), (k1, r1) = entries
    w0, w1 = _is_wrist(k0, r0), _is_wrist(k1, r1)
    if w0 and not w1:
        return ((k0, "wrist"), (k1, "side"))
    if w1 and not w0:
        return ((k0, "side"), (k1, "wrist"))
    # Two scene/untagged cameras (e.g. up + side): preserve declared order onto side, then wrist.
    return ((k0, "side"), (k1, "wrist"))


@dataclass(frozen=True)
class So101ToolPoseObservation(RobotObservation):
    """The rig's frames under the active camera keys and the 8-value pose state, with the
    measured 6-DOF joints (the rig's hold)."""

    measured_joints: tuple[float, ...] = ()

    @property
    def hold_action(self) -> tuple[float, ...]:
        return self.measured_joints

    @property
    def joint_positions(self) -> tuple[float, ...]:
        return self.measured_joints


class So101ToolPoseAdapter:
    """The 8-value pose state of an SO-101 rig's joints (FK) and the 6-value joint targets
    of each 8-value pose row (5-DOF heading-invariant IK)."""

    def __init__(
        self,
        *,
        model: str,
        pose_approximation: PoseApproximation = MANAGED_POSE_APPROXIMATION,
        gripper_range: tuple[float, float] | None = None,
        available_roles: Sequence[str] = ("side", "wrist"),
        use_deployment_cameras: bool = False,
    ) -> None:
        self.model = model
        self._pose_approximation = pose_approximation
        self._gripper_range = gripper_range or GRIPPER_RANGE
        self._available_roles = tuple(available_roles)
        self._use_deployment_cameras = bool(use_deployment_cameras)
        self._limits = DEFAULT_LIMITS_DEG.copy()
        self._camera_map: tuple[tuple[str, str], ...] | None = None

    @property
    def calibration_id(self) -> str:
        return f"so101-gripper-base-{self._gripper_range[0]:g}-{self._gripper_range[1]:g}"

    @property
    def pose_approximation(self) -> PoseApproximation | None:
        return self._pose_approximation

    def bind_limits(self, rig: Any) -> None:
        rig_limits = getattr(rig, "limits", None)
        if isinstance(rig_limits, Mapping) and ARM in rig_limits:
            arr = np.asarray(rig_limits[ARM], dtype=np.float64)
            if arr.shape == (JOINTS, 2) and np.isfinite(arr).all():
                self._limits = arr.copy()
        rig_grip = getattr(rig, "gripper_range", None)
        if rig_grip is not None:
            self._gripper_range = (float(rig_grip[0]), float(rig_grip[1]))
        rig_roles = getattr(rig, "camera_roles", None)
        if rig_roles:
            self._available_roles = tuple(rig_roles)

    def _gripper_to_fraction(
        self, raw_deg: float, gripper_range: tuple[float, float] | None = None
    ) -> float:
        closed, open_val = gripper_range or self._gripper_range
        span = open_val - closed
        if abs(span) < 1e-9:
            return 0.0
        return float(np.clip((float(raw_deg) - closed) / span, 0.0, 1.0))

    def _fraction_to_gripper(self, fraction: float, *, saturate: bool) -> float:
        val = float(np.clip(fraction, 0.0, 1.0)) if saturate else float(fraction)
        closed, open_val = self._gripper_range
        return closed + val * (open_val - closed)

    def state(
        self, measured: Sequence[float], *, gripper_range: tuple[float, float] | None = None
    ) -> tuple[float, ...]:
        """The rig's 6 measured values (5 arm joints in degrees, then gripper) as 8D EEF pose."""
        values = np.asarray(measured, dtype=np.float64)
        if values.shape != (JOINTS,) or not np.isfinite(values).all():
            raise So101PoseError(f"Expected the rig's {JOINTS} finite measured values.")
        pose = tool_pose(values[:ARM_JOINTS])
        quat = quaternion_from_rotation(pose[:3, :3])
        grip = self._gripper_to_fraction(float(values[5]), gripper_range)
        return tuple(float(v) for v in (*pose[:3, 3], *quat, grip))

    def observe(self, observation: Any) -> So101ToolPoseObservation:
        measured = tuple(float(v) for v in observation.hold_action)
        grip_range = getattr(observation, "gripper_range", None) or self._gripper_range
        frames = {"side": observation.side_frame}
        if getattr(observation, "wrist_frame", None) is not None:
            frames["wrist"] = observation.wrist_frame
        if self._camera_map is not None:
            cameras: list[tuple[str, np.ndarray]] = []
            for key, role in self._camera_map:
                if role not in frames or frames[role] is None:
                    raise errors.DreamscaleError(errors.ErrorInfo(
                        code="invalid_deployment",
                        problem=f"this deployment needs a {role} camera ({key})",
                        cause=f"no {role} camera frame is available on this SO-101 rig",
                        fix="configure cameras with `dreamscale robots so101 setup`",
                    ))
                cameras.append((key, frames[role]))
            cam_tuple = tuple(cameras)
        else:
            cam_tuple = tuple((role, frame) for role, frame in frames.items())
        return So101ToolPoseObservation(
            cameras=cam_tuple,
            state=self.state(measured, gripper_range=grip_range),
            actions_remaining=getattr(observation, "actions_remaining", 0),
            capture_time_ns=getattr(observation, "capture_time_ns", None),
            measured_joints=measured,
        )

    def joint_chunk(
        self,
        rows: Sequence[Sequence[float]],
        seed: Sequence[float],
        validate,
        *,
        saturate_grippers: bool = True,
        on_conversion=None,
    ) -> tuple[tuple[float, ...], ...]:
        seed_arr = np.asarray(seed, dtype=np.float64)
        if seed_arr.shape != (JOINTS,) or not np.isfinite(seed_arr).all():
            raise So101PoseError(f"Expected {JOINTS} finite seed joint values.")
        limits = self._limits
        arm_limits = limits[:ARM_JOINTS]
        grip_low, grip_high = float(limits[5, 0]), float(limits[5, 1])
        current_seed = np.clip(seed_arr[:ARM_JOINTS], arm_limits[:, 0], arm_limits[:, 1]).copy()
        out: list[tuple[float, ...]] = []
        poses: list[PoseConversion] = []

        for idx, raw_row in enumerate(rows, start=1):
            arr = np.asarray(raw_row, dtype=np.float64)
            if arr.shape != (ROW,) or not np.isfinite(arr).all():
                raise So101PoseError(f"Expected {ROW} finite end-effector values.")
            target_pos = arr[:3]
            target_rot = rotation_from_quaternion(arr[3:7])
            requested = np.eye(4, dtype=np.float64)
            requested[:3, :3] = target_rot
            requested[:3, 3] = target_pos

            q_sol, pos_err, _tilt_err, _roll_err, converged = solve_pose(
                target_pos, target_rot, current_seed, arm_limits
            )
            # Snap negligible float roundoff at joint boundaries cleanly onto calibrated limits.
            for j in range(ARM_JOINTS):
                lo, hi = float(arm_limits[j, 0]), float(arm_limits[j, 1])
                if lo - _LIMIT_EPS_DEG <= q_sol[j] < lo:
                    q_sol[j] = lo
                elif hi < q_sol[j] <= hi + _LIMIT_EPS_DEG:
                    q_sol[j] = hi

            grip_val = self._fraction_to_gripper(float(arr[7]), saturate=saturate_grippers)
            if saturate_grippers:
                grip_val = float(np.clip(grip_val, grip_low, grip_high))
            target = tuple(float(v) for v in (*q_sol.tolist(), grip_val))

            achieved = tool_pose(q_sol)
            rot_err_rad = _rotation_distance_rad(achieved[:3, :3], target_rot)
            accepted = self._pose_approximation.accepts(pos_err, rot_err_rad)
            status = "exact" if converged else ("approximate" if accepted else "rejected")
            poses.append(
                PoseConversion(
                    action_index=idx,
                    arm=ARM,
                    requested_pose=tuple(tuple(float(x) for x in r) for r in requested),
                    achieved_pose=tuple(tuple(float(x) for x in r) for r in achieved),
                    joints=target,
                    native_converged=bool(converged),
                    position_error_m=float(pos_err),
                    rotation_error_rad=float(rot_err_rad),
                    status=status,
                )
            )
            if not accepted:
                err = (
                    f"Action {idx} exceeded SO-101 IK budget "
                    f"(position {pos_err * 1000:.1f} mm, rotation {rot_err_rad:.3f} rad)."
                )
                if on_conversion is not None:
                    on_conversion(
                        CartesianConversion(poses=tuple(poses), accepted=False, error=err)
                    )
                raise So101PoseError(err)

            try:
                validate(target, check_step=False)
            except BaseException as exc:
                if on_conversion is not None:
                    on_conversion(
                        CartesianConversion(poses=tuple(poses), accepted=False, error=str(exc))
                    )
                raise

            out.append(target)
            current_seed = q_sol.copy()

        if on_conversion is not None:
            on_conversion(CartesianConversion(poses=tuple(poses), accepted=True))
        return tuple(out)

    def execution_contract(self, policy_contract: Any) -> RuntimeContract:
        """The arm's calibrated joint contract for the session's 8-D hand-pose rows."""
        if (
            not isinstance(policy_contract, RuntimeContract)
            or policy_contract.action_dim != ROW
            or policy_contract.action_space != ACTION_SPACE
            or policy_contract.hold_behavior != "current_position"
        ):
            raise So101PoseError(
                "This model's actions aren't single-arm hand poses, so `dreamscale run so101` "
                "can't drive it. Upgrade dreamscale, or drive it from Python."
            )
        return RuntimeContract(
            action_hz=policy_contract.action_hz,
            chunk_size=policy_contract.execution_chunk_size,
            action_dim=JOINTS,
            action_space="absolute_joint_position",
            hold_behavior="current_position",
            native_action_hz=policy_contract.native_action_hz,
            fixed_rate=policy_contract.fixed_rate,
            joint_groups=((0, 1, 2, 3, 4),),
            gripper_indices=(5,),
            joint_unit="deg",
            min_replan_steps=policy_contract.min_replan_steps,
            wire_image=policy_contract.wire_image,
            default_mode=policy_contract.default_mode,
        )

    def provisional_contract(self) -> RuntimeContract:
        """The rig's side before a session names its rate and chunk."""
        preview = deployment_preview_contract()
        return self.execution_contract(
            RuntimeContract(
                action_hz=preview.action_hz,
                chunk_size=preview.chunk_size,
                action_dim=ROW,
                action_space=ACTION_SPACE,
                hold_behavior="current_position",
            )
        )

    def require_session(self, policy: Any) -> None:
        """Refuse a connected session this rig can't run, before anything moves."""
        self.execution_contract(getattr(policy, "runtime_contract", None))
        if self._use_deployment_cameras:
            deployment = session_deployment_block(policy)
            self._camera_map = map_deployment_cameras(
                deployment, available_roles=self._available_roles
            )
        else:
            self._camera_map = None

    def bind(self, policy: Any, rig: Any, *, on_conversion=None) -> JointExecutionPolicy:
        wrapped = JointExecutionPolicy(
            policy,
            rig,
            self,
            getattr(policy, "runtime_contract", None),
            on_conversion,
            error_type=So101PoseError,
            label="SO-101",
        )
        if isinstance(getattr(rig, "limits", None), Mapping) and rig.limits:
            wrapped.bind_limits()
        return wrapped
