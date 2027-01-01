# @scry.entry
# id: code.voice-ask-title~22c39dbf
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:haiku", "haiku", "topic:ask-title", "ask-title", "scope:dashboard", "voice-ask-title", "ask_reflect", "add_to_reflect_ask"]
# summary: >
#   Haiku 4.5 writes a plain title of 3 to 6 words for each voice ask,
#   such as "SceneCraft standalone and rebuild". voice_page._create_job
#   starts it on a background thread when the ask is created, so the
#   ask is not slowed. The title is saved on the ask's job record as
#   "title". The Overseer's addendum confirmation reads that saved
#   title and never calls a model while the originator waits; an ask
#   with no title (Haiku failed, timed out or has not finished) is
#   named by its time instead. Every call is logged with its tokens and
#   cost to agent/runtime/state/voice-ask-title-log.jsonl. No weblab:
#   this is on for everyone.
#   Also: ask title, ask_topic removed, word picker removed, Haiku
#   title, added_confirmation title, "Added to the ask about", voice
#   ask naming, title_for, name_ask, voice-ask-title-log.jsonl.
# rationale: >
#   The word-picker heuristic named ask 915f8948 "I'm idea SceneCraft
#   standalone less" and the Overseer read that aloud. The originator
#   decided on 2026-12-21 that Haiku writes the title, with no weblab,
#   because a heuristic will not give reliably good titles.
# applies: >
#   changing how a voice ask is named, changing the title prompt,
#   showing an ask's title on a page or in a tool answer, debugging an
#   addendum confirmation that names the wrong ask
# seeded_questions:
#   - "Who writes the title of a voice ask?"
#   - "Why does the confirmation say 'your earlier ask from 1:38 AM'?"
#   - "Where is the ask title log?"
#   - "voice ask title Haiku timeout fallback"
# @scry.entry.end
"""Haiku-written titles for voice asks (no weblab; originator, 2026-12-21)."""
from __future__ import annotations

import json
import logging
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from agent.dashboard import voice_ask_subject as _subject
from agent.dashboard.voice_ask_router import LlmFn, _bounded
from agent.lib import push_summary as _ps

logger = logging.getLogger("reflect.voice")

TIMEOUT_S = 8.0       # runs in the background: nobody waits on it
MAX_TOKENS = 30
TEXT_CHARS = 1500     # characters of the ask Haiku reads
MAX_WORDS = 8         # a reply longer than this is not a title
MAX_CHARS = 70

SYSTEM = """You write the title of a request that a voice assistant sent to a coding agent. The title is read aloud later, as in "Added to the ask about <title>.", so it must make sense spoken.

Rules:
- 3 to 6 plain words that name what the request is about, such as: SceneCraft standalone and rebuild
- Keep proper nouns, product names and file or track names exactly as written.
- Drop filler words, hesitations, greetings and the request's frame ("the originator says", "can you", "I think").
- Name the subject, not the speaker. No verbs of speaking.
- Reply with the title words only: no quotes, no full stop, no preamble."""

_PREFIX = re.compile(
    r"^\s*the originator\s+(?:asks|says|wants|said|asked)\s*:\s*", re.I)
_HEX_ID = re.compile(r"\b(?=[0-9a-f]*\d)[0-9a-f]{8}\b", re.I)


@dataclass
class Title:
    text: str = ""            # "" when no usable title came back
    outcome: str = "ok"       # ok | timeout | error:<Type> | bad_reply | no_text
    duration_ms: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0


def log_path(root: Path) -> Path:
    env = os.environ.get("REFLECT_ASK_TITLE_LOG_FILE")
    if env:
        return Path(env)
    return root / "agent" / "runtime" / "state" / "voice-ask-title-log.jsonl"


def clean_title(raw) -> str:
    """The title in Haiku's reply, or "" when the reply is not one."""
    lines = [ln.strip() for ln in str(raw or "").strip().splitlines()
             if ln.strip()]
    if not lines:
        return ""
    line = lines[0]
    line = re.sub(r"^(?:title|topic)\s*:\s*", "", line, flags=re.I)
    line = line.strip(" \t\"'`*_#<>[]()").rstrip(".!?:;,")
    line = " ".join(_HEX_ID.sub("", line).split())
    if not line or len(line) > MAX_CHARS or len(line.split()) > MAX_WORDS:
        return ""
    if not any(c.isalpha() for c in line):
        return ""
    return line


def _log(root: Path, row: dict) -> None:
    try:
        p = log_path(root)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
    except OSError:
        pass


def title_for(text: str, *, root: Optional[Path] = None,
              ask_id: str = "", llm: Optional[LlmFn] = None) -> Title:
    """One Haiku call for the title of the ask ``text``. Never raises:
    a timeout, an error or an unusable reply gives an empty ``text``."""
    t = Title()
    # An already-answered check is named after what it checks, not after
    # the call's spoken lines it carries.
    body = _PREFIX.sub("", _ps.sanitize_for_haiku(
        _subject.checked_subject(text)))[:TEXT_CHARS]
    t0 = time.monotonic()
    if not body.strip():
        t.outcome = "no_text"
    else:
        try:
            raw, t_in, t_out = _bounded(
                llm or _ps.haiku, SYSTEM, f"<request>\n{body}\n</request>",
                TIMEOUT_S, MAX_TOKENS)
            t.tokens_in, t.tokens_out = int(t_in or 0), int(t_out or 0)
            t.text = clean_title(raw)
            if not t.text:
                t.outcome = "bad_reply"
        except TimeoutError:
            t.outcome = "timeout"
        except Exception as e:  # noqa: BLE001
            t.outcome = "error:" + type(e).__name__
    t.duration_ms = int((time.monotonic() - t0) * 1000)
    t.cost_usd = round(t.tokens_in * _ps.USD_PER_TOKEN_IN
                       + t.tokens_out * _ps.USD_PER_TOKEN_OUT, 6)
    if root is not None:
        _log(root, {
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "ask_id": ask_id, "model": _ps.MODEL, "title": t.text,
            "outcome": t.outcome, "duration_ms": t.duration_ms,
            "tokens_in": t.tokens_in, "tokens_out": t.tokens_out,
            "cost_usd": t.cost_usd})
    logger.info("voice ask title: ask=%s outcome=%s title=%r ms=%d",
                ask_id, t.outcome, t.text, t.duration_ms)
    return t
