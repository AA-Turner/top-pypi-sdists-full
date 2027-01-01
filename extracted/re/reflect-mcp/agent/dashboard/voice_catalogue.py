# @scry.entry
# id: code.voice-catalogue~c1465029
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:settings"
#   - "settings"
#   - "voice-picker"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The voices the Settings voice picker lists, and each user's chosen
#   voice per voice provider (originator Q246, decision fd1cd68d). The
#   catalogue is static/voice/samples/catalogue.json: for each provider
#   (elevenlabs, gemini_live) its default voice, whether calls use the
#   chosen voice yet ("wired"), and every voice with its name, full
#   description, the provider's voice id, a sample MP3 and its length.
#   The choice is the setting voice.voice.<provider> in the per-user
#   store; saving the default clears it. GET
#   /voice/samples/<provider>/<file>.mp3 serves a sample to a signed-in
#   user through FileResponse, which answers Range requests with 206, so
#   an iPhone can seek. Also: voice catalogue, voice choice, chosen voice,
#   voice.voice setting, voice samples, sample clips, byte range, 206,
#   Helen, Fola, catalogue.json, provider_voice_id, wired.
# rationale: >
#   Keeps the voice list, the per-user choice and the sample files in one
#   place, so the Settings picker, and later the Gemini and ElevenLabs
#   wiring units, read the same choice.
# applies: >
#   adding a voice to the picker, reading a user's chosen voice, wiring a
#   provider to the chosen voice, serving voice sample clips
# seeded_questions:
#   - "Which voice did this user choose for ElevenLabs?"
#   - "Where is the list of voices the Settings picker shows?"
#   - "voice.voice setting per provider"
#   - "voice sample clips range requests"
# @scry.entry.end
"""Voice catalogue and the per-user voice choice, per provider."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Optional

from fastapi import Request
from fastapi.responses import FileResponse, Response

from agent.dashboard import user_settings
from agent.dashboard.core.paths import PATHS

SAMPLES_DIR = Path(__file__).parent / "static" / "voice" / "samples"
CATALOGUE = SAMPLES_DIR / "catalogue.json"
SETTING_ID = "voice.voice"
_FILE_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,80}\.mp3$")


@lru_cache(maxsize=1)
def _load() -> dict:
    return json.loads(CATALOGUE.read_text())["providers"]


def providers() -> list[str]:
    return list(_load())


def voices(provider: str) -> list[dict]:
    """The provider's voices, in catalogue order. [] for an unknown one."""
    return list(_load().get(provider, {}).get("voices", []))


def default(provider: str) -> Optional[str]:
    return _load().get(provider, {}).get("default")


def wired(provider: str) -> bool:
    """True once that provider's calls use the chosen voice."""
    return bool(_load().get(provider, {}).get("wired"))


def today(provider: str) -> Optional[dict]:
    """The voice calls use before the provider is wired, where known."""
    return find(provider, _load().get(provider, {}).get("today"))


def find(provider: str, voice_id: Optional[str]) -> Optional[dict]:
    return next((v for v in voices(provider) if v["id"] == voice_id), None)


def key(provider: str) -> str:
    """The per-user store key of the provider's choice."""
    return f"{SETTING_ID}.{provider}"


def saved_value(email: Optional[str], provider: str) -> Optional[str]:
    """The voice the user chose for this provider, or None."""
    v = user_settings.get(PATHS.root, email).get(key(provider))
    return v if isinstance(v, str) and find(provider, v) else None


def chosen(email: Optional[str], provider: str) -> Optional[dict]:
    """The catalogue entry the user's calls on this provider should use."""
    return find(provider, saved_value(email, provider) or default(provider))


def save(email: str, provider: str, voice_id: Optional[str]) -> None:
    """Save the choice; the default (or None) clears it."""
    keep = voice_id if voice_id and voice_id != default(provider) else None
    user_settings.put(PATHS.root, email, {key(provider): keep})


def sample_url(voice: dict) -> str:
    return f"/voice/samples/{voice['sample']}"


def register_routes(app, authed_fn, denied_fn) -> None:
    @app.get("/voice/samples/{provider}/{filename}")
    async def voice_sample(request: Request, provider: str, filename: str):
        """One voice sample. FileResponse answers Range with 206."""
        if not authed_fn(request):
            return denied_fn(request)
        if provider not in providers() or not _FILE_RE.fullmatch(filename):
            return Response(status_code=404)
        path = SAMPLES_DIR / provider / filename
        if not path.is_file():
            return Response(status_code=404)
        return FileResponse(path, media_type="audio/mpeg",
                            headers={"Cache-Control": "private, max-age=86400"})
