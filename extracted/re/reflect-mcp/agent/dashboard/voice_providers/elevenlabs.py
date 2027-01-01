# @scry.entry
# id: code.voice-provider-elevenlabs~5e00fad5
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:voice-provider"
#   - "voice-provider"
#   - "elevenlabs"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The ElevenLabs side of /voice on the server: every HTTP call the
#   dashboard makes to ElevenLabs for a voice session goes through this
#   module. prepare(spec, store, route) creates the stored agent from a
#   SessionSpec (name, prompt, first message, voice, tools, max_tokens,
#   side-talk filter, call cap) or brings it to match with one PATCH
#   (push_config sends config_patch) only when config_hash differs from
#   the hash saved at the last push, or when force is set (the dashboard
#   forces one push when it starts); no call when nothing changed. It
#   returns the agent id; AgentStore names the id file and the hash
#   file. connect_info(agent_id) mints the one-use conversation token
#   and returns {kind: "el_conversation_token", token, agent_id}.
#   is_live(conversation_id) asks ElevenLabs for the conversation's
#   status (initiated and in-progress are live; processing, done, failed
#   and a 404 are not; any other error is unknown). live_conversations
#   lists the agent's conversations ElevenLabs still counts as live.
#   end() says what the server can do to end a call: on the Pro plan
#   nothing, so the browser that holds the call must end it.
#   server_tools(base_url, secret, header, state_file) stores the
#   webhook secret with ElevenLabs as a workspace secret and returns the
#   route {base_url, header, secret_id}; tools_payload(tools, route)
#   turns the tool registry (voice_tools.TOOLS) into the agent's tools
#   list: page tools as client tools, server tools as webhook tools when
#   a route is given. CAPABILITIES is the capability object of
#   design.voice-provider-adapter-layer section 1. Also: voice provider
#   module, provider seam, conversation token, xi-api-key, convai
#   conversations status, end_call enterprise only, VoiceBusyError 429,
#   exclude_statuses repeated parameter, webhook tool, secret_id header,
#   system__conversation_id, convai secrets, SessionSpec, AgentStore,
#   agent_payload, agent_tools, config_patch, config_hash, push_config,
#   no PATCH on connect, QUIET_WAIT_TURN_CONFIG,
#   CLIENT_EVENTS, SKIP_TURN_TOOL, skip_turn system tool, turn_timeout,
#   background_voice_detection, max_duration_seconds.
# rationale: >
#   Phase P0 of design.voice-provider-adapter-layer~0d5ac8c5: the
#   provider-specific server calls sit behind four names so a second
#   provider (Gemini Live on Vertex) can be added without touching the
#   session registry or the routes.
# applies: >
#   changing how /voice gets its ElevenLabs token, checking whether an
#   ElevenLabs conversation is still live, ending a voice session from
#   the server, adding a second voice provider, moving the Overseer's
#   tools to webhook tools, changing the agent's turn settings or the
#   skip_turn tool, changing what a /voice connect sends to ElevenLabs
# seeded_questions:
#   - "Where does the dashboard call ElevenLabs for /voice?"
#   - "Can the server end a live ElevenLabs conversation?"
#   - "How does the server know an ElevenLabs conversation is still live?"
#   - "voice provider elevenlabs connect_info"
#   - "exclude_statuses 422 literal_error"
#   - "Where is the ElevenLabs agent created or patched for /voice?"
#   - "prepare SessionSpec stored agent config hash"
#   - "Why does a /voice connect make no PATCH to ElevenLabs?"
# implements: ["design.voice-provider-adapter-layer~0d5ac8c5#2"]
# @scry.entry.end
"""ElevenLabs provider for /voice (server side).

The four calls of design.voice-provider-adapter-layer section 2 are
``prepare``, ``connect_info``, ``end`` and ``server_tools``. voice_page
says what the agent is (a ``SessionSpec``: prompt, first message,
voice, tools, reply cap, side-talk filter, call cap); this module turns
that into ElevenLabs' settings and makes every request.
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from agent.dashboard import voice_vocabulary
from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

NAME = "elevenlabs"
BASE = "https://api.elevenlabs.io"

# design.voice-provider-adapter-layer section 1, "Capabilities".
# server_end is False on the Pro plan: the only server-side end is the
# monitoring WebSocket's end_call command, which ElevenLabs documents as
# "an enterprise-only feature" (docs fetched 2026-12-16).
CAPABILITIES = {
    "transport": "webrtc",
    "reach": "direct_token",
    "provider_vad": True,
    "owns_playback": False,
    "hold_mode": "skip_turn_tool",
    "silent_context": True,
    "server_end": False,
    "resumable": False,
}

# Conversation statuses ElevenLabs returns (checked against the API on
# 2026-12-17): initiated, in-progress, processing, done, failed.
_LIVE_STATUSES = ("initiated", "in-progress")
_OVER_STATUSES = ("processing", "done", "failed")


class VoiceBusyError(Exception):
    """ElevenLabs answered 429 (the workspace concurrency limit)."""


def key() -> str:
    """The ElevenLabs API key, or "" when the secret file is absent."""
    try:
        return (resolve_project_root() / "agent" / "secrets"
                / "elevenlabs.api_key").read_text().strip()
    except OSError:
        return ""


def _request(path: str, payload: Optional[dict], method: Optional[str]) -> dict:
    k = key()
    if not k:
        raise ValueError("No ElevenLabs API key")
    headers = {"xi-api-key": k}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.load(resp)


def post(path: str, payload: dict) -> dict:
    return _request(path, payload, None)


def patch(path: str, payload: dict) -> dict:
    return _request(path, payload, "PATCH")


def get(path: str) -> dict:
    return _request(path, None, None)


def conversation_token(agent_id: str) -> str:
    """A fresh one-use token for one WebRTC conversation with agent_id.

    Raises VoiceBusyError when ElevenLabs answers 429.
    """
    k = key()
    if not k:
        raise ValueError("No ElevenLabs API key")
    url = (f"{BASE}/v1/convai/conversation/token?agent_id="
           + urllib.parse.quote(agent_id))
    req = urllib.request.Request(url, headers={"xi-api-key": k})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.load(resp)
        return data["token"]
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise VoiceBusyError(
                "Voice is busy — another session may be active. "
                "Try again in a few minutes."
            ) from exc
        raise


def connect_info(agent_id: str) -> dict:
    """What the browser needs to open the call. ``kind`` tells the page
    which way to connect."""
    return {
        "kind": "el_conversation_token",
        "token": conversation_token(agent_id),
        "agent_id": agent_id,
    }


def is_live(conversation_id: str) -> Optional[bool]:
    """Does ElevenLabs still count this conversation as live?

    True for initiated and in-progress. False for processing, done and
    failed, and when ElevenLabs does not know the id. None when the
    answer could not be had (no key, network error, an unknown status),
    so the caller keeps what it believed.
    """
    if not conversation_id:
        return None
    try:
        data = get("/v1/convai/conversations/"
                   + urllib.parse.quote(conversation_id))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return False
        _log.debug("elevenlabs: status of %s: HTTP %s", conversation_id, exc.code)
        return None
    except Exception as exc:  # noqa: BLE001
        _log.debug("elevenlabs: status of %s: %s", conversation_id, exc)
        return None
    status = data.get("status") if isinstance(data, dict) else None
    if status in _LIVE_STATUSES:
        return True
    if status in _OVER_STATUSES:
        return False
    return None


def end_reason(conversation_id: str) -> Optional[dict]:
    """Why ElevenLabs ended a call: {status, reason, code}.

    reason is ElevenLabs' own words for an error that ended the call
    (metadata.error.reason, e.g. "The AI agent you are trying to reach
    is not available." with code 3000), or else its termination reason
    ("Client disconnected: 1000"). It is "" when the record names
    neither. None when the record could not be had (no key, network
    error, unknown id). Reading a conversation costs no credits.
    """
    if not conversation_id:
        return None
    try:
        data = get("/v1/convai/conversations/"
                   + urllib.parse.quote(conversation_id))
    except Exception as exc:  # noqa: BLE001
        _log.debug("elevenlabs: end reason of %s: %s", conversation_id, exc)
        return None
    if not isinstance(data, dict):
        return None
    meta = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
    err = meta.get("error") if isinstance(meta.get("error"), dict) else {}
    reason = str(err.get("reason") or err.get("message") or "").strip()
    code = err.get("code")
    if not reason:
        reason = str(meta.get("termination_reason") or "").strip()
    return {
        "status": str(data.get("status") or ""),
        "reason": reason,
        "code": code if isinstance(code, int) else None,
    }


def live_conversations(agent_id: str) -> Optional[list[dict]]:
    """The agent's conversations ElevenLabs counts as live, newest first:
    [{conversation_id, status, started_unix}]. None when the list could
    not be had.

    exclude_statuses is sent once per value. One comma-separated value is
    refused with HTTP 422.
    """
    if not agent_id:
        return None
    query = urllib.parse.urlencode(
        [("agent_id", agent_id), ("page_size", "20")]
        + [("exclude_statuses", s) for s in _OVER_STATUSES])
    try:
        data = get("/v1/convai/conversations?" + query)
    except Exception as exc:  # noqa: BLE001
        _log.debug("elevenlabs: could not list live conversations: %s", exc)
        return None
    rows = data.get("conversations") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return None
    out = []
    for row in rows:
        if not isinstance(row, dict) or row.get("status") not in _LIVE_STATUSES:
            continue
        out.append({
            "conversation_id": row.get("conversation_id") or "",
            "status": row.get("status"),
            "started_unix": row.get("start_time_unix_secs"),
        })
    return out


def end(conversation_id: str) -> dict:
    """End a live conversation from the server, as far as the plan allows.

    On Pro it does not: {"ended": False, "how": "browser"}. The registry
    marks the session as ending, hands out no new token for that user,
    and the page that holds the call ends it at its next heartbeat.
    POST /v1/convai/conversations/{id}/stop stops one turn, not the call.
    """
    return {
        "ended": False,
        "how": "browser",
        "detail": ("ElevenLabs ends a live call from the server only on "
                   "its Enterprise plan. The page that holds the call "
                   "ends it."),
    }


# The dynamic variable ElevenLabs fills in with the conversation's id.
# A webhook tool sends it in the request body, so the server can tell
# which voice session a call belongs to.
CONVERSATION_ID_VARIABLE = "system__conversation_id"
# How long ElevenLabs waits for a webhook tool's answer.
WEBHOOK_TIMEOUT_S = 20


def server_tools(base_url: str = "", secret: str = "", header: str = "",
                 state_file: Optional[Path] = None) -> Optional[dict]:
    """The route ElevenLabs uses to call tools on our server, or None.

    Returns {"base_url", "header", "secret_id"} when ElevenLabs can call
    ``base_url`` and holds ``secret`` as a workspace secret (so the
    value is sent in ``header`` and never stored in the agent's
    config). None when there is no public address, no secret, or the
    secret could not be stored with ElevenLabs; the tools then run in
    the page as client tools.

    The workspace secret's id is kept in ``state_file`` next to a hash
    of the value, so the secret is stored once and stored again only
    when its value changes.
    """
    if not (base_url and secret and header and state_file):
        return None
    digest = hashlib.sha256(secret.encode()).hexdigest()
    try:
        saved = json.loads(state_file.read_text())
    except (OSError, ValueError):
        saved = {}
    secret_id = ""
    if isinstance(saved, dict) and saved.get("value_sha256") == digest:
        secret_id = str(saved.get("secret_id") or "")
    if not secret_id:
        try:
            made = post("/v1/convai/secrets", {
                "type": "new",
                "name": "reflect_voice_webhook_" + digest[:8],
                "value": secret,
            })
            secret_id = str(made.get("secret_id") or "")
        except Exception as exc:  # noqa: BLE001
            _log.warning("elevenlabs: could not store the webhook secret: %s",
                         type(exc).__name__)
            return None
        if not secret_id:
            return None
        try:
            state_file.parent.mkdir(parents=True, exist_ok=True)
            state_file.write_text(json.dumps(
                {"secret_id": secret_id, "value_sha256": digest}))
        except OSError as exc:
            _log.warning("elevenlabs: could not save the secret id: %s", exc)
    return {"base_url": base_url.rstrip("/"), "header": header,
            "secret_id": secret_id}


def _client_tool(tool: dict) -> dict:
    return {
        "type": "client",
        "name": tool["name"],
        "description": tool["description"],
        "parameters": tool["parameters"],
        "expects_response": True,
    }


def _webhook_tool(tool: dict, route: dict) -> dict:
    """A registry tool as an ElevenLabs webhook tool: a POST to
    <base_url>/voice/tools/<name> with the tool's arguments and the
    conversation id in the JSON body, and the secret in a header."""
    params = tool.get("parameters") or {}
    props = dict(params.get("properties") or {})
    props["conversation_id"] = {
        "type": "string",
        "dynamic_variable": CONVERSATION_ID_VARIABLE,
    }
    return {
        "type": "webhook",
        "name": tool["name"],
        "description": tool["description"],
        "response_timeout_secs": WEBHOOK_TIMEOUT_S,
        "api_schema": {
            "url": f"{route['base_url']}/voice/tools/{tool['name']}",
            "method": "POST",
            "request_headers": {
                route["header"]: {"secret_id": route["secret_id"]},
            },
            "request_body_schema": {
                "type": "object",
                "properties": props,
                "required": list(params.get("required") or [])
                + ["conversation_id"],
            },
        },
    }


def tools_payload(tools: list[dict], route: Optional[dict] = None,
                  system_tools: tuple = ()) -> list[dict]:
    """The registry's tools in ElevenLabs' format, for the agent config.

    A tool that runs on the page is a client tool. A tool that runs on
    the server is a webhook tool when ``route`` (see server_tools) is
    given, and a client tool otherwise. ``system_tools`` (skip_turn) go
    last: ElevenLabs derives built_in_tools from the system entries of
    this list.
    """
    out = []
    for tool in tools:
        if route and tool.get("runs_on") == "server":
            out.append(_webhook_tool(tool, route))
        else:
            out.append(_client_tool(tool))
    out.extend(system_tools)
    return out


# ---------------------------------------------------------------------------
# The stored agent: prepare()
# ---------------------------------------------------------------------------
#
# ElevenLabs keeps the agent's settings (prompt, first message, voice,
# tools, turn settings) in a stored agent, and a call is opened against
# that agent's id. prepare() creates the stored agent or patches it to
# match a SessionSpec, and returns its id.

@dataclass(frozen=True)
class SessionSpec:
    """What a voice session's agent is, in terms no provider owns
    (design.voice-provider-adapter-layer section 2).

    ``tools`` holds entries of the tool registry (voice_tools.TOOLS).
    ``side_talk_filter`` asks the provider to drop voices other than the
    main speaker's from the transcript.

    The design's list also names quiet wait and transcription. Neither
    is a field here: /voice always runs with both, and this module has
    no checked "off" setting to send for either.

    ``provider_voice`` is this call's voice in a provider's own ids, set
    for a provider whose spec is built per call (Gemini Live: the voice
    chosen in Settings, originator Q246). Empty means the provider's
    default. ElevenLabs does not read it: its stored agent keeps
    ``voice_id``, and a chosen voice goes as the call's override.
    """
    name: str
    system_prompt: str
    first_message: str
    voice_id: str
    tools: tuple = ()
    provider_voice: str = ""
    language: str = "en"
    max_tokens: int = 400
    side_talk_filter: bool = True
    max_call_seconds: int = 7200


@dataclass(frozen=True)
class AgentStore:
    """Where this box keeps the stored agent's id and the hash of the
    config last pushed to it (config_hash)."""
    id_file: Path
    hash_file: Path


# Quiet-wait turn settings: prevent the agent from auto-speaking during
# user silence. ElevenLabs' default turn_timeout is 7 s — after 7 s of
# silence the agent takes a turn, producing "Are you still there?" filler.
# -1.0 disables autonomous turn-taking entirely (ElevenLabs validates:
# turn_timeout must be -1 or in [1, 300] seconds).
# silence_end_call_timeout and soft_timeout_config.timeout_seconds are
# also -1 (already disabled by default; kept explicit so this dict is
# self-documenting and the PATCH call sets them deterministically).
# This does NOT suppress proactive result delivery: sendContextualUpdate and
# sendUserMessage are programmatic injections that bypass turn_timeout.
QUIET_WAIT_TURN_CONFIG = {
    "turn_timeout": -1.0,              # -1 disables autonomous turn-taking
    "silence_end_call_timeout": -1.0,  # never end-call on silence
    "mode": "turn",
    "soft_timeout_config": {
        "timeout_seconds": -1.0,       # disable soft-timeout fillers
    },
}

# Events ElevenLabs sends to the browser. The first six are the agent's
# defaults; vad_score is added so the page receives onVadScore (speech
# probability of the originator's mic). The named-piece music pause and
# the turn-aware report queue both read it (design.voice-named-music
# unit M0, design.voice-turn-queue unit U0). Without it in this list
# onVadScore never fires.
CLIENT_EVENTS = [
    "audio",
    "interruption",
    "agent_response",
    "user_transcript",
    "agent_response_correction",
    "agent_tool_response",
    "vad_score",
    # The reply's text as the LLM writes it, so the transcript row grows
    # while the Overseer speaks instead of waiting for agent_response
    # (originator answer fz on question 244, 2026-12-18).
    "agent_chat_response_part",
]

# The skip_turn system tool: the Overseer's silent action. "After this
# tool is called, the assistant will not speak." Without it the shortest
# reply the LLM can give is "..." or "Still here", which still takes the
# floor (design.voice-overseer-hold unit H1).
#
# It goes in the prompt's "tools" list, not in "built_in_tools". Checked
# against the API 2026-12-15: when a create or PATCH carries "tools",
# ElevenLabs derives built_in_tools from that list's system entries and
# ignores a "built_in_tools" key sent next to it, so skip_turn sent only
# as built_in_tools is dropped. A PATCH without "tools" leaves the list
# as it is. Every payload here that sends "tools" builds it with
# agent_tools(), which ends with this entry.
SKIP_TURN_DESCRIPTION = (
    "Stay silent for this turn. Use it when the speech was not meant for "
    "you (the originator is talking to someone else, a pet or another "
    "device), when the originator asked you to wait, or when nothing "
    "needs saying. Say nothing after calling it."
)
SKIP_TURN_TOOL = {
    "type": "system",
    "name": "skip_turn",
    "description": SKIP_TURN_DESCRIPTION,
    "params": {"system_tool_type": "skip_turn"},
}

_TTS_MODEL = "eleven_flash_v2"
_TTS_STREAMING_LATENCY = 4


def agent_tools(spec: SessionSpec, route: Optional[dict] = None) -> list[dict]:
    """The agent's tools list: the spec's tools (see tools_payload), then
    the skip_turn system tool as the last entry. Every client tool
    carries expects_response=True so ElevenLabs waits for the page's
    return value."""
    return tools_payload(list(spec.tools), route, (SKIP_TURN_TOOL,))


def vad_config(spec: SessionSpec) -> dict:
    """The agent's vad section. background_voice_detection drops voices
    other than the main speaker's from the transcript. The flag is sent
    on every payload, False included, so the next prepare() turns the
    filter off on the stored agent."""
    return {"background_voice_detection": bool(spec.side_talk_filter)}


def conversation_config(spec: SessionSpec) -> dict:
    """The "conversation" block sent on create and in every push, so a
    stored agent never stays on ElevenLabs' defaults (600 s per call,
    no vad_score events)."""
    return {
        "client_events": CLIENT_EVENTS,
        "max_duration_seconds": spec.max_call_seconds,
    }


def asr_config() -> dict:
    """The "asr" block: the shared vocabulary as the recognizer's
    keywords (voice_vocabulary.txt). It goes on create and in every
    push, so a new word reaches the stored agent at the next call."""
    return {"keywords": voice_vocabulary.keyterms()}


def _prompt_block(spec: SessionSpec, route: Optional[dict]) -> dict:
    # The tools go with the prompt in every body, so a prompt refresh
    # can never leave the agent without its tools.
    return {
        "prompt": spec.system_prompt,
        "max_tokens": spec.max_tokens,
        "tools": agent_tools(spec, route),
    }


# The page may replace the first message of one call: a call that
# follows another opens with the "Welcome back" recap
# (design.voice-context-window section 7). Without this an override is
# refused and the call does not connect. The first message stays
# interruptible (disable_first_message_interruptions false above).
# A call speaks in the voice the user chose in Settings (originator Q246,
# decision fd1cd68d): the page sends it as the tts.voice_id override.
# Without the flag ElevenLabs closes the connect with 1008 "Override for
# field 'voice_id' is not allowed by config" (probed 2026-12-19, 0
# credits). The flag alone is enough: tts.supported_voices is not needed
# for an override (probe: a call on Alice with supported_voices empty
# spoke, 42 credits), and it is left empty because it is ElevenLabs'
# multi-voice list, which changes how the LLM may tag its replies.
PLATFORM_SETTINGS = {
    "overrides": {
        "conversation_config_override": {
            # "prompt": a call under weblab voice-nato-keys T1 sends
            # the Overseer prompt plus the NATO key rule as its own.
            "agent": {"first_message": True, "prompt": {"prompt": True}},
            "tts": {"voice_id": True},
        },
    },
}


def agent_payload(spec: SessionSpec, route: Optional[dict] = None) -> dict:
    """The body that creates the stored agent."""
    return {
        "name": spec.name,
        "conversation_config": {
            "agent": {
                "first_message": spec.first_message,
                "disable_first_message_interruptions": False,
                "language": spec.language,
                "prompt": _prompt_block(spec, route),
            },
            "tts": {
                "voice_id": spec.voice_id,
                "model_id": _TTS_MODEL,
                "optimize_streaming_latency": _TTS_STREAMING_LATENCY,
            },
            "turn": QUIET_WAIT_TURN_CONFIG,
            "conversation": conversation_config(spec),
            "vad": vad_config(spec),
            "asr": asr_config(),
        },
        "platform_settings": PLATFORM_SETTINGS,
    }


def config_patch(spec: SessionSpec, route: Optional[dict] = None) -> dict:
    """The one PATCH body that brings a stored agent to ``spec``: the
    turn settings, the conversation block, the side-talk filter, the
    voice, the opening line, and the prompt with max_tokens and the full
    tools list (so skip_turn is on for an agent created before it
    existed). The opening line is here as well as in agent_payload: an
    agent created before a change to it kept the old one (0.10.266 found
    the stored agent still saying the short line)."""
    return {
        "conversation_config": {
            "turn": QUIET_WAIT_TURN_CONFIG,
            "conversation": conversation_config(spec),
            "vad": vad_config(spec),
            "asr": asr_config(),
            "tts": {"voice_id": spec.voice_id},
            "agent": {"first_message": spec.first_message,
                      "disable_first_message_interruptions": False,
                      "prompt": _prompt_block(spec, route)},
        },
        "platform_settings": PLATFORM_SETTINGS,
    }


def config_hash(spec: SessionSpec, route: Optional[dict] = None) -> str:
    """A hash of config_patch(): everything prepare() pushes to a stored
    agent. A change to the prompt, a tool, the tool route, max_tokens,
    the voice or a turn, call or filter setting changes it. The "c2-"
    prefix keeps it apart from the prompt-only hash older code saved in
    the same file, so the first prepare() after an upgrade pushes once.
    """
    src = json.dumps(config_patch(spec, route), sort_keys=True)
    return "c2-" + hashlib.sha256(src.encode()).hexdigest()[:24]


def _error_detail(exc: Exception) -> str:
    """What ElevenLabs said on a refused request: its message and the
    parameter it names, so a rejected config is not just "HTTP 400".
    Empty when there is no body. The API key is never in a body."""
    if not isinstance(exc, urllib.error.HTTPError):
        return ""
    try:
        text = exc.read().decode("utf-8", "replace")
        detail = json.loads(text).get("detail")
    except Exception:  # noqa: BLE001
        return ""
    if isinstance(detail, dict):
        return " (%s; param %s)" % (detail.get("message"), detail.get("param"))
    return " (%s)" % str(detail)[:400]


def push_config(spec: SessionSpec, agent_id: str,
                route: Optional[dict] = None) -> bool:
    """PATCH config_patch() onto a stored agent. True when ElevenLabs
    took it. A failure is logged and not raised."""
    try:
        patch(f"/v1/convai/agents/{agent_id}", config_patch(spec, route))
    except Exception as exc:  # noqa: BLE001
        _log.warning("elevenlabs: could not push the config to agent %s: %s%s",
                     agent_id, exc, _error_detail(exc))
        return False
    _log.info("elevenlabs: pushed the config to agent %s (voice=%s)",
              agent_id, spec.voice_id)
    return True


# One prepare() at a time: the push at dashboard start and a connect
# that arrives while it runs must not both PATCH, and the second one
# finds the hash the first one saved.
_prepare_lock = threading.Lock()


def prepare(spec: SessionSpec, store: AgentStore,
            route: Optional[dict] = None, force: bool = False,
            report: Optional[dict] = None) -> str:
    """Create the stored agent, or bring it to ``spec``; return its id
    (connect_info takes it).

    With ``route`` (see server_tools) the tools that run on the server
    are webhook tools; without it every tool is a client tool.

    No agent stored: one create call, and the id is saved. An agent
    stored: no call when config_hash() equals the hash saved at the last
    push that ElevenLabs took, and one PATCH (push_config) when it
    differs. ``force`` pushes even when the hashes match; the dashboard
    does that once when it starts, so a stored agent that was changed by
    other code converges. A push that fails keeps the old hash, so the
    next prepare() tries again.

    ``report``, when given, is filled in: "call" is "create", "push" or
    "none", "ok" says whether ElevenLabs took it, "ms" is how long the
    call took.

    The design's prepare returns nothing; this one returns the id,
    because ElevenLabs opens a call against a stored agent.
    """
    with _prepare_lock:
        store.id_file.parent.mkdir(parents=True, exist_ok=True)
        agent_id = (store.id_file.read_text().strip()
                    if store.id_file.exists() else "")
        current = config_hash(spec, route)
        call, ok, t0 = "none", True, time.monotonic()
        if not agent_id:
            call = "create"
            _log.info("elevenlabs: creating agent %s", spec.name)
            result = post("/v1/convai/agents/create", agent_payload(spec, route))
            agent_id = result["agent_id"]
            store.id_file.write_text(agent_id)
            store.hash_file.write_text(current)
            _log.info("elevenlabs: created agent %s", agent_id)
        else:
            stored = (store.hash_file.read_text().strip()
                      if store.hash_file.exists() else "")
            if force or stored != current:
                call = "push"
                ok = push_config(spec, agent_id, route)
                if ok:
                    store.hash_file.write_text(current)
        if report is not None:
            report.update(call=call, ok=ok,
                          ms=int((time.monotonic() - t0) * 1000))
        return agent_id
