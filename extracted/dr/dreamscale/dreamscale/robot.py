"""Any robot: named cameras and one state vector, for deployments with their own
embodiment (``dreamscale.connect("isaac0.5", deployment="ckpt_…")``) and for models served
from a stock LeRobot checkpoint.

The deployment or checkpoint names the cameras (in order) and the state width; values are
sent in the units the checkpoint was trained on, and actions come back the same way::

    observation = dreamscale.robot.observation(
        cameras={"exterior": exterior_rgb, "wrist": wrist_rgb},
        state=joint_positions_and_gripper,
    )
"""

from __future__ import annotations

import math
import time
from collections.abc import Mapping, Sequence
from dataclasses import KW_ONLY, dataclass, field
from typing import Literal

import numpy as np
from dreamscale_transport import CameraFrame, Observation, ObservationFrame, VectorRobotState
from dreamscale_transport.h264 import MAX_ACCESS_UNIT_BYTES, validate_h264_dimensions

from dreamscale import wire
from dreamscale.observation_checks import check_capture_time_ns

MAX_CAMERAS = 4


@dataclass(frozen=True)
class EncodedFrame:
    """One Annex-B H.264 access unit. Send every frame in decode order, without B-frames.

    Start a new stream_id with an IDR containing SPS/PPS. capture_time_ns is the
    camera's capture time on this computer's time.time_ns() clock.
    """

    data: bytes = field(repr=False)
    _: KW_ONLY
    width: int
    height: int
    is_keyframe: bool
    stream_id: str
    frame_seq: int
    capture_time_ns: int
    encoding: Literal["h264"] = "h264"
    color_space: Literal["bt709"] = "bt709"
    color_range: Literal["limited"] = "limited"

    def __post_init__(self) -> None:
        if not isinstance(self.data, bytes) or not 0 < len(self.data) <= MAX_ACCESS_UNIT_BYTES:
            raise ValueError("data must be one H.264 access unit of at most 2 MiB")
        if (self.encoding, self.color_space, self.color_range) != ("h264", "bt709", "limited"):
            raise ValueError("encoded frames must be H.264 with BT.709 limited-range color")
        validate_h264_dimensions(self.width, self.height)
        if type(self.frame_seq) is not int or not 0 <= self.frame_seq < 1 << 63:
            raise ValueError("frame_seq must be a nonnegative signed 64-bit integer")
        if (not isinstance(self.stream_id, str) or not self.stream_id.strip()
                or len(self.stream_id) > 128):
            raise ValueError("stream_id must contain 1 to 128 characters")
        if type(self.is_keyframe) is not bool:
            raise ValueError("is_keyframe must be a bool")
        ns = check_capture_time_ns(self.capture_time_ns)
        if ns is None:
            raise ValueError("capture_time_ns is required")
        object.__setattr__(self, "capture_time_ns", ns)


@dataclass(frozen=True)
class RobotObservation:
    cameras: tuple[tuple[str, np.ndarray], ...]
    state: tuple[float, ...]
    actions_remaining: int = 0
    # time.time_ns() when the frames and state were read; None: when the request is built.
    capture_time_ns: int | None = None
    camera_refs: tuple[tuple[str, int], ...] = ()

    @property
    def joint_positions(self) -> tuple[float, ...]:
        """The state vector (the run loop's hold position for absolute joint actions)."""
        return self.state

    def to_wire(self, *, session_id: str, observation_id: int, instruction: str,
                stream_cameras: list[CameraFrame] | None = None) -> Observation:
        now = time.time_ns()
        if self.camera_refs and stream_cameras is None:
            raise ValueError("camera_refs must be resolved by the policy that received the frames")
        encoded = [wire._camera_frame(key, frame) for key, frame in self.cameras]
        return Observation(
            frame=ObservationFrame(
                session_id=session_id,
                observation_id=observation_id,
                capture_time_ns=now,
                send_time_ns=now,
                cameras=stream_cameras or [camera for camera, _ in encoded],
                robot_state=VectorRobotState(state=list(self.state)),
                actions_remaining=self.actions_remaining,
                instruction=instruction,
            ),
            camera_payloads={camera.camera_id: payload for camera, payload in encoded},
        )


def observation(
    *,
    cameras: Mapping[str, np.ndarray] | None = None,
    camera_refs: Mapping[str, int] | None = None,
    state: Sequence[float],
    actions_remaining: int = 0,
    capture_time_ns: int | None = None,
) -> RobotObservation:
    """RGB frames or capture times of frames accepted by policy.push_encoded_frame().

    Supply exactly one of cameras and camera_refs, in the deployment's camera order.
    """
    if (cameras is None) == (camera_refs is None):
        raise ValueError("provide exactly one of cameras and camera_refs")
    if not 1 <= len(cameras or camera_refs or {}) <= MAX_CAMERAS:
        raise ValueError(f"cameras must name 1 to {MAX_CAMERAS} frames")
    refs: list[tuple[str, int]] = []
    for key, capture_ns in (camera_refs or {}).items():
        timestamp = check_capture_time_ns(capture_ns)
        if (not isinstance(key, str) or not key.strip() or len(key) > 128 or "@" in key
                or timestamp is None):
            raise ValueError("camera_refs must map camera names to capture times in nanoseconds")
        refs.append((key, timestamp))
    if refs and capture_time_ns is None:
        capture_time_ns = max(ns for _, ns in refs)
    frames = []
    for key, frame in (cameras or {}).items():
        array = np.asarray(frame)
        if array.ndim != 3 or array.shape[2] != 3 or array.dtype != np.uint8:
            raise ValueError(f"camera {key!r} must be an RGB uint8 frame (H, W, 3)")
        frames.append((str(key), array))
    values = tuple(float(v) for v in state)
    if not values or any(not math.isfinite(v) for v in values):
        raise ValueError("state must be a non-empty vector of finite numbers")
    if isinstance(actions_remaining, bool) or not isinstance(actions_remaining, int) or (
        actions_remaining < 0
    ):
        raise ValueError("actions_remaining must be a nonnegative integer")
    return RobotObservation(
        tuple(frames), values, actions_remaining, check_capture_time_ns(capture_time_ns),
        tuple(refs),
    )


# The earlier name, kept working (the same function).
observe = observation
