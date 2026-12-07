"""C2C 文件二进制流的收发实现。"""

import hashlib
import json
import os
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from adp_operator.c2c.socket_channel import read_json_response_line

FILE_STREAM_IDLE_TIMEOUT = 30
FILE_STREAM_CHUNK_SIZE = 1024 * 1024
FILE_STREAM_PART_SIZE = 4 * FILE_STREAM_CHUNK_SIZE


def read_json_line(connection: socket.socket, limit: int = 1024 * 1024) -> dict:
    data = bytearray()
    while len(data) <= limit:
        chunk = connection.recv(1)
        if not chunk:
            raise ConnectionError("二进制流在响应头完成前关闭")
        if chunk == b"\n":
            response = json.loads(data)
            if not isinstance(response, dict):
                raise ValueError("二进制流响应头必须是 JSON 对象")
            return response
        data.extend(chunk)
    raise ValueError("二进制流响应头不能超过 1MB")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def send_file_contents(connection: socket.socket, path: Path) -> dict:
    size = 0
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            connection.sendall(chunk)
            size += len(chunk)
    response = read_json_response_line(connection)
    if response.get("type") != "stream_complete" or response.get("status") != "ok":
        raise RuntimeError(response.get("error", "文件二进制流传输失败"))
    if response.get("size") != size:
        raise RuntimeError("文件二进制流接收大小不一致")
    return response


def pull_file_contents(
    open_stream, message, output, *, cancelled, on_progress, on_retry, on_connection,
    parallelism=1,
) -> dict:
    """拉取到空文件。并行拉取需要支持按偏移写入的文件描述符。"""
    if type(parallelism) is not int or parallelism < 1:
        raise ValueError("文件拉取并行数必须是正整数")
    if parallelism > 1:
        return _pull_file_parts(
            open_stream, message, output.fileno(), parallelism,
            cancelled, on_progress, on_retry, on_connection,
        )

    def write_at(offset, data):
        del offset
        return output.write(data)

    return _pull_file_range(
        open_stream, message, write_at, cancelled=cancelled,
        on_progress=on_progress, on_retry=on_retry, on_connection=on_connection,
    )


def _pull_file_range(
    open_stream, message, write_at, *, cancelled, on_progress, on_retry, on_connection,
    start=0, length=None, metadata=None,
):
    received = start
    digest = hashlib.sha256()
    retries = 0

    def check_cancelled():
        if cancelled():
            raise InterruptedError("文件拉取已终止")

    def read(connection, size=None):
        try:
            data = (
                read_json_line(connection) if size is None
                else connection.recv(size)
            )
        except OSError as error:
            raise ConnectionError(str(error)) from error
        if size is not None and not data:
            raise ConnectionError("文件流提前关闭")
        return data

    while True:
        check_cancelled()
        request = {**message, "offset": received}
        if length is not None:
            request.update(range_start=start, length=length)
        if metadata is not None:
            request["version"] = metadata["version"]
        try:
            try:
                connection = open_stream(request, retries > 0)
            except OSError as error:
                raise ConnectionError(str(error)) from error
            with connection:
                if on_connection is not None:
                    on_connection(connection)
                check_cancelled()
                connection.settimeout(FILE_STREAM_IDLE_TIMEOUT)
                header = read(connection)
                if header.get("type") != "file_metadata" or header.get("status") != "ok":
                    raise RuntimeError(header.get("error", "远端文件流响应无效"))
                current = {key: header[key] for key in ("size", "mtime_ns", "version")}
                size = current["size"]
                if (
                    type(size) is not int or size < received
                    or type(current["mtime_ns"]) is not int
                    or not isinstance(current["version"], str) or not current["version"]
                    or header.get("offset") != received
                    or (metadata is not None and current != metadata)
                ):
                    raise RuntimeError("远端文件版本或续传偏移不匹配")
                if length is not None and (
                    header.get("range_start") != start
                    or header.get("length") != length
                    or start + length > size
                ):
                    raise RuntimeError("远端未返回请求的文件分片")
                metadata = current
                end = size if length is None else start + length
                if on_progress is not None:
                    on_progress(received - start, size)
                while received < end:
                    check_cancelled()
                    chunk = read(connection, min(FILE_STREAM_CHUNK_SIZE, end - received))
                    if write_at(received, chunk) != len(chunk):
                        raise OSError("本地文件写入不完整")
                    digest.update(chunk)
                    received += len(chunk)
                    if on_progress is not None:
                        on_progress(received - start, size)
                while True:
                    check_cancelled()
                    result = read(connection)
                    if result.get("type") != "stream_verifying":
                        break
                if result.get("type") != "stream_complete" or result.get("status") != "ok":
                    raise RuntimeError(result.get("error", "远端文件流未完成"))
                if (
                    result.get("size") != end - start
                    or result.get("sha256") != digest.hexdigest()
                ):
                    raise RuntimeError("文件流大小或 SHA-256 校验失败")
                check_cancelled()
                return metadata
        except ConnectionError as error:
            check_cancelled()
            retries += 1
            retry_error = str(error)
        finally:
            if on_connection is not None:
                on_connection(None)
        if on_retry is not None:
            on_retry(retries, retry_error)
        deadline = time.monotonic() + min(10, 2 * retries)
        while (remaining := deadline - time.monotonic()) > 0:
            check_cancelled()
            time.sleep(min(0.2, remaining))


def _pull_file_parts(
    open_stream, message, fd, parallelism, cancelled, on_progress, on_retry, on_connection,
):
    lock = threading.Lock()
    stopped = threading.Event()
    connections = set()
    received = 0
    retries = 0

    def is_cancelled():
        return stopped.is_set() or cancelled()

    def report_retry(_count, error):
        nonlocal retries
        with lock:
            retries += 1
            if on_retry is not None:
                on_retry(retries, error)

    def write_at(offset, data):
        pending = memoryview(data)
        while pending:
            written = os.pwrite(fd, pending, offset)
            if not written:
                raise OSError("本地文件写入不完整")
            offset += written
            pending = pending[written:]
        return len(data)

    metadata = _pull_file_range(
        open_stream, message, write_at, length=0, cancelled=is_cancelled,
        on_progress=None, on_retry=report_retry, on_connection=on_connection,
    )
    size = metadata["size"]
    if on_progress is not None:
        on_progress(0, size)
    if not size:
        return metadata

    starts = iter(range(0, size, FILE_STREAM_PART_SIZE))

    def pull_parts(lane_index):
        nonlocal received
        connection = None
        reported = 0

        def track_connection(next_connection):
            nonlocal connection
            with lock:
                connections.discard(connection)
                connection = next_connection
                if connection is not None:
                    connections.add(connection)
            if on_connection is not None:
                on_connection(next_connection)

        def report_progress(part_received, _size):
            nonlocal received, reported
            with lock:
                received += part_received - reported
                reported = part_received
                if on_progress is not None:
                    on_progress(received, size)

        request = {**message, "file_stream_lane": lane_index}
        while not is_cancelled():
            with lock:
                start = next(starts, None)
            if start is None:
                return
            reported = 0
            _pull_file_range(
                open_stream, request, write_at, start=start,
                length=min(FILE_STREAM_PART_SIZE, size - start), metadata=metadata,
                cancelled=is_cancelled, on_progress=report_progress,
                on_retry=report_retry, on_connection=track_connection,
            )

    workers = min(parallelism, (size + FILE_STREAM_PART_SIZE - 1) // FILE_STREAM_PART_SIZE)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        try:
            futures = [executor.submit(pull_parts, index) for index in range(workers)]
            for future in as_completed(futures):
                future.result()
        except BaseException:
            stopped.set()
            with lock:
                active = tuple(connections)
            for connection in active:
                try:
                    connection.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
            raise

    if cancelled():
        raise InterruptedError("文件拉取已终止")
    if received != size:
        raise RuntimeError("文件分片接收不完整")
    return metadata
