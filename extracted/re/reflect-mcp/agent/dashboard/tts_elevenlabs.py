# @scry.entry
# id: code.tts-elevenlabs~4d1a4b5c
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:tts", "tts", "topic:elevenlabs", "elevenlabs", "scope:dashboard", "dashboard"]
# summary: >
#   The one ElevenLabs text-to-speech call the dashboard uses: tts_bytes(text, el_key, voice_id) streams
#   the MP3 and returns it whole (model_id a parameter, default turbo v2.5; mp3_44100_128); tts_render also returns credits and ms. The /relay voice page and Reflect's spoken
#   replies both import it, so the dashboard does not import the relay's Anthropic code to speak.
#   Also: tts_bytes, _tts_bytes, ElevenLabs TTS, text to speech, mp3 bytes, RELAY_VOICE_ID, Rachel,
#   shared tts module.
# rationale: >
#   Reflect's spoken replies need the relay's TTS call without importing relay_voice, which pulls in
#   anthropic and websockets at import time.
# applies: >
#   making speech audio on the server, adding a spoken line, changing the TTS model or format
# seeded_questions:
#   - "Where is the ElevenLabs TTS helper?"
#   - "tts_bytes shared module"
# @scry.entry.end
"""ElevenLabs text-to-speech, shared by the /relay page and Reflect's spoken replies."""
from __future__ import annotations

import time
from typing import NamedTuple, Optional

import httpx

EL_TTS_STREAM = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/stream"

# Default relay voice: Rachel (English, clear). Built-in, no save required.
RELAY_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"


DEFAULT_MODEL = "eleven_turbo_v2_5"


class Render(NamedTuple):
    audio: bytes
    credits: Optional[float]   # the character-cost header ElevenLabs returned; None when it sent none
    ms: int                    # request to last byte


def payload(text: str, model_id: str = DEFAULT_MODEL) -> dict:
    return {
        "text": text,
        "model_id": model_id,
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
        "output_format": "mp3_44100_128",
    }


async def tts_render(text: str, el_key: str, voice_id: str = RELAY_VOICE_ID,
                     model_id: str = DEFAULT_MODEL) -> Render:
    """Call ElevenLabs TTS streaming; return the MP3 with the credits billed and the render time.
    Raises RuntimeError on a non-200."""
    url = EL_TTS_STREAM.format(voice_id=voice_id)
    headers = {"xi-api-key": el_key, "Content-Type": "application/json"}
    t0 = time.monotonic()
    credits: Optional[float] = None
    async with httpx.AsyncClient(timeout=30.0) as client:
        async with client.stream("POST", url, headers=headers, json=payload(text, model_id)) as resp:
            if resp.status_code != 200:
                body = await resp.aread()
                raise RuntimeError(f"TTS {resp.status_code}: {body[:200].decode(errors='replace')}")
            try:
                credits = float(resp.headers.get("character-cost"))
            except (TypeError, ValueError):
                credits = None
            chunks: list[bytes] = []
            async for chunk in resp.aiter_bytes(2048):
                if chunk:
                    chunks.append(chunk)
    return Render(b"".join(chunks), credits, int((time.monotonic() - t0) * 1000))


async def tts_bytes(text: str, el_key: str, voice_id: str = RELAY_VOICE_ID,
                    model_id: str = DEFAULT_MODEL) -> bytes:
    """The full MP3 bytes for ``text``. /relay calls it without a model and keeps Turbo v2.5."""
    return (await tts_render(text, el_key, voice_id, model_id)).audio
