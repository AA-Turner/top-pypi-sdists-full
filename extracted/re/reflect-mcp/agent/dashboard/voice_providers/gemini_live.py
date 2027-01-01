# @scry.entry
# id: code.voice-provider-gemini-live~85992a21
# kind: code
# status: active
# weight: 0.75
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:voice-provider"
#   - "voice-provider"
#   - "gemini-live"
#   - "topic:webrtc"
#   - "webrtc"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The Gemini Live side of /voice on the server, on Google's Live
#   Interactions API (Gemini Developer API, v1beta, model gemini-live-1)
#   over WebRTC. prepare(spec) creates one interaction per call with
#   POST /interactions (store false, the Overseer's prompt plus an
#   opening-line rule, every registry tool and skip_turn as function
#   tools) and returns its id; connect_info(id) mints the call's token
#   with POST /interactions/{id}/auth_tokens and returns {kind:
#   gemini_interaction_token, interaction_id, token, model, api_version,
#   opening}. The API key stays on the server; the page connects with
#   the token only, and the token cannot change the prompt or tools
#   (V1). The server cannot end, list or check a connected call (V2):
#   is_live, end_reason and live_conversations answer None, end says
#   the page ends it with cancel(). Also: Gemini adapter server half,
#   Live Interactions REST, auth_tokens, x-goog-api-key,
#   gemini_interaction_token, function tools, free tier key,
#   gemini-api-key.overseer-measurement, GeminiError.
# rationale: >
#   Build directive ffa47a6e (2026-12-18), after the originator chose
#   WebRTC for Gemini (question 4, k) and V1 to V3 ran. A test provider
#   the originator picks per user, to run V4 on a locked iPhone.
# applies: >
#   changing how a Gemini Live call is created, minting a Live
#   Interactions token, changing the Gemini model or the API key file,
#   debugging a /voice call on Gemini Live that does not connect
# seeded_questions:
#   - "Where does /voice create the Gemini Live interaction?"
#   - "Which API key does the Gemini voice provider use?"
#   - "Can the server end a Gemini Live call?"
#   - "gemini live interactions auth_tokens connect_info"
# implements: ["design.voice-provider-adapter-layer~0d5ac8c5#2"]
# depends_on: ["report.gemini-live-interactions-v1-v3~19108ac6"]
# @scry.entry.end
"""Gemini Live provider for /voice (server side), Live Interactions API.

Every call gets its own interaction: ``prepare`` creates it with the
session's prompt and tools, ``connect_info`` mints the token the page
connects with. Nothing is stored at Google (``store: false``).

V2 (report.gemini-live-interactions-v1-v3~19108ac6) found no way for
the server to end, read or list a connected call, so those calls answer
"cannot say" and the page that holds the call ends it.
"""
from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.request
from typing import Optional

from agent.dashboard import voice_vocabulary
from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

NAME = "gemini_live"
BASE = "https://generativelanguage.googleapis.com/v1beta"
MODEL = "gemini-live-1"
API_VERSION = "v1beta"

# The key files, first found wins. The second is the free-tier key V1
# to V3 ran on (2026-12-18); the build directive allows the free tier
# only.
KEY_FILES = ("gemini.api_key", "gemini-api-key.overseer-measurement")

# design.voice-provider-adapter-layer section 1, "Capabilities", for
# Live Interactions over WebRTC as measured in V1 to V3.
CAPABILITIES = {
    "transport": "webrtc",
    "reach": "direct_token",
    "provider_vad": False,     # the page computes user_vad from the mic
    "owns_playback": False,    # the WebRTC audio element plays it
    "hold_mode": "skip_turn_tool",
    "silent_context": True,    # input with mode "silent" (V1)
    "server_end": False,       # V2: revoke, expiry, cancel, delete fail
    # The page reconnects to the same interaction when Google drains a
    # connection (interaction.requires_reconnection), with a fresh token
    # from POST /voice/session/token once the first one is old.
    "resumable": True,
}

# The text the page sends as the first input once connected; the
# prompt tells the model to answer it with the opening line.
OPENING_CUE = "[CALL STARTED]"

SKIP_TURN_TOOL = {
    "type": "function",
    "name": "skip_turn",
    "description": (
        "Stay silent for this turn. Use it when the speech was not meant "
        "for you (the originator is talking to someone else, a pet or "
        "another device), when the originator asked you to wait, or when "
        "nothing needs saying. Say nothing after calling it."),
    "parameters": {"type": "object", "properties": {}},
}


class GeminiError(Exception):
    """Google refused a request; the message says which and why."""


def key() -> str:
    """The Gemini API key, or "" when no key file is present."""
    secrets = resolve_project_root() / "agent" / "secrets"
    for name in KEY_FILES:
        try:
            value = (secrets / name).read_text().strip()
        except OSError:
            continue
        if value:
            return value
    return ""


def _request(method: str, path: str, body: Optional[dict] = None) -> dict:
    k = key()
    if not k:
        raise GeminiError("No Gemini API key")
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"x-goog-api-key": k, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode()
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = json.loads(exc.read().decode()).get("error", {}).get("message", "")
        except Exception:  # noqa: BLE001
            pass
        raise GeminiError(f"Gemini {method} {path.split('/')[1]}: HTTP {exc.code}"
                          + (f", {detail}" if detail else "")) from exc
    return json.loads(raw) if raw else {}


def function_tools(tools) -> list[dict]:
    """The registry's tools (voice_tools.TOOLS) as Live Interactions
    function tools, then skip_turn. Every tool runs in the page: the
    model's function_call arrives there over the data channel."""
    out = [{"type": "function", "name": t["name"],
            "description": t["description"], "parameters": t["parameters"]}
           for t in tools]
    out.append(SKIP_TURN_TOOL)
    return out


# Gemini Live only: five rules that stop the Overseer inventing limits
# and claiming actions it did not take (originator, 2026-12-21: "we may
# need prompt hardening for gemini live ONLY"). The ElevenLabs prompt
# does not get them.
HARDENING_RULES = (
    "Full text rule: when the originator asks to see or hear something "
    "in full (a draft, a directive, a file, a report) and its full text "
    "is not already in this conversation, call ask_reflect with that "
    "request; reflect puts the text on screen. Never refuse it. Example: "
    '"show me the full draft" is ask_reflect("Show the originator the '
    'full text of the draft"), not "I can only give summaries".'
    "\n\n"
    "No invented limits rule: never claim a design limit, policy or "
    "inability you do not have. If you lack a tool for something, say "
    "which tool is missing in one sentence and hand the request to "
    "reflect with ask_reflect."
    "\n\n"
    "No claim without a tool call rule: never say you sent, saved, "
    "added, logged or instructed anything unless a tool call in this "
    "same turn did it. When the originator says \"you didn't\" or "
    "\"it doesn't have it\", say exactly what you did send, quoting the "
    "ask text, and do not repeat the claim."
    "\n\n"
    "The ask carries the discussion rule: when the originator refers to "
    "what the two of you discussed (\"send it our context\", \"jot that "
    "down\", \"it doesn't know what we're talking about\"), the "
    "ask_reflect or add_to_reflect_ask text must contain what was said: "
    "the originator's words verbatim where they matter, and the points "
    "made on each topic. A pointer (\"the conversation we just had\") or "
    "a list of topic names is not enough."
    "\n\n"
    "Speak before slow tools rule: before ask_reflect, "
    "add_to_reflect_ask or web_search, say one short acknowledgment "
    "aloud (\"Got it, one moment.\") in the same turn, then make the "
    "call. Do not call these tools silently. The acknowledgment never "
    "says the handoff or search is done."
)


def system_instruction(spec) -> str:
    """The spec's prompt, the Gemini-only hardening rules and the
    opening-line rule. Live Interactions has no first message, so the
    page sends OPENING_CUE and the model answers it with the spec's
    first message."""
    return (spec.system_prompt.rstrip()
            + "\n\n" + HARDENING_RULES
            + "\n\nOpening line: when you receive " + OPENING_CUE
            + ", say this, word for word, and nothing else: "
            + spec.first_message)


def interaction_body(spec) -> dict:
    """The POST /interactions body. Live Interactions takes only model,
    store, system_instruction, tools and generation_config here: it has
    no context window compression setting (Google compacts the context
    on the server) and no session resumption setting or handle (the
    interaction id is what a reconnect resumes; the page reconnects with
    it). Google's Live Interactions guide, read 2026-12-18; the
    originator asked for both on 2026-12-18 (directive 9ce73de0).

    With ``spec.provider_voice`` set (the voice chosen in Settings,
    originator Q246) it adds generation_config.speech_config, a list of
    one speaker; see speech_config()."""
    body = {
        "model": MODEL,
        "store": False,
        "system_instruction": system_instruction(spec),
        "tools": function_tools(spec.tools),
    }
    generation: dict = {}
    voice = getattr(spec, "provider_voice", "")
    if voice:
        generation["speech_config"] = speech_config(voice)
    # The shared vocabulary biases Gemini's transcript of the user.
    # Checked 2026-12-26: POST /interactions echoes this field back and
    # refuses one it does not know ("Unknown parameter").
    terms = voice_vocabulary.keyterms()
    if terms:
        generation["transcription_config"] = {"custom_vocabulary": terms}
    if generation:
        body["generation_config"] = generation
    return body


def speech_config(voice: str) -> list[dict]:
    """The speech_config of one call: a list with one speaker. A Voice
    Library id names its language (en-gb-tutor-1: en-GB); a prebuilt
    voice (sulafat, charon) is sent without one. Checked 2026-12-19:
    POST /interactions with [{"voice": "en-gb-tutor-1", "language":
    "en-GB"}] answered 200 and echoed it back as speech_config.speakers."""
    entry = {"voice": voice}
    m = re.match(r"^([a-z]{2})-([a-z]{2})-", voice)
    if m:
        entry["language"] = f"{m.group(1)}-{m.group(2).upper()}"
    return [entry]


def prepare(spec, store=None, route: Optional[dict] = None,
            force: bool = False, report: Optional[dict] = None) -> str:
    """Create this call's interaction and return its id. ``store``,
    ``route`` and ``force`` are ElevenLabs' and are not used: there is
    no stored agent, and every tool runs in the page."""
    import time  # noqa: PLC0415
    t0 = time.monotonic()
    made = _request("POST", "/interactions", interaction_body(spec))
    iid = str(made.get("id") or "")
    if not iid:
        raise GeminiError("Gemini did not return an interaction id")
    if report is not None:
        report.update(call="create", ok=True,
                      ms=int((time.monotonic() - t0) * 1000))
    return iid


# A token's lifetime. Google's default is 30 minutes. Two long calls
# minted with the default ended 1,022 s after they connected; V3, which
# held a call 1,200 s, minted with an hour (directive 9ce73de0). The
# token gates connects and reconnects only (V2: a call outlives it).
TOKEN_TTL_S = 2 * 3600


def token_body(now: Optional[float] = None) -> dict:
    """The auth_tokens request body: an explicit expire_time."""
    import time  # noqa: PLC0415
    t = time.time() if now is None else now
    return {"expire_time": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                         time.gmtime(t + TOKEN_TTL_S))}


def connect_info(interaction_id: str) -> dict:
    """Mint the token for the interaction and say how to connect."""
    minted = _request("POST", f"/interactions/{interaction_id}/auth_tokens",
                      token_body())
    token = str(minted.get("auth_token") or "")
    if not token:
        raise GeminiError("Gemini did not return a token")
    return {
        "kind": "gemini_interaction_token",
        "interaction_id": interaction_id,
        "token": token,
        "model": MODEL,
        "api_version": API_VERSION,
        "opening": OPENING_CUE,
    }


def is_live(provider_session_id: str) -> Optional[bool]:
    """Cannot say: GET /interactions/{id} answers 500 for a call made
    with store false (V1)."""
    return None


def end_reason(provider_session_id: str) -> Optional[dict]:
    return None


def live_conversations(handle: str) -> Optional[list[dict]]:
    return None


def end(provider_session_id: str) -> dict:
    return {
        "ended": False,
        "how": "browser",
        "detail": ("Gemini Live lets only the page that holds a call end "
                   "it. The page ends it at its next heartbeat."),
    }


def server_tools(base_url: str = "", secret: str = "", header: str = "",
                 state_file=None) -> Optional[dict]:
    """None: Gemini cannot call our server; every tool runs in the page."""
    return None
