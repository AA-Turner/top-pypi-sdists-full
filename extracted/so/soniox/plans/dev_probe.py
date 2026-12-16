"""Live probe of the Interactions SDK against dev. Creates one interaction and deletes it."""

import os
import sys

sys.path.insert(0, "/home/miha/workspace/soniox_python_sdk/src")

from soniox import SonioxClient
from soniox.types.interactions import AgentOpening, InteractionConfig

DEV = "https://api.speechdev.soniox.com/v1"
client = SonioxClient(api_key=os.environ["SONIOX_DEV_API_KEY"], api_base_url=DEV)

models = client.interaction_models.list()
print("models:", [(m.id, len(m.voices), len(m.languages)) for m in models.models])
model = models.models[0]
voice = model.voices[0].id
print("using:", model.id, "/", voice)

created = client.interactions.create(
    config=InteractionConfig(
        model=model.id,
        instructions="Say exactly: Hello there. Then stop.",
        voice=voice,
        opening=AgentOpening(text="Hello there."),
        input_audio_format="pcm_s16le",
        input_sample_rate=16000,
        input_num_channels=1,
        output_audio_format="pcm_s16le",
        output_sample_rate=24000,
    ),
    connect_timeout_ms=30000,
)
print("created:", created.interaction_id, "| expires:", created.expires_at)
print("ws_url host:", created.ws_url.split("?")[0])
print("webrtc_url:", created.webrtc_url, "| ice servers:", created.ice_servers)

seen: list[str] = []
audio_bytes = 0
with client.realtime.interactions.join(
    ws_url=created.ws_url, temp_api_key=created.temp_api_key
) as session:
    print(
        "ready:",
        session.interaction_id,
        session.input_format,
        session.input_sample_rate,
        "->",
        session.output_format,
        session.output_sample_rate,
    )
    silence = b"\x00" * 3200  # 100 ms of 16 kHz mono pcm_s16le
    for _ in range(20):
        session.send_audio(silence)
    played = 0.0
    for message in session.receive_messages():
        seen.append(message.type)
        if message.type == "agent_output_audio":
            audio_bytes += len(message.audio_bytes())
            played += len(message.audio_bytes()) / (24000 * 2)
            session.report_position(message.output_index, played)
        if message.type == "agent_output_end":
            session.report_position(message.output_index, played, done=True)
            session.stop()
        if len(seen) > 400:
            session.stop()

print("messages:", len(seen), "| audio:", audio_bytes, "bytes")
print("types:", sorted(set(seen)))
print(
    "last:",
    session.last_message.type if session.last_message else None,
    getattr(session.last_message, "reason", None),
)

stored = client.interactions.get(created.interaction_id)
print("stored:", stored.status, stored.end_reason, "| duration_ms:", stored.duration_ms)
print("config keys:", sorted(stored.config)[:8], "...")
transcript = list(client.interactions.get_transcript(created.interaction_id))
print("transcript:", [(i.type, getattr(i, "text", "")[:40]) for i in transcript])
print(
    "listed:",
    any(i.interaction_id == created.interaction_id for i in client.interactions.list_all()),
)
client.interactions.delete(created.interaction_id)
print("deleted; get_or_none ->", client.interactions.get_or_none(created.interaction_id))
