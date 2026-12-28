"""Thin, composable GPU-free P2P live monitoring & remote tele-op primitives.

Designed to plug directly into ``policy.run(..., teleop=live.teleop, monitor=live)``,
``dreamscale.record(..., teleop=live.teleop, monitor=live)``, or any custom control loop
without introducing a heavy robot framework:

- **Unwatched = 0 bps / 0 CPU:** ``AdaptiveVideoController`` starts in ``"unwatched"``;
  ``publish()`` returns immediately in O(1) until an operator connects.
- **Zero ``fork()`` / zero ``preexec_fn``:** Uses ``AdaptiveH264Feed`` (in-process PyAV
  ``libx264 ultrafast zerolatency``) on a single latest-wins background thread so the
  robot's control loop never blocks.
- **Strict priority coordination:** Forwards ``yield_archival`` to
  ``open_sessions.set_yield_to_monitoring``, ``set_teleop_active`` + ``set_l0_paused`` on
  clutch-in, and ``external_tx_cap_bps`` / ``webrtc_max_bitrate_bps`` to the active P2P link.
- **Safety by construction:** Remote tele-op is explicitly opt-in (``teleop_enabled=False``
  by default), single-controller locked via Control Plane grant tokens, and protected by a
  strict staleness deadman switch (default ``0.25 s``) before feeding ``ClutchArbiter``.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import ssl
import struct
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from dreamscale_transport.adaptive_video import (
    AdaptiveH264Feed,
    AdaptiveVideoController,
    AdaptiveVideoState,
    EncodedLivePacket,
)

from dreamscale import errors
from dreamscale.config import load_config
from dreamscale.policy import open_sessions

logger = logging.getLogger(__name__)

BINARY_MEDIA_MAGIC = 0x01
DEFAULT_TELEOP_STALE_S = 0.25
TELEMETRY_INTERVAL_S = 0.20
Outcome = Literal["success", "failure", "aborted", "discarded"]
_VALID_OUTCOMES = frozenset({"success", "failure", "aborted", "discarded"})


def pack_live_media_frame(pkt: EncodedLivePacket) -> bytes:
    """Serialize one ``EncodedLivePacket`` for WS fallback (``0x01 + u32be + json + h264``)."""
    header = json.dumps(
        {
            "camera": pkt.camera_name,
            "camera_id": pkt.camera_id,
            "width": pkt.width,
            "height": pkt.height,
            "keyframe": pkt.keyframe,
            "rung": pkt.rung_name,
            "mode": pkt.mode,
            "ts_ns": pkt.capture_mono_ns,
        },
        separators=(",", ":"),
    ).encode("utf-8")
    return bytes([BINARY_MEDIA_MAGIC]) + struct.pack(">I", len(header)) + header + pkt.data


def unpack_live_media_frame(payload: bytes) -> tuple[dict[str, Any], bytes]:
    """Decode a WS fallback binary media frame produced by ``pack_live_media_frame``."""
    if len(payload) < 5 or payload[0] != BINARY_MEDIA_MAGIC:
        raise ValueError("invalid live media frame header")
    (hdr_len,) = struct.unpack(">I", payload[1:5])
    if hdr_len <= 0 or 5 + hdr_len > len(payload):
        raise ValueError("invalid live media frame header length")
    hdr = json.loads(payload[5 : 5 + hdr_len].decode("utf-8"))
    if not isinstance(hdr, dict):
        raise ValueError("live media frame header must be a JSON object")
    return hdr, payload[5 + hdr_len :]


def _http_json(
    method: str,
    url: str,
    *,
    api_key: str,
    body: Mapping[str, Any] | None = None,
    ssl_context: ssl.SSLContext | None = None,
    timeout_s: float = 15.0,
) -> dict[str, Any]:
    raw_body = (
        json.dumps(dict(body), separators=(",", ":")).encode("utf-8")
        if body is not None
        else None
    )
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }
    if raw_body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=raw_body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout_s, context=ssl_context) as resp:
            text = resp.read().decode("utf-8")
            return json.loads(text) if text else {}
    except urllib.error.HTTPError as exc:
        detail = ""
        with contextlib.suppress(Exception):
            detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise errors.DreamscaleError(
            errors.ErrorInfo(
                code=f"p2p_http_{exc.code}",
                problem=f"live monitoring request failed (HTTP {exc.code})",
                cause=detail or str(exc),
                fix="Verify your API key and that P2P live monitoring is enabled for your org.",
            )
        ) from exc


def _ws_url(base_url: str, ws_path: str) -> str:
    clean = base_url.rstrip("/")
    if clean.startswith("https://"):
        ws_base = "wss://" + clean[len("https://") :]
    elif clean.startswith("http://"):
        ws_base = "ws://" + clean[len("http://") :]
    else:
        ws_base = clean
    return f"{ws_base}{ws_path}"


@dataclass(frozen=True)
class RemoteTeleopCommand:
    """Latest validated tele-op command received from the authorized remote operator."""

    seq: int
    engaged: bool
    mode: str
    target: tuple[float, ...] | None
    delta: tuple[float, ...] | None
    pose: Mapping[str, Any] | None
    received_at: float


class LiveMonitor:
    """Robot-side adaptive P2P live monitor & opt-in remote tele-op receiver.

    Thin, non-blocking, and zero-overhead when unwatched:
      - Call ``live.publish(images=..., state=..., in_teleop=...)`` on each control tick (or
        pass ``monitor=live`` to ``policy.run(...)`` / ``dreamscale.record(...)``).
      - Pass ``teleop=live.teleop`` (when ``teleop_enabled=True``) to let an authenticated
        remote operator clutch in safely through ``ClutchArbiter``.
    """

    def __init__(
        self,
        *,
        name: str,
        cameras: Sequence[str],
        robot_type: str | None = None,
        action_dim: int | None = None,
        policy: Any | None = None,
        teleop_enabled: bool = False,
        teleop_stale_s: float = DEFAULT_TELEOP_STALE_S,
        pose_mapper: Callable[[Mapping[str, Any], Any], Sequence[float] | None] | None = None,
        control_plane_url: str | None = None,
        api_key: str | None = None,
        ssl_context: ssl.SSLContext | None = None,
        clock: Callable[[], float] = time.monotonic,
        auto_connect: bool = True,
    ) -> None:
        clean_name = str(name).strip()
        if not clean_name:
            raise ValueError("name must be a non-empty string")
        cam_tuple = tuple(str(c).strip() for c in cameras if str(c).strip())
        if not cam_tuple:
            raise ValueError("cameras must contain at least one camera name")
        self.name = clean_name
        self.cameras = cam_tuple
        self.robot_type = robot_type
        self.action_dim = action_dim
        self.policy = policy
        self.teleop_enabled = bool(teleop_enabled)
        self.teleop_stale_s = max(0.05, float(teleop_stale_s))
        self._pose_mapper = pose_mapper
        self._ssl_context = ssl_context
        self._clock = clock

        self.controller = AdaptiveVideoController(clock=clock)
        self.feed = AdaptiveH264Feed(self.controller, camera_names=cam_tuple, clock=clock)

        self.channel_id: str | None = None
        self.ice_servers: list[dict[str, Any]] = []
        self._robot_token: str | None = None
        self._ws_url: str | None = None
        self._base_url: str | None = None
        self._api_key: str | None = None

        self._lock = threading.Lock()
        self._viewer_count = 0
        self._ws_fallback_active = False
        self._controller_viewer_id: str | None = None
        self._controller_grant_token: str | None = None
        self._latest_cmd: RemoteTeleopCommand | None = None
        self._pending_outcome: Outcome | None = None
        self._latest_state: tuple[float, ...] | None = None
        self._latest_mode_label: str = "idle"
        self._last_tele_sent_t = 0.0
        self._last_yield_archival = False

        # Latest-wins single-slot frame handoff so publish() never blocks the control loop.
        self._pending_images: dict[str, np.ndarray] | None = None
        self._pending_mono_ns: int = 0
        self._frame_event = threading.Event()
        self._stop = threading.Event()
        self._encode_thread: threading.Thread | None = None
        self._net_thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._ws_send_queue: asyncio.Queue[tuple[str, Any]] | None = None

        # Optional attached P2P media sinks (native QUIC P2P / WebRTC / test spies).
        self._packet_sinks: list[Callable[[EncodedLivePacket], None]] = []
        self._p2p_clients: list[Any] = []
        self._webrtc_senders: list[Any] = []
        self._telemetry_stats: dict[str, Any] = {
            "frames_encoded": 0,
            "frames_sent_ws": 0,
            "teleop_cmds_received": 0,
            "teleop_cmds_rejected": 0,
        }

        if auto_connect:
            cfg = load_config()
            base = (control_plane_url or cfg.control_plane_url).rstrip("/")
            key = api_key if api_key is not None else (cfg.api_key or "")
            if not key:
                raise errors.DreamscaleError(
                    errors.ErrorInfo(
                        code="missing_api_key",
                        problem="live monitoring requires a Dreamscale API key",
                        cause=(
                            "no api_key was provided or found in DREAMSCALE_API_KEY / config.toml"
                        ),
                        fix="run `dreamscale login` or set DREAMSCALE_API_KEY",
                    )
                )
            self._base_url = base
            self._api_key = key
            self.start()

    def __enter__(self) -> LiveMonitor:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    @property
    def viewer_count(self) -> int:
        with self._lock:
            return self._viewer_count

    @property
    def video_state(self) -> AdaptiveVideoState:
        return self.controller.state()

    @property
    def stats(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._telemetry_stats)

    def add_packet_sink(self, sink: Callable[[EncodedLivePacket], None]) -> None:
        """Attach a custom packet consumer (native QUIC P2P, WebRTC, or test harness)."""
        with self._lock:
            self._packet_sinks.append(sink)

    def attach_p2p_client(self, client: Any) -> None:
        """Attach a secondary LiveLink P2P client so TX cap & secondary yielding stay in sync."""
        set_sec = getattr(client, "set_secondary", None)
        if callable(set_sec):
            with contextlib.suppress(Exception):
                set_sec(True)
        with self._lock:
            self._p2p_clients.append(client)

    def _register_channel(self) -> None:
        """Register (or re-register after WS disconnect) this robot channel on the Control Plane."""
        if not (self._base_url and self._api_key):
            return
        session_id = getattr(self.policy, "session_id", None)
        with self._lock:
            has_quic_p2p = bool(self._p2p_clients)
            has_webrtc = bool(self._webrtc_senders)
        reg = _http_json(
            "POST",
            f"{self._base_url}/v1/p2p/robots",
            api_key=self._api_key,
            body={
                "name": self.name,
                "robot_type": self.robot_type,
                "cameras": list(self.cameras),
                "action_dim": self.action_dim,
                "teleop_enabled": self.teleop_enabled,
                "session_id": str(session_id) if session_id else None,
                "supports_quic_p2p": has_quic_p2p,
                "supports_webrtc": has_webrtc,
            },
            ssl_context=self._ssl_context,
        )
        self.channel_id = str(reg["channel_id"])
        self._robot_token = str(reg["robot_token"])
        self._ws_url = _ws_url(self._base_url, str(reg["ws_path"]))
        self.ice_servers = list(reg.get("ice_servers") or [])

    def start(self) -> None:
        """Register live robot channel and start background signaling + encode threads."""
        if self._encode_thread is not None:
            return
        if self._base_url and self._api_key:
            self._register_channel()

        self._stop.clear()
        self._encode_thread = threading.Thread(
            target=self._encode_loop,
            name=f"dreamscale-live-encode-{self.name}",
            daemon=True,
        )
        self._encode_thread.start()
        if self._ws_url and self._robot_token:
            self._net_thread = threading.Thread(
                target=self._net_loop_entry,
                name=f"dreamscale-live-signal-{self.name}",
                daemon=True,
            )
            self._net_thread.start()

    def _infer_telemetry(self) -> Mapping[str, Any] | None:
        ll = getattr(self.policy, "live_link_client", None)
        tele_fn = getattr(ll, "telemetry", None)
        if callable(tele_fn):
            with contextlib.suppress(Exception):
                val = tele_fn()
                if isinstance(val, Mapping):
                    return val
        return None

    def _p2p_telemetry(self) -> Mapping[str, Any] | None:
        with self._lock:
            clients = list(self._p2p_clients)
        for client in clients:
            tele_fn = getattr(client, "telemetry", None)
            if callable(tele_fn):
                with contextlib.suppress(Exception):
                    val = tele_fn()
                    if isinstance(val, Mapping):
                        return val
        return None

    def _apply_video_state(self, state: AdaptiveVideoState) -> None:
        if state.yield_archival != self._last_yield_archival:
            self._last_yield_archival = state.yield_archival
            open_sessions.set_yield_to_monitoring(state.yield_archival)
        with self._lock:
            clients = list(self._p2p_clients)
        for client in clients:
            cap_fn = getattr(client, "set_external_tx_cap_bps", None)
            if callable(cap_fn):
                with contextlib.suppress(Exception):
                    cap_fn(float(state.external_tx_cap_bps))

    def set_viewer_count(self, count: int, *, ws_fallback_active: bool | None = None) -> None:
        """Update active viewer count (called by signaling loop or local tests)."""
        new_count = max(0, int(count))
        with self._lock:
            prev = self._viewer_count
            self._viewer_count = new_count
            if ws_fallback_active is not None:
                self._ws_fallback_active = bool(ws_fallback_active)
            in_teleop = (
                self._controller_viewer_id is not None
                and self._latest_cmd is not None
                and self._latest_cmd.engaged
            )
        if new_count == 0:
            st = self.controller.set_mode("unwatched")
            self._apply_video_state(st)
        elif prev == 0 and new_count > 0:
            st = self.controller.set_mode("teleop" if in_teleop else "monitoring")
            self._apply_video_state(st)

    def publish(
        self,
        *,
        images: Mapping[str, np.ndarray] | None = None,
        state: Sequence[float] | np.ndarray | None = None,
        in_teleop: bool = False,
        mode_label: str | None = None,
        monotonic_ns: int | None = None,
    ) -> AdaptiveVideoState:
        """Non-blocking per-tick hook (O(1) when unwatched). Safe on 30–100 Hz control loops."""
        now = self._clock()
        with self._lock:
            watched = self._viewer_count > 0
            if state is not None:
                self._latest_state = tuple(float(x) for x in state)
            if mode_label is not None:
                self._latest_mode_label = str(mode_label)
            if not watched:
                return self.controller.state()

        want_mode = "teleop" if in_teleop else "monitoring"
        if self.controller.mode != want_mode:
            self.controller.set_mode(want_mode)
        st = self.controller.update(
            self._infer_telemetry(),
            teleop_telemetry=self._p2p_telemetry(),
        )
        self._apply_video_state(st)

        if images and not st.paused:
            snap: dict[str, np.ndarray] = {}
            for cam in self.cameras:
                frame = images.get(cam)
                if frame is not None:
                    snap[cam] = np.array(frame, copy=True, order="C")
            if snap:
                with self._lock:
                    self._pending_images = snap
                    self._pending_mono_ns = (
                        int(time.monotonic_ns()) if monotonic_ns is None else int(monotonic_ns)
                    )
                self._frame_event.set()

        if (now - self._last_tele_sent_t) >= TELEMETRY_INTERVAL_S:
            self._last_tele_sent_t = now
            self._enqueue_ws(
                "text",
                {
                    "type": "telemetry",
                    "telemetry": self._build_telemetry_payload(st),
                },
            )
        return st

    def _build_telemetry_payload(self, st: AdaptiveVideoState) -> dict[str, Any]:
        infer_tele = self._infer_telemetry() or {}
        with self._lock:
            latest_state = list(self._latest_state) if self._latest_state is not None else None
            mode_label = self._latest_mode_label
            has_ctrl = self._controller_viewer_id is not None
        return {
            "video_mode": st.mode,
            "rung": st.rung.name,
            "target_bps": st.total_target_bps,
            "webrtc_max_bitrate_bps": st.webrtc_max_bitrate_bps,
            "paused": st.paused,
            "paused_reason": st.paused_reason,
            "yield_archival": st.yield_archival,
            "q_excess_ms": round(st.q_excess_ms, 1),
            "loss": round(st.loss, 4),
            "control_mode": mode_label,
            "controller_active": has_ctrl,
            "infer_transport": getattr(self.policy, "transport_mode", None),
            "infer_rtt_ms": infer_tele.get("rtt_ms"),
            "state": latest_state,
            "ts_ms": int(time.time() * 1000),
        }

    def handle_signaling_message(self, msg: Mapping[str, Any]) -> None:
        """Process one incoming control-plane / P2P signaling message (also usable in tests)."""
        mtype = msg.get("type")
        if mtype == "viewer_joined":
            count = int(msg.get("viewer_count", 1))
            self.set_viewer_count(count)
            if count > 1:
                self.controller.request_keyframe()
        elif mtype == "viewer_left":
            self.set_viewer_count(
                int(msg.get("viewer_count", 0)),
                ws_fallback_active=bool(msg.get("ws_fallback_active", False)),
            )
        elif mtype == "ws_fallback_demand":
            with self._lock:
                self._ws_fallback_active = bool(msg.get("active", False))
            if msg.get("active") and self.controller.mode != "unwatched":
                # Force an immediate keyframe without resetting the current adaptive rung.
                self.controller.request_keyframe()
        elif mtype == "request_keyframe":
            self.controller.request_keyframe()
        elif mtype == "teleop_granted":
            with self._lock:
                self._controller_viewer_id = str(msg.get("viewer_id") or "")
                self._controller_grant_token = str(msg.get("grant_token") or "")
                self._latest_cmd = None
        elif mtype == "teleop_revoked":
            with self._lock:
                self._controller_viewer_id = None
                self._controller_grant_token = None
                self._latest_cmd = None
        elif mtype == "teleop_cmd":
            self._accept_teleop_cmd(msg)

    def _accept_teleop_cmd(self, msg: Mapping[str, Any]) -> bool:
        if not self.teleop_enabled:
            with self._lock:
                self._telemetry_stats["teleop_cmds_rejected"] += 1
            return False
        with self._lock:
            expected_vid = self._controller_viewer_id
            expected_grant = self._controller_grant_token
        from_vid = msg.get("from_viewer_id")
        grant = msg.get("grant_token")
        # Accept if control plane verified viewer_id OR direct P2P carried matching grant_token.
        authorized = bool(
            expected_vid
            and (
                (isinstance(from_vid, str) and from_vid == expected_vid)
                or (isinstance(grant, str) and expected_grant and grant == expected_grant)
            )
        )
        if not authorized:
            with self._lock:
                self._telemetry_stats["teleop_cmds_rejected"] += 1
            return False

        ep_outcome = msg.get("episode_outcome")
        if isinstance(ep_outcome, str) and ep_outcome in _VALID_OUTCOMES:
            with self._lock:
                self._pending_outcome = ep_outcome  # type: ignore[assignment]

        engaged = bool(msg.get("engaged", False))
        mode = str(msg.get("mode") or "joint")
        raw_target = msg.get("target")
        raw_delta = msg.get("delta")
        raw_pose = msg.get("pose")
        target = (
            tuple(float(x) for x in raw_target)
            if isinstance(raw_target, (list, tuple)) and raw_target
            else None
        )
        delta = (
            tuple(float(x) for x in raw_delta)
            if isinstance(raw_delta, (list, tuple)) and raw_delta
            else None
        )
        pose = dict(raw_pose) if isinstance(raw_pose, Mapping) else None
        cmd = RemoteTeleopCommand(
            seq=int(msg.get("seq", 0)),
            engaged=engaged,
            mode=mode,
            target=target,
            delta=delta,
            pose=pose,
            received_at=self._clock(),
        )
        with self._lock:
            self._latest_cmd = cmd
            self._telemetry_stats["teleop_cmds_received"] += 1
        return True

    def consume_episode_intent(self) -> Outcome | None:
        """Pop any remote operator save/discard outcome intent (None if none requested)."""
        with self._lock:
            out, self._pending_outcome = self._pending_outcome, None
            return out

    def teleop(self, ctx: Any) -> tuple[float, ...] | None:
        """Built-in ``TeleopFn`` callable for ``policy.run(..., teleop=live.teleop)``.

        Enforces opt-in, active controller lock, and strict ``teleop_stale_s`` deadman hold.
        """
        if not self.teleop_enabled:
            return None
        now = self._clock()
        with self._lock:
            if self._controller_viewer_id is None or self._latest_cmd is None:
                return None
            cmd = self._latest_cmd
        if not cmd.engaged or (now - cmd.received_at) > self.teleop_stale_s:
            return None
        if cmd.mode == "pose" and cmd.pose is not None:
            if self._pose_mapper is None:
                return None
            mapped = self._pose_mapper(cmd.pose, ctx)
            return tuple(float(x) for x in mapped) if mapped is not None else None
        if cmd.mode == "delta" and cmd.delta is not None:
            base = getattr(ctx, "last_action", None) or getattr(ctx, "state", None)
            if base is None or len(base) != len(cmd.delta):
                return None
            return tuple(float(b) + float(d) for b, d in zip(base, cmd.delta, strict=True))
        if cmd.target is not None:
            return cmd.target
        return None

    def _encode_loop(self) -> None:
        while not self._stop.is_set():
            self._frame_event.wait(timeout=0.05)
            self._frame_event.clear()
            if self._stop.is_set():
                break
            with self._lock:
                images, self._pending_images = self._pending_images, None
                mono_ns = self._pending_mono_ns
                ws_fb = self._ws_fallback_active
                sinks = list(self._packet_sinks)
                clients = list(self._p2p_clients)
            if not images:
                continue
            try:
                packets = self.feed.encode_frames(images, capture_mono_ns=mono_ns)
            except Exception:  # noqa: BLE001 - live monitoring must never crash control
                logger.debug("LiveMonitor encode error", exc_info=True)
                continue
            if not packets:
                continue
            with self._lock:
                self._telemetry_stats["frames_encoded"] += len(packets)
            for pkt in packets:
                for client in clients:
                    send_fn = getattr(client, "send_live_frame", None)
                    if callable(send_fn):
                        with contextlib.suppress(Exception):
                            send_fn(pkt.camera_id, pkt.data, pkt.keyframe)
                for sink in sinks:
                    with contextlib.suppress(Exception):
                        sink(pkt)
                if ws_fb:
                    self._enqueue_ws("bytes", pack_live_media_frame(pkt))
                    with self._lock:
                        self._telemetry_stats["frames_sent_ws"] += 1

    def _enqueue_ws(self, kind: str, payload: Any) -> None:
        loop = self._loop
        q = self._ws_send_queue
        if loop is None or q is None or self._stop.is_set():
            return

        def _put() -> None:
            if q.full():
                with contextlib.suppress(asyncio.QueueEmpty):
                    q.get_nowait()
            with contextlib.suppress(asyncio.QueueFull):
                q.put_nowait((kind, payload))

        with contextlib.suppress(RuntimeError):
            loop.call_soon_threadsafe(_put)

    def _net_loop_entry(self) -> None:
        asyncio.run(self._net_loop())

    def _ws_connect_kwargs(self) -> dict[str, Any]:
        assert self._ws_url is not None and self._robot_token is not None
        connect_kwargs: dict[str, Any] = {
            "additional_headers": {"Authorization": f"Bearer {self._robot_token}"},
            "open_timeout": 10.0,
            "ping_interval": 15.0,
            "ping_timeout": 10.0,
        }
        if self._ssl_context is not None and self._ws_url.startswith("wss://"):
            connect_kwargs["ssl"] = self._ssl_context
        return connect_kwargs

    async def _net_loop(self) -> None:
        import websockets

        assert self._ws_url is not None and self._robot_token is not None
        self._loop = asyncio.get_running_loop()
        self._ws_send_queue = asyncio.Queue(maxsize=16)
        backoff = 0.5
        need_reregister = False
        while not self._stop.is_set():
            try:
                if need_reregister and self._base_url and self._api_key:
                    await asyncio.to_thread(self._register_channel)
                    need_reregister = False
                assert self._ws_url is not None and self._robot_token is not None
                async with websockets.connect(
                    self._ws_url, **self._ws_connect_kwargs()
                ) as ws:
                    backoff = 0.5
                    # Once connected and later closed, the server deletes the channel, so any
                    # subsequent reconnect must mint a fresh channel & token.
                    need_reregister = True

                    async def _sender() -> None:
                        assert self._ws_send_queue is not None
                        while not self._stop.is_set():
                            try:
                                kind, item = await asyncio.wait_for(
                                    self._ws_send_queue.get(), timeout=0.25
                                )
                            except TimeoutError:
                                continue
                            if kind == "bytes":
                                await ws.send(item)
                            else:
                                await ws.send(json.dumps(item, separators=(",", ":")))

                    async def _receiver() -> None:
                        async for raw in ws:
                            if isinstance(raw, str):
                                try:
                                    msg = json.loads(raw)
                                except ValueError:
                                    continue
                                if isinstance(msg, dict):
                                    self.handle_signaling_message(msg)

                    tasks = [
                        asyncio.create_task(_sender()),
                        asyncio.create_task(_receiver()),
                    ]
                    done, pending = await asyncio.wait(
                        tasks, return_when=asyncio.FIRST_COMPLETED
                    )
                    for t in pending:
                        t.cancel()
                    for t in tasks:
                        with contextlib.suppress(BaseException):
                            await t
            except Exception as exc:  # noqa: BLE001
                if self._stop.is_set():
                    break
                logger.debug("LiveMonitor signaling reconnect (%s): %s", type(exc).__name__, exc)
                need_reregister = True
                self.set_viewer_count(0, ws_fallback_active=False)
                await asyncio.sleep(backoff)
                backoff = min(10.0, backoff * 2.0)

    def close(self) -> None:
        """Stop encoders, release archival yield flag, and close signaling cleanly."""
        if self._stop.is_set():
            return
        self._stop.set()
        self._frame_event.set()
        if self._encode_thread is not None:
            self._encode_thread.join(timeout=2.0)
            self._encode_thread = None
        if self._net_thread is not None:
            self._net_thread.join(timeout=2.0)
            self._net_thread = None
        self.feed.close()
        self.controller.set_mode("unwatched")
        if self._last_yield_archival:
            self._last_yield_archival = False
            open_sessions.set_yield_to_monitoring(False)
        if self._base_url and self._api_key and self.channel_id:
            with contextlib.suppress(Exception):
                _http_json(
                    "DELETE",
                    f"{self._base_url}/v1/p2p/robots/{self.channel_id}",
                    api_key=self._api_key,
                    ssl_context=self._ssl_context,
                    timeout_s=3.0,
                )


def list_live_robots(
    *,
    control_plane_url: str | None = None,
    api_key: str | None = None,
    ssl_context: ssl.SSLContext | None = None,
) -> list[dict[str, Any]]:
    """List currently connected live robots in your organization."""
    cfg = load_config()
    base = (control_plane_url or cfg.control_plane_url).rstrip("/")
    key = api_key if api_key is not None else (cfg.api_key or "")
    res = _http_json(
        "GET", f"{base}/v1/p2p/robots", api_key=key, ssl_context=ssl_context
    )
    robots = res.get("robots")
    return list(robots) if isinstance(robots, list) else []
