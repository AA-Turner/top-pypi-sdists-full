"""Full-rate camera tap inside a camera's capture process (`camera_sources._capture_worker`).

The capture process is the only place that sees every frame the camera delivers, at native size
and rate, before the run's inference resize and JPEG encode. Nothing here exists until the parent
asks for it: a session that records Bagel rollouts (`rollout_archival`) starts a `Recording`, and a
session that streams live video on the live link starts a `LiveVideo`. Each owns a bounded queue
and a worker thread, so capture never waits on an encoder: a frame that does not fit is dropped and
counted.

Parent → child messages (a `multiprocessing.Queue` per camera):

- `("record", {...})` starts recording into `dir`; `("record_stop", {"end_ns": ..., "abort": ...})`
  stops it (the last segment is finalized, or with `abort` every unfinished file is deleted).
- `("video", {...})`, `("video_target", bps)`, `("video_stop", None)` drive Lane 1.

Recording splits time into windows of `segment_ns` on CLOCK_MONOTONIC from `epoch_ns` (the parent
picks both, so its tick records fall in the same windows). Each window of each camera becomes one
MP4 (libx264 veryfast CRF 18, yuv420p, faststart) plus a sidecar with one JSON row per encoded
frame, and a `.done` marker the parent packages from.
"""

from __future__ import annotations

import json
import os
import queue
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

# Maximum raw frame bytes waiting for the archival encoder.
RECORD_QUEUE_BYTES = 64 * 1024 * 1024
# A live frame older than Lane 1's 120 ms latency budget is useless; at 30 fps
# four frames is that budget.
LIVE_QUEUE_FRAMES = 4
# Shared close budget for CaptureTap.close(), staying well inside ProcessCameraSource's close
# deadline so native camera reader.close() always runs.
TAP_CLOSE_TIMEOUT_S = 10.0

_PR_SET_PDEATHSIG = 1
_LIBC_PRCTL: Any = None
if sys.platform.startswith("linux"):
    try:
        import ctypes

        _LIBC_PRCTL = ctypes.CDLL("libc.so.6", use_errno=False).prctl
        _LIBC_PRCTL.argtypes = [ctypes.c_int, ctypes.c_ulong]
        _LIBC_PRCTL.restype = ctypes.c_int
    except Exception:
        _LIBC_PRCTL = None


def _make_pdeathsig_preexec(parent_pid: int) -> Any:
    if _LIBC_PRCTL is None:
        return None
    prctl = _LIBC_PRCTL
    sig = signal.SIGKILL

    def _preexec() -> None:
        prctl(_PR_SET_PDEATHSIG, sig)
        if os.getppid() != parent_pid:
            os._exit(1)

    return _preexec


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


def segment_stem(run_id: str, episode: int, segment: int, camera: str) -> str:
    return f"{run_id}_ep{episode:05d}_seg{segment:05d}_{camera}"


def stopped_marker(run_id: str, episode: int, camera: str) -> str:
    return f"{run_id}_ep{episode:05d}_{camera}.stopped"


def _write_json_atomic(path: Path, value: dict[str, Any]) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", opener=_private) as fh:
        fh.write(json.dumps(value, separators=(",", ":"), sort_keys=True))
    os.replace(tmp, path)


def _private(path: str, flags: int) -> int:
    # Camera video and its records: only their owner reads them.
    return os.open(path, flags, 0o600)


class _Segment:
    """One window of one camera: an ffmpeg process, its sidecar and counts."""

    def __init__(self, recording: Recording, index: int) -> None:
        self.recording = recording
        self.index = index
        self.stem = segment_stem(recording.run_id, recording.episode, index, recording.camera)
        directory = recording.directory
        self.mp4 = directory / f"{self.stem}.mp4"
        self.mp4_tmp = directory / f"{self.stem}.mp4.tmp"
        self.sidecar = directory / f"{self.stem}.frames.jsonl"
        self.sidecar_tmp = directory / f"{self.stem}.frames.jsonl.tmp"
        self.log = directory / f"{self.stem}.ffmpeg.log"
        self.done = directory / f"{self.stem}.done"
        self.frames = 0
        self.first_sequence: int | None = None
        self.last_sequence: int | None = None
        self.last_monotonic_ns: int | None = None
        self.error: str | None = None
        self.sidecar_fh = open(self.sidecar_tmp, "w", encoding="utf-8", opener=_private)
        try:
            with open(self.log, "wb", opener=_private) as log:
                self.proc = subprocess.Popen(
                    recording.ffmpeg_command(self.mp4_tmp),
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=log,
                    umask=0o077,
                    start_new_session=True,
                    preexec_fn=_make_pdeathsig_preexec(os.getpid()),
                )
        except BaseException:
            self.sidecar_fh.close()
            self.sidecar_tmp.unlink(missing_ok=True)
            self.log.unlink(missing_ok=True)
            raise

    def write(self, rgb: Any, wall_ns: int, mono_ns: int, sequence: int, drops: int) -> None:
        if self.error is not None:
            return
        try:
            assert self.proc.stdin is not None
            self.proc.stdin.write(memoryview(rgb).cast("B"))
        except (BrokenPipeError, OSError, ValueError) as exc:
            self.error = f"ffmpeg write failed: {exc}"
            return
        self.sidecar_fh.write(json.dumps(
            {"sequence": sequence, "wall_ns": wall_ns, "monotonic_ns": mono_ns, "drops": drops},
            separators=(",", ":"),
        ) + "\n")
        self.frames += 1
        if self.first_sequence is None:
            self.first_sequence = sequence
        self.last_sequence = sequence
        self.last_monotonic_ns = mono_ns

    def finish(self, dropped: int) -> None:
        """Close the encoder and publish the segment (or its failure) to the parent."""
        recording = self.recording
        try:
            self.sidecar_fh.close()
            if recording._stop_timed_out.is_set():
                _kill_process_group(self.proc)
                if self.proc.stdin is not None:
                    try:
                        self.proc.stdin.close()
                    except (BrokenPipeError, OSError):
                        pass
                code = self.proc.poll()
                if self.error is None:
                    self.error = "ffmpeg stop timed out"
            else:
                if self.proc.stdin is not None:
                    try:
                        self.proc.stdin.close()
                    except (BrokenPipeError, OSError):
                        pass
                try:
                    code = self.proc.wait(timeout=recording.close_timeout_s)
                except subprocess.TimeoutExpired:
                    _kill_process_group(self.proc, graceful_s=0.5)
                    code = None
            if recording._abort.is_set():
                self.mp4_tmp.unlink(missing_ok=True)
                self.sidecar_tmp.unlink(missing_ok=True)
                self.log.unlink(missing_ok=True)
                return
            if self.error is None and code != 0:
                self.error = f"ffmpeg exited with {code}"
            if self.error is None and self.frames:
                os.replace(self.mp4_tmp, self.mp4)
                os.replace(self.sidecar_tmp, self.sidecar)
                self.log.unlink(missing_ok=True)
            else:
                # Keep ffmpeg's log as the diagnostic; the partial media is unusable.
                self.mp4_tmp.unlink(missing_ok=True)
                self.sidecar_tmp.unlink(missing_ok=True)
                if self.error is None:
                    self.log.unlink(missing_ok=True)
            _write_json_atomic(self.done, {
                "camera": recording.camera,
                "episode": recording.episode,
                "segment": self.index,
                "frames": self.frames if self.error is None else 0,
                "dropped": dropped,
                "first_sequence": self.first_sequence,
                "last_sequence": self.last_sequence,
                "last_monotonic_ns": self.last_monotonic_ns,
                "width": recording.width,
                "height": recording.height,
                "fps": recording.fps,
                "error": self.error,
                "log": self.log.name if self.error is not None else None,
            })
        except OSError:
            # The work directory went away (consent revoked, or the parent cleaned up).
            pass

    def abort(self) -> None:
        # Kill ffmpeg first so closing a full/stalled stdin pipe cannot block.
        _kill_process_group(self.proc)
        if self.proc.stdin is not None:
            try:
                self.proc.stdin.close()
            except OSError:
                pass
        try:
            self.sidecar_fh.close()
        except OSError:
            pass
        for path in (self.mp4_tmp, self.sidecar_tmp, self.log):
            path.unlink(missing_ok=True)


class Recording:
    """Native-rate recording of one camera into per-window MP4 segments."""

    def __init__(self, config: dict[str, Any], *, width: int, height: int, fps: int) -> None:
        self.directory = Path(config["dir"])
        self.camera = str(config["camera"])
        self.run_id = str(config["run_id"])
        self.episode = int(config["episode"])
        self.epoch_ns = int(config["epoch_ns"])
        self.segment_ns = int(config["segment_ns"])
        self.ffmpeg = str(config["ffmpeg"])
        self.close_timeout_s = float(config.get("close_timeout_s", 15.0))
        self.width, self.height, self.fps = width, height, fps
        self.end_ns: int | None = None
        # Consent's limit (CLOCK_MONOTONIC ns, renewed by `record_until`): the recording ends
        # at the first frame past it, whatever the parent is doing.
        until = config.get("until_ns")
        self.until_ns: int | None = None if until is None else int(until)
        self.offered = 0
        self.dropped = 0
        self._dropped_by_segment: dict[int, int] = {}
        self._queue: queue.Queue[tuple[int, Any, int, int, int, int]] = queue.Queue(
            maxsize=max(2, RECORD_QUEUE_BYTES // (width * height * 3))
        )
        self._stop = threading.Event()
        self._abort = threading.Event()
        self._stop_timed_out = threading.Event()
        self._run_done = threading.Event()
        self._stop_watchdog: threading.Thread | None = None
        self._finishers: list[threading.Thread] = []
        self._finishing_lock = threading.Lock()
        self._finishing_segments: set[_Segment] = set()
        self._current_segment: _Segment | None = None
        self._thread = threading.Thread(target=self._run, name="dreamscale-camera-record",
                                        daemon=True)
        self._thread.start()

    def ffmpeg_command(self, out: Path) -> list[str]:
        # libx264 veryfast CRF 18, yuv420p, faststart, bounded thread count.
        enc_w, enc_h = self.width + self.width % 2, self.height + self.height % 2
        command = [
            self.ffmpeg, "-hide_banner", "-loglevel", "error", "-nostats", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.width}x{self.height}",
            "-r", str(self.fps), "-i", "pipe:0", "-an",
        ]
        if (enc_w, enc_h) != (self.width, self.height):
            command += ["-vf", f"pad={enc_w}:{enc_h}:0:0"]
        return command + [
            "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-r", str(self.fps), "-movflags", "+faststart",
            "-f", "mp4", str(out),
        ]

    def offer(self, rgb: Any, wall_ns: int, mono_ns: int, sequence: int) -> None:
        """Capture thread: enqueue without waiting; a full queue drops and counts the frame."""
        if self._stop.is_set() or mono_ns < self.epoch_ns:
            return
        if self.until_ns is not None and mono_ns >= self.until_ns:
            self.stop(end_ns=self.until_ns, abort=False)
            return
        if self.end_ns is not None and mono_ns >= self.end_ns:
            return
        segment = (mono_ns - self.epoch_ns) // self.segment_ns
        self.offered += 1
        try:
            self._queue.put_nowait((segment, rgb, wall_ns, mono_ns, sequence, self.dropped))
        except queue.Full:
            self.dropped += 1
            self._dropped_by_segment[segment] = self._dropped_by_segment.get(segment, 0) + 1

    def stop(self, *, end_ns: int | None, abort: bool) -> None:
        if end_ns is not None:
            self.end_ns = end_ns
        if abort:
            self._abort.set()
            with self._finishing_lock:
                finishing = list(self._finishing_segments)
                current = self._current_segment
            if finishing or current is not None:
                # Kill active/finishing encoders off the capture thread so stop() never stalls
                # frames, and unblock any current.write() stuck on a stalled ffmpeg stdin pipe.
                def _abort_active() -> None:
                    if current is not None:
                        _kill_process_group(current.proc)
                    for seg in finishing:
                        seg.abort()

                thread = threading.Thread(
                    target=_abort_active,
                    name="dreamscale-camera-abort",
                    daemon=True,
                )
                self._finishers = [t for t in self._finishers if t.is_alive()] + [thread]
                thread.start()
        else:
            with self._finishing_lock:
                start_watchdog = self._stop_watchdog is None and not self._run_done.is_set()
                if start_watchdog:
                    watchdog = threading.Thread(
                        target=self._enforce_stop_timeout,
                        name="dreamscale-camera-stop-watchdog",
                        daemon=True,
                    )
                    self._stop_watchdog = watchdog
            if start_watchdog:
                watchdog.start()
        self._stop.set()

    def _enforce_stop_timeout(self) -> None:
        if self._run_done.wait(timeout=max(0.0, self.close_timeout_s)):
            return
        self._stop_timed_out.set()
        graceful_s = min(0.5, max(0.1, self.close_timeout_s * 0.25))
        while not self._run_done.is_set():
            with self._finishing_lock:
                current = self._current_segment
                finishing = list(self._finishing_segments)
            if current is not None:
                _kill_process_group(current.proc, graceful_s=graceful_s)
            for seg in finishing:
                _kill_process_group(seg.proc, graceful_s=graceful_s)
            if self._run_done.wait(timeout=0.05):
                return

    def join(self, timeout_s: float) -> None:
        deadline = time.monotonic() + max(0.0, timeout_s)
        self._thread.join(max(0.0, deadline - time.monotonic()))
        for finisher in list(self._finishers):
            finisher.join(max(0.0, deadline - time.monotonic()))
        watchdog = self._stop_watchdog
        if watchdog is not None and watchdog is not threading.current_thread():
            watchdog.join(max(0.0, deadline - time.monotonic()))

    def finished(self) -> bool:
        return not self._thread.is_alive() and not any(t.is_alive() for t in self._finishers)

    def _finish_async(self, segment: _Segment) -> None:
        # The next window's encoder is already running; closing this one never holds the queue.
        dropped = self._dropped_by_segment.pop(segment.index, 0)

        def _finish_and_untrack() -> None:
            try:
                segment.finish(dropped)
            finally:
                with self._finishing_lock:
                    self._finishing_segments.discard(segment)

        with self._finishing_lock:
            if self._current_segment is segment:
                self._current_segment = None
            self._finishing_segments.add(segment)
        thread = threading.Thread(
            target=_finish_and_untrack,
            name="dreamscale-camera-finish", daemon=True,
        )
        self._finishers = [t for t in self._finishers if t.is_alive()] + [thread]
        thread.start()

    def _fail(self, index: int, error: str) -> None:
        stem = segment_stem(self.run_id, self.episode, index, self.camera)
        try:
            _write_json_atomic(self.directory / f"{stem}.done", {
                "camera": self.camera, "episode": self.episode, "segment": index, "frames": 0,
                "dropped": self._dropped_by_segment.pop(index, 0), "error": error,
            })
        except OSError:
            pass

    def _run(self) -> None:
        current: _Segment | None = None
        try:
            while True:
                if self._abort.is_set() or self._stop_timed_out.is_set():
                    break
                try:
                    item = self._queue.get(timeout=0.1)
                except queue.Empty:
                    if self._stop.is_set():
                        break
                    continue
                index, rgb, wall_ns, mono_ns, sequence, drops = item
                if current is not None and current.index != index:
                    self._finish_async(current)
                    current = None
                if current is None:
                    try:
                        current = _Segment(self, index)
                    except OSError as exc:
                        # No ffmpeg or no work directory: nothing more can be recorded.
                        self._fail(index, f"cannot start ffmpeg: {exc}")
                        break
                    with self._finishing_lock:
                        if self._abort.is_set() or self._stop_timed_out.is_set():
                            break
                        self._current_segment = current
                current.write(rgb, wall_ns, mono_ns, sequence, drops)
        finally:
            # Nothing more is taken, and frames still queued (an abort, or an encoder that could
            # not start) are let go at once.
            self._stop.set()
            while True:
                try:
                    self._queue.get_nowait()
                except queue.Empty:
                    break
            if current is not None:
                with self._finishing_lock:
                    self._current_segment = None
                    self._finishing_segments.add(current)
                try:
                    if self._abort.is_set():
                        current.abort()
                    else:
                        current.finish(self._dropped_by_segment.pop(current.index, 0))
                finally:
                    with self._finishing_lock:
                        self._finishing_segments.discard(current)
            else:
                with self._finishing_lock:
                    self._current_segment = None
            for finisher in self._finishers:
                finisher.join(self.close_timeout_s)
            # Every segment of this episode is published: the parent may let the camera close.
            try:
                (self.directory / stopped_marker(self.run_id, self.episode, self.camera)).touch(
                    mode=0o600)
            except OSError:
                pass
            self._run_done.set()


class LiveVideo:
    """Lane 1: one camera's frames H.264-coded at the live link's per-camera target."""

    def __init__(self, config: dict[str, Any], output: Any, *, width: int, height: int,
                 fps: int) -> None:
        from dreamscale_transport.h264 import H264Encoder, require_h264

        require_h264()
        self._encoder_type = H264Encoder
        self.camera_id = int(config["camera_id"])
        # Which start of Lane 1 this encoder serves: the parent drops frames of an earlier one.
        self.generation = int(config.get("generation", 0))
        self.target_bps = int(config["target_bps"])
        self.width, self.height, self.fps = width, height, fps
        self.output = output
        self.dropped = 0
        self.dropped_output = 0
        self._queue: queue.Queue[Any] = queue.Queue(maxsize=LIVE_QUEUE_FRAMES)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="dreamscale-camera-live",
                                        daemon=True)
        self._thread.start()

    def offer(self, rgb: Any) -> None:
        try:
            self._queue.put_nowait(rgb)
        except queue.Full:
            self.dropped += 1

    def stop(self) -> None:
        self._stop.set()

    def join(self, timeout_s: float) -> None:
        self._thread.join(timeout_s)

    def _run(self) -> None:
        encoder = None
        encoder_bps = 0
        need_keyframe = False
        while not self._stop.is_set():
            try:
                rgb = self._queue.get(timeout=0.1)
            except queue.Empty:
                continue
            target_bps = max(1, self.target_bps)
            try:
                # Reuse the encoder across GOPs instead of rebuilding libx264 thread pools
                # every second; only recreate at a GOP boundary if target bitrate shifted
                # materially.
                at_gop = encoder is not None and (encoder.frames_encoded % self.fps == 0)
                bps_changed = abs(target_bps - encoder_bps) > max(50_000, int(encoder_bps * 0.2))
                if encoder is None or (at_gop and bps_changed):
                    encoder = self._encoder_type(
                        width=self.width, height=self.height, fps=self.fps,
                        bitrate_bps=target_bps,
                    )
                    encoder_bps = target_bps
                    need_keyframe = False
                force_kf = need_keyframe
                keyframe = (encoder.frames_encoded % self.fps == 0) or force_kf
                data = encoder.encode(rgb, force_keyframe=force_kf)
                need_keyframe = False
            except (RuntimeError, ValueError):
                encoder = None
                encoder_bps = 0
                need_keyframe = False
                self.dropped += 1
                continue
            try:
                self.output.put_nowait((self.camera_id, data, keyframe, self.generation))
            except queue.Full:
                # The frames after a lost one cannot decode: force a keyframe on the next frame.
                self.dropped_output += 1
                need_keyframe = True


class CaptureTap:
    """What the capture loop hands every new frame to, once the parent asked for anything."""

    def __init__(self, control: Any, output: Any, *, fps: int) -> None:
        self.control = control
        self.output = output
        self.fps = fps
        self.recording: Recording | None = None
        self.live: LiveVideo | None = None
        self._finished: list[Recording] = []

    def poll(self, width: int, height: int) -> None:
        self._finished = [r for r in self._finished if not r.finished()]
        while True:
            try:
                kind, value = self.control.get_nowait()
            except queue.Empty:
                return
            if kind == "record":
                if self.recording is not None:
                    self.recording.stop(end_ns=None, abort=False)
                    self._finished.append(self.recording)
                self.recording = Recording(value, width=width, height=height, fps=self.fps)
            elif kind == "record_until" and self.recording is not None:
                self.recording.until_ns = int(value)
            elif kind == "record_stop":
                abort = bool(value.get("abort"))
                end_ns = value.get("end_ns")
                if self.recording is not None:
                    self.recording.stop(end_ns=end_ns, abort=abort)
                    self._finished.append(self.recording)
                    self.recording = None
                if abort:
                    for recording in self._finished:
                        recording.stop(end_ns=end_ns, abort=True)
            elif kind == "video":
                if self.live is None and width % 2 == 0 and height % 2 == 0:
                    try:
                        self.live = LiveVideo(value, self.output, width=width, height=height,
                                              fps=self.fps)
                    except (ImportError, RuntimeError):
                        self.live = None
            elif kind == "video_target" and self.live is not None:
                self.live.target_bps = int(value)
            elif kind == "video_stop" and self.live is not None:
                self.live.stop()
                self.live.join(1.0)
                self.live = None

    def offer(self, rgb: Any, wall_ns: int, mono_ns: int, sequence: int) -> None:
        height, width = rgb.shape[:2]
        if not self.control.empty():
            self.poll(width, height)
        if self.recording is not None:
            self.recording.offer(rgb, wall_ns, mono_ns, sequence)
        if self.live is not None:
            self.live.offer(rgb)

    def close(self, timeout_s: float = TAP_CLOSE_TIMEOUT_S) -> None:
        """Capture is ending: finish what was recorded so far and stop the live encoder
        within one shared deadline so native camera cleanup always runs."""
        deadline = time.monotonic() + max(0.0, timeout_s)
        if self.recording is not None:
            self.recording.stop(end_ns=None, abort=False)
            self._finished.append(self.recording)
            self.recording = None
        if self.live is not None:
            self.live.stop()
        if self.live is not None:
            self.live.join(max(0.0, deadline - time.monotonic()))
            self.live = None
        for recording in self._finished:
            recording.join(max(0.0, deadline - time.monotonic()))
