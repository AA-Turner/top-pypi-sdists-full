"""Egress proxy for the download sandbox.

The download container sits on a Docker network with no route out. Its only way out
is this proxy, which runs in its own container and allows HTTPS ``CONNECT`` to
Hugging Face hosts on port 443 and nothing else. A name that resolves to a private,
loopback, link-local or otherwise non-public address is refused, which also stops DNS
tricks aimed at internal services such as the cloud metadata endpoint.

Every attempt, allowed or not, is written to stdout as one JSON line, so the host can
see what the sandbox tried to reach.
"""

from __future__ import annotations

import asyncio
import contextlib
import ipaddress
import json
import re
import socket
import sys
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

ALLOWED_HOSTS = frozenset({"huggingface.co"})
ALLOWED_SUFFIXES = (".hf.co", ".huggingface.co")
PORT = 443

HEADER_LIMIT = 8192
HEADER_TIMEOUT = 10.0
CONNECT_TIMEOUT = 15.0
IDLE_TIMEOUT = 300.0

_HOSTNAME = re.compile(r"(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")

Resolver = Callable[[str, int], Awaitable[list[str]]]
Opener = Callable[[str, int], Awaitable[tuple[asyncio.StreamReader, asyncio.StreamWriter]]]
Logger = Callable[[dict[str, object]], None]


def host_allowed(host: str) -> bool:
    host = host.lower().rstrip(".")
    if not _HOSTNAME.fullmatch(host):
        return False  # also refuses IP literals
    return host in ALLOWED_HOSTS or host.endswith(ALLOWED_SUFFIXES)


async def system_resolve(host: str, port: int) -> list[str]:
    loop = asyncio.get_running_loop()
    infos = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return sorted({str(info[4][0]) for info in infos})


async def system_open(address: str, port: int) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    return await asyncio.open_connection(address, port)


def print_log(event: dict[str, object]) -> None:
    sys.stdout.write(json.dumps(event, sort_keys=True) + "\n")
    sys.stdout.flush()


class EgressProxy:
    def __init__(
        self,
        log: Logger = print_log,
        resolve: Resolver = system_resolve,
        open_connection: Opener = system_open,
    ) -> None:
        self._log = log
        self._resolve = resolve
        self._open = open_connection

    async def handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            await self._handle(reader, writer)
        except Exception as exc:  # never let one client take the proxy down
            self._event(None, None, False, f"error: {type(exc).__name__}")
        finally:
            writer.close()

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), HEADER_TIMEOUT)
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, TimeoutError):
            self._event(None, None, False, "no request")
            return

        request_line = head.split(b"\r\n", 1)[0].decode("latin-1")
        parts = request_line.split(" ")
        if len(parts) != 3 or parts[0] != "CONNECT":
            method = parts[0][:16] if parts else ""
            self._event(None, None, False, f"method {method!r} not allowed")
            await self._reply(writer, 405, "Method Not Allowed")
            return

        host, _, port_text = parts[1].rpartition(":")
        port = int(port_text) if port_text.isdigit() else None
        if port != PORT:
            self._event(host[:255], port, False, "port not allowed")
            await self._reply(writer, 403, "Forbidden")
            return
        if not host_allowed(host):
            self._event(host[:255], port, False, "host not allowed")
            await self._reply(writer, 403, "Forbidden")
            return

        try:
            addresses = await asyncio.wait_for(self._resolve(host, port), CONNECT_TIMEOUT)
        except (OSError, TimeoutError):
            self._event(host, port, False, "cannot resolve")
            await self._reply(writer, 502, "Bad Gateway")
            return
        if not addresses or not all(ipaddress.ip_address(a).is_global for a in addresses):
            self._event(host, port, False, "resolves to a non-public address")
            await self._reply(writer, 403, "Forbidden")
            return

        upstream = None
        # IPv4 first: many container networks have no IPv6 route out.
        for address in sorted(addresses, key=lambda a: ipaddress.ip_address(a).version):
            try:
                upstream = await asyncio.wait_for(self._open(address, port), CONNECT_TIMEOUT)
                break
            except (OSError, TimeoutError):
                continue
        if upstream is None:
            self._event(host, port, False, "cannot connect")
            await self._reply(writer, 502, "Bad Gateway")
            return
        up_reader, up_writer = upstream

        self._event(host, port, True, "allowed")
        await self._reply(writer, 200, "Connection established")
        try:
            await asyncio.gather(_pipe(reader, up_writer), _pipe(up_reader, writer))
        finally:
            up_writer.close()

    async def _reply(self, writer: asyncio.StreamWriter, code: int, text: str) -> None:
        writer.write(f"HTTP/1.1 {code} {text}\r\n\r\n".encode())
        await writer.drain()

    def _event(self, host: str | None, port: int | None, allowed: bool, reason: str) -> None:
        self._log(
            {
                "time": datetime.now(UTC).isoformat(),
                "host": host,
                "port": port,
                "allowed": allowed,
                "reason": reason,
            }
        )


async def _pipe(source: asyncio.StreamReader, sink: asyncio.StreamWriter) -> None:
    try:
        while True:
            chunk = await asyncio.wait_for(source.read(65536), IDLE_TIMEOUT)
            if not chunk:
                break
            sink.write(chunk)
            await sink.drain()
    except (OSError, TimeoutError):
        pass
    finally:
        if sink.can_write_eof():
            with contextlib.suppress(OSError):
                sink.write_eof()


async def serve(host: str = "0.0.0.0", port: int = 3128) -> None:  # noqa: S104
    proxy = EgressProxy()
    server = await asyncio.start_server(proxy.handle, host, port, limit=HEADER_LIMIT)
    async with server:
        await server.serve_forever()


def main() -> None:
    asyncio.run(serve())


if __name__ == "__main__":
    main()
