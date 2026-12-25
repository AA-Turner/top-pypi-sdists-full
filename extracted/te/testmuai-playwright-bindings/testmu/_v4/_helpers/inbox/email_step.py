"""``testmu.read_email``: Classic Kane's email step (READ_EMAIL) in a V4 test.

    await testmu.read_email(inbox="signup", step="<step key>")

The same read as auteur-utils ``UIActions.run_test_inbox_email_step``: wait up to 60 s for the
newest unread email at this run's address in ``inbox`` that the inbox reads, claimed at the
service (``GET /v1/inboxes/{name}/next``, at most 25 s per request, retries keep the claim), and
save the values the inbox's saved variables find as ``inbox.<inbox>.<field>``. An inbox with no
variables yet passes and saves nothing; a value not found fails. A step that could not save
values (not set up, a value missing) reads that email again the next time it runs, unless the
author rejected it as the inbox's new version.

A 5xx, a 429 or a network error does not end the wait (``wait.is_refusal``, as in the rule wait).
The email's subject and sender are personal and can hold the code itself: they go to the host in
the result, never to a log line or an error text.

The email is also claimed in the run's ``InboxSession``, so a later rule read (``email_page``)
skips it.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from .session import InboxError, InboxSession
from .wait import EMAIL_POLL_S, is_refusal

logger = logging.getLogger(__name__)

DEFAULT_WAIT_SECONDS = 60
MAX_HOLD_SECONDS = 25
_now = time.monotonic  # the wait's clock (tests set it)
_sleep = asyncio.sleep  # the pause after a failed request (tests set it)


class EmailStepError(InboxError):
    """The email step failed: ``code`` is Classic Kane's (``EMAIL_NOT_RECEIVED``,
    ``EMAIL_VALUE_NOT_FOUND``), ``hint`` what to do, ``result`` the read as far as it got."""

    def __init__(self, status: int, code: str, message: str, hint: str, result: dict[str, Any]):
        super().__init__(status, message)
        self.code = code
        self.hint = hint
        self.result = result


async def _next_email(session: InboxSession, inbox: str, address: str, claimed_by: str,
                      wait: int) -> dict[str, Any]:
    """The service's answer with the email, or its last answer when the wait ends without one."""
    deadline = _now() + wait
    while True:
        hold = max(1, min(MAX_HOLD_SECONDS, int(deadline - _now())))
        failure: Exception | None = None
        answer: dict[str, Any] = {}
        try:
            answer = await session.client.next_email(inbox, address=address, claimed_by=claimed_by,
                                                     after=session.since(inbox), wait=hold)
        except Exception as exc:  # noqa: BLE001 - a refusal ends the wait, a blip does not
            if is_refusal(exc):
                raise
            failure = exc
        if answer.get("email"):
            return answer
        left = deadline - _now()
        if left <= 0:
            if failure is None:
                return answer
            if isinstance(failure, InboxError):
                raise failure
            raise InboxError(503, "the inbox service did not answer: "
                                  f"{str(failure) or type(failure).__name__}") from failure
        if failure is not None:
            logger.info("[TestInbox] the inbox service failed, asking again: %s",
                        str(failure) or type(failure).__name__)
            await _sleep(min(EMAIL_POLL_S, left))


async def read_email_step(session: InboxSession, inbox: str, step: str,
                          wait_seconds: Any) -> dict[str, Any]:
    """Read the email for ``step`` (a key stable across runs of the step). Returns the read:
    ``inbox``, ``address``, ``email``, ``values``, ``missing``, ``healed``, ``unmatched``,
    ``notSetUp``."""
    from testmu._v4._vars import set_var

    wait = int(wait_seconds or DEFAULT_WAIT_SECONDS)
    address = await session.address(inbox)
    step_id = f"{session.owner_id}step:{step}"
    unfinished = session.unfinished.get(step_id)
    answer: dict[str, Any] = {}
    if unfinished:
        try:
            answer = {**await session.client.email_values(unfinished["id"], inbox), "email": unfinished}
        except InboxError as exc:
            if exc.status == 404:  # the email is gone: the next try waits for a new one
                session.unfinished.pop(step_id, None)
            raise
        # Only now: a read that failed above leaves the email for the next try
        session.unfinished.pop(step_id, None)
        if answer.get("rejected"):
            unfinished = None
    if not unfinished:
        answer = await _next_email(session, inbox, address, session.claimed_by(step_id), wait)

    email = answer.get("email")
    if email and (answer.get("notSetUp") or answer.get("missing")):
        session.unfinished[step_id] = email
    if email:
        session.claim(str(email.get("id")))
    result = {"inbox": inbox, "address": address, "email": email,
              "values": answer.get("values") or {}, "missing": answer.get("missing") or [],
              "healed": answer.get("healed") or [], "unmatched": answer.get("unmatched") or [],
              "notSetUp": bool(answer.get("notSetUp"))}
    if not email:
        hint = ("Check which emails the inbox reads (sender and subject)." if result["unmatched"]
                else "Check that the email was sent during this test run.")
        raise EmailStepError(404, "EMAIL_NOT_RECEIVED",
                             f"No matching email arrived at {address} within {wait}s.", hint, result)
    if result["notSetUp"]:
        logger.info("[TestInbox] Read email %s; the %s inbox has no variables yet", email.get("id"), inbox)
        return result
    if result["missing"]:
        missing = result["missing"][0]
        problem = "found more than one value for" if missing.get("isAmbiguous") else "couldn't find"
        raise EmailStepError(
            422, "EMAIL_VALUE_NOT_FOUND",
            f"Found the email, but {problem} "
            f"{{{{inbox.{inbox}.{missing.get('name')}}}}}: KaneAI looked for {missing.get('lookedFor')}.",
            f"The email may have changed. Update what the {inbox} inbox saves.", result)
    for name, value in result["values"].items():
        set_var(f"inbox.{inbox}.{name}", value)
    logger.info("[TestInbox] Read email %s; saved %s", email.get("id"), sorted(result["values"]))
    return result


async def read_email(inbox: str, *, step: str, wait_seconds: Any = None) -> dict[str, Any]:
    """The email step through the host's provider (auteur's, else the export provider)."""
    from .provider import get_provider

    return await get_provider().read_email(inbox, str(step), wait_seconds)
