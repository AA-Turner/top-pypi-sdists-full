from enum import StrEnum


class TaxFilingCalendarRowStatus(StrEnum):
    DUE = "due"
    FILED = "filed"
    OVERDUE = "overdue"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
