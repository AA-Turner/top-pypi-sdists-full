from collections.abc import Sequence
from ipaddress import IPv4Address, IPv6Address
from typing import TypeAlias

from ledfx_senders._destination import SocketDestination

Span: TypeAlias = tuple[int, int, int, int]

def engine_info() -> dict[str, str]: ...

class _TestLockGate:
    def __init__(self) -> None: ...
    def wait_entered(self) -> None: ...
    def release(self) -> None: ...
    @property
    def timed_out(self) -> bool: ...

class PacketBanks:
    def __init__(
        self, templates: Sequence[bytes], spans: Sequence[Span], count: int
    ) -> None: ...
    def update(self, frame: object) -> None: ...
    def snapshot(self, staging: bool = False) -> tuple[bytes, ...]: ...
    def capacities(self) -> list[int]: ...

def channel_spans(
    count: int,
    rgb_order: str,
    white_mode: str,
    pixels_per_device: int,
    channel_offset: int,
    universe_size: int,
    pre_amble: bytes,
    post_amble: bytes,
) -> list[Span]: ...

class EnginePart:
    def fill(self, frame: object) -> None:
        """Put a frame into the next picture. Sends nothing."""
    def send(self, frame: object, now: float) -> None:
        """Fill, and send the picture with no other call in between.

        Raises ConnectionRefusedError when a unicast receiver's port is closed,
        and OSError with errno EHOSTUNREACH or ENETUNREACH when its host or
        network cannot be reached. Multicast reports neither. A multicast sync
        that cannot go out is counted in counters(), not raised.
        """

    def remove(self, discovery: Sequence[bytes]) -> str | None:
        """Take the part out. Gives the error if its channels can't go dark yet."""

class Engine:
    def __init__(
        self,
        destination: SocketDestination | None,
        sync: bytes,
        broadcast: bool = False,
    ) -> None: ...
    @staticmethod
    def _test_engine(
        destination: SocketDestination | None,
        sync: bytes,
        broadcast: bool,
        mode: str,
        backend: str = "batched",
        batch_size: int = 64,
        override_destination: SocketDestination | None = None,
    ) -> Engine: ...
    def add(
        self,
        universe: int,
        templates: Sequence[bytes],
        destinations: Sequence[SocketDestination],
        discovery: Sequence[bytes],
        count: int,
        rgb_order: str,
        white_mode: str,
        pixels_per_device: int,
        channel_offset: int,
        universe_size: int,
        pre_amble: bytes,
        post_amble: bytes,
    ) -> EnginePart: ...
    def _test_broadcast(self) -> bool: ...
    def _test_hold_lock(self, gate: _TestLockGate) -> None: ...
    def _test_loopback_multicast(self) -> None: ...
    def send(self, now: float) -> None:
        """Send one picture of all parts and a sync packet.

        Raises ConnectionRefusedError when a unicast receiver's port is closed,
        and OSError with errno EHOSTUNREACH or ENETUNREACH when its host or
        network cannot be reached. Multicast reports neither. A multicast sync
        that cannot go out is counted in counters(), not raised.
        """

    def service(self, now: float) -> None:
        """Send discovery and a due refresh. Raises the errors send raises.

        A discovery that cannot go out is counted in counters(), not raised.
        """
    def close(self, blackout: bool, now: float) -> None: ...
    @property
    def closed(self) -> bool: ...
    def counters(self) -> tuple[int, int, int]: ...
    def transport_info(self) -> tuple[str, int, int, int]: ...
    def cleanup_error(self) -> str | None: ...
    def captures(self) -> list[tuple[bytes, str]]: ...
    def committed_copy(self) -> list[bytes]: ...

class PacketEngine:
    def __init__(
        self,
        protocol: str,
        count: int,
        destination: SocketDestination,
        identifier: int,
        mode: str = "socket",
        backend: str = "batched",
        batch_size: int = 64,
        override_destination: SocketDestination | None = None,
        rgb_order: str = "RGB",
        white_mode: str = "None",
    ) -> None: ...
    def _test_hold_lock(self, gate: _TestLockGate) -> None: ...
    def send(self, frame: object) -> None:
        """Send one frame.

        Raises ConnectionRefusedError when the receiver's port is closed, and
        OSError with errno EHOSTUNREACH or ENETUNREACH when its host or network
        cannot be reached.
        """
    def close(self) -> None: ...
    @property
    def closed(self) -> bool: ...
    def counters(self) -> tuple[int, int, int]: ...
    def transport_info(self) -> tuple[str, int, int, int]: ...
    def captures(self) -> list[tuple[bytes, str]]: ...
    def committed_copy(self) -> list[bytes]: ...

class StatefulEngine:
    def __init__(
        self,
        protocol: str,
        pixels: int,
        destination: SocketDestination,
        mode_name: str,
        paths: list[bytes],
        timeout: int,
        minimise: bool,
        interval: float | None,
        mode: str = "socket",
        backend: str = "batched",
        batch_size: int = 64,
        override_destination: SocketDestination | None = None,
        rgb_order: str = "RGB",
        white_mode: str = "None",
    ) -> None: ...
    def send(self, frame: object, kind: int, now: float) -> None:
        """Send one frame.

        Raises ConnectionRefusedError when the receiver's port is closed, and
        OSError with errno EHOSTUNREACH or ENETUNREACH when its host or network
        cannot be reached.
        """
    def close(self) -> None: ...
    @property
    def closed(self) -> bool: ...
    def _test_hold_lock(self, gate: _TestLockGate) -> None: ...
    def counters(self) -> tuple[int, int, int]: ...
    def frame_counters(self) -> tuple[int, int, int]: ...
    def captures(self) -> list[tuple[bytes, str]]: ...
    def committed_copy(self) -> list[bytes]: ...
    def transport_info(self) -> tuple[str, int, int, int]: ...

class ArtNetEnginePart:
    def fill(self, frame: object, kind: int) -> None:
        """Put a frame into the next picture. Sends nothing."""
    def send(self, frame: object, kind: int) -> None:
        """Fill, and send the picture with no other call in between.

        Raises ConnectionRefusedError when the receiver's port is closed, and
        OSError with errno EHOSTUNREACH or ENETUNREACH when its host or network
        cannot be reached. A broadcast reports neither.
        """
    def remove(self) -> str | None:
        """Take the part out. Gives the error if its channels can't go dark yet."""

class ArtNetEngine:
    def __init__(
        self,
        destination: SocketDestination,
        broadcast: bool,
        sync: bool = False,
        mode: str = "socket",
        backend: str = "batched",
        batch_size: int = 64,
        override_destination: SocketDestination | None = None,
    ) -> None: ...
    def add(
        self,
        pixels: int,
        universe: int,
        packet_size: int,
        even_packet_size: bool,
        dmx_start_address: int,
        pixels_per_device: int,
        pre_amble: bytes,
        post_amble: bytes,
        rgb_order: str,
        white_mode: str,
    ) -> ArtNetEnginePart: ...
    def send(self) -> None:
        """Send one picture of all parts.

        Raises ConnectionRefusedError when the receiver's port is closed, and
        OSError with errno EHOSTUNREACH or ENETUNREACH when its host or network
        cannot be reached. A broadcast reports neither.
        """
    def close(self, blackout: bool = True) -> None: ...
    @property
    def closed(self) -> bool: ...
    def _test_hold_lock(self, gate: _TestLockGate) -> None: ...
    def _test_broadcast(self) -> bool: ...
    def counters(self) -> tuple[int, int, int]: ...
    def captures(self) -> list[tuple[bytes, str]]: ...
    def committed_copy(self) -> list[bytes]: ...
    def transport_info(self) -> tuple[str, int, int, int]: ...
    def cleanup_error(self) -> str | None: ...

def encode_adalight(frame: object, kind: int, count: int, order: str) -> bytes: ...
def encode_openrgb(frame: object, kind: int, count: int, device_id: int) -> bytes: ...
def encode_hue(
    frame: object,
    kind: int,
    count: int,
    identifier: bytes,
    ids: tuple[int, ...],
    sequence: int,
) -> bytes: ...
def encode_govee(frame: object, kind: int, count: int, stretch: bool) -> bytes: ...
def encode_nanoleaf_anim_data(
    frame: object, kind: int, count: int, version: int, ids: tuple[int, ...]
) -> str: ...

class NanoleafEngine:
    def transport_info(self) -> tuple[str, int, int, int]: ...
    def __init__(
        self,
        destination: SocketDestination,
        version: int,
        ids: tuple[int, ...],
        mode: str = "socket",
    ) -> None: ...
    def send(self, frame: object) -> None:
        """Send one frame.

        Raises ConnectionRefusedError when the receiver's port is closed, and
        OSError with errno EHOSTUNREACH or ENETUNREACH when its host or network
        cannot be reached.
        """
    def close(self) -> None: ...
    @property
    def closed(self) -> bool: ...
    def counters(self) -> tuple[int, int, int]: ...
    def captures(self) -> list[tuple[bytes, str]]: ...
    def committed_copy(self) -> list[bytes]: ...
    def _test_hold_lock(self, gate: _TestLockGate) -> None: ...

class TwinklyEngine:
    def __init__(
        self,
        destination: SocketDestination,
        version: int,
        token: bytes,
        pixel_count: int,
        source_pixels: tuple[int, ...],
        channel_order: tuple[int, ...],
        mode: str = "socket",
    ) -> None: ...
    def send(self, frame: object, kind: int) -> None:
        """Send one frame.

        Raises ConnectionRefusedError when the receiver's port is closed, and
        OSError with errno EHOSTUNREACH or ENETUNREACH when its host or network
        cannot be reached.
        """
    def set_token(self, token: bytes) -> None: ...
    def close(self) -> None: ...
    @property
    def closed(self) -> bool: ...
    def captures(self) -> list[tuple[bytes, str]]: ...
    def _test_hold_lock(self, gate: _TestLockGate) -> None: ...

class LifxEngine:
    def __init__(
        self,
        destination: SocketDestination,
        serial: bytes,
        source: int,
        tile_size: tuple[int, int] | None,
        pixel_count: int,
        source_pixels: tuple[int | None, ...],
        mode: str = "socket",
    ) -> None: ...
    def send(self, frame: object, kind: int) -> bool:
        """Send one frame, or drop it and return False if the light is behind.

        Raises ConnectionRefusedError when the receiver's port is closed, and
        OSError with errno EHOSTUNREACH or ENETUNREACH when its host or network
        cannot be reached.
        """
    def close(self) -> None: ...
    @property
    def closed(self) -> bool: ...
    def captures(self) -> list[tuple[bytes, str]]: ...
    def _test_hold_lock(self, gate: _TestLockGate) -> None: ...

class RGBGather:
    def __init__(self, indices: tuple[int, ...]) -> None: ...
    def encode(self, frame: object, kind: int) -> bytes: ...

class HueEngine:
    def __init__(
        self,
        destination: str | IPv4Address | IPv6Address,
        port: int,
        identity: bytes,
        key: bytes,
        identifier: bytes,
        ids: bytes,
        sequence: int,
        connect_timeout: float,
        send_timeout: float,
        close_timeout: float,
    ) -> None: ...
    def connect(self) -> None: ...
    def send(self, frame: object, kind: int) -> None: ...
    def service(self) -> None: ...
    def close(self) -> None: ...
    @property
    def connected(self) -> bool: ...
    @property
    def closed(self) -> bool: ...
    def _test_hold_lock(self, gate: _TestLockGate) -> None: ...
    def _test_hold_after_finish(self, gate: _TestLockGate) -> None: ...
    def _test_has_client(self) -> bool: ...
    def _test_send_after_snapshot(
        self, frame: object, kind: int, gate: _TestLockGate
    ) -> None: ...
