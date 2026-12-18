"""A session's taps on the robot's camera capture processes for one task.

`start_capture(rig, policy, instruction)` is called by the attended runner when a task starts. It
returns None (and starts nothing) unless the session asked for something:

- a Bagel rollout recording (`rollout_archival` on the session): every tapped camera records at
  native rate, and the returned hooks and `measured` feed the recorder's tick records;
- live video (`live_link.video` on the session, and the session is on the live link right now):
  each camera is H.264-coded at the live link's per-camera target and sent on Lane 1.
"""

from __future__ import annotations

import importlib.util
import logging
import threading
from collections.abc import Callable, Mapping
from typing import Any

from dreamscale.hardware.camera_sources import ProcessCameraSource
from dreamscale.policy.types import RunHooks

logger = logging.getLogger(__name__)

LIVE_LINK_PROFILE = "livelink-4.1"
# How often encoded live frames are collected from the capture processes: well inside Lane 1's
# 120 ms latency budget at 30 fps.
LIVE_POLL_S = 0.005
# The encoder takes the live link's target at each one-second GOP boundary (camera_tap).
TARGET_REFRESH_S = 1.0


def live_link_client(transport: Any) -> Any | None:
    """The live link client the session's transport is on right now, else None (a v2 QUIC or
    WebSocket path, or the link fell back)."""
    client = getattr(transport, "_quic", None)
    if client is None:
        return None
    profile = getattr(client, "transport_profile", None)
    if callable(profile):
        profile = profile()
    if not isinstance(profile, Mapping) or profile.get("name") != LIVE_LINK_PROFILE:
        return None
    return client


class LiveVideoSender:
    """Lane 1 for one task: encoded frames from each capture process to `send_live_frame`.

    It follows the session's path for the whole task: the cameras encode only while the session
    is on the live link, starting when it gets there (a late upgrade) and stopping when it falls
    back."""

    def __init__(self, client_fn: Callable[[], Any | None], sources: Mapping[str, Any]) -> None:
        self._client_fn = client_fn
        self.sources = dict(sources)
        self.camera_ids = {role: index for index, role in enumerate(self.sources)}
        self.stats = {"sent": 0, "thinned": 0, "dropped_off_link": 0, "errors": 0,
                      "link_changes": 0, "stale": 0}
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        # The live link the cameras encode for right now, else None.
        self._encoding_for: Any | None = None
        # A link whose video could not start: not retried while the session stays on it.
        self._failed_for: Any | None = None
        # Each start of the cameras' encoders: a frame coded for an earlier one (still in
        # flight when they stopped) is never sent.
        self._generation = 0

    def _target(self, client: Any) -> int:
        return max(1, int(client.video_target_bps(len(self.sources))))

    def _clear(self) -> None:
        # Frames coded for an earlier task are never sent in this one.
        for source in self.sources.values():
            self._clear_one(source)

    def start(self) -> bool:
        """Follow the session's path for this task; False (nothing running) when the session is
        on the live link now and its video cannot start."""
        client = self._client_fn()
        if client is not None and not self._start_cameras(client):
            return False
        self._thread = threading.Thread(target=self._run, name="dreamscale-live-video",
                                        daemon=True)
        self._thread.start()
        return True

    def _start_cameras(self, client: Any) -> bool:
        self._generation += 1
        try:
            target = self._target(client)
            self._clear()
            for role, source in self.sources.items():
                source.tap("video", {"camera_id": self.camera_ids[role], "target_bps": target,
                                     "generation": self._generation})
        except Exception:  # noqa: BLE001 - live video never breaks a task
            logger.warning("Live video could not start.", exc_info=True)
            self._stop_cameras()
            self._failed_for = client
            return False
        self._encoding_for = client
        return True

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        self._stop_cameras()

    def _stop_cameras(self) -> None:
        self._encoding_for = None
        for source in self.sources.values():
            try:
                source.tap("video_stop")
                self._clear_one(source)
            except Exception:  # noqa: BLE001 - a closed camera already stopped
                pass

    @staticmethod
    def _clear_one(source: Any) -> None:
        while source.live_frames():
            pass

    def _follow_path(self, client: Any | None) -> None:
        """The session moved: off the live link the cameras stop encoding, and on it (again,
        or a new link) they start for it."""
        if client is self._encoding_for or (self._encoding_for is None
                                            and client is self._failed_for):
            return
        self.stats["link_changes"] += 1
        if self._encoding_for is not None:
            for source in self.sources.values():
                self.stats["dropped_off_link"] += len(source.live_frames())
            self._stop_cameras()
        if client is not None:
            self._start_cameras(client)

    def _run(self) -> None:
        if (
            any(isinstance(s, ProcessCameraSource) for s in self.sources.values())
            and importlib.util.find_spec("av") is None
        ):
            logger.warning("Live video disabled: PyAV (av) is not installed.")
            self._stop_cameras()
            return
        refreshed = 0.0
        while not self._stop.wait(LIVE_POLL_S):
            self._follow_path(self._client_fn())
            client = self._encoding_for
            if client is None:
                # Off the link: a frame the cameras coded as they stopped is let go, not kept.
                for source in self.sources.values():
                    self.stats["dropped_off_link"] += len(source.live_frames())
                continue
            for source in self.sources.values():
                for camera_id, data, keyframe, generation in source.live_frames():
                    if generation != self._generation:
                        self.stats["stale"] += 1
                        continue
                    try:
                        sent = client.send_live_frame(camera_id, data, keyframe)
                    except Exception:  # noqa: BLE001 - live video never disturbs control
                        self.stats["errors"] += 1
                        continue
                    self.stats["sent" if sent is not None else "thinned"] += 1
            refreshed += LIVE_POLL_S
            if refreshed >= TARGET_REFRESH_S:
                refreshed = 0.0
                try:
                    target = self._target(client)
                except Exception:  # noqa: BLE001
                    continue
                for source in self.sources.values():
                    source.tap("video_target", target)


class TaskCapture:
    """What one task taps: the recorder's episode and/or Lane 1."""

    def __init__(self, recorder: Any, live: LiveVideoSender | None) -> None:
        self.recorder = recorder
        self.live = live

    def hooks(self, existing: RunHooks | None) -> RunHooks | None:
        return self.recorder.hooks(existing) if self.recorder is not None else existing

    def measured(self, state: Any) -> None:
        if self.recorder is not None:
            self.recorder.measured(state)

    def stop(self) -> None:
        """The task ended: live video stops and the recording's cameras are told to stop; their
        last segment is published in the background."""
        if self.live is not None:
            self.live.stop()
        if self.recorder is not None:
            self.recorder.end_episode()


def capture_negotiated(policy: Any) -> bool:
    """The session records rollouts or may stream live video: its robot's cameras need taps."""
    return policy is not None and (
        getattr(policy, "rollout_recorder", None) is not None
        or bool(getattr(policy, "live_video_offered", False))
    )


def start_capture(rig: Any, policy: Any, instruction: str) -> TaskCapture | None:
    """Never raises: a capture that cannot start leaves the task running without it."""
    recorder = live = None
    try:
        sources_fn = getattr(rig, "capture_sources", None)
        sources = sources_fn() if callable(sources_fn) else {}
        if not sources:
            return None
        recorder = getattr(policy, "rollout_recorder", None)
        if recorder is not None and not recorder.begin_episode(sources, instruction):
            recorder = None
        if getattr(policy, "live_video_offered", False):
            live = LiveVideoSender(lambda: getattr(policy, "live_link_client", None), sources)
            if not live.start():
                live = None
    except Exception:  # noqa: BLE001 - capture never breaks a task
        logger.warning("Camera capture could not start; the task runs without it.",
                       exc_info=True)
        TaskCapture(recorder, live).stop()
        return None
    if recorder is None and live is None:
        return None
    return TaskCapture(recorder, live)
