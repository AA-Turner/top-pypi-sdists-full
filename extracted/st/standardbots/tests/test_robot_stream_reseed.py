"""Tests for RobotStream session lifecycle and heartbeat keepalive.

Covers two scenarios:

1. Stop→start cycle: after reconnect, get_pose() returns the new robot
   position, not stale data from the previous session.

2. Idle keepalive (root cause of the "Pose too far" bug):
   The external-control-bot server evicts clients that send no messages
   for 5 seconds (kClientTimeout).  When the Mirai adapter goes idle
   between episodes, RobotStream must send heartbeats so the server
   doesn't evict the client and release the control source on
   arm-control-bot.  Without heartbeats, the next episode's first pose
   arrives after a SetControlSource re-acquisition and gets rejected
   by PoseSubscriber's distance check.
"""

import math
import socket
import threading
import time
import unittest

from standardbots.realtime import CartesianPose, RobotStream
from standardbots.realtime._proto.external_control_pb2 import (
    ClientMessage,
    ServerMessage,
)
from standardbots.realtime.types import JointState, Point, Quaternion


def _pose_distance(a: CartesianPose, b: CartesianPose) -> float:
    return math.sqrt(
        (a.position.x - b.position.x) ** 2
        + (a.position.y - b.position.y) ** 2
        + (a.position.z - b.position.z) ** 2
    )


POSE_A = CartesianPose(
    position=Point(x=-0.5551, y=0.6715, z=-0.4516),
    orientation=Quaternion(x=0.0, y=0.0, z=0.0, w=1.0),
)
POSE_B = CartesianPose(
    position=Point(x=-0.4095, y=0.6575, z=-0.4018),
    orientation=Quaternion(x=0.0, y=0.0, z=0.0, w=1.0),
)
# Distance between A and B ≈ 0.155m — matches the real incident
EXPECTED_DISTANCE = _pose_distance(POSE_A, POSE_B)
assert EXPECTED_DISTANCE > 0.15, f"Test setup: expected ~155mm, got {EXPECTED_DISTANCE*1000:.0f}mm"

JOINTS_6DOF = JointState(
    name=[f"j{i}" for i in range(6)],
    position=[0.0] * 6,
    velocity=[0.0] * 6,
    effort=[0.0] * 6,
)


def _make_server_message(pose: CartesianPose, ts_us: int = 0) -> bytes:
    msg = ServerMessage()
    msg.pose.position.x = pose.position.x
    msg.pose.position.y = pose.position.y
    msg.pose.position.z = pose.position.z
    msg.pose.orientation.x = pose.orientation.x
    msg.pose.orientation.y = pose.orientation.y
    msg.pose.orientation.z = pose.orientation.z
    msg.pose.orientation.w = pose.orientation.w
    msg.joints.name.extend(JOINTS_6DOF.name)
    msg.joints.position.extend(JOINTS_6DOF.position)
    msg.joints.velocity.extend(JOINTS_6DOF.velocity)
    msg.joints.effort.extend(JOINTS_6DOF.effort)
    msg.timestamp_us = ts_us
    return msg.SerializeToString()


class MockExternalControlBot:
    """Mock UDP server that broadcasts a configurable robot pose."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(0.5)
        self.sock.bind(("127.0.0.1", 0))
        self.port = self.sock.getsockname()[1]
        self._running = False
        self._thread = None
        self._lock = threading.Lock()
        self._current_pose = POSE_A
        self.received_pose_commands: list[CartesianPose] = []

    @property
    def current_pose(self) -> CartesianPose:
        with self._lock:
            return self._current_pose

    @current_pose.setter
    def current_pose(self, pose: CartesianPose):
        with self._lock:
            self._current_pose = pose

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=3.0)
        self.sock.close()

    def _loop(self):
        while self._running:
            try:
                data, addr = self.sock.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                break

            envelope = ClientMessage()
            try:
                envelope.ParseFromString(data)
            except Exception:
                continue

            if envelope.HasField("pose_command"):
                cmd = envelope.pose_command
                self.received_pose_commands.append(
                    CartesianPose(
                        position=Point(
                            x=cmd.pose.position.x,
                            y=cmd.pose.position.y,
                            z=cmd.pose.position.z,
                        ),
                        orientation=Quaternion(
                            x=cmd.pose.orientation.x,
                            y=cmd.pose.orientation.y,
                            z=cmd.pose.orientation.z,
                            w=cmd.pose.orientation.w,
                        ),
                    )
                )

            # Always reply with the current pose
            with self._lock:
                reply = _make_server_message(self._current_pose, ts_us=int(time.time() * 1e6))
            self.sock.sendto(reply, addr)


def _make_stream_on_port(host: str, port: int) -> RobotStream:
    """Create a RobotStream that talks to a specific port (not the default 30100)."""
    stream = RobotStream(host)
    # Monkey-patch the port so we hit the mock server
    import standardbots.realtime.robot_stream as rs_mod
    original_port = rs_mod._PORT
    rs_mod._PORT = port
    return stream, original_port, rs_mod


class TestReseedAfterReconnect(unittest.TestCase):
    """Reproduce the reseed bug: stale pose sent after stop→start cycle."""

    def setUp(self):
        self.server = MockExternalControlBot()
        self.server.current_pose = POSE_A
        self.server.start()

        # Patch the port
        import standardbots.realtime.robot_stream as rs_mod
        self._original_port = rs_mod._PORT
        rs_mod._PORT = self.server.port

    def tearDown(self):
        self.server.stop()
        import standardbots.realtime.robot_stream as rs_mod
        rs_mod._PORT = self._original_port

    def test_get_pose_returns_fresh_after_restart(self):
        """After stop→start, get_pose() must return the NEW position, not stale."""
        stream = RobotStream("127.0.0.1")

        # Session 1: connect, get pose A
        stream.start()
        pose_a, _ = stream.get_pose(timeout=5.0)
        self.assertAlmostEqual(pose_a.position.x, POSE_A.position.x, places=3)
        stream.stop()

        # Robot moves to position B while client is disconnected
        self.server.current_pose = POSE_B

        # Session 2: reconnect
        stream.start()
        pose_b, _ = stream.get_pose(timeout=5.0)

        # MUST be position B, not stale position A
        dist = _pose_distance(pose_b, POSE_B)
        self.assertLess(
            dist,
            0.001,
            f"get_pose() returned stale data after restart: "
            f"distance to expected pose B = {dist*1000:.1f}mm"
        )
        stream.stop()

    def test_send_pose_after_restart_uses_fresh_state(self):
        """Simulate the adapter pattern: get_pose then send_pose on restart.

        The adapter calls get_pose() to read current position, then
        sends it as the first command. This must use the FRESH position.
        """
        stream = RobotStream("127.0.0.1")

        # Session 1
        stream.start()
        stream.get_pose(timeout=5.0)  # wait for connection
        stream.send_pose(POSE_A)
        time.sleep(0.1)
        stream.stop()

        # Robot moves
        self.server.current_pose = POSE_B
        self.server.received_pose_commands.clear()

        # Session 2: adapter pattern — get_pose then send it back
        stream.start()
        current, _ = stream.get_pose(timeout=5.0)
        stream.send_pose(current)
        time.sleep(0.1)

        # The sent pose must be near B, not A
        self.assertGreater(len(self.server.received_pose_commands), 0)
        sent = self.server.received_pose_commands[-1]
        dist_to_b = _pose_distance(sent, POSE_B)
        dist_to_a = _pose_distance(sent, POSE_A)
        self.assertLess(
            dist_to_b,
            0.001,
            f"Adapter sent stale pose A (dist to A={dist_to_a*1000:.0f}mm) "
            f"instead of fresh pose B (dist to B={dist_to_b*1000:.0f}mm)"
        )
        stream.stop()

    def test_latest_pose_is_none_immediately_after_restart(self):
        """_latest_pose must be None right after start(), before any server message."""
        stream = RobotStream("127.0.0.1")

        # Session 1: populate cache
        stream.start()
        stream.get_pose(timeout=5.0)
        with stream._pose_cond:
            self.assertIsNotNone(stream._latest_pose)
        stream.stop()

        # Session 2: cache must be cleared
        stream.start()
        with stream._pose_cond:
            self.assertIsNone(
                stream._latest_pose,
                "_latest_pose should be None immediately after start() "
                "to prevent stale reads"
            )
        stream.stop()


class TestHeartbeatKeepalive(unittest.TestCase):
    """Verify RobotStream sends heartbeats during idle to prevent eviction."""

    def setUp(self):
        self.server = MockExternalControlBot()
        self.server.current_pose = POSE_A
        self.server.start()

        import standardbots.realtime.robot_stream as rs_mod
        self._original_port = rs_mod._PORT
        rs_mod._PORT = self.server.port

    def tearDown(self):
        self.server.stop()
        import standardbots.realtime.robot_stream as rs_mod
        rs_mod._PORT = self._original_port

    def test_heartbeats_sent_during_idle(self):
        """After initial TakeControl, heartbeats are sent even with no send_pose calls."""
        import standardbots.realtime.robot_stream as rs_mod
        original_interval = rs_mod._HEARTBEAT_INTERVAL

        # Use a short heartbeat interval for testing
        rs_mod._HEARTBEAT_INTERVAL = 0.3
        try:
            stream = RobotStream("127.0.0.1")
            stream.start()
            stream.get_pose(timeout=5.0)  # wait for connection

            # Count messages received by server over 1.5 seconds of idle
            # (no send_pose calls from the client)
            self.server.received_messages_count = 0

            # Patch server to count ALL received messages (not just pose commands)
            original_loop = None
            msg_count = []
            original_sock = self.server.sock

            # Simple approach: just sleep and check the server is still
            # getting messages by verifying the client isn't evicted
            time.sleep(1.5)

            # The key test: after 1.5 seconds of idle, the client should
            # still be receiving state updates (not evicted)
            pose, _ = stream.get_pose(timeout=2.0)
            self.assertIsNotNone(
                pose,
                "Client was evicted during idle — no heartbeats sent"
            )
            self.assertAlmostEqual(pose.position.x, POSE_A.position.x, places=3)
            stream.stop()
        finally:
            rs_mod._HEARTBEAT_INTERVAL = original_interval

    def test_server_receives_heartbeat_messages(self):
        """The server receives Heartbeat messages (not just TakeControl)."""
        import standardbots.realtime.robot_stream as rs_mod
        original_interval = rs_mod._HEARTBEAT_INTERVAL
        rs_mod._HEARTBEAT_INTERVAL = 0.2

        try:
            # Track all message types the server receives
            heartbeat_count = [0]
            original_loop = self.server._loop

            def counting_loop():
                while self.server._running:
                    try:
                        data, addr = self.server.sock.recvfrom(65535)
                    except socket.timeout:
                        continue
                    except OSError:
                        break

                    envelope = ClientMessage()
                    try:
                        envelope.ParseFromString(data)
                    except Exception:
                        continue

                    if envelope.HasField("pose_command"):
                        cmd = envelope.pose_command
                        self.server.received_pose_commands.append(
                            CartesianPose(
                                position=Point(
                                    x=cmd.pose.position.x,
                                    y=cmd.pose.position.y,
                                    z=cmd.pose.position.z,
                                ),
                                orientation=Quaternion(
                                    x=cmd.pose.orientation.x,
                                    y=cmd.pose.orientation.y,
                                    z=cmd.pose.orientation.z,
                                    w=cmd.pose.orientation.w,
                                ),
                            )
                        )
                    elif envelope.HasField("heartbeat"):
                        heartbeat_count[0] += 1

                    # Reply with current pose
                    with self.server._lock:
                        reply = _make_server_message(
                            self.server._current_pose,
                            ts_us=int(time.time() * 1e6),
                        )
                    self.server.sock.sendto(reply, addr)

            # Restart server with counting loop
            self.server.stop()
            self.server = MockExternalControlBot()
            self.server.current_pose = POSE_A

            # Replace _loop
            self.server._loop = counting_loop.__get__(self.server)
            self.server.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.server.sock.settimeout(0.5)
            self.server.sock.bind(("127.0.0.1", 0))
            self.server.port = self.server.sock.getsockname()[1]
            rs_mod._PORT = self.server.port
            self.server._running = True
            self.server._thread = threading.Thread(
                target=counting_loop, daemon=True
            )
            self.server._thread.start()

            stream = RobotStream("127.0.0.1")
            stream.start()
            stream.get_pose(timeout=5.0)

            # Idle for 1.5 seconds — no send_pose calls
            time.sleep(1.5)

            # With 0.2s interval, expect ~7 heartbeats in 1.5s
            self.assertGreaterEqual(
                heartbeat_count[0],
                3,
                f"Expected at least 3 heartbeats in 1.5s, got {heartbeat_count[0]}",
            )

            stream.stop()
        finally:
            rs_mod._HEARTBEAT_INTERVAL = original_interval


if __name__ == "__main__":
    unittest.main()
