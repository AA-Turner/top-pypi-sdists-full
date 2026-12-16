"""
Live dev probe: does an interaction survive a few minutes?

Per transport: hold one interaction open for `duration_sec`, feed silence the
whole time, ask a numbered question every `turn_every_sec`, and once stop
sending audio at all for `dead_air_sec` to see whether the keepalive holds the
connection. Records every turn's latency and what the server says afterwards.
"""

import asyncio
import json
import pathlib
import sys
import time

sys.path.insert(0, "/home/miha/workspace/soniox_python_sdk/src")

from soniox import AsyncSonioxClient
from soniox.types.interactions import AgentOpening, InteractionConfig

CONFIG = {
    "api_base_url": "https://api.speechdev.soniox.com/v1",
    "key_file": "/home/miha/.soniox-dev-key",
    "transports": ["websocket", "webrtc"],
    "duration_sec": 180,
    "turn_every_sec": 25,
    "dead_air_sec": 30,
    "dead_air_at_sec": 100,
    "results_file": "plans/dev_long_session.json",
    "run_timeout_sec": 420,
}

KEY = pathlib.Path(CONFIG["key_file"]).read_text().strip()
SILENCE_20MS = b"\x00\x00" * 320
RESULTS: list[dict] = []


async def run(transport: str) -> None:
    client = AsyncSonioxClient(api_key=KEY, api_base_url=CONFIG["api_base_url"])
    listing = await client.interaction_models.list()
    model = listing.models[0]
    created = await client.interactions.create(
        config=InteractionConfig(
            model=model.id,
            instructions="Answer with the number the user names and nothing else.",
            voice=model.voices[0].id,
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

    asked: dict[int, float] = {}
    answered: list[dict] = []
    counts: dict[str, int] = {}
    errors: list[str] = []
    dead_air: dict[str, object] = {"from": None, "to": None, "survived": None}
    started = time.monotonic()
    stop_sending = asyncio.Event()

    async with session:

        async def feed_audio() -> None:
            while True:
                if not stop_sending.is_set():
                    await session.send_audio(SILENCE_20MS)
                await asyncio.sleep(0.02)

        async def drain_track() -> None:
            while True:
                await session.agent_audio.recv()

        async def ask_questions() -> None:
            number = 0
            while True:
                await asyncio.sleep(CONFIG["turn_every_sec"])
                number += 1
                asked[number] = time.monotonic()
                await session.send_user_text(f"Say the number {number}.")

        async def dead_air_window() -> None:
            await asyncio.sleep(CONFIG["dead_air_at_sec"])
            dead_air["from"] = round(time.monotonic() - started, 1)
            stop_sending.set()
            await asyncio.sleep(CONFIG["dead_air_sec"])
            stop_sending.clear()
            dead_air["to"] = round(time.monotonic() - started, 1)

        workers = [asyncio.create_task(feed_audio()), asyncio.create_task(ask_questions())]
        workers.append(asyncio.create_task(dead_air_window()))
        if transport == "webrtc":
            workers.append(asyncio.create_task(drain_track()))

        pending = 0
        try:
            while time.monotonic() - started < CONFIG["duration_sec"]:
                remaining = CONFIG["duration_sec"] - (time.monotonic() - started)
                try:
                    message = await asyncio.wait_for(session.receive_message(), remaining)
                except TimeoutError:
                    break
                if message is None:
                    errors.append(
                        f"the connection closed after {round(time.monotonic() - started, 1)}s"
                    )
                    break
                counts[message.type] = counts.get(message.type, 0) + 1
                if message.type == "agent_output_start":
                    pending = max(asked, default=0)
                elif message.type == "agent_output_end":
                    if pending in asked:
                        answered.append(
                            {
                                "turn": pending,
                                "latency_s": round(time.monotonic() - asked[pending], 2),
                                "at_s": round(time.monotonic() - started, 1),
                            }
                        )
                        asked.pop(pending)
                    if transport == "websocket":
                        await asyncio.sleep(
                            await session.playback_remaining_s(message.output_index)
                        )
                elif message.type == "interaction_ended":
                    errors.append(f"ended early: {message.reason}")
                    break
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: {exc}")
        finally:
            dead_air["survived"] = not errors
            for worker in workers:
                worker.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
            try:
                await session.stop()
            except Exception as exc:
                errors.append(f"stop failed: {type(exc).__name__}: {exc}")

    stored = await client.interactions.get(created.interaction_id)
    transcript = [item async for item in client.interactions.get_transcript(created.interaction_id)]
    result = {
        "transport": transport,
        "interaction_id": created.interaction_id,
        "wall_clock_s": round(time.monotonic() - started, 1),
        "turns_asked": len(answered) + len(asked),
        "turns_answered": len(answered),
        "latencies_s": [a["latency_s"] for a in answered],
        "dead_air": dead_air,
        "message_counts": counts,
        "errors": errors,
        "server_status": stored.status,
        "server_end_reason": stored.end_reason,
        "server_duration_ms": stored.duration_ms,
        "transcript_items": len(transcript),
    }
    RESULTS.append(result)
    print(f"--- {transport}")
    print(
        "  wall clock:",
        result["wall_clock_s"],
        "s | server duration:",
        result["server_duration_ms"],
        "ms",
    )
    print(
        "  turns:",
        result["turns_answered"],
        "of",
        result["turns_asked"],
        "| latencies:",
        result["latencies_s"],
    )
    print("  dead air:", dead_air)
    print("  messages:", counts)
    print(
        "  server:",
        result["server_status"],
        result["server_end_reason"],
        "| transcript items:",
        result["transcript_items"],
    )
    print("  errors:", errors or "none")

    await client.interactions.delete_if_exists(created.interaction_id)
    await client.aclose()


async def main() -> None:
    for transport in CONFIG["transports"]:
        try:
            await asyncio.wait_for(run(transport), CONFIG["run_timeout_sec"])
        except Exception as exc:
            RESULTS.append({"transport": transport, "failed": f"{type(exc).__name__}: {exc}"})
            print(f"--- {transport}\n  FAILED: {type(exc).__name__}: {exc}")
    out = pathlib.Path(CONFIG["results_file"])
    out.write_text(json.dumps({"runs": RESULTS}, indent=2) + "\n")
    print("results:", out.resolve())


asyncio.run(main())
