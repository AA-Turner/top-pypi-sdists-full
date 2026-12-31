"""Bagel rollout recording: native-rate camera video plus per-tick records, in 60 s segments.

Only a session whose response carried `rollout_archival` (Bagel-Robotics-1 with the org's data
sharing on) ever builds a `RolloutRecorder`; otherwise nothing here runs: no thread, no ffmpeg,
no ring files.

- Video is recorded inside each camera's capture process (`hardware.camera_tap`), every frame at
  native size and rate, before the run's inference resize.
- Ticks come from the run loop's dispatch events (emitted right after each `act()`): requested
  action, `ActResult.accepted_action` (none on a held tick), the measured joint state the rig read
  for that dispatch, dispatch times, instruction, and the observation/chunk the action came from.
  Every returned chunk is kept too.
- Both share CLOCK_MONOTONIC windows from one epoch per task, so each segment TAR (per-camera MP4
  + frame sidecar, `steps.jsonl`, `chunks.jsonl`, `meta.json`) joins exactly.
- Segments go to the transport's archival ring, which the uploader drains in the background and
  on later runs. A task's end waits (bounded) for its cameras to publish their last segment, and
  closing waits (bounded) for that segment to be packaged; uploads never hold either.
- A run killed mid-session leaves its work directory: the next recorder to take the ring packages
  its finished windows into the ring (counted against the ring's cap) and deletes the rest.
- When the control plane answers `consent_revoked` for the session (an upload, or the uploader's
  consent probe every `CONSENT_RECHECK_S`), the uploader aborts its open upload and deletes the
  session's unuploaded segments; the recorder sees it within one packaging tick, stops every
  camera recording and deletes its unfinished files. The robot keeps running. Recording therefore
  stops at most one probe interval plus a packaging tick after sharing is turned off.
"""

from __future__ import annotations

import atexit
import hashlib
import io
import json
import logging
import os
import re
import shutil
import tarfile
import threading
import time
import uuid
import weakref
from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

from dreamscale_transport.archival_ring import (
    RingFullError,
    private_dir,
    private_opener,
    segment_name,
)
from dreamscale_transport.archival_uploader import ArchivalUploader, RingBusyError
from dreamscale_transport.media_cache import MediaCacheError, resolve_ffmpeg_path

from dreamscale.hardware.camera_tap import stopped_marker
from dreamscale.policy import open_sessions
from dreamscale.policy.types import ChunkEvent, DispatchEvent, RunHooks

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 2
# Default rollout segment window duration in seconds.
SEGMENT_S = 60.0
# How long a camera may take to close its encoder after a window ends before the segment is
# packaged without it.
FFMPEG_CLOSE_TIMEOUT_S = 15.0
# The longest closing waits: a camera that never finishes its window is waited for twice its
# encoder's close timeout (`_package`), then the window goes without it.
CLOSE_TIMEOUT_S = 2 * FFMPEG_CLOSE_TIMEOUT_S + 1.0
# Tick and chunk records waiting for the packaging thread: ten minutes at 30 Hz. A full queue
# drops and counts, never blocks the control loop.
MAX_PENDING_RECORDS = 18_000
PACK_INTERVAL_S = 0.2
# How long one confirmation of the organization's consent lets this session record: the promised
# cutoff after an opt-out (the uploader re-reads consent every CONSENT_RECHECK_S, 50 s, so an
# answered read renews it in time). Each camera and the tick records stop at that instant on
# their own, whatever the packaging thread is doing; what was recorded before stays.
CONSENT_VALID_S = 60.0
# A tick is queued when its act() returns but stamped when it started: a window that closes by
# the clock is packaged this long after, far longer than one act() at 30 Hz, so none lands late.
PACKAGE_GRACE_NS = 1_000_000_000

_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


_LEGACY_WARNED_ROOTS: set[Path] = set()


def _warn_legacy_cache_if_present(root: Path) -> None:
    """Warn once per process if unmigrated pre-scoped archival files exist in the legacy root."""
    if root in _LEGACY_WARNED_ROOTS or not root.is_dir():
        return
    try:
        has_legacy = any(
            p.name == ".upload_state.json"
            or p.name.startswith(".work_")
            or p.suffix == ".tar"
            for p in root.iterdir()
        )
    except OSError:
        return
    if has_legacy:
        _LEGACY_WARNED_ROOTS.add(root)
        logger.warning(
            "Found legacy rollout archival files in %s; new sessions store segments in "
            "account-scoped subdirectories and do not upload legacy root files automatically.",
            root,
        )


def rollout_cache_dir(
    control_plane_url: str | None = None,
    api_key: str | None = None,
    family: str | None = None,
    *,
    base: Path | None = None,
) -> Path:
    """Local archival ring directory, scoped by a short hash of (control_plane_url, api_key,
    family) when provided so switching accounts or families never collides on disk."""
    root = (
        base
        if base is not None
        else (Path.home() / ".cache" / "dreamscale" / "rollout-archival")
    )
    if control_plane_url is None and api_key is None and family is None:
        return root
    _warn_legacy_cache_if_present(root)
    raw = f"{(control_plane_url or '').rstrip('/')}\0{api_key or ''}\0{family or ''}"
    scope = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    return root / scope


def _safe(value: str, default: str) -> str:
    return _SAFE.sub("_", str(value or "")).strip("._")[:64] or default


def _sha256(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as fh:
        while chunk := fh.read(1 << 16):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def _scrub(info: tarfile.TarInfo) -> tarfile.TarInfo:
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    return info


@dataclass
class _Window:
    episode: int
    index: int
    start_ns: int
    end_ns: int
    steps: int = 0
    chunks: int = 0
    failures: int = 0


@dataclass
class _Episode:
    index: int
    epoch_ns: int
    cameras: dict[str, Any]
    instruction: str
    end_ns: int | None = None
    windows: dict[int, _Window] = field(default_factory=dict)
    # Action step -> (observation_id, chunk_id) of the latest chunk that placed a row there.
    sources: dict[int, tuple[int, Any]] = field(default_factory=dict)
    state: Any = None
    # Windows below this one are packaged; a record that still lands in one is late.
    next_index: int = 0
    # The cameras told to record (each publishes a stopped marker once the episode ends).
    tapped: list[str] = field(default_factory=list)
    # CLOCK_MONOTONIC ns the organization's consent lets it record until (renewed as consent
    # is confirmed again); nothing at or after it is recorded.
    until_ns: int = 0


class RolloutRecorder:
    """One session's recorder; see the module docstring."""

    def __init__(
        self,
        *,
        session_id: str,
        family: str,
        model: str,
        checkpoint: str | None,
        deployment: Any,
        uploader: Any,
        telemetry: Callable[[], Mapping[str, Any] | None] | None = None,
        consent_period_id: str | None = None,
        segment_s: float = SEGMENT_S,
        consent_valid_s: float = CONSENT_VALID_S,
        clock_ns: Callable[[], int] = time.monotonic_ns,
    ) -> None:
        self.session_id = str(session_id)
        self.family = family
        self.model = model
        self.checkpoint = checkpoint
        self.deployment = deployment
        self.uploader = uploader
        self.telemetry = open_sessions.weak_telemetry(telemetry)
        self.consent_period_id = consent_period_id
        self.ring = uploader.ring
        self.ring_dir = self.ring.ring_dir
        self.run_id = "r" + uuid.uuid4().hex[:16]
        self.work_dir = self.ring_dir / f".work_{self.run_id}"
        self.segment_ns = int(segment_s * 1e9)
        self.consent_valid_s = float(consent_valid_s)
        self.ffmpeg: str | None = None
        self._clock_ns = clock_ns
        self._lock = threading.Lock()
        self._records: deque[tuple[str, Any]] = deque()
        self._episodes: list[_Episode] = []
        self._episode: _Episode | None = None
        self._episode_count = 0
        self._sequence = 0
        self._wake = threading.Event()
        self._thread: threading.Thread | None = None
        self._closing = False
        self.revoked = False
        self.stats = {
            "ticks": 0, "chunks": 0, "dropped_records": 0, "segments": 0,
            "segments_discarded": 0, "camera_errors": 0, "late_records": 0,
            "segments_refused": 0, "segments_failed": 0,
        }

    # -- lifecycle -------------------------------------------------------------------------

    def start(self) -> bool:
        """Start the packaging thread and this session on the ring's uploader; False (and
        nothing running) when this machine cannot record (no ffmpeg, no cache directory, or
        another process owns the ring)."""
        try:
            self.ffmpeg = resolve_ffmpeg_path()
        except MediaCacheError as exc:
            logger.warning("Rollout recording is off: %s", exc)
            return False
        try:
            self.uploader.start()
            # Holding the ring: every other work directory is a run that ended without closing.
            _recover_interrupted_runs(self.uploader, keep=self.work_dir)
            private_dir(self.work_dir)
            self._write_run()
        except (OSError, RingBusyError) as exc:
            logger.warning("Rollout recording is off: %s", exc)
            shutil.rmtree(self.work_dir, ignore_errors=True)
            return False
        self.uploader.begin_session(self.session_id, self.telemetry)
        # A daemon: closing (or the process's exit, `_close_at_exit`) waits for the last window,
        # bounded; nothing here ever holds the process.
        self._thread = threading.Thread(target=self._run, name="dreamscale-rollout-pack",
                                        daemon=True)
        self._thread.start()
        _live.add(self)
        return True

    def _write_run(self) -> None:
        _write_json(self.work_dir / "run.json", {
            "session_id": self.session_id, "family": self.family, "model": self.model,
            "checkpoint": self.checkpoint, "deployment": self.deployment,
            "consent_period_id": self.consent_period_id, "run_id": self.run_id,
            "segment_ns": self.segment_ns, "next_sequence": self._sequence,
        })

    def _write_episode(self, episode: _Episode) -> None:
        _write_json(self.work_dir / f"ep{episode.index:05d}.json", {
            "index": episode.index, "epoch_ns": episode.epoch_ns, "end_ns": episode.end_ns,
            "cameras": list(episode.cameras), "instruction": episode.instruction,
        })

    def begin_episode(self, cameras: Mapping[str, Any], instruction: str) -> bool:
        """A task starts: every tapped camera records from now, in windows from this epoch."""
        until = self._consent_until_ns()
        if until <= self._clock_ns():
            logger.warning("Rollout recording paused: the organization's consent could not be "
                           "confirmed in the last %.0f s.", self.consent_valid_s)
            return False
        with self._lock:
            if self.revoked or self._closing or self._thread is None:
                return False
            if self._episode is not None:
                self._end_locked()
            self._episode_count += 1
            episode = _Episode(self._episode_count, self._clock_ns(), dict(cameras), instruction,
                               until_ns=until)
            self._episode = episode
            self._episodes.append(episode)
            try:
                self._write_episode(episode)
                for role, source in episode.cameras.items():
                    source.tap("record", {
                        "dir": str(self.work_dir), "camera": _safe(role, "camera"),
                        "run_id": self.run_id, "episode": episode.index,
                        "epoch_ns": episode.epoch_ns, "segment_ns": self.segment_ns,
                        "ffmpeg": self.ffmpeg, "close_timeout_s": FFMPEG_CLOSE_TIMEOUT_S,
                        "until_ns": episode.until_ns,
                    })
                    episode.tapped.append(_safe(role, "camera"))
            except Exception:  # noqa: BLE001 - recording never breaks a task
                logger.warning("Rollout recording could not start this task.", exc_info=True)
                self._end_locked(abort=True)
                self._episodes.remove(episode)
                return False
        return True

    def end_episode(self) -> None:
        """A task ends: its cameras are told to stop, without waiting. Each publishes its last
        segment in the background; closing a camera waits for that, bounded."""
        with self._lock:
            self._end_locked()
        self._wake.set()

    def _end_locked(self, *, abort: bool = False) -> _Episode | None:
        episode, self._episode = self._episode, None
        if episode is None:
            return None
        # Never past what consent allowed (the cameras stopped there on their own).
        episode.end_ns = min(self._clock_ns(), episode.until_ns)
        for source in episode.cameras.values():
            try:
                source.tap("record_stop", {"end_ns": episode.end_ns, "abort": abort})
            except Exception:  # noqa: BLE001 - a closed camera has nothing left to stop
                pass
        if not abort:
            try:
                self._write_episode(episode)
            except OSError:
                pass
        return episode

    def close(self) -> None:
        """Session end: stop recording, without waiting. The last window is packaged into the
        ring in the background (the process's exit waits for it, bounded, `_close_at_exit`);
        uploading continues in the background and on later runs."""
        with self._lock:
            self._end_locked()
            self._closing = True
        self._wake.set()
        self.uploader.end_session(self.session_id)

    def join(self, timeout_s: float) -> bool:
        """Wait (bounded) for the packaging thread to finish; True once it has."""
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout_s)
            return not thread.is_alive()
        return True

    def revoke(self) -> None:
        """The org stopped sharing (the uploader dropped the session's unuploaded segments):
        record nothing more and delete every unfinished file."""
        with self._lock:
            if self.revoked:
                return
            self.revoked = True
            self._end_locked(abort=True)
            self._records.clear()
            self._episodes.clear()
        self._wake.set()
        shutil.rmtree(self.work_dir, ignore_errors=True)

    # -- records (control-loop thread; O(1), never raise) ------------------------------------

    def hooks(self, existing: RunHooks | None = None) -> RunHooks:
        """Run hooks that record each dispatch and accepted chunk, composed ahead of
        `existing`."""
        existing = existing or RunHooks()
        ours = {"on_chunk": self._on_chunk, "on_dispatch": self._on_dispatch}

        def compose(first: Callable[[Any], None], second: Callable[[Any], None] | None):
            def emit(event: Any) -> None:
                try:
                    first(event)
                except Exception:  # noqa: BLE001 - recording never disturbs control
                    logger.debug("rollout record failed", exc_info=True)
                if second is not None:
                    second(event)

            return emit

        return RunHooks(**{
            f.name: compose(ours[f.name], getattr(existing, f.name))
            if f.name in ours else getattr(existing, f.name)
            for f in fields(RunHooks)
        })

    def measured(self, state: Any) -> None:
        """The rig's latest feedback read (`rig.on_state`); act() reads it before it sends."""
        episode = self._episode
        if episode is not None:
            episode.state = state

    def record_chunk(self, result: Any) -> None:
        """Keep a returned chunk (every row the model sent)."""
        episode = self._episode
        if episode is None or self.revoked:
            return
        received = self._clock_ns()
        if received >= episode.until_ns:
            return
        self._put("chunk", {
            "episode": episode.index,
            "received_monotonic_ns": received,
            "observation_id": result.observation_id,
            "chunk_id": result.chunk_id,
            "action_indices": None if result.action_indices is None
            else list(result.action_indices),
            "actions": [list(row) for row in result.actions],
        })

    def _on_chunk(self, event: ChunkEvent) -> None:
        episode = self._episode
        if episode is None:
            return
        offsets = event.action_indices or range(len(event.actions))
        source = (event.observation_id, event.chunk_id)
        for offset in offsets:
            step = event.base_action_index + int(offset)
            if step >= event.accepted_action_index:
                episode.sources[step] = source

    def _on_dispatch(self, event: DispatchEvent) -> None:
        episode = self._episode
        if episode is None or self.revoked or event.started_ns >= episode.until_ns:
            return
        source = episode.sources.pop(event.action_index, None)
        for stale in [s for s in episode.sources if s < event.action_index]:
            del episode.sources[stale]
        state = episode.state
        now_wall, now_mono = time.time_ns(), time.monotonic_ns()
        self._put("tick", {
            "episode": episode.index,
            "action_index": event.action_index,
            "observation_id": None if source is None else source[0],
            "chunk_id": None if source is None else source[1],
            "held": event.stalled,
            "requested_action": list(event.requested_action),
            "accepted_action": None if event.stalled else list(event.accepted_action),
            "measured_position": None if state is None else list(state.position),
            "measured_velocity": None if state is None or state.velocity is None
            else list(state.velocity),
            "measured_unix_s": None if state is None else state.capture_unix_s,
            "dispatch_monotonic_ns": event.started_ns,
            "dispatch_done_monotonic_ns": event.completed_ns,
            "dispatch_wall_ns": now_wall - (now_mono - event.started_ns),
            "instruction": episode.instruction,
        })

    def _put(self, kind: str, record: dict[str, Any]) -> None:
        if len(self._records) >= MAX_PENDING_RECORDS:
            self.stats["dropped_records"] += 1
            return
        self._records.append((kind, record))
        self.stats["ticks" if kind == "tick" else "chunks"] += 1

    # -- packaging thread ------------------------------------------------------------------

    def _run(self) -> None:
        try:
            self._pack_until_closed()
        finally:
            _live.discard(self)

    def _pack_until_closed(self) -> None:
        while True:
            self._wake.wait(PACK_INTERVAL_S)
            self._wake.clear()
            try:
                if self.uploader.session_revoked(self.session_id):
                    self.revoke()
                if self.revoked:
                    return
                self._follow_consent()
                # Taken first: every record dispatched by `now` is already queued.
                now = self._clock_ns()
                self._drain_records()
                busy = self._package_ready(now)
                if self._closing and not busy:
                    self._remove_work_dir()
                    return
            except Exception:  # noqa: BLE001 - keep the diagnostics, keep the thread
                logger.warning("rollout packaging failed", exc_info=True)
                if self._closing:
                    return

    def _consent_until_ns(self) -> int:
        """CLOCK_MONOTONIC ns the organization's last confirmed consent lets this session record
        until (0: never confirmed)."""
        confirmed = self.uploader.consent_confirmed_at(self.session_id)
        return 0 if confirmed is None else int((confirmed + self.consent_valid_s) * 1e9)

    def _follow_consent(self) -> None:
        """Renew the episode's recording as consent is confirmed again; end it once consent
        lapsed (the cameras and records already stopped at that instant)."""
        episode = self._episode
        if episode is None:
            return
        until = self._consent_until_ns()
        if until > episode.until_ns and episode.until_ns > self._clock_ns():
            episode.until_ns = until
            for source in episode.cameras.values():
                try:
                    source.tap("record_until", until)
                except Exception:  # noqa: BLE001 - a closed camera records nothing anyway
                    pass
        elif self._clock_ns() >= episode.until_ns:
            # Unconfirmed is not revoked: what was recorded stays and still uploads.
            logger.warning("Rollout recording stopped: the organization's consent could not be "
                           "confirmed in the last %.0f s.", self.consent_valid_s)
            with self._lock:
                if self._episode is episode:
                    self._end_locked()

    def _remove_work_dir(self) -> None:
        _remove_if_packaged(self.work_dir)

    def _stem(self, episode: int, index: int) -> str:
        return f"{self.run_id}_ep{episode:05d}_seg{index:05d}"

    def _drain_records(self) -> None:
        with self._lock:
            episodes = {e.index: e for e in self._episodes}
        batched: dict[Path, list[tuple[str, str, dict[str, Any]]]] = {}
        per_file: dict[Path, tuple[str, _Window]] = {}
        while self._records:
            try:
                kind, record = self._records.popleft()
            except IndexError:
                break
            episode = episodes.get(record["episode"])
            if episode is None:
                continue
            stamp = (record["dispatch_monotonic_ns"] if kind == "tick"
                     else record["received_monotonic_ns"])
            index = max(0, stamp - episode.epoch_ns) // self.segment_ns
            if index < episode.next_index:
                self.stats["late_records"] += 1
                continue
            window = episode.windows.get(index)
            if window is None:
                start = episode.epoch_ns + index * self.segment_ns
                window = episode.windows[index] = _Window(
                    episode.index, index, start, start + self.segment_ns,
                )
            try:
                line = json.dumps(record, separators=(",", ":"), allow_nan=False)
            except ValueError:
                # A non-finite number never reaches the archive.
                self.stats["dropped_records"] += 1
                continue
            name = "steps" if kind == "tick" else "chunks"
            path = self.work_dir / f"{self._stem(episode.index, index)}_{name}.jsonl"
            batched.setdefault(path, []).append((line + "\n", kind, record))
            per_file[path] = (kind, window)
        items = list(batched.items())
        for idx, (path, entries) in enumerate(items):
            try:
                with open(path, "a", encoding="utf-8", opener=private_opener) as fh:
                    fh.write("".join(line for line, _, _ in entries))
            except OSError:
                # Preserve unwritten batches (including this failed one) for retry.
                unwritten = [
                    (k, rec)
                    for _, rem_entries in items[idx:]
                    for _, k, rec in rem_entries
                ]
                self._records.extendleft(reversed(unwritten))
                raise
            kind, window = per_file[path]
            if kind == "tick":
                window.steps += len(entries)
            else:
                window.chunks += len(entries)

    def _package_ready(self, now: int) -> bool:
        """Package, in order, every window that has closed and whose cameras are done; True
        while anything is left to wait for."""
        busy = False
        with self._lock:
            episodes = list(self._episodes)
        for episode in episodes:
            while True:
                index = episode.next_index
                start = episode.epoch_ns + index * self.segment_ns
                end = episode.end_ns
                if end is not None and start >= end:
                    with self._lock:
                        if episode in self._episodes:
                            self._episodes.remove(episode)
                    self._discard_after_end(episode)
                    break
                if end is not None and end <= start + self.segment_ns:
                    # Ended inside this window: every tick of the task is already queued.
                    closed_at = due = end
                else:
                    closed_at = start + self.segment_ns
                    due = closed_at + PACKAGE_GRACE_NS
                if now < due:
                    busy = True
                    break
                window = episode.windows.pop(index, None) or _Window(
                    episode.index, index, start, start + self.segment_ns,
                )
                if not self._package(episode, window, now - closed_at):
                    episode.windows[index] = window
                    busy = True
                    break
                episode.next_index += 1
        return busy

    def _discard_after_end(self, episode: _Episode) -> None:
        """The episode is packaged. A frame a camera took after the end, in a window past it,
        is dropped once that camera stopped."""
        for camera in episode.tapped:
            marker = self.work_dir / stopped_marker(self.run_id, episode.index, camera)
            if not marker.exists():
                continue
            for stray in self.work_dir.glob(f"{self.run_id}_ep{episode.index:05d}_seg*"):
                m = _SEGMENT_FILE.match(stray.name)
                if (m and int(m.group(3)) >= episode.next_index
                        and stray.name[m.end():].split(".")[0] == camera):
                    stray.unlink(missing_ok=True)
            marker.unlink(missing_ok=True)

    def _finished(self, episode: _Episode, stem: str,
                  cameras: list[str]) -> tuple[dict[str, Any], set[str]]:
        """Each camera's published window, and the cameras that stopped for good (a window
        with neither from a stopped camera had no frames from it)."""
        done = {}
        for camera in cameras:
            marker = self.work_dir / f"{stem}_{camera}.done"
            if marker.exists():
                done[camera] = json.loads(marker.read_text(encoding="utf-8"))
        stopped = {c for c in cameras
                   if (self.work_dir / stopped_marker(self.run_id, episode.index, c)).exists()}
        return done, stopped

    def _package(self, episode: _Episode, window: _Window, waited_ns: int) -> bool:
        """Write the window's TAR into the ring once every camera finished it (or had twice
        its encoder's close timeout to); False while still waiting."""
        stem = self._stem(episode.index, window.index)
        cameras = [_safe(role, "camera") for role in episode.cameras]
        done, stopped = self._finished(episode, stem, cameras)
        waiting = [c for c in cameras if c not in done and c not in stopped]
        if waiting and waited_ns < FFMPEG_CLOSE_TIMEOUT_S * 2e9:
            return False
        steps = self.work_dir / f"{stem}_steps.jsonl"
        chunks = self.work_dir / f"{stem}_chunks.jsonl"
        videos = []
        camera_errors = {}
        for camera in cameras:
            marker = done.get(camera)
            mp4 = self.work_dir / f"{stem}_{camera}.mp4"
            sidecar = self.work_dir / f"{stem}_{camera}.frames.jsonl"
            if marker is None:
                if camera not in stopped:
                    camera_errors[camera] = "camera never finished this window"
            elif marker.get("error"):
                log = self.work_dir / f"{stem}_{camera}.ffmpeg.log"
                detail = log.read_text(errors="replace")[-2000:] if log.exists() else ""
                camera_errors[camera] = marker["error"]
                logger.warning("Rollout camera %s failed in %s: %s %s", camera, stem,
                               marker["error"], detail)
            elif marker.get("frames") and mp4.exists() and sidecar.exists():
                videos.append((camera, marker, mp4, sidecar))
        if not videos and not steps.exists():
            self.stats["segments_discarded"] += 1
        else:
            try:
                finalized = self._write_tar(
                    episode, window, stem, videos, steps, chunks, camera_errors
                )
            except OSError:
                # The window's files stay: retried while the session runs, and left in the work
                # directory at close so the process still exits.
                window.failures += 1
                if window.failures == 1 or self._closing:
                    logger.warning("Rollout segment %s could not be packaged.", stem,
                                   exc_info=True)
                if not self._closing:
                    return False
                self.stats["segments_failed"] += 1
                return True
            if finalized:
                self.stats["segments"] += 1
        self.stats["camera_errors"] += len(camera_errors)
        for path in self.work_dir.glob(f"{stem}_*"):
            path.unlink(missing_ok=True)
        return True

    @staticmethod
    def _window_end(episode: _Episode, window: _Window, videos: list) -> int:
        """The window's end, or the episode's when it ended inside it. A camera may record a
        frame or two after the episode's end, until the stop reaches its capture process: the
        window then ends after the last frame recorded."""
        if episode.end_ns is None or episode.end_ns >= window.end_ns:
            return window.end_ns
        last = [marker.get("last_monotonic_ns") for _camera, marker, _mp4, _sidecar in videos]
        last = [stamp for stamp in last if isinstance(stamp, int)]
        return max([episode.end_ns, *(stamp + 1 for stamp in last)])

    def _write_tar(self, episode, window, stem, videos, steps, chunks, camera_errors) -> bool:
        if not steps.exists():
            steps.touch(mode=0o600)
        steps_sha, steps_bytes = _sha256(steps)
        camera_meta = []
        for camera, marker, mp4, sidecar in videos:
            mp4_sha, mp4_bytes = _sha256(mp4)
            sidecar_sha, sidecar_bytes = _sha256(sidecar)
            camera_meta.append({
                "key": camera, "width": marker["width"], "height": marker["height"],
                "fps": marker["fps"], "frames": marker["frames"], "dropped": marker["dropped"],
                "first_sequence": marker["first_sequence"],
                "last_sequence": marker["last_sequence"],
                "path": f"videos/{camera}.mp4", "sha256": mp4_sha, "bytes": mp4_bytes,
                "frames_path": f"videos/{camera}.frames.jsonl", "frames_sha256": sidecar_sha,
                "frames_bytes": sidecar_bytes,
            })
        meta: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "family": self.family,
            "session_id": self.session_id,
            "model": self.model,
            "checkpoint": self.checkpoint,
            "deployment": self.deployment,
            "run_id": self.run_id,
            "episode_index": episode.index,
            "segment_index": window.index,
            "clock": "CLOCK_MONOTONIC",
            "window_start_monotonic_ns": window.start_ns,
            "window_end_monotonic_ns": self._window_end(episode, window, videos),
            "instruction": episode.instruction,
            "steps": window.steps,
            "steps_path": "steps.jsonl",
            "steps_sha256": steps_sha,
            "steps_bytes": steps_bytes,
            "cameras": camera_meta,
            "camera_errors": camera_errors,
        }
        if self.consent_period_id:
            meta["consent_period_id"] = self.consent_period_id
        if chunks.exists():
            meta["chunks"] = window.chunks
            meta["chunks_path"] = "chunks.jsonl"
            meta["chunks_sha256"], meta["chunks_bytes"] = _sha256(chunks)
        body = json.dumps(meta, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()
        tmp = self.ring_dir / f"{stem}.tar.tmp"
        try:
            with open(tmp, "wb", opener=private_opener) as out, \
                    tarfile.open(fileobj=out, mode="w") as tar:
                info = _scrub(tarfile.TarInfo("meta.json"))
                info.size = len(body)
                tar.addfile(info, io.BytesIO(body))
                tar.add(steps, arcname="steps.jsonl", filter=_scrub)
                if chunks.exists():
                    tar.add(chunks, arcname="chunks.jsonl", filter=_scrub)
                for camera, _marker, mp4, sidecar in videos:
                    tar.add(mp4, arcname=f"videos/{camera}.mp4", filter=_scrub)
                    tar.add(sidecar, arcname=f"videos/{camera}.frames.jsonl", filter=_scrub)
            with tmp.open("rb") as fh:
                os.fsync(fh.fileno())
            with self._lock:
                if self.revoked or self.uploader.session_revoked(self.session_id):
                    return False
                self.ring.finalize_segment(
                    tmp, segment_name(self.session_id, self.run_id, self._sequence, ".tar"),
                )
                self._sequence += 1
            try:
                self._write_run()
            except OSError:
                pass
            return True
        except RingFullError as exc:
            # Never evict what is waiting to upload: drop this segment and stop active
            # camera recording instead of encoding forever into dropped archives.
            self.stats["segments_refused"] += 1
            logger.warning("Rollout segment %s dropped: %s; stopping recording.", stem, exc)
            with self._lock:
                self._end_locked(abort=True)
            return False
        finally:
            tmp.unlink(missing_ok=True)


_uploader: ArchivalUploader | None = None
_uploaders: dict[tuple[str, str, str], ArchivalUploader] = {}
_uploader_lock = threading.Lock()


def ring_uploader(control_plane_url: str, api_key: str, family: str) -> ArchivalUploader:
    """This process's uploaders for the active account, one per family (each in its own
    account+family-scoped ring dir): each session begins and ends on its family's uploader, and
    what a session leaves keeps uploading behind the next."""
    global _uploader
    key = (control_plane_url, api_key, family)
    with _uploader_lock:
        if _uploader is None:
            _uploaders.clear()
        elif (_uploader.control_plane_url, _uploader.api_key) != (control_plane_url, api_key):
            raise RingBusyError("this process's archival ring uploads for another account")
        uploader = _uploaders.get(key)
        if uploader is None:
            uploader = ArchivalUploader(
                ring_dir=rollout_cache_dir(control_plane_url, api_key, family),
                control_plane_url=control_plane_url,
                api_key=api_key,
                family=family,
                telemetry=None,
            )
            # It paces by, and never drains beside, every session open in this process.
            open_sessions.attach(uploader)
            _uploaders[key] = uploader
            if _uploader is None:
                _uploader = uploader
        return uploader


def start_rollout_recorder(policy: Any, connection: Any) -> RolloutRecorder | None:
    """A running recorder for a session whose response granted Bagel rollout recording, else
    None. Nothing is imported, created or started for any other session; a failure to start
    leaves the session running without recording."""
    session = connection.session
    grant = getattr(session, "rollout_archival", None)
    # The control plane grants only a family that captures rollouts.
    family = grant.get("family") if isinstance(grant, Mapping) else None
    if not family:
        return None
    url = getattr(connection, "control_plane_url", None)
    api_key = getattr(connection, "api_key", None)
    if not url or not api_key:
        return None
    try:
        deployment = getattr(session, "deployment", None)
        recorder = RolloutRecorder(
            session_id=policy.session_id,
            family=family,
            model=policy.model,
            checkpoint=getattr(session, "checkpoint", None),
            deployment=deployment.get("id") if isinstance(deployment, Mapping) else None,
            uploader=ring_uploader(url, api_key, family),
            # Only the live link measures what the robot's uplink can spare; anything else pauses.
            telemetry=open_sessions.weak_telemetry(policy.uplink_telemetry),
            consent_period_id=grant.get("consent_period_id") or None,
        )
        if not recorder.start():
            return None
        weakref.finalize(policy, _close_recorder_later, weakref.ref(recorder)).atexit = False
        return recorder
    except Exception:  # noqa: BLE001 - recording never breaks a session
        logger.warning("Rollout recording could not start.", exc_info=True)
        return None


def _write_json(path: Path, value: dict[str, Any]) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", opener=private_opener) as fh:
        fh.write(json.dumps(value, separators=(",", ":"), sort_keys=True))
    os.replace(tmp, path)


def _lines(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("rb") as fh:
        return sum(1 for _ in fh)


def _close_recorder_later(recorder_ref: weakref.ref[RolloutRecorder]) -> None:
    recorder = recorder_ref()
    if recorder is None:
        return
    threading.Thread(
        target=recorder.close,
        name="rollout-recorder-close",
        daemon=True,
    ).start()


# Recorders that may still be packaging: the process's exit waits for each, bounded, so a session
# that was never closed still keeps its last window.
_live: weakref.WeakSet[RolloutRecorder] = weakref.WeakSet()


@atexit.register
def _close_at_exit() -> None:
    recorders = list(_live)
    for recorder in recorders:
        try:
            recorder.close()
        except Exception:  # noqa: BLE001 - the process is exiting either way
            logger.warning("Rollout recording could not finish.", exc_info=True)
    deadline = time.monotonic() + CLOSE_TIMEOUT_S
    for recorder in recorders:
        if not recorder.join(max(0.0, deadline - time.monotonic())):
            logger.warning("Rollout recording of session %s did not finish packaging; its "
                           "files stay for the next run.", recorder.session_id)


def _remove_if_packaged(work: Path) -> bool:
    """Every window is packaged: the work directory goes (True), unless a window that failed to
    package is still in it (the next run retries it)."""
    metadata = re.compile(r"(run|ep\d+)\.json|.*\.stopped")
    try:
        leftovers = [p for p in work.iterdir() if not metadata.fullmatch(p.name)]
    except OSError:
        return False
    if leftovers:
        return False
    shutil.rmtree(work, ignore_errors=True)
    return True


_SEGMENT_FILE = re.compile(r"(r[0-9a-f]{16})_ep(\d{5})_seg(\d{5})_")


def _recover_interrupted_runs(uploader: Any, *, keep: Path) -> None:
    """Package the windows of every run that ended without closing (killed, or lost power) into
    the ring, each with what it recorded, and log what happened. A run's work
    directory goes only once every finished window is in the ring; one that could not be
    packaged, or read, stays with its files for the next run. Only the ring's owner calls this,
    so no other process is writing there."""
    live = {recorder.work_dir for recorder in list(_live)} | {keep}
    runs = packaged = dropped = 0
    for work in sorted(uploader.ring.ring_dir.glob(".work_*")):
        if work in live or not work.is_dir():
            continue
        runs += 1
        try:
            done, deleted = _recover_run(work, uploader)
            packaged, dropped = packaged + done, dropped + deleted
        except Exception:  # noqa: BLE001 - keep the run's files and the diagnostics
            logger.warning("Interrupted rollout run %s could not be recovered; its files stay "
                           "for the next run.", work.name, exc_info=True)
            continue
        if work.exists() and not _remove_if_packaged(work):
            logger.warning("Interrupted rollout run %s has windows that could not be packaged; "
                           "its files stay for the next run.", work.name)
    if runs:
        logger.info("Rollout recording: %d interrupted run(s); %d window(s) packaged, %d with "
                    "neither video nor steps discarded.", runs, packaged, dropped)


def _recover_run(work: Path, uploader: Any) -> tuple[int, int]:
    run = json.loads((work / "run.json").read_text(encoding="utf-8"))
    if uploader.session_revoked(str(run["session_id"])):
        shutil.rmtree(work, ignore_errors=True)
        return 0, 0
    recorder = RolloutRecorder(
        session_id=run["session_id"], family=run["family"], model=run["model"],
        checkpoint=run["checkpoint"], deployment=run["deployment"], uploader=uploader,
        consent_period_id=run.get("consent_period_id"), segment_s=run["segment_ns"] / 1e9,
    )
    recorder.run_id, recorder.work_dir = run["run_id"], work
    recorder._sequence = int(run["next_sequence"])
    # Closing: a window that cannot be packaged now is given up, not retried.
    recorder._closing = True
    packaged = dropped = 0
    for path in sorted(work.glob("ep*.json")):
        ep = json.loads(path.read_text(encoding="utf-8"))
        episode = _Episode(int(ep["index"]), int(ep["epoch_ns"]),
                           {role: None for role in ep["cameras"]}, ep["instruction"],
                           ep.get("end_ns"))
        indices = sorted({
            int(m.group(3)) for p in work.iterdir()
            if (m := _SEGMENT_FILE.match(p.name))
            and m.group(1) == recorder.run_id and int(m.group(2)) == episode.index
        })
        for index in indices:
            stem = recorder._stem(episode.index, index)
            start = episode.epoch_ns + index * recorder.segment_ns
            if episode.end_ns is not None and start >= episode.end_ns:
                # Frames a camera took after the task ended.
                for stray in work.glob(f"{stem}_*"):
                    stray.unlink(missing_ok=True)
                continue
            # Every window is packaged with what it has: a camera that never finished it is
            # named in its camera errors; one with neither video nor steps is discarded.
            window = _Window(episode.index, index, start, start + recorder.segment_ns,
                             steps=_lines(work / f"{stem}_steps.jsonl"),
                             chunks=_lines(work / f"{stem}_chunks.jsonl"))
            segments, discarded = recorder.stats["segments"], recorder.stats["segments_discarded"]
            recorder._package(episode, window, int(FFMPEG_CLOSE_TIMEOUT_S * 2e9))
            packaged += recorder.stats["segments"] - segments
            dropped += recorder.stats["segments_discarded"] - discarded
    return packaged, dropped
