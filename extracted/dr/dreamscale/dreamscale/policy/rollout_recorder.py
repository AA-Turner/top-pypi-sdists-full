"""Non-blocking background recorder that emits atomic `.tar` segment bundles."""

from __future__ import annotations

import hashlib
import io
import json
import logging
import math
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import threading
import time
from collections import deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
from dreamscale_transport.archival_ring import ArchivalSegmentRing

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1
DEFAULT_SEGMENT_DURATION_S = 60.0
DEFAULT_MAX_DISK_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB
DEFAULT_MAX_QUEUE_BYTES = 64 * 1024 * 1024  # 64 MiB
DEFAULT_FFMPEG_CLOSE_TIMEOUT_S = 15.0
RING_ALLOWED_SUFFIXES: tuple[str, ...] = (".tar",)

_SAFE_KEY_RE = re.compile(r"[^A-Za-z0-9._-]+")
_LEADING_NON_ALNUM_RE = re.compile(r"^[^A-Za-z0-9]+")


def default_rollout_cache_dir(session_id: str) -> Path:
    """Return the default per-session local cache directory."""
    safe_session = _SAFE_KEY_RE.sub("_", str(session_id or "session")).strip("._") or "session"
    return Path.home() / ".cache" / "dreamscale" / "rollout-archival" / safe_session[:128]


def _sanitize_camera_key(key: str) -> str:
    """Sanitize a camera key to strictly match `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`."""
    cleaned = _SAFE_KEY_RE.sub("_", str(key))
    cleaned = _LEADING_NON_ALNUM_RE.sub("", cleaned)[:64]
    return cleaned or "camera"


def _scrub_tarinfo(info: tarfile.TarInfo) -> tarfile.TarInfo:
    info.uid = 0
    info.gid = 0
    info.uname = ""
    info.gname = ""
    return info


def _extract_observation_cameras_and_state(
    observation: Any,
) -> tuple[tuple[tuple[str, np.ndarray], ...], tuple[float, ...], str | None]:
    """Extract `(cameras, state, capture_timestamp_utc)` from SDK observation types."""
    current = getattr(observation, "current", observation)
    if current is None:
        return (), (), None

    cap_ns = getattr(current, "capture_time_ns", None)
    if cap_ns is None and isinstance(current, Mapping):
        cap_ns = current.get("capture_time_ns")
    ts_utc = (
        datetime.fromtimestamp(cap_ns / 1e9, tz=UTC).isoformat()
        if isinstance(cap_ns, int) and not isinstance(cap_ns, bool) and cap_ns > 0
        else None
    )

    cameras: list[tuple[str, np.ndarray]] = []
    if isinstance(current, Mapping):
        raw_cams = current.get("cameras")
        if isinstance(raw_cams, Mapping):
            cameras = [(str(k), v) for k, v in raw_cams.items()]
        elif isinstance(raw_cams, Sequence) and not isinstance(raw_cams, (str, bytes)):
            cameras = [(str(k), v) for k, v in raw_cams]
        elif all(k in current for k in ("top_frame", "left_frame", "right_frame")):
            cameras = [
                ("top", current["top_frame"]),
                ("left", current["left_frame"]),
                ("right", current["right_frame"]),
            ]
        raw_state = current.get("state")
        if raw_state is None:
            raw_state = current.get("joint_positions") or ()
        state = tuple(float(v) for v in raw_state)
        return tuple(cameras), state, ts_utc

    raw_cams = getattr(current, "cameras", None)
    if raw_cams:
        if isinstance(raw_cams, Mapping):
            cameras = [(str(k), v) for k, v in raw_cams.items()]
        else:
            cameras = [(str(k), v) for k, v in raw_cams]
    elif all(hasattr(current, attr) for attr in ("top_frame", "left_frame", "right_frame")):
        cameras = [
            ("top", current.top_frame),
            ("left", current.left_frame),
            ("right", current.right_frame),
        ]

    raw_state = getattr(current, "hold_action", None)
    if raw_state is None:
        raw_state = getattr(current, "state", None)
    if raw_state is None:
        raw_state = getattr(current, "joint_positions", None) or ()
    state = tuple(float(v) for v in raw_state)
    return tuple(cameras), state, ts_utc


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _sha256_and_size(path: Path, chunk_size: int = 65_536) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
            total += len(chunk)
    return digest.hexdigest(), total


@dataclass(slots=True)
class _QueuedStep:
    cameras: tuple[tuple[str, bytes, int, int], ...]  # (key, rgb24_bytes, width, height)
    state: tuple[float, ...]
    action: tuple[float, ...]
    instruction: str
    observation_id: int
    timestamp_utc: str
    monotonic_s: float
    episode_index: int
    byte_size: int
    tick_index: int | None = None


@dataclass(slots=True)
class _QueuedChunk:
    observation_id: int
    chunk_id: Any
    actions: tuple[tuple[float, ...], ...]
    timestamp_utc: str
    episode_index: int
    byte_size: int


@dataclass(slots=True)
class _CameraWriter:
    safe_key: str
    encoded_width: int
    encoded_height: int
    mp4_tmp_path: Path
    proc: subprocess.Popen[bytes]


class RolloutRecorder:
    """Non-blocking background recorder that emits v1 `.tar` rollout segments."""

    def __init__(
        self,
        *,
        enabled: bool,
        session_id: str,
        family: str,
        model: str,
        robot_type: str = "custom",
        fps: float = 25.0,
        ring_dir: Path | str | None = None,
        max_disk_bytes: int = DEFAULT_MAX_DISK_BYTES,
        max_queue_bytes: int = DEFAULT_MAX_QUEUE_BYTES,
        segment_duration_s: float = DEFAULT_SEGMENT_DURATION_S,
        max_segment_frames: int | None = None,
        ffmpeg_bin: str = "ffmpeg",
        uploader: Any | None = None,
        owns_uploader: bool = False,
        on_stop_heartbeat: Callable[[], None] | None = None,
    ) -> None:
        self.enabled = bool(enabled)
        self.session_id = str(session_id)
        self.family = str(family)
        self.model = str(model)
        self.robot_type = str(robot_type or "custom")
        self.fps = max(1.0, float(fps))
        self.ring_dir = (
            Path(ring_dir) if ring_dir is not None else default_rollout_cache_dir(self.session_id)
        )
        self.max_disk_bytes = max(1, int(max_disk_bytes))
        self.max_queue_bytes = max(1024, int(max_queue_bytes))
        self.segment_duration_s = max(0.5, float(segment_duration_s))
        self.max_segment_frames = (
            max(1, int(max_segment_frames))
            if max_segment_frames is not None
            else max(1, int(round(self.segment_duration_s * self.fps)))
        )
        self._ffmpeg_bin = str(ffmpeg_bin or "ffmpeg")
        self._uploader = uploader
        self._owns_uploader = bool(owns_uploader)
        self._on_stop_heartbeat = on_stop_heartbeat

        self.ring: ArchivalSegmentRing | None = (
            uploader.ring
            if uploader is not None and getattr(uploader, "ring", None) is not None
            else None
        )

        # Metrics (read under _lock or after close).
        self.recorded_steps = 0
        self.dropped_steps = 0
        self.segments_finalized = 0
        self.disabled_reason: str | None = None

        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._queue: deque[_QueuedStep] = deque()
        self._chunk_queue: deque[_QueuedChunk] = deque()
        self._queued_bytes = 0
        self._episode_index = 0
        self._started = False
        self._closing = False
        self._closed = False
        self._disabled = not self.enabled
        self._drain_deadline_s: float | None = None
        self._writer_thread: threading.Thread | None = None
        self._work_dir: Path | None = None
        self._active_procs: set[subprocess.Popen[bytes]] = set()
        self._logged_failure = False

    @property
    def is_active(self) -> bool:
        return self._started and not self._disabled and not self._closing and not self._closed

    def start(self) -> bool:
        """Start background writer (and owned uploader, if any). No-op when disabled."""
        if not self.enabled:
            return False
        with self._lock:
            if self._started or self._closed or self._disabled:
                return self._started and not self._disabled and not self._closed

        resolved_ffmpeg = shutil.which(self._ffmpeg_bin)
        if resolved_ffmpeg is None:
            self._disable_once(f"ffmpeg binary not found ({self._ffmpeg_bin!r})")
            return False
        self._ffmpeg_bin = resolved_ffmpeg

        try:
            self.ring_dir.mkdir(parents=True, exist_ok=True)
            self._cleanup_orphans()
            work_dir = Path(tempfile.mkdtemp(prefix=".work_", dir=str(self.ring_dir)))
        except OSError as exc:
            self._disable_once(f"rollout cache directory unavailable: {exc}")
            return False

        if self.ring is None:
            self.ring = ArchivalSegmentRing(
                self.ring_dir,
                max_disk_bytes=self.max_disk_bytes,
                allowed_suffixes=RING_ALLOWED_SUFFIXES,
            )

        with self._lock:
            if self._closed or self._disabled:
                shutil.rmtree(work_dir, ignore_errors=True)
                return False
            self._work_dir = work_dir
            self._started = True
            self._writer_thread = threading.Thread(
                target=self._run_writer,
                name="dreamscale-rollout-writer",
                daemon=True,
            )
            self._writer_thread.start()

        if self._uploader is not None and self._owns_uploader:
            try:
                self._uploader.start()
            except Exception as exc:  # noqa: BLE001 - uploader failure never breaks inference
                logger.debug("rollout archival uploader failed to start: %s", exc)
        return True

    def start_new_episode(self) -> None:
        """Advance the episode counter for subsequent recorded steps."""
        if not self.is_active:
            return
        with self._lock:
            self._episode_index += 1

    def record_step(
        self,
        *,
        cameras: Mapping[str, np.ndarray] | Sequence[tuple[str, np.ndarray]],
        state: Sequence[float],
        action: Sequence[float] | None = None,
        instruction: str = "",
        observation_id: int = 0,
        timestamp_utc: str | None = None,
        tick_index: int | None = None,
    ) -> bool:
        """Enqueue one step in O(1) without blocking or raising into live control."""
        if not self._started or self._disabled or self._closing or self._closed:
            return False
        try:
            items = list(cameras.items()) if isinstance(cameras, Mapping) else list(cameras)
            if not items:
                return False

            est_bytes = 0
            for _, frame in items:
                arr = np.asarray(frame)
                if arr.ndim != 3 or arr.shape[2] != 3 or arr.shape[0] <= 0 or arr.shape[1] <= 0:
                    return False
                est_bytes += arr.shape[0] * arr.shape[1] * 3

            # Fast lock-free drop check before allocating frame copies.
            if self._queued_bytes + est_bytes > self.max_queue_bytes:
                with self._lock:
                    self.dropped_steps += 1
                return False

            copied_cams: list[tuple[str, bytes, int, int]] = []
            total_bytes = 0
            for key, frame in items:
                arr = np.ascontiguousarray(frame, dtype=np.uint8)
                h, w, c = arr.shape
                if c != 3:
                    return False
                raw = arr.tobytes()
                copied_cams.append((str(key), raw, int(w), int(h)))
                total_bytes += len(raw)

            state_vec = tuple(float(x) for x in state)
            action_vec = tuple(float(x) for x in (action if action is not None else ()))
            if not all(math.isfinite(x) for x in state_vec) or not all(
                math.isfinite(x) for x in action_vec
            ):
                with self._lock:
                    self.dropped_steps += 1
                return False
            ts = (
                timestamp_utc
                if isinstance(timestamp_utc, str) and timestamp_utc
                else _utc_now_iso()
            )
            mono = time.monotonic()

            with self._lock:
                if self._disabled or self._closing or self._closed:
                    return False
                if self._queued_bytes + total_bytes > self.max_queue_bytes:
                    self.dropped_steps += 1
                    return False
                ep = self._episode_index
                self._queue.append(
                    _QueuedStep(
                        cameras=tuple(copied_cams),
                        state=state_vec,
                        action=action_vec,
                        instruction=str(instruction or ""),
                        observation_id=int(observation_id),
                        timestamp_utc=ts,
                        monotonic_s=mono,
                        episode_index=ep,
                        byte_size=total_bytes,
                        tick_index=None if tick_index is None else int(tick_index),
                    )
                )
                self._queued_bytes += total_bytes
                self.recorded_steps += 1
                self._cond.notify()
                return True
        except Exception:  # noqa: BLE001 - hot path must never raise into live control
            with self._lock:
                self.dropped_steps += 1
            return False

    def record_chunk(
        self,
        *,
        observation_id: int,
        actions: Sequence[Sequence[float]],
        chunk_id: Any = None,
        timestamp_utc: str | None = None,
    ) -> bool:
        """Enqueue a returned action chunk in O(1) without blocking or raising."""
        if not self._started or self._disabled or self._closing or self._closed:
            return False
        try:
            rows = tuple(tuple(float(v) for v in row) for row in actions)
            if any(not math.isfinite(v) for row in rows for v in row):
                return False
            est_bytes = sum(len(row) * 8 for row in rows) + 128
            if self._queued_bytes + est_bytes > self.max_queue_bytes:
                return False
            ts = (
                timestamp_utc
                if isinstance(timestamp_utc, str) and timestamp_utc
                else _utc_now_iso()
            )
            with self._lock:
                if self._disabled or self._closing or self._closed:
                    return False
                if self._queued_bytes + est_bytes > self.max_queue_bytes:
                    return False
                ep = self._episode_index
                self._chunk_queue.append(
                    _QueuedChunk(
                        observation_id=int(observation_id),
                        chunk_id=chunk_id,
                        actions=rows,
                        timestamp_utc=ts,
                        episode_index=ep,
                        byte_size=est_bytes,
                    )
                )
                self._queued_bytes += est_bytes
                self._cond.notify()
                return True
        except Exception:  # noqa: BLE001 - hot path must never raise into live control
            return False

    def close(
        self,
        *,
        drain_timeout_s: float = 10.0,
        uploader_timeout_s: float | None = None,
    ) -> dict[str, Any]:
        """Flush final segment atomically, drain and stop owned uploader, then stop heartbeat."""
        close_deadline = time.monotonic() + max(0.0, float(drain_timeout_s))
        with self._lock:
            already_closed = self._closed
            if not already_closed:
                self._closing = True
                self._drain_deadline_s = close_deadline
                thread = self._writer_thread
                self._cond.notify_all()
            else:
                thread = None
        if already_closed:
            return self.stats()

        if thread is not None:
            thread.join(timeout=max(0.5, close_deadline - time.monotonic()))
            if thread.is_alive():
                # Force-terminate any hung ffmpeg subprocesses so close() never hangs.
                with self._lock:
                    procs = list(self._active_procs)
                for proc in procs:
                    self._terminate_ffmpeg(proc)
                thread.join(timeout=5.0)
            with self._lock:
                if not thread.is_alive():
                    self._writer_thread = None

        uploader_stats: dict[str, Any] = {}
        if self._uploader is not None and self._owns_uploader:
            # Keep telemetry fresh while waiting for the final segment(s) to upload.
            if uploader_timeout_s is not None:
                upload_budget_s = max(0.0, float(uploader_timeout_s))
            else:
                upload_budget_s = max(0.0, close_deadline - time.monotonic())
            drain_fn = getattr(self._uploader, "is_drained", None)
            if callable(drain_fn):
                wait_deadline = time.monotonic() + upload_budget_s
                while time.monotonic() < wait_deadline:
                    try:
                        if drain_fn():
                            break
                    except Exception:  # noqa: BLE001
                        break
                    time.sleep(0.05)
            try:
                uploader_stats = self._uploader.stop_and_join(
                    timeout=max(0.5, upload_budget_s)
                )
            except Exception:  # noqa: BLE001
                logger.debug("rollout archival uploader stop failed", exc_info=True)

        if self._on_stop_heartbeat is not None:
            try:
                self._on_stop_heartbeat()
            except Exception:  # noqa: BLE001
                pass

        work_dir = self._work_dir
        self._work_dir = None
        if work_dir is not None:
            shutil.rmtree(work_dir, ignore_errors=True)

        self._cleanup_orphans()
        self._cleanup_empty_ring_dir()
        self._prune_stale_cache_sessions()

        with self._lock:
            self._closed = True
            self._queue.clear()
            self._chunk_queue.clear()
            self._queued_bytes = 0

        summary = self.stats()
        if uploader_stats:
            summary["uploader"] = uploader_stats
        return summary

    def stats(self) -> dict[str, Any]:
        with self._lock:
            return {
                "enabled": self.enabled,
                "disabled_reason": self.disabled_reason,
                "recorded_steps": self.recorded_steps,
                "dropped_steps": self.dropped_steps,
                "segments_finalized": self.segments_finalized,
            }

    # --- background writer thread -----------------------------------------------------------

    def _disable_once(self, reason: str) -> None:
        with self._lock:
            self._disabled = True
            if self.disabled_reason is None:
                self.disabled_reason = reason
            should_log = not self._logged_failure
            self._logged_failure = True
        if should_log:
            logger.debug("rollout recording disabled: %s", reason)

    def _cleanup_orphans(self) -> None:
        if not self.enabled or not self.ring_dir.exists():
            return
        try:
            for entry in self.ring_dir.iterdir():
                if entry.is_dir() and entry.name.startswith(".work_"):
                    shutil.rmtree(entry, ignore_errors=True)
                elif entry.is_file() and entry.name.endswith(".tar.tmp"):
                    try:
                        entry.unlink(missing_ok=True)
                    except OSError:
                        pass
        except OSError:
            pass

    def _cleanup_empty_ring_dir(self) -> None:
        if not self.enabled or not self.ring_dir.exists():
            return
        try:
            if not any(self.ring_dir.iterdir()):
                self.ring_dir.rmdir()
        except OSError:
            pass

    def _prune_stale_cache_sessions(
        self, *, stale_work_age_s: float = 3600.0, empty_dir_grace_s: float = 60.0
    ) -> None:
        """Bound leftover files from inactive or crashed sibling session dirs."""
        parent = self.ring_dir.parent
        if not self.enabled or parent.name != "rollout-archival" or not parent.exists():
            return
        now_wall = time.time()
        try:
            inactive_tars: list[tuple[float, int, Path]] = []
            total_bytes = 0
            if self.ring_dir.exists():
                for own in self.ring_dir.iterdir():
                    if own.is_file() and own.name.endswith(".tar"):
                        try:
                            total_bytes += own.stat().st_size
                        except OSError:
                            continue

            for child in parent.iterdir():
                if child == self.ring_dir or not child.is_dir():
                    continue
                try:
                    child_mtime = child.stat().st_mtime
                    entries = list(child.iterdir())
                except OSError:
                    continue
                if not entries:
                    if now_wall - child_mtime >= empty_dir_grace_s:
                        try:
                            child.rmdir()
                        except OSError:
                            pass
                    continue
                work_dirs = [e for e in entries if e.is_dir() and e.name.startswith(".work_")]
                if work_dirs:
                    newest_mtime = child_mtime
                    for e in entries:
                        try:
                            newest_mtime = max(newest_mtime, e.stat().st_mtime)
                        except OSError:
                            continue
                    for wd in work_dirs:
                        try:
                            for sub in wd.iterdir():
                                newest_mtime = max(newest_mtime, sub.stat().st_mtime)
                        except OSError:
                            continue
                    if now_wall - newest_mtime < stale_work_age_s:
                        continue
                    for wd in work_dirs:
                        shutil.rmtree(wd, ignore_errors=True)
                    for e in entries:
                        if e.is_file() and e.name.endswith(".tar.tmp"):
                            try:
                                e.unlink(missing_ok=True)
                            except OSError:
                                pass
                try:
                    entries = list(child.iterdir())
                except OSError:
                    continue
                for entry in entries:
                    if entry.is_file() and entry.name.endswith(".tar"):
                        try:
                            st = entry.stat()
                            total_bytes += st.st_size
                            inactive_tars.append((st.st_mtime, st.st_size, entry))
                        except OSError:
                            continue
                if not entries and now_wall - child_mtime >= empty_dir_grace_s:
                    try:
                        child.rmdir()
                    except OSError:
                        pass
            if total_bytes <= self.max_disk_bytes:
                return
            inactive_tars.sort(key=lambda item: item[0])
            for _mtime, sz, tar_path in inactive_tars:
                if total_bytes <= self.max_disk_bytes:
                    break
                try:
                    tar_path.unlink(missing_ok=True)
                    total_bytes -= sz
                    if tar_path.parent.exists() and not any(tar_path.parent.iterdir()):
                        tar_path.parent.rmdir()
                except OSError:
                    continue
        except OSError:
            pass

    def _run_writer(self) -> None:
        segment_index_by_ep: dict[int, int] = {}
        episode_frame_index_by_ep: dict[int, int] = {}
        episode_start_mono_by_ep: dict[int, float] = {}

        # Active segment state
        seg_ep: int | None = None
        seg_idx: int = 0
        seg_frames: int = 0
        seg_start_mono: float = 0.0
        seg_started_utc: str = ""
        seg_ended_utc: str = ""
        seg_state_dim: int = 0
        seg_action_dim: int = 0
        seg_cam_spec: tuple[tuple[str, int, int], ...] = ()
        seg_writers: list[_CameraWriter] = []
        seg_steps_path: Path | None = None
        seg_steps_fh: io.TextIOWrapper | None = None
        seg_chunks_path: Path | None = None
        seg_chunks_fh: io.TextIOWrapper | None = None
        seg_chunk_count: int = 0

        def _abort_segment() -> None:
            nonlocal seg_ep, seg_frames, seg_cam_spec, seg_steps_path, seg_steps_fh
            nonlocal seg_chunks_path, seg_chunks_fh, seg_chunk_count
            if seg_steps_fh is not None:
                try:
                    seg_steps_fh.close()
                except OSError:
                    pass
                seg_steps_fh = None
            if seg_steps_path is not None:
                try:
                    seg_steps_path.unlink(missing_ok=True)
                except OSError:
                    pass
                seg_steps_path = None
            if seg_chunks_fh is not None:
                try:
                    seg_chunks_fh.close()
                except OSError:
                    pass
                seg_chunks_fh = None
            if seg_chunks_path is not None:
                try:
                    seg_chunks_path.unlink(missing_ok=True)
                except OSError:
                    pass
                seg_chunks_path = None
            seg_chunk_count = 0
            for writer in seg_writers:
                self._terminate_ffmpeg(writer.proc)
                try:
                    writer.mp4_tmp_path.unlink(missing_ok=True)
                except OSError:
                    pass
            seg_writers.clear()
            seg_ep = None
            seg_frames = 0
            seg_cam_spec = ()

        def _open_segment(step: _QueuedStep) -> bool:
            nonlocal seg_ep, seg_idx, seg_frames, seg_start_mono, seg_started_utc
            nonlocal seg_ended_utc, seg_state_dim, seg_action_dim, seg_cam_spec
            nonlocal seg_steps_path, seg_steps_fh
            nonlocal seg_chunks_path, seg_chunks_fh, seg_chunk_count
            work_dir = self._work_dir
            if work_dir is None:
                return False

            ep = step.episode_index
            idx = segment_index_by_ep.get(ep, 0)
            steps_path = work_dir / f"ep{ep:05d}_seg{idx:05d}_steps.jsonl.tmp"
            try:
                steps_fh = steps_path.open("w", encoding="utf-8")
            except OSError as exc:
                self._disable_once(f"failed to open steps file: {exc}")
                return False

            writers: list[_CameraWriter] = []
            seen_safe_lower: set[str] = set()
            for key, _raw, w, h in step.cameras:
                base_safe = _sanitize_camera_key(key)
                safe = base_safe
                suffix_idx = 2
                while safe.lower() in seen_safe_lower:
                    suffix = f"_{suffix_idx}"
                    safe = f"{base_safe[: 64 - len(suffix)]}{suffix}"
                    suffix_idx += 1
                seen_safe_lower.add(safe.lower())
                enc_w = w + (w % 2)
                enc_h = h + (h % 2)
                mp4_tmp = work_dir / f"ep{ep:05d}_seg{idx:05d}_{safe}.mp4.tmp"
                proc = self._spawn_ffmpeg(w, h, enc_w, enc_h, mp4_tmp)
                if proc is None:
                    steps_fh.close()
                    steps_path.unlink(missing_ok=True)
                    for prev in writers:
                        self._terminate_ffmpeg(prev.proc)
                        prev.mp4_tmp_path.unlink(missing_ok=True)
                    return False
                writers.append(
                    _CameraWriter(
                        safe_key=safe,
                        encoded_width=enc_w,
                        encoded_height=enc_h,
                        mp4_tmp_path=mp4_tmp,
                        proc=proc,
                    )
                )

            seg_ep = ep
            seg_idx = idx
            seg_frames = 0
            seg_start_mono = step.monotonic_s
            seg_started_utc = step.timestamp_utc
            seg_ended_utc = step.timestamp_utc
            seg_state_dim = len(step.state)
            seg_action_dim = len(step.action)
            seg_cam_spec = tuple((k, w, h) for k, _, w, h in step.cameras)
            seg_writers.extend(writers)
            seg_steps_path = steps_path
            seg_steps_fh = steps_fh
            seg_chunks_path = work_dir / f"ep{ep:05d}_seg{idx:05d}_chunks.jsonl.tmp"
            seg_chunks_fh = None
            seg_chunk_count = 0
            return True

        def _drain_pending_chunks() -> None:
            nonlocal seg_chunks_fh, seg_chunk_count
            if seg_ep is None or seg_chunks_path is None:
                return
            chunks_to_write: list[_QueuedChunk] = []
            with self._lock:
                while self._chunk_queue:
                    head_ep = self._chunk_queue[0].episode_index
                    if head_ep < seg_ep:
                        stale = self._chunk_queue.popleft()
                        self._queued_bytes = max(0, self._queued_bytes - stale.byte_size)
                        continue
                    if head_ep == seg_ep:
                        ch = self._chunk_queue.popleft()
                        self._queued_bytes = max(0, self._queued_bytes - ch.byte_size)
                        chunks_to_write.append(ch)
                        continue
                    break
            if not chunks_to_write:
                return
            if seg_chunks_fh is None:
                seg_chunks_fh = seg_chunks_path.open("w", encoding="utf-8")
            for ch in chunks_to_write:
                row = {
                    "observation_id": ch.observation_id,
                    "chunk_id": ch.chunk_id,
                    "timestamp_utc": ch.timestamp_utc,
                    "actions": [list(a) for a in ch.actions],
                }
                seg_chunks_fh.write(
                    json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n"
                )
                seg_chunk_count += 1

        def _finalize_segment() -> None:
            nonlocal seg_ep, seg_frames, seg_cam_spec, seg_steps_path, seg_steps_fh
            nonlocal seg_chunks_path, seg_chunks_fh, seg_chunk_count
            if seg_ep is None or seg_frames <= 0 or seg_steps_path is None:
                _abort_segment()
                return

            try:
                _drain_pending_chunks()
            except OSError:
                pass

            ep = seg_ep
            idx = seg_idx
            steps_path = seg_steps_path
            chunks_path = seg_chunks_path
            has_chunks = seg_chunk_count > 0 and chunks_path is not None
            writers_snapshot = list(seg_writers)

            try:
                if seg_steps_fh is not None:
                    seg_steps_fh.flush()
                    seg_steps_fh.close()
                    seg_steps_fh = None
                if seg_chunks_fh is not None:
                    seg_chunks_fh.flush()
                    seg_chunks_fh.close()
                    seg_chunks_fh = None

                for writer in writers_snapshot:
                    ok = self._finish_ffmpeg(writer.proc)
                    if (
                        not ok
                        or not writer.mp4_tmp_path.exists()
                        or writer.mp4_tmp_path.stat().st_size <= 0
                    ):
                        self._disable_once(f"ffmpeg failed finalizing camera {writer.safe_key!r}")
                        _abort_segment()
                        return

                steps_sha256, steps_bytes = _sha256_and_size(steps_path)
                cameras_meta: list[dict[str, Any]] = []
                for writer in writers_snapshot:
                    mp4_sha256, mp4_bytes = _sha256_and_size(writer.mp4_tmp_path)
                    cameras_meta.append(
                        {
                            "key": writer.safe_key,
                            "width": writer.encoded_width,
                            "height": writer.encoded_height,
                            "path": f"videos/{writer.safe_key}.mp4",
                            "sha256": mp4_sha256,
                            "bytes": mp4_bytes,
                        }
                    )

                meta = {
                    "schema_version": SCHEMA_VERSION,
                    "family": self.family,
                    "session_id": self.session_id,
                    "model": self.model,
                    "robot_type": self.robot_type,
                    "episode_index": ep,
                    "segment_index": idx,
                    "fps": self.fps,
                    "started_at_utc": seg_started_utc,
                    "ended_at_utc": seg_ended_utc,
                    "frame_count": seg_frames,
                    "state_dim": seg_state_dim,
                    "action_dim": seg_action_dim,
                    "cameras": cameras_meta,
                    "steps_path": "steps.jsonl",
                    "steps_sha256": steps_sha256,
                    "steps_bytes": steps_bytes,
                }
                if has_chunks and chunks_path is not None and chunks_path.exists():
                    chunks_sha256, chunks_bytes = _sha256_and_size(chunks_path)
                    meta["chunks_path"] = "chunks.jsonl"
                    meta["chunks_sha256"] = chunks_sha256
                    meta["chunks_bytes"] = chunks_bytes
                meta_bytes = json.dumps(
                    meta, separators=(",", ":"), sort_keys=True, allow_nan=False
                ).encode("utf-8")

                tar_tmp = self.ring_dir / f"ep{ep:05d}_seg{idx:05d}.tar.tmp"
                try:
                    with tarfile.open(tar_tmp, "w") as tf:
                        meta_info = _scrub_tarinfo(tarfile.TarInfo(name="meta.json"))
                        meta_info.size = len(meta_bytes)
                        tf.addfile(meta_info, io.BytesIO(meta_bytes))
                        tf.add(steps_path, arcname="steps.jsonl", filter=_scrub_tarinfo)
                        if has_chunks and chunks_path is not None and chunks_path.exists():
                            tf.add(chunks_path, arcname="chunks.jsonl", filter=_scrub_tarinfo)
                        for writer in writers_snapshot:
                            tf.add(
                                writer.mp4_tmp_path,
                                arcname=f"videos/{writer.safe_key}.mp4",
                                filter=_scrub_tarinfo,
                            )

                    with tar_tmp.open("rb") as fh:
                        os.fsync(fh.fileno())

                    assert self.ring is not None
                    self.ring.finalize_segment(tar_tmp)
                except Exception:
                    try:
                        tar_tmp.unlink(missing_ok=True)
                    except OSError:
                        pass
                    raise
                self.ring.enforce_disk_cap()
                segment_index_by_ep[ep] = idx + 1
                with self._lock:
                    self.segments_finalized += 1
            except Exception as exc:  # noqa: BLE001 - never crash background writer
                self._disable_once(f"failed to package rollout segment: {exc}")
            finally:
                for writer in writers_snapshot:
                    self._terminate_ffmpeg(writer.proc)
                    try:
                        writer.mp4_tmp_path.unlink(missing_ok=True)
                    except OSError:
                        pass
                try:
                    steps_path.unlink(missing_ok=True)
                except OSError:
                    pass
                if chunks_path is not None:
                    try:
                        chunks_path.unlink(missing_ok=True)
                    except OSError:
                        pass
                seg_writers.clear()
                seg_steps_path = None
                seg_steps_fh = None
                seg_chunks_path = None
                seg_chunks_fh = None
                seg_chunk_count = 0
                seg_ep = None
                seg_frames = 0
                seg_cam_spec = ()

        try:
            while True:
                with self._lock:
                    while not self._queue and not self._closing and not self._disabled:
                        self._cond.wait(timeout=0.5)
                    if self._disabled:
                        break
                    if not self._queue:
                        if self._closing:
                            break
                        continue
                    if (
                        self._closing
                        and self._drain_deadline_s is not None
                        and time.monotonic() >= self._drain_deadline_s
                    ):
                        break
                    step = self._queue.popleft()
                    self._queued_bytes = max(0, self._queued_bytes - step.byte_size)

                cam_spec = tuple((k, w, h) for k, _, w, h in step.cameras)
                need_rotate = (
                    seg_ep is not None
                    and (
                        step.episode_index != seg_ep
                        or cam_spec != seg_cam_spec
                        or seg_frames >= self.max_segment_frames
                        or (step.monotonic_s - seg_start_mono) >= self.segment_duration_s
                    )
                )
                if need_rotate:
                    _finalize_segment()
                    if self._disabled:
                        break

                if seg_ep is None:
                    if not _open_segment(step):
                        break

                ep = step.episode_index
                ep_frame_idx = episode_frame_index_by_ep.get(ep, 0)
                ep_start_mono = episode_start_mono_by_ep.setdefault(ep, step.monotonic_s)
                ep_time_s = max(0.0, step.monotonic_s - ep_start_mono)

                write_ok = True
                for writer, (key, raw_rgb, _w, _h) in zip(seg_writers, step.cameras, strict=True):
                    if writer.proc.stdin is None:
                        write_ok = False
                        break
                    try:
                        writer.proc.stdin.write(raw_rgb)
                    except (BrokenPipeError, OSError, ValueError) as exc:
                        self._disable_once(f"ffmpeg write failed for camera {key!r}: {exc}")
                        write_ok = False
                        break
                if not write_ok:
                    _abort_segment()
                    break

                row = {
                    "frame_index": seg_frames,
                    "episode_frame_index": ep_frame_idx,
                    "timestamp_utc": step.timestamp_utc,
                    "episode_time_s": round(ep_time_s, 6),
                    "observation_id": step.observation_id,
                    "state": list(step.state),
                    "action": list(step.action),
                    "instruction": step.instruction,
                }
                if step.tick_index is not None:
                    row["tick_index"] = step.tick_index
                assert seg_steps_fh is not None
                try:
                    seg_steps_fh.write(
                        json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n"
                    )
                except (OSError, ValueError) as exc:
                    self._disable_once(f"failed writing steps.jsonl: {exc}")
                    _abort_segment()
                    break

                seg_frames += 1
                seg_ended_utc = step.timestamp_utc
                episode_frame_index_by_ep[ep] = ep_frame_idx + 1
                try:
                    _drain_pending_chunks()
                except OSError:
                    pass

                if seg_frames >= self.max_segment_frames:
                    _finalize_segment()
                    if self._disabled:
                        break
        finally:
            if seg_ep is not None and seg_frames > 0 and not self._disabled:
                _finalize_segment()
            else:
                _abort_segment()

    def _spawn_ffmpeg(
        self, width: int, height: int, enc_width: int, enc_height: int, out_path: Path
    ) -> subprocess.Popen[bytes] | None:
        fps_str = f"{self.fps:g}"
        cmd = [
            self._ffmpeg_bin,
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostats",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{width}x{height}",
            "-r",
            fps_str,
            "-i",
            "pipe:0",
            "-an",
        ]
        if enc_width != width or enc_height != height:
            cmd.extend(["-vf", f"pad={enc_width}:{enc_height}:0:0"])
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-r",
                fps_str,
                "-movflags",
                "+faststart",
                "-f",
                "mp4",
                str(out_path),
            ]
        )
        try:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            with self._lock:
                self._active_procs.add(proc)
            return proc
        except OSError as exc:
            self._disable_once(f"failed to launch ffmpeg: {exc}")
            return None

    def _finish_ffmpeg(self, proc: subprocess.Popen[bytes]) -> bool:
        if proc.stdin is not None:
            try:
                proc.stdin.flush()
            except (OSError, ValueError):
                pass
            try:
                proc.stdin.close()
            except (OSError, ValueError):
                pass
        try:
            rc = proc.wait(timeout=DEFAULT_FFMPEG_CLOSE_TIMEOUT_S)
            return rc == 0
        except subprocess.TimeoutExpired:
            self._terminate_ffmpeg(proc)
            return False
        finally:
            with self._lock:
                self._active_procs.discard(proc)

    def _terminate_ffmpeg(self, proc: subprocess.Popen[bytes]) -> None:
        # Kill before closing stdin so a writer blocked on a full pipe unblocks immediately.
        if proc.poll() is None:
            try:
                proc.kill()
            except OSError:
                pass
            try:
                proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                pass
        if proc.stdin is not None:
            try:
                proc.stdin.close()
            except (OSError, ValueError):
                pass
        with self._lock:
            self._active_procs.discard(proc)
