# @scry.entry
# id: code.dashboard-api-voice-to~c1427822
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:dashboard", "dashboard", "topic:api", "api", "topic:voice", "voice",
#        "topic:to-chip", "to-chip", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET and PUT /api/v1/voice/to: the Overseer chat's To chip choice
#   ("overseer" or "reflect"), kept per user on the server so it is the
#   same after a reload, in another tab and on another device. Stored under
#   the key voice.to in the per-user settings store (user_settings.py,
#   dashboard-settings.json); with nothing stored the answer is "reflect".
#   PUT takes {"to": "overseer" | "reflect"}; any other value is 422. The
#   one-shot "@reflect" prefix never calls this. Also: to chip server
#   setting, voice.to, Overseer To default reflect, chip choice saved per
#   user, voice recipient preference.
# rationale: >
#   The To chip started on Overseer on every page load, tab and device
#   because it lived only in the page's memory. The originator asked on
#   2026-12-24 for the choice to be stored on the server, defaulting to
#   Reflect.
# applies: >
#   changing where the To chip's value is kept, adding a per-user voice
#   preference, debugging a chip that resets on reload
# seeded_questions:
#   - "Where is the Overseer To chip choice stored?"
#   - "What is the default To chip value?"
#   - "voice.to per-user setting"
# @scry.entry.end
"""/api/v1/voice/to: the Overseer chat's To chip choice, per user."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from agent.dashboard import user_settings
from agent.dashboard.core.paths import PATHS

KEY = "voice.to"
DEFAULT = "reflect"
To = Literal["overseer", "reflect"]


class VoiceTo(BaseModel):
    to: To


def current(email: str | None) -> str:
    """This user's saved recipient; "reflect" when none is saved."""
    saved = user_settings.get(PATHS.root, email).get(KEY)
    return saved if saved in ("overseer", "reflect") else DEFAULT


def build_router(require_user) -> APIRouter:
    r = APIRouter()

    @r.get("/voice/to", response_model=VoiceTo, operation_id="get_voice_to")
    def get_voice_to(email: str = Depends(require_user)):
        return VoiceTo(to=current(email))

    @r.put("/voice/to", response_model=VoiceTo, operation_id="set_voice_to")
    def set_voice_to(body: VoiceTo, email: str = Depends(require_user)):
        user_settings.put(PATHS.root, email, {KEY: body.to})
        return VoiceTo(to=current(email))

    return r
