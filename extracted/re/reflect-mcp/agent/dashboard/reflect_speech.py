# @scry.entry
# id: code.reflect-speech~d2a4f958
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:voice", "voice", "topic:spoken-reflect", "spoken-reflect", "topic:reflect-chat", "reflect-chat", "topic:tts", "tts", "topic:elevenlabs", "elevenlabs", "scope:dashboard", "dashboard"]
# summary: >
#   Reflect's replies read aloud on an Overseer call. A line sent to Reflect chat with via "voice" gets
#   one more instruction (SPOKEN_INSTRUCTION): end the reply with "SPOKEN:" and at most two plain
#   sentences. split_spoken() cuts that line off the reply, so the chat row never shows it, and returns
#   it as the turn's spoken text. A reply with no SPOKEN: line is not read aloud. speak() makes the MP3
#   in Reflect's voice (setting reflect_voice_id, default qVtAUsOVZH23NifAoDty) through the shared
#   tts_elevenlabs.tts_bytes, caches it by a hash of voice and text, and counts credits against a
#   per-call and per-day cap kept in reflect-speech-spend.jsonl. When the voice, the key, the cap or
#   ElevenLabs fails it raises SpeechUnavailable and the page shows "Reflect's voice is not
#   available" with the text row unchanged; no other voice is substituted. Also: SPOKEN line, spoken
#   form, read replies aloud, Reflect voice, qVtAUsOVZH23NifAoDty, reflect-speech cache, credit cap per
#   call, SpeechUnavailable, POST /voice/reflect/speak, voice.reflect_replies_aloud.
# rationale: >
#   The originator wants Reflect to speak its answer back during a call, in its own voice, with no
#   second model call to summarise it (design.spoken-reflect-on-calls~396ae004). This module keeps the
#   spoken-form rule, the cache and the credit cap out of reflect_chat.py.
# applies: >
#   changing how Reflect's replies are spoken, changing the SPOKEN line rule, raising the spoken-reply
#   credit cap, debugging "Reflect's voice is not available"
# seeded_questions:
#   - "How does Reflect speak its reply on a call?"
#   - "What is the SPOKEN: line?"
#   - "Where is the cap on Reflect's spoken replies?"
#   - "reflect-speech-spend.jsonl"
#   - "Why does Reflect's voice say it is not available?"
# @scry.entry.end
"""Reflect's replies read aloud (design.spoken-reflect-on-calls~396ae004)."""
from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from pathlib import Path
from typing import Awaitable, Callable, NamedTuple, Optional

_log = logging.getLogger(__name__)

DEFAULT_VOICE_ID = "qVtAUsOVZH23NifAoDty"
# The model Reflect's spoken replies render on: the voice was designed on Eleven v4 (originator, 2026-12-21,
# answer to question 1: "we definitely need to use V4, even if it's a little slower"). /relay keeps Turbo.
MODEL_ID = "eleven_v4"
# The stage direction put in front of every spoken render (originator, 2026-12-21T20:17Z, picked Clip B:
# "clib b - monotone"). The direction is sent to ElevenLabs and is part of the cache key; it is not part of
# the text the originator sees, and the credit cap counts only the reply's own characters.
STAGE_DIRECTION = "[monotone]"
VOICE_SETTING = "reflect_voice_id"
# A reply is read aloud only through a line that starts with this word.
SPOKEN_TAG = "SPOKEN:"
# Added to a line sent with via "voice".
SPOKEN_INSTRUCTION = (
    "\n\n[VOICE LINE] The originator spoke this on a call. After your answer, end your reply with one "
    "last line that starts with SPOKEN: and then at most two plain sentences, in words made to be "
    "heard: no Markdown, no URLs, no scry IDs, no file paths, no code and no tables. If you need to "
    "point at something, say \"the link is in the chat\". That line is read aloud in your voice and is "
    "not shown in the chat.")
MAX_SPOKEN_CHARS = 400
# The most a full (T2) reply speaks; reflect_speakable.cut() ends it with "The rest is in the chat."
MAX_FULL_CHARS = 1_900
ARMS = ("C", "T1", "T2", "T3")
# Credits are estimated at one per character (turbo is half that; the figure is unverified, so the cap
# errs on the safe side). The caps are the design's suggestion; the originator sets them. A full (T2)
# reply is up to 1,800 characters, so a call holds a few of them.
CREDITS_PER_CHAR = 1.0
CALL_CAP_CREDITS = 2_500
DAY_CAP_CREDITS = 6_000
CALL_WINDOW_S = 3 * 3600

_SPOKEN_RE = re.compile(r"(?:^|\n)[ \t]*\**" + re.escape(SPOKEN_TAG) + r"\**[ \t]*(.*?)\s*$", re.S)


class SpeechUnavailable(Exception):
    """The reply cannot be spoken now. ``reason`` is for the log, not for the originator."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _speakable():
    from agent.dashboard import reflect_speakable  # noqa: PLC0415
    return reflect_speakable


def with_instruction(text: str) -> str:
    return text + SPOKEN_INSTRUCTION


def strip_instruction(text: str) -> str:
    """The line as the originator said it (a rebuilt turn's logged text carries the instruction)."""
    return text[: -len(SPOKEN_INSTRUCTION)] if text.endswith(SPOKEN_INSTRUCTION) else text


def split_spoken(reply: str) -> tuple[str, str]:
    """(the reply without its SPOKEN: line, the spoken text). The spoken text is "" when the reply has
    no SPOKEN: line or the line is empty. Text after the tag is the spoken line, cut at 400 characters."""
    m = _SPOKEN_RE.search(reply or "")
    if not m:
        return reply or "", ""
    spoken = re.sub(r"\s+", " ", m.group(1)).strip()
    shown = (reply[: m.start()]).rstrip()
    return shown, spoken[:MAX_SPOKEN_CHARS]


def hide_partial(reply: str) -> str:
    """A reply still streaming may end in half a SPOKEN: tag; do not draw it."""
    for n in range(len(SPOKEN_TAG) - 1, 0, -1):
        if reply.endswith(SPOKEN_TAG[:n]) and (len(reply) == n or reply[-n - 1] == "\n"):
            return reply[:-n].rstrip()
    return reply


def view_fields(turn: dict) -> dict:
    """What a via-voice turn shows: the reply without its SPOKEN: line, and the spoken text once done."""
    if turn.get("via") != "voice":
        return {}
    shown, spoken = split_spoken(turn.get("reply") or "")
    if turn.get("status") != "done":
        return {"reply": hide_partial(shown), "spoken": ""}
    # What is spoken never holds a link, an ID, a path, code or a table (reflect_speakable.strip).
    return {"reply": shown, "spoken": _speakable().strip(spoken)}


# ---------------------------------------------------------------- policy

# Settings > Voice: "Chime when Reflect answers", on by default; saving the default clears the entry.
# It is separate from "Read Reflect's replies aloud" and "Acknowledged." (reflect_voice.py).
CHIME_ID = "voice.reflect_chime"
CHIME_OPTIONS = (("on", "On"), ("off", "Off"))


def chime_on(root: Path, email: Optional[str]) -> bool:
    from agent.dashboard import user_settings  # noqa: PLC0415
    return str(user_settings.get(root, email).get(CHIME_ID) or "").strip().lower() != "off"


def policy(root: Path, email: Optional[str]) -> dict:
    """What a call of this user does with Reflect's answers: the weblab arm (C, T1, T2, T3, or "off" for a
    user outside the weblab), whether replies are read aloud and whether the chime plays. The chime marks
    an answer that lands unread: only in T1 or T2, with "Read Reflect's replies aloud" off and the chime
    switch on. Arm T3 (clip only) is as silent as C after the clip. Arm C is silent (originator, 2026-12-21 19:14Z: "I don't want a chime on control")."""
    from agent.dashboard import reflect_voice  # noqa: PLC0415
    arm = reflect_voice.mode(email, root)
    arm = arm if arm in ARMS else "off"
    # T3 plays the Acknowledged clip and nothing after it: no spoken reply, whatever the switch says.
    replies = reflect_voice.replies_on(email, root) and arm != "T3"
    return {"arm": arm, "replies": replies,
            "chime": arm in ("T1", "T2") and not replies and chime_on(root, email)}


def reads_aloud(pol: dict) -> bool:
    """Whether Reflect's replies to spoken lines are read aloud under this policy (T1 or T2, switch on)."""
    return pol.get("arm") in ("T1", "T2") and bool(pol.get("replies"))


# ---------------------------------------------------------------- audio

def voice_id_for(root: Path, email: Optional[str]) -> str:
    from agent.dashboard import reflect_voice  # noqa: PLC0415
    return reflect_voice.voice_id(email, root)


def cache_dir(root: Path) -> Path:
    return root / "agent" / "runtime" / "state" / "reflect-speech"


def directed(text: str) -> str:
    """The text as sent to the TTS call: the reply with STAGE_DIRECTION in front."""
    return f"{STAGE_DIRECTION} {text}"


def cache_key(voice_id: str, text: str, model_id: str = MODEL_ID) -> str:
    """The cache key of a spoken render. ``text`` is the reply; the stage direction is part of the key,
    so a clip made before the direction existed is not served."""
    return hashlib.sha256(f"{model_id}\n{voice_id}\n{directed(text)}".encode("utf-8")).hexdigest()[:32]


def _spend_file(root: Path) -> Path:
    return root / "agent" / "runtime" / "state" / "reflect-speech-spend.jsonl"


def _spent_since(root: Path, since: float) -> float:
    total = 0.0
    try:
        for line in _spend_file(root).read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if float(row.get("t") or 0) >= since:
                total += float(row.get("credits") or 0)
    except OSError:
        return 0.0
    return total


def check_caps(root: Path, credits: float, now: Optional[float] = None) -> None:
    """Raise SpeechUnavailable when this reply would pass the per-call or per-day cap."""
    now = time.time() if now is None else now
    if _spent_since(root, now - CALL_WINDOW_S) + credits > CALL_CAP_CREDITS:
        raise SpeechUnavailable("call cap reached")
    if _spent_since(root, now - 86400) + credits > DAY_CAP_CREDITS:
        raise SpeechUnavailable("day cap reached")


def _log_spend(root: Path, credits: float, voice_id: str, chars: int, model_id: str = MODEL_ID,
               ms: int = 0) -> None:
    try:
        f = _spend_file(root)
        f.parent.mkdir(parents=True, exist_ok=True)
        with open(f, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": time.time(), "credits": credits, "voice": voice_id, "chars": chars,
                                    "model": model_id, "ms": ms}) + "\n")
    except OSError as exc:
        _log.warning("[reflect-speech] spend not logged: %s", exc)


def _el_key(root: Path) -> str:
    try:
        return (root / "agent" / "secrets" / "elevenlabs.api_key").read_text().strip()
    except OSError:
        return ""


class Spoken(NamedTuple):
    path: Path
    credits: float     # estimated credits this call used (0 when it came from the cache)
    chars: int
    cached: bool
    model: str = MODEL_ID
    ms: int = 0        # request to last byte (0 when it came from the cache)


async def speak(root: Path, text: str, voice_id: str, *,
                tts: Optional[Callable[..., Awaitable[bytes]]] = None,
                key_fn: Optional[Callable[[], str]] = None,
                max_chars: int = MAX_SPOKEN_CHARS) -> Spoken:
    """The MP3 for ``text`` in ``voice_id``: from the cache, or made now and cached.
    Raises SpeechUnavailable and makes no audio when there is no key, a cap is reached or ElevenLabs
    fails. Nothing is spoken in another voice."""
    text = (text or "").strip()[:max_chars]
    if not text:
        raise SpeechUnavailable("nothing to speak")
    path = cache_dir(root) / f"{cache_key(voice_id, text, MODEL_ID)}.mp3"
    if path.is_file() and path.stat().st_size > 0:
        return Spoken(path, 0.0, len(text), True)
    key = (key_fn or (lambda: _el_key(root)))()
    if not key:
        raise SpeechUnavailable("no ElevenLabs key")
    credits = len(text) * CREDITS_PER_CHAR
    check_caps(root, credits)
    t0 = time.monotonic()
    try:
        if tts is None:
            from agent.dashboard.tts_elevenlabs import tts_render  # noqa: PLC0415
            rendered = await tts_render(directed(text), key, voice_id, MODEL_ID)
            audio = rendered.audio
            if rendered.credits is not None:
                credits = rendered.credits   # what ElevenLabs billed, not the estimate
        else:
            audio = await tts(directed(text), key, voice_id, model_id=MODEL_ID)
    except Exception as exc:  # noqa: BLE001 - deleted voice, refused key, network
        raise SpeechUnavailable(f"ElevenLabs error: {str(exc)[:200]}") from exc
    ms = int((time.monotonic() - t0) * 1000)
    if not audio:
        raise SpeechUnavailable("ElevenLabs returned no audio")
    _log_spend(root, credits, voice_id, len(text), MODEL_ID, ms)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(audio)
    tmp.replace(path)
    return Spoken(path, credits, len(text), False, MODEL_ID, ms)


# ---------------------------------------------------------------- text per arm

_ADAPTED: dict = {}   # turn id and reply length -> the T2 text, so a replay does not call Haiku again


def text_for(arm: str, view: dict, llm: Optional[Callable] = None) -> dict:
    """What is spoken for a finished voice turn under ``arm``: {text, source, ...}. Blocking (T2 calls
    Haiku): run it in a thread. T1 speaks the SPOKEN: line; T2 speaks the Haiku voice-adapted rewrite of
    the whole written answer, or the stripped written answer when Haiku fails or is slow."""
    if arm == "T1":
        return {"text": view.get("spoken") or "", "source": "spoken-line", "reason": "", "ms": 0,
                "tokens_in": 0, "tokens_out": 0}
    key = (view.get("id"), len(view.get("reply") or ""))
    if key in _ADAPTED:
        return _ADAPTED[key]
    out = _speakable().adapt(view.get("reply") or "", llm=llm)
    if len(_ADAPTED) > 50:
        _ADAPTED.clear()
    _ADAPTED[key] = out
    return out


# ---------------------------------------------------------------- log

def log_reply(root: Path, row: dict) -> None:
    """One line per reply made or measured, in reflect-spoken-routing.jsonl beside the routing log."""
    from agent.dashboard import reflect_voice  # noqa: PLC0415
    reflect_voice.log_event(row, root)


def totals(root: Path) -> dict:
    """Per arm: replies, characters sent to TTS, credits, Haiku fallbacks and tokens, barge-ins and
    seconds played, from the log. A reader for the report; `python -m agent.dashboard.reflect_speech`."""
    from agent.dashboard import reflect_voice  # noqa: PLC0415
    out: dict = {}
    try:
        lines = (reflect_voice.state_dir(root) / reflect_voice.LOG_NAME).read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        arm = r.get("arm")
        if arm not in ARMS:
            continue
        t = out.setdefault(arm, {"replies": 0, "chars": 0, "credits": 0.0, "fallbacks": 0,
                                 "haiku_tokens_in": 0, "haiku_tokens_out": 0, "haiku_ms": 0,
                                 "played": 0, "barged": 0, "seconds": 0.0})
        if r.get("event") == "reply_audio":
            t["replies"] += 1
            t["chars"] += int(r.get("chars") or 0)
            t["credits"] += float(r.get("credits") or 0)
            t["fallbacks"] += 1 if r.get("source") == "fallback" else 0
            t["haiku_tokens_in"] += int(r.get("tokens_in") or 0)
            t["haiku_tokens_out"] += int(r.get("tokens_out") or 0)
            t["haiku_ms"] += int(r.get("haiku_ms") or 0)
        elif r.get("event") == "reply_played":
            t["played"] += 1
            t["barged"] += 1 if r.get("barged") else 0
            t["seconds"] += float(r.get("seconds") or 0)
    return out


if __name__ == "__main__":  # python -m agent.dashboard.reflect_speech
    from agent.lib.root import resolve_project_root
    print(json.dumps(totals(resolve_project_root()), indent=2))
