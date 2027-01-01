"""Force/torque readings on the realtime stream.

The contract is an absence one: a reading that is not live is missing from the
frame rather than flagged, so no sensor, an unreachable sensor and a stale
sample are one observation to a client.
"""

import socket
import threading
import time
import unittest
from unittest import mock

from standardbots.realtime import RobotStream, protocol, robot_stream
from standardbots.realtime._proto.external_control_pb2 import (
    ClientMessage,
    ServerMessage,
)
from standardbots.realtime.protocol import decode_server_message, encode_subscribe


def _base_message() -> ServerMessage:
    msg = ServerMessage()
    msg.pose.position.x = 1.0
    msg.pose.orientation.w = 1.0
    msg.joints.name.extend(["j1"])
    msg.joints.position.extend([0.1])
    msg.timestamp_us = 1
    return msg


def _with_force_torque(msg: ServerMessage, fz: float, timestamp_ms: int):
    msg.force_torque.wrench.force.x = 1.5
    msg.force_torque.wrench.force.y = -2.5
    msg.force_torque.wrench.force.z = fz
    msg.force_torque.wrench.torque.x = 0.25
    msg.force_torque.wrench.torque.y = -0.5
    msg.force_torque.wrench.torque.z = 0.75
    msg.force_torque.timestamp_ms = timestamp_ms
    return msg


class TestDecodeForceTorque(unittest.TestCase):
    def test_decodes_a_reading(self):
        raw = _with_force_torque(_base_message(), 72.0, 1_700_000_000_123)
        out = decode_server_message(raw.SerializeToString())

        assert out is not None
        self.assertIsNotNone(out.force_torque)
        self.assertEqual(out.force_torque.wrench.force.x, 1.5)
        self.assertEqual(out.force_torque.wrench.force.y, -2.5)
        self.assertEqual(out.force_torque.wrench.force.z, 72.0)
        self.assertEqual(out.force_torque.wrench.torque.x, 0.25)
        self.assertEqual(out.force_torque.wrench.torque.y, -0.5)
        self.assertEqual(out.force_torque.wrench.torque.z, 0.75)
        self.assertEqual(out.force_torque.timestamp_ms, 1_700_000_000_123)

    def test_a_sensor_reading_is_not_an_estimate(self):
        raw = _with_force_torque(_base_message(), 72.0, 1_700_000_000_123)
        out = decode_server_message(raw.SerializeToString())

        assert out is not None and out.force_torque is not None
        self.assertFalse(out.force_torque.estimated)
        self.assertIsNone(out.force_torque.uncertainty_n)

    def test_decodes_an_estimate_and_its_uncertainty(self):
        raw = _with_force_torque(_base_message(), 12.0, 1_700_000_000_123)
        raw.force_torque.estimated = True
        raw.force_torque.uncertainty_n = 7.5
        out = decode_server_message(raw.SerializeToString())

        assert out is not None and out.force_torque is not None
        self.assertTrue(out.force_torque.estimated)
        self.assertEqual(out.force_torque.uncertainty_n, 7.5)

    def test_a_frame_with_no_reading_decodes_to_none(self):
        out = decode_server_message(_base_message().SerializeToString())

        assert out is not None
        # Not a zeroed wrench.
        self.assertIsNone(out.force_torque)

    def test_the_sample_time_is_not_the_frame_time(self):
        raw = _with_force_torque(_base_message(), 1.0, 1_700_000_000_123)
        raw.timestamp_us = 9_999_999_999
        out = decode_server_message(raw.SerializeToString())

        assert out is not None
        self.assertEqual(out.force_torque.timestamp_ms, 1_700_000_000_123)
        self.assertEqual(out.timestamp_us, 9_999_999_999)

    def test_pose_and_force_torque_round_trip_together(self):
        raw = _with_force_torque(_base_message(), 3.0, 5)
        out = decode_server_message(raw.SerializeToString())

        assert out is not None
        self.assertTrue(out.has_pose)
        self.assertEqual(out.pose.position.x, 1.0)
        self.assertEqual(out.force_torque.wrench.force.z, 3.0)

    def test_an_older_robot_with_no_force_torque_field_still_decodes(self):
        # The descriptor guard, not the HasField: pretend this SDK's proto never
        # heard of the field, which is what a robot older than it looks like.
        # HasField raises on an unknown field, so without the guard this is a
        # decode failure rather than an absent reading.
        raw = _with_force_torque(_base_message(), 5.0, 7).SerializeToString()
        with mock.patch.object(protocol, "_SERVER_MESSAGE_FIELDS", frozenset()):
            out = protocol.decode_server_message(raw)

        assert out is not None
        self.assertTrue(out.has_pose)
        self.assertIsNone(out.force_torque)


class TestForceTorqueSensorSelection(unittest.TestCase):
    def test_decodes_the_sensor_a_reading_is_from(self):
        raw = _with_force_torque(_base_message(), 12.0, 7)
        raw.force_torque.sensor_id = "builtin-force-torque"
        out = decode_server_message(raw.SerializeToString())

        assert out is not None and out.force_torque is not None
        self.assertEqual(out.force_torque.sensor_id, "builtin-force-torque")

    def test_an_older_robot_with_no_sensor_id_reads_empty(self):
        raw = _with_force_torque(_base_message(), 12.0, 7).SerializeToString()
        fields = protocol._FORCE_TORQUE_FIELDS - {"sensor_id"}
        with mock.patch.object(protocol, "_FORCE_TORQUE_FIELDS", fields):
            out = protocol.decode_server_message(raw)

        assert out is not None and out.force_torque is not None
        self.assertEqual(out.force_torque.sensor_id, "")

    def test_a_subscribe_with_no_sensor_leaves_the_choice_to_the_robot(self):
        msg = ClientMessage()
        msg.ParseFromString(encode_subscribe())

        self.assertTrue(msg.HasField("subscribe"))
        self.assertFalse(msg.subscribe.HasField("force_torque_sensor_id"))

    def test_a_subscribe_names_the_sensor(self):
        msg = ClientMessage()
        msg.ParseFromString(encode_subscribe("equipment_ft1"))

        self.assertEqual(msg.subscribe.force_torque_sensor_id, "equipment_ft1")

    def test_the_stream_subscribes_to_the_sensor_it_was_given(self):
        server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        server.settimeout(2.0)
        server.bind(("127.0.0.1", 0))
        stream = RobotStream("127.0.0.1", force_torque_sensor_id="builtin-force-torque")
        stream._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            with mock.patch.object(robot_stream, "_PORT", server.getsockname()[1]):
                stream._send_subscribe()
            data, _ = server.recvfrom(65535)
            msg = ClientMessage()
            msg.ParseFromString(data)

            self.assertEqual(
                msg.subscribe.force_torque_sensor_id, "builtin-force-torque"
            )
        finally:
            stream._sock.close()
            server.close()


class ForceTorqueServer:
    """Mimics UdpExternalController: echoes a ServerMessage per client packet."""

    def __init__(
        self, include_force_torque: bool = True, timestamps=None, sensor_id: str = ""
    ):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(2.0)
        self.sock.bind(("127.0.0.1", 0))
        self.port = self.sock.getsockname()[1]
        self.include_force_torque = include_force_torque
        # Per-reply sample times; the last one repeats once they run out.
        self.timestamps = timestamps or [1_700_000_000_123]
        # Left off the sample when empty, as a robot older than the field does.
        self.sensor_id = sensor_id
        self._replies = 0
        self._running = False
        self._thread = None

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
                _, addr = self.sock.recvfrom(65535)
            except (socket.timeout, OSError):
                if self._running:
                    continue
                break

            msg = _base_message()
            if self.include_force_torque:
                ts = self.timestamps[min(self._replies, len(self.timestamps) - 1)]
                _with_force_torque(msg, 72.0, ts)
                msg.force_torque.frame_id = "ee_link"
                if self.sensor_id:
                    msg.force_torque.sensor_id = self.sensor_id
            self.sock.sendto(msg.SerializeToString(), addr)
            self._replies += 1


def _connected_stream(
    server: "ForceTorqueServer", force_torque_sensor_id=None
) -> RobotStream:
    stream = RobotStream.__new__(RobotStream)
    stream.__init__("127.0.0.1", force_torque_sensor_id=force_torque_sensor_id)
    stream._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    stream._sock.settimeout(0.1)
    stream._sock.bind(("", 0))
    stream._running = True
    stream._generation += 1
    stream._recv_thread = threading.Thread(
        target=stream._recv_loop, args=(stream._generation,), daemon=True
    )
    stream._recv_thread.start()
    return stream


class TestForceTorqueOverLoopback(unittest.TestCase):
    def test_on_force_torque_fires_with_the_sample(self):
        server = ForceTorqueServer()
        server.start()
        stream = _connected_stream(server)
        try:
            got = []
            stream.on_force_torque(got.append)
            stream._sock.sendto(encode_subscribe(), ("127.0.0.1", server.port))
            deadline = time.time() + 3
            while time.time() < deadline and not got:
                time.sleep(0.05)

            self.assertTrue(got, "no force/torque callback fired")
            sample = got[0]
            self.assertEqual(sample.wrench.force.z, 72.0)
            self.assertEqual(sample.wrench.torque.z, 0.75)
            self.assertEqual(sample.frame_id, "ee_link")
            self.assertEqual(sample.timestamp_ms, 1_700_000_000_123)
        finally:
            stream.stop()
            server.stop()

    def test_no_callback_when_the_frame_carries_no_reading(self):
        server = ForceTorqueServer(include_force_torque=False)
        server.start()
        stream = _connected_stream(server)
        try:
            got = []
            poses = []
            stream.on_force_torque(got.append)
            stream.on_pose(lambda p, t: poses.append(p))
            stream._sock.sendto(encode_subscribe(), ("127.0.0.1", server.port))
            deadline = time.time() + 2
            while time.time() < deadline and not poses:
                time.sleep(0.05)

            self.assertTrue(poses, "stream produced no frames at all")
            # Silent rather than reporting zero force.
            self.assertEqual(got, [])
        finally:
            stream.stop()
            server.stop()

    def test_a_reading_repeated_across_frames_is_delivered_once(self):
        server = ForceTorqueServer(timestamps=[1000, 1000, 1000, 1021])
        server.start()
        stream = _connected_stream(server)
        try:
            got = []
            poses = []
            stream.on_force_torque(got.append)
            stream.on_pose(lambda p, t: poses.append(p))
            for frame in range(1, 5):
                stream._sock.sendto(encode_subscribe(), ("127.0.0.1", server.port))
                deadline = time.time() + 2
                while time.time() < deadline and len(poses) < frame:
                    time.sleep(0.01)
            self.assertEqual(len(poses), 4, "expected one frame per request")
            # Pose callbacks run before force/torque ones within a frame.
            deadline = time.time() + 2
            while time.time() < deadline and len(got) < 2:
                time.sleep(0.01)

            # Four frames, two readings: a client differentiating sees no dt=0.
            self.assertEqual([s.timestamp_ms for s in got], [1000, 1021])
        finally:
            stream.stop()
            server.stop()


class TestNamedSensorOverLoopback(unittest.TestCase):
    def _request_frames(self, stream, server, poses, count):
        for frame in range(1, count + 1):
            stream._sock.sendto(encode_subscribe(), ("127.0.0.1", server.port))
            deadline = time.time() + 2
            while time.time() < deadline and len(poses) < frame:
                time.sleep(0.01)
        self.assertEqual(len(poses), count, "expected one frame per request")

    def test_the_named_sensor_reads_nothing_from_a_robot_that_ignores_the_choice(self):
        # No sensor_id on the samples: the robot streams its one sensor to
        # every reader, whatever the Subscribe named.
        server = ForceTorqueServer(timestamps=[1000, 1021, 1042])
        server.start()
        stream = _connected_stream(server, "builtin-force-torque")
        try:
            got = []
            poses = []
            stream.on_force_torque(got.append)
            stream.on_pose(lambda p, t: poses.append(p))
            # Frames are handled one at a time, so the second frame's pose
            # means the first frame's reading has been dealt with.
            self._request_frames(stream, server, poses, 2)

            self.assertEqual(got, [])
            # A third frame arrives during the wait and must not end it.
            ping = threading.Timer(
                0.1,
                stream._sock.sendto,
                (encode_subscribe(), ("127.0.0.1", server.port)),
            )
            ping.start()
            try:
                with self.assertRaises(TimeoutError):
                    stream.get_force_torque(timeout=0.5)
            finally:
                ping.join(timeout=2.0)
            deadline = time.time() + 2
            while time.time() < deadline and len(poses) < 3:
                time.sleep(0.01)
            self.assertEqual(len(poses), 3, "the third frame never arrived")
        finally:
            stream.stop()
            server.stop()

    def test_the_named_sensor_reads_its_own_samples(self):
        server = ForceTorqueServer(sensor_id="builtin-force-torque")
        server.start()
        stream = _connected_stream(server, "builtin-force-torque")
        try:
            got = []
            poses = []
            stream.on_force_torque(got.append)
            stream.on_pose(lambda p, t: poses.append(p))
            self._request_frames(stream, server, poses, 2)

            self.assertEqual([s.sensor_id for s in got], ["builtin-force-torque"])
        finally:
            stream.stop()
            server.stop()

    def test_an_empty_sensor_id_reads_the_default_as_the_robot_takes_it(self):
        server = ForceTorqueServer(sensor_id="equipment_ft1")
        server.start()
        stream = _connected_stream(server, "")
        try:
            got = []
            poses = []
            stream.on_force_torque(got.append)
            stream.on_pose(lambda p, t: poses.append(p))
            self._request_frames(stream, server, poses, 2)

            self.assertEqual([s.sensor_id for s in got], ["equipment_ft1"])
        finally:
            stream.stop()
            server.stop()


if __name__ == "__main__":
    unittest.main()
