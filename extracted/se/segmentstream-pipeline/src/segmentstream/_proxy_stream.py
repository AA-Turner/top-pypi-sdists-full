"""Incremental proxy protocol. Framing is private to the SDK, not user code."""

import base64
import json
from collections.abc import Iterator

from segmentstream._runtime_context import (
    RuntimeContextError,
    RuntimeContextUnavailableError,
    _unique_object,
)

STREAM_MEDIA_TYPE = "application/vnd.segmentstream.proxy-stream.v1+ndjson"
MAX_FRAME_BYTES = 128 * 1024


def invalid_response() -> RuntimeContextError:
    return RuntimeContextError("SegmentStream returned an invalid HTTP proxy response.")


def metadata(value: object) -> tuple[int, list[tuple[str, str]]]:
    if not isinstance(value, dict) or set(value) != {"statusCode", "headers"}:
        raise invalid_response()
    status, headers = value["statusCode"], value["headers"]
    if type(status) is not int or not 100 <= status <= 599:
        raise invalid_response()
    if not isinstance(headers, list) or len(headers) > 100:
        raise invalid_response()
    pairs = []
    for pair in headers:
        if (
            not isinstance(pair, list)
            or len(pair) != 2
            or not all(isinstance(v, str) for v in pair)
        ):
            raise invalid_response()
        pairs.append((pair[0], pair[1]))
    if sum(len(k) + len(v) for k, v in pairs) > 16384:
        raise invalid_response()
    return status, pairs


class Frames:
    def __init__(self) -> None:
        self.pending = bytearray()

    def feed(self, chunk: bytes) -> Iterator[dict[str, object]]:
        # Enforce the bound before appending, including a malicious unterminated line.
        for part in chunk.splitlines(keepends=True):
            if len(self.pending) + len(part) > MAX_FRAME_BYTES:
                raise invalid_response()
            self.pending.extend(part)
            if self.pending.endswith(b"\n"):
                try:
                    value = json.loads(self.pending, object_pairs_hook=_unique_object)
                except (ValueError, UnicodeError):
                    raise invalid_response() from None
                self.pending.clear()
                if not isinstance(value, dict):
                    raise invalid_response()
                yield value

    def finish(self) -> None:
        if self.pending:
            raise invalid_response()


class BodyDecoder:
    def __init__(self) -> None:
        self.ended = False

    def decode(self, frame: dict[str, object]) -> bytes:
        if self.ended:
            raise invalid_response()
        if frame == {"end": True} and type(frame.get("end")) is bool:
            self.ended = True
            return b""
        if set(frame) == {"error"}:
            raise RuntimeContextUnavailableError(
                "SegmentStream could not complete the provider response stream."
            )
        if set(frame) != {"data"} or not isinstance(frame["data"], str):
            raise invalid_response()
        try:
            value = base64.b64decode(frame["data"], validate=True)
        except ValueError:
            raise invalid_response() from None
        if len(value) > 65536:
            raise invalid_response()
        return value

    def finish(self) -> None:
        if not self.ended:
            raise RuntimeContextUnavailableError(
                "SegmentStream HTTP proxy response was interrupted before completion."
            )
