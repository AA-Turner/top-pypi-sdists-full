"""RobotStream — real-time UDP client for external-control-bot.

Lifecycle::

    stream = RobotStream("192.168.1.100")
    stream.start()              # subscribe as reader (receives state)

    pose, ts = stream.get_pose()  # read-only until take_control()

    stream.take_control()       # promote to writer
    stream.send_pose(...)       # send pose commands
    stream.release_control()    # back to reader (still receives state)

    stream.stop()               # unsubscribe and disconnect

Or as a context manager (auto start/stop, caller still manages control)::

    with RobotStream("192.168.1.100") as stream:
        stream.take_control()
        stream.send_pose(CartesianPose(...))
        stream.release_control()

Note: ``start()`` only subscribes as a reader. The caller must explicitly
call ``take_control()`` before sending pose commands, and
``release_control()`` when done.

Cameras come over a separate TCP connection, opened the first time they are
used. The robot's REST API lists them, so pass its API token::

    with RobotStream("192.168.1.100", token=API_TOKEN) as stream:
        wrist = stream.subscribe_camera("wrist_camera", depth=True)
        frame = wrist.get_frame()                  # frame.color, frame.depth

Frame timestamps are on the same clock as the ``ts`` that ``on_pose`` and
``on_joints`` report.
"""

import contextlib
import logging
import socket
import threading
import time
from typing import Callable, Dict, List, Optional, Tuple, Union

from ._proto.external_control_pb2 import (  # type: ignore[attr-defined]
    Diagnostic,
    Fault,
)
from .camera_stream import Camera, CameraStream, CameraSubscription
from .protocol import (
    ForceTorqueSample,
    MotionStatus,
    decode_server_message,
    encode_gripper_command,
    encode_heartbeat,
    encode_joint_command,
    encode_pose_command,
    encode_release_control,
    encode_subscribe,
    encode_take_control,
    encode_unsubscribe,
)
from .types import CartesianPose, CartesianTwist, JointState

logger = logging.getLogger(__name__)

_PORT = 30100
_RECV_TIMEOUT = 0.1  # seconds — poll interval for recv thread
_GET_TIMEOUT = 5.0  # default blocking-get timeout
_HEARTBEAT_INTERVAL = 2.0  # seconds — must be < server's 5 s eviction timeout
_SUBSCRIBE_RETRY_INTERVAL = 1.0  # seconds — rate-limit subscribe retries


class RobotStream:
    """UDP streaming client that talks to external-control-bot.

    Args:
        host: IP address of the robot running external-control-bot.
    """

    def __init__(
        self,
        host: str,
        token: Optional[str] = None,
        force_torque_sensor_id: Optional[str] = None,
    ) -> None:
        """
        Args:
            host: IP address of the robot running external-control-bot.
            token: API token for the robot's REST API, which lists the cameras.
                Only needed for cameras.
            force_torque_sensor_id: The force/torque sensor whose readings
                ``on_force_torque`` and ``get_force_torque`` report:
                ``"builtin-force-torque"`` or a sensor's equipment id, as
                ``GET /api/v1/equipment/force-torque-sensors`` lists them.
                ``None`` reads the robot's default: the external sensor if
                there is one, otherwise built-in force sensing. An id the robot
                does not have reads as no reading, and so does any id on a
                robot whose software predates the choice.
        """
        self._host = host
        self._token = token
        self._force_torque_sensor_id = force_torque_sensor_id
        self._sock: Optional[socket.socket] = None
        self._running = False
        self._recv_thread: Optional[threading.Thread] = None
        self._generation = 0  # incremented on each start(); recv loop exits if stale

        self._pose_cond = threading.Condition()
        self._joints_cond = threading.Condition()
        self._gripper_cond = threading.Condition()
        self._force_torque_cond = threading.Condition()
        self._pose_seq = 0
        self._joints_seq = 0
        self._gripper_seq = 0
        self._force_torque_seq = 0

        self._latest_pose: Optional[Tuple[CartesianPose, float]] = None
        self._latest_joints: Optional[Tuple[JointState, float]] = None
        self._latest_gripper: Optional[Tuple[float, float]] = None
        self._latest_force_torque: "Optional[ForceTorqueSample]" = None
        self._latest_motion_status: "Optional[MotionStatus]" = None
        self._last_force_torque_ms: Optional[int] = None

        self._pose_callbacks: List[Callable] = []
        self._joints_callbacks: List[Callable] = []
        self._gripper_callbacks: List[Callable] = []
        self._force_torque_callbacks: List[Callable] = []
        self._fault_callbacks: List[Callable] = []
        self._diagnostic_callbacks: List[Callable] = []
        self._control_lost_callbacks: List[Callable] = []

        # The robot's current fault, or None for "no fault" — a real value, not a
        # missing one. Level-triggered: every broadcast carries it, so this
        # self-heals after a dropped packet.
        self._current_fault: Optional[Fault] = None
        # The code the last on_fault fired for, so on_fault is rising-edge.
        self._last_fault_code: Optional[int] = None
        # Diagnostic.seq of the last delivered diagnostic, and how many the gaps
        # imply were lost between the robot and here.
        self._last_diagnostic_seq: Optional[int] = None
        self._diagnostic_seq_gaps = 0
        self._dropped_diagnostics = 0
        self._last_record_time: Optional[float] = None

        self._last_send_time = 0.0  # monotonic; heartbeat sent when idle too long

        # Control response synchronization: take_control / release_control
        # block until the server replies with a ControlResponse.
        self._ctrl_cond = threading.Condition()
        self._ctrl_response: Optional[Tuple[bool, str]] = None
        # How many take_control / release_control calls are waiting for their
        # reply. A ControlResponse that arrives with none waiting answers no
        # request.
        self._ctrl_pending = 0
        # Whether this stream believes it holds write access, and the reason the
        # server gave when it last revoked it. Guarded by _ctrl_cond.
        self._has_control = False
        self._control_lost_reason: Optional[str] = None

        # Set when a state broadcast arrives. The server broadcasts state only
        # to its readers list, so this is the proof that our fire-and-forget
        # Subscribe was registered — take_control() waits on it, since a
        # TakeControl that overtakes the Subscribe is rejected "not subscribed".
        self._state_seen = threading.Event()

        self._camera_lock = threading.Lock()
        self._camera_stream: Optional[CameraStream] = None

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    def __enter__(self) -> "RobotStream":
        self.start()
        return self

    def __exit__(self, *_) -> None:
        self.stop()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Open the UDP socket and start the background receive thread."""
        if self._running:
            return
        # Reset per-session state so a stop→start cycle is clean.
        # Note: do NOT reset _pose_seq/_joints_seq — they must increase
        # monotonically so that stop() notifications aren't lost if start()
        # races with a getter blocked in wait_for().
        with self._pose_cond:
            self._latest_pose = None
        with self._joints_cond:
            self._latest_joints = None
        with self._gripper_cond:
            self._latest_gripper = None
        with self._force_torque_cond:
            self._latest_force_torque = None
            self._last_force_torque_ms = None
        # Records are per-session: a fault the previous session saw says nothing
        # about this one, and the robot re-sends the current one within 200 ms.
        self._current_fault = None
        self._last_fault_code = None
        self._last_diagnostic_seq = None
        self._diagnostic_seq_gaps = 0
        self._dropped_diagnostics = 0
        self._last_record_time = None
        self._state_seen.clear()
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.settimeout(_RECV_TIMEOUT)
        # Bind to a random local port so the server can reply to us.
        self._sock.bind(("", 0))
        self._running = True
        self._generation += 1
        gen = self._generation
        self._recv_thread = threading.Thread(
            target=self._recv_loop, args=(gen,), daemon=True, name="robot-stream-recv"
        )
        self._recv_thread.start()

    def stop(self) -> None:
        """Stop the receive thread and close the socket."""
        # Notify the server we're done so it stops sending to our address.
        # Unsubscribe also releases control if the client is the active writer.
        if self._running and self._sock is not None:
            # Suppress AttributeError in case recv loop concurrently nulls _sock.
            with contextlib.suppress(OSError, AttributeError):
                self._sock.sendto(encode_unsubscribe(), (self._host, _PORT))
        self._running = False
        # Wake any threads blocked in get_pose() / get_joints() / take_control().
        with self._pose_cond:
            self._pose_seq += 1
            self._pose_cond.notify_all()
        with self._joints_cond:
            self._joints_seq += 1
            self._joints_cond.notify_all()
        with self._ctrl_cond:
            # Unsubscribe gives up control along with the subscription.
            self._has_control = False
            self._ctrl_cond.notify_all()
        # Without a bump here the per-quantity getters sleep out their whole
        # timeout instead of reporting the stop.
        with self._gripper_cond:
            self._gripper_seq += 1
            self._gripper_cond.notify_all()
        with self._force_torque_cond:
            self._force_torque_seq += 1
            self._force_torque_cond.notify_all()
        # Unblock a take_control() parked on the subscription wait; the
        # _running checks downstream surface the stop.
        self._state_seen.set()
        if self._recv_thread is not None:
            # Skip join if called from the recv thread itself (e.g. from a callback).
            if threading.current_thread() is not self._recv_thread:
                self._recv_thread.join(timeout=2.0)
            self._recv_thread = None
        if self._sock is not None:
            self._sock.close()
            self._sock = None
        with self._camera_lock:
            cameras, self._camera_stream = self._camera_stream, None
        if cameras is not None:
            cameras.stop()

    def is_running(self) -> bool:
        """True while the receive loop is live.

        Goes false once ``stop()`` is called or the recv loop exits on an
        unrecoverable socket error. Public accessor so callers don't reach into
        the private ``_running`` flag.
        """
        return self._running

    @property
    def motion_status(self) -> "Optional[MotionStatus]":
        """Self-collision and scene-zone status from the latest frame.

        The zones are the ones saved on the robot in Settings > Scene zones,
        by name. Empty zones while no motion that checks them runs, such as
        between streams. ``None`` when the latest state frame carried none:
        the motion controller stopped reporting, or a robot that does not send
        it.
        """
        return self._latest_motion_status

    @property
    def has_control(self) -> bool:
        """True while this stream believes it holds write access.

        Set when ``take_control()`` returns. Cleared by ``release_control()``,
        when the stream stops (``stop()`` or a socket error), and when the
        server revokes control (see :meth:`on_control_lost`). This is the
        client's belief, not a query: a server that simply stops talking to us
        revokes nothing.
        """
        return self._has_control

    @property
    def control_lost_reason(self) -> Optional[str]:
        """The server's reason for the last revocation, or ``None``.

        ``None`` until the server revokes control, and again after the next
        ``take_control()`` returns.
        """
        return self._control_lost_reason

    # ------------------------------------------------------------------
    # Send
    # ------------------------------------------------------------------

    def send_pose(
        self,
        pose: CartesianPose,
        timestamp_us: int = 0,
        twist: "Optional[CartesianTwist]" = None,
    ) -> None:
        """Send a pose command to the robot.

        In the robot's default configuration ``pose`` is the target pose of the
        flange in the robot base frame — the same frame and point as
        ``get_pose``, so a client can stream what it reads.

        Pass ``twist`` (linear m/s, angular rad/s, along the axes the pose is
        expressed in) to
        have the robot advance the target at that velocity between poses, which
        keeps motion smooth when streaming below the control rate. Leave it out
        and the robot holds each pose until the next arrives, as it always has.

        Twists only reach the arm on the robot's trajectory-controller
        streaming path, which is not enabled by default; contact Standard Bots
        engineering to enable it for your robot. On that path a twist that is
        not finite is refused rather than defaulted, so the setpoint is dropped.
        Otherwise the twist is ignored entirely and the pose is still applied.
        See ``PoseCommand.twist`` in external_control.proto.
        """
        if not self._running or self._sock is None:
            raise RuntimeError("RobotStream is not started")
        data = encode_pose_command(pose, timestamp_us, twist)
        self._sock.sendto(data, (self._host, _PORT))
        self._last_send_time = time.monotonic()

    def send_joints(
        self,
        positions: list[float],
        timestamp_us: int = 0,
        velocities: "Optional[list[float]]" = None,
    ) -> None:
        """Send a joint-space setpoint (one position per joint, j1..jN).

        Pass ``velocities`` (one per position) to have the robot advance the
        target at that velocity between setpoints, which keeps motion smooth when
        streaming below the control rate. Leave it out and the robot holds each
        setpoint until the next arrives, as it always has.

        Velocities only reach the arm on the robot's trajectory-controller
        streaming path, which is not enabled by default; contact Standard Bots
        engineering to enable it for your robot. On that path a malformed
        velocity (count mismatched to ``positions``, or non-finite) is refused
        rather than defaulted, so the setpoint is dropped. Otherwise the velocity
        is ignored entirely and the positions are still applied. See
        ``JointCommand.velocity`` in external_control.proto.
        """
        if not self._running or self._sock is None:
            raise RuntimeError("RobotStream is not started")
        data = encode_joint_command(positions, timestamp_us, velocities)
        self._sock.sendto(data, (self._host, _PORT))
        self._last_send_time = time.monotonic()

    def send_gripper(
        self, position: float, velocity: float = 0.0, timestamp_us: int = 0
    ) -> None:
        """Send a normalized gripper setpoint ([0,1]; velocity 0 = default)."""
        if not self._running or self._sock is None:
            raise RuntimeError("RobotStream is not started")
        data = encode_gripper_command(position, velocity, timestamp_us)
        self._sock.sendto(data, (self._host, _PORT))
        self._last_send_time = time.monotonic()

    def release_control(self) -> None:
        """Relinquish write access while remaining subscribed as a reader.

        After this call the client continues to receive pose and joint
        state broadcasts but can no longer send pose commands until
        ``take_control()`` is called again.
        """
        if not self._running or self._sock is None:
            logger.warning("release_control called but stream is not running")
            return
        # Cleared whatever the reply says: a rejection means the server did not
        # count us as its writer either.
        with self._ctrl_cond:
            self._has_control = False
        try:
            self._wait_for_control_response(encode_release_control(), "ReleaseControl")
        except RuntimeError as exc:
            if "no response from server" in str(exc):
                logger.warning(
                    "ReleaseControl: no ControlResponse from server (older server?), "
                    "proceeding without acknowledgment"
                )
            else:
                raise

    def take_control(self, timeout: float = 2.0) -> None:
        """Request exclusive write access (must already be subscribed).

        Subscribe is a fire-and-forget UDP datagram, so a TakeControl sent
        right after ``start()`` can overtake it and be rejected with
        "not subscribed". This first blocks until a state broadcast proves
        the server registered us as a reader (the server broadcasts only to
        its readers list); if no broadcast arrives within *timeout* (server
        down, or an older server), the request is sent anyway.

        If the server supports ``ControlResponse``, this then blocks until
        the server acknowledges the request and raises ``RuntimeError`` on
        rejection — retrying once after a re-subscribe if the rejection is
        "not subscribed" (the registration lapsed, e.g. server-side
        eviction).  If the server does not respond within *timeout*
        seconds (e.g. older server without ``ControlResponse`` support),
        the request is assumed to have succeeded (fire-and-forget
        fallback for backward compatibility).

        On return :attr:`has_control` is True — on the fallback too, where
        holding control is assumed along with the success. An older server
        never revokes, so there it stays True until ``release_control()`` or
        ``stop()``.

        Args:
            timeout: seconds to wait for the subscription confirmation, and
                again for the server response.
        """
        if not self._running or self._sock is None:
            raise RuntimeError("RobotStream is not started")
        if not self._state_seen.wait(timeout):
            logger.warning(
                "TakeControl: no state broadcast received yet — subscription "
                "unconfirmed (server down or older server?); sending anyway"
            )
        if not self._running:
            raise RuntimeError("RobotStream was stopped")
        logger.info("Requesting TakeControl from server")
        try:
            self._wait_for_control_response(
                encode_take_control(), "TakeControl", timeout, grants_control=True
            )
        except RuntimeError as exc:
            if "no response from server" in str(exc):
                logger.warning(
                    "TakeControl: no ControlResponse from server (older server?), "
                    "proceeding without acknowledgment"
                )
                with self._ctrl_cond:
                    # A stop() that landed after the timeout already gave
                    # control up; do not claim it back.
                    if self._running:
                        self._has_control = True
                        self._control_lost_reason = None
            elif "not subscribed" in str(exc):
                # The registration lapsed between the broadcast and the
                # request. Re-subscribe, wait for the next broadcast, and
                # retry once; a second rejection propagates.
                logger.warning(
                    "TakeControl rejected as not-subscribed; re-subscribing "
                    "and retrying once"
                )
                self._state_seen.clear()
                self._send_subscribe()
                self._state_seen.wait(timeout)
                self._wait_for_control_response(
                    encode_take_control(), "TakeControl", timeout, grants_control=True
                )
            else:
                raise

    def _wait_for_control_response(
        self,
        data: bytes,
        label: str,
        timeout: float = 2.0,
        grants_control: bool = False,
    ) -> None:
        """Send a control message and block until the server responds.

        With ``grants_control``, a successful reply marks the stream as holding
        control in the same critical section that retires the request, so a
        revocation arriving right behind the reply is not ignored.
        """
        with self._ctrl_cond:
            self._ctrl_response = None
            try:
                if self._sock is not None:
                    self._sock.sendto(data, (self._host, _PORT))
                    self._last_send_time = time.monotonic()
            except OSError as exc:
                raise RuntimeError(f"Failed to send {label}: {exc}") from exc

            self._ctrl_pending += 1
            try:
                replied = self._ctrl_cond.wait_for(
                    lambda: self._ctrl_response is not None or not self._running,
                    timeout,
                )
            finally:
                self._ctrl_pending -= 1
            if not replied:
                raise RuntimeError(
                    f"{label} timed out — no response from server within {timeout}s"
                )
            if not self._running:
                raise RuntimeError("RobotStream was stopped")
            assert self._ctrl_response is not None
            success, reason = self._ctrl_response
            self._ctrl_response = None
            if success and grants_control:
                self._has_control = True
                self._control_lost_reason = None
            elif grants_control:
                # The server refused to make us its writer, so whatever we held
                # before, it does not count us as one now.
                self._has_control = False
        if not success:
            raise RuntimeError(f"{label} rejected by server: {reason}")

    # ------------------------------------------------------------------
    # Cameras
    # ------------------------------------------------------------------

    @property
    def cameras(self) -> Dict[str, Camera]:
        """The robot's cameras by name."""
        return self.camera_stream().cameras

    def camera_stream(self) -> CameraStream:
        """The camera connection, opened on first use and closed by ``stop()``."""
        with self._camera_lock:
            if self._camera_stream is None or not self._camera_stream.is_running():
                if self._camera_stream is not None:
                    self._camera_stream.stop()
                cameras = CameraStream(self._host, token=self._token)
                cameras.start()
                self._camera_stream = cameras
            return self._camera_stream

    def subscribe_camera(
        self, camera: Union[str, Camera], **kwargs
    ) -> CameraSubscription:
        """Start receiving frames from one camera. Takes the arguments of
        :meth:`CameraStream.subscribe_camera`."""
        return self.camera_stream().subscribe_camera(camera, **kwargs)

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------

    def on_pose(self, callback: "Callable[[CartesianPose, float], None]") -> None:
        """Register a callback invoked on every received pose update."""
        self._pose_callbacks.append(callback)

    def on_joints(self, callback: "Callable[[JointState, float], None]") -> None:
        """Register a callback invoked on every received joint state update."""
        self._joints_callbacks.append(callback)

    def on_gripper(self, callback: "Callable[[float, float], None]") -> None:
        """Register a callback invoked on every gripper update: (position, ts_us)."""
        self._gripper_callbacks.append(callback)

    def on_force_torque(self, callback: "Callable[[ForceTorqueSample], None]") -> None:
        """Register a callback invoked once per force/torque reading.

        A reading rides every frame until a newer one replaces it, so this fires
        once per new reading rather than once per frame. Takes one argument where the
        others take two: the sample carries its own ``timestamp_ms``. Not called
        for frames with no reading, which is how absence of a sensor, a
        disconnect and staleness all present.
        """
        self._force_torque_callbacks.append(callback)

    def on_fault(self, callback: "Callable[[Fault], None]") -> None:
        """Register a callback invoked once per newly-active fault code.

        Rising-edge: it fires when ``current_fault`` goes from absent, or from a
        different code, to this one — not on every broadcast.

        Read the caveat, because it is not edge-complete. ``current_fault`` is a
        level-triggered field on a *sampled* channel, so this is edge *detection
        over sampling*, not an event feed:

        * Broadcasts are produced only when robot state arrives. If that stream
          stalls — the failure most correlated with a fault — no frame arrives and
          this never fires.
        * A → B → A inside one broadcast interval delivers one frame, and this
          fires once, for B or for A depending on which frame you got.

        What you can rely on is :attr:`current_fault`: it is the robot's current
        state and it self-heals after a dropped packet. If you need "did anything
        go wrong", poll that; if you want to log transitions, use this.
        """
        self._fault_callbacks.append(callback)

    def on_diagnostic(self, callback: "Callable[[Diagnostic], None]") -> None:
        """Register a callback invoked once per delivered diagnostic.

        Diagnostics are edge events and are never repeated, so a lost datagram
        loses the diagnostic. Each carries a ``seq`` from the producer, and gaps
        are counted in :attr:`diagnostic_seq_gaps` — but read that attribute's
        docstring before treating a gap as loss, because aggregation at the
        robot produces gaps in a perfectly healthy stream. Diagnostics the robot
        dropped because a frame was full are reported directly, in
        :attr:`dropped_diagnostics_at_robot`.
        """
        self._diagnostic_callbacks.append(callback)

    def on_control_lost(self, callback: "Callable[[str], None]") -> None:
        """Register a callback invoked when the server revokes control: (reason).

        The server takes write access away — for example when the
        external-control session ends — by sending a ``ControlResponse``
        rejection that answers no request. This fires once for it, and only
        while :attr:`has_control` is True. The reply to your own
        ``take_control()`` / ``release_control()`` never fires it; those raise
        as they always have. A rejection that arrives after its own request
        already timed out is indistinguishable from a revocation, and is
        reported as one.

        After it fires, commands you send are dropped by the server without an
        error (``send_*`` does not raise); call ``take_control()`` again once a
        new session is running. The reason is text for logs, not a code to
        branch on.

        The revocation is one UDP datagram, sent once: if it is lost this does
        not fire and :attr:`has_control` stays True.

        Runs on the receive thread, and its exceptions are logged and
        contained. Do not call ``take_control()`` from it: the reply that call
        waits for is delivered by this same thread.
        """
        self._control_lost_callbacks.append(callback)

    # ------------------------------------------------------------------
    # Records
    # ------------------------------------------------------------------

    @property
    def current_fault(self) -> Optional[Fault]:
        """The robot's current fault as of the last state broadcast.

        A level-triggered snapshot: carried on every state broadcast, so it
        self-heals after a dropped packet.

        ``None`` means "no fault **in the last broadcast we received**", which
        is not the same as "no fault". Before the first broadcast arrives, and
        while broadcasts have stopped, this also reads ``None``:
        :meth:`is_running` stays true from ``start()`` onward and through recv
        timeouts, so it cannot tell those apart. Use
        :attr:`seconds_since_last_record` to distinguish a clear robot from one
        you have not heard from.
        """
        return self._current_fault

    @property
    def seconds_since_last_record(self) -> Optional[float]:
        """Age of the record snapshot, or ``None`` if none has arrived yet.

        ``None`` means :attr:`current_fault` is unknown rather than clear. A
        large value means the same: the last thing we heard is stale. There is
        no fixed threshold here on purpose — what counts as stale depends on the
        robot's broadcast rate, which is driven by arm state rather than a timer.
        """
        if self._last_record_time is None:
            return None

        return time.monotonic() - self._last_record_time

    @property
    def diagnostic_seq_gaps(self) -> int:
        """Diagnostics the producer numbered but this client never saw.

        Counted from gaps in ``Diagnostic.seq``. **This is not a transit-loss
        counter**, and it is deliberately not named one. ``seq`` is the raw
        event sequence from the trajectory controller, and botman aggregates
        repeated events while carrying the latest raw ``seq`` through, so a
        perfectly healthy stream jumps — 1, then 620, then 1608. Frame
        truncation at the robot adds gaps too, and those are already counted by
        :attr:`dropped_diagnostics_at_robot`, so the two overlap.

        What a non-zero value does tell you: records exist that you did not
        receive individually. Use :attr:`Diagnostic.total` for an exact
        occurrence count per code. A transit-only counter needs a sequence
        assigned after aggregation and truncation, which the wire does not
        carry today.
        """
        return self._diagnostic_seq_gaps

    @property
    def dropped_diagnostics_at_robot(self) -> int:
        """Diagnostics the robot dropped because a broadcast frame was full.

        Cumulative, and reported by the robot itself rather than inferred.
        Overlaps :attr:`diagnostic_seq_gaps`, which also sees these as gaps.
        """
        return self._dropped_diagnostics

    # ------------------------------------------------------------------
    # Blocking getters
    # ------------------------------------------------------------------

    def get_pose(self, timeout: float = _GET_TIMEOUT) -> Tuple[CartesianPose, float]:
        """Block until the next pose arrives and return (pose, timestamp_us)."""
        with self._pose_cond:
            if not self._running:
                raise RuntimeError("RobotStream is not running")
            seq = self._pose_seq
            if not self._pose_cond.wait_for(lambda: self._pose_seq != seq, timeout):
                raise TimeoutError("Timed out waiting for pose from robot")
            if not self._running:
                raise RuntimeError("RobotStream was stopped while waiting for pose")
            if self._latest_pose is None:
                raise RuntimeError("RobotStream was restarted while waiting for pose")
            return self._latest_pose

    def get_joints(self, timeout: float = _GET_TIMEOUT) -> Tuple[JointState, float]:
        """Block until the next joint state arrives and return (joints, timestamp_us)."""
        with self._joints_cond:
            if not self._running:
                raise RuntimeError("RobotStream is not running")
            seq = self._joints_seq
            if not self._joints_cond.wait_for(lambda: self._joints_seq != seq, timeout):
                raise TimeoutError("Timed out waiting for joint state from robot")
            if not self._running:
                raise RuntimeError("RobotStream was stopped while waiting for joints")
            if self._latest_joints is None:
                raise RuntimeError("RobotStream was restarted while waiting for joints")
            return self._latest_joints

    def get_gripper(self, timeout: float = _GET_TIMEOUT) -> Tuple[float, float]:
        """Block until the next gripper update arrives, return (position, ts_us)."""
        with self._gripper_cond:
            if not self._running:
                raise RuntimeError("RobotStream is not running")
            seq = self._gripper_seq
            if not self._gripper_cond.wait_for(
                lambda: self._gripper_seq != seq, timeout
            ):
                raise TimeoutError("Timed out waiting for gripper state from robot")
            if not self._running:
                raise RuntimeError("RobotStream was stopped while waiting for gripper")
            if self._latest_gripper is None:
                raise RuntimeError(
                    "RobotStream was restarted while waiting for gripper"
                )
            return self._latest_gripper

    def get_force_torque(self, timeout: float = _GET_TIMEOUT) -> "ForceTorqueSample":
        """Block until the next force/torque reading arrives and return it.

        Times out when there is no live reading to wait for: no sensor, an
        unreachable one, or stale readings are the same absence on the wire.
        """
        with self._force_torque_cond:
            if not self._running:
                raise RuntimeError("RobotStream is not running")
            seq = self._force_torque_seq
            if not self._force_torque_cond.wait_for(
                lambda: self._force_torque_seq != seq, timeout
            ):
                raise TimeoutError(
                    "Timed out waiting for force/torque state from robot"
                )
            if not self._running:
                raise RuntimeError(
                    "RobotStream was stopped while waiting for force/torque"
                )
            if self._latest_force_torque is None:
                raise RuntimeError(
                    "RobotStream was restarted while waiting for force/torque"
                )
            return self._latest_force_torque

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _send_subscribe(self) -> None:
        """Send a Subscribe message to register as a reader.

        The server requires a Subscribe before TakeControl — the client
        must be in the readers list before it can promote to writer.
        """
        try:
            if self._sock is not None:
                self._sock.sendto(
                    encode_subscribe(self._force_torque_sensor_id),
                    (self._host, _PORT),
                )
        except OSError:
            pass

    def _send_heartbeat(self) -> None:
        """Send a Heartbeat to keep the server subscription alive."""
        try:
            if self._sock is not None:
                self._sock.sendto(encode_heartbeat(), (self._host, _PORT))
                self._last_send_time = time.monotonic()
        except OSError:
            pass

    def _handle_records(self, decoded) -> None:
        """Update the record state from one decoded **state broadcast**.

        Only state broadcasts carry records. `sendControlResponse` builds a
        `ServerMessage` holding nothing but `control_response`, so treating one
        as a record frame would read its absent `current_fault` as "cleared",
        drop the latch, and make the very next broadcast re-fire `on_fault` for
        a fault that never went away. The caller gates on the frame carrying
        pose, joints or gripper.

        Runs on the recv thread. Callbacks are invoked here and their exceptions
        are contained: a client's logging bug must not kill the stream.
        """
        self._last_record_time = time.monotonic()

        fault = getattr(decoded, "current_fault", None)
        self._current_fault = fault

        if fault is None:
            # Cleared. Re-arm so the same code firing again is a new edge.
            self._last_fault_code = None
        elif fault.code != self._last_fault_code:
            self._last_fault_code = fault.code
            for cb in self._fault_callbacks:
                try:
                    cb(fault)
                except Exception:
                    logger.exception("Exception in fault callback %s", cb)

        self._dropped_diagnostics = max(
            self._dropped_diagnostics, getattr(decoded, "dropped_diagnostics", 0)
        )

        for diagnostic in getattr(decoded, "diagnostics", ()):
            # A gap means the producer numbered records this client never saw
            # individually. It is NOT transit loss — see diagnostic_seq_gaps for
            # why. A producer restart shows up as a backwards step rather than a
            # gap, and is not counted, because nothing went missing.
            if (
                self._last_diagnostic_seq is not None
                and diagnostic.seq > self._last_diagnostic_seq + 1
            ):
                self._diagnostic_seq_gaps += (
                    diagnostic.seq - self._last_diagnostic_seq - 1
                )
            self._last_diagnostic_seq = diagnostic.seq

            for cb in self._diagnostic_callbacks:
                try:
                    cb(diagnostic)
                except Exception:
                    logger.exception("Exception in diagnostic callback %s", cb)

    def _recv_loop(self, gen: int) -> None:
        last_subscribe_time = 0.0
        while self._running and self._generation == gen:
            if not self._state_seen.is_set():
                # Retry Subscribe until a state broadcast proves the server
                # registered us as a reader. Only broadcasts count: a
                # ControlResponse (e.g. a "not subscribed" rejection) proves
                # nothing about the readers list and must not stop the
                # retries.  Rate-limit to avoid flooding on unreachable
                # hosts; the server handles duplicate Subscribes
                # idempotently.
                now = time.monotonic()
                if now - last_subscribe_time >= _SUBSCRIBE_RETRY_INTERVAL:
                    self._send_subscribe()
                    last_subscribe_time = now
                    self._last_send_time = now

            # Keep the server subscription alive when the caller isn't
            # actively sending PoseCommands (e.g. between Mirai episodes).
            # The server evicts clients after 5 s of silence.
            if time.monotonic() - self._last_send_time >= _HEARTBEAT_INTERVAL:
                self._send_heartbeat()

            if self._sock is None:
                break
            try:
                data, _ = self._sock.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError as exc:
                if self._running:
                    logger.warning("recv loop exiting due to socket error: %s", exc)
                    self._running = False
                    # Close the socket so the FD isn't leaked.
                    if self._sock is not None:
                        with contextlib.suppress(OSError):
                            self._sock.close()
                        self._sock = None
                    # Wake any threads blocked in get_pose() / get_joints() / take_control().
                    with self._pose_cond:
                        self._pose_seq += 1
                        self._pose_cond.notify_all()
                    with self._joints_cond:
                        self._joints_seq += 1
                        self._joints_cond.notify_all()
                    with self._ctrl_cond:
                        self._has_control = False
                        self._ctrl_cond.notify_all()
                    with self._gripper_cond:
                        self._gripper_seq += 1
                        self._gripper_cond.notify_all()
                    with self._force_torque_cond:
                        self._force_torque_seq += 1
                        self._force_torque_cond.notify_all()
                    self._state_seen.set()
                break

            result = decode_server_message(data)
            if result is None:
                continue

            (
                pose,
                joints,
                timestamp_us,
                has_pose,
                has_joints,
                control_response,
                has_gripper,
                gripper_position,
            ) = result[:8]
            ts = float(timestamp_us)

            # Records ride the carrier frame, which always serializes the full
            # snapshot — so only a state broadcast can carry them. A
            # control-response-only reply must not be read as "fault cleared".
            is_state_broadcast = has_pose or has_joints or has_gripper

            if is_state_broadcast:
                self._handle_records(result)

            # Deliver ControlResponse to the thread blocked in
            # take_control() / release_control(). With none waiting, a
            # rejection is the server revoking the control we held.
            if control_response is not None:
                revoked = False
                with self._ctrl_cond:
                    if self._ctrl_pending > 0:
                        self._ctrl_response = control_response
                        self._ctrl_cond.notify_all()
                    elif not control_response[0] and self._has_control:
                        self._has_control = False
                        self._control_lost_reason = control_response[1]
                        revoked = True
                if revoked:
                    logger.warning("Control revoked by server: %s", control_response[1])
                    for cb in self._control_lost_callbacks:
                        try:
                            cb(control_response[1])
                        except Exception:
                            logger.exception(
                                "Exception in control-lost callback %s", cb
                            )
                # A control response may also carry pose/joints — fall through.

            # State broadcasts go only to registered readers — this is the
            # subscription confirmation take_control() waits on.
            if is_state_broadcast:
                self._state_seen.set()

            if has_pose:
                with self._pose_cond:
                    self._latest_pose = (pose, ts)
                    self._pose_seq += 1
                    self._pose_cond.notify_all()
                for cb in self._pose_callbacks:
                    try:
                        cb(pose, ts)
                    except Exception:
                        logger.exception("Exception in pose callback %s", cb)

            if has_joints:
                with self._joints_cond:
                    self._latest_joints = (joints, ts)
                    self._joints_seq += 1
                    self._joints_cond.notify_all()
                for cb in self._joints_callbacks:
                    try:
                        cb(joints, ts)
                    except Exception:
                        logger.exception("Exception in joints callback %s", cb)

            if has_gripper:
                with self._gripper_cond:
                    self._latest_gripper = (gripper_position, ts)
                    self._gripper_seq += 1
                    self._gripper_cond.notify_all()
                for cb in self._gripper_callbacks:
                    try:
                        cb(gripper_position, ts)
                    except Exception:
                        logger.exception("Exception in gripper callback %s", cb)

            # Set or cleared by every state frame: a robot that stops measuring
            # stops sending it, and an old reading would claim a zone is still
            # clear. A control reply carries no state, so it leaves it be.
            if is_state_broadcast:
                self._latest_motion_status = result.motion_status

            force_torque = result.force_torque
            # A robot that predates the sensor choice ignores it and streams its
            # one sensor with no sensor_id, which is not the sensor asked for.
            if (
                force_torque is not None
                and self._force_torque_sensor_id
                and force_torque.sensor_id != self._force_torque_sensor_id
            ):
                force_torque = None
            fresh = False
            if force_torque is not None:
                with self._force_torque_cond:
                    # A reading rides every frame until a newer one replaces it.
                    fresh = force_torque.timestamp_ms != self._last_force_torque_ms
                    if fresh:
                        self._last_force_torque_ms = force_torque.timestamp_ms
                        self._latest_force_torque = force_torque
                        self._force_torque_seq += 1
                        self._force_torque_cond.notify_all()
            if fresh:
                for cb in self._force_torque_callbacks:
                    try:
                        cb(force_torque)
                    except Exception:
                        logger.exception("Exception in force/torque callback %s", cb)
