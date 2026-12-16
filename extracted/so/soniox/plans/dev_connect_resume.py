"""
Live dev probe of the two realtime calls nothing else covers:
`realtime.interactions.connect()` and `realtime.interactions.resume()`.

Both open the endpoint with the project key and send `create` or `resume` as
the first message, so neither needs a REST call first. Runs on both twins.
"""

import asyncio
import json
import pathlib
import sys

sys.path.insert(0, "/home/miha/workspace/soniox_python_sdk/src")

from soniox import AsyncSonioxClient, SonioxClient
from soniox.types.interactions import AgentOpening, InteractionConfig, ResumeInteractionConfig

CONFIG = {
    "api_base_url": "https://api.speechdev.soniox.com/v1",
    "ws_base_url": "wss://interactions-rt.speechdev.soniox.com/v1/interactions-websocket",
    "key_file": "/home/miha/.soniox-dev-key",
    "results_file": "plans/dev_connect_resume.json",
    "run_timeout_sec": 120,
}

KEY = pathlib.Path(CONFIG["key_file"]).read_text().strip()
RESULTS: list[dict] = []


def interaction_config(model: str, voice: str) -> InteractionConfig:
    return InteractionConfig(
        model=model,
        instructions="Answer in one short sentence. Never ask a question.",
        voice=voice,
        opening=AgentOpening(text="Ready."),
        typing_enabled=True,
    )


def run_sync() -> dict:
    client = SonioxClient(
        api_key=KEY,
        api_base_url=CONFIG["api_base_url"],
        interactions_websocket_base_url=CONFIG["ws_base_url"],
    )
    listing = client.interaction_models.list()
    model = listing.models[0]
    result: dict = {"twin": "sync"}

    # connect(): the interaction is created on our own connection
    seen: list[str] = []
    with client.realtime.interactions.connect(
        config=interaction_config(model.id, model.voices[0].id), simulate_playback=True
    ) as session:
        first = session.interaction_id
        session.send_user_text("What is two plus two?")
        for message in session.receive_messages():
            seen.append(message.type)
            if message.type == "agent_output_end" and len(seen) > 6:
                session.stop()
            if message.type == "interaction_ended":
                break
    result["connect_interaction_id"] = first
    result["connect_messages"] = len(seen)
    result["connect_ended"] = "interaction_ended" in seen

    # resume(): continue it on another connection of our own
    seen = []
    with client.realtime.interactions.resume(
        first, config=ResumeInteractionConfig(instructions="Answer with one word.")
    ) as session:
        second = session.interaction_id
        session.send_user_text("And three plus three?")
        for message in session.receive_messages():
            seen.append(message.type)
            if message.type == "agent_output_end":
                session.stop()
            if message.type == "interaction_ended":
                break
    result["resume_interaction_id"] = second
    result["resume_is_a_new_interaction"] = second != first
    result["resume_messages"] = len(seen)

    stored = client.interactions.get(second)
    result["resumed_from"] = stored.resumed_from == first
    # the continuation first: a parent with children refuses to go
    client.interactions.delete_if_exists(second)
    client.interactions.delete_if_exists(first)
    client.close()
    return result


async def run_async() -> dict:
    client = AsyncSonioxClient(
        api_key=KEY,
        api_base_url=CONFIG["api_base_url"],
        interactions_websocket_base_url=CONFIG["ws_base_url"],
    )
    listing = await client.interaction_models.list()
    model = listing.models[0]
    result: dict = {"twin": "async"}

    seen: list[str] = []
    async with client.realtime.interactions.connect(
        config=interaction_config(model.id, model.voices[0].id), simulate_playback=True
    ) as session:
        first = session.interaction_id
        await session.send_user_text("What is two plus two?")
        async for message in session.receive_messages():
            seen.append(message.type)
            if message.type == "agent_output_end" and len(seen) > 6:
                await session.stop()
            if message.type == "interaction_ended":
                break
    result["connect_interaction_id"] = first
    result["connect_messages"] = len(seen)
    result["connect_ended"] = "interaction_ended" in seen

    seen = []
    async with client.realtime.interactions.resume(
        first, config=ResumeInteractionConfig(instructions="Answer with one word.")
    ) as session:
        second = session.interaction_id
        await session.send_user_text("And three plus three?")
        async for message in session.receive_messages():
            seen.append(message.type)
            if message.type == "agent_output_end":
                await session.stop()
            if message.type == "interaction_ended":
                break
    result["resume_interaction_id"] = second
    result["resume_is_a_new_interaction"] = second != first
    result["resume_messages"] = len(seen)

    stored = await client.interactions.get(second)
    result["resumed_from"] = stored.resumed_from == first
    await client.interactions.delete_if_exists(second)
    await client.interactions.delete_if_exists(first)
    await client.aclose()
    return result


async def main() -> None:
    for name, call in (("sync", lambda: asyncio.to_thread(run_sync)), ("async", run_async)):
        try:
            RESULTS.append(await asyncio.wait_for(call(), CONFIG["run_timeout_sec"]))
            print(f"--- {name}")
            for key, value in RESULTS[-1].items():
                print(f"  {key}: {value}")
        except Exception as exc:
            RESULTS.append({"twin": name, "failed": f"{type(exc).__name__}: {exc}"})
            print(f"--- {name}\n  FAILED: {type(exc).__name__}: {exc}")

    out = pathlib.Path(CONFIG["results_file"])
    out.write_text(json.dumps({"runs": RESULTS}, indent=2) + "\n")
    print("results:", out.resolve())


asyncio.run(main())
