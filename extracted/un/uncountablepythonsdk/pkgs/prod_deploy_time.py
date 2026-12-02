from calendar import FRIDAY, MONDAY, THURSDAY, TUESDAY, WEDNESDAY
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta


@dataclass(frozen=True)
class _ProdDeployHours:
    start_utc_hour: int
    end_utc_hour: int


_PROD_DEPLOY_UTC_HOURS_BY_WEEKDAY: dict[int, _ProdDeployHours] = {
    MONDAY: _ProdDeployHours(start_utc_hour=9, end_utc_hour=24),
    TUESDAY: _ProdDeployHours(start_utc_hour=0, end_utc_hour=24),
    WEDNESDAY: _ProdDeployHours(start_utc_hour=0, end_utc_hour=24),
    THURSDAY: _ProdDeployHours(start_utc_hour=0, end_utc_hour=24),
    FRIDAY: _ProdDeployHours(start_utc_hour=0, end_utc_hour=23),
}


def prod_deploy_elapsed_seconds(*, merged_at: datetime, deployed_at: datetime) -> float:
    if deployed_at < merged_at:
        raise ValueError("production deployment time cannot precede merge time")

    utc_merged_at = merged_at.astimezone(UTC)
    utc_deployed_at = deployed_at.astimezone(UTC)
    elapsed_seconds = 0.0
    current_date = utc_merged_at.date()
    while current_date <= utc_deployed_at.date():
        deploy_hours = _PROD_DEPLOY_UTC_HOURS_BY_WEEKDAY.get(current_date.weekday())
        if deploy_hours is not None:
            deploy_start = datetime.combine(
                current_date, time(hour=deploy_hours.start_utc_hour), tzinfo=UTC
            )
            deploy_end = (
                datetime.combine(current_date + timedelta(days=1), time.min, tzinfo=UTC)
                if deploy_hours.end_utc_hour == 24
                else datetime.combine(
                    current_date, time(hour=deploy_hours.end_utc_hour), tzinfo=UTC
                )
            )
            elapsed_seconds += max(
                0.0,
                (
                    min(utc_deployed_at, deploy_end) - max(utc_merged_at, deploy_start)
                ).total_seconds(),
            )
        current_date += timedelta(days=1)
    return elapsed_seconds
