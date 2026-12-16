"""
Live dev probe: what Omnio hears, by how the client reports the position.

Five runs over the WebSocket, each with the same long opening:

  simulate              simulate_playback=True, the SDK times the audio
  simulate_interrupted  the same, with the user typing over the opening
  manual_full           the caller reports its own clock, to the end
  manual_truncated      the caller reports one second, then done: a muted listener
  silent                nothing is reported at all

`agent_output_heard.text` is the answer: the part of the output Omnio
believes the user heard.
"""

import asyncio
import json
import pathlib
import sys
import time

sys.path.insert(0, "/home/miha/workspace/soniox_python_sdk/src")

from soniox import AsyncSonioxClient
from soniox.errors import SonioxRealtimeError
from soniox.realtime._utils import output_bytes_per_second
from soniox.types.interactions import AgentOpening, InteractionConfig

CONFIG = {
    "api_base_url": "https://api.speechdev.soniox.com/v1",
    "key_file": "/home/miha/.soniox-dev-key",
    "model": None,
    "voice": None,
    "runs": ["simulate", "simulate_interrupted", "manual_truncated", "silent"],
    "results_file": "plans/dev_position_modes.json",
    "opening": (
        "Hello there, this is a long greeting with plenty of words in it, "
        "so that there is enough speech to cut in half and still have more to say."
    ),
    "truncate_at_s": 1.0,
    "report_interval_sec": 0.25,
    "run_timeout_sec": 120,
}

KEY = pathlib.Path(CONFIG["key_file"]).read_text().strip()
RESULTS: list[dict] = []


async def pick_model(client: AsyncSonioxClient) -> tuple[str, str]:
    listing = await client.interaction_models.list()
    model = next(m for m in listing.models if CONFIG["model"] in (None, m.id))
    return model.id, CONFIG["voice"] or model.voices[0].id


async def run(mode: str) -> None:
    client = AsyncSonioxClient(api_key=KEY, api_base_url=CONFIG["api_base_url"])
    model, voice = await pick_model(client)
    created = await client.interactions.create(
        config=InteractionConfig(
            model=model,
            instructions="Answer in one short sentence. Never ask a question.",
            voice=voice,
            opening=AgentOpening(text=CONFIG["opening"]),
            typing_enabled=True,
        ),
        connect_timeout_ms=30000,
    )

    seen: list[str] = []
    said: dict[int, str] = {}
    heard: dict[int, str] = {}
    heard_log: list[dict] = []
    cancelled: list[int] = []
    started_at: dict[int, float] = {}
    audio_s: dict[int, float] = {}
    reports: list[tuple[int, float, bool]] = []
    ticker: asyncio.Task | None = None

    session = client.realtime.interactions.join(
        ws_url=created.ws_url,
        temp_api_key=created.temp_api_key,
        simulate_playback=mode.startswith("simulate"),
    )

    async with session:
        rate = output_bytes_per_second(session.output_format, session.output_sample_rate)

        async def report_from_the_clock() -> None:
            """Report like a player would: the clock, clamped to the audio delivered."""
            while True:
                await asyncio.sleep(CONFIG["report_interval_sec"])
                for index, start in list(started_at.items()):
                    if index in cancelled:
                        continue
                    elapsed = time.monotonic() - start
                    limit = audio_s.get(index, 0.0)
                    if mode == "manual_truncated":
                        limit = min(limit, CONFIG["truncate_at_s"])
                    played = min(elapsed, limit)
                    done = played >= limit > 0.0 and index in audio_s
                    reports.append((index, round(played, 3), done))
                    try:
                        await session.report_position(index, played, done=done)
                    except SonioxRealtimeError:
                        return  # the session closed under the ticker
                    if done:
                        cancelled.append(index)

        if mode in ("manual_full", "manual_truncated"):
            ticker = asyncio.create_task(report_from_the_clock())

        turn = 0
        interrupted = False
        while True:
            message = await session.receive_message()
            if message is None:
                break
            seen.append(message.type)

            if message.type == "agent_output_start":
                started_at[message.output_index] = time.monotonic()
            elif message.type == "agent_output_audio":
                index = message.output_index
                audio_s[index] = audio_s.get(index, 0.0) + len(message.audio_bytes()) / rate
                if mode == "simulate_interrupted" and not interrupted and audio_s[index] > 1.5:
                    interrupted = True
                    await session.send_user_text("Stop. What is two plus two?")
            elif message.type == "agent_output_text":
                said[message.output_index] = said.get(message.output_index, "") + message.text
            elif message.type == "agent_output_heard":
                heard[message.output_index] = message.text
                heard_log.append({"output_index": message.output_index, "text": message.text})
            elif message.type == "agent_output_cancel":
                if message.output_index not in cancelled:
                    cancelled.append(message.output_index)
            elif message.type == "agent_output_end":
                turn += 1
                index = message.output_index
                if mode.startswith("simulate"):
                    await asyncio.sleep(await session.playback_remaining_s(index))
                elif mode in ("manual_full", "manual_truncated"):
                    # wait for this run's own idea of the playback to finish
                    target = audio_s.get(index, 0.0)
                    if mode == "manual_truncated":
                        target = min(target, CONFIG["truncate_at_s"])
                    while time.monotonic() - started_at.get(index, 0.0) < target:
                        await asyncio.sleep(0.1)
                    await asyncio.sleep(0.5)
                if turn == 1 and mode != "simulate_interrupted":
                    await session.send_user_text("What is two plus two?")
                elif turn >= 2 or mode == "simulate_interrupted":
                    await asyncio.sleep(2.0)
                    await session.stop()
            elif message.type == "interaction_ended":
                break

        if ticker is not None:
            ticker.cancel()
            await asyncio.gather(ticker, return_exceptions=True)

    first = said.get(0, "")
    first_heard = heard.get(0, "")
    result = {
        "mode": mode,
        "interaction_id": created.interaction_id,
        "reports_sent": len(reports),
        "last_reports": reports[-3:],
        "said_0": first,
        "heard_0": first_heard,
        "heard_share_of_said": round(len(first_heard) / len(first), 3) if first else None,
        "outputs": len(said),
        "said_1": said.get(1, ""),
        "heard_log": heard_log,
        "messages": seen,
    }
    RESULTS.append(result)
    print(f"--- {mode}")
    print("  reports sent:", result["reports_sent"], result["last_reports"])
    print("  said  [0]:", first)
    print("  heard [0]:", first_heard or "(nothing)")
    print("  share heard:", result["heard_share_of_said"])
    print("  next output:", result["said_1"] or "(none)")
    print("  every heard message:", heard_log or "(none)")

    await client.interactions.delete_if_exists(created.interaction_id)
    await client.aclose()


async def main() -> None:
    for mode in CONFIG["runs"]:
        try:
            await asyncio.wait_for(run(mode), CONFIG["run_timeout_sec"])
        except Exception as exc:
            RESULTS.append({"mode": mode, "failed": f"{type(exc).__name__}: {exc}"})
            print(f"--- {mode}\n  FAILED: {type(exc).__name__}: {exc}")

    out = pathlib.Path(CONFIG["results_file"])
    out.write_text(json.dumps({"runs": RESULTS}, indent=2) + "\n")
    print("results:", out.resolve())


asyncio.run(main())
