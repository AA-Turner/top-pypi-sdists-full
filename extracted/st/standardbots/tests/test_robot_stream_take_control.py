"""take_control() subscription-confirmation semantics (Subscribe→TakeControl race).

UDP gives no ordering guarantee between the fire-and-forget Subscribe and a
TakeControl sent right after it: the server can process TakeControl first and
reject it with "not subscribed" (UdpExternalController only grants the writer
slot to senders in its readers list). A state broadcast is the one proof of
registration — the server broadcasts state only to readers — so take_control()
must wait for a broadcast before requesting control.

It also pins how a rejection that answers no request (the server revoking
control) is told apart from the reply to the caller's own request.
"""

import socket
import threading
import time
import unittest
from unittest import mock

from standardbots.realtime import RobotStream
from standardbots.realtime._proto.external_control_pb2 import (
    ClientMessage,
    ServerMessage,
)


class MockControlServer:
    """Mimics UdpExternalController's reader/writer arbitration.

    Args:
        drop_subscribes: number of leading Subscribe datagrams to ignore,
            simulating UDP loss/reordering ahead of a TakeControl.
        silent: receive and ignore everything — an unreachable/older server
            that never sends ControlResponses or broadcasts.
    """

    def __init__(self, drop_subscribes: int = 0, silent: bool = False):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(0.1)
        self.sock.bind(("127.0.0.1", 0))
        self.port = self.sock.getsockname()[1]
        self.readers: "set" = set()
        self.writer = None
        self.rejections: "list[str]" = []
        # When set, every TakeControl is refused with this reason.
        self.refuse_take_reason = None
        # When set, each TakeControl's sender is appended to held instead of
        # being answered; the test answers it later with reply().
        self.hold_replies = False
        self.held: "list" = []
        self._drop_subscribes = drop_subscribes
        self._silent = silent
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

    def _broadcast_state(self, addr):
        msg = ServerMessage()
        msg.joints.name.extend([f"j{i}" for i in range(6)])
        msg.joints.position.extend([0.0] * 6)
        msg.timestamp_us = 1
        self.sock.sendto(msg.SerializeToString(), addr)

    def revoke(self, reason: str):
        """Drop the writer and send what the server sends when a session ends:
        a lone ControlResponse rejection that answers no request.

        Sent to every reader, so a test can also aim it at a client that holds
        no control.
        """
        self.writer = None
        msg = ServerMessage()
        msg.control_response.success = False
        msg.control_response.reason = reason
        for reader in list(self.readers):
            self.sock.sendto(msg.SerializeToString(), reader)

    def reply(self, addr, success: bool, reason: str = ""):
        """Answer a held request with a ControlResponse."""
        msg = ServerMessage()
        msg.control_response.success = success
        msg.control_response.reason = reason
        self.sock.sendto(msg.SerializeToString(), addr)

    def _loop(self):
        while self._running:
            try:
                data, addr = self.sock.recvfrom(65535)
            except socket.timeout:
                # Periodic broadcast keeps registered readers fed even when
                # the client isn't sending, mirroring the real state stream.
                for reader in list(self.readers):
                    self._broadcast_state(reader)
                continue
            except OSError:
                break

            if self._silent:
                continue

            envelope = ClientMessage()
            envelope.ParseFromString(data)
            kind = envelope.WhichOneof("payload")

            if kind == "subscribe":
                if self._drop_subscribes > 0:
                    self._drop_subscribes -= 1
                    continue
                self.readers.add(addr)
                self._broadcast_state(addr)
            elif kind == "take_control":
                if self.hold_replies:
                    self.held.append(addr)
                    continue
                reply = ServerMessage()
                if self.refuse_take_reason is not None:
                    reply.control_response.success = False
                    reply.control_response.reason = self.refuse_take_reason
                elif addr in self.readers:
                    self.writer = addr
                    reply.control_response.success = True
                else:
                    self.rejections.append("not subscribed")
                    reply.control_response.success = False
                    reply.control_response.reason = "not subscribed"
                self.sock.sendto(reply.SerializeToString(), addr)
            elif kind == "release_control":
                if self.writer == addr:
                    self.writer = None
                reply = ServerMessage()
                reply.control_response.success = True
                self.sock.sendto(reply.SerializeToString(), addr)


class TestTakeControlSubscriptionRace(unittest.TestCase):
    def _make_stream(self, server: MockControlServer) -> RobotStream:
        for target, value in (
            ("standardbots.realtime.robot_stream._PORT", server.port),
            ("standardbots.realtime.robot_stream._SUBSCRIBE_RETRY_INTERVAL", 0.05),
        ):
            patcher = mock.patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        stream = RobotStream("127.0.0.1")
        self.addCleanup(stream.stop)
        return stream

    def test_take_control_survives_a_lost_subscribe(self):
        """A TakeControl racing a lost/reordered Subscribe must still succeed.

        The first Subscribe never reaches the server; without waiting for a
        state broadcast the immediate TakeControl arrives unsubscribed and is
        hard-rejected (the 2-in-10 field failure). take_control() must wait
        for the broadcast that proves registration, then request control.
        """
        server = MockControlServer(drop_subscribes=1)
        server.start()
        self.addCleanup(server.stop)

        stream = self._make_stream(server)
        stream.start()

        stream.take_control(timeout=2.0)  # must not raise

        self.assertIsNotNone(server.writer)

    def test_take_control_falls_back_when_server_never_responds(self):
        """Old/unresponsive server: fire-and-forget compat path must survive.

        No broadcasts and no ControlResponses ever arrive — take_control()
        waits out the confirmation window, sends anyway, and returns without
        raising (backward compatibility with servers that predate
        ControlResponse).
        """
        server = MockControlServer(silent=True)
        server.start()
        self.addCleanup(server.stop)

        stream = self._make_stream(server)
        stream.start()

        stream.take_control(timeout=0.3)  # must not raise

    def test_a_stop_during_the_fallback_leaves_no_control(self):
        """A stop() landing between the timeout and the fallback's assumed
        success must not leave has_control set on a stopped stream.
        """
        server = MockControlServer(silent=True)
        server.start()
        self.addCleanup(server.stop)

        stream = self._make_stream(server)
        stream.start()
        wait = stream._wait_for_control_response

        def wait_then_stop(*args, **kwargs):
            try:
                wait(*args, **kwargs)
            finally:
                stream.stop()

        with mock.patch.object(stream, "_wait_for_control_response", wait_then_stop):
            stream.take_control(timeout=0.3)  # must not raise

        self.assertFalse(stream.has_control)


class TestControlLost(unittest.TestCase):
    """A rejection that answers no request is the server revoking control."""

    _REASON = "external-control session ended"

    def setUp(self):
        self.server = MockControlServer()
        self.server.start()
        self.addCleanup(self.server.stop)
        patcher = mock.patch(
            "standardbots.realtime.robot_stream._PORT", self.server.port
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.stream = RobotStream("127.0.0.1")
        self.addCleanup(self.stream.stop)
        self.lost: "list[str]" = []
        self.stream.on_control_lost(self.lost.append)
        self.stream.start()

    def _wait_for(self, predicate, timeout: float = 3.0) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return True
            time.sleep(0.02)
        return False

    def _drain(self):
        # The server sends in order and broadcasts about every 100 ms, so two
        # fresh broadcasts mean everything sent before them was handled.
        self.stream.get_joints(timeout=2.0)
        self.stream.get_joints(timeout=2.0)

    def test_a_revocation_reports_control_lost_once(self):
        self.stream.take_control(timeout=2.0)
        self.assertTrue(self.stream.has_control)

        self.server.revoke(self._REASON)

        self.assertTrue(self._wait_for(lambda: self.lost))
        self._drain()
        self.assertEqual(self.lost, [self._REASON])
        self.assertFalse(self.stream.has_control)
        self.assertEqual(self.stream.control_lost_reason, self._REASON)

    def test_take_control_after_a_revocation_is_not_poisoned(self):
        self.stream.take_control(timeout=2.0)
        self.server.revoke(self._REASON)
        self.assertTrue(self._wait_for(lambda: self.lost))

        self.stream.take_control(timeout=2.0)  # must not raise

        self.assertIsNotNone(self.server.writer)
        self.assertTrue(self.stream.has_control)
        self.assertIsNone(self.stream.control_lost_reason)

    def test_a_refused_take_control_raises_and_is_not_control_lost(self):
        self.stream.take_control(timeout=2.0)
        self.server.refuse_take_reason = "another client already has control"

        with self.assertRaisesRegex(RuntimeError, "another client already has"):
            self.stream.take_control(timeout=2.0)

        self._drain()
        self.assertEqual(self.lost, [])

    def test_a_refused_take_control_clears_has_control(self):
        self.stream.take_control(timeout=2.0)
        self.assertTrue(self.stream.has_control)
        self.server.refuse_take_reason = "another client already has control"

        with self.assertRaisesRegex(RuntimeError, "another client already has"):
            self.stream.take_control(timeout=2.0)

        self.assertFalse(self.stream.has_control)

    def test_overlapping_requests_each_reach_a_caller(self):
        """Two take_control() calls wait at once. Once the first reply retires
        one of them, the second reply (a refusal) must still reach the caller
        left waiting, not on_control_lost.
        """
        self.stream.take_control(timeout=2.0)
        self.server.hold_replies = True
        outcomes: "list[str]" = []

        def take():
            try:
                self.stream.take_control(timeout=2.0)
                outcomes.append("granted")
            except RuntimeError as exc:
                outcomes.append(str(exc))

        callers = [threading.Thread(target=take, daemon=True) for _ in range(2)]
        callers[0].start()
        self.assertTrue(self._wait_for(lambda: len(self.server.held) == 1))
        callers[1].start()
        self.assertTrue(self._wait_for(lambda: len(self.server.held) == 2))
        addr = self.server.held[0]

        self.server.reply(addr, success=True)
        self.assertTrue(self._wait_for(lambda: len(outcomes) == 1))
        self.server.reply(
            addr, success=False, reason="another client already has control"
        )
        for caller in callers:
            caller.join(timeout=3.0)

        self.assertEqual(outcomes[0], "granted")
        self.assertRegex(outcomes[1], "rejected by server: another client already")
        self._drain()
        self.assertEqual(self.lost, [])

    def test_a_rejection_while_not_holding_control_is_ignored(self):
        self.stream.take_control(timeout=2.0)
        self.stream.release_control()
        self.assertFalse(self.stream.has_control)

        self.server.revoke(self._REASON)

        self._drain()
        self.assertEqual(self.lost, [])
        self.assertIsNone(self.stream.control_lost_reason)
