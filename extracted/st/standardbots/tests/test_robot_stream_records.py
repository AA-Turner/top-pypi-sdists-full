"""Fault and diagnostic records on the realtime stream.

Two things are being pinned here. First, that the records decode and reach a
client. Second — and this is the part that is easy to get wrong — the *shape* of
the guarantee: ``current_fault`` is a level-triggered field on a sampled channel,
so ``on_fault`` is edge detection over sampling, not an event feed. It fires once
per newly-active code and it can miss an A -> B -> A inside one broadcast
interval. ``current_fault`` itself is the reliable half.
"""

import socket
import threading
import time
import unittest

from standardbots.realtime import RobotStream
from standardbots.realtime._proto.external_control_pb2 import (
    ClientMessage,
    ServerMessage,
)
from standardbots.realtime.protocol import decode_server_message

# Codes from external_control.proto's ErrorCode. Spelled out rather than
# imported by name so the test says what it means at a glance.
_OVERRUN = 9
_ROBOT_ESTOP = 19
_CONTROLLER_UNAVAILABLE = 26

_FAULTED = 4
_TERMINAL = 5
_WARN = 2


def _base_message() -> ServerMessage:
    msg = ServerMessage()
    msg.pose.position.x = 1.0
    msg.pose.orientation.w = 1.0
    msg.joints.name.extend(["j1"])
    msg.joints.position.extend([0.1])
    msg.timestamp_us = 1
    return msg


def _with_fault(
    msg: ServerMessage, code: int, severity: int = _FAULTED
) -> ServerMessage:
    msg.current_fault.code = code
    msg.current_fault.severity = severity
    msg.current_fault.message = "the arm stopped"
    return msg


def _control_response_only() -> ServerMessage:
    """What `sendControlResponse` actually puts on the wire: a reply and nothing
    else — no pose, no joints, and so no records either."""
    msg = ServerMessage()
    msg.control_response.success = True
    msg.timestamp_us = 2
    return msg


def _with_diagnostic(msg: ServerMessage, seq: int) -> ServerMessage:
    diagnostic = msg.diagnostics.add()
    diagnostic.severity = _WARN
    diagnostic.message = "limit not positive"
    diagnostic.detail = "Index 3"
    diagnostic.seq = seq
    return diagnostic and msg


class TestDecodeRecords(unittest.TestCase):
    def test_decodes_a_fault(self):
        data = _with_fault(_base_message(), _ROBOT_ESTOP, _TERMINAL).SerializeToString()

        decoded = decode_server_message(data)

        self.assertIsNotNone(decoded)
        self.assertIsNotNone(decoded.current_fault)
        self.assertEqual(decoded.current_fault.code, _ROBOT_ESTOP)
        self.assertEqual(decoded.current_fault.severity, _TERMINAL)
        self.assertEqual(decoded.current_fault.message, "the arm stopped")

    def test_decodes_diagnostics_and_the_drop_count(self):
        msg = _base_message()
        _with_diagnostic(msg, seq=1)
        _with_diagnostic(msg, seq=2)
        msg.dropped_diagnostics = 4

        decoded = decode_server_message(msg.SerializeToString())

        self.assertEqual(len(decoded.diagnostics), 2)
        self.assertEqual(decoded.diagnostics[0].seq, 1)
        self.assertEqual(decoded.diagnostics[1].detail, "Index 3")
        self.assertEqual(decoded.dropped_diagnostics, 4)

    def test_round_trips_pose_and_records_together(self):
        msg = _with_fault(_base_message(), _OVERRUN)
        _with_diagnostic(msg, seq=7)

        decoded = decode_server_message(msg.SerializeToString())

        # The records are additive: pose and joints still decode from the same
        # frame.
        self.assertTrue(decoded.has_pose)
        self.assertTrue(decoded.has_joints)
        self.assertAlmostEqual(decoded.pose.position.x, 1.0)
        self.assertEqual(decoded.current_fault.code, _OVERRUN)
        self.assertEqual(len(decoded.diagnostics), 1)

    # An older robot sends none of these fields. Absent must mean absent, not an
    # exception: HasField on an unknown field raises rather than degrading, which
    # is why the decoder checks the descriptor.
    def test_an_older_robot_with_no_record_fields_still_decodes(self):
        decoded = decode_server_message(_base_message().SerializeToString())

        self.assertIsNotNone(decoded)
        self.assertIsNone(decoded.current_fault)
        self.assertEqual(list(decoded.diagnostics), [])
        self.assertEqual(decoded.dropped_diagnostics, 0)
        self.assertTrue(decoded.has_pose)

    # "No fault" is a value. A frame with no fault field means the robot is clear,
    # not that the field is missing from the protocol.
    def test_no_fault_is_none_not_an_error(self):
        decoded = decode_server_message(_base_message().SerializeToString())

        self.assertIsNone(decoded.current_fault)

    # The field is annotated and documented as an immutable tuple, so a caller
    # who appends to it should get a TypeError rather than silently mutating a
    # decoded frame.
    def test_diagnostics_decodes_to_a_tuple_not_a_list(self):
        msg = _base_message()
        _with_diagnostic(msg, seq=1)

        with_records = decode_server_message(msg.SerializeToString())
        without_records = decode_server_message(_base_message().SerializeToString())

        self.assertIsInstance(with_records.diagnostics, tuple)
        self.assertIsInstance(without_records.diagnostics, tuple)


class RecordServer:
    """A mock robot that broadcasts whatever ServerMessage it is given."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(0.2)
        self.sock.bind(("127.0.0.1", 0))
        self.port = self.sock.getsockname()[1]
        self._running = False
        self._thread = None
        self._client = None
        self._lock = threading.Lock()
        self._message = _base_message()

    def set_message(self, msg: ServerMessage) -> None:
        with self._lock:
            self._message = msg

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=3.0)
        self.sock.close()

    def broadcast(self) -> None:
        with self._lock:
            client = self._client
            payload = self._message.SerializeToString()
        if client is not None:
            self.sock.sendto(payload, client)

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
            with self._lock:
                self._client = addr
            self.broadcast()


class TestRecordsOverLoopback(unittest.TestCase):
    def setUp(self):
        self.server = RecordServer()
        self.server.start()
        self.stream = RobotStream("127.0.0.1")
        # Point the SDK at the mock server's ephemeral port.
        import standardbots.realtime.robot_stream as robot_stream

        self._saved_port = robot_stream._PORT
        robot_stream._PORT = self.server.port

    def tearDown(self):
        import standardbots.realtime.robot_stream as robot_stream

        self.stream.stop()
        self.server.stop()
        robot_stream._PORT = self._saved_port

    def _wait_for(self, predicate, timeout: float = 3.0) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return True
            self.server.broadcast()
            time.sleep(0.02)
        return False

    def test_carries_both_kinds_of_record(self):
        msg = _with_fault(_base_message(), _ROBOT_ESTOP, _TERMINAL)
        _with_diagnostic(msg, seq=1)
        self.server.set_message(msg)

        diagnostics = []
        self.stream.on_diagnostic(diagnostics.append)
        self.stream.start()

        self.assertTrue(self._wait_for(lambda: self.stream.current_fault is not None))
        self.assertEqual(self.stream.current_fault.code, _ROBOT_ESTOP)
        self.assertTrue(self._wait_for(lambda: len(diagnostics) > 0))
        self.assertEqual(diagnostics[0].detail, "Index 3")

    # Rising-edge: once per newly-active code, not once per broadcast. The robot
    # re-sends the fault at 5 Hz and the carrier is faster than that.
    def test_on_fault_fires_once_per_new_code(self):
        self.server.set_message(_with_fault(_base_message(), _OVERRUN))

        seen = []
        self.stream.on_fault(lambda fault: seen.append(fault.code))
        self.stream.start()

        self.assertTrue(self._wait_for(lambda: len(seen) >= 1))

        # Many more broadcasts of the SAME fault.
        for _ in range(20):
            self.server.broadcast()
            time.sleep(0.01)

        self.assertEqual(seen, [_OVERRUN])

        # A different code is a new edge.
        self.server.set_message(
            _with_fault(_base_message(), _CONTROLLER_UNAVAILABLE, _TERMINAL)
        )
        self.assertTrue(self._wait_for(lambda: len(seen) >= 2))
        self.assertEqual(seen, [_OVERRUN, _CONTROLLER_UNAVAILABLE])

    def test_a_cleared_fault_re_arms_the_edge(self):
        self.server.set_message(_with_fault(_base_message(), _OVERRUN))

        seen = []
        self.stream.on_fault(lambda fault: seen.append(fault.code))
        self.stream.start()

        self.assertTrue(self._wait_for(lambda: len(seen) >= 1))

        # Cleared: current_fault goes away, which is a real value.
        self.server.set_message(_base_message())
        self.assertTrue(self._wait_for(lambda: self.stream.current_fault is None))

        # The same code again is a new occurrence, so a new edge.
        self.server.set_message(_with_fault(_base_message(), _OVERRUN))
        self.assertTrue(self._wait_for(lambda: len(seen) >= 2))
        self.assertEqual(seen, [_OVERRUN, _OVERRUN])

    # Diagnostics are edge events and never repeated, so a lost datagram loses
    # one. That loss is detected rather than prevented, via the seq gap.
    def test_counts_gaps_in_diagnostic_seq(self):
        # A gap is "records the producer numbered that we never saw
        # individually", not transit loss — botman's aggregation produces them
        # in a healthy stream. The counter is named for what it measures.
        first = _base_message()
        _with_diagnostic(first, seq=1)
        self.server.set_message(first)

        delivered = []
        self.stream.on_diagnostic(delivered.append)
        self.stream.start()

        self.assertTrue(self._wait_for(lambda: len(delivered) >= 1))
        self.assertEqual(self.stream.diagnostic_seq_gaps, 0)

        # seq 2 and 3 never arrive.
        jumped = _base_message()
        _with_diagnostic(jumped, seq=4)
        self.server.set_message(jumped)

        self.assertTrue(self._wait_for(lambda: self.stream.diagnostic_seq_gaps > 0))
        self.assertEqual(self.stream.diagnostic_seq_gaps, 2)

    def test_reports_diagnostics_the_robot_dropped(self):
        msg = _base_message()
        _with_diagnostic(msg, seq=1)
        msg.dropped_diagnostics = 3
        self.server.set_message(msg)

        self.stream.start()

        self.assertTrue(
            self._wait_for(lambda: self.stream.dropped_diagnostics_at_robot > 0)
        )
        # Reported by the robot rather than inferred from seq. This frame's
        # single diagnostic is contiguous, so no gap is recorded alongside it.
        self.assertEqual(self.stream.dropped_diagnostics_at_robot, 3)
        self.assertEqual(self.stream.diagnostic_seq_gaps, 0)

    # A control reply carries no records, so reading its absent current_fault as
    # "cleared" would drop the latch and make the next state broadcast re-fire
    # on_fault for a fault that never went away.
    def test_a_control_reply_does_not_clear_an_active_fault(self):
        self.server.set_message(_with_fault(_base_message(), _ROBOT_ESTOP, _TERMINAL))

        fired = []
        self.stream.on_fault(fired.append)
        self.stream.start()

        self.assertTrue(self._wait_for(lambda: self.stream.current_fault is not None))
        self.assertEqual(len(fired), 1)

        # Now the robot answers a TakeControl. Records must be untouched.
        self.server.set_message(_control_response_only())
        for _ in range(5):
            self.server.broadcast()
            time.sleep(0.02)

        self.assertIsNotNone(self.stream.current_fault)
        self.assertEqual(self.stream.current_fault.code, _ROBOT_ESTOP)
        self.assertEqual(len(fired), 1)

        # And the next real broadcast is not a second edge for the same code.
        self.server.set_message(_with_fault(_base_message(), _ROBOT_ESTOP, _TERMINAL))
        for _ in range(5):
            self.server.broadcast()
            time.sleep(0.02)

        self.assertEqual(len(fired), 1)

    # None means "no fault in the last broadcast", which before the first
    # broadcast is indistinguishable from "no fault" without this.
    def test_record_age_separates_unknown_from_clear(self):
        self.assertIsNone(self.stream.seconds_since_last_record)
        self.assertIsNone(self.stream.current_fault)

        self.server.set_message(_base_message())
        self.stream.start()

        self.assertTrue(
            self._wait_for(lambda: self.stream.seconds_since_last_record is not None)
        )
        # Now None genuinely means clear.
        self.assertIsNone(self.stream.current_fault)
        self.assertLess(self.stream.seconds_since_last_record, 3.0)

    def test_a_callback_that_throws_does_not_kill_the_stream(self):
        self.server.set_message(_with_fault(_base_message(), _OVERRUN))

        def explode(_fault):
            raise RuntimeError("client bug")

        self.stream.on_fault(explode)
        self.stream.start()

        self.assertTrue(self._wait_for(lambda: self.stream.current_fault is not None))
        self.assertTrue(self.stream.is_running())


if __name__ == "__main__":
    unittest.main()
