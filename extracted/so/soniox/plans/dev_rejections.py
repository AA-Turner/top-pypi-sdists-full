"""
Live dev probe: the messages the server sends back when it refuses something.

The SDK defines `message_rejected`, `user_text_rejected`, `event_rejected` and
`state_rejected`, each with a closed set of reasons, and none of them had ever
been seen from the server. One interaction per scenario, each provoking one
refusal, so a reason the server renamed shows up as a parse error here rather
than in a caller's logs.

Also the two ways an interaction ends that are not the client stopping it:
`max_duration_ms` reached, and a client that stops reading (`client_stalled`).
"""

import asyncio
import json
import pathlib
import sys
import time

sys.path.insert(0, "/home/miha/workspace/soniox_python_sdk/src")

from soniox import AsyncSonioxClient
from soniox.errors import SonioxError
from soniox.types.interactions import AgentOpening, InteractionConfig

CONFIG = {
    "api_base_url": "https://api.speechdev.soniox.com/v1",
    "key_file": "/home/miha/.soniox-dev-key",
    "scenarios": [
        "typing_disabled",
        "events_disabled",
        "text_too_long",
        "state_too_many_names",
        "unknown_message_type",
        "invalid_json",
        "tool_result_unknown_call",
        "max_duration",
        "client_stalled",
    ],
    "only": None,  # one scenario's name, to rerun it alone
    "text_too_long_chars": 100_000,
    "state_names": 200,
    "max_duration_ms": 10_000,
    "stall_sec": 90,
    "read_budget_sec": 25,
    "results_file": "plans/dev_rejections.json",
}

KEY = pathlib.Path(CONFIG["key_file"]).read_text().strip()
SILENCE_20MS = b"\x00\x00" * 320
RESULTS: list[dict] = []


async def open_interaction(client: AsyncSonioxClient, scenario: str):
    listing = await client.interaction_models.list()
    model = listing.models[0]
    created = await client.interactions.create(
        config=InteractionConfig(
            model=model.id,
            instructions="Answer in one short sentence. Never ask a question.",
            voice=model.voices[0].id,
            opening=AgentOpening(text="Ready."),
            typing_enabled=scenario != "typing_disabled",
            user_events_enabled=scenario != "events_disabled",
            max_duration_ms=CONFIG["max_duration_ms"] if scenario == "max_duration" else None,
        ),
        connect_timeout_ms=30000,
    )
    session = client.realtime.interactions.join(
        ws_url=created.ws_url, temp_api_key=created.temp_api_key, simulate_playback=True
    )
    return created, session


async def provoke(session, scenario: str) -> str | None:
    """Do the one thing this scenario is about. Returns a note for the record."""
    if scenario == "typing_disabled":
        await session.send_user_text("Hello, typing is off.")
    elif scenario == "events_disabled":
        await session.send_event("the user tapped the screen", source="user")
    elif scenario == "text_too_long":
        await session.send_user_text("x" * CONFIG["text_too_long_chars"])
    elif scenario == "state_too_many_names":
        for index in range(CONFIG["state_names"]):
            await session.send_state(f"name_{index}", f"value {index}")
    elif scenario == "unknown_message_type":
        await session._connection.send_json({"type": "polish_the_silver"})
    elif scenario == "invalid_json":
        # No SDK path sends broken JSON, so this goes straight to the socket.
        await session._connection._opened().send("{not json at all")
    elif scenario == "tool_result_unknown_call":
        await session.send_tool_result("call-that-never-was", result='{"ok": true}')
    return None


async def run(scenario: str) -> None:
    client = AsyncSonioxClient(api_key=KEY, api_base_url=CONFIG["api_base_url"])
    created, session = await open_interaction(client, scenario)
    seen: list[dict] = []
    error: str | None = None
    ended: dict | None = None
    started = time.monotonic()

    try:
        async with session:

            async def feed_audio() -> None:
                while True:
                    await session.send_audio(SILENCE_20MS)
                    await asyncio.sleep(0.02)

            feeder = asyncio.create_task(feed_audio())
            try:
                if scenario == "client_stalled":
                    # Say something long, then stop reading: the server drops a
                    # client whose unread messages pass its limit.
                    await session.send_user_text("Count slowly from one to two hundred.")
                    await asyncio.sleep(CONFIG["stall_sec"])
                else:
                    await provoke(session, scenario)

                budget = CONFIG["read_budget_sec"]
                if scenario == "max_duration":
                    budget = CONFIG["max_duration_ms"] / 1000 + 15
                deadline = time.monotonic() + budget
                while time.monotonic() < deadline:
                    try:
                        message = await asyncio.wait_for(
                            session.receive_message(), max(deadline - time.monotonic(), 0.1)
                        )
                    except TimeoutError:
                        break
                    if message is None:
                        break
                    if message.type.endswith("_rejected"):
                        seen.append(message.model_dump(mode="json"))
                    if message.type == "interaction_ended":
                        ended = message.model_dump(mode="json")
                        break
            finally:
                feeder.cancel()
                await asyncio.gather(feeder, return_exceptions=True)
    except SonioxError as exc:
        error = f"{type(exc).__name__}: {exc}"
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"

    record = await client.interactions.get(created.interaction_id)
    result = {
        "scenario": scenario,
        "rejections": seen,
        "ended": ended,
        "raised": error,
        "took_s": round(time.monotonic() - started, 1),
        "server_status": record.status,
        "server_end_reason": record.end_reason,
        "server_duration_ms": record.duration_ms,
    }
    RESULTS.append(result)
    print(f"--- {scenario}")
    print("  rejections:", json.dumps(seen) if seen else "none")
    print("  ended:", ended or "not within the budget")
    print("  raised:", error or "nothing")
    print(
        "  server:",
        result["server_status"],
        result["server_end_reason"],
        result["server_duration_ms"],
        "ms",
    )
    await client.interactions.delete_if_exists(created.interaction_id)


async def main() -> None:
    for scenario in [CONFIG["only"]] if CONFIG["only"] else CONFIG["scenarios"]:
        try:
            await run(scenario)
        except Exception as exc:
            RESULTS.append({"scenario": scenario, "fatal": f"{type(exc).__name__}: {exc}"})
            print(f"--- {scenario}\n  FATAL {type(exc).__name__}: {exc}")
    pathlib.Path(CONFIG["results_file"]).write_text(json.dumps(RESULTS, indent=2))
    print("results:", CONFIG["results_file"])


asyncio.run(main())
