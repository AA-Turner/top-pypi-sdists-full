"""Stdio <-> WebSocket proxy used as an ssh ``ProxyCommand`` for ssh-into-task.

The pod terminates the WebSocket and bridges it to its in-pod ssh server (a
pure-Python ``asyncssh`` server, a flyte runtime dependency); this client wraps
the ssh stream in a standard WebSocket to the per-pod ``wss://`` route. We ship
it (rather than depending on ``websocat``) so ``flyte debug`` works with no extra
install — it rides on ``httpx`` (already a flyte dependency) via ``httpx-ws``.

Installed as the ``flyte-ws-proxy`` console script. Usage (normally emitted into
~/.ssh/config by ``flyte debug``):

    ProxyCommand flyte-ws-proxy <wss-url> --http-headers-file <file-with-Authorization-Bearer>
"""

from __future__ import annotations

import argparse
import asyncio
import sys

import httpx
from httpx_ws import WebSocketDisconnect, aconnect_ws

# ssh carries bulk transfers (scp, large output) in single frames; allow generous messages.
_MAX_MESSAGE_BYTES = 64 * 1024 * 1024


def _read_headers(path: str | None) -> dict:
    headers: dict = {}
    if not path:
        return headers
    with open(path) as f:
        for raw in f:
            line = raw.strip()
            if not line or ":" not in line:
                continue
            name, value = line.split(":", 1)
            headers[name.strip()] = value.strip()
    return headers


async def _run(url: str, headers: dict) -> int:
    loop = asyncio.get_event_loop()
    # No overall/read timeout (the session is long-lived); just bound the initial connect.
    timeout = httpx.Timeout(None, connect=30.0)
    async with httpx.AsyncClient(headers=headers, timeout=timeout) as client:
        async with aconnect_ws(url, client=client, max_message_size_bytes=_MAX_MESSAGE_BYTES) as ws:

            async def stdin_to_ws():
                while True:
                    data = await loop.run_in_executor(None, sys.stdin.buffer.read1, 65536)
                    if not data:
                        break
                    await ws.send_bytes(data)
                await ws.close()

            async def ws_to_stdout():
                try:
                    while True:
                        data = await ws.receive_bytes()
                        sys.stdout.buffer.write(data)
                        sys.stdout.buffer.flush()
                except WebSocketDisconnect:
                    pass

            await asyncio.gather(stdin_to_ws(), ws_to_stdout())
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="stdio<->websocket proxy for ssh ProxyCommand")
    parser.add_argument("url", help="wss:// route to the per-pod debug endpoint")
    parser.add_argument("--http-headers-file", default=None, help="file of `Header: value` lines (e.g. auth bearer)")
    args = parser.parse_args()
    headers = _read_headers(args.http_headers_file)
    try:
        return asyncio.run(_run(args.url, headers))
    except KeyboardInterrupt:
        return 130
    except Exception as e:  # surface to ssh stderr
        print(f"ws-proxy error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
