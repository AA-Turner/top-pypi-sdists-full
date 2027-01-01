"""Tests for standardbots.realtime — encode/decode and send framing."""

import socket
import unittest
from unittest.mock import MagicMock

from standardbots.realtime import (
    CartesianPose,
    CartesianTwist,
    JointState,
    RobotStream,
    Vector3,
)

# Use the bundled proto to avoid duplicate descriptor registration (protobuf 4.21+).
from standardbots.realtime._proto.external_control_pb2 import (
    ClientMessage,
    ServerMessage,
)
from standardbots.realtime.protocol import (
    decode_server_message,
    encode_heartbeat,
    encode_joint_command,
    encode_pose_command,
)
from standardbots.realtime.types import Point, Quaternion


class TestEncodeDecodeRoundTrip(unittest.TestCase):
    def _make_server_message_bytes(
        self, pose: CartesianPose, joints: JointState, timestamp_us: int
    ) -> bytes:
        """Helper: build a ServerMessage protobuf from Python objects."""
        msg = ServerMessage()
        msg.pose.position.x = pose.position.x
        msg.pose.position.y = pose.position.y
        msg.pose.position.z = pose.position.z
        msg.pose.orientation.x = pose.orientation.x
        msg.pose.orientation.y = pose.orientation.y
        msg.pose.orientation.z = pose.orientation.z
        msg.pose.orientation.w = pose.orientation.w
        for n in joints.name:
            msg.joints.name.append(n)
        for p in joints.position:
            msg.joints.position.append(p)
        for v in joints.velocity:
            msg.joints.velocity.append(v)
        for e in joints.effort:
            msg.joints.effort.append(e)
        msg.timestamp_us = timestamp_us
        return msg.SerializeToString()

    def test_encode_pose_command(self):
        pose = CartesianPose(
            position=Point(x=1.0, y=2.0, z=3.0),
            orientation=Quaternion(x=0.0, y=0.0, z=0.0, w=1.0),
        )
        data = encode_pose_command(pose, timestamp_us=12345)
        self.assertIsInstance(data, bytes)
        self.assertGreater(len(data), 0)

    def test_decode_server_message(self):
        pose = CartesianPose(
            position=Point(x=1.1, y=2.2, z=3.3),
            orientation=Quaternion(x=0.1, y=0.2, z=0.3, w=0.9),
        )
        joints = JointState(
            name=["j1", "j2"],
            position=[0.5, 1.0],
            velocity=[0.1, 0.2],
            effort=[0.0, 0.0],
        )
        data = self._make_server_message_bytes(pose, joints, timestamp_us=99)

        result = decode_server_message(data)
        self.assertIsNotNone(result)
        # Named fields rather than positional unpacking: the record fields made
        # the tuple long enough that counting positions is no longer reasonable.
        out_pose = result.pose
        out_joints = result.joints
        ts = result.timestamp_us
        has_pose = result.has_pose
        has_joints = result.has_joints
        control_response = result.control_response
        has_gripper = result.has_gripper

        self.assertAlmostEqual(out_pose.position.x, 1.1)
        self.assertAlmostEqual(out_pose.position.y, 2.2)
        self.assertAlmostEqual(out_pose.position.z, 3.3)
        self.assertAlmostEqual(out_pose.orientation.w, 0.9)

        self.assertEqual(out_joints.name, ["j1", "j2"])
        self.assertAlmostEqual(out_joints.position[0], 0.5)
        self.assertEqual(ts, 99)
        self.assertTrue(has_pose)
        self.assertTrue(has_joints)
        self.assertIsNone(control_response)
        self.assertFalse(has_gripper)

    def test_pose_command_round_trip(self):
        """encode_pose_command → parse back via protobuf."""
        pose = CartesianPose(
            position=Point(x=10.0, y=20.0, z=30.0),
            orientation=Quaternion(x=0.0, y=0.0, z=0.707, w=0.707),
        )
        data = encode_pose_command(pose, timestamp_us=500)
        envelope = ClientMessage()
        envelope.ParseFromString(data)
        cmd = envelope.pose_command

        self.assertAlmostEqual(cmd.pose.position.x, 10.0)
        self.assertAlmostEqual(cmd.pose.position.z, 30.0)
        self.assertAlmostEqual(cmd.pose.orientation.z, 0.707, places=3)
        self.assertEqual(cmd.timestamp_us, 500)

    def test_decode_invalid_bytes_returns_none(self):
        result = decode_server_message(b"\xff\xfe\xfd\x00\x01")
        self.assertIsNone(result)


class TestEncodeHeartbeat(unittest.TestCase):
    def test_encode_heartbeat_round_trip(self):
        """encode_heartbeat produces a valid ClientMessage with heartbeat field."""
        data = encode_heartbeat()
        self.assertIsInstance(data, bytes)
        self.assertGreater(len(data), 0)
        envelope = ClientMessage()
        envelope.ParseFromString(data)
        self.assertEqual(envelope.WhichOneof("payload"), "heartbeat")


class TestRobotStreamSendPose(unittest.TestCase):
    def test_send_pose_calls_sendto(self):
        """send_pose should serialise the pose and call socket.sendto."""
        stream = RobotStream("127.0.0.1")
        mock_sock = MagicMock(spec=socket.socket)
        stream._sock = mock_sock
        stream._running = True

        pose = CartesianPose(
            position=Point(x=1.0, y=0.0, z=0.5),
            orientation=Quaternion(w=1.0),
        )
        stream.send_pose(pose, timestamp_us=100)

        mock_sock.sendto.assert_called_once()
        args = mock_sock.sendto.call_args[0]
        data, addr = args
        self.assertIsInstance(data, bytes)
        self.assertEqual(addr, ("127.0.0.1", 30100))

    def test_send_pose_without_start_raises(self):
        stream = RobotStream("127.0.0.1")
        with self.assertRaises(RuntimeError):
            stream.send_pose(CartesianPose())


class TestPoseCommandTwist(unittest.TestCase):
    """Omitting the optional twist must stay byte-identical on the wire."""

    def _decode(self, data: bytes) -> ClientMessage:
        msg = ClientMessage()
        msg.ParseFromString(data)
        return msg

    def _pose(self) -> CartesianPose:
        return CartesianPose(
            position=Point(x=0.4, y=-0.1, z=0.25),
            orientation=Quaternion(w=1.0),
        )

    def test_twist_is_carried_when_given(self):
        twist = CartesianTwist(
            linear=Vector3(x=0.01, y=0.02, z=0.03),
            angular=Vector3(x=0.04, y=0.05, z=0.06),
        )
        msg = self._decode(encode_pose_command(self._pose(), 7, twist=twist))
        self.assertAlmostEqual(msg.pose_command.twist.linear.x, 0.01)
        self.assertAlmostEqual(msg.pose_command.twist.linear.y, 0.02)
        self.assertAlmostEqual(msg.pose_command.twist.linear.z, 0.03)
        self.assertAlmostEqual(msg.pose_command.twist.angular.x, 0.04)
        self.assertAlmostEqual(msg.pose_command.twist.angular.y, 0.05)
        self.assertAlmostEqual(msg.pose_command.twist.angular.z, 0.06)
        self.assertEqual(msg.pose_command.timestamp_us, 7)

    def test_omitting_twist_leaves_the_field_unset(self):
        """Unset, not zero-filled: the robot distinguishes the two."""
        msg = self._decode(encode_pose_command(self._pose(), 7))
        self.assertFalse(msg.pose_command.HasField("twist"))

    def test_omitting_twist_is_byte_identical_to_before(self):
        """Upgrading the SDK must change nothing for existing callers.

        Captured by serializing through main's pre-twist descriptor.
        """
        golden = bytes.fromhex(
            "122c0a280a1b099a9999999999d93f119a9999999999b9bf19000000000000d03f"
            "120921000000000000f03f1007"
        )
        self.assertEqual(encode_pose_command(self._pose(), 7), golden)

    def test_send_pose_forwards_twist(self):
        stream = RobotStream("127.0.0.1")
        mock_sock = MagicMock(spec=socket.socket)
        stream._sock = mock_sock
        stream._running = True

        stream.send_pose(
            self._pose(),
            twist=CartesianTwist(linear=Vector3(x=0.5), angular=Vector3(z=0.25)),
        )

        data = mock_sock.sendto.call_args[0][0]
        twist = self._decode(data).pose_command.twist
        self.assertAlmostEqual(twist.linear.x, 0.5)
        self.assertAlmostEqual(twist.angular.z, 0.25)

    def test_send_pose_without_twist_sends_none(self):
        stream = RobotStream("127.0.0.1")
        mock_sock = MagicMock(spec=socket.socket)
        stream._sock = mock_sock
        stream._running = True

        stream.send_pose(self._pose())

        data = mock_sock.sendto.call_args[0][0]
        self.assertFalse(self._decode(data).pose_command.HasField("twist"))

    def test_non_finite_twist_is_not_pre_filtered(self):
        """The robot owns the rule, so the SDK must forward it verbatim.

        Silently dropping a non-finite twist here is the natural "helpful"
        change to make later, and it would hide the client bug the robot is
        supposed to report.
        """
        twist = CartesianTwist(linear=Vector3(x=float("nan")))
        msg = self._decode(encode_pose_command(self._pose(), 0, twist=twist))
        self.assertTrue(msg.pose_command.HasField("twist"))
        self.assertNotEqual(msg.pose_command.twist.linear.x, msg.pose_command.twist.linear.x)


class TestJointCommandVelocity(unittest.TestCase):
    """Omitting the optional velocity must stay byte-identical on the wire."""

    def _decode(self, data: bytes) -> ClientMessage:
        msg = ClientMessage()
        msg.ParseFromString(data)
        return msg

    def test_velocities_are_carried_when_given(self):
        msg = self._decode(
            encode_joint_command([0.1, 0.2, 0.3], 5, velocities=[1.0, 2.0, 3.0])
        )
        self.assertEqual(list(msg.joint_command.position), [0.1, 0.2, 0.3])
        self.assertEqual(list(msg.joint_command.velocity), [1.0, 2.0, 3.0])
        self.assertEqual(msg.joint_command.timestamp_us, 5)

    def test_omitting_velocities_leaves_the_field_empty(self):
        msg = self._decode(encode_joint_command([0.1, 0.2, 0.3], 5))
        self.assertEqual(list(msg.joint_command.position), [0.1, 0.2, 0.3])
        self.assertEqual(list(msg.joint_command.velocity), [])

    def test_omitting_velocities_is_byte_identical_to_before(self):
        """Upgrading the SDK must change nothing for existing callers."""
        expected = ClientMessage()
        expected.joint_command.position.extend([0.1, 0.2, 0.3])
        expected.joint_command.timestamp_us = 5
        self.assertEqual(
            encode_joint_command([0.1, 0.2, 0.3], 5), expected.SerializeToString()
        )

    def test_send_joints_forwards_velocities(self):
        stream = RobotStream("127.0.0.1")
        mock_sock = MagicMock(spec=socket.socket)
        stream._sock = mock_sock
        stream._running = True

        stream.send_joints([0.1, 0.2], velocities=[0.5, 0.6])

        data = mock_sock.sendto.call_args[0][0]
        self.assertEqual(list(self._decode(data).joint_command.velocity), [0.5, 0.6])

    def test_mismatched_velocities_are_not_pre_filtered(self):
        """The robot owns the rule, so the SDK must forward a mismatch verbatim.

        Silently dropping a mismatched velocity here is the natural "helpful"
        change to make later, and it would hide the client bug the robot is
        supposed to report. The bridge pins this same invariant.
        """
        msg = self._decode(encode_joint_command([0.1, 0.2, 0.3], 0, velocities=[1.0]))
        self.assertEqual(list(msg.joint_command.position), [0.1, 0.2, 0.3])
        self.assertEqual(list(msg.joint_command.velocity), [1.0])

    def test_send_joints_forwards_timestamp(self):
        stream = RobotStream("127.0.0.1")
        mock_sock = MagicMock(spec=socket.socket)
        stream._sock = mock_sock
        stream._running = True

        stream.send_joints([0.1, 0.2], timestamp_us=98765, velocities=[0.5, 0.6])

        data = mock_sock.sendto.call_args[0][0]
        self.assertEqual(self._decode(data).joint_command.timestamp_us, 98765)

    def test_position_only_wire_bytes_match_pre_velocity_golden(self):
        """Golden bytes captured from before `velocity` existed.

        Built from a literal rather than the current descriptor, so a field-number
        reshuffle cannot move the expectation along with the encoder.
        """
        # Captured by serializing through main's pre-velocity descriptor.
        golden = bytes.fromhex(
            "421c0a189a9999999999b93f9a9999999999c93f333333333333d33f1005"
        )
        self.assertEqual(encode_joint_command([0.1, 0.2, 0.3], 5), golden)

    def test_send_joints_without_velocities_sends_none(self):
        stream = RobotStream("127.0.0.1")
        mock_sock = MagicMock(spec=socket.socket)
        stream._sock = mock_sock
        stream._running = True

        stream.send_joints([0.1, 0.2])

        data = mock_sock.sendto.call_args[0][0]
        self.assertEqual(list(self._decode(data).joint_command.velocity), [])


if __name__ == "__main__":
    unittest.main()
