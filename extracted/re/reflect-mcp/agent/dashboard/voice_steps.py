# @scry.entry
# id: code.voice-tool-steps~43ecf715
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:overseer-chat", "overseer-chat",
#        "topic:tool-steps", "tool-steps", "topic:secrets", "secrets",
#        "topic:logging", "logging", "scope:dashboard", "dashboard"]
# summary: >
#   What the Overseer's server tools were given and whether each worked
#   (question 1044). recording(app, ...) wraps every POST /voice/tools/*
#   route so a call writes a server_tool_call row to the voice turn log
#   (arguments with secrets left out) and is kept for the calling page,
#   which takes it with GET /voice/steps/pending and draws it in the
#   "N steps" line under the Overseer's reply. clean_args and clean_steps
#   are the one place secrets are taken out of a step. Also: tool steps,
#   server tool arguments, server_tool_call, redact arguments, voice log,
#   steps pending, outcome, failed step, left out.
# rationale: >
#   A server tool's only trace on the page is its name. Without this the
#   chat cannot say what the Overseer looked up, and the voice log holds
#   no arguments for server tools.
# applies: >
#   changing what the voice log records for a server tool, adding a
#   /voice/tools route, changing the Overseer chat's step lines, debugging
#   a step with no arguments, redacting tool arguments
# seeded_questions:
#   - "Where do server tool arguments go in the voice log?"
#   - "How does the Overseer chat get a server tool's arguments?"
#   - "server_tool_call voice-turns redaction"
#   - "How are secrets left out of tool steps?"
# @scry.entry.end
"""The Overseer's tool steps: what a server tool was given and whether it
worked, with secrets left out."""
from __future__ import annotations

import functools
import json
import logging
import re
import threading
import time
from collections import OrderedDict, deque
from typing import Any, Callable

# FastAPI resolves a wrapped route's "Request" annotation in this module.
from fastapi import Request

_log = logging.getLogger(__name__)

LEFT_OUT = "[left out]"
# Argument names whose value is never kept, whatever it looks like.
_SECRET_KEY = re.compile(
    r"secret|passw(or)?d|passphrase|token|api[_-]?key|authorization|cookie|private[_-]?key",
    re.IGNORECASE)
# Credentials recognised by their shape, for one that was never dropped
# into agent/secrets/ (a key read aloud or pasted into an ask).
_SECRET_SHAPE = re.compile(
    r"\b(?:sk|rk|pk)[-_](?:live[-_]|test[-_]|proj[-_]|ant[-_])?[A-Za-z0-9_-]{16,}"
    r"|\b(?:ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{20,}"
    r"|\b(?:xox[abprs])-[A-Za-z0-9-]{10,}"
    r"|\bAIza[A-Za-z0-9_-]{30,}"
    r"|\bAKIA[0-9A-Z]{16}\b"
    r"|\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
    r"|(?<=Bearer )[A-Za-z0-9._~+/=-]{16,}")
# Not the originator's arguments: the provider's id of the call.
_DROPPED = ("conversation_id",)
# What the chat keeps of one value; the log keeps it whole.
SHOWN_CHARS = 300
_REASON_CHARS = 200
_PER_SESSION = 40
_SESSIONS = 20

_lock = threading.Lock()
_pending: "OrderedDict[str, deque]" = OrderedDict()


def _redact_text(text: str) -> str:
    try:
        from agent.lib import secret_redact  # noqa: PLC0415
        text = secret_redact.redact(text)[0]
    except Exception as exc:  # noqa: BLE001 — never show what was not checked
        _log.error("voice_steps: redaction failed: %s", type(exc).__name__)
        return LEFT_OUT
    return _SECRET_SHAPE.sub(LEFT_OUT, text)


def _clean(value: Any, limit: int, depth: int = 0) -> Any:
    if isinstance(value, str):
        out = _redact_text(value)
        return out if not limit or len(out) <= limit else out[:limit] + "..."
    if isinstance(value, (bool, int, float)) or value is None:
        return value
    if depth >= 4:
        return "..."
    if isinstance(value, dict):
        return {str(k)[:80]: LEFT_OUT if _SECRET_KEY.search(str(k))
                else _clean(v, limit, depth + 1) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v, limit, depth + 1) for v in value[:50]]
    return _clean(str(value), limit, depth)


def clean_args(args: Any, limit: int = 0) -> dict:
    """A tool's arguments with secrets left out; ``limit`` cuts each
    string (0 keeps it whole)."""
    if not isinstance(args, dict):
        return {}
    return _clean({k: v for k, v in args.items() if k not in _DROPPED}, limit)


def failure(status: int, body: Any) -> str:
    """Why the call failed, "" when it did not. A question back to the
    originator (ask_first) is not a failure."""
    body = body if isinstance(body, dict) else {}
    refused = body.get("added") is False and not body.get("ask_first")
    if status < 400 and not body.get("error") and body.get("ok") is not False \
            and not refused:
        return ""
    for key in ("reason", "text", "error"):
        said = body.get(key)
        if isinstance(said, str) and said.strip():
            return _clean(" ".join(said.split()), _REASON_CHARS)
    return f"the server answered {status}" if status >= 400 else "refused"


def step(name: str, args: Any, error: str = "") -> dict:
    """One step as the chat keeps it."""
    out = {"name": str(name)[:60], "args": clean_args(args, SHOWN_CHARS),
           "ok": not error}
    if error:
        out["error"] = _clean(error, _REASON_CHARS)
    return out


def clean_steps(steps: Any) -> list[dict]:
    """The steps a page sends to be recorded, secrets left out again."""
    if not isinstance(steps, list):
        return []
    out = []
    for s in steps[:_PER_SESSION]:
        if not isinstance(s, dict) or not isinstance(s.get("name"), str):
            continue
        error = str(s.get("error") or "") or ("" if s.get("ok") is not False
                                              else "failed")
        out.append(step(s["name"], s.get("args"), error))
    return out


def log_call(name: str, args: Any, error: str, conv: str, ms: int) -> None:
    """One server_tool_call row in the voice turn log."""
    from agent.dashboard import voice_turn_log  # noqa: PLC0415
    row = {"kind": "server_tool_call", "t": int(time.time() * 1000),
           "conv": conv, "tool": str(name), "arguments": clean_args(args),
           "is_error": bool(error), "ms": ms}
    if error:
        row["error"] = error
    voice_turn_log.append_events([row])


def keep(session_id: str, item: dict) -> None:
    """Hold a step for the page of this voice session to take."""
    if not session_id:
        return
    with _lock:
        queue = _pending.pop(session_id, None)
        if queue is None:
            queue = deque(maxlen=_PER_SESSION)
        _pending[session_id] = queue
        while len(_pending) > _SESSIONS:
            _pending.popitem(last=False)
        queue.append(item)


def take(session_id: str) -> list[dict]:
    """The steps kept for a voice session, each handed over once."""
    with _lock:
        return list(_pending.pop(session_id, ()))


def note(rec: dict, name: str, args: Any, status: int, body: Any,
         ms: int = 0) -> None:
    """A server tool answered: log it and keep it for the page. Never
    raises: the tool's answer goes back whatever happens here."""
    try:
        error = failure(status, body)
        log_call(name, args, error, str(args.get("conversation_id") or "")
                 if isinstance(args, dict) else "", ms)
        keep(str(rec.get("id") or ""), step(name, args, error))
    except Exception as exc:  # noqa: BLE001
        _log.warning("voice_steps: %s not recorded: %s", name, type(exc).__name__)


def _answer(response: Any) -> tuple[int, Any]:
    if isinstance(response, dict):
        return 200, response
    status = int(getattr(response, "status_code", 200))
    try:
        return status, json.loads(response.body)
    except (AttributeError, ValueError):
        return status, None


class _Recording:
    """An app whose ``post`` routes under /voice/tools/ record each call
    that the route marked with ``request.state.voice_tool_call``."""

    def __init__(self, app: Any) -> None:
        self._app = app

    def __getattr__(self, name: str) -> Any:
        return getattr(self._app, name)

    def post(self, path: str, *args: Any, **kwargs: Any) -> Callable:
        register = self._app.post(path, *args, **kwargs)
        if not path.startswith("/voice/tools/"):
            return register
        tool = path.rsplit("/", 1)[-1]

        def decorate(handler: Callable) -> Callable:
            @functools.wraps(handler)
            async def recorded(request: Request):
                started = time.monotonic()
                response = await handler(request)
                call = getattr(request.state, "voice_tool_call", None)
                if call is not None:
                    import asyncio  # noqa: PLC0415
                    ms = int((time.monotonic() - started) * 1000)
                    await asyncio.to_thread(
                        note, call[0], tool, call[1], *_answer(response), ms)
                return response
            register(recorded)
            return handler
        return decorate


def recording(app: Any) -> Any:
    """``app``, recording the calls of the tool routes added through it."""
    return _Recording(app)
