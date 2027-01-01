# @scry.entry
# id: code.voice-scribe-token~f17855bb
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:scribe", "scribe", "topic:spend-guard", "spend-guard", "topic:multi-pane", "multi-pane", "scope:dashboard", "dashboard", "topic:secrets", "secrets"]
# summary: >
#   The server half of phone live words (unit LW1, weblab
#   voice-multi-pane): POST /voice/scribe/token mints a single-use token for
#   ElevenLabs realtime Scribe and hands only the token to the page; the API
#   key (secret elevenlabs.api_key) is read here and never sent out, logged
#   or put in an error. Each token that opens a new block of BLOCK_SECONDS
#   (600 s, charged at USD_PER_HOUR 0.50 an audio hour, above the vendor's
#   about 0.39) is authorized through the spend guard under provider
#   elevenlabs-scribe, with an identity whose wake is the UTC day, so the
#   cap of 5 US dollars in agent/runtime/spend-caps.yaml is a cap per day
#   (the originator's answer fk, 2026-12-23). A second token inside a block
#   already paid for (a mute and unmute, a reconnect) is free, because the
#   user streams at most one block's audio in that time. A refusal is a
#   typed result (not_in_weblab, over_cap, no_key, upstream) and a
#   non-weblab user gets 404, as the other voice-multi-pane routes do.
#   Also: scribe token, single-use token, realtime_scribe, elevenlabs-scribe,
#   five dollars a day, daily cap, spend guard identity, BLOCK_SECONDS,
#   mint_token, ScribeRefused, API key never sent to the page.
# rationale: >
#   The page streams the microphone to Scribe directly, so it needs a
#   credential; a single-use token lets the page connect without ever
#   holding the account's key, and charging per block makes the daily cap
#   an enforced limit without trusting the page's own report of usage.
# applies: >
#   changing how Scribe tokens are minted, changing the daily cap, adding
#   another user to the live words weblab, debugging live words that stop
#   after a refusal, checking that the key stays on the box
# seeded_questions:
#   - "How is the Scribe API key kept off the page?"
#   - "Where is the five dollars a day Scribe cap enforced?"
#   - "Why is a second Scribe token inside ten minutes free?"
#   - "POST /voice/scribe/token responses"
#   - "elevenlabs-scribe spend guard provider"
# @scry.entry.end
"""Scribe tokens for phone live words: the key stays here, the page gets
a single-use token, and the day's spend is capped by the spend guard."""
from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from agent.dashboard import voice_vocabulary
from agent.lib import spend_guard

PROVIDER = "elevenlabs-scribe"
TOKEN_URL = "https://api.elevenlabs.io/v1/single-use-token/realtime_scribe"
KEY_FILE = ("agent", "secrets", "elevenlabs.api_key")
# One token pays for this much wall time. A tap streams at most that much
# audio in it, so the charge below is an upper bound on what it can cost.
BLOCK_SECONDS = 600
# What the dashboard charges for an audio hour. The vendor's price is about
# 0.39 (sources of 0.22 to 0.39 disagree; unverified), so this is above it.
USD_PER_HOUR = 0.50
TIMEOUT_S = 15

_lock = threading.Lock()
_paid_until: dict[str, float] = {}   # user -> end of the block already paid


class ScribeRefused(Exception):
    """No token. ``reason`` is one of REASONS; ``message`` is safe to show."""

    def __init__(self, reason: str, message: str):
        super().__init__(message)
        self.reason = reason
        self.message = message


REASONS = ("over_cap", "no_key", "upstream", "spend_guard")


def block_cost() -> float:
    return round(BLOCK_SECONDS / 3600.0 * USD_PER_HOUR, 6)


def day_identity(now: float | None = None) -> dict:
    """Counted as one wake per UTC day, so the cap is per day."""
    day = datetime.fromtimestamp(now if now is not None else time.time(),
                                 timezone.utc).strftime("%Y-%m-%d")
    return {"track": "dashboard", "instance": 0, "wake": f"scribe-{day}"}


def _read_key(root: Path) -> str:
    try:
        return (root.joinpath(*KEY_FILE)).read_text().strip()
    except OSError:
        return ""


def _fetch_token(key: str) -> str:
    """Ask ElevenLabs for a single-use realtime Scribe token. The error
    text never holds the key."""
    req = urllib.request.Request(
        TOKEN_URL, data=b"", method="POST",
        headers={"xi-api-key": key, "User-Agent": "reflect-voice-scribe/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise ScribeRefused("upstream", f"ElevenLabs answered HTTP {e.code}")
    except Exception as e:  # noqa: BLE001 — network, JSON
        raise ScribeRefused("upstream", f"token request failed: {type(e).__name__}")
    token = data.get("token") if isinstance(data, dict) else None
    if not isinstance(token, str) or not token:
        raise ScribeRefused("upstream", "ElevenLabs sent no token")
    return token


def mint_token(root: str | Path, user: str, *, now: float | None = None,
               fetch=None) -> dict:
    """A token for ``user``, charging a new block when the last one is
    over. Returns {token, block_seconds, charged, keyterms}; raises
    ScribeRefused.
    ``fetch(key)`` replaces the ElevenLabs call (tests)."""
    root = Path(root)
    t = now if now is not None else time.time()
    key = _read_key(root)
    if not key:
        raise ScribeRefused("no_key", "no Scribe key on this box")
    with _lock:
        grant = None
        if _paid_until.get(user, 0.0) <= t:
            try:
                grant = spend_guard.authorize(
                    PROVIDER, block_cost(), what=f"scribe block for {user}",
                    root=root, identity=day_identity(t))
            except spend_guard.SpendRefused as e:
                if e.reason == "over_cap":
                    raise ScribeRefused(
                        "over_cap", "the day's Scribe cap is reached")
                raise ScribeRefused("spend_guard", f"spend guard: {e.reason}")
            _paid_until[user] = t + BLOCK_SECONDS
        try:
            token = (fetch or _fetch_token)(key)
        except ScribeRefused:
            # Nothing streamed: the block just charged is given back.
            if grant is not None:
                _paid_until.pop(user, None)
                spend_guard.settle(grant.call_id, 0, note="no token issued",
                                   root=root)
            raise
    charged = block_cost() if grant is not None else 0.0
    return {"token": token, "block_seconds": BLOCK_SECONDS, "charged": charged,
            "keyterms": voice_vocabulary.keyterms()}
