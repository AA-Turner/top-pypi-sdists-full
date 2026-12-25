"""Waiting for the recorded rule to select an email: the one replay wait every host shares.

The binding's ``email_page`` block, auteur's provider and browser-agent's replay
(``EmailSource._wait_for_rule``) all call ``wait_for_rule``, so the poll, the error rules and
the miss message cannot drift. Authoring's picker poll stays in browser-agent: it calls the
picker, not a rule.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any

from .rule import EmailRule, select
from .session import InboxError, InboxRuleMiss

EMAIL_POLL_S = 2.5
EMAIL_WAIT_DEFAULT_S = 60
EMAIL_WAIT_MAX_S = 60  # same as V2 Test Inbox (auteur-utils UIActions), so a wait is 60 s at most

# list_fn(inbox) -> (candidates newest first, as session.candidate_dict gives them; whether a
# list hit the service's cap)
ListFn = Callable[[str], Awaitable[tuple[list[dict[str, Any]], bool]]]
CancelledFn = Callable[[], Awaitable[bool]]


def replay_wait(recorded: Any) -> int:
    """The wait a replay or export uses for a recorded ``wait_seconds``.

    ``get_email`` records the wait the model asked for, which is often 0 when the email was
    already listed. Replay waits at least the default, so a few seconds' delivery is not a
    miss, and at most the cap. A match still returns at once.
    """
    try:
        asked = int(recorded)
    except (TypeError, ValueError):
        asked = EMAIL_WAIT_DEFAULT_S
    return min(max(asked, EMAIL_WAIT_DEFAULT_S), EMAIL_WAIT_MAX_S)


def is_refusal(exc: BaseException) -> bool:
    """A 4xx other than 429 ends the wait; 5xx, 429 and network errors are retried."""
    status = getattr(exc, "status", None)
    return isinstance(status, int) and 400 <= status < 500 and status != 429


async def wait_for_rule(list_fn: ListFn, inbox: str, rule: EmailRule, wait: int,
                        is_cancelled: CancelledFn, *, read_id: str = "",
                        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
                        clock: Callable[[], float] = time.monotonic) -> str:
    """Poll until the rule selects an email (newest first); its id.

    ``wait`` is used as given: callers replaying a recording pass ``replay_wait(recorded)``.
    Raises ``InboxRuleMiss`` when the wait ends with no match, and ``InboxError`` for a
    refusal or a cancelled run.
    """
    truncated = False
    failure = ""
    started = clock()
    while True:
        listing: tuple[list[dict[str, Any]], bool] | None = None
        try:
            listing = await list_fn(inbox)
        except Exception as exc:  # noqa: BLE001 — a refusal ends the wait, a blip does not
            if is_refusal(exc):
                raise InboxError(getattr(exc, "status"), f"listing inbox {inbox} failed: {exc}") from exc
            failure = str(exc)
        if listing is not None:
            candidates, full = listing
            truncated = truncated or bool(full)
            ids = select(rule, list(candidates))
            if ids:
                return ids[0]
        elapsed = clock() - started
        if elapsed >= wait:
            break
        if await is_cancelled():
            raise InboxError(499, f"stopped waiting after {round(elapsed)} s: "
                                  "the run was cancelled")
        await sleep(min(EMAIL_POLL_S, wait - elapsed))
    raise InboxRuleMiss(inbox=inbox, rule=rule, waited_s=round(clock() - started),
                        read_id=read_id, truncated=truncated, failure=failure)
