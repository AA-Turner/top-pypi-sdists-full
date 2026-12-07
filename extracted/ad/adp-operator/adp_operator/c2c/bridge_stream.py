"""Bridge 长期数据通道上的轻量多路复用。"""

import logging
import queue
import socket
import struct
import threading
import time
import uuid


_FRAME_OPEN = 1
_FRAME_OPEN_ACK = 2
_FRAME_DATA = 3
_FRAME_CLOSE = 4
_FRAME_RESET = 5
_FRAME_HEADER = struct.Struct("!B16sI")
_MAX_FRAME_SIZE = 256 * 1024
_STREAM_CHUNK_SIZE = 64 * 1024
_STREAM_QUEUE_DEPTH = 64
_STREAM_EOF = object()


def _read_exact(connection, size):
    data = bytearray()
    while len(data) < size:
        chunk = connection.recv(size - len(data))
        if not chunk:
            raise ConnectionError("Bridge 数据通道已断开")
        data.extend(chunk)
    return bytes(data)


class _LaneStream:
    def __init__(self, relay):
        self.relay = relay
        self.ready = threading.Event()
        self.error = None
        self.local_closed = False
        self.remote_closed = False
        self.remote_eof_received = False
        self.lock = threading.Lock()
        self.inbound = queue.Queue(maxsize=_STREAM_QUEUE_DEPTH)
        self.terminated = threading.Event()


class BridgeStreamLane:
    """在一条长期 socket 上承载多个双向字节流。"""

    def __init__(self, connection, on_stream, on_close=None, name=None):
        self.connection = connection
        self.on_stream = on_stream
        self.on_close = on_close
        self.name = name or uuid.uuid4().hex[:8]
        self._closed = threading.Event()
        self._write_lock = threading.Lock()
        self._streams = {}
        self._streams_lock = threading.Lock()
        self._reader = threading.Thread(
            target=self._read_loop,
            name="c2c-bridge-lane-" + self.name,
            daemon=True,
        )

    @property
    def active_streams(self):
        with self._streams_lock:
            return len(self._streams)

    @property
    def closed(self):
        return self._closed.is_set()

    def start(self):
        self.connection.settimeout(None)
        self._reader.start()
        return self

    def wait_closed(self, timeout=None):
        return self._closed.wait(timeout)

    def open_stream(self, timeout=5):
        if self._closed.is_set():
            raise ConnectionError("Bridge 数据通道已关闭")
        client, relay = socket.socketpair()
        stream_id = uuid.uuid4().bytes
        stream = _LaneStream(relay)
        with self._streams_lock:
            if self._closed.is_set():
                client.close()
                relay.close()
                raise ConnectionError("Bridge 数据通道已关闭")
            self._streams[stream_id] = stream
        self._start_remote_writer(stream_id, stream)
        try:
            self._send_frame(_FRAME_OPEN, stream_id)
            if not stream.ready.wait(timeout):
                raise TimeoutError("Bridge 逻辑数据流建立超时")
            if stream.error is not None:
                raise stream.error
            threading.Thread(
                target=self._pump_local,
                args=(stream_id, stream),
                daemon=True,
            ).start()
            return client
        except Exception:
            self._reset_stream(stream_id, notify=True)
            client.close()
            raise

    def _send_frame(self, frame_type, stream_id, payload=b""):
        if len(payload) > _MAX_FRAME_SIZE:
            raise ValueError("Bridge 数据帧超过上限")
        packet = _FRAME_HEADER.pack(frame_type, stream_id, len(payload))
        with self._write_lock:
            if self._closed.is_set():
                raise ConnectionError("Bridge 数据通道已关闭")
            self.connection.sendall(packet)
            if payload:
                self.connection.sendall(payload)

    def _read_loop(self):
        error = None
        try:
            while not self._closed.is_set():
                header = _read_exact(self.connection, _FRAME_HEADER.size)
                frame_type, stream_id, size = _FRAME_HEADER.unpack(header)
                if size > _MAX_FRAME_SIZE:
                    raise ValueError("Bridge 数据帧长度无效")
                payload = _read_exact(self.connection, size) if size else b""
                if frame_type == _FRAME_OPEN:
                    self._accept_stream(stream_id)
                elif frame_type == _FRAME_OPEN_ACK:
                    self._acknowledge_stream(stream_id)
                elif frame_type == _FRAME_DATA:
                    self._deliver_data(stream_id, payload)
                elif frame_type == _FRAME_CLOSE:
                    self._remote_close(stream_id)
                elif frame_type == _FRAME_RESET:
                    self._reset_stream(stream_id, notify=False)
                else:
                    raise ValueError("未知 Bridge 数据帧: %s" % frame_type)
        except Exception as caught:
            error = caught
            if not self._closed.is_set():
                logging.warning(
                    "[桥接数据] 长期通道断开: lane=%s error=%s",
                    self.name,
                    caught,
                )
        finally:
            self.close(error=error)

    def _accept_stream(self, stream_id):
        client, relay = socket.socketpair()
        stream = _LaneStream(relay)
        stream.ready.set()
        with self._streams_lock:
            if self._closed.is_set() or stream_id in self._streams:
                client.close()
                relay.close()
                if not self._closed.is_set():
                    self._send_frame(_FRAME_RESET, stream_id)
                return
            self._streams[stream_id] = stream
        self._start_remote_writer(stream_id, stream)
        try:
            self._send_frame(_FRAME_OPEN_ACK, stream_id)
        except Exception:
            self._reset_stream(stream_id, notify=False)
            client.close()
            raise
        threading.Thread(
            target=self._pump_local,
            args=(stream_id, stream),
            daemon=True,
        ).start()
        threading.Thread(
            target=self._serve_incoming,
            args=(client,),
            daemon=True,
        ).start()

    def _serve_incoming(self, client):
        try:
            self.on_stream(client)
        except Exception as error:
            if not self._closed.is_set():
                logging.warning(
                    "[桥接数据] 逻辑流接入失败: lane=%s error=%s",
                    self.name,
                    error,
                )
        finally:
            client.close()

    def _acknowledge_stream(self, stream_id):
        with self._streams_lock:
            stream = self._streams.get(stream_id)
        if stream is not None:
            stream.ready.set()

    def _deliver_data(self, stream_id, payload):
        with self._streams_lock:
            stream = self._streams.get(stream_id)
        if stream is None:
            self._send_frame(_FRAME_RESET, stream_id)
            return
        self._queue_inbound(stream, payload)

    def _remote_close(self, stream_id):
        with self._streams_lock:
            stream = self._streams.get(stream_id)
        if stream is None:
            return
        with stream.lock:
            if stream.remote_eof_received:
                return
            stream.remote_eof_received = True
        self._queue_inbound(stream, _STREAM_EOF)

    def _queue_inbound(self, stream, payload):
        while not self._closed.is_set() and not stream.terminated.is_set():
            try:
                stream.inbound.put(payload, timeout=0.5)
                return True
            except queue.Full:
                continue
        return False

    def _start_remote_writer(self, stream_id, stream):
        threading.Thread(
            target=self._write_remote_data,
            args=(stream_id, stream),
            daemon=True,
        ).start()

    def _write_remote_data(self, stream_id, stream):
        try:
            while not self._closed.is_set() and not stream.terminated.is_set():
                try:
                    payload = stream.inbound.get(timeout=0.5)
                except queue.Empty:
                    continue
                if payload is _STREAM_EOF:
                    try:
                        stream.relay.shutdown(socket.SHUT_WR)
                    except OSError:
                        pass
                    break
                stream.relay.sendall(payload)
        except OSError:
            if not stream.terminated.is_set():
                self._reset_stream(stream_id, notify=True)
        finally:
            with stream.lock:
                stream.remote_closed = True
                complete = stream.local_closed
            if complete:
                self._remove_stream(stream_id)

    def _pump_local(self, stream_id, stream):
        try:
            while not self._closed.is_set():
                data = stream.relay.recv(_STREAM_CHUNK_SIZE)
                if not data:
                    break
                self._send_frame(_FRAME_DATA, stream_id, data)
        except (ConnectionError, OSError):
            pass
        finally:
            with stream.lock:
                first_close = not stream.local_closed
                stream.local_closed = True
                complete = stream.remote_closed
            if first_close and not self._closed.is_set():
                try:
                    self._send_frame(_FRAME_CLOSE, stream_id)
                except (ConnectionError, OSError):
                    pass
            if complete:
                self._remove_stream(stream_id)

    def _remove_stream(self, stream_id):
        with self._streams_lock:
            stream = self._streams.pop(stream_id, None)
        if stream is not None:
            stream.terminated.set()
            stream.relay.close()

    def _reset_stream(self, stream_id, notify):
        with self._streams_lock:
            stream = self._streams.pop(stream_id, None)
        if stream is None:
            return
        stream.error = ConnectionError("Bridge 逻辑数据流已重置")
        stream.ready.set()
        stream.terminated.set()
        try:
            stream.relay.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        stream.relay.close()
        if notify and not self._closed.is_set():
            try:
                self._send_frame(_FRAME_RESET, stream_id)
            except (ConnectionError, OSError):
                pass

    def close(self, error=None):
        if self._closed.is_set():
            return
        self._closed.set()
        try:
            self.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.connection.close()
        with self._streams_lock:
            streams = tuple(self._streams.values())
            self._streams.clear()
        failure = error or ConnectionError("Bridge 数据通道已关闭")
        for stream in streams:
            stream.error = failure
            stream.ready.set()
            stream.terminated.set()
            try:
                stream.relay.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            stream.relay.close()
        if self.on_close is not None:
            try:
                self.on_close(self)
            except Exception:
                logging.debug("Bridge 数据通道关闭回调失败", exc_info=True)


class BridgeStreamPool:
    """维护一个 transport 的长期数据 lane，并分配逻辑流。"""

    def __init__(self, on_stream):
        self.on_stream = on_stream
        self._closed = threading.Event()
        self._condition = threading.Condition()
        self._lanes = []
        self._sequence = 0

    @property
    def closed(self):
        return self._closed.is_set()

    @property
    def lane_count(self):
        with self._condition:
            return len(self._lanes)

    def add_lane(self, connection, name=None):
        lane = BridgeStreamLane(
            connection,
            self.on_stream,
            on_close=self._remove_lane,
            name=name,
        )
        with self._condition:
            if self._closed.is_set():
                connection.close()
                raise ConnectionError("Bridge 数据通道池已关闭")
            self._lanes.append(lane)
            self._condition.notify_all()
        lane.start()
        return lane

    def open_stream(self, timeout=5, *, lane_index=None):
        deadline = time.monotonic() + timeout
        last_error = None
        while True:
            with self._condition:
                while not self._closed.is_set() and not self._lanes:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError("等待 Bridge 长期数据通道超时")
                    self._condition.wait(remaining)
                if self._closed.is_set():
                    raise ConnectionError("Bridge 数据通道池已关闭")
                lanes = tuple(self._lanes)
                start = self._sequence % len(lanes)
                self._sequence += 1
            preferred = None
            if lane_index is not None:
                preferred = sorted(lanes, key=lambda lane: lane.name)[lane_index % len(lanes)]
            candidates = sorted(
                lanes[start:] + lanes[:start],
                key=lambda item: (item is not preferred, item.active_streams),
            )
            for lane in candidates:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    if last_error is not None:
                        raise last_error
                    raise TimeoutError("Bridge 逻辑数据流建立超时")
                try:
                    return lane.open_stream(timeout=remaining)
                except (ConnectionError, OSError) as error:
                    last_error = error
            if time.monotonic() >= deadline:
                if last_error is not None:
                    raise last_error
                raise TimeoutError("Bridge 逻辑数据流建立超时")

    def _remove_lane(self, lane):
        with self._condition:
            self._lanes = [item for item in self._lanes if item is not lane]
            self._condition.notify_all()

    def close(self):
        if self._closed.is_set():
            return
        self._closed.set()
        with self._condition:
            lanes = tuple(self._lanes)
            self._lanes.clear()
            self._condition.notify_all()
        for lane in lanes:
            lane.close()
