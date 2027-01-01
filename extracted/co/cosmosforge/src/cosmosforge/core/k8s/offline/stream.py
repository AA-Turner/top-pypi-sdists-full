"""Carry bounded, bidirectional local socket traffic over one exec stream."""
import asyncio
import struct
import sys

HEADER = struct.Struct('!BII')
OPEN, DATA, END, CLOSE, READY, PING, PONG = range(7)
CHUNK = 16384
CONNECTIONS = 8
IO_TIMEOUT = 15
HEARTBEAT_TIMEOUT = 45
LOCAL_HOST = '127.0.0.1'
LOCAL_PORT = 18081


class Mux:
    def __init__(self, source, sink, *, target=None):
        self.source, self.sink, self.target = source, sink, target
        self.active = {}
        self.ending = set()
        self.next_id = 1
        self.lock = asyncio.Lock()

    async def send(self, event, tag=0, data=b''):
        async with self.lock:
            self.sink.write(HEADER.pack(event, tag, len(data)) + data)
            await asyncio.wait_for(self.sink.drain(), IO_TIMEOUT)

    async def frame(self):
        head = await asyncio.wait_for(self.source.readexactly(HEADER.size), HEARTBEAT_TIMEOUT)
        event, tag, size = HEADER.unpack(head)
        if size > CHUNK or (size and event != DATA):
            raise ValueError('Invalid relay frame')
        data = await asyncio.wait_for(self.source.readexactly(size), IO_TIMEOUT) if size else b''
        return event, tag, data

    async def accept(self, reader, writer):
        if len(self.active) >= CONNECTIONS or self.next_id >= 2**32:
            writer.close()
            return
        tag = self.next_id
        self.next_id += 1
        self.attach(tag, reader, writer, announce=True)

    def attach(self, tag, reader, writer, *, announce=False):
        task = asyncio.create_task(self.copy(tag, reader, announce))
        self.active[tag] = (writer, task)

    def drop(self, tag):
        self.ending.discard(tag)
        if entry := self.active.pop(tag, None):
            writer, task = entry
            writer.close()
            if task is not asyncio.current_task():
                task.cancel()

    async def copy(self, tag, reader, announce):
        try:
            if announce:
                await self.send(OPEN, tag)
            while data := await reader.read(CHUNK):
                await self.send(DATA, tag, data)
            await self.send(END, tag)
            if tag in self.ending:
                self.drop(tag)
                await self.send(CLOSE, tag)
        except (OSError, TimeoutError):
            self.drop(tag)
            try:
                await self.send(CLOSE, tag)
            except (OSError, TimeoutError):
                pass

    async def run(self):
        try:
            while True:
                event, tag, data = await self.frame()
                if event == OPEN and self.target and tag and tag not in self.active:
                    try:
                        if len(self.active) >= CONNECTIONS:
                            raise OSError('relay connection limit reached')
                        reader, writer = await asyncio.wait_for(
                            asyncio.open_unix_connection(self.target), IO_TIMEOUT)
                    except (OSError, TimeoutError):
                        await self.send(CLOSE, tag)
                    else:
                        self.attach(tag, reader, writer)
                elif event in (DATA, END) and tag in self.active:
                    writer, task = self.active[tag]
                    try:
                        if event == DATA:
                            writer.write(data)
                            await asyncio.wait_for(writer.drain(), IO_TIMEOUT)
                        elif not writer.is_closing():
                            writer.write_eof()
                            self.ending.add(tag)
                            if task.done():
                                self.drop(tag)
                                await self.send(CLOSE, tag)
                    except (OSError, TimeoutError):
                        self.drop(tag)
                        await self.send(CLOSE, tag)
                elif event == CLOSE:
                    self.drop(tag)
                elif event == PING and not self.target:
                    await self.send(PONG)
                elif (event == PONG and self.target) or (event in (DATA, END) and tag):
                    continue  # Data and EOF can cross a close on the wire.
                else:
                    raise ValueError('Unexpected relay frame')
        finally:
            tasks = [task for _, task in self.active.values()]
            for tag in list(self.active):
                self.drop(tag)
            await asyncio.gather(*tasks, return_exceptions=True)


async def pod_relay():
    loop = asyncio.get_running_loop()
    reader = asyncio.StreamReader()
    await loop.connect_read_pipe(lambda: asyncio.StreamReaderProtocol(reader), sys.stdin.buffer)
    protocol = asyncio.streams.FlowControlMixin(loop=loop)
    transport, _ = await loop.connect_write_pipe(lambda: protocol, sys.stdout.buffer)
    writer = asyncio.StreamWriter(transport, protocol, reader, loop)
    mux = Mux(reader, writer)
    async with await asyncio.start_server(mux.accept, LOCAL_HOST, LOCAL_PORT):
        await mux.send(READY)
        try:
            await mux.run()
        except (asyncio.IncompleteReadError, OSError, TimeoutError):
            pass


if __name__ == '__main__':
    asyncio.run(pod_relay())
