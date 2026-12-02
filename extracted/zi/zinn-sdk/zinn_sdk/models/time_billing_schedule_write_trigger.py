from enum import StrEnum


class TimeBillingScheduleWriteTrigger(StrEnum):
    DAY_OF_MONTH = "day_of_month"
    MANUAL = "manual"
    ON_LOG = "on_log"
    THRESHOLD = "threshold"

    def __str__(self) -> str:
        return str(self.value)
