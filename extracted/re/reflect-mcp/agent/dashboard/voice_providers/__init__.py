# @scry.entry
# id: code.voice-provider-registry~e9b89000
# kind: code
# status: active
# weight: 0.75
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:voice-provider"
#   - "voice-provider"
#   - "scope:dashboard"
#   - "dashboard"
#   - "gemini-live"
#   - "elevenlabs"
# summary: >
#   The server-side voice provider interface of /voice: the
#   VoiceProvider shape every provider module has (prepare,
#   connect_info, is_live, end_reason, live_conversations, end,
#   server_tools, NAME, CAPABILITIES), the registry of provider modules
#   (elevenlabs, gemini_live) with the label Settings shows, and the
#   per-user choice, the setting voice.provider in the per-user store.
#   ElevenLabs is the default. Also: provider registry, provider
#   interface server half, voice.provider setting, chosen_name, get
#   provider by name, Gemini Live, provider seam, REQUIRED names.
# rationale: >
#   The originator's build directive ffa47a6e (2026-12-18): the provider
#   interface, server half, before the Gemini adapter and the Provider
#   dropdown. The routes call providers only through these names, so a
#   user's call runs on the provider they picked and every other user
#   stays on ElevenLabs unchanged.
# applies: >
#   adding a voice provider, choosing a user's voice provider, changing
#   the voice.provider setting, writing a route that calls a provider
# seeded_questions:
#   - "Where is the voice provider interface on the server?"
#   - "How does /voice pick ElevenLabs or Gemini Live for a user?"
#   - "voice.provider setting per user"
#   - "voice provider registry names options label"
# implements: ["design.voice-provider-adapter-layer~0d5ac8c5#2"]
# @scry.entry.end
"""Server-side voice providers for /voice, one module per provider.

See ``elevenlabs.py`` (code.voice-provider-elevenlabs~5e00fad5),
``gemini_live.py`` (code.voice-provider-gemini-live~85992a21) and
design.voice-provider-adapter-layer~0d5ac8c5 section 2.

A provider is a module with the names of ``VoiceProvider`` below. The
/voice routes look a user's provider up with ``chosen_name(email)`` and
``get(name)`` and call only these names, so a provider is added by
adding a module and a row to ``_MODULES``.

The per-user choice is the setting ``voice.provider`` in the per-user
store (user_settings.py). ElevenLabs is the default: a user who never
picks another provider gets the ElevenLabs path with nothing changed.
"""
from __future__ import annotations

import importlib
from types import ModuleType
from typing import Optional, Protocol

SETTING_ID = "voice.provider"
DEFAULT = "elevenlabs"

# name -> (module, label shown in Settings).
_MODULES = {
    "elevenlabs": ("agent.dashboard.voice_providers.elevenlabs", "ElevenLabs"),
    "gemini_live": ("agent.dashboard.voice_providers.gemini_live",
                    "Gemini Live"),
}


class VoiceProvider(Protocol):
    """What every provider module has (design section 2, as built).

    ``prepare`` gets the provider ready for one call and returns a
    handle: ElevenLabs returns its stored agent's id; Gemini Live
    creates the call's interaction and returns its id. ``connect_info``
    turns the handle into what the page connects with; its ``kind``
    names the way (``el_conversation_token``,
    ``gemini_interaction_token``).

    ``is_live``, ``end_reason`` and ``live_conversations`` answer None
    when the provider cannot say; the session registry then keeps what
    it believed. ``end`` says what the server can do to end a call; on
    both providers today the page that holds the call ends it.
    ``server_tools`` returns the route a provider calls tools on, or
    None when every tool runs in the page.
    """

    NAME: str
    CAPABILITIES: dict

    def prepare(self, spec, store, route: Optional[dict] = None,
                force: bool = False, report: Optional[dict] = None) -> str: ...

    def connect_info(self, handle: str) -> dict: ...

    def is_live(self, provider_session_id: str) -> Optional[bool]: ...

    def end_reason(self, provider_session_id: str) -> Optional[dict]: ...

    def live_conversations(self, handle: str) -> Optional[list[dict]]: ...

    def end(self, provider_session_id: str) -> dict: ...

    def server_tools(self, base_url: str = "", secret: str = "",
                     header: str = "", state_file=None) -> Optional[dict]: ...


# The names a module must define to be a provider; a test checks every
# module of _MODULES against it.
REQUIRED = ("NAME", "CAPABILITIES", "prepare", "connect_info", "is_live",
            "end_reason", "live_conversations", "end", "server_tools")


def names() -> list[str]:
    return list(_MODULES)


def options() -> list[tuple[str, str]]:
    """(name, label) of every provider, the default first."""
    return [(n, lbl) for n, (_mod, lbl) in _MODULES.items()]


def label(name: str) -> str:
    return _MODULES.get(name, ("", name))[1]


def get(name: Optional[str]) -> ModuleType:
    """The provider module called ``name``; the default's for an
    unknown or empty name."""
    path = _MODULES.get(name or "", _MODULES[DEFAULT])[0]
    return importlib.import_module(path)


def saved_value(email: Optional[str]) -> Optional[str]:
    """The user's saved choice, or None when they saved none (or a
    name this build does not have)."""
    if not email:
        return None
    from agent.dashboard import user_settings  # noqa: PLC0415
    from agent.dashboard.core.paths import PATHS  # noqa: PLC0415
    try:
        value = user_settings.get(PATHS.root, email).get(SETTING_ID)
    except Exception:  # noqa: BLE001 — an unreadable store means the default
        return None
    return value if value in _MODULES else None


def chosen_name(email: Optional[str]) -> str:
    """The provider this user's next call runs on."""
    return saved_value(email) or DEFAULT
