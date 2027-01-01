"""The egress proxy, run in-process on localhost. No outside network."""

import asyncio
from collections.abc import Awaitable

import pytest

from lazaret_ml.sandbox.proxy import EgressProxy, host_allowed

Events = list[dict[str, object]]


@pytest.mark.parametrize(
    ("host", "allowed"),
    [
        ("huggingface.co", True),
        ("HuggingFace.co.", True),
        ("us.aws.cdn.hf.co", True),
        ("cdn-lfs.huggingface.co", True),
        ("cas-bridge.xethub.hf.co", True),
        ("huggingface.co.evil.example", False),
        ("evilhuggingface.co", False),
        ("hf.co.evil.example", False),
        ("example.com", False),
        ("169.254.169.254", False),
        ("1.2.3.4", False),
        ("[::1]", False),
        ("", False),
        ("localhost", False),
    ],
)
def test_host_allowed(host: str, allowed: bool) -> None:
    assert host_allowed(host) is allowed


async def echo_server() -> tuple[asyncio.Server, int]:
    async def echo(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        data = await reader.read(100)
        writer.write(b"echo:" + data)
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(echo, "127.0.0.1", 0)
    return server, server.sockets[0].getsockname()[1]


async def run_proxy(
    request: bytes,
    resolve_to: list[str] | Exception = ["18.0.0.1"],  # noqa: B006
    then_send: bytes = b"",
) -> tuple[bytes, Events]:
    events: Events = []
    upstream, upstream_port = await echo_server()

    async def resolve(host: str, port: int) -> list[str]:
        if isinstance(resolve_to, Exception):
            raise resolve_to
        return resolve_to

    async def open_connection(
        address: str, port: int
    ) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        # Whatever public address was resolved, connect to the local echo server.
        return await asyncio.open_connection("127.0.0.1", upstream_port)

    proxy = EgressProxy(log=events.append, resolve=resolve, open_connection=open_connection)
    server = await asyncio.start_server(proxy.handle, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    async with server, upstream:
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        writer.write(request)
        if then_send:
            await reader.readuntil(b"\r\n\r\n")
            writer.write(then_send)
        await writer.drain()
        reply = await asyncio.wait_for(reader.read(), 5)
        writer.close()
    return reply, events


def run(coro: Awaitable[tuple[bytes, Events]]) -> tuple[bytes, Events]:
    return asyncio.run(coro)  # type: ignore[arg-type]


def test_allowed_host_is_tunnelled_and_logged() -> None:
    reply, events = run(
        run_proxy(b"CONNECT huggingface.co:443 HTTP/1.1\r\nHost: x\r\n\r\n", then_send=b"ping")
    )
    assert reply == b"echo:ping"
    assert events[-1]["allowed"] is True
    assert events[-1]["host"] == "huggingface.co"


@pytest.mark.parametrize(
    ("request_bytes", "code", "reason"),
    [
        (b"CONNECT example.com:443 HTTP/1.1\r\n\r\n", b"403", "host not allowed"),
        (b"CONNECT huggingface.co:80 HTTP/1.1\r\n\r\n", b"403", "port not allowed"),
        (b"CONNECT 169.254.169.254:443 HTTP/1.1\r\n\r\n", b"403", "host not allowed"),
        (b"GET http://huggingface.co/ HTTP/1.1\r\n\r\n", b"405", "method 'GET' not allowed"),
        (b"CONNECT huggingface.co HTTP/1.1\r\n\r\n", b"403", "port not allowed"),
        (b"nonsense\r\n\r\n", b"405", "method 'nonsense' not allowed"),
    ],
)
def test_refused_requests_are_logged(request_bytes: bytes, code: bytes, reason: str) -> None:
    reply, events = run(run_proxy(request_bytes))
    assert reply.startswith(b"HTTP/1.1 " + code)
    assert events == [
        {
            "time": events[0]["time"],
            "host": events[0]["host"],
            "port": events[0]["port"],
            "allowed": False,
            "reason": reason,
        }
    ]


@pytest.mark.parametrize(
    "address", ["169.254.169.254", "10.0.0.5", "127.0.0.1", "192.168.1.1", "::1", "fd00::1"]
)
def test_allowed_name_resolving_to_internal_address_is_refused(address: str) -> None:
    reply, events = run(
        run_proxy(b"CONNECT huggingface.co:443 HTTP/1.1\r\n\r\n", resolve_to=[address])
    )
    assert reply.startswith(b"HTTP/1.1 403")
    assert events[-1]["reason"] == "resolves to a non-public address"


def test_mixed_public_and_private_answers_are_refused() -> None:
    reply, _events = run(
        run_proxy(
            b"CONNECT huggingface.co:443 HTTP/1.1\r\n\r\n", resolve_to=["18.0.0.1", "10.0.0.1"]
        )
    )
    assert reply.startswith(b"HTTP/1.1 403")


def test_resolve_failure() -> None:
    reply, events = run(
        run_proxy(b"CONNECT huggingface.co:443 HTTP/1.1\r\n\r\n", resolve_to=OSError("nx"))
    )
    assert reply.startswith(b"HTTP/1.1 502")
    assert events[-1]["reason"] == "cannot resolve"


def test_oversized_header_is_refused() -> None:
    async def go() -> Events:
        events: Events = []
        proxy = EgressProxy(log=events.append)
        server = await asyncio.start_server(proxy.handle, "127.0.0.1", 0, limit=64)
        port = server.sockets[0].getsockname()[1]
        async with server:
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(b"CONNECT " + b"a" * 200 + b"\r\n\r\n")
            await writer.drain()
            await asyncio.wait_for(reader.read(), 5)
            writer.close()
        return events

    events = asyncio.run(go())
    assert events[-1]["allowed"] is False


def test_long_host_is_truncated_in_log() -> None:
    _reply, events = run(run_proxy(b"CONNECT " + b"x" * 1000 + b":443 HTTP/1.1\r\n\r\n"))
    host = events[-1]["host"]
    assert isinstance(host, str)
    assert len(host) <= 255


def test_ipv4_is_tried_first_and_failures_fall_through() -> None:
    tried: list[str] = []

    async def go() -> tuple[bytes, Events]:
        events: Events = []
        upstream, upstream_port = await echo_server()

        async def resolve(host: str, port: int) -> list[str]:
            return ["2600:9000::1", "18.0.0.1", "18.0.0.2"]

        async def open_connection(
            address: str, port: int
        ) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
            tried.append(address)
            if address != "18.0.0.2":
                raise OSError("no route")
            return await asyncio.open_connection("127.0.0.1", upstream_port)

        proxy = EgressProxy(log=events.append, resolve=resolve, open_connection=open_connection)
        server = await asyncio.start_server(proxy.handle, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        async with server, upstream:
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(b"CONNECT huggingface.co:443 HTTP/1.1\r\n\r\n")
            await reader.readuntil(b"\r\n\r\n")
            writer.write(b"hi")
            await writer.drain()
            reply = await asyncio.wait_for(reader.read(), 5)
            writer.close()
        return reply, events

    reply, events = asyncio.run(go())
    assert reply == b"echo:hi"
    assert tried == ["18.0.0.1", "18.0.0.2"]
    assert events[-1]["allowed"] is True
