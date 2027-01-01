"""Synchronous E1.31 sender backed by owned native packet storage."""

import logging
import socket
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from ipaddress import IPv4Address, IPv6Address, ip_address
from typing import Self
from uuid import UUID, uuid4

from ledfx_senders import _native as _e131
from ledfx_senders import e131_packet
from ledfx_senders._destination import SocketDestination
from ledfx_senders._validation import _integer
from ledfx_senders.e131_buffer import ChannelLayout, normalize_frame
from ledfx_senders.e131_packet import DEFAULT_PORT
from ledfx_senders.frames import Frame
from ledfx_senders.sharing import (
    UniverseSettingsDiffer,
    check_can_share,
    shared_universes,
)

__all__ = [
    "ChannelLayout",
    "E131Destinations",
    "E131Part",
    "E131Sender",
    "SharedE131Sender",
]

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class E131Destinations:
    """Where an E131Sender sends its universes.

    Build one with unicast(), for one receiver, broadcast(), for every host of a
    network, or multicast(), for each universe's own group. receiver is None for
    multicast, and is_broadcast says that receiver is a broadcast address.
    """

    receiver: tuple[IPv4Address | IPv6Address, int] | None
    is_broadcast: bool = False

    def __post_init__(self) -> None:
        if self.receiver is None:
            if self.is_broadcast:
                raise ValueError("a broadcast needs its address")
            return
        address, port = self.receiver
        _integer(port, "port", 1, 65535)
        if address.is_multicast:
            raise ValueError(
                f"{address} is a multicast group: use E131Sender.multicast()"
            )
        if address.version == 6:
            raise ValueError(
                "IPv6 destinations are not supported: the UDP transport sends"
                " over IPv4 only"
            )

    @classmethod
    def unicast(
        cls, destination: str | IPv4Address | IPv6Address, port: int = DEFAULT_PORT
    ) -> Self:
        """Every universe to one receiver; a string is looked up as a host name."""
        if destination == "multicast":
            raise ValueError('"multicast" is not a host: use E131Sender.multicast()')
        address = (
            destination
            if isinstance(destination, (IPv4Address, IPv6Address))
            else ip_address(socket.gethostbyname(destination))
        )
        return cls((address, port))

    @classmethod
    def broadcast(
        cls, destination: str | IPv4Address, port: int = DEFAULT_PORT
    ) -> Self:
        """Every universe to a broadcast address, such as 192.0.2.255."""
        return cls((IPv4Address(destination), port), is_broadcast=True)

    @classmethod
    def multicast(cls) -> Self:
        """Each universe to its own group, 239.255.<high byte>.<low byte>."""
        return cls(None)

    def for_universes(self, universes: tuple[int, ...]) -> list[SocketDestination]:
        """The socket address each universe's data packets go to, in order."""
        if self.receiver is None:
            return [(e131_packet.multicast_address(u), DEFAULT_PORT) for u in universes]
        return [self.receiver] * len(universes)


def _socket_engine(destinations: E131Destinations, sync: bytes) -> _e131.Engine:
    return _e131.Engine(destinations.receiver, sync, destinations.is_broadcast)


def _log_cleanup_error(error: str | None) -> None:
    if error:
        _LOGGER.warning("E1.31 cleanup failed: %s", error)


class E131Part:
    """One light of a SharedE131Sender. Its add() makes one."""

    def __init__(
        self,
        sender: "SharedE131Sender",
        layout: ChannelLayout,
        native: _e131.EnginePart,
    ) -> None:
        self.layout = layout
        self._sender = sender
        self._native = native

    def fill(self, frame: Frame) -> None:
        """Put a frame into the light's channels of the next picture. Sends nothing.

        Takes what E131Sender.send() takes. Raises RuntimeError once the light is
        removed or the sender closed.
        """
        self._native.fill(normalize_frame(frame, self.layout.channel_count))

    def remove(self) -> None:
        """Take the light out of the sender, which clears its channels.

        They go dark at once, and the other lights in its universes show their last
        picture once more. A universe without another light ends its stream. If this
        can't go out, it is logged, and the next send() does it. A second call does
        nothing.
        """
        self._sender._remove(self._native)


class SharedE131Sender:
    """One E1.31 source for several lights, which can share universes.

    add() gives each light a part of its own to fill. send() then sends all of them as
    one picture, with one packet for each universe. Lights come and go, and the source
    keeps its CID and its sequence numbers.
    """

    def __init__(
        self,
        destinations: E131Destinations,
        *,
        source_name: str,
        cid: UUID | None = None,
        sync_universe: int = 63999,
        clock: Callable[[], float] = time.monotonic,
        _open_engine: Callable[
            [E131Destinations, bytes], _e131.Engine
        ] = _socket_engine,
    ) -> None:
        if not isinstance(destinations, E131Destinations):
            raise TypeError(
                "destinations must be E131Destinations: use E131Sender.unicast()"
                " or E131Sender.multicast()"
            )
        self._destinations = destinations
        self._source_name = source_name
        self._cid = (cid or uuid4()).bytes
        self._sync_universe = sync_universe
        self._clock = clock
        # For adding and removing. The engine has a lock of its own.
        self._lock = threading.Lock()
        # The layout and the priority of each light.
        self._lights: dict[_e131.EnginePart, tuple[ChannelLayout, int]] = {}
        sync = e131_packet.sync_template(cid=self._cid, sync_universe=sync_universe)
        self._engine = _open_engine(destinations, bytes(sync))

    @classmethod
    def _test_sender(
        cls,
        destinations: E131Destinations,
        *,
        source_name: str,
        mode: str,
        backend: str = "batched",
        batch_size: int = 64,
        override_destination: SocketDestination | None = None,
        cid: UUID | None = None,
        sync_universe: int = 63999,
        clock: Callable[[], float] = time.monotonic,
    ) -> Self:
        def open_test_engine(
            destinations: E131Destinations, sync: bytes
        ) -> _e131.Engine:
            return _e131.Engine._test_engine(
                destinations.receiver,
                sync,
                destinations.is_broadcast,
                mode,
                backend,
                batch_size,
                override_destination,
            )

        return cls(
            destinations,
            source_name=source_name,
            cid=cid,
            sync_universe=sync_universe,
            clock=clock,
            _open_engine=open_test_engine,
        )

    def add(self, layout: ChannelLayout, *, priority: int = 100) -> E131Part:
        """Add a light. It shows nothing before its first frame.

        Raises ChannelsTaken if another light has some of its channels, and
        UniverseSettingsDiffer if one has a universe with another priority.
        """
        templates = [
            bytes(
                e131_packet.data_template(
                    universe,
                    cid=self._cid,
                    source_name=self._source_name,
                    priority=priority,
                    sync_universe=self._sync_universe,
                )
            )
            for universe in layout.universes
        ]
        with self._lock:
            for other, its_priority in self._lights.values():
                check_can_share(layout, other)
                shared = shared_universes(layout, other)
                if shared and priority != its_priority:
                    raise UniverseSettingsDiffer(other, shared[0])
            native = self._engine.add(
                layout.universe,
                templates,
                self._destinations.for_universes(layout.universes),
                self._discovery(layout),
                layout.channel_count,
                layout.rgb_order,
                layout.white_mode,
                min(layout.pixels_per_device, layout.channel_count),
                layout.channel_offset,
                layout.universe_size,
                layout.pre_amble,
                layout.post_amble,
            )
            self._lights[native] = layout, priority
        return E131Part(self, layout, native)

    def _discovery(self, *added: ChannelLayout) -> list[bytes]:
        """The packets that announce the universes of all lights."""
        layouts = [*(layout for layout, _ in self._lights.values()), *added]
        universes = {u for layout in layouts for u in layout.universes}
        return list(
            e131_packet.discovery_packets(
                tuple(universes), cid=self._cid, source_name=self._source_name
            )
        )

    def _remove(self, native: _e131.EnginePart) -> None:
        with self._lock:
            if self._lights.pop(native, None) is not None:
                _log_cleanup_error(native.remove(self._discovery()))

    def send(self) -> None:
        """Send one picture of all lights. One without a new frame shows its last.

        Raises what E131Sender.send() raises for a receiver that is gone.
        """
        self._engine.send(self._clock())

    def service(self, now: float | None = None) -> None:
        """Send discovery, and the last picture again when it is due.

        See E131Sender.service().
        """
        self._engine.service(self._clock() if now is None else now)

    def close(self, blackout: bool = True) -> None:
        """Turn all lights dark, end the streams, and close the socket."""
        if not self.closed:
            self._engine.close(blackout, self._clock())
            _log_cleanup_error(self._engine.cleanup_error())

    @property
    def closed(self) -> bool:
        return self._engine.closed


class E131Sender:
    """E1.31 output to one receiver, a broadcast address, or multicast groups.

    E131Sender.unicast(), E131Sender.broadcast() and E131Sender.multicast()
    build the destinations and the sender together. For several lights in the same
    universes there is SharedE131Sender.
    """

    def __init__(
        self,
        layout: ChannelLayout,
        destinations: E131Destinations,
        *,
        source_name: str,
        priority: int = 100,
        cid: UUID | None = None,
        sync_universe: int = 63999,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._use(
            layout,
            priority,
            SharedE131Sender(
                destinations,
                source_name=source_name,
                cid=cid,
                sync_universe=sync_universe,
                clock=clock,
            ),
        )

    def _use(
        self, layout: ChannelLayout, priority: int, sender: SharedE131Sender
    ) -> None:
        self.layout = layout
        self._sender = sender
        self._engine = sender._engine
        self._part = sender.add(layout, priority=priority)._native

    @classmethod
    def unicast(
        cls,
        layout: ChannelLayout,
        destination: str | IPv4Address | IPv6Address,
        *,
        source_name: str,
        port: int = DEFAULT_PORT,
        priority: int = 100,
        cid: UUID | None = None,
        sync_universe: int = 63999,
        clock: Callable[[], float] = time.monotonic,
    ) -> Self:
        """Send every universe to one receiver. See E131Destinations.unicast()."""
        return cls(
            layout,
            E131Destinations.unicast(destination, port),
            source_name=source_name,
            priority=priority,
            cid=cid,
            sync_universe=sync_universe,
            clock=clock,
        )

    @classmethod
    def broadcast(
        cls,
        layout: ChannelLayout,
        destination: str | IPv4Address,
        *,
        source_name: str,
        port: int = DEFAULT_PORT,
        priority: int = 100,
        cid: UUID | None = None,
        sync_universe: int = 63999,
        clock: Callable[[], float] = time.monotonic,
    ) -> Self:
        """Send every universe to a broadcast address, such as 192.0.2.255."""
        return cls(
            layout,
            E131Destinations.broadcast(destination, port),
            source_name=source_name,
            priority=priority,
            cid=cid,
            sync_universe=sync_universe,
            clock=clock,
        )

    @classmethod
    def multicast(
        cls,
        layout: ChannelLayout,
        *,
        source_name: str,
        priority: int = 100,
        cid: UUID | None = None,
        sync_universe: int = 63999,
        clock: Callable[[], float] = time.monotonic,
    ) -> Self:
        """Send each universe to its own group, 239.255.<high byte>.<low byte>."""
        return cls(
            layout,
            E131Destinations.multicast(),
            source_name=source_name,
            priority=priority,
            cid=cid,
            sync_universe=sync_universe,
            clock=clock,
        )

    @classmethod
    def _test_sender(
        cls,
        layout: ChannelLayout,
        destinations: E131Destinations,
        *,
        source_name: str,
        mode: str,
        backend: str = "batched",
        batch_size: int = 64,
        override_destination: SocketDestination | None = None,
        priority: int = 100,
        cid: UUID | None = None,
        sync_universe: int = 63999,
        clock: Callable[[], float] = time.monotonic,
    ) -> Self:
        sender = cls.__new__(cls)
        sender._use(
            layout,
            priority,
            SharedE131Sender._test_sender(
                destinations,
                source_name=source_name,
                mode=mode,
                backend=backend,
                batch_size=batch_size,
                override_destination=override_destination,
                cid=cid,
                sync_universe=sync_universe,
                clock=clock,
            ),
        )
        return sender

    def send(self, frame: Frame) -> None:
        """Send one frame, then a sync packet.

        A unicast sender sends the sync to its receiver, a broadcast sender to
        its broadcast address, and a multicast sender to the sync universe's
        group.

        Raises ConnectionRefusedError when the receiver's port is closed, and
        OSError with errno EHOSTUNREACH or ENETUNREACH when its host or network
        cannot be reached. The frame is then not, or not completely, sent. The OS
        may notice only on a later send, so one that succeeds does not prove that the
        receiver is there, and the first after it is back can still raise.
        A broadcast or multicast sender does not notice a receiver that is gone. It
        raises OSError when its own host cannot send the data, except that a multicast
        sync that cannot go out is skipped.
        """
        now = self._sender._clock()
        self._part.send(normalize_frame(frame, self.layout.channel_count), now)

    def service(self, now: float | None = None) -> None:
        """Send discovery, and refresh the last frame when it is due.

        Raises the errors send() raises for the refresh. Discovery, which goes
        to its multicast group whatever the destination, never raises: one
        that cannot go out, as from a host with no multicast route, is skipped
        until the next is due.
        """
        self._sender.service(now)

    def close(self, blackout: bool = True) -> None:
        self._sender.close(blackout)

    @property
    def closed(self) -> bool:
        return self._engine.closed
