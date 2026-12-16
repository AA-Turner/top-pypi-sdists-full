"""Exercise every Interactions call against dev. Creates and deletes its own interactions."""

import pathlib
import sys

sys.path.insert(0, "/home/miha/workspace/soniox_python_sdk/src")

from soniox import SonioxClient
from soniox.types.interactions import (
    AgentOpening,
    FunctionTool,
    InteractionConfig,
    ResumeInteractionConfig,
)

client = SonioxClient(
    api_key=pathlib.Path("/home/miha/.soniox-dev-key").read_text().strip(),
    api_base_url="https://api.speechdev.soniox.com/v1",
)

WEATHER = FunctionTool(
    name="get_weather",
    description="The weather in a city right now.",
    parameters={
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"],
    },
)

created = client.interactions.create(
    config=InteractionConfig(
        model="omnio-v1",
        instructions=(
            "You are testing an SDK. Answer in one short sentence. "
            "Call get_weather whenever the user asks about weather."
        ),
        voice="Daniel",
        opening=AgentOpening(text="Ready."),
        tools=[WEATHER],
        typing_enabled=True,
        user_events_enabled=True,
        system_events_enabled=True,
        initial_state={"page": "checkout"},
        output_audio_format="pcm_s16le",
        output_sample_rate=24000,
    ),
    connect_timeout_ms=30000,
)
print("1 create           :", created.interaction_id)

seen: list[str] = []
tool_calls: list[tuple[str, str]] = []
with client.realtime.interactions.join(
    ws_url=created.ws_url, temp_api_key=created.temp_api_key
) as session:
    print(
        "2 join             :",
        session.interaction_id,
        session.output_format,
        session.output_sample_rate,
    )
    session.send_state("page", "cart")
    session.send_event('{"event":"slot_selected","slot":"Thu 15:30"}', source="user")
    session.send_event("PAYMENT_CONFIRMED booking=B-2207", source="system")
    session.send_user_text("What is the weather in Ljubljana?")

    played: dict[int, float] = {}
    answered = False
    for message in session.receive_messages():
        seen.append(message.type)
        if message.type == "agent_output_audio":
            index = message.output_index
            played[index] = played.get(index, 0.0) + len(message.audio_bytes()) / (24000 * 2)
            session.report_position(index, played[index])
        elif message.type == "agent_output_end":
            session.report_position(
                message.output_index, played.get(message.output_index, 0.0), done=True
            )
        elif message.type == "tool_call":
            tool_calls.append((message.name, message.arguments))
            session.send_tool_result(message.call_id, result='{"celsius": 3, "sky": "fog"}')
        elif message.type == "tool_result" and not answered:
            answered = True
            session.stop_agent_output()
            session.send_user_text("Thanks, goodbye.")
        elif message.type == "agent_output_heard" and answered:
            session.stop()
        if len(seen) > 600:
            session.stop()

print("3 messages         :", len(seen), "|", sorted(set(seen)))
print("4 tool call        :", tool_calls)
print(
    "5 ended            :", session.last_message.type, getattr(session.last_message, "reason", None)
)

stored = client.interactions.get(created.interaction_id)
print("6 get              :", stored.status, stored.end_reason, stored.duration_ms, "ms")
print(
    "7 stored tools     :", [t.get("name") or t.get("type") for t in stored.config.get("tools", [])]
)

ascending = list(client.interactions.get_transcript(created.interaction_id, limit=2))
descending = list(
    client.interactions.get_transcript(created.interaction_id, limit=2, sort="sequence_desc")
)
print(
    "8 transcript asc   :",
    [(i.type, getattr(i, "text", getattr(i, "name", ""))[:28]) for i in ascending],
)
print(
    "9 transcript desc  :",
    [i.type for i in descending],
    "| reversed:",
    [i.type for i in descending] == [i.type for i in ascending][::-1],
)

page = client.interactions.list(limit=1)
print("10 list page       :", len(page.interactions), "| cursor:", bool(page.next_page_cursor))
print(
    "11 list_all finds  :",
    any(i.interaction_id == created.interaction_id for i in client.interactions.list_all(limit=2)),
)

resumed = client.interactions.resume(
    created.interaction_id,
    config=ResumeInteractionConfig(initial_state={"page": None}, opening=AgentOpening()),
)
print("12 rest resume     :", resumed.interaction_id)
with client.realtime.interactions.join(
    ws_url=resumed.ws_url, temp_api_key=resumed.temp_api_key
) as child:
    child.stop()
    for _message in child.receive_messages():
        pass
child_record = client.interactions.get(resumed.interaction_id)
print("13 resumed_from    :", child_record.resumed_from == created.interaction_id)

client.interactions.delete(created.interaction_id, detach_continuations=True)
print(
    "14 detached parent :",
    client.interactions.get_or_none(created.interaction_id) is None,
    "| child resumed_from now:",
    client.interactions.get(resumed.interaction_id).resumed_from,
)
client.interactions.delete_if_exists(resumed.interaction_id)
client.interactions.delete_if_exists(resumed.interaction_id)
print("15 deleted twice   :", client.interactions.get_or_none(resumed.interaction_id) is None)
