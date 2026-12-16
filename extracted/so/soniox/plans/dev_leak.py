"""
Live dev probe: does a process that runs interaction after interaction grow?

One run of the endurance probe cannot tell a leak from the cost of importing
aiortc: both show up as memory the process never gives back. So open
`sessions` interactions in a row, each `duration_sec` long with a turn in the
middle, and print what each one left behind. A leak grows session by session;
an import is paid once, by the first.
"""

import asyncio
import gc
import json
import pathlib
import resource
import sys
import time
import tracemalloc

sys.path.insert(0, "/home/miha/workspace/soniox_python_sdk/src")

from soniox import AsyncSonioxClient
from soniox.types.interactions import AgentOpening, InteractionConfig

CONFIG = {
    "api_base_url": "https://api.speechdev.soniox.com/v1",
    "key_file": "/home/miha/.soniox-dev-key",
    "transports": ["websocket", "webrtc"],
    "sessions": 4,
    "duration_sec": 45,
    "results_file": "plans/dev_leak.json",
}

KEY = pathlib.Path(CONFIG["key_file"]).read_text().strip()
SILENCE_20MS = b"\x00\x00" * 320
RESULTS: list[dict] = []


async def one_session(client: AsyncSonioxClient, transport: str, model: str, voice: str) -> int:
    created = await client.interactions.create(
        config=InteractionConfig(
            model=model,
            instructions="Answer in one short sentence. Never ask a question.",
            voice=voice,
            opening=AgentOpening(text="Ready."),
            typing_enabled=True,
            transport="webrtc" if transport == "webrtc" else None,
        ),
        connect_timeout_ms=30000,
    )
    if transport == "webrtc":
        assert created.webrtc_url is not None
        session = client.realtime.interactions.join_webrtc(
            webrtc_url=created.webrtc_url,
            temp_api_key=created.temp_api_key,
            ice_servers=created.ice_servers,
            connect_timeout_sec=25.0,
        )
    else:
        session = client.realtime.interactions.join(
            ws_url=created.ws_url, temp_api_key=created.temp_api_key, simulate_playback=True
        )

    messages = 0
    started = time.monotonic()
    async with session:

        async def feed_audio() -> None:
            while True:
                await session.send_audio(SILENCE_20MS)
                await asyncio.sleep(0.02)

        async def drain_track() -> None:
            while True:
                await session.agent_audio.recv()

        workers = [asyncio.create_task(feed_audio())]
        if transport == "webrtc":
            workers.append(asyncio.create_task(drain_track()))
        asked = False
        try:
            while time.monotonic() - started < CONFIG["duration_sec"]:
                remaining = CONFIG["duration_sec"] - (time.monotonic() - started)
                try:
                    message = await asyncio.wait_for(session.receive_message(), remaining)
                except TimeoutError:
                    break
                if message is None:
                    break
                messages += 1
                if not asked and message.type == "agent_output_end":
                    asked = True
                    await session.send_user_text("What is two plus two?")
        finally:
            for worker in workers:
                worker.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
            await session.stop()

    await client.interactions.delete(created.interaction_id)
    return messages


async def run(transport: str) -> None:
    client = AsyncSonioxClient(api_key=KEY, api_base_url=CONFIG["api_base_url"])
    listing = await client.interaction_models.list()
    model = listing.models[0]

    print(f"--- {transport}")
    rows = []
    for index in range(CONFIG["sessions"]):
        gc.collect()
        if index == 0:
            tracemalloc.start()
        before = tracemalloc.take_snapshot()
        rss_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        objects_before = len(gc.get_objects())

        messages = await one_session(client, transport, model.id, model.voices[0].id)

        gc.collect()
        after = tracemalloc.take_snapshot()
        heap_kb = sum(stat.size_diff for stat in after.compare_to(before, "filename")) / 1024
        row = {
            "session": index + 1,
            "messages": messages,
            "heap_growth_kb": round(heap_kb, 1),
            "rss_growth_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - rss_before,
            "objects_growth": len(gc.get_objects()) - objects_before,
            "live_tasks": len([t for t in asyncio.all_tasks() if not t.done()]),
        }
        rows.append(row)
        print(
            "  session:",
            row["session"],
            "| messages:",
            row["messages"],
            "| heap:",
            f"+{row['heap_growth_kb']} KiB",
            "| rss:",
            f"+{row['rss_growth_kb']} KiB",
            "| objects:",
            f"+{row['objects_growth']}",
            "| live tasks:",
            row["live_tasks"],
        )
    tracemalloc.stop()
    RESULTS.append({"transport": transport, "sessions": rows})


async def main() -> None:
    for transport in CONFIG["transports"]:
        try:
            await run(transport)
        except Exception as exc:
            RESULTS.append({"transport": transport, "fatal": f"{type(exc).__name__}: {exc}"})
            print(f"--- {transport}\n  FATAL {type(exc).__name__}: {exc}")
    pathlib.Path(CONFIG["results_file"]).write_text(json.dumps(RESULTS, indent=2))
    print("results:", CONFIG["results_file"])


asyncio.run(main())
