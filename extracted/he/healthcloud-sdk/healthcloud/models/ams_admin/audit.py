"""Strict read models for the AMS audit-log contract."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, StrictStr, field_validator

__all__ = ["AuditLogEntry", "AuditLogQueryResult", "AuditPeriod"]


class AuditPeriod(str, Enum):
    """The only ``period`` values the server's ``AuditPeriod`` accepts.

    ``GET /audit-log`` declares ``period: AuditPeriod = AuditPeriod.TODAY`` as a
    plain default (no ``Query`` bounds), so an out-of-enum value is a FastAPI 422.
    The CLI owns the closed set and refuses anything else before the wire.
    """

    TODAY = "today"
    LAST_MONTH = "last_month"
    LAST_YEAR = "last_year"


class AuditLogEntry(BaseModel):
    """One audit-log entry (``AuditLogEntry``).

    Grounded in the server's ``app/models/audit_log.py:AuditLogEntry``.
    ``details`` is an arbitrary, unmodelled dict and ``event_key`` is opaque
    idempotency material; the CLI projection prints neither.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    id: StrictStr
    tenant_id: StrictStr
    actor_user_id: StrictStr
    action: StrictStr
    resource_type: StrictStr
    resource_id: StrictStr
    created_at: StrictStr
    updated_at: StrictStr
    details: dict[str, Any] = Field(default_factory=dict)
    event_key: StrictStr | None = None

    @field_validator(
        "id",
        "tenant_id",
        "actor_user_id",
        "action",
        "resource_type",
        "resource_id",
        "created_at",
        "updated_at",
    )
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required audit-log fields must be nonblank strings")
        return value

    @field_validator("id")
    @classmethod
    def _usable_id(cls, value: str) -> str:
        if value in {".", ".."}:
            raise ValueError("audit-log entry ID must not be a dot segment")
        return value


class AuditLogQueryResult(BaseModel):
    """A period's audit log (``GET /audit-log``, ``AuditLogQueryResult``).

    The response echoes the window it actually queried (``period``, ``start``,
    ``end``), which is why the CLI always sends ``period`` explicitly and prints
    the returned window instead of guessing one.

    ``period`` is the server's own string, not the :class:`AuditPeriod` enum: this
    model is validated in strict mode, where an enum field only accepts an enum
    instance, and a new server-side period value must not fail the whole read.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    period: StrictStr
    start: StrictStr
    end: StrictStr
    entries: list[AuditLogEntry]

    @field_validator("period", "start", "end")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required audit-log window fields must be nonblank strings")
        return value
