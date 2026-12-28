from __future__ import annotations

import asyncio
import contextvars
import dataclasses
import enum
import inspect
import logging
import math
import threading
import time
import types
import weakref
from collections.abc import Awaitable, Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import replace
from itertools import count
from typing import Any, Literal, TypeVar

import numpy as np
from dreamscale_transport import (
    PROTOCOL_VERSION,
    EpisodeRequestContext,
    Observation,
    RtcRequestContext,
    RuntimeRequestContext,
)
from dreamscale_transport.images import WireImage
from dreamscale_transport.livelink import LIVE_LINK_PROTOCOL
from dreamscale_transport.messages import (
    VIDEO_OBS_CAPABILITY,
    VIDEO_OBS_FIELD,
    VIDEO_OBS_WSS_CAPABILITY,
)
from dreamscale_transport.send_hints import SendHint, send_hint
from dreamscale_transport.video_obs import (
    DEFAULT_GAP_RESET_S,
    MAX_VIDEO_CAMERAS,
    MultiCamVideoEncoder,
    VideoObsProfile,
    parse_video_obs_profile,
    probe_video_encoder,
    video_obs_enabled_by_env,
)
from dreamscale_transport.websocket_client import (
    CONTEXT_CAPABILITY,
    HISTORY_FRAMES_CAPABILITY,
    NEXT_REQUEST_CAPABILITY,
)

from dreamscale import errors, region_hint, wire
from dreamscale.config import warn_engine_ignored, warn_provider_deprecated
from dreamscale.constants import OBS_JPEG_QUALITY
from dreamscale.model_names import internal_model, public_model
from dreamscale.policy import latency_report, open_sessions
from dreamscale.policy.calibration_cache import (
    load_session_calibration,
    save_session_calibration,
)
from dreamscale.policy.capture import live_link_client
from dreamscale.policy.config import (
    Acceleration,
    Calibration,
    OptimizationConfig,
    RequestedCalibration,
    RequestedControl,
    ResolvedOptimizationConfig,
    Rtc,
)
from dreamscale.policy.context import (
    EpisodeObservation,
    EpisodeTicks,
    ObservationHistory,
    TickHistory,
)
from dreamscale.policy.deployment import (
    check_observation,
    deployment_only_base,
    records_rollouts,
    session_base,
    with_vector_state,
)
from dreamscale.policy.exported_deployments import exported_base
from dreamscale.policy.lifecycle import (
    DEFAULT_CONNECT_IDLE_TIMEOUT_S,
    _cleanup_connect_failure,
    _LoopRunner,
    open_policy_connection,
)
from dreamscale.policy.run_loop import (
    AsyncActionController,
    _accepted_action,
    _hold_position_action,
    _validate_hold_action,
    require_run_hold,
    run_policy_loop,
)
from dreamscale.policy.runtime.calibration import (
    NETWORK_CALIBRATION_TIME_BUDGET_S,
    NetworkCalibrationConfig,
    NetworkCalibrationProfile,
    NetworkCalibrationSample,
    build_network_calibration_profile,
)
from dreamscale.policy.runtime.contract import (
    RuntimeContract,
    follows_server_contract,
    resolve_control_hz,
    resolve_runtime_contract,
    runtime_contract_for_model,
)
from dreamscale.policy.runtime.result import (
    _data_plane_rtt_sample,
    _finite_ms,
    result_from_chunk,
)
from dreamscale.policy.runtime.rtc import (
    RtcConfig,
    RtcGeometryProfile,
    RtcProfileSet,
    build_rtc_context_for_queue,
    build_rtc_estimator_state_from_calibration,
    build_rtc_profile_set,
)
from dreamscale.policy.runtime.server_report import record_server_report
from dreamscale.policy.telemetry import RunTelemetryAccumulator, publish_run_summary
from dreamscale.policy.types import (
    ActionChunkResult,
    ActionEvent,
    ActResult,
    DispatchEvent,
    ObservationLike,
    ProviderPreference,
    RegionPreference,
    RunContext,
    RunHooks,
    RunResult,
    RunStrategy,
    RuntimeStats,
    SpeedPreference,
    TransportMode,
    TransportPreference,
)
from dreamscale.robot import MAX_CAMERAS, EncodedFrame, RobotObservation
from dreamscale.terminal import (
    describe_runtime_summary,
    format_run_summary,
    make_progress_printer,
)

logger = logging.getLogger(__name__)

# Matches the CLI's --keep-warm default (DEFAULT_CLI_KEEP_WARM_S).
DEFAULT_PUBLIC_KEEP_WARM_S = 300

# Shared-endpoint models: at most one request per session every 400 ms, measured send
# to send (a slow answer never adds to it), with one request in flight per session.
MIN_SEND_INTERVAL_S = 0.4


# Send-phase hints (DSL-266): a shared endpoint may say when it wants the next request. A hint
# only ever delays a send past the floor, by at most the endpoint's slot spacing (capped at the
# floor and at 50 ms), or 25 ms when it sends none.
DEFAULT_PHASE_SPACING_S = 0.025
MAX_PHASE_SPACING_S = 0.05


def next_send_at(
    *, last_send_at: float, last_response_at: float | None, floor_s: float,
    hint: SendHint | None = None,
) -> float:
    """When the next request may go: ``max(last send + floor, last response)``; with a hint
    received at ``last_response_at``, its instant clamped into ``[that, that + spacing]``."""
    receipt = last_response_at or 0.0
    earliest = max(last_send_at + floor_s, receipt)
    if hint is None or last_response_at is None:
        return earliest
    if hint.phase_spacing_ms is not None:
        spacing_s = min(hint.phase_spacing_ms / 1000.0, floor_s, MAX_PHASE_SPACING_S)
    else:
        spacing_s = DEFAULT_PHASE_SPACING_S
    latest = max(last_send_at + floor_s + spacing_s, receipt)
    return min(max(receipt + hint.next_send_in_ms / 1000.0, earliest), latest)


_T = TypeVar("_T")


# The data-plane probe (round trip and clock offset) runs after a chunk arrives, at most
# this often.
RTT_PROBE_INTERVAL_S = 0.5
_VIDEO_OBS_MIN_CONSECUTIVE = 3
_VIDEO_OBS_MAX_INTERVAL_S = 0.50
_VIDEO_OBS_WSS_MIN_CONSECUTIVE = 2
_VIDEO_OBS_WSS_MAX_INTERVAL_S = 10.0
_VIDEO_OBS_WSS_LARGE_BYTES = 12_000
_VIDEO_OBS_MAX_ORDERED_INFLIGHT = 4

class SendFloorTimeout(TimeoutError):
    """The caller's budget ends before the next send is allowed. Never a lost link."""


def send_floor_s(
    model: str | None,
    *,
    deployment: str | None = None,
    steady_send: bool | int | None = None,
) -> float:
    """The minimum send-to-send interval: 0 unless ``steady_send`` is on and ``model`` is a
    shared endpoint (``True`` = 400 ms, an int = that many ms, 50–2000). Deployments and
    non-shared models never wait. Experimental and undocumented."""
    from dreamscale.model_names import internal_model
    from dreamscale.models_cmd import SHARED_MODELS

    floor_s = resolve_steady_send(steady_send)
    if not floor_s or model is None or deployment is not None:
        return 0.0
    shared = {internal_model(name) for name in SHARED_MODELS}
    return floor_s if internal_model(model) in shared else 0.0


def resolve_steady_send(steady_send: bool | int | None) -> float:
    """``None``/``False`` → 0; ``True`` → 0.4 s; an int → that many milliseconds."""
    if steady_send is None or steady_send is False:
        return 0.0
    if steady_send is True:
        return MIN_SEND_INTERVAL_S
    if isinstance(steady_send, bool) or not isinstance(steady_send, int):
        raise ValueError(
            "steady_send must be True (400 ms), an int in milliseconds (50 to 2000), "
            "or None/False"
        )
    if not 50 <= steady_send <= 2000:
        raise ValueError("steady_send must be between 50 and 2000 milliseconds")
    return steady_send / 1000.0


_MIN_CALIBRATION_SAMPLE_BUDGET_S = 0.25
_MAX_CALIBRATION_SAMPLE_BUDGET_S = 2.0
_CALIBRATION_OBSERVED_RTT_GUARD_RATIO = 0.75
# Allow image delivery and inference to finish before retrying over HTTPS.
# This is a result wait on an established QUIC connection, not a handshake timeout.
_AUTO_QUIC_RESULT_TIMEOUT_S = 10.0

# Keep the former private import available to existing SDK integrations while
# all runtime code uses the shared public conversion helper.
_result_from_chunk = result_from_chunk

# Models whose observation window a session can switch (3 frames on, 1 frame off): none since
# Isaac 0.5's per-robot deployments retired (DSL-461); a deployment seals its own window.
CONTEXT_MODELS: frozenset[str] = frozenset()
Context = Literal["auto", "on", "off"]


def _validate_context(model: str, context: str) -> str:
    if context not in ("auto", "on", "off"):
        raise ValueError('context must be "auto", "on" or "off"')
    if context != "auto" and model not in CONTEXT_MODELS:
        raise ValueError(
            f"{public_model(model)} has no observation context to switch; use context=\"auto\""
        )
    return context


class AsyncRemotePolicy:
    def __init__(
        self,
        *,
        model: str,
        connection: Any,
        control_hz: float | None = None,
        context: Context = "auto",
        deployment: str | None = None,
        steady_send: bool | int | None = None,
    ) -> None:
        self.model = model
        # Observation history for windowed policies: "auto" follows the checkpoint.
        self.context = _validate_context(model, context)
        self.observation_history: ObservationHistory | None = None
        self.session_id = connection.session.session_id
        self.region = connection.session.routed_region or connection.session.region
        self._target_key = connection.session.target_key
        # The server-confirmed hardware tier; "fast" only when the session echoed it.
        self.speed = getattr(connection.session, "speed", None) or "standard"
        # Kept for compatibility: what the server says of the session's engine, if anything.
        self.engine = getattr(connection.session, "engine", None)
        self.engine_reason = getattr(connection.session, "engine_reason", None)
        self.resolved_optimization_config = connection.session.resolved_optimization_config
        # A base whose sessions carry their robot (π0.5's deployments): the robot the
        # deployment serves; every observation is checked against it before it is sent.
        session = session_base(model)
        self.deployment = (
            session.parse(getattr(connection.session, "deployment", None))
            if session is not None
            else None
        )
        exported = exported_base(model)
        if exported is not None:
            # The deployment block is the whole contract (exported_deployments).
            self.deployment = exported.parse(connection.session.deployment)
        self._runtime_contract = resolve_runtime_contract(
            model=model,
            resolved_config=self.resolved_optimization_config,
            control_hz=control_hz,
            deployment=self.deployment,
        )
        # A deployment says what its server consumes; a bad spec fails the session here.
        declared_block = getattr(connection.session, "deployment", None)
        resolved_dep_id: str | None = None
        if isinstance(declared_block, Mapping) and isinstance(declared_block.get("id"), str):
            resolved_dep_id = declared_block["id"].strip() or None
        if resolved_dep_id is None:
            dep_obj_id = getattr(self.deployment, "id", None)
            if isinstance(dep_obj_id, str) and dep_obj_id.strip():
                resolved_dep_id = dep_obj_id.strip()
        if resolved_dep_id is None and isinstance(deployment, str):
            clean_dep = deployment.strip()
            if clean_dep and clean_dep != "base":
                resolved_dep_id = clean_dep
        self.deployment_id: str | None = resolved_dep_id
        declared = declared_block.get("wire_image") if isinstance(declared_block, Mapping) else None
        declared_images = (
            declared_block.get("wire_images") if isinstance(declared_block, Mapping) else None
        )
        if declared is not None:
            self._runtime_contract = replace(
                self._runtime_contract, wire_image=WireImage.from_json(declared)
            )
        wire_images: dict[str, WireImage] | None = None
        if declared_images is not None:
            if not isinstance(declared_images, Mapping) or not all(
                isinstance(key, str) and key for key in declared_images
            ):
                raise ValueError("wire_images must map camera ids to WireImage specs")
            wire_images = {key: WireImage.from_json(spec)
                           for key, spec in declared_images.items()}
        self.action_hz = self._runtime_contract.action_hz
        self.native_action_hz = self._runtime_contract.native_hz
        self.chunk_size = self._runtime_contract.chunk_size
        contract = self._runtime_contract
        capabilities = getattr(connection.transport, "capabilities", ())
        self.wire_image = (
            contract.legacy_wire_image
            if contract.legacy_wire_image is not None and CONTEXT_CAPABILITY not in capabilities
            else contract.wire_image
        )
        self.wire_images = wire_images
        # Older frames at fixed offsets (FLUX 3 Action SO-101's t-7 snapshot), where the server
        # takes them; otherwise each request carries its current frames only.
        if contract.episode_tick_steps:
            # The server keeps the episode (Verne V0.5): every tick's frames go ahead.
            if HISTORY_FRAMES_CAPABILITY not in capabilities:
                raise ValueError("this deployment's server takes no history frames; it needs "
                                 "the episode's frames sent ahead")
            self.observation_history = EpisodeTicks(
                contract.episode_tick_steps, contract.execution_chunk_size,
                measured_steps=contract.measured_state_steps)
        elif contract.history_ticks:
            # Hy-VLA: the frames 25-5 executed ticks back travel in each request's strips; a
            # server without history frames would read a strip as one wide frame.
            if HISTORY_FRAMES_CAPABILITY not in capabilities:
                raise ValueError("this deployment's server takes no history frames; it needs "
                                 "the frames from earlier ticks of the episode")
            self.observation_history = TickHistory(contract.history_ticks)
        elif contract.observation_frames is not None and contract.observation_frames > 1:
            self.observation_history = ObservationHistory(
                contract.observation_frames, 1.0 / self.native_action_hz,
            )
        elif (contract.history_offsets or contract.measured_state_steps) and (
            HISTORY_FRAMES_CAPABILITY in capabilities
        ):
            self.observation_history = ObservationHistory.at_offsets(
                contract.history_offsets, 1.0 / self.native_action_hz,
                state_steps=contract.measured_state_steps,
            )
        self.control = self.resolved_optimization_config.control
        self._connection = connection
        self._connection_timing_monotonic = dict(
            getattr(connection, "diagnostic_timing_monotonic", None) or {}
        )
        self._chunks = connection.transport.action_chunks().__aiter__()
        self._observation_id = 0
        self._predict_lock = asyncio.Lock()
        self._predict_owner: asyncio.Task[Any] | None = None
        self._predict_waiters: set[asyncio.Task[Any]] = set()
        self._media_streams: dict[str, wire.StreamFrameIndex] = {}
        self._retired_media_streams: dict[str, set[str]] = {}
        self._prepared_run_active = False
        self._last_prepared_instruction: str | None = None
        self._reset_gen = 0
        self._pending_chunk: asyncio.Task[Any] | None = None
        self._background_tasks: set[asyncio.Task[Any]] = set()
        self._rtt_probe: asyncio.Task[float | None] | None = None
        self._rtt_probe_at = float("-inf")
        self.runtime_stats = RuntimeStats()
        self._calibration_profile: NetworkCalibrationProfile | None = None
        self._action_controller = AsyncActionController(policy=self)
        self._closed = False
        self._cleanup_complete = False
        self._on_progress = getattr(connection, "on_progress", None)
        # Called with every exception a request raises (the facade reads a drop from it).
        self.on_request_failure: Callable[[BaseException], None] | None = None
        self._send_floor_s = send_floor_s(model, deployment=deployment, steady_send=steady_send)
        self._last_send_at: float | None = None
        self._last_response_at: float | None = None
        self._send_hint: SendHint | None = None  # from the response to the last send
        # This session's own thread for resizing and encoding camera frames (see _off_loop).
        self._encoder: ThreadPoolExecutor | None = None
        self._history_error: Exception | None = None
        self._calibration_announced = False
        self._ready_announced = self.resolved_optimization_config.calibration == "off"
        self._inference_announced = False
        self._summary_announced = False
        self._has_completed_run = False
        self.last_run_result: RunResult | None = None
        # Per-request latency records, sent in the background (latency_report.py).
        report = getattr(getattr(connection, "client", None), "report_latency", None)
        self._latency = latency_report.LatencyReporter(
            self._send_latency if callable(report) else None,
            enabled=latency_report.reports_enabled(),
            spawn=self._spawn_background,
        )
        self._video_obs_lock = threading.Lock()
        self._video_obs_profile: VideoObsProfile | None = parse_video_obs_profile(
            getattr(getattr(connection, "transport", None), "server_status", {}).get(
                VIDEO_OBS_FIELD
            )
            if isinstance(
                getattr(getattr(connection, "transport", None), "server_status", None),
                Mapping,
            )
            else None
        )
        self._video_obs_encoder: MultiCamVideoEncoder | None = None
        self._video_obs_next_stream_id: int = 1
        self._video_obs_disabled_reason: str | None = None
        self._video_obs_streak: int = 0
        self._video_obs_last_eligible_ts: float | None = None
        self._video_obs_last_payload_bytes: int = 0
        self._video_obs_probe_ms: float | None = None
        self._video_obs_codec: str | None = None
        self._video_obs_encoder_name: str | None = None
        self._video_obs_pli_count: int = 0
        self._video_obs_tick_fallback: str | None = None
        self._video_obs_clock: Callable[[], float] = time.monotonic
        self._bind_video_obs_callbacks(getattr(connection, "transport", None))
        # Every session is known by id to this process's rollout uploader, if one ever exists,
        # so recordings never upload unpaced beside it; this starts nothing.
        open_sessions.opened(self.session_id, self.uplink_telemetry)
        # Bagel rollout recording, only for a session that carried the grant (None otherwise);
        # no other session imports any of it, and a computer that cannot record runs the
        # session without it.
        self.rollout_recorder = None
        grant = getattr(connection.session, "rollout_archival", None)
        if grant is not None and not records_rollouts(grant.get("family")):
            logger.warning("The session's rollout recording grant names a family this SDK does "
                           "not record (%r); the session runs without recording.",
                           grant.get("family"))
        elif grant is not None:
            try:
                from dreamscale.policy.rollout_recorder import start_rollout_recorder
            except Exception as exc:  # noqa: BLE001 - recording never breaks a session
                logger.warning("Rollout recording is unavailable on this computer (%s: %s); "
                               "the session runs without it.", type(exc).__name__, exc)
            else:
                self.rollout_recorder = start_rollout_recorder(self, connection)

    def uplink_telemetry(self) -> Any | None:
        """The live link's telemetry while this session is on it, else None."""
        client = self.live_link_client
        return client.telemetry() if client is not None else None

    @property
    def live_link_client(self) -> Any | None:
        """The live link client this session is on right now, else None."""
        return live_link_client(getattr(self._connection, "transport", None))

    @property
    def live_video_offered(self) -> bool:
        """Whether the session asked for Lane 1 live video (`live_link.video`)."""
        offer = getattr(self._connection.session, "live_link", None)
        return isinstance(offer, Mapping) and offer.get("video") is True

    def _spawn_background(self, work: Awaitable[Any]) -> None:
        task = asyncio.ensure_future(work)
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

    async def _send_latency(
        self, records: list[dict[str, Any]], dropped: int, connect: dict[str, Any] | None = None
    ) -> None:
        if not await self._connection.client.report_latency(
            self.session_id, records, dropped=dropped, connect=connect
        ):
            self._latency.disable()

    def record_connect(self, *, reopening: bool = False) -> None:
        """Queue the session's request→ready stamps once it is ready to serve (calibration
        done): the create call, the wait for the session, the transport connect and the
        calibration, each a duration on the monotonic clock. Best-effort."""
        stamps = self._connection_timing_monotonic
        keys = ("connect_started_at", "session_create_started_at", "session_id_received_at",
                "session_ready_at", "transport_connected_at")
        values = [stamps.get(key) for key in keys]
        now = time.monotonic()
        if any(not isinstance(v, float | int) for v in values) or not all(
            a <= b for a, b in zip([*values, now], [*values, now][1:], strict=False)
        ):
            return
        begun, create, received, ready, connected = (float(v) for v in values)

        def ms(a: float, b: float) -> float:
            return round((b - a) * 1000.0, 3)

        connect_entry: dict[str, Any] = {
            "started_unix_ns": self._latency.wall_ns(round(begun * 1e9)),
            "retry_ms": ms(begun, create),
            "create_ms": ms(create, received),
            "wait_ms": ms(received, ready),
            "transport_ms": ms(ready, connected),
            "calibration_ms": ms(connected, now),
            "transport": self.transport_mode,
            "reopening": reopening,
        }
        if getattr(self, "_video_obs_probe_ms", None) is not None:
            if getattr(self, "_video_obs_codec", None) is not None:
                connect_entry["video_codec"] = self._video_obs_codec
            if getattr(self, "_video_obs_encoder_name", None) is not None:
                connect_entry["video_encoder"] = self._video_obs_encoder_name
            probe_ms = latency_report._ms(self._video_obs_probe_ms)
            if probe_ms is not None:
                connect_entry["video_probe_ms"] = probe_ms
        self._latency.set_connect(connect_entry)

    def _bind_video_obs_callbacks(self, transport: Any) -> None:
        if transport is None:
            return
        policy_ref = weakref.ref(self)

        def _on_intra(stream_id: int, cameras: Sequence[str]) -> None:
            policy = policy_ref()
            if policy is not None:
                policy._on_video_request_intra(stream_id, cameras)

        def _on_fallback(reason: str) -> None:
            policy = policy_ref()
            if policy is not None:
                policy._on_video_fallback(reason)

        self._video_obs_intra_cb = _on_intra
        self._video_obs_fallback_cb = _on_fallback
        if hasattr(transport, "on_video_request_intra"):
            transport.on_video_request_intra = _on_intra
        if hasattr(transport, "on_video_fallback"):
            transport.on_video_fallback = _on_fallback

    def _unbind_video_obs_callbacks(self, transport: Any) -> None:
        if transport is None:
            return
        intra_cb = getattr(self, "_video_obs_intra_cb", None)
        fallback_cb = getattr(self, "_video_obs_fallback_cb", None)
        if intra_cb is not None and getattr(transport, "on_video_request_intra", None) == intra_cb:
            transport.on_video_request_intra = None
        if fallback_cb is not None and getattr(transport, "on_video_fallback", None) == fallback_cb:
            transport.on_video_fallback = None

    def _video_obs_profile_for(self, transport: Any) -> VideoObsProfile | None:
        if self._video_obs_profile is not None:
            return self._video_obs_profile
        status = getattr(transport, "server_status", None)
        if not isinstance(status, Mapping):
            return None
        parsed = parse_video_obs_profile(status.get(VIDEO_OBS_FIELD))
        if parsed is not None:
            self._video_obs_profile = parsed
        return parsed

    def _video_obs_session_eligible(
        self,
        transport: Any,
        *,
        is_calibration: bool,
        streamed: bool,
        codec_frames: bool,
    ) -> VideoObsProfile | None:
        transport_mode = getattr(transport, "mode", None)
        required_cap = (
            VIDEO_OBS_WSS_CAPABILITY
            if transport_mode == "wss_tunnel"
            else VIDEO_OBS_CAPABILITY
        )
        if (
            self._video_obs_disabled_reason is not None
            or is_calibration
            or streamed
            or codec_frames
            or self.observation_history is not None
            or getattr(self._connection.session, "live_link_video_obs", False) is not True
            or not video_obs_enabled_by_env()
            or transport_mode not in (LIVE_LINK_PROTOCOL, "wss_tunnel")
            or (
                transport_mode == LIVE_LINK_PROTOCOL
                and getattr(transport, "supports_livelink_video_obs", False) is not True
            )
            or required_cap not in getattr(transport, "capabilities", ())
        ):
            return None
        return self._video_obs_profile_for(transport)

    def _on_video_request_intra(self, stream_id: int, cameras: Sequence[str]) -> None:
        to_close: MultiCamVideoEncoder | None = None
        with self._video_obs_lock:
            encoder = self._video_obs_encoder
            if encoder is None:
                return
            if stream_id != 0 and stream_id != encoder.stream_id:
                return
            self._video_obs_pli_count += 1
            target_cams = list(cameras) if cameras else None
            if encoder.record_pli(target_cams, now=self._video_obs_clock()):
                self._video_obs_disabled_reason = "pli_storm"
                self._video_obs_tick_fallback = "pli_storm"
                self._video_obs_next_stream_id = max(
                    self._video_obs_next_stream_id, encoder.stream_id + 1
                )
                self._video_obs_encoder = None
                to_close = encoder
        if to_close is not None:
            with suppress(Exception):
                to_close.close()

    def _on_video_fallback(self, reason: str) -> None:
        self._video_obs_tick_fallback = reason
        with self._video_obs_lock:
            if self._video_obs_encoder is not None:
                self._video_obs_encoder.reset_stream()

    def _reset_video_obs_stream(self) -> None:
        lock = getattr(self, "_video_obs_lock", None)
        if lock is None:
            return
        with lock:
            encoder = getattr(self, "_video_obs_encoder", None)
            if encoder is not None:
                encoder.reset_stream()
            else:
                self._video_obs_streak = 0
                self._video_obs_last_eligible_ts = None

    def _disable_video_obs(self, reason: str) -> None:
        with self._video_obs_lock:
            self._video_obs_disabled_reason = reason
            self._video_obs_tick_fallback = reason
            encoder, self._video_obs_encoder = self._video_obs_encoder, None
        if encoder is not None:
            with suppress(Exception):
                encoder.close()

    def _close_video_obs_encoder(self) -> None:
        with self._video_obs_lock:
            encoder, self._video_obs_encoder = self._video_obs_encoder, None
        if encoder is not None:
            with suppress(Exception):
                encoder.close()

    def _record_video_obs_probe_connect(self) -> None:
        if self._video_obs_probe_ms is None:
            return
        self._latency.update_connect({
            "video_codec": self._video_obs_codec,
            "video_encoder": self._video_obs_encoder_name,
            "video_probe_ms": latency_report._ms(self._video_obs_probe_ms),
        })

    @property
    def runtime_contract(self) -> RuntimeContract:
        return self._runtime_contract

    @property
    def calibration_profile(self) -> NetworkCalibrationProfile | None:
        return self._calibration_profile

    @property
    def transport_mode(self) -> TransportMode | None:
        """The path inference takes now: a Modal session moves between punched QUIC and
        its WebSocket during the session."""
        return getattr(self._connection.transport, "mode", None) or self._connection.transport_mode

    @property
    def fallback_reason(self) -> str | None:
        return getattr(self._connection.transport, "fallback_reason", None)

    def camera_frame_sink(self) -> Any:
        """Where each new camera frame goes as it arrives when the session's camera codec codes
        frames on arrival (t16_latency_v1 LP): the transport's ``offer_frame``; else None. Asked
        again on every frame, so a reconnect's transport takes over."""
        transport = getattr(self._connection, "transport", None)
        if getattr(transport, "wants_frame_feed", False) is True:
            return transport.offer_frame
        return None

    @property
    def supports_h264_media_stream(self) -> bool:
        """Whether the open transport negotiated continuous H.264 access units."""
        from dreamscale_transport.messages import H264_MEDIA_STREAM_CAPABILITY

        transport = self._connection.transport
        return not self._closed and H264_MEDIA_STREAM_CAPABILITY in getattr(
            transport, "capabilities", ()
        )

    def _media_transport(self) -> Any:
        if not self.supports_h264_media_stream:
            raise ValueError("This session does not advertise h264_media_stream_v1")
        return self._connection.transport

    async def push_encoded_frame(self, camera_id: str, frame: EncodedFrame) -> dict[str, Any]:
        """Send one access unit. Only accepted frames can be referenced by observe().

        If keyframe_requested includes the camera, have its encoder send an IDR.
        """
        self._require_open()
        transport = self._media_transport()
        if (not isinstance(camera_id, str) or not camera_id.strip()
                or len(camera_id) > 128 or "@" in camera_id):
            raise ValueError("camera_id must contain 1 to 128 characters without '@'")
        if not isinstance(frame, EncodedFrame):
            raise TypeError("frame must be an EncodedFrame")
        stream = self._media_streams.get(camera_id)
        if stream is None or stream.stream_id != frame.stream_id:
            if camera_id not in self._media_streams and len(self._media_streams) >= MAX_CAMERAS:
                raise ValueError(f"a session accepts at most {MAX_CAMERAS} cameras")
            if stream is not None:
                retired = self._retired_media_streams.setdefault(camera_id, set())
                if frame.stream_id in retired or len(retired) >= 256:
                    raise ValueError("stream_id is retired or the stream change limit was reached")
                retired.add(stream.stream_id)
            self._media_streams[camera_id] = stream = wire.StreamFrameIndex(frame.stream_id)
        status = await transport.send_media_frame(
            camera_id=camera_id, codec="h264_stream", stream_id=frame.stream_id,
            frame_seq=frame.frame_seq, capture_time_ns=frame.capture_time_ns,
            width=frame.width, height=frame.height, is_keyframe=frame.is_keyframe,
            payload=frame.data, h264_format="annexb", color_space=frame.color_space,
            color_range=frame.color_range,
        )
        if not isinstance(status, dict) or type(status.get("accepted")) is not bool:
            raise ValueError("invalid H.264 media acknowledgement")
        if status["accepted"]:
            stream.accept(frame.capture_time_ns, frame.width, frame.height)
        return status

    @property
    def requires_task_preparation(self) -> bool:
        return "task_prepare_v1" in getattr(self._connection.transport, "capabilities", ())

    async def prepare(self, *, instruction: str, timeout_s: float | None = None) -> None:
        """Warm the task and reset its episode before capturing an observation.

        Managed run() calls this automatically. Raw predict() users call it before
        observing, including when repeating the same instruction in a new episode.
        """
        await self._prepare_task(instruction=instruction, timeout_s=timeout_s)

    async def _prepare_task(
        self, *, instruction: str, timeout_s: float | None = None, managed: bool = False,
    ) -> None:
        self._require_open()
        if not self.requires_task_preparation:
            raise ValueError("Worker does not advertise task preparation for this session")
        if not isinstance(instruction, str) or not instruction.strip():
            raise ValueError("instruction must be non-empty")
        async with self._predict_lock:
            self._require_open()
            if self._prepared_run_active:
                raise RuntimeError("Stop the active run before preparing another episode")
            prepare = getattr(self._connection.transport, "prepare_task", None)
            if prepare is None:
                raise RuntimeError("Task preparation unavailable; upgrade the worker and transport")
            self._reset_video_obs_stream()
            await self._action_controller.close()
            self._action_controller = AsyncActionController(policy=self)
            if self._pending_chunk is not None:
                self._pending_chunk.cancel()
                await asyncio.gather(self._pending_chunk, return_exceptions=True)
                self._pending_chunk = None
                # Cancelling __anext__ closes an async generator; use a new consumer.
                self._chunks = self._connection.transport.action_chunks().__aiter__()
            self._emit_progress("Preparing task…")
            # The session's contract where the server's is the whole contract (a model this
            # SDK doesn't know, or an exported deployment base); the model's own otherwise.
            own = (self._runtime_contract
                   if follows_server_contract(self.model) or exported_base(self.model)
                   else runtime_contract_for_model(self.model))
            await prepare(instruction.strip(), timeout_s=(
                own.task_prepare_timeout_s if timeout_s is None else timeout_s),
                **({"context": self.context} if self.context != "auto" else {}))
            self._require_open()
            frames = (own.observation_frames
                      or getattr(self._connection.transport, "context_frames", None) or 1)
            if isinstance(self.observation_history, EpisodeTicks):
                # A prepared task starts a new episode on the server and here.
                self.observation_history.clear()
            else:
                # History frames at the checkpoint's own action period (Isaac: 1/30 s).
                self.observation_history = (
                    ObservationHistory(frames, 1.0 / self.native_action_hz)
                    if frames > 1 else None
                )
            self._prepared_run_active = managed
            self._last_prepared_instruction = instruction.strip()
            self._emit_progress("Task ready.")

    def cancel_inflight(self) -> None:
        """Synchronously cancel active and queued predictions so callers holding a higher-level
        controller lock unwind immediately before ``reset()`` awaits any lock."""
        self._reset_gen += 1
        owner = getattr(self, "_predict_owner", None)
        current = asyncio.current_task()
        if owner is not None and not owner.done() and owner is not current:
            owner.cancel()
        for waiter in list(getattr(self, "_predict_waiters", ())):
            if not waiter.done() and waiter is not current:
                waiter.cancel()
        if self._pending_chunk is not None and not self._pending_chunk.done():
            self._pending_chunk.cancel()

    async def reset(self) -> None:
        """Flush buffered actions, in-flight chunks, and observation history without reconnecting.

        On stateful models with ``task_prepare_v1``, cleanly re-prepares the active instruction
        so server step 0 stays aligned with client step 0. Fails closed with ``reset_unsupported``
        if a stateful episode-tick server does not support mid-session resets.
        """
        self._require_open()
        # Cancel active/queued predictions FIRST — before awaiting `_action_controller.reset()` —
        # so a concurrent `next_action()` holding the controller lock while awaiting inference
        # unwinds immediately instead of blocking reset until the request timeout expires.
        self.cancel_inflight()
        await self._action_controller.reset()
        async with self._predict_lock:
            self._require_open()
            await self._action_controller.reset()
            if self._pending_chunk is not None:
                self._pending_chunk.cancel()
                await asyncio.gather(self._pending_chunk, return_exceptions=True)
                self._pending_chunk = None
                self._chunks = self._connection.transport.action_chunks().__aiter__()
            if isinstance(self.observation_history, EpisodeTicks):
                if not self.requires_task_preparation:
                    raise errors.DreamscaleError(
                        errors.ErrorInfo(
                            code="reset_unsupported",
                            problem="this stateful model cannot reset mid-session",
                            cause="the worker tracks episode ticks server-side without "
                            "task_prepare_v1 reset support",
                            fix="close and reconnect the policy between interventions, or use "
                            "a stateless deployment",
                        )
                    )
            if self.requires_task_preparation and self._last_prepared_instruction:
                prepare = getattr(self._connection.transport, "prepare_task", None)
                if prepare is None:
                    raise errors.DreamscaleError(
                        errors.ErrorInfo(
                            code="reset_unsupported",
                            problem="task reset is unavailable on this transport",
                            cause="transport does not expose prepare_task",
                            fix="upgrade the SDK and worker, or reconnect between episodes",
                        )
                    )
                own = (
                    self._runtime_contract
                    if follows_server_contract(self.model) or exported_base(self.model)
                    else runtime_contract_for_model(self.model)
                )
                await prepare(
                    self._last_prepared_instruction,
                    timeout_s=own.task_prepare_timeout_s,
                    **({"context": self.context} if self.context != "auto" else {}),
                )
                self._require_open()
            self._reset_video_obs_stream()
            if self.observation_history is not None:
                self.observation_history.clear()

    async def push_history(self, observation: Any, *, next_request_in: int | None = None) -> None:
        """Keep a pre-request observation for the next request's history frames.

        Where the server accepts history frames, its frames are sent now, in the
        background and in order with later observations, so the request carries only
        its newest frame. A failed send only costs context: the server pads.

        ``next_request_in``: the ticks until the loop's next request, which an async loop has
        already decided (its threshold changes only when an answer arrives). A server that
        plans requests ahead (``next_request_v1``: Praxis-1) then gets that request's
        episode step with the frames; others never see it.
        """
        history = self.observation_history
        if history is None:
            return
        if getattr(observation, "camera_refs", ()):
            self._media_transport()
            history.push(observation)
            return
        transport = self._connection.transport
        if (
            not history.sends_ahead
            or HISTORY_FRAMES_CAPABILITY not in getattr(transport, "capabilities", ())
        ):
            # Kept for the request's own strip (a sparse window only ever uses one of them).
            history.push(observation)
            return
        self._raise_history_error()
        send_key = getattr(history, "send_key", None)
        key = send_key() if send_key is not None else time.time_ns()
        if key is None:  # this step's frames stay local (an episode's non-tick step)
            history.push(observation)
            return

        def encode(snapshot: Any) -> dict[str, bytes]:
            with wire.wire_image(self.wire_image, per_camera=self.wire_images):
                return wire.encoded_frames(snapshot)

        try:
            snapshot = _detached(observation)
        except _NotDetached:
            encoded = asyncio.get_running_loop().create_future()
            encoded.set_result(encode(observation))  # raises here, as it always did
        else:
            # Queued on the session's encoder thread now, ahead of any later request's
            # frames (one thread, first in first out), so they reach the server first.
            encoded = self._hand_off(lambda: encode(snapshot))

        announce: dict[str, int] = {}
        if (next_request_in is not None and send_key is not None and type(key) is int
                and next_request_in >= 0
                and NEXT_REQUEST_CAPABILITY in getattr(transport, "capabilities", ())):
            announce["next_request"] = key + int(next_request_in)

        async def send() -> None:
            try:
                frames = await encoded
            except Exception as exc:  # the caller's frames: raised at its next call
                self._history_error = self._history_error or exc
                return
            with suppress(Exception):  # a failed send only costs context: the server pads
                await transport.send_history_frames(key, frames, **announce)

        task = asyncio.create_task(send())
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)
        history.push(observation, key=key)

    async def episode_window(self, observation: Any, executed: Sequence[Any]) -> Any:
        """``predict(observation, past_observations=executed)`` on an episode the server keeps:
        ``executed`` holds the observation each action was executed from since the previous
        ``predict()``, oldest first (its first is that call's own observation). Each later
        tick's frames go ahead keyed by its step, as a run loop sends them; the server's
        previous/measured states are built from them. ``[]`` starts a new episode here and on
        the server."""
        history = self.observation_history
        if not isinstance(history, EpisodeTicks):
            raise ValueError("episode_window serves an episode the server keeps")
        if not executed:
            history.clear()
            return history.window(observation)
        if not history.requested:
            raise errors.observation_error(
                "past_observations", f"{len(executed)} observations before the episode's first "
                "predict()",
                "the observation each action was executed from since the last predict(), "
                "oldest first: [] for an episode's first call",
            )
        history.replay_from_request()
        transport = self._connection.transport
        can_batch = (
            history.sends_ahead
            and not getattr(observation, "camera_refs", ())
            and HISTORY_FRAMES_CAPABILITY in getattr(transport, "capabilities", ())
            and callable(getattr(transport, "send_history_batch", None))
            and "send_history_frames" not in getattr(transport, "__dict__", {})
        )
        if not can_batch:
            for index, seen in enumerate(executed):
                if index:
                    history.executed()
                    await self.push_history(seen)
                else:
                    # The last request's own step: its frames are on the server already.
                    history.push(seen)
            history.executed()
            return history.window(observation)

        self._raise_history_error()
        send_key = getattr(history, "send_key", None)
        pending: list[tuple[int, asyncio.Future[dict[str, bytes]]]] = []

        def encode(snapshot: Any) -> dict[str, bytes]:
            with wire.wire_image(self.wire_image, per_camera=self.wire_images):
                return wire.encoded_frames(snapshot)

        for index, seen in enumerate(executed):
            if not index:
                # The last request's own step: its frames are on the server already.
                history.push(seen)
                continue
            history.executed()
            key = send_key() if send_key is not None else time.time_ns()
            if key is None:
                history.push(seen)
                continue
            try:
                snapshot = _detached(seen)
            except _NotDetached:
                encoded: asyncio.Future[dict[str, bytes]] = (
                    asyncio.get_running_loop().create_future()
                )
                encoded.set_result(encode(seen))
            else:
                encoded = self._hand_off(lambda snap=snapshot: encode(snap))
            pending.append((key, encoded))
            history.push(seen, key=key)

        if pending:
            async def send_batch() -> None:
                items: list[tuple[int, dict[str, bytes], int | None]] = []
                for key, fut in pending:
                    try:
                        frames = await fut
                    except Exception as exc:  # the caller's frames: raised at its next call
                        self._history_error = self._history_error or exc
                        return
                    items.append((key, frames, None))
                with suppress(Exception):  # a failed send only costs context: the server pads
                    await transport.send_history_batch(items)

            task = asyncio.create_task(send_batch())
            self._background_tasks.add(task)
            task.add_done_callback(self._background_tasks.discard)

        history.executed()
        return history.window(observation)

    async def predict(
        self,
        observation: ObservationLike,
        *,
        instruction: str,
        timeout_s: float = 60.0,
    ) -> ActionChunkResult:
        """Send one observation and return the raw action chunk."""
        return await self._predict_chunk(
            observation,
            instruction=instruction,
            timeout_s=timeout_s,
            actions_remaining=None,
            is_calibration=False,
            calibration_context=None,
            rtc_context=None,
        )

    async def next_action(
        self,
        observation: ObservationLike,
        *,
        instruction: str,
        timeout_s: float = 60.0,
    ) -> tuple[float, ...]:
        """Stateful manual-loop step returning one executable action."""
        return await self._action_controller.next_action(
            observation,
            instruction=instruction,
            timeout_s=timeout_s,
        )

    async def _calibrate(
        self,
        observation: ObservationLike,
        *,
        instruction: str,
        timeout_s: float = 60.0,
    ) -> NetworkCalibrationProfile | None:
        if self._calibration_profile is not None:
            return self._calibration_profile
        mode = self.resolved_optimization_config.calibration
        if mode == "off":
            return None
        route = self._calibration_route(mode)
        reused = load_session_calibration(session_id=self.session_id, route=route)
        if reused is not None:
            self._calibration_profile = reused
            self._emit_progress(
                _calibration_completion_message(reused).replace(
                    "Calibration complete", "Calibration reused from this warm session", 1
                )
            )
            self._emit_ready_for_inference()
            return reused
        if not self._calibration_announced:
            self._emit_progress(f"Calibrating network timing ({mode})...")
            self._calibration_announced = True
        budget_s = NETWORK_CALIBRATION_TIME_BUDGET_S[mode]
        if budget_s <= 0.0:
            return None
        sample_limit = _calibration_sample_limit(mode)
        deadline = time.monotonic() + budget_s
        profile_deadline = (
            deadline - min(5.0, budget_s / 2.0)
            if mode == "rtc_graph"
            and self.resolved_optimization_config.rtc == "on"
            and self.resolved_optimization_config.rtc_contract == "calibrated_static"
            else deadline
        )
        samples: list[NetworkCalibrationSample] = []
        for sample_index in range(sample_limit):
            remaining_s = profile_deadline - time.monotonic()
            if not _has_budget_for_calibration_sample(samples, remaining_s):
                break
            try:
                result = await self._predict_chunk(
                    observation,
                    instruction=instruction,
                    timeout_s=min(timeout_s, remaining_s),
                    actions_remaining=0,
                    is_calibration=True,
                    calibration_context={
                        "mode": mode,
                        "sample_index": sample_index,
                        "sample_limit": sample_limit,
                    },
                    rtc_context=_calibration_rtc_context(
                        resolved_config=self.resolved_optimization_config,
                        contract=self._runtime_contract,
                        mode=mode,
                        sample_index=sample_index,
                    ),
                )
            except TimeoutError:
                break
            samples.append(
                NetworkCalibrationSample(
                    request_id=str(result.observation_id),
                    roundtrip_ms=result.timing.obs_to_action_ms,
                    server_ms=result.timing.server_total_ms,
                    timing_ms=_calibration_timing_ms(result),
                    action_dim=len(result.actions[0]) if result.actions else None,
                )
            )
        if not samples:
            self._emit_progress(_calibration_completion_message(None))
            self._emit_ready_for_inference()
            return None
        self.runtime_stats.calibration_samples += len(samples)
        self._calibration_profile = build_network_calibration_profile(
            samples,
            config=NetworkCalibrationConfig(mode=mode),
            chunk_size=self._runtime_contract.execution_chunk_size,
            control_hz=self._runtime_contract.action_hz,
        )
        if mode == "rtc_graph":
            await self._warm_rtc_graph_profiles(
                observation,
                instruction=instruction,
                timeout_s=timeout_s,
                deadline=deadline,
                profile=self._calibration_profile,
            )
        if getattr(self._connection, "keep_warm", 0):
            save_session_calibration(
                session_id=self.session_id, route=route, profile=self._calibration_profile
            )
        self._emit_progress(_calibration_completion_message(self._calibration_profile))
        self._emit_ready_for_inference()
        return self._calibration_profile

    def _calibration_route(self, mode: str) -> dict[str, str | None]:
        """What a reused profile must match: mode, runtime and data-plane transport."""
        transport = self.transport_mode
        return {
            "mode": mode,
            "target_key": self._target_key,
            "capability_fingerprint": self.resolved_optimization_config.capability_fingerprint,
            "transport": None if transport is None else str(transport),
            "fallback_reason": self.fallback_reason,
        }

    async def _warm_rtc_graph_profiles(
        self,
        observation: ObservationLike,
        *,
        instruction: str,
        timeout_s: float,
        deadline: float,
        profile: NetworkCalibrationProfile,
    ) -> None:
        contexts = _rtc_graph_warmup_contexts(
            resolved_config=self.resolved_optimization_config,
            contract=self._runtime_contract,
            profile=profile,
        )
        if not contexts:
            return
        for index, rtc_context in enumerate(contexts):
            remaining_s = deadline - time.monotonic()
            if remaining_s <= _MIN_CALIBRATION_SAMPLE_BUDGET_S:
                return
            try:
                await self._predict_chunk(
                    observation,
                    instruction=instruction,
                    timeout_s=min(timeout_s, remaining_s),
                    actions_remaining=0,
                    is_calibration=True,
                    calibration_context={
                        "mode": self.resolved_optimization_config.calibration,
                        "rtc_profile_warmup": True,
                        "rtc_profile": rtc_context.profile or "bootstrap",
                        "rtc_profile_warmup_index": index,
                    },
                    rtc_context=rtc_context,
                )
            except TimeoutError:
                return

    async def _predict_chunk_with_queue_depth(
        self,
        observation: ObservationLike,
        *,
        instruction: str,
        timeout_s: float,
        actions_remaining: int,
        next_action_step: int | None = None,
        threshold_steps: int | None = None,
        rtc_context: RtcRequestContext | None = None,
        action_history: Sequence[Sequence[float]] = (),
    ) -> ActionChunkResult:
        return await self._predict_chunk(
            observation,
            instruction=instruction,
            timeout_s=timeout_s,
            actions_remaining=actions_remaining,
            is_calibration=False,
            next_action_step=next_action_step,
            threshold_steps=threshold_steps,
            calibration_context=None,
            rtc_context=rtc_context,
            action_history=action_history,
        )

    async def _predict_chunk(
        self,
        observation: ObservationLike,
        *,
        instruction: str,
        timeout_s: float,
        actions_remaining: int | None,
        is_calibration: bool,
        calibration_context: dict[str, Any] | None,
        rtc_context: RtcRequestContext | None,
        next_action_step: int | None = None,
        threshold_steps: int | None = None,
        action_history: Sequence[Sequence[float]] = (),
    ) -> ActionChunkResult:
        try:
            result = await self._predict_chunk_locked(
                observation,
                instruction=instruction,
                timeout_s=timeout_s,
                actions_remaining=actions_remaining,
                is_calibration=is_calibration,
                calibration_context=calibration_context,
                rtc_context=rtc_context,
                next_action_step=next_action_step,
                threshold_steps=threshold_steps,
                action_history=action_history,
            )
        except asyncio.CancelledError:
            raise
        except BaseException as exc:
            if self.on_request_failure is not None:
                self.on_request_failure(exc)
            raise
        if not is_calibration:
            # Every answer of every path (predict, the run loops, sync) counted once.
            record_server_report(self, result)
            if self.rollout_recorder is not None:
                self.rollout_recorder.record_chunk(result)
        return result

    async def _predict_chunk_locked(
        self,
        observation: ObservationLike,
        *,
        instruction: str,
        timeout_s: float,
        actions_remaining: int | None,
        is_calibration: bool,
        calibration_context: dict[str, Any] | None,
        rtc_context: RtcRequestContext | None,
        next_action_step: int | None = None,
        threshold_steps: int | None = None,
        action_history: Sequence[Sequence[float]] = (),
    ) -> ActionChunkResult:
        start_gen = self._reset_gen
        current = asyncio.current_task()
        waiters = getattr(self, "_predict_waiters", None)
        if waiters is not None and current is not None:
            waiters.add(current)
        try:
            async with self._predict_lock:
                if waiters is not None and current is not None:
                    waiters.discard(current)
                if self._reset_gen != start_gen:
                    raise asyncio.CancelledError("reset superseded queued prediction")
                self._predict_owner = current
                if not is_calibration and self.session_id:
                    open_sessions.set_active(self.session_id, True)
                try:
                    return await self._predict_chunk_unlocked(
                        observation,
                        instruction=instruction,
                        timeout_s=timeout_s,
                        actions_remaining=actions_remaining,
                        is_calibration=is_calibration,
                        calibration_context=calibration_context,
                        rtc_context=rtc_context,
                        next_action_step=next_action_step,
                        threshold_steps=threshold_steps,
                        action_history=action_history,
                    )
                finally:
                    if self._predict_owner is current:
                        self._predict_owner = None
        finally:
            if waiters is not None and current is not None:
                waiters.discard(current)

    async def _predict_chunk_unlocked(
        self,
        observation: ObservationLike,
        *,
        instruction: str,
        timeout_s: float,
        actions_remaining: int | None,
        is_calibration: bool,
        calibration_context: dict[str, Any] | None,
        rtc_context: RtcRequestContext | None,
        next_action_step: int | None = None,
        threshold_steps: int | None = None,
        action_history: Sequence[Sequence[float]] = (),
    ) -> ActionChunkResult:
        observation = _prepared_for_session(
            observation, model=self.model, deployment=self.deployment
        )
        if not is_calibration:
            self._emit_ready_for_inference()
            if not self._inference_announced:
                self._emit_progress("Inference started.")
                self._inference_announced = True
        self._raise_history_error()
        episode = self.observation_history
        if isinstance(episode, EpisodeTicks):
            if not isinstance(observation, EpisodeObservation):
                # predict(): the observation alone, after the chunks before it ran.
                observation = episode.predict_window(observation)
            episode_context = EpisodeRequestContext(
                step=observation.step, chunk=episode.take_chunk(observation.step),
                seed=episode.seed)
        else:
            episode_context = None
        observation_id = self._observation_id
        self._observation_id += 1
        if self._send_floor_s:
            # The floor first: a held request is encoded when it may go, and one whose
            # budget the floor outlasts fails at once (SendFloorTimeout), unencoded.
            timeout_s = await self._wait_for_send_floor(timeout_s)
        # The client's own pre-processing starts here (after any floor hold).
        pre_start_ns = time.monotonic_ns()
        # A camera-codec transport (hidden robot-test mode) codes the raw frames itself.
        codec_frames = getattr(self._connection.transport, "wants_raw_frames", False) is True
        def encode(snapshot: Any) -> Observation:
            with (
                wire.wire_image(self.wire_image, per_camera=self.wire_images),
                wire.raw_frames(codec_frames),
            ):
                return snapshot.to_wire(
                    session_id=self.session_id,
                    observation_id=observation_id,
                    instruction=instruction,
                )

        current = getattr(observation, "current", observation)
        streamed = isinstance(current, RobotObservation) and bool(current.camera_refs)
        stream_padded = 0
        transport = self._connection.transport
        video_obs_profile = self._video_obs_session_eligible(
            transport,
            is_calibration=is_calibration,
            streamed=streamed,
            codec_frames=codec_frames,
        )
        now_mono = self._video_obs_clock()
        self._video_obs_tick_fallback = None
        captured_video_rgb: dict[str, np.ndarray] | None = None
        video_obs_active_this_tick = False
        probed_this_tick = False
        if streamed:
            self._media_transport()
            previous = getattr(observation, "executed", getattr(observation, "older", ()))
            offsets = episode.offsets if isinstance(episode, ObservationHistory) else ()
            descriptors, stream_padded = wire.stream_descriptors(
                self._media_streams, current.camera_refs,
                [dict(getattr(tick, "camera_refs", ())) for tick in previous],
                offsets=offsets, period_ns=1e9 / self.native_action_hz,
            )
            wire_observation = current.to_wire(
                session_id=self.session_id, observation_id=observation_id,
                instruction=instruction, stream_cameras=descriptors,
            )
        else:
            if video_obs_profile is None and self._video_obs_encoder is None:
                self._video_obs_streak = 0
                self._video_obs_last_eligible_ts = None
                self._video_obs_last_payload_bytes = 0
            transport_mode = getattr(transport, "mode", None)
            wss_large_payload = (
                transport_mode == "wss_tunnel"
                and self._video_obs_last_payload_bytes > _VIDEO_OBS_WSS_LARGE_BYTES
            )
            min_consecutive = (
                _VIDEO_OBS_WSS_MIN_CONSECUTIVE
                if wss_large_payload
                else _VIDEO_OBS_MIN_CONSECUTIVE
            )
            max_interval_s = (
                _VIDEO_OBS_WSS_MAX_INTERVAL_S
                if wss_large_payload
                else _VIDEO_OBS_MAX_INTERVAL_S
            )
            should_try_video = video_obs_profile is not None and (
                self._video_obs_encoder is not None
                or (
                    self._video_obs_streak >= min_consecutive - 1
                    and self._video_obs_last_eligible_ts is not None
                    and (now_mono - self._video_obs_last_eligible_ts) <= max_interval_s
                )
            )
            if should_try_video:
                assert video_obs_profile is not None

                def encode_video(
                    snapshot: Any,
                ) -> tuple[Observation, dict[str, np.ndarray] | None, bool, bool]:
                    with (
                        wire.wire_image(self.wire_image, per_camera=self.wire_images),
                        wire.captured_frames() as captured,
                    ):
                        base_obs = snapshot.to_wire(
                            session_id=self.session_id,
                            observation_id=observation_id,
                            instruction=instruction,
                        )
                    if (
                        base_obs.raw_camera_frames is not None
                        or not _captured_video_obs_eligible(base_obs, captured)
                    ):
                        if captured:
                            return (
                                _encode_captured_jpeg(
                                    base_obs, captured, self.wire_image, self.wire_images
                                ),
                                None,
                                False,
                                False,
                            )
                        return base_obs, None, False, False
                    if (
                        transport_mode == LIVE_LINK_PROTOCOL
                        and _ordered_obs_inflight(transport) >= _VIDEO_OBS_MAX_ORDERED_INFLIGHT
                    ):
                        self._video_obs_tick_fallback = "ordered_inflight_full"
                        return (
                            _encode_captured_jpeg(
                                base_obs, captured, self.wire_image, self.wire_images
                            ),
                            None,
                            False,
                            False,
                        )
                    cam_ids = tuple(c.camera_id for c in base_obs.frame.cameras)
                    width = base_obs.frame.cameras[0].width
                    height = base_obs.frame.cameras[0].height
                    target_fps = float(max(2.0, min(60.0, self.action_hz or 10.0)))
                    did_probe = False
                    stale_encoder: MultiCamVideoEncoder | None = None
                    with self._video_obs_lock:
                        existing = self._video_obs_encoder
                        if existing is not None and (
                            existing.camera_ids != cam_ids
                            or existing.width != width
                            or existing.height != height
                        ):
                            self._video_obs_next_stream_id = max(
                                self._video_obs_next_stream_id,
                                existing.stream_id + 1,
                            )
                            stale_encoder = existing
                            self._video_obs_encoder = None
                            existing = None
                        initial_stream_id = self._video_obs_next_stream_id
                    if stale_encoder is not None:
                        with suppress(Exception):
                            stale_encoder.close()
                    if existing is None:
                        t_probe = time.perf_counter()
                        probe = probe_video_encoder(
                            video_obs_profile,
                            width=width,
                            height=height,
                            n_cams=len(cam_ids),
                            target_fps=target_fps,
                        )
                        probe_ms = (time.perf_counter() - t_probe) * 1000.0
                        if probe is None:
                            self._disable_video_obs("probe_failed")
                            return (
                                _encode_captured_jpeg(
                                    base_obs, captured, self.wire_image, self.wire_images
                                ),
                                None,
                                False,
                                False,
                            )
                        try:
                            new_encoder = MultiCamVideoEncoder(
                                camera_ids=cam_ids,
                                width=width,
                                height=height,
                                target_fps=target_fps,
                                profile=video_obs_profile,
                                candidate=probe.candidate,
                                gap_reset_s=(
                                    _VIDEO_OBS_WSS_MAX_INTERVAL_S
                                    if transport_mode == "wss_tunnel"
                                    else DEFAULT_GAP_RESET_S
                                ),
                                initial_stream_id=initial_stream_id,
                                clock=self._video_obs_clock,
                            )
                        except Exception:
                            self._disable_video_obs("encoder_init_failed")
                            return (
                                _encode_captured_jpeg(
                                    base_obs, captured, self.wire_image, self.wire_images
                                ),
                                None,
                                False,
                                False,
                            )
                        discard_new = False
                        with self._video_obs_lock:
                            if (
                                self._closed
                                or self._video_obs_disabled_reason is not None
                            ):
                                discard_new = True
                            else:
                                self._video_obs_encoder = new_encoder
                                self._video_obs_probe_ms = probe_ms
                                self._video_obs_codec = probe.codec
                                self._video_obs_encoder_name = probe.encoder
                                did_probe = True
                        if discard_new:
                            with suppress(Exception):
                                new_encoder.close()
                            return (
                                _encode_captured_jpeg(
                                    base_obs, captured, self.wire_image, self.wire_images
                                ),
                                None,
                                False,
                                False,
                            )
                    tripped_encoder: MultiCamVideoEncoder | None = None
                    with self._video_obs_lock:
                        encoder = self._video_obs_encoder
                        if (
                            encoder is None
                            or self._video_obs_disabled_reason is not None
                        ):
                            return (
                                _encode_captured_jpeg(
                                    base_obs, captured, self.wire_image, self.wire_images
                                ),
                                None,
                                False,
                                did_probe,
                            )
                        enc_start_ns = time.monotonic_ns()
                        contiguous = {
                            cid: np.ascontiguousarray(captured[cid]) for cid in cam_ids
                        }
                        try:
                            encoded = encoder.encode(
                                contiguous,
                                now=now_mono,
                                gap_reset_s=(
                                    _VIDEO_OBS_WSS_MAX_INTERVAL_S
                                    if transport_mode == "wss_tunnel"
                                    else DEFAULT_GAP_RESET_S
                                ),
                            )
                        except Exception:
                            self._video_obs_disabled_reason = "encode_error"
                            self._video_obs_tick_fallback = "encode_error"
                            self._video_obs_encoder = None
                            tripped_encoder = encoder
                            encoded = None
                        else:
                            enc_end_ns = time.monotonic_ns()
                            if (
                                encoded.fallback_triggered
                                or encoder.should_fallback_to_jpeg
                                or getattr(encoder, "overrun_tripped", False)
                            ):
                                reason = encoder.fallback_reason or "encode_overrun"
                                self._video_obs_disabled_reason = reason
                                self._video_obs_tick_fallback = reason
                                self._video_obs_encoder = None
                                tripped_encoder = encoder
                                encoded = None
                    if tripped_encoder is not None:
                        with suppress(Exception):
                            tripped_encoder.close()
                    if encoded is None:
                        return (
                            _encode_captured_jpeg(
                                base_obs, captured, self.wire_image, self.wire_images
                            ),
                            None,
                            False,
                            did_probe,
                        )
                    cameras = [
                        cam.model_copy(
                            update={
                                "encoding": encoded.meta.codec,
                                "payload_bytes": len(encoded.payloads[cam.camera_id]),
                            }
                        )
                        for cam in base_obs.frame.cameras
                    ]
                    video_obs = dataclasses.replace(
                        base_obs,
                        frame=base_obs.frame.model_copy(
                            update={
                                "cameras": cameras,
                                "encode_start_time_ns": enc_start_ns,
                                "encode_end_time_ns": enc_end_ns,
                            }
                        ),
                        camera_payloads=encoded.payloads,
                        video_obs_meta=encoded.meta,
                    )
                    return video_obs, captured, True, did_probe

                encode_task = asyncio.ensure_future(self._encode(observation, encode_video))
                try:
                    (
                        wire_observation,
                        captured_video_rgb,
                        video_obs_active_this_tick,
                        probed_this_tick,
                    ) = await asyncio.shield(encode_task)
                except asyncio.CancelledError:
                    # An interrupted off-loop encode may already be advancing the
                    # encoder DPB on the single-worker encoder thread. Wait for it
                    # to settle, then reset the stream so the next tick starts on a
                    # fresh keyframe instead of a P-frame referencing an unsent AU.
                    while not encode_task.done():
                        try:
                            await asyncio.shield(encode_task)
                        except asyncio.CancelledError:
                            pass
                        except Exception:  # noqa: BLE001
                            break
                    self._reset_video_obs_stream()
                    raise
                if probed_this_tick:
                    self._record_video_obs_probe_connect()
                if video_obs_active_this_tick:
                    self._video_obs_streak = _VIDEO_OBS_MIN_CONSECUTIVE
                    self._video_obs_last_eligible_ts = now_mono
                elif self._video_obs_encoder is None:
                    self._video_obs_streak = 0
                    self._video_obs_last_eligible_ts = None
            else:
                wire_observation = await self._encode(observation, encode)
                if (
                    video_obs_profile is not None
                    and wire_observation.raw_camera_frames is None
                    and _cameras_video_obs_eligible(wire_observation)
                ):
                    payload_bytes = sum(
                        len(p) for p in wire_observation.camera_payloads.values()
                    )
                    self._video_obs_last_payload_bytes = payload_bytes
                    streak_window_s = (
                        _VIDEO_OBS_WSS_MAX_INTERVAL_S
                        if (
                            transport_mode == "wss_tunnel"
                            and payload_bytes > _VIDEO_OBS_WSS_LARGE_BYTES
                        )
                        else _VIDEO_OBS_MAX_INTERVAL_S
                    )
                    if (
                        self._video_obs_last_eligible_ts is not None
                        and (now_mono - self._video_obs_last_eligible_ts) <= streak_window_s
                    ):
                        self._video_obs_streak += 1
                    else:
                        self._video_obs_streak = 1
                    self._video_obs_last_eligible_ts = now_mono
                elif self._video_obs_encoder is None:
                    self._video_obs_streak = 0
                    self._video_obs_last_eligible_ts = None
                    self._video_obs_last_payload_bytes = 0
        fallback_builder: Callable[[], Observation] | None = None
        try:
            exported = exported_base(self.model)
            if self.deployment is not None:
                check_observation(
                    wire_observation, self.deployment,
                    label=exported.label if exported is not None else "π0.5",
                    plain_state=exported is not None and exported.state == "refuse",
                )
                if exported is not None and exported.state == "convert":
                    wire_observation = with_vector_state(wire_observation)
            wire_observation = _with_capture_time(wire_observation, observation)
            older = getattr(observation, "older", None)
            if self._runtime_contract.measured_state_steps:
                samples = getattr(observation, "state_samples", None)
                if samples:
                    wire_observation = dataclasses.replace(
                        wire_observation,
                        frame=wire_observation.frame.model_copy(update={"state_history": [
                            [float(value) for value in _state_vector(previous)]
                            for previous in samples
                        ]}),
                    )
            if episode_context is not None:
                # The state one executed step before the request; with measured states
                # (Praxis-1), that of every step executed since the last request.
                if self._runtime_contract.measured_state_steps:
                    # The joints and grippers of each executed step, as the robot held them.
                    states = [
                        _hold_vector(seen) for seen in getattr(observation, "executed", ())
                    ]
                else:
                    states = [_state_vector(observation.previous)]
                if states:
                    wire_observation = dataclasses.replace(
                        wire_observation,
                        frame=wire_observation.frame.model_copy(update={"state_history": [
                            [float(value) for value in state] for state in states
                        ]}),
                    )
            if self._runtime_contract.state_history and older:
                # The states of the older frames, which the window carries as observations.
                wire_observation = dataclasses.replace(
                    wire_observation,
                    frame=wire_observation.frame.model_copy(update={"state_history": [
                        [float(value) for value in _state_vector(previous)]
                        for previous in older
                    ]}),
                )
            pad_commands = exported is not None and exported.pad_episode_start_commands
            if (not action_history and pad_commands
                    and getattr(observation, "state_samples", None)):
                # Episode-start commands have not executed yet: upstream initializes its
                # command window at the measured state, independently of past state ticks.
                action_history = (
                    [list(_state_vector(observation))] * self._runtime_contract.action_history
                )
            if action_history and self._runtime_contract.action_history:
                history = [list(map(float, action)) for action in action_history]
                if pad_commands:
                    count = self._runtime_contract.action_history
                    history = [history[0]] * max(0, count - len(history)) + history
                wire_observation = dataclasses.replace(
                    wire_observation,
                    frame=wire_observation.frame.model_copy(
                        update={
                            "action_history": history[
                                -self._runtime_contract.action_history:
                            ]
                        }
                    ),
                )
            express = getattr(self.deployment, "express_committed", None)
            if (
                express is not None
                and rtc_context is not None
                and rtc_context.reference_actions
            ):
                # Hy-VLA: committed pose rows read against this request's own state.
                rtc_context = rtc_context.model_copy(update={"reference_actions": express(
                    rtc_context.reference_actions,
                    list(getattr(wire_observation.frame.robot_state, "state", None) or ()),
                )})
            wire_observation = _with_runtime_context(
                wire_observation,
                resolved_config=self.resolved_optimization_config,
                runtime_contract=self._runtime_contract,
                actions_remaining=actions_remaining,
                next_action_step=next_action_step,
                threshold_steps=threshold_steps,
                calibration_context=calibration_context
                or _runtime_calibration_context(
                    mode=self.resolved_optimization_config.calibration,
                    profile=self._calibration_profile,
                ),
                rtc_context=rtc_context,
            )
            if episode_context is not None:
                frame = wire_observation.frame
                wire_observation = dataclasses.replace(
                    wire_observation,
                    frame=frame.model_copy(
                        update={"runtime_context": frame.runtime_context.model_copy(
                            update={"episode": episode_context})}
                    ),
                )
            if (
                wire_observation.video_obs_meta is not None
                and captured_video_rgb is not None
            ):
                final_obs = wire_observation
                captured_copy = captured_video_rgb
                wire_img = self.wire_image
                wire_imgs = self.wire_images

                def _fallback_jpeg() -> Observation:
                    return _encode_captured_jpeg(
                        final_obs, captured_copy, wire_img, wire_imgs
                    )

                fallback_builder = _fallback_jpeg
        except BaseException:
            if wire_observation.video_obs_meta is not None:
                self._reset_video_obs_stream()
            raise
        transport = self._connection.transport
        start_ns = time.monotonic_ns()
        send_start_ns = time.monotonic_ns()
        if fallback_builder is not None:
            await self._connection.transport.send_observation(
                wire_observation, fallback_observation=fallback_builder
            )
        else:
            await self._connection.transport.send_observation(wire_observation)
        send_end_ns = time.monotonic_ns()
        if self._send_floor_s:
            self._last_send_at = time.monotonic()
            self._send_hint = None  # a hint applies only after its own response
        deadline = time.monotonic() + timeout_s
        first_wait_s = timeout_s
        probe_quic = (
            not streamed and bool(getattr(self._connection, "allow_runtime_fallback", False))
            and self.transport_mode == "quic"
            and timeout_s > _AUTO_QUIC_RESULT_TIMEOUT_S
        )
        if probe_quic:
            first_wait_s = _AUTO_QUIC_RESULT_TIMEOUT_S
        try:
            chunk = await self._next_matching_chunk(
                observation_id=observation_id,
                timeout_s=first_wait_s,
            )
        except TimeoutError:
            if not probe_quic or not await self._fallback_to_relay():
                remaining_s = deadline - time.monotonic()
                if remaining_s <= 0.0:
                    raise
                chunk = await self._next_matching_chunk(
                    observation_id=observation_id,
                    timeout_s=remaining_s,
                )
            else:
                transport = self._connection.transport
                send_start_ns = time.monotonic_ns()
                resend_obs = (
                    fallback_builder()
                    if wire_observation.video_obs_meta is not None
                    and fallback_builder is not None
                    else wire_observation
                )
                await self._connection.transport.send_observation(resend_obs)
                send_end_ns = time.monotonic_ns()
                remaining_s = deadline - time.monotonic()
                if remaining_s <= 0.0:
                    raise
                chunk = await self._next_matching_chunk(
                    observation_id=observation_id,
                    timeout_s=remaining_s,
                )
        end_ns = time.monotonic_ns()
        if self._send_floor_s:
            self._last_response_at = time.monotonic()
            self._send_hint = send_hint(getattr(chunk, "runtime_metadata", None))
        transport = self._connection.transport
        # The latest probe's round trip; the next probe goes out now, in the gap before
        # the next observation, so it never queues behind an upload (a clean probe is
        # what the clock offset, and so the uplink/downlink split, comes from).
        data_plane_rtt_ms = _data_plane_rtt_sample(transport, self._rtt_probe)
        self._probe_in_idle_gap(transport)
        result = result_from_chunk(
            observation_id=observation_id,
            chunk=chunk,
            start_ns=start_ns,
            send_start_ns=send_start_ns,
            send_end_ns=send_end_ns,
            end_ns=end_ns,
            transport=transport,
            data_plane_rtt_ms=data_plane_rtt_ms,
            capture_time_ns=wire_observation.frame.capture_time_ns,
            frame=wire_observation.frame,
        )
        if stream_padded:
            result = replace(result, history_padded=stream_padded)
        if self._latency.enabled:
            video_fallback_reason = (
                self._video_obs_tick_fallback or self._video_obs_disabled_reason
            )
            report_video = video_obs_active_this_tick or video_fallback_reason is not None
            with suppress(Exception):  # a latency record never breaks a request
                self._latency.add(latency_report.record(
                    result,
                    started_unix_ns=self._latency.wall_ns(pre_start_ns),
                    client_pre_ms=(start_ns - pre_start_ns) / 1e6,
                    client_post_ms=(time.monotonic_ns() - end_ns) / 1e6,
                    calibration=is_calibration,
                    video_codec=self._video_obs_codec if report_video else None,
                    video_encoder=self._video_obs_encoder_name if report_video else None,
                    video_fallback=video_fallback_reason if report_video else None,
                    video_pli_count=self._video_obs_pli_count if report_video else None,
                ))
        return result

    async def _encode(self, observation: Any, encode: Callable[[Any], _T]) -> _T:
        """``encode(snapshot)`` on the session's encoder thread when the observation can be
        snapshotted (``_detached``); otherwise on the loop, as before this thread existed."""
        try:
            snapshot = _detached(observation)
        except _NotDetached:
            return encode(observation)
        return await self._off_loop(lambda: encode(snapshot))

    async def _off_loop(self, work: Callable[[], _T]) -> _T:
        """Run ``work`` (resizing and JPEG-encoding camera frames: tens of ms of CPU on a
        robot computer) on this session's own encoder thread, so the event loop, and the
        control ticks on it, keep running meanwhile."""
        return await self._hand_off(work)

    def _raise_history_error(self) -> None:
        """A history frame that couldn't be encoded off the loop fails the caller's next call
        with its error, as encoding it in ``push_history`` itself used to."""
        error, self._history_error = self._history_error, None
        if error is not None:
            raise error

    def _hand_off(self, work: Callable[[], _T]) -> asyncio.Future[_T]:
        """Queue ``work`` on this session's encoder thread now, at the call: one thread, so
        work runs one item at a time in the order it was handed over (history frames before
        the request that follows them). Never the loop's default executor, which belongs to
        the caller in the async API. After close it runs inline, as it used to."""
        loop = asyncio.get_running_loop()
        if self._closed:
            done: asyncio.Future[_T] = loop.create_future()
            try:
                done.set_result(work())
            except Exception as exc:
                done.set_exception(exc)
            return done
        if self._encoder is None:
            self._encoder = ThreadPoolExecutor(
                max_workers=1, thread_name_prefix=f"dreamscale-encode-{self.session_id}"
            )
        context = contextvars.copy_context()  # the caller's wire settings (wire.py)
        return loop.run_in_executor(self._encoder, context.run, work)

    def _next_send_at(self, *, hinted: bool = True) -> float:
        assert self._last_send_at is not None
        return next_send_at(
            last_send_at=self._last_send_at, last_response_at=self._last_response_at,
            floor_s=self._send_floor_s, hint=self._send_hint if hinted else None,
        )

    async def _wait_for_send_floor(self, timeout_s: float) -> float:
        """Hold this send until ``max(prev_send + floor, prev_response)``, or the endpoint's
        hinted instant within its spacing past that (``next_send_at``). The wait counts
        against the caller's budget; what is left of it is returned."""
        if not self._send_floor_s or self._last_send_at is None:
            return timeout_s
        now = time.monotonic()
        wait_s = self._next_send_at() - now
        if wait_s >= timeout_s and self._send_hint is not None:
            # A hint only ever delays a send; it is never why a call times out.
            wait_s = self._next_send_at(hinted=False) - now
        if wait_s <= 0.0:
            return timeout_s
        if wait_s >= timeout_s:
            raise SendFloorTimeout(
                f"the next request may be sent in {wait_s:.2f} s, after this call's "
                f"{timeout_s:.2f} s budget"
            )
        await asyncio.sleep(wait_s)
        return timeout_s - wait_s

    def send_ready_in(self) -> float:
        """Seconds until the next request may be sent (0 when it may go now). Loops that
        choose when to request use it to observe *after* the wait, so a request never
        carries a frame captured before the floor."""
        if not self._send_floor_s or self._last_send_at is None:
            return 0.0
        return max(0.0, self._next_send_at() - time.monotonic())

    def _probe_in_idle_gap(self, transport: Any) -> None:
        """At most one probe in flight, and at most one per ``RTT_PROBE_INTERVAL_S``."""
        now = time.monotonic()
        probe = self._rtt_probe
        if (probe is not None and not probe.done()) or (
            now - self._rtt_probe_at < RTT_PROBE_INTERVAL_S
        ):
            return
        self._rtt_probe_at = now
        self._rtt_probe = self._start_data_plane_rtt_probe(transport)

    def _start_data_plane_rtt_probe(
        self,
        transport: Any,
    ) -> asyncio.Task[float | None] | None:
        if getattr(transport, "mode", None) == "relay" or self.transport_mode == "relay":
            # The relay's RTT probe is a clock_probe frame; Modal direct servers accept
            # only observation_submit and end the session on anything else. Never on
            # the relay, whether chosen explicitly or reached by the runtime fallback.
            return None
        measure = getattr(transport, "measure_data_plane_rtt_ms", None)
        if not callable(measure) and getattr(transport, "mode", None) == "wss_tunnel":
            websocket = getattr(transport, "_ws", None)
            ping = getattr(websocket, "ping", None)
            if callable(ping):

                async def measure_websocket_ping() -> float:
                    started_ns = time.monotonic_ns()
                    pong_waiter = await ping()
                    await asyncio.wait_for(pong_waiter, timeout=1.0)
                    return (time.monotonic_ns() - started_ns) / 1_000_000.0

                measure = measure_websocket_ping
        if not callable(measure):
            return None

        async def measure_safely() -> float | None:
            with suppress(Exception):
                value = await measure()
                return _finite_ms(value)
            return None

        task = asyncio.create_task(measure_safely())
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)
        return task

    async def _fallback_to_relay(self) -> bool:
        if not bool(getattr(self._connection, "allow_runtime_fallback", False)):
            return False
        connect_relay = getattr(self._connection.client, "connect_relay", None)
        if not callable(connect_relay):
            return False

        if self._pending_chunk is not None:
            self._pending_chunk.cancel()
            await asyncio.gather(self._pending_chunk, return_exceptions=True)
            self._pending_chunk = None

        previous = self._connection.transport
        self._unbind_video_obs_callbacks(previous)
        self._close_video_obs_encoder()
        with suppress(Exception):
            await previous.close()
        relay = await connect_relay(self._connection.session)
        relay.fallback_reason = "quic_result_timeout"
        relay.primary_preflight_status = getattr(previous, "primary_preflight_status", None)
        relay.diagnostic_preflight_status = getattr(previous, "diagnostic_preflight_status", None)
        self._connection.transport = relay
        self._connection.transport_mode = "relay"
        self._send_hint = None  # a new path: its next answer brings its own hint
        self._connection.allow_runtime_fallback = False
        self._chunks = relay.action_chunks().__aiter__()
        self._emit_progress(
            "QUIC connected but did not return inference data; using HTTPS fallback."
        )
        self._emit_progress("Motion may feel less responsive while using fallback.")
        report_task = asyncio.create_task(self._report_runtime_fallback(relay))
        self._background_tasks.add(report_task)
        report_task.add_done_callback(self._background_tasks.discard)
        return True

    async def _report_runtime_fallback(self, transport: Any) -> None:
        report_transport = getattr(self._connection.client, "report_transport", None)
        if not callable(report_transport):
            return
        with suppress(Exception):
            await asyncio.wait_for(
                report_transport(
                    self.session_id,
                    transport_protocol="relay",
                    fallback_used=True,
                    fallback_reason="quic_result_timeout",
                    primary_preflight_status=getattr(transport, "primary_preflight_status", None),
                    diagnostic_preflight_status=getattr(
                        transport, "diagnostic_preflight_status", None
                    ),
                ),
                timeout=2.0,
            )

    async def run(
        self,
        *,
        instruction: str,
        observe: Callable[[RunContext], ObservationLike | Awaitable[ObservationLike]],
        act: Callable[
            [Sequence[float], RunContext],
            ActResult | bool | None | Awaitable[ActResult | bool | None],
        ],
        read_hold_action: Callable[[RunContext], Sequence[float] | Awaitable[Sequence[float]]]
        | None = None,
        max_actions: int | None,
        strategy: RunStrategy | None = None,
        hooks: RunHooks | None = None,
        teleop: Any | None = None,
        recorder: Any | None = None,
        monitor: Any | None = None,
        blend_steps: int = 5,
        max_step: float | None = None,
        engage_tolerance: float | None = None,
        on_engage_refused: Any | None = None,
        extract: Any | None = None,
        outcome: Any | None = None,
        reset_policy: Any | None = None,
    ) -> RunResult:
        prepare_task = getattr(self, "requires_task_preparation", False)
        if prepare_task:
            await self._prepare_task(instruction=instruction, managed=True)
        try:
            if teleop is not None or recorder is not None or monitor is not None:
                from dreamscale.policy.arbiter import run_arbiter_policy_loop

                return await run_arbiter_policy_loop(
                    instruction=instruction,
                    policy=self,
                    observe=observe,
                    act=act,
                    teleop=teleop,
                    recorder=recorder,
                    monitor=monitor,
                    read_hold_action=read_hold_action,
                    max_actions=max_actions,
                    strategy=strategy,
                    hooks=hooks,
                    blend_steps=blend_steps,
                    max_step=max_step,
                    engage_tolerance=engage_tolerance,
                    on_engage_refused=on_engage_refused,
                    extract=extract,
                    outcome=outcome,
                    reset_policy=reset_policy,
                )
            result = await run_policy_loop(
                instruction=instruction,
                policy=self,
                observe=observe,
                act=act,
                read_hold_action=read_hold_action,
                max_actions=max_actions,
                strategy=strategy,
                hooks=hooks,
            )
            return result
        finally:
            if prepare_task:
                self._prepared_run_active = False

    async def _next_matching_chunk(self, *, observation_id: int, timeout_s: float) -> Any:
        deadline = time.monotonic() + timeout_s
        while True:
            remaining_s = deadline - time.monotonic()
            if remaining_s <= 0:
                raise TimeoutError
            chunk = await asyncio.wait_for(
                asyncio.shield(self._next_chunk_task()),
                timeout=remaining_s,
            )
            self._pending_chunk = None
            generated_from = getattr(chunk, "generated_from_observation_id", None)
            if generated_from == observation_id:
                return chunk
            if generated_from is not None and generated_from < observation_id:
                self.runtime_stats.stale_chunks_dropped += 1
                continue
            raise RuntimeError(
                "received action chunk for unexpected observation "
                f"{generated_from}; expected {observation_id}"
            )

    def _next_chunk_task(self) -> asyncio.Task[Any]:
        if self._pending_chunk is None:
            self._pending_chunk = asyncio.create_task(self._chunks.__anext__())
        return self._pending_chunk

    async def close(self) -> None:
        if self._cleanup_complete:
            return
        self._closed = True
        self._emit_runtime_summary()
        first_error: BaseException | None = None

        async def attempt(cleanup: Awaitable[Any]) -> None:
            nonlocal first_error
            try:
                await cleanup
            except BaseException as exc:
                if first_error is None:
                    first_error = exc

        await attempt(self._action_controller.close())
        with suppress(Exception):  # the last records, before the session's connection closes
            await self._latency.close()
        if self._pending_chunk is not None:
            self._pending_chunk.cancel()
            await asyncio.gather(self._pending_chunk, return_exceptions=True)
            self._pending_chunk = None
        close_chunks = getattr(self._chunks, "aclose", None)
        if close_chunks is not None:
            with suppress(Exception):
                await close_chunks()
        if self._background_tasks:
            results = await asyncio.gather(
                *tuple(self._background_tasks),
                return_exceptions=True,
            )
            self._background_tasks.clear()
            for result in results:
                if (
                    isinstance(result, BaseException)
                    and not isinstance(result, asyncio.CancelledError)
                    and first_error is None
                ):
                    first_error = result
        if self._encoder is not None:
            # A frame still being encoded finishes on its own; nothing new is queued.
            self._encoder.shutdown(wait=False, cancel_futures=True)
        self._unbind_video_obs_callbacks(getattr(self._connection, "transport", None))
        self._close_video_obs_encoder()
        await attempt(self._connection.close())
        if self.rollout_recorder is not None:
            # Returns at once: the last window packages and uploads in the background (the
            # process's exit waits for it, bounded).
            self.rollout_recorder.close()
        open_sessions.closed(self.session_id)
        self._cleanup_complete = first_error is None
        if first_error is not None:
            raise first_error

    def _require_open(self) -> None:
        if self._closed:
            raise RuntimeError("policy is closed")

    def _emit_progress(self, line: str) -> None:
        if callable(self._on_progress):
            self._on_progress(line)

    def _emit_ready_for_inference(self) -> None:
        if self._ready_announced:
            return
        self._emit_progress("Policy is ready for inference.")
        self._ready_announced = True

    def _emit_runtime_summary(self) -> None:
        if self._has_completed_run:
            return
        if self._summary_announced:
            return
        summary = describe_runtime_summary(
            transport_mode=self.transport_mode,
            runtime_stats=self.runtime_stats,
            calibration_profile=self._calibration_profile,
        )
        if summary is not None:
            self._emit_progress(f"Run summary: {summary}")
            self._summary_announced = True

    def _emit_run_summary(self, result: RunResult) -> None:
        for line in format_run_summary(result):
            self._emit_progress(line)
        self._has_completed_run = True

    async def __aenter__(self) -> AsyncRemotePolicy:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.close()


class RemotePolicy:
    def __init__(self, *, runner: _LoopRunner, async_policy: AsyncRemotePolicy) -> None:
        self.model = async_policy.model
        self.session_id = async_policy.session_id
        self.region = async_policy.region
        self._target_key = getattr(async_policy, "_target_key", None)
        self.speed = getattr(async_policy, "speed", "standard")
        self.engine = getattr(async_policy, "engine", None)
        self.engine_reason = getattr(async_policy, "engine_reason", None)
        self.action_hz = getattr(async_policy, "action_hz", None)
        self.native_action_hz = getattr(async_policy, "native_action_hz", None)
        self.chunk_size = getattr(async_policy, "chunk_size", None)
        self.runtime_contract = getattr(async_policy, "runtime_contract", None)
        self.deployment = getattr(async_policy, "deployment", None)
        self.deployment_id = getattr(async_policy, "deployment_id", None)
        self.resolved_optimization_config = getattr(
            async_policy,
            "resolved_optimization_config",
            None,
        )
        self.runtime_stats = getattr(async_policy, "runtime_stats", RuntimeStats())
        self._connection_timing_monotonic = dict(
            getattr(async_policy, "_connection_timing_monotonic", None) or {}
        )
        self._runner = runner
        self._async_policy = async_policy
        self._closed = False

    @property
    def calibration_profile(self) -> NetworkCalibrationProfile | None:
        return getattr(self._async_policy, "calibration_profile", None)

    @property
    def transport_mode(self) -> str | None:
        return getattr(self._async_policy, "transport_mode", None)

    @property
    def fallback_reason(self) -> str | None:
        return getattr(self._async_policy, "fallback_reason", None)

    def prepare(self, *, instruction: str, timeout_s: float | None = None) -> None:
        """Prepare the episode before acquiring the observation for predict()."""
        self._runner.run(self._async_policy.prepare(instruction=instruction, timeout_s=timeout_s))

    def push_encoded_frame(self, camera_id: str, frame: EncodedFrame) -> dict[str, Any]:
        """Send one encoded camera access unit and return its acknowledgement."""
        return self._runner.run(self._async_policy.push_encoded_frame(camera_id, frame))

    @property
    def supports_h264_media_stream(self) -> bool:
        return self._async_policy.supports_h264_media_stream

    def predict(
        self,
        observation: ObservationLike,
        *,
        instruction: str,
        timeout_s: float = 60.0,
    ) -> ActionChunkResult:
        """Send one observation and return the raw action chunk."""
        return self._runner.run(
            self._async_policy.predict(
                observation,
                instruction=instruction,
                timeout_s=timeout_s,
            )
        )

    def next_action(
        self,
        observation: ObservationLike,
        *,
        instruction: str,
        timeout_s: float = 60.0,
    ) -> tuple[float, ...]:
        """Stateful manual-loop step returning one executable action."""
        return self._runner.run(
            self._async_policy.next_action(
                observation,
                instruction=instruction,
                timeout_s=timeout_s,
            )
        )

    def run(
        self,
        *,
        instruction: str,
        observe: Callable[[RunContext], ObservationLike],
        act: Callable[[Sequence[float], RunContext], ActResult | bool | None],
        read_hold_action: Callable[[RunContext], Sequence[float]] | None = None,
        max_actions: int | None,
        strategy: RunStrategy | None = None,
        hooks: RunHooks | None = None,
        teleop: Any | None = None,
        recorder: Any | None = None,
        monitor: Any | None = None,
        blend_steps: int = 5,
        max_step: float | None = None,
        engage_tolerance: float | None = None,
        on_engage_refused: Any | None = None,
        extract: Any | None = None,
        outcome: Any | None = None,
    ) -> RunResult:
        return _sync_run(
            self,
            instruction=instruction,
            observe=observe,
            act=act,
            read_hold_action=read_hold_action,
            max_actions=max_actions,
            strategy=strategy,
            hooks=hooks,
            teleop=teleop,
            recorder=recorder,
            monitor=monitor,
            blend_steps=blend_steps,
            max_step=max_step,
            engage_tolerance=engage_tolerance,
            on_engage_refused=on_engage_refused,
            extract=extract,
            outcome=outcome,
        )

    def reset(self) -> None:
        """Flush buffered actions and history cleanly without reconnecting."""
        self._runner.run(self._async_policy.reset())

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._runner.run_cleanup(self._async_policy.close())
        finally:
            self._runner.shutdown()

    def __enter__(self) -> RemotePolicy:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


def _sync_run(
    policy: Any,
    *,
    instruction: str,
    observe: Callable[[RunContext], ObservationLike],
    act: Callable[[Sequence[float], RunContext], ActResult | bool | None],
    read_hold_action: Callable[[RunContext], Sequence[float]] | None = None,
    max_actions: int | None,
    strategy: RunStrategy | None = None,
    hooks: RunHooks | None = None,
    teleop: Any | None = None,
    recorder: Any | None = None,
    monitor: Any | None = None,
    blend_steps: int = 5,
    max_step: float | None = None,
    engage_tolerance: float | None = None,
    on_engage_refused: Any | None = None,
    extract: Any | None = None,
    outcome: Any | None = None,
    reset_policy: Any | None = None,
) -> RunResult:
    """The synchronous managed loop, shared by ``RemotePolicy`` and the public ``Policy``:
    ``policy`` exposes ``_runner`` and ``_async_policy`` (the open session)."""
    async_policy = policy._async_policy
    if teleop is not None or recorder is not None or monitor is not None:
        resolved_strategy = strategy or RunStrategy(
            mode=getattr(policy, "mode", None) or "async",
            savgol=bool(getattr(policy, "savgol", False)),
        )
        return policy._runner.run(
            async_policy.run(
                instruction=instruction,
                observe=observe,
                act=act,
                read_hold_action=read_hold_action,
                max_actions=max_actions,
                strategy=resolved_strategy,
                hooks=hooks,
                teleop=teleop,
                recorder=recorder,
                monitor=monitor,
                blend_steps=blend_steps,
                max_step=max_step,
                engage_tolerance=engage_tolerance,
                on_engage_refused=on_engage_refused,
                extract=extract,
                outcome=outcome,
                reset_policy=reset_policy,
            )
        )
    prepare_task = getattr(async_policy, "requires_task_preparation", False)
    if prepare_task:
        policy._runner.run(async_policy._prepare_task(instruction=instruction, managed=True))
    try:
        return _run_sync_policy_loop(
            policy=policy,
            instruction=instruction,
            observe=observe,
            act=act,
            read_hold_action=read_hold_action,
            max_actions=max_actions,
            strategy=strategy,
            hooks=hooks,
        )
    finally:
        if prepare_task:
            async_policy._prepared_run_active = False


def _session_contract(policy: Any) -> RuntimeContract | None:
    """Return the contract the open session resolved, if there is one.

    Both policy classes are routinely stood up as lightweight stand-ins in
    tests, so this reads through rather than requiring the attribute: absent a
    session, the caller falls back to the model's own contract.
    """

    contract = getattr(policy, "_runtime_contract", None)
    if contract is None:
        contract = getattr(getattr(policy, "_async_policy", None), "_runtime_contract", None)
    return contract if isinstance(contract, RuntimeContract) else None


def _run_sync_policy_loop(
    *,
    policy: RemotePolicy,
    instruction: str,
    observe: Callable[[RunContext], ObservationLike],
    act: Callable[[Sequence[float], RunContext], ActResult | bool | None],
    read_hold_action: Callable[[RunContext], Sequence[float]] | None,
    max_actions: int | None,
    strategy: RunStrategy | None,
    hooks: RunHooks | None,
) -> RunResult:
    if max_actions is not None and (type(max_actions) is not int or max_actions < 1):
        raise ValueError("max_actions must be a positive integer or None")
    run_started = time.monotonic()
    # No strategy given: the policy's mode (connect(mode=), else the model's own: sync for
    # Praxis-1), as AsyncPolicy.run does.
    strategy = strategy or RunStrategy(mode=getattr(policy, "mode", None) or "async")
    hooks = hooks or RunHooks()
    # The session this run drives. The public policy's own session can go (released, or
    # lost and reopened) before the run ends; the result is still this session's. Reading
    # the session's model and deployment keeps slug-connected deployments on their resolved
    # base contract (measured bootstrap, joint layout, observation window).
    session = policy._async_policy
    contract = resolve_runtime_contract(
        model=getattr(session, "model", None) or policy.model,
        resolved_config=(
            getattr(session, "resolved_optimization_config", None)
            or policy.resolved_optimization_config
        ),
        action_hz_override=strategy.action_hz,
        chunk_size_override=strategy.chunk_size,
        deployment=getattr(session, "deployment", None) or getattr(policy, "deployment", None),
    )
    require_run_hold(contract)
    period_s = 1.0 / contract.action_hz
    started = time.monotonic()
    action_started = started
    chunks_start = policy.runtime_stats.chunks_received
    underruns_start = policy.runtime_stats.underruns
    telemetry = RunTelemetryAccumulator()
    completed_actions = action_attempts = startup_holds = execution_underruns = 0
    first_motion = False
    hold_latch = None
    stop_reason = "action_limit"
    failure = None
    measured_bootstrap = contract.measured_bootstrap
    startup_wait_ms = 0.0
    controller = AsyncActionController(
        policy=session,
        strategy=strategy,
        skip_calibration=False,
        hooks=hooks,
    )
    seen_reset_gen = int(getattr(session, "_reset_gen", 0))

    try:
        if strategy.real_time or measured_bootstrap:
            ctx = RunContext(
                action_index=0,
                observation_id=0,
                actions_remaining=controller.actions_remaining,
                stalled=False,
                elapsed_s=0.0,
            )
            observation = observe(ctx)
            _raise_if_awaitable(observation, "observe")
            policy._runner.run(
                controller.prepare(
                    observation,
                    instruction=instruction,
                    timeout_s=strategy.timeout_s,
                    wait_for_chunk=measured_bootstrap,
                )
            )
            if measured_bootstrap:
                if read_hold_action is not None:
                    anchor = read_hold_action(ctx)
                    _raise_if_awaitable(anchor, "read_hold_action")
                else:
                    anchor = _hold_position_action(
                        contract=contract,
                        observation=observation,
                        last_action=None,
                    )
                policy._runner.run(controller.seed_initial_position(anchor))
                startup_wait_ms = (time.monotonic() - run_started) * 1000.0
            started = action_started = time.monotonic()
        for action_index in (count() if max_actions is None else range(max_actions)):
            if strategy.real_time:
                delay = action_started + action_index * period_s - time.monotonic()
                if delay > 0:
                    time.sleep(delay)
            cur_reset_gen = int(getattr(session, "_reset_gen", 0))
            if cur_reset_gen != seen_reset_gen:
                seen_reset_gen = cur_reset_gen
                policy._runner.run(controller.reset())
                hold_latch = None
            ctx = RunContext(
                action_index=action_index,
                observation_id=action_index,
                actions_remaining=controller.actions_remaining,
                stalled=False,
                elapsed_s=time.monotonic() - started,
            )
            # The frame is captured no earlier than this: the startup motion delay counts
            # to it, not to when the step reaches the loop thread (later on a busy host).
            observed_at = time.monotonic()
            observation = observe(ctx)
            _raise_if_awaitable(observation, "observe")
            step = policy._runner.run(
                controller.step(
                    observation,
                    instruction=instruction,
                    timeout_s=strategy.timeout_s,
                    action_index=action_index,
                    wait_for_chunk=not strategy.real_time,
                    observed_at=observed_at,
                )
            )
            resolved_action = step.action
            action_ctx = RunContext(
                action_index=action_index,
                observation_id=ctx.observation_id,
                actions_remaining=step.actions_remaining,
                stalled=step.stalled,
                elapsed_s=time.monotonic() - started,
            )
            if step.stalled:
                if first_motion:
                    execution_underruns += 1
                else:
                    startup_holds += 1
                if strategy.underrun != "repeat_last_action":
                    if hold_latch is None:
                        if controller.holds_last_command:
                            # The last command holds (RuntimeContract.hold_last_command).
                            hold_latch = step.action
                        elif (
                            read_hold_action is not None
                            and contract.hold_behavior == "current_position"
                        ):
                            fresh_action = read_hold_action(action_ctx)
                            _raise_if_awaitable(fresh_action, "read_hold_action")
                            hold_latch = _validate_hold_action(
                                fresh_action,
                                action_dim=contract.action_dim,
                            )
                        else:
                            hold_latch = step.action
                    resolved_action = hold_latch
                    policy._runner.run(
                        controller.record_act_result(
                            step.action,
                            ActResult(accepted_action=resolved_action),
                        )
                    )
            else:
                hold_latch = None
            if hooks.on_chunk is not None:
                for event in step.chunk_events:
                    hooks.on_chunk(event)
            if hooks.on_merge is not None:
                for event in step.merge_events:
                    hooks.on_merge(event)
            if hooks.on_queue_merge is not None:
                for event in step.queue_merge_events:
                    hooks.on_queue_merge(event)
            for event in step.timing_events:
                telemetry.record(event)
                if hooks.on_timing is not None:
                    hooks.on_timing(event)
            if hooks.on_action is not None:
                hooks.on_action(
                    ActionEvent(
                        action_index=action_index,
                        stalled=step.stalled,
                        actions_remaining=step.actions_remaining,
                        action=resolved_action,
                    )
                )
            dispatch_started_ns = time.monotonic_ns()
            if measured_bootstrap and strategy.real_time:
                action_started = max(
                    action_started,
                    time.monotonic() - action_index * period_s,
                )
            action_attempts += 1
            done = act(resolved_action, action_ctx)
            _raise_if_awaitable(done, "act")
            policy._runner.run(controller.record_act_result(resolved_action, done))
            completed_actions += 1
            first_motion = first_motion or not step.stalled
            if hooks.on_dispatch is not None:
                hooks.on_dispatch(
                    DispatchEvent(
                        action_index,
                        step.stalled,
                        resolved_action,
                        _accepted_action(done, resolved_action),
                        dispatch_started_ns,
                        time.monotonic_ns(),
                    )
                )
            if hooks.on_buffer is not None:
                for event in step.buffer_events:
                    hooks.on_buffer(event)
            if _sync_act_done(done):
                stop_reason = "act_callback"
                break
    except BaseException as exc:
        failure = exc
        stop_reason = (
            "interrupted"
            if isinstance(exc, (KeyboardInterrupt, asyncio.CancelledError))
            else "error"
        )
        raise
    finally:
        cleanup_error = None
        try:
            policy._runner.run_cleanup(controller.close())
        except BaseException as exc:
            cleanup_error = exc
        report_error = failure or cleanup_error
        if cleanup_error is not None and failure is None:
            stop_reason = "error"
        result = RunResult(
            actions=completed_actions,
            policy_calls=policy.runtime_stats.chunks_received - chunks_start,
            underruns=policy.runtime_stats.underruns - underruns_start,
            done=stop_reason == "act_callback",
            elapsed_s=time.monotonic() - run_started,
            max_actions=max_actions,
            stop_reason=stop_reason,
            timing=telemetry.summary(),
            model=policy.model,
            # Read defensively: building the result must never replace the run's own error.
            region=getattr(policy, "region", None),
            transport_mode=getattr(policy, "transport_mode", None),
            fallback_reason=getattr(policy, "fallback_reason", None),
            startup_holds=startup_holds,
            execution_underruns=execution_underruns,
            startup_wait_ms=startup_wait_ms,
            action_attempts=action_attempts,
            error_type=type(report_error).__name__ if report_error else None,
            loop_cleanup_error_type=type(cleanup_error).__name__ if cleanup_error else None,
        )
        policy.last_run_result = result
        publish_run_summary(
            session,
            hooks,
            result,
            preserve_error=report_error is not None,
        )
        if cleanup_error is not None and failure is None:
            raise cleanup_error
    return result


def _sync_act_done(result: ActResult | bool | None) -> bool:
    if isinstance(result, ActResult):
        return result.done
    return bool(result)


def _raise_if_awaitable(value: Any, callback_name: str) -> None:
    if inspect.isawaitable(value):
        raise TypeError(
            f"policy.run() from dreamscale.connect() requires a synchronous "
            f"{callback_name} callback; use dreamscale.aconnect() inside async "
            "applications"
        )


def _prepared_for_session(observation: Any, *, model: str, deployment: Any = None) -> Any:
    """A LIBERO observation built without ``model=`` takes the session's model here, at
    the one place every path sends from (predict, next_action, run, step, the CLI), so
    pi05-libero always gets 256 px frames and a 20-action chunk. A ``model=`` that names
    the connected model (by either name) passes; a different one raises.

    A generic ``dreamscale.robot`` observation on a catalog model with a robot helper of
    its own (the catalog's ``robot_helper``) raises here, before anything is sent: that
    model's wire wants its robot's typed state, and the server would only answer
    INVALID_OBSERVATION.

    Isaac 0.5 LIBERO reads LIBERO under its deployment's own camera keys: a LIBERO
    observation goes as ``dreamscale sim libero`` sends it (``libero.on_camera_views``)."""
    from dreamscale.libero import LiberoObservation, on_camera_views, stamped_for_model
    from dreamscale.robot import RobotObservation

    if isinstance(observation, LiberoObservation):
        if cameras := getattr(deployment, "cameras", None):
            from dreamscale.sim.benchmarks import libero_runner

            runner = libero_runner(model)
            if runner is not None and runner.deployment_camera_views:
                return on_camera_views(observation, cameras)
        return stamped_for_model(observation, model)
    if isinstance(observation, RobotObservation):
        helper = _robot_helper(model)
        if helper is not None:
            raise errors.catalog("typed_observation_required", model=model, helper=helper)
    return observation


def _robot_helper(model: str) -> str | None:
    """The SDK robot helper a catalog model reads its observation from (``dreamscale.<it>``),
    None for a model without one (deployments, LeRobot checkpoints: ``dreamscale.robot``)."""
    from dreamscale_transport import _catalog_client as catalog

    entry = catalog.entry(internal_model(model))
    return None if entry is None else entry.client.robot_helper


class _NotDetached(Exception):
    """An observation holds something ``_detached`` can't vouch for: encode it on the loop."""


_IMMUTABLE = (str, bytes, int, float, complex, bool, type(None), np.generic, enum.Enum)


def _detached(value: Any, depth: int = 0) -> Any:
    """``value`` with every numpy array it holds copied, so the encoder thread works on a
    private snapshot while the caller reuses its camera buffers for the next frame (a copy
    is a memcpy per frame). It vouches for everything it returns: arrays, immutable
    scalars, plain lists/tuples/dicts, named tuples, SimpleNamespaces, and dataclasses or
    observation objects (``to_wire``) built from those. Anything else raises
    ``_NotDetached``, and that observation is encoded on the loop as before."""
    if isinstance(value, np.ndarray):
        return value.copy()
    if isinstance(value, _IMMUTABLE):
        return value
    if depth > 6:
        raise _NotDetached(type(value).__name__)
    if type(value) in (tuple, list) or (
        isinstance(value, tuple) and getattr(value, "_make", None) is not None
    ):
        items = [_detached(item, depth + 1) for item in value]
        if all(new is old for new, old in zip(items, value, strict=True)):
            return value
        return type(value)(items) if type(value) in (tuple, list) else value._make(items)
    if type(value) is dict:
        copied = {key: _detached(item, depth + 1) for key, item in value.items()}
        return copied if any(copied[k] is not v for k, v in value.items()) else value
    if type(value) is types.SimpleNamespace:
        copied = {key: _detached(item, depth + 1) for key, item in vars(value).items()}
        changed = any(copied[k] is not v for k, v in vars(value).items())
        return types.SimpleNamespace(**copied) if changed else value
    state = getattr(value, "__dict__", None)
    if not isinstance(state, dict) or not (
        dataclasses.is_dataclass(value) or callable(getattr(type(value), "to_wire", None))
    ) or getattr(type(value), "__slots__", None):
        raise _NotDetached(type(value).__name__)
    copied = {key: _detached(item, depth + 1) for key, item in state.items()}
    if all(copied[key] is item for key, item in state.items()):
        return value
    # Built bare, not through copy.copy: a history window forwards unknown attributes to its
    # newest observation, which copy's protocol lookups would recurse through.
    try:
        clone = object.__new__(type(value))
    except TypeError as exc:  # a type that must be built through its own __new__
        raise _NotDetached(type(value).__name__) from exc
    clone.__dict__.update(copied)  # frozen dataclasses too: their fields live in __dict__
    return clone


def _hold_vector(observation: Any) -> Sequence[float]:
    """An observation's measured joints and grippers in the action layout, as the facade's
    measured hold reads them: ``hold_action``, else ``joint_positions``."""
    hold = getattr(observation, "hold_action", None)
    if hold is None:
        hold = getattr(observation, "joint_positions", None)
    if hold is None:
        raise ValueError("this observation has no measured joints to send")
    return hold


def _state_vector(observation: Any) -> Sequence[float]:
    """An observation's state as one vector: its ``state``, or, for a robot helper's observation
    that keeps its joints in fields (``yam.YamObservation``: left joints, left gripper, right
    joints, right gripper, the order ``with_vector_state`` sends), its measured hold."""
    state = getattr(observation, "state", None)
    return state if state is not None else _hold_vector(observation)


def _with_capture_time(wire_observation: Observation, observation: Any) -> Observation:
    """The caller's capture time (``capture_time_ns=`` on the observation helpers) replaces
    the moment the request was built: the server counts a late-bound prefix from it."""
    capture_time_ns = getattr(observation, "capture_time_ns", None)
    if capture_time_ns is None:
        return wire_observation
    return dataclasses.replace(
        wire_observation,
        frame=wire_observation.frame.model_copy(update={"capture_time_ns": int(capture_time_ns)}),
    )


def _with_runtime_context(
    observation: Observation,
    *,
    resolved_config: ResolvedOptimizationConfig,
    runtime_contract: RuntimeContract,
    actions_remaining: int | None = None,
    next_action_step: int | None = None,
    threshold_steps: int | None = None,
    calibration_context: dict[str, Any] | None = None,
    rtc_context: RtcRequestContext | None = None,
) -> Observation:
    queue_depth = (
        observation.frame.actions_remaining if actions_remaining is None else int(actions_remaining)
    )
    frame = observation.frame.model_copy(update={"actions_remaining": queue_depth})
    existing = frame.runtime_context
    queue: dict[str, Any] = {
        "actions_remaining": queue_depth,
        "control": resolved_config.control,
        "action_hz": float(runtime_contract.action_hz),
        "chunk_size": int(runtime_contract.chunk_size),
        "action_horizon": int(runtime_contract.chunk_size),
        "execution_horizon": runtime_contract.execution_chunk_size,
    }
    if next_action_step is not None:
        queue["next_action_step"] = int(next_action_step)
    if threshold_steps is not None:
        queue["threshold_steps"] = int(threshold_steps)
    calibration = calibration_context or {}
    if existing is None:
        runtime_context = RuntimeRequestContext(
            version=PROTOCOL_VERSION,
            resolved_config=resolved_config.to_wire(),
            calibration=calibration,
            queue=queue,
            rtc=rtc_context,
        )
    else:
        merged_queue = {**existing.queue, **queue}
        runtime_context = existing.model_copy(
            update={
                "version": PROTOCOL_VERSION,
                "resolved_config": resolved_config.to_wire(),
                "calibration": {**existing.calibration, **calibration},
                "queue": merged_queue,
                "rtc": rtc_context,
            }
        )
    return Observation(
        frame=frame.model_copy(update={"runtime_context": runtime_context}),
        camera_payloads=observation.camera_payloads,
        chunk_size=int(runtime_contract.chunk_size),
        camera_refs=observation.camera_refs,
        observation_seq=observation.observation_seq,
        raw_camera_frames=observation.raw_camera_frames,
        video_obs_meta=observation.video_obs_meta,
    )


def _ordered_obs_inflight(transport: Any) -> int:
    link = getattr(transport, "_quic", None)
    fn = getattr(link, "ordered_obs_inflight", None)
    if not callable(fn):
        fn = getattr(transport, "ordered_obs_inflight", None)
    if callable(fn):
        with suppress(Exception):
            return int(fn())
    return 0


def _cameras_video_obs_eligible(obs: Observation) -> bool:
    cameras = obs.frame.cameras
    if not 1 <= len(cameras) <= MAX_VIDEO_CAMERAS:
        return False
    dims: set[tuple[int, int]] = set()
    for cam in cameras:
        if (
            cam.encoding != "jpeg"
            or cam.frames != 1
            or cam.history_ns is not None
            or cam.width <= 0
            or cam.height <= 0
            or cam.width % 2 != 0
            or cam.height % 2 != 0
        ):
            return False
        dims.add((cam.width, cam.height))
    return len(dims) == 1


def _captured_video_obs_eligible(
    obs: Observation, captured: Mapping[str, np.ndarray]
) -> bool:
    if not _cameras_video_obs_eligible(obs):
        return False
    cameras = obs.frame.cameras
    if len(captured) != len(cameras):
        return False
    for cam in cameras:
        frame = captured.get(cam.camera_id)
        if not isinstance(frame, np.ndarray):
            return False
        if frame.dtype != np.uint8 or frame.shape != (cam.height, cam.width, 3):
            return False
    return True


def _encode_captured_jpeg(
    base_obs: Observation,
    captured: Mapping[str, np.ndarray],
    wire_image: WireImage | None,
    wire_images: Mapping[str, WireImage] | None,
) -> Observation:
    payloads: dict[str, bytes] = {}
    cameras = []
    for cam in base_obs.frame.cameras:
        rgb = captured[cam.camera_id]
        spec = (
            wire_images[cam.camera_id]
            if wire_images is not None and cam.camera_id in wire_images
            else wire_image
        )
        quality = OBS_JPEG_QUALITY if spec is None else spec.quality
        chroma = "420" if spec is None else spec.chroma
        jpg = wire.encode_jpeg(rgb, quality=quality, chroma=chroma)
        payloads[cam.camera_id] = jpg
        cameras.append(cam.model_copy(update={"encoding": "jpeg", "payload_bytes": len(jpg)}))
    return dataclasses.replace(
        base_obs,
        frame=base_obs.frame.model_copy(update={"cameras": cameras}),
        camera_payloads=payloads,
        video_obs_meta=None,
    )


def _calibration_timing_ms(result: ActionChunkResult) -> dict[str, float]:
    fields = {
        "transport_send": result.timing.transport_send_ms,
        "wait_for_chunk": result.timing.wait_for_chunk_ms,
        "server_queue": result.timing.server_queue_ms,
        "server_inference": result.timing.server_inference_ms,
        "server_total": result.timing.server_total_ms,
        "client_overhead": result.timing.client_overhead_ms,
        "quic_rtt": result.timing.quic_rtt_ms,
        "data_plane_rtt": result.timing.data_plane_rtt_ms,
        "worker_queue": result.timing.worker_queue_ms,
        "worker_preprocess": result.timing.worker_preprocess_ms,
        "worker_inference": result.timing.worker_inference_ms,
        "worker_postprocess": result.timing.worker_postprocess_ms,
    }
    return {key: float(value) for key, value in fields.items() if value is not None}


def _runtime_calibration_context(
    *,
    mode: Calibration,
    profile: NetworkCalibrationProfile | None,
) -> dict[str, Any]:
    if profile is None:
        return {}
    return {
        "mode": mode,
        "sample_count": profile.sample_count,
        "usable_sample_count": profile.usable_sample_count,
        "raw_sample_count": profile.raw_sample_count,
        "retained_sample_count": profile.retained_sample_count,
        "discarded_warmup_sample_count": profile.discarded_warmup_sample_count,
        "discarded_warmup_rtt_ms": profile.discarded_warmup_rtt_ms,
        "calibration_confidence": profile.calibration_confidence,
        "latency_health": profile.latency_health,
        "runtime_calibration_usage": profile.runtime_calibration_usage,
        "runtime_calibration_usage_label": profile.runtime_calibration_usage_label,
        "readiness": profile.readiness,
        "burst_class": profile.burst_class,
        "rtt_ms": dict(profile.rtt_ms),
        "latency_steps": dict(profile.latency_steps),
        "late_budget_steps": profile.late_budget_steps,
        "recommended_latency_steps": profile.recommended_latency_steps,
        "recommended_fixed_threshold_steps": profile.recommended_fixed_threshold_steps,
    }


def _calibration_sample_limit(calibration: Calibration) -> int:
    return {
        "off": 0,
        "fast": 16,
        "default": 64,
        "rtc_graph": 64,
        "extended": 256,
    }[calibration]


def _calibration_completion_message(
    profile: NetworkCalibrationProfile | None,
) -> str:
    if profile is None:
        return "Calibration complete: latency=unknown, confidence=none, not using calibration."
    return (
        f"Calibration complete: latency={profile.latency_health}, "
        f"confidence={profile.calibration_confidence}, "
        f"{profile.runtime_calibration_usage_label}."
    )


def _has_budget_for_calibration_sample(
    samples: Sequence[NetworkCalibrationSample],
    remaining_s: float,
) -> bool:
    if remaining_s <= 0.0:
        return False
    if not samples:
        return True
    observed_s = [
        float(sample.roundtrip_ms) / 1000.0
        for sample in samples
        if math.isfinite(float(sample.roundtrip_ms)) and float(sample.roundtrip_ms) > 0.0
    ]
    if not observed_s:
        return remaining_s >= _MIN_CALIBRATION_SAMPLE_BUDGET_S
    guard_s = max(observed_s) * _CALIBRATION_OBSERVED_RTT_GUARD_RATIO
    guard_s = max(_MIN_CALIBRATION_SAMPLE_BUDGET_S, guard_s)
    guard_s = min(_MAX_CALIBRATION_SAMPLE_BUDGET_S, guard_s)
    return remaining_s >= guard_s


def _calibration_rtc_context(
    *,
    resolved_config: ResolvedOptimizationConfig,
    contract: RuntimeContract,
    mode: Calibration,
    sample_index: int,
) -> RtcRequestContext | None:
    if (
        mode != "rtc_graph"
        or resolved_config.rtc != "on"
        or resolved_config.rtc_contract != "fixed_ratio_v1"
        or contract.action_dim is None
    ):
        return None
    profile_names = ("green", "yellow", "red")
    profile_name = profile_names[sample_index % len(profile_names)]
    return build_rtc_context_for_queue(
        config=RtcConfig(
            enabled=True,
            contract_id=resolved_config.rtc_contract or "calibrated_static",
        ),
        chunk_size=contract.chunk_size,
        action_dim=contract.action_dim,
        profile_name=profile_name,
        reference_actions=None,
    )


def _rtc_graph_warmup_contexts(
    *,
    resolved_config: ResolvedOptimizationConfig,
    contract: RuntimeContract,
    profile: NetworkCalibrationProfile,
) -> list[RtcRequestContext]:
    if (
        resolved_config.rtc != "on"
        or resolved_config.rtc_contract != "calibrated_static"
        or contract.action_dim is None
        or profile.runtime_calibration_usage != "normal"
    ):
        return []
    config = RtcConfig(enabled=True, contract_id="calibrated_static")
    profile_set = build_rtc_profile_set(
        config,
        build_rtc_estimator_state_from_calibration(
            profile,
            chunk_size=contract.chunk_size,
            action_hz=contract.action_hz,
            method_o_profile=_method_o_profile_name(resolved_config.control),
            control_mode=resolved_config.control,
        ),
    ).mark_static("network_calibration")
    contexts = [
        RtcRequestContext(
            enabled=True,
            inference_delay_steps=0,
            execution_horizon_steps=0,
            fixed_steps=0,
            modifiable_steps=0,
            new_actions=contract.chunk_size,
            prefix_attention_schedule=config.prefix_attention_schedule,
            max_guidance_weight=config.max_guidance_weight,
            reference_actions=None,
            reference_action_valid_steps=0,
            profile=None,
            contract_id=None,
        )
    ]
    seen_shapes: set[tuple[int, int, int]] = set()
    for rtc_profile in profile_set.profiles:
        shape_key = (
            int(rtc_profile.fixed_steps),
            int(rtc_profile.execution_horizon_steps),
            int(rtc_profile.new_actions),
        )
        if shape_key in seen_shapes:
            continue
        seen_shapes.add(shape_key)
        contexts.append(
            _rtc_warmup_context_for_profile(
                config=config,
                contract=contract,
                profile=rtc_profile,
                profile_set=profile_set,
            )
        )
    return contexts


def _rtc_warmup_context_for_profile(
    *,
    config: RtcConfig,
    contract: RuntimeContract,
    profile: RtcGeometryProfile,
    profile_set: RtcProfileSet,
) -> RtcRequestContext:
    action_dim = int(contract.action_dim or 0)
    reference_actions = (
        [[0.0 for _ in range(action_dim)] for _ in range(profile.execution_horizon_steps)]
        if profile.execution_horizon_steps > 0
        else None
    )
    return build_rtc_context_for_queue(
        config=config,
        chunk_size=contract.chunk_size,
        action_dim=contract.action_dim,
        profile_name=profile.name,
        reference_actions=reference_actions,
        profile_set=profile_set,
    )


def _method_o_profile_name(control: str) -> str:
    if control in {"prefer_freshness", "balanced", "prefer_robustness"}:
        return control
    return "balanced"


async def _aconnect(
    model: str,
    *,
    acceleration: Acceleration | None = "auto",
    control: RequestedControl | None = "auto",
    rtc: Rtc | None = "auto",
    calibration: RequestedCalibration | None = "auto",
    region: RegionPreference = "auto",
    provider: ProviderPreference | None = None,
    speed: SpeedPreference | None = None,
    idle_timeout: int = DEFAULT_CONNECT_IDLE_TIMEOUT_S,
    keep_warm: int = DEFAULT_PUBLIC_KEEP_WARM_S,
    startup_timeout: float | None = None,
    transport: TransportPreference = "auto",
    control_hz: int | None = None,
    deployment: str | None = None,
    checkpoint: str | None = None,
    endpoint: str | None = None,
    api_key: str | None = None,
    context: Context = "auto",
    on_progress: Callable[[str], None] | None = print,
    optimization_config: OptimizationConfig | None = None,
    steady_send: bool | int | None = None,
    **deps: Any,
) -> AsyncRemotePolicy:
    # A public name (pi0.5-bimanualyam) or the internal id; the SDK keys on the latter.
    model = internal_model(model)
    checkpoint = _resolve_deployment(
        deployment=deployment, endpoint=endpoint, checkpoint=checkpoint
    )
    if checkpoint is None:
        model, checkpoint = await _deployment_named(model, api_key, deps)
    only = deployment_only_base(model)
    if only is not None and checkpoint in (None, "base"):
        raise errors.catalog("deployment_required", base_label=only[0], base_flag=only[1])
    resolve_steady_send(steady_send)  # a bad value fails before compute is opened
    # Resolved before the session is opened so an unsupported rate fails fast
    # rather than after a cold start has already been paid for.
    resolved_control_hz = resolve_control_hz(model, control_hz)
    _validate_context(model, context)
    progress = _resolve_progress_callback(on_progress)
    resolved_config = optimization_config or OptimizationConfig(
        acceleration=acceleration,
        control=control,
        rtc=rtc,
        calibration=calibration,
    )
    # Whether another region is much closer than the deployment's: measured while the session
    # opens, said once it's ready, never waited for.
    hint = region_hint.start(checkpoint, api_key, deps.get("client_factory"))
    try:
        connection = await open_policy_connection(
            model=model,
            region=region,
            provider=provider,
            speed=speed,
            idle_timeout=idle_timeout,
            keep_warm=keep_warm,
            startup_timeout=startup_timeout,
            transport=transport,
            optimization_config=resolved_config,
            on_progress=progress,
            **({"checkpoint": checkpoint} if checkpoint is not None else {}),
            **({"api_key": api_key} if api_key is not None else {}),
            **deps,
        )
    except BaseException:
        region_hint.finish(hint, None)
        raise
    try:
        policy = AsyncRemotePolicy(
            model=model, connection=connection, control_hz=resolved_control_hz,
            context=context, deployment=checkpoint, steady_send=steady_send,
        )
        region_hint.finish(hint, progress)
        # The raw connect (CLI, canary) never calibrates at open: its request→ready ends
        # here. The facade replaces this with its own once calibration is done.
        with suppress(Exception):
            policy.record_connect()
        return policy
    except BaseException:
        region_hint.finish(hint, None)
        # The session is ready but this SDK can't run its contract: close it now rather
        # than leave it heartbeating (and billed) until the process exits.
        if not getattr(connection, "closed", False):
            connection.closed = True
            await _cleanup_connect_failure(
                client=getattr(connection, "client", None),
                session=getattr(connection, "session", None),
                transport=getattr(connection, "transport", None),
                heartbeat=getattr(connection, "heartbeat", None),
            )
        raise


async def aconnect(
    model: str,
    *,
    acceleration: Acceleration | None = "auto",
    control: RequestedControl | None = "auto",
    rtc: Rtc | None = "auto",
    calibration: RequestedCalibration | None = "auto",
    region: RegionPreference = "auto",
    region_fallback: bool | None = None,
    engine: str | None = None,  # accepted from older code, ignored (one engine)
    provider: ProviderPreference | None = None,
    speed: SpeedPreference | None = None,
    idle_timeout: int = DEFAULT_CONNECT_IDLE_TIMEOUT_S,
    keep_warm: int = DEFAULT_PUBLIC_KEEP_WARM_S,
    startup_timeout: float | None = None,
    transport: TransportPreference = "auto",
    control_hz: int | None = None,
    deployment: str | None = None,
    checkpoint: str | None = None,
    endpoint: str | None = None,
    api_key: str | None = None,
    context: Context = "auto",
    on_progress: Callable[[str], None] | None = print,
    steady_send: bool | int | None = None,
) -> AsyncRemotePolicy:
    warn_engine_ignored(engine)
    warn_provider_deprecated(provider)
    return await _aconnect(
        model,
        acceleration=acceleration,
        control=control,
        rtc=rtc,
        calibration=calibration,
        region=region,
        **({"region_fallback": region_fallback} if region_fallback is not None else {}),
        provider=provider,
        speed=speed,
        idle_timeout=idle_timeout,
        keep_warm=keep_warm,
        startup_timeout=startup_timeout,
        transport=transport,
        control_hz=control_hz,
        deployment=deployment,
        checkpoint=checkpoint,
        endpoint=endpoint,
        api_key=api_key,
        context=context,
        on_progress=on_progress,
        steady_send=steady_send,
    )


def connect(
    model: str,
    *,
    acceleration: Acceleration | None = "auto",
    control: RequestedControl | None = "auto",
    rtc: Rtc | None = "auto",
    calibration: RequestedCalibration | None = "auto",
    region: RegionPreference = "auto",
    region_fallback: bool | None = None,
    engine: str | None = None,  # accepted from older code, ignored (one engine)
    provider: ProviderPreference | None = None,
    speed: SpeedPreference | None = None,
    idle_timeout: int = DEFAULT_CONNECT_IDLE_TIMEOUT_S,
    keep_warm: int = DEFAULT_PUBLIC_KEEP_WARM_S,
    startup_timeout: float | None = None,
    transport: TransportPreference = "auto",
    control_hz: int | None = None,
    deployment: str | None = None,
    checkpoint: str | None = None,
    endpoint: str | None = None,
    api_key: str | None = None,
    context: Context = "auto",
    on_progress: Callable[[str], None] | None = print,
    steady_send: bool | int | None = None,
) -> RemotePolicy:
    warn_engine_ignored(engine)
    warn_provider_deprecated(provider)
    runner = _LoopRunner()
    try:
        # _aconnect, as aconnect would warn this caller a second time.
        async_policy = runner.run(
            _aconnect(
                model,
                acceleration=acceleration,
                control=control,
                rtc=rtc,
                calibration=calibration,
                region=region,
                **({"region_fallback": region_fallback} if region_fallback is not None else {}),
                provider=provider,
                speed=speed,
                idle_timeout=idle_timeout,
                keep_warm=keep_warm,
                startup_timeout=startup_timeout,
                transport=transport,
                control_hz=control_hz,
                deployment=deployment,
                checkpoint=checkpoint,
                endpoint=endpoint,
                api_key=api_key,
                context=context,
                on_progress=on_progress,
                steady_send=steady_send,
            )
        )
    except BaseException:
        runner.shutdown()
        raise
    return RemotePolicy(runner=runner, async_policy=async_policy)


async def _deployment_named(
    model: str, api_key: str | None, deps: dict[str, Any]
) -> tuple[str, str | None]:
    """``connect("<account>/<slug>")`` (or its ``ckpt_…`` id, or a bare slug of yours) runs
    that deployment on the model it was built on, as ``connect(<base>, deployment=...)``
    does."""
    from dreamscale.checkpoints_cmd import (
        is_deployment_ref,
        may_name_deployment,
        resolve_run_ref,
    )
    from dreamscale.config import load_config
    from dreamscale.control import ControlPlaneClient

    if not may_name_deployment(model):
        return model, None
    config = load_config()
    key = (api_key.strip() if api_key is not None else config.api_key) or None
    if key is None:
        if is_deployment_ref(model):
            raise errors.catalog("not_configured")
        return model, None
    client = deps.get("client_factory", ControlPlaneClient)(config.control_plane_url, key)
    try:
        base, deployment = await resolve_run_ref(client, model, None)
    finally:
        await client.close()
    return base or model, deployment


def _resolve_deployment(
    *, deployment: str | None, endpoint: str | None, checkpoint: str | None
) -> str | None:
    """One deployment id (or "base") from `deployment=` and its older names `endpoint=` and
    `checkpoint=`; the same value under several names is fine, different ones are not."""
    given = {
        name: value
        for name, value in (
            ("deployment", deployment), ("endpoint", endpoint), ("checkpoint", checkpoint)
        )
        if value is not None
    }
    if len(set(given.values())) > 1:
        names = " and ".join(f"{name}={value!r}" for name, value in given.items())
        raise ValueError(
            f"{names} name different deployments; pass one, as deployment= "
            "(endpoint= and checkpoint= are its older names)"
        )
    return next(iter(given.values()), None)


def _resolve_progress_callback(
    on_progress: Callable[[str], None] | None,
) -> Callable[[str], None] | None:
    if on_progress is print:
        return make_progress_printer()
    return on_progress
