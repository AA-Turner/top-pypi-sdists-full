"""Connection: one client's connection to a Probe service, as the SDK's methods (`methods.py`) need it:
who is on the other end, the fds its request passed, and a way to send it a line. The machine service's
connection (`service/server/connections`) is this plus its subscriptions."""

from __future__ import annotations

import asyncio

from probe.foundation.service_api.wire import encode
from probe.generated.units import BYTES_PER_MIB

#: A client whose unread messages pass this is dropped, not buffered forever.
MAX_SUBSCRIBER_BUFFER = 4 * BYTES_PER_MIB
#: A reply's flush to a client that stopped reading, at most: past it the connection is dropped, never held
#: with its buffer for good (memory-leak audit B6).
SEND_TIMEOUT_S = 30.0


class Connection:
    def __init__(self, writer: asyncio.StreamWriter, peer_pid: int | None = None) -> None:
        self.writer = writer
        #: The connecting process, as the kernel says (plan D9); None where it cannot.
        self.peer_pid = peer_pid
        #: Its start time when it connected: the same process later, or not.
        self.peer_start: str | None = None
        self.hello = False
        self.client: str | None = None
        self.keepalive = False
        #: The open files the request being handled passed (`fds.py`); its handler takes them
        #: (`take_fds`), and what it leaves is closed after it.
        self.fds: list[int] = []
        #: The id of the request being handled (an event about it names it: `api.progress`).
        self.request_id: object = None
        #: The request being handled's deadline on this service's monotonic clock, when its door knew it before
        #: dispatch (a drop folder request, `drop_door`): `api.call` never sends past it.
        self.expires_at: float | None = None

    def take_fds(self) -> list[int]:
        """The request's fds, now the caller's to close."""
        fds, self.fds = self.fds, []
        return fds

    def is_gone(self) -> bool:
        transport = self.writer.transport
        return transport is None or transport.is_closing()

    def send_nowait(self, message: dict) -> bool:
        transport = self.writer.transport
        if transport is None or transport.is_closing():
            return False
        if transport.get_write_buffer_size() > MAX_SUBSCRIBER_BUFFER:
            transport.abort()
            return False
        self.writer.write(encode(message))
        return True

    async def send(self, message: dict) -> None:
        if self.send_nowait(message):
            try:
                await asyncio.wait_for(self.writer.drain(), SEND_TIMEOUT_S)
            except (asyncio.TimeoutError, TimeoutError):
                self.writer.transport.abort()  # a peer that stopped reading: its buffer let go
            except (ConnectionError, OSError):
                pass
