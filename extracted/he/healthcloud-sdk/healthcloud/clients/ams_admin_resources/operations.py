"""The vibecoder outbox reads and its one send-once retry."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import DeadLetterEvent, OutboxStats, RetryAck

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient

# The dead-letter route's own default page (``list_dead_letter(limit: int = 50)``)
# and the cap the service clamps to server-side (``max(1, min(limit, 100))``).
# The route declares no ``Query`` bounds, so the bound is enforced here.
OUTBOX_LIMIT_DEFAULT = 50
OUTBOX_LIMIT_MAX = 100


def _page_limit(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError("limit must be an integer >= 1")
    if value > OUTBOX_LIMIT_MAX:
        raise ValueError(f"limit must be an integer <= {OUTBOX_LIMIT_MAX}")
    return value


class OperationsResource:
    """The two vibecoder outbox reads and the one dead-letter retry write.

    Both reads wrap every exception in ``HTTPException(503, "Vibe Coder outbox
    is unavailable")``, so a failed read raises instead of answering an empty
    collection: a caller must never render "nothing is stuck" from a 503. The
    same fixed 503 covers every server-side failure of the retry ``POST``, and a
    ``404`` there means "matched no ``dead_letter`` row for this tenant" - an
    already-retried event answers it exactly like one that never existed.
    """

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def stats(self) -> OutboxStats:
        """The tenant's outbox counters, with the server's own measurement time.

        ``GET /vibecoder/operations/outbox`` answers a bare dict (no
        ``response_model``) and takes no query parameters at all. ``measured_at``
        is echoed from the body: the client never stamps its own clock.
        """

        value = self._client.get("/vibecoder/operations/outbox")
        if not isinstance(value, dict):
            raise ValueError("expected an outbox stats object")
        return OutboxStats.model_validate(value)

    def dead_letter(self, *, limit: int = OUTBOX_LIMIT_DEFAULT) -> list[DeadLetterEvent]:
        """The tenant's dead-letter events, newest first.

        ``GET /vibecoder/operations/outbox/dead-letter`` answers a bare
        ``list[dict]`` over the route's one plain ``limit`` parameter. The
        service silently clamps the value to ``1..100``, so an out-of-range ask
        is refused here before any request rather than echoed back as if the
        server had applied it.
        """

        limit = _page_limit(limit)
        value = self._client.get(
            "/vibecoder/operations/outbox/dead-letter",
            params={"limit": limit},
        )
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of dead-letter events")
        return [DeadLetterEvent.model_validate(item) for item in value]

    def retry(self, event_id: str) -> RetryAck:
        """Ask the server to retry one dead-lettered event. Sent once.

        ``POST /vibecoder/operations/outbox/{event_id}/retry`` takes no body and
        no query parameters and answers ``{"event_id", "status": "pending"}``.
        The retry is asynchronous: the server's outbox worker drains the row up
        to a minute later, and a failed delivery returns it to ``dead_letter``,
        so a 200 here is an ACCEPTANCE, never a delivery.
        """

        from ..ams_admin import _path_id

        value = self._client.post(f"/vibecoder/operations/outbox/{_path_id(event_id, 'event_id')}/retry")
        if not isinstance(value, dict):
            raise ValueError("expected a retry acknowledgement object")
        return RetryAck.model_validate(value)
