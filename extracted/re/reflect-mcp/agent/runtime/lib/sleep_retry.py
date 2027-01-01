# @scry.entry
# id: code.sleep-retry-followup-turn~c59071c6
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:sleep-retry"
#   - "sleep-retry"
#   - "topic:non-claude-models"
#   - "non-claude-models"
#   - "topic:wake-loop"
#   - "wake-loop"
#   - "scope:runtime"
#   - "runtime"
#   - "openrouter"
# summary: >
#   When a wake's model ends its turn without calling sleep, the wake
#   sends one follow-up turn in the same session telling it to finish and
#   call sleep. If it still does not, the wake ends as failed with the
#   reason "no sleep call after follow-up turn". The follow-up reaches the
#   CLI through a prompt stream that stays open after the briefing; it
#   is only held open for non-Claude models (or a track with
#   `sleep_retry: true` in config.yaml), so Claude wakes close the stream
#   as before. Also: sleep retry, follow-up turn, end_turn without sleep,
#   gpt-4o wake, OpenRouter wake, FollowUpChannel, decide_on_result,
#   retry_enabled, SLEEP_RETRY_NOTE, sleep_retry config key. SleepWatch
#   holds what the loop knows about sleep calls: the wake ends only on a
#   successful sleep result, so a refused or failed call (open work, bad
#   argument) leaves the wake running with no clean-sleep mark and no
#   next_wake_in_seconds. Also: refused sleep, is_error, ends_wake.
# rationale: >
#   gpt-4o and gpt-4o-mini ended their turn asking "would you like me to
#   do anything?" on 2026-12-15, so the wake was lost without a record.
#   A single retry turn gives a model that forgot the contract a second
#   chance, and a second miss is recorded as a failure.
# applies: >
#   changing how a wake ends, adding a model family to wakes, debugging a
#   wake that ended without sleep, editing _as_stream
# seeded_questions:
#   - "What happens when a non-Claude model ends a wake without calling sleep?"
#   - "Where is the sleep retry follow-up turn sent?"
#   - "sleep_retry track config key"
#   - "Does the sleep retry fire on Claude wakes?"
# @scry.entry.end
"""Follow-up turn for a wake whose model ended its turn without sleep.

The Claude SDK closes the CLI's input when the prompt stream ends, and
the CLI then exits after its first result, so a second turn cannot be
sent afterwards.  For a wake that may need the follow-up the prompt
stream therefore stays open after the briefing and the wake directive:
``FollowUpChannel.messages()`` is the tail of that stream.  When the
first ``ResultMessage`` arrives, ``decide_on_result`` says whether to
queue the follow-up note (``retry``), to let the stream end (``close``),
or to end the wake as failed (``fail``).
"""
from __future__ import annotations

import asyncio
from typing import Any, AsyncIterator

SLEEP_TOOL_NAME = "mcp__reflect-wake__sleep"

SLEEP_RETRY_NOTE = (
    "Your turn ended without calling the `sleep` tool. Nobody is reading "
    "this conversation, so a question to the user is never answered. "
    "Finish now: do any write-back that is still owed (a wake report, "
    "followups), then call the `sleep` tool with a one-line summary. "
    "Do not reply with text and do not ask a question."
)

FAIL_REASON = "no sleep call after follow-up turn"


def retry_enabled(model: str, track_config: dict) -> bool:
    """Whether this wake may send the sleep follow-up turn.

    A track's ``sleep_retry`` key in config.yaml wins when it is a
    boolean.  Without it the retry is on for every model whose name does
    not contain ``claude``, so Claude wakes run exactly as before.
    """
    configured = (track_config or {}).get("sleep_retry")
    if isinstance(configured, bool):
        return configured
    return "claude" not in (model or "").lower()


class FollowUpChannel:
    """The open tail of a wake's prompt stream, and its retry budget."""

    def __init__(self, enabled: bool, max_retries: int = 1) -> None:
        self.enabled = enabled
        self.max_retries = max_retries
        self.retries_sent = 0
        self._queue: "asyncio.Queue[str | None]" = asyncio.Queue()
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    def send_retry(self) -> None:
        """Queue the follow-up note; the stream yields it as a user turn."""
        self.retries_sent += 1
        self._queue.put_nowait(SLEEP_RETRY_NOTE)

    def close(self) -> None:
        """End the stream (idempotent)."""
        if not self._closed:
            self._closed = True
            self._queue.put_nowait(None)

    async def messages(self) -> AsyncIterator[dict]:
        """User messages for the prompt stream, until closed.

        A disabled channel yields nothing, so the stream ends right
        after the directive, as it did before this module existed.
        """
        if not self.enabled:
            return
        while True:
            item = await self._queue.get()
            if item is None:
                return
            yield {
                "type": "user",
                "message": {"role": "user", "content": item},
            }


def decide_on_result(
    channel: "FollowUpChannel | None",
    *,
    sleep_seen: bool,
    is_error: bool,
) -> str:
    """What the wake does when a ResultMessage arrives.

    ``close``: nothing more to send; end the stream (a wake that called
    sleep, a result that is an error, a disabled channel).
    ``retry``: send the follow-up note.
    ``fail``: the follow-up was sent and the turn ended again without
    sleep; the wake ends as failed with ``FAIL_REASON``.
    """
    if channel is None or not channel.enabled or channel.closed:
        return "close"
    if sleep_seen or is_error:
        return "close"
    if channel.retries_sent < channel.max_retries:
        return "retry"
    return "fail"


class SleepWatch:
    """What the message loop knows about the wake's ``sleep`` calls.

    A ``sleep`` tool-use block is only a request. The wake is over when
    the tool's result comes back without ``is_error``: a refused call
    (open work, agent/runtime/open_work.py) or a failed one (a bad
    argument) leaves the wake running, sets no clean-sleep mark and keeps
    no ``next_wake_in_seconds``.
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        #: A sleep call was made and has not come back as a failure.
        self.seen = False
        self.next_wake_seconds: int | None = None
        self._pending: set[str] = set()

    def called(self, tool_use_id: str, args: Any) -> None:
        """The model sent a sleep tool-use block."""
        self.seen = True
        self._pending.add(tool_use_id)
        try:
            seconds = args.get("next_wake_in_seconds")
            if seconds is not None:
                self.next_wake_seconds = int(seconds)
        except Exception:  # noqa: BLE001 - a malformed argument fails in the tool
            pass

    def ends_wake(self, message: Any) -> bool:
        """Given a UserMessage: True when it holds a successful sleep result.

        A result of another tool from the same turn answers False, so the
        loop waits for the sleep result itself.
        """
        content = getattr(message, "content", None)
        if not isinstance(content, list):
            return False
        failed = False
        for item in content:
            if isinstance(item, dict):
                tool_use_id, is_error = item.get("tool_use_id"), item.get("is_error")
            else:
                tool_use_id, is_error = getattr(item, "tool_use_id", None), getattr(item, "is_error", None)
            if tool_use_id not in self._pending:
                continue
            self._pending.discard(tool_use_id)
            if not is_error:
                return True
            failed = True
        if failed and not self._pending:
            self.seen = False
            self.next_wake_seconds = None
        return False
