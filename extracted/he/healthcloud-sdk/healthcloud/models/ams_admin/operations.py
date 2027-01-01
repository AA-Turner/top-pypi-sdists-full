"""Strict read models for the AMS vibecoder outbox routes."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictInt, StrictStr, field_validator

__all__ = ["DeadLetterEvent", "OutboxStats", "RetryAck"]


class OutboxStats(BaseModel):
    """The body of ``GET /vibecoder/operations/outbox``.

    Grounded in ``app/services/vibe_coder_service.py:outbox_stats`` at
    ``healthcloud-ams-services@cb94918``: one aggregate row for the caller's
    tenant, with three ``COUNT(*) FILTER`` ints, the oldest ``created_at`` of the
    ``pending`` and ``processing`` rows (``None`` when there are none) and
    ``measured_at``, the **server's** own clock. The route has no
    ``response_model``, so these six keys are the whole served body: nothing here
    is per-row, and there is no ``tenant_id`` to compare.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    pending: StrictInt
    processing: StrictInt
    dead_letter: StrictInt
    oldest_pending: StrictStr | None = None
    oldest_processing: StrictStr | None = None
    measured_at: StrictStr

    @field_validator("pending", "processing", "dead_letter")
    @classmethod
    def _non_negative_counts(cls, value: int) -> int:
        if value < 0:
            raise ValueError("outbox counts must be non-negative")
        return value

    @field_validator("measured_at")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required outbox-stat fields must be nonblank strings")
        return value


class DeadLetterEvent(BaseModel):
    """One row of ``GET /vibecoder/operations/outbox/dead-letter``.

    Grounded in ``app/services/vibe_coder_service.py:list_dead_letter`` at
    ``healthcloud-ams-services@cb94918``, whose SELECT is exactly
    ``id, event_type, attempts, last_error, created_at``: the row carries **no**
    ``tenant_id``, **no** ``payload`` and **no** ``status`` (the route already
    filters ``status='dead_letter'`` in SQL), so modelling them would invent a
    field the route never serves.

    ``status`` is a plain ``TEXT`` column with no CHECK (``data/migrations/017``,
    ``019``, ``038``), so no closed enum is enforced anywhere here. ``event_type``
    is likewise unconstrained. ``last_error`` is the outbox worker's
    ``str(exc)[:2000]`` - arbitrary multi-line exception text - and is modelled
    only because the route serves it: the CLI bounds it to a one-line summary and
    never prints the raw blob.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    event_type: StrictStr
    attempts: StrictInt
    last_error: StrictStr | None = None
    created_at: StrictStr

    @field_validator("event_type", "created_at")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required dead-letter fields must be nonblank strings")
        return value

    @field_validator("id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("dead-letter ID must be a nonblank string")
        if value in {".", ".."}:
            raise ValueError("dead-letter ID must not be a dot segment")
        return value

    @field_validator("attempts")
    @classmethod
    def _non_negative_attempts(cls, value: int) -> int:
        if value < 0:
            raise ValueError("attempts must be non-negative")
        return value


class RetryAck(BaseModel):
    """The body of ``POST /vibecoder/operations/outbox/{event_id}/retry``.

    Grounded in ``app/api/ams/vibecoder.py:retry_dead_letter`` at
    ``healthcloud-ams-services@cb94918``: the route has no ``response_model`` and
    answers exactly ``{"event_id": event_id, "status": "pending"}`` on a 200.
    Neither value is a readback - ``event_id`` is the caller's own input echoed
    back and ``status`` is the route's literal, not the row's column - so this
    model says what the route answered and nothing about the saved row.

    The route serves no ``payload``, no ``tenant_id``, no ``attempts`` and no
    ``max_attempts`` (the service's UPDATE returns a row count only), so none is
    modelled. ``status`` is the route's own literal and is not a closed enum:
    ``vibecoder_outbox.status`` is plain ``TEXT`` with no CHECK.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    event_id: StrictStr
    status: StrictStr

    @field_validator("event_id", "status")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required retry acknowledgement fields must be nonblank strings")
        return value

    @field_validator("event_id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("retry event ID must not be a dot segment")
        return value
