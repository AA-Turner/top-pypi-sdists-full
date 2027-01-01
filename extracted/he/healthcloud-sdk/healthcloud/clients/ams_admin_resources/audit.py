"""Read-only audit-log reads using the owning AMS client transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import AuditLogQueryResult, AuditPeriod

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient

_PERIODS = {period.value for period in AuditPeriod}


def _period_value(period: object) -> str:
    """The wire value of one ``AuditPeriod``, refusing anything outside the set."""

    if isinstance(period, AuditPeriod):
        return period.value
    if isinstance(period, str) and period in _PERIODS:
        return period
    raise ValueError("period must be one of today, last_month or last_year")


class AuditResource:
    """The tenant audit-log read (``GET /audit-log``).

    There is no create/update/delete here: this surface reads audit history.
    """

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def get(self, period: AuditPeriod | str = AuditPeriod.TODAY) -> AuditLogQueryResult:
        """Read one period's audit log, and echo the window the server used.

        ``period`` is the server's own closed set (``today``, ``last_month``,
        ``last_year``); anything else is refused here rather than sent and
        answered with a 422. The default matches the server's own default.
        """

        value = self._client.get("/audit-log", params={"period": _period_value(period)})
        if not isinstance(value, dict):
            raise ValueError("expected an audit-log object")
        return AuditLogQueryResult.model_validate(value)
