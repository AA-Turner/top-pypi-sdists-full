"""CameraStream and RobotStream's cameras, against a mock of
external-control-bot's TCP camera server and of the REST camera listing.

No real robot or external-control-bot needed.
"""

from __future__ import annotations

import contextlib
import json
import socket
import struct
import threading
import time
import unittest
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from standardbots.realtime import (
    CameraFrame,
    CameraStream,
    RobotStream,
)
from standardbots.realtime import robot_stream as robot_stream_module
from standardbots.realtime._proto.external_control_camera_pb2 import (
    CAMERA_STREAM_COLOR,
    CAMERA_STREAM_DEPTH,
    IMAGE_ENCODING_DEPTH_16UC1,
    IMAGE_ENCODING_DEPTH_16UC1_ZLIB,
    IMAGE_ENCODING_JPEG,
    CameraClientMessage,
    CameraServerMessage,
)

_HEADER = struct.Struct(">I")
WRIST = "123622270811"
SCENE = "CPES85300079"


def _stream(fps: float, width: int = 4, height: int = 2) -> dict:
    return {
        "width": width,
        "height": height,
        "fps": fps,
        "distortion_model": "plumb_bob",
        "d": [],
        "k": [600, 0, 2, 0, 600, 1, 0, 0, 1],
    }


class FakeCameraApi:
    """Serves GET /api/v1/cameras/connected the way botman does: camera-bot's
    own device fields as camera-bot sends them, plus key, color and depth."""

    def __init__(self) -> None:
        self.status = 200
        self.authorization: list = []
        self.cameras = [
            {
                "id": WRIST,
                "name": "RealSense D415",
                "type": 1,
                "modelName": "D415",
                "enabled": True,
                "availableStreams": [{"key": WRIST, "frameType": 1}],
                "key": "wrist_camera",
                "color": _stream(30),
                "depth": _stream(30),
            },
            {
                "id": SCENE,
                "type": 2,
                "enabled": True,
                "key": "scene_camera",
                "color": _stream(15, 0, 0),
                "depth": None,
            },
            {"id": "disabled", "type": 1, "enabled": False},
        ]
        api = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                api.authorization.append(self.headers.get("Authorization"))
                path = "/api/v1/cameras/connected?include_streams=true"
                if self.path != path or api.status != 200:
                    self.send_response(api.status if api.status != 200 else 404)
                    self.end_headers()
                    return
                body = json.dumps({"cameras": api.cameras}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_) -> None:
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()


class MockCameraServer:
    """Answers requests the way CameraStreamServer does, and lets a test push frames."""

    def __init__(self) -> None:
        self._listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._listener.bind(("127.0.0.1", 0))
        self._listener.listen(1)
        self.port = self._listener.getsockname()[1]
        self._conn: socket.socket | None = None
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self.requests: list[CameraClientMessage] = []
        self.refuse: dict[int, str] = {}
        self.reply_delay = 0.0
        self._connected = threading.Event()

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        if self._conn is not None:
            # close() alone sends no FIN while _serve is blocked reading it.
            with contextlib.suppress(OSError):
                self._conn.shutdown(socket.SHUT_RDWR)
            self._conn.close()
        self._listener.close()

    def wait_connected(self) -> None:
        assert self._connected.wait(2.0)

    def send(self, msg: CameraServerMessage) -> None:
        self.send_raw(msg.SerializeToString())

    def send_raw(self, body: bytes) -> None:
        assert self._conn is not None
        self._conn.sendall(_HEADER.pack(len(body)) + body)

    def send_frame(
        self,
        kind=CAMERA_STREAM_COLOR,
        encoding=IMAGE_ENCODING_JPEG,
        data: bytes = b"\xff\xd8jpeg",
        sequence: int = 1,
        timestamp_us: int | None = None,
        camera_id: str = WRIST,
    ) -> None:
        msg = CameraServerMessage()
        msg.frame.stream.camera_id = camera_id
        msg.frame.stream.kind = kind
        msg.frame.width = 4
        msg.frame.height = 2
        msg.frame.encoding = encoding
        msg.frame.data = data
        msg.frame.timestamp_us = (
            timestamp_us if timestamp_us is not None else 5_000_000 + sequence * 33_333
        )
        msg.frame.sequence = sequence
        self.send(msg)

    def subscribes(self) -> list:
        return [
            r.subscribe for r in self.requests if r.WhichOneof("payload") == "subscribe"
        ]

    def unsubscribes(self) -> list:
        return [
            r.unsubscribe
            for r in self.requests
            if r.WhichOneof("payload") == "unsubscribe"
        ]

    def _recv_exact(self, n: int) -> bytes | None:
        buf = b""
        while len(buf) < n:
            assert self._conn is not None
            chunk = self._conn.recv(n - len(buf))
            if not chunk:
                return None
            buf += chunk
        return buf

    def _serve(self) -> None:
        self._conn, _ = self._listener.accept()
        self._connected.set()
        while True:
            try:
                header = self._recv_exact(_HEADER.size)
                if header is None:
                    return
                body = self._recv_exact(_HEADER.unpack(header)[0])
            except OSError:
                return
            if body is None:
                return
            req = CameraClientMessage.FromString(body)
            self.requests.append(req)
            if self.reply_delay:
                time.sleep(self.reply_delay)
                self.reply_delay = 0.0
            reply = CameraServerMessage()
            payload = req.WhichOneof("payload")
            if payload == "subscribe":
                stream = req.subscribe.stream
                reply.subscribe_response.stream.CopyFrom(stream)
                reason = self.refuse.get(stream.kind)
                reply.subscribe_response.success = reason is None
                reply.subscribe_response.reason = reason or ""
            elif payload == "unsubscribe":
                reply.subscribe_response.stream.CopyFrom(req.unsubscribe.stream)
                reply.subscribe_response.success = True
            with contextlib.suppress(OSError):
                self.send(reply)


class CameraTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.server = MockCameraServer()
        self.server.start()
        self.api = FakeCameraApi()
        self.addCleanup(self.api.stop)
        self.cams = CameraStream(
            "127.0.0.1", port=self.server.port, token="secret", api_url=self.api.url
        )
        self.cams.start()
        self.server.wait_connected()

    def tearDown(self) -> None:
        self.cams.stop()
        self.server.stop()

    def _numpy(self):
        try:
            import numpy
        except ImportError:
            self.skipTest("numpy not installed")
        return numpy


class TestCameraStream(CameraTestCase):
    def test_cameras_are_listed_on_start(self) -> None:
        cameras = self.cams.cameras

        self.assertEqual(sorted(cameras), ["scene_camera", "wrist_camera"])
        wrist = cameras["wrist_camera"]
        self.assertEqual(wrist.camera_id, WRIST)
        assert wrist.color is not None and wrist.depth is not None
        self.assertEqual(wrist.color.k[0], 600)
        self.assertEqual(wrist.fps, 30)
        self.assertIsNone(cameras["scene_camera"].depth)
        self.assertEqual(self.api.authorization, ["Bearer secret"])

    def test_colour_only_by_default(self) -> None:
        self.cams.subscribe_camera("wrist_camera")

        [sub] = self.server.subscribes()
        self.assertEqual(sub.stream.camera_id, WRIST)
        self.assertEqual(sub.stream.kind, CAMERA_STREAM_COLOR)

    def test_depth_is_compressed_unless_asked(self) -> None:
        self.cams.subscribe_camera("wrist_camera", depth=True).close()
        self.cams.subscribe_camera(
            "wrist_camera", color=False, depth=True, compress_depth=False
        )

        depth = [
            s for s in self.server.subscribes() if s.stream.kind == CAMERA_STREAM_DEPTH
        ]
        self.assertEqual(depth[0].depth_encoding, IMAGE_ENCODING_DEPTH_16UC1_ZLIB)
        self.assertEqual(depth[1].depth_encoding, IMAGE_ENCODING_DEPTH_16UC1)

    def test_camera_id_works_as_a_key(self) -> None:
        sub = self.cams.subscribe_camera(WRIST)

        self.assertEqual(sub.name, "wrist_camera")

    def test_unknown_camera_or_stream_is_refused_locally(self) -> None:
        with self.assertRaises(KeyError):
            self.cams.subscribe_camera("nope")
        with self.assertRaisesRegex(ValueError, "no depth"):
            self.cams.subscribe_camera("scene_camera", depth=True)
        self.assertEqual(self.server.subscribes(), [])

    def test_refusal_undoes_the_streams_already_subscribed(self) -> None:
        self.server.refuse[CAMERA_STREAM_DEPTH] = "no depth size"

        with self.assertRaisesRegex(RuntimeError, "no depth size"):
            self.cams.subscribe_camera("wrist_camera", depth=True)

        [unsub] = self.server.unsubscribes()
        self.assertEqual(unsub.stream.kind, CAMERA_STREAM_COLOR)
        self.cams.subscribe_camera("wrist_camera")

    def test_a_camera_is_subscribed_once_at_a_time(self) -> None:
        sub = self.cams.subscribe_camera("wrist_camera")
        with self.assertRaisesRegex(RuntimeError, "already subscribed"):
            self.cams.subscribe_camera("wrist_camera")
        sub.close()
        self.cams.subscribe_camera("wrist_camera")

    def test_get_frame_waits_for_the_next_frame(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")
        timer = threading.Timer(0.1, self.server.send_frame, kwargs={"sequence": 9})
        timer.start()

        frame = wrist.get_frame()

        timer.join()
        self.assertEqual(frame.sequence, 9)
        self.assertEqual(frame.name, "wrist_camera")
        assert frame.color_image is not None
        self.assertEqual(frame.color_image.data, b"\xff\xd8jpeg")
        self.assertIsNone(frame.depth_image)
        self.assertIs(wrist.latest(), frame)

    def test_get_frame_times_out(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")

        with self.assertRaises(TimeoutError):
            wrist.get_frame(timeout=0.1)

    def test_colour_and_depth_of_one_capture_arrive_together(self) -> None:
        depth = bytes(range(16))
        wrist = self.cams.subscribe_camera("wrist_camera", depth=True)

        self.server.send_frame(
            CAMERA_STREAM_DEPTH,
            IMAGE_ENCODING_DEPTH_16UC1_ZLIB,
            zlib.compress(depth),
            4,
        )
        self.server.send_frame(sequence=4)

        frame = self._wait_latest(wrist)
        assert frame.depth_image is not None and frame.color_image is not None
        self.assertEqual(frame.sequence, 4)
        self.assertEqual(frame.depth_image.data, depth)
        self.assertEqual(frame.depth_image.encoding, "16UC1")

    def test_an_image_whose_partner_was_lost_arrives_alone(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera", depth=True)
        frames = wrist.frames()
        raw = bytes(16)

        self.server.send_frame(sequence=1)
        self.server.send_frame(CAMERA_STREAM_DEPTH, IMAGE_ENCODING_DEPTH_16UC1, raw, 2)
        self.server.send_frame(sequence=2)

        alone, pair = next(frames), next(frames)
        self.assertEqual(alone.sequence, 1)
        self.assertIsNone(alone.depth_image)
        self.assertEqual(pair.sequence, 2)
        self.assertIsNotNone(pair.depth_image)

    def test_depth_a_capture_behind_colour_still_pairs(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera", depth=True)
        frames = wrist.frames()
        raw = bytes(16)

        for kind, seq in (("c", 1), ("c", 2), ("d", 1), ("c", 3), ("d", 2), ("d", 3)):
            if kind == "c":
                self.server.send_frame(sequence=seq)
            else:
                self.server.send_frame(
                    CAMERA_STREAM_DEPTH, IMAGE_ENCODING_DEPTH_16UC1, raw, seq
                )

        got = [next(frames) for _ in range(3)]
        self.assertEqual([f.sequence for f in got], [1, 2, 3])
        self.assertTrue(all(f.color_image and f.depth_image for f in got))
        self.assertEqual(wrist.missed, 0)

    def test_depth_is_millimetres(self) -> None:
        np = self._numpy()
        wrist = self.cams.subscribe_camera("wrist_camera", color=False, depth=True)
        values = np.arange(8, dtype="<u2")

        self.server.send_frame(
            CAMERA_STREAM_DEPTH, IMAGE_ENCODING_DEPTH_16UC1, values.tobytes()
        )

        depth = self._wait_latest(wrist).depth
        self.assertEqual(depth.shape, (2, 4))
        self.assertEqual(depth[1, 3], 7)

    def test_frames_yields_every_frame_in_order(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")
        frames = wrist.frames()

        for seq in range(1, 6):
            self.server.send_frame(sequence=seq)

        self.assertEqual([next(frames).sequence for _ in range(5)], [1, 2, 3, 4, 5])
        self.assertEqual(frames.dropped, 0)

    def test_a_full_queue_drops_the_oldest(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")
        frames = wrist.frames(max_queue=2)

        for seq in range(1, 6):
            self.server.send_frame(sequence=seq)
        self._wait_for(lambda: (wrist.latest() or _NO_FRAME).sequence == 5)

        self.assertEqual([next(frames).sequence for _ in range(2)], [4, 5])
        self.assertEqual(frames.dropped, 3)

    def test_closing_ends_iteration_and_unsubscribes(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")
        frames = wrist.frames()
        self.server.send_frame(sequence=1)
        self._wait_latest(wrist)

        wrist.close()

        self.assertEqual([f.sequence for f in frames], [1])
        [unsub] = self.server.unsubscribes()
        self.assertEqual(unsub.stream.camera_id, WRIST)

    def test_frames_times_out(self) -> None:
        frames = self.cams.subscribe_camera("wrist_camera").frames(timeout=0.1)

        with self.assertRaises(TimeoutError):
            next(frames)

    def test_sequence_gaps_count_as_missed(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")

        for seq in (1, 2, 5, 6):
            self.server.send_frame(sequence=seq)
        self._wait_for(lambda: (wrist.latest() or _NO_FRAME).sequence == 6)

        self.assertEqual(wrist.missed, 2)

    def test_on_frame_callback(self) -> None:
        got: list[CameraFrame] = []
        done = threading.Event()
        wrist = self.cams.subscribe_camera("wrist_camera")
        wrist.on_frame(lambda frame: (got.append(frame), done.set()))

        self.server.send_frame()

        self.assertTrue(done.wait(2.0))
        self.assertEqual(got[0].camera.camera_id, WRIST)

    def test_colour_and_depth_callbacks_do_not_wait_for_each_other(self) -> None:
        colors, depths, frames = [], [], []
        got_color, got_frame = threading.Event(), threading.Event()
        wrist = self.cams.subscribe_camera("wrist_camera", depth=True)
        wrist.on_color(lambda image: (colors.append(image), got_color.set()))
        wrist.on_depth(depths.append)
        wrist.on_frame(lambda frame: (frames.append(frame), got_frame.set()))

        self.server.send_frame(sequence=1)

        self.assertTrue(got_color.wait(2.0))
        self.assertEqual((colors[0].kind, colors[0].sequence), ("color", 1))
        self.assertEqual((depths, frames), ([], []))

        self.server.send_frame(
            CAMERA_STREAM_DEPTH, IMAGE_ENCODING_DEPTH_16UC1, bytes(16), sequence=1
        )

        self.assertTrue(got_frame.wait(2.0))
        self.assertEqual([d.sequence for d in depths], [1])
        self.assertIsNotNone(frames[0].color_image)
        self.assertIsNotNone(frames[0].depth_image)

    def test_a_full_size_depth_frame_arrives_intact(self) -> None:
        payload = bytes(range(256)) * (1280 * 720 * 2 // 256)
        wrist = self.cams.subscribe_camera(
            "wrist_camera", color=False, depth=True, compress_depth=False
        )

        self.server.send_frame(
            CAMERA_STREAM_DEPTH, IMAGE_ENCODING_DEPTH_16UC1, payload, sequence=1
        )

        self.assertEqual(wrist.get_frame(timeout=2.0).depth_image.data, payload)

    def test_a_raising_colour_callback_does_not_stop_frames(self) -> None:
        got = threading.Event()
        wrist = self.cams.subscribe_camera("wrist_camera")
        wrist.on_color(lambda _image: 1 / 0)
        wrist.on_frame(lambda _frame: got.set())

        self.server.send_frame()

        self.assertTrue(got.wait(2.0))

    def test_close_from_a_frame_callback_does_not_stall_the_stream(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")
        scene = self.cams.subscribe_camera("scene_camera")
        closed = threading.Event()

        def on_wrist(_frame) -> None:
            wrist.close()
            closed.set()

        wrist.on_frame(on_wrist)
        scene_frames = scene.frames(timeout=2.0)
        self.server.send_frame(sequence=1)
        self.assertTrue(closed.wait(2.0))
        start = time.monotonic()
        self.server.send_frame(camera_id=SCENE, sequence=1)

        self.assertEqual(next(scene_frames).sequence, 1)
        self.assertLess(time.monotonic() - start, 1.0)
        self._wait_for(lambda: len(self.server.unsubscribes()) == 1)

    def test_resubscribing_waits_for_an_unsubscribe_from_a_callback(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")
        closed = threading.Event()

        def on_wrist(_frame) -> None:
            wrist.close()
            closed.set()

        send_unsubscribes = CameraStream._send_unsubscribes

        def late(stream, *args) -> None:
            time.sleep(0.2)
            send_unsubscribes(stream, *args)

        wrist.on_frame(on_wrist)
        with mock.patch.object(CameraStream, "_send_unsubscribes", late):
            self.server.send_frame(sequence=1)
            self.assertTrue(closed.wait(2.0))
            again = self.cams.subscribe_camera("wrist_camera")

        self.assertEqual(
            [r.WhichOneof("payload") for r in self.server.requests],
            ["subscribe", "unsubscribe", "subscribe"],
        )
        self.server.send_frame(sequence=2)
        self.assertEqual(self._wait_latest(again).sequence, 2)

    def test_a_stale_receive_thread_leaves_a_restarted_stream_alone(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")

        class _ClosedSocket:
            def recv(self, _n):
                raise OSError("closed")

        self.cams._recv_loop(_ClosedSocket())

        self.assertTrue(self.cams.is_running())
        self.server.send_frame(sequence=4)
        self.assertEqual(wrist.get_frame(timeout=2.0).sequence, 4)

    def test_server_closing_ends_subscriptions(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")
        frames = wrist.frames()

        self.server.stop()

        with self.assertRaises(RuntimeError):
            wrist.get_frame(timeout=2.0)
        self.assertEqual(list(frames), [])
        self.assertFalse(self.cams.is_running())

    def test_late_reply_to_a_timed_out_request_is_skipped(self) -> None:
        self.server.reply_delay = 0.3
        with self.assertRaises(TimeoutError):
            self.cams.subscribe_camera("wrist_camera", timeout=0.1)
        self.server.refuse[CAMERA_STREAM_COLOR] = "no such stream"

        # The late success for the wrist must not be read as this answer.
        with self.assertRaises(RuntimeError):
            self.cams.subscribe_camera("scene_camera")

    def test_a_timed_out_subscribe_is_undone_on_the_robot(self) -> None:
        self.server.reply_delay = 0.3
        with self.assertRaises(TimeoutError):
            self.cams.subscribe_camera("wrist_camera", timeout=0.1)

        deadline = time.monotonic() + 2.0
        while not self.server.unsubscribes() and time.monotonic() < deadline:
            time.sleep(0.02)
        [unsub] = self.server.unsubscribes()
        self.assertEqual(
            (unsub.stream.camera_id, unsub.stream.kind), (WRIST, CAMERA_STREAM_COLOR)
        )

    def test_colour_and_depth_with_separate_counters_pair_by_capture_time(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera", depth=True)
        frames = wrist.frames(timeout=2.0)

        for i in range(3):
            ts = 5_000_000 + i * 33_333
            self.server.send_frame(sequence=100 + i, timestamp_us=ts)
            self.server.send_frame(
                CAMERA_STREAM_DEPTH,
                IMAGE_ENCODING_DEPTH_16UC1,
                bytes(16),
                sequence=7 + i,
                timestamp_us=ts,
            )
        got = [next(frames) for _ in range(3)]

        for frame in got:
            self.assertIsNotNone(frame.color_image)
            self.assertIsNotNone(frame.depth_image)
            self.assertEqual(
                frame.color_image.timestamp_us, frame.depth_image.timestamp_us
            )
        self.assertEqual(wrist.missed, 0)

    def test_missed_counts_skipped_captures_but_not_late_ones(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")
        frames = wrist.frames(timeout=2.0)

        for seq in (1, 2, 5, 3):
            self.server.send_frame(sequence=seq)
        for _ in range(4):
            next(frames)

        self.assertEqual(wrist.missed, 2)

    def test_corrupt_depth_raises_on_access(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera", color=False, depth=True)

        self.server.send_frame(
            CAMERA_STREAM_DEPTH, IMAGE_ENCODING_DEPTH_16UC1_ZLIB, b"bad"
        )

        image = self._wait_latest(wrist).depth_image
        assert image is not None
        with self.assertRaisesRegex(ValueError, "corrupt"):
            _ = image.data
        self.assertTrue(self.cams.is_running())

    def test_unparseable_message_stops_the_stream(self) -> None:
        wrist = self.cams.subscribe_camera("wrist_camera")

        self.server.send_raw(b"\xff\xff\xff")

        with self.assertRaises(RuntimeError):
            wrist.get_frame(timeout=2.0)
        self.assertFalse(self.cams.is_running())

    def _wait_latest(self, sub) -> CameraFrame:
        """The frame the mock just pushed; get_frame() would wait for the one after."""
        self._wait_for(lambda: sub.latest() is not None)
        return sub.latest()

    def _wait_for(self, predicate) -> None:
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(0.01)
        self.fail("timed out")


class _NoFrame:
    sequence = -1


_NO_FRAME = _NoFrame()


class TestCameraListing(unittest.TestCase):
    def test_a_failed_listing_fails_start(self) -> None:
        server = MockCameraServer()
        server.start()
        self.addCleanup(server.stop)
        api = FakeCameraApi()
        self.addCleanup(api.stop)
        api.status = 401
        cams = CameraStream("127.0.0.1", port=server.port, api_url=api.url)

        with self.assertRaises(RuntimeError):
            cams.start()
        self.assertFalse(cams.is_running())


class TestRobotStreamCameras(unittest.TestCase):
    def setUp(self) -> None:
        self.server = MockCameraServer()
        self.server.start()
        patcher = mock.patch.object(
            robot_stream_module,
            "CameraStream",
            self._camera_stream,
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.tokens: list = []
        self.robot = RobotStream("127.0.0.1", token="secret")

    def _camera_stream(self, host, token=None) -> CameraStream:
        self.tokens.append(token)
        api = FakeCameraApi()
        self.addCleanup(api.stop)
        return CameraStream(host, port=self.server.port, api_url=api.url)

    def tearDown(self) -> None:
        self.robot.stop()
        self.server.stop()

    def test_cameras_connect_on_first_use_and_close_with_the_stream(self) -> None:
        self.assertEqual(sorted(self.robot.cameras), ["scene_camera", "wrist_camera"])
        self.assertEqual(self.tokens, ["secret"])
        wrist = self.robot.subscribe_camera("wrist_camera", depth=True)
        cams = self.robot.camera_stream()

        self.robot.stop()

        self.assertFalse(cams.is_running())
        with self.assertRaises(RuntimeError):
            wrist.get_frame(timeout=1.0)


if __name__ == "__main__":
    unittest.main()
