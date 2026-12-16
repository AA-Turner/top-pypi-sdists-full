"""
Live dev probe: many interactions at once, and where the limit is.

Phase 1, per transport: open `parallel[transport]` interactions in one event
loop, hold each for `duration_sec`, ask every one a question twice, and
compare what each saw with the one-at-a-time baseline. The question under load
is the SDK's own reporting: the simulated playback clock ticks four times a
second per session, and a late tick means a sparse report.

Phase 2, WebSocket only: keep opening interactions, holding every one, until
the server refuses or `ramp_cap` is reached. Records what the refusal looks
like to a caller, which is the terminal-error path.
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

sys.path.insert(0, "/home/miha/workspace/soniox_python_sdk/src")

from soniox import AsyncSonioxClient
from soniox.errors import SonioxError
from soniox.types.interactions import AgentOpening, InteractionConfig

CONFIG = {
    "api_base_url": "https://api.speechdev.soniox.com/v1",
    "key_file": "/home/miha/.soniox-dev-key",
    "parallel": {"websocket": 10, "webrtc": 4},
    "duration_sec": 90,
    "turn_at_sec": [25, 55],
    "ramp_cap": 40,
    "ramp_hold_sec": 20,
    "results_file": "plans/dev_parallel.json",
}

KEY = pathlib.Path(CONFIG["key_file"]).read_text().strip()
SILENCE_20MS = b"\x00\x00" * 320
RESULTS: list[dict] = []


async def open_session(client: AsyncSonioxClient, transport: str, model: str, voice: str):
    """Create one interaction and return the session, joined but not entered."""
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
    return created, session


async def one_of_many(
    client: AsyncSonioxClient, transport: str, model: str, voice: str, index: int
) -> dict:
    row: dict = {"index": index, "turns": [], "errors": [], "positions": []}
    opened_at = time.monotonic()
    try:
        created, session = await open_session(client, transport, model, voice)
    except Exception as exc:
        row["errors"].append(f"create/join: {type(exc).__name__}: {exc}")
        return row
    row["interaction_id"] = created.interaction_id

    asked: dict[int, float] = {}
    positions: list[float] = []
    started = time.monotonic()
    try:
        async with session:
            row["opened_in_s"] = round(time.monotonic() - opened_at, 2)
            sent_json = session._connection.send_json

            async def record_position(message: dict[str, object]) -> None:
                if message.get("type") == "position":
                    positions.append(time.monotonic())
                await sent_json(message)

            session._connection.send_json = record_position

            async def feed_audio() -> None:
                while True:
                    await session.send_audio(SILENCE_20MS)
                    await asyncio.sleep(0.02)

            async def drain_track() -> None:
                while True:
                    await session.agent_audio.recv()

            async def ask_questions() -> None:
                for number, at in enumerate(CONFIG["turn_at_sec"], start=1):
                    await asyncio.sleep(max(at - (time.monotonic() - started), 0))
                    asked[number] = time.monotonic()
                    await session.send_user_text(f"Say the number {number}.")

            workers = [
                asyncio.create_task(feed_audio()),
                asyncio.create_task(ask_questions()),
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
                        row["errors"].append("the connection closed")
                        break
                    if message.type == "agent_output_start":
                        turn = max(asked, default=0)
                    elif message.type == "agent_output_end":
                        if turn in asked:
                            row["turns"].append(round(time.monotonic() - asked.pop(turn), 2))
                    elif message.type == "interaction_ended":
                        row["errors"].append(f"ended early: {message.reason}")
                        break
            finally:
                for worker in workers:
                    worker.cancel()
                await asyncio.gather(*workers, return_exceptions=True)
                await session.stop()
    except Exception as exc:
        row["errors"].append(f"{type(exc).__name__}: {exc}")

    gaps = [round(b - a, 3) for a, b in itertools.pairwise(positions)]
    row["position_reports"] = len(positions)
    row["position_gap_median_s"] = round(statistics.median(gaps), 3) if gaps else None
    # Gaps longer than a second are the silence between turns, not a late tick.
    ticking = [gap for gap in gaps if gap < 1.0]
    row["tick_gap_max_s"] = max(ticking, default=None)
    row["tick_gap_p95_s"] = (
        round(statistics.quantiles(ticking, n=20)[-1], 3) if len(ticking) > 20 else None
    )
    row["positions"] = []
    try:
        await client.interactions.delete(row["interaction_id"])
    except SonioxError as exc:
        row["errors"].append(f"delete: {exc}")
    return row


async def phase_one(transport: str) -> None:
    client = AsyncSonioxClient(api_key=KEY, api_base_url=CONFIG["api_base_url"])
    listing = await client.interaction_models.list()
    model = listing.models[0]
    count = CONFIG["parallel"][transport]

    gc.collect()
    rss_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    cpu_before = time.process_time()
    started = time.monotonic()
    rows = await asyncio.gather(
        *(
            one_of_many(client, transport, model.id, model.voices[0].id, index)
            for index in range(count)
        )
    )
    wall_clock_s = time.monotonic() - started
    cpu_s = time.process_time() - cpu_before

    latencies = [latency for row in rows for latency in row["turns"]]
    ticks = [row["tick_gap_max_s"] for row in rows if row["tick_gap_max_s"] is not None]
    result = {
        "phase": "parallel",
        "transport": transport,
        "asked_for": count,
        "opened": len([row for row in rows if row.get("opened_in_s") is not None]),
        "clean": len([row for row in rows if not row["errors"]]),
        "turns_answered": len(latencies),
        "turns_expected": count * len(CONFIG["turn_at_sec"]),
        "latency_median_s": round(statistics.median(latencies), 2) if latencies else None,
        "latency_max_s": max(latencies, default=None),
        "open_max_s": max((row.get("opened_in_s", 0) for row in rows), default=None),
        "position_reports": sum(row["position_reports"] for row in rows),
        "tick_gap_max_s": max(ticks, default=None),
        "wall_clock_s": round(wall_clock_s, 1),
        "cpu_s": round(cpu_s, 2),
        "cpu_share": round(cpu_s / wall_clock_s, 3),
        "rss_growth_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - rss_before,
        "errors": [error for row in rows for error in row["errors"]],
    }
    RESULTS.append(result)
    print(f"--- {transport}: {count} at once")
    print("  opened:", result["opened"], "/", result["asked_for"], "| clean:", result["clean"])
    print("  slowest open:", result["open_max_s"], "s")
    print(
        "  turns:",
        result["turns_answered"],
        "/",
        result["turns_expected"],
        "| latency median:",
        result["latency_median_s"],
        "s max:",
        result["latency_max_s"],
        "s",
    )
    print(
        "  positions:",
        result["position_reports"],
        "| worst tick gap:",
        result["tick_gap_max_s"],
        "s",
    )
    print("  cpu:", result["cpu_s"], "s |", round(result["cpu_share"] * 100, 1), "% of one core")
    print("  rss growth:", result["rss_growth_kb"], "KiB")
    print("  errors:", result["errors"] or "none")


async def phase_two() -> None:
    """Keep opening WebSocket interactions until the server says no."""
    client = AsyncSonioxClient(api_key=KEY, api_base_url=CONFIG["api_base_url"])
    listing = await client.interaction_models.list()
    model = listing.models[0]
    held: list = []
    created_ids: list[str] = []
    refusal: str | None = None
    opened = 0

    try:
        while opened < CONFIG["ramp_cap"]:
            try:
                created, session = await open_session(
                    client, "websocket", model.id, model.voices[0].id
                )
                await session.aenter()
            except Exception as exc:
                refusal = f"{type(exc).__name__}: {exc}"
                break
            created_ids.append(created.interaction_id)
            held.append(session)
            opened += 1
        # The refusal may come as a message rather than at the handshake.
        if refusal is None and held:
            try:
                await asyncio.wait_for(held[-1].receive_message(), 5.0)
            except TimeoutError:
                pass
            except Exception as exc:
                refusal = f"on read: {type(exc).__name__}: {exc}"
        await asyncio.sleep(CONFIG["ramp_hold_sec"] if refusal is None else 0)
    finally:
        for session in held:
            try:
                await session.close()
            except Exception:
                pass
        for interaction_id in created_ids:
            try:
                await client.interactions.delete(interaction_id)
            except SonioxError:
                pass

    result = {
        "phase": "ramp",
        "transport": "websocket",
        "opened": opened,
        "cap": CONFIG["ramp_cap"],
        "refusal": refusal,
    }
    RESULTS.append(result)
    print("--- ramp: websocket, one after another")
    print("  opened:", opened, "of a cap of", CONFIG["ramp_cap"])
    print("  refusal:", refusal or "none, the cap came first")


async def main() -> None:
    for transport in ("websocket", "webrtc"):
        try:
            await phase_one(transport)
        except Exception as exc:
            RESULTS.append({"transport": transport, "fatal": f"{type(exc).__name__}: {exc}"})
            print(f"--- {transport}\n  FATAL {type(exc).__name__}: {exc}")
    try:
        await phase_two()
    except Exception as exc:
        RESULTS.append({"phase": "ramp", "fatal": f"{type(exc).__name__}: {exc}"})
        print(f"--- ramp\n  FATAL {type(exc).__name__}: {exc}")
    pathlib.Path(CONFIG["results_file"]).write_text(json.dumps(RESULTS, indent=2))
    print("results:", CONFIG["results_file"])


asyncio.run(main())
