import struct
from dataclasses import dataclass
from enum import IntEnum, StrEnum

from pydantic import Field, ValidationError

from blokhus_common.wire import WireModel

SUBPROTOCOL = "blokhus-mux-v1"
SUBPROTOCOL_V2 = "blokhus-mux-v2"
SUBPROTOCOLS = (SUBPROTOCOL_V2, SUBPROTOCOL)
MAX_STREAMS_HEADER = "x-blokhus-mux-max-streams"
HEADER_BYTES = 6
MAX_DATA_BYTES = 65536
# Protocol, not tuning: both peers assume this credit before any WINDOW_UPDATE.
INITIAL_STREAM_WINDOW = 262144
MAX_STREAM_WINDOW = 16 * 1024 * 1024
MUX_WINDOW_GROWTH_BUDGET = 64 * 1024 * 1024
MAX_STREAMS = 1024

OUTPUT_OFFSET_FLAG = 0x01

_HEADER = struct.Struct(">BBI")
_U32 = struct.Struct(">I")
_U64 = struct.Struct(">Q")
MAX_FRAME_BYTES = HEADER_BYTES + _U64.size + MAX_DATA_BYTES
_INPUT_ACK = struct.Struct(">QI")
_OUTPUT_ACK = struct.Struct(">QII")
_MAX_STREAM_ID = 2**32 - 1
_MAX_WINDOW = 2**31 - 1


class FrameType(IntEnum):
    LISTEN = 0x01
    LISTEN_OK = 0x02
    ACCEPTED = 0x03
    CONNECT = 0x04
    CONNECT_OK = 0x05
    OPEN_ERR = 0x06
    DATA = 0x07
    FIN = 0x08
    RST = 0x09
    WINDOW_UPDATE = 0x0A
    GOAWAY = 0x0C
    ACK = 0x0D


class ResetCode(StrEnum):
    CANCEL = "CANCEL"
    CONNECT_FAILED = "CONNECT_FAILED"
    NODE_ERROR = "NODE_ERROR"
    PROTOCOL = "PROTOCOL"
    LISTENER_GONE = "LISTENER_GONE"
    DETACHED = "DETACHED"


class MuxProtocolError(Exception):
    def __init__(self, message: str, stream_id: int = 0) -> None:
        super().__init__(message)
        self.stream_id = stream_id


@dataclass(frozen=True)
class Frame:
    type: FrameType
    stream_id: int
    payload: bytes
    flags: int = 0


class ListenRequest(WireModel):
    sandbox_id: str
    sidecar: str | None = None
    port: int = Field(ge=0, le=65535)


class ListenOk(WireModel):
    address: str


class ConnectOk(WireModel):
    session_id: str
    input_acks: bool
    session_input_offset: int | None = Field(default=None, ge=0)
    output_offset: int = Field(ge=0)


class Accepted(WireModel):
    listener: int = Field(ge=1, le=_MAX_STREAM_ID)
    session_id: str | None = None
    input_acks: bool = False
    session_input_offset: int | None = Field(default=None, ge=0)
    output_offset: int = Field(default=0, ge=0)


class ConnectRequest(WireModel):
    sandbox_id: str
    sidecar: str | None = None
    port: int = Field(ge=1, le=65535)
    session_id: str | None = None
    output_offset: int = Field(default=0, ge=0)
    resume_only: bool = False


class OpenError(WireModel):
    status: int
    message: str
    retry_after_s: float | None = None


class Reset(WireModel):
    code: ResetCode
    message: str


class GoAway(WireModel):
    reason: str
    reconnect_after_ms: int = Field(ge=0)


def encode(frame: Frame) -> bytes:
    return _HEADER.pack(frame.type, frame.flags, frame.stream_id) + frame.payload


def version_of(subprotocol: str) -> int:
    versions = {SUBPROTOCOL: 1, SUBPROTOCOL_V2: 2}
    if subprotocol not in versions:
        raise ValueError(f"unknown mux subprotocol {subprotocol!r}")
    return versions[subprotocol]


def decode(message: bytes, version: int = 1) -> Frame:
    if len(message) < HEADER_BYTES:
        raise MuxProtocolError(f"frame of {len(message)} bytes has no full header")
    raw_type, flags, stream_id = _HEADER.unpack_from(message)
    try:
        frame_type = FrameType(raw_type)
    except ValueError:
        frame_type = None
    if frame_type is None or (frame_type is FrameType.ACK and version < 2):
        raise MuxProtocolError(f"unknown frame type {raw_type:#04x}")
    payload = message[HEADER_BYTES:]
    if frame_type is FrameType.GOAWAY:
        if stream_id != 0:
            raise MuxProtocolError(f"GOAWAY on stream {stream_id}")
    elif stream_id == 0:
        raise MuxProtocolError(f"{frame_type.name} on stream 0")
    match frame_type:
        case FrameType.DATA:
            offset_bytes = _data_offset_bytes(flags, version, stream_id)
            if not 1 <= len(payload) - offset_bytes <= MAX_DATA_BYTES:
                raise MuxProtocolError(
                    f"DATA payload of {len(payload)} bytes", stream_id
                )
        case FrameType.ACK if len(payload) not in (_INPUT_ACK.size, _OUTPUT_ACK.size):
            raise MuxProtocolError(f"ACK payload of {len(payload)} bytes", stream_id)
        case FrameType.WINDOW_UPDATE:
            if len(payload) != _U32.size:
                raise MuxProtocolError(f"WINDOW_UPDATE payload of {len(payload)} bytes")
            (increment,) = _U32.unpack(payload)
            if not 1 <= increment <= _MAX_WINDOW:
                raise MuxProtocolError(f"WINDOW_UPDATE increment {increment}")
    return Frame(frame_type, stream_id, payload, flags)


def _data_offset_bytes(flags: int, version: int, stream_id: int) -> int:
    if flags == 0:
        return 0
    if flags == OUTPUT_OFFSET_FLAG and version >= 2:
        return _U64.size
    raise MuxProtocolError(f"DATA flags {flags:#04x} in mux v{version}", stream_id)


def control_payload(model: WireModel) -> bytes:
    return model.model_dump_json(exclude_unset=True).encode()


def parse_control[M: WireModel](frame: Frame, model_type: type[M]) -> M:
    try:
        return model_type.model_validate_json(frame.payload)
    except ValidationError as error:
        raise MuxProtocolError(
            f"invalid {frame.type.name} payload on stream {frame.stream_id}: {error}"
        ) from None


def window_increment(frame: Frame) -> int:
    assert frame.type is FrameType.WINDOW_UPDATE, f"{frame.type.name} is no window"
    (increment,) = _U32.unpack(frame.payload)
    return int(increment)


def listen(stream_id: int, request: ListenRequest) -> Frame:
    assert is_client_stream(stream_id), f"LISTEN needs a client stream: {stream_id}"
    return Frame(FrameType.LISTEN, stream_id, control_payload(request))


def listen_ok(stream_id: int, address: str) -> Frame:
    return Frame(
        FrameType.LISTEN_OK, stream_id, control_payload(ListenOk(address=address))
    )


def accepted(stream_id: int, listener: int, opened: ConnectOk | None = None) -> Frame:
    assert is_server_stream(stream_id), f"ACCEPTED needs a server stream: {stream_id}"
    fields = opened.model_dump() if opened is not None else {}
    payload = Accepted(listener=listener, **fields)
    return Frame(FrameType.ACCEPTED, stream_id, control_payload(payload))


def connect(stream_id: int, request: ConnectRequest) -> Frame:
    assert is_client_stream(stream_id), f"CONNECT needs a client stream: {stream_id}"
    return Frame(FrameType.CONNECT, stream_id, control_payload(request))


def connect_ok(stream_id: int, opened: ConnectOk | None = None) -> Frame:
    payload = control_payload(opened) if opened is not None else b""
    return Frame(FrameType.CONNECT_OK, stream_id, payload)


def open_error(
    stream_id: int, status: int, message: str, retry_after_s: float | None = None
) -> Frame:
    error = OpenError(status=status, message=message, retry_after_s=retry_after_s)
    return Frame(FrameType.OPEN_ERR, stream_id, control_payload(error))


def data(stream_id: int, payload: bytes) -> Frame:
    assert 1 <= len(payload) <= MAX_DATA_BYTES, f"DATA of {len(payload)} bytes"
    return Frame(FrameType.DATA, stream_id, payload)


def output_data(stream_id: int, offset: int, payload: bytes) -> Frame:
    assert 1 <= len(payload) <= MAX_DATA_BYTES, f"DATA of {len(payload)} bytes"
    return Frame(
        FrameType.DATA, stream_id, _U64.pack(offset) + payload, OUTPUT_OFFSET_FLAG
    )


def split_output(frame: Frame) -> tuple[int, memoryview]:
    """Return the output offset and a view of the data, which isn't copied."""
    if frame.type is not FrameType.DATA or frame.flags != OUTPUT_OFFSET_FLAG:
        raise MuxProtocolError(
            f"{frame.type.name} without an output offset", frame.stream_id
        )
    (offset,) = _U64.unpack_from(frame.payload)
    return int(offset), memoryview(frame.payload)[_U64.size :]


def input_ack(stream_id: int, offset: int, credit: int = 0) -> Frame:
    """Ack written input and return `credit`, which replaces WINDOW_UPDATE."""
    return Frame(FrameType.ACK, stream_id, _INPUT_ACK.pack(offset, credit))


def output_ack(stream_id: int, offset: int, window: int, credit: int = 0) -> Frame:
    """Ack delivered output and return `credit`, which replaces WINDOW_UPDATE."""
    return Frame(FrameType.ACK, stream_id, _OUTPUT_ACK.pack(offset, window, credit))


def parse_input_ack(frame: Frame) -> tuple[int, int]:
    """Return the input offset the node wrote and the credit returned."""
    if frame.type is not FrameType.ACK or len(frame.payload) != _INPUT_ACK.size:
        raise MuxProtocolError(f"{frame.type.name} is no input ack", frame.stream_id)
    offset, credit = _INPUT_ACK.unpack(frame.payload)
    if credit > _MAX_WINDOW:
        raise MuxProtocolError(f"ACK credit {credit}", frame.stream_id)
    return int(offset), int(credit)


def parse_output_ack(frame: Frame) -> tuple[int, int, int]:
    """Return the delivered offset, the receive window and the credit returned."""
    if frame.type is not FrameType.ACK or len(frame.payload) != _OUTPUT_ACK.size:
        raise MuxProtocolError(f"{frame.type.name} is no output ack", frame.stream_id)
    offset, window, credit = _OUTPUT_ACK.unpack(frame.payload)
    if credit > _MAX_WINDOW:
        raise MuxProtocolError(f"ACK credit {credit}", frame.stream_id)
    return int(offset), int(window), int(credit)


def fin(stream_id: int) -> Frame:
    return Frame(FrameType.FIN, stream_id, b"")


def reset(stream_id: int, code: ResetCode, message: str) -> Frame:
    return Frame(
        FrameType.RST, stream_id, control_payload(Reset(code=code, message=message))
    )


def window_update(stream_id: int, increment: int) -> Frame:
    assert stream_id != 0, "WINDOW_UPDATE needs a stream"
    assert 1 <= increment <= _MAX_WINDOW, f"window increment {increment}"
    return Frame(FrameType.WINDOW_UPDATE, stream_id, _U32.pack(increment))


def goaway(reason: str, reconnect_after_ms: int) -> Frame:
    payload = GoAway(reason=reason, reconnect_after_ms=reconnect_after_ms)
    return Frame(FrameType.GOAWAY, 0, control_payload(payload))


class CreditWindow:
    def __init__(self, initial: int) -> None:
        assert 0 <= initial <= _MAX_WINDOW, f"initial window {initial}"
        self._available = initial

    @property
    def available(self) -> int:
        return self._available

    def consume(self, n: int) -> None:
        if n > self._available:
            raise MuxProtocolError(
                f"{n} bytes exceed the {self._available}-byte credit"
            )
        self._available -= n

    def grant(self, n: int) -> None:
        assert n > 0, f"window grant {n}"
        if self._available + n > _MAX_WINDOW:
            raise MuxProtocolError(f"grant of {n} overflows a {self._available} window")
        self._available += n


class WindowGrowthBudget:
    def __init__(self, total: int = MUX_WINDOW_GROWTH_BUDGET) -> None:
        self._total = total
        self._remaining = total

    @property
    def remaining(self) -> int:
        return self._remaining

    def reserve(self, n: int) -> int:
        reserved = min(n, self._remaining)
        self._remaining -= reserved
        return reserved

    def release(self, n: int) -> None:
        assert 0 <= n <= self._total - self._remaining, f"release of {n} bytes"
        self._remaining += n


class StreamReceiveWindow:
    def __init__(
        self, budget: WindowGrowthBudget, max_window: int = MAX_STREAM_WINDOW
    ) -> None:
        assert max_window >= INITIAL_STREAM_WINDOW, f"{max_window=} below the initial"
        self._budget = budget
        self._max_window = max_window
        self._credit = CreditWindow(INITIAL_STREAM_WINDOW)
        self._window = INITIAL_STREAM_WINDOW
        self._buffered = 0
        self._unreturned = 0
        self._received_since_growth = 0
        # Credit returns wait for this many bytes, or half the window if smaller.
        self.return_bytes = MAX_DATA_BYTES

    @property
    def window(self) -> int:
        return self._window

    @property
    def available(self) -> int:
        """Credit the sender has not used yet."""
        return self._credit.available

    def on_data(self, n: int) -> None:
        self._credit.consume(n)
        self._buffered += n
        self._received_since_growth += n

    def on_delivered(self, n: int) -> int:
        assert 0 < n <= self._buffered, f"{n} delivered of {self._buffered} buffered"
        self._buffered -= n
        self._unreturned += n
        # The window is the limiter only if the reader keeps up with a full window.
        if (
            self._buffered == 0
            and self._received_since_growth >= self._window
            and self._window < self._max_window
        ):
            extra = self._budget.reserve(
                min(self._window, self._max_window - self._window)
            )
            if extra:
                self._window += extra
                self._unreturned += extra
                self._received_since_growth = 0
        if self._unreturned < min(self.return_bytes, self._window // 2):
            return 0
        increment, self._unreturned = self._unreturned, 0
        self._credit.grant(increment)
        return increment

    def flush(self) -> int:
        """Return all unreturned credit now, for an ack that is sent anyway."""
        increment, self._unreturned = self._unreturned, 0
        if increment:
            self._credit.grant(increment)
        return increment

    def close(self) -> None:
        self._budget.release(self._window - INITIAL_STREAM_WINDOW)
        self._window = INITIAL_STREAM_WINDOW


def is_client_stream(stream_id: int) -> bool:
    return stream_id % 2 == 1


def is_server_stream(stream_id: int) -> bool:
    return stream_id != 0 and stream_id % 2 == 0


class StreamIds:
    def __init__(self, client: bool) -> None:
        self._next = 1 if client else 2

    def next(self) -> int:
        if self._next > _MAX_STREAM_ID:
            raise MuxProtocolError("stream ids exhausted; open a new mux")
        stream_id = self._next
        self._next += 2
        return stream_id
