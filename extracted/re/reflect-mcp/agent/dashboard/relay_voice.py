# <!-- @scry.entry
# id: code.relay-voice~9fbe7f54
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:relay"
#   - "relay"
#   - "elevenlabs"
#   - "scope:dashboard"
#   - "stt"
#   - "tts"
#   - "websocket"
# summary: >
#   Voice front agent for the /relay page. FastAPI WebSocket transport for
#   browser mic PCM to ElevenLabs Scribe Realtime STT; claude-haiku-5-5
#   voice agent (3 tools: relay_to_session, session_status,
#   latest_reply_brief); ElevenLabs TTS MP3 response streamed to browser.
#   Half-duplex: Scribe writer skips PCM frames while thinking/speaking.
#   Streaming: agent reply streamed as agent_delta messages; early TTS fires
#   on first sentence while rest generates. Per-session voice turn JSONL log.
#   Credentials resolved via bootstrap_reflect_credentials() (same path as
#   wake.py: proxy / api / aws_bedrock). Also: relay_voice.py, hands-free,
#   voice session, ElevenLabs Scribe, Scribe Realtime, STT WebSocket, TTS
#   stream, front agent, run_voice_session, RELAY_VOICE_ID, claude-haiku-5-5,
#   output_config effort low, bootstrap_reflect_credentials, agent_delta,
#   streaming reply, early TTS, sentence boundary, _SENTENCE_RE.
# rationale: >
#   Provides the voice back-end for reflect-dash /relay so the originator
#   can interact with reflect-main hands-free from iPhone; keeps
#   STT/TTS/agent logic in one module so it stays portable to the future
#   core chat library.
# applies: >
#   adding voice to relay, debugging voice WebSocket, adding new voice
#   tools, understanding relay voice session lifecycle, voice credential
#   issues
# seeded_questions:
#   - "How does the relay voice WebSocket work?"
#   - "What tools does the voice front agent have?"
#   - "relay voice ElevenLabs Scribe Realtime setup"
#   - "run_voice_session parameters"
#   - "half-duplex voice relay iOS"
#   - "relay voice credential setup"
#   - "claude-haiku-5-5 voice agent"
# @scry.entry.end -->
"""
Hands-free voice front agent for the /relay page.

Transport (FastAPI WebSocket at /relay/{session_id}/voice):
  Browser → Server
    binary                   16kHz int16 LE PCM mic audio
    JSON {"type":"start"}    begin voice session (mic button tap)
    JSON {"type":"stop"}     end session cleanly
    JSON {"type":"cancel"}   cut current TTS, return to listening
  Server → Browser
    binary                   MP3 audio (TTS output, one message per turn)
    JSON {"type":"state","state":"idle|listening|thinking|speaking"}
    JSON {"type":"transcript","role":"user|agent","text":"..."}
    JSON {"type":"relay","text":"..."}   text sent to reflect-main
    JSON {"type":"partial","text":"..."} partial Scribe transcript (captions)
    JSON {"type":"audio-done"}           TTS finished playing
    JSON {"type":"error","msg":"..."}

Voice front agent: claude-haiku-5-5, max 200 tokens, 3 tools.
Credentials: bootstrap_reflect_credentials() (proxy / api / aws_bedrock).
ElevenLabs Scribe v2 Realtime for STT (server-side, VAD-committed utterances).
ElevenLabs streaming TTS for speech output.

Latency target (POC): speech-end → first audio byte < 3s.
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import re
import sys
import time
from pathlib import Path
from typing import Callable
from urllib.parse import quote

# ---------------------------------------------------------------------------
# Credential bootstrap — same path as wake.py (proxy / api / aws_bedrock)
# Must run before importing anthropic so env vars are set before the client
# default-picks its auth.
# ---------------------------------------------------------------------------
_relay_voice_root = Path(__file__).resolve().parents[2]  # project root
if str(_relay_voice_root) not in sys.path:
    sys.path.insert(0, str(_relay_voice_root))
try:
    from agent.lib.credentials import bootstrap_reflect_credentials as _bootstrap
    _bootstrap()
    del _bootstrap
except ImportError:
    pass  # project root not importable — Anthropic() will fall back to env

import anthropic
import httpx
import websockets
from fastapi import WebSocket, WebSocketDisconnect

_log = logging.getLogger(__name__)

# ElevenLabs
_EL_SCRIBE_BASE = "wss://api.elevenlabs.io/v1/speech-to-text/realtime"
_EL_TTS_STREAM = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/stream"

# Sentence boundary: .!? followed by optional quote + lookahead for whitespace or EOL
_SENTENCE_RE = re.compile(r'[.!?]["\']?(?=\s|$)')

# Default relay voice: Rachel (English, clear)
# Built-in ElevenLabs voice — no save required.
RELAY_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"

_SYSTEM = """\
You are a terse voice assistant for a software AI session called reflect-main.
Rules:
- Respond in 1–3 short spoken sentences only. No markdown. No code. No file paths.
- If the user asks you to tell reflect something or relay a task, call relay_to_session.
- If the user asks what reflect is doing now, call session_status.
- If the user wants the latest response from reflect, call latest_reply_brief.
- For questions you can answer yourself (time, greetings, simple facts), answer directly.
- Keep responses conversational and brief — this is a voice interface.
"""

_TOOLS: list[dict] = [
    {
        "name": "relay_to_session",
        "description": (
            "Send a task or message to the reflect-main AI session via "
            "the terminal relay."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Text to send to reflect-main as typed input.",
                }
            },
            "required": ["text"],
        },
    },
    {
        "name": "session_status",
        "description": (
            "Get what reflect-main is currently doing — busy or idle, "
            "last tool call, terminal pane snapshot."
        ),
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "latest_reply_brief",
        "description": "Get the most recent reply from reflect-main (first 300 chars).",
        "input_schema": {"type": "object", "properties": {}},
    },
]


# ---------------------------------------------------------------------------
# TTS helper
# ---------------------------------------------------------------------------

from agent.dashboard.tts_elevenlabs import tts_bytes as _tts_bytes  # noqa: E402,F401  (shared module)


# ---------------------------------------------------------------------------
# Voice front agent
# ---------------------------------------------------------------------------

async def _voice_front_agent(
    text: str,
    relay_fn: Callable[[str], None],
    status_fn: Callable[[], str],
    reply_fn: Callable[[], str],
    on_delta: Callable | None = None,
) -> tuple[str, list[dict]]:
    """
    Call claude-haiku-5-5 with voice tools.
    Returns (reply_text, tool_calls_list).
    Tool calls are executed synchronously during the loop.
    If on_delta (async callable(chunk: str)) is provided, text chunks are
    streamed to it in real-time; the full reply is still returned on completion.
    """
    client = anthropic.AsyncAnthropic()
    messages: list[dict] = [{"role": "user", "content": text}]
    tool_calls: list[dict] = []
    streamed_parts: list[str] = []

    while True:
        if on_delta is not None:
            # Streaming path: yield text deltas via on_delta callback
            async with client.messages.stream(
                model="claude-haiku-5-5",
                max_tokens=200,
                system=_SYSTEM,
                messages=messages,
                tools=_TOOLS,
                output_config={"effort": "low"},
            ) as stream:
                async for chunk in stream.text_stream:
                    streamed_parts.append(chunk)
                    await on_delta(chunk)
                resp = await stream.get_final_message()
        else:
            resp = await client.messages.create(
                model="claude-haiku-5-5",
                max_tokens=200,
                system=_SYSTEM,
                messages=messages,
                tools=_TOOLS,
                output_config={"effort": "low"},
            )

        if resp.stop_reason == "tool_use":
            tool_uses = [b for b in resp.content if b.type == "tool_use"]
            tool_results: list[dict] = []
            for tu in tool_uses:
                name = tu.name
                inp = tu.input or {}
                _log.info("[relay-voice] tool %s inp=%r", name, inp)
                tool_calls.append({"name": name, "input": dict(inp)})
                if name == "relay_to_session":
                    try:
                        relay_fn(str(inp.get("text", "")))
                        result = "Sent to reflect-main."
                    except Exception as exc:
                        result = f"Send failed: {exc}"
                elif name == "session_status":
                    result = status_fn()
                elif name == "latest_reply_brief":
                    result = reply_fn()
                else:
                    result = f"Unknown tool: {name}"
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tu.id,
                    "content": result,
                })
            messages.append({"role": "assistant", "content": list(resp.content)})
            messages.append({"role": "user", "content": tool_results})
        else:
            # Final text response
            if on_delta is not None:
                reply = "".join(streamed_parts)
            else:
                reply = "".join(
                    b.text for b in resp.content
                    if hasattr(b, "text") and b.text
                )
            return reply.strip(), tool_calls


# ---------------------------------------------------------------------------
# Transcript helper
# ---------------------------------------------------------------------------

def _last_relay_reply(transcript_path: Path | None) -> str:
    """Find the last assistant text reply in a session JSONL.

    Handles two formats:
    - Claude Code session JSONL: {"type":"assistant","message":{"content":[...]}}
    - Control session events log: {"t":"assistant","text":"..."}
    """
    if not transcript_path or not transcript_path.exists():
        return "No transcript available yet."
    try:
        size = transcript_path.stat().st_size
        with open(transcript_path, "rb") as f:
            f.seek(max(0, size - 50_000))
            lines = f.read().split(b"\n")
        for line in reversed(lines):
            if not line.strip():
                continue
            try:
                ev = json.loads(line)
                # Control session format: {"t": "assistant", "text": "..."}
                if ev.get("t") == "assistant":
                    t = str(ev.get("text", "")).strip()
                    if t:
                        return t[:300]
                # Claude Code session format
                if ev.get("type") == "assistant":
                    for b in ev.get("message", {}).get("content", []):
                        if isinstance(b, dict) and b.get("type") == "text":
                            t = b["text"].strip()
                            if t:
                                return t[:300]
            except (ValueError, KeyError, AttributeError):
                continue
    except OSError:
        pass
    return "No recent reply found."


# ---------------------------------------------------------------------------
# WebSocket helpers
# ---------------------------------------------------------------------------

async def _send_json(ws: WebSocket, data: dict) -> None:
    try:
        await ws.send_text(json.dumps(data))
    except Exception:
        pass


async def _send_binary(ws: WebSocket, data: bytes) -> None:
    try:
        await ws.send_bytes(data)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Main session coroutine
# ---------------------------------------------------------------------------

async def run_voice_session(
    ws: WebSocket,
    session_id: str,
    relay_send_fn: Callable[[str], None],
    pane_capture_fn: Callable[[], str],
    transcript_path_fn: Callable[[], Path | None],
    voice_log_path: Path,
    el_key: str,
    voice_id: str = RELAY_VOICE_ID,
) -> None:
    """
    Main voice session coroutine. Called from the FastAPI WebSocket route.
    Runs until the browser disconnects or sends a "stop" command.
    """
    state: str = "idle"
    cancel_event = asyncio.Event()
    # PCM audio queue: browser → Scribe (None = sentinel / stop)
    audio_queue: asyncio.Queue[bytes | None] = asyncio.Queue(maxsize=400)

    scribe_ws: "websockets.ClientConnection | None" = None
    scribe_read_task: asyncio.Task | None = None
    scribe_write_task: asyncio.Task | None = None

    async def set_state(s: str) -> None:
        nonlocal state
        state = s
        await _send_json(ws, {"type": "state", "state": s})

    def _status_fn() -> str:
        pane = pane_capture_fn()
        return f"Terminal pane snapshot:\n{pane[-300:]}"

    def _reply_fn() -> str:
        return _last_relay_reply(transcript_path_fn())

    def _relay_fn(text: str) -> None:
        relay_send_fn(text)

    def _log_turn(
        role: str,
        text: str,
        tool_calls: list | None = None,
        latency_ms: int = 0,
    ) -> None:
        try:
            voice_log_path.parent.mkdir(parents=True, exist_ok=True)
            line = {
                "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "session_id": session_id,
                "role": role,
                "text": text,
                "tool_calls": tool_calls or [],
                "latency_ms": latency_ms,
            }
            with open(voice_log_path, "a") as f:
                f.write(json.dumps(line) + "\n")
        except OSError:
            pass

    async def _handle_transcript(text: str) -> None:
        """Process a committed Scribe transcript through front agent + TTS."""
        nonlocal state
        cancel_event.clear()
        t0 = time.monotonic()

        await set_state("thinking")
        await _send_json(ws, {"type": "transcript", "role": "user", "text": text})
        _log_turn("user", text)

        # Early-TTS: fire TTS for first sentence while rest is still streaming.
        # etts["task"] is set when first sentence boundary detected mid-stream.
        etts: dict = {"task": None, "buf": []}

        async def _on_delta(chunk: str) -> None:
            etts["buf"].append(chunk)
            await _send_json(ws, {"type": "agent_delta", "text": chunk})
            if etts["task"] is None:
                full = "".join(etts["buf"])
                m = _SENTENCE_RE.search(full)
                # Only fire early if there's definitely more text after the sentence
                if m and m.end() < len(full) - 2:
                    first_sent = full[: m.end()].strip()
                    if first_sent:
                        etts["task"] = asyncio.create_task(
                            _tts_bytes(first_sent, el_key, voice_id)
                        )

        try:
            reply, tool_calls = await _voice_front_agent(
                text, _relay_fn, _status_fn, _reply_fn, on_delta=_on_delta
            )
        except Exception as exc:
            _is_rate_limit = isinstance(exc, anthropic.RateLimitError) or (
                hasattr(exc, "status_code") and getattr(exc, "status_code", 0) == 429
            )
            if _is_rate_limit:
                _log.warning("[relay-voice] 429 rate limited — retrying once after 1.5s")
                await asyncio.sleep(1.5)
                # Reset early-TTS state for retry
                etts["task"] = None
                etts["buf"] = []
                try:
                    reply, tool_calls = await _voice_front_agent(
                        text, _relay_fn, _status_fn, _reply_fn, on_delta=_on_delta
                    )
                except Exception as retry_exc:
                    _log.error("[relay-voice] front agent retry failed: %s", retry_exc)
                    _err = "voice agent unavailable: rate limited — relaying as text"
                    await _send_json(ws, {"type": "error", "msg": _err})
                    relay_send_fn(text)
                    await _send_json(ws, {"type": "relay", "text": text})
                    await set_state("listening")
                    return
            else:
                _log.error("[relay-voice] front agent error: %s", exc)
                _err = "voice agent error — relaying as text"
                await _send_json(ws, {"type": "error", "msg": _err})
                relay_send_fn(text)
                await _send_json(ws, {"type": "relay", "text": text})
                await set_state("listening")
                return

        latency_ms = int((time.monotonic() - t0) * 1000)

        # Notify of relays
        for tc in tool_calls:
            if tc["name"] == "relay_to_session":
                await _send_json(
                    ws, {"type": "relay", "text": tc["input"].get("text", "")}
                )

        if not reply:
            _log_turn("agent", "", tool_calls=tool_calls, latency_ms=latency_ms)
            await set_state("listening")
            return

        # Send committed agent transcript — finalizes the streaming bubble on
        # the browser side.
        await _send_json(ws, {"type": "transcript", "role": "agent", "text": reply})
        _log_turn("agent", reply, tool_calls=tool_calls, latency_ms=latency_ms)

        if cancel_event.is_set():
            if etts["task"]:
                etts["task"].cancel()
            await set_state("listening")
            return

        await set_state("speaking")
        try:
            if etts["task"] is not None:
                # Early-TTS: first sentence already in flight; find remainder
                m = _SENTENCE_RE.search(reply)
                remainder = reply[m.end() :].strip() if m else ""
                first_audio = await etts["task"]
                if not cancel_event.is_set():
                    await _send_binary(ws, first_audio)
                if remainder and not cancel_event.is_set():
                    rest_audio = await _tts_bytes(remainder, el_key, voice_id)
                    if not cancel_event.is_set():
                        await _send_binary(ws, rest_audio)
            else:
                audio = await _tts_bytes(reply, el_key, voice_id)
                if not cancel_event.is_set():
                    await _send_binary(ws, audio)
            if not cancel_event.is_set():
                await _send_json(ws, {"type": "audio-done"})
        except Exception as exc:
            _log.error("[relay-voice] TTS error: %s", exc)
            await _send_json(ws, {"type": "error", "msg": "TTS unavailable"})

        await set_state("listening")

    async def _scribe_reader(scribe: "websockets.ClientConnection") -> None:
        try:
            async for msg in scribe:
                if isinstance(msg, str):
                    try:
                        data = json.loads(msg)
                    except ValueError:
                        continue
                    mt = data.get("message_type", "")
                    if (
                        mt == "committed_transcript"
                        and data.get("text", "").strip()
                    ):
                        t = data["text"].strip()
                        _log.info("[relay-voice] committed: %r", t[:80])
                        # Create task so reader continues while transcript is processed
                        asyncio.ensure_future(_handle_transcript(t))
                    elif mt == "partial_transcript" and data.get("text"):
                        await _send_json(
                            ws, {"type": "partial", "text": data["text"]}
                        )
                    elif data.get("error"):
                        _log.error("[relay-voice] scribe error: %s", data["error"])
        except Exception as exc:
            _log.error("[relay-voice] scribe reader exception: %s", exc, exc_info=True)

    async def _scribe_writer(scribe: "websockets.ClientConnection") -> None:
        try:
            while True:
                chunk = await audio_queue.get()
                if chunk is None:
                    break
                # Half-duplex: skip PCM while thinking/speaking
                if state != "listening":
                    continue
                try:
                    b64 = base64.b64encode(chunk).decode()
                    await scribe.send(json.dumps({
                        "message_type": "input_audio_chunk",
                        "audio_base_64": b64,
                        "sample_rate": 16000,
                    }))
                except Exception as exc:
                    _log.error("[relay-voice] scribe writer send failed: %s", exc)
                    break
        except Exception as exc:
            _log.error("[relay-voice] scribe writer exception: %s", exc, exc_info=True)

    async def _open_scribe() -> bool:
        nonlocal scribe_ws, scribe_read_task, scribe_write_task
        await _close_scribe()
        params = (
            "?model_id=scribe_v2_realtime"
            "&audio_format=pcm_16000"
            "&commit_strategy=vad"
            "&language_code=en"
        )
        from agent.dashboard import voice_vocabulary  # noqa: PLC0415 — after the path setup above
        params += "".join("&keyterms=" + quote(t) for t in voice_vocabulary.keyterms())
        _log.info("[relay-voice] opening Scribe connection url=%s", _EL_SCRIBE_BASE + params)
        try:
            scribe_ws = await websockets.connect(
                _EL_SCRIBE_BASE + params,
                additional_headers={"xi-api-key": el_key},
                open_timeout=10,
            )
            _log.info("[relay-voice] Scribe connected OK")
            scribe_read_task = asyncio.create_task(_scribe_reader(scribe_ws))
            scribe_write_task = asyncio.create_task(_scribe_writer(scribe_ws))
            return True
        except Exception as exc:
            _log.error("[relay-voice] scribe open failed: %s", exc, exc_info=True)
            return False

    async def _close_scribe() -> None:
        nonlocal scribe_ws, scribe_read_task, scribe_write_task
        if scribe_read_task:
            scribe_read_task.cancel()
            scribe_read_task = None
        if scribe_write_task:
            scribe_write_task.cancel()
            scribe_write_task = None
        if scribe_ws:
            try:
                await scribe_ws.close()
            except Exception:
                pass
            scribe_ws = None
        # Drain queue
        while not audio_queue.empty():
            try:
                audio_queue.get_nowait()
            except asyncio.QueueEmpty:
                break

    # Main receive loop
    _log.info("[relay-voice] session started, session_id=%s", session_id)
    try:
        while True:
            try:
                msg = await asyncio.wait_for(ws.receive(), timeout=120.0)
            except asyncio.TimeoutError:
                # Liveness ping — no-op; if scribe died reconnect on next start
                continue
            except (WebSocketDisconnect, RuntimeError):
                break
            except Exception as exc:
                _log.error("[relay-voice] receive error: %s", exc, exc_info=True)
                break

            mtype = msg.get("type")
            if mtype == "websocket.disconnect":
                break

            if mtype == "websocket.receive":
                raw_bytes = msg.get("bytes")
                raw_text = msg.get("text")

                if raw_bytes is not None:
                    # Binary: PCM audio frame from browser mic
                    if state == "listening":
                        try:
                            audio_queue.put_nowait(raw_bytes)
                        except asyncio.QueueFull:
                            _log.debug("[relay-voice] audio queue full, dropping frame len=%d", len(raw_bytes))
                    else:
                        _log.debug("[relay-voice] received audio frame but state=%s, dropping", state)

                elif raw_text:
                    try:
                        cmd = json.loads(raw_text)
                    except ValueError:
                        _log.warning("[relay-voice] non-JSON text received: %r", raw_text[:80])
                        continue
                    cmd_type = cmd.get("type")
                    _log.info("[relay-voice] cmd=%s state=%s", cmd_type, state)

                    if cmd_type == "start" and scribe_ws is None:
                        ok = await _open_scribe()
                        if ok:
                            await set_state("listening")
                        else:
                            await _send_json(
                                ws, {"type": "error", "msg": "STT connect failed"}
                            )

                    elif cmd_type == "stop":
                        cancel_event.set()
                        await _close_scribe()
                        await set_state("idle")
                        break

                    elif cmd_type == "cancel":
                        cancel_event.set()
                        if state == "speaking":
                            await set_state("listening")

    finally:
        await _close_scribe()
        _log.info("[relay-voice] session ended, session_id=%s", session_id)
