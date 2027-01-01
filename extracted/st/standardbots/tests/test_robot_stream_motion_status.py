"""Decoding the motion controller's self-collision and scene-zone status."""

import unittest

from standardbots.realtime._proto.external_control_pb2 import ServerMessage
from standardbots.realtime.protocol import decode_server_message


def _base_message() -> ServerMessage:
    msg = ServerMessage()
    msg.pose.orientation.w = 1.0
    msg.joints.name.extend(["j1"])
    msg.joints.position.extend([0.1])
    msg.timestamp_us = 1
    return msg


class TestDecodeMotionStatus(unittest.TestCase):
    def test_names_each_zone_with_its_reading(self):
        msg = _base_message()
        zone = msg.motion_status.zones.add()
        zone.name = "Table"
        zone.state = 4  # ZONE_READING_STATE_BINDING
        zone.clearance_m = 0.01
        zone.mode = 4  # BARRIER_MODE_NAME_SLIDE
        msg.motion_status.self_collision.min_distance_m = 0.05
        msg.motion_status.self_collision.binding = True

        out = decode_server_message(msg.SerializeToString())

        assert out is not None and out.motion_status is not None
        (reading,) = out.motion_status.zones
        self.assertEqual(reading.name, "Table")
        self.assertEqual(reading.state, "binding")
        self.assertEqual(reading.clearance_m, 0.01)
        self.assertEqual(reading.mode, "slide")
        self.assertEqual(out.motion_status.self_collision.min_distance_m, 0.05)
        self.assertTrue(out.motion_status.self_collision.binding)

    def test_an_unmeasured_zone_has_no_clearance(self):
        msg = _base_message()
        msg.motion_status.zones.add(name="Fence", state=1)

        out = decode_server_message(msg.SerializeToString())

        assert out is not None and out.motion_status is not None
        self.assertIsNone(out.motion_status.zones[0].clearance_m)
        self.assertIsNone(out.motion_status.self_collision)

    def test_a_value_newer_than_this_sdk_reads_as_unknown(self):
        msg = _base_message()
        msg.motion_status.zones.add(name="Cell", state=99, mode=99)

        out = decode_server_message(msg.SerializeToString())

        assert out is not None and out.motion_status is not None
        self.assertEqual(out.motion_status.zones[0].state, "unknown")
        self.assertEqual(out.motion_status.zones[0].mode, "unknown")

    def test_a_frame_without_it_decodes_to_none(self):
        out = decode_server_message(_base_message().SerializeToString())

        assert out is not None
        self.assertIsNone(out.motion_status)


if __name__ == "__main__":
    unittest.main()
