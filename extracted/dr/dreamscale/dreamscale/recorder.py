"""Latency-isolated robot episode recorder (``dreamscale.Recorder`` & ``Episode``).

Single canonical frame path:
  ``ep.step(state=..., action=..., images=...)`` delegates each RGB frame to
  ``ep.record_frame(camera, rgb, ...)`` which performs a fast defensive copy
  (``np.array(rgb, copy=True, order="C")``) and submits to a bounded 64 MiB per-camera
  queue backed by an external ``ffmpeg`` subprocess (zero Python GIL contention).
  Callers whose cameras run faster than their control loop can call ``ep.record_frame(...)``
  directly into the exact same queue.

Outputs:
  - **Local mode** (``local_dir=...``): writes standard LeRobot v3.0 folders via
    ``dreamscale_core.lerobot_v3`` (requires ``dreamscale[record]`` / ``pyarrow``).
  - **Cloud mode** (``dataset=...``): packs atomic episode TAR bundles into a scoped
    private ring (``~/.dreamscale/dataset_recordings/<dataset_id>/``) and streams them
    via ``PacedUploader`` + ``DatasetIngestTarget`` (zero ``pyarrow`` required),
    automatically pacing behind any active policy inference session via ``open_sessions``
    and draining unpaced between episodes or during human teleop takeover.
"""

from __future__ import annotations

import json
import logging
import math
import os
import shutil
import ssl
import tarfile
import tempfile
import threading
import time
import uuid
from collections.abc import Mapping, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import suppress
from dataclasses import dataclass
from io import BytesIO
from numbers import Real
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from dreamscale_core.lerobot_v3 import (
    EpisodeRecord,
    EpisodeVideo,
    align_episode_frames_to_steps,
    normalize_camera_key,
    read_frame_sidecar_mono_ns,
    write_lerobot_v3_episodes,
)
from dreamscale_transport.archival_ring import (
    DEFAULT_MAX_DISK_BYTES,
    new_run_id,
    parse_segment_name,
    private_dir,
    private_opener,
    segment_name,
)

from dreamscale import errors
from dreamscale.config import dreamscale_home, load_config
from dreamscale.policy import open_sessions
from dreamscale.video_encoder import (
    DEFAULT_CLOSE_TIMEOUT_S,
    RECORD_QUEUE_BYTES,
    SubprocessVideoEncoder,
)

if TYPE_CHECKING:
    from dreamscale_transport.paced_uploader import PacedUploader

logger = logging.getLogger(__name__)

MAX_PENDING_RECORDS = 18_000
DEFAULT_PART_MAX_DURATION_S = 60.0
Outcome = Literal["success", "failure", "aborted", "discarded"]
ActionSource = Literal["policy", "human"]
_VALID_OUTCOMES = frozenset({"success", "failure", "aborted", "discarded"})
_VALID_SOURCES = frozenset({"policy", "human"})


@dataclass(frozen=True)
class RecorderStats:
    episodes_completed: int
    episodes_discarded: int
    steps_recorded: int
    frames_recorded: int
    dropped_frames: int
    dropped_records: int
    segments_sealed: int
    segments_uploaded: int
    segments_pending: int


@dataclass(frozen=True)
class EpisodeSummary:
    episode_id: str
    task: str
    steps: int
    duration_s: float
    outcome: Outcome | None
    takeover_count: int
    takeover_frames: int
    dropped_frames: int


@dataclass(frozen=True)
class RecorderSummary:
    dataset: str | None
    local_dir: Path | None
    recording_session_id: str | None
    episodes_completed: int
    episodes_discarded: int
    finalized: bool
    dataset_version: int | None
    pending_segments: int
    stats: RecorderStats


def _require_pyarrow_for_local() -> None:
    try:
        import pyarrow  # noqa: F401
    except ImportError as exc:
        raise errors.DreamscaleError(
            errors.ErrorInfo(
                code="record_not_installed",
                problem="local LeRobot v3.0 recording requires pyarrow",
                cause="pyarrow is not installed in this Python environment",
                fix="install recording extras: pip install 'dreamscale[record]'",
            )
        ) from exc


def _validate_vector(name: str, values: Sequence[float] | np.ndarray) -> tuple[float, ...]:
    if isinstance(values, (str, bytes, Mapping)):
        raise ValueError(f"{name} must be a 1D sequence of finite numbers")
    if isinstance(values, np.ndarray):
        if values.ndim != 1 or values.size == 0:
            raise ValueError(f"{name} must be a non-empty 1D array")
        if values.dtype == np.bool_ or not np.issubdtype(values.dtype, np.number):
            raise ValueError(f"{name} must contain finite numeric values")
        if not np.all(np.isfinite(values)):
            raise ValueError(f"{name} must not contain NaN or Inf")
        return tuple(float(v) for v in values.tolist())
    try:
        raw = tuple(values)
    except TypeError as exc:
        raise ValueError(f"{name} must be a 1D sequence of finite numbers") from exc
    if not raw:
        raise ValueError(f"{name} must be non-empty")
    out: list[float] = []
    for v in raw:
        if isinstance(v, bool) or not isinstance(v, Real):
            raise ValueError(f"{name} must contain finite numeric values")
        fv = float(v)
        if not math.isfinite(fv):
            raise ValueError(f"{name} must not contain NaN or Inf")
        out.append(fv)
    return tuple(out)


def _validate_rgb(camera: str, rgb: Any) -> np.ndarray:
    if not isinstance(rgb, np.ndarray):
        arr = np.asarray(rgb)
    else:
        arr = rgb
    if arr.ndim != 3 or arr.shape[2] != 3 or arr.dtype != np.uint8:
        raise ValueError(
            f"camera {camera!r} frame must be a uint8 RGB array with shape (H, W, 3); "
            f"got dtype={arr.dtype}, shape={arr.shape}"
        )
    if arr.shape[0] < 1 or arr.shape[1] < 1:
        raise ValueError(f"camera {camera!r} frame has empty dimensions {arr.shape}")
    return arr


def _write_tar_bundle(
    tmp_path: Path,
    *,
    episode_meta: Mapping[str, Any],
    steps_payload: list[dict[str, Any]],
    videos: Mapping[str, EpisodeVideo],
    sidecars: Mapping[str, Path],
) -> None:
    """Write an atomic episode part TAR with ``0o600`` permissions."""
    meta_bytes = (json.dumps(dict(episode_meta), separators=(",", ":")) + "\n").encode("utf-8")
    steps_bytes = (
        "\n".join(json.dumps(s, separators=(",", ":")) for s in steps_payload) + "\n"
    ).encode("utf-8")

    with open(tmp_path, "wb", opener=private_opener) as raw_fh:
        with tarfile.open(fileobj=raw_fh, mode="w") as tf:
            for arcname, body in (("episode.json", meta_bytes), ("steps.jsonl", steps_bytes)):
                ti = tarfile.TarInfo(name=arcname)
                ti.size = len(body)
                ti.mode = 0o600
                tf.addfile(ti, BytesIO(body))
            for cam_key, vid in sorted(videos.items()):
                norm_key = normalize_camera_key(cam_key)
                tf.add(vid.path, arcname=f"videos/{norm_key}.mp4", recursive=False)
                sc_path = sidecars.get(cam_key)
                if sc_path is not None and sc_path.is_file():
                    tf.add(sc_path, arcname=f"videos/{norm_key}.frames.jsonl", recursive=False)
        raw_fh.flush()
        os.fsync(raw_fh.fileno())


class Episode:
    """One recorded robot episode opened via ``recorder.episode(task=...)``."""

    def __init__(
        self,
        recorder: Recorder,
        *,
        episode_id: str,
        task: str,
        policy: Any | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        if not isinstance(task, str) or not task.strip():
            raise ValueError("task must be a non-empty string")
        self._recorder = recorder
        self.episode_id = episode_id
        self.task = task.strip()
        self.metadata = dict(metadata) if metadata is not None else {}
        self.checkpoint_id = self._extract_checkpoint_id(policy) or recorder.deployment

        self._work_dir = Path(
            tempfile.mkdtemp(prefix=f"ep_{episode_id}_", dir=recorder._work_root)
        )
        self._lock = threading.RLock()
        self._finished = False
        self._failed = False
        self._summary: EpisodeSummary | None = None

        self._states: list[tuple[float, ...]] = []
        self._actions: list[tuple[float, ...]] = []
        self._action_sources: list[str] = []
        self._interventions: list[bool] = []
        self._policy_actions: list[tuple[float, ...] | None] = []
        self._has_policy_action = False
        self._mono_ns: list[int] = []
        self._wall_ns: list[int] = []
        self._tasks: list[str] = []
        self._extras: list[dict[str, Any] | None] = []

        self._state_dim: int | None = None
        self._action_dim: int | None = None
        self._prev_intervention = False
        self._takeover_count = 0
        self._takeover_frames = 0
        self._dropped_records = 0
        self._frames_recorded = 0
        self._dropped_frames_sealed = 0
        self._encoders: dict[str, SubprocessVideoEncoder] = {}
        self._camera_shapes: dict[str, tuple[int, int]] = {}
        self._seen_cameras: set[str] = set()

        # Multi-part cloud streaming state (only used when cloud-only and episode > part_max_steps).
        self._part_index = 0
        self._total_steps_sealed = 0
        self._total_duration_sealed = 0.0
        self._total_takeovers_sealed = 0
        self._total_takeover_frames_sealed = 0
        self._part_seal_futures: list[Future[int]] = []
        self._part_max_steps = (
            max(1, int(round(recorder.fps * recorder._part_max_duration_s)))
            if (recorder._cloud_enabled and recorder.local_dir is None)
            else 0
        )

    @staticmethod
    def _extract_checkpoint_id(policy: Any | None) -> str | None:
        if policy is None:
            return None
        dep_id_attr = getattr(policy, "deployment_id", None)
        if isinstance(dep_id_attr, str) and dep_id_attr.strip():
            return dep_id_attr.strip()
        ckpt = getattr(policy, "checkpoint", None)
        if isinstance(ckpt, str) and ckpt.strip():
            return ckpt.strip()
        dep = getattr(policy, "deployment", None)
        if isinstance(dep, Mapping):
            dep_id = dep.get("id")
            if isinstance(dep_id, str) and dep_id.strip():
                return dep_id.strip()
        elif isinstance(dep, str) and dep.strip():
            return dep.strip()
        return None

    def __enter__(self) -> Episode:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self._finished or self._failed:
            return
        if exc_type is not None:
            self.finish(outcome="discarded")
        else:
            self.finish(outcome=None)

    def record_frame(
        self,
        camera: str,
        rgb: np.ndarray,
        *,
        monotonic_ns: int | None = None,
        wall_ns: int | None = None,
    ) -> None:
        """Submit one RGB uint8 (H, W, 3) frame into the camera's bounded encoder queue.

        Performs a fast contiguous defensive copy and never blocks on encoding.
        """
        if self._finished:
            raise RuntimeError("cannot record frames after episode.finish()")
        cam = str(camera).strip()
        if not cam:
            raise ValueError("camera name must be non-empty")
        arr = _validate_rgb(cam, rgb)
        height, width = int(arr.shape[0]), int(arr.shape[1])

        # Fail fast against target dataset's expected_schema BEFORE admitting frames.
        self._recorder._check_camera_against_schema(cam, height, width)

        with self._lock:
            if self._finished:
                raise RuntimeError("cannot record frames after episode.finish()")
            expected_shape = self._camera_shapes.get(cam)
            if expected_shape is None:
                self._camera_shapes[cam] = (height, width)
                self._seen_cameras.add(normalize_camera_key(cam))
            elif expected_shape != (height, width):
                raise ValueError(
                    f"camera {cam!r} frame shape changed from {expected_shape} to {(height, width)}"
                )
            mono = time.monotonic_ns() if monotonic_ns is None else int(monotonic_ns)
            wall = time.time_ns() if wall_ns is None else int(wall_ns)

            encoder = self._encoders.get(cam)
            if encoder is None:
                part_dir = self._work_dir / f"part_{self._part_index:04d}"
                part_dir.mkdir(parents=True, exist_ok=True)
                encoder = SubprocessVideoEncoder(
                    camera=cam,
                    output_mp4=part_dir / f"{cam}.mp4",
                    sidecar_path=part_dir / f"{cam}.frames.jsonl",
                    width=width,
                    height=height,
                    fps=self._recorder.fps,
                    ffmpeg_path=self._recorder._ffmpeg_path,
                    queue_bytes=self._recorder._queue_bytes,
                    close_timeout_s=self._recorder._encoder_close_timeout_s,
                )
                self._encoders[cam] = encoder
            if encoder.offer_copy(arr, monotonic_ns=mono, wall_ns=wall):
                self._frames_recorded += 1

    def step(
        self,
        *,
        state: Sequence[float] | np.ndarray,
        action: Sequence[float] | np.ndarray,
        images: Mapping[str, np.ndarray] | None = None,
        action_source: ActionSource = "human",
        intervention: bool = False,
        policy_action: Sequence[float] | np.ndarray | None = None,
        task: str | None = None,
        monotonic_ns: int | None = None,
        wall_ns: int | None = None,
        extra: Mapping[str, Any] | None = None,
    ) -> None:
        """Record one control tick (state, action, optional images and intervention tags)."""
        if self._finished:
            raise RuntimeError("cannot record steps after episode.finish()")
        if action_source not in _VALID_SOURCES:
            raise ValueError(f"action_source must be 'policy' or 'human', got {action_source!r}")
        state_vec = _validate_vector("state", state)
        action_vec = _validate_vector("action", action)
        pa_vec: tuple[float, ...] | None = None
        if policy_action is not None:
            pa_vec = _validate_vector("policy_action", policy_action)
            if len(pa_vec) != len(action_vec):
                raise ValueError(
                    f"policy_action dim {len(pa_vec)} does not match action dim {len(action_vec)}"
                )

        mono = time.monotonic_ns() if monotonic_ns is None else int(monotonic_ns)
        wall = time.time_ns() if wall_ns is None else int(wall_ns)

        with self._lock:
            if self._finished:
                raise RuntimeError("cannot record steps after episode.finish()")
            if self._state_dim is None:
                self._state_dim = len(state_vec)
                self._action_dim = len(action_vec)
                self._recorder._check_and_lock_dims(self._state_dim, self._action_dim)
            else:
                if len(state_vec) != self._state_dim:
                    raise ValueError(
                        f"inconsistent state width: expected {self._state_dim}, "
                        f"got {len(state_vec)}"
                    )
                if len(action_vec) != self._action_dim:
                    raise ValueError(
                        f"inconsistent action width: expected {self._action_dim}, "
                        f"got {len(action_vec)}"
                    )

            if len(self._states) >= MAX_PENDING_RECORDS:
                self._dropped_records += 1
                return

            if images is not None:
                for cam, rgb in images.items():
                    self.record_frame(cam, rgb, monotonic_ns=mono, wall_ns=wall)

            is_int = bool(intervention)
            if is_int:
                self._takeover_frames += 1
                if not self._prev_intervention:
                    self._takeover_count += 1
            self._prev_intervention = is_int

            self._states.append(state_vec)
            self._actions.append(action_vec)
            self._action_sources.append(action_source)
            self._interventions.append(is_int)
            if pa_vec is not None:
                self._has_policy_action = True
            self._policy_actions.append(pa_vec)
            self._mono_ns.append(mono)
            self._wall_ns.append(wall)
            self._tasks.append(
                task.strip() if isinstance(task, str) and task.strip() else self.task
            )
            self._extras.append(dict(extra) if extra is not None else None)

            # In cloud-only mode, rotate very long episodes (>part_max_duration_s) off the hot
            # path onto the recorder's background sealing worker so ep.step() never blocks.
            if self._part_max_steps > 0 and len(self._states) >= self._part_max_steps:
                self._schedule_cloud_part_seal(is_final_part=False, outcome=None)

    def _close_encoders_map(
        self, encoders: dict[str, SubprocessVideoEncoder]
    ) -> tuple[dict[str, EpisodeVideo], dict[str, Path], int]:
        videos: dict[str, EpisodeVideo] = {}
        sidecars: dict[str, Path] = {}
        dropped_frames = 0
        encode_errors: list[str] = []
        # Signal EOF and arm watchdogs across all cameras simultaneously so multi-camera
        # episodes finalize (and bound worst-case timeouts) in parallel rather than serially.
        for encoder in encoders.values():
            encoder.begin_finish()
        for cam, encoder in encoders.items():
            res = encoder.finish()
            dropped_frames += res.dropped
            if res.error is not None or (
                encoder.offered > 0 and (res.frames <= 0 or not res.mp4_path.exists())
            ):
                detail = res.error or "encoder produced 0 frames"
                log_tail = ""
                if encoder._log_path.is_file():
                    with suppress(OSError):
                        raw_log = encoder._log_path.read_text(encoding="utf-8", errors="replace")
                        snippet = raw_log.strip()[-512:]
                        if snippet:
                            log_tail = f" (ffmpeg log: {snippet})"
                encode_errors.append(f"camera {cam!r}: {detail}{log_tail}")
                continue
            if res.frames > 0 and res.mp4_path.exists():
                videos[cam] = EpisodeVideo(
                    camera=cam,
                    path=res.mp4_path,
                    width=res.width,
                    height=res.height,
                    fps=res.fps,
                    frames=res.frames,
                )
                sidecars[cam] = res.sidecar_path
        if encode_errors:
            raise RuntimeError(
                f"episode {self.episode_id} video encoding failed "
                f"(diagnostics preserved at {self._work_dir}): {'; '.join(encode_errors)}"
            )
        return videos, sidecars, dropped_frames

    def _close_encoders(self) -> tuple[dict[str, EpisodeVideo], dict[str, Path], int]:
        return self._close_encoders_map(self._encoders)

    @staticmethod
    def _build_steps_payload_from(
        states: list[tuple[float, ...]],
        actions: list[tuple[float, ...]],
        action_sources: list[str],
        interventions: list[bool],
        policy_actions: list[tuple[float, ...] | None],
        mono_ns: list[int],
        wall_ns: list[int],
        tasks: list[str],
        extras: list[dict[str, Any] | None],
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for i in range(len(states)):
            row: dict[str, Any] = {
                "state": list(states[i]),
                "action": list(actions[i]),
                "action_source": action_sources[i],
                "intervention": interventions[i],
                "monotonic_ns": mono_ns[i],
                "wall_ns": wall_ns[i],
                "task": tasks[i],
            }
            if policy_actions[i] is not None:
                row["policy_action"] = list(policy_actions[i])  # type: ignore[arg-type]
            if extras[i] is not None:
                row["extra"] = extras[i]
            out.append(row)
        return out

    def _build_steps_payload(self) -> list[dict[str, Any]]:
        return self._build_steps_payload_from(
            self._states,
            self._actions,
            self._action_sources,
            self._interventions,
            self._policy_actions,
            self._mono_ns,
            self._wall_ns,
            self._tasks,
            self._extras,
        )

    def _snapshot_and_reset_part(
        self, *, is_final_part: bool, outcome: Outcome | None
    ) -> dict[str, Any]:
        """O(1) hot-path buffer swap so the next part can record immediately without waiting."""
        with self._lock:
            encoders = self._encoders
            self._encoders = {}
            states = self._states
            self._states = []
            actions = self._actions
            self._actions = []
            action_sources = self._action_sources
            self._action_sources = []
            interventions = self._interventions
            self._interventions = []
            policy_actions = self._policy_actions
            self._policy_actions = []
            mono_ns = self._mono_ns
            self._mono_ns = []
            wall_ns = self._wall_ns
            self._wall_ns = []
            tasks = self._tasks
            self._tasks = []
            extras = self._extras
            self._extras = []

            steps_count = len(states)
            duration_s = steps_count / self._recorder.fps
            part_idx = self._part_index
            tc = self._takeover_count
            tf = self._takeover_frames
            self._part_index += 1
            self._total_steps_sealed += steps_count
            self._total_duration_sealed += duration_s
            self._total_takeovers_sealed += tc
            self._total_takeover_frames_sealed += tf
            self._takeover_count = 0
            self._takeover_frames = 0

        return {
            "encoders": encoders,
            "states": states,
            "actions": actions,
            "action_sources": action_sources,
            "interventions": interventions,
            "policy_actions": policy_actions,
            "mono_ns": mono_ns,
            "wall_ns": wall_ns,
            "tasks": tasks,
            "extras": extras,
            "part_idx": part_idx,
            "steps_count": steps_count,
            "duration_s": duration_s,
            "takeover_count": tc,
            "takeover_frames": tf,
            "is_final_part": is_final_part,
            "outcome": outcome,
        }

    def _execute_part_seal(self, snap: dict[str, Any]) -> int:
        videos, sidecars, dropped = self._close_encoders_map(snap["encoders"])
        part_idx = int(snap["part_idx"])
        outcome = snap["outcome"]
        cameras_meta = {
            normalize_camera_key(cam): {
                "width": v.width,
                "height": v.height,
                "fps": v.fps,
                "frames": v.frames,
            }
            for cam, v in videos.items()
        }
        ep_meta: dict[str, Any] = {
            "schema_version": 1,
            "client_episode_id": self.episode_id,
            "part_index": part_idx,
            "is_final_part": bool(snap["is_final_part"]),
            "task": self.task,
            "fps": self._recorder.fps,
            "robot_type": self._recorder.robot_type,
            "state_names": (
                list(self._recorder.state_names) if self._recorder.state_names else None
            ),
            "action_names": (
                list(self._recorder.action_names) if self._recorder.action_names else None
            ),
            "outcome": outcome,
            "takeover_count": int(snap["takeover_count"]),
            "takeover_frames": int(snap["takeover_frames"]),
            "checkpoint_id": self.checkpoint_id,
            "cameras": cameras_meta,
        }
        sidecar_meta: dict[str, Any] = {
            "client_episode_id": self.episode_id,
            "part_index": part_idx,
            "is_final_part": bool(snap["is_final_part"]),
            "frame_count": int(snap["steps_count"]),
            "duration_s": round(float(snap["duration_s"]), 6),
            "takeover_count": int(snap["takeover_count"]),
            "takeover_frames": int(snap["takeover_frames"]),
        }
        if outcome is not None and outcome != "discarded":
            sidecar_meta["outcome"] = outcome

        steps_payload = self._build_steps_payload_from(
            snap["states"],
            snap["actions"],
            snap["action_sources"],
            snap["interventions"],
            snap["policy_actions"],
            snap["mono_ns"],
            snap["wall_ns"],
            snap["tasks"],
            snap["extras"],
        )
        self._recorder._admit_cloud_tar(
            episode_meta=ep_meta,
            steps_payload=steps_payload,
            videos=videos,
            sidecars=sidecars,
            sidecar_meta=sidecar_meta,
        )
        shutil.rmtree(self._work_dir / f"part_{part_idx:04d}", ignore_errors=True)
        return dropped

    def _schedule_cloud_part_seal(self, *, is_final_part: bool, outcome: Outcome | None) -> None:
        snap = self._snapshot_and_reset_part(is_final_part=is_final_part, outcome=outcome)
        assert self._recorder._seal_executor is not None
        fut = self._recorder._seal_executor.submit(self._execute_part_seal, snap)
        self._part_seal_futures.append(fut)

    def _await_part_seals(self) -> None:
        for fut in self._part_seal_futures:
            self._dropped_frames_sealed += fut.result()
        self._part_seal_futures.clear()

    def _seal_cloud_part(self, *, is_final_part: bool, outcome: Outcome | None) -> int:
        snap = self._snapshot_and_reset_part(is_final_part=is_final_part, outcome=outcome)
        dropped = self._execute_part_seal(snap)
        self._dropped_frames_sealed += dropped
        return dropped

    def finish(
        self,
        *,
        outcome: Outcome | None = None,
        notes: str | None = None,
    ) -> EpisodeSummary:
        """Seal or discard this episode and release its encoders."""
        _ = notes
        if self._finished and self._summary is not None:
            return self._summary
        if outcome is not None and outcome not in _VALID_OUTCOMES:
            raise ValueError(
                f"outcome must be one of {sorted(_VALID_OUTCOMES)} or None, got {outcome!r}"
            )
        steps_in_buf = len(self._states)
        total_steps = self._total_steps_sealed + steps_in_buf
        discard = outcome == "discarded" or total_steps == 0

        if discard:
            self._finished = True
            for fut in self._part_seal_futures:
                with suppress(Exception):
                    self._dropped_frames_sealed += fut.result()
            self._part_seal_futures.clear()
            dropped_frames = self._dropped_frames_sealed
            for encoder in self._encoders.values():
                dropped_frames += encoder.dropped
                encoder.abort()
            shutil.rmtree(self._work_dir, ignore_errors=True)
            summary = EpisodeSummary(
                episode_id=self.episode_id,
                task=self.task,
                steps=total_steps,
                duration_s=0.0,
                outcome="discarded" if outcome == "discarded" else None,
                takeover_count=self._total_takeovers_sealed + self._takeover_count,
                takeover_frames=self._total_takeover_frames_sealed + self._takeover_frames,
                dropped_frames=dropped_frames,
            )
            self._summary = summary
            self._recorder._on_episode_discarded(self, summary)
            return summary

        try:
            self._recorder._check_expected_cameras_complete(self._seen_cameras)

            # Cloud-only mode (supports single-part and multi-part episodes).
            if self._recorder._cloud_enabled and self._recorder.local_dir is None:
                self._await_part_seals()
                self._seal_cloud_part(is_final_part=True, outcome=outcome)
                shutil.rmtree(self._work_dir, ignore_errors=True)
                summary = EpisodeSummary(
                    episode_id=self.episode_id,
                    task=self.task,
                    steps=self._total_steps_sealed,
                    duration_s=self._total_duration_sealed,
                    outcome=outcome,
                    takeover_count=self._total_takeovers_sealed,
                    takeover_frames=self._total_takeover_frames_sealed,
                    dropped_frames=self._dropped_frames_sealed,
                )
                self._summary = summary
                self._finished = True
                self._recorder._on_episode_completed(self, None, summary)
                return summary

            # Local mode (or dual local + cloud mode).
            videos, sidecars, dropped_frames = self._close_encoders()
            steps = steps_in_buf
            cam_counts = {cam: v.frames for cam, v in videos.items()}
            cam_times = {
                cam: read_frame_sidecar_mono_ns(sidecars[cam]) if cam in sidecars else []
                for cam in videos
            }
            try:
                aligned = align_episode_frames_to_steps(
                    step_mono_ns=self._mono_ns,
                    fps=self._recorder.fps,
                    camera_frame_counts=cam_counts,
                    camera_frame_times=cam_times,
                )
            except ValueError as exc:
                raise RuntimeError(
                    f"episode {self.episode_id} failed video/action alignment in local mode "
                    f"(diagnostics preserved at {self._work_dir}): {exc}"
                ) from exc

            duration_s = aligned.duration_s

            if self._recorder._cloud_enabled:
                cameras_meta = {
                    normalize_camera_key(cam): {
                        "width": v.width,
                        "height": v.height,
                        "fps": v.fps,
                        "frames": v.frames,
                    }
                    for cam, v in videos.items()
                }
                ep_meta = {
                    "schema_version": 1,
                    "client_episode_id": self.episode_id,
                    "part_index": 0,
                    "is_final_part": True,
                    "task": self.task,
                    "fps": self._recorder.fps,
                    "robot_type": self._recorder.robot_type,
                    "state_names": (
                        list(self._recorder.state_names) if self._recorder.state_names else None
                    ),
                    "action_names": (
                        list(self._recorder.action_names) if self._recorder.action_names else None
                    ),
                    "outcome": outcome,
                    "takeover_count": self._takeover_count,
                    "takeover_frames": self._takeover_frames,
                    "checkpoint_id": self.checkpoint_id,
                    "cameras": cameras_meta,
                }
                sidecar_meta = {
                    "client_episode_id": self.episode_id,
                    "part_index": 0,
                    "is_final_part": True,
                    "frame_count": steps,
                    "duration_s": round(duration_s, 6),
                    "takeover_count": self._takeover_count,
                    "takeover_frames": self._takeover_frames,
                }
                if outcome is not None and outcome != "discarded":
                    sidecar_meta["outcome"] = outcome
                self._recorder._admit_cloud_tar(
                    episode_meta=ep_meta,
                    steps_payload=self._build_steps_payload(),
                    videos=videos,
                    sidecars=sidecars,
                    sidecar_meta=sidecar_meta,
                )

            keep = aligned.keep_step_indices
            local_states = [self._states[i] for i in keep]
            local_actions = [self._actions[i] for i in keep]
            local_sources = [self._action_sources[i] for i in keep]
            local_interventions = [self._interventions[i] for i in keep]
            local_policy_actions = (
                [self._policy_actions[i] for i in keep] if self._has_policy_action else None
            )
            local_timestamps = aligned.timestamps
            local_takeover_frames = sum(1 for flag in local_interventions if flag)
            local_takeover_count = sum(
                1
                for idx, flag in enumerate(local_interventions)
                if flag and (idx == 0 or not local_interventions[idx - 1])
            )

            record = EpisodeRecord(
                task=self.task,
                fps=self._recorder.fps,
                timestamps=local_timestamps,
                states=local_states,
                actions=local_actions,
                action_sources=local_sources,
                interventions=local_interventions,
                outcome=outcome,
                takeover_count=local_takeover_count,
                takeover_frames=local_takeover_frames,
                policy_actions=local_policy_actions,
                checkpoint_id=self.checkpoint_id,
                videos=videos,
                duration_s=aligned.duration_s,
            )
            summary = EpisodeSummary(
                episode_id=self.episode_id,
                task=self.task,
                steps=len(local_states),
                duration_s=(
                    local_timestamps[-1]
                    if len(local_timestamps) > 1
                    else (len(local_states) / self._recorder.fps)
                ),
                outcome=outcome,
                takeover_count=local_takeover_count,
                takeover_frames=local_takeover_frames,
                dropped_frames=dropped_frames,
            )
            self._summary = summary
            self._finished = True
            self._recorder._on_episode_completed(self, record, summary)
            return summary
        except BaseException:
            self._failed = True
            self._recorder._preserve_work_root = True
            raise


class Recorder:
    """Record full-fidelity robot episodes into a Dreamscale Dataset (cloud) and/or local
    LeRobot v3.0 folder."""

    def __init__(
        self,
        *,
        dataset: str | None = None,
        local_dir: str | Path | None = None,
        tags: Sequence[str] | None = None,
        fps: float = 30.0,
        robot_type: str | None = None,
        deployment: str | None = None,
        auto_finalize: bool = True,
        state_names: Sequence[str] | None = None,
        action_names: Sequence[str] | None = None,
        ring_dir: str | Path | None = None,
        max_ring_bytes: int = DEFAULT_MAX_DISK_BYTES,
        part_max_duration_s: float = DEFAULT_PART_MAX_DURATION_S,
        control_plane_url: str | None = None,
        api_key: str | None = None,
        ssl_context: ssl.SSLContext | None = None,
        ffmpeg_path: str | None = None,
        queue_bytes: int = RECORD_QUEUE_BYTES,
        encoder_close_timeout_s: float = DEFAULT_CLOSE_TIMEOUT_S,
        max_pending_episodes: int = 4,
    ) -> None:
        clean_dataset = dataset.strip() if isinstance(dataset, str) and dataset.strip() else None
        if clean_dataset is None and not local_dir:
            raise ValueError("at least one of dataset or local_dir is required")
        fps_f = float(fps)
        if not math.isfinite(fps_f) or not 1.0 <= fps_f <= 100.0:
            raise ValueError(f"fps must be between 1 and 100, got {fps!r}")
        if type(max_pending_episodes) is not int or max_pending_episodes < 1:
            raise ValueError("max_pending_episodes must be a positive integer")
        if not math.isfinite(float(part_max_duration_s)) or float(part_max_duration_s) <= 0:
            raise ValueError("part_max_duration_s must be positive")
        if local_dir is not None:
            _require_pyarrow_for_local()

        self.dataset = clean_dataset
        self.local_dir = Path(local_dir).expanduser() if local_dir is not None else None
        self.fps = fps_f
        self.robot_type = robot_type
        self.deployment = deployment
        self.auto_finalize = bool(auto_finalize)
        self.state_names = tuple(state_names) if state_names is not None else None
        self.action_names = tuple(action_names) if action_names is not None else None
        self._part_max_duration_s = float(part_max_duration_s)
        self._ffmpeg_path = ffmpeg_path
        self._queue_bytes = int(queue_bytes)
        self._encoder_close_timeout_s = float(encoder_close_timeout_s)
        self._max_pending_episodes = max_pending_episodes
        self._ssl_context = ssl_context

        self._work_root = Path(tempfile.mkdtemp(prefix="dreamscale_record_"))
        self._preserve_work_root = False
        self._lock = threading.RLock()
        self._closed = False
        self._active_episode: Episode | None = None
        self._state_dim: int | None = None
        self._action_dim: int | None = None
        self._pending_episodes: list[tuple[EpisodeRecord, Path]] = []

        self._episodes_completed = 0
        self._episodes_discarded = 0
        self._steps_recorded = 0
        self._frames_recorded = 0
        self._dropped_frames = 0
        self._dropped_records = 0
        self._segments_sealed = 0

        # Cloud streaming state (Layer 2A).
        self._cloud_enabled = clean_dataset is not None
        self.dataset_id: str | None = None
        self.dataset_name: str | None = None
        self.recording_session_id: str | None = None
        self.expected_schema: dict[str, Any] | None = None
        self.tags: tuple[str, ...] = tuple(tags or ())
        self._base_url: str | None = None
        self._api_key: str | None = None
        self._ring_dir: Path | None = None
        self._uploader: PacedUploader | None = None
        self._seal_executor: ThreadPoolExecutor | None = None
        self._run_id: str | None = None
        self._seg_seq = 0
        self._finalized = False
        self._dataset_version: int | None = None

        if self._cloud_enabled:
            assert clean_dataset is not None
            cfg = load_config()
            base_url = (control_plane_url or cfg.control_plane_url).rstrip("/")
            key = api_key if api_key is not None else (cfg.api_key or "")
            if not key:
                raise errors.DreamscaleError(
                    errors.ErrorInfo(
                        code="missing_api_key",
                        problem="cloud dataset recording requires a Dreamscale API key",
                        cause=(
                            "no api_key was provided or found in DREAMSCALE_API_KEY / config.toml"
                        ),
                        fix="run `dreamscale login` or set DREAMSCALE_API_KEY",
                    )
                )
            self._base_url = base_url
            self._api_key = key
            from dreamscale_transport.paced_uploader import PacedUploader

            from dreamscale.dataset_ingest_target import (
                DatasetIngestTarget,
                create_recording_session,
            )

            sess = create_recording_session(
                base_url,
                key,
                dataset=clean_dataset,
                tags=tags,
                deployment_id=deployment,
                ssl_context=ssl_context,
            )
            self.dataset_id = str(sess["dataset_id"])
            self.dataset_name = str(sess.get("dataset_name") or clean_dataset)
            self.recording_session_id = str(sess["recording_session_id"])
            self.expected_schema = sess.get("expected_schema")
            if isinstance(sess.get("tags"), list):
                self.tags = tuple(str(t) for t in sess["tags"])

            if isinstance(self.expected_schema, Mapping):
                exp_fps = float(self.expected_schema.get("fps") or 0.0)
                if exp_fps > 0 and abs(exp_fps - self.fps) > 1e-3:
                    raise ValueError(
                        f"dataset {self.dataset_name!r} expects fps={exp_fps:g}, "
                        f"but Recorder was initialized with fps={self.fps:g}"
                    )

            scoped_ring = (
                Path(ring_dir).expanduser()
                if ring_dir is not None
                else dreamscale_home() / "dataset_recordings" / self.dataset_id
            )
            private_dir(scoped_ring)
            self._ring_dir = scoped_ring
            self._run_id = new_run_id()

            target = DatasetIngestTarget(base_url, key, ssl_context=ssl_context)
            self._uploader = PacedUploader(
                ring_dir=scoped_ring,
                target=target,
                max_disk_bytes=int(max_ring_bytes),
                ssl_context=ssl_context,
                thread_prefix="dataset-upload",
                drain_when_idle=True,
            )
            self._seal_executor = ThreadPoolExecutor(
                max_workers=1, thread_name_prefix="episode-seal"
            )
            try:
                open_sessions.attach(self._uploader)
                self._uploader.start()
            except BaseException:
                with suppress(Exception):
                    open_sessions.detach(self._uploader)
                with suppress(Exception):
                    self._uploader.stop_and_join(timeout=5.0)
                with suppress(Exception):
                    self._seal_executor.shutdown(wait=False)
                raise

    def __enter__(self) -> Recorder:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def _check_and_lock_dims(self, state_dim: int, action_dim: int) -> None:
        with self._lock:
            if isinstance(self.expected_schema, Mapping):
                exp_sd = self.expected_schema.get("state_dim")
                exp_ad = self.expected_schema.get("action_dim")
                if exp_sd is not None and int(exp_sd) != state_dim:
                    raise ValueError(
                        f"dataset {self.dataset_name!r} expects state_dim={exp_sd}, "
                        f"got {state_dim}"
                    )
                if exp_ad is not None and int(exp_ad) != action_dim:
                    raise ValueError(
                        f"dataset {self.dataset_name!r} expects action_dim={exp_ad}, "
                        f"got {action_dim}"
                    )
            if self._state_dim is None:
                self._state_dim = state_dim
                self._action_dim = action_dim
                return
            if state_dim != self._state_dim:
                raise ValueError(
                    f"episode state_dim {state_dim} does not match recorder state_dim "
                    f"{self._state_dim}"
                )
            if action_dim != self._action_dim:
                raise ValueError(
                    f"episode action_dim {action_dim} does not match recorder action_dim "
                    f"{self._action_dim}"
                )

    def _check_camera_against_schema(self, camera: str, height: int, width: int) -> None:
        if not isinstance(self.expected_schema, Mapping):
            return
        exp_cams = self.expected_schema.get("cameras")
        if not isinstance(exp_cams, Mapping):
            return
        norm_cam = normalize_camera_key(camera)
        if norm_cam not in exp_cams:
            raise ValueError(
                f"camera {norm_cam!r} is not in dataset {self.dataset_name!r} "
                f"cameras {sorted(exp_cams.keys())}"
            )
        exp_shape = exp_cams[norm_cam]
        if isinstance(exp_shape, list) and len(exp_shape) >= 2:
            exp_h, exp_w = int(exp_shape[0]), int(exp_shape[1])
            if (height, width) != (exp_h, exp_w):
                raise ValueError(
                    f"camera {norm_cam!r} resolution mismatch for dataset {self.dataset_name!r}: "
                    f"expected {exp_w}x{exp_h}, got {width}x{height}"
                )

    def _check_expected_cameras_complete(self, seen_cameras: set[str]) -> None:
        if not isinstance(self.expected_schema, Mapping):
            return
        exp_cams = self.expected_schema.get("cameras")
        if not isinstance(exp_cams, Mapping) or not exp_cams:
            return
        expected_set = set(exp_cams.keys())
        if seen_cameras != expected_set:
            raise ValueError(
                f"episode cameras {sorted(seen_cameras)} do not match dataset "
                f"{self.dataset_name!r} cameras {sorted(expected_set)}"
            )

    def _admit_cloud_tar(
        self,
        *,
        episode_meta: Mapping[str, Any],
        steps_payload: list[dict[str, Any]],
        videos: Mapping[str, EpisodeVideo],
        sidecars: Mapping[str, Path],
        sidecar_meta: Mapping[str, Any],
    ) -> Path:
        assert self._uploader is not None
        assert self.recording_session_id is not None
        assert self._run_id is not None
        assert self._ring_dir is not None

        with self._lock:
            seq = self._seg_seq
            self._seg_seq += 1

        seg_name = segment_name(self.recording_session_id, self._run_id, seq, ".tar")
        tmp_path = self._ring_dir / f"{seg_name}.tmp"
        try:
            _write_tar_bundle(
                tmp_path,
                episode_meta=episode_meta,
                steps_payload=steps_payload,
                videos=videos,
                sidecars=sidecars,
            )
            final_path = self._uploader.ring.finalize_segment(
                tmp_path, seg_name, metadata=sidecar_meta
            )
        finally:
            tmp_path.unlink(missing_ok=True)
        with self._lock:
            self._segments_sealed += 1
        return final_path

    def episode(
        self,
        *,
        task: str,
        policy: Any | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> Episode:
        """Open a new episode context."""
        if self._closed:
            raise RuntimeError("Recorder is closed")
        if self._finalized:
            raise RuntimeError(
                "Recorder session is already finalized; open a new Recorder for additional episodes"
            )
        ep = Episode(
            self,
            episode_id=f"ep_{uuid.uuid4().hex[:12]}",
            task=task,
            policy=policy,
            metadata=metadata,
        )
        self._active_episode = ep
        return ep

    def _on_episode_completed(
        self, ep: Episode, record: EpisodeRecord | None, summary: EpisodeSummary
    ) -> None:
        should_flush = False
        with self._lock:
            if self._active_episode is ep:
                self._active_episode = None
            self._episodes_completed += 1
            self._steps_recorded += summary.steps
            self._frames_recorded += ep._frames_recorded
            self._dropped_frames += summary.dropped_frames
            self._dropped_records += ep._dropped_records
            if record is not None:
                self._pending_episodes.append((record, ep._work_dir))
                should_flush = len(self._pending_episodes) >= self._max_pending_episodes
        if should_flush:
            self.flush()

    def _on_episode_discarded(self, ep: Episode, summary: EpisodeSummary) -> None:
        with self._lock:
            if self._active_episode is ep:
                self._active_episode = None
            self._episodes_discarded += 1
            self._dropped_frames += summary.dropped_frames
            self._dropped_records += ep._dropped_records

    def flush(self) -> None:
        """Materialize any completed local episodes into ``local_dir`` (LeRobot v3.0)."""
        if self.local_dir is None:
            return
        with self._lock:
            batch = list(self._pending_episodes)
        if not batch:
            return
        records = [rec for rec, _ in batch]
        work_dirs = [wd for _, wd in batch]
        write_lerobot_v3_episodes(
            self.local_dir,
            records,
            robot_type=self.robot_type,
            state_names=self.state_names,
            action_names=self.action_names,
        )
        flushed_dirs = set(work_dirs)
        with self._lock:
            self._pending_episodes = [
                item for item in self._pending_episodes if item[1] not in flushed_dirs
            ]
        for wd in work_dirs:
            shutil.rmtree(wd, ignore_errors=True)

    def _session_quarantined_count(self) -> int:
        if self._uploader is None or self.recording_session_id is None:
            return 0
        with self._uploader._state_lock:
            q_names = set(self._uploader._quarantined_segments)
        count = 0
        for name in q_names:
            parsed = parse_segment_name(name)
            if parsed is not None and parsed[0] == self.recording_session_id:
                count += 1
        return count

    def _drain_session_uploads(self, drain_timeout_s: float) -> tuple[int, int]:
        if self._uploader is None or self.recording_session_id is None:
            return 0, 0
        deadline = time.monotonic() + max(0.0, float(drain_timeout_s))
        pending = self._uploader.pending_segments_for_session(self.recording_session_id)
        while pending > 0 and time.monotonic() < deadline:
            time.sleep(0.05)
            pending = self._uploader.pending_segments_for_session(self.recording_session_id)
        return pending, self._session_quarantined_count()

    def finalize(
        self,
        *,
        wait: bool = False,
        timeout_s: float = 120.0,
        drain_timeout_s: float = 30.0,
    ) -> dict[str, Any]:
        """Request server-side zero-transcode finalization of this cloud recording session.

        Refuses if an episode is still open or if segments for this session have not finished
        uploading within ``drain_timeout_s`` so partial sessions are never finalized prematurely.
        """
        if not self._cloud_enabled or self.recording_session_id is None:
            raise RuntimeError("finalize() is only available for cloud dataset recordings")
        if self._active_episode is not None and not self._active_episode._finished:
            raise RuntimeError("finish the active episode before calling finalize()")
        assert self._base_url is not None and self._api_key is not None

        pending, quarantined = self._drain_session_uploads(drain_timeout_s)
        if pending > 0 or quarantined > 0:
            raise errors.DreamscaleError(
                errors.ErrorInfo(
                    code="recording_not_drained",
                    problem=(
                        f"cannot finalize recording session {self.recording_session_id}: "
                        f"{pending} segment(s) still uploading and {quarantined} quarantined"
                    ),
                    cause="Not all episode segments have finished uploading to cloud storage yet.",
                    fix=(
                        "Wait for uploads to drain or retry finalize() with a longer "
                        "drain_timeout_s."
                    ),
                )
            )

        from dreamscale.dataset_ingest_target import (
            finalize_recording_session,
            get_recording_status,
        )

        res = finalize_recording_session(
            self._base_url,
            self._api_key,
            self.recording_session_id,
            ssl_context=self._ssl_context,
        )
        self._finalized = True
        if res.get("version") is not None:
            self._dataset_version = int(res["version"])
        if not wait or res.get("status") == "ready":
            return res

        deadline = time.monotonic() + max(0.0, float(timeout_s))
        while time.monotonic() < deadline:
            time.sleep(1.0)
            st = get_recording_status(
                self._base_url,
                self._api_key,
                recording_session_id=self.recording_session_id,
                ssl_context=self._ssl_context,
            )
            sessions = st.get("sessions") or []
            if not sessions:
                continue
            cur = sessions[0]
            if cur.get("status") == "ready":
                if cur.get("version") is not None:
                    self._dataset_version = int(cur["version"])
                return {
                    "recording_session_id": self.recording_session_id,
                    "dataset_id": self.dataset_id,
                    "status": "ready",
                    "version": self._dataset_version,
                }
            if cur.get("status") == "failed":
                err = cur.get("error") if isinstance(cur.get("error"), dict) else {}
                raise errors.DreamscaleError(
                    errors.ErrorInfo(
                        code=str(err.get("code") or "finalize_failed"),
                        problem=str(err.get("message") or "Dataset finalization failed."),
                        cause="The server-side finalization job reported an error.",
                        fix=str(err.get("fix") or "Call recorder.finalize() to retry."),
                    )
                )
        return {
            "recording_session_id": self.recording_session_id,
            "dataset_id": self.dataset_id,
            "status": "finalizing",
            "version": self._dataset_version,
        }

    @property
    def stats(self) -> RecorderStats:
        pending = 0
        uploaded = 0
        if self._uploader is not None and self.recording_session_id is not None:
            pending = self._uploader.pending_segments_for_session(self.recording_session_id)
            uploaded = sum(
                1
                for item in list(self._uploader.completed_objects)
                if f"/{self.recording_session_id}/" in str(item.get("key", ""))
            )
        with self._lock:
            return RecorderStats(
                episodes_completed=self._episodes_completed,
                episodes_discarded=self._episodes_discarded,
                steps_recorded=self._steps_recorded,
                frames_recorded=self._frames_recorded,
                dropped_frames=self._dropped_frames,
                dropped_records=self._dropped_records,
                segments_sealed=(
                    self._segments_sealed if self._cloud_enabled else self._episodes_completed
                ),
                segments_uploaded=uploaded,
                segments_pending=(
                    pending if self._cloud_enabled else len(self._pending_episodes)
                ),
            )

    def close(
        self, *, drain_timeout_s: float = 30.0, wait_for_finalize: bool = False
    ) -> RecorderSummary:
        """Finish any open episode, flush local output, drain cloud uploads up to
        ``drain_timeout_s``, auto-finalize ONLY if every segment arrived, and clean up."""
        pending = 0
        if not self._closed:
            if (
                self._active_episode is not None
                and not self._active_episode._finished
                and not self._active_episode._failed
            ):
                self._active_episode.finish(outcome=None)
            self.flush()

            if self._uploader is not None and self.recording_session_id is not None:
                pending, quarantined = self._drain_session_uploads(drain_timeout_s)
                if pending == 0 and quarantined == 0:
                    if (
                        self.auto_finalize
                        and self._episodes_completed > 0
                        and not self._finalized
                    ):
                        try:
                            self.finalize(wait=wait_for_finalize, drain_timeout_s=0.0)
                        except Exception as exc:  # noqa: BLE001
                            logger.warning(
                                "auto-finalize failed for %s: %s (episodes remain safely uploaded)",
                                self.recording_session_id,
                                exc,
                            )
                            self._finalized = False
                else:
                    logger.warning(
                        "recording session %s closed with %d pending and %d quarantined "
                        "segment(s) after %.1fs drain timeout; skipping auto-finalize. "
                        "Segments remain safely on disk at %s and will finish uploading on "
                        "the next run.",
                        self.recording_session_id,
                        pending,
                        quarantined,
                        drain_timeout_s,
                        self._ring_dir,
                    )

                with suppress(Exception):
                    open_sessions.detach(self._uploader)
                self._uploader.stop_and_join(timeout=5.0)
            if self._seal_executor is not None:
                self._seal_executor.shutdown(wait=True)
                self._seal_executor = None

            self._closed = True
            with self._lock:
                has_pending_local = bool(self._pending_episodes)
            if not has_pending_local and not self._preserve_work_root:
                shutil.rmtree(self._work_root, ignore_errors=True)
        elif self._uploader is not None and self.recording_session_id is not None:
            pending = self._uploader.pending_segments_for_session(self.recording_session_id)

        st = self.stats
        return RecorderSummary(
            dataset=self.dataset_name or self.dataset,
            local_dir=self.local_dir,
            recording_session_id=self.recording_session_id,
            episodes_completed=st.episodes_completed,
            episodes_discarded=st.episodes_discarded,
            finalized=(
                self._finalized if self._cloud_enabled else (st.episodes_completed > 0)
            ),
            dataset_version=self._dataset_version,
            pending_segments=pending if self._cloud_enabled else 0,
            stats=st,
        )
