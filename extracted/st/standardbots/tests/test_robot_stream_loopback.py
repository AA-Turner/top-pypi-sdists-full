"""Integration test: full UDP loopback with a mock server.

Spins up a mock UDP server that echoes back ServerMessages,
then verifies the RobotStream SDK can send and receive correctly.
No real robot or external-control-bot needed.
"""

import socket
import threading
import time
import unittest

from standardbots.realtime import CartesianPose, RobotStream
from standardbots.realtime._proto.external_control_pb2 import (
    ClientMessage,
    PoseCommand,
    ServerMessage,
)
from standardbots.realtime.types import Point, Quaternion


class MockUdpServer:
    """Mimics the C++ UdpExternalController for testing."""

    def __init__(self, port: int = 0):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(2.0)
        self.sock.bind(("127.0.0.1", port))
        self.port = self.sock.getsockname()[1]
        self._running = False
        self._thread = None
        self.received_commands: list[PoseCommand] = []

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
            envelope.ParseFromString(data)
            if envelope.HasField("pose_command"):
                self.received_commands.append(envelope.pose_command)

            # Echo back a ServerMessage with known values
            msg = ServerMessage()
            msg.pose.position.x = 10.0
            msg.pose.position.y = 20.0
            msg.pose.position.z = 30.0
            msg.pose.orientation.x = 0.0
            msg.pose.orientation.y = 0.0
            msg.pose.orientation.z = 0.0
            msg.pose.orientation.w = 1.0
            msg.joints.name.extend(["j1", "j2", "j3", "j4", "j5", "j6"])
            msg.joints.position.extend([0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
            msg.timestamp_us = 123456789
            self.sock.sendto(msg.SerializeToString(), addr)


class TestRobotStreamLoopback(unittest.TestCase):
    def setUp(self):
        self.server = MockUdpServer()
        self.server.start()

    def tearDown(self):
        self.server.stop()

    def test_send_and_receive_pose(self):
        """SDK sends a PoseCommand, mock server echoes a ServerMessage."""
        stream = RobotStream.__new__(RobotStream)
        stream.__init__("127.0.0.1")
        # Override port to match mock server
        stream._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        stream._sock.settimeout(0.1)
        stream._sock.bind(("", 0))
        stream._running = True
        stream._generation += 1
        stream._recv_thread = threading.Thread(
            target=stream._recv_loop, args=(stream._generation,), daemon=True, name="test-recv"
        )
        stream._recv_thread.start()

        # Send a pose command (directly to mock server port)
        pose = CartesianPose(
            position=Point(x=1.0, y=2.0, z=3.0),
            orientation=Quaternion(x=0.0, y=0.0, z=0.0, w=1.0),
        )
        from standardbots.realtime.protocol import encode_pose_command

        data = encode_pose_command(pose, timestamp_us=42)
        stream._sock.sendto(data, ("127.0.0.1", self.server.port))

        # Wait for response
        time.sleep(0.5)

        # Verify server received the command
        self.assertEqual(len(self.server.received_commands), 1)
        cmd = self.server.received_commands[0]
        self.assertAlmostEqual(cmd.pose.position.x, 1.0)
        self.assertAlmostEqual(cmd.pose.position.y, 2.0)
        self.assertAlmostEqual(cmd.pose.position.z, 3.0)
        self.assertEqual(cmd.timestamp_us, 42)

        # Verify SDK received the echo
        with stream._pose_cond:
            self.assertIsNotNone(stream._latest_pose)
            received_pose, ts = stream._latest_pose
            self.assertAlmostEqual(received_pose.position.x, 10.0)
            self.assertAlmostEqual(received_pose.position.y, 20.0)
            self.assertAlmostEqual(received_pose.position.z, 30.0)
            self.assertAlmostEqual(received_pose.orientation.w, 1.0)
            self.assertEqual(ts, 123456789.0)

        with stream._joints_cond:
            self.assertIsNotNone(stream._latest_joints)
            received_joints, _ = stream._latest_joints
            self.assertEqual(len(received_joints.position), 6)
            self.assertAlmostEqual(received_joints.position[0], 0.1)

        stream.stop()

    def test_callbacks_fire(self):
        """on_pose and on_joints callbacks fire on received ServerMessages."""
        stream = RobotStream.__new__(RobotStream)
        stream.__init__("127.0.0.1")
        stream._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        stream._sock.settimeout(0.1)
        stream._sock.bind(("", 0))
        stream._running = True

        pose_results = []
        joints_results = []
        stream.on_pose(lambda p, t: pose_results.append((p, t)))
        stream.on_joints(lambda j, t: joints_results.append((j, t)))

        stream._generation += 1
        stream._recv_thread = threading.Thread(
            target=stream._recv_loop, args=(stream._generation,), daemon=True
        )
        stream._recv_thread.start()

        from standardbots.realtime.protocol import encode_pose_command

        data = encode_pose_command(CartesianPose(position=Point(x=5.0)), timestamp_us=1)
        stream._sock.sendto(data, ("127.0.0.1", self.server.port))

        time.sleep(0.5)

        self.assertGreaterEqual(len(pose_results), 1)
        self.assertGreaterEqual(len(joints_results), 1)
        self.assertAlmostEqual(pose_results[0][0].position.x, 10.0)
        self.assertEqual(len(joints_results[0][0].position), 6)

        stream.stop()

    def test_multiple_exchanges(self):
        """Multiple pose commands produce multiple responses."""
        stream = RobotStream.__new__(RobotStream)
        stream.__init__("127.0.0.1")
        stream._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        stream._sock.settimeout(0.1)
        stream._sock.bind(("", 0))
        stream._running = True

        count = []
        stream.on_pose(lambda p, t: count.append(1))

        stream._generation += 1
        stream._recv_thread = threading.Thread(
            target=stream._recv_loop, args=(stream._generation,), daemon=True
        )
        stream._recv_thread.start()

        from standardbots.realtime.protocol import encode_pose_command

        for i in range(5):
            data = encode_pose_command(
                CartesianPose(position=Point(x=float(i))), timestamp_us=i
            )
            stream._sock.sendto(data, ("127.0.0.1", self.server.port))
            time.sleep(0.05)

        time.sleep(0.5)

        self.assertEqual(len(self.server.received_commands), 5)
        self.assertEqual(len(count), 5)

        stream.stop()


if __name__ == "__main__":
    unittest.main()
