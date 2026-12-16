"""
Edge cases through Toxiproxy: what the SDK does on a bad network.

A local server speaks enough of the interactions protocol to get a session
running. Toxiproxy sits between the SDK and that server, so each scenario can
add latency, cut the connection with an RST, blackhole the data, squeeze the
bandwidth or stall the close, and the probe records what the caller sees.

Needs the container image and nothing else:
  podman run --rm -d --network host ghcr.io/shopify/toxiproxy:2.11.0
"""

import asyncio
import json
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, "/home/miha/workspace/soniox_python_sdk/src")

import httpx
from websockets.asyncio.server import ServerConnection, serve

from soniox import AsyncSonioxClient
from soniox.types.interactions import AgentOpening, InteractionConfig

CONFIG = {
    "image": "ghcr.io/shopify/toxiproxy:2.11.0",
    "control": "http://127.0.0.1:8474",
    "proxy_port": 8999,
    "results_file": "plans/toxi_edge_cases.json",
    "scenarios": [
        "healthy",
        "latency_1500ms",
        "connect_blackholed",
        "reset_mid_interaction",
        "proxy_disabled_mid_interaction",
        "bandwidth_1kbps",
        "slow_close",
    ],
}
RESULTS: list[dict] = []
READY = {
    "type": "interaction_ready",
    "interaction_id": "local-1",
    "input_format": "pcm_s16le",
    "input_sample_rate": 16000,
    "input_num_channels": 1,
    "output_format": "pcm_s16le",
    "output_sample_rate": 24000,
}


async def emulator(ws: ServerConnection) -> None:
    """
    Enough of the protocol for a session to start, then one frame every 400 ms.

    The frames trickle so that a scenario which cuts the connection cuts it
    between frames, rather than after the client already holds them all.
    """
    await ws.recv()  # the create frame
    await ws.send(json.dumps(READY))
    frames = [
        {"type": "agent_output_start", "output_index": 0},
        {"type": "agent_output_text", "output_index": 0, "text": "Hello"},
        {"type": "agent_output_text", "output_index": 0, "text": " there."},
        {"type": "agent_output_text_end", "output_index": 0, "text": "Hello there."},
        {"type": "agent_output_end", "output_index": 0},
    ]
    try:
        for frame in frames:
            await asyncio.sleep(0.4)
            await ws.send(json.dumps(frame))
        async for _frame in ws:
            pass
    except Exception:
        return


class Toxiproxy:
    """The container's control API, for one proxy named `interactions`."""

    def __init__(self, upstream_port: int) -> None:
        self._client = httpx.Client(base_url=CONFIG["control"], timeout=10.0)
        self._upstream = f"127.0.0.1:{upstream_port}"

    def reset(self) -> None:
        self._client.post("/reset")
        self._client.delete("/proxies/interactions")
        self._client.post(
            "/proxies",
            json={
                "name": "interactions",
                "listen": f"127.0.0.1:{CONFIG['proxy_port']}",
                "upstream": self._upstream,
                "enabled": True,
            },
        )

    def toxic(self, name: str, kind: str, stream: str, **attributes: object) -> None:
        self._client.post(
            "/proxies/interactions/toxics",
            json={"name": name, "type": kind, "stream": stream, "attributes": attributes},
        )

    def disable(self) -> None:
        self._client.post("/proxies/interactions", json={"enabled": False})

    def close(self) -> None:
        self._client.close()


def client() -> AsyncSonioxClient:
    return AsyncSonioxClient(
        api_key="local-key",
        interactions_websocket_base_url=f"ws://127.0.0.1:{CONFIG['proxy_port']}",
    )


def interaction() -> InteractionConfig:
    return InteractionConfig(
        model="omnio-v1",
        instructions="Say hello.",
        voice="Daniel",
        opening=AgentOpening(text="Hello."),
    )


async def scenario(name: str, toxi: Toxiproxy) -> dict:
    """Run one session through the proxy and record what the caller sees."""
    toxi.reset()
    if name == "latency_1500ms":
        toxi.toxic("lat", "latency", "downstream", latency=1500, jitter=0)
    elif name == "connect_blackholed":
        toxi.toxic("black", "timeout", "downstream", timeout=0)
    elif name == "bandwidth_1kbps":
        toxi.toxic("slow", "bandwidth", "upstream", rate=1)
    elif name == "slow_close":
        toxi.toxic("close", "slow_close", "downstream", delay=3000)

    record: dict = {"scenario": name}
    started = time.monotonic()
    sdk = client()
    try:
        session = sdk.realtime.interactions.connect(config=interaction(), connect_timeout_sec=3.0)
        async with session:
            record["connected_in_s"] = round(time.monotonic() - started, 2)
            record["interaction_id"] = session.interaction_id

            if name == "reset_mid_interaction":
                toxi.toxic("rst", "reset_peer", "downstream", timeout=200)
            elif name == "proxy_disabled_mid_interaction":
                toxi.disable()

            seen: list[str] = []
            await asyncio.sleep(0.5)  # one frame in, then break the connection
            if name == "bandwidth_1kbps":
                sending = time.monotonic()
                for _ in range(20):
                    await session.send_audio(b"\x00" * 1024)
                record["sent_20_kib_in_s"] = round(time.monotonic() - sending, 2)

            try:
                while len(seen) < 4:
                    message = await asyncio.wait_for(session.receive_message(), 8.0)
                    if message is None:
                        seen.append("closed")
                        break
                    seen.append(message.type)
            except TimeoutError:
                seen.append("read timed out")
            except Exception as exc:
                seen.append(f"{type(exc).__name__}: {exc}"[:80])
            record["messages"] = seen
            record["a_dead_connection_looks_like"] = seen[-1] if seen else "nothing"

            closing = time.monotonic()
        record["closed_in_s"] = round(time.monotonic() - closing, 2)
    except Exception as exc:
        record["raised"] = f"{type(exc).__name__}: {exc}"[:120]
        record["raised_after_s"] = round(time.monotonic() - started, 2)
    finally:
        await sdk.aclose()

    record["total_s"] = round(time.monotonic() - started, 2)
    return record


async def main() -> None:
    container = subprocess.run(
        ["podman", "run", "--rm", "-d", "--network", "host", CONFIG["image"]],
        capture_output=True,
        text=True,
    )
    if container.returncode != 0:
        print("could not start toxiproxy:", container.stderr.strip()[:200])
        return
    container_id = container.stdout.strip()
    print("toxiproxy:", container_id[:12])

    try:
        for _ in range(40):
            try:
                httpx.get(CONFIG["control"] + "/version", timeout=1.0)
                break
            except Exception:
                await asyncio.sleep(0.25)

        async with serve(emulator, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            print("emulator on", port)
            toxi = Toxiproxy(port)
            for name in CONFIG["scenarios"]:
                record = await scenario(name, toxi)
                RESULTS.append(record)
                print(f"--- {name}")
                for key, value in record.items():
                    if key != "scenario":
                        print(f"    {key}: {value}")
            toxi.close()
    finally:
        subprocess.run(["podman", "stop", container_id], capture_output=True)

    out = pathlib.Path(CONFIG["results_file"])
    out.write_text(json.dumps({"scenarios": RESULTS}, indent=2) + "\n")
    print("results:", out.resolve())


asyncio.run(main())
