"""
Live dev probe: a full interaction with a client tool, on three clients.

Each run: hear the opening, type a user turn, answer the tool call Omnio
makes, hear the reply, stop. Runs on the sync WebSocket client, the async
WebSocket client, and the async WebRTC client.
"""

import asyncio
import json
import pathlib
import sys

sys.path.insert(0, "/home/miha/workspace/soniox_python_sdk/src")

from soniox import AsyncSonioxClient, SonioxClient
from soniox.types.interactions import AgentOpening, FunctionTool, InteractionConfig

# What to run, and against what. Everything the probe needs is here.
CONFIG = {
    "api_base_url": "https://api.speechdev.soniox.com/v1",
    "key_file": "/home/miha/.soniox-dev-key",
    "model": None,  # None: the first model the listing returns
    "voice": None,  # None: the first voice of that model
    "runs": ["sync websocket", "async websocket", "async webrtc"],
    "results_file": "plans/dev_turns_and_tools.json",
    "question": "What is the weather in Ljubljana?",
    "tool_answer": {"temperature_c": 7, "sky": "clear"},
    "run_timeout_sec": 120,
}

KEY = pathlib.Path(CONFIG["key_file"]).read_text().strip()
MODEL = ""
VOICE = ""
RESULTS: list[dict] = []

WEATHER = FunctionTool(
    name="get_weather",
    description="The current weather in a city.",
    parameters={
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"],
    },
)
INSTRUCTIONS = (
    "You are testing a tool. When the user asks about the weather, call get_weather "
    "with the city, then say the temperature in one short sentence. Never ask a question."
)
QUESTION = CONFIG["question"]
ANSWER = json.dumps(CONFIG["tool_answer"])


def pick_model() -> None:
    """Take the model and voice from the listing, so no name is guessed here."""
    global MODEL, VOICE
    client = SonioxClient(api_key=KEY, api_base_url=CONFIG["api_base_url"])
    listing = client.interaction_models.list()
    model = next(m for m in listing.models if CONFIG["model"] in (None, m.id))
    MODEL = model.id
    VOICE = CONFIG["voice"] or model.voices[0].id
    print("model:", MODEL, "| voice:", VOICE)
    client.close()


def config(transport: str | None) -> InteractionConfig:
    return InteractionConfig(
        model=MODEL,
        instructions=INSTRUCTIONS,
        voice=VOICE,
        opening=AgentOpening(text="Hello there."),
        tools=[WEATHER],
        typing_enabled=True,
        transport=transport,
    )


def report(label: str, seen: list[str], said: list[str], tool: dict | None) -> None:
    RESULTS.append(
        {
            "run": label,
            "model": MODEL,
            "voice": VOICE,
            "messages": seen,
            "tool_call": tool,
            "said": said,
        }
    )
    print(f"--- {label}")
    print("  messages:", " ".join(seen))
    print("  tool call:", tool)
    print("  Omnio said:", " | ".join(said))
    assert "interaction_ready" in seen, "no interaction_ready"
    assert "user_input" in seen, "the typed turn did not come back"
    assert tool is not None and tool["name"] == "get_weather", "no tool call"
    assert len(said) >= 2, "Omnio did not speak after the tool result"
    assert "7" in said[-1] or "seven" in said[-1].lower(), (
        f"the reply ignored the result: {said[-1]!r}"
    )
    assert "interaction_ended" in seen, "the interaction did not end"
    print("  OK")


def run_sync_websocket() -> None:
    client = SonioxClient(api_key=KEY, api_base_url=CONFIG["api_base_url"])
    created = client.interactions.create(config=config(None), connect_timeout_ms=30000)
    seen: list[str] = []
    said: list[str] = []
    tool: dict | None = None
    turn = 0

    with client.realtime.interactions.join(
        ws_url=created.ws_url, temp_api_key=created.temp_api_key, simulate_playback=True
    ) as session:
        seen.append("interaction_ready")
        text = ""
        while True:
            message = session.receive_message()
            if message is None:
                break
            seen.append(message.type)
            if message.type == "agent_output_text":
                text += message.text
            elif message.type == "agent_output_end":
                said.append(text)
                text = ""
                turn += 1
                if turn == 1:
                    session.send_user_text(QUESTION)
                elif turn >= 2:
                    session.stop()
            elif message.type == "tool_call":
                tool = {"name": message.name, "arguments": message.arguments}
                session.send_tool_result(message.call_id, result=ANSWER)
            elif message.type == "interaction_ended":
                break

    report("sync WebSocket", seen, said, tool)
    client.interactions.delete_if_exists(created.interaction_id)
    client.close()


async def run_async(transport: str | None, label: str) -> None:
    client = AsyncSonioxClient(api_key=KEY, api_base_url=CONFIG["api_base_url"])
    created = await client.interactions.create(config=config(transport), connect_timeout_ms=30000)
    seen: list[str] = []
    said: list[str] = []
    tool: dict | None = None
    turn = 0
    microphone = None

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

    async with session:
        seen.append("interaction_ready")
        if transport == "webrtc":

            async def feed() -> None:
                while True:
                    await session.send_audio(b"\x00\x00" * 320)
                    await asyncio.sleep(0.02)

            async def drain() -> None:
                while True:
                    await session.agent_audio.recv()

            microphone = asyncio.gather(feed(), drain())

        text = ""
        while True:
            message = await session.receive_message()
            if message is None:
                break
            seen.append(message.type)
            if message.type == "agent_output_text":
                text += message.text
            elif message.type == "agent_output_end":
                said.append(text)
                text = ""
                turn += 1
                if turn == 1:
                    await session.send_user_text(QUESTION)
                elif turn >= 2:
                    await session.stop()
            elif message.type == "tool_call":
                tool = {"name": message.name, "arguments": message.arguments}
                await session.send_tool_result(message.call_id, result=ANSWER)
            elif message.type == "interaction_ended":
                break

        if microphone is not None:
            microphone.cancel()
            await asyncio.gather(microphone, return_exceptions=True)

    report(label, seen, said, tool)
    await client.interactions.delete_if_exists(created.interaction_id)
    await client.aclose()


async def main() -> None:
    pick_model()
    failures: list[str] = []
    runs = {
        "sync websocket": lambda: asyncio.to_thread(run_sync_websocket),
        "async websocket": lambda: run_async(None, "async websocket"),
        "async webrtc": lambda: run_async("webrtc", "async webrtc"),
    }
    for name in CONFIG["runs"]:
        try:
            await asyncio.wait_for(runs[name](), CONFIG["run_timeout_sec"])
        except Exception as exc:
            failures.append(name)
            RESULTS.append({"run": name, "failed": f"{type(exc).__name__}: {exc}"})
            print(f"--- {name}\n  FAILED: {type(exc).__name__}: {exc}")

    results = pathlib.Path(CONFIG["results_file"])
    results.write_text(json.dumps({"runs": RESULTS}, indent=2) + "\n")
    print("results:", results.resolve())
    print("failed runs:", failures or "none")


asyncio.run(main())
