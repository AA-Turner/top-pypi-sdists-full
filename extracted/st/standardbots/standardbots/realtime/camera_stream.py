"""CameraStream — camera frames from external-control-bot over TCP.

Usually reached through :class:`~standardbots.realtime.RobotStream`::

    with RobotStream("192.168.1.100", token=API_TOKEN) as rs:
        print(list(rs.cameras))             # ["wrist_camera", ...]
        with rs.subscribe_camera("wrist_camera", depth=True) as wrist:
            frame = wrist.get_frame()
            rgb, depth_mm = frame.color, frame.depth

            wrist.on_frame(record)   # a capture's colour and depth, together
            wrist.on_color(show)     # each colour image as soon as it arrives
            wrist.on_depth(measure)  # each depth image as soon as it arrives

Depth reaches the robot a few milliseconds after its colour, so ``on_frame``
waits for both; ``on_color`` and ``on_depth`` do not wait.

A client that needs only cameras can use CameraStream the same way::

    with CameraStream("192.168.1.100", token=API_TOKEN) as cams:
        with cams.subscribe_camera("wrist_camera") as wrist:
            for frame in wrist.frames():
                ...

The cameras, their names and calibration come from the robot's REST API
(``GET /api/v1/cameras/connected``), which takes an API token; the frames come
over TCP. Reading cameras
needs no ``take_control()`` and no external-control session.
``CameraFrame.timestamp_us`` is on the same clock as the timestamps
``RobotStream`` reports.

The robot sends each client only the newest frame of a stream: a client that
cannot keep up skips frames rather than falling behind, and the skipped frames
are counted in ``CameraSubscription.missed``.
"""

from __future__ import annotations

import contextlib
import json
import logging
import socket
import struct
import threading
import zlib
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

import urllib3

from ..auto_generated import models
from ._proto.external_control_camera_pb2 import (  # type: ignore[attr-defined]
    CAMERA_STREAM_COLOR,
    CAMERA_STREAM_DEPTH,
    IMAGE_ENCODING_DEPTH_16UC1,
    IMAGE_ENCODING_DEPTH_16UC1_ZLIB,
    IMAGE_ENCODING_JPEG,
    CameraClientMessage,
    CameraServerMessage,
)

logger = logging.getLogger(__name__)

_PORT = 30100
_API_PORT = 3000
_CAMERAS_PATH = "/api/v1/cameras/connected?include_streams=true"
_API_TIMEOUT = 5.0
_CONNECT_TIMEOUT = 5.0
_RECV_TIMEOUT = 0.5  # seconds — how often the receive loop checks for stop()
_GET_TIMEOUT = 5.0
_HEADER = struct.Struct(">I")
_PAIRING_DEPTH = 4  # images per kind held while waiting for their partner
_QUEUE_SECONDS = 2.0
_DEFAULT_QUEUE = 60

#: ``"color"`` or ``"depth"``.
StreamKind = str
_KIND_TO_WIRE = {"color": CAMERA_STREAM_COLOR, "depth": CAMERA_STREAM_DEPTH}
_WIRE_TO_KIND = {v: k for k, v in _KIND_TO_WIRE.items()}


@dataclass(frozen=True)
class CameraIntrinsics:
    """Calibration of one stream, as in ``sensor_msgs/CameraInfo``."""

    width: int
    height: int
    distortion_model: str
    #: Distortion coefficients.
    d: tuple[float, ...]
    #: 3x3 row-major intrinsic matrix ``[fx 0 cx; 0 fy cy; 0 0 1]``; empty
    #: when the camera reports no intrinsics.
    k: tuple[float, ...]
    #: Configured frame rate; 0 when unknown.
    fps: float


@dataclass(frozen=True)
class Camera:
    #: Unique ``[a-z0-9_]`` key from the camera's name in the robot's equipment
    #: settings, valid as a ROS name. Changes if the camera is renamed.
    name: str
    #: The camera's serial or device id. Stable across renames.
    camera_id: str
    #: ``None`` when the camera has no colour stream.
    color: CameraIntrinsics | None
    #: ``None`` when the camera has no depth stream.
    depth: CameraIntrinsics | None

    @property
    def fps(self) -> float:
        stream = self.color or self.depth
        return stream.fps if stream else 0.0


class RawImage:
    """One stream's image as the robot sent it."""

    __slots__ = (
        "kind",
        "width",
        "height",
        "timestamp_us",
        "sequence",
        "_payload",
        "_zlib",
        "_lock",
    )

    def __init__(self, kind, width, height, payload, zlib_compressed, wire) -> None:
        self.kind: StreamKind = kind
        self.width: int = width
        self.height: int = height
        #: Capture time, microseconds on the robot's monotonic clock.
        self.timestamp_us: int = wire.timestamp_us
        #: The camera's frame counter.
        self.sequence: int = wire.sequence
        self._payload: bytes = payload
        self._zlib = zlib_compressed
        # One image can reach on_depth and get_frame() callers at once.
        self._lock = threading.Lock() if zlib_compressed else None

    @property
    def encoding(self) -> str:
        """``"jpeg"`` for colour; ``"16UC1"`` for depth: little-endian uint16
        millimetres, row-major, 0 for no reading."""
        return "jpeg" if self.kind == "color" else "16UC1"

    @property
    def data(self) -> bytes:
        """The JPEG file, or the depth pixels. Depth sent compressed is
        decompressed here, on first access."""
        if self._lock is not None:
            with self._lock:
                if self._zlib:
                    try:
                        self._payload = zlib.decompress(self._payload)
                    except zlib.error as e:
                        raise ValueError("the robot sent a corrupt depth frame") from e
                    self._zlib = False
        return self._payload

    def to_numpy(self):
        """``uint8`` RGB ``(height, width, 3)`` for colour, ``uint16``
        millimetres ``(height, width)`` for depth. Needs numpy, and OpenCV or
        Pillow for JPEG."""
        import numpy as np

        if self.kind == "depth":
            return np.frombuffer(self.data, dtype="<u2").reshape(
                self.height, self.width
            )
        try:
            import cv2

            bgr = cv2.imdecode(
                np.frombuffer(self.data, dtype=np.uint8), cv2.IMREAD_COLOR
            )
            return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        except ImportError:
            pass
        try:
            import io

            from PIL import Image

            return np.asarray(Image.open(io.BytesIO(self.data)).convert("RGB"))
        except ImportError as e:
            raise ImportError("decoding JPEG needs OpenCV or Pillow") from e


class CameraFrame:
    """One capture of a camera: its colour image, depth image, or both.

    ``color`` and ``depth`` decode on first access and are then cached.
    """

    def __init__(
        self, camera: Camera, color: RawImage | None, depth: RawImage | None
    ) -> None:
        self.camera = camera
        self.color_image = color
        self.depth_image = depth
        first = color or depth
        assert first is not None
        #: Capture time, microseconds on the robot's monotonic clock.
        self.timestamp_us: int = first.timestamp_us
        #: The camera's frame counter.
        self.sequence: int = first.sequence
        self._color = None
        self._depth = None

    @property
    def name(self) -> str:
        return self.camera.name

    @property
    def color(self):
        """``uint8`` RGB ``(height, width, 3)``, or ``None`` without colour."""
        if self._color is None and self.color_image is not None:
            self._color = self.color_image.to_numpy()
        return self._color

    @property
    def depth(self):
        """``uint16`` millimetres ``(height, width)``, or ``None`` without depth."""
        if self._depth is None and self.depth_image is not None:
            self._depth = self.depth_image.to_numpy()
        return self._depth


class _FrameQueue:
    def __init__(self, maxlen: int) -> None:
        self._q: deque[CameraFrame] = deque()
        self._maxlen = max(1, maxlen)
        self._cond = threading.Condition()
        self._closed = False
        self.dropped = 0

    def push(self, frame: CameraFrame) -> None:
        with self._cond:
            if len(self._q) == self._maxlen:
                self._q.popleft()
                self.dropped += 1
            self._q.append(frame)
            self._cond.notify()

    def pop(self, timeout: float) -> CameraFrame:
        with self._cond:
            if not self._cond.wait_for(lambda: self._q or self._closed, timeout):
                raise TimeoutError("Timed out waiting for a camera frame")
            if not self._q:
                raise StopIteration
            return self._q.popleft()

    def close(self) -> None:
        with self._cond:
            self._closed = True
            self._cond.notify_all()


class FrameIterator:
    """Every frame a subscription receives, in order. See
    :meth:`CameraSubscription.frames`."""

    def __init__(self, sub: CameraSubscription, queue: _FrameQueue, timeout: float):
        self._sub = sub
        self._q = queue
        self._timeout = timeout

    @property
    def dropped(self) -> int:
        """Frames received but discarded because this iterator fell
        ``max_queue`` behind."""
        return self._q.dropped

    def __iter__(self) -> FrameIterator:
        return self

    def __next__(self) -> CameraFrame:
        return self._q.pop(self._timeout)

    def __enter__(self) -> FrameIterator:
        return self

    def __exit__(self, *_) -> None:
        self.close()

    def close(self) -> None:
        self._sub._remove_queue(self._q)
        self._q.close()

    def __del__(self) -> None:
        self.close()


class CameraSubscription:
    """Frames from one camera. Returned by ``subscribe_camera()``; closing it
    unsubscribes."""

    def __init__(
        self, stream: CameraStream, camera: Camera, color: bool, depth: bool
    ) -> None:
        self.camera = camera
        self._stream = stream
        self._kinds = tuple(k for k, on in (("color", color), ("depth", depth)) if on)
        self._cond = threading.Condition()
        self._latest: CameraFrame | None = None
        self._seq = 0
        self._pending: dict[str, list[RawImage]] = {"color": [], "depth": []}
        # Gaps are counted on one kind only: a lone image of the other kind
        # carries its own stream's counter.
        self._counted_kind = self._kinds[0] if self._kinds else "color"
        self._last_sequence: int | None = None
        self._queues: list[_FrameQueue] = []
        self._callbacks: list[Callable[[CameraFrame], None]] = []
        self._image_callbacks: dict[str, list[Callable[[RawImage], None]]] = {
            "color": [],
            "depth": [],
        }
        self._closed = False
        #: Frames the robot captured that never reached this subscription,
        #: skipped while the link or this client was behind.
        self.missed = 0

    @property
    def name(self) -> str:
        return self.camera.name

    def __enter__(self) -> CameraSubscription:
        return self

    def __exit__(self, *_) -> None:
        self.close()

    def close(self) -> None:
        """Unsubscribe. Iterators from ``frames()`` end once drained."""
        if self._closed:
            return
        self._stream._unsubscribe(self)
        self._end()

    def latest(self) -> CameraFrame | None:
        """The most recent frame, or ``None`` before the first."""
        with self._cond:
            return self._latest

    def get_frame(self, timeout: float = _GET_TIMEOUT) -> CameraFrame:
        """Block until the next frame arrives."""
        with self._cond:
            seq = self._seq
            if not self._cond.wait_for(
                lambda: self._seq != seq or self._closed, timeout
            ):
                raise TimeoutError(f"Timed out waiting for a frame from {self.name}")
            if self._seq == seq:
                raise RuntimeError(f"the subscription to {self.name} has ended")
            assert self._latest is not None
            return self._latest

    def on_frame(self, callback: Callable[[CameraFrame], None]) -> None:
        """Call ``callback`` with every frame, on the receive thread. A slow
        callback holds up every camera on this connection."""
        self._callbacks.append(callback)

    def on_color(self, callback: Callable[[RawImage], None]) -> None:
        """Call ``callback`` with each colour image the moment it arrives,
        without waiting for its depth, on the receive thread.
        ``image.to_numpy()`` decodes it."""
        self._image_callbacks["color"].append(callback)

    def on_depth(self, callback: Callable[[RawImage], None]) -> None:
        """Call ``callback`` with each depth image the moment it arrives,
        without waiting for its colour, on the receive thread.
        ``image.to_numpy()`` decodes it."""
        self._image_callbacks["depth"].append(callback)

    def frames(
        self, max_queue: int | None = None, timeout: float = _GET_TIMEOUT
    ) -> FrameIterator:
        """Iterate over every frame received from now on, in order.

        Frames wait in a queue of up to ``max_queue`` (by default two seconds
        of frames); past that the oldest are discarded and counted in the
        iterator's ``dropped``. Each call has its own queue. Iteration ends when
        the subscription closes, and raises ``TimeoutError`` after ``timeout``
        seconds without a frame.
        """
        if max_queue is None:
            fps = self.camera.fps
            max_queue = int(fps * _QUEUE_SECONDS) if fps > 0 else _DEFAULT_QUEUE
        queue = _FrameQueue(max_queue)
        with self._cond:
            if self._closed:
                queue.close()
            else:
                self._queues.append(queue)
        return FrameIterator(self, queue, timeout)

    def _remove_queue(self, queue: _FrameQueue) -> None:
        with self._cond:
            if queue in self._queues:
                self._queues.remove(queue)

    def _end(self) -> None:
        with self._cond:
            self._closed = True
            queues, self._queues = self._queues, []
            self._cond.notify_all()
        for q in queues:
            q.close()

    def _on_image(self, image: RawImage) -> None:
        """Receive thread: pair colour and depth of one capture, then deliver."""
        if image.kind not in self._kinds:
            return
        for cb in self._image_callbacks[image.kind]:
            try:
                cb(image)
            except Exception:
                logger.exception("CameraSubscription: %s callback raised", image.kind)
        if len(self._kinds) == 1:
            self._deliver(self._frame({image.kind: image}))
            return
        # Each kind arrives in order, but depth can run a capture or two behind
        # colour. An image is delivered alone only once its partner can no
        # longer arrive, so one lost image cannot stall the camera.
        mine = self._pending[image.kind]
        others = self._pending["depth" if image.kind == "color" else "color"]
        match = next(
            (i for i, other in enumerate(others) if self._same_capture(image, other)),
            None,
        )
        alone: list[RawImage] = []
        partner = None
        if match is not None:
            partner = others[match]
            alone += others[:match] + mine
            del others[: match + 1]
            mine.clear()
        else:
            alone += [o for o in others if o.timestamp_us < image.timestamp_us]
            others[:] = [o for o in others if o.timestamp_us >= image.timestamp_us]
            mine.append(image)
            if len(mine) > _PAIRING_DEPTH:
                alone.append(mine.pop(0))
        for single in sorted(alone, key=lambda i: i.timestamp_us):
            self._deliver(self._frame({single.kind: single}))
        if partner is not None:
            self._deliver(self._frame({image.kind: image, partner.kind: partner}))

    def _frame(self, images: dict[str, RawImage]) -> CameraFrame:
        return CameraFrame(self.camera, images.get("color"), images.get("depth"))

    def _same_capture(self, a: RawImage, b: RawImage) -> bool:
        # By capture time, not sequence: some cameras number colour and depth
        # with separate counters.
        fps = self.camera.fps
        tolerance_us = 0.5e6 / fps if fps > 0 else 10_000
        return abs(a.timestamp_us - b.timestamp_us) <= tolerance_us

    def _deliver(self, frame: CameraFrame) -> None:
        counted = (
            frame.color_image if self._counted_kind == "color" else frame.depth_image
        )
        last = self._last_sequence
        if counted is not None and (last is None or counted.sequence > last):
            if last is not None:
                self.missed += counted.sequence - last - 1
            self._last_sequence = counted.sequence
        with self._cond:
            if self._closed:
                return
            self._latest = frame
            self._seq += 1
            queues = list(self._queues)
            self._cond.notify_all()
        for q in queues:
            q.push(frame)
        for cb in self._callbacks:
            try:
                cb(frame)
            except Exception:
                logger.exception("CameraSubscription: frame callback raised")


def _intrinsics(raw: dict | None) -> CameraIntrinsics | None:
    if not raw:
        return None
    info = models.parse_camera_stream_info(raw)
    return CameraIntrinsics(
        width=info.width or 0,
        height=info.height or 0,
        distortion_model=info.distortion_model or "",
        d=tuple(info.d or ()),
        k=tuple(info.k or ()),
        fps=info.fps or 0.0,
    )


def _camera(raw: dict) -> Camera | None:
    """A camera the stream can serve, or None for a disabled or streamless one."""
    color, depth = _intrinsics(raw.get("color")), _intrinsics(raw.get("depth"))
    key, camera_id = raw.get("key"), raw.get("id")
    if not key or not camera_id or (color is None and depth is None):
        return None
    return Camera(name=key, camera_id=camera_id, color=color, depth=depth)


class CameraStream:
    """TCP client for external-control-bot's camera frames.

    Args:
        host: IP address of the robot running external-control-bot.
        token: API token for the robot's REST API, which lists the cameras.
        api_url: The REST API's base URL; ``http://<host>:3000`` by default.
    """

    def __init__(
        self,
        host: str,
        port: int = _PORT,
        *,
        token: str | None = None,
        api_url: str | None = None,
    ) -> None:
        self._host = host
        self._port = port
        self._token = token
        self._api_url = (api_url or f"http://{host}:{_API_PORT}").rstrip("/")
        self._http = urllib3.PoolManager()
        self._sock: socket.socket | None = None
        self._running = False
        self._recv_thread: threading.Thread | None = None
        self._send_lock = threading.Lock()

        # One request at a time. The robot answers every request in order, so
        # the replies to requests that timed out are skipped by count.
        self._request_lock = threading.Lock()
        self._reply_cond = threading.Condition()
        self._reply: CameraServerMessage | None = None
        self._abandoned = 0

        self._cameras: dict[str, Camera] = {}
        self._subs_lock = threading.Lock()
        self._subs: dict[str, CameraSubscription] = {}
        self._closing: dict[str, threading.Event] = {}

    def __enter__(self) -> CameraStream:
        self.start()
        return self

    def __exit__(self, *_) -> None:
        self.stop()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Connect, start the background receive thread and list the cameras."""
        if self._running:
            return
        sock = socket.create_connection(
            (self._host, self._port), timeout=_CONNECT_TIMEOUT
        )
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.settimeout(_RECV_TIMEOUT)
        self._sock = sock
        with self._reply_cond:
            self._reply = None
            self._abandoned = 0
        self._running = True
        self._recv_thread = threading.Thread(
            target=self._recv_loop, args=(sock,), daemon=True, name="camera-stream-recv"
        )
        self._recv_thread.start()
        try:
            self.list_cameras()
        except Exception:
            self.stop()
            raise

    def stop(self) -> None:
        """Disconnect. Every subscription ends."""
        self._running = False
        with self._reply_cond:
            self._reply_cond.notify_all()
        self._end_subscriptions()
        if self._recv_thread is not None:
            if threading.current_thread() is not self._recv_thread:
                self._recv_thread.join(timeout=2.0)
            self._recv_thread = None
        if self._sock is not None:
            self._sock.close()
            self._sock = None
        self._http.clear()

    def is_running(self) -> bool:
        """True while connected; false after ``stop()`` or a lost connection."""
        return self._running

    # ------------------------------------------------------------------
    # Cameras
    # ------------------------------------------------------------------

    @property
    def cameras(self) -> dict[str, Camera]:
        """The robot's cameras by name, as last listed."""
        return dict(self._cameras)

    def list_cameras(self) -> dict[str, Camera]:
        """Ask the robot's REST API for its cameras again, and return them by name."""
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        try:
            response = self._http.request(
                "GET",
                self._api_url + _CAMERAS_PATH,
                headers=headers,
                timeout=_API_TIMEOUT,
                retries=False,
            )
        except urllib3.exceptions.HTTPError as e:
            raise RuntimeError(f"listing the robot's cameras failed: {e}") from e
        if response.status != 200:
            raise RuntimeError(
                f"listing the robot's cameras failed ({response.status}): "
                f"{response.data[:200]!r}"
            )
        # Each entry also carries camera-bot's own device fields as camera-bot
        # sends them, which the generated CameraDevice model does not parse, so
        # only the fields camera clients need are read.
        devices = json.loads(response.data).get("cameras") or []
        cameras = (_camera(device) for device in devices)
        self._cameras = {camera.name: camera for camera in cameras if camera}
        return dict(self._cameras)

    def subscribe_camera(
        self,
        camera: str | Camera,
        *,
        color: bool = True,
        depth: bool = False,
        compress_depth: bool = True,
        timeout: float = _GET_TIMEOUT,
    ) -> CameraSubscription:
        """Start receiving frames from one camera.

        Args:
            camera: A camera's name or camera_id, or a :class:`Camera`.
            color: Receive the colour image.
            depth: Receive the depth image, aligned to colour. With both, each
                frame carries the colour and depth of one capture; a frame
                whose partner image was lost carries only the one that came.
            compress_depth: Send depth zlib-compressed (about a third of the
                bytes, at some CPU on both ends). Off suits a fast local link.

        Raises:
            KeyError: The robot has no such camera.
            ValueError: The camera has no stream of a requested kind.
            RuntimeError: The robot refused, with its reason.
        """
        cam = self._resolve(camera)
        kinds = [k for k, on in (("color", color), ("depth", depth)) if on]
        if not kinds:
            raise ValueError("subscribe to color, depth, or both")
        for kind in kinds:
            if getattr(cam, kind) is None:
                raise ValueError(f"{cam.name} has no {kind} stream")

        # The robot knows a stream only by camera and kind, so an unsubscribe
        # still on its way from a close() in a callback would end this one.
        with self._subs_lock:
            closing = self._closing.get(cam.camera_id)
        if closing is not None and not closing.wait(timeout):
            raise TimeoutError(f"{cam.name} is still closing")

        sub = CameraSubscription(self, cam, color, depth)
        with self._subs_lock:
            if cam.camera_id in self._subs:
                raise RuntimeError(
                    f"{cam.name} is already subscribed; close that first"
                )
            self._subs[cam.camera_id] = sub
        done: list[str] = []
        try:
            for kind in kinds:
                try:
                    self._subscribe(cam.camera_id, kind, compress_depth, timeout)
                except TimeoutError:
                    # It can still land on the robot after the wait gave up.
                    done.append(kind)
                    raise
                done.append(kind)
        except Exception:
            for kind in done:
                self._send_unsubscribe(cam.camera_id, kind)
            with self._subs_lock:
                self._subs.pop(cam.camera_id, None)
            raise
        return sub

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _resolve(self, camera: str | Camera) -> Camera:
        key = camera.camera_id if isinstance(camera, Camera) else camera
        for attempt in range(2):
            for cam in self._cameras.values():
                if key in (cam.name, cam.camera_id):
                    return cam
            if attempt == 0:
                self.list_cameras()
        raise KeyError(
            f"the robot has no camera {key!r}; it has {sorted(self._cameras)}"
        )

    def _subscribe(self, camera_id, kind, compress_depth, timeout) -> None:
        msg = CameraClientMessage()
        msg.subscribe.stream.camera_id = camera_id
        msg.subscribe.stream.kind = _KIND_TO_WIRE[kind]
        msg.subscribe.depth_encoding = (
            IMAGE_ENCODING_DEPTH_16UC1_ZLIB
            if compress_depth
            else IMAGE_ENCODING_DEPTH_16UC1
        )
        reply = self._request(msg, "subscribe_response", timeout)
        if not reply.subscribe_response.success:
            raise RuntimeError(
                f"subscribing to {camera_id} {kind} refused: "
                f"{reply.subscribe_response.reason}"
            )

    def _send_unsubscribe(self, camera_id: str, kind: str) -> None:
        msg = CameraClientMessage()
        msg.unsubscribe.stream.camera_id = camera_id
        msg.unsubscribe.stream.kind = _KIND_TO_WIRE[kind]
        try:
            self._request(msg, "subscribe_response", _GET_TIMEOUT)
        except (RuntimeError, TimeoutError, OSError):
            logger.warning("CameraStream: unsubscribing %s %s failed", camera_id, kind)

    def _unsubscribe(self, sub: CameraSubscription) -> None:
        with self._subs_lock:
            if self._subs.get(sub.camera.camera_id) is not sub:
                return
            del self._subs[sub.camera.camera_id]
            if not self._running:
                return
            # close() from a frame callback: the replies are read by this
            # thread, so waiting for them here would stall every camera.
            deferred = threading.current_thread() is self._recv_thread
            if deferred:
                done = self._closing[sub.camera.camera_id] = threading.Event()
        if deferred:
            threading.Thread(
                target=self._send_unsubscribes, args=(sub, done), daemon=True
            ).start()
        else:
            self._send_unsubscribes(sub)

    def _send_unsubscribes(
        self, sub: CameraSubscription, done: threading.Event | None = None
    ) -> None:
        try:
            for kind in sub._kinds:
                self._send_unsubscribe(sub.camera.camera_id, kind)
        finally:
            if done is not None:
                with self._subs_lock:
                    if self._closing.get(sub.camera.camera_id) is done:
                        del self._closing[sub.camera.camera_id]
                done.set()

    def _end_subscriptions(self) -> None:
        with self._subs_lock:
            subs, self._subs = list(self._subs.values()), {}
        for sub in subs:
            sub._end()

    def _send(self, msg: CameraClientMessage) -> None:
        body = msg.SerializeToString()
        sock = self._sock
        if sock is None or not self._running:
            raise RuntimeError("CameraStream is not running")
        with self._send_lock:
            sock.sendall(_HEADER.pack(len(body)) + body)

    def _request(
        self, msg: CameraClientMessage, expected: str, timeout: float
    ) -> CameraServerMessage:
        with self._request_lock:
            with self._reply_cond:
                self._reply = None
            self._send(msg)
            with self._reply_cond:
                if not self._reply_cond.wait_for(
                    lambda: self._reply is not None or not self._running, timeout
                ):
                    if self._running:
                        self._abandoned += 1
                    raise TimeoutError(
                        "Timed out waiting for the robot's camera service"
                    )
                if self._reply is None:
                    raise RuntimeError("CameraStream stopped while waiting for a reply")
                reply, self._reply = self._reply, None
            if reply.WhichOneof("payload") != expected:
                raise RuntimeError(f"unexpected reply from the robot: {reply}")
            return reply

    def _recv_exact(self, sock: socket.socket, n: int) -> bytearray | None:
        # Received straight into its final buffer: a depth frame is megabytes.
        buf = bytearray(n)
        view = memoryview(buf)
        got = 0
        while got < n:
            try:
                k = sock.recv_into(view[got:])
            except socket.timeout:
                if not self._running:
                    return None
                continue
            except OSError:
                return None
            if k == 0:
                return None
            got += k
        return buf

    def _recv_loop(self, sock: socket.socket) -> None:
        try:
            while self._running:
                header = self._recv_exact(sock, _HEADER.size)
                if header is None:
                    break
                body = self._recv_exact(sock, _HEADER.unpack(header)[0])
                if body is None:
                    break
                msg = CameraServerMessage.FromString(body)
                payload = msg.WhichOneof("payload")
                if payload == "frame":
                    self._handle_frame(msg.frame)
                elif payload is not None:
                    with self._reply_cond:
                        if self._abandoned:
                            self._abandoned -= 1
                        else:
                            self._reply = msg
                            self._reply_cond.notify_all()
        except Exception:
            logger.exception("CameraStream: receive from %s failed", self._host)
        finally:
            # After a stop() and start(), this thread's connection is no longer
            # the stream's, and the new one is not this thread's to end.
            if self._sock is sock:
                if self._running:
                    logger.warning("CameraStream: connection to %s lost", self._host)
                self._running = False
                with self._reply_cond:
                    self._reply_cond.notify_all()
                self._end_subscriptions()
                with contextlib.suppress(OSError):
                    sock.close()

    def _handle_frame(self, wire) -> None:
        kind = _WIRE_TO_KIND.get(wire.stream.kind)
        with self._subs_lock:
            sub = self._subs.get(wire.stream.camera_id)
        if kind is None or sub is None:
            return
        expected = {
            "color": (IMAGE_ENCODING_JPEG,),
            "depth": (IMAGE_ENCODING_DEPTH_16UC1, IMAGE_ENCODING_DEPTH_16UC1_ZLIB),
        }[kind]
        if wire.encoding not in expected:
            return
        compressed = wire.encoding == IMAGE_ENCODING_DEPTH_16UC1_ZLIB
        sub._on_image(
            RawImage(kind, wire.width, wire.height, wire.data, compressed, wire)
        )
