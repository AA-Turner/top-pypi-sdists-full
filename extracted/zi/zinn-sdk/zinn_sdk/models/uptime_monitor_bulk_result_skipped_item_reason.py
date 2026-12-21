from enum import StrEnum


class UptimeMonitorBulkResultSkippedItemReason(StrEnum):
    DUPLICATE = "duplicate"
    INVALID = "invalid"

    def __str__(self) -> str:
        return str(self.value)
