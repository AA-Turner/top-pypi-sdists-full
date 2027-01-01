import asyncio
import subprocess
import sys
from pathlib import Path

import pytest

from cosmosforge.core.k8s.offline import stream


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_bidirectional_exec_stream_is_bounded_and_closes(tmp_path, anyio_backend):
    loop = asyncio.get_running_loop()
    delivered = []
    async def model(reader, writer):
        try:
            body = await reader.readexactly(128 * 1024)
            delivered.append(body)
            writer.write(body[::-1])
            await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()

    path = tmp_path / 'model.sock'
    # Local loopback only. Reserve an available port and pass it to the Pod program.
    async with await asyncio.start_unix_server(model, path):
        async with await asyncio.start_server(lambda *_: None, '127.0.0.1', 0) as port:
            number = port.sockets[0].getsockname()[1]
        source = Path(stream.__file__).read_text().replace('LOCAL_PORT = 18081', f'LOCAL_PORT = {number}')
        proc = await asyncio.create_subprocess_exec(sys.executable, '-u', '-c', source,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        mux = stream.Mux(proc.stdout, proc.stdin, target=path)
        task = None
        try:
            assert await mux.frame() == (stream.READY, 0, b'')
            task = loop.create_task(mux.run())

            async def roundtrip(byte):
                reader, writer = await asyncio.open_connection('127.0.0.1', number)
                try:
                    body = byte * (128 * 1024 - 1) + b'!'
                    writer.write(body)
                    await writer.drain()
                    writer.write_eof()
                    assert await reader.readexactly(len(body)) == body[::-1]
                    assert await reader.read() == b''
                finally:
                    writer.close()
                    await writer.wait_closed()

            await asyncio.wait_for(asyncio.gather(*(roundtrip(bytes([idx])) for idx in range(4))), 8)
            assert len(delivered) == 4
        finally:
            if task:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            proc.stdin.close()
            await asyncio.wait_for(proc.wait(), 6)
            assert proc.returncode == 0, await proc.stderr.read()
            assert not mux.active

    with pytest.raises(OSError):
        await asyncio.open_connection('127.0.0.1', number)


@pytest.mark.anyio
async def test_rejects_oversized_frame(anyio_backend):
    reader = asyncio.StreamReader()
    reader.feed_data(stream.HEADER.pack(stream.DATA, 1, stream.CHUNK + 1))
    mux = stream.Mux(reader, None)
    with pytest.raises(ValueError, match='Invalid relay frame'):
        await mux.frame()
