"""The socket transport: this machine's service socket (`service_api.Connection`), hello first, fds over SCM_RIGHTS."""

from __future__ import annotations

from collections.abc import Sequence
import time

from ..service_api import TIMEOUT_S, Connection
from .transport import FENCED_ERRNOS, Channel, DeadlinePassed, FencedError, Transport, get_answer_deadline


def read_message_by_deadline(connection: Connection) -> dict:
    """The connection's next message, no read of it waiting past `set_answer_deadline`'s deadline: progress events
    restart only the socket's own (silence) timeout. `DeadlinePassed` once the deadline passed."""
    deadline = get_answer_deadline()
    try:
        return connection._read_message(deadline)
    except TimeoutError:
        if deadline is not None and time.monotonic() >= deadline:
            raise DeadlinePassed("the Probe service's answer did not come by the caller's deadline") from None
        raise


class SocketChannel(Channel):
    """One socket connection after its hello."""

    def __init__(self, connection: Connection, hello: dict) -> None:
        self.connection = connection
        self.hello = hello

    def call(self, method: str, parameters: dict | None = None, fds: Sequence[int] = ()) -> dict:
        return self.connection.call(method, parameters, fds)

    def close(self) -> None:
        self.connection.close()


class SocketTransport(Transport):
    """Connect to the socket; `FencedError` when a sandbox refuses it (EPERM/EACCES at `socket()` or `connect()`)."""

    def connect(self, timeout: float = TIMEOUT_S, *, client: str, client_version: str) -> SocketChannel:
        try:
            connection = Connection.open(timeout)
        except PermissionError as exc:
            # A private-folder check raises PermissionError too, with no errno: never read as fenced.
            if exc.errno in FENCED_ERRNOS:
                raise FencedError(exc.errno, f"the service socket is closed to this process: {exc.strerror}") from exc
            raise
        try:
            return SocketChannel(connection, connection.hello(client, client_version))
        except BaseException:
            connection.close()
            raise
