"""Standalone non-blocking external FFmpeg subprocess video encoder for ``dreamscale.Recorder``.

Decoupled from ``ProcessCameraSource`` and ``camera_tap.py``:
  - Bounded per-camera raw-frame queue (``RECORD_QUEUE_BYTES = 64 MiB``), ``put_nowait`` only.
  - External OS ``ffmpeg`` process (zero Python GIL contention): ``libx264 -threads 1
    -preset <host-default> -crf 18 -pix_fmt yuv420p`` with explicit BT.709 limited-range tags
    and ``-movflags +faststart``.
  - Process safety: ``umask=0o077``, ``start_new_session=True`` (no ``preexec_fn`` so
    multi-threaded Linux processes never fork-deadlock), bounded stop watchdog, and
    process-group SIGTERM/SIGKILL cleanup leaving zero orphans.
"""

from __future__ import annotations

import json
import os
import platform
import queue
import signal
import subprocess
import sys
import threading
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from dreamscale_transport.media_cache import resolve_ffmpeg_path

RECORD_QUEUE_BYTES = 64 * 1024 * 1024
DEFAULT_CLOSE_TIMEOUT_S = 15.0


def _default_x264_preset() -> str:
    """Select an x264 preset sized to the host's CPU budget.

    Uses ``ultrafast`` on Linux aarch64 or low-core (<=6) hosts to prevent CPU saturation under
    multi-camera capture; uses ``veryfast`` on higher-core desktop/laptop hosts.
    """
    machine = platform.machine().lower()
    cores = os.cpu_count() or 1
    if (sys.platform.startswith("linux") and machine in ("aarch64", "arm64")) or cores <= 6:
        return "ultrafast"
    return "veryfast"


def _private_opener(path: str, flags: int) -> int:
    return os.open(path, flags, 0o600)


def _kill_process_group(proc: subprocess.Popen[Any], *, graceful_s: float = 0.0) -> None:
    if proc.poll() is not None:
        return
    if graceful_s > 0.0:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except OSError:
            try:
                proc.terminate()
            except OSError:
                pass
        try:
            proc.wait(timeout=graceful_s)
            return
        except subprocess.TimeoutExpired:
            pass
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=2.0)
    except subprocess.TimeoutExpired:
        pass


@dataclass(frozen=True)
class VideoEncodeResult:
    camera: str
    mp4_path: Path
    sidecar_path: Path
    width: int
    height: int
    fps: float
    frames: int
    dropped: int
    error: str | None = None


class SubprocessVideoEncoder:
    """One camera's non-blocking RGB24 -> H.264 MP4 encoder backed by an ``ffmpeg`` subprocess."""

    def __init__(
        self,
        *,
        camera: str,
        output_mp4: Path,
        sidecar_path: Path,
        width: int,
        height: int,
        fps: float,
        ffmpeg_path: str | None = None,
        preset: str | None = None,
        queue_bytes: int = RECORD_QUEUE_BYTES,
        close_timeout_s: float = DEFAULT_CLOSE_TIMEOUT_S,
    ) -> None:
        if width < 1 or height < 1:
            raise ValueError(f"invalid video dimensions: {width}x{height}")
        if fps <= 0:
            raise ValueError(f"fps must be positive, got {fps!r}")
        self.camera = str(camera)
        self.output_mp4 = Path(output_mp4)
        self.sidecar_path = Path(sidecar_path)
        self.width = int(width)
        self.height = int(height)
        self.fps = float(fps)
        self.ffmpeg = ffmpeg_path or resolve_ffmpeg_path()
        self.preset = (
            str(preset).strip()
            if isinstance(preset, str) and preset.strip()
            else _default_x264_preset()
        )
        self.close_timeout_s = max(0.1, float(close_timeout_s))

        self._mp4_tmp = self.output_mp4.with_name(self.output_mp4.name + ".tmp")
        self._sidecar_tmp = self.sidecar_path.with_name(self.sidecar_path.name + ".tmp")
        self._log_path = self.output_mp4.with_name(self.output_mp4.name + ".ffmpeg.log")

        frame_bytes = max(1, self.width * self.height * 3)
        max_frames = max(2, int(queue_bytes) // frame_bytes)
        self._queue: queue.Queue[tuple[Any, int, int, int, int, bool]] = queue.Queue(
            maxsize=max_frames
        )
        # Reusable contiguous RGB frame slots (bounded by max_frames) eliminate per-step
        # 2-3 MiB allocations and OS page faults on the control loop hot path.
        self._free_slots: queue.Queue[np.ndarray] = queue.Queue(maxsize=max_frames)
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._abort = threading.Event()
        self._timed_out = threading.Event()
        self._done = threading.Event()
        self._proc: subprocess.Popen[Any] | None = None
        self._watchdog: threading.Thread | None = None

        self.offered = 0
        self.dropped = 0
        self.frames = 0
        self.error: str | None = None

        self._thread = threading.Thread(
            target=self._run,
            name=f"dreamscale-video-{self.camera}",
            daemon=True,
        )
        self._thread.start()

    def _ffmpeg_command(self) -> list[str]:
        enc_w = self.width + (self.width % 2)
        enc_h = self.height + (self.height % 2)
        fps_str = f"{self.fps:g}"
        cmd = [
            self.ffmpeg,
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
            f"{self.width}x{self.height}",
            "-r",
            fps_str,
            "-i",
            "pipe:0",
            "-an",
        ]
        vf_parts: list[str] = []
        if (enc_w, enc_h) != (self.width, self.height):
            vf_parts.append(f"pad={enc_w}:{enc_h}:0:0")
        vf_parts.append("scale=out_color_matrix=bt709:out_range=tv")
        cmd += ["-vf", ",".join(vf_parts)]
        return cmd + [
            "-c:v",
            "libx264",
            "-threads",
            "1",
            "-preset",
            self.preset,
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_range",
            "tv",
            "-r",
            fps_str,
            "-movflags",
            "+faststart",
            "-f",
            "mp4",
            str(self._mp4_tmp),
        ]

    def offer(self, rgb_contiguous: Any, *, monotonic_ns: int, wall_ns: int) -> bool:
        """Non-blocking frame submission; returns False and counts drop if queue is full."""
        if self._stop.is_set() or self._abort.is_set():
            return False
        seq = self.offered
        self.offered += 1
        try:
            self._queue.put_nowait(
                (rgb_contiguous, monotonic_ns, wall_ns, seq, self.dropped, False)
            )
            return True
        except queue.Full:
            self.dropped += 1
            return False

    def offer_copy(self, rgb: np.ndarray, *, monotonic_ns: int, wall_ns: int) -> bool:
        """Non-blocking defensive copy + submit using a bounded reusable slot pool."""
        if self._stop.is_set() or self._abort.is_set():
            return False
        seq = self.offered
        self.offered += 1
        if self._queue.full():
            self.dropped += 1
            return False
        try:
            slot = self._free_slots.get_nowait()
        except queue.Empty:
            slot = np.empty((self.height, self.width, 3), dtype=np.uint8, order="C")
        np.copyto(slot, rgb)
        try:
            self._queue.put_nowait((slot, monotonic_ns, wall_ns, seq, self.dropped, True))
            return True
        except queue.Full:
            with suppress(queue.Full):
                self._free_slots.put_nowait(slot)
            self.dropped += 1
            return False

    def abort(self) -> None:
        """Immediately kill ffmpeg (if running) and discard unfinished output files."""
        self._abort.set()
        self._stop.set()
        with self._lock:
            proc = self._proc
        if proc is not None:
            threading.Thread(
                target=_kill_process_group,
                args=(proc,),
                name=f"dreamscale-video-abort-{self.camera}",
                daemon=True,
            ).start()
        self._thread.join(timeout=min(2.0, self.close_timeout_s))
        self._cleanup_temp_files()

    def begin_finish(self) -> None:
        """Signal EOF and start the stop watchdog without blocking on thread join.

        Calling ``begin_finish()`` across all camera encoders before ``finish()`` lets
        multi-camera episodes flush and enforce timeouts in parallel instead of sequentially.
        """
        self._stop.set()
        self._start_watchdog()

    def finish(self) -> VideoEncodeResult:
        """Drain queued frames, close ffmpeg within ``close_timeout_s``, and finalize MP4."""
        self.begin_finish()
        self._thread.join(timeout=self.close_timeout_s + 2.0)
        if self._watchdog is not None and self._watchdog is not threading.current_thread():
            self._watchdog.join(timeout=1.0)
        return VideoEncodeResult(
            camera=self.camera,
            mp4_path=self.output_mp4,
            sidecar_path=self.sidecar_path,
            width=self.width,
            height=self.height,
            fps=self.fps,
            frames=self.frames if self.error is None else 0,
            dropped=self.dropped,
            error=self.error,
        )

    def _start_watchdog(self) -> None:
        with self._lock:
            if self._watchdog is not None or self._done.is_set():
                return
            t = threading.Thread(
                target=self._enforce_timeout,
                name=f"dreamscale-video-watchdog-{self.camera}",
                daemon=True,
            )
            self._watchdog = t
        t.start()

    def _enforce_timeout(self) -> None:
        if self._done.wait(timeout=self.close_timeout_s):
            return
        self._timed_out.set()
        graceful_s = min(0.5, max(0.1, self.close_timeout_s * 0.25))
        while not self._done.is_set():
            with self._lock:
                proc = self._proc
            if proc is not None:
                _kill_process_group(proc, graceful_s=graceful_s)
            if self._done.wait(timeout=0.05):
                return

    def _cleanup_temp_files(self) -> None:
        for path in (self._mp4_tmp, self._sidecar_tmp, self._log_path):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass

    def _run(self) -> None:
        sidecar_fh: Any = None
        proc: subprocess.Popen[Any] | None = None
        try:
            self.output_mp4.parent.mkdir(parents=True, exist_ok=True)
            sidecar_fh = open(
                self._sidecar_tmp, "w", encoding="utf-8", opener=_private_opener
            )
            with open(self._log_path, "wb", opener=_private_opener) as log_fh:
                # Never pass preexec_fn here: in multi-threaded processes (LiveLink Tokio,
                # pyrealsense2, PacedUploader), running Python/ctypes after fork() deadlocks
                # on pthread/malloc/GIL locks before execve(). stdin=PIPE guarantees EOF on
                # parent death, and start_new_session=True + _kill_process_group prevents
                # orphans without leaving C-only async-signal-safe fork_exec().
                proc = subprocess.Popen(
                    self._ffmpeg_command(),
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=log_fh,
                    umask=0o077,
                    start_new_session=True,
                )
            with self._lock:
                self._proc = proc
                if self._abort.is_set() or self._timed_out.is_set():
                    _kill_process_group(proc)
                    return

            while True:
                if self._abort.is_set() or self._timed_out.is_set():
                    break
                try:
                    rgb, mono_ns, wall_ns, seq, drops, pooled = self._queue.get(timeout=0.05)
                except queue.Empty:
                    if self._stop.is_set():
                        break
                    continue
                try:
                    if self.error is not None:
                        continue
                    try:
                        assert proc.stdin is not None
                        raw_view = memoryview(rgb).cast("B")
                        proc.stdin.write(raw_view)
                    except (BrokenPipeError, OSError, ValueError) as exc:
                        self.error = f"ffmpeg write failed: {exc}"
                        continue
                    sidecar_fh.write(
                        json.dumps(
                            {
                                "sequence": seq,
                                "monotonic_ns": mono_ns,
                                "wall_ns": wall_ns,
                                "drops": drops,
                            },
                            separators=(",", ":"),
                        )
                        + "\n"
                    )
                    self.frames += 1
                finally:
                    if pooled:
                        with suppress(queue.Full):
                            self._free_slots.put_nowait(rgb)
        except OSError as exc:
            self.error = f"cannot start ffmpeg: {exc}"
        finally:
            # Drain any unconsumed frames immediately so memory is freed.
            while True:
                try:
                    self._queue.get_nowait()
                except queue.Empty:
                    break
            if sidecar_fh is not None:
                try:
                    sidecar_fh.close()
                except OSError:
                    pass
            code: int | None = None
            if proc is not None:
                if self._abort.is_set() or self._timed_out.is_set():
                    _kill_process_group(proc)
                    if proc.stdin is not None:
                        try:
                            proc.stdin.close()
                        except OSError:
                            pass
                    code = proc.poll()
                    if self._timed_out.is_set() and self.error is None:
                        self.error = "ffmpeg stop timed out"
                else:
                    if proc.stdin is not None:
                        try:
                            proc.stdin.close()
                        except OSError:
                            pass
                    try:
                        code = proc.wait(timeout=self.close_timeout_s)
                    except subprocess.TimeoutExpired:
                        _kill_process_group(proc, graceful_s=0.5)
                        code = None
                        if self.error is None:
                            self.error = "ffmpeg stop timed out"
            with self._lock:
                self._proc = None

            if self._abort.is_set():
                self._cleanup_temp_files()
            else:
                if self.error is None and proc is not None and code != 0:
                    self.error = f"ffmpeg exited with {code}"
                if self.error is None and self.frames > 0:
                    try:
                        os.replace(self._mp4_tmp, self.output_mp4)
                        os.replace(self._sidecar_tmp, self.sidecar_path)
                        self._log_path.unlink(missing_ok=True)
                    except OSError as exc:
                        self.error = f"cannot finalize mp4: {exc}"
                        self._cleanup_temp_files()
                else:
                    self._mp4_tmp.unlink(missing_ok=True)
                    self._sidecar_tmp.unlink(missing_ok=True)
                    if self.error is None:
                        self._log_path.unlink(missing_ok=True)
            self._done.set()
