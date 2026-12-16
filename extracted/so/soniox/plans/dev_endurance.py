"""
Live dev probe: a five-minute interaction, many tool calls, and what it costs.

Per transport: hold one interaction open for `duration_sec`, feed silence the
whole time, and every `turn_every_sec` ask a question that forces a tool call.
Once, stop sending audio for `dead_air_sec` to see whether the keepalive holds
the connection.

Measured as well as survival:
  - latency per turn: ask -> first audio, ask -> output end, tool call -> result
  - the position reports the SDK sends itself, and the gaps between them
  - the audio send loop's real-time factor
  - leftover asyncio tasks, peak RSS and tracemalloc growth, for a leak
"""

import asyncio
import gc
import itertools
import json
import pathlib
import resource
import statistics
import sys
import time
import tracemalloc

sys.path.insert(0, "/home/miha/workspace/soniox_python_sdk/src")

from soniox import AsyncSonioxClient
from soniox.types.interactions import AgentOpening, FunctionTool, InteractionConfig

CONFIG = {
    "api_base_url": "https://api.speechdev.soniox.com/v1",
    "key_file": "/home/miha/.soniox-dev-key",
    "transports": ["websocket", "webrtc"],
    "duration_sec": 300,
    "turn_every_sec": 20,
    "dead_air_sec": 30,
    "dead_air_at_sec": 150,
    "results_file": "plans/dev_endurance.json",
    "run_timeout_sec": 480,
}

KEY = pathlib.Path(CONFIG["key_file"]).read_text().strip()
SILENCE_20MS = b"\x00\x00" * 320
RESULTS: list[dict] = []

TOOLS = [
    FunctionTool(
        name="get_weather",
        description="The current weather in a city.",
        parameters={
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
        },
    ),
    FunctionTool(
        name="get_time",
        description="The current time in a city.",
        parameters={
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
        },
    ),
    FunctionTool(
        name="get_stock",
        description="The last price of a ticker.",
        parameters={
            "type": "object",
            "properties": {"ticker": {"type": "string"}},
            "required": ["ticker"],
        },
    ),
]
ANSWERS = {
    "get_weather": json.dumps({"temperature_c": 7, "sky": "clear"}),
    "get_time": json.dumps({"time": "14:05"}),
    "get_stock": json.dumps({"price": 123.45}),
}
QUESTIONS = [
    "What is the weather in Ljubljana?",
    "What time is it in Tokyo?",
    "What is the price of SONX?",
]
INSTRUCTIONS = (
    "You are testing tools. Call the tool that fits the question, then answer in one "
    "short sentence. Never ask a question."
)


async def run(transport: str) -> None:
    client = AsyncSonioxClient(api_key=KEY, api_base_url=CONFIG["api_base_url"])
    listing = await client.interaction_models.list()
    model = listing.models[0]
    created = await client.interactions.create(
        config=InteractionConfig(
            model=model.id,
            instructions=INSTRUCTIONS,
            voice=model.voices[0].id,
            opening=AgentOpening(text="Ready."),
            typing_enabled=True,
            tools=TOOLS,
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
    first_audio: dict[int, float] = {}
    turns: list[dict] = []
    tool_calls: list[dict] = []
    positions: list[float] = []
    counts: dict[str, int] = {}
    errors: list[str] = []
    dead_air: dict[str, object] = {"from": None, "to": None, "survived": None}
    frames_sent = 0
    started = time.monotonic()
    stop_sending = asyncio.Event()
    pending_tool: dict[str, float] = {}

    gc.collect()
    tracemalloc.start()
    heap_at_start = tracemalloc.take_snapshot()
    rss_at_start = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    cpu_at_start = time.process_time()

    async with session:
        # What the SDK itself reports, which the caller never sees.
        sent_json = session._connection.send_json

        async def record_position(message: dict[str, object]) -> None:
            if message.get("type") == "position":
                positions.append(time.monotonic() - started)
            await sent_json(message)

        session._connection.send_json = record_position

        async def feed_audio() -> None:
            nonlocal frames_sent
            while True:
                if not stop_sending.is_set():
                    await session.send_audio(SILENCE_20MS)
                    frames_sent += 1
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
                await session.send_user_text(QUESTIONS[number % len(QUESTIONS)])

        async def dead_air_window() -> None:
            await asyncio.sleep(CONFIG["dead_air_at_sec"])
            dead_air["from"] = round(time.monotonic() - started, 1)
            stop_sending.set()
            await asyncio.sleep(CONFIG["dead_air_sec"])
            stop_sending.clear()
            dead_air["to"] = round(time.monotonic() - started, 1)

        workers = [
            asyncio.create_task(feed_audio()),
            asyncio.create_task(ask_questions()),
            asyncio.create_task(dead_air_window()),
        ]
        if transport == "webrtc":
            workers.append(asyncio.create_task(drain_track()))

        turn = 0
        try:
            while time.monotonic() - started < CONFIG["duration_sec"]:
                remaining = CONFIG["duration_sec"] - (time.monotonic() - started)
                try:
                    message = await asyncio.wait_for(session.receive_message(), remaining)
                except TimeoutError:
                    break
                if message is None:
                    errors.append(f"closed after {round(time.monotonic() - started, 1)}s")
                    break
                counts[message.type] = counts.get(message.type, 0) + 1
                now = time.monotonic()
                if message.type == "agent_output_start":
                    turn = max(asked, default=0)
                elif message.type == "agent_output_audio" and turn in asked:
                    first_audio.setdefault(turn, now)
                elif message.type == "tool_call":
                    pending_tool[message.call_id] = now
                    await session.send_tool_result(
                        message.call_id, result=ANSWERS.get(message.name, "{}")
                    )
                    tool_calls.append(
                        {
                            "name": message.name,
                            "turn": turn,
                            "at_s": round(now - started, 1),
                            "answered_in_ms": round((time.monotonic() - now) * 1000, 1),
                        }
                    )
                elif message.type == "agent_output_end":
                    if turn in asked:
                        turns.append(
                            {
                                "turn": turn,
                                "at_s": round(now - started, 1),
                                "to_first_audio_s": round(first_audio[turn] - asked[turn], 2)
                                if turn in first_audio
                                else None,
                                "to_output_end_s": round(now - asked[turn], 2),
                            }
                        )
                        asked.pop(turn)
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

    wall_clock_s = time.monotonic() - started
    cpu_s = time.process_time() - cpu_at_start
    gc.collect()
    heap_at_end = tracemalloc.take_snapshot()
    growth_kb = (
        sum(stat.size_diff for stat in heap_at_end.compare_to(heap_at_start, "filename")) / 1024
    )
    worst = heap_at_end.compare_to(heap_at_start, "filename")[:3]
    tracemalloc.stop()
    leftover = [
        task.get_name()
        for task in asyncio.all_tasks()
        if task is not asyncio.current_task() and not task.done()
    ]

    gaps = [round(b - a, 3) for a, b in itertools.pairwise(positions)]
    stored = await client.interactions.get(created.interaction_id)
    result = {
        "transport": transport,
        "interaction_id": created.interaction_id,
        "wall_clock_s": round(wall_clock_s, 1),
        "turns_asked": len(turns) + len(asked),
        "turns_answered": len(turns),
        "tool_calls": len(tool_calls),
        "tool_names": sorted({call["name"] for call in tool_calls}),
        "tool_answered_in_ms_max": max((c["answered_in_ms"] for c in tool_calls), default=None),
        "to_first_audio_s": [t["to_first_audio_s"] for t in turns],
        "to_output_end_s": [t["to_output_end_s"] for t in turns],
        "position_reports": len(positions),
        "position_gap_median_s": round(statistics.median(gaps), 3) if gaps else None,
        "position_gap_max_s": max(gaps, default=None),
        "audio_frames_sent": frames_sent,
        "real_time_factor": round(frames_sent * 0.02 / wall_clock_s, 3),
        "cpu_s": round(cpu_s, 2),
        "cpu_share": round(cpu_s / wall_clock_s, 4),
        "rss_growth_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - rss_at_start,
        "heap_growth_kb": round(growth_kb, 1),
        "heap_worst": [
            f"{pathlib.Path(s.traceback[0].filename).name}: {s.size_diff // 1024} KiB"
            for s in worst
        ],
        "leftover_tasks": leftover,
        "dead_air": dead_air,
        "message_counts": counts,
        "errors": errors,
        "server_status": stored.status,
        "server_end_reason": stored.end_reason,
        "server_duration_ms": stored.duration_ms,
    }
    RESULTS.append(result)
    print(f"--- {transport}")
    print(
        "  wall clock:", result["wall_clock_s"], "s | server:", result["server_duration_ms"], "ms"
    )
    print("  turns:", result["turns_answered"], "/", result["turns_asked"])
    print("  tools:", result["tool_calls"], result["tool_names"])
    print("  to first audio:", result["to_first_audio_s"])
    print("  to output end:", result["to_output_end_s"])
    print(
        "  positions:",
        result["position_reports"],
        "| gap median:",
        result["position_gap_median_s"],
        "s max:",
        result["position_gap_max_s"],
        "s",
    )
    print(
        "  audio frames:",
        result["audio_frames_sent"],
        "| real-time factor:",
        result["real_time_factor"],
    )
    print("  cpu:", result["cpu_s"], "s |", round(result["cpu_share"] * 100, 1), "% of one core")
    print(
        "  rss growth:",
        result["rss_growth_kb"],
        "KiB | heap growth:",
        result["heap_growth_kb"],
        "KiB",
    )
    print("  heap worst:", result["heap_worst"])
    print("  leftover tasks:", result["leftover_tasks"] or "none")
    print("  dead air:", result["dead_air"])
    print("  errors:", result["errors"] or "none")
    await client.interactions.delete(created.interaction_id)


async def main() -> None:
    for transport in CONFIG["transports"]:
        try:
            await asyncio.wait_for(run(transport), CONFIG["run_timeout_sec"])
        except Exception as exc:
            RESULTS.append({"transport": transport, "fatal": f"{type(exc).__name__}: {exc}"})
            print(f"--- {transport}\n  FATAL {type(exc).__name__}: {exc}")
    pathlib.Path(CONFIG["results_file"]).write_text(json.dumps(RESULTS, indent=2))
    print("results:", CONFIG["results_file"])


asyncio.run(main())
