# @scry.entry
# id: code.voice-prewarm~e9032ee9
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:voice-connect-latency"
#   - "voice-connect-latency"
#   - "topic:voice-provider"
#   - "elevenlabs"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   What the dashboard does ahead of a tap on Start a call, so the
#   /voice connect request has little left to do. TokenStash keeps one
#   connect info (the provider's conversation token) per user, fetched
#   when the page loads or comes back into view: take() hands it out
#   once, and only while it is at most TOKEN_FRESH_S (600 s) old;
#   wants() says when a new one should be fetched (none held, or older
#   than TOKEN_REFILL_S, 300 s). An ElevenLabs conversation token is
#   valid for 900 s (its exp minus nbf, read 2026-12-17; ElevenLabs'
#   docs give 15 minutes for signed URLs and no figure for the token).
#   kick(user, work) runs the fetch in a thread, one at a time per user.
#   enable() turns the ahead-of-tap work on; only reflect-dash's main()
#   calls it, so a test client or an imported app never calls the
#   provider by itself. log_connect() writes one timing line per
#   connect to the journal. Also: prefetch token, prewarm, warm connect,
#   first voice connect latency, token lifetime 15 minutes, one-use
#   token, voice connect timing log, upkeep_ms prepare_ms token_ms.
# rationale: >
#   The originator found the first /voice connect slow (5 to 10 s). The
#   token request is the one provider call a connect cannot skip; made
#   ahead of the tap, the connect request needs no provider call at all.
# applies: >
#   changing how /voice gets its token, changing what a /voice connect
#   waits for, reading the voice connect timing line in the journal,
#   deciding whether a prefetched token may still be used
# seeded_questions:
#   - "How long is an ElevenLabs conversation token valid?"
#   - "Where is the /voice token fetched ahead of the tap?"
#   - "Why did a test not call ElevenLabs at page load?"
#   - "voice connect timing log line"
#   - "token stash fresh refill"
# @scry.entry.end
"""Ahead-of-tap work for /voice: a token held ready, and the timing log."""
from __future__ import annotations

import logging
import threading
import time
from typing import Callable, Optional

_log = logging.getLogger(__name__)
# Module INFO lines do not reach the journal (only uvicorn's loggers
# have a handler there), so the timing line goes through uvicorn's.
_journal = logging.getLogger("uvicorn.error")

# A token is handed out only while it is at most this old. ElevenLabs'
# token is valid for 900 s; the page uses it within a second or two.
TOKEN_FRESH_S = 600.0
# A held token older than this is replaced when a page asks.
TOKEN_REFILL_S = 300.0

_enabled = False


def enable() -> None:
    """Turn the ahead-of-tap work on (reflect-dash's main() only)."""
    global _enabled  # noqa: PLW0603
    _enabled = True


def enabled() -> bool:
    return _enabled


class TokenStash:
    """One connect info per user, fetched ahead of the tap."""

    def __init__(self, now: Callable[[], float] = time.monotonic) -> None:
        self._now = now
        self._lock = threading.Lock()
        self._held: dict[str, dict] = {}
        self._running: set[str] = set()

    def put(self, user: str, agent_id: str, info: dict) -> None:
        with self._lock:
            self._held[user] = {"agent_id": agent_id, "info": info,
                                "at": self._now()}

    def take(self, user: str, agent_id: str) -> Optional[dict]:
        """The user's held connect info, once. None when there is none,
        it is for another agent, or it is older than TOKEN_FRESH_S; a
        held one is dropped either way."""
        with self._lock:
            held = self._held.pop(user, None)
            if not held or held["agent_id"] != agent_id:
                return None
            if self._now() - held["at"] > TOKEN_FRESH_S:
                return None
            return held["info"]

    def drop(self, user: str) -> None:
        with self._lock:
            self._held.pop(user, None)

    def wants(self, user: str) -> bool:
        """True when nothing is held for the user, or what is held is
        older than TOKEN_REFILL_S."""
        with self._lock:
            held = self._held.get(user)
            return not held or self._now() - held["at"] > TOKEN_REFILL_S

    def kick(self, user: str,
             work: Callable[[], Optional[tuple[str, dict]]]) -> bool:
        """Fetch a connect info for the user in a thread. ``work``
        returns (agent_id, info), or None when there is nothing to
        hold. Does nothing, and returns False, when the ahead-of-tap
        work is off, a fresh enough one is held, or a fetch for the
        user is already running."""
        if not _enabled or not self.wants(user):
            return False
        with self._lock:
            if user in self._running:
                return False
            self._running.add(user)

        def run() -> None:
            try:
                got = work()
                if got:
                    self.put(user, got[0], got[1])
            except Exception as exc:  # noqa: BLE001
                _log.warning("voice_prewarm: fetch ahead of the tap failed: %s",
                             exc)
            finally:
                with self._lock:
                    self._running.discard(user)

        threading.Thread(target=run, daemon=True,
                         name="voice-prewarm").start()
        return True


def log_connect(timing: dict, session_id: str = "") -> None:
    """One line per connect request: where the server's time went."""
    parts = " ".join(f"{k}={v}" for k, v in timing.items())
    _journal.info("voice connect timing: %s session=%s", parts,
                  session_id or "-")
