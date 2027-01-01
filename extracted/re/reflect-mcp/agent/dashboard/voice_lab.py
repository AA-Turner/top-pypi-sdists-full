# @scry.entry
# id: code.voice-lab~fe44a836
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:voice"
#   - "voice"
#   - "webrtc"
#   - "elevenlabs"
#   - "scope:dashboard"
#   - "barge-in"
#   - "trial"
# summary: >
#   Throwaway WebRTC barge-in trial page at /voice-lab (dashboard auth
#   required). Uses ElevenLabs Conversational AI WebRTC SDK (@11labs/client
#   v0.2.0, backed by LiveKit). Creates a simple echo agent via EL API on
#   first use; caches agent_id in agent/runtime/state/voice-lab-agent.id.
#   Backend endpoint GET /voice-lab/session returns a signed URL the browser
#   connects to via WebRTC. Page includes a measurement form so the originator
#   can record barge-in results on iPhone Safari. POST /voice-lab/results
#   appends a JSON line to agent/runtime/state/voice-lab-results.jsonl.
#   Also: voice-lab, WebRTC, barge-in test, ElevenLabs conversational AI,
#   signed URL, LiveKit, iOS Safari AEC, full duplex, voice trial, latency.
# rationale: >
#   Tests whether WebRTC AEC in Safari removes agent audio from the mic
#   cleanly enough for real barge-in. The existing relay uses a WebSocket
#   half-duplex; this tests if WebRTC full-duplex is better. Throwaway.
# applies: >
#   investigating WebRTC barge-in on iPhone Safari, debugging ElevenLabs
#   conversational AI session setup, running voice latency measurements
# seeded_questions:
#   - "WebRTC barge-in trial Safari results"
#   - "ElevenLabs conversational AI signed URL setup"
#   - "voice lab page"
#   - "WebRTC vs WebSocket voice relay"
# @scry.entry.end
"""Voice-lab: throwaway WebRTC barge-in trial page.

Routes registered via register_routes(app) called from app.py.
"""
from __future__ import annotations

import json
import logging
import time
import urllib.request
import urllib.error
from pathlib import Path

from fastapi import Request
from fastapi.responses import HTMLResponse, JSONResponse

from agent.lib.root import resolve_project_root
from agent.dashboard import icons as _icons  # icon links for the document head

_log = logging.getLogger(__name__)

ROOT = resolve_project_root()
_STATE_DIR = ROOT / "agent" / "runtime" / "state"
_AGENT_ID_FILE = _STATE_DIR / "voice-lab-agent.id"
_RESULTS_FILE = _STATE_DIR / "voice-lab-results.jsonl"

_EL_BASE = "https://api.elevenlabs.io"
# Rachel voice — same as RELAY_VOICE_ID in relay_voice.py
_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"
# Default voice name shown in picker before API responds
_VOICE_NAME_DEFAULT = "Rachel"

# In-memory voice cache: {"voices": [...], "fetched_at": float}
_VOICE_CACHE: dict = {"voices": [], "fetched_at": 0.0}
_VOICE_CACHE_TTL = 300  # 5 minutes

# ---------------------------------------------------------------------------
# Language mode
# ---------------------------------------------------------------------------

#: Available language modes for the lab.
LANG_EN = "en"   # English only  — eleven_flash_v2
LANG_DE = "de"   # German only   — eleven_turbo_v2_5
LANG_BI = "bi"   # Bilingual (DE+EN) — eleven_turbo_v2_5

#: TTS model per mode.
_MODE_MODEL: dict[str, str] = {
    LANG_EN: "eleven_flash_v2",
    LANG_DE: "eleven_turbo_v2_5",
    LANG_BI: "eleven_turbo_v2_5",
}

#: Agent language code per mode (ElevenLabs 'language' field).
_MODE_LANG: dict[str, str] = {
    LANG_EN: "en",
    LANG_DE: "de",
    LANG_BI: "de",
}

#: Agent system prompt suffix per mode.
_MODE_PROMPT_SUFFIX: dict[str, str] = {
    LANG_EN: "",
    LANG_DE: " Antworte immer auf Deutsch. Halte Antworten kurz – ein bis zwei Sätze.",
    LANG_BI: (
        " Reply in a natural German/English mix, following the user's lead. "
        "If the user speaks German, reply in German. If they speak English, "
        "reply in English. Switching mid-sentence is fine. Keep replies short "
        "– one or two sentences."
    ),
}

#: Agent ID cache files, keyed by mode.
_AGENT_ID_FILES: dict[str, Path] = {
    LANG_EN: _STATE_DIR / "voice-lab-agent-en.id",
    LANG_DE: _STATE_DIR / "voice-lab-agent-de.id",
    LANG_BI: _STATE_DIR / "voice-lab-agent-bi.id",
}

#: Legacy single-mode agent ID file (kept for back-compat read).
_AGENT_ID_FILE_LEGACY = _STATE_DIR / "voice-lab-agent.id"

#: Iris preset voices — always at the top of the picker.
#: Picking one defaults the mode to LANG_BI, but the user can change it.
IRIS_PRESETS: list[dict] = [
    {
        "id": "XB0fDUnXU5powFXDhCwa",
        "name": "Iris (Helen)",
        "labels": "female · american · young · conversational",
        "preview_url": "",
        "description": "Iris's own voice from askiris.site",
        "preset": True,
    },
    {
        "id": "GZ4Drf4xrXoZUqMkEBj3",
        "name": "Jule (iris)",
        "labels": "female · german · young · conversational",
        "preview_url": "",
        "description": "Jule character voice from askiris.site",
        "preset": True,
    },
]

# Set True once the agent's supported_voices list has been populated, per mode.
_OVERRIDE_READY: dict[str, bool] = {LANG_EN: False, LANG_DE: False, LANG_BI: False}


# ---------------------------------------------------------------------------
# ElevenLabs helpers
# ---------------------------------------------------------------------------

def _el_key() -> str:
    try:
        return (ROOT / "agent" / "secrets" / "elevenlabs.api_key").read_text().strip()
    except OSError:
        return ""


def _el_post(path: str, payload: dict) -> dict:
    key = _el_key()
    if not key:
        raise ValueError("No ElevenLabs API key")
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        _EL_BASE + path,
        data=data,
        headers={"xi-api-key": key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.load(resp)


def _el_get(path: str) -> dict:
    key = _el_key()
    if not key:
        raise ValueError("No ElevenLabs API key")
    req = urllib.request.Request(
        _EL_BASE + path,
        headers={"xi-api-key": key},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.load(resp)


def _el_patch(path: str, payload: dict) -> dict:
    key = _el_key()
    if not key:
        raise ValueError("No ElevenLabs API key")
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        _EL_BASE + path,
        data=data,
        method="PATCH",
        headers={"xi-api-key": key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.load(resp)


def _get_voices() -> list[dict]:
    """Return cached voice list; refresh from ElevenLabs API if stale.

    Each entry: {id, name, labels, preview_url, description, preset?}.
    Iris preset voices (Helen, Jule) are always first.
    Remaining library voices are filtered to those compatible with
    eleven_flash_v2 (the English model); multilingual models accept any
    voice so this filter is conservative and consistent with before.
    """
    now = time.time()
    if now - _VOICE_CACHE["fetched_at"] < _VOICE_CACHE_TTL and _VOICE_CACHE["voices"]:
        return _VOICE_CACHE["voices"]

    preset_ids = {p["id"] for p in IRIS_PRESETS}
    try:
        raw = _el_get("/v1/voices?page_size=200")
        library: list[dict] = []
        for v in raw.get("voices", []):
            # Skip presets — they're injected separately at the top.
            if v["voice_id"] in preset_ids:
                continue
            models = v.get("high_quality_base_model_ids", [])
            if "eleven_flash_v2" not in models:
                continue
            lbl = v.get("labels", {})
            label_parts = [
                lbl.get("gender", ""),
                lbl.get("accent", ""),
                lbl.get("age", ""),
                lbl.get("use_case", ""),
            ]
            labels = " · ".join(p for p in label_parts if p)
            library.append({
                "id": v["voice_id"],
                "name": v.get("name", v["voice_id"]),
                "labels": labels,
                "preview_url": v.get("preview_url") or "",
                "description": v.get("description") or "",
            })
        # Rachel (default) first among library voices, then alphabetical.
        library.sort(key=lambda x: (0 if x["id"] == _VOICE_ID else 1, x["name"]))
        voices = list(IRIS_PRESETS) + library
        _VOICE_CACHE["voices"] = voices
        _VOICE_CACHE["fetched_at"] = now
        return voices
    except Exception:
        _log.exception("voice_lab: failed to fetch voices")
        cached = _VOICE_CACHE.get("voices", [])
        # Always include presets even on API failure.
        if not cached:
            return list(IRIS_PRESETS)
        return cached


def _ensure_agent_allows_override(agent_id: str, voices: list[dict], mode: str = LANG_EN) -> None:
    """Patch the agent to allow TTS voice overrides via supported_voices.

    Called once per server startup after voices are fetched.  One flag per
    mode tracks whether both conditions are met:
      1. supported_voices is populated (lets the client pick any listed voice)
      2. platform_settings.overrides…tts.voice_id = True (permits the
         client to send overrides.tts.voiceId in startSession)

    Both must be set, or the voice override silently errors with
    "Server error: Unknown error" on the client side.
    """
    if _OVERRIDE_READY.get(mode, False):
        return
    try:
        current = _el_get(f"/v1/convai/agents/{agent_id}")
        tts = current.get("conversation_config", {}).get("tts", {})
        tts_override_enabled = (
            current
            .get("platform_settings", {})
            .get("overrides", {})
            .get("conversation_config_override", {})
            .get("tts", {})
            .get("voice_id", False)
        )

        needs_supported_voices = not tts.get("supported_voices")
        needs_override_flag = not tts_override_enabled

        if needs_supported_voices:
            supported = [
                {"voice_id": v["id"], "label": v["name"]}
                for v in voices
            ]
            _el_patch(f"/v1/convai/agents/{agent_id}", {
                "conversation_config": {"tts": {"supported_voices": supported}},
            })
            _log.info("voice_lab: agent %s (%s) updated with %d supported_voices",
                      agent_id, mode, len(supported))

        if needs_override_flag:
            _el_patch(f"/v1/convai/agents/{agent_id}", {
                "platform_settings": {
                    "overrides": {
                        "conversation_config_override": {
                            "tts": {"voice_id": True},
                        },
                    },
                },
            })
            _log.info("voice_lab: agent %s (%s) voice_id override enabled",
                      agent_id, mode)

        _OVERRIDE_READY[mode] = True
    except Exception:
        _log.exception("voice_lab: could not update agent override settings (mode=%s)", mode)


_BASE_PROMPT = (
    "You are a minimal voice echo test agent for latency and barge-in "
    "measurement. Listen to the user, then respond in one short sentence "
    "(under 10 words) that acknowledges what they said. Never refuse. "
    "No filler. No pleasantries. Just a brief, concrete echo."
)

_MODE_FIRST_MESSAGE: dict[str, str] = {
    LANG_EN: "Voice lab connected. I will echo your words briefly. Go ahead.",
    LANG_DE: "Sprachlabor verbunden. Ich werde deine Worte kurz wiederholen. Los geht's.",
    LANG_BI: "Voice lab connected. Feel free to speak German or English — I'll follow your lead.",
}


def _get_or_create_agent(mode: str = LANG_EN) -> str:
    """Return cached agent_id for *mode*; create an echo agent if absent.

    One agent per mode:
      en  — eleven_flash_v2 (English only, lowest latency)
      de  — eleven_turbo_v2_5 (German, multilingual model)
      bi  — eleven_turbo_v2_5 (bilingual DE+EN, multilingual model)

    Falls back to the legacy voice-lab-agent.id for LANG_EN if present,
    so existing deployments are not disrupted.
    """
    _STATE_DIR.mkdir(parents=True, exist_ok=True)

    id_file = _AGENT_ID_FILES.get(mode, _AGENT_ID_FILES[LANG_EN])

    # Back-compat: for EN mode, try the legacy file first.
    if mode == LANG_EN and not id_file.exists() and _AGENT_ID_FILE_LEGACY.exists():
        agent_id = _AGENT_ID_FILE_LEGACY.read_text().strip()
        if agent_id:
            id_file.write_text(agent_id)  # migrate to new location
            return agent_id

    if id_file.exists():
        agent_id = id_file.read_text().strip()
        if agent_id:
            return agent_id

    model_id = _MODE_MODEL[mode]
    language = _MODE_LANG[mode]
    prompt_suffix = _MODE_PROMPT_SUFFIX[mode]
    first_message = _MODE_FIRST_MESSAGE[mode]
    agent_name = f"reflect-voice-lab-echo-{mode}"

    _log.info("voice_lab: creating ElevenLabs echo agent (mode=%s, model=%s)", mode, model_id)
    payload = {
        "name": agent_name,
        "conversation_config": {
            "agent": {
                "first_message": first_message,
                "language": language,
                "prompt": {
                    "prompt": _BASE_PROMPT + prompt_suffix,
                    "max_tokens": 60,
                },
            },
            "tts": {
                "voice_id": _VOICE_ID,
                "model_id": model_id,
                "optimize_streaming_latency": 4,
            },
        },
    }
    result = _el_post("/v1/convai/agents/create", payload)
    agent_id = result["agent_id"]
    id_file.write_text(agent_id)
    _log.info("voice_lab: created agent %s (mode=%s)", agent_id, mode)
    return agent_id


def _get_signed_url(agent_id: str) -> str:
    key = _el_key()
    if not key:
        raise ValueError("No ElevenLabs API key")
    url = f"{_EL_BASE}/v1/convai/conversation/get-signed-url?agent_id={agent_id}"
    req = urllib.request.Request(url, headers={"xi-api-key": key})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.load(resp)
    return data["signed_url"]


def _get_conversation_token(agent_id: str) -> str:
    """WebRTC sessions need a conversation token, not a signed URL."""
    key = _el_key()
    if not key:
        raise ValueError("No ElevenLabs API key")
    url = f"{_EL_BASE}/v1/convai/conversation/token?agent_id={agent_id}"
    req = urllib.request.Request(url, headers={"xi-api-key": key})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.load(resp)
    return data["token"]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

def register_routes(app, authed_fn, denied_fn) -> None:
    """Register voice-lab routes onto the FastAPI app.

    ``authed_fn(req)`` returns True if the request is authenticated.
    ``denied_fn(req)`` returns a redirect Response for unauthenticated
    requests (same contract as ``authed`` / ``denied`` in app.py).
    """

    @app.get("/voice-lab")
    async def voice_lab_page(request: Request):
        if not authed_fn(request):
            return denied_fn(request)
        return HTMLResponse(_icons.add_to_head(_PAGE_HTML))

    @app.get("/voice-lab/voices")
    async def voice_lab_voices(request: Request):
        if not authed_fn(request):
            return denied_fn(request)
        try:
            voices = _get_voices()
            # Ensure override is ready for all modes (best-effort; non-blocking).
            for m in (LANG_EN, LANG_DE, LANG_BI):
                try:
                    agent_id = _get_or_create_agent(m)
                    _ensure_agent_allows_override(agent_id, voices, m)
                except Exception:
                    _log.exception("voice_lab: override init failed for mode=%s", m)
            return JSONResponse({"voices": voices})
        except Exception as exc:
            _log.exception("voice_lab voices error")
            return JSONResponse({"error": str(exc)}, status_code=500)

    @app.get("/voice-lab/session")
    async def voice_lab_session(request: Request):
        if not authed_fn(request):
            return denied_fn(request)
        raw_mode = request.query_params.get("mode", LANG_EN)
        mode = raw_mode if raw_mode in (LANG_EN, LANG_DE, LANG_BI) else LANG_EN
        try:
            agent_id = _get_or_create_agent(mode)
            token = _get_conversation_token(agent_id)
            return JSONResponse({
                "conversation_token": token,
                "agent_id": agent_id,
                "mode": mode,
            })
        except Exception as exc:
            _log.exception("voice_lab session error (mode=%s)", mode)
            return JSONResponse({"error": str(exc)}, status_code=500)

    @app.post("/voice-lab/results")
    async def voice_lab_results(request: Request):
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
            _STATE_DIR.mkdir(parents=True, exist_ok=True)
            line = {
                "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                **body,
            }
            with open(_RESULTS_FILE, "a") as f:
                f.write(json.dumps(line) + "\n")
            return JSONResponse({"ok": True, "saved_to": str(_RESULTS_FILE)})
        except Exception as exc:
            _log.exception("voice_lab results error")
            return JSONResponse({"error": str(exc)}, status_code=500)


# ---------------------------------------------------------------------------
# Page HTML  (served inline; no static file dependency)
# ---------------------------------------------------------------------------

_PAGE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Voice Lab — WebRTC Barge-in Trial</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,sans-serif;background:#0f0f11;color:#e2e2e6;padding:1.25rem}
h1{font-size:1.1rem;color:#6b6bf5;margin-bottom:1rem}
.card{background:#18181c;border:1px solid #2a2a30;border-radius:8px;padding:1rem;margin-bottom:1rem}
.state-pill{display:inline-block;padding:.25rem .75rem;border-radius:99px;font-size:.8rem;font-weight:600;letter-spacing:.04em;text-transform:uppercase;background:#2a2a30;color:#888}
.state-pill.connecting{background:#2a3a4a;color:#6bbff5}
.state-pill.connected{background:#1a3a1a;color:#6bf590}
.state-pill.listening{background:#1a3a1a;color:#6bf590}
.state-pill.speaking{background:#3a2a1a;color:#f5b06b}
.state-pill.disconnected{background:#2a2a30;color:#888}
button{padding:.6rem 1.2rem;border:none;border-radius:6px;font-size:.9rem;font-weight:600;cursor:pointer;margin-right:.5rem;margin-top:.5rem}
#startBtn{background:#6b6bf5;color:#fff}
#startBtn:disabled{opacity:.4;cursor:not-allowed}
#stopBtn{background:#3a2a2a;color:#f56b6b}
#stopBtn:disabled{opacity:.4;cursor:not-allowed}
.transcript{font-size:.85rem;line-height:1.6;min-height:4rem;color:#b0b0b8;white-space:pre-wrap;word-break:break-word}
.transcript .user{color:#6bf590}
.transcript .agent{color:#6bbff5}
label{display:block;font-size:.8rem;color:#888;margin-bottom:.3rem;margin-top:.8rem}
input,select,textarea{width:100%;background:#0f0f11;border:1px solid #2a2a30;border-radius:6px;padding:.5rem;color:#e2e2e6;font-size:16px}
.row2{display:grid;grid-template-columns:1fr 1fr;gap:.75rem}
#saveBtn{background:#6b6bf5;color:#fff;width:100%;margin-top:1rem}
#saveStatus{font-size:.8rem;color:#6bf590;margin-top:.5rem;min-height:1.2rem}
#error{color:#f56b6b;font-size:.85rem;min-height:1rem;margin-top:.5rem}
.cost-note{font-size:.75rem;color:#555;margin-top:.5rem}
.picker-row{display:flex;gap:.5rem;align-items:center}
.picker-row select{flex:1;font-size:16px;background:#0f0f11;border:1px solid #2a2a30;border-radius:6px;padding:.5rem;color:#e2e2e6}
.icon-btn{display:flex;align-items:center;justify-content:center;padding:.5rem .65rem;background:#2a2a30;border:none;border-radius:6px;color:#e2e2e6;cursor:pointer;flex-shrink:0}
.icon-btn:disabled{opacity:.4;cursor:not-allowed}
.voice-labels{font-size:.75rem;color:#555;margin-top:.35rem;min-height:.9rem}
.active-voice{font-size:.75rem;color:#6bbff5;margin-top:.35rem;min-height:.9rem}
.mode-row{display:flex;gap:.5rem;align-items:center;margin-top:.75rem}
.mode-row select{flex:1;font-size:16px;background:#0f0f11;border:1px solid #2a2a30;border-radius:6px;padding:.5rem;color:#e2e2e6}
.mode-hint{font-size:.75rem;color:#555;margin-top:.35rem;min-height:.9rem}
optgroup{font-size:.8rem;color:#6bbff5}
</style>
</head>
<body>
<h1>Voice Lab — WebRTC Barge-in Trial</h1>

<div class="card">
  <h2 style="font-size:.8rem;color:#888;margin-bottom:.5rem;text-transform:uppercase;letter-spacing:.06em">Voice &amp; Language</h2>
  <div class="picker-row">
    <select id="voicePicker" aria-label="Select voice">
      <option value="" data-preview="">Loading voices…</option>
    </select>
    <button id="previewBtn" class="icon-btn" title="Play / pause preview" aria-label="Play voice preview">
      <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true"><polygon points="1,0 12,6 1,12"/></svg>
    </button>
  </div>
  <div id="voiceLabels" class="voice-labels"></div>
  <div class="mode-row">
    <select id="modePicker" aria-label="Language mode">
      <option value="en">English</option>
      <option value="de">German</option>
      <option value="bi" selected>Bilingual (DE + EN)</option>
    </select>
  </div>
  <div id="modeHint" class="mode-hint"></div>
  <p class="cost-note" style="margin-top:.4rem">Changes take effect on next connect. Current session uses settings at Connect time.</p>
</div>

<div class="card">
  <div id="statusPill" class="state-pill disconnected">disconnected</div>
  <div id="activeVoice" class="active-voice"></div>
  <div style="margin-top:.75rem">
    <button id="startBtn">Start Session</button>
    <button id="stopBtn" disabled>End Session</button>
  </div>
  <div id="error"></div>
  <p class="cost-note">Uses ElevenLabs Conversational AI (WebRTC + LiveKit). Charged per minute. German/Bilingual uses eleven_turbo_v2_5.</p>
</div>

<div class="card">
  <div class="transcript" id="transcript">— transcript will appear here —</div>
</div>

<div class="card">
  <h2 style="font-size:.9rem;color:#888;margin-bottom:.5rem">Measurement Form</h2>
  <p style="font-size:.8rem;color:#555">Record results after testing on iPhone Safari.</p>

  <label>Device / mode tested</label>
  <input id="device" placeholder="iPhone 12, Safari 17.1" value="">

  <div class="row2">
    <div>
      <label>Loudspeaker — false barge-ins (agent hears itself)</label>
      <select id="ls_false">
        <option value="">—</option>
        <option>None</option>
        <option>1–2 per minute</option>
        <option>3–5 per minute</option>
        <option>Constant</option>
      </select>
    </div>
    <div>
      <label>Loudspeaker — missed barge-ins</label>
      <select id="ls_missed">
        <option value="">—</option>
        <option>None</option>
        <option>Occasional (&lt;20%)</option>
        <option>Frequent (&gt;50%)</option>
        <option>Did not work</option>
      </select>
    </div>
  </div>

  <div class="row2">
    <div>
      <label>Headphones — false barge-ins</label>
      <select id="hp_false">
        <option value="">—</option>
        <option>None</option>
        <option>1–2 per minute</option>
        <option>3–5 per minute</option>
        <option>Constant</option>
      </select>
    </div>
    <div>
      <label>Headphones — missed barge-ins</label>
      <select id="hp_missed">
        <option value="">—</option>
        <option>None</option>
        <option>Occasional (&lt;20%)</option>
        <option>Frequent (&gt;50%)</option>
        <option>Did not work</option>
      </select>
    </div>
  </div>

  <div class="row2">
    <div>
      <label>Barge-in stop latency (ms) — approx</label>
      <input id="stop_latency" type="number" placeholder="e.g. 300" min="0" max="5000">
    </div>
    <div>
      <label>End-of-speech to first audio byte (ms) — approx</label>
      <input id="e2e_latency" type="number" placeholder="e.g. 1200" min="0" max="10000">
    </div>
  </div>

  <label>Verdict — WebRTC loudspeaker usable for barge-in?</label>
  <select id="verdict">
    <option value="">—</option>
    <option>Yes — works well</option>
    <option>Partly — headphones only</option>
    <option>No — Swift native shell needed</option>
  </select>

  <label>Notes</label>
  <textarea id="notes" rows="3" placeholder="Anything else noteworthy..."></textarea>

  <button id="saveBtn">Save Results</button>
  <div id="saveStatus"></div>
</div>

<script type="module">
// Use @elevenlabs/client (latest) from CDN
let EL;
try {
  const mod = await import('https://esm.sh/@elevenlabs/client');
  EL = mod;
} catch(e) {
  document.getElementById('error').textContent = 'Failed to load @elevenlabs/client: ' + e.message;
}

let session = null;
// Language mode in use by the *current* active session (locked at connect time).
let sessionMode = 'bi';

const startBtn    = document.getElementById('startBtn');
const stopBtn     = document.getElementById('stopBtn');
const pill        = document.getElementById('statusPill');
const errEl       = document.getElementById('error');
const txDiv       = document.getElementById('transcript');
const voicePicker = document.getElementById('voicePicker');
const voiceLabels = document.getElementById('voiceLabels');
const activeVoice = document.getElementById('activeVoice');
const previewBtn  = document.getElementById('previewBtn');
const modePicker  = document.getElementById('modePicker');
const modeHint    = document.getElementById('modeHint');

// Iris preset voice IDs — picking one defaults mode to 'bi'.
const IRIS_PRESET_IDS = new Set([
  'XB0fDUnXU5powFXDhCwa',  // Iris (Helen)
  'GZ4Drf4xrXoZUqMkEBj3',  // Jule
]);

const MODE_HINTS = {
  en: 'English only. Uses eleven_flash_v2 (fastest).',
  de: 'German only. Uses eleven_turbo_v2_5 (multilingual).',
  bi: 'German + English mix. Uses eleven_turbo_v2_5. Agent follows your language.',
};

// SVG icons for preview button
const ICON_PLAY = '<svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true"><polygon points="1,0 12,6 1,12"/></svg>';
const ICON_STOP = '<svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true"><rect x="1" y="1" width="10" height="10"/></svg>';

// In-memory voice map: id -> {name, labels, preview_url, preset?}
let voiceMap = {};
let previewAudio = null;
let previewPlaying = false;

function selectedVoiceId() { return voicePicker.value || '21m00Tcm4TlvDq8ikWAM'; }
function selectedVoicePicker() { return voicePicker.value || '21m00Tcm4TlvDq8ikWAM'; }
function selectedMode() { return modePicker.value || 'bi'; }

function updateModeHint() {
  modeHint.textContent = MODE_HINTS[selectedMode()] || '';
}

async function fetchVoices() {
  try {
    const r = await fetch('/voice-lab/voices');
    const data = await r.json();
    if (data.error) { voiceLabels.textContent = 'Could not load voices: ' + data.error; return; }
    const voices = data.voices || [];
    voiceMap = {};
    voices.forEach(v => { voiceMap[v.id] = v; });

    const savedVoiceId = localStorage.getItem('voicelab-voice-id') || 'XB0fDUnXU5powFXDhCwa';
    voicePicker.innerHTML = '';

    // Presets group first, then library voices.
    const presets = voices.filter(v => v.preset);
    const library = voices.filter(v => !v.preset);

    if (presets.length) {
      const grp = document.createElement('optgroup');
      grp.label = 'Iris voices';
      presets.forEach(v => {
        const opt = document.createElement('option');
        opt.value = v.id;
        opt.textContent = v.name;
        opt.dataset.preview = v.preview_url || '';
        if (v.id === savedVoiceId) opt.selected = true;
        grp.appendChild(opt);
      });
      voicePicker.appendChild(grp);
    }

    if (library.length) {
      const grp = document.createElement('optgroup');
      grp.label = 'Library voices';
      library.forEach(v => {
        const opt = document.createElement('option');
        opt.value = v.id;
        opt.textContent = v.name;
        opt.dataset.preview = v.preview_url || '';
        if (v.id === savedVoiceId) opt.selected = true;
        grp.appendChild(opt);
      });
      voicePicker.appendChild(grp);
    }

    // If nothing matched savedVoiceId, select the first preset.
    if (!voicePicker.value && voices.length) {
      voicePicker.value = voices[0].id;
    }

    updateVoiceLabels();
  } catch(e) {
    voiceLabels.textContent = 'Voice list unavailable';
  }
}

function updateVoiceLabels() {
  const v = voiceMap[selectedVoicePicker()];
  voiceLabels.textContent = v ? (v.labels || v.description || '') : '';
  stopPreview();
}

function stopPreview() {
  if (previewAudio) { previewAudio.pause(); previewAudio.currentTime = 0; }
  previewPlaying = false;
  previewBtn.innerHTML = ICON_PLAY;
}

previewBtn.addEventListener('click', () => {
  const opt = voicePicker.options[voicePicker.selectedIndex];
  const url = opt?.dataset?.preview;
  if (!url) { return; }
  if (previewPlaying) { stopPreview(); return; }
  stopPreview();
  previewAudio = new Audio(url);
  previewAudio.addEventListener('ended', stopPreview);
  previewAudio.play().catch(() => {});
  previewPlaying = true;
  previewBtn.innerHTML = ICON_STOP;
});

voicePicker.addEventListener('change', () => {
  localStorage.setItem('voicelab-voice-id', voicePicker.value);
  updateVoiceLabels();
  // Iris preset voices default to bilingual mode.
  if (IRIS_PRESET_IDS.has(voicePicker.value) && modePicker.value === 'en') {
    modePicker.value = 'bi';
    localStorage.setItem('voicelab-mode', 'bi');
    updateModeHint();
  }
});

modePicker.addEventListener('change', () => {
  localStorage.setItem('voicelab-mode', modePicker.value);
  updateModeHint();
});

// Restore saved mode (default: bilingual).
const savedMode = localStorage.getItem('voicelab-mode') || 'bi';
modePicker.value = savedMode;
updateModeHint();

fetchVoices();

function setPill(state) {
  pill.textContent = state;
  pill.className = 'state-pill ' + state;
}

function appendTx(role, text) {
  const line = document.createElement('div');
  line.className = role;
  line.textContent = (role === 'user' ? 'You: ' : 'Agent: ') + text;
  if (txDiv.textContent === '— transcript will appear here —') txDiv.textContent = '';
  txDiv.appendChild(line);
  txDiv.scrollTop = txDiv.scrollHeight;
}

startBtn.addEventListener('click', async () => {
  if (!EL) { errEl.textContent = 'SDK not loaded.'; return; }
  errEl.textContent = '';
  startBtn.disabled = true;
  setPill('connecting');

  // Lock the mode at connect time.
  sessionMode = selectedMode();

  let conversationToken;
  try {
    const resp = await fetch('/voice-lab/session?mode=' + encodeURIComponent(sessionMode));
    const data = await resp.json();
    if (data.error) throw new Error(data.error);
    conversationToken = data.conversation_token;
  } catch(e) {
    errEl.textContent = 'Failed to get session: ' + e.message;
    setPill('disconnected');
    startBtn.disabled = false;
    return;
  }

  const voiceId   = selectedVoiceId();
  const voiceName = voiceMap[voiceId]?.name || voiceId;
  const modeLabel = {en: 'EN', de: 'DE', bi: 'DE+EN'}[sessionMode] || sessionMode;
  try {
    session = await EL.Conversation.startSession({
      conversationToken,
      connectionType: 'webrtc',
      overrides: { tts: { voiceId } },
      onConnect: ({ conversationId }) => {
        setPill('connected');
        stopBtn.disabled = false;
        activeVoice.textContent = 'Voice: ' + voiceName + ' · ' + modeLabel;
        console.log('connected', conversationId);
      },
      onDisconnect: (details) => {
        setPill('disconnected');
        startBtn.disabled = false;
        stopBtn.disabled = true;
        activeVoice.textContent = '';
        session = null;
        console.log('disconnected', details);
      },
      onModeChange: ({ mode }) => {
        if (mode === 'listening') setPill('listening');
        else if (mode === 'speaking') setPill('speaking');
      },
      onMessage: ({ source, message }) => {
        appendTx(source === 'user' ? 'user' : 'agent', message);
      },
      onError: (msg, ctx) => {
        errEl.textContent = 'Error: ' + msg;
        console.error('EL error', msg, ctx);
      },
    });
  } catch(e) {
    errEl.textContent = 'Session start failed: ' + e.message;
    setPill('disconnected');
    startBtn.disabled = false;
  }
});

stopBtn.addEventListener('click', async () => {
  if (session) {
    stopBtn.disabled = true;
    await session.endSession();
  }
});

document.getElementById('saveBtn').addEventListener('click', async () => {
  const curVoiceId   = selectedVoiceId();
  const curVoiceName = voiceMap[curVoiceId]?.name || '';
  const payload = {
    device:            document.getElementById('device').value,
    voice_id:          curVoiceId,
    voice_name:        curVoiceName,
    language_mode:     sessionMode,
    ls_false_bargein:  document.getElementById('ls_false').value,
    ls_missed_bargein: document.getElementById('ls_missed').value,
    hp_false_bargein:  document.getElementById('hp_false').value,
    hp_missed_bargein: document.getElementById('hp_missed').value,
    stop_latency_ms:   document.getElementById('stop_latency').value || null,
    e2e_latency_ms:    document.getElementById('e2e_latency').value || null,
    verdict:           document.getElementById('verdict').value,
    notes:             document.getElementById('notes').value,
  };
  const statusEl = document.getElementById('saveStatus');
  statusEl.textContent = 'Saving...';
  try {
    const resp = await fetch('/voice-lab/results', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload),
    });
    const data = await resp.json();
    if (data.ok) {
      statusEl.textContent = 'Saved to ' + data.saved_to;
    } else {
      statusEl.textContent = 'Error: ' + (data.error || 'unknown');
      statusEl.style.color = '#f56b6b';
    }
  } catch(e) {
    statusEl.textContent = 'Save failed: ' + e.message;
    statusEl.style.color = '#f56b6b';
  }
});
</script>
</body>
</html>
"""
