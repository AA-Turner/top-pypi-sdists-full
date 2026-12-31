"""An uploader slot's requests (plan O, D19b): open/beat, release, end. Twin: app/runs/api/leases.py, tokens_router.py."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

from probe.generated.api_paths import RUN, RUN_TOKENS_END, RUN_WRITER_BEAT, RUN_WRITER_RELEASE

from ....foundation.compat.compat import StrEnum
from ... import errors

#: The beat interval the slot asks for; the server clamps it to 10-600 s.
INTERVAL_SECONDS = 60.0
#: How long one beat, or one release and end, may take: never a caller's whole budget.
REQUEST_BUDGET_SECONDS = 10.0
#: The opening beat's: it sits on a write's path, so an unreachable server delays the write this long at most.
OPEN_BUDGET_SECONDS = 2.0
#: A beat answered with one of these means no slot (a server before PR4a: 422; 404; 403; 409 a reopen; 401 an
#: ended or refused token): send the writes as today, never retry the slot, never end the token.
NO_SLOT_STATUSES = frozenset({401, 403, 404, 409, 422})


class BeatAnswer(StrEnum):
    LIVE = "live"
    #: No slot: the server refused it, or ended it (released or reported gone).
    REFUSED = "refused"
    #: No answer (an outage, a 5xx): the next beat tries again.
    UNANSWERED = "unanswered"


@dataclass(frozen=True)
class SlotIdentity:
    """Who the slot is: its run, its session, its epoch (None until read) and where its uploader runs."""

    run_id: str
    session_id: str
    write_epoch: int | None
    host: str
    pid: int


def send_beat(
    transport: Any, slot: SlotIdentity, *, budget: float = REQUEST_BUDGET_SECONDS, is_open: bool = False,
) -> tuple[BeatAnswer, int | None]:
    """One beat (the first opens the slot), reading the run's epoch first when unknown. (answer, epoch). ``is_open``:
    the server took the slot before, so a 401 not naming the token ended is a passing refusal. Never raises."""
    from ..transport.deadlines import deadline_scope, disable_retries  # here: the service reads the outbox without httpx

    try:
        with deadline_scope(time.monotonic() + budget), disable_retries():
            epoch = slot.write_epoch or _fetch_write_epoch(transport, slot.run_id)
            body = {"role": "uploader", "write_epoch": epoch, "interval_seconds": INTERVAL_SECONDS,
                    "host": slot.host, "pid": slot.pid}
            answer = transport.post(RUN_WRITER_BEAT.format(run_ref=slot.run_id, session_id=slot.session_id), body,
                                    idempotent=True) or {}
    except errors.RosError as exc:
        return _to_answer(exc, is_open=is_open), slot.write_epoch
    if answer.get("lease") in ("released", "gone"):
        return BeatAnswer.REFUSED, epoch
    return BeatAnswer.LIVE, epoch


def send_release_and_end(transport: Any, slot: SlotIdentity) -> str | None:
    """Release the slot `completed`, then end the token's use (`tokens/end`): its result (`revoked`, `writers_left`,
    ...; `refused` for a 4xx), or None when it is to be tried again: unanswered, or `busy` twice (asked again after a
    second). A refused release (already released or gone) still ends the token's use. Never raises."""
    from ..transport.deadlines import deadline_scope, disable_retries

    try:
        with deadline_scope(time.monotonic() + REQUEST_BUDGET_SECONDS), disable_retries():
            epoch = slot.write_epoch or _fetch_write_epoch(transport, slot.run_id)
            try:
                transport.post(RUN_WRITER_RELEASE.format(run_ref=slot.run_id, session_id=slot.session_id),
                               {"write_epoch": epoch, "exit_status": "completed"}, idempotent=True)
            except errors.RosError as exc:
                if _is_unanswered(exc):
                    return None
            for attempt in range(2):
                answer = transport.post(RUN_TOKENS_END.format(run_ref=slot.run_id),
                                        {"session_id": slot.session_id, "write_epoch": epoch}) or {}
                result = answer.get("result")
                if result != "busy":
                    return result or "ended"
                if not attempt:
                    time.sleep(1.0)
    except errors.RosError as exc:
        return None if _is_unanswered(exc) else "refused"
    return None


def make_identity(run_id: str, session_id: str, write_epoch: int | None) -> SlotIdentity:
    from ....foundation.identity import get_host_name

    return SlotIdentity(run_id, session_id, write_epoch, get_host_name(), os.getpid())


def _fetch_write_epoch(transport: Any, run_id: str) -> int:
    row = transport.get(RUN.format(run_ref=run_id)) or {}
    return int(row.get("write_epoch") or 1)


def _to_answer(exc: errors.RosError, *, is_open: bool) -> BeatAnswer:
    status = getattr(exc, "status", None)
    if status == 401 and is_open and not getattr(exc, "is_run_token_ended", False):
        return BeatAnswer.UNANSWERED  # a passing refusal of an open slot: kept, beaten again
    return BeatAnswer.REFUSED if status in NO_SLOT_STATUSES else BeatAnswer.UNANSWERED


def _is_unanswered(exc: errors.RosError) -> bool:
    """No answer, a 5xx or a 429: worth asking again later."""
    status = getattr(exc, "status", None)
    return status is None or status == 429 or status >= 500
