import asyncio
import re
import sys
from typing import TYPE_CHECKING, NoReturn

from . import _core

if TYPE_CHECKING:
    import blokhus_core as core

SSH_PORT = 61022
_SANDBOX_ID = re.compile(r"sbx_[0-9a-f]{32}")
_CHUNK = 1 << 20


async def _upload(stdin: asyncio.StreamReader, stream: "core.Connection") -> None:
    while data := await stdin.read(_CHUNK):
        await stream.write(data)
    stream.shutdown()


async def _download(stream: "core.Connection", stdout: asyncio.StreamWriter) -> None:
    while (data := await stream.read()) is not None:
        stdout.write(data)
        await stdout.drain()
    stdout.close()


async def _stdio() -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    loop = asyncio.get_running_loop()
    stdin = asyncio.StreamReader(limit=_CHUNK)
    await loop.connect_read_pipe(
        lambda: asyncio.StreamReaderProtocol(stdin), sys.stdin.buffer
    )
    transport, protocol = await loop.connect_write_pipe(
        asyncio.streams.FlowControlMixin, sys.stdout.buffer
    )
    return stdin, asyncio.StreamWriter(transport, protocol, None, loop)


async def _proxy(sandbox_id: str) -> None:
    sandbox = await _core.client(None).get(sandbox_id, _core.headers())
    stream = await sandbox.target(None).connect(SSH_PORT, _core.headers())
    stdin, stdout = await _stdio()
    client_left = False
    try:
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(_upload(stdin, stream))
            tasks.create_task(_download(stream, stdout))
    except* OSError:
        client_left = True
    if not client_left:
        await stream.close()


def _fail(message: str) -> NoReturn:
    print(f"blokhus-ssh-proxy: {message}", file=sys.stderr)
    sys.exit(255)


def main() -> None:
    if len(sys.argv) != 2 or not _SANDBOX_ID.fullmatch(sys.argv[1]):
        _fail("usage: blokhus-ssh-proxy SANDBOX_ID")
    try:
        asyncio.run(_proxy(sys.argv[1]))
    except Exception as error:
        _fail(" ".join(f"{type(error).__name__}: {error}".split()))
