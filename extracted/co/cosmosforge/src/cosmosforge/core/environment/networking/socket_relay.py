"""Forward the agent's loopback connections to one platform Unix socket."""

import asyncio
import sys
from contextlib import suppress


async def copy_stream(reader, writer):
    while chunk := await reader.read(65536):
        writer.write(chunk)
        await writer.drain()
    writer.write_eof()


async def relay(reader, writer, socket_path):
    upstream = None
    streams = []
    try:
        incoming, upstream = await asyncio.open_unix_connection(socket_path)
        streams = [asyncio.create_task(copy_stream(reader, upstream)),
                   asyncio.create_task(copy_stream(incoming, writer))]
        await asyncio.gather(*streams)
    except OSError:
        pass
    finally:
        for stream in streams:
            stream.cancel()
        await asyncio.gather(*streams, return_exceptions=True)
        for stream in (writer, upstream):
            if stream is not None:
                stream.close()
                with suppress(OSError):
                    await stream.wait_closed()


async def serve(host, port, socket_path):
    server = await asyncio.start_server(
        lambda reader, writer: relay(reader, writer, socket_path), host, int(port))
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(serve(*sys.argv[1:]))
