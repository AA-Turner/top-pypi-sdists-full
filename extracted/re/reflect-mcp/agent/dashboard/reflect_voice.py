# @scry.entry
# id: code.reflect-voice~615ad5b4
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:spoken-reflect", "spoken-reflect", "topic:voice", "voice", "topic:reflect-chat", "reflect-chat", "scope:dashboard", "dashboard", "kind:code", "code"]
# summary: >
#   Server side of saying "at reflect" on an Overseer call (weblab voice-spoken-reflect). mode(user)
#   gives the user's arm of the weblab: C (routes, nothing spoken), T1 (clip and brief reply), T2 (clip and
#   full reply), T3 (clip only, no reply spoken), or off for anyone without the inbox role. ack_on(user) and replies_on(user) read the two Settings > Voice
#   switches (voice.reflect_ack, voice.reflect_replies_aloud; both on by default). voice_id() is the
#   reflect_voice_id setting, default qVtAUsOVZH23NifAoDty. The "Acknowledged." clip is one mp3 per
#   voice id under agent/runtime/state/voice-audio/, made once by generate_ack() through the spend
#   guard and served by GET /voice/reflect/ack.mp3 (404 when it has not been made). POST
#   /voice/reflect/spoken-log appends the page's measurements to reflect-spoken-routing.jsonl. Run
#   `reflect secret exec XI_KEY=elevenlabs.api_key -- python -m agent.dashboard.reflect_voice` to make
#   the clip. Also: spoken reflect, at reflect, Acknowledged clip, reflect_voice_id, reflect-ack,
#   reflect-spoken-routing.jsonl, ack.mp3, voice-spoken-reflect, second voice.
# rationale: >
#   The page routes a spoken "at reflect" line; the server only holds the settings, the cached clip
#   and the log, so no model decides anything and a call never spends credits.
# applies: >
#   changing the Acknowledged clip, changing Reflect's voice id, reading the spoken routing log,
#   adding a setting that affects spoken @reflect
# seeded_questions:
#   - "Where is the Acknowledged clip stored?"
#   - "How do I regenerate the Acknowledged clip?"
#   - "Where is reflect_voice_id set?"
#   - "reflect-spoken-routing.jsonl"
# @scry.entry.end
"""Spoken "at reflect" on calls: the weblab, two settings, the clip and the log."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable, Optional

from fastapi import Request

FLAG = "voice-spoken-reflect"
ACK_ID = "voice.reflect_ack"
REPLIES_ID = "voice.reflect_replies_aloud"
VOICE_SETTING = "reflect_voice_id"
DEFAULT_VOICE_ID = "qVtAUsOVZH23NifAoDty"
ACK_TEXT = "Acknowledged."
# Credits: ElevenLabs bills per character; the clip is 13 characters. The
# estimate is the most the call can cost.
ACK_ESTIMATE_CREDITS = 100
LOG_NAME = "reflect-spoken-routing.jsonl"
MAX_LOG_BYTES = 4_000

# A line the page routed to Reflect stays "open" for its call until the
# next line or this long. While it is open the ask tools make nothing.
ROUTED_TTL_S = 60.0
ROUTED_REFUSAL = (
    "No ask was made: the originator's last line was addressed to reflect "
    "(at reflect) and went to reflect chat, not to you. Say nothing: call "
    "skip_turn.")
_routed: dict[str, float] = {}


def set_routed(session_id: str, on: bool, now: Optional[float] = None) -> None:
    """Note that the page routed a line of this call to Reflect (on) or that a
    later line ended it (off)."""
    sid = str(session_id or "").strip()
    if not sid:
        return
    if on:
        _routed[sid] = time.time() if now is None else now
    else:
        _routed.pop(sid, None)


def routed_open(session_id: str, now: Optional[float] = None) -> bool:
    """Whether the call's latest line went to Reflect, so no ask may be made
    from it. A mark older than ROUTED_TTL_S counts as closed."""
    at = _routed.get(str(session_id or "").strip())
    if at is None:
        return False
    if (time.time() if now is None else now) - at > ROUTED_TTL_S:
        _routed.pop(str(session_id).strip(), None)
        return False
    return True


def refuse_ask(session_id: str, tool: str, root: Optional[Path] = None) -> Optional[dict]:
    """The answer for an ask tool called while a routed line is open, or None.
    Logs the refusal."""
    if not routed_open(session_id):
        return None
    log_event({"event": "ask_refused", "tool": tool, "voice_session_id": str(session_id)}, root)
    return {"routed_to_reflect": True, "reason": ROUTED_REFUSAL}


def _root() -> Path:
    from agent.dashboard.core.paths import PATHS  # noqa: PLC0415
    return Path(PATHS.root)


def _is_originator(user: str) -> bool:
    """The inbox role is the originator's (voice_audio uses it the same way)."""
    from agent.dashboard.core.paths import PATHS  # noqa: PLC0415
    from agent.lib import users as _users  # noqa: PLC0415
    try:
        return bool(_users.has_role(user, "inbox", users_file=PATHS.secrets / "users.yaml"))
    except Exception:  # noqa: BLE001 — an unreadable users.yaml routes nothing
        return False


def mode(user: Optional[str], root: Optional[Path] = None) -> str:
    """The arm of weblab voice-spoken-reflect for this user: "C", "T1", "T2" or "T3".

    "off" for a user who does not have the originator's inbox role: the
    weblab is the originator's alone, whatever its overrides say. A call with no
    login ("local") counts as the originator's.
    """
    from agent.dashboard import weblab  # noqa: PLC0415
    who = None if user in (None, "", "local") else user
    if who is not None and not _is_originator(who):
        return "off"
    try:
        t = weblab.treatment(root or _root(), who, FLAG)
    except Exception:  # noqa: BLE001 — a broken overrides file leaves the control arm
        return "C"
    return t if t in ("T1", "T2", "T3") else "C"


def _saved(user: Optional[str], key: str, root: Optional[Path] = None) -> Any:
    from agent.dashboard import user_settings  # noqa: PLC0415
    return user_settings.get(root or _root(), user).get(key)


def ack_on(user: Optional[str], root: Optional[Path] = None) -> bool:
    """Whether "Acknowledged." plays when a line goes to Reflect (on unless set off)."""
    return _saved(user, ACK_ID, root) != "off"


def replies_on(user: Optional[str], root: Optional[Path] = None) -> bool:
    """Whether Reflect's replies to spoken lines are read aloud (on unless set off)."""
    return _saved(user, REPLIES_ID, root) != "off"


def voice_id(user: Optional[str] = None, root: Optional[Path] = None) -> str:
    v = _saved(user, VOICE_SETTING, root)
    return v.strip() if isinstance(v, str) and v.strip() else DEFAULT_VOICE_ID


def state_dir(root: Optional[Path] = None) -> Path:
    return (root or _root()) / "agent" / "runtime" / "state"


def ack_path(vid: str, root: Optional[Path] = None) -> Path:
    """The cached clip for this voice. The name carries reflect_speech.cache_key (model, voice, stage
    direction, text), so a change to Reflect's model or direction names a new file and the old clip is
    never served."""
    from agent.dashboard import reflect_speech  # noqa: PLC0415
    safe = "".join(c for c in vid if c.isalnum())[:64] or "default"
    key = reflect_speech.cache_key(vid, ACK_TEXT, reflect_speech.MODEL_ID)[:12]
    return state_dir(root) / "voice-audio" / f"reflect-ack-{safe}-{key}.mp3"


def log_event(rec: dict, root: Optional[Path] = None) -> None:
    """Append one measurement line; never raises."""
    try:
        path = state_dir(root) / LOG_NAME
        path.parent.mkdir(parents=True, exist_ok=True)
        line = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **rec}
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, ensure_ascii=False)[:MAX_LOG_BYTES] + "\n")
    except OSError:
        pass


def generate_ack(el_key: str, *, vid: Optional[str] = None, force: bool = False,
                 root: Optional[Path] = None, tts: Optional[Callable[..., bytes]] = None) -> Path:
    """Make the clip once for this voice, through the spend guard. Returns its path.

    Raises agent.lib.spend_guard.SpendRefused when the guard refuses.
    """
    import asyncio  # noqa: PLC0415
    from agent.dashboard import reflect_speech  # noqa: PLC0415
    from agent.lib import spend_guard  # noqa: PLC0415
    vid = vid or voice_id(None, root)
    path = ack_path(vid, root)
    if path.exists() and not force:
        return path
    grant = spend_guard.authorize("elevenlabs", ACK_ESTIMATE_CREDITS,
                                  what="reflect Acknowledged clip", root=root)
    # The same model and stage direction as Reflect's spoken replies (reflect_speech.speak), so the clip
    # sounds like the rest of Reflect's voice and a change there reaches this clip.
    text = reflect_speech.directed(ACK_TEXT)
    credits = float(len(ACK_TEXT))
    if tts is None:
        from agent.dashboard.tts_elevenlabs import tts_render  # noqa: PLC0415
        rendered = asyncio.run(tts_render(text, el_key, vid, reflect_speech.MODEL_ID))
        audio = rendered.audio
        if rendered.credits is not None:
            credits = rendered.credits   # what ElevenLabs billed
    else:
        audio = tts(text, el_key, vid, model_id=reflect_speech.MODEL_ID)
    if not audio:
        raise RuntimeError("ElevenLabs returned no audio")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(audio)
    os.replace(tmp, path)
    safe = "".join(c for c in vid if c.isalnum())[:64] or "default"
    for old in path.parent.glob(f"reflect-ack-{safe}*.mp3"):
        if old != path:
            old.unlink(missing_ok=True)   # a clip made on an earlier model or direction
    spend_guard.settle(grant.call_id, credits)
    return path


def register_routes(app, authed_fn: Callable, denied_fn: Callable, *, user_fn: Callable[[Request], str]) -> None:
    """GET /voice/reflect/ack.mp3, POST /voice/reflect/routed, POST /voice/reflect/spoken-log."""
    from fastapi.responses import FileResponse, JSONResponse, Response  # noqa: PLC0415

    @app.get("/voice/reflect/ack.mp3")
    async def reflect_ack_clip(request: Request):
        """The cached "Acknowledged." clip in Reflect's voice; 404 until it has been made."""
        if not authed_fn(request):
            return denied_fn(request)
        path = ack_path(voice_id(user_fn(request)))
        if not path.is_file():
            log_event({"event": "ack_missing", "voice_id": voice_id(user_fn(request))})
            return Response(status_code=404)
        return FileResponse(path, media_type="audio/mpeg",
                            headers={"Cache-Control": "private, max-age=3600"})

    @app.post("/voice/reflect/routed")
    async def reflect_routed(request: Request):
        """The page says a line of its call went to Reflect (on) or ended
        (off): {voice_session_id, on}. While on, the call's ask tools make no ask."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = None
        if not isinstance(body, dict) or not isinstance(body.get("voice_session_id"), str):
            return JSONResponse({"error": "voice_session_id required"}, status_code=400)
        set_routed(body["voice_session_id"], body.get("on") is True)
        return JSONResponse({"ok": True})

    @app.post("/voice/reflect/spoken-log")
    async def reflect_spoken_log(request: Request):
        """One measurement from the page (match, mute to first audio, leak)."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = None
        if not isinstance(body, dict):
            return JSONResponse({"error": "object required"}, status_code=400)
        keep = {k: v for k, v in body.items()
                if isinstance(k, str) and len(k) <= 40
                and isinstance(v, (str, int, float, bool, type(None)))}
        if "text" in keep and isinstance(keep["text"], str):
            keep["text"] = keep["text"][:300]
        log_event(keep)
        return JSONResponse({"ok": True})


def main(argv: Optional[list[str]] = None) -> int:
    """Make the clip: `reflect secret exec XI_KEY=elevenlabs.api_key -- python -m agent.dashboard.reflect_voice [--force]`."""
    argv = list(sys.argv[1:] if argv is None else argv)
    key = os.environ.get("XI_KEY", "")
    if not key:
        print("XI_KEY is not set", file=sys.stderr)
        return 2
    try:
        path = generate_ack(key, force="--force" in argv)
    except Exception as exc:  # noqa: BLE001
        print(f"clip not made: {exc}", file=sys.stderr)
        return 1
    print(f"clip: {path} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
