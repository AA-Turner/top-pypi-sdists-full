# @scry.entry
# id: code.voice-reply-display~1ecbe36d
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:settings", "settings",
#        "topic:overseer-reply", "overseer-reply", "scope:dashboard", "dashboard"]
# summary: >
#   The per-user setting voice.reply_display: how the Overseer's reply text
#   shows in the Overseer chat. "streaming" (the default) grows the row as
#   the Overseer speaks; "full" grows it the same way, then puts the whole
#   reply in that same row as soon as the page has its whole text
#   (ElevenLabs sends it near the start of speech; Gemini Live sends parts
#   only, so its whole text comes when the line ends). It is a Settings
#   entry, not a weblab. Saved in the per-user
#   store; saving "streaming" clears the entry. mode(email) reads it and
#   field(email) is the {"reply_display": ...} the /voice/session answers
#   carry, so every pane (the call's, a following one, desktop and phone)
#   draws by the same choice. Audio is not touched.
#   Also: reply_display, voice.reply_display, show reply in full, reply
#   streaming, Overseer text grows, stream then swap, streamed text
#   replaced by full text, streaming setting.
# rationale: >
#   Originator request 8c8de293 (2026-12-24): some users want the whole
#   reply on screen as soon as it exists instead of word by word, and it
#   is a personal choice that must be the same on every device. Full
#   streams until then (originator, voice call 2026-12-30, ask eb747468),
#   so the chat is never empty while the Overseer speaks.
# applies: >
#   changing how the Overseer's reply is drawn, adding to the voice session
#   answer, reading the saved reply display choice
# seeded_questions:
#   - "How do I show the Overseer's whole reply at once?"
#   - "Does Full reply text stream first?"
#   - "voice.reply_display streaming full setting"
#   - "Is the reply display a weblab?"
# @scry.entry.end
"""The reply display setting of the Overseer chat: streaming or full."""
from __future__ import annotations

SETTING_ID = "voice.reply_display"
DEFAULT = "streaming"
OPTIONS = (
    ("streaming", "Streaming: text grows as the Overseer speaks"),
    ("full", "Full: grows as the Overseer speaks, then the whole reply as soon as it arrives"),
)
VALUES = tuple(v for v, _ in OPTIONS)


def saved_value(email: str | None) -> str | None:
    """The user's saved choice, or None when they saved none."""
    if not email:
        return None
    from agent.dashboard import user_settings  # noqa: PLC0415
    from agent.dashboard.core.paths import PATHS  # noqa: PLC0415
    try:
        value = user_settings.get(PATHS.root, email).get(SETTING_ID)
    except Exception:  # noqa: BLE001 — an unreadable store means the default
        return None
    return value if value in VALUES and value != DEFAULT else None


def mode(email: str | None) -> str:
    """'streaming' or 'full'."""
    return saved_value(email) or DEFAULT


def field(email: str | None) -> dict:
    """What the /voice/session answers carry for the page."""
    return {"reply_display": mode(email)}
