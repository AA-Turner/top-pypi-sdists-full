# @scry.entry
# id: code.voice-audio-upload~bbdd23b6
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:recording"
#   - "recording"
#   - "topic:clean-track"
#   - "clean-track"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   Server side of the /voice clean-track recorder: the originator's own
#   microphone, one WAV file per user turn, recorded in the browser by
#   voice-clean-track.js. POST /voice/audio takes the raw WAV body with
#   the turn's metadata in headers (X-Voice-Conversation, X-Voice-Turn-At,
#   X-Voice-Session, X-Voice-Text percent-encoded) and stores
#   agent/runtime/state/voice-audio/<conversation_id>/<turn_at>.wav, a
#   .json sidecar beside it and one line in voice-audio/index.jsonl. The
#   folder is gitignored, has no scry markers and is served only to a
#   signed-in user by GET /voice/audio/<conversation_id>/<file>. The
#   per-user setting voice.record_audio ("on" / "off") lives in the
#   per-user store (user_settings.py); its default is on for users with
#   the inbox role in users.yaml (the originator) and off for everyone
#   else. An upload from a user whose setting is off is refused (403).
#   Also: voice audio upload, record my voice, originator voice acting,
#   per-turn audio, mic track, voice-audio folder, index.jsonl,
#   record_audio setting, speech-to-speech source audio.
# rationale: >
#   ElevenLabs keeps only one mixed recording of a call, so the
#   originator's acted lines cannot be cut out cleanly where they overlap
#   the Overseer. A clean per-turn track of their microphone is the
#   source for later speech-to-speech work (followup
#   2026-12-17T09-05-00Z-voice-clean-track-recorder-after-v2).
# applies: >
#   changing where /voice turn audio is stored, changing the record my
#   voice setting, serving recorded turn audio, reading voice-audio
#   index.jsonl, matching turn audio to its transcript
# seeded_questions:
#   - "Where are the originator's recorded voice turns stored?"
#   - "How do I turn off voice recording on /voice?"
#   - "voice-audio index.jsonl clean track"
#   - "Who has voice recording on by default?"
# @scry.entry.end
"""POST /voice/audio: store one recorded user turn of a /voice call."""
from __future__ import annotations

import json
import logging
import re
import threading
import time
from pathlib import Path
from urllib.parse import unquote

from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse

from agent.dashboard import user_settings
from agent.dashboard.core.paths import PATHS
from agent.lib import users as _users

_log = logging.getLogger(__name__)

SETTING_ID = "voice.record_audio"
OPTIONS = (("on", "On"), ("off", "Off"))
MAX_BYTES = 25 * 1024 * 1024      # about 9 minutes of 24 kHz 16-bit mono
MAX_TEXT = 20_000
_SAFE = re.compile(r"[^A-Za-z0-9_.-]")
_FILE_RE = re.compile(r"^[A-Za-z0-9_.-]{1,120}\.(wav|json)$")
_lock = threading.Lock()


def audio_dir(root: Path | None = None) -> Path:
    return (root or PATHS.root) / "agent" / "runtime" / "state" / "voice-audio"


def default_for(email: str | None) -> str:
    """On for the originator (the inbox role), off for every other user."""
    if not email:
        return "off"
    try:
        users_file = PATHS.secrets / "users.yaml"
        return "on" if _users.has_role(email, "inbox", users_file=users_file) else "off"
    except Exception:  # an unreadable users.yaml records nothing
        return "off"


def saved_value(email: str | None) -> str | None:
    v = user_settings.get(PATHS.root, email).get(SETTING_ID)
    return v if v in ("on", "off") else None


def recording_on(email: str | None) -> bool:
    return (saved_value(email) or default_for(email)) == "on"


def _safe_name(raw: str, fallback: str) -> str:
    out = _SAFE.sub("-", (raw or "").strip())[:80].strip(".-")
    return out or fallback


def store_turn(body: bytes, *, user: str, conversation_id: str, turn_at: str,
               session_id: str, text: str, content_type: str,
               root: Path | None = None) -> dict:
    """Write the WAV, its sidecar and an index line. Returns the record."""
    conv = _safe_name(conversation_id, "unknown")
    stem = _safe_name(turn_at, time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime()))
    base = audio_dir(root)
    folder = base / conv
    with _lock:
        folder.mkdir(parents=True, exist_ok=True)
        name, n = stem, 1
        while (folder / f"{name}.wav").exists():
            n += 1
            name = f"{stem}-{n}"
        wav = folder / f"{name}.wav"
        wav.write_bytes(body)
        rec = {
            "file": f"{conv}/{name}.wav",
            "conversation_id": conversation_id,
            "session_id": session_id,
            "turn_at": turn_at,
            "user": user,
            "text": text,
            "bytes": len(body),
            "content_type": content_type,
            "received_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        (folder / f"{name}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1),
                                             encoding="utf-8")
        with (base / "index.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def register_routes(app, authed_fn, denied_fn, user_fn) -> None:
    @app.post("/voice/audio")
    async def voice_audio_upload(request: Request):
        """One recorded user turn: raw audio/wav body, metadata in headers."""
        if not authed_fn(request):
            return denied_fn(request)
        user = user_fn(request) or ""
        if not recording_on(user):
            return JSONResponse({"error": "recording_off"}, status_code=403)
        ctype = (request.headers.get("content-type") or "").split(";")[0].strip()
        if ctype != "audio/wav":
            return JSONResponse({"error": "audio/wav body required"}, status_code=415)
        body = await request.body()
        if not body:
            return JSONResponse({"error": "empty body"}, status_code=400)
        if len(body) > MAX_BYTES:
            return JSONResponse({"error": "too large"}, status_code=413)
        if body[:4] != b"RIFF" or body[8:12] != b"WAVE":
            return JSONResponse({"error": "not a WAV file"}, status_code=400)
        h = request.headers
        text = unquote(h.get("x-voice-text", ""))[:MAX_TEXT]
        try:
            rec = store_turn(body, user=user,
                             conversation_id=h.get("x-voice-conversation", ""),
                             turn_at=h.get("x-voice-turn-at", ""),
                             session_id=h.get("x-voice-session", ""),
                             text=text, content_type=ctype)
        except OSError as exc:
            _log.warning("voice_audio: write failed: %s", exc)
            return JSONResponse({"error": "write failed"}, status_code=500)
        return JSONResponse({"ok": True, "file": rec["file"], "bytes": rec["bytes"]})

    @app.get("/voice/audio/{conversation_id}/{filename}")
    async def voice_audio_file(request: Request, conversation_id: str, filename: str):
        """A stored turn file (WAV or its sidecar), for a signed-in user only."""
        if not authed_fn(request):
            return denied_fn(request)
        if _SAFE.search(conversation_id) or not _FILE_RE.match(filename):
            return JSONResponse({"error": "not found"}, status_code=404)
        path = audio_dir() / conversation_id / filename
        if not path.is_file():
            return JSONResponse({"error": "not found"}, status_code=404)
        media = "audio/wav" if filename.endswith(".wav") else "application/json"
        return FileResponse(path, media_type=media,
                            headers={"Cache-Control": "private, no-store"})
